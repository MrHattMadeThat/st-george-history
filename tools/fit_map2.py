"""Fit map 2 (no readable grid numbers) to the scene frame: rough similarity from two named
features, then a chamfer refinement against OSM water lines. Writes data/map2_fit.json."""
import sys, json, math; sys.path.insert(0, 'tools')
import numpy as np
from PIL import Image, ImageDraw
from geo import *
img = np.asarray(Image.open('source/maps/map2.png').convert('L')) < 128
H, W = img.shape
# distance map (cap 20 px) by repeated 4/8-neighbour dilation
D = np.full(img.shape, 20.0); D[img] = 0; cur = img.copy()
for d in range(1, 20):
    n = cur.copy()
    n[1:] |= cur[:-1]; n[:-1] |= cur[1:]; n[:, 1:] |= cur[:, :-1]; n[:, :-1] |= cur[:, 1:]
    D[n & ~cur] = d; cur = n
# OSM water near map 2
pts = []
for k, t, line in osm_lines(("water", "river")):
    for lon, lat in line:
        if 45.09 < lat < 45.21 and -66.86 < lon < -66.70: pts.append(ll_to_scene(lon, lat))
pts = np.array(pts); print('osm pts', len(pts))
# rough: Trout Lake centre ~ px(430,185), Pennfield Corner junction px(648,1085)
A = np.array(ll_to_scene(-66.7667, 45.1824)); B = np.array(ll_to_scene(-66.7413, 45.1118))
a = np.array([430, 185.]); b = np.array([648, 1085.])
def sim(p, q, P, Q):  # pixel->scene similarity from two pairs (y down -> north up)
    v = (q-p)*[1, -1]; V = Q-P
    s = np.linalg.norm(V)/np.linalg.norm(v); r = math.atan2(V[1], V[0]) - math.atan2(v[1], v[0])
    return s, r
s, r = sim(a, b, A, B); print('rough m/px', round(s, 3), 'rot deg', round(math.degrees(r), 2))
# params: px = M @ (scene - c) + t  (affine 6)
def to_px(params, P):
    m = params[:4].reshape(2, 2); t = params[4:]
    return P @ m.T + t
# initial from rough similarity, inverse: px = R(-r)/s * (scene - A)*[1,-1] + a
c, sn = math.cos(-r), math.sin(-r)
m0 = np.array([[c, -sn], [sn, c]])/s * np.array([[1], [-1]])  # flip y
t0 = a - (A @ m0.T)
p0 = np.concatenate([m0.ravel(), t0])
def cost(p):
    q = to_px(p, pts); x, y = q[:, 0], q[:, 1]
    ok = (x >= 0) & (x < W-1) & (y >= 0) & (y < H-1)
    if ok.sum() < 200: return 99
    return D[y[ok].astype(int), x[ok].astype(int)].mean() + 20*(1-ok.mean())
# Nelder-Mead on [dx, dy, rot, logscale, shear-ish x2] relative to p0
def build(z):
    dx, dy, rot, ls, ax, ay = z
    R = np.array([[math.cos(rot), -math.sin(rot)], [math.sin(rot), math.cos(rot)]])*math.exp(ls)
    S = np.array([[1+ax, 0], [0, 1+ay]])
    m = S @ R @ m0; ctr = np.array([W/2, H/2])
    # keep the map centre fixed while rotating/scaling
    sc = np.linalg.solve(m0, ctr - t0)
    t = ctr - m @ sc + [dx, dy]
    return np.concatenate([m.ravel(), t])
def nm(f, x0, step, it=600):
    n = len(x0); S = [x0] + [x0 + np.eye(n)[i]*step[i] for i in range(n)]; F = [f(s) for s in S]
    for _ in range(it):
        o = np.argsort(F); S = [S[i] for i in o]; F = [F[i] for i in o]
        cen = np.mean(S[:-1], 0); xr = cen + (cen - S[-1]); fr = f(xr)
        if fr < F[0]:
            xe = cen + 2*(cen - S[-1]); fe = f(xe); S[-1], F[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < F[-2]: S[-1], F[-1] = xr, fr
        else:
            xc = cen + 0.5*(S[-1] - cen); fc = f(xc)
            if fc < F[-1]: S[-1], F[-1] = xc, fc
            else: S = [S[0] + 0.5*(s - S[0]) for s in S]; F = [f(s) for s in S]
    return S[int(np.argmin(F))], min(F)
f = lambda z: cost(build(z)) + 200*(max(0,abs(z[3])-0.2)+max(0,abs(z[2])-0.08)+max(0,abs(z[4])-0.05)+max(0,abs(z[5])-0.05))
best = None
for dx in (() if "--rough" in sys.argv else (-30, 0, 30)):
    for dy in (-30, 0, 30):
        z, v = nm(f, np.array([dx, dy, 0, 0, 0, 0.]), [15, 15, 0.02, 0.03, 0.01, 0.01], 300)
        if best is None or v < best[1]: best = (z, v)
z, v = (np.zeros(6), 0) if "--rough" in sys.argv else nm(f, best[0], [3, 3, 0.005, 0.005, 0.003, 0.003], 800)
print('start cost', round(f(np.zeros(6)), 2), 'final', round(v, 2), 'z', np.round(z, 4).tolist())
p = build(z); m = p[:4].reshape(2, 2); t = p[4:]
inv = np.linalg.inv(m)
print('m/px x,y', np.round(np.linalg.norm(inv, axis=0), 3).tolist())
json.dump({"scene_to_px": {"m": m.tolist(), "t": t.tolist()}, "cost_px": v}, open('data/map2_fit.json', 'w'), indent=1)
im = Image.open('source/maps/map2.png').convert('RGB'); dr = ImageDraw.Draw(im)
for k, tg, line in osm_lines(("water", "river", "stream")):
    q = to_px(p, np.array([ll_to_scene(*x) for x in line]))
    if ((q[:, 0] > -50) & (q[:, 0] < W+50) & (q[:, 1] > -50) & (q[:, 1] < H+50)).any():
        dr.line([tuple(x) for x in q], fill=(255, 0, 0) if k != 'stream' else (0, 140, 255), width=2 if k != 'stream' else 1)
im.save('tmp/ov2.png')

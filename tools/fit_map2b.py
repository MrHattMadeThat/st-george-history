"""Map 2 fit, step 2: bounded grid search around the two-point rough fit, chamfer against OSM water
and main roads (truncated distance, so contour clutter cannot drag it far). Writes data/map2_fit.json."""
import sys, json, math; sys.path.insert(0, 'tools')
import numpy as np
from PIL import Image, ImageDraw
from geo import *
img = np.asarray(Image.open('source/maps/map2.png').convert('L')) < 128
H, W = img.shape; CAP = 8
D = np.full(img.shape, float(CAP)); D[img] = 0; cur = img.copy()
for d in range(1, CAP):
    n = cur.copy(); n[1:] |= cur[:-1]; n[:-1] |= cur[1:]; n[:, 1:] |= cur[:, :-1]; n[:, :-1] |= cur[:, 1:]
    D[n & ~cur] = d; cur = n
MAIN = {'primary', 'secondary', 'tertiary', 'unclassified', 'trunk'}
pts = []
for k, t, line in osm_lines(("water", "river", "road")):
    if k == 'road' and t.get('highway') not in MAIN: continue
    sc = np.array([ll_to_scene(*p) for p in line if 45.09 < p[1] < 45.21 and -66.86 < p[0] < -66.70])
    if len(sc) < 2: continue
    # resample every ~30 m so long straight roads count as much as wiggly shores
    for a, b in zip(sc[:-1], sc[1:]):
        L = np.linalg.norm(b - a); n = max(1, int(L / 30))
        pts += [a + (b - a) * i / n for i in range(n)]
pts = np.array(pts); print('pts', len(pts))
A = np.array(ll_to_scene(-66.7667, 45.1824)); B = np.array(ll_to_scene(-66.7413, 45.1118))
a = np.array([430, 185.]); b = np.array([648, 1085.])
v = (b - a) * [1, -1]; V = B - A
s0 = np.linalg.norm(V) / np.linalg.norm(v); r0 = math.atan2(V[1], V[0]) - math.atan2(v[1], v[0])
ctr_px = np.array([W / 2, H / 2])
def rough_inv(q):  # px -> scene for rough
    d = (q - a) * [1, -1] * s0; c, sn = math.cos(r0), math.sin(r0)
    return A + np.array([c * d[0] - sn * d[1], sn * d[0] + c * d[1]])
ctr_sc = rough_inv(ctr_px)
def to_px(P, dx, dy, rot, ls, sh=0.0):
    d = (P - ctr_sc); r = r0 + rot; s = s0 * math.exp(ls); c, sn = math.cos(-r), math.sin(-r)
    q = np.stack([c * d[:, 0] - sn * d[:, 1], sn * d[:, 0] + c * d[:, 1]], 1) / s
    q[:, 1] *= (1 + sh)
    return q * [1, -1] + ctr_px + [dx, dy]
def cost(*z):
    q = to_px(pts, *z); x, y = q[:, 0], q[:, 1]
    ok = (x >= 0) & (x < W - 1) & (y >= 0) & (y < H - 1)
    return D[y[ok].astype(int), x[ok].astype(int)].mean() + CAP * (1 - ok.mean())
best = (cost(0, 0, 0, 0), (0, 0, 0, 0)); print('rough cost', round(best[0], 3))
for ls in np.arange(-0.12, 0.121, 0.02):
    for rot in np.radians(np.arange(-3, 3.01, 0.5)):
        for dx in range(-48, 49, 6):
            for dy in range(-48, 49, 6):
                c = cost(dx, dy, rot, ls)
                if c < best[0]: best = (c, (dx, dy, rot, ls))
print('coarse', round(best[0], 3), best[1])
z = list(best[1]) + [0.0]; steps = [2, 2, math.radians(0.2), 0.005, 0.005]; cbest = best[0]
for _ in range(6):
    for i in range(5):
        for sgn in (-1, 1):
            for mult in (1, 2, 4):
                zz = z.copy(); zz[i] += sgn * steps[i] * mult
                c = cost(*zz)
                if c < cbest: cbest, z = c, zz
    steps = [s * 0.6 for s in steps]
print('fine', round(cbest, 3), 'dx dy', round(z[0], 1), round(z[1], 1), 'rot', round(math.degrees(z[2]), 2), 'scale m/px', round(s0 * math.exp(z[3]), 3), 'yshear', round(z[4], 4))
# save as affine scene->px
P0 = np.array([[0, 0], [1000, 0], [0, 1000]]) + ctr_sc
Q = to_px(P0, *z); m = np.stack([(Q[1] - Q[0]) / 1000, (Q[2] - Q[0]) / 1000], 1); tr = Q[0] - m @ P0[0]
json.dump({"scene_to_px": {"m": m.tolist(), "t": tr.tolist()}, "cost_px": cbest,
           "how": "two-point rough fit (Trout Lake, Pennfield Corner) refined by bounded chamfer search vs OSM water + main roads"},
          open('data/map2_fit.json', 'w'), indent=1)
im = Image.open('source/maps/map2.png').convert('RGB'); dr = ImageDraw.Draw(im)
col = {"water": (255, 0, 0), "river": (255, 0, 0), "road": (0, 170, 0)}
for k, t, line in osm_lines(("water", "river", "road")):
    if k == 'road' and t.get('highway') not in MAIN: continue
    q = np.array([ll_to_scene(*p) for p in line]) @ m.T + tr
    if ((q[:, 0] > -50) & (q[:, 0] < W + 50) & (q[:, 1] > -50) & (q[:, 1] < H + 50)).any():
        dr.line([tuple(x) for x in q], fill=col[k], width=2)
im.save('tmp/ov2.png'); im.resize((W * 2 // 3, H * 2 // 3)).save('tmp/ov2s.png')

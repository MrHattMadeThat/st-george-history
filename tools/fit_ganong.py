"""Fit Ganong's 1921 sketch of Lake Utopia (source/maps/ganong-map.png, 600 dpi) to the real lake.

A free chamfer fit collapses on a hand-drawn map full of lettering, so this one is a bounded search
over a similarity transform (shift, rotation, scale within 25% of his printed "two miles to one
inch", i.e. 5.36 m per pixel at 600 dpi), scored by truncated distance from OSM's outline of Lake
Utopia and the Canal to the map's ink. Writes data/fits/ganong.json for georef.Fit.
"""
import sys, json, math, pathlib
import numpy as np
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from geo import ROOT, osm_lines, ll_to_scene
import georef, chamfer

m = georef.MAPS["ganong"]
im = np.asarray(Image.open(ROOT / "source/maps" / m["image"]).convert("L")).astype(int)
h, w = im.shape
ok = georef.mask_image(m, (w, h))
ok[:, :80] = False                          # the river and its lettering down the left side
ink = (im < 150) & ok
CAP = 40
D = chamfer.dist(ink, CAP)
pts = []
for k, t, line in osm_lines(("water",)):
    line = [p for p in line if p[1] >= 45.150 and -66.84 < p[0] < -66.76]
    if len(line) < 2: continue
    sc = np.array([ll_to_scene(*p) for p in line])
    if np.linalg.norm(np.diff(sc, axis=0), axis=1).sum() < 2500: continue
    for a, b in zip(sc[:-1], sc[1:]):
        n = max(1, int(np.linalg.norm(b - a) / 40)); pts += [a + (b - a) * i / n for i in range(n)]
pts = np.array(pts); print("osm points", len(pts))
# anchor: the Canal's outlet from the lake, on the map at (760, 1100)
A = np.array(ll_to_scene(-66.803244, 45.162609)); a = np.array([760.0, 1100.0])
def to_px(P, dx, dy, rot, mpp):
    d = P - A; c, s = math.cos(rot), math.sin(rot)
    x = (c * d[:, 0] - s * d[:, 1]) / mpp; y = -(s * d[:, 0] + c * d[:, 1]) / mpp
    return a[0] + dx + x, a[1] + dy + y
def cost(z):
    x, y = to_px(pts, *z); g = (x >= 0) & (x < w - 1) & (y >= 0) & (y < h - 1)
    if g.mean() < 0.5: return CAP
    return D[y[g].astype(int), x[g].astype(int)].mean() * g.mean() + CAP * (1 - g.mean())
best = (1e9, None)
for mpp in np.arange(4.0, 6.8, 0.2):
    for rot in np.radians(np.arange(-12, 12.1, 2)):
        for dx in range(-120, 121, 20):
            for dy in range(-120, 121, 20):
                c = cost((dx, dy, rot, mpp))
                if c < best[0]: best = (c, (dx, dy, rot, mpp))
print("coarse", round(best[0], 2), best[1][0], best[1][1], round(math.degrees(best[1][2]), 1), round(best[1][3], 2))
z = list(best[1]); cb = best[0]; steps = [6, 6, math.radians(0.6), 0.06]
for _ in range(30):
    imp = False
    for i in range(4):
        for sg in (-1, 1):
            zz = z.copy(); zz[i] += sg * steps[i]; c = cost(zz)
            if c < cb: cb, z, imp = c, zz, True
    if not imp: steps = [s * 0.6 for s in steps]
print("fine", round(cb, 2), "px; m/px", round(z[3], 2), "rotation", round(math.degrees(z[2]), 1))
P0 = np.array([A, A + [1000, 0], A + [0, 1000]])
x, y = to_px(P0, *z); Q = np.c_[x, y]
M = np.stack([(Q[1] - Q[0]) / 1000, (Q[2] - Q[0]) / 1000], 1); t = Q[0] - M @ A
H = np.array([[M[0, 0], M[0, 1], t[0]], [M[1, 0], M[1, 1], t[1]], [0, 0, 1]])
(ROOT / "data/fits").mkdir(exist_ok=True)
(ROOT / "data/fits/ganong.json").write_text(json.dumps({"scene_to_px": H.tolist(), "cost_px": cb, "m_per_px": z[3],
    "how": "bounded similarity search against OSM Lake Utopia and Canal outlines (tools/fit_ganong.py)"}, indent=1))

"""Fit the key map (map 1, a 19th-century county map) to the scene: its three hand-drawn boxes
are matched, corner for corner, to the real footprints of maps 2-4. Writes data/map1_fit.json."""
import sys, json; sys.path.insert(0, 'tools')
import numpy as np
from PIL import Image, ImageDraw
from geo import *
f2 = json.load(open('data/map2_fit.json'))['scene_to_px']; M2 = np.array(f2['m']); T2 = np.array(f2['t'])
def m2_px_to_scene(x, y): return np.linalg.solve(M2, np.array([x, y]) - T2)
def corners(w, h): return [(0, 0), (w, 0), (w, h), (0, h)]
foot = {
 2: [m2_px_to_scene(*c) for c in corners(916, 1160)],
 3: [np.array(ll_to_scene(*map3().px_to_ll(*c))) for c in corners(768, 960)],
 4: [np.array(ll_to_scene(*map4().px_to_ll(*c))) for c in corners(690, 1044)],
}
box = {4: (350, 27, 520, 230), 3: (408, 230, 573, 432), 2: (468, 432, 638, 627)}  # x0,y0,x1,y1 on map 1
src, dst = [], []
for k, (x0, y0, x1, y1) in box.items():
    for p, q in zip(corners(1, 1), foot[k]):
        src.append((x0 + p[0] * (x1 - x0), y0 + p[1] * (y1 - y0))); dst.append(q)
src = np.array(src, float); dst = np.array(dst)
X = np.c_[src, np.ones(len(src))]
coef, *_ = np.linalg.lstsq(X, dst, rcond=None)   # px -> scene, 3x2
res = X @ coef - dst
print('corner residuals m', np.round(np.linalg.norm(res, axis=1)).astype(int).tolist())
print('m/px', np.round(np.linalg.norm(coef[:2], axis=1), 1).tolist())
A = coef[:2].T; t = coef[2]; Ai = np.linalg.inv(A)
json.dump({"px_to_scene": {"m": A.tolist(), "t": t.tolist()}, "how": "affine from the 3 key boxes to the real footprints of maps 2-4"}, open('data/map1_fit.json', 'w'), indent=1)
json.dump({str(k): [list(map(float, c)) for c in v] for k, v in foot.items()}, open('data/footprints.json', 'w'), indent=1)
for name, lon, lat in [("St. George", -66.827, 45.1276), ("Second Falls", -66.846, 45.2327), ("Pennfield Ridge", -66.7051, 45.1177), ("Mount Pleasant", -66.813, 45.4308), ("Beaver Harbour", -66.7427, 45.0732)]:
    print(name, np.round(Ai @ (np.array(ll_to_scene(lon, lat)) - t)).astype(int).tolist())
im = Image.open('source/maps/map1.png').convert('RGB'); dr = ImageDraw.Draw(im)
for k, tg, line in osm_lines(("water", "river")):
    q = (np.array([ll_to_scene(*p) for p in line]) - t) @ Ai.T
    dr.line([tuple(x) for x in q], fill=(255, 0, 0), width=1)
im.save('tmp/ov1.png')

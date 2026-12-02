"""Refine a map's fit against today's shorelines (and optionally roads): truncated chamfer distance
between the map's own drawn edges and OpenStreetMap lines, minimised over an affine or projective
transform from scene metres to map pixels, starting from the control-point fit in georef.py.
Writes data/fits/ID.json, which georef.Fit then uses.

python tools/chamfer.py ID
"""
import sys, json, math, pathlib
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from geo import ROOT, osm_lines, ll_to_scene
import georef

CFG = {
    # granite Map 2: water is pure white; match its outline to OSM coast and lakes
    "granite2": dict(edges="white", kinds=("coast", "water"), min_len=2500, model="projective", cap=40),
    # Ganong's 1921 sketch: black ink lines; match the lake and the Canal only (his river is schematic)
    "ganong": dict(edges="ink", kinds=("water",), min_len=2000, model="affine", cap=60, lat_min=45.150),
}

def edge_image(mid, m):
    im = np.asarray(Image.open(ROOT / "source" / "maps" / m["image"]).convert("RGB")).astype(int)
    h, w = im.shape[:2]
    ok = georef.mask_image(m, (w, h))
    if CFG[mid]["edges"] == "ink":
        edge = (im.mean(2) < 150) & ok
        return edge, ok
    water = (im.min(2) >= 246) & ok
    wi = Image.fromarray((water * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5))
    water = np.asarray(wi) > 0
    edge = water ^ (np.asarray(Image.fromarray((water * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3))) > 0)
    return edge, ok

def dist(edge, cap):
    D = np.full(edge.shape, float(cap)); D[edge] = 0; cur = edge.copy()
    for d in range(1, cap):
        n = cur.copy(); n[1:] |= cur[:-1]; n[:-1] |= cur[1:]; n[:, 1:] |= cur[:, :-1]; n[:, :-1] |= cur[:, 1:]
        D[n & ~cur] = d; cur = n
    return D

def main(mid):
    cfg = CFG[mid]; f = georef.Fit(mid); m = georef.MAPS[mid]
    edge, ok = edge_image(mid, m); h, w = edge.shape
    D = dist(edge, cfg["cap"]); D[~ok] = cfg["cap"]
    pts = []
    for k, t, line in osm_lines(cfg["kinds"]):
        if "lat_min" in cfg: line = [p for p in line if p[1] >= cfg["lat_min"]]
        if len(line) < 2: continue
        sc = np.array([ll_to_scene(*p) for p in line])
        if len(sc) < 2: continue
        L = np.linalg.norm(np.diff(sc, axis=0), axis=1)
        if k == "water" and L.sum() < cfg["min_len"]: continue
        for a, b, l in zip(sc[:-1], sc[1:], L):
            n = max(1, int(l / 60)); pts += [a + (b - a) * i / n for i in range(n)]
    pts = np.array(pts)
    x, y = f.scene_to_px(pts[:, 0], pts[:, 1])
    inside = (x > 0) & (x < w - 1) & (y > 0) & (y < h - 1)
    inside[inside] &= ok[y[inside].astype(int), x[inside].astype(int)]
    pts = pts[inside]; print(mid, "osm points", len(pts))
    # start: least-squares projective scene -> px from the current fit
    c = pts.mean(0); s = pts.std(0).max()
    P = (pts - c) / s
    gx, gy = np.meshgrid(np.linspace(0, w, 12), np.linspace(0, h, 12))
    E, N = f.px_to_scene(gx.ravel(), gy.ravel()); G = (np.c_[E, N] - c) / s
    A = np.c_[G, np.ones(len(G))]
    p0 = np.r_[np.linalg.lstsq(A, gx.ravel(), rcond=None)[0], np.linalg.lstsq(A, gy.ravel(), rcond=None)[0], 0, 0]
    def proj(p, Q):
        den = 1 + p[6] * Q[:, 0] + p[7] * Q[:, 1]
        return (p[0] * Q[:, 0] + p[1] * Q[:, 1] + p[2]) / den, (p[3] * Q[:, 0] + p[4] * Q[:, 1] + p[5]) / den
    def cost(p):
        X, Y = proj(p, P); good = (X >= 0) & (X < w - 1) & (Y >= 0) & (Y < h - 1)
        return D[Y[good].astype(int), X[good].astype(int)].mean() * good.mean() + cfg["cap"] * (1 - good.mean())
    best = cost(p0); p = p0.copy(); print("start cost", round(best, 2))
    nparam = 8 if cfg["model"] == "projective" else 6
    scale = np.r_[np.abs(p0[:2]).max(), np.abs(p0[:2]).max(), 1, np.abs(p0[3:5]).max(), np.abs(p0[3:5]).max(), 1, 0.01, 0.01]
    steps = np.r_[0.01 * scale[:2], 20, 0.01 * scale[3:5], 20, 0.02, 0.02]
    for it in range(40):
        improved = False
        for i in range(nparam):
            for sg in (-1, 1):
                for mult in (4, 2, 1):
                    q = p.copy(); q[i] += sg * steps[i] * mult; cq = cost(q)
                    if cq < best: best, p, improved = cq, q, True; break
        if not improved: steps *= 0.6
        if steps[2] < 0.05: break
    print("final cost", round(best, 2), "px (cap", cfg["cap"], ")")
    # back to a 3x3 on raw scene metres
    Hn = np.array([[p[0], p[1], p[2]], [p[3], p[4], p[5]], [p[6], p[7], 1]])
    T = np.array([[1 / s, 0, -c[0] / s], [0, 1 / s, -c[1] / s], [0, 0, 1]])
    H = Hn @ T
    out = ROOT / "data" / "fits"; out.mkdir(parents=True, exist_ok=True)
    (out / f"{mid}.json").write_text(json.dumps({"scene_to_px": H.tolist(), "cost_px": best, "osm_points": len(pts),
        "how": f"control-point fit refined by truncated chamfer against OSM {', '.join(cfg['kinds'])} ({cfg['model']})"}, indent=1))

if __name__ == "__main__": main(sys.argv[1])

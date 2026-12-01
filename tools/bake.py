"""Bake everything the 3D viewer needs into web/data/.

  terrain.bin   Int16 elevation in decimetres, row-major from the NORTH-west corner
  base.jpg      hillshade + hypsometric tint + water (OSM lakes/rivers, sea from the DEM)
  maps/mapN.png the article's maps, unchanged
  scene.json    bounds, grid, per-map affine (scene metres -> map pixel), sites, settlements,
                landmarks, modern roads, source notes

Scene frame: WGS84 / UTM 19N metres (EPSG:32619).
Run:  python tools/bake.py
"""
import sys, json, math, shutil, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from geo import *
from sites_px import SITES
import article

OUT = ROOT / "web" / "data"; (OUT / "maps").mkdir(parents=True, exist_ok=True)
E0, E1, N0 = 660500.0, 681500.0, 4995500.0
TEX_W, TEX_H = 2000, 4096
RES = (E1 - E0) / TEX_W                    # 10.5 m per base-texture pixel
N1 = N0 + TEX_H * RES
GRID = 4                                   # terrain vertex every 4 texture px (42 m)
GW, GH = TEX_W // GRID + 1, TEX_H // GRID + 1

# ---------- elevation: AWS Terrain Tiles (Terrarium, z12)
Z = 12; TD = ROOT / "data/raw/terrarium"
def merc_px(lon, lat):
    n = 2 ** Z * 256
    return (lon + 180) / 360 * n, (1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2 * n
files = sorted(TD.glob("12_*.png"))
xs = [int(f.stem.split("_")[1]) for f in files]; ys = [int(f.stem.split("_")[2]) for f in files]
tx0, ty0 = min(xs), min(ys)
mos = np.zeros(((max(ys) - ty0 + 1) * 256, (max(xs) - tx0 + 1) * 256), np.float32)
for f, x, y in zip(files, xs, ys):
    a = np.asarray(Image.open(f).convert("RGB")).astype(np.float32)
    mos[(y - ty0) * 256:(y - ty0 + 1) * 256, (x - tx0) * 256:(x - tx0 + 1) * 256] = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
def elev_at(E, N):
    lon, lat = scene_to_ll(E, N); px, py = merc_px(np.asarray(lon), np.asarray(lat))
    px = px - tx0 * 256 - 0.5; py = py - ty0 * 256 - 0.5
    x0 = np.clip(np.floor(px).astype(int), 0, mos.shape[1] - 2); y0 = np.clip(np.floor(py).astype(int), 0, mos.shape[0] - 2)
    fx = np.clip(px - x0, 0, 1); fy = np.clip(py - y0, 0, 1)
    return (mos[y0, x0] * (1 - fx) * (1 - fy) + mos[y0, x0 + 1] * fx * (1 - fy) + mos[y0 + 1, x0] * (1 - fx) * fy + mos[y0 + 1, x0 + 1] * fx * fy)

# terrain grid (row 0 = north)
gE = E0 + np.arange(GW) * (E1 - E0) / (GW - 1)
gN = N1 - np.arange(GH) * (N1 - N0) / (GH - 1)
GE, GN = np.meshgrid(gE, gN)
H = elev_at(GE.ravel(), GN.ravel()).reshape(GH, GW)
np.clip(np.round(H * 10), -32000, 32000).astype("<i2").tofile(OUT / "terrain.bin")
print("terrain", GW, "x", GH, "elev", round(float(H.min()), 1), "..", round(float(H.max()), 1))

# ---------- base texture
tE = E0 + (np.arange(TEX_W) + 0.5) * RES; tN = N1 - (np.arange(TEX_H) + 0.5) * RES
TE, TN = np.meshgrid(tE, tN)
HT = elev_at(TE.ravel(), TN.ravel()).reshape(TEX_H, TEX_W)
gy, gx = np.gradient(HT, RES)
az, alt = math.radians(315), math.radians(40)
slope = np.arctan(np.hypot(gx, gy) * 1.6); aspect = np.arctan2(-gx, gy)
shade = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
shade = np.clip(shade, 0, 1)
stops = [(-5, (196, 214, 170)), (20, (200, 214, 168)), (80, (184, 204, 150)), (150, (170, 186, 132)), (250, (176, 168, 128)), (350, (196, 180, 150)), (450, (224, 214, 196))]
def tint(h):
    out = np.zeros(h.shape + (3,))
    for (h0, c0), (h1, c1) in zip(stops[:-1], stops[1:]):
        m = (h >= h0) & (h < h1) if h1 != stops[-1][0] else (h >= h0)
        t = ((h - h0) / (h1 - h0))[..., None]
        out[m] = (np.array(c0) * (1 - t) + np.array(c1) * t)[m]
    out[h < stops[0][0]] = stops[0][1]
    return out
rgb = tint(HT) * (0.55 + 0.6 * shade)[..., None]
# water
def to_tex(E, N): return (np.asarray(E) - E0) / RES, (N1 - np.asarray(N)) / RES
wmask = Image.new("L", (TEX_W, TEX_H), 0); wd = ImageDraw.Draw(wmask)
rivers = Image.new("L", (TEX_W, TEX_H), 0); rd = ImageDraw.Draw(rivers)
d = json.loads((ROOT / "data/raw/osm.json").read_text(encoding="utf-8"))
nodes = {e["id"]: (e["lon"], e["lat"]) for e in d["elements"] if e["type"] == "node"}
ways = {e["id"]: e for e in d["elements"] if e["type"] == "way"}
def way_tex(w):
    pts = [nodes[r] for r in w["nodes"] if r in nodes]
    if len(pts) < 2: return None
    sc = np.array([ll_to_scene(*p) for p in pts]); x, y = to_tex(sc[:, 0], sc[:, 1])
    return list(zip(x.tolist(), y.tolist()))
def rings(member_ids):
    """Join relation member ways into closed rings by matching end nodes."""
    segs = [list(ways[i]["nodes"]) for i in member_ids if i in ways]
    out = []
    while segs:
        ring = segs.pop(0)
        changed = True
        while ring[0] != ring[-1] and changed:
            changed = False
            for i, s in enumerate(segs):
                if s[0] == ring[-1]: ring += s[1:]
                elif s[-1] == ring[-1]: ring += s[::-1][1:]
                elif s[-1] == ring[0]: ring = s[:-1] + ring
                elif s[0] == ring[0]: ring = s[::-1][:-1] + ring
                else: continue
                segs.pop(i); changed = True; break
        out.append(ring)
    return out
inner_rings = []
for e in d["elements"]:
    t = e.get("tags", {})
    if e["type"] == "relation" and (t.get("natural") == "water" or t.get("waterway") == "riverbank"):
        for role in ("outer", "inner"):
            for r in rings([m["ref"] for m in e["members"] if m["type"] == "way" and m.get("role", "outer") == role]):
                p = way_tex({"nodes": r})
                if p and len(p) > 2: (wd.polygon(p, fill=255) if role == "outer" else inner_rings.append(p))
    elif e["type"] == "way" and (t.get("natural") == "water" or t.get("waterway") == "riverbank") and e["nodes"][0] == e["nodes"][-1]:
        p = way_tex(e)
        if p and len(p) > 2: wd.polygon(p, fill=255)
for p in inner_rings: wd.polygon(p, fill=0)
for e in ways.values():
    t = e.get("tags", {})
    if t.get("waterway") in ("river", "stream", "canal"):
        p = way_tex(e)
        if p: rd.line(p, fill=255, width=3 if t["waterway"] == "river" else 1)
water = (np.asarray(wmask) > 0) | (HT <= 0.2) | (np.asarray(rivers) > 0)
wcol = np.array([120, 160, 190]); deep = np.clip(-HT / 30, 0, 1)[..., None]
rgb = np.where(water[..., None], wcol * (1 - 0.35 * deep), rgb)
edge = np.asarray(Image.fromarray((water * 255).astype(np.uint8)).filter(ImageFilter.FIND_EDGES)) > 0
rgb[edge] = rgb[edge] * 0.75
Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(OUT / "base.jpg", quality=88)
print("base texture", TEX_W, "x", TEX_H, "@", RES, "m/px")

# ---------- map transforms (scene metres -> map pixel), fitted as exact-enough affines
def fit_affine(f_px, w, h):
    """f_px(E, N) -> (x, y) for points over the map's footprint; returns 2x3 [[a,b,c],[d,e,f]]."""
    us, vs = np.meshgrid(np.linspace(0, w, 9), np.linspace(0, h, 9))
    src, dst = [], []
    for x, y in zip(us.ravel(), vs.ravel()):
        src.append(f_px("inv", x, y)); dst.append((x, y))
    src = np.array(src); dst = np.array(dst)
    X = np.c_[src, np.ones(len(src))]
    coef, *_ = np.linalg.lstsq(X, dst, rcond=None)
    err = np.abs(X @ coef - dst).max()
    return coef.T.tolist(), float(err)
g3, g4 = map3(), map4()
m2 = json.load(open(ROOT / "data/map2_fit.json"))["scene_to_px"]; M2, T2 = np.array(m2["m"]), np.array(m2["t"])
m1 = json.load(open(ROOT / "data/map1_fit.json"))["px_to_scene"]; M1, T1 = np.array(m1["m"]), np.array(m1["t"])
def map_px_to_scene(n, x, y):
    if n == 1: return M1 @ [x, y] + T1
    if n == 2: return np.linalg.solve(M2, np.array([x, y]) - T2)
    g = g3 if n == 3 else g4
    return np.array(ll_to_scene(*g.px_to_ll(x, y)))
sizes = {1: (840, 856), 2: (916, 1160), 3: (768, 960), 4: (690, 1044)}
maps = {}
for n, (w, h) in sizes.items():
    aff, err = fit_affine(lambda _, x, y, n=n: map_px_to_scene(n, x, y), w, h)
    shutil.copy(ROOT / f"source/maps/map{n}.png", OUT / f"maps/map{n}.png")
    maps[n] = {"file": f"maps/map{n}.png", "w": w, "h": h, "affine": aff, "fit_error_px": round(err, 3)}
    print("map", n, "affine max error px", round(err, 3))
maps[1]["accuracy"] = "approximate: fitted from the three hand-drawn key boxes (off by roughly 0.3-3 km)"
maps[2]["accuracy"] = "fitted to modern lakes and roads (about +/-50 m)"
maps[3]["accuracy"] = maps[4]["accuracy"] = "from the printed 1 km UTM grid, NAD27 -> NAD83 by the NTv2 grid shift (about +/-30 m)"

# ---------- sites
def elev1(E, N): return float(elev_at(np.array([E]), np.array([N]))[0])
sites = []
for m, k, lab, x, y in SITES:
    E, N = map_px_to_scene(m, x, y); lon, lat = scene_to_ll(E, N)
    kind, name, note = article.SETTLEMENTS[k]["sites"][lab]
    sites.append({"set": k, "label": lab, "map": m, "px": [x, y], "E": round(float(E), 1), "N": round(float(N), 1),
                  "lat": round(lat, 6), "lon": round(lon, 6), "z": round(elev1(E, N), 1), "kind": kind, "name": name, "note": note})
missing = [(k, l) for k, s in article.SETTLEMENTS.items() for l in s["sites"] if not any(x["set"] == k and x["label"] == l for x in sites)]
assert not missing, missing
landmarks = []
for name, kind, where, note in article.LANDMARKS:
    if len(where) == 3: E, N = map_px_to_scene(where[0], where[1], where[2])
    else: E, N = ll_to_scene(*where)
    landmarks.append({"name": name, "kind": kind, "E": round(float(E), 1), "N": round(float(N), 1), "z": round(elev1(E, N), 1), "note": note})

# ---------- modern roads (OSM), densified so they can be draped
MAIN = {"primary": 1, "secondary": 1, "tertiary": 2, "unclassified": 2, "residential": 3, "trunk": 1}
roads = []
for e in ways.values():
    t = e.get("tags", {})
    if t.get("highway") not in MAIN: continue
    sc = np.array([ll_to_scene(*nodes[r]) for r in e["nodes"] if r in nodes])
    if len(sc) < 2: continue
    if not ((sc[:, 0] > E0) & (sc[:, 0] < E1) & (sc[:, 1] > N0) & (sc[:, 1] < N1)).any(): continue
    pts = [sc[0]]
    for a, b in zip(sc[:-1], sc[1:]):
        n = max(1, int(np.linalg.norm(b - a) / 60))
        pts += [a + (b - a) * i / n for i in range(1, n + 1)]
    pts = np.array(pts); z = elev_at(pts[:, 0], pts[:, 1])
    roads.append({"c": MAIN[t["highway"]], "name": t.get("name", ""), "p": np.round(np.c_[pts - [E0, N0], z], 1).ravel().tolist()})

# ---------- satellite tiles (Web Mercator): quadratic from scene offset (km from centre) to
# z16 mercator pixels relative to the centre's z16 pixel. Max error about 0.1 px (15 cm).
Ec, Nc = (E0 + E1) / 2, (N0 + N1) / 2
def merc16(lon, lat):
    n = 256 * 2 ** 16
    return (np.asarray(lon) + 180) / 360 * n, (1 - np.arcsinh(np.tan(np.radians(np.asarray(lat)))) / np.pi) / 2 * n
m0 = np.array(merc16(*scene_to_ll(Ec, Nc)), dtype=float)
g = np.linspace(-1.1, 1.1, 25)
DX, DY = np.meshgrid(g * (E1 - E0) / 2000, g * (N1 - N0) / 2000); DX, DY = DX.ravel(), DY.ravel()
lo, la = scene_to_ll(Ec + DX * 1000, Nc + DY * 1000); MX, MY = merc16(lo, la)
TERMS = [(0, 0), (1, 0), (0, 1), (2, 0), (1, 1), (0, 2)]          # dx^i * dy^j
Aq = np.stack([DX ** i * DY ** j for i, j in TERMS], 1)
cx, *_ = np.linalg.lstsq(Aq, MX - m0[0], rcond=None); cy, *_ = np.linalg.lstsq(Aq, MY - m0[1], rcond=None)
sat_err = float(max(np.abs(Aq @ cx - (MX - m0[0])).max(), np.abs(Aq @ cy - (MY - m0[1])).max()))
print("satellite fit max error z16 px", round(sat_err, 3))
sat = {"z": 16, "m0": m0.tolist(), "terms": "1, dx, dy, dx^2, dx*dy, dy^2 (dx, dy in km east/north of the scene centre)",
       "cx": cx.tolist(), "cy": cy.tolist(), "max_error_px": round(sat_err, 3)}

scene = {
    "frame": "WGS84 / UTM zone 19N (EPSG:32619), metres",
    "sat": sat,
    "bounds": [E0, N0, E1, N1], "grid": [GW, GH], "base_res_m": RES,
    "maps": maps, "sites": sites, "landmarks": landmarks, "roads": roads,
    "settlements": {k: {kk: vv for kk, vv in v.items() if kk != "sites"} for k, v in article.SETTLEMENTS.items()},
    "source": article.SOURCE,
    "data_credits": ["Elevation: AWS Terrain Tiles (Mapzen Terrarium; NRCan CDEM and others)", "Lakes, rivers, modern roads: (c) OpenStreetMap contributors, ODbL"],
}
(OUT / "scene.json").write_text(json.dumps(scene, separators=(",", ":")), encoding="utf-8")
print("sites", len(sites), "landmarks", len(landmarks), "roads", len(roads), "scene.json KB", (OUT / "scene.json").stat().st_size // 1024)

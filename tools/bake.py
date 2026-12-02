"""Bake everything the 3D viewer needs into web/data/.

  terrain.bin   Int16 elevation in decimetres, row-major from the NORTH-west corner
  base.jpg      hillshade + hypsometric tint + water (OSM lakes/rivers, sea from the DEM)
  maps/*        every map image, cropped to its map area, with transparency outside it
  scene.json    bounds, grid, satellite fit, modern roads, data credits
  modules.json  the datasets: each with its maps (and how each drapes on the ground),
                groups, places and dated events

Scene frame: WGS84 / UTM 19N metres (EPSG:32619).
Run:  python tools/bake.py        (python tools/georef.py prepare first, for the new maps)
"""
import sys, json, math, shutil, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from geo import *
from sites_px import SITES
import article, granite, georef

OUT = ROOT / "web" / "data"; (OUT / "maps").mkdir(parents=True, exist_ok=True)
# the St. George History area: the 1984 article, granite Map 2 (west to St. Stephen) and the
# Crown grant sheets 162 and 166 (south to Campobello)
E0, E1, N0 = 624000.0, 688000.0, 4964000.0
TEX_W, TEX_H = 4096, 4768
RES = (E1 - E0) / TEX_W                    # 15.625 m per base-texture pixel
N1 = N0 + TEX_H * RES                      # 5038500
GRID = 4                                   # terrain vertex every 4 texture px (62.5 m)
GW, GH = TEX_W // GRID + 1, TEX_H // GRID + 1
Ec, Nc = (E0 + E1) / 2, (N0 + N1) / 2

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
SEA_FLOOR = -4.0     # the sea is drawn nearly flat: deep water would read as pits in the slab

# terrain grid (row 0 = north)
gE = E0 + np.arange(GW) * (E1 - E0) / (GW - 1)
gN = N1 - np.arange(GH) * (N1 - N0) / (GH - 1)
GE, GN = np.meshgrid(gE, gN)
H = np.maximum(elev_at(GE.ravel(), GN.ravel()).reshape(GH, GW), SEA_FLOOR)
np.clip(np.round(H * 10), -32000, 32000).astype("<i2").tofile(OUT / "terrain.bin")
print("terrain", GW, "x", GH, "elev", round(float(H.min()), 1), "..", round(float(H.max()), 1))

# ---------- base texture
tE = E0 + (np.arange(TEX_W) + 0.5) * RES; tN = N1 - (np.arange(TEX_H) + 0.5) * RES
TE, TN = np.meshgrid(tE, tN)
HT = elev_at(TE.ravel(), TN.ravel()).reshape(TEX_H, TEX_W)
HS = np.maximum(HT, SEA_FLOOR)
gy, gx = np.gradient(HS, RES)
az, alt = math.radians(315), math.radians(40)
slope = np.arctan(np.hypot(gx, gy) * 1.6); aspect = np.arctan2(-gx, gy)
shade = np.clip(np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect), 0, 1)
stops = [(-5, (196, 214, 170)), (20, (200, 214, 168)), (80, (184, 204, 150)), (150, (170, 186, 132)), (250, (176, 168, 128)), (350, (196, 180, 150)), (450, (224, 214, 196))]
def tint(h):
    out = np.zeros(h.shape + (3,))
    for (h0, c0), (h1, c1) in zip(stops[:-1], stops[1:]):
        m = (h >= h0) & (h < h1) if h1 != stops[-1][0] else (h >= h0)
        t = ((h - h0) / (h1 - h0))[..., None]
        out[m] = (np.array(c0) * (1 - t) + np.array(c1) * t)[m]
    out[h < stops[0][0]] = stops[0][1]
    return out
rgb = tint(HS) * (0.55 + 0.6 * shade)[..., None]
def to_tex(E, N): return (np.asarray(E) - E0) / RES, (N1 - np.asarray(N)) / RES
wmask = Image.new("L", (TEX_W, TEX_H), 0); wd = ImageDraw.Draw(wmask)
rivers = Image.new("L", (TEX_W, TEX_H), 0); rd = ImageDraw.Draw(rivers)
d = json.loads((ROOT / "data/raw/osm.json").read_text(encoding="utf-8"))
nodes = {e["id"]: (e["lon"], e["lat"]) for e in d["elements"] if e["type"] == "node"}
ways = {e["id"]: e for e in d["elements"] if e["type"] == "way"}
def way_tex(w):
    pts = [nodes[r] for r in w["nodes"] if r in nodes]
    if len(pts) < 2: return None
    sc = np.array(ll_to_scene(*np.array(pts).T)).T; x, y = to_tex(sc[:, 0], sc[:, 1])
    return list(zip(x.tolist(), y.tolist()))
def rings(member_ids):
    """Join relation member ways into closed rings by matching end nodes."""
    segs = [list(ways[i]["nodes"]) for i in member_ids if i in ways]
    out = []
    while segs:
        ring = segs.pop(0); changed = True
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
        if p: rd.line(p, fill=255, width=2 if t["waterway"] == "river" else 1)
water = (np.asarray(wmask) > 0) | (HT <= 0.2) | (np.asarray(rivers) > 0)
wcol = np.array([120, 160, 190]); deep = np.clip(-HT / 30, 0, 1)[..., None]
rgb = np.where(water[..., None], wcol * (1 - 0.35 * deep), rgb)
edge = np.asarray(Image.fromarray((water * 255).astype(np.uint8)).filter(ImageFilter.FIND_EDGES)) > 0
rgb[edge] = rgb[edge] * 0.75
Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(OUT / "base.jpg", quality=86)
print("base texture", TEX_W, "x", TEX_H, "@", RES, "m/px")
def elev1(E, N): return float(elev_at(np.array([E]), np.array([N]))[0])

# ---------- how a map drapes: cubic polynomial, scene metres -> image uv
TERMS = [(0, 0), (1, 0), (0, 1), (2, 0), (1, 1), (0, 2), (3, 0), (2, 1), (1, 2), (0, 3)]
def drape(px_to_scene, w, h, valid=None, n=48):
    """Fit uv = poly((E-Em)*k, (N-Nm)*k) from samples of the map's own px -> scene mapping."""
    gx, gy = np.meshgrid(np.linspace(0, w, n), np.linspace(0, h, n)); gx, gy = gx.ravel(), gy.ravel()
    if valid is not None:
        keep = valid(gx, gy); gx, gy = gx[keep], gy[keep]
    E, N = px_to_scene(gx, gy); E, N = np.asarray(E, float), np.asarray(N, float)
    Em, Nm = E.mean(), N.mean(); k = 1 / max(E.max() - E.min(), N.max() - N.min()) * 2
    dx, dy = (E - Em) * k, (N - Nm) * k
    A = np.stack([dx ** i * dy ** j for i, j in TERMS], 1)
    cu, *_ = np.linalg.lstsq(A, gx / w, rcond=None); cv, *_ = np.linalg.lstsq(A, gy / h, rcond=None)
    err = float(max(np.abs(A @ cu * w - gx).max(), np.abs(A @ cv * h - gy).max()))
    poly = {"o": [round(Em - Ec, 3), round(Nm - Nc, 3), k], "u": cu.tolist(), "v": cv.tolist()}
    foot = [[round(float(E.min()), 1), round(float(N.min()), 1)], [round(float(E.max()), 1), round(float(N.max()), 1)]]
    return poly, err, foot

def web_image(src, dst, mask=None, crop=None, pad=3, quality=86):
    """Crop, cut transparency outside the map, add a transparent border (it draws the outline)."""
    im = Image.open(src).convert("RGBA")
    if mask is not None:
        a = Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)); im.putalpha(a)
    if crop: im = im.crop(crop)
    out = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (255, 255, 255, 0)); out.paste(im, (pad, pad))
    if dst.suffix == ".webp": out.save(dst, quality=quality, method=6)
    else: out.save(dst, optimize=True)
    return out.size

# ---------- the 1984 article (module "settlements")
g3, g4 = map3(), map4()
m2 = json.load(open(ROOT / "data/map2_fit.json"))["scene_to_px"]; M2, T2 = np.array(m2["m"]), np.array(m2["t"])
m1 = json.load(open(ROOT / "data/map1_fit.json"))["px_to_scene"]; M1, T1 = np.array(m1["m"]), np.array(m1["t"])
def map_px_to_scene(n, x, y):
    if n == 1: return M1 @ [x, y] + T1
    if n == 2: return np.linalg.solve(M2, np.array([x, y]) - T2)
    g = g3 if n == 3 else g4
    return np.array(ll_to_scene(*g.px_to_ll(x, y)))
def vec_old(n):
    def f(xs, ys):
        out = np.array([map_px_to_scene(n, x, y) for x, y in zip(xs, ys)]); return out[:, 0], out[:, 1]
    return f
PAD = 3
OLD = {1: ("Key map (19th-century county map)", 1870, "c. 1870s", "approximate: fitted from the three hand-drawn key boxes (off by roughly 0.3-3 km)"),
       2: ("Map 2: Upper L'Etang and Spear's Mill", 1972, "NTS sheets used in 1972-84", "fitted to modern lakes and roads (about +/-50 m)"),
       3: ("Map 3: Red Rock and Lee Settlement", 1972, "NTS sheets used in 1972-84", "from the printed 1 km UTM grid, NAD27 -> NAD83 by the NTv2 grid shift (about +/-30 m)"),
       4: ("Map 4: River Road and Pisk", 1972, "NTS sheets used in 1972-84", "from the printed 1 km UTM grid, NAD27 -> NAD83 by the NTv2 grid shift (about +/-30 m)")}
sizes = {1: (840, 856), 2: (916, 1160), 3: (768, 960), 4: (690, 1044)}
set_maps = []
for n, (w, h) in sizes.items():
    poly, err, foot = drape(vec_old(n), w, h, n=24)
    poly["u"] = [c * w / (w + 2 * PAD) for c in poly["u"]]; poly["u"][0] += PAD / (w + 2 * PAD)
    poly["v"] = [c * h / (h + 2 * PAD) for c in poly["v"]]; poly["v"][0] += PAD / (h + 2 * PAD)
    W, Hh = web_image(ROOT / f"source/maps/map{n}.png", OUT / f"maps/settlements-map{n}.png", pad=PAD)
    title, year, ylabel, acc = OLD[n]
    set_maps.append({"id": f"settlements-map{n}", "n": n, "title": title, "year": year, "yearLabel": ylabel, "file": f"maps/settlements-map{n}.png",
                     "w": W, "h": Hh, "pad": PAD, "poly": poly, "foot": foot, "kind": "bw", "style": "ink", "on": n != 1, "accuracy": acc, "fitErrorPx": round(err, 2)})
    print("settlements map", n, "drape error px", round(err, 2))
sites = []
for m, k, lab, x, y in SITES:
    E, N = map_px_to_scene(m, x, y); lon, lat = scene_to_ll(E, N)
    kind, name, note = article.SETTLEMENTS[k]["sites"][lab]
    sites.append({"id": f"{k}:{lab}", "group": k, "label": lab, "map": f"settlements-map{m}", "px": [x + PAD, y + PAD], "E": round(float(E), 1), "N": round(float(N), 1),
                  "lat": round(lat, 6), "lon": round(lon, 6), "z": round(elev1(E, N), 1), "kind": kind, "name": name, "note": note})
landmarks = []
for name, kind, where, note in article.LANDMARKS:
    if len(where) == 3: E, N = map_px_to_scene(where[0], where[1], where[2])
    else: E, N = ll_to_scene(*where)
    landmarks.append({"name": name, "kind": kind, "E": round(float(E), 1), "N": round(float(N), 1), "z": round(elev1(E, N), 1), "note": note})
def where_of(feats, groups_key, ref):
    if ref is None: return {}
    f = next((s for s in feats if s["id"] == ref), None)
    if f: return {"at": f["id"]}
    return {"group": ref}
set_events = [dict(year=y, title=t, note=n, **where_of(sites, "group", w)) for y, t, n, w in article.EVENTS]
for s in sites:      # a place with a dated event carries that year
    ys = [e["year"] for e in set_events if e.get("at") == s["id"]]
    if ys: s["years"] = [[min(ys), max(ys)]]
settlements = {
    "id": "settlements", "title": "Abandoned Settlements", "era": "1781-1984", "color": "#c0392b",
    "blurb": "Seven farming and mill settlements north and east of St. George that people left behind, from Llewellyn Spinney and Anita (Spinney) Grearson's 1984 article.",
    "source": {**{k: v for k, v in article.SOURCE.items()}},
    "maps": set_maps, "groupLabel": "Seven settlements, south to north",
    "order": ["letang", "spear", "bonny", "redrock", "lee", "riverroad", "pisk"],
    "groups": {k: {kk: vv for kk, vv in v.items() if kk != "sites"} for k, v in article.SETTLEMENTS.items()},
    "features": sites, "landmarks": landmarks, "events": set_events,
    "kinds": {"homestead": "Homestead", "school": "School", "wharf": "Wharf", "cemetery": "Cemetery", "mill": "Sawmill", "boarding": "Boarding house",
              "landmark": "Landmark", "industry": "Blacksmith shop", "blockhouse": "Army blockhouse", "cellar": "Cellar hole"},
}

# ---------- georef maps (granite + grants)
def bake_georef(mid, out_name, title, year, ylabel, kind, style, on, credit):
    f = georef.Fit(mid); m = f.m
    src = ROOT / "source" / "maps" / m["image"]
    w, h = Image.open(src).size
    mask = georef.mask_image(m, (w, h))
    if m["model"] == "tps":
        return bake_rectified(f, m, src, mask, out_name, title, year, ylabel, kind, style, on, credit)
    ys, xs = np.nonzero(mask); crop = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
    cw, ch = crop[2] - crop[0], crop[3] - crop[1]
    def p2s(x, y): return f.px_to_scene(np.asarray(x) + crop[0], np.asarray(y) + crop[1])
    small = Image.fromarray((mask * 255).astype(np.uint8)).resize((max(1, w // 8), max(1, h // 8)), Image.BOX)
    near = np.asarray(small.filter(ImageFilter.MaxFilter(5))) > 0          # the map area plus ~16 px
    def valid(x, y):
        xi = np.clip(((x + crop[0]) // 8).astype(int), 0, near.shape[1] - 1); yi = np.clip(((y + crop[1]) // 8).astype(int), 0, near.shape[0] - 1)
        return near[yi, xi]
    poly, err, foot = drape(p2s, cw, ch, valid=valid)
    poly["u"] = [c * cw / (cw + 2 * PAD) for c in poly["u"]]; poly["u"][0] += PAD / (cw + 2 * PAD)
    poly["v"] = [c * ch / (ch + 2 * PAD) for c in poly["v"]]; poly["v"][0] += PAD / (ch + 2 * PAD)
    W, Hh = web_image(src, OUT / "maps" / out_name, mask=mask, crop=crop, pad=PAD)
    print(mid, out_name, W, "x", Hh, "drape error px", round(err, 2))
    to_img = lambda x, y: [round(x - crop[0] + PAD, 1), round(y - crop[1] + PAD, 1)]
    return {"id": mid, "title": title, "year": year, "yearLabel": ylabel, "file": "maps/" + out_name, "w": W, "h": Hh, "poly": poly, "foot": foot,
            "kind": kind, "style": style, "on": on, "accuracy": m["accuracy"], "fitErrorPx": round(err, 2), "credit": credit}, f, to_img

def bake_rectified(f, m, src, mask, out_name, title, year, ylabel, kind, style, on, credit, mpp=2.0):
    """A sketch map warped by a thin-plate spline: resample it onto a north-up grid in scene metres,
    so the drape is a plain affine. Feature pixels are carried through the same warp."""
    im = np.asarray(Image.open(src).convert("RGB")).astype(np.float32); h, w = mask.shape
    ys, xs = np.nonzero(mask[::4, ::4]); xs, ys = xs * 4, ys * 4
    E, N = f.px_to_scene(xs.astype(float), ys.astype(float))
    e0, e1, n0, n1 = E.min() - 50, E.max() + 50, N.min() - 50, N.max() + 50
    W, Hh = int((e1 - e0) / mpp), int((n1 - n0) / mpp)
    oe, on_ = np.meshgrid(e0 + (np.arange(W) + 0.5) * mpp, n1 - (np.arange(Hh) + 0.5) * mpp)
    px, py = f.scene_to_px(oe.ravel(), on_.ravel()); px, py = np.asarray(px).reshape(Hh, W), np.asarray(py).reshape(Hh, W)
    x0 = np.clip(np.floor(px).astype(int), 0, w - 2); y0 = np.clip(np.floor(py).astype(int), 0, h - 2)
    fx = np.clip(px - x0, 0, 1)[..., None]; fy = np.clip(py - y0, 0, 1)[..., None]
    rgb = (im[y0, x0] * (1 - fx) * (1 - fy) + im[y0, x0 + 1] * fx * (1 - fy) + im[y0 + 1, x0] * (1 - fx) * fy + im[y0 + 1, x0 + 1] * fx * fy)
    inside = (px >= 0) & (px <= w - 1) & (py >= 0) & (py <= h - 1)
    inside &= mask[np.clip(np.round(py).astype(int), 0, h - 1), np.clip(np.round(px).astype(int), 0, w - 1)]
    tmp = ROOT / "tmp" / ("rect_" + out_name.replace(".webp", ".png")); tmp.parent.mkdir(exist_ok=True)
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(tmp)
    WW, HH = web_image(tmp, OUT / "maps" / out_name, mask=inside, pad=PAD)
    def p2s(x, y): return e0 + np.asarray(x) * mpp, n1 - np.asarray(y) * mpp
    poly, err, foot = drape(p2s, W, Hh, n=8)
    poly["u"] = [c * W / WW for c in poly["u"]]; poly["u"][0] += PAD / WW
    poly["v"] = [c * Hh / HH for c in poly["v"]]; poly["v"][0] += PAD / HH
    print(f.id, out_name, WW, "x", HH, "rectified at", mpp, "m/px; drape error px", round(err, 2))
    def to_img(x, y):
        E, N = f.px_to_scene(np.array([x], float), np.array([y], float))
        return [round(float((E[0] - e0) / mpp) + PAD, 1), round(float((n1 - N[0]) / mpp) + PAD, 1)]
    return {"id": f.id, "title": title, "year": year, "yearLabel": ylabel, "file": "maps/" + out_name, "w": WW, "h": HH, "poly": poly, "foot": foot,
            "kind": kind, "style": style, "on": on, "accuracy": m["accuracy"], "fitErrorPx": round(err, 2), "credit": credit,
            "warped": "a sketch map, warped through its control points (thin-plate spline) and redrawn north-up"}, f, to_img

GCREDIT = "Gwen Martin, The Granite Industry of Southwestern New Brunswick (NB Energy and Mines, 2013)"
g2, f2, i2 = bake_georef("granite2", "granite-map2.webp", "Map 2: Quarries of the greater St. George district", 2013, "drawn 2013; quarries 1868-1962", "colour", "multiply", True, GCREDIT)
g3m, f3, i3 = bake_georef("granite3", "granite-map3.webp", "Map 3: Quarries around Lake Utopia", 2013, "drawn 2013; quarries 1872-1953", "colour", "multiply", True, GCREDIT)
g4m, f4, i4 = bake_georef("granite4", "granite-map4.webp", "Map 4: Granite sheds in St. George", 2013, "drawn 2013; sheds 1874-1953", "colour", "normal", True, GCREDIT)
pt_scene = {2: (f2, georef.G2_FRAME, i2, "granite2"), 3: (f3, georef.G3_FRAME, i3, "granite3"), 4: (f4, georef.G4_FRAME, i4, "granite4")}
def gfeat(fid, group, label, name, kind, mapn, pt, years, note):
    f, frame, toimg, mid = pt_scene[mapn]
    x, y = georef.pdf_px(frame, pt)
    E, N = f.px_to_scene(np.array([x]), np.array([y])); E, N = float(E[0]), float(N[0]); lon, lat = scene_to_ll(E, N)
    return {"id": fid, "group": group, "label": label, "name": name, "kind": kind, "map": mid, "px": toimg(x, y), "E": round(E, 1), "N": round(N, 1),
            "lat": round(lat, 6), "lon": round(lon, 6), "z": round(elev1(E, N), 1), "years": years, "note": note}
gfeats = []
for q, (co, name, years, note) in granite.QUARRIES.items():
    mapn, pt = (3, granite.MAP3_PT[q]) if q in granite.MAP3_PT else (2, granite.MAP2_PT[q])
    gfeats.append(gfeat(f"q{q}", co, str(q), name, "quarry", mapn, pt, years, note))
for s, (co, name, years, note) in granite.SHEDS.items():
    gfeats.append(gfeat(f"shed:{s}", co, f"S{s}", name, "shed", 4, granite.MAP4_PT[s], years, note))
for oid, co, name, kind, mapn, pt, years, note in granite.OTHER:
    gfeats.append(gfeat(oid, co, oid, name, kind, mapn, pt, years, note))
def gat(ref):
    if ref is None: return {}
    return {"at": f"q{ref}" if isinstance(ref, int) else ref}
granite_mod = {
    "id": "granite", "title": "Granite Industry", "era": "1868-1962", "color": "#d35400",
    "blurb": "The red and black granite quarries and polishing sheds that made St. George \"Granite Town\", from Gwen Martin's 2013 history and Dr. Wright's 1934 survey.",
    "source": granite.SOURCE, "maps": [g2, g3m, g4m], "groupLabel": "Companies",
    "order": list(granite.COMPANIES), "groups": granite.COMPANIES, "features": gfeats, "landmarks": [],
    "events": [dict(year=y, title=t, note=n, **gat(a)) for y, t, n, a in granite.EVENTS],
    "kinds": {"quarry": "Quarry", "shed": "Granite shed", "wharf": "Wharf", "store": "Company store"},
}

GRCREDIT = "Crown land grant reference plans, New Brunswick Department of Lands & Mines, Fredericton"
gr162, _, _ = bake_georef("grant162", "grant-162.webp", "No. 162: Parishes of St. George and Pennfield", 1955, "base c. 1950s, notes added later", "colour", "normal", True, GRCREDIT)
gr166, _, _ = bake_georef("grant166", "grant-166.webp", "No. 166: West Isles, Campobello and the Pennfield coast", 1955, "base c. 1950s, notes added later", "colour", "normal", True, GRCREDIT)
gr166w, _, _ = bake_georef("grant166w", "grant-166-wolves.webp", "No. 166 inset: The Wolves", 1955, "base c. 1950s, notes added later", "colour", "normal", True, GRCREDIT)
grants_mod = {
    "id": "grants", "title": "Crown Land Grants", "era": "1784 onward", "color": "#7d6608",
    "blurb": "The province's reference plans of who was granted which lot, back to the Loyalist grants. Each lot shows the grantee's name and a grant reference.",
    "source": {"title": "Crown land grant reference plans No. 162 and No. 166", "authors": "New Brunswick Department of Lands & Mines",
               "published": "Fredericton, base maps of about the 1950s with later notes", "url": None,
               "notes": ["Plan 162 covers the parishes of St. George and Pennfield from Clarendon to Beaver Harbour. Plan 166 covers the West Isles, Campobello and the Pennfield shore, with an inset of The Wolves.",
                         "Both are fitted from the latitudes and longitudes printed at their corners, read as the old North American Datum (NAD27). The Wolves inset is drawn 4' west of its true place on the sheet and is fitted on its own; Inset A (Wilson's Beach) is drawn at another scale and is left out.",
                         "Names on a lot are the original grantees; a line like \"5/139\" is the grant book and page."]},
    "maps": [gr162, gr166, gr166w], "groupLabel": None, "order": [], "groups": {}, "features": [], "landmarks": [], "events": [], "kinds": {},
}

# ---------- the Stone Medallion of Lake Utopia (Ganong 1921): places from lon/lat, a photograph
import medallion
(OUT / "photos").mkdir(exist_ok=True)
ph = Image.open(ROOT / "source/photos/utopia-medallion.png").convert("RGB"); ph.thumbnail((900, 900)); ph.save(OUT / "photos" / medallion.PHOTO["file"], quality=86)
gmap, gfit, gimg = bake_georef("ganong", "ganong-1921.webp", "Ganong's map of the find site", 1921, "drawn 1921 (W. F. Ganong)", "colour", "multiply", True,
                               "W. F. Ganong, Royal Society of Canada, 1921 (public domain)")
mfeats = []
for fid, grp, lab, name, kind, lon, lat, years, note, approx in medallion.FEATURES:
    on_map = fid in medallion.MAP_PX
    if on_map:
        x, y = medallion.MAP_PX[fid]; E, N = gfit.px_to_scene(np.array([x], float), np.array([y], float)); E, N = float(E[0]), float(N[0]); lon, lat = scene_to_ll(E, N)
    else: E, N = ll_to_scene(lon, lat)
    f = {"id": fid, "group": grp, "label": lab, "name": name, "kind": kind, "map": "ganong" if on_map else None, "E": round(E, 1), "N": round(N, 1),
         "lat": round(lat, 6), "lon": round(lon, 6), "z": round(elev1(E, N), 1), "note": note}
    if years: f["years"] = years
    if on_map: f["px"] = gimg(x, y)
    if approx: f["approx"] = approx
    if fid == "find": f["photo"] = "photos/" + medallion.PHOTO["file"]
    mfeats.append(f)
medallion_mod = {
    "id": "medallion", "title": "Stone Medallion of Lake Utopia", "era": "1863-1921", "color": "#8e44ad",
    "blurb": "A granite slab carved with a human head, found under the cliffs of Lake Utopia in 1863. W. F. Ganong's 1921 paper traces who found it and asks who carved it.",
    "source": medallion.SOURCE, "photo": {**medallion.PHOTO, "file": "photos/" + medallion.PHOTO["file"]},
    "maps": [gmap], "groupLabel": "The story", "order": list(medallion.GROUPS), "groups": medallion.GROUPS,
    "features": mfeats, "kinds": {"site": "Find site", "house": "Home", "town": "Town", "island": "Island", "story": "Local story"},
    "landmarks": [dict(name=n, kind=k, note=note, **dict(zip(("E", "N"), [round(float(v[0]), 1) for v in gfit.px_to_scene(np.array([px[0]], float), np.array([px[1]], float))])))
                  for n, k, px, note in medallion.LANDMARKS],
}
for l in medallion_mod["landmarks"]: l["z"] = round(elev1(l["E"], l["N"]), 1)
medallion_mod.update({
    "events": [dict(year=y, title=t, note=n, **({"at": a} if a else {})) for y, t, n, a in medallion.EVENTS],
})

# ---------- modern roads (OSM), densified so they can be draped
MAIN = {"primary": 1, "secondary": 1, "tertiary": 2, "unclassified": 2, "residential": 3, "trunk": 1}
roads = []
for e in ways.values():
    t = e.get("tags", {})
    if t.get("highway") not in MAIN: continue
    pts0 = [nodes[r] for r in e["nodes"] if r in nodes]
    if len(pts0) < 2: continue
    sc = np.array(ll_to_scene(*np.array(pts0).T)).T
    if not ((sc[:, 0] > E0) & (sc[:, 0] < E1) & (sc[:, 1] > N0) & (sc[:, 1] < N1)).any(): continue
    pts = [sc[0]]
    for a, b in zip(sc[:-1], sc[1:]):
        n = max(1, int(np.linalg.norm(b - a) / 60))
        pts += [a + (b - a) * i / n for i in range(1, n + 1)]
    pts = np.array(pts); z = np.maximum(elev_at(pts[:, 0], pts[:, 1]), SEA_FLOOR)
    roads.append({"c": MAIN[t["highway"]], "name": t.get("name", ""), "p": np.round(np.c_[pts - [E0, N0], z], 1).ravel().tolist()})

# ---------- satellite tiles (Web Mercator): cubic from scene offset (units of 10 km from the
# centre) to z16 mercator pixels relative to the centre's z16 pixel.
def merc16(lon, lat):
    n = 256 * 2 ** 16
    return (np.asarray(lon) + 180) / 360 * n, (1 - np.arcsinh(np.tan(np.radians(np.asarray(lat)))) / np.pi) / 2 * n
m0 = np.array(merc16(*scene_to_ll(Ec, Nc)), dtype=float)
g = np.linspace(-1.05, 1.05, 31)
DX, DY = np.meshgrid(g * (E1 - E0) / 20000, g * (N1 - N0) / 20000); DX, DY = DX.ravel(), DY.ravel()
lo, la = scene_to_ll(Ec + DX * 10000, Nc + DY * 10000); MX, MY = merc16(lo, la)
Aq = np.stack([DX ** i * DY ** j for i, j in TERMS], 1)
cx, *_ = np.linalg.lstsq(Aq, MX - m0[0], rcond=None); cy, *_ = np.linalg.lstsq(Aq, MY - m0[1], rcond=None)
sat_err = float(max(np.abs(Aq @ cx - (MX - m0[0])).max(), np.abs(Aq @ cy - (MY - m0[1])).max()))
print("satellite fit max error z16 px", round(sat_err, 3))
sat = {"z": 16, "m0": m0.tolist(), "unit_m": 10000, "terms": "cubic in dx, dy (units of 10 km east/north of the scene centre)",
       "cx": cx.tolist(), "cy": cy.tolist(), "max_error_px": round(sat_err, 3)}

scene = {
    "frame": "WGS84 / UTM zone 19N (EPSG:32619), metres", "sat": sat,
    "bounds": [E0, N0, E1, N1], "grid": [GW, GH], "base_res_m": RES, "roads": roads,
    "data_credits": ["Elevation: AWS Terrain Tiles (Mapzen Terrarium; NRCan CDEM and others)", "Lakes, rivers, modern roads: (c) OpenStreetMap contributors, ODbL"],
}
(OUT / "scene.json").write_text(json.dumps(scene, separators=(",", ":")), encoding="utf-8")
mods = {"terms": TERMS, "modules": [granite_mod, settlements, medallion_mod, grants_mod]}
(OUT / "modules.json").write_text(json.dumps(mods, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
for old in ["maps/map1.png", "maps/map2.png", "maps/map3.png", "maps/map4.png"]:
    (OUT / old).unlink(missing_ok=True)
print("roads", len(roads), "scene.json KB", (OUT / "scene.json").stat().st_size // 1024, "modules.json KB", (OUT / "modules.json").stat().st_size // 1024)

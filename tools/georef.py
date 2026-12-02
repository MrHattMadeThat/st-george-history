"""Georeferencing for the maps added after the 1984 article: Gwen Martin's granite maps (2013) and
the Crown land grant sheets No. 162 and No. 166 (Department of Lands & Mines).

Each map is an image in source/maps/ plus control points. A control point is (x, y) in image pixels
and a place on the ground, either (lon, lat) or a named OSM intersection already turned into
(lon, lat). The fit is a projective transform from ground to pixels, made in one of two spaces:

  "ll"     lon/lat degrees: for maps drawn on a lat/long grid (the grant sheets, granite Map 2),
           whose corners carry printed latitudes and longitudes
  "scene"  UTM metres: for small sketch maps fitted to street corners (granite Maps 3 and 4)

"datum" says what the printed coordinates mean. The grant sheets predate NAD83, so their corner
graticule is read as NAD27 and moved by the NTv2 grid shift. Martin's maps are recent GIS work (NAD83).

Masks are polygons in image pixels: the parts of the image that are map. Everything else (margins,
legends, tables, insets at another position) becomes transparent when the web image is baked.

python tools/georef.py prepare   renders the PDF maps and copies the grant scans into source/maps/
python tools/georef.py check ID  draws today's OSM water and roads on the map: tmp/check_ID.png
"""
import sys, json, math, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from geo import ROOT, ll_to_scene, scene_to_ll, n27_to_wgs, wgs_to_n27

PDF = pathlib.Path.home() / "Downloads" / "Granite Industry - Gwen Martin.pdf"
GRANT_162 = pathlib.Path.home() / "Downloads" / "Land grants.jpg"
GRANT_166 = pathlib.Path.home() / "Downloads" / "land grant 2.jpg"
DPI = 300

def pdf_px(frame, pt):
    """PDF points on a page -> pixels of the map rendered from `frame` at DPI."""
    return ((pt[0] - frame[0]) * DPI / 72, (pt[1] - frame[1]) * DPI / 72)

# granite map frames on their PDF pages (points), from the page drawings
G2_FRAME = (81.69, 64.30, 731.39, 545.98)     # page 13
G3_FRAME = (63.00, 72.38, 711.78, 385.08)     # page 24, map part above the legend
G4_FRAME = (72.16, 72.64, 540.13, 387.46)     # page 27, map part above the legend

W2 = (G2_FRAME[2] - G2_FRAME[0]) * DPI / 72; H2 = (G2_FRAME[3] - G2_FRAME[1]) * DPI / 72
W3 = (G3_FRAME[2] - G3_FRAME[0]) * DPI / 72; H3 = (G3_FRAME[3] - G3_FRAME[1]) * DPI / 72
W4 = (G4_FRAME[2] - G4_FRAME[0]) * DPI / 72; H4 = (G4_FRAME[3] - G4_FRAME[1]) * DPI / 72
dm = lambda d, m: d + m / 60

def p3(x, y): return pdf_px(G3_FRAME, (x, y))
def p4(x, y): return pdf_px(G4_FRAME, (x, y))
def p2(x, y): return pdf_px(G2_FRAME, (x, y))

MAPS = {
    # ---- Gwen Martin, The Granite Industry of Southwestern New Brunswick (2013)
    "granite2": dict(
        image="granite-map2.png", pdf_page=13, frame=G2_FRAME, space="ll", datum="NAD83", model="affine",
        # neatline corners: 45°21' N 67°24' W (top left) and 45°00' N 66°44' W (bottom right)
        cps=[(0, 0, -dm(67, 24), dm(45, 21)), (W2, 0, -dm(66, 44), dm(45, 21)),
             (0, H2, -dm(67, 24), dm(45, 0)), (W2, H2, -dm(66, 44), dm(45, 0))],
        mask=[[(0, 0), (W2, 0), (W2, H2), p2(378.4, 545.98), p2(378.4, 286.5), p2(81.69, 286.5)]],
        accuracy="from the printed corner latitudes and longitudes; St. George's dot lands within about 100 m"),
    "granite3": dict(
        image="granite-map3.png", pdf_page=24, frame=G3_FRAME, space="scene", datum="NAD83", model="tps",
        # street corners on the map (pixels at 300 dpi) and in OpenStreetMap
        cps=[(1222, 695, -66.829801, 45.164521, "Canal Road x Quarry Road"),
             (1330, 965, -66.826881, 45.158416, "Canal Road x Dillman Road"),
             (850, 945, -66.839276, 45.160785, "Route 770 x Old St. Andrews Road"),
             (2276, 526, -66.808481, 45.166334, "east end of Quarry Road at Lake Utopia"),
             (2360, 862, -66.803244, 45.162609, "the Canal leaves Lake Utopia"),
             (901, 924, -66.835153, 45.158868, "the Canal joins the Magaguadavic"),
             # map points on Route 770 and the river, snapped to the nearest OSM line
             (428, 376, -66.848827, 45.169004, "Route 770"), (413, 90, -66.849998, 45.172764, "Route 770"),
             (646, 90, -66.847149, 45.172210, "Magaguadavic River"), (496, 346, -66.848013, 45.169496, "Magaguadavic River")],
        mask=[[(0, 0), (W3, 0), (W3, H3), (0, H3)]],
        accuracy="a sketch map, fitted to road junctions and the ends of the Canal (about +/-100 m)"),
    "granite4": dict(
        image="granite-map4.png", pdf_page=27, frame=G4_FRAME, space="scene", datum="NAD83", model="affine",
        cps=[(32, 478, -66.832282, 45.129244, "Brunswick St x Campbell Hill Rd"),
             (1088, 298, -66.827490, 45.129800, "Brunswick St x North St"),
             (1245, 372, -66.826729, 45.129643, "Brunswick St x Wallace St"),
             (1410, 535, -66.825992, 45.129070, "Brunswick St x Roy Jackson St (old Main St)"),
             (1620, 352, -66.825190, 45.129566, "Main St x Portage St"),
             (1475, 232, -66.825864, 45.129915, "North St x Wallace St x Portage St"),
             (1580, 868, -66.825182, 45.128039, "Brunswick St x South St (lower bridge)")],
        mask=[[(0, 0), (W4, 0), (W4, H4), (0, H4)]],
        accuracy="a stylised sketch, fitted to seven street corners (about +/-30 m)"),
    # ---- W. F. Ganong, The Stone Medallion of Lake Utopia (1921), p. 91: his sketch of the find site
    "ganong": dict(
        image="ganong-map.png", space="scene", datum="NAD83", model="affine",
        # rough start from the two ends of the Canal; tools/chamfer.py then fits the lake's outline
        cps=[(760, 1100, -66.803244, 45.162609, "the Canal leaves Lake Utopia"),
             (210, 1110, -66.835153, 45.158868, "the Canal joins the Magaguadavic")],
        mask=[[(6, 6), (1203, 6), (1203, 1836), (6, 1836)]],
        holes=[[(820, 1560), (1209, 1560), (1209, 1842), (820, 1842)]],
        accuracy="fitted to the outline of Lake Utopia and the Canal; the river south to St. George is drawn loosely and does not line up"),
    # ---- Crown land grant reference plans (New Brunswick Department of Lands & Mines)
    "grant162": dict(
        image="grant-162.jpg", src=GRANT_162, space="ll", datum="NAD27", model="projective",
        cps=[(183, 177, -dm(66, 55), dm(45, 19)), (2565, 177, -dm(66, 40), dm(45, 19)),
             (178, 3582, -dm(66, 55), dm(45, 4)), (2583, 3582, -dm(66, 40), dm(45, 4))],
        mask=[[(183, 177), (2565, 177), (2583, 3582), (178, 3582)]],
        accuracy="from the printed corner latitudes and longitudes (graticule read as NAD27)"),
    "grant166": dict(
        image="grant-166.jpg", src=GRANT_166, space="ll", datum="NAD27", model="projective",
        cps=[(88, 214, -dm(67, 1), dm(45, 4)), (2655, 218, -dm(66, 45), dm(45, 4)),
             (78, 3390, -dm(67, 1), dm(44, 50)), (2662, 3390, -dm(66, 45), dm(44, 50))],
        # main frame (with the Beaver Harbour lobe to the north-east), less the town-plot table,
        # the Wolves inset (fitted separately, below), Inset A (Wilson's Beach, another scale)
        mask=[[(88, 214), (2795, 218), (2795, 470), (2655, 470), (2662, 3390), (78, 3390)]],
        holes=[[(2305, 700), (2680, 700), (2680, 1095), (2305, 1095)],
               [(2025, 1078), (2662, 1078), (2662, 3390), (2025, 3390)]],
        accuracy="from the printed corner latitudes and longitudes (graticule read as NAD27)"),
    "grant166w": dict(
        image="grant-166.jpg", src=GRANT_166, space="ll", datum="NAD27", model="projective", parent="grant166",
        # "The Wolves" box: drawn 4' west of its true place, with its own corner latitudes and longitudes
        cps=[(2033, 1085, -dm(66, 45), dm(45, 0)), (2655, 1085, -dm(66, 41), dm(45, 0)),
             (2033, 2025, -dm(66, 45), dm(44, 56)), (2657, 2025, -dm(66, 41), dm(44, 56))],
        mask=[[(2036, 1088), (2652, 1088), (2654, 2022), (2036, 2022)]],
        accuracy="inset box with its own corner latitudes and longitudes"),
}

# ---------------------------------------------------------------- fitting
def _ground(m, lon, lat):
    """printed (lon, lat) -> fit space"""
    if m["datum"] == "NAD27": lon, lat = n27_to_wgs(lon, lat)
    return (lon, lat) if m["space"] == "ll" else ll_to_scene(lon, lat)

def fit(m):
    """Projective/affine H with [x, y, 1] ~ H @ [g0, g1, 1]; returns H, residuals (px)."""
    G = np.array([_ground(m, c[2], c[3]) for c in m["cps"]], float)
    P = np.array([c[:2] for c in m["cps"]], float)
    g0 = G.mean(0); gs = G.std(0).max() or 1
    Gn = (G - g0) / gs
    if m["model"] == "affine" or len(G) < 4:
        A = np.c_[Gn, np.ones(len(G))]
        cx, *_ = np.linalg.lstsq(A, P[:, 0], rcond=None); cy, *_ = np.linalg.lstsq(A, P[:, 1], rcond=None)
        Hn = np.array([cx, cy, [0, 0, 1]])
    else:   # DLT
        rows = []
        for (u, v), (x, y) in zip(Gn, P):
            rows.append([u, v, 1, 0, 0, 0, -x * u, -x * v, -x]); rows.append([0, 0, 0, u, v, 1, -y * u, -y * v, -y])
        _, _, Vt = np.linalg.svd(np.array(rows)); Hn = Vt[-1].reshape(3, 3); Hn /= Hn[2, 2]
    T = np.array([[1 / gs, 0, -g0[0] / gs], [0, 1 / gs, -g0[1] / gs], [0, 0, 1]])
    H = Hn @ T
    q = (H @ np.c_[G, np.ones(len(G))].T); q = (q[:2] / q[2]).T
    return H, np.hypot(*(q - P).T)

class TPS:
    """thin-plate spline R2 -> R2 through the control points (exact there, affine far away)"""
    def __init__(s, src, dst):
        s.c = src.mean(0); s.k = src.std(0).max(); P = (src - s.c) / s.k; n = len(P)
        K = s._u(np.linalg.norm(P[:, None] - P[None], axis=2))
        A = np.zeros((n + 3, n + 3)); A[:n, :n] = K; A[:n, n] = 1; A[:n, n + 1:] = P; A[n, :n] = 1; A[n + 1:, :n] = P.T
        b = np.zeros((n + 3, 2)); b[:n] = dst
        s.P, s.W = P, np.linalg.solve(A, b)
    @staticmethod
    def _u(r): return np.where(r > 0, r * r * np.log(np.maximum(r, 1e-12)), 0)
    def __call__(s, x, y):
        x = np.asarray(x, float); y = np.asarray(y, float); sh = x.shape
        Q = (np.c_[x.ravel(), y.ravel()] - s.c) / s.k
        U = s._u(np.linalg.norm(Q[:, None] - s.P[None], axis=2))
        out = U @ s.W[:-3] + s.W[-3] + Q @ s.W[-2:]
        return out[:, 0].reshape(sh), out[:, 1].reshape(sh)

class Fit:
    def __init__(s, mid):
        s.id, s.m = mid, MAPS[mid]
        if s.m["model"] == "tps":
            G = np.array([_ground(s.m, c[2], c[3]) for c in s.m["cps"]], float); P = np.array([c[:2] for c in s.m["cps"]], float)
            s.fwd, s.inv = TPS(G, P), TPS(P, G)
            s.res = np.hypot(*(np.array(s.fwd(*s.inv(P[:, 0], P[:, 1]))).T - P).T)
            return
        s.H, s.res = fit(s.m)
        ov = ROOT / "data" / "fits" / f"{mid}.json"     # refined by tools/chamfer.py (scene -> px)
        if ov.exists():
            s.m = dict(s.m, space="scene"); s.H = np.array(json.loads(ov.read_text())["scene_to_px"])
            s.refined = json.loads(ov.read_text())
        s.Hi = np.linalg.inv(s.H)
    def ground_to_px(s, g0, g1):
        if hasattr(s, "fwd"): return s.fwd(g0, g1)
        q = s.H @ np.array([g0, g1, np.ones_like(np.asarray(g0, float))], float); return q[0] / q[2], q[1] / q[2]
    def px_to_ground(s, x, y):
        if hasattr(s, "inv"):   # start from the reverse spline, then Newton steps on the forward one so both directions agree
            x = np.asarray(x, float); y = np.asarray(y, float)
            g0, g1 = s.inv(x, y); g0 = np.array(g0, float); g1 = np.array(g1, float); h = 0.5
            for _ in range(6):
                fx, fy = s.fwd(g0, g1); ax, ay = s.fwd(g0 + h, g1); bx, by = s.fwd(g0, g1 + h)
                j00, j10, j01, j11 = (ax - fx) / h, (ay - fy) / h, (bx - fx) / h, (by - fy) / h
                rx, ry = x - fx, y - fy; det = j00 * j11 - j01 * j10
                g0 = g0 + (j11 * rx - j01 * ry) / det; g1 = g1 + (-j10 * rx + j00 * ry) / det
            return g0, g1
        q = s.Hi @ np.array([x, y, np.ones_like(np.asarray(x, float))], float); return q[0] / q[2], q[1] / q[2]
    def px_to_scene(s, x, y):
        g0, g1 = s.px_to_ground(np.asarray(x, float), np.asarray(y, float))
        if s.m["space"] == "scene": return g0, g1
        return ll_to_scene(g0, g1)
    def scene_to_px(s, E, N):
        if s.m["space"] == "scene": return s.ground_to_px(np.asarray(E, float), np.asarray(N, float))
        lon, lat = scene_to_ll(E, N); return s.ground_to_px(np.asarray(lon), np.asarray(lat))

def mask_image(m, size):
    """bool array (h, w): True where the image is map"""
    from PIL import Image, ImageDraw
    im = Image.new("L", size, 0); d = ImageDraw.Draw(im)
    for poly in m["mask"]: d.polygon([tuple(p) for p in poly], fill=255)
    for poly in m.get("holes", []): d.polygon([tuple(p) for p in poly], fill=0)
    return np.asarray(im) > 0

# ---------------------------------------------------------------- image prep
def prepare():
    import shutil, pymupdf
    from PIL import Image
    out = ROOT / "source" / "maps"; out.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(PDF)
    for mid, m in MAPS.items():
        dst = out / m["image"]
        if "pdf_page" in m:
            pix = doc[m["pdf_page"] - 1].get_pixmap(dpi=DPI, clip=pymupdf.Rect(*m["frame"]), alpha=False)
            pix.save(dst); print(mid, dst.name, pix.width, "x", pix.height)
        elif not dst.exists():
            shutil.copy(m["src"], dst); print(mid, dst.name, Image.open(dst).size)

def check(mid, kinds=("water", "river", "stream", "coast", "road")):
    from PIL import Image, ImageDraw
    from geo import osm_lines
    f = Fit(mid); m = f.m
    im = Image.open(ROOT / "source" / "maps" / m["image"]).convert("RGB")
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); dr = ImageDraw.Draw(ov)
    col = {"water": (220, 0, 0, 255), "coast": (220, 0, 0, 255), "river": (220, 0, 0, 255), "stream": (0, 120, 255, 200), "road": (0, 160, 0, 200), "rail": (200, 0, 200, 200)}
    for k, t, pts in osm_lines(kinds):
        if len(pts) < 2: continue
        a = np.array(pts)
        if f.m["space"] == "ll":
            if m["datum"] == "NAD27": a = np.array(wgs_to_n27(a[:, 0], a[:, 1])).T
            x, y = f.ground_to_px(a[:, 0], a[:, 1])
        else:
            E, N = ll_to_scene(a[:, 0], a[:, 1]); x, y = f.ground_to_px(np.asarray(E), np.asarray(N))
        if not ((x > -50) & (x < im.width + 50) & (y > -50) & (y < im.height + 50)).any(): continue
        dr.line(list(zip(x.tolist(), y.tolist())), fill=col[k], width=3 if k in ("water", "coast", "river") else 2)
    for c in m["cps"]:
        dr.ellipse([c[0] - 12, c[1] - 12, c[0] + 12, c[1] + 12], outline=(255, 0, 255, 255), width=3)
    for poly in m["mask"] + m.get("holes", []): dr.line(poly + [poly[0]], fill=(255, 140, 0, 255), width=4)
    im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")
    (ROOT / "tmp").mkdir(exist_ok=True); im.save(ROOT / "tmp" / f"check_{mid}.png")
    print(mid, "control point residuals px:", np.round(f.res, 1).tolist())

if __name__ == "__main__":
    if sys.argv[1] == "prepare": prepare()
    elif sys.argv[1] == "check": [check(a) for a in sys.argv[2:]]

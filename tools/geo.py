"""Georeferencing for the article's maps.

Maps 3 and 4 are excerpts of NTS 1:50,000 sheet 21G/7 (NAD27, UTM zone 19). Their 1 km grid lines
were found by line projection (tools/refine_grid.py) and named from the grid numbers printed on them.
Map 2 (sheets 21G/2) has no readable grid numbers, so it is fitted to control points (see CONTROL).
Every function here works in metres of WGS84 / UTM 19N (EPSG:32619), the scene frame.
"""
import json, math, pathlib
import numpy as np, pyproj
from pyproj import Transformer
from pyproj.transformer import TransformerGroup
pyproj.network.set_network_enabled(True)
ROOT = pathlib.Path(__file__).resolve().parent.parent

_g = TransformerGroup("EPSG:4267", "EPSG:4326", always_xy=True,
                      area_of_interest=pyproj.aoi.AreaOfInterest(-67.5, 44.7, -66.5, 45.6))
_n27_to_wgs = _g.transformers[0]                       # NTv2 (Canada) grid shift
_wgs_to_n27 = TransformerGroup("EPSG:4326", "EPSG:4267", always_xy=True,
                      area_of_interest=pyproj.aoi.AreaOfInterest(-67.5, 44.7, -66.5, 45.6)).transformers[0]
_utm27 = Transformer.from_crs("EPSG:4267", "EPSG:26719", always_xy=True)
_utm27i = Transformer.from_crs("EPSG:26719", "EPSG:4267", always_xy=True)
_utm84 = Transformer.from_crs("EPSG:4326", "EPSG:32619", always_xy=True)
_utm84i = Transformer.from_crs("EPSG:32619", "EPSG:4326", always_xy=True)

def n27utm_to_ll(e, n):
    lon, lat = _utm27i.transform(e, n); return _n27_to_wgs.transform(lon, lat)
def ll_to_n27utm(lon, lat):
    lo, la = _wgs_to_n27.transform(lon, lat); return _utm27.transform(lo, la)
def n27_to_wgs(lon, lat): return _n27_to_wgs.transform(lon, lat)
def wgs_to_n27(lon, lat): return _wgs_to_n27.transform(lon, lat)
def ll_to_scene(lon, lat): return _utm84.transform(lon, lat)
def scene_to_ll(e, n): return _utm84i.transform(e, n)

class GridMap:
    """pixel <-> NAD27 UTM from a rotated 1 km grid."""
    def __init__(s, av, x0, sx, e0, ah, y0, sy, n0):
        s.av, s.x0, s.sx, s.e0 = math.radians(av), x0, sx, e0
        s.ah, s.y0, s.sy, s.n0 = math.radians(ah), y0, sy, n0
    def px_to_n27(s, x, y):
        xr = x*math.cos(s.av) + y*math.sin(s.av); yr = y*math.cos(s.ah) - x*math.sin(s.ah)
        return s.e0 + (xr - s.x0)/s.sx*1000, s.n0 - (yr - s.y0)/s.sy*1000
    def n27_to_px(s, e, n):
        xr = s.x0 + (e - s.e0)/1000*s.sx; yr = s.y0 - (n - s.n0)/1000*s.sy
        A = np.array([[math.cos(s.av), math.sin(s.av)], [-math.sin(s.ah), math.cos(s.ah)]])
        x, y = np.linalg.solve(A, [xr, yr]); return float(x), float(y)
    def px_to_ll(s, x, y): return n27utm_to_ll(*s.px_to_n27(x, y))
    def ll_to_px(s, lon, lat): return s.n27_to_px(*ll_to_n27utm(lon, lat))

MAP3_N0 = 5021000   # northing of the grid line at y'=227.33 (checked against OSM water, tools/check_overlay.py)
MAP4_N0 = 5030000   # the line labelled "30"
def map3(n0=None): return GridMap(0.65, 12.35, 78.95, 667000, 0.7, 227.33, 79.53, n0 or MAP3_N0)
def map4(n0=None): return GridMap(1.8, 85.17, 78.81, 663000, 1.8, 499.6, 78.78, n0 or MAP4_N0)

def osm_lines(kinds=("water",)):
    """Yield (tags, [(lon,lat),...]) for OSM ways of the given kinds."""
    d = json.loads((ROOT/"data/raw/osm.json").read_text(encoding="utf-8"))
    nodes = {e["id"]: (e["lon"], e["lat"]) for e in d["elements"] if e["type"] == "node"}
    ways = {e["id"]: e for e in d["elements"] if e["type"] == "way"}
    water_members = set()
    for e in d["elements"]:
        if e["type"] == "relation" and (e.get("tags", {}).get("natural") == "water" or e.get("tags", {}).get("waterway") == "riverbank"):
            water_members |= {m["ref"] for m in e["members"] if m["type"] == "way"}
    for w in ways.values():
        t = w.get("tags", {})
        k = ("water" if (t.get("natural") == "water" or w["id"] in water_members or t.get("waterway") == "riverbank") else
             "river" if t.get("waterway") in ("river",) else
             "stream" if t.get("waterway") in ("stream", "canal") else
             "coast" if t.get("natural") == "coastline" else
             "road" if "highway" in t else "rail" if "railway" in t else None)
        if k in kinds:
            yield k, t, [nodes[r] for r in w["nodes"] if r in nodes]

"""Fetch open data for the study area: AWS Terrain Tiles (Terrarium z12) and OSM via Overpass."""
import math, json, pathlib, urllib.request, urllib.parse, time
ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"; (RAW / "terrarium").mkdir(parents=True, exist_ok=True)
# St. George History area: the 1984 article, the granite maps (west to St. Stephen) and
# Crown grant sheets 162 and 166 (south to Campobello)
S, W, N, E = 44.82, -67.42, 45.47, -66.60
Z = 12
def tile(lat, lon, z):
    n = 2 ** z
    x = (lon + 180) / 360 * n
    y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    return int(x), int(y)
x0, y0 = tile(N, W, Z); x1, y1 = tile(S, E, Z)
got = 0
for x in range(x0, x1 + 1):
    for y in range(y0, y1 + 1):
        f = RAW / "terrarium" / f"{Z}_{x}_{y}.png"
        if not f.exists():
            urllib.request.urlretrieve(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{x}/{y}.png", f); got += 1
print("terrarium tiles", (x0, y0, x1, y1), "fetched", got)
osm = RAW / "osm.json"
if not osm.exists():
    bb = f"{S},{W},{N},{E}"
    q = f"""[out:json][timeout:180];
(way["natural"="water"]({bb}); relation["natural"="water"]({bb});
 way["waterway"~"river|stream|canal"]({bb});
 way["highway"]({bb}); way["railway"]({bb});
 node["place"]({bb}); node["natural"~"peak|hill"]({bb});
 way["natural"="coastline"]({bb}); way["waterway"="riverbank"]({bb}); relation["waterway"="riverbank"]({bb});
);
out body; >; out skel qt;"""
    req = urllib.request.Request("https://overpass-api.de/api/interpreter", data=urllib.parse.urlencode({"data": q}).encode(), headers={"User-Agent": "st-george-history-map/0.2 (classroom history project)", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=240) as r: osm.write_bytes(r.read())
print("osm bytes", osm.stat().st_size)

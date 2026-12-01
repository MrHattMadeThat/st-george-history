"""Flat mosaic: the article's four maps pieced together in their real positions (north up,
10 m per pixel, UTM 19N). Key map faded underneath; maps 2-4 on top with thin red frames.
Writes mosaic/abandoned-settlements-mosaic.png"""
import json, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = pathlib.Path(__file__).resolve().parent.parent
S = json.load(open(ROOT / "web/data/scene.json", encoding="utf-8"))
E0, N0, E1, N1 = S["bounds"]; R = 10.0
W, H = int((E1 - E0) / R), int((N1 - N0) / R)
E, N = np.meshgrid(E0 + (np.arange(W) + .5) * R, N1 - (np.arange(H) + .5) * R)
out = np.full((H, W, 3), 255.0)
def sample(n):
    m = S["maps"][str(n)]; (a, b, c), (d, e, f) = m["affine"]
    x = a * E + b * N + c; y = d * E + e * N + f
    ins = (x >= 0) & (y >= 0) & (x < m["w"] - 1) & (y < m["h"] - 1)
    img = np.asarray(Image.open(ROOT / "source/maps" / f"map{n}.png").convert("L")).astype(float)
    v = img[np.clip(y, 0, m["h"] - 1).astype(int), np.clip(x, 0, m["w"] - 1).astype(int)]
    return v, ins, x, y, m
v, ins, *_ = sample(1)
out[ins] = (np.array([226, 214, 190]) + (v[ins, None] / 255) * (np.array([250, 246, 236]) - [226, 214, 190]))
for n in (4, 3, 2):
    v, ins, x, y, m = sample(n)
    out[ins] = v[ins, None]
    edge = ins & ((x < 2) | (y < 2) | (x > m["w"] - 3) | (y > m["h"] - 3))
    out[edge] = [200, 40, 30]
im = Image.fromarray(out.astype(np.uint8)); dr = ImageDraw.Draw(im)
try: font = ImageFont.truetype("arialbd.ttf", 42); small = ImageFont.truetype("arial.ttf", 26)
except OSError: font = small = ImageFont.load_default()
for n, txt in ((2, "MAP 2  Upper L'Etang + Spear's Mill"), (3, "MAP 3  River Road, Lee & Cox, Red Rock"), (4, "MAP 4  Piskahegan, River Road")):
    m = S["maps"][str(n)]; (a, b, c), (d, e, f) = m["affine"]
    A = np.array([[a, b], [d, e]]); p = np.linalg.solve(A, np.array([m["w"] / 2, 0]) - [c, f])
    dr.text(((p[0] - E0) / R, (N1 - p[1]) / R - 52), txt, fill=(200, 40, 30), font=font, anchor="ms")
dr.text((24, H - 24), "Key map (faded) and Maps 2-4 from Spinney & Grearson, Saint Croix Courier, 11 April 1984. North up, 10 m per pixel, UTM zone 19N.", fill=(90, 80, 70), font=small, anchor="ls")
(ROOT / "mosaic").mkdir(exist_ok=True)
im.save(ROOT / "mosaic/abandoned-settlements-mosaic.png", optimize=True)
im.resize((W // 4, H // 4), Image.LANCZOS).save(ROOT / "tmp/mosaic_small.png")
print(W, H)

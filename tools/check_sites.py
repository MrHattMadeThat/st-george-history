import sys; sys.path.insert(0, 'tools')
from PIL import Image, ImageDraw
from sites_px import SITES
COL = {"letang": (220, 0, 0), "spear": (0, 90, 220), "riverroad": (200, 0, 200), "lee": (220, 0, 0), "redrock": (0, 150, 0), "pisk": (0, 90, 220)}
for n in (2, 3, 4):
    im = Image.open(f'source/maps/map{n}.png').convert('RGB'); dr = ImageDraw.Draw(im)
    for m, k, lab, x, y in SITES:
        if m != n: continue
        dr.ellipse((x-4, y-4, x+4, y+4), outline=COL[k], width=2)
        dr.text((x+6, y-14), lab, fill=COL[k])
    im.save(f'tmp/sites{n}.png')

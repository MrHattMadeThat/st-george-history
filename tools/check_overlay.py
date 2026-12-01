import sys; sys.path.insert(0, 'tools')
from geo import *
from PIL import Image, ImageDraw
def overlay(mapimg, g, out, kinds=("water", "river", "stream")):
    im = Image.open(mapimg).convert('RGB'); dr = ImageDraw.Draw(im)
    col = {"water": (255, 0, 0), "river": (255, 0, 0), "stream": (0, 140, 255), "road": (0, 170, 0), "rail": (200, 0, 200)}
    for k, t, pts in osm_lines(kinds):
        px = [g.ll_to_px(*p) for p in pts]
        if any(-50 < x < im.width+50 and -50 < y < im.height+50 for x, y in px):
            dr.line(px, fill=col[k], width=2 if k != "stream" else 1)
    im.save(out)
which = sys.argv[1]
if which == '3':
    for n0 in (5020000, 5021000, 5022000):
        overlay('source/maps/map3.png', map3(n0), f'tmp/ov3_{n0}.png')
elif which == '4':
    overlay('source/maps/map4.png', map4(), 'tmp/ov4.png')

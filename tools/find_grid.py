import sys, numpy as np
from PIL import Image
def lines(path):
    a = np.asarray(Image.open(path).convert('L')) < 128
    h, w = a.shape
    ys, xs = np.nonzero(a)
    out = {}
    for axis in ('v', 'h'):
        best = None
        for ang in np.arange(-3, 3.01, 0.1):
            t = np.radians(ang)
            # vertical lines: x' = x*cos + y*sin ; horizontal: y' = y*cos - x*sin
            pos = xs*np.cos(t) + ys*np.sin(t) if axis == 'v' else ys*np.cos(t) - xs*np.sin(t)
            prof = np.bincount(np.round(pos - pos.min()).astype(int))
            score = np.sort(prof)[-8:].sum()
            if best is None or score > best[0]: best = (score, ang, prof, pos.min())
        score, ang, prof, off = best
        L = h if axis == 'v' else w
        peaks = [i for i in range(1, len(prof)-1) if prof[i] >= 0.35*L and prof[i] >= prof[i-1] and prof[i] >= prof[i+1]]
        out[axis] = (round(float(ang), 1), [(round(float(p + off), 1), int(prof[p])) for p in peaks])
    return out
for n in sys.argv[1:]:
    print(n, lines(f'source/maps/map{n}.png'))

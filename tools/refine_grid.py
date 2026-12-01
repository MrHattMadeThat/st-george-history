import sys, numpy as np
from PIL import Image
def prof(path, axis, ang):
    a = np.asarray(Image.open(path).convert('L')) < 128
    ys, xs = np.nonzero(a); t = np.radians(ang)
    pos = xs*np.cos(t) + ys*np.sin(t) if axis == 'v' else ys*np.cos(t) - xs*np.sin(t)
    return np.bincount(np.round(pos + 200).astype(int)), 200
def refine(path, axis, guesses, angs):
    best = None
    for ang in angs:
        p, off = prof(path, axis, ang)
        found = []
        for g in guesses:
            i0 = int(round(g + off)); win = p[i0-6:i0+7]
            j = int(np.argmax(win)); found.append((i0-6+j-off, int(win[j])))
        s = sum(v for _, v in found)
        if best is None or s > best[0]: best = (s, ang, found)
    return best
path = sys.argv[1]; axis = sys.argv[2]; guesses = [float(v) for v in sys.argv[3].split(',')]
a0, a1 = float(sys.argv[4]), float(sys.argv[5])
s, ang, found = refine(path, axis, guesses, np.arange(a0, a1+1e-9, 0.05))
pos = np.array([f[0] for f in found]); k = np.arange(len(pos))
m, c = np.polyfit(k, pos, 1)
print('angle', round(ang, 2), 'spacing', round(m, 2), 'first', round(c, 2), 'resid', np.round(pos-(m*k+c), 1).tolist(), 'counts', [f[1] for f in found])

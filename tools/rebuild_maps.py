# Rebuild the four rootsweb map GIFs (pure black/white) from 800x600 browser tiles.
import sys, numpy as np
from PIL import Image
T = sys.argv[1]; OUT = sys.argv[2]
p = lambda s: f"{T}/mcp-Claude_Browser-blob-{s}.png"
maps = {
 1: ((840, 856), [((0,0),'1796134318221-un9usv'),((40,256),'1796134318222-4vrtha'),((40,0),'1796134334676-gl9b8q'),((0,256),'1796134334677-f7vbnk')]),
 2: ((916,1160), [((0,0),'1796134318222-qg6ob6'),((116,560),'1796134318222-bw5oag'),((116,0),'1796134334677-sa46q9'),((0,560),'1796134334677-g77equ')]),
 3: ((768, 960), [((0,0),'1796134329212-2o907e'),((0,360),'1796134329212-6wwg3f')]),
 4: ((690,1044), [((0,0),'1796134329213-fo8roi'),((0,444),'1796134329213-ropxnt')]),
}
for n,((w,h),tiles) in maps.items():
    acc = np.zeros((h,w)); cnt = np.zeros((h,w))
    for (ox,oy),s in tiles:
        a = np.asarray(Image.open(p(s)).convert('RGB')).astype(float)
        g = a.mean(2)
        tw, th = min(800, w-ox), min(600, h-oy)
        acc[oy:oy+th, ox:ox+tw] += g[:th,:tw]; cnt[oy:oy+th, ox:ox+tw] += 1
    assert cnt.min() > 0, n
    img = ((acc/cnt) > 128).astype(np.uint8)*255
    Image.fromarray(img).convert('1').save(f"{OUT}/map{n}.png", optimize=True)
    # consistency check: how often tiles disagree in overlaps
    print(n, (w,h), 'overlap px', int((cnt>1).sum()), 'grey(disagree) px', int(((acc/cnt)%255>1).sum()))

import sys, os, json
sys.path.insert(0, r"E:\PUPPETEERS OF THE ABYSS\Tools\staging\costumes")
from PIL import Image
import numpy as np
D = r"E:\PUPPETEERS OF THE ABYSS\Tools\staging\costumes"
for cid in ("foyer_porter", "opera_violinist"):
    im = Image.open(os.path.join(D, cid, "foot.png")).convert("RGBA")
    a = np.asarray(im.getchannel("A"))
    print(cid, im.size, "corners", a[0,0], a[0,-1], a[-1,0], a[-1,-1], "opaque", (a>8).mean())
    print("  pivot area alpha", a[10:15, 23:28].max())
    xs = np.where((a>8).any(axis=0))[0]
    print("  x range", xs.min(), xs.max(), "pivot px", 0.35*im.width)

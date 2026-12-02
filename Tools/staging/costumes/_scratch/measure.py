# -*- coding: utf-8 -*-
"""Analyse base part extents to plan silhouette deltas."""
import os
import numpy as np
from PIL import Image

SRC = r"E:\PUPPETEERS OF THE ABYSS\Assets\Game\Resources\Art\player"
PARTS = ["torso.png", "arm_upper.png", "arm_lower.png", "leg_upper.png", "leg_lower.png",
         "foot.png", "scarf.png"]

for f in PARTS:
    im = Image.open(os.path.join(SRC, f)).convert("RGBA")
    a = np.array(im.getchannel("A"))
    ys, xs = np.where(a > 8)
    bbox = (xs.min(), ys.min(), xs.max(), ys.max())
    W, H = im.size
    print(f, im.size, "bbox", bbox, "=> x %d..%d (of %d), y %d..%d (of %d)" % (
        bbox[0], bbox[2], W, bbox[1], bbox[3], H))
    # row widths at fractions
    for t in (0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
        y = min(H - 1, int(t * (H - 1)))
        row = np.where(a[y] > 8)[0]
        if len(row):
            print("   y=%3d (%4.2f): x %3d..%3d w=%3d" % (y, t, row.min(), row.max(), row.max() - row.min() + 1))
    print()

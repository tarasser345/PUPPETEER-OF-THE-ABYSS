# -*- coding: utf-8 -*-
"""Measure the shipped (Blender) base heads: silhouette, neck, dominant colours.
Read-only helper for the heads staging pass."""
from __future__ import annotations
import os
from collections import Counter

import numpy as np
from PIL import Image

BASE = r"E:\PUPPETEERS OF THE ABYSS\Assets\Game\Resources\Art\player"
NAMES = ["head.png", "head_staff.png", "head_brute.png", "head_boss.png",
         "head_richter.png", "head_bonnie.png"]


def main() -> None:
    for name in NAMES:
        img = Image.open(os.path.join(BASE, name)).convert("RGBA")
        a = np.array(img)[..., 3]
        rgb = np.array(img)[..., :3]
        print("==", name)
        for y in range(0, 160, 8):
            xs = np.where(a[y] > 16)[0]
            if len(xs):
                print(f"  y={y:3d} x[{xs.min():3d}..{xs.max():3d}] w={xs.max() - xs.min() + 1:3d} n={len(xs)}")
            else:
                print(f"  y={y:3d} empty")
        print("  bottom rows (y, first, last, count):")
        for y in range(146, 160):
            xs = np.where(a[y] > 16)[0]
            print("   ", y, (xs.min(), xs.max(), len(xs)) if len(xs) else None)
        m = a > 200
        print("  opaque frac", round(float(m.mean()), 3), "mean rgb", rgb[m].mean(axis=0).round(1))
        # dominant quantised colours
        q = (rgb[m] // 16 * 16)
        cnt = Counter(map(tuple, q.tolist()))
        print("  top colours:", [(c, round(n / max(1, len(q)), 2)) for c, n in cnt.most_common(8)])


if __name__ == "__main__":
    main()

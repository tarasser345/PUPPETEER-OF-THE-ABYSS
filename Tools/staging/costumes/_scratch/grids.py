# -*- coding: utf-8 -*-
"""Scratch: grid-annotated parts to design overlay coordinates."""
import sys
sys.path.insert(0, r"E:\PUPPETEERS OF THE ABYSS\Tools\staging\costumes")
from PIL import Image, ImageDraw
import costume_lib as L

SRC = r"E:\PUPPETEERS OF THE ABYSS\Assets\Game\Resources\Art\player"
OUT = r"E:\PUPPETEERS OF THE ABYSS\Tools\staging\costumes\_scratch"

for part, sc in [("torso", 3), ("arm_upper", 4), ("arm_lower", 4), ("leg_upper", 4),
                 ("leg_lower", 4), ("foot", 6)]:
    im = Image.open(SRC + "\\" + part + ".png").convert("RGBA")
    bg = Image.new("RGBA", im.size, (70, 70, 80, 255))
    bg.alpha_composite(im)
    bg = bg.resize((im.width * sc, im.height * sc), Image.NEAREST)
    d = ImageDraw.Draw(bg)
    W, H = im.size
    for x in range(0, W, 10):
        col = (255, 90, 90, 255) if x % 50 == 0 else (120, 120, 130, 255)
        d.line([(x * sc, 0), (x * sc, bg.height)], fill=col, width=1)
        if x % 50 == 0:
            d.text((x * sc + 2, 2), str(x), fill=(255, 240, 120, 255))
    for y in range(0, H, 10):
        col = (90, 200, 255, 255) if y % 50 == 0 else (120, 120, 130, 255)
        d.line([(0, y * sc), (bg.width, y * sc)], fill=col, width=1)
        if y % 50 == 0:
            d.text((2, y * sc + 1), str(y), fill=(180, 255, 180, 255))
    # pivot cross
    px, py = L.PART_SPECS[part][1]
    cx, cy = px * W * sc, (1 - py) * H * sc
    d.line([(cx - 10, cy), (cx + 10, cy)], fill=(255, 0, 255, 255), width=2)
    d.line([(cx, cy - 10), (cx, cy + 10)], fill=(255, 0, 255, 255), width=2)
    bg.save(OUT + "\\grid_" + part + ".png")
print("ok")

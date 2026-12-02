# -*- coding: utf-8 -*-
"""Smoke test for costume_lib: recolor / warp / overlay."""
import sys
sys.path.insert(0, r"E:\PUPPETEERS OF THE ABYSS\Tools\staging\costumes")

import numpy as np
from PIL import Image
import costume_lib as L

SRC = r"E:\PUPPETEERS OF THE ABYSS\Assets\Game\Resources\Art\player"
OUT = r"E:\PUPPETEERS OF THE ABYSS\Tools\staging\costumes\_scratch"

base = Image.open(SRC + r"\torso.png").convert("RGBA")

# ---- 1. recolor test (usher wine/gold) -------------------------------------
m = L.pal_from_hexes({
    "slate": "#4A1622", "teal": "#6E2430", "deep": "#2A0E16", "moss": "#5E4A28",
    "wine": "#B08A3E", "ember": "#C9A45C", "amber": "#E0C07A", "gold": "#D4B268",
    "candle": "#FFF1CE", "bone": "#EFE6D6", "porcelain": "#F6EFE2", "ink": "#0A0C10",
})
r = L.recolor(base, m)
r.save(OUT + r"\test_recolor.png")

# ---- 2. warp test ----------------------------------------------------------
w = L.warp_rows(r, 80, [(0.0, 1.0), (0.22, 1.28), (0.55, 0.94), (1.0, 1.05)])
w.save(OUT + r"\test_warp.png")

# ---- 3. overlay test -------------------------------------------------------
lay = L.Layer(base.size)
lay.poly([(18, 40), (46, 26), (66, 32), (60, 58), (30, 66)], L.PAL["gold"], smooth=True)
lay.ellipse(40, 46, 14, 10, L.PAL["amber"])
lay.line([(20, 80), (60, 70)], L.PAL["ink"], width=2)
ov = lay.image()
comp = L.over(r, L.add_outline(ov, 1.4))
comp.save(OUT + r"\test_overlay.png")

# side by side
sheet = Image.new("RGBA", (base.width * 4 + 40, base.height + 20), (40, 40, 48, 255))
for i, im in enumerate([base, r, w, comp]):
    sheet.alpha_composite(im, (10 + i * (base.width + 10), 10))
sheet.save(OUT + r"\test_sheet.png")
print("ok", L.silhouette_delta(base, w), L.opaque_fraction(r))

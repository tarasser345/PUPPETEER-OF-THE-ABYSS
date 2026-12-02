# -*- coding: utf-8 -*-
"""Scratch: recolor-only usher set + assembled rig preview."""
import sys
sys.path.insert(0, r"E:\PUPPETEERS OF THE ABYSS\Tools\staging\costumes")

from PIL import Image
import costume_lib as L

SRC = r"E:\PUPPETEERS OF THE ABYSS\Assets\Game\Resources\Art\player"
OUT = r"E:\PUPPETEERS OF THE ABYSS\Tools\staging\costumes\_scratch"

MAP = L.pal_from_hexes({
    "slate": "#4A1622", "teal": "#6E2430", "deep": "#2A0E16", "moss": "#5E4A28",
    "wine": "#B08A3E", "ember": "#C9A45C", "amber": "#E0C07A", "gold": "#D4B268",
    "candle": "#FFF1CE", "bone": "#EFE6D6", "porcelain": "#F6EFE2", "ink": "#0A0C10",
})

parts = {}
for part in L.CORE_PARTS:
    base = Image.open(SRC + "\\" + part + ".png").convert("RGBA")
    parts[part] = L.recolor(base, MAP)

# ---- preview assembly ----
PPU = 256.0


def blit(canvas, part, unit_x, unit_y, pivot, ground_y):
    px_x = unit_x * PPU
    px_y = unit_y * PPU
    left = px_x - pivot[0] * part.width
    bottom = px_y - pivot[1] * part.height
    pil_top = ground_y - bottom - part.height
    canvas.alpha_composite(part, (int(round(left)), int(round(pil_top))))


def rig_preview(parts, head_path, out_path, W=420, H=620, scarf=None):
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ox = W // 2
    ground = H - 40
    base_x = ox / PPU

    def U(x):
        return x + base_x

    for sgn in (-1, 1):
        hx = sgn * 0.12
        blit(canvas, parts["leg_upper"], U(hx), 0.98, (0.5, 1.0), ground)
        blit(canvas, parts["leg_lower"], U(hx), 0.98 - 0.52, (0.5, 1.0), ground)
        blit(canvas, parts["foot"], U(hx), 0.98 - 0.52 - 0.46, (0.35, 0.7), ground)
    blit(canvas, parts["torso"], U(0), 0.98, (0.5, 0.0), ground)
    if scarf is not None:
        blit(canvas, scarf, U(0.02), 0.98 + 0.62, (0.06, 0.55), ground)
    head = Image.open(head_path).convert("RGBA")
    blit(canvas, head, U(0), 0.98 + 0.74, (0.5, 0.0), ground)
    for sgn in (-1, 1):
        sx = sgn * 0.24
        blit(canvas, parts["arm_upper"], U(sx), 0.98 + 0.64, (0.5, 1.0), ground)
        blit(canvas, parts["arm_lower"], U(sx), 0.98 + 0.64 - 0.46, (0.5, 1.0), ground)
    bbox = canvas.getbbox()
    out = canvas.crop(bbox) if bbox else canvas
    bg = Image.new("RGBA", (out.width + 40, out.height + 40), (36, 38, 46, 255))
    bg.alpha_composite(out, (20, 20))
    bg.save(out_path)
    return out


rig_preview(parts, SRC + r"\head_staff.png", OUT + r"\test_usher_rig.png")

# parts sheet
names = L.CORE_PARTS
ims = [parts[n] for n in names]
cols = 3
pad = 10
w = max(i.width for i in ims)
h = max(i.height for i in ims)
rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGBA", (cols * (w + pad) + pad, rows * (h + pad) + pad), (40, 40, 48, 255))
for idx, im in enumerate(ims):
    x = pad + (idx % cols) * (w + pad) + (w - im.width) // 2
    y = pad + (idx // cols) * (h + pad) + (h - im.height) // 2
    sheet.alpha_composite(im, (x, y))
sheet.save(OUT + r"\test_usher_parts.png")
print("ok")

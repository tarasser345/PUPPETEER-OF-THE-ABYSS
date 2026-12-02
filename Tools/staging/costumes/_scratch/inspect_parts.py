# -*- coding: utf-8 -*-
"""Scratch: build a contact sheet of the existing base player parts + a rig preview."""
import os
from PIL import Image

SRC = r"E:\PUPPETEERS OF THE ABYSS\Assets\Game\Resources\Art\player"
OUT = r"E:\PUPPETEERS OF THE ABYSS\Tools\staging\costumes\_scratch"

files = [
    "torso.png", "arm_upper.png", "arm_lower.png", "leg_upper.png", "leg_lower.png",
    "foot.png", "scarf.png", "head.png", "head_boss.png", "head_richter.png",
    "head_bonnie.png", "head_brute.png", "head_staff.png", "baton.png", "blade.png",
]

ims = [Image.open(os.path.join(SRC, f)).convert("RGBA") for f in files]
cols = 5
pad = 10
w = max(i.width for i in ims)
h = max(i.height for i in ims)
rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGB", (cols * (w + pad) + pad, rows * (h + pad) + pad), (40, 40, 48))
for idx, (f, im) in enumerate(zip(files, ims)):
    x = pad + (idx % cols) * (w + pad) + (w - im.width) // 2
    y = pad + (idx // cols) * (h + pad) + (h - im.height) // 2
    sheet.paste(im, (x, y), im)
sheet.save(os.path.join(OUT, "base_parts.png"))
print("base_parts.png", sheet.size)

PPU = 256.0


def load(name):
    return Image.open(os.path.join(SRC, name)).convert("RGBA")


def blit(canvas, part, unit_x, unit_y, pivot, ground_y, scale=1.0):
    """Place a sprite so that its Unity pivot lands at (unit_x, unit_y) world units.
    Canvas y grows downward; ground line is ground_y (PIL y).
    """
    px_x = unit_x * PPU * scale
    px_y = unit_y * PPU * scale
    left = px_x - pivot[0] * part.width
    bottom = px_y - pivot[1] * part.height          # Unity y of sprite bottom edge
    pil_top = ground_y - bottom - part.height
    canvas.alpha_composite(part, (int(round(left)), int(round(pil_top))))


def rig_preview(head="head.png", weapon="blade.png", with_scarf=True, out_name="base_rig.png",
                tint=None):
    W, H = 420, 620
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # world origin at x = W/2, ground at H-40
    ox = W // 2
    ground = H - 40

    torso = load("torso.png")
    leg_u = load("leg_upper.png")
    leg_l = load("leg_lower.png")
    foot = load("foot.png")
    arm_u = load("arm_upper.png")
    arm_l = load("arm_lower.png")
    head_im = load(head)
    scarf_im = load("scarf.png") if with_scarf else None
    weap = load(weapon)

    base_x = ox / PPU  # unit x offset so that world x=0 is at ox

    def U(x):
        return x + base_x

    # legs (behind torso)
    for sgn in (-1, 1):
        hipx = sgn * 0.12
        blit(canvas, leg_u, U(hipx), 0.98, (0.5, 1.0), ground)
        blit(canvas, leg_l, U(hipx), 0.98 - 0.52, (0.5, 1.0), ground)
        blit(canvas, foot, U(hipx), 0.98 - 0.52 - 0.46, (0.35, 0.7), ground)
    # torso (pivot 0.5, 0 at hips)
    blit(canvas, torso, U(0.0), 0.98, (0.5, 0.0), ground)
    # scarf
    if scarf_im is not None:
        blit(canvas, scarf_im, U(0.02), 0.98 + 0.62, (0.06, 0.55), ground)
    # head at neck
    blit(canvas, head_im, U(0.0), 0.98 + 0.74, (0.5, 0.0), ground)
    # arms
    for sgn in (-1, 1):
        sx = sgn * 0.24
        blit(canvas, arm_u, U(sx), 0.98 + 0.64, (0.5, 1.0), ground)
        blit(canvas, arm_l, U(sx), 0.98 + 0.64 - 0.46, (0.5, 1.0), ground)
        if sgn > 0:
            blit(canvas, weap, U(sx), 0.98 + 0.64 - 0.46 - 0.40, (0.5, 0.0), ground)

    if tint is not None:
        r, g, b = tint
        px = canvas.load()
        for y in range(canvas.height):
            for x in range(canvas.width):
                pr, pg, pb, pa = px[x, y]
                if pa:
                    px[x, y] = (int(pr * r), int(pg * g), int(pb * b), pa)
    bbox = canvas.getbbox()
    canvas = canvas.crop(bbox) if bbox else canvas
    canvas.save(os.path.join(OUT, out_name))
    print(out_name, canvas.size)


rig_preview(out_name="base_rig.png")
rig_preview(head="head_boss.png", out_name="base_rig_boss.png")
rig_preview(head="head_richter.png", out_name="base_rig_richter.png", tint=(0.72, 0.7, 0.66))
rig_preview(head="head_bonnie.png", out_name="base_rig_bonnie.png", tint=(0.9, 0.78, 0.7))

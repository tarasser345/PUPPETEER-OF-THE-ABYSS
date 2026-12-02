#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Head art pass for Puppeteers of the Abyss (staging only).

Paints full 160x160 RGBA heads for the "white circles" characters, in the same
ink-and-amber language as the shipped player/head*.png sprites and the costume
package: porcelain masks, brass / leather / iron, hairline cracks, stitched
repairs, dark ink contour, light watercolour grain.

Contract shared with the shipped heads:
  canvas 160x160 RGBA, PPU 256, pivot P.Head = (0.5, 0) (bottom-centre neck).
  The neck stem is dark and flat-sided and touches the bottom edge, so it plugs
  into the torso collar exactly like player/head.png.

Run (PIL / numpy runtime):
  python Tools/staging/heads/src/gen_heads.py            # all heads
  python Tools/staging/heads/src/gen_heads.py usher boss # selected ids

Outputs go to Tools/staging/heads/ only.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import heads_lib as L  # noqa: E402
from heads_lib import (  # noqa: E402
    AMBER, BONE, CANDLE, DEEP, EMBER, GOLD, INK, MOSS, PORCELAIN, SLATE, TEAL,
    WINE, RGBA, B, W, P, SS, add_glow, add_glow_final, arc, blur_mask, brass_band, catmull_rom,
    draw_brow, draw_crack, draw_eye, draw_kintsugi, draw_mouth, draw_neck,
    draw_nose, draw_stitches, ellipse, ellipse_points, eye_glow, face_outline,
    filled_ellipse, finish_head, gradient_mask, imask, line, metal_panel, mix,
    new_canvas, paint_face, paint_mask, poly, poly_mask, rivets, shade, smooth,
)

OUT = HERE.parent
PREVIEW = OUT / "preview"

# ---------------------------------------------------------------------------
# tiny shared shape helpers
# ---------------------------------------------------------------------------


def chip(d, pts, lip_alpha=170):
    """A broken porcelain chip: dark void + pale fractured lip."""
    poly(d, pts, mix(INK, SLATE, 0.2))
    line(d, pts + [pts[0]], mix(PORCELAIN, CANDLE, 0.35), 0.75, lip_alpha)


def seam(d, pts, color=None, width=1.0, alpha=190, stitch=True, stitch_color=None,
         dash=3.0, gap=2.6):
    color = color or mix(INK, WINE, 0.2)
    dense = catmull_rom(pts, samples=10)
    line(d, dense, color, width, alpha)
    if stitch:
        draw_stitches(d, dense, stitch_color or mix(BONE, GOLD, 0.3),
                      width=0.55, dash=dash, gap=gap, alpha=105)


def ribbon_poly(centerline, widths, samples=14):
    """Build an open ribbon polygon (returned in target-space coordinates)."""
    dense = catmull_rom(centerline, samples=samples)
    if len(widths) == 2:
        wd = np.linspace(widths[0], widths[1], len(dense)).tolist()
    else:
        wd = np.interp(np.linspace(0, 1, len(dense)),
                       np.linspace(0, 1, len(widths)), widths).tolist()
    up, lo = [], []
    n = len(dense)
    for i, (x, y) in enumerate(dense):
        if i == 0:
            dx, dy = dense[1][0] - x, dense[1][1] - y
        elif i == n - 1:
            dx, dy = x - dense[-2][0], y - dense[-2][1]
        else:
            dx, dy = dense[i + 1][0] - dense[i - 1][0], dense[i + 1][1] - dense[i - 1][1]
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln, dx / ln
        up.append((x + nx * wd[i], y + ny * wd[i]))
        lo.append((x - nx * wd[i], y - ny * wd[i]))
    return up + list(reversed(lo)), dense, wd


def draw_ribbon(d, centerline, widths, color, stripe=None, stripe_every=0.22,
                stripe_width=0.45, samples=14):
    poly_pts, dense, wd = ribbon_poly(centerline, widths, samples)
    d.polygon(P(poly_pts), fill=RGBA(color))
    if stripe:
        t = 0.0
        while t < 0.95:
            idx = int(t * (len(dense) - 1))
            x, y = dense[idx]
            # local normal for the stripe bar
            i0, i1 = max(0, idx - 1), min(len(dense) - 1, idx + 1)
            dx, dy = dense[i1][0] - dense[i0][0], dense[i1][1] - dense[i0][1]
            ln = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / ln, dx / ln
            w = max(1.2, wd[idx] * 0.86)
            line(d, [(x + nx * w, y + ny * w), (x - nx * w, y - ny * w)],
                 stripe, stripe_width, 235)
            t += stripe_every
    return dense


def ruff_band(d, cx, cy, half_w, color_a, color_b, edge=None, petal=8.2,
              rows=2, alpha=255):
    """Scalloped ruff around the neck: two offset rows of round petals."""
    edge = edge or mix(INK, color_a, 0.2)
    xs = np.linspace(cx - half_w, cx + half_w, int(half_w * 2 // (petal * 1.35)) + 1)
    for r in range(rows):
        yy = cy + r * petal * 1.05
        for i, x in enumerate(xs):
            col = color_a if (i + r) % 2 == 0 else color_b
            if r == 0:
                ellipse(d, x, yy, petal * 0.92, petal * (0.78 if i % 2 else 0.95),
                        fill=col, alpha=alpha)
            else:
                ellipse(d, x + (xs[1] - xs[0]) * 0.5 if len(xs) > 1 else x,
                        yy, petal * 0.8, petal * 0.72, fill=col, alpha=alpha)
    line(d, [(xs[0], cy - 1), (xs[-1], cy - 1)], edge, 1.0, 170)
    return xs


# ---------------------------------------------------------------------------
# 1. head_usher - doorman / keykeeper: shako, brass badge, waxed moustache
# ---------------------------------------------------------------------------


def make_head_usher():
    seed = 3101
    hi = new_canvas()
    hi = draw_neck(hi, width=36, top=116, seed=seed)
    d = ImageDraw.Draw(hi)

    # collar behind the chin (wine with gold piping)
    collar = [(46, 151), (50, 122), (62, 110), (80, 116), (98, 110),
              (110, 122), (114, 151)]
    poly(d, collar, mix(WINE, INK, 0.5))
    line(d, [(50, 124), (62, 112), (80, 118), (98, 112), (110, 124)],
         mix(AMBER, GOLD, 0.25), 1.1, 175)
    line(d, [(47, 148), (48, 128)], mix(INK, WINE, 0.3), 0.8, 120)
    # cravat fold under the chin
    line(d, [(68, 126), (80, 136), (92, 126)], mix(WINE, EMBER, 0.15), 1.0, 120)

    # face
    hi, fmask = paint_face(hi, 80, 44, 134, 48, "mask", seed=seed,
                           cool=0.36, warm=0.34, mottle=10)
    d = ImageDraw.Draw(hi)

    # stern eyes, brows, nose
    hi = draw_eye(hi, 60, 84, "slot", seed=seed + 1, glow=True)
    hi = draw_eye(hi, 100, 84, "slot", seed=seed + 2, glow=True)
    d = ImageDraw.Draw(hi)
    draw_brow(d, 60, 72, half=14, tilt=4.0, width=2.0, alpha=215)
    draw_brow(d, 100, 72, half=14, tilt=-4.0, width=2.0, alpha=215)
    draw_nose(d, 80, 92, length=15, width=1.3)

    # waxed moustache whose tips droop: strict, not a smile
    must_l = [(80, 104), (72, 103.4), (64, 103), (59, 105), (57, 110)]
    must_r = [(80, 104), (88, 103.4), (96, 103), (101, 105), (103, 110)]
    for m in (must_l, must_r):
        line(d, catmull_rom(m, samples=10), mix(INK, WINE, 0.15), 2.4, 245)
        line(d, [(x, y - 1.0) for x, y in catmull_rom(m, samples=10)],
             mix(SLATE, BONE, 0.25), 0.55, 80)
    # strict mouth under the moustache
    draw_mouth(d, 80, 117, width=22, curve=-0.6, thickness=1.7, alpha=220)
    line(d, [(80, 104), (80, 112)], mix(INK, WINE, 0.1), 0.8, 120)
    # small imperial beard at the chin
    beard = [(74, 122), (80, 120), (86, 122), (84, 130), (80, 134), (76, 130)]
    poly(d, beard, mix(INK, WINE, 0.2), 205)
    line(d, [(78, 124), (80, 133)], mix(SLATE, BONE, 0.2), 0.5, 80)
    line(d, [(82, 124), (80, 133)], mix(SLATE, BONE, 0.2), 0.5, 70)

    # shako (кивер): body, brass band, badge, visor
    hat = [(54, 3), (106, 3), (114, 34), (116, 45), (44, 45), (46, 34)]
    poly(d, hat, mix(SLATE, DEEP, 0.35))
    poly(d, [(54, 3), (72, 3), (70, 45), (46, 45), (47, 34)], mix(DEEP, INK, 0.2), 120)
    line(d, [(105, 5), (112, 34), (113, 43)], mix(AMBER, SLATE, 0.4), 1.0, 95)
    line(d, [(54, 4), (106, 4)], mix(SLATE, BONE, 0.25), 1.0, 170)
    line(d, [(80, 4), (80, 42)], mix(INK, DEEP, 0.15), 0.8, 150)
    line(d, [(58, 5), (55, 44)], mix(INK, DEEP, 0.1), 0.7, 140)
    line(d, [(102, 5), (106, 44)], mix(INK, DEEP, 0.1), 0.7, 140)
    # cap cord: brass chain looping from the badge to the left side
    line(d, catmull_rom([(70, 22), (54, 26), (47, 32)], samples=8),
         mix(GOLD, AMBER, 0.2), 0.7, 170)
    for x, y in ((61, 24.5), (55, 27.5), (49, 31)):
        ellipse(d, x, y, 1.0, 1.0, fill=mix(GOLD, CANDLE, 0.2))
    brass_band(d, 45, 115, 34, 43, seed=seed + 3)
    line(d, [(45, 33.4), (115, 33.4)], mix(GOLD, INK, 0.2), 0.7, 180)
    # brass badge with a keyhole
    ellipse(d, 80, 22, 10.2, 10.2, fill=mix(GOLD, INK, 0.12))
    ellipse(d, 80, 22, 10.2, 10.2, outline=mix(GOLD, INK, 0.35), width=1.0,
            outline_alpha=230)
    ellipse(d, 80, 22, 7.8, 7.8, outline=mix(AMBER, CANDLE, 0.25), width=0.7,
            outline_alpha=150)
    ellipse(d, 80, 18.6, 2.4, 2.4, fill=INK)
    poly(d, [(78.6, 20), (81.4, 20), (82.1, 26.6), (77.9, 26.6)], INK)
    arc(d, 80, 22, 7.0, 7.0, 195, 335, mix(CANDLE, AMBER, 0.35), 0.8, 150)
    rivets(d, [66, 72, 88, 94], 33.0, r=0.9, alpha=190)
    # visor
    visor = [(33, 45), (44, 42), (80, 47.5), (116, 42), (127, 45),
             (125, 53), (80, 58), (35, 53)]
    poly(d, visor, mix(DEEP, INK, 0.3))
    line(d, [(33, 45), (80, 47.5), (127, 45)], mix(GOLD, INK, 0.2), 1.2, 220)
    line(d, [(35, 52.4), (80, 57), (125, 52.4)], mix(INK, DEEP, 0.1), 1.0, 210)
    line(d, [(40, 46.5), (80, 50.6), (120, 46.5)], mix(SLATE, BONE, 0.28), 0.6, 90)
    # soft shadow cast by the visor on the forehead
    visor_shadow = poly_mask(hi.size, [(38, 51), (80, 57), (122, 51), (116, 64),
                                       (80, 68), (44, 64)])
    hi = paint_mask(hi, imask(blur_mask(visor_shadow, 3.0), fmask),
                    mix(SLATE, INK, 0.35), 0.42)
    d = ImageDraw.Draw(hi)

    # gold piping on the collar front corners
    line(d, [(47, 148), (51, 124)], mix(GOLD, AMBER, 0.3), 0.8, 150)
    line(d, [(113, 148), (109, 124)], mix(GOLD, AMBER, 0.3), 0.8, 150)

    # cracks, chips, wear
    draw_crack(d, [(110, 58), (106, 66), (111, 73)], width=0.9, alpha=150,
               highlight=mix(PORCELAIN, CANDLE, 0.4), hl_alpha=55)
    draw_crack(d, [(118, 96), (113, 104), (116, 112), (110, 119)], width=1.1,
               alpha=170, highlight=mix(PORCELAIN, CANDLE, 0.4), hl_alpha=60)
    chip(d, [(40, 102), (45, 97), (49, 102), (46, 108), (41, 109)])
    line(d, [(41, 107), (38, 111), (39, 115)], mix(INK, WINE, 0.25), 0.7, 130)
    draw_crack(d, [(46, 60), (51, 66), (48, 72)], width=0.7, alpha=120,
               highlight=None)
    hi = paint_mask(hi, blur_mask(poly_mask(hi.size, [(58, 132), (70, 124),
                                                     (92, 124), (104, 134),
                                                     (100, 148), (62, 148)]), 4),
                    mix(SLATE, INK, 0.5), 0.22)
    d = ImageDraw.Draw(hi)
    return finish_head(hi, seed, neck_width=36, scratches=13)


# ---------------------------------------------------------------------------
# 2. head_porter - flat cap, broad jaw, stubble, scar + bandage, leather collar
# ---------------------------------------------------------------------------


def make_head_porter():
    seed = 3202
    hi = new_canvas()
    hi = draw_neck(hi, width=44, top=114, seed=seed)
    d = ImageDraw.Draw(hi)

    # leather collar with rivets + buckle, behind the jaw
    collar = [(44, 152), (49, 118), (62, 106), (80, 112), (98, 106),
              (111, 118), (116, 152)]
    poly(d, collar, mix(INK, WINE, 0.42))
    line(d, [(49, 120), (62, 108), (80, 114), (98, 108), (111, 120)],
         mix(GOLD, INK, 0.15), 1.3, 210)
    draw_stitches(d, catmull_rom([(51, 124), (64, 113), (80, 119), (96, 113),
                                  (109, 124)], samples=8),
                  mix(BONE, GOLD, 0.35), width=0.55, dash=2.6, gap=3.2, alpha=90)
    for x, y in ((56, 134), (104, 134)):
        ellipse(d, x, y, 1.6, 1.6, fill=mix(GOLD, AMBER, 0.2))
        ellipse(d, x - 0.4, y - 0.4, 0.5, 0.5, fill=CANDLE, alpha=160)
    d.rectangle(B(80, 140, 5.5, 4.2), fill=RGBA(mix(INK, WINE, 0.3)))
    d.rectangle(B(80, 140, 5.5, 4.2), outline=RGBA(mix(GOLD, INK, 0.15)), width=W(1.0))
    line(d, [(80, 136), (80, 144)], mix(GOLD, AMBER, 0.2), 0.7, 160)

    # broad, heavy face
    hi, fmask = paint_face(hi, 80, 38, 134, 54, "wide", seed=seed,
                           base_dark=mix(SLATE, BONE, 0.52),
                           base_light=mix(PORCELAIN, CANDLE, 0.12),
                           cool=0.34, warm=0.30, mottle=13, chin_shadow=0.4)
    d = ImageDraw.Draw(hi)

    # ears, tucked under the cap
    for sx in (-1, 1):
        ellipse(d, 80 + sx * 53, 88, 7.5, 12.0, fill=mix(BONE, SLATE, 0.32))
        ellipse(d, 80 + sx * 53, 88, 4.2, 7.0, outline=mix(SLATE, WINE, 0.25),
                width=0.7, outline_alpha=120)

    # cheekbone shadow to keep the face from reading as a white ball
    sh = Image.new("L", hi.size, 0)
    sd = ImageDraw.Draw(sh)
    sd.ellipse(B(80, 98, 44, 15), fill=90)
    sd.ellipse(B(52, 84, 14, 10), fill=70)
    hi = paint_mask(hi, imask(blur_mask(sh, 4.0),
                              poly_mask(hi.size, face_outline(80, 38, 134, 54, "wide"))),
                    mix(SLATE, WINE, 0.18), 0.3)
    d = ImageDraw.Draw(hi)

    # stubble: short bristles over jaw / upper lip / chin
    rng = random.Random(seed + 9)
    for _ in range(220):
        side = -1 if rng.random() < 0.5 else 1
        x = 80 + side * rng.uniform(14, 49)
        y = rng.uniform(96, 129) - abs(x - 80) * rng.uniform(0.0, 0.12)
        a = rng.randint(30, 95)
        line(d, [(x, y), (x + rng.uniform(-0.8, 0.8), y + rng.uniform(0.8, 2.0))],
             mix(SLATE, INK, 0.35), 0.45, a)
    for _ in range(34):
        x = 80 + rng.uniform(-17, 17)
        y = rng.uniform(108, 118)
        line(d, [(x, y), (x + rng.uniform(-0.5, 0.5), y + 1.3)],
             mix(SLATE, INK, 0.3), 0.4, rng.randint(25, 60))

    # hard eyes and heavy brows
    hi = draw_eye(hi, 57, 82, "slot", seed=seed + 1, glow=True)
    hi = draw_eye(hi, 103, 82, "slot", seed=seed + 2, glow=True)
    d = ImageDraw.Draw(hi)
    draw_brow(d, 57, 69, half=16, tilt=4.6, width=2.4, alpha=225, arch=1.6)
    draw_brow(d, 103, 69, half=16, tilt=-4.6, width=2.4, alpha=225, arch=1.6)
    draw_nose(d, 80, 92, length=17, width=1.8)
    draw_mouth(d, 80, 112, width=27, curve=-2.2, thickness=2.0, alpha=228)
    line(d, [(73, 117), (80, 119), (88, 117)], mix(INK, WINE, 0.3), 1.0, 130)
    line(d, [(80, 102), (80, 107)], mix(SLATE, WINE, 0.25), 0.8, 90)
    line(d, [(60, 122), (70, 128), (80, 130), (90, 128), (100, 122)],
         mix(SLATE, WINE, 0.2), 0.8, 55)
    # scar across the left cheek, stitched
    scar = [(44, 88), (52, 96), (57, 108), (63, 120)]
    line(d, catmull_rom(scar, samples=8), mix(BONE, CANDLE, 0.2), 1.15, 160)
    line(d, [(x + 0.8, y) for x, y in catmull_rom(scar, samples=8)],
         mix(SLATE, WINE, 0.3), 0.5, 95)
    for sx, sy in ((49, 93), (56, 108), (62, 119)):
        line(d, [(sx - 2.2, sy - 0.8), (sx + 2.0, sy + 1.0)],
             mix(BONE, GOLD, 0.3), 0.55, 125)

    # bandage: wraps over the right brow, then down around the temple
    line(d, [(76, 66), (94, 70), (114, 74), (130, 82)], mix(SLATE, INK, 0.3),
         2.4, 70)
    band = [(74, 58), (90, 55), (108, 57), (124, 63), (133, 70),
            (131, 79), (116, 71), (98, 66), (80, 64)]
    poly(d, band, mix(BONE, MOSS, 0.17))
    line(d, band + [band[0]], mix(INK, SLATE, 0.1), 0.9, 215)
    wrap = [(130, 68), (138, 73), (139, 86), (133, 97), (125, 102),
            (121, 94), (127, 86), (127, 76)]
    poly(d, wrap, mix(BONE, MOSS, 0.2))
    line(d, wrap + [wrap[0]], mix(INK, SLATE, 0.1), 0.8, 200)
    # folds + dirty edges
    line(d, [(79, 61), (94, 58.6), (110, 61), (124, 66)], mix(SLATE, INK, 0.32),
         0.6, 145)
    line(d, [(78, 64), (94, 62), (110, 64), (122, 69)], mix(CANDLE, PORCELAIN, 0.35),
         0.5, 75)
    line(d, [(132, 76), (135, 86), (130, 95)], mix(SLATE, INK, 0.3), 0.55, 120)
    line(d, [(86, 58), (98, 59), (110, 62)], mix(INK, MOSS, 0.2), 0.7, 110)
    # knot + loose tails at the right temple
    filled_ellipse(hi, 134, 81, 3.6, 3.2, mix(BONE, MOSS, 0.25))
    d = ImageDraw.Draw(hi)
    ellipse(d, 134, 81, 3.6, 3.2, outline=mix(INK, BONE, 0.2), width=0.6,
            outline_alpha=190)
    line(d, [(136, 84), (140, 90), (137, 97)], mix(BONE, GOLD, 0.2), 0.9, 145)
    line(d, [(133, 84), (135, 92), (131, 99)], mix(BONE, GOLD, 0.2), 0.8, 125)

    # flat cap: low dome, short brim, button
    cap = [(25, 36), (28, 18), (40, 7), (62, 2), (92, 2), (112, 8),
           (126, 20), (129, 36), (120, 40), (40, 40)]
    poly(d, cap, mix(WINE, INK, 0.52))
    poly(d, [(25, 36), (28, 18), (40, 7), (62, 2), (66, 40), (40, 40)],
         mix(INK, WINE, 0.25), 110)
    line(d, [(28, 18), (40, 7), (62, 2), (92, 2), (112, 8), (126, 20)],
         mix(AMBER, SLATE, 0.4), 1.0, 95)
    line(d, [(33, 30), (44, 14), (64, 7), (92, 7), (114, 15), (124, 28)],
         mix(BONE, AMBER, 0.4), 0.7, 55)
    for x in (52, 68, 88, 104):
        line(d, [(x, 5), (x + (x - 80) * 0.08, 38)], mix(INK, WINE, 0.25), 0.6, 110)
    # brim (short, jutting to the right)
    brim = [(108, 32), (126, 33), (140, 41), (136, 47), (118, 43), (104, 39)]
    poly(d, brim, mix(WINE, INK, 0.6))
    line(d, [(108, 33), (126, 34), (139, 41)], mix(AMBER, WINE, 0.4), 0.9, 150)
    line(d, [(110, 40), (126, 41), (134, 45)], mix(INK, WINE, 0.2), 0.8, 190)
    ellipse(d, 79, 9, 2.6, 2.2, fill=mix(GOLD, INK, 0.2))
    ellipse(d, 78.6, 8.4, 0.9, 0.7, fill=CANDLE, alpha=170)
    line(d, [(30, 36), (62, 38), (98, 38), (128, 35)], mix(INK, WINE, 0.35), 1.6, 210)

    # cracked cheek + chipped porcelain at the jawline
    draw_crack(d, [(96, 96), (92, 102), (95, 108)], width=0.9, alpha=145,
               highlight=mix(PORCELAIN, CANDLE, 0.4), hl_alpha=45)
    chip(d, [(116, 104), (121, 100), (124, 106), (120, 111)])
    chip(d, [(62, 122), (67, 119), (69, 124), (65, 128)])
    # grime at the neck and lower jaw
    hi = paint_mask(hi, blur_mask(poly_mask(hi.size, [(58, 130), (72, 122),
                                                     (94, 122), (108, 132),
                                                     (104, 150), (60, 150)]), 5),
                    mix(SLATE, INK, 0.5), 0.28)
    d = ImageDraw.Draw(hi)
    return finish_head(hi, seed, neck_width=44, scratches=18, rim=105)


# ---------------------------------------------------------------------------
# 3. head_conductor - high opera collar, pince-nez, thin moustache, ivory/black
# ---------------------------------------------------------------------------


def make_head_conductor():
    seed = 3303
    hi = new_canvas()
    hi = draw_neck(hi, width=30, top=116, seed=seed)
    d = ImageDraw.Draw(hi)

    # high stand-up collar: narrow pointed panels rising from a collar band
    band = [(34, 152), (40, 132), (58, 124), (80, 130), (102, 124), (120, 132),
            (126, 152)]
    poly(d, band, mix(DEEP, INK, 0.25))
    line(d, [(40, 133), (58, 125), (80, 131), (102, 125), (120, 133)],
         mix(WINE, EMBER, 0.15), 1.6, 180)
    panel_outer = [(28, 133), (24, 106), (24, 76), (27, 52), (34, 38)]
    panel_inner = [(44, 42), (46, 74), (45, 104), (42, 131)]
    for pts in (panel_outer + panel_inner,
                [(160 - x, y) for x, y in panel_outer + panel_inner]):
        poly(d, pts, mix(DEEP, INK, 0.25))
        i0 = len(panel_outer)
        inner = pts[i0:]
        outer = pts[:i0]
        line(d, inner, mix(WINE, INK, 0.2), 2.3, 220)
        line(d, outer, mix(GOLD, AMBER, 0.28), 0.85, 200)
        for k in range(2):
            y0 = 62 + k * 18
            line(d, [(outer[1][0] + 2 + k * 2, y0), (inner[1][0] - 2, y0 + 8)],
                 mix(INK, SLATE, 0.3), 0.6, 110)
        ellipse(d, outer[4][0] + 2, outer[4][1] + 16, 1.1, 1.1,
                fill=mix(GOLD, AMBER, 0.2))

    # narrow mask face
    hi, fmask = paint_face(hi, 80, 36, 132, 44, "narrow", seed=seed,
                           base_dark=mix(SLATE, BONE, 0.5),
                           base_light=mix(PORCELAIN, CANDLE, 0.12),
                           cool=0.34, warm=0.32, mottle=8)
    d = ImageDraw.Draw(hi)

    # slicked black hair with a centre part and short sideburns
    hair = [(50, 38), (54, 26), (66, 20), (80, 22), (94, 20), (106, 26),
            (111, 38), (108, 46), (100, 40), (92, 36), (80, 38), (68, 36),
            (60, 40), (53, 46)]
    poly(d, hair, mix(DEEP, INK, 0.3))
    line(d, [(80, 23), (79, 37), (77, 44)], mix(INK, SLATE, 0.2), 0.8, 160)
    line(d, [(57, 31), (68, 25), (80, 26)], mix(SLATE, TEAL, 0.35), 0.7, 80)
    for sx in (-1, 1):
        poly(d, [(80 + sx * 32, 42), (80 + sx * 37, 56), (80 + sx * 35, 68),
                 (80 + sx * 30, 64), (80 + sx * 29, 52)],
             mix(DEEP, INK, 0.25))

    # thin arched brows below the hairline
    draw_brow(d, 60, 70, half=12, tilt=1.4, width=1.3, alpha=175, arch=2.8)
    draw_brow(d, 100, 70, half=12, tilt=-1.4, width=1.3, alpha=175, arch=2.8)
    hi = draw_eye(hi, 60, 82, "slot", seed=seed + 1, glow=True)
    hi = draw_eye(hi, 100, 82, "slot", seed=seed + 2, glow=True)
    d = ImageDraw.Draw(hi)
    draw_nose(d, 80, 89, length=16, width=1.1, alpha=120)

    # pince-nez: two brass rings, bridge, chain
    for cx in (60, 100):
        ellipse(d, cx, 82, 9.4, 9.4, outline=mix(GOLD, AMBER, 0.2), width=1.2,
                outline_alpha=245)
        ellipse(d, cx, 82, 8.1, 8.1, outline=mix(GOLD, INK, 0.28), width=0.6,
                outline_alpha=160)
        arc(d, cx, 82, 9.6, 9.6, 205, 320, mix(CANDLE, GOLD, 0.4), 0.65, 130)
        arc(d, cx - 1, 81, 6.4, 6.0, 200, 300, mix(CANDLE, PORCELAIN, 0.4),
            0.55, 80)
    line(d, [(69.5, 81.5), (74.0, 79.6), (86.0, 79.6), (90.5, 81.5)],
         mix(GOLD, INK, 0.15), 0.9, 220)
    chain = [(109.4, 84.5), (114, 94), (112, 103), (116, 112)]
    line(d, catmull_rom(chain, samples=8), mix(GOLD, INK, 0.1), 0.7, 190)
    for x, y in ((112.5, 97.5), (113.2, 102.5), (114.6, 107.5)):
        ellipse(d, x, y, 1.1, 1.1, fill=mix(GOLD, AMBER, 0.2))

    # thin moustache, neat goatee and a dry mouth
    line(d, [(80, 103), (72, 104), (64, 102), (59, 98)], mix(INK, WINE, 0.1),
         2.4, 250)
    line(d, [(80, 103), (88, 104), (96, 102), (101, 98)], mix(INK, WINE, 0.1),
         2.4, 250)
    line(d, [(59, 98), (56, 101)], mix(INK, WINE, 0.1), 1.4, 230)
    line(d, [(101, 98), (104, 101)], mix(INK, WINE, 0.1), 1.4, 230)
    goatee = [(72, 116), (80, 114), (88, 116), (86, 123), (80, 127), (74, 123)]
    poly(d, goatee, mix(INK, WINE, 0.22), 225)
    for x0, x1 in ((74, 77), (80, 80), (86, 83)):
        line(d, [(x0, 118), (x1, 125)], mix(SLATE, BONE, 0.22), 0.5, 85)
    draw_mouth(d, 80, 110, width=20, curve=-0.8, thickness=1.6, alpha=215)
    line(d, [(77, 115), (80, 117)], mix(INK, WINE, 0.2), 0.7, 120)

    # ivory shirt front + a white tie (conductor's uniform) + brass pin
    shirt = [(61, 130), (80, 121), (99, 130), (97, 144), (80, 150), (63, 144)]
    poly(d, shirt, mix(BONE, PORCELAIN, 0.4))
    line(d, [(61, 130), (80, 121), (99, 130)], mix(INK, SLATE, 0.2), 0.9, 195)
    line(d, [(64, 136), (80, 131), (96, 136)], mix(SLATE, BONE, 0.3), 0.6, 110)
    bow_l = [(63, 129), (75, 126), (78, 133), (72, 140), (63, 137)]
    bow_r = [(97, 129), (85, 126), (82, 133), (88, 140), (97, 137)]
    for wing in (bow_l, bow_r):
        poly(d, wing, mix(PORCELAIN, BONE, 0.25))
        line(d, wing + [wing[0]], mix(INK, SLATE, 0.25), 0.8, 210)
        line(d, wing[1:4], mix(CANDLE, PORCELAIN, 0.3), 0.5, 90)
    filled_ellipse(hi, 80, 133, 3.6, 4.2, mix(PORCELAIN, CANDLE, 0.2))
    d = ImageDraw.Draw(hi)
    ellipse(d, 80, 133, 3.6, 4.2, outline=mix(INK, SLATE, 0.25), width=0.7,
            outline_alpha=210)
    ellipse(d, 80, 133, 1.4, 1.6, fill=mix(GOLD, AMBER, 0.25))
    ellipse(d, 79.6, 132.4, 0.5, 0.5, fill=CANDLE, alpha=170)

    # cracks / porcelain wear
    draw_crack(d, [(44, 58), (49, 54), (47, 48)], width=0.8, alpha=140,
               highlight=None)
    draw_crack(d, [(114, 96), (110, 103), (113, 110), (108, 116)], width=1.0,
               alpha=160, highlight=mix(PORCELAIN, CANDLE, 0.4), hl_alpha=50)
    chip(d, [(44, 84), (48, 80), (52, 85), (49, 89), (45, 88)])
    hi = paint_mask(hi, blur_mask(poly_mask(hi.size, [(60, 128), (72, 120),
                                                     (92, 120), (104, 130),
                                                     (100, 146), (64, 146)]), 4),
                    mix(SLATE, INK, 0.5), 0.24)
    d = ImageDraw.Draw(hi)
    return finish_head(hi, seed, neck_width=30, scratches=11, rim=130)


# ---------------------------------------------------------------------------
# 4. head_violinist - sideburns, scar, bow behind the shoulder, tired gaze
# ---------------------------------------------------------------------------


def make_head_violinist():
    seed = 3404
    hi = new_canvas()
    hi = draw_neck(hi, width=32, top=116, seed=seed)
    d = ImageDraw.Draw(hi)

    # violin bow leaning along the left side: stick + horsehair with a real gap
    stick = [(11, 150), (14, 121), (18, 87), (23, 55), (27, 29)]
    dense_stick = catmull_rom(stick, samples=12)
    line(d, dense_stick, mix(WINE, INK, 0.4), 2.8, 250)
    line(d, [(x + 1.5, y + 0.5) for x, y in dense_stick],
         mix(AMBER, GOLD, 0.35), 0.9, 135)
    hairline = [(23, 145), (26, 118), (31, 86), (36, 55), (38, 33)]
    dense_hair = catmull_rom(hairline, samples=12)
    line(d, dense_hair, mix(BONE, CANDLE, 0.3), 1.3, 170)
    line(d, [(x + 0.5, y) for x, y in dense_hair], mix(SLATE, BONE, 0.2), 0.4, 85)
    # ties between stick and horsehair make the bow read as a bow
    for idx in (2, 5, 8, 11):
        a = dense_stick[min(idx, len(dense_stick) - 1)]
        b = dense_hair[min(idx, len(dense_hair) - 1)]
        line(d, [a, b], mix(WINE, INK, 0.25), 0.55, 170)
    # tip and frog (kept above the bottom edge: the neck plug must stay clear)
    poly(d, [(24, 31), (30, 25), (33, 31), (28, 37)], mix(GOLD, INK, 0.2))
    poly(d, [(9, 146), (17, 144), (18, 152), (11, 153)], mix(DEEP, INK, 0.2))
    ellipse(d, 13, 147, 1.9, 1.9, fill=mix(GOLD, AMBER, 0.2))
    # a loose horsehair strand
    line(d, [(22, 114), (26, 108), (24, 101)], mix(BONE, GOLD, 0.3), 0.5, 90)

    # worn tail-coat collar: very dark, gold/amber piping (not hair)
    collar_l = [(28, 152), (34, 126), (48, 112), (62, 120), (58, 144), (48, 156)]
    collar_r = [(132, 152), (126, 126), (112, 108), (99, 120), (103, 146),
                (112, 156)]
    for c in (collar_l, collar_r):
        poly(d, c, mix(INK, WINE, 0.32))
        line(d, c[:4], mix(AMBER, WINE, 0.3), 1.0, 150)
        line(d, c[3:6], mix(GOLD, INK, 0.25), 0.7, 120)
    # torn lapel + patch, clearly on the coat, not on the hair
    poly(d, [(38, 130), (54, 124), (58, 136), (48, 145), (37, 142)],
         mix(WINE, AMBER, 0.1), 235)
    draw_stitches(d, catmull_rom([(39, 132), (50, 128), (56, 135), (48, 143),
                                  (38, 140)], samples=6),
                  mix(BONE, GOLD, 0.35), width=0.55, dash=2.2, gap=2.6, alpha=115)
    line(d, [(38, 130), (54, 124)], mix(INK, WINE, 0.2), 0.7, 180)
    line(d, [(125, 126), (120, 119), (123, 111)], mix(INK, WINE, 0.2), 0.8, 170)
    line(d, [(123, 111), (120, 104)], mix(BONE, GOLD, 0.25), 0.5, 100)

    # narrow, tired face
    hi, fmask = paint_face(hi, 80, 34, 132, 42, "narrow", seed=seed,
                           base_dark=mix(SLATE, BONE, 0.48),
                           base_light=mix(PORCELAIN, CANDLE, 0.12),
                           cool=0.36, warm=0.34, mottle=10, chin_shadow=0.4)
    d = ImageDraw.Draw(hi)

    # long dark hair + sideburns
    hair = [(42, 40), (46, 28), (58, 22), (80, 24), (100, 22), (112, 28),
            (118, 40), (112, 44), (100, 36), (80, 34), (60, 36), (48, 46)]
    poly(d, hair, mix(WINE, INK, 0.30))
    line(d, [(54, 29), (67, 24), (80, 26), (94, 24), (107, 29)],
         mix(AMBER, WINE, 0.3), 0.9, 105)
    for x0, x1, y0, y1 in ((56, 64, 34, 26), (74, 86, 26, 24), (102, 92, 33, 25),
                           (112, 104, 38, 30)):
        line(d, [(x0, y0), (x1, y1)], mix(AMBER, WINE, 0.25), 0.5, 75)
    for sx in (-1, 1):
        side = [(80 + sx * 33, 42), (80 + sx * 38, 64), (80 + sx * 36, 94),
                (80 + sx * 33, 112), (80 + sx * 29, 108), (80 + sx * 30, 88),
                (80 + sx * 28, 62)]
        poly(d, side, mix(WINE, INK, 0.28))
        for k in range(3):
            y = 56 + k * 16
            line(d, [(80 + sx * (29 + k * 1.2), y),
                     (80 + sx * (35 + k * 1.0), y + 8 + k)],
                 mix(AMBER, WINE, 0.25), 0.5, 90)
        line(d, [(80 + sx * 34, 47), (80 + sx * 37, 68), (80 + sx * 35, 94)],
             mix(AMBER, WINE, 0.3), 0.6, 85)

    # tired, half-lidded eyes, sad brows
    hi = draw_eye(hi, 60, 82, "tired", seed=seed + 1)
    hi = draw_eye(hi, 100, 82, "tired", seed=seed + 2)
    d = ImageDraw.Draw(hi)
    draw_brow(d, 60, 69, half=13, tilt=-2.6, width=1.5, alpha=175, arch=2.0)
    draw_brow(d, 100, 69, half=13, tilt=-2.6, width=1.5, alpha=175, arch=2.0)
    draw_nose(d, 80, 90, length=16, width=1.1, alpha=130)
    draw_mouth(d, 80, 114, width=22, curve=-2.2, thickness=1.4, alpha=200)
    line(d, [(80, 116), (80, 121)], mix(INK, WINE, 0.2), 0.6, 120)

    # scar from the right temple through the cheek
    scar = [(108, 58), (101, 71), (96, 84), (88, 96)]
    dense = catmull_rom(scar, samples=10)
    line(d, dense, mix(BONE, CANDLE, 0.18), 1.2, 160)
    line(d, [(x + 0.9, y) for x, y in dense], mix(WINE, INK, 0.28), 0.6, 110)
    for k in range(3):
        x, y = dense[(k + 1) * 8]
        line(d, [(x - 2.6, y + 0.6), (x + 2.2, y - 1.0)],
             mix(BONE, GOLD, 0.3), 0.55, 125)
    # rosin dust on the cheek
    for i in range(9):
        r = random.Random(seed + i)
        x, y = r.uniform(86, 112), r.uniform(88, 120)
        ellipse(d, x, y, 0.6, 0.6, fill=mix(BONE, CANDLE, 0.3), alpha=45)

    # wooden chin-rest tucked under the left jaw (the violin is off-frame)
    poly(d, [(51, 125), (60, 121), (63, 126), (58, 131), (52, 130)],
         mix(AMBER, WINE, 0.55))
    line(d, [(51, 125), (60, 121)], mix(CANDLE, GOLD, 0.2), 0.6, 110)
    line(d, [(53, 128), (59, 125)], mix(INK, WINE, 0.2), 0.5, 130)
    line(d, [(61, 126), (64, 129)], mix(INK, WINE, 0.2), 0.7, 140)

    # worn cracks
    draw_crack(d, [(46, 88), (51, 94), (49, 101)], width=0.8, alpha=140,
               highlight=mix(PORCELAIN, CANDLE, 0.35), hl_alpha=45)
    draw_crack(d, [(112, 104), (108, 112), (111, 119)], width=0.9, alpha=150,
               highlight=mix(PORCELAIN, CANDLE, 0.35), hl_alpha=45)
    hi = paint_mask(hi, blur_mask(poly_mask(hi.size, [(58, 130), (72, 122),
                                                     (94, 122), (106, 132),
                                                     (101, 148), (60, 148)]), 5),
                    mix(SLATE, INK, 0.5), 0.24)
    d = ImageDraw.Draw(hi)
    return finish_head(hi, seed, neck_width=32, scratches=15, rim=115)


# ---------------------------------------------------------------------------
# 5. head_chandelier - porcelain face in a brass ring, candles, soot, sparks
# ---------------------------------------------------------------------------


def make_head_chandelier():
    seed = 3505
    hi = new_canvas()
    hi = draw_neck(hi, width=32, top=120, seed=seed)
    d = ImageDraw.Draw(hi)

    # brass collar plate at the neck
    poly(d, [(56, 141), (64, 132), (96, 132), (104, 141), (100, 149), (60, 149)],
         mix(GOLD, INK, 0.28))
    line(d, [(64, 133), (96, 133)], mix(AMBER, CANDLE, 0.2), 0.8, 170)
    rivets(d, [66, 74, 86, 94], 140, r=1.0, alpha=210)

    # ring: outer brass annulus
    ring_c, rx, ry = (80, 82), 56.0, 52.0
    ellipse(d, ring_c[0], ring_c[1], rx, ry, outline=mix(GOLD, INK, 0.22),
            width=9.4, outline_alpha=255)
    ellipse(d, ring_c[0], ring_c[1], rx, ry, outline=mix(AMBER, CANDLE, 0.2),
            width=1.0, outline_alpha=150)
    ellipse(d, ring_c[0], ring_c[1], rx - 5.0, ry - 5.0,
            outline=mix(INK, GOLD, 0.35), width=1.1, outline_alpha=200)
    ellipse(d, ring_c[0], ring_c[1], rx + 4.4, ry + 4.4,
            outline=mix(INK, GOLD, 0.3), width=1.0, outline_alpha=210)
    # patina / warm side
    arc(d, ring_c[0], ring_c[1], rx, ry, 295, 55, mix(CANDLE, AMBER, 0.35), 1.3, 190)
    arc(d, ring_c[0], ring_c[1], rx, ry, 120, 210, mix(INK, MOSS, 0.35), 1.6, 180)
    # radial segment ticks + rivets
    for ang in range(0, 360, 30):
        a = math.radians(ang)
        x0 = ring_c[0] + math.cos(a) * (rx - 4.0)
        y0 = ring_c[1] + math.sin(a) * (ry - 4.0)
        x1 = ring_c[0] + math.cos(a) * (rx + 4.0)
        y1 = ring_c[1] + math.sin(a) * (ry + 4.0)
        line(d, [(x0, y0), (x1, y1)], mix(INK, GOLD, 0.3), 0.9, 190)
    for ang in range(15, 360, 30):
        a = math.radians(ang)
        x = ring_c[0] + math.cos(a) * (rx + 1.5)
        y = ring_c[1] + math.sin(a) * (ry + 1.5)
        ellipse(d, x, y, 1.3, 1.3, fill=mix(AMBER, CANDLE, 0.25))
    # dark hollow inside the ring
    filled_ellipse(hi, ring_c[0], ring_c[1], rx - 6.0, ry - 6.0,
                   mix(DEEP, INK, 0.45))
    d = ImageDraw.Draw(hi)

    # candle stubs sitting on the ring - the outer right one is guttered out
    candles = [(35, 57, 11, True), (55, 38, 14, True), (80, 30, 17, True),
               (105, 38, 13, True), (125, 57, 10, False)]
    for cx, cy, hgt, lit in candles:
        if not lit:
            hgt = 4
        # cup
        ellipse(d, cx, cy - 1, 7.2, 3.0, fill=mix(GOLD, INK, 0.3))
        ellipse(d, cx, cy - 2, 6.0, 2.4, fill=mix(AMBER, GOLD, 0.25))
        # candle body
        body = [(cx - 4.2, cy - 2), (cx + 4.2, cy - 2),
                (cx + 3.8, cy - 2 - hgt), (cx - 3.8, cy - 2 - hgt)]
        poly(d, body, mix(BONE, CANDLE, 0.3))
        poly(d, [(cx + 1.2, cy - 2), (cx + 4.0, cy - 2),
                 (cx + 3.6, cy - 2 - hgt), (cx + 1.0, cy - 2 - hgt)],
             mix(CANDLE, PORCELAIN, 0.3), 150)
        line(d, [(cx - 4.2, cy - 2), (cx - 3.8, cy - 2 - hgt)],
             mix(INK, BONE, 0.25), 0.8, 200)
        line(d, [(cx + 4.2, cy - 2), (cx + 3.8, cy - 2 - hgt)],
             mix(INK, BONE, 0.25), 0.8, 200)
        # wax drips
        line(d, [(cx - 3.4, cy - 3), (cx - 3.8, cy + 1.8), (cx - 3.2, cy + 3.2)],
             mix(BONE, CANDLE, 0.3), 1.0, 210)
        line(d, [(cx + 3.2, cy - 4), (cx + 3.8, cy + 1.0)],
             mix(BONE, CANDLE, 0.25), 0.8, 170)
        if lit:
            # wick
            line(d, [(cx, cy - 2 - hgt), (cx + 0.6, cy - 5 - hgt)],
                 mix(INK, WINE, 0.2), 0.7, 220)
        else:
            # burnt, guttered wick and a soot hollow in the wax
            line(d, [(cx, cy - 2 - hgt), (cx + 2.2, cy - 5 - hgt),
                     (cx + 3.4, cy - 4 - hgt)], mix(INK, DEEP, 0.1), 0.8, 230)
            ellipse(d, cx, cy - 2 - hgt, 2.6, 1.4, fill=mix(INK, SLATE, 0.3), alpha=180)

    # porcelain face inside the ring
    hi, fmask = paint_face(hi, 80, 43, 122, 36, "round", seed=seed,
                           base_dark=mix(SLATE, BONE, 0.5),
                           base_light=mix(PORCELAIN, CANDLE, 0.10),
                           cool=0.4, warm=0.36, mottle=9)
    d = ImageDraw.Draw(hi)
    # soot creeping down from the ring on the forehead
    soot = Image.new("L", hi.size, 0)
    sd = ImageDraw.Draw(soot)
    sd.polygon(P([(46, 44), (60, 38), (80, 36), (100, 40), (116, 46),
                  (108, 58), (92, 50), (80, 52), (66, 50), (54, 56)]), fill=170)
    sd.ellipse(B(52, 100, 8, 16), fill=90)
    hi = paint_mask(hi, imask(blur_mask(soot, 3.0), fmask), mix(INK, SLATE, 0.35), 0.42)
    d = ImageDraw.Draw(hi)

    # hollow eyes with tiny ember pinpricks (the candles reflected)
    hi = draw_eye(hi, 66, 82, "hollow", seed=seed + 1)
    hi = draw_eye(hi, 94, 82, "hollow", seed=seed + 2)
    d = ImageDraw.Draw(hi)
    for cx in (66, 94):
        ellipse(d, cx, 83, 2.0, 2.4, fill=mix(EMBER, AMBER, 0.4), alpha=235)
        ellipse(d, cx, 83, 3.4, 3.8, outline=mix(AMBER, CANDLE, 0.2), width=0.5,
                outline_alpha=120)
    draw_brow(d, 66, 70, half=10, tilt=1.2, width=1.3, alpha=140)
    draw_brow(d, 94, 70, half=10, tilt=-1.2, width=1.3, alpha=140)
    draw_nose(d, 80, 90, length=11, width=1.0, alpha=115)
    draw_mouth(d, 80, 108, width=16, curve=-1.4, thickness=1.2, alpha=170)

    # cracks + a missing shard at the right cheek
    draw_crack(d, [(80, 44), (76, 54), (81, 61), (74, 70)], width=1.2, alpha=185,
               highlight=mix(PORCELAIN, CANDLE, 0.4), hl_alpha=65)
    draw_crack(d, [(74, 70), (66, 74), (62, 80)], width=0.9, alpha=150,
               highlight=mix(PORCELAIN, CANDLE, 0.35), hl_alpha=45)
    draw_crack(d, [(102, 92), (98, 100), (102, 107)], width=0.9, alpha=150,
               highlight=mix(PORCELAIN, CANDLE, 0.35), hl_alpha=45)
    chip(d, [(100, 100), (105, 96), (109, 101), (106, 108), (101, 106)])
    # soot on the lip and chin
    hi = paint_mask(hi, blur_mask(poly_mask(hi.size, [(64, 108), (80, 104),
                                                     (96, 110), (92, 120),
                                                     (68, 120)]), 3),
                    mix(INK, SLATE, 0.3), 0.3)
    d = ImageDraw.Draw(hi)

    # front rim highlight over the face edge
    arc(d, 80, 82, 49.6, 45.6, 210, 330, mix(AMBER, CANDLE, 0.3), 0.9, 110)
    # flame shapes (halos are added after finish)
    flames = []
    for cx, cy, hgt, lit in candles:
        if not lit:
            continue
        fx, fy = cx + 0.4, cy - 8 - hgt
        flames.append((fx, fy))
        outer = [(fx, fy - 6.6), (fx + 2.6, fy - 1.6), (fx + 1.8, fy + 2.4),
                 (fx, fy + 3.4), (fx - 1.8, fy + 2.4), (fx - 2.6, fy - 1.6)]
        poly(d, outer, mix(AMBER, CANDLE, 0.25), 240)
        inner = [(fx, fy - 4.2), (fx + 1.3, fy - 0.6), (fx, fy + 1.9),
                 (fx - 1.3, fy - 0.6)]
        poly(d, inner, mix(CANDLE, PORCELAIN, 0.45), 250)
        line(d, [(fx - 1.2, fy - 1.8), (fx - 0.4, fy + 0.8)],
             mix(CANDLE, INK, 0.1), 0.4, 120)
    # soot smudges on the brass ring top
    for (sx, sy, rx, ry) in ((60, 36, 14, 7), (94, 34, 12, 6), (80, 28, 9, 5)):
        hi = add_glow(hi, sx, sy, rx, ry, mix(INK, SLATE, 0.3), 80, 1.8)
    d = ImageDraw.Draw(hi)

    out = finish_head(hi, seed, neck_width=32, scratches=17, rim=120)
    # candle halos and ember sparks (above the outlined art)
    for fx, fy in flames:
        out = add_glow_final(out, fx, fy, 10, 10, CANDLE, 85, 2.0)
    dd = ImageDraw.Draw(out)
    for i in range(7):
        r = random.Random(seed + 700 + i)
        x, y = r.uniform(26, 134), r.uniform(4, 30)
        dd.ellipse([x - 0.6, y - 0.6, x + 0.6, y + 0.6],
                   fill=RGBA(mix(AMBER, CANDLE, 0.4), r.randint(40, 110)))
    return out


# ---------------------------------------------------------------------------
# 6. head_juggler - jester cap with a bell, cracked painted grin
# ---------------------------------------------------------------------------


def make_head_juggler():
    seed = 3606
    hi = new_canvas()
    hi = draw_neck(hi, width=30, top=116, seed=seed)
    d = ImageDraw.Draw(hi)

    # jester cap: one long drooping horn with a bell + a short stub (drawn behind)
    horn = [(62, 44), (58, 33), (50, 24), (40, 18), (30, 16), (24, 18), (20, 22)]
    draw_ribbon(d, horn, [8.5, 8.0, 7.0, 6.0, 4.8, 3.6, 2.4],
                mix(WINE, EMBER, 0.12), stripe=mix(BONE, CANDLE, 0.25),
                stripe_every=0.16, stripe_width=0.45)
    stub = [(100, 42), (110, 34), (118, 30), (124, 28)]
    draw_ribbon(d, stub, [8.0, 6.6, 4.0, 2.6], mix(WINE, EMBER, 0.12),
                stripe=mix(BONE, CANDLE, 0.25), stripe_every=0.2)
    # bells
    for bx, by, br in ((19, 22, 6.2), (126, 28, 4.4)):
        ellipse(d, bx, by, br, br, fill=mix(GOLD, INK, 0.15))
        arc(d, bx, by, br, br, 200, 340, mix(CANDLE, AMBER, 0.35), 0.8, 160)
        line(d, [(bx - br, by), (bx + br, by)], mix(INK, GOLD, 0.25), 0.8, 220)
        ellipse(d, bx, by + br * 0.55, br * 0.35, br * 0.3, fill=INK)

    # ruff collar (striped) behind the chin
    for i in range(7):
        x = 52 + i * 9.4
        col = mix(WINE, EMBER, 0.1) if i % 2 == 0 else mix(BONE, CANDLE, 0.2)
        ellipse(d, x, 128, 7.6, 8.4, fill=col)
    for i in range(6):
        x = 56 + i * 9.4
        col = mix(BONE, CANDLE, 0.2) if i % 2 == 0 else mix(WINE, EMBER, 0.1)
        ellipse(d, x, 137, 7.0, 6.6, fill=col)
    line(d, [(50, 124), (110, 124)], mix(GOLD, INK, 0.2), 0.9, 190)

    # painted round face
    hi, fmask = paint_face(hi, 80, 40, 132, 45, "round", seed=seed,
                           base_dark=mix(SLATE, BONE, 0.55),
                           base_light=mix(PORCELAIN, CANDLE, 0.2),
                           cool=0.3, warm=0.34, mottle=8)
    d = ImageDraw.Draw(hi)

    # motley cap band across the forehead
    band = [(46, 36), (80, 33), (114, 36), (116, 45), (80, 42), (44, 45)]
    poly(d, band, mix(WINE, INK, 0.25))
    for i in range(8):
        x = 48 + i * 8.2
        line(d, [(x, 35.4), (x + 0.6, 44.4)], mix(BONE, CANDLE, 0.25), 2.4, 210)
    line(d, [(46, 36), (80, 33), (114, 36)], mix(GOLD, AMBER, 0.2), 0.9, 220)
    line(d, [(44, 45), (80, 42), (116, 45)], mix(INK, WINE, 0.2), 1.0, 220)

    # painted diamonds around the eyes + rosy cheeks
    for cx in (56, 104):
        pts = [(cx, 61), (cx + 13.5, 76), (cx, 91), (cx - 13.5, 76)]
        poly(d, pts, mix(WINE, EMBER, 0.22), 195)
        line(d, pts + [pts[0]], mix(INK, WINE, 0.25), 0.7, 165)
        line(d, [(cx, 61), (cx + 13.5, 76)], mix(CANDLE, BONE, 0.35), 0.4, 80)
    for sx in (-1, 1):
        hi = add_glow(hi, 80 + sx * 32, 96, 12, 7, mix(EMBER, WINE, 0.4), 60, 2.1)
    d = ImageDraw.Draw(hi)
    hi = draw_eye(hi, 56, 76, "round", seed=seed + 1)
    hi = draw_eye(hi, 104, 76, "round", seed=seed + 2)
    d = ImageDraw.Draw(hi)

    # painted brows / red nose / wide cracked grin
    arc(d, 56, 66, 10, 4.4, 200, 340, mix(WINE, INK, 0.2), 1.3, 190)
    arc(d, 104, 66, 10, 4.4, 200, 340, mix(WINE, INK, 0.2), 1.3, 190)
    ellipse(d, 80, 92, 5.4, 4.6, fill=mix(EMBER, WINE, 0.3))
    ellipse(d, 78.6, 90.6, 1.6, 1.2, fill=mix(CANDLE, EMBER, 0.4), alpha=190)
    draw_nose(d, 80, 86, length=8, width=0.9, alpha=90)
    grin = [(50, 104), (64, 112), (80, 114), (96, 112), (110, 104)]
    dense = catmull_rom(grin, samples=10)
    line(d, dense, mix(WINE, INK, 0.2), 2.6, 235)
    line(d, [(x, y + 1.0) for x, y in dense], mix(EMBER, CANDLE, 0.2), 0.8, 90)
    # grin corners turn up: little paint flicks
    line(d, [(50, 104), (45, 99)], mix(WINE, INK, 0.2), 1.6, 220)
    line(d, [(110, 104), (115, 99)], mix(WINE, INK, 0.2), 1.6, 220)
    # crack through the painted grin, ending in a broken corner of the mask
    crack_pts = [(74, 101), (79, 107), (76, 112), (82, 117), (79, 121), (83, 126)]
    draw_crack(d, crack_pts, width=1.6, alpha=225,
               highlight=mix(PORCELAIN, CANDLE, 0.4), hl_alpha=85)
    chip(d, [(82, 126), (86, 124), (85, 129), (82, 129)])
    chip(d, [(50, 98), (53, 96), (54, 100), (51, 101)])
    # painted highlight flecks on the grin
    for x, y in ((60, 108), (86, 111), (98, 108)):
        ellipse(d, x, y, 1.0, 0.6, fill=mix(CANDLE, BONE, 0.3), alpha=95)
    # chips in the paint on the forehead
    for pts in ([(58, 48), (65, 46), (67, 51), (61, 54)],
                [(96, 50), (103, 49), (104, 54), (98, 56)]):
        poly(d, pts, mix(PORCELAIN, CANDLE, 0.3), 200)
        line(d, pts + [pts[0]], mix(INK, WINE, 0.2), 0.5, 150)
    # soot smudges
    hi = add_glow(hi, 108, 106, 13, 9, mix(INK, SLATE, 0.4), 55, 2.0)
    hi = add_glow(hi, 52, 112, 10, 7, mix(INK, SLATE, 0.4), 40, 2.0)
    d = ImageDraw.Draw(hi)
    # loose thread from the cap
    line(d, [(44, 46), (40, 54), (42, 62)], mix(BONE, GOLD, 0.2), 0.5, 90)
    return finish_head(hi, seed, neck_width=30, scratches=12, rim=125)


# ---------------------------------------------------------------------------
# 7. head_clown - white greasepaint, red nose, cone hat, faded colours
# ---------------------------------------------------------------------------


def make_head_clown():
    seed = 3707
    hi = new_canvas()
    hi = draw_neck(hi, width=36, top=114, seed=seed)
    d = ImageDraw.Draw(hi)

    # big two-row ruffle collar (faded wine + moss)
    ruff_band(d, 80, 124, 34, mix(WINE, BONE, 0.18), mix(MOSS, BONE, 0.25),
              edge=mix(INK, WINE, 0.25), petal=8.6, rows=2)
    # a pompom at the collar centre
    ellipse(d, 80, 146, 6.4, 6.0, fill=mix(BONE, MOSS, 0.3))
    for i in range(6):
        a = math.tau * i / 6
        ellipse(d, 80 + math.cos(a) * 4.2, 146 + math.sin(a) * 4.0, 3.2, 3.0,
                fill=mix(BONE, MOSS, 0.35), alpha=230)

    # round greasepaint face
    hi, fmask = paint_face(hi, 80, 38, 132, 48, "round", seed=seed,
                           base_dark=mix(BONE, SLATE, 0.3),
                           base_light=mix(PORCELAIN, CANDLE, 0.3),
                           cool=0.3, warm=0.36, mottle=6)
    d = ImageDraw.Draw(hi)

    # top hat: tilted party cone with a pompom
    cone = [(48, 40), (108, 38), (104, 30), (98, 12), (94, 6), (88, 5), (82, 14),
            (72, 26), (60, 34)]
    poly(d, cone, mix(WINE, INK, 0.25))
    # moss / cream stripes
    for i in range(5):
        y0 = 8 + i * 6.5
        line(d, [(70 + i * 2.0, y0 + 3), (96 - i * 1.2, y0)],
             mix(MOSS, BONE, 0.25) if i % 2 else mix(BONE, CANDLE, 0.3),
             4.0, 225)
    line(d, [(48, 40), (108, 38)], mix(GOLD, INK, 0.2), 2.2, 220)
    line(d, [(48, 40), (60, 34), (72, 26), (82, 14), (88, 5)],
         mix(INK, WINE, 0.25), 0.9, 200)
    line(d, [(108, 38), (104, 30), (98, 12), (94, 6)],
         mix(AMBER, WINE, 0.3), 0.8, 120)
    # pompom on the tip
    ellipse(d, 91, 5, 7.6, 7.0, fill=mix(BONE, MOSS, 0.35))
    ellipse(d, 89.5, 3.6, 3.0, 2.6, fill=mix(BONE, CANDLE, 0.3), alpha=200)
    for i in range(5):
        a = math.tau * i / 5
        ellipse(d, 91 + math.cos(a) * 5.2, 5 + math.sin(a) * 4.8, 3.0, 2.8,
                fill=mix(BONE, MOSS, 0.4), alpha=220)

    # faded painted brows / eye diamonds
    for cx in (56, 104):
        # teal eye patches
        pts = [(cx - 10, 68), (cx - 4, 62), (cx + 6, 63), (cx + 11, 69),
               (cx + 7, 78), (cx - 6, 79), (cx - 11, 74)]
        poly(d, smooth(pts, closed=True, samples=8), mix(TEAL, BONE, 0.2), 60)
    hi = draw_eye(hi, 56, 74, "round", seed=seed + 1)
    hi = draw_eye(hi, 104, 74, "round", seed=seed + 2)
    d = ImageDraw.Draw(hi)
    # painted high brows
    arc(d, 56, 63, 11.5, 4.0, 195, 340, mix(WINE, BONE, 0.2), 1.5, 185)
    arc(d, 104, 63, 11.5, 4.0, 195, 340, mix(WINE, BONE, 0.2), 1.5, 185)
    # red nose
    ellipse(d, 80, 91, 8.2, 7.4, fill=mix(EMBER, WINE, 0.35))
    ellipse(d, 77.8, 88.6, 2.6, 2.0, fill=mix(CANDLE, EMBER, 0.35), alpha=200)
    arc(d, 80, 91, 8.2, 7.4, 200, 330, mix(INK, WINE, 0.3), 0.9, 150)
    # wide painted grin with faded corners
    grin = [(50, 105), (63, 115), (80, 118), (97, 115), (110, 105)]
    dense = catmull_rom(grin, samples=12)
    line(d, dense, mix(WINE, INK, 0.3), 2.8, 220)
    line(d, [(x, y + 1.4) for x, y in dense], mix(EMBER, BONE, 0.25), 0.9, 70)
    for x, y in ((50, 105), (110, 105)):
        line(d, [(x, y), (x + (4 if x > 80 else -4), y - 5)],
             mix(WINE, INK, 0.3), 1.6, 200)
    # faded vertical lip-paint lines
    for x in (62, 72, 88, 98):
        line(d, [(x, 112), (x + 0.8, 120)], mix(WINE, BONE, 0.35), 0.7, 70)
    # rosy cheeks (faded)
    for sx in (-1, 1):
        hi = add_glow(hi, 80 + sx * 33, 99, 13, 7, mix(EMBER, WINE, 0.4), 65, 2.1)
    d = ImageDraw.Draw(hi)
    # faded paint washes (no hard patches: they read as stickers at game scale)
    for x, y, rx, ry in ((48, 54, 10, 6), (100, 103, 9, 6), (65, 63, 6, 4)):
        hi = add_glow(hi, x, y, rx, ry, mix(BONE, SLATE, 0.25), 40, 2.2)
    d = ImageDraw.Draw(hi)
    draw_crack(d, [(112, 92), (108, 99), (111, 106)], width=0.7, alpha=105,
               highlight=None)
    # soot smear on the jaw
    hi = add_glow(hi, 58, 118, 14, 8, mix(INK, SLATE, 0.4), 45, 2.0)
    d = ImageDraw.Draw(hi)
    line(d, [(118, 38), (124, 30), (122, 24)], mix(BONE, GOLD, 0.25), 0.5, 80)
    return finish_head(hi, seed, neck_width=36, scratches=14, rim=120)


# ---------------------------------------------------------------------------
# 8. head_warden - deaf forged-iron helm, vertical visor slit, rivets
# ---------------------------------------------------------------------------


def make_head_warden():
    seed = 3808
    hi = new_canvas()
    hi = draw_neck(hi, width=44, top=104, seed=seed)
    d = ImageDraw.Draw(hi)

    # gorget: stacked iron plates over the shoulders
    plates = [([(46, 112), (114, 112), (118, 126), (42, 126)], 0),
              ([(42, 126), (118, 126), (121, 139), (39, 139)], 1),
              ([(46, 139), (114, 139), (110, 152), (50, 152)], 2)]
    for pts, idx in plates:
        metal_panel(d, pts, mix(SLATE, DEEP, 0.28), seed=seed + idx,
                    edge_hi=mix(SLATE, BONE, 0.28))
        line(d, pts[:2], mix(SLATE, BONE, 0.3), 0.7, 120)
        line(d, pts[2:], mix(INK, SLATE, 0.2), 0.8, 160)
    rivets(d, [52, 62, 98, 108], 117, r=1.1, alpha=220)
    rivets(d, [48, 72, 88, 112], 132, r=1.0, alpha=200)
    rivets(d, [58, 80, 102], 145, r=1.0, alpha=200)

    # great helm
    helm = [(33, 58), (36, 32), (45, 17), (61, 9), (99, 9), (115, 17),
            (124, 32), (127, 58), (124, 86), (116, 102), (104, 112),
            (56, 112), (44, 102), (36, 86)]
    dense = smooth(helm, closed=True, samples=12)
    poly(d, dense, mix(SLATE, DEEP, 0.15))
    hmask = poly_mask(hi.size, dense)
    hi = gradient_mask(hi, hmask, mix(SLATE, TEAL, 0.55),
                       mix(SLATE, BONE, 0.82), "h", opacity=0.96)
    d = ImageDraw.Draw(hi)
    # top dome light / bottom shadow
    hi = add_glow(hi, 92, 24, 34, 16, mix(AMBER, BONE, 0.28), 130, 2.0)
    hi = add_glow(hi, 94, 34, 38, 30, mix(BONE, AMBER, 0.2), 115, 2.2)
    hi = add_glow(hi, 68, 100, 46, 18, mix(INK, TEAL, 0.3), 45, 2.0)
    hi = add_glow(hi, 72, 24, 30, 15, mix(BONE, AMBER, 0.25), 60, 2.0)
    hi = add_glow(hi, 106, 40, 18, 24, mix(AMBER, SLATE, 0.4), 38, 2.0)
    d = ImageDraw.Draw(hi)
    # polished streaks instead of hard facets: the helm must read as iron
    for pts, a in (([(52, 22), (64, 16), (78, 14)], 90),
                   ([(104, 22), (114, 30), (118, 44)], 75),
                   ([(44, 40), (50, 54), (57, 66)], 55),
                   ([(116, 52), (120, 66), (122, 78)], 45)):
        line(d, catmull_rom(pts, samples=6), mix(BONE, SLATE, 0.35), 0.6, a)
    # polished edge highlights
    line(d, catmull_rom([(36, 32), (45, 17), (61, 10)], samples=8),
         mix(SLATE, BONE, 0.45), 1.0, 150)
    line(d, catmull_rom([(124, 32), (115, 17), (99, 10)], samples=8),
         mix(CANDLE, AMBER, 0.25), 0.8, 90)
    line(d, catmull_rom([(36, 84), (44, 100), (56, 110)], samples=6),
         mix(SLATE, BONE, 0.3), 0.7, 110)
    line(d, catmull_rom([(124, 84), (116, 100), (104, 110)], samples=6),
         mix(AMBER, BONE, 0.3), 0.7, 80)
    # centre ridge
    poly(d, [(78, 10), (82, 10), (83, 42), (77, 42)], mix(SLATE, BONE, 0.28))
    line(d, [(80, 10), (80, 42)], mix(INK, SLATE, 0.25), 0.9, 190)
    line(d, [(82.2, 14), (82.2, 40)], mix(AMBER, BONE, 0.3), 0.6, 90)
    # brow band
    line(d, [(40, 44), (62, 40), (80, 41), (98, 40), (120, 44)],
         mix(INK, SLATE, 0.2), 1.6, 220)
    line(d, [(40, 46.5), (62, 42.5), (80, 43.5), (98, 42.5), (120, 46.5)],
         mix(SLATE, BONE, 0.45), 0.8, 165)
    line(d, [(40, 42), (62, 38.2), (80, 39.2), (98, 38.2), (120, 42)],
         mix(BONE, SLATE, 0.3), 0.5, 90)
    # vertical visor slit with an ember glow inside
    slit = [(76.6, 40), (83.4, 40), (82.6, 94), (77.4, 94)]
    poly(d, slit, mix(INK, DEEP, 0.2))
    hi = add_glow(hi, 80, 68, 2.4, 15, mix(EMBER, AMBER, 0.35), 255, 1.5)
    d = ImageDraw.Draw(hi)
    line(d, [(79.4, 50), (80.4, 70), (79.6, 86)], mix(CANDLE, AMBER, 0.25),
         1.0, 215)
    ellipse(d, 80, 68, 1.5, 1.9, fill=mix(CANDLE, AMBER, 0.4), alpha=245)
    line(d, [(80, 74), (80.5, 80)], mix(EMBER, CANDLE, 0.3), 0.5, 160)
    line(d, [(76.6, 41), (76.9, 93)], mix(SLATE, BONE, 0.3), 0.6, 120)
    line(d, [(83.4, 41), (83.1, 93)], mix(SLATE, BONE, 0.3), 0.6, 120)
    # breathing holes
    for y in (54, 63, 72, 81):
        for x in (67, 93):
            ellipse(d, x, y, 1.1, 1.1, fill=INK, alpha=225)
    # cheek / jaw seams
    line(d, [(38, 62), (47, 84), (55, 100)], mix(INK, SLATE, 0.2), 0.8, 180)
    line(d, [(122, 62), (113, 84), (105, 100)], mix(INK, SLATE, 0.2), 0.8, 180)
    line(d, [(45, 102), (60, 110), (80, 111), (100, 110), (115, 102)],
         mix(INK, SLATE, 0.2), 1.2, 190)
    # hinge on the left and a clasp on the right
    ellipse(d, 36, 72, 5.2, 5.2, fill=mix(GOLD, INK, 0.3))
    ellipse(d, 36, 72, 2.2, 2.2, fill=INK)
    arc(d, 36, 72, 5.2, 5.2, 200, 340, mix(AMBER, CANDLE, 0.2), 0.6, 150)
    ellipse(d, 124, 78, 3.4, 5.4, fill=mix(GOLD, INK, 0.35))
    ellipse(d, 124, 78, 1.4, 2.6, fill=INK)
    # rivets around the helm rim
    rivets(d, [42, 54, 68, 80, 92, 106, 118], 20, r=1.1, alpha=220)
    rivets(d, [38, 124], 60, r=1.2, alpha=220)
    rivets(d, [40, 120], 92, r=1.1, alpha=200)
    rivets(d, [50, 66, 94, 110], 108, r=1.0, alpha=200)
    # dents, scratches, patina
    notch = [(113, 40), (120, 36), (123, 43), (117, 47)]
    poly(d, notch, mix(INK, SLATE, 0.25))
    line(d, notch + [notch[0]], mix(SLATE, BONE, 0.25), 0.6, 110)
    for i in range(9):
        r = random.Random(seed + 40 + i)
        x, y = r.uniform(42, 120), r.uniform(20, 100)
        line(d, [(x, y), (x + r.uniform(2, 6), y + r.uniform(-2, 2))],
             mix(BONE, SLATE, 0.4), 0.45, r.randint(20, 55))
    for (x, y, rx, ry) in ((58, 52, 10, 14), (102, 88, 11, 8), (114, 56, 7, 10)):
        hi = add_glow(hi, x, y, rx, ry, mix(MOSS, TEAL, 0.35), 55, 1.9)
    d = ImageDraw.Draw(hi)
    # small crown finial
    ellipse(d, 80, 8, 4.2, 3.4, fill=mix(SLATE, BONE, 0.25))
    ellipse(d, 80, 8, 4.2, 3.4, outline=mix(INK, SLATE, 0.2), width=0.7,
            outline_alpha=180)
    line(d, [(80, 5), (80, 10)], mix(INK, SLATE, 0.2), 0.6, 150)
    return finish_head(hi, seed, neck_width=44, scratches=22, rim=145)


# ---------------------------------------------------------------------------
# 9. head_judge - barrister wig, blindfold, scales on the brow, stern face
# ---------------------------------------------------------------------------


def make_head_judge():
    seed = 3909
    hi = new_canvas()
    hi = draw_neck(hi, width=38, top=112, seed=seed)
    d = ImageDraw.Draw(hi)

    # robe collar with a gold chain
    poly(d, [(44, 150), (50, 118), (64, 106), (80, 112), (96, 106), (110, 118),
             (116, 150)], mix(WINE, INK, 0.5))
    line(d, [(50, 120), (64, 108), (80, 114), (96, 108), (110, 120)],
         mix(GOLD, AMBER, 0.15), 1.1, 190)
    for i in range(5):
        x = 58 + i * 11
        ellipse(d, x, 137 + abs(x - 80) * 0.05, 2.2, 1.6,
                fill=mix(GOLD, INK, 0.2), alpha=220)
    ellipse(d, 80, 141, 4.4, 4.0, fill=mix(GOLD, INK, 0.15))
    ellipse(d, 80, 141, 2.2, 2.0, fill=mix(INK, WINE, 0.2))
    ellipse(d, 79.4, 140.2, 0.7, 0.6, fill=CANDLE, alpha=160)

    # wig: barrister wig - broad flat crown, tight horizontal curl rows, tails
    wig_back = [(22, 132), (20, 76), (26, 36), (44, 14), (80, 6), (116, 14),
                (134, 36), (140, 76), (138, 132), (124, 138), (112, 104),
                (106, 40), (80, 28), (54, 40), (48, 104), (36, 138)]
    poly(d, wig_back, mix(BONE, SLATE, 0.26))
    crown = [(36, 34), (42, 18), (58, 10), (80, 8), (102, 10), (118, 18),
             (124, 34), (112, 26), (80, 21), (48, 26)]
    poly(d, crown, mix(BONE, PORCELAIN, 0.42))
    line(d, [(80, 10), (80, 24)], mix(SLATE, BONE, 0.35), 0.8, 150)
    line(d, [(40, 22), (56, 12), (80, 9)], mix(CANDLE, PORCELAIN, 0.35), 0.8, 110)
    line(d, [(120, 22), (104, 12), (80, 9)], mix(CANDLE, PORCELAIN, 0.35), 0.8, 110)
    # two puffy rolls on the crown
    for cx, cy, rx, ry in ((62, 20, 15, 7.5), (98, 20, 15, 7.5), (80, 14, 14, 7.0)):
        ellipse(d, cx, cy, rx, ry, fill=mix(BONE, PORCELAIN, 0.5))
        ellipse(d, cx, cy, rx, ry, outline=mix(SLATE, BONE, 0.2), width=0.7,
                outline_alpha=200)
        arc(d, cx, cy, rx * 0.6, ry * 0.5, 200, 340, mix(SLATE, BONE, 0.3),
            0.55, 110)
    # horizontal curl rolls at the sides: three rows per side
    for sx in (-1, 1):
        for row in range(3):
            cy = 46 + row * 26
            for col in range(2):
                cx = 80 + sx * (31 + col * 10)
                rx = 10.5 - col * 1.5
                ry = 9.2 - row * 0.3
                ellipse(d, cx, cy, rx, ry, fill=mix(BONE, PORCELAIN, 0.46))
                ellipse(d, cx, cy, rx, ry, outline=mix(SLATE, BONE, 0.18),
                        width=0.8, outline_alpha=225)
                arc(d, cx, cy, rx * 0.62, ry * 0.6, 200, 345,
                    mix(CANDLE, PORCELAIN, 0.35), 0.55, 120)
                arc(d, cx, cy, rx * 0.38, ry * 0.4, 15, 170,
                    mix(SLATE, BONE, 0.3), 0.55, 140)
    # wig tails behind the jaw
    for sx in (-1, 1):
        tail = [(80 + sx * 50, 116), (80 + sx * 59, 124), (80 + sx * 57, 138),
                (80 + sx * 46, 130)]
        poly(d, tail, mix(BONE, SLATE, 0.32))
        line(d, [(80 + sx * 50, 118), (80 + sx * 56, 126)],
             mix(SLATE, BONE, 0.25), 0.5, 100)
    # stray wig hairs
    for i in range(6):
        r = random.Random(seed + 20 + i)
        x = r.uniform(34, 126)
        y = r.uniform(10, 26)
        line(d, [(x, y), (x + r.uniform(-3, 3), y - r.uniform(2, 5))],
             mix(BONE, CANDLE, 0.35), 0.45, r.randint(40, 90))

    # stern porcelain face
    hi, fmask = paint_face(hi, 80, 38, 132, 39, "narrow", seed=seed,
                           base_dark=mix(SLATE, BONE, 0.46),
                           base_light=mix(PORCELAIN, CANDLE, 0.10),
                           cool=0.38, warm=0.3, mottle=8, chin_shadow=0.42)
    d = ImageDraw.Draw(hi)
    # shadow cast by the wig on the temples / jaw
    for sx in (-1, 1):
        line(d, catmull_rom([(80 + sx * 37, 44), (80 + sx * 39.5, 72),
                             (80 + sx * 37, 98), (80 + sx * 30, 122)], samples=8),
             mix(SLATE, INK, 0.32), 2.2, 90)

    # bandage across the eyes (dirty cloth, strong ink edges)
    band = [(28, 72), (50, 66), (80, 65), (112, 67), (132, 73), (131, 83),
            (110, 77), (80, 75), (50, 76), (29, 83)]
    poly(d, band, mix(BONE, MOSS, 0.32))
    line(d, band + [band[0]], mix(INK, SLATE, 0.12), 0.9, 215)
    line(d, [(32, 76), (54, 71), (80, 70), (110, 72), (128, 78)],
         mix(SLATE, INK, 0.3), 0.6, 135)
    line(d, [(31, 79), (54, 74), (80, 73), (110, 75), (128, 81)],
         mix(CANDLE, PORCELAIN, 0.35), 0.5, 75)
    line(d, [(30, 83), (52, 78), (80, 77), (110, 79), (130, 84)],
         mix(SLATE, WINE, 0.2), 1.2, 65)
    line(d, [(34, 68), (56, 66), (80, 65.4), (110, 67.4), (129, 73)],
         mix(INK, SLATE, 0.3), 0.6, 145)
    # a dirty bruise-free stain on the cloth
    hi = add_glow(hi, 100, 74, 9, 4, mix(SLATE, MOSS, 0.3), 50, 2.0)
    d = ImageDraw.Draw(hi)
    # knot + tails at the right temple
    filled_ellipse(hi, 133, 81, 3.6, 3.2, mix(BONE, MOSS, 0.4))
    d = ImageDraw.Draw(hi)
    ellipse(d, 133, 81, 3.6, 3.2, outline=mix(INK, BONE, 0.15), width=0.7,
            outline_alpha=210)
    line(d, [(135, 84), (139, 90), (136, 96)], mix(BONE, GOLD, 0.2), 0.8, 135)
    line(d, [(132, 84), (134, 92), (130, 98)], mix(BONE, GOLD, 0.2), 0.8, 120)

    # gold seal of justice on the brow: filled medallion with engraved scales
    sc_x, sc_y = 80, 53
    ellipse(d, sc_x, sc_y, 10.8, 10.8, fill=mix(GOLD, INK, 0.18))
    ellipse(d, sc_x, sc_y, 10.8, 10.8, outline=mix(GOLD, INK, 0.3), width=1.0,
            outline_alpha=235)
    ellipse(d, sc_x, sc_y, 8.4, 8.4, outline=mix(AMBER, CANDLE, 0.3), width=0.7,
            outline_alpha=190)
    etch = mix(INK, WINE, 0.12)
    line(d, [(sc_x, sc_y - 5.0), (sc_x, sc_y + 4.6)], etch, 1.1, 235)
    line(d, [(sc_x - 6.2, sc_y - 2.6), (sc_x + 6.2, sc_y - 2.6)], etch, 1.0, 235)
    line(d, [(sc_x, sc_y - 5.0), (sc_x - 6.2, sc_y - 2.6)], etch, 0.6, 200)
    line(d, [(sc_x, sc_y - 5.0), (sc_x + 6.2, sc_y - 2.6)], etch, 0.6, 200)
    for sx in (-1, 1):
        line(d, [(sc_x + sx * 6.2, sc_y - 2.6), (sc_x + sx * 6.2, sc_y + 1.2)],
             etch, 0.6, 200)
        arc(d, sc_x + sx * 6.2, sc_y + 1.2, 3.0, 1.5, 0, 180, etch, 0.7, 230)
    ellipse(d, sc_x, sc_y - 6.2, 1.3, 1.3, fill=etch)
    arc(d, sc_x, sc_y, 9.4, 9.4, 200, 335, mix(CANDLE, GOLD, 0.35), 0.55, 140)

    # brow ridge above the bandage, stern mouth, chin
    draw_brow(d, 60, 62, half=12, tilt=3.0, width=1.6, alpha=150)
    draw_brow(d, 100, 62, half=12, tilt=-3.0, width=1.6, alpha=150)
    draw_nose(d, 80, 88, length=13, width=1.2, alpha=125)
    draw_mouth(d, 80, 112, width=27, curve=-2.8, thickness=1.9, alpha=225)
    line(d, [(70, 117), (80, 119), (90, 117)], mix(INK, WINE, 0.3), 0.8, 120)
    line(d, [(78, 122), (80, 128)], mix(INK, WINE, 0.2), 0.7, 100)
    # deep nasolabial folds and a heavy jaw: a judge, not a doll
    for sx in (-1, 1):
        line(d, catmull_rom([(80 + sx * 18, 96), (80 + sx * 24, 104),
                             (80 + sx * 21, 112)], samples=6),
             mix(SLATE, WINE, 0.25), 0.8, 95)
    line(d, [(54, 118), (62, 126), (80, 130), (98, 126), (106, 118)],
         mix(SLATE, WINE, 0.2), 0.8, 60)

    # cracks + wear
    draw_crack(d, [(58, 44), (63, 50), (60, 57)], width=0.8, alpha=140,
               highlight=None)
    chip(d, [(108, 104), (113, 100), (117, 106), (112, 111)])
    hi = paint_mask(hi, blur_mask(poly_mask(hi.size, [(60, 130), (74, 122),
                                                     (96, 122), (108, 132),
                                                     (103, 148), (62, 148)]), 4),
                    mix(SLATE, INK, 0.5), 0.22)
    d = ImageDraw.Draw(hi)
    return finish_head(hi, seed, neck_width=38, scratches=13, rim=120)


# ---------------------------------------------------------------------------
# 10. head_trainee - skewed cap, split seam, worn face
# ---------------------------------------------------------------------------


def make_head_trainee():
    seed = 4010
    hi = new_canvas()
    hi = draw_neck(hi, width=34, top=116, seed=seed)
    d = ImageDraw.Draw(hi)

    # loose, unbuttoned collar
    poly(d, [(46, 150), (52, 122), (64, 112), (80, 118), (96, 112), (108, 122),
             (114, 150)], mix(SLATE, INK, 0.5))
    line(d, [(52, 124), (64, 114), (80, 120), (96, 114), (108, 124)],
         mix(SLATE, BONE, 0.25), 0.9, 140)
    line(d, [(64, 114), (68, 130)], mix(INK, SLATE, 0.2), 0.7, 140)
    # one lonely brass button
    ellipse(d, 54, 136, 2.2, 2.2, fill=mix(GOLD, INK, 0.3))
    ellipse(d, 53.6, 135.6, 0.7, 0.7, fill=CANDLE, alpha=130)
    # dangling torn thread
    line(d, [(103, 126), (107, 133), (104, 139)], mix(BONE, GOLD, 0.25), 0.5, 100)

    # young, worn mask
    hi, fmask = paint_face(hi, 80, 42, 132, 44, "mask", seed=seed,
                           base_dark=mix(SLATE, BONE, 0.5),
                           base_light=mix(PORCELAIN, CANDLE, 0.08),
                           cool=0.34, warm=0.3, mottle=11)
    d = ImageDraw.Draw(hi)

    # skewed oversized forage cap
    cap = [(42, 32), (46, 14), (60, 4), (92, 2), (116, 6), (128, 18),
           (130, 32), (124, 37), (50, 40)]
    poly(d, cap, mix(SLATE, MOSS, 0.2))
    poly(d, [(42, 32), (46, 14), (60, 4), (68, 38), (50, 40)],
         mix(DEEP, INK, 0.25), 105)
    line(d, [(46, 14), (60, 4), (92, 2), (116, 6), (128, 18)],
         mix(SLATE, BONE, 0.25), 0.9, 130)
    line(d, [(50, 26), (64, 12), (92, 8), (116, 12), (126, 24)],
         mix(BONE, SLATE, 0.3), 0.6, 70)
    for x in (58, 74, 92, 108):
        line(d, [(x, 6), (x + (x - 80) * 0.06, 36)], mix(INK, SLATE, 0.2), 0.6, 110)
    # faded old band (no gold: the trainee is poor)
    line(d, [(44, 31), (76, 33), (112, 32), (128, 28)], mix(WINE, INK, 0.4),
         2.0, 190)
    line(d, [(44, 34), (76, 36), (112, 35), (126, 31)], mix(INK, WINE, 0.3),
         0.8, 150)
    # torn brim
    brim = [(34, 30), (48, 36), (78, 40), (110, 38), (132, 33), (130, 40),
            (112, 44), (76, 46), (44, 42), (32, 36)]
    poly(d, brim, mix(DEEP, INK, 0.3))
    line(d, [(34, 30), (48, 36), (78, 40), (110, 38), (132, 33)],
         mix(SLATE, BONE, 0.25), 0.8, 170)
    line(d, [(32, 36), (44, 42), (76, 46), (112, 44), (130, 40)],
         mix(INK, DEEP, 0.1), 0.8, 190)
    # torn notch in the brim
    poly(d, [(100, 38), (107, 34), (110, 40), (104, 43)], mix(INK, SLATE, 0.25))
    line(d, [(107, 34), (112, 28)], mix(SLATE, BONE, 0.3), 0.5, 90)
    line(d, [(100, 38), (94, 30)], mix(BONE, SLATE, 0.3), 0.4, 70)

    # split seam down the middle of the face: parted, stitched
    seam_pts = [(88, 44), (87, 56), (85, 70), (87, 84), (84, 98), (86, 112),
                (83, 126)]
    dense = catmull_rom(seam_pts, samples=12)
    line(d, dense, mix(INK, DEEP, 0.1), 1.6, 235)
    line(d, [(x + 1.9, y) for x, y in dense], mix(PORCELAIN, CANDLE, 0.3),
         0.8, 190)
    line(d, [(x - 2.0, y - 0.3) for x, y in dense], mix(BONE, CANDLE, 0.25),
         0.65, 155)
    # cross stitches holding the split seam together
    for idx in range(4, len(dense) - 3, 6):
        x, y = dense[idx]
        x2, y2 = dense[idx + 1]
        dx, dy = x2 - x, y2 - y
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln, dx / ln
        line(d, [(x - nx * 4.2, y - ny * 4.2), (x + nx * 4.2, y + ny * 4.2)],
             mix(BONE, CANDLE, 0.3), 0.8, 180)
        ellipse(d, x + nx * 4.0, y + ny * 4.0, 0.55, 0.55, fill=INK, alpha=130)
        ellipse(d, x - nx * 4.0, y - ny * 4.0, 0.55, 0.55, fill=INK, alpha=130)

    # uneven eyes
    hi = draw_eye(hi, 62, 78, "round", seed=seed + 1)
    hi = draw_eye(hi, 101, 84, "slot", seed=seed + 2, glow=True)
    d = ImageDraw.Draw(hi)
    draw_brow(d, 60, 65, half=12, tilt=-1.2, width=1.5, alpha=170)
    draw_brow(d, 101, 72, half=12, tilt=2.8, width=1.3, alpha=140)
    draw_nose(d, 80, 90, length=13, width=1.1, alpha=125)
    # small crooked mouth
    mouth = [(72, 114), (80, 117), (88, 113)]
    line(d, catmull_rom(mouth, samples=8), mix(WINE, INK, 0.3), 1.6, 210)
    line(d, [(88, 113), (92, 116)], mix(WINE, INK, 0.3), 1.0, 170)
    # chipped cheek + soot
    chip(d, [(46, 92), (52, 88), (55, 94), (50, 99), (46, 97)])
    draw_crack(d, [(54, 99), (58, 105), (55, 111)], width=0.8, alpha=140,
               highlight=None)
    hi = add_glow(hi, 106, 104, 13, 9, mix(INK, SLATE, 0.4), 50, 2.0)
    d = ImageDraw.Draw(hi)
    # loose marionette thread from the brim
    line(d, [(38, 34), (32, 42), (34, 50)], mix(BONE, GOLD, 0.25), 0.5, 90)
    for i, (x, y) in enumerate(((36, 47), (44, 51))):
        ellipse(d, x, y, 0.8, 0.8, fill=mix(AMBER, CANDLE, 0.3), alpha=70)
    return finish_head(hi, seed, neck_width=34, scratches=17, rim=110)


# ---------------------------------------------------------------------------
# 11. head_boss - Christian, Administrator: shako + key badge + gold smile crack
# ---------------------------------------------------------------------------


def make_head_boss():
    seed = 4111
    hi = new_canvas()
    hi = draw_neck(hi, width=36, top=112, seed=seed)
    d = ImageDraw.Draw(hi)

    # high wine collar with gold piping and a cravat pin
    collar = [(44, 152), (48, 120), (62, 108), (80, 114), (98, 108), (112, 120),
              (116, 152)]
    poly(d, collar, mix(WINE, INK, 0.42))
    line(d, [(48, 122), (62, 110), (80, 116), (98, 110), (112, 122)],
         mix(GOLD, AMBER, 0.2), 1.2, 200)
    line(d, [(45, 148), (47, 128)], mix(GOLD, AMBER, 0.15), 0.8, 150)
    line(d, [(115, 148), (113, 128)], mix(GOLD, AMBER, 0.15), 0.8, 150)
    # cravat folds
    line(d, [(70, 126), (80, 138), (90, 126)], mix(WINE, EMBER, 0.2), 1.0, 130)
    # gold cravat pin
    ellipse(d, 80, 132, 2.6, 2.6, fill=mix(GOLD, AMBER, 0.2))
    ellipse(d, 80, 132, 1.2, 1.2, fill=mix(INK, WINE, 0.2))
    ellipse(d, 79.4, 131.4, 0.5, 0.5, fill=CANDLE, alpha=170)

    # pale Administrator mask
    hi, fmask = paint_face(hi, 80, 48, 132, 49, "mask", seed=seed,
                           base_dark=mix(SLATE, BONE, 0.5),
                           base_light=mix(PORCELAIN, CANDLE, 0.12),
                           cool=0.36, warm=0.36, mottle=11)
    d = ImageDraw.Draw(hi)
    # sculpted cheekbones / jaw, so the mask is not a white ball
    for sx in (-1, 1):
        line(d, catmull_rom([(80 + sx * 28, 94), (80 + sx * 39, 100),
                             (80 + sx * 36, 112), (80 + sx * 26, 120)], samples=8),
             mix(SLATE, WINE, 0.22), 0.9, 60)
    line(d, [(64, 126), (72, 131), (80, 132), (88, 131), (96, 126)],
         mix(SLATE, WINE, 0.2), 0.8, 55)
    # the mask's old centre seam, gilded shut
    line(d, [(82, 50), (83, 64), (81, 76)], mix(SLATE, INK, 0.28), 0.6, 85)
    draw_kintsugi(d, [(81, 76), (80, 84)], width=0.9, alpha=190)

    # empty sockets with a candle pinpoint inside, and thin gold cracks
    hi = draw_eye(hi, 58, 84, "hollow", seed=seed + 1)
    hi = draw_eye(hi, 102, 84, "hollow", seed=seed + 2)
    d = ImageDraw.Draw(hi)
    for cx in (58, 102):
        ellipse(d, cx, 86, 1.7, 2.0, fill=mix(CANDLE, AMBER, 0.4), alpha=210)
        arc(d, cx, 86, 3.0, 3.4, 200, 330, mix(AMBER, CANDLE, 0.3), 0.5, 90)
    draw_brow(d, 58, 71, half=12, tilt=2.4, width=1.4, alpha=160)
    draw_brow(d, 102, 71, half=12, tilt=-2.4, width=1.4, alpha=160)
    draw_nose(d, 80, 92, length=14, width=1.1, alpha=120)

    # the mouth is a gold-repaired smile-crack
    smile = [(56, 108), (66, 114), (80, 117), (94, 113), (106, 104)]
    dense = catmull_rom(smile, samples=14)
    draw_kintsugi(d, dense, width=2.7, alpha=255)
    # a cheek crack keeps the "mask" reading; the smile itself stays clean
    draw_kintsugi(d, [(112, 86), (108, 94), (112, 102)], width=1.0, alpha=200)
    draw_crack(d, [(56, 108), (51, 114), (53, 120)], width=0.8, alpha=150,
               highlight=None)
    # a thin ink lip line under the smile so it still reads as a mouth
    line(d, [(62, 111), (80, 114), (99, 109)], mix(INK, WINE, 0.2), 0.6, 110)
    # gold crack network on the mask
    draw_kintsugi(d, [(86, 22), (82, 34), (88, 42), (80, 50)], width=1.2, alpha=210)
    draw_kintsugi(d, [(118, 92), (114, 100), (117, 108)], width=1.0, alpha=190)
    draw_crack(d, [(44, 62), (49, 56), (47, 50)], width=0.8, alpha=140,
               highlight=None)
    chip(d, [(40, 102), (45, 97), (49, 102), (46, 108), (41, 109)])

    # tall shako with a gold key badge
    hat = [(40, 3), (120, 3), (127, 32), (129, 43), (31, 43), (33, 32)]
    poly(d, hat, mix(SLATE, DEEP, 0.28))
    poly(d, [(40, 3), (62, 3), (58, 43), (31, 43), (33, 32)], mix(DEEP, INK, 0.2), 115)
    line(d, [(40, 4), (120, 4)], mix(SLATE, BONE, 0.3), 1.1, 180)
    line(d, [(80, 4), (80, 40)], mix(INK, DEEP, 0.15), 0.8, 150)
    line(d, [(44, 6), (37, 43)], mix(INK, DEEP, 0.1), 0.7, 140)
    line(d, [(116, 6), (123, 43)], mix(INK, DEEP, 0.1), 0.7, 140)
    line(d, [(119, 6), (126, 30)], mix(AMBER, SLATE, 0.4), 0.9, 80)
    # band: gold over wine, the Administrator's colours
    poly(d, [(31, 29), (129, 29), (129, 34), (31, 34)], mix(GOLD, INK, 0.08))
    poly(d, [(31, 34), (129, 34), (129, 41), (31, 41)], mix(WINE, INK, 0.35))
    line(d, [(31, 29), (129, 29)], mix(CANDLE, GOLD, 0.4), 0.8, 210)
    line(d, [(31, 34), (129, 34)], mix(INK, GOLD, 0.25), 0.8, 220)
    line(d, [(31, 41), (129, 41)], mix(GOLD, INK, 0.3), 0.9, 220)
    rivets(d, [42, 58, 102, 118], 31.5, r=1.0, alpha=225)
    rivets(d, [50, 66, 94, 110], 37.5, r=0.9, alpha=190)
    # gold key badge on the hat front
    ellipse(d, 80, 19, 12.0, 12.0, fill=mix(GOLD, INK, 0.15))
    ellipse(d, 80, 19, 12.0, 12.0, outline=mix(GOLD, INK, 0.35), width=1.0,
            outline_alpha=235)
    ellipse(d, 80, 19, 9.4, 9.4, outline=mix(AMBER, CANDLE, 0.3), width=0.6,
            outline_alpha=160)
    # key: bow ring, shaft, two teeth
    ellipse(d, 80, 15.5, 4.2, 4.2, outline=mix(CANDLE, GOLD, 0.3), width=1.7,
            outline_alpha=250)
    line(d, [(80, 19.6), (80, 31.5)], mix(CANDLE, GOLD, 0.25), 2.1, 250)
    line(d, [(80, 26.5), (85.4, 26.5)], mix(CANDLE, GOLD, 0.25), 1.7, 245)
    line(d, [(80, 31.0), (84.4, 31.0)], mix(CANDLE, GOLD, 0.25), 1.7, 245)
    line(d, [(80, 23), (80, 27)], mix(INK, GOLD, 0.15), 0.5, 120)
    arc(d, 80, 19, 12.0, 12.0, 200, 340, mix(CANDLE, AMBER, 0.4), 0.7, 130)
    # visor
    visor = [(22, 43), (80, 48), (138, 43), (134, 53), (80, 58), (26, 53)]
    poly(d, visor, mix(DEEP, INK, 0.3))
    line(d, [(22, 43), (80, 48), (138, 43)], mix(GOLD, AMBER, 0.2), 1.3, 230)
    line(d, [(26, 52.4), (80, 57), (134, 52.4)], mix(INK, DEEP, 0.1), 1.0, 210)
    line(d, [(30, 45), (80, 50.4), (130, 45)], mix(SLATE, BONE, 0.3), 0.6, 95)
    # brim shadow on the pale mask
    brim_shadow = poly_mask(hi.size, [(28, 52), (80, 57), (132, 52), (124, 64),
                                      (80, 68), (36, 64)])
    hi = paint_mask(hi, imask(blur_mask(brim_shadow, 3.2), fmask),
                    mix(SLATE, INK, 0.35), 0.45)
    d = ImageDraw.Draw(hi)

    # gilded crack at the temple + soot at the neck
    draw_kintsugi(d, [(108, 60), (104, 68), (108, 74)], width=0.9, alpha=180)
    hi = paint_mask(hi, blur_mask(poly_mask(hi.size, [(60, 130), (72, 122),
                                                     (94, 122), (106, 132),
                                                     (102, 148), (62, 148)]), 4),
                    mix(SLATE, INK, 0.5), 0.2)
    d = ImageDraw.Draw(hi)
    out = finish_head(hi, seed, neck_width=36, scratches=12, rim=130)
    # a faint warm halo around the gold smile: the mask is nearly awake
    out = add_glow_final(out, 80, 112, 20, 9, mix(AMBER, CANDLE, 0.3), 42, 2.0)
    return out


# ---------------------------------------------------------------------------
# 12. head_player_final - the hero's final mask: cracks + golden seam
# ---------------------------------------------------------------------------


def make_head_player_final():
    seed = 4212
    hi = new_canvas()
    hi = draw_neck(hi, width=34, top=116, seed=seed)
    d = ImageDraw.Draw(hi)

    # torn lace collar + wine cravat, gold piping (hero silhouette, repaired)
    collar = [(54, 151), (60, 130), (68, 122), (80, 136), (92, 122), (100, 130),
              (106, 151)]
    poly(d, collar, mix(WINE, INK, 0.5))
    line(d, [(60, 132), (68, 124), (80, 137), (92, 124), (100, 132)],
         mix(GOLD, AMBER, 0.25), 1.0, 170)
    for i in range(3):
        x = 62 + i * 12
        line(d, [(x, 140), (x + 1.4, 148)], mix(BONE, GOLD, 0.2), 0.5, 90)
    line(d, [(66, 144), (80, 150), (94, 144)], mix(WINE, EMBER, 0.2), 0.9, 120)

    # hero mask (big porcelain oval, narrow crown, wide cheekbones)
    hi, fmask = paint_face(hi, 80, 20, 136, 52, "hero", seed=seed,
                           base_dark=mix(SLATE, BONE, 0.46),
                           base_light=mix(PORCELAIN, CANDLE, 0.14),
                           cool=0.38, warm=0.36, mottle=12, chin_shadow=0.4)
    d = ImageDraw.Draw(hi)

    # cheekbone / jaw sculpting
    for sx in (-1, 1):
        line(d, catmull_rom([(80 + sx * 30, 92), (80 + sx * 40, 98),
                             (80 + sx * 38, 108), (80 + sx * 30, 116)], samples=8),
             mix(SLATE, WINE, 0.22), 0.9, 55)
    line(d, [(62, 126), (72, 132), (80, 133), (88, 132), (98, 126)],
         mix(SLATE, WINE, 0.2), 0.8, 50)

    # brows
    draw_brow(d, 58, 64, half=15, tilt=-1.0, width=1.7, alpha=175)
    draw_brow(d, 102, 64, half=15, tilt=-1.0, width=1.7, alpha=175)
    # left eye: the ember eye; right: hollow socket split by a gold seam
    hi = draw_eye(hi, 58, 78, "ember", seed=seed + 1)
    hi = draw_eye(hi, 102, 79, "hollow", seed=seed + 2)
    d = ImageDraw.Draw(hi)
    draw_nose(d, 80, 92, length=16, width=1.3, alpha=135)
    # calm painted mouth with a gold crack running from the corner
    draw_mouth(d, 80, 118, width=24, curve=-0.8, thickness=1.6, alpha=215)
    line(d, [(80, 120), (80, 126)], mix(INK, WINE, 0.2), 0.6, 110)

    # the crack network + golden kintsugi seams
    draw_crack(d, [(82, 22), (78, 32), (84, 40), (76, 48), (80, 56), (71, 62)],
               width=1.7, alpha=220, highlight=mix(PORCELAIN, CANDLE, 0.4),
               hl_alpha=80)
    draw_crack(d, [(84, 40), (92, 44), (95, 52)], width=1.0, alpha=160,
               highlight=mix(PORCELAIN, CANDLE, 0.35), hl_alpha=50)
    # gold seams (kintsugi repairs): brow -> cheek, socket -> jaw, crown
    draw_kintsugi(d, [(48, 58), (52, 72), (49, 86), (55, 98), (53, 112)],
                  width=2.1, alpha=255)
    draw_kintsugi(d, [(108, 88), (112, 100), (108, 112), (112, 122)],
                  width=1.7, alpha=250)
    draw_kintsugi(d, [(82, 24), (86, 30), (83, 38)], width=1.3, alpha=220)
    draw_kintsugi(d, [(67, 124), (74, 130), (78, 136)], width=1.1, alpha=220)
    # the crown seam: the mask was broken in half and gilded back together
    draw_kintsugi(d, [(58, 30), (70, 26), (80, 27), (92, 24), (104, 28)],
                  width=1.3, alpha=235)
    draw_kintsugi(d, [(104, 28), (112, 34), (114, 42)], width=1.0, alpha=210)
    # gold rivets where the big seams cross
    for x, y in ((80, 27), (55, 98), (108, 112), (49, 86)):
        ellipse(d, x, y, 1.4, 1.4, fill=mix(GOLD, AMBER, 0.3))
        ellipse(d, x, y, 0.55, 0.55, fill=CANDLE, alpha=180)
    # gold drip from the empty socket: the last thread of the Puppeteer
    draw_kintsugi(d, [(102, 88), (100, 96), (104, 103)], width=1.2, alpha=245)
    # cheek/temple cracks, chips
    draw_crack(d, [(120, 92), (116, 100), (119, 108), (114, 116)], width=1.2,
               alpha=190, highlight=mix(PORCELAIN, CANDLE, 0.4), hl_alpha=65)
    chip(d, [(36, 96), (42, 91), (46, 97), (43, 103), (37, 102)])
    line(d, [(38, 90), (33, 94), (34, 100)], mix(INK, WINE, 0.2), 0.7, 130)
    # a few fine hairline cracks
    draw_crack(d, [(46, 68), (51, 64), (49, 58)], width=0.7, alpha=130,
               highlight=None)
    draw_crack(d, [(112, 66), (117, 70), (114, 76)], width=0.7, alpha=130,
               highlight=None)
    # mottled gold dust along the main seam
    for i in range(10):
        r = random.Random(seed + 60 + i)
        x = r.uniform(52, 58)
        y = r.uniform(62, 110)
        ellipse(d, x + r.uniform(-2, 2), y, 0.6, 0.6,
                fill=mix(GOLD, CANDLE, 0.3), alpha=r.randint(50, 130))
    # grime creeping up from the neck
    hi = paint_mask(hi, blur_mask(poly_mask(hi.size, [(62, 132), (74, 124),
                                                     (94, 124), (104, 134),
                                                     (100, 150), (64, 150)]), 4),
                    mix(SLATE, INK, 0.45), 0.26)
    d = ImageDraw.Draw(hi)
    out = finish_head(hi, seed, neck_width=34, scratches=18, rim=150)
    # broken marionette thread + gold ring, above the contour like the base mask
    dd = ImageDraw.Draw(out)
    thread = mix(BONE, GOLD, 0.45)
    dd.line([(104, 16), (110, 8), (116, 4)], fill=RGBA(thread, 145), width=1)
    dd.line([(110, 8), (106, 2)], fill=RGBA(thread, 105), width=1)
    dd.line([(110, 8), (114, 1)], fill=RGBA(thread, 80), width=1)
    dd.line([(114, 4), (118, 2)], fill=RGBA(thread, 85), width=1)
    dd.ellipse([100, 13, 108, 21], outline=RGBA(GOLD, 180), width=1)
    dd.ellipse([103, 16, 105, 18], fill=RGBA(AMBER, 190))
    # second loose thread from the left cheek chip
    dd.line([(36, 100), (30, 105), (28, 111)], fill=RGBA(BONE, 80), width=1)
    # a faint warm ember halo from the eye
    out = add_glow_final(out, 58, 78, 12, 12, CANDLE, 28, 2.0)
    return out


# ---------------------------------------------------------------------------
# Metadata, assembly list
# ---------------------------------------------------------------------------

HEADS = {
    "usher": make_head_usher,
    "porter": make_head_porter,
    "conductor": make_head_conductor,
    "violinist": make_head_violinist,
    "chandelier": make_head_chandelier,
    "juggler": make_head_juggler,
    "clown": make_head_clown,
    "warden": make_head_warden,
    "judge": make_head_judge,
    "trainee": make_head_trainee,
    "boss": make_head_boss,
    "player_final": make_head_player_final,
}

HEAD_META = {
    "head_usher": {
        "whoRu": "Швейцар-ключник", "whoEn": "Usher / Keykeeper",
        "owner": "enemy", "enemyKind": "Usher", "location": "foyer",
        "headScaleRecommendation": 1.0,
        "palette": ["ink", "deep", "slate", "wine", "ember", "amber", "candle",
                    "bone", "porcelain", "gold"],
        "silhouetteRu": "высокий кивер с латунной бляхой-замочной скважиной и козырьком, "
                        "строгая фарфоровая маска, восковые усы с опущенными кончиками, "
                        "бородка, винный воротник с золотым кантом",
        "notesRu": "не улыбается: усы и рот опущены; билетёр-церемониймейстер Фойе",
    },
    "head_porter": {
        "whoRu": "Носильщик с тележкой", "whoEn": "Porter",
        "owner": "enemy", "enemyKind": "Porter", "location": "foyer",
        "headScaleRecommendation": 0.97,
        "palette": ["ink", "deep", "slate", "teal", "moss", "wine", "ember",
                    "amber", "candle", "bone", "porcelain", "gold"],
        "silhouetteRu": "низкая кожаная кепка с козырьком вправо, широкое тяжёлое лицо, "
                        "щетина, шрам через левую щёку, повязка через правую бровь, "
                        "кожаный воротник с заклёпками и бляхой",
        "notesRu": "самое широкое лицо в наборе; подходит кисти головы 0.97 на теле 1.15",
    },
    "head_conductor": {
        "whoRu": "Дирижёр «Мэтр Такт»", "whoEn": "The Conductor",
        "owner": "enemy", "enemyKind": "Conductor", "location": "opera",
        "headScaleRecommendation": 1.05,
        "palette": ["ink", "deep", "slate", "teal", "wine", "amber", "candle",
                    "bone", "porcelain", "gold"],
        "silhouetteRu": "чёрный высокий воротник-крылья с винным подбоем и золотым кантом, "
                        "узкая фарфоровая маска, залитые назад чёрные волосы, пенсне на "
                        "золотой цепочке, тонкие усы, айвори-манишка с винным галстуком",
        "notesRu": "силуэт «узкий и высокий», отличается от парика судьи и волос скрипача",
    },
    "head_violinist": {
        "whoRu": "Скрипач «Первая скрипка»", "whoEn": "The First Violin",
        "owner": "enemy", "enemyKind": "Violinist", "location": "opera",
        "headScaleRecommendation": 1.0,
        "palette": ["ink", "deep", "slate", "teal", "moss", "wine", "ember",
                    "amber", "candle", "bone", "porcelain", "gold"],
        "silhouetteRu": "смычок у левого плеча (дерево + белый волос), длинные тёмно-каштановые "
                        "бакенбарды, шрам через правую щёку со стежками, усталые полуприкрытые "
                        "глаза, янтарный подбородник под левой челюстью, поношенный фрак",
        "notesRu": "смычок вынесен за силуэт головы, чтобы читался даже в 40 px",
    },
    "head_chandelier": {
        "whoRu": "Люстра-обманка «Погасшая»", "whoEn": "The Extinguished Chandelier",
        "owner": "enemy", "enemyKind": "Chandelier", "location": "opera",
        "headScaleRecommendation": 0.96,
        "palette": ["ink", "deep", "slate", "teal", "moss", "wine", "ember",
                    "amber", "candle", "bone", "porcelain", "gold"],
        "silhouetteRu": "фарфоровое лицо в латунном кольце с заклёпками и патиной, пять свечных "
                        "огарков с огоньками, сажа на лбу и у глаз, пустые глазницы с "
                        "угольками-огоньками, трещины, латунный воротник",
        "notesRu": "три свечи = слабые точки; огоньки горят и гаснут вместе с поведением врага",
    },
    "head_juggler": {
        "whoRu": "Жонглёр «Трибль»", "whoEn": "The Juggler",
        "owner": "enemy", "enemyKind": "Juggler", "location": "circus",
        "headScaleRecommendation": 1.0,
        "palette": ["ink", "deep", "slate", "wine", "ember", "amber", "candle",
                    "bone", "porcelain", "gold"],
        "silhouetteRu": "винно-кремовый колпак с длинным свисающим рогом и бубенцом, "
                        "короткий второй рог, полосатая оборка, ромбы грима вокруг глаз, "
                        "красный нос, широкая ухмылка с трещиной, отколотый подбородок",
        "notesRu": "весёлая маска, но трещина и сажа выдают куклу; бубенцы — золотые",
    },
    "head_clown": {
        "whoRu": "Клоун-хлопушка «Пистон»", "whoEn": "The Clown / Popper",
        "owner": "enemy", "enemyKind": "Clown", "location": "circus",
        "headScaleRecommendation": 0.94,
        "palette": ["ink", "deep", "slate", "teal", "moss", "wine", "ember",
                    "amber", "candle", "bone", "porcelain", "gold"],
        "silhouetteRu": "круглое лицо в белом гриме, конус-хлопушка с помпоном, красный нос, "
                        "широкая ухмылка, бирюзовые пятна вокруг глаз, двухрядная оборка, "
                        "выцветшие вино/мох, сколы краски",
        "notesRu": "краски выцветшие и «потёртые», не ярко-карнавальные; крови нет",
    },
    "head_warden": {
        "whoRu": "Смотритель арены", "whoEn": "The Warden",
        "owner": "enemy", "enemyKind": "Warden", "location": "trial",
        "headScaleRecommendation": 1.0,
        "palette": ["ink", "deep", "slate", "teal", "moss", "ember", "amber",
                    "candle", "bone", "gold"],
        "silhouetteRu": "глухой кованый шлем с вертикальной прорезью и угольком внутри, "
                        "центральное ребро, заклёпки, дымовые отверстия, шарнир и кляммера, "
                        "горизонт из трёх железных пластин, патина и вмятины",
        "notesRu": "заменяет голову-башню: шлем и есть «башня»; лицо не читается намеренно",
    },
    "head_judge": {
        "whoRu": "Слепой судья", "whoEn": "The Blind Judge",
        "owner": "enemy", "enemyKind": "Judge", "location": "trial",
        "headScaleRecommendation": 1.05,
        "palette": ["ink", "deep", "slate", "teal", "moss", "wine", "amber",
                    "candle", "bone", "porcelain", "gold"],
        "silhouetteRu": "белый парик с локонами в три ряда, грязная повязка через глаза с узлом "
                        "и хвостами, суровый фарфоровый рот, золотые весы на лбу, "
                        "винная мантия с золотой цепью",
        "notesRu": "слепой: глаза закрыты повязкой, слух — ключ боя; весы на лбу читаются в 64 px",
    },
    "head_trainee": {
        "whoRu": "Спотыкающийся служка", "whoEn": "The Stumbling Trainee",
        "owner": "enemy", "enemyKind": "Trainee", "location": "tutorial",
        "headScaleRecommendation": 1.05,
        "palette": ["ink", "deep", "slate", "moss", "wine", "amber", "candle",
                    "bone", "porcelain", "gold"],
        "silhouetteRu": "перекошенная великоватая фуражка с разорванным козырьком, "
                        "потрёпанное фарфоровое лицо, разошедшийся шов через всё лицо со "
                        "стежками, асимметричные глаза, скол на щеке, дешёвый воротник без канта",
        "notesRu": "бедный родственник швейцара: та же форма, но мятая и без золота",
    },
    "head_boss": {
        "whoRu": "Кристиан, Администратор", "whoEn": "Christian, the Administrator",
        "owner": "boss", "bossId": "boss.usher", "location": "foyer",
        "headScaleRecommendation": 1.15,
        "palette": ["ink", "deep", "slate", "wine", "ember", "amber", "candle",
                    "bone", "porcelain", "gold"],
        "silhouetteRu": "высокий кивер с золотой тульей и золотым ключом-бляхой, бледная маска "
                        "с пустыми глазницами и угольками, рот — золотая улыбка-трещина, "
                        "золотые швы по маске, винный воротник с золотым кантом",
        "notesRu": "заменяет текущий пустой круг head_boss; ключ и улыбка — «смотритель», "
                  "вино/золото — Администратор; подходит и другим боссам по умолчанию",
    },
    "head_player_final": {
        "whoRu": "Бездушный — финальная маска", "whoEn": "The Soulless - final mask",
        "owner": "player", "bossId": None, "location": "finale",
        "headScaleRecommendation": 1.28,
        "palette": ["ink", "deep", "slate", "wine", "ember", "amber", "candle",
                    "bone", "porcelain", "gold"],
        "silhouetteRu": "фарфоровая маска героя, обшитая золотыми швами-кинцуги, левый глаз — "
                        "угольковый огонь, правая глазница — пустота с золотой трещиной, "
                        "рваный винный воротник с золотым кантом, обрезанная нить с кольцом",
        "notesRu": "финальная версия базовой head.png; ставится как player head в финале/кат-сцене",
    },
}

# Which costume body each head is meant to sit on (for previews and integration).
# Kept separate so the metadata above stays readable.
COSTUME_BY_HEAD = {
    "head_usher": "foyer_usher",
    "head_porter": "foyer_porter",
    "head_conductor": "opera_conductor",
    "head_violinist": "opera_violinist",
    "head_chandelier": "opera_chandelier",
    "head_juggler": "circus_juggler",
    "head_clown": "circus_clown",
    "head_warden": "foyer_guard",
    "head_judge": "shadow",
    "head_trainee": "player",
    "head_boss": "boss_usher",
    "head_player_final": "player",
}
for _head_id, _costume_id in COSTUME_BY_HEAD.items():
    HEAD_META[_head_id]["costumeId"] = _costume_id


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    ids = argv or list(HEADS)
    for name in ids:
        if name not in HEADS:
            raise SystemExit("unknown head id: " + name + " (known: " +
                             ", ".join(HEADS) + ")")
        img = HEADS[name]()
        path = OUT / ("head_" + name + ".png")
        img.save(path)
        a = np.array(img.getchannel("A"))
        print(f"{path.name}: {img.size} {img.mode} opaque>200={float((a > 200).mean()):.3f} "
              f"bbox={img.getchannel('A').getbbox()}")


if __name__ == "__main__":
    main(sys.argv[1:])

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
    WINE, RGBA, B, W, P, SS, add_glow, arc, blur_mask, brass_band, catmull_rom,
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


def stub_end(img, x, y, color=CANDLE, r=2.2):
    img = add_glow(img, x, y, r * 3.0, r * 2.6, color, 150, 2.0)
    return img


# ---------------------------------------------------------------------------
# 1. head_usher - doorman / keykeeper: shako, brass badge, waxed moustache
# ---------------------------------------------------------------------------


def make_head_usher():
    seed = 3101
    hi = new_canvas()
    hi = draw_neck(hi, width=36, top=116, seed=seed)
    d = ImageDraw.Draw(hi)

    # --- collar behind the chin (wine with gold piping) -------------------
    collar = [(46, 151), (50, 122), (62, 110), (80, 116), (98, 110),
              (110, 122), (114, 151)]
    poly(d, collar, mix(WINE, INK, 0.5))
    line(d, [(50, 124), (62, 112), (80, 118), (98, 112), (110, 124)],
         mix(AMBER, GOLD, 0.25), 1.1, 175)
    line(d, [(47, 148), (48, 128)], mix(INK, WINE, 0.3), 0.8, 120)

    # --- face -------------------------------------------------------------
    hi, fmask = paint_face(hi, 80, 44, 134, 48, "mask", seed=seed,
                           cool=0.36, warm=0.34, mottle=10)
    d = ImageDraw.Draw(hi)

    # stern brow + eyes + nose + waxed moustache
    hi = draw_eye(hi, 60, 84, "slot", seed=seed + 1, glow=True)
    hi = draw_eye(hi, 100, 84, "slot", seed=seed + 2, glow=True)
    d = ImageDraw.Draw(hi)
    draw_brow(d, 60, 72, half=14, tilt=3.2, width=1.9, alpha=210)
    draw_brow(d, 100, 72, half=14, tilt=-3.2, width=1.9, alpha=210)
    draw_nose(d, 80, 92, length=15, width=1.3)
    # waxed two-part moustache with curled tips
    must_l = [(80, 104), (72, 103), (63, 101), (57, 98), (55, 93)]
    must_r = [(80, 104), (88, 103), (97, 101), (103, 98), (105, 93)]
    for m in (must_l, must_r):
        line(d, catmull_rom(m, samples=10), mix(INK, WINE, 0.18), 2.2, 235)
        line(d, [(x, y - 0.9) for x, y in catmull_rom(m, samples=10)],
             mix(SLATE, BONE, 0.25), 0.5, 70)
    # strict mouth under the moustache
    draw_mouth(d, 80, 116, width=24, curve=-1.2, thickness=1.7, alpha=215)
    line(d, [(80, 104), (80, 112)], mix(INK, WINE, 0.1), 0.8, 120)
    # small imperial beard at the chin
    beard = [(74, 122), (80, 120), (86, 122), (84, 130), (80, 134), (76, 130)]
    poly(d, beard, mix(INK, WINE, 0.2), 205)
    line(d, [(78, 124), (80, 133)], mix(SLATE, BONE, 0.2), 0.5, 80)
    line(d, [(82, 124), (80, 133)], mix(SLATE, BONE, 0.2), 0.5, 70)

    # --- shako (кивер): body, brass band, badge, visor --------------------
    hat = [(54, 3), (106, 3), (114, 34), (116, 45), (44, 45), (46, 34)]
    poly(d, hat, mix(SLATE, DEEP, 0.35))
    # left shade / right warm plane
    poly(d, [(54, 3), (72, 3), (70, 45), (46, 45), (47, 34)], mix(DEEP, INK, 0.2), 120)
    line(d, [(105, 5), (112, 34), (113, 43)], mix(AMBER, SLATE, 0.4), 1.0, 95)
    line(d, [(54, 4), (106, 4)], mix(SLATE, BONE, 0.25), 1.0, 170)
    line(d, [(80, 4), (80, 42)], mix(INK, DEEP, 0.15), 0.8, 150)
    # side seams
    line(d, [(58, 5), (55, 44)], mix(INK, DEEP, 0.1), 0.7, 140)
    line(d, [(102, 5), (106, 44)], mix(INK, DEEP, 0.1), 0.7, 140)
    # brass band with rivets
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

    # gold piping on collar front corners
    line(d, [(47, 148), (51, 124)], mix(GOLD, AMBER, 0.3), 0.8, 150)
    line(d, [(113, 148), (109, 124)], mix(GOLD, AMBER, 0.3), 0.8, 150)

    # --- cracks, chips, wear ---------------------------------------------
    draw_crack(d, [(110, 58), (106, 66), (111, 73)], width=0.9, alpha=150,
               highlight=mix(PORCELAIN, CANDLE, 0.4), hl_alpha=55)
    draw_crack(d, [(118, 96), (113, 104), (116, 112), (110, 119)], width=1.1,
               alpha=170, highlight=mix(PORCELAIN, CANDLE, 0.4), hl_alpha=60)
    chip(d, [(40, 102), (45, 97), (49, 102), (46, 108), (41, 109)])
    line(d, [(41, 107), (38, 111), (39, 115)], mix(INK, WINE, 0.25), 0.7, 130)
    # hairline age crack at the temple under the cap
    draw_crack(d, [(46, 60), (51, 66), (48, 72)], width=0.7, alpha=120,
               highlight=None)
    # soot at the neck/collar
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

    # stubble: short bristles over jaw / upper lip / chin
    rng = random.Random(seed + 9)
    for _ in range(150):
        ang = rng.uniform(0, 1)
        side = -1 if rng.random() < 0.5 else 1
        x = 80 + side * rng.uniform(18, 50)
        y = rng.uniform(98, 128) - abs(x - 80) * rng.uniform(0.0, 0.1)
        a = rng.randint(28, 85)
        line(d, [(x, y), (x + rng.uniform(-0.7, 0.7), y + rng.uniform(0.9, 2.2))],
             mix(SLATE, INK, 0.35), 0.45, a)
    for _ in range(30):
        x = 80 + rng.uniform(-16, 16)
        y = rng.uniform(108, 117)
        line(d, [(x, y), (x + rng.uniform(-0.5, 0.5), y + 1.4)],
             mix(SLATE, INK, 0.3), 0.4, rng.randint(25, 60))

    # hard eyes and heavy brows
    hi = draw_eye(hi, 57, 82, "slot", seed=seed + 1, glow=True)
    hi = draw_eye(hi, 103, 82, "slot", seed=seed + 2, glow=True)
    d = ImageDraw.Draw(hi)
    draw_brow(d, 57, 69, half=16, tilt=4.6, width=2.4, alpha=225, arch=1.6)
    draw_brow(d, 103, 69, half=16, tilt=-4.6, width=2.4, alpha=225, arch=1.6)
    draw_nose(d, 80, 92, length=17, width=1.8)
    # broad, unhappy mouth
    draw_mouth(d, 80, 118, width=30, curve=-2.6, thickness=2.0, alpha=225)
    line(d, [(73, 122), (80, 124), (88, 122)], mix(INK, WINE, 0.3), 1.0, 140)
    # scar across the left cheek, stitched
    scar = [(44, 88), (52, 96), (57, 108), (63, 120)]
    line(d, catmull_rom(scar, samples=8), mix(BONE, CANDLE, 0.2), 1.1, 150)
    line(d, [(x + 0.8, y) for x, y in catmull_rom(scar, samples=8)],
         mix(SLATE, WINE, 0.3), 0.5, 90)
    for sx, sy in ((49, 93), (56, 108), (62, 119)):
        line(d, [(sx - 2.2, sy - 0.8), (sx + 2.0, sy + 1.0)],
             mix(BONE, GOLD, 0.3), 0.55, 120)

    # bandage over the right brow, tied at the temple
    band = [(92, 50), (103, 55), (114, 62), (124, 70), (119, 77),
            (109, 70), (98, 63), (88, 58)]
    poly(d, band, mix(BONE, MOSS, 0.18))
    line(d, band + [band[0]], mix(INK, SLATE, 0.15), 0.8, 200)
    line(d, [(95, 56), (104, 61), (113, 68), (120, 74)], mix(SLATE, INK, 0.3),
         0.55, 120)
    line(d, [(93, 53), (103, 58), (112, 65)], mix(CANDLE, PORCELAIN, 0.4), 0.5, 80)
    # knot + loose tails at the right temple
    filled_ellipse(hi, 124.5, 74, 3.2, 2.8, mix(BONE, MOSS, 0.25))
    d = ImageDraw.Draw(hi)
    line(d, [(126, 76), (131, 82), (129, 88)], mix(BONE, GOLD, 0.2), 0.9, 150)
    line(d, [(124, 77), (126, 85), (122, 91)], mix(BONE, GOLD, 0.2), 0.8, 130)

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
    # seam lines on the cap
    for x in (52, 68, 88, 104):
        line(d, [(x, 5), (x + (x - 80) * 0.08, 38)], mix(INK, WINE, 0.25), 0.6, 110)
    # brim (short, jutting to the right)
    brim = [(108, 32), (126, 33), (140, 41), (136, 47), (118, 43), (104, 39)]
    poly(d, brim, mix(WINE, INK, 0.6))
    line(d, [(108, 33), (126, 34), (139, 41)], mix(AMBER, WINE, 0.4), 0.9, 150)
    line(d, [(110, 40), (126, 41), (134, 45)], mix(INK, WINE, 0.2), 0.8, 190)
    # cap button
    ellipse(d, 79, 9, 2.6, 2.2, fill=mix(GOLD, INK, 0.2))
    ellipse(d, 78.6, 8.4, 0.9, 0.7, fill=CANDLE, alpha=170)
    # band between cap and forehead
    line(d, [(30, 36), (62, 38), (98, 38), (128, 35)], mix(INK, WINE, 0.35), 1.6, 210)

    # chipped front tooth of the mask / cracked cheek
    draw_crack(d, [(96, 96), (92, 102), (95, 108)], width=0.9, alpha=145,
               highlight=mix(PORCELAIN, CANDLE, 0.4), hl_alpha=45)
    chip(d, [(116, 104), (121, 100), (124, 106), (120, 111)])

    # grime at the neck and lower jaw
    hi = paint_mask(hi, blur_mask(poly_mask(hi.size, [(58, 130), (72, 122),
                                                     (94, 122), (108, 132),
                                                     (104, 150), (60, 150)]), 5),
                    mix(SLATE, INK, 0.5), 0.28)
    d = ImageDraw.Draw(hi)
    return finish_head(hi, seed, neck_width=44, scratches=18, rim=105)


# ---------------------------------------------------------------------------
# 3. head_conductor - high collar, pince-nez, thin moustache, ivory/black
# ---------------------------------------------------------------------------


def make_head_conductor():
    seed = 3303
    hi = new_canvas()
    hi = draw_neck(hi, width=30, top=116, seed=seed)
    d = ImageDraw.Draw(hi)

    # high black collar wings behind the head (opera tail-coat collar)
    wing_l = [(22, 152), (25, 92), (31, 48), (39, 30), (49, 40), (51, 82),
              (47, 116), (50, 150)]
    wing_r = [(138, 152), (135, 92), (129, 48), (121, 30), (111, 40), (109, 82),
              (113, 116), (110, 150)]
    for wing, sx in ((wing_l, -1), (wing_r, 1)):
        poly(d, wing, mix(DEEP, INK, 0.25))
        inner = [(x, y) for x, y in wing]
        line(d, inner[1:5], mix(SLATE, TEAL, 0.3), 0.8, 100)
        # wine lining strip along the inner edge
        lining = [(39, 36), (48, 44), (49, 84), (45, 118), (48, 146)]
        if sx < 0:
            line(d, lining, mix(WINE, INK, 0.35), 2.0, 200)
            line(d, [(40, 36), (49, 44), (50, 84), (46, 118)],
                 mix(GOLD, AMBER, 0.2), 0.6, 130)
        else:
            line(d, [(121, 36), (112, 44), (111, 84), (115, 118), (112, 146)],
                 mix(WINE, INK, 0.35), 2.0, 200)
            line(d, [(120, 36), (111, 44), (110, 84), (114, 118)],
                 mix(GOLD, AMBER, 0.2), 0.6, 130)
    # coat shoulders hinted at the bottom corners
    poly(d, [(10, 160), (16, 138), (48, 126), (58, 136), (52, 160)],
         mix(DEEP, INK, 0.3))
    poly(d, [(150, 160), (144, 138), (112, 126), (102, 136), (108, 160)],
         mix(DEEP, INK, 0.3))
    line(d, [(18, 140), (48, 128)], mix(SLATE, BONE, 0.25), 0.7, 90)
    line(d, [(142, 140), (112, 128)], mix(SLATE, BONE, 0.25), 0.7, 90)

    # narrow mask face
    hi, fmask = paint_face(hi, 80, 32, 132, 41, "narrow", seed=seed,
                           base_dark=mix(SLATE, BONE, 0.5),
                           base_light=mix(PORCELAIN, CANDLE, 0.12),
                           cool=0.34, warm=0.32, mottle=8)
    d = ImageDraw.Draw(hi)

    # slicked black hair with a centre part
    hair = [(48, 34), (52, 24), (64, 18), (80, 20), (96, 18), (108, 24),
            (113, 36), (110, 48), (103, 44), (94, 38), (80, 40), (66, 38),
            (57, 44), (50, 48)]
    poly(d, hair, mix(DEEP, INK, 0.3))
    line(d, [(79, 21), (78, 39), (76, 46)], mix(INK, SLATE, 0.2), 0.8, 160)
    line(d, [(55, 30), (67, 23), (80, 24)], mix(SLATE, TEAL, 0.35), 0.7, 80)
    # sideburns
    for sx in (-1, 1):
        poly(d, [(80 + sx * 30, 42), (80 + sx * 36, 60), (80 + sx * 34, 78),
                 (80 + sx * 30, 76), (80 + sx * 28, 58)],
             mix(DEEP, INK, 0.25))

    # thin arched brows
    draw_brow(d, 60, 68, half=12, tilt=1.0, width=1.25, alpha=170, arch=2.8)
    draw_brow(d, 100, 68, half=12, tilt=-1.0, width=1.25, alpha=170, arch=2.8)
    # eyes behind the pince-nez
    hi = draw_eye(hi, 60, 80, "slot", seed=seed + 1, glow=True)
    hi = draw_eye(hi, 100, 80, "slot", seed=seed + 2, glow=True)
    d = ImageDraw.Draw(hi)
    draw_nose(d, 80, 88, length=16, width=1.1, alpha=120)

    # pince-nez: two brass rings, bridge, chain
    for cx in (60, 100):
        ellipse(d, cx, 80, 9.4, 9.4, outline=mix(GOLD, AMBER, 0.2), width=1.2,
                outline_alpha=245)
        ellipse(d, cx, 80, 8.1, 8.1, outline=mix(GOLD, INK, 0.28), width=0.6,
                outline_alpha=160)
        arc(d, cx, 80, 9.6, 9.6, 205, 320, mix(CANDLE, GOLD, 0.4), 0.65, 130)
        # glass sheen
        arc(d, cx - 1, 79, 6.4, 6.0, 200, 300, mix(CANDLE, PORCELAIN, 0.4),
            0.55, 80)
    line(d, [(69.5, 79.5), (74.0, 77.6), (86.0, 77.6), (90.5, 79.5)],
         mix(GOLD, INK, 0.15), 0.9, 220)
    # chain from the right lens down to the collar
    chain = [(109.4, 82.5), (114, 92), (112, 101), (116, 110)]
    line(d, catmull_rom(chain, samples=8), mix(GOLD, INK, 0.1), 0.7, 190)
    for x, y in ((112.5, 95.5), (113.2, 100.5), (114.6, 105.5)):
        ellipse(d, x, y, 1.1, 1.1, fill=mix(GOLD, AMBER, 0.2))

    # thin moustache and a dry mouth
    line(d, [(80, 102), (72, 103), (64, 101), (60, 97)], mix(INK, WINE, 0.1),
         1.5, 220)
    line(d, [(80, 102), (88, 103), (96, 101), (100, 97)], mix(INK, WINE, 0.1),
         1.5, 220)
    draw_mouth(d, 80, 114, width=20, curve=-0.8, thickness=1.2, alpha=195)
    line(d, [(77, 120), (80, 122)], mix(INK, WINE, 0.2), 0.7, 110)

    # ivory shirt front + wine cravat + brass pin at the neck
    shirt = [(63, 130), (80, 122), (97, 130), (95, 143), (80, 149), (65, 143)]
    poly(d, shirt, mix(BONE, PORCELAIN, 0.35))
    line(d, [(63, 130), (80, 122), (97, 130)], mix(INK, SLATE, 0.2), 0.9, 190)
    line(d, [(66, 136), (80, 131), (94, 136)], mix(SLATE, BONE, 0.3), 0.6, 110)
    knot = [(74, 128), (86, 128), (85, 138), (80, 143), (75, 138)]
    poly(d, knot, mix(WINE, INK, 0.25))
    line(d, [(75, 130), (80, 136), (85, 130)], mix(GOLD, AMBER, 0.2), 0.7, 170)
    ellipse(d, 80, 137, 1.8, 1.8, fill=mix(GOLD, AMBER, 0.25))
    ellipse(d, 79.6, 136.6, 0.6, 0.6, fill=CANDLE, alpha=170)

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

    # bow leaning behind the left shoulder (wood stick + horsehair)
    stick = [(15, 156), (20, 122), (25, 86), (31, 48), (34, 30)]
    line(d, catmull_rom(stick, samples=10), mix(WINE, INK, 0.35), 2.2, 245)
    line(d, [(x + 1.2, y + 0.6) for x, y in catmull_rom(stick, samples=10)],
         mix(AMBER, GOLD, 0.35), 0.7, 120)
    hairline = [(19, 156), (24, 120), (29, 86), (34, 52), (36, 34)]
    line(d, catmull_rom(hairline, samples=10), mix(BONE, CANDLE, 0.25), 0.9, 135)
    line(d, [(x + 0.7, y) for x, y in catmull_rom(hairline, samples=10)],
         mix(SLATE, BONE, 0.2), 0.4, 80)
    # frog at the bottom of the bow
    poly(d, [(13, 152), (19, 150), (21, 159), (14, 160)], mix(DEEP, INK, 0.2))
    ellipse(d, 18, 153, 1.6, 1.6, fill=mix(GOLD, AMBER, 0.2))
    # a fallen string / rosin dust
    line(d, [(24, 104), (28, 110), (25, 117)], mix(BONE, GOLD, 0.3), 0.5, 90)

    # worn brown coat collar behind the head, asymmetric
    collar_l = [(28, 156), (34, 122), (48, 106), (62, 114), (58, 146), (48, 158)]
    collar_r = [(132, 156), (126, 124), (112, 104), (100, 114), (104, 148),
                (112, 158)]
    for c in (collar_l, collar_r):
        poly(d, c, mix(WINE, INK, 0.5))
        line(d, c[:4], mix(AMBER, WINE, 0.35), 0.9, 130)
    # worn lapel patch and stitching
    poly(d, [(40, 128), (54, 122), (58, 134), (48, 142), (40, 140)],
         mix(MOSS, INK, 0.35))
    draw_stitches(d, catmull_rom([(41, 130), (50, 126), (56, 133), (49, 139),
                                  (41, 137)], samples=6),
                  mix(BONE, MOSS, 0.3), width=0.55, dash=2.2, gap=2.6, alpha=100)
    # torn collar edge + thread
    line(d, [(126, 124), (120, 118), (122, 112)], mix(INK, WINE, 0.2), 0.8, 170)
    line(d, [(122, 112), (119, 105)], mix(BONE, GOLD, 0.25), 0.5, 100)

    # narrow, tired face
    hi, fmask = paint_face(hi, 80, 34, 132, 42, "narrow", seed=seed,
                           base_dark=mix(SLATE, BONE, 0.48),
                           base_light=mix(PORCELAIN, CANDLE, 0.12),
                           cool=0.36, warm=0.34, mottle=10, chin_shadow=0.4)
    d = ImageDraw.Draw(hi)

    # long dark hair + sideburns
    hair_l = [(40, 38), (46, 26), (60, 20), (80, 22), (100, 20), (114, 26),
              (120, 38), (116, 44), (100, 36), (80, 34), (60, 36), (44, 46)]
    poly(d, hair_l, mix(WINE, INK, 0.45))
    line(d, [(52, 26), (66, 23), (80, 24), (96, 22), (110, 27)],
         mix(AMBER, WINE, 0.25), 0.8, 90)
    for sx in (-1, 1):
        side = [(80 + sx * 38, 40), (80 + sx * 45, 64), (80 + sx * 42, 96),
                (80 + sx * 37, 116), (80 + sx * 33, 112), (80 + sx * 34, 90),
                (80 + sx * 32, 62)]
        poly(d, side, mix(WINE, INK, 0.42))
        for k in range(4):
            y = 54 + k * 14
            line(d, [(80 + sx * (33 + k * 1.2), y),
                     (80 + sx * (40 + k * 1.0), y + 6 + k)],
                 mix(AMBER, WINE, 0.2), 0.5, 80)
    # messy strands over the forehead
    for x0, x1 in ((52, 60), (104, 96), (112, 106)):
        line(d, [(x0, 40), (x1, 34 + (x0 - 80) * 0.05)], mix(WINE, INK, 0.3),
             0.7, 120)

    # tired, half-lidded eyes, sad brows
    hi = draw_eye(hi, 60, 82, "tired", seed=seed + 1)
    hi = draw_eye(hi, 100, 82, "tired", seed=seed + 2)
    d = ImageDraw.Draw(hi)
    draw_brow(d, 60, 69, half=13, tilt=-2.4, width=1.4, alpha=165, arch=2.0)
    draw_brow(d, 100, 69, half=13, tilt=-2.4, width=1.4, alpha=165, arch=2.0)
    draw_nose(d, 80, 90, length=16, width=1.1, alpha=125)
    draw_mouth(d, 80, 114, width=22, curve=-2.0, thickness=1.4, alpha=195)
    line(d, [(80, 116), (80, 121)], mix(INK, WINE, 0.2), 0.6, 120)

    # scar from the right temple through the cheek
    scar = [(108, 58), (101, 71), (96, 84), (88, 96)]
    line(d, catmull_rom(scar, samples=10), mix(BONE, CANDLE, 0.22), 1.1, 150)
    line(d, [(x + 0.9, y) for x, y in catmull_rom(scar, samples=10)],
         mix(WINE, INK, 0.3), 0.5, 85)
    for k in range(3):
        x, y = catmull_rom(scar, samples=10)[(k + 1) * 8]
        line(d, [(x - 2.6, y + 0.6), (x + 2.2, y - 1.0)],
             mix(BONE, GOLD, 0.3), 0.5, 115)
    # rosin / dust on the cheek
    for _ in range(9):
        x = random.Random(seed + _).uniform(86, 112)
        y = random.Random(seed + 50 + _).uniform(88, 120)
        ellipse(d, x, y, 0.6, 0.6, fill=mix(BONE, CANDLE, 0.3), alpha=45)

    # chin-rest of the violin under the left jaw + a hint of the scroll
    arc(d, 62, 126, 20, 12, 200, 330, mix(AMBER, WINE, 0.3), 2.0, 180)
    arc(d, 62, 126, 17, 9.5, 200, 330, mix(GOLD, CANDLE, 0.2), 0.7, 90)
    line(d, [(48, 120), (44, 126), (47, 132)], mix(INK, WINE, 0.3), 1.4, 170)
    ellipse(d, 48, 121.5, 2.2, 2.2, fill=mix(GOLD, INK, 0.2))
    # a small scroll shape at the collar's right shoulder
    scroll = [(118, 150), (124, 144), (122, 136), (116, 134), (114, 140),
              (118, 145)]
    poly(d, scroll, mix(WINE, AMBER, 0.2), 220)
    arc(d, 119, 141, 4.2, 5.2, 30, 300, mix(INK, WINE, 0.2), 0.8, 200)

    # worn cracks
    draw_crack(d, [(46, 88), (51, 94), (49, 101)], width=0.8, alpha=140,
               highlight=mix(PORCELAIN, CANDLE, 0.35), hl_alpha=45)
    draw_crack(d, [(112, 104), (108, 112), (111, 119)], width=0.9, alpha=150,
               highlight=mix(PORCELAIN, CANDLE, 0.35), hl_alpha=45)
    # soot at the neck
    hi = paint_mask(hi, blur_mask(poly_mask(hi.size, [(58, 130), (72, 122),
                                                     (94, 122), (106, 132),
                                                     (101, 148), (60, 148)]), 5),
                    mix(SLATE, INK, 0.5), 0.24)
    d = ImageDraw.Draw(hi)
    return finish_head(hi, seed, neck_width=32, scratches=15, rim=115)


HEADS = {
    "usher": make_head_usher,
    "porter": make_head_porter,
    "conductor": make_head_conductor,
    "violinist": make_head_violinist,
}


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    PREVIEW.mkdir(parents=True, exist_ok=True)
    ids = argv or list(HEADS)
    for name in ids:
        img = HEADS[name]()
        path = OUT / ("head_" + name + ".png")
        img.save(path)
        a = np.array(img.getchannel("A"))
        print(f"{path.name}: {img.size} {img.mode} opaque>200={float((a > 200).mean()):.3f} "
              f"bbox={img.getchannel('A').getbbox()}")


if __name__ == "__main__":
    main(sys.argv[1:])

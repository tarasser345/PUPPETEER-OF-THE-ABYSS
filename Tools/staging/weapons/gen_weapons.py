# -*- coding: utf-8 -*-
"""
gen_weapons.py — детерминированный генератор PNG-оружия для PUPPETEERS OF THE ABYSS.

Задача: убрать «белые круги» вместо оружия у врагов/боссов и дать каждому
персонажу бестиария узнаваемый силуэт оружия в общем стиле базового
`player/blade.png` / `player/baton.png` (тёмная обводка, потёртости, палитра
Palette.cs, PPU 256, пивот `P.Blade = (0.5, 0)` — рукоять внизу по центру).

Запуск:
    python Tools/staging/weapons/gen_weapons.py            # всё + превью + манифест
    python Tools/staging/weapons/gen_weapons.py --only id1,id2   # отладка отдельных
    python Tools/staging/weapons/gen_weapons.py --no-sheet       # без contact sheet

Пишет ТОЛЬКО в Tools/staging/weapons/. В Assets/ ничего не копирует —
см. manifest.json / README.md (схема интеграции).
"""

from __future__ import annotations

import json
import math
import os
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import weapon_lib as L  # noqa: E402
from weapon_lib import (AMBER, BONE, CANDLE, DEEP, EMBER, GOLD, INK, MOSS,  # noqa: E402
                        PORCELAIN, SLATE, TEAL, WINE, Paint, mix)

# ----------------------------------------------------------------------------
# Пути / детерминизм
# ----------------------------------------------------------------------------

ROOT = Path(r"E:\PUPPETEERS OF THE ABYSS")
STAGE = ROOT / "Tools" / "staging" / "weapons"
PREVIEW = STAGE / "preview"
SEED = 20261203
random.seed(SEED)
np.random.seed(SEED)

# ----------------------------------------------------------------------------
# Материалы: вертикальные рампы «свет справа» (как в base art)
# ----------------------------------------------------------------------------

IRON = [
    (0.00, mix(SLATE, INK, 0.84)),
    (0.24, mix(SLATE, INK, 0.45)),
    (0.50, mix(SLATE, TEAL, 0.30)),
    (0.70, mix(SLATE, BONE, 0.34)),
    (0.83, mix(SLATE, BONE, 0.48)),
    (0.93, mix(SLATE, TEAL, 0.40)),
    (1.00, mix(SLATE, INK, 0.76)),
]

IRON_DARK = [
    (0.00, mix(INK, SLATE, 0.30)),
    (0.30, mix(INK, SLATE, 0.62)),
    (0.58, mix(SLATE, TEAL, 0.32)),
    (0.76, mix(SLATE, BONE, 0.20)),
    (0.90, mix(SLATE, TEAL, 0.36)),
    (1.00, mix(INK, SLATE, 0.40)),
]

BRASS = [
    (0.00, mix(GOLD, INK, 0.86)),
    (0.20, mix(GOLD, INK, 0.40)),
    (0.46, mix(GOLD, AMBER, 0.32)),
    (0.66, mix(AMBER, GOLD, 0.35)),
    (0.80, mix(CANDLE, AMBER, 0.42)),
    (0.91, mix(AMBER, GOLD, 0.30)),
    (1.00, mix(GOLD, INK, 0.72)),
]

BRASS_DARK = [
    (0.00, mix(GOLD, INK, 0.90)),
    (0.30, mix(GOLD, INK, 0.62)),
    (0.58, mix(GOLD, AMBER, 0.18)),
    (0.78, mix(AMBER, GOLD, 0.30)),
    (0.92, mix(AMBER, GOLD, 0.12)),
    (1.00, mix(GOLD, INK, 0.80)),
]

IVORY = [
    (0.00, mix(BONE, INK, 0.62)),
    (0.24, mix(BONE, INK, 0.30)),
    (0.52, mix(BONE, PORCELAIN, 0.36)),
    (0.72, mix(PORCELAIN, CANDLE, 0.44)),
    (0.86, mix(PORCELAIN, AMBER, 0.22)),
    (1.00, mix(BONE, INK, 0.52)),
]


def wood_ramp(base=None):
    base = base or mix(WINE, INK, 0.42)
    return [
        (0.00, mix(base, INK, 0.80)),
        (0.26, mix(base, INK, 0.32)),
        (0.54, mix(base, AMBER, 0.20)),
        (0.72, mix(base, AMBER, 0.36)),
        (0.86, mix(base, GOLD, 0.28)),
        (1.00, mix(base, INK, 0.70)),
    ]


def leather_ramp(base=None):
    base = base or mix(WINE, INK, 0.62)
    return [
        (0.00, mix(base, INK, 0.82)),
        (0.28, mix(base, INK, 0.36)),
        (0.56, mix(base, EMBER, 0.16)),
        (0.74, mix(base, AMBER, 0.22)),
        (0.88, mix(base, EMBER, 0.10)),
        (1.00, mix(base, INK, 0.74)),
    ]


# матовая кованая сталь (крюк люстры): без «пластикового» блеска
IRON_MATTE = [
    (0.00, mix(INK, SLATE, 0.22)),
    (0.30, mix(INK, SLATE, 0.52)),
    (0.58, mix(SLATE, TEAL, 0.26)),
    (0.76, mix(SLATE, BONE, 0.16)),
    (0.90, mix(SLATE, TEAL, 0.30)),
    (1.00, mix(INK, SLATE, 0.38)),
]

# тёмный орех трости: коричневая древесина, а не «латунь» (меньше тёплых бликов)
WOOD_WALNUT = [
    (0.00, mix(WINE, INK, 0.76)),
    (0.26, mix(WINE, INK, 0.46)),
    (0.56, mix(WINE, EMBER, 0.16)),
    (0.74, mix(AMBER, WINE, 0.26)),
    (0.88, mix(GOLD, WINE, 0.20)),
    (1.00, mix(WINE, INK, 0.70)),
]

# кожа чемодана носильщика: тёплый коричневый (не бордо)
CASE_LEATHER = [
    (0.00, mix(INK, EMBER, 0.22)),
    (0.26, mix(EMBER, INK, 0.52)),
    (0.54, mix(EMBER, INK, 0.24)),
    (0.74, mix(AMBER, EMBER, 0.22)),
    (0.88, mix(GOLD, EMBER, 0.18)),
    (1.00, mix(INK, EMBER, 0.30)),
]
WOOD_ASH = wood_ramp(mix(BONE, INK, 0.52))
LEATHER_BLACK = leather_ramp(mix(INK, WINE, 0.30))
WAX = [
    (0.00, mix(BONE, INK, 0.55)),
    (0.30, mix(BONE, INK, 0.20)),
    (0.60, mix(BONE, PORCELAIN, 0.30)),
    (0.82, mix(PORCELAIN, CANDLE, 0.55)),
    (1.00, mix(BONE, INK, 0.45)),
]

# ----------------------------------------------------------------------------
# Общие декоративные приёмы
# ----------------------------------------------------------------------------


def round_rect_mask(p, x0, y0, x1, y1, r=2.0):
    m = p.blank()
    box = [int(round(x0 * L.SS)), int(round(y0 * L.SS)),
           int(round(x1 * L.SS)), int(round(y1 * L.SS))]
    ImageDraw.Draw(m).rounded_rectangle(box, radius=L.W(r), fill=255)
    return m


def add_collar(p, x0, y0, x1, y1, ramp=BRASS, r=1.5, edge=True):
    """Металлическое кольцо/оковка поперёк вертикальной оси."""
    m = round_rect_mask(p, x0, y0, x1, y1, r)
    p.paint(m, mix(ramp[2][1], INK, 0.10))
    p.hshade(m, ramp)
    if edge:
        p.line([(x0 + 0.6, y0 + 0.6), (x1 - 0.6, y0 + 0.6)],
               mix(ramp[1][1], INK, 0.25), 0.45, alpha=150)
        p.line([(x0 + 0.8, y1 - 0.5), (x1 - 0.8, y1 - 0.5)],
               mix(ramp[1][1], CANDLE, 0.25), 0.4, alpha=110)
    return m


def add_rivet(p, x, y, r=1.5, ramp=BRASS, seed=0):
    base = mix(ramp[2][1], INK, 0.20)
    p.ellipse(x, y, r + 0.35, r + 0.35, mix(base, INK, 0.55))
    p.ellipse(x, y, r, r, base)
    p.ellipse(x - r * 0.28, y - r * 0.30, max(0.45, r * 0.38), max(0.45, r * 0.34),
              mix(CANDLE, base, 0.30), alpha=225)


def add_stitches(p, pts, color=mix(AMBER, GOLD, 0.4), dash=2.4, gap=2.2,
                 width=0.45, alpha=150):
    """Пунктирный шов по ломаной (координаты финального холста)."""
    acc = 0.0
    drawing = True
    for (x1, y1), (x2, y2) in zip(pts[:-1], pts[1:]):
        seg = math.hypot(x2 - x1, y2 - y1)
        if seg < 1e-5:
            continue
        t = 0.0
        while t < seg:
            target = dash if drawing else gap
            step = min(target - acc, seg - t)
            if drawing and step > 0.05:
                u1, u2 = t / seg, (t + step) / seg
                a = (x1 + (x2 - x1) * u1, y1 + (y2 - y1) * u1)
                b = (x1 + (x2 - x1) * u2, y1 + (y2 - y1) * u2)
                p.line([a, b], color, width, alpha, caps=False)
            acc += step
            t += step
            if acc >= target - 1e-5:
                acc = 0.0
                drawing = not drawing


def add_wrap(p, x0, y0, x1, y1, n=5, color=mix(WINE, INK, 0.35), hi=None,
             alpha=190):
    """Обмотка рукояти: косые/горизонтальные витки."""
    hi = hi or mix(color, AMBER, 0.45)
    span = (y1 - y0)
    for i in range(n):
        y = y0 + span * (i + 0.5) / n
        off = 1.4 if i % 2 == 0 else -1.4
        p.line([(x0 + 0.9, y + off), (x1 - 0.9, y - off)], color, 0.75, alpha)
        p.line([(x0 + 1.0, y + off - 0.55), (x1 - 1.0, y - off - 0.55)], hi, 0.32,
               max(0, int(alpha * 0.55)))


def add_grain(p, mask, seed, count=6, color=None, alpha=(16, 44), span=(18, 70)):
    """Древесные/металлические волокна внутри маски."""
    color = color or mix(GOLD, INK, 0.35)
    arr = np.asarray(mask)
    ys, xs = np.where(arr > 120)
    if len(xs) == 0:
        return
    rng = random.Random(seed)
    layer = p.blank()
    d = ImageDraw.Draw(layer)
    for _ in range(count):
        i = rng.randrange(len(xs))
        x0, y0 = xs[i], ys[i]
        length = rng.uniform(*span) * L.SS
        amp = rng.uniform(0.6, 1.6) * L.SS
        pts = []
        steps = int(length / (2.0 * L.SS))
        for k in range(steps):
            pts.append((x0 + math.sin(k * 0.9 + rng.uniform(0, 0.6)) * amp,
                        y0 + k * 2.0 * L.SS))
        if len(pts) >= 2:
            d.line(pts, fill=rng.randint(*alpha),
                   width=L.W(rng.uniform(0.3, 0.55)))
    la = ImageChops.multiply(layer, mask)
    col = Image.new("RGBA", p.hi_size, L.rgba(color, 0))
    col.putalpha(la)
    p._blit(col)


def add_glint(p, pts, color=CANDLE, alpha=190, width=0.7):
    p.line(pts, color, width, alpha)
    if width > 0.55:
        p.line([(x + 0.35, y + 0.2) for x, y in pts], mix(color, PORCELAIN, 0.5),
               width * 0.45, int(alpha * 0.6))


def flame(p, cx, cy, h=13.0, w=5.0, seed=0):
    """Маленькое свечное пламя: тёплое ядро + аддитивное свечение."""
    p.glow(cx, cy - h * 0.15, w * 3.4, h * 2.2, mix(AMBER, CANDLE, 0.35), 90, 2.0)
    body = [(cx, cy - h), (cx + w * 0.52, cy - h * 0.52), (cx + w * 0.34, cy - h * 0.1),
            (cx, cy - h * 0.02), (cx - w * 0.34, cy - h * 0.1),
            (cx - w * 0.52, cy - h * 0.52)]
    p.poly(body, mix(EMBER, AMBER, 0.35))
    p.poly([(cx, cy - h * 0.82), (cx + w * 0.3, cy - h * 0.42), (cx + w * 0.16, cy - h * 0.12),
            (cx, cy - h * 0.06), (cx - w * 0.16, cy - h * 0.12), (cx - w * 0.3, cy - h * 0.42)],
           mix(AMBER, CANDLE, 0.55))
    p.poly([(cx, cy - h * 0.6), (cx + w * 0.15, cy - h * 0.28), (cx, cy - h * 0.08),
            (cx - w * 0.15, cy - h * 0.28)], CANDLE)


def cloth_tails(p, tails, color, seed=0, alpha=255):
    """Мягкие ленты ткани: 2-3 тонких хвоста с лёгким изгибом."""
    for ctrl, widths in tails:
        ribbon = p.mask_ribbon(ctrl, widths)
        p.paint(ribbon, mix(color, INK, 0.18), alpha)
        p.hshade(ribbon, [(0.0, mix(color, INK, 0.55)), (0.5, color),
                          (1.0, mix(color, CANDLE, 0.28))])
        p.line([(x + 0.7, y + 0.3) for x, y in catmull_pts(ctrl)],
               mix(color, CANDLE, 0.35), 0.3, alpha=165)
        p.edge_specks(ribbon, seed + len(ctrl), 3, INK, (20, 70), (0.3, 0.8))


def wax_drip(p, x, y, w=2.0, h=5.0, color=None):
    color = color or mix(PORCELAIN, BONE, 0.35)
    p.mask_poly
    pts = [(x - w / 2, y), (x + w / 2, y), (x + w * 0.36, y + h * 0.72),
           (x + w * 0.5, y + h), (x - w * 0.1, y + h * 0.86),
           (x - w * 0.42, y + h * 0.4)]
    p.poly(pts, color)
    p.line([(x - w * 0.2, y + 0.4), (x - w * 0.26, y + h * 0.8)],
           mix(color, INK, 0.25), 0.35, alpha=150)
    p.line([(x + w * 0.22, y + 0.6), (x + w * 0.2, y + h * 0.6)],
           mix(color, CANDLE, 0.4), 0.3, alpha=120)


# ----------------------------------------------------------------------------
# 1. usher_keycane — трость-ключ (латунь/дерево), 64x256, P.Blade
# ----------------------------------------------------------------------------


def make_usher_keycane():
    p = Paint((64, 256), seed=SEED + 101)
    # --- деревянный стержень трости (орех), виден между латунными узлами ---
    shaft = p.mask_ribbon([(32, 250), (32, 228), (32, 206), (32, 184),
                           (31.7, 166), (31.3, 152)],
                          [13.6, 13.2, 12.8, 12.3, 11.6, 10.9])
    p.paint(shaft, mix(WOOD_WALNUT[2][1], INK, 0.08))
    p.hshade(shaft, WOOD_WALNUT)
    add_grain(p, shaft, SEED + 102, count=10, color=mix(INK, WINE, 0.32),
              alpha=(24, 62), span=(22, 70))
    add_grain(p, shaft, SEED + 103, count=5, color=mix(GOLD, AMBER, 0.30),
              alpha=(12, 32), span=(18, 54))
    p.inner_rim(shaft, mix(GOLD, AMBER, 0.35), 85, 0.7)
    p.line([(25.7, 240), (25.4, 212), (25.5, 186), (25.8, 160)],
           mix(INK, WINE, 0.58), 0.8, alpha=135)

    # --- нижняя латунная пятка (касается пивота) ---
    toe = round_rect_mask(p, 26.5, 240.0, 37.5, 256.0, 3.4)
    p.paint(toe, mix(GOLD, INK, 0.28))
    p.hshade(toe, BRASS)
    p.line([(27.4, 241.2), (36.6, 241.2)], mix(CANDLE, AMBER, 0.2), 0.5, alpha=190)
    add_rivet(p, 32, 249.5, 1.15)

    # --- обмотка рукояти ---
    grip = round_rect_mask(p, 23.6, 190.0, 40.4, 242.0, 3.2)
    p.paint(grip, mix(LEATHER_BLACK[2][1], INK, 0.22))
    p.hshade(grip, LEATHER_BLACK)
    add_wrap(p, 24.6, 193, 39.4, 239, n=6, color=mix(WINE, INK, 0.45),
             hi=mix(GOLD, AMBER, 0.30))
    p.inner_rim(grip, mix(AMBER, GOLD, 0.4), 85, 0.6)

    # --- латунная оковка над рукоятью ---
    add_collar(p, 22.8, 186.0, 41.2, 196.5, BRASS, 2.2)
    add_rivet(p, 26.6, 191.4, 1.15)
    add_rivet(p, 37.4, 191.4, 1.15)
    # декоративное кольцо на дереве
    add_collar(p, 24.2, 162.0, 39.8, 168.0, BRASS_DARK, 1.4)

    # --- ключ: стержень, бородка с двумя зубьями, кольцо-ушко ---
    key_neck = round_rect_mask(p, 27.6, 72.0, 36.4, 152.0, 1.6)
    p.paint(key_neck, mix(GOLD, INK, 0.24))
    p.hshade(key_neck, BRASS)
    p.inner_rim(key_neck, mix(CANDLE, AMBER, 0.3), 120, 0.7)
    p.line([(29.2, 78), (29.2, 148)], mix(CANDLE, AMBER, 0.3), 0.4, alpha=140)

    ward = p.mask_poly([(35.0, 88.0), (50.5, 88.0), (50.5, 96.5), (43.4, 96.5),
                        (43.4, 103.5), (49.8, 103.5), (49.8, 112.0), (35.0, 112.0)])
    p.paint(ward, mix(GOLD, INK, 0.20))
    p.hshade(ward, BRASS)
    p.inner_rim(ward, mix(CANDLE, AMBER, 0.25), 110, 0.65)
    p.line([(36.0, 90.0), (49.0, 90.0)], mix(AMBER, CANDLE, 0.35), 0.5, alpha=200)
    p.line([(36.0, 110.0), (48.4, 110.0)], mix(GOLD, INK, 0.55), 0.5, alpha=175)
    p.line([(43.8, 97.6), (43.8, 102.4)], mix(GOLD, INK, 0.6), 0.45, alpha=165)
    # круглое отверстие в бородке
    p.ellipse(39.6, 101.6, 1.9, 1.6, mix(INK, GOLD, 0.22))
    p.ellipse(39.0, 101.0, 0.8, 0.6, mix(BRASS[2][1], INK, 0.2), alpha=120)
    # насечки на бородке
    for x, y in ((39.5, 92.5), (46.8, 93.0), (41.0, 106.0), (47.2, 106.4)):
        p.line([(x, y), (x + 1.6, y + 0.9)], mix(BONE, GOLD, 0.3), 0.3, alpha=100)

    # кольцо-ушко
    bow_out = p.mask_ellipse(31.5, 44.0, 17.2, 20.8)
    bow_in = p.mask_ellipse(31.5, 44.0, 10.4, 14.6)
    bow = L.ImageChops.subtract(bow_out, bow_in)
    p.paint(bow, mix(GOLD, INK, 0.20))
    p.hshade(bow, BRASS)
    p.inner_rim(bow, mix(CANDLE, AMBER, 0.30), 155, 0.85)
    # литая латунная шишка на стыке
    knob = p.mask_ellipse(31.2, 68.0, 7.3, 6.0)
    p.paint(knob, mix(GOLD, INK, 0.18))
    p.hshade(knob, BRASS)
    p.ellipse(29.5, 66.3, 2.2, 1.5, mix(AMBER, CANDLE, 0.45), alpha=215)
    # литейный шов и скол на кольце
    p.line([(31.5, 23.8), (31.9, 30.0), (31.4, 36.0)], mix(INK, GOLD, 0.35), 0.4, alpha=150)
    p.line([(15.8, 35.0), (19.4, 39.2), (17.4, 43.6)], mix(INK, GOLD, 0.18), 0.6, alpha=195)
    p.line([(48.2, 57.0), (45.6, 51.6)], mix(INK, GOLD, 0.2), 0.5, alpha=175)
    p.line([(34.0, 24.6), (38.6, 24.0), (42.6, 26.0)], mix(AMBER, CANDLE, 0.35), 0.5, alpha=180)

    # патина на латуни
    p.speckle(ward, SEED + 111, 16, mix(TEAL, MOSS, 0.4), alpha=(16, 44), radius=(0.4, 0.9))
    p.speckle(bow, SEED + 112, 22, mix(TEAL, MOSS, 0.45), alpha=(14, 40), radius=(0.4, 1.0))
    p.speckle(key_neck, SEED + 116, 12, mix(TEAL, MOSS, 0.5), alpha=(14, 38), radius=(0.4, 0.9))

    # потертости дерева и латуни
    p.scratches_in(shaft, SEED + 113, 18, color=mix(BONE, GOLD, 0.35),
                   alpha=(18, 55), length=(2, 11), width=(0.3, 0.5))
    p.edge_specks(bow, SEED + 114, 10, INK, (40, 120), (0.7, 1.6))
    p.edge_specks(shaft, SEED + 115, 8, INK, (30, 100), (0.5, 1.2))

    return p.finish(contour=2, rim_strength=150, rim_color=mix(AMBER, CANDLE, 0.25),
                    scratches=14, edge_wear=12)


# ----------------------------------------------------------------------------
# 2. porter_suitcase — тяжёлый чемодан на ремне, 96x160, P.Blade
# ----------------------------------------------------------------------------


def make_porter_suitcase():
    p = Paint((96, 160), seed=SEED + 121)
    # --- корпус чемодана (сверху), рука держит ремень снизу ---
    body = round_rect_mask(p, 6.0, 8.0, 90.0, 100.0, 8.5)
    p.paint(body, mix(CASE_LEATHER[2][1], INK, 0.10))
    p.hshade(body, CASE_LEATHER)
    p.radial(body, 30, 30, 48, 42, mix(AMBER, EMBER, 0.30), 64, 2.0)
    p.radial(body, 76, 94, 34, 32, mix(INK, EMBER, 0.3), 96, 1.6)
    # кожаная фактура: мелкие складки у углов
    for x0, y0, x1, y1 in ((10, 14, 26, 22), (64, 14, 86, 24), (10, 84, 24, 94), (66, 82, 86, 94)):
        p.line([(x0, y0), ((x0 + x1) / 2, y1), (x1, y0)],
               mix(CASE_LEATHER[1][1], INK, 0.25), 0.4, alpha=90, caps=False)

    # тиснение: две продольные латунные полосы-накладки
    for x0, x1 in ((16.0, 23.0), (73.0, 80.0)):
        strip = round_rect_mask(p, x0, 9.0, x1, 99.0, 1.3)
        p.paint(strip, mix(GOLD, INK, 0.35))
        p.hshade(strip, BRASS_DARK)
        add_rivet(p, (x0 + x1) / 2, 20, 1.35)
        add_rivet(p, (x0 + x1) / 2, 54, 1.35)
        add_rivet(p, (x0 + x1) / 2, 88, 1.35)

    # угловые латунные накладки
    for cx, cy, sx, sy in ((14, 16, 1, 1), (82, 16, -1, 1), (14, 92, 1, -1), (82, 92, -1, -1)):
        cap = p.mask_poly([(cx - 7.6 * sx, cy - 7.0 * sy), (cx + 7.6 * sx, cy - 7.0 * sy),
                           (cx + 7.6 * sx, cy + 7.0 * sy), (cx - 2.2 * sx, cy + 7.0 * sy),
                           (cx - 7.6 * sx, cy + 1.2 * sy)])
        p.paint(cap, mix(GOLD, INK, 0.31))
        p.hshade(cap, BRASS_DARK)
        p.inner_rim(cap, mix(AMBER, CANDLE, 0.3), 90, 0.55)
        add_rivet(p, cx, cy, 1.2)

    # центральный замок
    lock = round_rect_mask(p, 42.0, 47.0, 54.0, 64.0, 2.4)
    p.paint(lock, mix(GOLD, INK, 0.26))
    p.hshade(lock, BRASS)
    p.ellipse(48, 53.5, 2.3, 2.3, mix(INK, GOLD, 0.25))
    p.poly([(46.9, 54.7), (49.1, 54.7), (48.4, 60.4), (47.6, 60.4)], mix(INK, GOLD, 0.3))
    p.inner_rim(lock, mix(CANDLE, AMBER, 0.3), 125, 0.5)
    add_rivet(p, 43.8, 49.4, 0.95)
    add_rivet(p, 52.2, 49.4, 0.95)

    # кожаные швы по кромке крышки
    add_stitches(p, [(11.0, 13.0), (85.0, 13.0)], color=mix(AMBER, GOLD, 0.4),
                 dash=2.6, gap=2.4, width=0.4, alpha=150)
    add_stitches(p, [(9.5, 83.0), (86.5, 83.0)], color=mix(AMBER, GOLD, 0.4),
                 dash=2.6, gap=2.4, width=0.4, alpha=150)

    # потёртости и царапины по коже
    p.scratches_in(body, SEED + 122, 26, color=mix(BONE, AMBER, 0.3),
                   alpha=(18, 55), length=(2, 10), width=(0.3, 0.55))
    p.speckle(body, SEED + 123, 26, mix(INK, WINE, 0.35), alpha=(20, 60), radius=(0.5, 1.4))
    p.edge_specks(body, SEED + 124, 14, INK, (40, 120), (0.6, 1.5))
    # ссадина с проблеском металла на боку
    p.line([(60.0, 34.0), (66.0, 38.0), (64.5, 43.0)], mix(INK, CASE_LEATHER[1][1], 0.2), 0.6, alpha=170)
    p.line([(61.0, 35.2), (65.0, 38.2)], mix(AMBER, BONE, 0.35), 0.3, alpha=150)

    # --- ремень вниз: две лямки от углов чемодана сходятся к пивоту ---
    for side in (-1, 1):
        cx = 48 + side * 29
        ctrl = [(cx, 99), (cx - side * 10, 118), (cx - side * 20, 134), (cx - side * 25.5, 143)]
        strap = p.mask_ribbon(ctrl, [11.2, 10.8, 10.2, 9.8])
        p.paint(strap, mix(LEATHER_BLACK[2][1], INK, 0.18))
        p.hshade(strap, LEATHER_BLACK)
        # шов по лямке
        seam = [(x + side * 3.5, y) for x, y in catmull_pts(ctrl)]
        add_stitches(p, seam, color=mix(AMBER, GOLD, 0.35), dash=2.0, gap=2.4,
                     width=0.35, alpha=140)
        # латунный держатель лямки
        kx, ky = cx - side * 6.5, 117
        p.line([(kx - 6.0, ky + 2.0), (kx + 6.0, ky - 2.0)],
               mix(GOLD, INK, 0.42), 2.0, alpha=235)
        p.line([(kx - 6.0, ky + 1.2), (kx + 6.0, ky - 2.8)],
               mix(AMBER, CANDLE, 0.25), 0.5, alpha=180)
        # D-кольцо у корпуса
        ring = p.mask_ring(cx, 100.0, 4.6, 3.6, 2.2)
        p.paint(ring, mix(GOLD, INK, 0.34))
        p.hshade(ring, BRASS_DARK)
        p.inner_rim(ring, mix(AMBER, CANDLE, 0.25), 90, 0.4)
        p.edge_specks(strap, SEED + 125 + side, 6, INK, (30, 95), (0.4, 1.1))

    # центральная латунная рукоять/оковка у пивота (её и держит рука)
    tip = round_rect_mask(p, 38.5, 141.0, 57.5, 160.0, 3.6)
    p.paint(tip, mix(GOLD, INK, 0.24))
    p.hshade(tip, BRASS)
    p.inner_rim(tip, mix(CANDLE, AMBER, 0.3), 130, 0.7)
    add_rivet(p, 48.0, 150.0, 1.3)
    add_rivet(p, 42.6, 146.3, 0.95)
    add_rivet(p, 53.4, 146.3, 0.95)
    p.line([(40.4, 143.0), (55.6, 143.0)], mix(CANDLE, AMBER, 0.3), 0.5, alpha=190)
    p.line([(40.6, 153.6), (55.4, 153.6)], mix(GOLD, INK, 0.6), 0.45, alpha=160)
    # кожаная пятка-накладка на рукояти
    heel = round_rect_mask(p, 40.5, 144.5, 55.5, 149.5, 1.6)
    p.paint(heel, mix(LEATHER_BLACK[2][1], INK, 0.2))
    p.hshade(heel, LEATHER_BLACK)

    # бирка багажа на шнурке (портьерская деталь)
    p.line([(83.0, 96.0), (85.5, 104.0), (84.6, 111.0)], mix(BONE, INK, 0.5), 0.5, alpha=165)
    tag = p.mask_poly([(78.8, 109.0), (88.2, 111.0), (86.6, 124.6), (77.2, 122.2)])
    p.paint(tag, mix(BONE, PORCELAIN, 0.30))
    p.hshade(tag, [(0.0, mix(BONE, INK, 0.30)), (0.6, mix(BONE, CANDLE, 0.25)),
                   (1.0, mix(BONE, INK, 0.40))])
    p.poly([(79.4, 110.2), (87.4, 112.1), (85.9, 115.6), (77.9, 113.6)],
           mix(WINE, INK, 0.35), alpha=170)
    p.line([(79.8, 117.2), (85.2, 118.2)], mix(INK, WINE, 0.3), 0.35, alpha=150)
    p.line([(80.0, 120.0), (84.2, 120.8)], mix(INK, WINE, 0.4), 0.3, alpha=120)
    p.ellipse(83.8, 111.8, 1.0, 1.0, mix(INK, GOLD, 0.3))

    return p.finish(contour=2, rim_strength=150, rim_color=mix(AMBER, CANDLE, 0.2),
                    scratches=16, edge_wear=14)


# ----------------------------------------------------------------------------
# 3. conductor_baton — дирижёрская палочка, 32x192, P.Blade
# ----------------------------------------------------------------------------


def make_conductor_baton():
    p = Paint((32, 192), seed=SEED + 131)
    # тонкая светлая палочка: рукоять латунная снизу, кончик сверху
    stick = p.mask_ribbon([(16, 156), (16, 146), (16, 120), (16, 90), (16, 60), (16, 26)],
                          [5.6, 5.0, 4.0, 3.2, 2.6, 2.2])
    p.paint(stick, mix(IVORY[2][1], INK, 0.20))
    p.hshade(stick, IVORY)
    p.inner_rim(stick, mix(CANDLE, PORCELAIN, 0.5), 130, 0.45)
    add_glint(p, [(17.2, 150), (17.2, 120), (17.0, 88), (16.8, 56), (16.6, 30)],
              color=mix(CANDLE, PORCELAIN, 0.4), alpha=150, width=0.45)
    # тёмная тень по левой стороне стержня
    p.line([(14.9, 150), (14.9, 110), (14.9, 62), (15.1, 30)],
           mix(INK, BONE, 0.30), 0.5, alpha=110)

    # латунная рукоять
    handle = p.mask_ribbon([(16, 190), (16, 178), (16, 166), (16, 154)],
                           [10.0, 11.0, 11.6, 9.2])
    p.paint(handle, mix(GOLD, INK, 0.26))
    p.hshade(handle, BRASS)
    p.inner_rim(handle, mix(CANDLE, AMBER, 0.35), 150, 0.6)
    # насечки рукояти
    for yy in (160, 166, 172, 178, 184):
        p.line([(12.2, yy), (19.6, yy - 0.4)], mix(GOLD, INK, 0.58), 0.42, alpha=170)
    p.line([(12.0, 159.0), (19.9, 158.6)], mix(CANDLE, AMBER, 0.4), 0.35, alpha=150)
    # пятка-наконечник у пивота
    pom = p.mask_ellipse(16, 186.5, 5.6, 5.0)
    p.paint(pom, mix(GOLD, INK, 0.22))
    p.hshade(pom, BRASS)
    p.ellipse(14.6, 184.8, 1.7, 1.3, mix(CANDLE, AMBER, 0.4), alpha=215)
    p.edge_specks(pom, SEED + 132, 4, INK, (40, 110), (0.5, 1.0))

    # латунное кольцо-оковка на стыке
    add_collar(p, 10.2, 150.5, 21.8, 156.5, BRASS, 1.2)

    # винный шёлковый бант на кольце рукояти (оперная деталь)
    knot = p.mask_ellipse(11.8, 154.6, 3.4, 2.6)
    p.paint(knot, mix(WINE, INK, 0.28))
    p.hshade(knot, [(0.0, mix(WINE, INK, 0.62)), (0.6, mix(WINE, EMBER, 0.18)),
                    (1.0, mix(WINE, INK, 0.58))])
    p.inner_rim(knot, mix(EMBER, WINE, 0.3), 90, 0.35)
    for tail, wid in (([(11.0, 156.6), (8.8, 163.0), (7.6, 170.0)], [3.4, 2.6, 1.2]),
                      ([(12.6, 156.8), (13.6, 164.0), (13.0, 171.2)], [3.0, 2.2, 1.0])):
        rib = p.mask_ribbon(tail, wid)
        p.paint(rib, mix(WINE, INK, 0.20))
        p.hshade(rib, [(0.0, mix(WINE, INK, 0.50)), (0.55, mix(WINE, EMBER, 0.22)),
                       (1.0, mix(WINE, INK, 0.55))])
        p.line(tail, mix(EMBER, WINE, 0.25), 0.35, alpha=160)
    # кончик палочки
    tip = p.mask_ellipse(16, 25.0, 2.4, 3.6)
    p.paint(tip, mix(AMBER, WINE, 0.25))
    p.inner_rim(tip, mix(CANDLE, AMBER, 0.4), 150, 0.35)
    p.ellipse(16.4, 23.6, 0.8, 0.9, CANDLE, alpha=210)

    # потёртости
    p.scratches_in(stick, SEED + 133, 12, color=mix(BONE, CANDLE, 0.3),
                   alpha=(16, 46), length=(2, 7), width=(0.28, 0.42))
    p.edge_specks(stick, SEED + 134, 6, INK, (30, 90), (0.4, 0.9))
    p.edge_specks(handle, SEED + 135, 5, INK, (30, 90), (0.4, 0.9))

    return p.finish(contour=1, rim_strength=120, rim_color=mix(AMBER, CANDLE, 0.3),
                    rim_width=1, scratches=10, edge_wear=8)


# ----------------------------------------------------------------------------
# 4. violinist_bow — смычок, 32x320, P.Blade
# ----------------------------------------------------------------------------


def make_violinist_bow():
    p = Paint((32, 320), seed=SEED + 141)
    # --- трость смычка: янтарный лак, лёгкий изгиб ---
    stick = p.mask_ribbon([(16.2, 306), (16.6, 268), (17.4, 224), (17.8, 180),
                           (17.2, 132), (16.2, 84), (15.4, 44)],
                          [4.6, 4.4, 4.0, 3.8, 3.4, 3.0, 2.6])
    p.paint(stick, mix(AMBER, WINE, 0.42))
    p.hshade(stick, [
        (0.00, mix(WINE, INK, 0.62)),
        (0.26, mix(WINE, AMBER, 0.18)),
        (0.56, mix(AMBER, WINE, 0.30)),
        (0.76, mix(AMBER, GOLD, 0.35)),
        (0.88, mix(CANDLE, AMBER, 0.45)),
        (1.00, mix(AMBER, INK, 0.62)),
    ])
    p.inner_rim(stick, mix(AMBER, CANDLE, 0.35), 120, 0.5)
    add_glint(p, [(17.6, 292), (18.2, 240), (18.4, 186), (17.8, 130), (16.8, 76)],
              color=mix(CANDLE, AMBER, 0.35), alpha=130, width=0.4)

    # --- волос: бледная лента слева, почти параллельно трости, с лёгким провисом ---
    hair = p.mask_ribbon([(15.4, 300), (13.6, 264), (11.8, 226), (10.8, 186),
                          (10.8, 146), (11.6, 104), (13.2, 62), (14.6, 36)],
                         [3.4, 3.1, 3.0, 2.9, 2.8, 2.9, 3.0, 3.4])
    p.paint(hair, mix(BONE, CANDLE, 0.52))
    p.hshade(hair, [(0.0, mix(BONE, INK, 0.42)), (0.5, mix(BONE, CANDLE, 0.35)),
                    (0.85, mix(CANDLE, PORCELAIN, 0.45)), (1.0, mix(BONE, INK, 0.35))])
    p.inner_rim(hair, mix(INK, BONE, 0.35), 100, 0.4)
    # отдельные волоски
    rng = random.Random(SEED + 142)
    for i in range(8):
        y0 = 286 - i * 32 + rng.uniform(-5, 5)
        y1 = y0 - rng.uniform(22, 38)
        x0 = 10.6 + math.sin(i * 1.4) * 0.9
        p.line([(x0, y0), (x0 - 0.5, (y0 + y1) / 2), (x0 + 0.2, y1)],
               mix(BONE, INK, 0.22), 0.25, alpha=rng.randint(45, 90))
    # порванный волосок у середины
    p.line([(10.2, 200), (11.0, 194), (10.4, 189)], mix(INK, BONE, 0.3), 0.35, alpha=150)
    p.line([(10.6, 190), (12.2, 185), (12.7, 180)], mix(BONE, CANDLE, 0.4), 0.3, alpha=150)
    # стяжки волоса у колодки и головки
    add_collar(p, 10.6, 290.0, 16.2, 293.6, BRASS_DARK, 0.8)
    add_collar(p, 12.4, 38.0, 16.4, 41.2, BRASS_DARK, 0.8)

    # --- головка смычка (верх) ---
    head = p.mask_poly([(14.6, 40.0), (16.4, 24.0), (18.6, 18.0), (22.4, 21.0),
                        (22.8, 30.0), (20.4, 38.0), (18.8, 46.0), (16.2, 50.0)])
    p.paint(head, mix(AMBER, WINE, 0.35))
    p.hshade(head, WOOD_WALNUT)
    p.inner_rim(head, mix(AMBER, CANDLE, 0.35), 130, 0.5)
    p.poly([(18.2, 20.2), (22.0, 22.4), (22.2, 27.0), (18.6, 24.6)],
           mix(PORCELAIN, BONE, 0.3))  # костяная накладка
    p.line([(18.6, 22.0), (21.6, 24.0)], mix(INK, BONE, 0.35), 0.3, alpha=150)
    # волос крепится в головке
    p.line([(14.8, 38.0), (13.4, 32.0)], mix(BONE, INK, 0.25), 0.5, alpha=170)
    p.ellipse(15.2, 38.6, 1.5, 1.3, mix(WAX[2][1], PORCELAIN, 0.3))

    # --- колодка (frog) и пятка у пивота ---
    frog = p.mask_poly([(10.8, 298.0), (12.2, 288.0), (15.6, 283.0), (21.4, 283.0),
                        (23.6, 292.0), (24.0, 306.0), (22.6, 316.0), (18.0, 319.0),
                        (12.0, 316.0), (9.8, 306.0)])
    p.paint(frog, mix(INK, WINE, 0.32))
    p.hshade(frog, LEATHER_BLACK)
    p.inner_rim(frog, mix(WINE, EMBER, 0.3), 90, 0.55)
    # латунные детали колодки
    eye = p.mask_ring(17.4, 299.0, 4.6, 4.6, 2.4)
    p.paint(eye, mix(GOLD, INK, 0.22))
    p.hshade(eye, BRASS)
    p.ellipse(15.6, 297.2, 1.3, 1.0, mix(CANDLE, AMBER, 0.4), alpha=210)
    add_collar(p, 12.4, 289.0, 23.2, 294.0, BRASS, 1.1)
    p.line([(11.4, 306.0), (22.6, 306.4)], mix(GOLD, INK, 0.5), 0.45, alpha=170)
    p.line([(12.0, 311.0), (22.0, 311.0)], mix(INK, WINE, 0.2), 0.5, alpha=200)

    # кожаная обмотка рукояти чуть выше колодки
    grip = round_rect_mask(p, 11.8, 268.0, 22.2, 284.0, 2.2)
    p.paint(grip, mix(LEATHER_BLACK[2][1], INK, 0.15))
    p.hshade(grip, LEATHER_BLACK)
    add_wrap(p, 12.6, 269.5, 21.4, 282.5, n=4, color=mix(WINE, INK, 0.42),
             hi=mix(AMBER, GOLD, 0.25))
    add_rivet(p, 17.0, 275.5, 1.0)

    # потёртости
    p.scratches_in(stick, SEED + 143, 16, color=mix(CANDLE, AMBER, 0.4),
                   alpha=(16, 50), length=(2, 10), width=(0.25, 0.4))
    p.scratches_in(frog, SEED + 144, 8, color=mix(BONE, EMBER, 0.3),
                   alpha=(18, 45), length=(2, 6), width=(0.3, 0.45))
    p.edge_specks(frog, SEED + 145, 6, INK, (30, 95), (0.4, 1.0))

    return p.finish(contour=1, rim_strength=120, rim_color=mix(AMBER, CANDLE, 0.3),
                    rim_width=1, scratches=12, edge_wear=8)


# ----------------------------------------------------------------------------
# 5. chandelier_chain — цепь с крюком и свечным огарком, 64x320, P.Blade
# ----------------------------------------------------------------------------


def make_chandelier_chain():
    p = Paint((64, 320), seed=SEED + 151)
    # --- рукоять снизу: точеный латунный стержень люстры ---
    grip = p.mask_ribbon([(32, 318), (32, 306), (32, 294), (32, 282)], [13.0, 12.0, 12.4, 9.4])
    p.paint(grip, mix(GOLD, INK, 0.28))
    p.hshade(grip, BRASS)
    for yy in (288, 295, 302, 309):
        p.line([(26.2, yy), (37.8, yy - 0.3)], mix(GOLD, INK, 0.6), 0.45, alpha=170)
    pom = p.mask_ellipse(32, 314.0, 6.2, 5.4)
    p.paint(pom, mix(GOLD, INK, 0.24))
    p.hshade(pom, BRASS)
    p.ellipse(30.2, 312.2, 1.8, 1.3, mix(CANDLE, AMBER, 0.4), alpha=215)
    add_collar(p, 26.0, 280.0, 38.0, 289.0, BRASS, 1.6)

    # --- цепь: чередование звеньев «в плоскости» и «в профиль» ---
    link_ramp = [(0.0, mix(INK, GOLD, 0.30)), (0.4, mix(GOLD, INK, 0.55)),
                 (0.7, mix(GOLD, AMBER, 0.18)), (1.0, mix(GOLD, INK, 0.78))]
    y = 286
    idx = 0
    while y > 196:
        if idx % 2 == 0:
            ring = p.mask_ring(32, y - 7, 4.6, 8.0, 2.6)
            p.paint(ring, mix(GOLD, INK, 0.42))
            p.hshade(ring, link_ramp)
            p.inner_rim(ring, mix(AMBER, CANDLE, 0.25), 110, 0.4)
        else:
            edge_link = p.mask_ellipse(32, y - 7, 1.9, 6.4)
            p.paint(edge_link, mix(GOLD, INK, 0.55))
            p.hshade(edge_link, link_ramp)
            p.line([(31.0, y - 11), (31.0, y - 3)], mix(AMBER, GOLD, 0.3), 0.4, alpha=160)
        y -= 15
        idx += 1

    # --- латунный узел с крюком-держателем свечи ---
    collar = p.mask_ellipse(32, 196.0, 8.0, 5.0)
    p.paint(collar, mix(GOLD, INK, 0.25))
    p.hshade(collar, BRASS)
    p.inner_rim(collar, mix(CANDLE, AMBER, 0.3), 130, 0.5)

    # свечной кронштейн справа: плечо + каплеуловитель
    arm = p.mask_ribbon([(34, 192), (42, 189), (48, 186), (50, 182)], [3.2, 3.4, 3.0, 2.6])
    p.paint(arm, mix(GOLD, INK, 0.3))
    p.hshade(arm, BRASS_DARK)
    pan = p.mask_ellipse(48.5, 180.0, 9.6, 3.6)
    p.paint(pan, mix(GOLD, INK, 0.22))
    p.hshade(pan, BRASS)
    p.inner_rim(pan, mix(CANDLE, AMBER, 0.3), 130, 0.5)
    # свечной огарок
    candle_h = 32.0
    candle_top = 150.0
    wax = round_rect_mask(p, 44.2, candle_top, 53.2, 178.6, 1.6)
    p.paint(wax, mix(WAX[3][1], INK, 0.12))
    p.hshade(wax, WAX)
    p.inner_rim(wax, mix(PORCELAIN, CANDLE, 0.5), 110, 0.45)
    # натёки воска
    wax_drip(p, 45.6, 160.0, 1.5, 6.5)
    wax_drip(p, 51.8, 156.0, 1.4, 5.0)
    wax_drip(p, 47.6, 168.0, 1.2, 4.0)
    # оплавившаяся кромка
    p.line([(44.3, candle_top + 1.0), (48.0, candle_top - 0.8), (53.0, candle_top + 0.6)],
           mix(PORCELAIN, AMBER, 0.35), 0.6, alpha=200)
    # фитиль и пламя
    p.line([(48.6, candle_top + 0.6), (48.2, candle_top - 3.4)], mix(INK, BONE, 0.25),
           0.55, alpha=220)
    flame(p, 48.2, candle_top - 3.2, h=11.5, w=4.2)

    # --- цепь выше, к крюку ---
    y = 190
    idx = 0
    while y > 118:
        if idx % 2 == 0:
            ring = p.mask_ring(32, y - 6, 4.2, 7.0, 2.4)
            p.paint(ring, mix(GOLD, INK, 0.45))
            p.hshade(ring, link_ramp)
        else:
            edge_link = p.mask_ellipse(32, y - 6, 1.7, 5.6)
            p.paint(edge_link, mix(GOLD, INK, 0.58))
            p.hshade(edge_link, link_ramp)
        y -= 13
        idx += 1

    # --- верхний крюк: кованое железо, изгиб влево ---
    hook_stem = p.mask_ribbon([(32, 126), (32, 108), (31, 92)], [5.0, 5.0, 4.6])
    p.paint(hook_stem, mix(INK, SLATE, 0.45))
    p.hshade(hook_stem, IRON_MATTE)
    hook = p.mask_ribbon([(31, 94), (28, 74), (20, 56), (11, 44), (7.4, 34),
                          (10.6, 27), (18, 28), (24, 36)],
                         [4.6, 4.6, 4.4, 4.0, 3.2, 2.6, 1.6, 0.7])
    p.paint(hook, mix(INK, SLATE, 0.55))
    p.hshade(hook, IRON_MATTE)
    p.inner_rim(hook, mix(SLATE, BONE, 0.30), 95, 0.55, side="right")
    p.line([(29.0, 88), (24.0, 66), (16.0, 48), (9.6, 36), (9.0, 30)],
           mix(SLATE, BONE, 0.42), 0.5, alpha=150)
    # бородка крюка
    p.poly([(9.0, 26.0), (14.6, 29.0), (13.2, 35.6), (10.2, 31.0)],
           mix(IRON_MATTE[1][1], INK, 0.20))
    p.line([(10.4, 27.4), (13.4, 30.4)], mix(SLATE, BONE, 0.30), 0.4, alpha=170)
    # кольцо, соединяющее крюк и цепь
    hoop = p.mask_ring(32, 122, 5.6, 5.0, 2.6)
    p.paint(hoop, mix(GOLD, INK, 0.35))
    p.hshade(hoop, BRASS_DARK)
    p.inner_rim(hoop, mix(AMBER, CANDLE, 0.25), 100, 0.4)

    # патина/копоть
    p.speckle(hook, SEED + 152, 20, mix(INK, TEAL, 0.35), alpha=(24, 70), radius=(0.5, 1.6))
    p.speckle(pan, SEED + 153, 10, mix(INK, TEAL, 0.3), alpha=(20, 55), radius=(0.4, 1.1))
    p.scratches_in(hook, SEED + 154, 10, color=mix(BONE, SLATE, 0.35),
                   alpha=(18, 50), length=(2, 8), width=(0.3, 0.5))
    p.scratches_in(grip, SEED + 155, 10, color=mix(BONE, GOLD, 0.3),
                   alpha=(16, 46), length=(2, 7), width=(0.3, 0.45))
    p.edge_specks(hook, SEED + 156, 8, INK, (36, 110), (0.5, 1.2))
    p.edge_specks(grip, SEED + 157, 5, INK, (30, 95), (0.4, 1.0))

    return p.finish(contour=2, rim_strength=140, rim_color=mix(AMBER, CANDLE, 0.2),
                    scratches=14, edge_wear=10)


# ----------------------------------------------------------------------------
# helpers: кривые, звёзды, диски, полосатые заливки
# ----------------------------------------------------------------------------


def catmull_pts(points, samples=12):
    return L.catmull_rom(points, samples=samples)


def star_poly(cx, cy, r_out, r_in, points=5, rot=-math.pi / 2):
    pts = []
    for i in range(points * 2):
        r = r_out if i % 2 == 0 else r_in
        a = rot + math.pi * i / points
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


def clipped_layer(p, draw_fn, mask):
    """Слой произвольной живописи, обрезанный по маске."""
    lay = Image.new("RGBA", p.hi_size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    draw_fn(d)
    lay.putalpha(ImageChops.multiply(lay.getchannel("A"), mask))
    p._blit(lay)


def disc(p, cx, cy, rx, ry, base, seed=0, rim=None, hub=True, bolts=0):
    """Круглый диск (диск штанги, навершие): объём + концентрические канавки."""
    m = p.mask_ellipse(cx, cy, rx, ry)
    p.paint(m, mix(base, INK, 0.30))
    p.hshade(m, [
        (0.00, mix(base, INK, 0.72)),
        (0.28, mix(base, INK, 0.30)),
        (0.58, mix(base, AMBER, 0.16)),
        (0.78, mix(base, CANDLE, 0.30)),
        (0.92, mix(base, AMBER, 0.18)),
        (1.00, mix(base, INK, 0.66)),
    ])
    p.inner_rim(m, mix(CANDLE, base, 0.35), 120, 0.7)
    # концентрические канавки
    for t, a in ((0.72, 120), (0.52, 90)):
        groove = p.mask_ring(cx, cy, rx * t, ry * t, 0.75)
        p.paint(groove, mix(base, INK, 0.55), a)
    if rim is not None:
        rr = p.mask_ring(cx, cy, rx * 0.93, ry * 0.93, 4.2)
        p.paint(rr, mix(rim, INK, 0.25))
        p.hshade(rr, BRASS_DARK if rim == GOLD else IRON)
        p.inner_rim(rr, mix(CANDLE, rim, 0.30), 90, 0.5)
    if hub:
        hubm = p.mask_ellipse(cx, cy, rx * 0.24, ry * 0.24)
        p.paint(hubm, mix(SLATE, INK, 0.5))
        p.hshade(hubm, IRON)
        p.inner_rim(hubm, mix(SLATE, BONE, 0.35), 100, 0.5)
        ring = p.mask_ring(cx, cy, rx * 0.30, ry * 0.30, 1.6)
        p.paint(ring, mix(GOLD, INK, 0.4), 150)
    if bolts:
        for i in range(bolts):
            a = -math.pi / 2 + math.tau * i / bolts
            add_rivet(p, cx + math.cos(a) * rx * 0.78, cy + math.sin(a) * ry * 0.78, 1.25)
    return m


# ----------------------------------------------------------------------------
# 6. juggler_pin — цирковая кегля, 64x192, P.Blade
# ----------------------------------------------------------------------------


def make_juggler_pin():
    p = Paint((64, 192), seed=SEED + 161)
    wine = mix(WINE, INK, 0.12)
    cream = mix(PORCELAIN, BONE, 0.35)
    # корпус: луковица сверху, сужение к рукояти снизу
    bulb = p.mask_ellipse(32, 54, 17.2, 29.0)
    neck = p.mask_ribbon([(32, 80), (32, 98), (32, 118), (32, 138)],
                         [25.0, 20.0, 15.6, 12.4])
    body = p.union(bulb, neck)
    body = p.bite(body, SEED + 162, count=6, radius=(0.7, 1.6),
                  where=lambda x, y: y < 40 or y > 120)
    p.paint(body, mix(cream, INK, 0.10))
    p.hshade(body, [(0.0, mix(cream, INK, 0.62)), (0.30, mix(cream, INK, 0.18)),
                    (0.58, mix(cream, PORCELAIN, 0.55)), (0.76, mix(PORCELAIN, CANDLE, 0.50)),
                    (0.90, mix(cream, AMBER, 0.18)), (1.0, mix(cream, INK, 0.58))])
    # верхние поперечные полосы (в цвет вина) поверх луковицы
    for y0, y1 in ((34.0, 42.0), (62.0, 70.0)):
        band = L.ImageChops.lighter(p.mask_rect(14, y0, 50, y1),
                                    p.mask_ellipse(32, (y0 + y1) / 2, 18, (y1 - y0) / 2))
        p.paint(L.ImageChops.multiply(band, bulb), mix(wine, INK, 0.12), 215)
    for y0, y1 in ((88.0, 98.0), (112.0, 122.0), (132.0, 140.0)):
        band = p.mask_rect(10, y0, 54, y1)
        p.paint(L.ImageChops.multiply(band, body), mix(wine, INK, 0.12), 215)
    # блик по правому краю
    p.inner_rim(body, mix(PORCELAIN, CANDLE, 0.45), 140, 0.9)
    # верхняя латунная шишка-бубенец
    knob = p.mask_ellipse(32, 19, 6.6, 8.0)
    p.paint(knob, mix(GOLD, INK, 0.25))
    p.hshade(knob, BRASS)
    p.inner_rim(knob, mix(CANDLE, AMBER, 0.3), 120, 0.6)
    p.ellipse(32, 12.4, 3.4, 3.2, mix(GOLD, INK, 0.30))
    p.ellipse(30.8, 11.2, 1.3, 1.1, mix(AMBER, CANDLE, 0.4), alpha=210)
    p.line([(32.0, 14.6), (32.0, 18.8)], mix(GOLD, INK, 0.6), 0.5, alpha=180)
    add_collar(p, 25.6, 78.0, 38.4, 86.0, BRASS, 1.6)
    # нижняя латунная оковка и кожаная рукоять
    add_collar(p, 24.8, 136.0, 39.2, 143.0, BRASS, 1.6)
    grip = round_rect_mask(p, 25.4, 141.0, 38.6, 184.0, 2.6)
    p.paint(grip, mix(LEATHER_BLACK[2][1], INK, 0.22))
    p.hshade(grip, LEATHER_BLACK)
    add_wrap(p, 26.4, 144, 37.6, 181, n=5, color=mix(WINE, INK, 0.45),
             hi=mix(GOLD, AMBER, 0.25))
    p.inner_rim(grip, mix(AMBER, GOLD, 0.35), 80, 0.55)
    # пятка у пивота
    pom = round_rect_mask(p, 26.6, 180.0, 37.4, 192.0, 2.4)
    p.paint(pom, mix(GOLD, INK, 0.26))
    p.hshade(pom, BRASS)
    add_rivet(p, 32, 186.0, 1.2)
    # потёртости
    p.scratches_in(body, SEED + 163, 18, color=mix(AMBER, BONE, 0.3),
                   alpha=(16, 50), length=(2, 9), width=(0.3, 0.5))
    p.edge_specks(body, SEED + 164, 10, INK, (40, 110), (0.5, 1.3))
    p.edge_specks(grip, SEED + 165, 5, INK, (30, 90), (0.4, 1.0))
    p.speckle(body, SEED + 166, 16, mix(INK, WINE, 0.3), alpha=(16, 44), radius=(0.5, 1.2))

    return p.finish(contour=2, rim_strength=150, rim_color=mix(AMBER, CANDLE, 0.25),
                    scratches=14, edge_wear=10)


# ----------------------------------------------------------------------------
# 7. strongman_barbell — штанга с дисками, 128x256, P.Blade
# ----------------------------------------------------------------------------


def make_strongman_barbell():
    p = Paint((128, 256), seed=SEED + 171)
    # --- гриф: вертикально, рукоять внизу у пивота ---
    bar = p.mask_ribbon([(64, 252), (64, 220), (64, 186), (64, 150),
                         (64, 112), (64, 76), (64, 44), (64, 26)],
                        [10.4, 10.4, 10.2, 10.2, 10.2, 10.2, 10.0, 9.0])
    p.paint(bar, mix(SLATE, INK, 0.55))
    p.hshade(bar, IRON)
    p.inner_rim(bar, mix(SLATE, BONE, 0.40), 110, 0.5)
    # накатка-насечки на рукояти
    for yy in range(206, 250, 3):
        p.line([(59.6, yy), (68.4, yy)], mix(INK, SLATE, 0.4), 0.34, alpha=150)
    # мел
    p.speckle(bar, SEED + 172, 40, mix(PORCELAIN, BONE, 0.4), alpha=(20, 70),
              radius=(0.5, 1.3), blur=0.5)
    # кожаная/тканевая обмотка рукояти
    grip = round_rect_mask(p, 56.5, 198.0, 71.5, 252.0, 2.6)
    p.paint(grip, mix(LEATHER_BLACK[2][1], INK, 0.12))
    p.hshade(grip, LEATHER_BLACK)
    add_wrap(p, 57.4, 200, 70.6, 250, n=9, color=mix(WINE, INK, 0.42),
             hi=mix(AMBER, GOLD, 0.22))
    p.inner_rim(grip, mix(AMBER, GOLD, 0.3), 80, 0.55)
    p.speckle(grip, SEED + 173, 24, mix(BONE, CANDLE, 0.4), alpha=(18, 60),
              radius=(0.4, 1.1), blur=0.5)

    # --- диски: два блина на одном грифе (верхний перекрывает нижний) ---
    disc(p, 64, 152, 45.0, 38.0, mix(SLATE, INK, 0.18), SEED + 174,
         rim=GOLD, hub=True, bolts=0)
    disc(p, 64, 86, 47.0, 40.0, mix(SLATE, INK, 0.10), SEED + 175,
         rim=GOLD, hub=False, bolts=0)
    # концентрические накладки-рёбра
    for t in (0.86, 0.62):
        for cy, rx, ry in ((152, 45.0, 38.0), (86, 47.0, 40.0)):
            ring = p.mask_ring(64, cy, rx * t, ry * t, 0.9)
            p.paint(ring, mix(INK, SLATE, 0.35), 90)
    # звезда силача на верхнем диске
    star = p.mask_poly(star_poly(64, 86, 12.5, 5.2, 5))
    p.paint(star, mix(GOLD, INK, 0.25))
    p.inner_rim(star, mix(CANDLE, AMBER, 0.35), 110, 0.45)
    p.ellipse(64, 86, 2.4, 2.4, mix(GOLD, INK, 0.30))
    # заклёпки-болты на дисках
    for a in (0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5):
        ang = math.pi * a
        add_rivet(p, 64 + math.cos(ang) * 45 * 0.80, 152 + math.sin(ang) * 38 * 0.80, 1.25)
        add_rivet(p, 64 + math.cos(ang) * 47 * 0.80, 86 + math.sin(ang) * 40 * 0.80, 1.25)
    # верхняя торцевая втулка и навершие
    cap = round_rect_mask(p, 54.0, 26.0, 74.0, 37.0, 2.2)
    p.paint(cap, mix(GOLD, INK, 0.25))
    p.hshade(cap, BRASS)
    p.inner_rim(cap, mix(CANDLE, AMBER, 0.3), 120, 0.55)
    finial = p.mask_ellipse(64, 22.0, 6.0, 4.4)
    p.paint(finial, mix(GOLD, INK, 0.22))
    p.hshade(finial, BRASS)
    p.ellipse(62.2, 20.6, 1.8, 1.2, mix(CANDLE, AMBER, 0.4), alpha=215)
    # кольцо-фиксатор под верхним диском
    add_collar(p, 55.0, 36.0, 73.0, 42.0, BRASS_DARK, 1.4)
    add_collar(p, 55.0, 190.0, 73.0, 198.0, BRASS_DARK, 1.6)
    # царапины/потёртости металла
    for cy, rx, ry in ((152, 45.0, 38.0), (86, 47.0, 40.0)):
        disc_mask = p.mask_ellipse(64, cy, rx, ry)
        p.scratches_in(disc_mask, SEED + 176 + cy, 22, color=mix(BONE, SLATE, 0.4),
                       alpha=(16, 52), length=(2, 11), width=(0.3, 0.55))
        p.edge_specks(disc_mask, SEED + 177 + cy, 12, INK, (40, 120), (0.6, 1.5))
    p.edge_specks(bar, SEED + 178, 8, INK, (30, 100), (0.5, 1.2))

    return p.finish(contour=2, rim_strength=155, rim_color=mix(AMBER, CANDLE, 0.22),
                    scratches=18, edge_wear=14)


# ----------------------------------------------------------------------------
# 8. clown_popper — конус-хлопушка, 64x192, P.Blade
# ----------------------------------------------------------------------------


def make_clown_popper():
    p = Paint((64, 192), seed=SEED + 181)
    wine = mix(WINE, INK, 0.10)
    cream = mix(PORCELAIN, BONE, 0.30)
    # --- конус: раструб вверху (рабочая часть), рукоять снизу ---
    cone = p.mask_ribbon([(32, 152), (32, 128), (32, 104), (32, 80), (32, 58), (32, 40)],
                         [14.0, 24.0, 34.0, 43.0, 49.0, 52.0])
    mouth_outer = p.mask_ellipse(32, 33.0, 26.0, 7.4)
    cone = p.union(cone, mouth_outer)
    # полосатая бумага: кремовая база + винные полосы
    p.paint(cone, cream)
    p.hshade(cone, [(0.0, mix(cream, INK, 0.55)), (0.28, mix(cream, INK, 0.14)),
                    (0.60, mix(cream, PORCELAIN, 0.45)), (0.80, mix(PORCELAIN, CANDLE, 0.45)),
                    (1.0, mix(cream, INK, 0.52))])
    for i, y0 in enumerate((44, 66, 88, 110, 132)):
        h = 9.0
        band = p.mask_rect(4, y0, 60, y0 + h)
        p.paint(L.ImageChops.multiply(band, cone), mix(wine, INK, 0.10), 220)
    # блик и тень на конусе
    p.line([(46.0, 46), (50.0, 70), (50.0, 100), (44.0, 140)],
           mix(PORCELAIN, CANDLE, 0.4), 0.6, alpha=110)
    p.line([(14.0, 50), (16.0, 100), (24.0, 144)], mix(INK, WINE, 0.3), 1.0, alpha=110)
    # латунная оковка раструба
    rim = p.mask_ring(32, 32.0, 25.0, 7.0, 3.2)
    p.paint(rim, mix(GOLD, INK, 0.25))
    p.hshade(rim, BRASS)
    p.inner_rim(rim, mix(CANDLE, AMBER, 0.3), 130, 0.55)
    mouth = p.mask_ellipse(32, 31.2, 21.4, 4.6)
    p.paint(mouth, mix(INK, DEEP, 0.35))
    p.inner_rim(mouth, mix(AMBER, EMBER, 0.30), 90, 0.5, side="top")

    # --- серпантин из раструба ---
    streamers = [
        ([(30, 30), (23, 17), (14, 10), (8, 14), (6, 24)], [4.0, 3.4, 2.8, 1.6, 0.6],
         mix(wine, INK, 0.10)),
        ([(34, 30), (39, 16), (47, 9), (53, 8), (57, 13)], [4.4, 3.6, 2.8, 1.6, 0.6],
         mix(AMBER, GOLD, 0.30)),
        ([(32, 29), (31, 16), (35, 8), (40, 6)], [3.4, 2.8, 1.8, 0.5],
         mix(cream, CANDLE, 0.30)),
    ]
    for ctrl, widths, col in streamers:
        ribbon = p.mask_ribbon(ctrl, widths)
        p.paint(ribbon, mix(col, INK, 0.12))
        p.hshade(ribbon, [(0.0, mix(col, INK, 0.55)), (0.55, col),
                          (1.0, mix(col, CANDLE, 0.35))])
        bend = [((x + 0.9), (y + 0.4)) for x, y in catmull_pts(ctrl)]
        p.line(bend, mix(col, CANDLE, 0.35), 0.35, alpha=180)
        p.edge_specks(ribbon, SEED + 182 + len(col), 3, INK, (20, 70), (0.3, 0.8))
    # конфетти
    rng = random.Random(SEED + 183)
    for _ in range(16):
        cx = rng.uniform(8, 56)
        cy = rng.uniform(5, 32)
        col = rng.choice((mix(wine, INK, 0.05), mix(AMBER, GOLD, 0.3),
                          mix(cream, PORCELAIN, 0.4), mix(GOLD, AMBER, 0.3)))
        ang = rng.uniform(0, math.pi)
        w, h = rng.uniform(1.4, 2.6), rng.uniform(1.0, 1.8)
        pts = [(cx + math.cos(ang) * w, cy + math.sin(ang) * h),
               (cx - math.sin(ang) * h * 0.7, cy + math.cos(ang) * h * 0.7),
               (cx - math.cos(ang) * w, cy - math.sin(ang) * h),
               (cx + math.sin(ang) * h * 0.7, cy - math.cos(ang) * h * 0.7)]
        p.poly(pts, col)

    # --- рукоять ---
    add_collar(p, 24.0, 148.0, 40.0, 156.0, BRASS, 2.0)
    grip = round_rect_mask(p, 25.4, 154.0, 38.6, 184.0, 2.6)
    p.paint(grip, mix(WOOD_WALNUT[2][1], INK, 0.20))
    p.hshade(grip, WOOD_WALNUT)
    add_wrap(p, 26.4, 157, 37.6, 181, n=4, color=mix(WINE, INK, 0.40),
             hi=mix(GOLD, AMBER, 0.25))
    p.inner_rim(grip, mix(AMBER, GOLD, 0.35), 80, 0.55)
    pom = round_rect_mask(p, 26.0, 180.0, 38.0, 192.0, 3.0)
    p.paint(pom, mix(GOLD, INK, 0.25))
    p.hshade(pom, BRASS)
    add_rivet(p, 32, 186.2, 1.15)
    # маленький бубенец на оковке
    bell = p.mask_ellipse(43.0, 158.0, 4.4, 4.2)
    p.paint(bell, mix(GOLD, INK, 0.22))
    p.hshade(bell, BRASS)
    p.inner_rim(bell, mix(CANDLE, AMBER, 0.3), 100, 0.4)
    p.line([(43.0, 161.4), (43.0, 163.6)], mix(GOLD, INK, 0.55), 0.4, alpha=200)
    p.line([(43.0, 154.0), (43.0, 156.2)], mix(INK, GOLD, 0.3), 0.35, alpha=170)

    # потёртости бумаги
    p.scratches_in(cone, SEED + 184, 16, color=mix(INK, WINE, 0.35),
                   alpha=(14, 44), length=(2, 8), width=(0.28, 0.5))
    p.edge_specks(cone, SEED + 185, 12, INK, (30, 100), (0.5, 1.4))
    p.edge_specks(grip, SEED + 186, 5, INK, (30, 90), (0.4, 1.0))

    return p.finish(contour=2, rim_strength=145, rim_color=mix(AMBER, CANDLE, 0.25),
                    scratches=14, edge_wear=10)


# ----------------------------------------------------------------------------
# 9. warden_mace — булава смотрителя, 64x256, P.Blade
# ----------------------------------------------------------------------------


def make_warden_mace():
    p = Paint((64, 256), seed=SEED + 191)
    # --- пятка, рукоять, древко ---
    pom = p.mask_ellipse(32, 250.0, 5.6, 5.2)
    p.paint(pom, mix(GOLD, INK, 0.24))
    p.hshade(pom, BRASS)
    p.ellipse(30.2, 248.2, 1.8, 1.3, mix(CANDLE, AMBER, 0.4), alpha=210)
    shaft = p.mask_ribbon([(32, 248), (32, 228), (32, 208), (32, 190)],
                          [10.4, 11.2, 10.6, 9.6])
    p.paint(shaft, mix(WOOD_WALNUT[2][1], INK, 0.12))
    p.hshade(shaft, WOOD_WALNUT)
    add_grain(p, shaft, SEED + 192, count=5, color=mix(INK, WINE, 0.35),
              alpha=(20, 55), span=(16, 42))
    grip = round_rect_mask(p, 24.4, 196.0, 39.6, 242.0, 2.8)
    p.paint(grip, mix(LEATHER_BLACK[2][1], INK, 0.20))
    p.hshade(grip, LEATHER_BLACK)
    add_wrap(p, 25.4, 199, 38.6, 239, n=7, color=mix(WINE, INK, 0.44),
             hi=mix(GOLD, AMBER, 0.22))
    p.inner_rim(grip, mix(AMBER, GOLD, 0.3), 85, 0.6)
    add_collar(p, 23.2, 188.0, 40.8, 197.0, BRASS, 2.0)
    add_collar(p, 24.6, 168.0, 39.4, 175.0, BRASS_DARK, 1.4)
    # --- голова булавы: блок + шипы-фланцы + верхний шип ---
    head = round_rect_mask(p, 18.5, 102.0, 45.5, 172.0, 4.5)
    spikes = [
        ([(20, 136), (9, 132), (4.0, 126.5)], [14.0, 9.0, 1.6]),
        ([(44, 136), (54.5, 132), (59.0, 126.5)], [14.0, 9.0, 1.6]),
        ([(22, 112), (12, 98), (8.0, 88.0)], [11.0, 7.0, 1.2]),
        ([(42, 112), (52, 98), (56.0, 88.0)], [11.0, 7.0, 1.2]),
        ([(22, 162), (12, 174), (8.5, 182.0)], [10.0, 6.5, 1.2]),
        ([(42, 162), (51.5, 174), (54.8, 182.0)], [10.0, 6.5, 1.2]),
        ([(32, 106), (32, 88), (32.0, 62.0)], [15.0, 9.5, 1.4]),
    ]
    head_all = head
    for ctrl, widths in spikes:
        head_all = p.union(head_all, p.mask_ribbon(ctrl, widths))
    head_all = p.bite(head_all, SEED + 193, count=7, radius=(0.6, 1.6),
                      where=lambda x, y: y < 150)
    p.paint(head_all, mix(SLATE, INK, 0.52))
    p.hshade(head_all, IRON)
    p.inner_rim(head_all, mix(SLATE, BONE, 0.38), 110, 0.8)
    # светлая кромка на правых шипах (свет справа)
    p.line([(45.6, 140.0), (54.4, 133.6), (58.8, 128.0)],
           mix(SLATE, BONE, 0.45), 0.55, alpha=175)
    p.line([(43.2, 116.0), (51.0, 101.0), (54.8, 91.0)],
           mix(SLATE, BONE, 0.40), 0.5, alpha=160)
    p.line([(43.2, 160.0), (51.0, 172.0), (54.2, 181.0)],
           mix(SLATE, BONE, 0.40), 0.5, alpha=160)
    p.line([(33.6, 108.0), (34.0, 66.0)], mix(SLATE, BONE, 0.32), 0.5, alpha=145)
    p.line([(20.4, 132.0), (10.0, 128.6), (5.6, 126.0)],
           mix(INK, SLATE, 0.25), 0.6, alpha=150)
    # грани и рёбра
    for ctrl, widths in spikes:
        edge = [(x, y) for x, y in catmull_pts(ctrl)][:6]
        p.line(edge, mix(SLATE, BONE, 0.30), 0.45, alpha=130)
    p.line([(21.0, 104.0), (21.0, 170.0)], mix(INK, SLATE, 0.4), 0.7, alpha=160)
    p.line([(44.0, 104.0), (44.0, 170.0)], mix(SLATE, TEAL, 0.35), 0.5, alpha=120)
    # заклёпки на блоке
    for x, y in ((24.0, 112.0), (40.0, 112.0), (24.0, 140.0), (40.0, 140.0),
                 (24.0, 164.0), (40.0, 164.0)):
        add_rivet(p, x, y, 1.5)
    # латунная оковка на стыке головы и древка
    add_collar(p, 22.4, 170.0, 41.6, 179.0, BRASS, 1.8)
    add_rivet(p, 26.0, 174.4, 1.0)
    add_rivet(p, 38.0, 174.4, 1.0)
    # ржавчина/патина и выщербины
    p.speckle(head_all, SEED + 194, 40, mix(MOSS, TEAL, 0.35), alpha=(16, 52),
              radius=(0.5, 1.5))
    p.speckle(head_all, SEED + 195, 26, mix(INK, EMBER, 0.30), alpha=(14, 44),
              radius=(0.4, 1.2))
    p.scratches_in(head_all, SEED + 196, 26, color=mix(BONE, SLATE, 0.35),
                   alpha=(16, 52), length=(2, 11), width=(0.3, 0.6))
    p.edge_specks(head_all, SEED + 197, 14, INK, (40, 120), (0.6, 1.5))
    p.scratches_in(grip, SEED + 198, 8, color=mix(BONE, AMBER, 0.3),
                   alpha=(16, 44), length=(2, 6), width=(0.3, 0.45))
    p.edge_specks(grip, SEED + 199, 5, INK, (30, 90), (0.4, 1.0))

    return p.finish(contour=2, rim_strength=145, rim_color=mix(AMBER, CANDLE, 0.2),
                    scratches=16, edge_wear=14)


# ----------------------------------------------------------------------------
# 10. warden_towershield — башня-щит, 192x256, P.Center
# ----------------------------------------------------------------------------


def make_warden_towershield():
    p = Paint((192, 256), seed=SEED + 201)
    outline = catmull_pts([(42, 40), (52, 22), (78, 13), (96, 12), (114, 13),
                           (140, 22), (150, 40), (153, 92), (150, 150),
                           (144, 210), (132, 238), (96, 245), (60, 238),
                           (48, 210), (42, 150), (39, 92)], samples=8)
    shield = p.mask_poly(outline)
    shield = p.bite(shield, SEED + 202, count=9, radius=(0.7, 1.8),
                    where=lambda x, y: x < 60 or x > 132)
    # --- железное поле с выпуклостью ---
    p.paint(shield, mix(SLATE, INK, 0.58))
    p.radial(shield, 118, 86, 88, 104, mix(SLATE, BONE, 0.34), 70, 2.0)
    p.radial(shield, 54, 200, 70, 90, mix(INK, SLATE, 0.35), 90, 1.8)
    # продольные доски-полосы
    for x in (66.0, 126.0):
        p.line([(x, 26), (x - 1, 120), (x - 2, 230)], mix(INK, SLATE, 0.45), 0.9, alpha=140)
        p.line([(x + 1.2, 26), (x + 0.2, 120), (x - 0.8, 230)],
               mix(SLATE, TEAL, 0.3), 0.4, alpha=90)
    # --- латунная окантовка по краю ---
    eroded = shield.filter(ImageFilter.MinFilter(2 * 5 * L.SS + 1))
    border = L.ImageChops.subtract(shield, eroded)
    p.paint(border, mix(GOLD, INK, 0.40))
    p.hshade(border, BRASS_DARK)
    p.inner_rim(border, mix(GOLD, AMBER, 0.25), 70, 0.6)
    # заклёпки по периметру
    for x, y in ((58, 26), (78, 20), (96, 19), (114, 20), (134, 26),
                 (46, 60), (146, 60), (44, 100), (148, 100), (45, 140),
                 (147, 140), (50, 182), (142, 182), (62, 224), (130, 224),
                 (96, 236)):
        add_rivet(p, x, y, 1.9, seed=x + y)
    # --- поперечные железные полосы с заклёпками ---
    for y0, y1 in ((72.0, 86.0), (160.0, 174.0)):
        band = p.mask_rect(38, y0, 154, y1)
        band = L.ImageChops.multiply(band, shield)
        p.paint(band, mix(IRON[2][1], INK, 0.35))
        p.hshade(band, IRON)
        p.inner_rim(band, mix(SLATE, BONE, 0.35), 90, 0.5)
        p.line([(40, y0 + 0.8), (152, y0 + 0.8)], mix(INK, SLATE, 0.35), 0.5, alpha=160)
        p.line([(40, y1 - 0.8), (152, y1 - 0.8)], mix(SLATE, BONE, 0.3), 0.4, alpha=120)
        for x in (52, 76, 96, 116, 140):
            add_rivet(p, x, (y0 + y1) / 2, 1.7)
    # --- умбон (центральный купол) ---
    bossm = p.mask_ellipse(96, 124, 27.0, 27.0)
    p.paint(bossm, mix(SLATE, INK, 0.35))
    p.hshade(bossm, IRON)
    p.radial(bossm, 105, 110, 20, 20, mix(BONE, SLATE, 0.45), 90, 2.0)
    p.inner_rim(bossm, mix(SLATE, BONE, 0.40), 130, 0.9)
    boss_ring = p.mask_ring(96, 124, 27.0, 27.0, 3.6)
    p.paint(boss_ring, mix(GOLD, INK, 0.30))
    p.hshade(boss_ring, BRASS_DARK)
    p.inner_rim(boss_ring, mix(CANDLE, AMBER, 0.25), 100, 0.5)
    add_rivet(p, 96, 103.0, 1.6)
    add_rivet(p, 96, 145.0, 1.6)
    add_rivet(p, 75.0, 124.0, 1.6)
    add_rivet(p, 117.0, 124.0, 1.6)
    p.line([(84, 112), (92, 104), (103, 104)], mix(SLATE, CANDLE, 0.30), 0.6, alpha=170)
    # --- латунная эмблема «башня» над умбоном ---
    tower = p.mask_poly([(84, 58), (108, 58), (108, 46), (112, 46), (112, 58),
                         (114, 58), (114, 76), (108, 76), (108, 66),
                         (102, 66), (102, 76), (90, 76), (90, 66),
                         (84, 66), (84, 72), (80, 72), (80, 58), (84, 58)])
    tower = p.union(tower, p.mask_rect(84, 56, 108, 62))
    p.paint(tower, mix(GOLD, INK, 0.22))
    p.hshade(tower, BRASS)
    p.inner_rim(tower, mix(CANDLE, AMBER, 0.3), 110, 0.55)
    p.poly([(94.0, 76.0), (98.0, 76.0), (98.0, 68.0), (96.0, 65.0), (94.0, 68.0)],
           mix(INK, GOLD, 0.25))
    # --- боевые повреждения ---
    p.speckle(shield, SEED + 203, 40, mix(INK, TEAL, 0.35), alpha=(14, 46),
              radius=(0.5, 1.6))
    p.scratches_in(shield, SEED + 204, 42, color=mix(SLATE, BONE, 0.35),
                   alpha=(14, 48), length=(3, 14), width=(0.3, 0.6))
    # пара вмятин с бликом
    for cx, cy, rx, ry in ((64, 120, 9, 7), (128, 198, 11, 8), (100, 224, 7, 5)):
        dent = p.mask_ellipse(cx, cy, rx, ry)
        p.paint(L.ImageChops.multiply(dent, shield), mix(INK, SLATE, 0.5), 110, blur=0.6)
        p.line([(cx - rx * 0.7, cy - ry * 0.3), (cx + rx * 0.5, cy - ry * 0.6)],
               mix(SLATE, BONE, 0.30), 0.5, alpha=130)
    # трещина по полю
    p.line([(52, 66), (60, 82), (56, 94), (66, 104)], mix(INK, SLATE, 0.35), 0.8, alpha=155)
    p.line([(53.2, 68), (61.2, 83)], mix(SLATE, BONE, 0.25), 0.35, alpha=110)
    # отсутствующая заклёпка
    p.ellipse(146, 100, 2.6, 2.4, mix(INK, SLATE, 0.35))
    p.edge_specks(shield, SEED + 205, 24, INK, (30, 105), (0.6, 1.6))

    return p.finish(contour=2, rim_strength=150, rim_color=mix(AMBER, CANDLE, 0.2),
                    scratches=20, edge_wear=16)


# ----------------------------------------------------------------------------
# 11. judge_gavel — судейский молоток, 96x192, P.Blade
# ----------------------------------------------------------------------------


def make_judge_gavel():
    p = Paint((96, 192), seed=SEED + 211)
    # --- голова: горизонтальный барабан, справа ударная грань крупнее ---
    head = p.mask_capsule([(26, 44), (70, 44)], 40.0)
    head = p.union(head, p.mask_ellipse(24, 44, 5.0, 20.5))
    head = p.union(head, p.mask_ellipse(72, 44, 5.6, 21.2))
    head = p.bite(head, SEED + 212, count=5, radius=(0.6, 1.5))
    p.paint(head, mix(WINE, INK, 0.62))
    p.hshade(head, [
        (0.00, mix(INK, WINE, 0.55)),
        (0.26, mix(WINE, INK, 0.56)),
        (0.55, mix(WINE, INK, 0.20)),
        (0.76, mix(AMBER, WINE, 0.26)),
        (0.90, mix(GOLD, AMBER, 0.20)),
        (1.00, mix(INK, WINE, 0.52)),
    ])
    add_grain(p, head, SEED + 213, count=6, color=mix(INK, WINE, 0.3),
              alpha=(18, 46), span=(20, 50))
    p.inner_rim(head, mix(AMBER, GOLD, 0.35), 110, 0.8)
    # латунные обручи
    for x0, x1 in ((28.0, 35.0), (61.0, 68.0)):
        band = p.mask_rect(x0, 18, x1, 70)
        band = L.ImageChops.multiply(band, head)
        p.paint(band, mix(GOLD, INK, 0.30))
        p.hshade(band, BRASS_DARK)
        p.inner_rim(band, mix(CANDLE, AMBER, 0.3), 100, 0.5)
        p.line([(x0 + 0.5, 22), (x0 + 0.5, 66)], mix(GOLD, INK, 0.6), 0.4, alpha=150)
        p.line([(x1 - 0.5, 22), (x1 - 0.5, 66)], mix(GOLD, INK, 0.55), 0.4, alpha=140)
    # ударные торцы
    for cx, rx, ry in ((23.0, 5.2, 18.5), (73.0, 5.8, 19.5)):
        face = p.mask_ellipse(cx, 44, rx, ry)
        p.paint(L.ImageChops.multiply(face, head), mix(GOLD, INK, 0.36))
        p.hshade(L.ImageChops.multiply(face, head), BRASS_DARK)
        p.inner_rim(L.ImageChops.multiply(face, head), mix(CANDLE, AMBER, 0.3), 100, 0.5)
    # гравировка: весы правосудия (латунная инкрустация)
    p.line([(38, 44), (58, 44)], mix(GOLD, AMBER, 0.3), 0.45, alpha=200)
    p.line([(48, 34), (48, 54)], mix(GOLD, AMBER, 0.3), 0.45, alpha=190)
    p.line([(41, 38), (55, 38)], mix(GOLD, AMBER, 0.35), 0.4, alpha=185)
    for cx in (41, 55):
        p.ellipse(cx, 40.5, 1.1, 1.1, mix(AMBER, CANDLE, 0.35), alpha=210)
    p.ellipse(48, 44, 1.6, 1.6, mix(AMBER, CANDLE, 0.3), alpha=200)
    # --- рукоять ---
    handle = p.mask_ribbon([(48, 62), (48, 92), (48, 122), (48, 150), (48, 176)],
                           [13.5, 11.8, 10.6, 9.6, 9.0])
    p.paint(handle, mix(WINE, INK, 0.56))
    p.hshade(handle, [
        (0.00, mix(INK, WINE, 0.58)),
        (0.28, mix(WINE, INK, 0.52)),
        (0.58, mix(WINE, INK, 0.20)),
        (0.80, mix(AMBER, WINE, 0.24)),
        (1.00, mix(INK, WINE, 0.52)),
    ])
    add_grain(p, handle, SEED + 214, count=5, color=mix(INK, WINE, 0.3),
              alpha=(16, 44), span=(18, 46))
    p.inner_rim(handle, mix(AMBER, GOLD, 0.3), 90, 0.6)
    add_collar(p, 41.0, 58.0, 55.0, 67.0, BRASS, 2.0)
    # винная лента правосудия на рукояти
    knot = p.mask_ellipse(48.0, 94.6, 5.2, 3.4)
    p.paint(knot, mix(WINE, INK, 0.22))
    p.hshade(knot, [(0.0, mix(WINE, INK, 0.55)), (0.6, mix(EMBER, WINE, 0.2)),
                    (1.0, mix(WINE, INK, 0.55))])
    cloth_tails(p, [
        ([(47.0, 97.0), (43.6, 106.0), (41.2, 116.0), (39.2, 123.0)],
         [4.0, 3.2, 2.2, 0.8]),
        ([(46.4, 97.4), (44.4, 107.0), (45.2, 117.0)], [3.2, 2.4, 0.7]),
    ], mix(WINE, INK, 0.16), seed=SEED + 219)
    # обмотка и латунный наконечник
    add_collar(p, 41.4, 134.0, 54.6, 142.0, BRASS_DARK, 1.6)
    grip = round_rect_mask(p, 41.8, 140.0, 54.2, 178.0, 2.4)
    p.paint(grip, mix(LEATHER_BLACK[2][1], INK, 0.18))
    p.hshade(grip, LEATHER_BLACK)
    add_wrap(p, 42.6, 143, 53.4, 175, n=5, color=mix(WINE, INK, 0.45),
             hi=mix(GOLD, AMBER, 0.22))
    p.inner_rim(grip, mix(AMBER, GOLD, 0.3), 80, 0.5)
    pom = round_rect_mask(p, 42.0, 176.0, 54.0, 192.0, 3.0)
    p.paint(pom, mix(GOLD, INK, 0.26))
    p.hshade(pom, BRASS)
    add_rivet(p, 48, 182.4, 1.2)
    # выщербины на ударных торцах и потёртости
    p.scratches_in(head, SEED + 215, 22, color=mix(AMBER, BONE, 0.3),
                   alpha=(16, 50), length=(2, 10), width=(0.3, 0.55))
    p.scratches_in(handle, SEED + 216, 12, color=mix(AMBER, BONE, 0.3),
                   alpha=(16, 46), length=(2, 8), width=(0.28, 0.45))
    p.edge_specks(head, SEED + 217, 12, INK, (35, 110), (0.6, 1.5))
    p.edge_specks(handle, SEED + 218, 6, INK, (30, 95), (0.5, 1.1))
    # трещинка на голове
    p.line([(64, 30), (68, 40), (65, 48), (70, 58)], mix(INK, WINE, 0.3), 0.5, alpha=170)

    return p.finish(contour=2, rim_strength=150, rim_color=mix(AMBER, CANDLE, 0.22),
                    scratches=16, edge_wear=12)


# ----------------------------------------------------------------------------
# 12. boss_usher_bell — колокольчик/ключи Кристиана, 64x192, P.Blade
# ----------------------------------------------------------------------------


def make_boss_usher_bell():
    p = Paint((64, 192), seed=SEED + 221)
    # --- рукоять: точеное дерево + латунь, пятка у пивота ---
    pom = p.mask_ellipse(32, 186.0, 6.0, 5.6)
    p.paint(pom, mix(GOLD, INK, 0.24))
    p.hshade(pom, BRASS)
    p.ellipse(30.2, 184.2, 1.9, 1.4, mix(CANDLE, AMBER, 0.4), alpha=215)
    handle = p.mask_ribbon([(32, 184), (32, 168), (32, 152), (32, 136), (32, 120)],
                           [11.6, 12.2, 11.6, 10.6, 9.8])
    p.paint(handle, mix(WOOD_WALNUT[2][1], INK, 0.12))
    p.hshade(handle, WOOD_WALNUT)
    add_grain(p, handle, SEED + 222, count=5, color=mix(INK, WINE, 0.35),
              alpha=(18, 48), span=(14, 34))
    grip = round_rect_mask(p, 25.6, 136.0, 38.4, 174.0, 2.6)
    p.paint(grip, mix(LEATHER_BLACK[2][1], INK, 0.18))
    p.hshade(grip, LEATHER_BLACK)
    add_wrap(p, 26.4, 139, 37.6, 171, n=6, color=mix(WINE, INK, 0.44),
             hi=mix(GOLD, AMBER, 0.25))
    p.inner_rim(grip, mix(AMBER, GOLD, 0.3), 80, 0.5)
    add_collar(p, 24.4, 128.0, 39.6, 136.0, BRASS, 2.0)
    add_collar(p, 25.8, 112.0, 38.2, 118.0, BRASS_DARK, 1.4)

    # --- чаша колокола: раструб вверх, устье открыто вверх ---
    cup = p.mask_ribbon([(32, 118), (32, 104), (32, 88), (32, 70), (32, 52), (32, 40)],
                        [14.5, 21.0, 27.5, 34.5, 40.0, 43.0])
    p.paint(cup, mix(GOLD, INK, 0.30))
    p.hshade(cup, BRASS)
    p.inner_rim(cup, mix(CANDLE, AMBER, 0.32), 140, 0.9)
    # литые пояски
    for yy, w in ((58.0, 42.0), (76.0, 35.0), (94.0, 27.0), (108.0, 18.0)):
        ring = p.mask_rect(32 - w / 2, yy, 32 + w / 2, yy + 2.2)
        ring = L.ImageChops.multiply(ring, cup)
        p.paint(ring, mix(GOLD, INK, 0.52), 170)
        p.line([(32 - w / 2 + 1, yy + 0.7), (32 + w / 2 - 1, yy + 0.7)],
               mix(AMBER, CANDLE, 0.3), 0.35, alpha=140, caps=False)
    # устье: латунный валик + тёмное нутро + язык
    rim = p.mask_ring(32, 39.0, 22.0, 6.2, 3.2)
    p.paint(rim, mix(GOLD, INK, 0.22))
    p.hshade(rim, BRASS)
    p.inner_rim(rim, mix(CANDLE, AMBER, 0.35), 140, 0.55)
    mouth = p.mask_ellipse(32, 38.0, 18.6, 4.0)
    p.paint(mouth, mix(INK, DEEP, 0.3))
    # язык колокола
    p.line([(22.0, 37.6), (27.0, 41.0), (30.2, 41.8)], mix(GOLD, INK, 0.5),
           0.5, alpha=185)
    clapper = p.mask_ellipse(32.0, 42.0, 3.9, 3.4)
    p.paint(clapper, mix(GOLD, INK, 0.18))
    p.hshade(clapper, BRASS)
    p.ellipse(30.8, 40.8, 1.2, 0.9, mix(CANDLE, AMBER, 0.4), alpha=215)
    p.line([(32.0, 38.8), (32.0, 40.0)], mix(GOLD, INK, 0.6), 0.4, alpha=200)
    # гравировка-полумесяц на чаше
    p.line([(24, 80), (27, 88), (32, 91), (37, 88), (40, 80)],
           mix(AMBER, CANDLE, 0.30), 0.4, alpha=160)
    p.ellipse(32, 82, 1.3, 1.3, mix(AMBER, GOLD, 0.3), alpha=180)

    # --- связка ключей на цепочке (визитная карточка швейцара) ---
    chain = [(51.0, 43.5), (53.6, 47.6), (55.8, 52.4), (56.6, 57.4), (56.4, 61.6)]
    for i, (x, y) in enumerate(chain):
        ring = p.mask_ring(x, y, 2.3 if i % 2 == 0 else 1.4,
                           2.9 if i % 2 == 0 else 2.0, 0.8)
        p.paint(ring, mix(GOLD, INK, 0.38))
        p.hshade(ring, BRASS_DARK)
    for kx, ky in ((52.4, 65.0), (51.6, 79.0)):
        # кольцо-ушко ключа
        bow = p.mask_ring(kx, ky, 3.2, 3.8, 1.5)
        p.paint(bow, mix(GOLD, INK, 0.28))
        p.hshade(bow, BRASS)
        p.inner_rim(bow, mix(CANDLE, AMBER, 0.3), 90, 0.4)
        # стержень
        p.line([(kx, ky + 3.4), (kx, ky + 12.6)], mix(GOLD, INK, 0.32), 1.5, alpha=245)
        p.line([(kx + 0.5, ky + 4.0), (kx + 0.5, ky + 11.8)],
               mix(AMBER, GOLD, 0.3), 0.35, alpha=190)
        # бородка с зубом
        p.poly([(kx + 0.8, ky + 9.6), (kx + 5.4, ky + 10.2), (kx + 5.4, ky + 12.2),
                (kx + 7.4, ky + 12.8), (kx + 7.4, ky + 14.6), (kx + 0.8, ky + 14.2)],
               mix(GOLD, INK, 0.28))
        p.line([(kx + 1.0, ky + 10.6), (kx + 5.2, ky + 11.1)], mix(AMBER, CANDLE, 0.3),
               0.3, alpha=190)

    # патина/потёртости
    p.speckle(cup, SEED + 223, 30, mix(TEAL, MOSS, 0.4), alpha=(14, 44),
              radius=(0.4, 1.2))
    p.scratches_in(cup, SEED + 224, 18, color=mix(BONE, AMBER, 0.3),
                   alpha=(16, 48), length=(2, 9), width=(0.3, 0.5))
    p.scratches_in(handle, SEED + 225, 8, color=mix(BONE, AMBER, 0.3),
                   alpha=(16, 44), length=(2, 7), width=(0.28, 0.42))
    p.edge_specks(cup, SEED + 226, 10, INK, (35, 110), (0.5, 1.3))
    p.edge_specks(handle, SEED + 227, 5, INK, (30, 95), (0.4, 1.0))

    return p.finish(contour=2, rim_strength=150, rim_color=mix(AMBER, CANDLE, 0.25),
                    scratches=14, edge_wear=12)


# ----------------------------------------------------------------------------
# 13. boss_richter_baton — жезл с моноклем, 32x256, P.Blade
# ----------------------------------------------------------------------------


def make_boss_richter_baton():
    p = Paint((32, 256), seed=SEED + 231)
    # --- рукоять: эбен + винный шёлк + латунная пятка ---
    pom = p.mask_ellipse(16, 250.0, 5.4, 5.0)
    p.paint(pom, mix(GOLD, INK, 0.22))
    p.hshade(pom, BRASS)
    p.ellipse(14.4, 248.4, 1.7, 1.2, mix(CANDLE, AMBER, 0.4), alpha=215)
    handle = p.mask_ribbon([(16, 248), (16, 238), (16, 228), (16, 220)],
                           [11.6, 12.4, 12.0, 10.4])
    p.paint(handle, mix(INK, WINE, 0.35))
    p.hshade(handle, LEATHER_BLACK)
    p.inner_rim(handle, mix(WINE, EMBER, 0.25), 90, 0.5)
    add_wrap(p, 10.8, 224, 21.2, 246, n=5, color=mix(WINE, INK, 0.45),
             hi=mix(AMBER, GOLD, 0.25))
    add_collar(p, 10.2, 216.0, 21.8, 224.0, BRASS, 1.6)
    # винный бант Рихтера
    knot = p.mask_ellipse(13.2, 220.4, 3.2, 2.5)
    p.paint(knot, mix(WINE, INK, 0.22))
    p.hshade(knot, [(0.0, mix(WINE, INK, 0.55)), (0.6, mix(EMBER, WINE, 0.2)),
                    (1.0, mix(WINE, INK, 0.55))])
    cloth_tails(p, [
        ([(12.4, 222.2), (10.2, 230.0), (8.8, 238.0), (8.2, 244.0)],
         [3.2, 2.6, 1.6, 0.5]),
        ([(13.4, 222.4), (14.2, 231.0), (13.2, 238.0)], [2.6, 2.0, 0.6]),
    ], mix(WINE, INK, 0.16), seed=SEED + 236)

    # --- светлый жезл ---
    shaft = p.mask_ribbon([(16, 220), (16, 190), (16, 158), (16, 126), (16, 96), (16, 76)],
                          [5.4, 4.8, 4.2, 3.6, 3.0, 2.6])
    p.paint(shaft, mix(IVORY[2][1], INK, 0.18))
    p.hshade(shaft, IVORY)
    p.inner_rim(shaft, mix(CANDLE, PORCELAIN, 0.5), 130, 0.5)
    add_glint(p, [(17.2, 214), (17.2, 180), (16.8, 146), (16.6, 112), (16.4, 84)],
              color=mix(CANDLE, PORCELAIN, 0.4), alpha=150, width=0.4)
    p.line([(14.9, 212), (14.9, 172), (15.0, 130), (15.2, 90)],
           mix(INK, BONE, 0.3), 0.45, alpha=110)
    # латунная втулка под монокль
    claw = round_rect_mask(p, 11.6, 66.0, 20.4, 80.0, 2.4)
    p.paint(claw, mix(GOLD, INK, 0.24))
    p.hshade(claw, BRASS)
    p.inner_rim(claw, mix(CANDLE, AMBER, 0.3), 120, 0.55)
    p.line([(12.8, 70.0), (19.2, 70.0)], mix(GOLD, INK, 0.55), 0.4, alpha=160)

    # --- монокль-навершие ---
    ring_out = p.mask_ellipse(16.0, 52.0, 12.6, 12.6)
    ring_in = p.mask_ellipse(16.0, 52.0, 9.0, 9.0)
    ring = L.ImageChops.subtract(ring_out, ring_in)
    p.paint(ring, mix(GOLD, INK, 0.22))
    p.hshade(ring, BRASS)
    p.inner_rim(ring, mix(CANDLE, AMBER, 0.35), 160, 0.6)
    # стекло
    lens = p.mask_ellipse(16.0, 52.0, 9.0, 9.0)
    p.paint(lens, mix(TEAL, SLATE, 0.35))
    p.radial(lens, 13.0, 48.0, 8.0, 8.0, mix(TEAL, CANDLE, 0.35), 90, 2.0)
    p.inner_rim(lens, mix(CANDLE, PORCELAIN, 0.4), 100, 0.5, side="top")
    p.line([(11.6, 46.4), (13.4, 45.0), (15.6, 45.6)],
           mix(CANDLE, PORCELAIN, 0.45), 0.45, alpha=170)
    p.line([(20.4, 57.6), (19.0, 59.8)], mix(CANDLE, PORCELAIN, 0.3), 0.35, alpha=120)
    # винт-зажим монокля
    p.ellipse(16.0, 64.6, 2.0, 1.8, mix(GOLD, INK, 0.25))
    p.line([(14.6, 64.2), (17.4, 65.0)], mix(INK, GOLD, 0.3), 0.35, alpha=190)
    # цепочка от монокля к жезлу
    for i, (x, y) in enumerate(((25.4, 56.0), (27.2, 62.0), (26.2, 69.0), (23.2, 74.0))):
        ring = p.mask_ring(x, y, 2.0 if i % 2 == 0 else 1.3, 2.6 if i % 2 == 0 else 1.8, 0.7)
        p.paint(ring, mix(GOLD, INK, 0.4))
        p.hshade(ring, BRASS_DARK)
    # верхний шпиль с латунной бусиной
    spike = p.mask_ribbon([(16.0, 40.0), (16.0, 30.0), (16.0, 22.0)], [4.4, 3.0, 1.4])
    p.paint(spike, mix(GOLD, INK, 0.24))
    p.hshade(spike, BRASS)
    p.inner_rim(spike, mix(CANDLE, AMBER, 0.3), 110, 0.4)
    bead = p.mask_ellipse(16.0, 18.4, 3.4, 3.2)
    p.paint(bead, mix(GOLD, INK, 0.22))
    p.hshade(bead, BRASS)
    p.ellipse(15.0, 17.2, 1.1, 0.9, mix(CANDLE, AMBER, 0.4), alpha=215)
    # потёртости
    p.scratches_in(shaft, SEED + 232, 12, color=mix(BONE, CANDLE, 0.3),
                   alpha=(16, 46), length=(2, 7), width=(0.28, 0.42))
    p.edge_specks(shaft, SEED + 233, 5, INK, (30, 90), (0.4, 0.9))
    p.edge_specks(handle, SEED + 234, 4, INK, (30, 90), (0.4, 0.9))
    p.speckle(ring, SEED + 235, 10, mix(TEAL, MOSS, 0.45), alpha=(14, 40),
              radius=(0.3, 0.8))

    return p.finish(contour=1, rim_strength=120, rim_color=mix(AMBER, CANDLE, 0.3),
                    rim_width=1, scratches=11, edge_wear=8)


# ----------------------------------------------------------------------------
# 14. boss_bonnie_popper — цирковой хлопушка-жезл, 96x256, P.Blade
# ----------------------------------------------------------------------------


def make_boss_bonnie_popper():
    p = Paint((96, 256), seed=SEED + 241)
    wine = mix(WINE, INK, 0.10)
    cream = mix(PORCELAIN, BONE, 0.28)
    # --- рукоять в цирковых ромбах, пятка у пивота ---
    pom = p.mask_ellipse(48, 249.0, 6.8, 6.2)
    p.paint(pom, mix(GOLD, INK, 0.22))
    p.hshade(pom, BRASS)
    p.ellipse(45.8, 247.0, 2.1, 1.5, mix(CANDLE, AMBER, 0.4), alpha=215)
    handle = p.mask_ribbon([(48, 246), (48, 230), (48, 214), (48, 198)],
                           [15.6, 16.6, 15.8, 14.6])
    p.paint(handle, cream)
    p.hshade(handle, [(0.0, mix(cream, INK, 0.55)), (0.3, mix(cream, INK, 0.16)),
                      (0.6, mix(PORCELAIN, CANDLE, 0.4)), (0.82, mix(cream, AMBER, 0.2)),
                      (1.0, mix(cream, INK, 0.5))])

    def stripes(d):
        for i in range(-2, 26):
            y0 = 192 + i * 8
            d.line(L.P([(30, y0 - 26), (66, y0 + 26)]), fill=L.rgba(wine),
                   width=L.W(4.0))
    clipped_layer(p, stripes, handle)
    p.line([(40.0, 200), (40.0, 244)], mix(AMBER, CANDLE, 0.35), 0.45, alpha=150)
    p.inner_rim(handle, mix(AMBER, GOLD, 0.3), 90, 0.6)
    # латунный колпачок у пятки и оковка
    cap = round_rect_mask(p, 40.0, 238.0, 56.0, 250.0, 2.0)
    p.paint(cap, mix(GOLD, INK, 0.24))
    p.hshade(cap, BRASS)
    add_collar(p, 37.0, 190.0, 59.0, 200.0, BRASS, 2.4)
    # маленький бубенец на оковке
    bell = p.mask_ellipse(65.0, 196.0, 4.6, 4.4)
    p.paint(bell, mix(GOLD, INK, 0.22))
    p.hshade(bell, BRASS)
    p.inner_rim(bell, mix(CANDLE, AMBER, 0.3), 100, 0.4)
    p.line([(65.0, 199.4), (65.0, 201.6)], mix(GOLD, INK, 0.55), 0.35, alpha=200)

    # --- конус: широкий раструб вверху ---
    cone = p.mask_ribbon([(48, 194), (48, 172), (48, 148), (48, 120), (48, 90),
                          (48, 64), (48, 48)],
                         [17.0, 26.0, 38.0, 52.0, 66.0, 78.0, 84.0])
    mouth_outer = p.mask_ellipse(48, 47.0, 43.0, 9.0)
    cone = p.union(cone, mouth_outer)
    cone = p.bite(cone, SEED + 242, count=6, radius=(0.7, 1.7),
                  where=lambda x, y: y > 120)
    p.paint(cone, cream)
    p.hshade(cone, [(0.0, mix(cream, INK, 0.58)), (0.26, mix(cream, INK, 0.14)),
                    (0.58, mix(PORCELAIN, CANDLE, 0.42)), (0.78, mix(PORCELAIN, CANDLE, 0.30)),
                    (1.0, mix(cream, INK, 0.52))])
    # винные полосы (широкие, цирковые)
    for y0 in (62.0, 96.0, 130.0, 164.0):
        band = p.mask_rect(2, y0, 94, y0 + 13.0)
        p.paint(L.ImageChops.multiply(band, cone), mix(wine, INK, 0.08), 225)
    # шов-зигзаг и заплатка на конусе
    p.line([(30, 74), (40, 80), (34, 86), (44, 92)], mix(INK, WINE, 0.35), 0.5, alpha=150)
    patch = p.mask_poly([(60.0, 108.0), (74.0, 112.0), (71.0, 124.0), (58.0, 120.0)])
    p.paint(patch, mix(LEATHER_BLACK[1][1], INK, 0.2))
    add_stitches(p, [(60.4, 109.6), (73.2, 113.3), (70.3, 122.6), (58.5, 118.9), (60.0, 110.6)],
                 color=mix(AMBER, GOLD, 0.4), dash=1.8, gap=1.8, width=0.35, alpha=170)
    # латунный обод раструба
    rim = p.mask_ring(48, 46.0, 41.6, 8.2, 3.6)
    p.paint(rim, mix(GOLD, INK, 0.24))
    p.hshade(rim, BRASS)
    p.inner_rim(rim, mix(CANDLE, AMBER, 0.32), 140, 0.6)
    mouth = p.mask_ellipse(48, 45.0, 36.0, 5.4)
    p.paint(mouth, mix(INK, DEEP, 0.32))
    p.inner_rim(mouth, mix(AMBER, EMBER, 0.3), 100, 0.6, side="top")
    # подвесные бубенцы на ободе
    for bx, s in ((12.0, -1), (84.0, 1)):
        p.line([(bx, 48.0), (bx + s * 2.0, 56.0)], mix(BONE, INK, 0.45), 0.45, alpha=180)
        bell = p.mask_ellipse(bx + s * 2.2, 59.6, 3.8, 3.6)
        p.paint(bell, mix(GOLD, INK, 0.24))
        p.hshade(bell, BRASS)
        p.inner_rim(bell, mix(CANDLE, AMBER, 0.3), 90, 0.35)
        p.line([(bx + s * 2.2, 62.6), (bx + s * 2.2, 64.4)],
               mix(GOLD, INK, 0.55), 0.3, alpha=200)

    # --- большой фонтан серпантина и конфетти ---
    streamers = [
        ([(44, 44), (33, 25), (19, 13), (10, 17), (7, 30)], [6.0, 5.2, 4.0, 2.2, 0.7],
         mix(wine, INK, 0.10)),
        ([(46, 43), (42, 22), (31, 8), (21, 7)], [5.6, 4.6, 3.2, 1.2],
         mix(AMBER, GOLD, 0.3)),
        ([(55, 43), (62, 24), (74, 12), (84, 10)], [6.2, 5.2, 4.0, 1.4],
         mix(cream, PORCELAIN, 0.3)),
        ([(50, 42), (52, 20), (59, 9), (67, 7)], [5.0, 4.0, 2.6, 0.9],
         mix(GOLD, AMBER, 0.25)),
        ([(39, 45), (29, 35), (18, 33)], [4.4, 3.0, 1.0], mix(wine, INK, 0.2)),
    ]
    for ctrl, widths, col in streamers:
        ribbon = p.mask_ribbon(ctrl, widths)
        p.paint(ribbon, mix(col, INK, 0.12))
        p.hshade(ribbon, [(0.0, mix(col, INK, 0.55)), (0.5, col),
                          (1.0, mix(col, CANDLE, 0.38))])
        p.line([(x + 0.9, y + 0.4) for x, y in catmull_pts(ctrl)],
               mix(col, CANDLE, 0.4), 0.4, alpha=190)
        p.edge_specks(ribbon, SEED + 243 + len(ctrl), 4, INK, (20, 70), (0.3, 0.9))
    rng = random.Random(SEED + 244)
    for _ in range(26):
        cx = rng.uniform(8, 86)
        cy = rng.uniform(6, 46)
        col = rng.choice((mix(wine, INK, 0.05), mix(AMBER, GOLD, 0.3),
                          mix(cream, PORCELAIN, 0.35), mix(GOLD, AMBER, 0.3)))
        ang = rng.uniform(0, math.pi)
        w2, h2 = rng.uniform(1.6, 3.2), rng.uniform(1.1, 2.0)
        pts = [(cx + math.cos(ang) * w2, cy + math.sin(ang) * h2),
               (cx - math.sin(ang) * h2 * 0.7, cy + math.cos(ang) * h2 * 0.7),
               (cx - math.cos(ang) * w2, cy - math.sin(ang) * h2),
               (cx + math.sin(ang) * h2 * 0.7, cy - math.cos(ang) * h2 * 0.7)]
        p.poly(pts, col)
    # блёстки-звёздочки
    for cx, cy in ((20.0, 21.0), (34.0, 10.0), (66.0, 17.0), (78.0, 28.0)):
        p.poly(star_poly(cx, cy, 3.0, 1.1, 4), mix(CANDLE, PORCELAIN, 0.4))

    # потёртости
    p.scratches_in(cone, SEED + 245, 26, color=mix(INK, WINE, 0.35),
                   alpha=(14, 46), length=(2, 10), width=(0.28, 0.55))
    p.edge_specks(cone, SEED + 246, 16, INK, (30, 100), (0.5, 1.5))
    p.edge_specks(handle, SEED + 247, 6, INK, (30, 90), (0.4, 1.0))

    return p.finish(contour=2, rim_strength=150, rim_color=mix(AMBER, CANDLE, 0.25),
                    scratches=16, edge_wear=12)


# ----------------------------------------------------------------------------
# 15. player_blade_v2 — улучшенный клинок героя (опционально), 64x256, P.Blade
# ----------------------------------------------------------------------------


def make_player_blade_v2():
    p = Paint((64, 256), seed=SEED + 251)
    steel = mix(SLATE, TEAL, 0.42)
    # --- клинок: длинное ножничное лезвие (пропорции как у player/blade: ~75% высоты),
    #     остриё вверху, тупое ребро слева, яркая режущая кромка справа ---
    blade_pts = [(28.4, 196.0), (27.6, 174.0), (28.4, 150.0), (27.6, 126.0),
                 (28.2, 104.0), (29.6, 82.0), (31.2, 60.0), (32.8, 40.0),
                 (34.0, 24.0), (35.4, 12.0), (36.8, 6.0),
                 (38.4, 15.0), (39.6, 32.0), (40.8, 52.0), (41.7, 74.0),
                 (42.2, 96.0), (41.7, 118.0), (42.4, 140.0), (42.1, 160.0),
                 (42.9, 178.0), (41.6, 192.0), (40.6, 199.0)]
    blade = p.mask_poly(blade_pts)
    blade = p.bite(blade, SEED + 252, count=7, radius=(0.4, 1.2),
                   where=lambda x, y: 10 < y < 193)
    p.paint(blade, mix(SLATE, BONE, 0.22))
    p.hshade(blade, [
        (0.00, mix(INK, SLATE, 0.55)),
        (0.18, mix(SLATE, INK, 0.52)),
        (0.44, mix(SLATE, BONE, 0.30)),
        (0.66, mix(BONE, SLATE, 0.42)),
        (0.82, mix(BONE, CANDLE, 0.45)),
        (0.93, mix(AMBER, BONE, 0.35)),
        (1.00, mix(SLATE, INK, 0.58)),
    ])
    # тёмная кромка-спина слева
    spine = p.mask_ribbon([(27.6, 198), (27.0, 170), (27.8, 140), (28.2, 112),
                           (29.8, 84), (31.4, 58), (33.0, 32)],
                          [3.8, 3.4, 3.0, 2.7, 2.4, 2.0, 1.4])
    p.paint(L.ImageChops.multiply(spine, blade), mix(INK, SLATE, 0.22), 140)
    # яркая режущая кромка справа
    edge = p.mask_ribbon([(40.0, 198), (41.0, 172), (41.5, 146), (41.9, 120),
                          (42.0, 94), (41.4, 70), (40.4, 48), (38.9, 26), (37.8, 12)],
                         [2.9, 2.7, 2.6, 2.5, 2.4, 2.2, 1.9, 1.5, 0.9])
    p.paint(L.ImageChops.multiply(edge, blade), mix(AMBER, BONE, 0.30), 215)
    p.line([(40.6, 194), (41.6, 172), (42.1, 146), (42.5, 120), (42.6, 94),
            (42.0, 70), (41.0, 48), (39.4, 26), (38.0, 13)],
           mix(CANDLE, PORCELAIN, 0.35), 0.7, alpha=235)
    # центральное ребро
    ridge = [(30.8, 190), (31.5, 158), (32.0, 126), (33.0, 94), (34.4, 62),
             (35.6, 30), (36.0, 18)]
    p.line(ridge, mix(BONE, AMBER, 0.35), 0.45, alpha=145)
    p.line([(x + 0.6, y) for x, y in ridge], mix(CANDLE, PORCELAIN, 0.35), 0.28, alpha=80)
    # зазубрины на кромке и трещина
    p.poly([(29.6, 136.0), (33.0, 132.4), (30.4, 128.8), (28.4, 131.2)],
           mix(INK, SLATE, 0.25))
    p.line([(29.6, 136.0), (33.0, 132.4), (30.4, 128.8)],
           mix(BONE, AMBER, 0.3), 0.35, alpha=125)
    p.line([(31.2, 114), (35.0, 118.6), (32.8, 124.0), (37.4, 128.8), (35.0, 132.4)],
           mix(INK, SLATE, 0.2), 0.55, alpha=180)
    p.line([(31.9, 115.0), (34.8, 118.8), (33.0, 123.4)],
           mix(PORCELAIN, CANDLE, 0.4), 0.28, alpha=95)
    for y in (84.0, 122.0, 160.0):
        p.poly([(42.4, y), (40.2, y + 2.2), (42.0, y + 4.0)], mix(INK, TEAL, 0.2))

    # --- тонкая гарда-ножницы + сломанная правая ветвь ---
    guard = p.mask_poly([(13.4, 200.2), (21.0, 197.4), (30.0, 199.0), (34.6, 197.8),
                         (44.0, 198.8), (51.0, 201.4), (49.4, 206.6), (40.0, 204.0),
                         (34.6, 205.8), (28.0, 204.2), (19.0, 207.2), (14.8, 205.4)])
    p.paint(guard, mix(SLATE, INK, 0.58))
    p.hshade(guard, IRON)
    p.inner_rim(guard, mix(SLATE, BONE, 0.35), 110, 0.55)
    p.line([(14.4, 201.0), (21.2, 198.4), (31.0, 200.0), (44.8, 199.4), (50.2, 202.0)],
           mix(SLATE, BONE, 0.3), 0.45, alpha=150)
    # сломанный кончик правой ветви
    p.poly([(51.0, 201.4), (54.8, 199.2), (54.0, 204.4), (50.2, 206.4)],
           mix(SLATE, INK, 0.35))
    p.line([(51.2, 201.8), (54.0, 199.8)], mix(BONE, SLATE, 0.3), 0.32, alpha=140)
    # винт ножниц с прорезью
    screw = p.mask_ellipse(34.4, 203.2, 4.3, 3.8)
    p.paint(screw, mix(GOLD, INK, 0.26))
    p.hshade(screw, BRASS)
    p.inner_rim(screw, mix(CANDLE, AMBER, 0.3), 110, 0.45)
    p.line([(31.8, 202.4), (37.0, 204.0)], mix(INK, GOLD, 0.3), 0.45, alpha=200)
    # кольцо-петля ножниц слева
    loop = p.mask_ring(20.8, 225.0, 6.8, 10.6, 3.0)
    loop = p.bite(loop, SEED + 253, count=3, radius=(0.4, 1.0))
    p.paint(loop, mix(SLATE, INK, 0.40))
    p.hshade(loop, IRON)
    p.inner_rim(loop, mix(SLATE, BONE, 0.35), 120, 0.5)
    p.line([(15.2, 218.0), (18.2, 212.6)], mix(BONE, SLATE, 0.3), 0.32, alpha=120)
    # перемычка петли к рукояти
    strap = p.mask_ribbon([(24.8, 212.0), (24.4, 220.0), (25.6, 230.0)],
                          [3.8, 3.2, 2.8])
    p.paint(strap, mix(SLATE, INK, 0.38))
    p.hshade(strap, IRON)

    # --- рукоять: тёмная кожа, латунная пятка у пивота ---
    grip = round_rect_mask(p, 27.0, 212.0, 37.0, 246.0, 2.4)
    p.paint(grip, mix(LEATHER_BLACK[2][1], INK, 0.12))
    p.hshade(grip, LEATHER_BLACK)
    add_wrap(p, 27.7, 214.5, 36.3, 243, n=5, color=mix(WINE, INK, 0.42),
             hi=mix(GOLD, AMBER, 0.28))
    p.inner_rim(grip, mix(AMBER, GOLD, 0.35), 80, 0.5)
    pom = round_rect_mask(p, 27.6, 242.0, 36.6, 256.0, 2.4)
    p.paint(pom, mix(GOLD, INK, 0.26))
    p.hshade(pom, BRASS)
    p.inner_rim(pom, mix(CANDLE, AMBER, 0.3), 110, 0.55)
    add_rivet(p, 32.0, 249.0, 1.0)
    # тёмное винное пятно-потёртость на коже у гарды
    p.radial(grip, 31.0, 220.0, 4.2, 5.0, mix(WINE, INK, 0.40), 80, 1.8)

    # --- потёртости металла ---
    p.scratches_in(blade, SEED + 254, 30, color=mix(BONE, CANDLE, 0.3),
                   alpha=(16, 52), length=(3, 15), width=(0.3, 0.55))
    for y in (70.0, 106.0, 144.0, 178.0):
        p.line([(41.4, y), (40.5, y + 5.0)], mix(CANDLE, PORCELAIN, 0.3), 0.35, alpha=150)
    p.edge_specks(blade, SEED + 255, 16, INK, (35, 110), (0.4, 1.2))
    p.speckle(blade, SEED + 256, 22, mix(INK, TEAL, 0.35), alpha=(14, 42),
              radius=(0.4, 1.0))
    p.scratches_in(guard, SEED + 257, 8, color=mix(BONE, SLATE, 0.3),
                   alpha=(14, 40), length=(2, 6), width=(0.3, 0.45))

    return p.finish(contour=2, rim_strength=170, rim_color=mix(AMBER, CANDLE, 0.3),
                    scratches=18, edge_wear=14)


# === SPECS ===

SPECS = [
    dict(id="usher_keycane", size=(64, 256), pivot="blade", make=make_usher_keycane,
         slot="weapon", owner="Швейцар-ключник", owner_id="foyer.usher",
         enemy_kind="Usher", costume="foyer_usher", location="Фойе",
         features="трость-ключ: латунная бородка с двумя зубьями, кольцо-ушко, "
                  "ореховая трость, обмотка, латунная пятка на пивоте",
         weapon_sprite="weapons/usher_keycane",
         alternatives="Trainee/Guard/Executioner (вместо дубинки); выстрел-связка ключей"),
    dict(id="porter_suitcase", size=(96, 160), pivot="blade", make=make_porter_suitcase,
         slot="weapon", owner="Носильщик с тележкой", owner_id="foyer.porter",
         enemy_kind="Porter", costume="foyer_porter", location="Фойе",
         features="тяжёлый кожаный чемодан с латунными накладками и замком, ручка-ремень "
                  "с пряжкой уходит в пивот, багажная бирка",
         weapon_sprite="weapons/porter_suitcase",
         alternatives="снаряд-багаж (EnemyProjectile уже бросает «багаж»)"),
    dict(id="conductor_baton", size=(32, 192), pivot="blade", make=make_conductor_baton,
         slot="weapon", owner="Дирижёр «Мэтр Такт»", owner_id="opera.conductor",
         enemy_kind="Conductor", costume="opera_conductor", location="Опера",
         features="дирижёрская палочка: тонкий светлый стержень с бликом, "
                  "латунная рифлёная рукоять, винный бант, пятка на пивоте",
         weapon_sprite="weapons/conductor_baton",
         alternatives="Tracker/дирижёрские взмахи; можно вешать нотный лист"),
    dict(id="violinist_bow", size=(32, 320), pivot="blade", make=make_violinist_bow,
         slot="weapon", owner="Скрипач «Первая скрипка»", owner_id="opera.violinist",
         enemy_kind="Violinist", costume="opera_violinist", location="Опера",
         features="смычок: янтарный лакированный лук, бледный конский волос с провисом, "
                  "чёрная колодка с латунной глазкой, костяная головка",
         weapon_sprite="weapons/violinist_bow",
         alternatives="выстрел «струнами» (ProjectileCount=3)"),
    dict(id="chandelier_chain", size=(64, 320), pivot="blade", make=make_chandelier_chain,
         slot="weapon", owner="Люстра-обманка «Погасшая» (P1, EnemyKind.Chandelier ещё нет)",
         owner_id="opera.chandelier", enemy_kind="— (P1)", costume="opera_chandelier",
         location="Опера",
         features="цепь с кованым крюком, свечной огарок в латунном каплеуловителе, "
                  "пламя-подсветка, точеный латунный стержень-рукоять",
         weapon_sprite="weapons/chandelier_chain",
         alternatives="крюк-ловушка/декор сцены; можно дать Дирижёру как «жезл-цепь»"),
    dict(id="juggler_pin", size=(64, 192), pivot="blade", make=make_juggler_pin,
         slot="weapon", owner="Жонглёр «Трибль»", owner_id="circus.juggler",
         enemy_kind="Juggler", costume="circus_juggler", location="Цирк",
         features="цирковая кегля: кремовая луковица с винными полосами, латунный "
                  "бубенец на верхушке, кожаная рукоять, потёртости от жонглирования",
         weapon_sprite="weapons/juggler_pin",
         alternatives="снаряды-кегли (ProjectileCount=3, projectileSpeed 12)"),
    dict(id="strongman_barbell", size=(128, 256), pivot="blade", make=make_strongman_barbell,
         slot="weapon", owner="Силач «Штанга»", owner_id="circus.strongman",
         enemy_kind="Strongman", costume="circus_strongman", location="Цирк",
         features="штанга: вертикальный гриф с накаткой, два чугунных диска с "
                  "латунными ободами и звездой силача, мел на рукояти",
         weapon_sprite="weapons/strongman_barbell",
         alternatives="слэм с ударной волной; тяжелый декор арены"),
    dict(id="clown_popper", size=(64, 192), pivot="blade", make=make_clown_popper,
         slot="weapon", owner="Клоун-хлопушка «Пистон»", owner_id="circus.clown",
         enemy_kind="Clown", costume="circus_clown", location="Цирк",
         features="конус-хлопушка: кремово-винные полосы, латунный раструб, "
                  "серпантин и конфетти, бубенец на рукояти",
         weapon_sprite="weapons/clown_popper",
         alternatives="конус конфетти как снаряд (ProjectileCount=3)"),
    dict(id="warden_mace", size=(64, 256), pivot="blade", make=make_warden_mace,
         slot="weapon", owner="Смотритель арены", owner_id="trial.warden",
         enemy_kind="Warden", costume="foyer_guard", location="Испытание",
         features="булава: клёпаная голова с шипами-фланцами, верхний шип, "
                  "ржавчина/патина, кожаная рукоять, латунная пятка",
         weapon_sprite="weapons/warden_mace",
         alternatives="таран/баш смотрителя; слот щита — отдельно"),
    dict(id="warden_towershield", size=(192, 256), pivot="center",
         make=make_warden_towershield,
         slot="shield", owner="Смотритель арены (отдельный слот щита)",
         owner_id="trial.warden", enemy_kind="Warden", costume="foyer_guard",
         location="Испытание",
         features="башня-щит: железное поле, латунная окантовка с заклёпками, "
                  "умбон, эмблема башни, вмятины; отдельный спрайт на P.Center",
         weapon_sprite="weapons/warden_towershield",
         alternatives="также подходит Foyer Guard (EnemyKind.Guard, shield=true)",
         extra={"shieldSprite": "weapons/warden_towershield",
                "integrationNote": "новое поле EnemyBalance.shieldSprite; "
                                   "PuppetEnemy.BuildVisuals ставит Art.Get(shieldSprite, P.Center), "
                                   "scale ~1.0 (0.75x1.0 юнита), позиция как сейчас"}),
    dict(id="judge_gavel", size=(96, 192), pivot="blade", make=make_judge_gavel,
         slot="weapon", owner="Слепой судья", owner_id="trial.judge",
         enemy_kind="Judge", costume="shadow", location="Испытание",
         features="судейский молоток: тёмный барабан с латунными обручами, "
                  "гравировка весов, винная лента, кожаная рукоять",
         weapon_sprite="weapons/judge_gavel",
         alternatives="«Приговор» — рывок с молотком; звуковой блок — отдельным пропом"),
    dict(id="boss_usher_bell", size=(64, 192), pivot="blade", make=make_boss_usher_bell,
         slot="weapon", owner="Кристиан, Швейцар-ключник (босс)", owner_id="boss.usher",
         enemy_kind="— (босс)", costume="boss_usher", location="Фойе",
         features="латунный ручной колокольчик: открытое устье с языком, литые "
                  "пояски, точеный деревянный черенок, связка ключей на цепочке",
         weapon_sprite="weapons/boss_usher_bell",
         alternatives="связка ключей как катаемое оружие; «двойной звонок» — телеграф"),
    dict(id="boss_richter_baton", size=(32, 256), pivot="blade",
         make=make_boss_richter_baton,
         slot="weapon", owner="Рихтер, Хранитель театра (босс)", owner_id="boss.richter",
         enemy_kind="— (босс)", costume="boss_richter", location="Опера",
         features="жезл-палочка: светлая трость, эбеновая рукоять с винным бантом, "
                  "латунный монокль с тёмным стеклом и цепочкой, шпиль с бусиной",
         weapon_sprite="weapons/boss_richter_baton",
         alternatives="монокль как маркер фазы/подсветки вступления"),
    dict(id="boss_bonnie_popper", size=(96, 256), pivot="blade",
         make=make_boss_bonnie_popper,
         slot="weapon", owner="Омерзительный Бонни (босс)", owner_id="boss.bonnie",
         enemy_kind="— (босс)", costume="boss_bonnie", location="Цирк",
         features="большой цирковой жезл-хлопушка: кремово-винный конус, латунный "
                  "обод с бубенцами, фонтан серпантина и конфетти, рукоять в ромбах",
         weapon_sprite="weapons/boss_bonnie_popper",
         alternatives="конфетти-конус/прыжковые снаряды"),
    dict(id="player_blade_v2", size=(64, 256), pivot="blade", make=make_player_blade_v2,
         slot="weapon", owner="Бездушный (игрок) — опционально", owner_id="player",
         enemy_kind="—", costume="player", location="все локации",
         features="улучшенный клинок: ножничное лезвие с яркой режущей кромкой, "
                  "сломанная гарда с винтом ножниц, кольцо-петля, кожаная рукоять",
         weapon_sprite="weapons/player_blade_v2 (или замена player/blade.png)",
         alternatives="только по апруву арт-ревью: старый player/blade.png не перезаписывается",
         extra={"optional": True,
                "replaces": "player/blade.png",
                "note": "тот же контракт 64x256/P.Blade; при замене файла имя sprite-пути "
                        "можно оставить player/blade"}),
]

EXPECTED_IDS = [
    "usher_keycane", "porter_suitcase", "conductor_baton", "violinist_bow",
    "chandelier_chain", "juggler_pin", "strongman_barbell", "clown_popper",
    "warden_mace", "warden_towershield", "judge_gavel", "boss_usher_bell",
    "boss_richter_baton", "boss_bonnie_popper", "player_blade_v2",
]

# === BUILD ===


def build(only=None, sheet=True):
    STAGE.mkdir(parents=True, exist_ok=True)
    PREVIEW.mkdir(parents=True, exist_ok=True)
    results = []
    present = []
    for spec in SPECS:
        sid = spec["id"]
        if only and sid not in only:
            continue
        img = spec["make"]()
        if img.mode != "RGBA":
            img = img.convert("RGBA")
        img.save(STAGE / f"{sid}.png", "PNG", optimize=True)
        check = L.validate(img, spec["size"], spec["pivot"])
        item = {
            "id": sid,
            "file": f"{sid}.png",
            "size": [img.width, img.height],
            "pivot": spec["pivot"],
            "pivot_name": "P.Blade" if spec["pivot"] == "blade" else "P.Center",
            "slot": spec["slot"],
            "owner": spec["owner"],
            "ownerId": spec["owner_id"],
            "enemyKind": spec["enemy_kind"],
            "costumeId": spec["costume"],
            "location": spec["location"],
            "features": spec["features"],
            "weaponSprite": spec["weapon_sprite"],
            "alternatives": spec["alternatives"],
            "headAlternative": False,
            "headAlternativeNote": "только оружие",
            "validation": check,
        }
        item.update(spec.get("extra", {}))
        results.append(item)
        print(f"  {sid:<20} {img.width:>3}x{img.height:<3} pivot={spec['pivot']:<6} "
              f"opaque={check['metrics']['coverage128']:.3f} "
              f"{'OK' if check['ok'] else 'FAIL: ' + '; '.join(check['errors'])}")
        present.append(sid)
        if not check["ok"]:
            raise SystemExit(f"Validation failed for {sid}: {check['errors']}")

    if sheet and not only:
        make_contact_sheet()
    if not only:
        write_manifest(results)
        write_readme(results)
    return results


def load_font(size, bold=False):
    """Arial/Segoe UI с Windows (кириллица для подписей); fallback — встроенный PIL."""
    names = [r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
             r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
             r"C:\Windows\Fonts\tahomabd.ttf" if bold else r"C:\Windows\Fonts\tahoma.ttf"]
    for path in names:
        try:
            if os.path.exists(path):
                return ImageFont.truetype(path, size)
        except Exception:
            pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _tw(d, text, font):
    return int(d.textlength(text, font=font))


def _dashed_line(d, x0, x1, y, color):
    dash = 6
    x = x0
    while x < x1:
        d.line([(x, y), (min(x + dash, x1), y)], fill=color, width=1)
        x += dash * 2


def make_contact_sheet():
    """Все предметы в ряд с подписями; низ спрайта = линия пивота."""
    if not all((STAGE / f"{sid}.png").is_file() for sid in EXPECTED_IDS):
        print("  contact sheet: пропущен (не все PNG готовы)")
        return
    specs = {spec["id"]: spec for spec in SPECS}
    ids = EXPECTED_IDS
    imgs = [Image.open(STAGE / f"{sid}.png").convert("RGBA") for sid in ids]
    base_dir = ROOT / "Assets" / "Game" / "Resources" / "Art" / "player"
    ref = [("player/blade.png", Image.open(base_dir / "blade.png").convert("RGBA"),
            "эталон: базовый клинок героя (P.Blade)"),
           ("player/baton.png", Image.open(base_dir / "baton.png").convert("RGBA"),
            "эталон: дубинка прислуги (P.Blade)")]

    f_title = load_font(19, bold=True)
    f_sub = load_font(12)
    f_label = load_font(13, bold=True)
    f_small = load_font(11)
    f_ref = load_font(12)

    probe = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    pad = 26
    label_block = 46
    # --- ширины ячеек ряда 1 ---
    cells1 = []
    for sid, im in zip(ids, imgs):
        t1 = sid.replace("_", " ")
        t2 = f"{im.width}x{im.height}"
        cells1.append(max(im.width + 10, _tw(probe, t1, f_label) + 12,
                          _tw(probe, t2, f_small) + 12))
    # --- ширины ячеек ряда 2 (эталоны) ---
    ref_notes = ["базовый клинок героя", "дубинка прислуги"]
    cells2 = []
    for (name, im, _note), short in zip(ref, ref_notes):
        t1 = f"{name}  {im.width}x{im.height}"
        cells2.append(max(im.width + 10, _tw(probe, t1, f_ref) + 18,
                          _tw(probe, short, f_small) + 18))
    row1_w = sum(cells1)
    row2_w = sum(cells2)
    W = pad * 2 + max(row1_w, row2_w)
    max_h1 = max(im.height for im in imgs)
    max_h2 = max(im.height for _, im, _ in ref)
    top1 = 86
    baseline1 = top1 + max_h1
    ref_title_y = baseline1 + label_block + 20
    top2 = ref_title_y + 44
    baseline2 = top2 + max_h2
    H = baseline2 + label_block + pad
    sheet = Image.new("RGBA", (W, H), L.rgba(mix(L.DEEP, L.INK, 0.35)))
    d = ImageDraw.Draw(sheet)

    d.text((pad, 10), "PUPPETEERS OF THE ABYSS — weapon sprites",
           font=f_title, fill=L.rgba(L.PORCELAIN))
    d.text((pad, 36), "PPU 256, P.Blade = (0.5, 0.0) / P.Center — щит; "
                      "низ предмета = пивот (кисть руки), уголок — точка привязки; "
                      "палитра Palette.cs, тёмная обводка, потёртости",
           font=f_sub, fill=L.rgba(mix(L.BONE, L.INK, 0.30)))

    def draw_row(ids_row, imgs_row, cells, baseline, top, f_name, f_cap,
                 extra=None, show_size=True):
        x = pad
        _dashed_line(d, pad - 8, pad + sum(cells) + 8, baseline,
                     L.rgba(mix(L.AMBER, L.INK, 0.45)))
        for i, (sid, im, cw) in enumerate(zip(ids_row, imgs_row, cells)):
            cx = x + cw // 2
            left = cx - im.width // 2
            panel_top = top - 20
            panel_bot = baseline + (label_block - 2)
            d.rounded_rectangle([x + 2, panel_top, x + cw - 2, panel_bot], radius=4,
                                fill=L.rgba(mix(L.SLATE, L.INK, 0.52)),
                                outline=L.rgba(mix(L.TEAL, L.INK, 0.22)))
            sheet.alpha_composite(im, (left, baseline - im.height))
            # маркер пивота
            pivot = specs[sid]["pivot"] if extra is None else "blade"
            px = left + im.width // 2
            py = baseline if pivot == "blade" else baseline - im.height // 2
            d.line([(px - 3, py), (px, py - 4), (px + 3, py)],
                   fill=L.rgba(L.CANDLE), width=1)
            d.line([(px, py), (px, py - 7)], fill=L.rgba(L.CANDLE), width=1)
            # подписи
            t1 = sid.replace("_", " ")
            t2 = f"{im.width}x{im.height}"
            d.text((x + cw // 2 - _tw(d, t1, f_name) // 2, baseline + 8), t1,
                   font=f_name, fill=L.rgba(L.BONE))
            if show_size:
                d.text((x + cw // 2 - _tw(d, t2, f_cap) // 2, baseline + 24), t2,
                       font=f_cap, fill=L.rgba(mix(L.BONE, L.INK, 0.40)))
            x += cw

    draw_row(ids, imgs, cells1, baseline1, top1, f_label, f_small)
    d.text((pad, ref_title_y), "ЭТАЛОН — уже отгруженный базовый арт player/ "
                               "(тот же стиль и масштаб; спрайты показаны 1:1)",
           font=f_sub, fill=L.rgba(mix(L.BONE, L.INK, 0.20)))
    ref_ids = [f"{name}  {im.width}x{im.height}" for name, im, _ in ref]
    draw_row(ref_ids, [im for _, im, _ in ref], cells2, baseline2, top2,
             f_ref, f_small, extra=True, show_size=False)
    x = pad
    for i, short in enumerate(ref_notes):
        cw = cells2[i]
        d.text((x + cw // 2 - _tw(d, short, f_small) // 2, baseline2 + 24), short,
               font=f_small, fill=L.rgba(mix(L.BONE, L.INK, 0.40)))
        x += cw
    # легенда в свободном месте рядом с эталоном
    legend_x = pad + sum(cells2) + 56
    legend_y = top2 + 6
    for i, line in enumerate((
            "КОНТРАКТ",
            "• PNG RGBA, прозрачный фон, PPU = 256",
            "• оружие: P.Blade — рукоять внизу по центру",
            "• щит: P.Center — центр холста",
            "• непрозрачная доля каждого спрайта 5–70%",
            "• размеры — из ТЗ (см. manifest.json)",
            "",
            "ИНТЕГРАЦИЯ",
            "• файлы -> Assets/Game/Resources/Art/weapons/<id>.png",
            "• weaponSprite = \"weapons/<id>\" (после фикса ResolvePart)",
            "• щит -> EnemyBalance.shieldSprite",
            "• подробности: manifest.json -> suggestedPatches")):
        d.text((legend_x, legend_y + i * 20), line, font=f_small,
               fill=L.rgba(mix(L.BONE, L.INK, 0.15 if i in (0, 7) else 0.42)))

    out = PREVIEW / "contact_sheet.png"
    sheet.save(out, "PNG", optimize=True)
    print(f"  contact sheet -> {out} ({W}x{H})")
    sheet.save(PREVIEW / "contact_sheet_rgba.png", "PNG", optimize=True)


def write_manifest(results):
    manifest = {
        "schema": "puppeteers.weapons/1",
        "generator": "Tools/staging/weapons/gen_weapons.py",
        "created": "2026-12-03",
        "engineContract": {
            "ppu": 256,
            "spriteRoot": "Assets/Game/Resources/Art/weapons/<id>.png",
            "weaponPivot": "P.Blade = (0.5, 0.0) — рукоять внизу по центру, рабочая часть вверх",
            "shieldPivot": "P.Center = (0.5, 0.5)",
            "pivotLocation": "пивот задаётся в коде (Assets/Game/Scripts/Core/Art.cs P.*), "
                             "а не в импортёре: Art.Get(path, pivot) создаёт Sprite в рантайме",
            "loading": "Art.Get(\"weapons/<id>\", P.Blade); для щита — P.Center",
            "metaNote": "импортёр ArtImporter ставит Type=Sprite, PPU=256, без сжатия/мипов",
            "sizeNote": "размеры холстов из ТЗ; PPU 256 => 64px = 0.25 юнита, 256px = 1.0 юнита",
        },
        "items": results,
        "expectedIds": EXPECTED_IDS,
        "integrationDoc": "Tools/staging/weapons/INTEGRATION.md",
        "verifier": "python Tools/staging/weapons/verify_weapons.py",
        "shieldSlotProposal": {
            "field": "EnemyBalance.shieldSprite (string, пусто = текущая белая полоса Art.Solid)",
            "usage": "PuppetEnemy.BuildVisuals: shieldRenderer.sprite = Art.Get(shieldSprite, P.Center); "
                     "масштаб ~1.0 (спрайт 0.75x1.0 юнита), позиция как сейчас (facing*0.42, 0.92)",
            "defaultFor": "Warden (trial.warden); опционально Guard",
        },
        "suggestedPatches": {
            "rootCauseOfWhiteCircles": "PuppetRig.ResolvePart (Assets/Game/Scripts/Player/PuppetRig.cs:155-167) "
                                       "всегда делает Art.Get(\"player/\" + part): weaponSprite уже содержит "
                                       "\"player/...\" => получается \"player/player/baton\" => Art.Missing "
                                       "(белый кружок). Плюс BossPuppet.cs:198 жёстко передаёт \"player/blade\".",
            "puppetRig": [
                "1) ResolvePart: если part содержит '/', грузить Art.Get(part, pivot) напрямую "
                "(и не подставлять префикс \"player/\"); костюмный путь пробовать только для коротких имён частей.",
                "2) weaponSprite по умолчанию для игрока оставить \"player/blade\" (после фикса 1 он резолвится).",
            ],
            "bossPuppet": "BossPuppet.cs:198 заменить \"player/blade\" на поле BossBalance.weaponSprite "
                          "(добавить в Assets/Game/Scripts/Data/BossBalance.cs), дефолты: "
                          "boss.usher -> weapons/boss_usher_bell, boss.richter -> weapons/boss_richter_baton, "
                          "boss.bonnie -> weapons/boss_bonnie_popper, boss.shadow -> player/blade.",
            "gameBalance": "GameBalance.EnsureDefaults: проставить weaponSprite новым видам "
                           "(Usher/Porter/Conductor/Violinist/Juggler/Strongman/Clown/Warden/Judge) "
                           "и сделать миграцию: если weaponSprite пуст ИЛИ равен legacy \"player/baton\" — "
                           "подставить weapons/<id>; сохранённый GameBalance.asset уже содержит "
                           "\"player/baton\", EnsureDefaults его не перезапишет без явной миграции.",
            "projectiles": "EnemyProjectile/кегли-ключи-струны-багаж могут переиспользовать те же PNG "
                           "(ключи → usher_keycane, багаж → porter_suitcase, кегли → juggler_pin).",
        },
        "validation": {
            "checks": [
                "PIL: mode=RGBA, точный размер холста из ТЗ",
                "alpha: min 0, max 255, непрозрачная доля (a>=128) в диапазоне 5–70%",
                "пивот: у оружия непрозрачная рукоять касается нижней кромки по центру; у щита центр непрозрачен",
                "превью: preview/contact_sheet.png (подписи + линия пивота)",
            ],
            "allOk": all(item["validation"]["ok"] for item in results),
            "metrics": {item["id"]: item["validation"]["metrics"] for item in results},
        },
    }
    (STAGE / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"  manifest -> {STAGE / 'manifest.json'}")


def write_readme(results):
    ids = [item["id"] for item in results]
    lines = [
        "# Оружие бестиария — staging",
        "",
        "Сгенерировано `gen_weapons.py` (детерминированно, seed=%d)." % SEED,
        "Стиль: палитра `Palette.cs`, тёмная чернильная обводка, тёплый контровой свет",
        "справа, царапины/потёртости и бумажное зерно — как у `player/blade.png` / `player/baton.png`.",
        "",
        "## Контракт",
        "",
        "- PPU = 256 (`Art.Ppu`). 64 px = 0.25 юнита, 256 px = 1.0 юнита.",
        "- Оружие: пивот `P.Blade = (0.5, 0.0)`. Низ PNG = кисть руки, рукоять по центру",
        "  касается нижней кромки, рабочая часть растёт вверх. Угол крепления в риге — 118°",
        "  (`PuppetRig.cs:139-140`), поэтому наклон/асимметрию деталей не закладываем.",
        "- Щит `warden_towershield`: пивот `P.Center = (0.5, 0.5)` (отдельный слот).",
        "- Файлы: `weapons/<id>.png` -> `Assets/Game/Resources/Art/weapons/<id>.png`.",
        "  В Assets/ этот staging ничего не копирует.",
        "",
        "## Предметы",
        "",
        "| id | размер | пивот | кому |",
        "|---|---|---|---|",
    ]
    for item in results:
        lines.append("| `%s` | %dx%d | `%s` | %s |" % (
            item["id"], item["size"][0], item["size"][1], item["pivot_name"], item["owner"]))
    lines += [
        "",
        "## Интеграция (короткая версия)",
        "",
        "1. Скопировать PNG в `Assets/Game/Resources/Art/weapons/`.",
        "2. Починить `PuppetRig.ResolvePart`: путь с `/` грузить напрямую (сейчас он всегда",
        "   добавляет `player/`, из-за чего `player/baton` превращается в `player/player/baton`",
        "   и возвращается белый `Art.Missing` — это и есть «белые круги»).",
        "3. Проставить `weaponSprite` в `GameBalance.EnsureDefaults` (+ миграция сохранённого",
        "   `GameBalance.asset`, где уже лежит legacy `player/baton`).",
        "4. Добавить `BossBalance.weaponSprite` и передавать его в `BossPuppet` (сейчас там",
        "   жёстко `player/blade`).",
        "5. Щит: поле `EnemyBalance.shieldSprite` + замена `Art.Solid` в `PuppetEnemy.BuildVisuals`.",
        "",
        "Подробности и риски — в `manifest.json` (suggestedPatches) и отчёте агента.",
        "",
        "- `INTEGRATION.md` — пошаговая схема правок кода (ResolvePart, GameBalance, BossBalance, shieldSprite).",
        "- `verify_weapons.py` — независимая проверка PNG/пивотов/альфы по `manifest.json`.",
        "- `preview/contact_sheet.png` — все предметы в ряд с подписями и линией пивота.",
        "",
        "Проверка: `python Tools/staging/weapons/gen_weapons.py` (валидация встроена),",
        "затем `python Tools/staging/weapons/verify_weapons.py`.",
        "",
    ]
    (STAGE / "README.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"  readme -> {STAGE / 'README.md'}")


def main(argv):
    only = None
    sheet = True
    for arg in argv[1:]:
        if arg == "--no-sheet":
            sheet = False
        elif arg.startswith("--only="):
            only = [s.strip() for s in arg.split("=", 1)[1].split(",") if s.strip()]
    print("PUPPETEERS OF THE ABYSS - weapon staging generator")
    print("--------------------------------------------------")
    build(only=only, sheet=sheet)
    print("done.")


if __name__ == "__main__":
    main(sys.argv)

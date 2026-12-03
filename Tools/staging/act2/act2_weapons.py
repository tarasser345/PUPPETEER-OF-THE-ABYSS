# -*- coding: utf-8 -*-
"""
act2_weapons.py — три предмета Акта II (контракт как у player/blade.png):

  * weapon_needle   — игла-рапира Мастера, 64×256, P.Blade;
  * weapon_hammer   — молоток Подмастерья, 64×192, P.Blade;
  * weapon_scissors — ножницы-клешня, 64×256, P.Blade.

PPU 256, рукоять внизу по центру (пивот = кисть руки), рабочая часть вверх.
Угол крепления в риге 118° (PuppetRig.cs:139-141). Стиль: палитра Palette.cs,
тёмная чернильная обводка, тёплый контровой свет, царапины/потёртости/зерно.
"""

from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image

import act2_lib as A

WL = A.WL
INK = A.INK
DEEP = A.DEEP
SLATE = A.SLATE
TEAL = A.TEAL
MOSS = A.MOSS
WINE = A.WINE
EMBER = A.EMBER
AMBER = A.AMBER
CANDLE = A.CANDLE
BONE = A.BONE
PORCELAIN = A.PORCELAIN
GOLD = A.GOLD

mix = WL.mix
Paint = WL.Paint
rgba = WL.rgba
B = WL.B
W = WL.W
P = WL.P

# ----------------------------------------------------------------------------
# Материалы (вертикальные рампы «свет справа», как в базовом арте)
# ----------------------------------------------------------------------------

IRON = [
    (0.00, mix(SLATE, INK, 0.84)),
    (0.24, mix(SLATE, INK, 0.45)),
    (0.50, mix(SLATE, TEAL, 0.30)),
    (0.70, mix(SLATE, BONE, 0.34)),
    (0.83, mix(SLATE, BONE, 0.50)),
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
STEEL = [
    (0.00, mix(SLATE, INK, 0.62)),
    (0.22, mix(SLATE, INK, 0.30)),
    (0.46, mix(SLATE, BONE, 0.28)),
    (0.64, mix(BONE, CANDLE, 0.35)),
    (0.80, mix(PORCELAIN, CANDLE, 0.30)),
    (0.92, mix(SLATE, BONE, 0.42)),
    (1.00, mix(SLATE, INK, 0.58)),
]
LEATHER = [
    (0.00, mix(INK, WINE, 0.28)),
    (0.26, mix(WINE, INK, 0.55)),
    (0.56, mix(WINE, EMBER, 0.14)),
    (0.74, mix(AMBER, WINE, 0.22)),
    (0.88, mix(EMBER, WINE, 0.10)),
    (1.00, mix(INK, WINE, 0.34)),
]
WOOD = [
    (0.00, mix(A.WOOD, INK, 0.72)),
    (0.26, mix(A.WOOD, INK, 0.30)),
    (0.54, mix(A.WOOD, AMBER, 0.22)),
    (0.72, mix(A.WOOD, AMBER, 0.36)),
    (0.86, mix(A.WOOD, GOLD, 0.24)),
    (1.00, mix(A.WOOD, INK, 0.64)),
]


# ----------------------------------------------------------------------------
# Общие примитивы (в координатах финального холста)
# ----------------------------------------------------------------------------


def round_rect(p, x0, y0, x1, y1, r=2.0):
    m = p.blank()
    box = [int(round(x0 * WL.SS)), int(round(y0 * WL.SS)),
           int(round(x1 * WL.SS)), int(round(y1 * WL.SS))]
    from PIL import ImageDraw
    ImageDraw.Draw(m).rounded_rectangle(box, radius=WL.W(r), fill=255)
    return m


def collar(p, x0, y0, x1, y1, ramp=BRASS, r=1.5, label_hi=None):
    m = round_rect(p, x0, y0, x1, y1, r)
    p.paint(m, mix(ramp[2][1], INK, 0.10))
    p.hshade(m, ramp)
    p.line([(x0 + 0.6, y0 + 0.6), (x1 - 0.6, y0 + 0.6)],
           mix(ramp[1][1], INK, 0.25), 0.45, alpha=150)
    p.line([(x0 + 0.8, y1 - 0.5), (x1 - 0.8, y1 - 0.5)],
           label_hi or mix(ramp[1][1], CANDLE, 0.28), 0.4, alpha=110)
    return m


def rivet(p, x, y, r=1.3, ramp=BRASS):
    base = mix(ramp[2][1], INK, 0.20)
    p.ellipse(x, y, r + 0.3, r + 0.3, mix(base, INK, 0.55))
    p.ellipse(x, y, r, r, base)
    p.ellipse(x - r * 0.3, y - r * 0.3, r * 0.36, r * 0.32,
              mix(CANDLE, base, 0.3), alpha=225)


def wrap(p, x0, y0, x1, y1, n=5, color=mix(WINE, INK, 0.4), hi=None, alpha=200):
    hi = hi or mix(color, AMBER, 0.42)
    for i in range(n):
        y = y0 + (y1 - y0) * (i + 0.5) / n
        off = 1.3 if i % 2 == 0 else -1.3
        p.line([(x0 + 0.8, y + off), (x1 - 0.8, y - off)], color, 0.7, alpha)
        p.line([(x0 + 1.0, y + off - 0.5), (x1 - 1.0, y - off - 0.5)], hi, 0.3,
               int(alpha * 0.55))


def stitches(p, pts, color=mix(AMBER, GOLD, 0.4), dash=2.2, gap=2.2, width=0.42,
             alpha=150):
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


def grain_lines(p, mask, seed, count=5, color=None, alpha=(16, 44), vertical=True):
    color = color or mix(INK, WINE, 0.3)
    arr = np.asarray(mask)
    ys, xs = np.where(arr > 120)
    if len(xs) == 0:
        return
    rng = random.Random(seed)
    for _ in range(count):
        i = rng.randrange(len(xs))
        x0, y0 = xs[i] / WL.SS, ys[i] / WL.SS
        ln = rng.uniform(8, 30)
        if vertical:
            p.line([(x0, y0), (x0 + rng.uniform(-3, 3), y0 + ln)],
                   color, rng.uniform(0.3, 0.5), rng.randint(*alpha))
        else:
            p.line([(x0, y0), (x0 + ln, y0 + rng.uniform(-2, 2))],
                   color, rng.uniform(0.3, 0.5), rng.randint(*alpha))


# ============================================================================
# 1. weapon_needle — игла-рапира Мастера (64×256)
# ============================================================================


def make_weapon_needle():
    p = Paint((64, 256), seed=7101)

    # --- навершие: латунная катушка-пятка у пивота --------------------------
    pom = p.mask_ellipse(32, 250.0, 7.0, 5.2)
    p.paint(pom, mix(GOLD, INK, 0.30))
    p.hshade(pom, BRASS)
    p.inner_rim(pom, mix(CANDLE, AMBER, 0.4), 120, 0.5)
    p.ellipse(30.4, 248.2, 1.8, 1.2, mix(CANDLE, PORCELAIN, 0.35), alpha=230)
    p.line([(26.0, 254.0), (38.0, 254.0)], mix(GOLD, INK, 0.6), 0.9, alpha=210)

    # --- деревянная рукоять с кожаной обмоткой -----------------------------
    handle = p.mask_ribbon([(32, 248), (32, 236), (32, 224), (32, 212), (32, 200)],
                           [11.0, 12.2, 12.0, 11.4, 10.6])
    p.paint(handle, mix(A.WOOD, INK, 0.20))
    p.hshade(handle, WOOD)
    grip = round_rect(p, 25.8, 200.0, 38.2, 240.0, 2.4)
    p.paint(grip, mix(LEATHER[2][1], INK, 0.12))
    p.hshade(grip, LEATHER)
    wrap(p, 26.6, 203, 37.4, 237, n=6, color=mix(WINE, INK, 0.42),
         hi=mix(GOLD, AMBER, 0.25))
    p.inner_rim(grip, mix(AMBER, GOLD, 0.28), 80, 0.5)
    collar(p, 24.0, 193.0, 40.0, 201.0, BRASS_DARK, 1.6)

    # --- гарда-катушка: две латунные щёчки + намотанная нить ----------------
    spool_y = 178.0
    guard = p.mask_capsule([(12, spool_y), (52, spool_y)], 20.0)
    p.paint(guard, mix(WINE, INK, 0.35))
    p.hshade(guard, LEATHER)
    for i in range(6):
        y = spool_y - 7.5 + i * 3.0
        p.line([(11.0, y), (53.0, y - 0.8)], mix(AMBER, GOLD, 0.30), 0.8, 220)
        p.line([(11.2, y - 0.8), (52.8, y - 1.6)], mix(CANDLE, AMBER, 0.3), 0.3, 150)
    for bx in (10.5, 53.5):
        p.ellipse(bx, spool_y, 3.0, 10.4, mix(GOLD, INK, 0.22))
        p.hshade(p.mask_ellipse(bx, spool_y, 3.0, 10.4), BRASS)
        p.inner_rim(p.mask_ellipse(bx, spool_y, 3.0, 10.4), mix(CANDLE, AMBER, 0.3), 90, 0.4)
        rivet(p, bx, spool_y - 6.2, 1.0)
    # латунный штифт-ось
    p.line([(18.0, spool_y), (46.0, spool_y)], mix(GOLD, INK, 0.35), 0.9, 220)

    # --- лезвие-игла: длинный сужающийся клинок с ушком --------------------
    blade = p.mask_poly([
        (28.4, 176), (35.6, 176), (34.2, 120), (33.4, 72), (33.0, 40),
        (32.6, 18), (32.0, 11), (31.4, 18), (31.0, 40), (30.6, 72),
        (29.8, 120), (28.4, 176),
    ])
    p.paint(blade, mix(STEEL[2][1], INK, 0.08))
    p.hshade(blade, STEEL)
    # ушко иглы: сквозная прорезь
    eye = p.mask_ellipse(32.0, 52.0, 2.2, 12.0)
    eye = p.finalize_masks(eye, blade)
    p.paint(eye, mix(INK, DEEP, 0.3))
    p.paint(p.mask_ellipse(32.0, 52.0, 1.0, 9.6), mix(DEEP, INK, 0.25))
    # рамка ушка
    p.line([(29.6, 42.0), (29.4, 62.0)], mix(GOLD, AMBER, 0.30), 0.5, 190)
    p.line([(34.4, 42.0), (34.6, 62.0)], mix(GOLD, AMBER, 0.30), 0.5, 190)
    # дол-жёлоб и блик по правой кромке
    p.line([(32.8, 176), (32.3, 110), (32.0, 70)], mix(SLATE, BONE, 0.45), 0.45, 150)
    p.line([(34.4, 170), (33.6, 110), (33.2, 74)], mix(CANDLE, PORCELAIN, 0.35), 0.4, 130)
    # остриё: блик у кончика
    p.line([(32.0, 13), (31.6, 26)], mix(CANDLE, PORCELAIN, 0.4), 0.45, 210)

    # --- нить, продетая в ушко и свисающая вдоль клинка --------------------
    thread_color = mix(BONE, CANDLE, 0.35)
    p.line([(30.0, 52), (24.0, 70), (18.0, 92), (14.0, 118), (16.0, 140)],
           thread_color, 0.7, 190)
    p.line([(30.4, 52), (36.0, 74), (42.0, 96), (46.0, 124), (44.0, 146)],
           thread_color, 0.6, 160)
    p.line([(24.0, 70), (20.0, 66), (17.0, 72)], thread_color, 0.5, 130)
    p.line([(42.0, 96), (47.0, 92), (49.0, 98)], thread_color, 0.5, 130)
    # узелки на концах
    for x, y in ((16.0, 140), (44.0, 146)):
        p.ellipse(x, y, 1.4, 1.6, mix(thread_color, SLATE, 0.2), alpha=220)

    # --- износ -------------------------------------------------------------
    p.scratches_in(blade, 7102, 22, color=mix(BONE, AMBER, 0.3),
                   alpha=(16, 52), length=(2, 9), width=(0.3, 0.5))
    p.scratches_in(handle, 7103, 8, color=mix(BONE, AMBER, 0.3),
                   alpha=(16, 46), length=(2, 7), width=(0.28, 0.42))
    p.speckle(guard, 7104, 14, mix(TEAL, MOSS, 0.4), alpha=(14, 42), radius=(0.4, 1.0))
    p.edge_specks(blade, 7105, 8, INK, (30, 100), (0.4, 1.1))
    p.edge_specks(handle, 7106, 5, INK, (30, 95), (0.4, 1.0))

    return p.finish(contour=2, rim_strength=150,
                    rim_color=mix(AMBER, CANDLE, 0.22), scratches=14, edge_wear=10)


# ============================================================================
# 2. weapon_hammer — молоток Подмастерья (64×192)
# ============================================================================


def make_weapon_hammer():
    p = Paint((64, 192), seed=7201)

    # --- деревянная рукоять от пятки до бойка ------------------------------
    handle = p.mask_ribbon([(32, 188), (32, 172), (32, 150), (32, 126), (32, 100),
                            (32, 76), (32, 56)],
                           [12.0, 12.4, 11.4, 10.8, 9.8, 9.2, 8.8])
    p.paint(handle, mix(A.WOOD, INK, 0.12))
    p.hshade(handle, WOOD)
    grain_lines(p, handle, 7202, count=7, color=mix(INK, WINE, 0.4), alpha=(18, 50))
    # пятка
    pom = p.mask_ellipse(32, 186.0, 6.2, 5.0)
    p.paint(pom, mix(GOLD, INK, 0.42))
    p.hshade(pom, BRASS_DARK)
    p.line([(26.4, 190.6), (37.6, 190.6)], mix(INK, GOLD, 0.3), 1.1, 220)
    # кожаная обмотка рукояти
    grip = round_rect(p, 26.4, 130.0, 37.6, 168.0, 2.4)
    p.paint(grip, mix(LEATHER[2][1], INK, 0.14))
    p.hshade(grip, LEATHER)
    wrap(p, 27.0, 133, 37.0, 165, n=5, color=mix(WINE, INK, 0.45),
         hi=mix(AMBER, GOLD, 0.22))
    p.inner_rim(grip, mix(AMBER, GOLD, 0.28), 80, 0.5)
    # латунная феруля
    collar(p, 24.6, 168.0, 39.4, 176.0, BRASS, 1.8)
    # кожух клина у головы
    collar(p, 24.0, 56.0, 40.0, 64.0, BRASS_DARK, 1.6)

    # --- железная голова: боёк слева, перечный носок справа ----------------
    head = p.mask_capsule([(20, 40), (44, 40)], 34.0)
    head = p.union(head, p.mask_ellipse(15.0, 40.0, 8.0, 17.0))
    head = p.union(head, p.mask_poly([(44, 25), (56, 30), (58, 35), (58, 45),
                                      (56, 50), (44, 55)]))
    head = p.bite(head, 7203, count=4, radius=(0.6, 1.4))
    p.paint(head, mix(SLATE, INK, 0.52))
    p.hshade(head, IRON)
    p.inner_rim(head, mix(AMBER, CANDLE, 0.28), 120, 0.8)
    # закалка/окалина: пятна и потёртости
    for i in range(10):
        rng = random.Random(7204 + i)
        x = rng.uniform(12, 54)
        y = rng.uniform(28, 54)
        p.ellipse(x, y, rng.uniform(0.8, 2.2), rng.uniform(0.6, 1.4),
                  mix(SLATE, BONE, 0.3), alpha=rng.randint(14, 40))
    # бойковая грань слева
    face = p.mask_ellipse(14.5, 40.0, 6.4, 16.6)
    p.paint(face, mix(SLATE, BONE, 0.24))
    p.hshade(face, STEEL)
    p.inner_rim(face, mix(CANDLE, AMBER, 0.3), 120, 0.55)
    # перечный носок справа
    p.line([(46, 28), (56, 32)], mix(SLATE, BONE, 0.45), 0.5, 150)
    p.line([(46, 52), (56, 48)], mix(INK, SLATE, 0.4), 0.5, 150)
    # литая марка-шестерёнка на щеке головы
    p.ellipse(31, 40, 5.2, 5.2, mix(SLATE, INK, 0.25))
    for i in range(8):
        a = math.tau * i / 8
        p.ellipse(31 + math.cos(a) * 5.6, 40 + math.sin(a) * 5.6, 1.1, 1.1,
                  mix(SLATE, BONE, 0.28), alpha=210)
    p.ellipse(31, 40, 2.0, 2.0, mix(SLATE, INK, 0.4))
    # клин в проушине
    p.poly([(29.0, 20), (35.0, 20), (34.0, 27), (30.0, 27)], mix(BRASS[2][1], INK, 0.2))
    p.line([(29.5, 21), (34.5, 21)], mix(CANDLE, AMBER, 0.35), 0.5, 190)
    # следы ковки
    p.line([(22, 30), (28, 32), (33, 30)], mix(INK, SLATE, 0.3), 0.4, 130)
    p.line([(40, 48), (44, 46)], mix(INK, SLATE, 0.35), 0.4, 120)

    # --- износ -------------------------------------------------------------
    p.scratches_in(head, 7205, 20, color=mix(BONE, AMBER, 0.28),
                   alpha=(14, 46), length=(2, 8), width=(0.3, 0.5))
    p.scratches_in(handle, 7206, 12, color=mix(BONE, AMBER, 0.3),
                   alpha=(14, 44), length=(2, 8), width=(0.28, 0.45))
    p.edge_specks(head, 7207, 10, INK, (40, 120), (0.5, 1.3))
    p.edge_specks(handle, 7208, 6, INK, (30, 95), (0.4, 1.0))
    # трещинка на рукояти
    p.line([(35, 82), (37, 92), (34, 102)], mix(INK, WINE, 0.3), 0.5, 180)

    return p.finish(contour=2, rim_strength=150,
                    rim_color=mix(AMBER, CANDLE, 0.22), scratches=13, edge_wear=11)


# ============================================================================
# 3. weapon_scissors — ножницы-клешня (64×256)
# ============================================================================


def make_weapon_scissors():
    p = Paint((64, 256), seed=7301)

    # --- рукоять-обмотка у пивота -----------------------------------------
    grip = round_rect(p, 25.6, 224.0, 38.4, 256.0, 2.8)
    p.paint(grip, mix(LEATHER[2][1], INK, 0.12))
    p.hshade(grip, LEATHER)
    wrap(p, 26.4, 227, 37.6, 253, n=6, color=mix(WINE, INK, 0.42),
         hi=mix(AMBER, GOLD, 0.22))
    p.inner_rim(grip, mix(AMBER, GOLD, 0.28), 80, 0.5)
    p.line([(28.0, 254.0), (36.0, 254.0)], mix(INK, GOLD, 0.25), 0.8, 200)
    collar(p, 23.4, 214.0, 40.6, 223.0, BRASS, 1.8)
    rivet(p, 32, 219, 1.4)

    # --- два кольца-ручки (пальцевые кольца) -------------------------------
    for cx, cy, rx, ry, ang in ((15.0, 208.0, 9.6, 16.0, -0.18),
                                (49.0, 208.0, 9.6, 16.0, 0.18)):
        outer = p.mask_ellipse(cx, cy, rx, ry, rot=ang)
        inner = p.mask_ellipse(cx, cy, rx - 3.2, ry - 3.2, rot=ang)
        ring = p.subtract(outer, inner)
        p.paint(ring, mix(GOLD, INK, 0.42))
        p.hshade(ring, BRASS_DARK)
        p.inner_rim(ring, mix(CANDLE, AMBER, 0.28), 90, 0.45)
        p.edge_specks(ring, 7302 + int(cx), 5, INK, (30, 95), (0.4, 1.0))
        # шишечка-наконечник на кольце снизу
        p.ellipse(cx + (1 if cx < 32 else -1), cy + ry - 0.5, 2.6, 2.6,
                  mix(BRASS[2][1], INK, 0.25))
        p.ellipse(cx - 0.6, cy + ry - 1.2, 0.9, 0.9, mix(CANDLE, AMBER, 0.4), alpha=220)

    # --- перекрещенные ветви от колец к винту ------------------------------
    tang_l = [(11.0, 196.0), (18.0, 186.0), (27.0, 178.0)]
    tang_r = [(53.0, 196.0), (46.0, 186.0), (37.0, 178.0)]
    for pts, seed in ((tang_l, 7303), (tang_r, 7304)):
        t = p.mask_ribbon(pts, [8.6, 7.6, 6.8])
        p.paint(t, mix(GOLD, INK, 0.38))
        p.hshade(t, BRASS_DARK)
        p.inner_rim(t, mix(AMBER, GOLD, 0.3), 90, 0.4)
        p.line([(pts[0][0] + 0.6, pts[0][1]), (pts[-1][0] + 0.8, pts[-1][1] - 1)],
               mix(AMBER, CANDLE, 0.3), 0.35, 150)
        p.scratches_in(t, seed, 5, color=mix(BONE, AMBER, 0.3), alpha=(14, 40),
                       length=(2, 6), width=(0.25, 0.45))

    # --- два клинка, раскрытых в V ----------------------------------------
    # левый клинок: от винта к левому верхнему острию
    left_pts = [(29.0, 176.0), (24.0, 120.0), (19.0, 64.0), (15.0, 20.0),
                (13.0, 8.0), (17.0, 22.0), (25.0, 66.0), (30.0, 122.0),
                (33.0, 172.0)]
    left = p.mask_poly(left_pts)
    right_pts = [(35.0, 176.0), (40.0, 120.0), (45.0, 64.0), (49.0, 22.0),
                 (51.0, 8.0), (47.0, 22.0), (39.0, 66.0), (34.0, 122.0),
                 (31.0, 172.0)]
    right = p.mask_poly(right_pts)
    # зазубрина-коготок у правого острия
    right = p.subtract(right, p.mask_ellipse(48.2, 18.0, 2.2, 2.6))
    for blade, seed in ((left, 7305), (right, 7306)):
        p.paint(blade, mix(STEEL[2][1], INK, 0.05))
        p.hshade(blade, STEEL)
        p.inner_rim(blade, mix(CANDLE, PORCELAIN, 0.30), 150, 0.55)
        p.scratches_in(blade, seed, 14, color=mix(BONE, AMBER, 0.3),
                       alpha=(16, 50), length=(2, 10), width=(0.28, 0.5),
                       angle=1.35)
    # внутренние режущие кромки (тёмные фаски)
    p.line([(30.6, 168.0), (26.0, 118.0), (21.0, 64.0), (15.4, 22.0)],
           mix(INK, SLATE, 0.25), 0.8, 200)
    p.line([(33.4, 168.0), (38.0, 118.0), (43.0, 64.0), (48.6, 22.0)],
           mix(INK, SLATE, 0.25), 0.8, 200)
    # световые блики по внешним кромкам
    p.line([(30.2, 174.0), (25.2, 120.0), (20.2, 64.0), (15.0, 12.0)],
           mix(CANDLE, PORCELAIN, 0.35), 0.45, 150)
    p.line([(33.8, 174.0), (38.8, 120.0), (43.8, 64.0), (49.0, 12.0)],
           mix(CANDLE, PORCELAIN, 0.35), 0.45, 150)
    # зубчики у основания клинков (клешня)
    for i, yy in enumerate((160.0, 150.0)):
        p.poly([(29.0 - i, yy), (25.0 - i, yy + 2.0), (29.2 - i, yy + 4.0)],
               mix(STEEL[4][1], INK, 0.1))
        p.poly([(35.0 + i, yy), (39.0 + i, yy + 2.0), (34.8 + i, yy + 4.0)],
               mix(STEEL[4][1], INK, 0.1))

    # --- винт-ось ----------------------------------------------------------
    screw = p.mask_ellipse(32.0, 176.0, 5.4, 5.4)
    p.paint(screw, mix(GOLD, INK, 0.20))
    p.hshade(screw, BRASS)
    p.inner_rim(screw, mix(CANDLE, AMBER, 0.35), 120, 0.5)
    p.line([(29.0, 173.0), (35.0, 179.0)], mix(INK, GOLD, 0.25), 0.7, 220)
    p.line([(35.0, 173.0), (29.0, 179.0)], mix(INK, GOLD, 0.25), 0.7, 220)
    p.ellipse(32.0, 176.0, 1.5, 1.5, mix(INK, WINE, 0.3))

    # --- износ и следы нити -------------------------------------------------
    for bx, by in ((20.0, 100.0), (44.0, 100.0)):
        p.speckle(p.mask_ellipse(bx, by, 8.0, 8.0), 7310 + int(bx), 6,
                  mix(TEAL, MOSS, 0.4), alpha=(14, 40), radius=(0.4, 1.0))
    p.edge_specks(left, 7311, 8, INK, (40, 120), (0.4, 1.1))
    p.edge_specks(right, 7312, 8, INK, (40, 120), (0.4, 1.1))
    # нить, намотанная на винт (ножницы — тоже кукольный инструмент)
    p.line([(27.0, 178.0), (22.0, 190.0), (24.0, 204.0), (30.0, 212.0)],
           mix(BONE, CANDLE, 0.35), 0.6, 150)
    p.line([(37.0, 178.0), (42.0, 190.0), (40.0, 202.0), (35.0, 210.0)],
           mix(BONE, CANDLE, 0.35), 0.5, 130)

    return p.finish(contour=2, rim_strength=155,
                    rim_color=mix(AMBER, CANDLE, 0.22), scratches=16, edge_wear=10)


# ============================================================================
# Реестр предметов
# ============================================================================

WEAPONS = [
    dict(
        id="weapon_needle",
        make=make_weapon_needle,
        size=(64, 256),
        pivot="blade",
        pivot_name="P.Blade",
        owner="Кукловод/Мастер (boss.puppeteer)",
        owner_id="boss.puppeteer",
        enemy_kind=None,
        costume_id="boss_puppeteer",
        location="workshop",
        weapon_sprite="weapons/weapon_needle",
        features=("Игла-рапира: длинный сужающийся клинок с ушком, латунная "
                  "катушка-гарда с намотанной нитью, кожаная обмотка, нить, "
                  "продетая в ушко. Остриё — игла, гарда — катушка."),
        alternatives="weapon_scissors как «второй инструмент» Мастера (слот щита не нужен).",
    ),
    dict(
        id="weapon_hammer",
        make=make_weapon_hammer,
        size=(64, 192),
        pivot="blade",
        pivot_name="P.Blade",
        owner="Подмастерье мастерской (enemy.apprentice)",
        owner_id=None,
        enemy_kind="Apprentice",
        costume_id="workshop_apprentice",
        location="workshop",
        weapon_sprite="weapons/weapon_hammer",
        features=("Рабочий молоток: деревянная рукоять с кожаной обмоткой, латунная "
                  "феруля, кованая голова (боёк + перечный носок), литая марка-"
                  "шестерёнка, клин в проушине, окалина и потёртости."),
        alternatives="Может использоваться как метательный молоток/инструмент декора.",
    ),
    dict(
        id="weapon_scissors",
        make=make_weapon_scissors,
        size=(64, 256),
        pivot="blade",
        pivot_name="P.Blade",
        owner="Ножницы-клешня (Мастер/кукла-инструмент)",
        owner_id=None,
        enemy_kind="Scissors",
        costume_id="boss_puppeteer",
        location="workshop",
        weapon_sprite="weapons/weapon_scissors",
        features=("Гигантские портновские ножницы-клешня: раскрытые клинки V, "
                  "зазубрина-коготок, винт-ось, латунные пальцевые кольца, "
                  "кожаная рукоять, нить на винте."),
        alternatives="Как оружие второй фазы Мастера или отдельного врага-«Клешни».",
    ),
]

WEAPON_BY_ID = {w["id"]: w for w in WEAPONS}


def build_weapon(item):
    img = item["make"]()
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    return img

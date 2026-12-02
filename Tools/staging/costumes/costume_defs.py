# -*- coding: utf-8 -*-
"""
costume_defs.py — the costume definitions for PUPPETEERS OF THE ABYSS.

Every costume yields the six PuppetRig parts (torso, arm_upper, arm_lower,
leg_upper, leg_lower, foot) on the exact base canvases, plus optionally a
`scarf.png` (trailing cloth) where the silhouette calls for one.

Spec keys:
    id, name_ru, name_en, owner, location
    pal        semantic colours used by the overlays
    mapping    base palette colour -> semantic name / hex (global)
    part_mapping  {part: {base colour -> ...}} per-part overrides
    warp       {part: [(t, k), ...]} horizontal silhouette sculpt (k>1 = wider)
    post       {part: fn(img, pal) -> img} painted overlays
    scarf      fn(pal) -> Image  (optional, only where a trailing cloth fits)
    head       preview head sprite name
    with_scarf preview: draw the scarf layer
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, r"E:\PUPPETEERS OF THE ABYSS\Tools\staging\costumes")

from PIL import Image

import costume_lib as L

INK = L.INK
BASE_DIR_FOR_DEFS = r"E:\PUPPETEERS OF THE ABYSS\Assets\Game\Resources\Art\player"

DEFAULT_PAL = dict(
    coat="#3A4A52", coat_dark="#22303A", trousers="#26303A", vest="#5A2430",
    trim="#C9A45C", trim_dark="#8A6A2E", trim_hi="#FFE3B0", ivory="#EFE6D6",
    leather="#201A16", leather_hi="#332A22", boot="#201A16", boot_hi="#3A2E34",
    sole="#161214", brass="#B08A3E", brass_dark="#6A5024", metal="#3E454E",
    metal_hi="#6A737E", skin="#B08A6A", skin_hi="#C9A582", spot="#3A2A18",
    thread="#6E7F92", wax="#C9C0A8", wax_hi="#FFE3B0", flame="#FFD27A",
    pomp="#6B2B33", pom_hi="#B08A3E", shoe="#6B2B33", shoe_hi="#8A4A50",
    canvas="#6B563F", canvas_hi="#8A7458", rim="#FFD9A0", crack="#E8EDF2",
    crack_hi="#F2F6FA", soot="#0E0C0A", cloth="#5A2430", cloth_hi="#7A3A44", candle="#FFE3B0",
    wine="#4A1622", cuff="#5A2430", belt="#2E1418",
)


# ----------------------------------------------------------------------------
# painting primitives (coordinates are FINAL canvas pixels)
# ----------------------------------------------------------------------------


def btn(lay, x, y, color, hi, r=2.5):
    lay.ellipse(x, y, r, r, color)
    lay.ellipse(x - r * 0.25, y - r * 0.30, r * 0.45, r * 0.36, hi)
    lay.ellipse(x + r * 0.05, y + r * 0.22, r * 0.20, r * 0.20, INK)


def btn_rows(lay, xs, ys, color, hi, r=2.5):
    for x in xs:
        for y in ys:
            btn(lay, x, y, color, hi, r)


def scallop(lay, x0, x1, y, color, n=8, depth=5.0):
    """scalloped lower edge (ruffle)"""
    pts = [(x0, y)]
    for i in range(n + 1):
        t = i / n
        x = x0 + (x1 - x0) * t
        pts.append((x, y + depth * (0.6 + 0.4 * math.cos((t - 0.5) * math.pi * 2) ** 2)))
    pts.append((x1, y))
    lay.poly(pts, color, smooth=True)


def ruffle_strip(lay, x0, x1, y0, y1, color, hi, n=9, edge=None):
    scallop(lay, x0, x1, y1, color, n=n, depth=5.0)
    lay.poly([(x0, y0), (x1, y0), (x1, y1 + 1), (x0, y1 + 1)], color, smooth=False)
    for i in range(1, n):
        t = i / n
        x = x0 + (x1 - x0) * t
        lay.line([(x, y0 + 1.5), (x, y1 + 1.5)], hi, width=0.55)
    if edge is not None:
        lay.line([(x0, y0), (x1, y0)], edge, width=0.9)


def frill(lay, x0, x1, y, color, hi, n=8, r=4.2, arc=2.0, outline=None):
    """row of overlapping scallops - reads as a real frill at small size"""
    for i in range(n):
        t = i / max(1, n - 1)
        x = x0 + (x1 - x0) * t
        yy = y - math.sin(t * math.pi) * arc
        lay.ellipse(x, yy, r * 0.9, r, color,
                    outline=outline if outline is not None else L.mix(color, INK, 0.55),
                    width=0.45)
        lay.ellipse(x - r * 0.25, yy - r * 0.35, r * 0.34, r * 0.3, hi)
    for i in range(n - 1):
        t = (i + 0.5) / max(1, n - 1)
        x = x0 + (x1 - x0) * t
        lay.line([(x, y - r * 0.3), (x, y + r * 0.55)], L.mix(color, INK, 0.35), width=0.4)


def fringe(lay, x0, x1, y, color, count=6, length=9.0, width=1.8, spread=6.0, hi=None):
    for i in range(count):
        t = i / max(1, count - 1)
        x = x0 + (x1 - x0) * t
        off = (t - 0.5) * spread
        lay.line([(x, y), (x + off, y + length)], color, width=width)
        if hi is not None:
            lay.line([(x - width * 0.2, y + 1), (x + off - width * 0.2, y + length - 1)], hi, width=width * 0.35)


def pompom(lay, cx, cy, r, color, hi, spikes=10):
    for i in range(spikes):
        a = math.tau * i / spikes + 0.2
        lay.ellipse(cx + math.cos(a) * r * 0.70, cy + math.sin(a) * r * 0.70,
                    r * 0.36, r * 0.36, color)
    lay.ellipse(cx, cy, r * 0.80, r * 0.80, color)
    lay.ellipse(cx - r * 0.26, cy - r * 0.28, r * 0.42, r * 0.38, hi)
    lay.ellipse(cx - r * 0.05, cy + r * 0.05, r * 0.22, r * 0.22, INK)


def chain_dots(lay, pts, color, hi, gap=4.0, r=1.5):
    dense = L.catmull_rom(pts, samples=14)
    if len(dense) < 2:
        return
    total = sum(math.hypot(dense[i + 1][0] - dense[i][0], dense[i + 1][1] - dense[i][1])
                for i in range(len(dense) - 1))
    n = max(2, int(total / gap))
    cum = []
    run = 0.0
    for i in range(len(dense) - 1):
        d = math.hypot(dense[i + 1][0] - dense[i][0], dense[i + 1][1] - dense[i][1])
        cum.append((run, run + d, dense[i], dense[i + 1]))
        run += d
    for k in range(n + 1):
        want = total * k / n
        for (s0, s1, p0, p1) in cum:
            if s0 <= want <= s1 + 1e-9:
                f = (want - s0) / max(1e-6, s1 - s0)
                x = p0[0] + (p1[0] - p0[0]) * f
                y = p0[1] + (p1[1] - p0[1]) * f
                lay.ellipse(x, y, r, r * 1.15, color)
                lay.ellipse(x - r * 0.25, y - r * 0.3, r * 0.42, r * 0.38, hi)
                break


def key(lay, x, y, angle, color, hi, scale=1.0):
    ca, sa = math.cos(angle), math.sin(angle)
    ln = 13.0 * scale

    def tr(px, py):
        return (x + px * ca - py * sa, y + px * sa + py * ca)

    lay.ellipse(x, y, 2.4 * scale, 2.4 * scale, color)
    lay.ellipse(x, y, 1.1 * scale, 1.1 * scale, (0, 0, 0, 0))
    lay.line([tr(0, 1.6 * scale), tr(0, ln)], color, width=2.2 * scale)
    lay.line([tr(-1.0, ln * 0.66), tr(-4.2, ln * 0.66)], color, width=2.0 * scale)
    lay.line([tr(-1.0, ln * 0.88), tr(-3.2, ln * 0.88)], color, width=2.0 * scale)
    lay.line([tr(-0.5, 1.6 * scale), tr(-0.5, ln)], hi, width=0.6)


def candle(lay, x, y, h, r, wax, wax_dark, flame, wick=INK):
    """melted candle stub standing at (x,y) growing up; returns flame top"""
    lay.poly([(x - r, y), (x - r * 0.8, y - h), (x + r * 0.8, y - h), (x + r, y)],
             wax, smooth=False)
    lay.line([(x + r * 0.55, y - 1), (x + r * 0.55, y - h * 0.98)], wax_dark, width=1.0)
    lay.ellipse(x, y - h, r * 0.82, r * 0.32, wax)
    lay.ellipse(x, y - h, r * 0.5, r * 0.18, L.mix(wax, L.CANDLE, 0.55))
    lay.line([(x, y - h), (x, y - h - 2.0)], wick, width=0.9)
    lay.ellipse(x, y - h - 4.0, r * 0.36, r * 0.70, flame)
    lay.ellipse(x, y - h - 4.6, r * 0.16, r * 0.34, L.CANDLE)
    return y - h - 6


def clipped(img, lay, seed=None, grain=0.02):
    """Composite a layer clipped to the current silhouette (no outline)."""
    layer = lay.image() if isinstance(lay, L.Layer) else lay
    layer = L.clip_to(layer, img)
    if seed is not None:
        layer = L.add_grain(layer, seed, grain=grain)
    return L.over(img, layer)


def paint(img, lay, seed=None, outline=1.15, rim=None, rim_strength=0.4, grain=0.03,
          shade=((255, 244, 214), 40, (0, 0, 0), 52)):
    if shade is not None:
        base = lay.image() if isinstance(lay, L.Layer) else lay
        base = L.shade_layer(base, shade[0], shade[1], shade[2], shade[3])
        lay = base
    return L.compose_overlay(img, lay, seed=seed, outline=outline, rim=rim,
                             rim_strength=rim_strength, grain=grain)


def shade_side(img, x0, x1, y0, y1, color, opacity=0.5):
    lay = L.Layer(img.size)
    lay.rect(x0, y0, x1, y1, (255, 255, 255, 255))
    return clipped(img, L.darkened(lay.image(), color, opacity))


# ----------------------------------------------------------------------------
# palette helpers
# ----------------------------------------------------------------------------


def _spec(**kw):
    return kw


COSTUMES = []


def register(**kw):
    COSTUMES.append(kw)
    return kw


# ============================================================================
# 1. boss_usher — Кристиан-Администратор (Фойе, boss.usher)
# ============================================================================


def usher_torso(img, pal):
    lift = L.Layer(img.size)  # parts drawn behind-ish (flat, no outline)
    top = L.Layer(img.size)

    # ---- long formal tails (wine, gold piping) ----------------------------
    left = [(32, 150), (54, 158), (66, 168), (62, 184), (54, 202), (34, 208),
            (18, 204), (22, 186), (22, 168)]
    right = [(128, 150), (106, 158), (94, 168), (98, 184), (106, 202), (126, 208),
             (142, 204), (138, 186), (138, 168)]
    for pts in (left, right):
        lift.poly(pts, pal["coat_dark"], smooth=True)
        edge = L.catmull_rom(pts, closed=True, samples=8)
        lift.line(edge + [edge[0]], L.mix(pal["trim"], pal["coat_dark"], 0.5), width=1.0)
        lift.line(edge[3:8], pal["trim"], width=0.9)
    lift.line([(80, 176), (78, 208)], pal["trim_dark"], width=0.8)
    lift.line([(66, 170), (70, 206)], L.mix(pal["coat_dark"], L.CANDLE, 0.18), width=0.7)
    lift.line([(94, 170), (90, 206)], L.mix(pal["coat_dark"], L.CANDLE, 0.12), width=0.7)

    # ---- high collar: coat-coloured wings with gold edge ------------------
    for pts, mirror in (([(52, 74), (44, 56), (43, 38), (51, 30), (60, 40), (64, 62)], 1),
                        ([(108, 74), (116, 56), (117, 38), (109, 30), (100, 40), (96, 62)], -1)):
        lift.poly(pts, pal["coat_dark"], smooth=True)
        lift.line(pts[:4], pal["trim"], width=1.0)
        lift.line(pts[4:6], pal["ivory"], width=0.8)

    # ---- ivory cravat (folded stock, tapered) -----------------------------
    lav = [(73, 49), (80, 46), (87, 49), (89, 62), (84, 75), (80, 80),
           (76, 75), (71, 62)]
    top.poly(lav, pal["ivory"], smooth=True)
    top.line([(74, 53), (77, 67), (80, 78)], L.mix(pal["ivory"], pal["trim"], 0.5), width=0.7)
    top.line([(86, 53), (83, 67), (80, 78)], L.mix(pal["ivory"], pal["trim"], 0.5), width=0.7)
    top.ellipse(80, 50, 2.0, 1.6, pal["trim"], outline=INK, width=0.4)

    # ---- double breasted gold buttons ------------------------------------
    btn_rows(top, (66, 94), (86, 102, 118, 134, 148), pal["trim"], pal["trim_hi"], r=2.4)

    # ---- aiguillette on the visible (left) shoulder ----------------------
    chain_dots(top, [(50, 44), (56, 58), (68, 74), (76, 92), (78, 104)],
               pal["trim"], pal["trim_hi"], gap=3.4)
    top.ellipse(78, 107, 1.8, 2.4, pal["trim"])
    top.ellipse(78, 110, 1.4, 1.2, pal["trim_hi"])

    # ---- hand bell hanging from the belt (Christian's signature) ---------
    bx, by = 101, 166
    top.line([(bx, by), (bx, by + 4)], pal["trim_dark"], width=1.0)
    top.poly([(bx - 5.4, by + 12), (bx - 3.4, by + 4.6), (bx + 3.4, by + 4.6),
              (bx + 5.4, by + 12)], pal["brass"], smooth=True)
    top.ellipse(bx, by + 12.4, 5.2, 1.6, pal["brass_dark"])
    top.ellipse(bx, by + 13.0, 0.9, 0.9, pal["trim_hi"])
    top.ellipse(bx - 1.4, by + 8.0, 1.0, 1.7, pal["trim_hi"])

    # ---- belt: black leather, brass buckle -------------------------------
    belt = [(34, 156), (80, 152), (126, 156), (123, 169), (80, 165), (37, 169)]
    top.poly(belt, pal["leather"], smooth=True)
    top.line([(36, 157), (80, 153), (124, 157)], pal["trim"], width=0.7)
    top.poly([(72, 155), (88, 155), (88, 168), (72, 168)], (0, 0, 0, 0),
             outline=pal["trim"], width=1.3)
    top.line([(80, 154), (80, 169)], pal["trim_hi"], width=0.8)

    img = paint(img, lift, seed=101, outline=1.3, rim=pal["rim"], rim_strength=0.35)
    img = paint(img, top, seed=111, outline=1.15, rim=pal["rim"], rim_strength=0.4)
    return img


def usher_arm_upper(img, pal):
    lay = L.Layer(img.size)
    # epaulette: rounded pad over the shoulder ball + gold fringe
    cap = [(7, 20), (9, 10), (17, 3), (32, 1), (47, 3), (55, 10), (57, 20),
           (50, 24), (42, 21), (32, 23), (22, 21), (14, 24)]
    lay.poly(cap, pal["coat"], smooth=True)
    lay.line([(9, 18), (17, 23), (32, 25), (47, 23), (55, 18)], pal["trim"], width=1.0)
    lay.line([(10, 12), (18, 6), (32, 4), (46, 6), (54, 12)],
             L.mix(pal["coat"], pal["trim"], 0.35), width=0.8)
    fringe(lay, 10, 54, 21, pal["trim"], count=8, length=9.0, width=1.5, spread=5.0,
           hi=pal["trim_hi"])
    # braid at the elbow band
    lay.line([(15, 108), (49, 106)], pal["trim"], width=1.1)
    lay.line([(15, 113), (49, 111)], pal["trim_dark"], width=0.7)
    return paint(img, lay, seed=102, outline=1.1, rim=pal["rim"], rim_strength=0.4)


def usher_arm_lower(img, pal):
    lay = L.Layer(img.size)
    # gold cuff ring at the sleeve end (kept inside the silhouette)
    lay.line([(15, 40), (42, 38.6)], pal["trim"], width=1.2)
    lay.line([(15, 43.5), (42, 42.1)], pal["trim_dark"], width=0.6)
    btn(lay, 19, 47.5, pal["trim"], pal["trim_hi"], r=1.6)
    # glove seams
    lay.line([(16, 76), (15, 94), (19, 103)], L.mix(pal["ivory"], pal["coat"], 0.3), width=0.6)
    lay.line([(38, 78), (39, 94), (36, 102)], L.mix(pal["ivory"], pal["coat"], 0.3), width=0.6)
    # cufflink
    lay.ellipse(28, 44, 1.6, 1.3, pal["trim"])
    return paint(img, lay, seed=103, outline=1.0)


def usher_leg_upper(img, pal):
    lay = L.Layer(img.size)
    # gold side stripe (кант) inside the trouser silhouette
    lay.line([(47, 34), (45, 62), (43, 100), (44, 130)], pal["trim"], width=1.2)
    lay.line([(44, 36), (42, 62), (40, 100)], pal["trim_dark"], width=0.6)
    # front crease
    lay.line([(26, 36), (24, 74), (26, 118)], L.mix(pal["trousers"], INK, 0.30), width=0.7)
    return clipped(img, lay, seed=104)


def usher_leg_lower(img, pal):
    lay = L.Layer(img.size)
    # tall black boot shaft (knee to ankle), slightly tapered
    boot = [(11, 36), (50, 34), (54, 60), (55, 96), (54, 116), (52, 128),
            (10, 128), (8, 116), (9, 96), (10, 60)]
    lay.poly(boot, pal["leather"], smooth=True)
    # cuff fold at the top
    lay.poly([(9, 32), (50, 30), (53, 41), (49, 46), (11, 47)], pal["leather_hi"], smooth=True)
    lay.line([(11, 32), (50, 30)], pal["trim"], width=1.0)
    lay.line([(12, 34.5), (49, 32.5)], L.mix(pal["leather_hi"], INK, 0.4), width=0.6)
    # buckle strap
    lay.poly([(10, 60), (54, 59), (54, 67), (10, 68)], pal["leather_hi"], smooth=False)
    lay.poly([(27, 58), (37, 58), (37, 68), (27, 68)], (0, 0, 0, 0),
             outline=pal["trim"], width=1.2)
    # seams and shine
    lay.line([(20, 72), (19, 122)], L.mix(pal["leather"], INK, 0.4), width=0.7)
    lay.line([(43, 74), (46, 112)], L.mix(pal["leather"], L.CANDLE, 0.30), width=1.1)
    lay.line([(12, 76), (14, 110)], L.mix(pal["leather"], L.CANDLE, 0.16), width=0.7)
    # sole welt
    lay.line([(9, 126), (52, 126)], L.mix(pal["leather"], INK, 0.55), width=1.4)
    return paint(img, lay, seed=105, outline=1.1, rim=pal["rim"], rim_strength=0.35,
                 shade=((255, 240, 208), 36, (0, 0, 0), 70))


def usher_foot(img, pal):
    lay = L.Layer(img.size)
    # pointed toe cap extension to the right
    toe = [(52, 20), (68, 17), (72, 23), (68, 31), (54, 35)]
    lay.poly(toe, pal["leather"], smooth=True)
    lay.line([(54, 24), (68, 22)], L.mix(pal["leather"], L.CANDLE, 0.4), width=0.8)
    # ankle cuff (spat top)
    lay.poly([(15, 0), (39, 0), (41, 13), (37, 17), (14, 17)], pal["leather"], smooth=True)
    lay.line([(15, 1.5), (39, 1.5)], pal["trim"], width=0.9)
    # gold buckle strap over the instep
    lay.poly([(22, 15), (36, 14), (37, 24), (23, 25)], pal["leather_hi"], smooth=False)
    lay.poly([(27, 16), (33, 15.6), (34, 23.4), (28, 23.8)], (0, 0, 0, 0),
             outline=pal["trim"], width=1.0)
    # polished toecap + welt sole
    lay.line([(46, 29), (60, 26), (68, 24)], L.mix(pal["leather"], L.CANDLE, 0.45), width=1.0)
    lay.line([(9, 35), (30, 34), (52, 32)], L.mix(pal["leather"], INK, 0.45), width=1.1)
    return paint(img, lay, seed=106, outline=1.1, rim=pal["rim"], rim_strength=0.4)


register(
    id="boss_usher",
    name_ru="Кристиан-Администратор",
    name_en="Christian the Administrator",
    owner="boss",
    location="foyer",
    head="head_boss.png",
    pal=dict(
        coat="#5A1A26", coat_dark="#3A0F18", trousers="#2C2026",
        trim="#C9A45C", trim_dark="#8A6A2E", trim_hi="#FFE3B0",
        ivory="#EFE6D6", leather="#201A16", leather_hi="#332A22",
        brass="#B08A3E", brass_dark="#6A5024", rim="#FFD9A0",
    ),
    mapping=dict(
        ink="ink", deep="coat_dark", slate="coat", teal="#6E2430", moss="#5E4A28",
        wine="trim", ember="#B08A3E", amber="trim", candle="trim_hi",
        bone="ivory", porcelain="#F6EFE2", gold="trim_dark",
    ),
    part_mapping=dict(
        arm_upper=dict(wine="trim", bone="ivory", porcelain="#F6EFE2"),
        arm_lower=dict(wine="coat", bone="ivory", porcelain="#F6EFE2", moss="trim",
                       gold="trim"),
        leg_upper=dict(slate="trousers", teal="#33262C", wine="leather",
                       moss="#3A2A2E", bone="#DED2BC", porcelain="#E8DEC8",
                       gold="trim_dark", ember="#8A6A2E", amber="trim"),
        leg_lower=dict(slate="trousers", teal="#33262C", wine="leather",
                       moss="#3A2A2E", bone="#DED2BC", porcelain="#E8DEC8",
                       gold="trim_dark", ember="#8A6A2E", amber="trim"),
        foot=dict(slate="leather", teal="leather_hi", wine="leather",
                  moss="leather", deep="leather", bone="ivory",
                  porcelain="#F0E6D2", gold="trim_dark", ember="#8A6A2E",
                  amber="trim", candle="trim_hi"),
    ),
    warp=dict(
        torso=[(0.0, 1.0), (0.16, 1.05), (0.30, 1.11), (0.55, 0.97), (0.85, 1.0), (1.0, 1.02)],
        arm_upper=[(0.0, 1.12), (0.20, 1.06), (0.75, 0.96), (1.0, 0.98)],
        arm_lower=[(0.0, 1.0), (0.55, 1.02), (1.0, 1.10)],
        leg_upper=[(0.0, 1.0), (0.35, 0.99), (0.75, 0.93), (1.0, 0.91)],
    ),
    post=dict(torso=usher_torso, arm_upper=usher_arm_upper, arm_lower=usher_arm_lower,
              leg_upper=usher_leg_upper, leg_lower=usher_leg_lower, foot=usher_foot),
    with_scarf=False,
    silhouette=("Винный парадный сюртук с длинными фалдами и золотым кантом, высокий "
                "воротник-крылья, эполеты с золотой бахромой, белые перчатки, двойной ряд "
                "золотых пуговиц, аксельбант, ручной колокольчик на поясе; тёмные брюки с "
                "кантом, высокие сапоги и остроносые туфли с пряжкой. Силуэт шире и выше "
                "базового за счёт эполет, воротника и фалд."),
    costume_id="boss_usher",
)

# ============================================================================
# shared style libraries (patterns, feet, legs, arms)
# ============================================================================


def stripes_pass(img, colors, widths, slant=0.0, region=None, opacity=0.92):
    lay = L.pattern_vstripes(img.size, colors, widths, slant=slant)
    if region is not None:
        lay = L.alpha_mul(lay, region)
    a = lay.getchannel("A").point(lambda v: int(v * opacity))
    lay.putalpha(a)
    return L.over(img, L.clip_to(lay, img))


def dots_pass(img, colors, spacing=11.0, radius=3.0, region=None, opacity=0.9):
    lay = L.pattern_dots(img.size, colors, spacing=spacing, radius=radius)
    if region is not None:
        lay = L.alpha_mul(lay, region)
    a = lay.getchannel("A").point(lambda v: int(v * opacity))
    lay.putalpha(a)
    return L.over(img, L.clip_to(lay, img))


def checks_pass(img, colors, cell=10.0, region=None, opacity=0.55):
    lay = L.pattern_checks(img.size, colors, cell=cell)
    if region is not None:
        lay = L.alpha_mul(lay, region)
    a = lay.getchannel("A").point(lambda v: int(v * opacity))
    lay.putalpha(a)
    return L.over(img, L.clip_to(lay, img))


def leopard_pass(img, pal, seed, count=22, scale=1.0, region=None, opacity=0.95):
    lay = L.pattern_rosettes(img.size, None, pal["spot"], seed, count=count, scale=scale)
    if region is not None:
        lay = L.alpha_mul(lay, region)
    a = lay.getchannel("A").point(lambda v: int(v * opacity))
    lay.putalpha(a)
    return L.over(img, L.clip_to(lay, img))


def region_poly(img, polys):
    lay = L.Layer(img.size)
    for p in polys:
        lay.poly(p, (255, 255, 255, 255), smooth=True)
    return lay.image()


def cracks(img, pal, seed, branches, color=None, width=0.9, pale=False):
    rng = __import__("random").Random(seed)
    lay = L.Layer(img.size)
    color = color or pal.get("crack", pal.get("ink", L.INK))
    for (x, y, ang, ln) in branches:
        pts = [(x, y)]
        cx, cy = x, y
        for i in range(4):
            ang += rng.uniform(-0.55, 0.55)
            cx += math.cos(ang) * ln / 4.0
            cy += math.sin(ang) * ln / 4.0
            pts.append((cx, cy))
        lay.line(pts, color, width=width)
        if rng.random() < 0.8:
            bx, by = pts[2]
            ang2 = ang + rng.choice((-1, 1)) * rng.uniform(0.5, 1.1)
            lay.line([(bx, by), (bx + math.cos(ang2) * ln * 0.4, by + math.sin(ang2) * ln * 0.4)],
                     color, width=width * 0.7)
        if pale:
            lay.line([(p[0] + 0.7, p[1] + 0.6) for p in pts], pal.get("crack_hi", "#F2F6FA"),
                     width=width * 0.35)
    return clipped(img, lay)


def wax_drips(lay, x0, x1, y, color, hi_color, count=5, seed=1, lo=5.0, hi_ln=15.0):
    rng = __import__("random").Random(seed)
    for i in range(count):
        x = x0 + (x1 - x0) * (i + 0.5) / count + rng.uniform(-2.0, 2.0)
        ln = rng.uniform(lo, hi_ln)
        w = rng.uniform(2.4, 4.0)
        drift = rng.uniform(-2.2, 2.2)
        pts = [(x, y - 2), (x + drift * 0.5, y + ln * 0.68), (x + drift, y + ln)]
        lay.line(pts, L.mix(color, INK, 0.55), width=w + 1.3)
        lay.line(pts, color, width=w)
        lay.ellipse(x + drift, y + ln, w * 0.78, w * 0.9, color)
        lay.ellipse(x + drift, y + ln, w * 0.48, w * 0.58, L.mix(color, hi_color, 0.45))
        lay.line([(x - w * 0.15, y - 1), (x + drift * 0.5 - w * 0.15, y + ln * 0.55)],
                 hi_color, width=0.7)


def tatter_threads(lay, x0, x1, y, color, count=7, lo=5.0, hi_ln=16.0, seed=3, width=0.7):
    rng = __import__("random").Random(seed)
    for i in range(count):
        x = x0 + (x1 - x0) * (i + 0.5) / count + rng.uniform(-1.5, 1.5)
        ln = rng.uniform(lo, hi_ln)
        lay.line([(x, y), (x + rng.uniform(-2.5, 2.5), y + ln)],
                 L.rgba(color, rng.randint(90, 190)), width=width)


# ---------------------------------------------------------------- feet styles


def foot_style(img, pal, style, seed=900):
    W, H = img.size
    lay = L.Layer((W, H))
    a = pal
    if style == "formal":
        toe = [(52, 20), (67, 17), (72, 23), (68, 31), (54, 35)]
        lay.poly(toe, a["boot"], smooth=True)
        lay.line([(54, 24), (67, 22)], L.mix(a["boot"], L.CANDLE, 0.4), width=0.8)
        lay.poly([(14, 0), (39, 0), (41, 13), (37, 17), (13, 17)], a["boot"], smooth=True)
        lay.line([(15, 1.5), (38, 1.5)], a["trim"], width=0.9)
        lay.poly([(22, 15), (36, 14), (37, 24), (23, 25)], a["boot_hi"], smooth=False)
        lay.poly([(27, 16), (33, 15.6), (34, 23.4), (28, 23.8)], (0, 0, 0, 0),
                 outline=a["trim"], width=1.0)
        lay.line([(46, 29), (60, 26), (68, 24)], L.mix(a["boot"], L.CANDLE, 0.45), width=1.0)
        lay.line([(9, 35), (30, 34), (52, 32)], L.mix(a["boot"], INK, 0.45), width=1.1)
    elif style == "slim":
        # pointy opera shoe: slim mask + long thin toe
        mask = L.Layer((W, H))
        mask.poly([(8, 12), (20, 8), (34, 9), (50, 15), (72, 23), (71, 29),
                   (58, 31), (40, 34), (24, 36), (10, 33), (6, 24)], (255, 255, 255, 255),
                  smooth=True)
        img = L.alpha_mul(img, mask.image())
        lay.poly([(44, 20), (66, 21), (72, 25), (64, 29), (46, 30)], a["boot"], smooth=True)
        lay.line([(20, 4), (36, 4.5)], a["trim"], width=0.8)
        lay.line([(50, 26), (66, 25.5)], L.mix(a["boot"], L.CANDLE, 0.5), width=0.7)
        lay.line([(12, 31), (34, 30), (54, 28)], L.mix(a["boot"], INK, 0.5), width=1.0)
    elif style == "big":
        # huge floppy clown shoe: fills the canvas width but keeps the ankle readable
        body = [(3, 17), (11, 13), (26, 11), (46, 13), (62, 16), (70, 21),
                (71, 26), (65, 30), (52, 32), (34, 33), (16, 31), (5, 29), (1, 25)]
        lay.poly(body, a["shoe"], smooth=True)
        sole = [(1, 27), (18, 31), (40, 32), (60, 30), (71, 26), (71, 30),
                (58, 34), (36, 35), (14, 34), (2, 33)]
        lay.poly(sole, a["sole"], smooth=True)
        lay.line([(3, 29), (30, 31), (56, 32), (70, 28)], L.mix(a["sole"], L.CANDLE, 0.3), width=0.9)
        # toe cap band + pompom
        lay.poly([(44, 15), (58, 17), (69, 21), (67, 25), (52, 24), (42, 21)], a["shoe_hi"], smooth=True)
        pompom(lay, 61, 19, 5.2, a["pomp"], a["pom_hi"])
        lay.poly([(13, 4), (31, 4), (33, 15), (11, 15)], a["shoe"], smooth=True)
        lay.line([(13, 5.5), (30, 5.5)], a["trim"], width=1.0)
    elif style == "work":
        lay.poly([(8, 0), (36, 0), (38, 16), (34, 20), (7, 20)], a["boot"], smooth=True)
        lay.line([(9, 1.5), (35, 1.5)], a["boot_hi"], width=1.1)
        lay.line([(10, 17), (36, 17)], a["trim"], width=0.8)
        # thick sole
        lay.poly([(4, 30), (20, 33), (44, 34), (64, 32), (71, 28), (70, 34),
                  (54, 38), (28, 38), (8, 36)], a["sole"], smooth=False)
        lay.line([(6, 33), (30, 36), (56, 35), (69, 31)], L.mix(a["sole"], L.CANDLE, 0.25), width=1.0)
        # toe cap and laces
        lay.poly([(48, 18), (64, 20), (70, 25), (62, 30), (48, 28)], a["boot_hi"], smooth=True)
        for i in range(3):
            lay.line([(30 + i * 4, 8), (36 + i * 4, 12)], a["boot_hi"], width=1.0)
        lay.line([(24, 6), (30, 12)], a["boot_hi"], width=1.0)
        lay.line([(24, 12), (30, 6)], a["boot_hi"], width=1.0)
        lay.line([(10, 24), (34, 25), (52, 24)], L.mix(a["boot"], INK, 0.4), width=0.8)
    elif style == "sabaton":
        # layered steel plates over the foot: ankle, instep, long toe
        lay.poly([(14, 2), (36, 2), (40, 18), (34, 26), (14, 24), (10, 14)], a["metal"],
                 smooth=True)
        lay.poly([(16, 4), (34, 4), (36, 14), (16, 16)], a["metal_hi"], smooth=True)
        lay.poly([(28, 16), (56, 18), (60, 28), (50, 32), (28, 28)], a["metal"], smooth=True)
        lay.poly([(30, 18), (54, 20), (56, 26), (30, 25)], a["metal_hi"], smooth=True)
        lay.poly([(48, 20), (68, 22), (72, 27), (66, 32), (54, 31), (48, 28)], a["metal"],
                 smooth=True)
        lay.line([(50, 23), (68, 25)], L.mix(a["metal"], L.CANDLE, 0.5), width=0.9)
        lay.line([(8, 26), (28, 32), (50, 31), (68, 28)], L.mix(a["metal"], INK, 0.55), width=1.4)
        lay.line([(9, 28), (30, 33), (52, 32)], L.mix(a["metal"], L.CANDLE, 0.35), width=0.6)
        for (rx, ry) in ((18, 8), (30, 8), (34, 20), (46, 22), (58, 26)):
            lay.ellipse(rx, ry, 1.1, 1.1, L.CANDLE)
    elif style == "bare":
        # bare foot: skin (base already re-mapped), toes + ankle bone shading
        img = L.warp_rows(img, 0.35 * W,
                          [(0.0, 0.96), (0.45, 1.0), (1.0, 1.08)])
        lay.line([(10, 28), (30, 32), (52, 31)], L.mix(a["skin"], INK, 0.35), width=0.9)
        toes = [(54, 32), (58, 32), (61.6, 31), (65, 30), (68, 29)]
        for i, (tx, ty) in enumerate(toes):
            r = 2.1 - i * 0.15
            lay.ellipse(tx, ty, r, r * 0.9, a["skin"])
            lay.ellipse(tx, ty - r * 0.4, r * 0.5, r * 0.35, a["skin_hi"])
        lay.line([(18, 14), (26, 18), (24, 22)], L.mix(a["skin"], INK, 0.30), width=0.7)
        lay.line([(8, 22), (16, 26)], L.mix(a["skin"], INK, 0.30), width=0.7)
    elif style == "wraith":
        mask = L.Layer((W, H))
        mask.poly([(10, 20), (28, 16), (46, 20), (60, 22), (72, 25), (70, 30),
                   (54, 33), (34, 35), (14, 34), (4, 30)], (255, 255, 255, 255), smooth=True)
        mask.poly([(13, 0), (40, 0), (42, 22), (12, 22)], (255, 255, 255, 255), smooth=False)
        img = L.alpha_mul(img, mask.image())
        lay.poly([(58, 22), (72, 24), (71, 28), (60, 30)], a["boot"], smooth=True)
        tatter_threads(lay, 8, 56, 31, a["thread"], count=6, lo=3.0, hi_ln=9.0, seed=7, width=0.6)
    elif style == "melt":
        lay.poly([(10, 0), (36, 0), (38, 14), (8, 14)], a["boot"], smooth=True)
        lay.line([(11, 1.5), (35, 1.5)], a["metal_hi"], width=1.0)
        wax_drips(lay, 10, 54, 26, a["wax"], a["wax_hi"], count=5, seed=9, lo=4.0, hi_ln=10.0)
        lay.line([(8, 32), (36, 34), (62, 32)], L.mix(a["boot"], INK, 0.5), width=1.4)
        lay.poly([(52, 22), (70, 22), (72, 27), (62, 31), (50, 30)], a["boot"], smooth=True)
    elif style == "curl":
        # pointed shoe with an upturned bell tip
        lay.poly([(50, 18), (66, 18), (72, 12), (70, 6), (64, 10), (54, 14)],
                 a["boot"], smooth=True)
        lay.line([(52, 20), (66, 19)], a["boot_hi"], width=0.8)
        lay.ellipse(69, 7, 1.8, 1.8, a["trim"], outline=INK, width=0.4)
        lay.line([(12, 2), (34, 2)], a["trim"], width=0.9)
        lay.line([(8, 33), (30, 34), (52, 32)], L.mix(a["boot"], INK, 0.45), width=1.1)
    elif style == "polish":
        # base shoe, only cleaned seams (player / mirror)
        lay.line([(30, 12), (34, 28)], L.mix(a["boot_hi"], a["boot"], 0.4), width=0.7)
        lay.line([(14, 30), (34, 31), (54, 29)], L.mix(a["boot"], INK, 0.3), width=0.6)
    return paint(img, lay, seed=seed, outline=1.1, rim=pal.get("rim"), rim_strength=0.4,
                 shade=((255, 240, 210), 30, (0, 0, 0), 46))


# ---------------------------------------------------------------- leg styles


def leg_style(img, pal, style, seed=800, top=36):
    W, H = img.size
    lay = L.Layer((W, H))
    a = pal
    if style == "boot":
        boot = [(11, top), (50, top - 2), (54, top + 26), (55, 96), (54, 116), (52, 128),
                (10, 128), (8, 116), (9, 96), (10, top + 26)]
        lay.poly(boot, a["boot"], smooth=True)
        lay.poly([(9, top - 4), (50, top - 6), (53, top + 5), (49, top + 10), (11, top + 11)],
                 a["boot_hi"], smooth=True)
        lay.line([(11, top - 4), (50, top - 6)], a["trim"], width=1.0)
        lay.line([(12, top - 1.5), (49, top - 3.5)], L.mix(a["boot_hi"], INK, 0.4), width=0.6)
        my = (top + 64) // 2
        lay.poly([(10, my), (54, my - 1), (54, my + 7), (10, my + 8)], a["boot_hi"], smooth=False)
        lay.poly([(27, my - 2), (37, my - 2), (37, my + 8), (27, my + 8)], (0, 0, 0, 0),
                 outline=a["trim"], width=1.2)
        lay.line([(20, my + 12), (19, 122)], L.mix(a["boot"], INK, 0.4), width=0.7)
        lay.line([(43, my + 14), (46, 112)], L.mix(a["boot"], L.CANDLE, 0.28), width=1.1)
        lay.line([(9, 126), (52, 126)], L.mix(a["boot"], INK, 0.55), width=1.4)
    elif style == "greave":
        # knee cop + tapered greave
        lay.poly([(16, 26), (48, 24), (52, 40), (50, 74), (46, 110), (40, 122),
                  (24, 122), (18, 110), (14, 74), (12, 40)], a["metal"], smooth=True)
        lay.poly([(18, 28), (46, 26), (48, 40), (46, 72), (42, 104), (38, 116),
                  (26, 116), (22, 104), (18, 72), (16, 40)], a["metal_hi"], smooth=True)
        lay.ellipse(32, 26, 14, 8, a["metal"])
        lay.ellipse(32, 24, 10, 5, a["metal_hi"])
        lay.line([(32, 34), (32, 118)], L.mix(a["metal"], L.CANDLE, 0.45), width=1.2)
        lay.line([(34, 34), (34, 118)], L.mix(a["metal"], INK, 0.45), width=0.7)
        for ry in (48, 70, 92, 110):
            for rx in (21, 43):
                lay.ellipse(rx, ry, 1.3, 1.3, L.CANDLE)
        for yy in (58, 84):
            lay.line([(15, yy), (49, yy - 1)], L.mix(a["metal"], INK, 0.5), width=1.0)
            lay.line([(15, yy + 1), (49, yy)], a["metal_hi"], width=0.5)
    elif style == "ragged":
        lay.line([(24, 20), (22, 60), (26, 100), (24, 120)], L.mix(a["boot"], L.CANDLE, 0.25), width=0.8)
        tatter_threads(lay, 10, 54, 108, a["thread"], count=8, lo=4.0, hi_ln=18.0, seed=11, width=0.7)
        lay.line([(10, 116), (30, 122), (50, 114)], a["thread"], width=0.8)
    elif style == "melt":
        lay.poly([(12, 32), (50, 30), (54, 60), (54, 110), (50, 126), (12, 126), (9, 110), (10, 60)],
                 a["boot"], smooth=True)
        lay.line([(13, 33), (50, 31)], a["metal_hi"], width=0.9)
        wax_drips(lay, 12, 52, 40, a["wax"], a["wax_hi"], count=6, seed=13, lo=5.0, hi_ln=16.0)
        wax_drips(lay, 10, 52, 96, a["wax"], a["wax_hi"], count=4, seed=14, lo=3.0, hi_ln=9.0)
        lay.line([(10, 124), (52, 124)], L.mix(a["boot"], INK, 0.6), width=1.4)
    elif style == "worn":
        lay.line([(24, 16), (22, 54), (25, 92), (23, 116)], L.mix(a["boot"], INK, 0.25), width=0.7)
        lay.poly([(14, 60), (28, 58), (30, 78), (16, 80)], L.mix(a["boot"], L.CANDLE, 0.18), smooth=True)
        stitch_line = L.Layer(img.size)
        for i in range(3):
            lay.line([(15, 66 + i * 4), (28, 64 + i * 4)], a["thread"], width=0.5)
        lay.line([(42, 88), (50, 90)], L.mix(a["boot"], INK, 0.4), width=0.8)
    return paint(img, lay, seed=seed, outline=1.1, rim=pal.get("rim"), rim_strength=0.35,
                 shade=((255, 240, 208), 34, (0, 0, 0), 66))


# ---------------------------------------------------------------- arm styles


def epaulette(lay, pal, x0=7, x1=57, y=1, colour=None, trim=None, hi=None, length=9.0,
              count=8, pad_colour=None):
    colour = colour or pal["coat"]
    trim = trim or pal.get("trim", pal["coat"])
    hi = hi or pal.get("trim_hi", trim)
    pad_colour = pad_colour or colour
    cap = [(x0, 20), (x0 + 2, 10), (x0 + 10, 3), ((x0 + x1) / 2, y),
           (x1 - 10, 3), (x1 - 2, 10), (x1, 20),
           (x1 - 7, 24), ((x0 + x1) / 2, 21), (x0 + 7, 24)]
    lay.poly(cap, pad_colour, smooth=True)
    lay.line([(x0 + 2, 18), (x0 + 10, 23), ((x0 + x1) / 2, 25), (x1 - 10, 23), (x1 - 2, 18)],
             trim, width=1.0)
    fringe(lay, x0 + 3, x1 - 3, 21, trim, count=count, length=length, width=1.5, spread=5.0, hi=hi)


def trumpet_cuff(lay, x0, x1, y0, y1, color, hi, flare=5.0, n=5, dark=None):
    """Flared ruffle cuff: narrow at the sleeve, wide + scalloped at the wrist."""
    dark = dark or L.mix(color, INK, 0.40)
    lay.poly([(x0, y0), (x1, y0), (x1 + flare, y1), (x0 - flare, y1)], color, smooth=False)
    w = (x1 - x0 + 2 * flare) / float(n)
    for i in range(n):
        t = (i + 0.5) / n
        cx = x0 - flare + (x1 - x0 + 2 * flare) * t
        lay.ellipse(cx, y1, w * 0.56, 3.4, color)
    for i in range(1, n):
        xt = x0 + (x1 - x0) * i / float(n)
        xb = x0 - flare + (x1 - x0 + 2 * flare) * i / float(n)
        lay.line([(xt, y0 + 1), (xb, y1 - 0.5)], dark, width=0.55)
    lay.line([(x0, y0), (x1, y0)], hi, width=0.9)
    lay.line([(x0 - flare * 0.7, y1 - 1), (x1 + flare * 0.7, y1 - 1)], dark, width=0.5)


def ruffle_cuff(lay, pal, y=80, x0=8, x1=48, colour=None, hi=None, n=8):
    colour = colour or pal.get("cuff", pal["coat"])
    hi = hi or L.mix(colour, L.CANDLE, 0.35)
    ruffle_strip(lay, x0, x1, y, y + 12, colour, hi, n=n)


def gauntlet(img, pal, seed=801):
    W, H = img.size
    lay = L.Layer((W, H))
    # steel vambrace: rounded elbow cup, tapered cuff, plated knuckles
    plate = [(12, 44), (30, 40), (46, 44), (48, 58), (46, 78), (44, 94), (38, 104),
             (22, 104), (16, 94), (13, 78), (11, 58)]
    lay.poly(plate, pal["metal"], smooth=True)
    lay.poly([(14, 46), (30, 43), (44, 46), (46, 58), (44, 74), (28, 78), (15, 74),
              (13, 58)], pal["metal_hi"], smooth=True)
    lay.ellipse(30, 44, 16, 7, pal["metal"], outline=L.mix(pal["metal"], INK, 0.4), width=0.7)
    lay.line([(30, 50), (30, 100)], L.mix(pal["metal"], L.CANDLE, 0.45), width=1.1)
    lay.line([(32, 50), (32, 100)], L.mix(pal["metal"], INK, 0.4), width=0.6)
    for yy in (62, 80):
        lay.line([(14, yy), (46, yy - 1)], L.mix(pal["metal"], INK, 0.45), width=0.9)
        lay.line([(14, yy + 1), (46, yy)], pal["metal_hi"], width=0.5)
    for (rx, ry) in ((19, 58), (41, 57), (19, 84), (41, 83)):
        lay.ellipse(rx, ry, 1.2, 1.2, L.CANDLE)
    # knuckle plate
    lay.poly([(16, 96), (44, 94), (45, 104), (18, 106)], pal["metal"], smooth=True)
    lay.line([(18, 98), (43, 96)], L.mix(pal["metal"], L.CANDLE, 0.5), width=0.9)
    return paint(img, lay, seed=seed, outline=1.0, rim=pal.get("rim"), rim_strength=0.45,
                 shade=((255, 245, 220), 46, (0, 0, 0), 60))


def wax_arm(lay, pal, y0=60, y1=104, x0=10, x1=52, seed=17):
    wax_drips(lay, x0, x1, y0, pal["wax"], pal["wax_hi"], count=4, seed=seed, lo=4.0, hi_ln=12.0)
    wax_drips(lay, x0 + 2, x1 - 4, y1, pal["wax"], pal["wax_hi"], count=3, seed=seed + 1, lo=3.0, hi_ln=8.0)


# ============================================================================
# PLAYER — canon base, very light optional polish (silhouette untouched)
# ============================================================================


def player_torso(img, pal):
    lay = L.Layer(img.size)
    # brighter gold piping on the lapels (inside the silhouette only)
    lay.line([(64, 70), (74, 80), (80, 84), (89, 78)], pal["trim"], width=0.8)
    lay.line([(96, 69), (101, 92), (97, 113), (102, 134), (98, 155)], pal["trim"], width=0.8)
    return clipped(img, lay, seed=701, grain=0.02)


def player_leg_upper(img, pal):
    lay = L.Layer(img.size)
    lay.line([(22, 20), (21, 60), (24, 100), (23, 128)], L.rgba(L.PAL["candle"], 40), width=0.7)
    return clipped(img, lay, seed=702, grain=0.02)


def player_scarf(pal):
    base = Image.open(os.path.join(BASE_DIR_FOR_DEFS, "scarf.png")).convert("RGBA")
    return L.add_grain(base, 703, grain=0.02, blotch=0.03, speckle=0.0006)


def player_foot(img, pal):
    return img


register(
    id="player",
    name_ru="Девятый Бездушный (базовый герой)",
    name_en="The Ninth Soulless (base hero)",
    owner="player",
    location="hub",
    head="head.png",
    pal=dict(
        coat="#2C3A44", coat_dark="#1A2430", vest="#5A2430", trousers="#26303A",
        trim="#C9A45C", trim_dark="#8A6A2E", trim_hi="#FFE3B0",
        ivory="#D9CDB8", leather="#201A16", boot="#2A2026", boot_hi="#3A2E34",
        sole="#161214", rim="#FFD9A0", crack="#E8EDF2", crack_hi="#F2F6FA",
        spot="#3A2A18", skin="#B08A6A", skin_hi="#C9A582",
        metal="#3E454E", metal_hi="#6A737E", thread="#6E7F92", wax="#C9A45C",
        wax_hi="#FFE3B0", pomp="#6B2B33", pom_hi="#B08A3E", shoe="#6B2B33",
        shoe_hi="#8A4A50", boot_hi2="#3A2E34", canvas="#6B563F",
    ),
    mapping=dict(),
    part_mapping=dict(),
    post=dict(torso=player_torso, leg_upper=player_leg_upper, foot=player_foot),
    scarf=player_scarf,
    with_scarf=True,
    silhouette=("Базовый герой (канон): тёмный сюртук, винный жилет, золотой кант, шарф. "
                "Костюм-полировка не меняет силуэт — только чуть чище кант и стежки. "
                "Можно использовать как fallback-набор."),
    costume_id="player",
)


def clipped_op(img, lay, opacity=1.0, seed=None):
    layer = lay.image() if isinstance(lay, L.Layer) else lay
    layer = L.clip_to(layer, img)
    if opacity < 1.0:
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * opacity)))
    if seed is not None:
        layer = L.add_grain(layer, seed, grain=0.02)
    return L.over(img, layer)


def stripe_bands(lay, size, spans, color, slant=0.0):
    W, H = size
    dx = slant * H
    for (a, b) in spans:
        lay.poly([(a, 0), (b, 0), (b + dx, H), (a + dx, H)], color)


# ============================================================================
# 2. boss_richter — Рихтер, Хранитель театра (Опера, boss.richter)
# ============================================================================


def richter_torso(img, pal):
    W, H = img.size
    lift = L.Layer((W, H))
    top = L.Layer((W, H))

    # ---- very long opera tails, wine lining, gold edge --------------------
    left = [(30, 146), (56, 154), (68, 166), (66, 190), (58, 208), (30, 208),
            (14, 198), (20, 176), (22, 158)]
    right = [(130, 146), (104, 154), (92, 166), (94, 190), (102, 208), (130, 208),
             (146, 198), (140, 176), (138, 158)]
    for pts in (left, right):
        lift.poly(pts, pal["coat"], smooth=True)
        edge = L.catmull_rom(pts, closed=True, samples=8)
        lift.line(edge + [edge[0]], L.mix(pal["coat"], INK, 0.5), width=1.0)
        lift.line(edge[3:8], pal["trim"], width=0.9)
        lift.line([pts[2], pts[3], pts[4]], pal["wine"], width=1.2)
    # waist covering (tailcoat has no belt): coat fabric over the base belt
    lift.poly([(38, 150), (80, 146), (122, 150), (124, 168), (80, 165), (36, 168)],
              pal["coat"], smooth=True)
    lift.line([(36, 166), (80, 162), (124, 166)], L.mix(pal["coat"], L.CANDLE, 0.22), width=0.8)
    btn(top, 66, 160, pal["trim"], pal["trim_hi"], r=2.2)
    btn(top, 94, 160, pal["trim"], pal["trim_hi"], r=2.2)

    # ---- tall pointed collar ---------------------------------------------
    for pts in ([(52, 74), (36, 40), (34, 14), (46, 8), (58, 28), (64, 58)],
                ([(108, 74), (124, 40), (126, 14), (114, 8), (102, 28), (96, 58)])):
        lift.poly(pts, pal["coat"], smooth=True)
        lift.line(pts[:4], pal["trim"], width=1.0)
        lift.line([pts[3], pts[4], pts[5]], pal["ivory"], width=1.1)

    # ---- white butterfly cravat ------------------------------------------
    top.poly([(80, 50), (66, 42), (60, 50), (66, 60), (80, 56)], pal["ivory"], smooth=True)
    top.poly([(80, 50), (94, 42), (100, 50), (94, 60), (80, 56)], pal["ivory"], smooth=True)
    top.line([(66, 44), (62, 50), (67, 58)], L.mix(pal["ivory"], pal["trim"], 0.5), width=0.7)
    top.line([(94, 44), (98, 50), (93, 58)], L.mix(pal["ivory"], pal["trim"], 0.5), width=0.7)
    top.ellipse(80, 53, 3.2, 4.0, pal["trim"], outline=INK, width=0.5)
    top.line([(78, 57), (76, 74)], pal["ivory"], width=2.4)
    top.line([(82, 57), (84, 74)], pal["ivory"], width=2.4)

    # ---- medal on a chain -------------------------------------------------
    chain_dots(top, [(46, 52), (56, 62), (68, 70), (80, 74), (92, 70), (104, 62), (114, 52)],
               pal["trim"], pal["trim_hi"], gap=3.2, r=1.2)
    star = [(80, 80), (83, 88), (91, 88), (85, 93), (87, 101), (80, 96),
            (73, 101), (75, 93), (69, 88), (77, 88)]
    top.poly(star, pal["trim"], smooth=False)
    top.ellipse(80, 89, 3.0, 3.0, pal["trim_hi"])
    top.ellipse(80, 89, 1.6, 1.6, pal["wine"])
    top.line([(80, 74), (80, 80)], pal["trim_dark"], width=0.9)

    # ---- single breasted gold buttons ------------------------------------
    btn_rows(top, (80,), (112, 128), pal["trim"], pal["trim_hi"], r=2.6)
    top.line([(80, 96), (78, 146)], L.mix(pal["coat"], L.CANDLE, 0.15), width=0.8)
    # sleeve-braid hint at the shoulders
    top.line([(44, 52), (54, 60)], pal["trim"], width=1.0)
    top.line([(106, 52), (116, 60)], pal["trim"], width=1.0)

    img = paint(img, lift, seed=201, outline=1.35, rim=pal["rim"], rim_strength=0.32)
    img = paint(img, top, seed=211, outline=1.15, rim=pal["rim"], rim_strength=0.4)
    return img


def richter_arm_upper(img, pal):
    lay = L.Layer(img.size)
    # black shoulder pad with gold braid
    pad = [(9, 16), (12, 7), (22, 2), (42, 2), (52, 7), (55, 16), (48, 21), (32, 23), (16, 21)]
    lay.poly(pad, pal["coat"], smooth=True)
    lay.line([(11, 14), (22, 19), (32, 21), (42, 19), (53, 14)], pal["trim"], width=0.9)
    lay.line([(13, 9), (23, 5), (41, 5), (51, 9)], L.mix(pal["coat"], L.CANDLE, 0.25), width=0.7)
    lay.line([(14, 108), (50, 106)], pal["trim"], width=1.1)
    lay.line([(14, 112), (50, 110)], pal["trim_dark"], width=0.6)
    return paint(img, lay, seed=202, outline=1.1, rim=pal["rim"], rim_strength=0.4)


def richter_arm_lower(img, pal):
    lay = L.Layer(img.size)
    lay.line([(14, 40), (42, 38.6)], pal["trim"], width=1.2)
    lay.line([(14, 43.5), (42, 42.1)], pal["trim_dark"], width=0.6)
    btn(lay, 28, 47, pal["trim"], pal["trim_hi"], r=1.7)
    lay.line([(16, 76), (15, 94), (19, 103)], L.mix(pal["ivory"], pal["coat"], 0.3), width=0.6)
    lay.line([(38, 78), (39, 94), (36, 102)], L.mix(pal["ivory"], pal["coat"], 0.3), width=0.6)
    return paint(img, lay, seed=203, outline=1.0)


def richter_leg_upper(img, pal):
    lay = L.Layer(img.size)
    lay.line([(47, 34), (45, 62), (43, 100), (44, 130)], L.mix(pal["coat"], L.CANDLE, 0.28),
             width=0.9)
    lay.line([(26, 36), (24, 74), (26, 118)], L.mix(pal["trousers"], INK, 0.35), width=0.7)
    return clipped(img, lay, seed=204)


def richter_scarf_cape(pal):
    W, H = 320, 112
    lay = L.Layer((W, H))
    upper = [(10, 44), (48, 26), (110, 18), (170, 22), (230, 14), (286, 20),
             (312, 34), (306, 52), (250, 60), (180, 56), (110, 64), (50, 70), (22, 68)]
    lower = [(12, 54), (70, 56), (140, 50), (200, 44), (260, 50), (306, 60),
             (310, 78), (250, 88), (180, 84), (110, 90), (50, 94), (20, 88)]
    lay.poly(lower, pal["wine"], smooth=True)
    lay.poly(upper, pal["coat"], smooth=True)
    lay.line(L.catmull_rom([(24, 48), (100, 24), (200, 24), (300, 32)], samples=12),
             pal["trim"], width=1.2)
    lay.line(L.catmull_rom([(26, 60), (120, 52), (220, 46), (300, 56)], samples=12),
             L.mix(pal["wine"], L.CANDLE, 0.35), width=0.9)
    lay.ellipse(14, 58, 7, 8, pal["coat"])
    lay.ellipse(14, 58, 4, 5, pal["trim"])
    img = lay.image()
    img = L.add_outline(img, 1.3)
    img = L.add_rim(img, pal["rim"], 2, 0.4)
    return L.add_grain(img, 207, grain=0.03)


register(
    id="boss_richter",
    name_ru="Рихтер, Хранитель театра",
    name_en="Richter, Keeper of the Theatre",
    owner="boss",
    location="opera",
    head="head_richter.png",
    pal=dict(
        coat="#14161C", coat_dark="#0A0C10", trousers="#101218", wine="#4A1622",
        trim="#C9A45C", trim_dark="#8A6A2E", trim_hi="#FFE3B0", ivory="#EFE6D6",
        leather="#120F0C", boot="#14100E", boot_hi="#2A231C", sole="#0A0808",
        metal="#3A4048", metal_hi="#6A737E", rim="#FFD9A0", brass="#B08A3E",
    ),
    mapping=dict(
        ink="ink", deep="coat_dark", slate="coat", teal="#1E2028", moss="#2A2A28",
        wine="wine", ember="#8A3A2E", amber="trim", candle="trim_hi",
        bone="ivory", porcelain="#F6EFE2", gold="trim_dark",
    ),
    part_mapping=dict(
        arm_upper=dict(slate="coat", teal="coat", wine="trim", moss="#2A2A28",
                       bone="ivory", gold="trim_dark"),
        arm_lower=dict(slate="coat", teal="coat", wine="coat", moss="trim",
                       bone="ivory", porcelain="#F6EFE2", gold="trim"),
        leg_upper=dict(slate="trousers", teal="#161A22", wine="leather",
                       moss="#1E2024", bone="#DED2BC", porcelain="#E8DEC8",
                       gold="trim_dark"),
        leg_lower=dict(slate="trousers", teal="#161A22", wine="leather",
                       moss="#1E2024", bone="#DED2BC", porcelain="#E8DEC8",
                       gold="trim_dark"),
        foot=dict(slate="boot", teal="boot_hi", wine="boot", moss="boot",
                  deep="sole", bone="ivory", porcelain="#F0E6D2", gold="trim_dark",
                  ember="#8A6A2E", amber="trim", candle="trim_hi"),
    ),
    warp=dict(
        torso=[(0.0, 1.0), (0.15, 1.09), (0.32, 1.16), (0.55, 0.94), (0.85, 1.02), (1.0, 1.08)],
        arm_upper=[(0.0, 1.1), (0.22, 1.06), (0.8, 0.97), (1.0, 0.99)],
        arm_lower=[(0.0, 1.0), (0.55, 1.0), (1.0, 1.06)],
        leg_upper=[(0.0, 1.0), (0.4, 0.96), (1.0, 0.94)],
    ),
    post=dict(torso=richter_torso, arm_upper=richter_arm_upper, arm_lower=richter_arm_lower,
              leg_upper=richter_leg_upper,
              leg_lower=lambda im, p: leg_style(im, p, "boot", top=34),
              foot=lambda im, p: foot_style(im, p, "slim", seed=206)),
    with_scarf=False,
    silhouette=("Чёрный оперный фрак с очень длинными острыми фалдами (винная подкладка, "
                "золотой кант), высокий воротник-крылья до линии головы, белая бабочка-платок, "
                "золотая цепь с медалью-звездой, белые перчатки; узкие брюки в сапогах, "
                "длинные остроносые туфли. Силуэт выше и острее базового."),
    costume_id="boss_richter",
)


# ============================================================================
# 3. boss_bonnie — Омерзительный Бонни (Цирк, boss.bonnie)
# ============================================================================


def bonnie_torso(img, pal):
    W, H = img.size
    # asymmetric faded stripes over the base coat
    lay = L.Layer((W, H))
    stripe_bands(lay, (W, H), [(10, 30), (46, 56), (66, 78), (96, 118), (132, 152)],
                 pal["ivory"], slant=0.02)
    img = clipped_op(img, lay, opacity=0.62, seed=301)

    top = L.Layer((W, H))
    # big ruffled collar
    frill(top, 48, 112, 52, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5), n=9, r=4.6)
    frill(top, 54, 106, 58, pal["trim"], pal["trim_hi"], n=8, r=3.6)
    # pompom buttons
    for (x, y, r) in ((80, 98, 7.0), (80, 122, 6.2), (80, 146, 5.4)):
        pompom(top, x, y, r, pal["pomp"], pal["pom_hi"])
    # shoulder pompom
    pompom(top, 34, 52, 8.5, pal["pomp"], pal["pom_hi"])
    # asym patch + gold piping
    top.poly([(96, 92), (120, 88), (124, 112), (104, 118)], L.mix(pal["coat"], pal["ivory"], 0.35),
             smooth=True)
    top.line([(98, 94), (120, 90), (122, 110)], pal["trim_dark"], width=0.8)
    top.line([(60, 160), (80, 156), (100, 160)], pal["trim"], width=1.0)
    # big turned-out coat cuffs at the hem
    top.poly([(44, 168), (74, 176), (70, 196), (46, 190)], L.mix(pal["coat"], pal["coat_dark"], 0.4),
             smooth=True)
    top.poly([(116, 168), (86, 176), (90, 196), (114, 190)], L.mix(pal["coat"], pal["coat_dark"], 0.4),
             smooth=True)
    img = paint(img, top, seed=302, outline=1.2, rim=pal["rim"], rim_strength=0.4)
    img = L.ragged_bottom(img, 303, amount=8, region=(0.0, 1.0), side="bottom")
    return img


def bonnie_arm_upper(img, pal):
    lay = L.Layer(img.size)
    # striped puff sleeve
    stripe_bands(lay, (img.width, img.height), [(2, 16), (26, 36), (44, 60)], pal["ivory"],
                 slant=0.0)
    img = clipped_op(img, lay, opacity=0.6, seed=304)
    lay2 = L.Layer(img.size)
    # puff band + ruffle at the elbow
    frill(lay2, 12, 52, 102, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5), n=8, r=4.2)
    frill(lay2, 15, 49, 107, pal["trim"], pal["trim_hi"], n=7, r=3.2)
    pompom(lay2, 16, 20, 5.5, pal["pomp"], pal["pom_hi"])
    return paint(img, lay2, seed=305, outline=1.1, rim=pal["rim"], rim_strength=0.4)


def bonnie_arm_lower(img, pal):
    lay = L.Layer(img.size)
    trumpet_cuff(lay, 14, 42, 71, 83, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5),
                 flare=4.5, n=5)
    trumpet_cuff(lay, 15, 41, 82, 90, pal["trim"], pal["trim_hi"], flare=4.0, n=4)
    lay.line([(16, 60), (38, 58)], L.mix(pal["ivory"], pal["coat"], 0.35), width=0.7)
    return paint(img, lay, seed=306, outline=1.1, rim=pal["rim"], rim_strength=0.4)


def bonnie_leg_upper(img, pal):
    lay = L.Layer(img.size)
    stripe_bands(lay, (img.width, img.height), [(2, 16), (28, 40), (54, 70)], pal["ivory"])
    img = clipped_op(img, lay, opacity=0.62, seed=307)
    lay2 = L.Layer(img.size)
    lay2.line([(22, 26), (20, 70), (24, 118)], L.mix(pal["trousers"], INK, 0.3), width=0.7)
    return clipped(img, lay2, seed=308)


def bonnie_leg_lower(img, pal):
    lay = L.Layer(img.size)
    stripe_bands(lay, (img.width, img.height), [(4, 18), (30, 44), (52, 62)], pal["ivory"])
    img = clipped_op(img, lay, opacity=0.55, seed=309)
    lay2 = L.Layer(img.size)
    # oversized cuff over the ankle
    trumpet_cuff(lay2, 14, 50, 102, 116, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5),
                 flare=6.0, n=5)
    return paint(img, lay2, seed=310, outline=1.1, rim=pal["rim"], rim_strength=0.4)


register(
    id="boss_bonnie",
    name_ru="Омерзительный Бонни",
    name_en="The Vile Bonnie",
    owner="boss",
    location="circus",
    head="head_bonnie.png",
    pal=dict(
        coat="#6B2B33", coat_dark="#4A1C24", trousers="#5C2630",
        trim="#C9A45C", trim_dark="#8A6A2E", trim_hi="#FFE3B0",
        ivory="#E8DCC0", pomp="#B08A3E", pom_hi="#E8DCC0",
        shoe="#6B2B33", shoe_hi="#8A4A50", sole="#3A1A20", boot="#5C2630",
        boot_hi="#8A4A50", rim="#FFD9A0", belt="#4A1622",
    ),
    mapping=dict(
        ink="ink", deep="coat_dark", slate="coat", teal="#7E3A42", moss="#4E3A2E",
        wine="trim", ember="#B4552E", amber="trim", candle="trim_hi",
        bone="ivory", porcelain="#F2EAD8", gold="trim_dark",
    ),
    part_mapping=dict(
        arm_lower=dict(wine="coat", bone="ivory", porcelain="#F6EFE2", moss="trim"),
        leg_upper=dict(slate="trousers", teal="#6B2B33", wine="trim", moss="#4E3A2E",
                       bone="#E8DCC0", porcelain="#F2EAD8", gold="trim_dark"),
        leg_lower=dict(slate="trousers", teal="#6B2B33", wine="trim", moss="#4E3A2E",
                       bone="#E8DCC0", porcelain="#F2EAD8", gold="trim_dark"),
        foot=dict(slate="shoe", teal="shoe_hi", wine="shoe", moss="shoe", deep="sole",
                  bone="ivory", porcelain="#F6EFE2", gold="trim_dark", amber="trim",
                  candle="trim_hi"),
    ),
    tone=dict(desaturate=0.16, value=0.99),
    warp=dict(
        torso=[(0.0, 1.0), (0.14, 1.08), (0.34, 1.16), (0.55, 1.24), (0.80, 1.14), (1.0, 1.06)],
        arm_upper=[(0.0, 1.22), (0.18, 1.1), (0.75, 0.95), (1.0, 0.98)],
        leg_upper=[(0.0, 1.12), (0.35, 1.16), (1.0, 1.04)],
        leg_lower=[(0.0, 1.06), (0.6, 1.1), (1.0, 1.16)],
    ),
    post=dict(torso=bonnie_torso, arm_upper=bonnie_arm_upper, arm_lower=bonnie_arm_lower,
              leg_upper=bonnie_leg_upper, leg_lower=bonnie_leg_lower,
              foot=lambda im, p: foot_style(im, p, "big", seed=311)),
    with_scarf=False,
    silhouette=("Круглый клоунский силуэт: вздутый живот и бёдра, асимметричные выцветшие "
                "полосы вино/крем, огромный рюшевый воротник, три пуговицы-помпона и помпон "
                "на плече, отвороты фалд, рюши на манжетах и щиколотках; гигантские туфли с "
                "помпоном. Самый широкий силуэт из боссов."),
    costume_id="boss_bonnie",
)


# ============================================================================
# 4. shadow — Тень за софитами (boss.shadow)
# ============================================================================


def shadow_torso(img, pal):
    W, H = img.size
    # flatten detail: the cloak eats the costume
    lay = L.Layer((W, H))
    lay.poly([(20, 30), (60, 24), (100, 24), (140, 30), (146, 90), (136, 150),
              (124, 208), (36, 208), (22, 150), (14, 90)], pal["coat_dark"], smooth=True)
    img = clipped_op(img, lay, opacity=0.80, seed=401)
    # ragged shoulder mantle
    top = L.Layer((W, H))
    mantle = [(10, 62), (26, 40), (54, 28), (80, 24), (106, 28), (134, 40), (150, 62),
              (140, 84), (126, 76), (116, 96), (104, 78), (92, 102), (80, 84),
              (68, 104), (56, 82), (44, 98), (34, 80), (20, 90)]
    top.poly(mantle, pal["coat_dark"], smooth=True)
    top.line([(20, 60), (44, 36), (80, 26), (116, 36), (140, 60)],
             L.mix(pal["coat"], L.CANDLE, 0.22), width=0.9)
    # holes / tears
    for (hx, hy, hr) in ((52, 120, 5), (108, 132, 7), (74, 170, 4), (96, 78, 3)):
        top.ellipse(hx, hy, hr, hr * 1.3, (0, 0, 0, 0))
    img = paint(img, top, seed=402, outline=1.3, rim=pal["rim"], rim_strength=0.55)
    # ragged bottom + floating threads
    img = L.ragged_bottom(img, 403, amount=12, region=(0.0, 0.34), side="bottom")
    img = L.ragged_bottom(img, 4032, amount=12, region=(0.66, 1.0), side="bottom")
    img = L.chip_holes(img, 404, count=5, rmin=1.4, rmax=3.4, region=(30, 100, 130, 200))
    return img


def shadow_arm_upper(img, pal):
    lay = L.Layer(img.size)
    # torn sleeve end, hanging strips
    tatter_threads(lay, 12, 52, 100, pal["thread"], count=6, lo=5.0, hi_ln=20.0, seed=405, width=0.7)
    lay.line([(14, 96), (32, 104), (50, 94)], L.mix(pal["coat"], L.CANDLE, 0.2), width=0.8)
    img = paint(img, lay, seed=406, outline=1.1, rim=pal["rim"], rim_strength=0.35)
    return img


def shadow_arm_lower(img, pal):
    lay = L.Layer(img.size)
    tatter_threads(lay, 10, 46, 86, pal["thread"], count=6, lo=5.0, hi_ln=22.0, seed=407, width=0.7)
    img = paint(img, lay, seed=408, outline=1.1, rim=pal["rim"], rim_strength=0.3)
    img = L.ragged_bottom(img, 409, amount=9, region=(0.0, 1.0), side="bottom")
    return img


def shadow_leg_upper(img, pal):
    lay = L.Layer(img.size)
    lay.line([(22, 24), (21, 70), (24, 112)], L.mix(pal["coat"], L.CANDLE, 0.12), width=0.6)
    img = clipped(img, lay, seed=410)
    return img


def shadow_leg_lower(img, pal):
    img = L.ragged_bottom(img, 411, amount=13, region=(0.0, 1.0), side="bottom")
    lay = L.Layer(img.size)
    tatter_threads(lay, 12, 50, 110, pal["thread"], count=6, lo=4.0, hi_ln=16.0, seed=412, width=0.6)
    return paint(img, lay, seed=413, outline=1.0, rim=pal["rim"], rim_strength=0.3)


def shadow_scarf(pal):
    """Flying ragged strips of the cloak: separate tatters, not a solid band."""
    W, H = 320, 112
    lay = L.Layer((W, H))
    strips = [
        # (x_end, y_start, y_end, half_start, half_end, wave)
        (296, 36, 22, 5.0, 2.2, 5.0),
        (312, 42, 38, 5.5, 2.6, 6.0),
        (270, 46, 56, 5.0, 2.4, 4.0),
        (318, 50, 70, 5.2, 2.0, 6.5),
        (250, 54, 76, 4.6, 2.2, 4.0),
        (300, 58, 88, 4.4, 1.8, 5.5),
        (222, 62, 92, 4.0, 1.8, 4.0),
    ]
    for k, (xe, ys, ye, hs, he, wave) in enumerate(strips):
        xs = 22
        n = 7
        top = []
        bot = []
        for i in range(n + 1):
            t = i / n
            x = xs + (xe - xs) * t
            y = ys + (ye - ys) * (t ** 1.3) + math.sin(t * math.pi * 2.2 + k) * wave
            hw = hs * (1 - t) + he * t
            top.append((x, y - hw))
            bot.append((x, y + hw))
        lay.poly(top + bot[::-1], pal["coat_dark"] if k % 2 else pal["coat"], smooth=True)
        # frayed tip
        lay.line([(xe, (top[-1][1] + bot[-1][1]) / 2),
                  (xe + 8 + (k % 3) * 4, (top[-1][1] + bot[-1][1]) / 2 + (k - 3) * 3)],
                 L.rgba(pal["thread"], 150), width=0.6)
    # knot at the neck
    lay.poly([(10, 38), (26, 32), (33, 44), (28, 60), (14, 62), (7, 50)], pal["coat_dark"],
             smooth=True)
    lay.line([(12, 44), (24, 42), (30, 50)], pal["trim"], width=0.8)
    img = lay.image()
    img = L.add_outline(img, 1.2)
    img = L.add_rim(img, pal["rim"], 2, 0.5)
    img = L.add_grain(img, 414, grain=0.03)
    img = L.chip_holes(img, 416, count=7, rmin=1.2, rmax=3.0, region=(40, 20, 300, 95))
    return img


register(
    id="shadow",
    name_ru="Тень за софитами",
    name_en="The Shadow Behind the Spotlights",
    owner="boss",
    location="theatre",
    head="head.png",
    pal=dict(
        coat="#151A24", coat_dark="#0A0E16", trousers="#10141C",
        trim="#3A4A5E", trim_dark="#1E2733", trim_hi="#8FA3B8", ivory="#55677C",
        leather="#0C1018", boot="#0E121A", boot_hi="#1E2733", sole="#05070A",
        thread="#6E7F92", metal="#1E2733", metal_hi="#44586C", rim="#7FA0C0",
        wax="#55677C", wax_hi="#8FA3B8",
    ),
    mapping=dict(
        ink="ink", deep="coat_dark", slate="coat", teal="#0F1520", moss="#101720",
        wine="#1B2230", ember="#2C3A4E", amber="#44586C", candle="#8FA3B8",
        bone="#55677C", porcelain="#66788E", gold="#2C3A4E",
    ),
    part_mapping=dict(
        arm_upper=dict(bone="#2E3A48", porcelain="#3A4A5C", gold="#26303C", amber="#2E3A48",
                       candle="#66788E", wine="#1B2230", moss="#101720"),
        arm_lower=dict(bone="#2E3A48", porcelain="#3A4A5C", gold="#26303C", amber="#2E3A48",
                       candle="#66788E", wine="#1B2230", moss="#101720"),
        leg_upper=dict(bone="#2E3A48", porcelain="#3A4A5C", gold="#26303C", amber="#2E3A48",
                       candle="#66788E", wine="#1B2230", moss="#101720"),
        leg_lower=dict(bone="#2E3A48", porcelain="#3A4A5C", gold="#26303C", amber="#2E3A48",
                       candle="#66788E", wine="#1B2230", moss="#101720"),
        foot=dict(bone="#2E3A48", porcelain="#3A4A5C", gold="#26303C", amber="#2E3A48",
                  candle="#66788E", wine="#1B2230", moss="#101720", slate="#11151C",
                  teal="#181E28", deep="#070A10"),
    ),
    tone=dict(desaturate=0.55, value=0.80, contrast=0.90),
    warp=dict(
        torso=[(0.0, 1.0), (0.18, 1.18), (0.34, 1.24), (0.60, 0.94), (0.88, 1.04), (1.0, 1.0)],
        arm_upper=[(0.0, 1.04), (0.3, 0.94), (1.0, 0.90)],
        arm_lower=[(0.0, 1.0), (0.5, 0.92), (1.0, 0.88)],
        leg_upper=[(0.0, 1.0), (0.4, 0.94), (1.0, 0.96)],
        leg_lower=[(0.0, 0.98), (0.5, 0.92), (1.0, 0.94)],
    ),
    post=dict(torso=shadow_torso, arm_upper=shadow_arm_upper, arm_lower=shadow_arm_lower,
              leg_upper=shadow_leg_upper, leg_lower=shadow_leg_lower,
              foot=lambda im, p: foot_style(im, p, "wraith", seed=415)),
    scarf=shadow_scarf,
    with_scarf=True,
    silhouette=("Рваный чёрно-чернильный плащ-балахон: широкие опадающие плечи, лохмотья "
                "манжет и подола, прорехи, тонкие нити и бахрома; почти без деталей "
                "костюма, только холодный серо-синий кант. Самый тёмный и «бесформенный» "
                "силуэт — тень, а не человек."),
    costume_id="shadow",
)






# ============================================================================
# 5. foyer_usher — Швейцар-ключник (Фойе, foyer.usher)
# ============================================================================


def fuser_torso(img, pal):
    W, H = img.size
    lift = L.Layer((W, H))
    # short uniform tails with gold trim
    left = [(32, 154), (56, 162), (66, 172), (62, 196), (44, 208), (26, 206), (20, 186), (24, 166)]
    right = [(128, 154), (104, 162), (94, 172), (98, 196), (116, 208), (134, 206), (140, 186), (136, 166)]
    for pts in (left, right):
        lift.poly(pts, pal["coat_dark"], smooth=True)
        edge = L.catmull_rom(pts, closed=True, samples=8)
        lift.line(edge + [edge[0]], pal["trim_dark"], width=1.0)
        lift.line(edge[3:8], pal["trim"], width=0.8)
    lift.line([(80, 176), (78, 208)], pal["trim_dark"], width=0.7)

    top = L.Layer((W, H))
    # high uniform collar with gold piping + ivory shirt
    for pts in ([(50, 74), (42, 52), (40, 34), (50, 28), (60, 44), (64, 64)],
                ([(110, 74), (118, 52), (120, 34), (110, 28), (100, 44), (96, 64)])):
        lift.poly(pts, pal["coat"], smooth=True)
        lift.line(pts[:4], pal["trim"], width=1.0)
        lift.line([pts[3], pts[4], pts[5]], pal["ivory"], width=1.0)
    # ivory stock
    top.poly([(73, 50), (80, 47), (87, 50), (88, 64), (80, 78), (72, 64)], pal["ivory"], smooth=True)
    top.line([(75, 54), (78, 68), (80, 76)], L.mix(pal["ivory"], pal["trim"], 0.5), width=0.7)
    top.line([(85, 54), (82, 68), (80, 76)], L.mix(pal["ivory"], pal["trim"], 0.5), width=0.7)
    # double row of brass buttons
    btn_rows(top, (67, 93), (86, 102, 118, 134, 148), pal["trim"], pal["trim_hi"], r=2.3)
    # gold piping
    top.line([(58, 52), (50, 80), (46, 120)], pal["trim"], width=0.8)
    top.line([(102, 52), (110, 80), (114, 120)], pal["trim"], width=0.8)
    # shoulder cords
    chain_dots(top, [(48, 48), (56, 60), (66, 74)], pal["trim"], pal["trim_hi"], gap=3.6, r=1.1)
    # leather belt + buckle
    belt = [(36, 156), (80, 152), (124, 156), (121, 170), (80, 167), (39, 170)]
    top.poly(belt, pal["leather"], smooth=True)
    top.poly([(72, 155), (88, 155), (88, 168), (72, 168)], (0, 0, 0, 0),
             outline=pal["trim"], width=1.3)
    top.line([(80, 154), (80, 169)], pal["trim_hi"], width=0.8)
    # THE KEYS: a ring of keys on the belt (his identity)
    ring_x, ring_y = 108, 170
    top.arc(ring_x, ring_y, 4.6, 4.6, 0, 360, pal["trim"], width=2.0)
    top.arc(ring_x, ring_y, 2.6, 2.6, 0, 360, pal["trim_hi"], width=0.7)
    for i, (ang, ln) in enumerate(((-0.15, 17), (0.18, 21), (0.52, 15))):
        key(top, ring_x - 1 + i * 1.5, ring_y + 3, math.pi * 0.5 + ang, pal["trim"],
            pal["trim_hi"], scale=0.95 - i * 0.06)
    img = paint(img, lift, seed=501, outline=1.3, rim=pal["rim"], rim_strength=0.35)
    img = paint(img, top, seed=511, outline=1.1, rim=pal["rim"], rim_strength=0.4)
    return img


def fuser_arm_upper(img, pal):
    lay = L.Layer(img.size)
    # small epaulette with brass fringe
    cap = [(9, 18), (11, 8), (20, 2), (44, 2), (53, 8), (55, 18), (46, 22), (32, 23), (18, 22)]
    lay.poly(cap, pal["coat"], smooth=True)
    lay.line([(11, 17), (20, 22), (32, 23), (44, 22), (53, 17)], pal["trim"], width=0.9)
    fringe(lay, 13, 51, 20, pal["trim"], count=7, length=7.0, width=1.2, spread=4.0,
           hi=pal["trim_hi"])
    lay.line([(15, 108), (49, 106)], pal["trim"], width=1.0)
    lay.line([(15, 112), (49, 110)], pal["trim_dark"], width=0.6)
    return paint(img, lay, seed=502, outline=1.1, rim=pal["rim"], rim_strength=0.4)


def fuser_arm_lower(img, pal):
    lay = L.Layer(img.size)
    lay.line([(15, 40), (42, 38.6)], pal["trim"], width=1.1)
    lay.line([(15, 43), (42, 41.6)], pal["trim_dark"], width=0.5)
    btn(lay, 18, 47, pal["trim"], pal["trim_hi"], r=1.5)
    lay.line([(16, 80), (15, 96), (19, 104)], L.mix(pal["ivory"], pal["coat"], 0.3), width=0.6)
    lay.line([(38, 82), (39, 96), (36, 104)], L.mix(pal["ivory"], pal["coat"], 0.3), width=0.6)
    return paint(img, lay, seed=503, outline=1.0)


def fuser_leg_upper(img, pal):
    lay = L.Layer(img.size)
    lay.line([(47, 34), (45, 62), (43, 100), (44, 130)], pal["trim"], width=1.1)
    lay.line([(26, 36), (24, 74), (26, 118)], L.mix(pal["trousers"], INK, 0.3), width=0.7)
    return clipped(img, lay, seed=504)


def fuser_foot(img, pal):
    return foot_style(img, pal, "formal", seed=505)


register(
    id="foyer_usher",
    name_ru="Швейцар-ключник",
    name_en="Keykeeper Usher",
    owner="enemy",
    location="foyer",
    head="head_staff.png",
    pal=dict(
        coat="#1E2A38", coat_dark="#131C26", trousers="#202A36",
        trim="#B08A3E", trim_dark="#7A5E2A", trim_hi="#D4B268",
        ivory="#EFE6D6", leather="#1C1712", boot="#141010", boot_hi="#2A2320",
        sole="#0C0A0A", rim="#FFD9A0",
    ),
    mapping=dict(
        ink="ink", deep="coat_dark", slate="coat", teal="#26384A", moss="#22303A",
        wine="trim", ember="#8A5A2E", amber="trim", candle="trim_hi",
        bone="ivory", porcelain="#F2EAD8", gold="trim_dark",
    ),
    part_mapping=dict(
        arm_lower=dict(wine="coat", bone="ivory", porcelain="#F2EAD8", moss="trim", gold="trim"),
        leg_upper=dict(slate="trousers", teal="#26323E", wine="leather", moss="#22283A",
                       bone="#DED2BC", porcelain="#E8DEC8", gold="trim_dark"),
        leg_lower=dict(slate="trousers", teal="#26323E", wine="leather", moss="#22283A",
                       bone="#DED2BC", porcelain="#E8DEC8", gold="trim_dark"),
        foot=dict(slate="boot", teal="boot_hi", wine="boot", moss="boot", deep="sole",
                  bone="ivory", porcelain="#F0E6D2", gold="trim_dark", amber="trim",
                  candle="trim_hi"),
    ),
    warp=dict(
        torso=[(0.0, 1.0), (0.15, 1.06), (0.30, 1.12), (0.55, 0.98), (0.85, 1.0), (1.0, 1.03)],
        arm_upper=[(0.0, 1.12), (0.22, 1.05), (0.8, 0.96), (1.0, 0.98)],
        arm_lower=[(0.0, 1.0), (0.55, 1.02), (1.0, 1.09)],
        leg_upper=[(0.0, 1.0), (0.35, 0.99), (0.75, 0.94), (1.0, 0.92)],
        leg_lower=[(0.0, 1.0), (0.6, 1.04), (1.0, 1.08)],
    ),
    post=dict(torso=fuser_torso, arm_upper=fuser_arm_upper, arm_lower=fuser_arm_lower,
              leg_upper=fuser_leg_upper,
              leg_lower=lambda im, p: leg_style(im, p, "boot", top=58),
              foot=fuser_foot),
    with_scarf=False,
    silhouette=("Мундир швейцара: тёмно-синий с золотым кантом, высокий воротник с "
                "воротничком-стойкой, эполеты с бахромой, двойной ряд латунных пуговиц, "
                "белые перчатки и связка ключей на поясе; чёрные брюки с кантом, "
                "полусапожки. Кивер — на голове, не в теле."),
    costume_id="foyer_usher",
)


# ============================================================================
# 6. foyer_porter — Носильщик с тележкой (Фойе, foyer.porter)
# ============================================================================


def porter_torso(img, pal):
    W, H = img.size
    top = L.Layer((W, H))
    # coarse shirt collar + rolled sleeves hint
    top.poly([(64, 50), (80, 46), (96, 50), (94, 62), (80, 68), (66, 62)],
             L.mix(pal["canvas"], pal["canvas_hi"], 0.4), smooth=True)
    # leather apron: bib + skirt
    apron = [(56, 88), (76, 82), (104, 88), (110, 118), (114, 160), (116, 208),
             (44, 208), (46, 160), (50, 118)]
    top.poly(apron, pal["leather"], smooth=True)
    top.line([(58, 90), (78, 84), (102, 90)], L.mix(pal["leather"], L.CANDLE, 0.25), width=0.9)
    # crossed straps over the shoulders
    top.poly([(62, 84), (70, 82), (52, 46), (44, 48)], pal["leather_hi"], smooth=True)
    top.poly([(90, 84), (98, 82), (116, 48), (108, 46)], pal["leather_hi"], smooth=True)
    top.line([(62, 84), (44, 48)], L.mix(pal["leather"], INK, 0.35), width=0.7)
    top.line([(98, 84), (116, 48)], L.mix(pal["leather"], INK, 0.35), width=0.7)
    # apron pocket + brass rivets + stitching
    top.poly([(68, 132), (94, 130), (96, 158), (70, 160)], L.mix(pal["leather"], pal["canvas"], 0.2),
             smooth=False)
    top.line([(70, 134), (92, 132), (94, 156), (72, 158)], L.mix(pal["leather"], INK, 0.4), width=0.7)
    for (rx, ry) in ((58, 96), (102, 96), (52, 130), (108, 130), (60, 168), (100, 168)):
        top.ellipse(rx, ry, 1.5, 1.5, pal["brass"])
        top.ellipse(rx - 0.4, ry - 0.5, 0.6, 0.6, L.CANDLE)
    # waist cord + wide belt
    belt = [(44, 156), (80, 152), (116, 156), (113, 170), (80, 166), (47, 170)]
    top.poly(belt, L.mix(pal["leather"], pal["leather_hi"], 0.4), smooth=True)
    top.poly([(70, 154), (90, 154), (90, 169), (70, 169)], (0, 0, 0, 0),
             outline=pal["brass"], width=1.3)
    top.line([(80, 153), (80, 169)], pal["brass"], width=0.8)
    # stitched X repair on the bib
    for i in range(4):
        top.line([(74 + i * 4, 98), (76 + i * 4, 112)], L.rgba(pal["thread"], 150), width=0.5)
    img = paint(img, top, seed=601, outline=1.2, rim=pal["rim"], rim_strength=0.4)
    return img


def porter_arm_upper(img, pal):
    lay = L.Layer(img.size)
    # rolled-up coarse sleeve: band above the elbow
    lay.poly([(10, 84), (54, 82), (54, 96), (10, 98)], L.mix(pal["canvas"], pal["canvas_hi"], 0.5),
             smooth=True)
    lay.line([(11, 85), (53, 83)], L.mix(pal["canvas"], INK, 0.3), width=0.8)
    lay.line([(11, 94), (53, 92)], L.mix(pal["canvas"], INK, 0.3), width=0.8)
    # shoulder strap of the apron
    lay.line([(14, 20), (30, 40)], pal["leather_hi"], width=2.6)
    lay.line([(14, 21), (30, 41)], L.mix(pal["leather"], L.CANDLE, 0.2), width=0.6)
    return paint(img, lay, seed=602, outline=1.1, rim=pal["rim"], rim_strength=0.4)


def porter_arm_lower(img, pal):
    lay = L.Layer(img.size)
    # leather wrist wrap
    lay.poly([(8, 86), (46, 84), (46, 96), (8, 98)], pal["leather"], smooth=True)
    lay.line([(9, 87), (45, 85)], L.mix(pal["leather"], L.CANDLE, 0.3), width=0.7)
    lay.line([(9, 95), (45, 93)], L.mix(pal["leather"], INK, 0.4), width=0.7)
    # coarse sleeve fold at the top
    lay.line([(13, 42), (42, 40)], L.mix(pal["canvas"], INK, 0.25), width=0.7)
    return paint(img, lay, seed=603, outline=1.0, rim=pal["rim"], rim_strength=0.35)


def porter_leg_upper(img, pal):
    lay = L.Layer(img.size)
    lay.poly([(18, 90), (36, 88), (38, 112), (20, 114)], L.mix(pal["canvas"], pal["canvas_hi"], 0.4),
             smooth=True)
    for i in range(3):
        lay.line([(20, 94 + i * 6), (37, 92 + i * 6)], L.rgba(pal["thread"], 140), width=0.5)
    lay.line([(25, 26), (24, 70), (27, 118)], L.mix(pal["canvas"], INK, 0.3), width=0.7)
    return paint(img, lay, seed=604, outline=1.0, rim=pal["rim"], rim_strength=0.3)


register(
    id="foyer_porter",
    name_ru="Носильщик с тележкой",
    name_en="Porter with the Cart",
    owner="enemy",
    location="foyer",
    head="head_brute.png",
    pal=dict(
        canvas="#6B563F", canvas_hi="#8A7458", trousers="#5A4A38",
        leather="#3E2A1C", leather_hi="#5A4030", boot="#2A1E14", boot_hi="#4A3728",
        sole="#16100C", brass="#9A7B3E", trim="#B08A3E", trim_hi="#D4B268",
        skin="#B08A6A", skin_hi="#C9A582", thread="#C9B48A", rim="#FFD9A0",
    ),
    mapping=dict(
        ink="ink", deep="#2A1E14", slate="canvas", teal="canvas_hi", moss="#4A3B2A",
        wine="leather", ember="#8A5A32", amber="#B08A3E", candle="#E8D6B0",
        bone="skin", porcelain="skin_hi", gold="#9A7B3E",
    ),
    part_mapping=dict(
        arm_upper=dict(slate="canvas", teal="canvas_hi", wine="leather", moss="#4A3B2A",
                       bone="skin", porcelain="skin_hi", gold="#9A7B3E"),
        arm_lower=dict(slate="canvas", teal="canvas_hi", wine="leather", moss="#4A3B2A",
                       bone="skin", porcelain="skin_hi", gold="#9A7B3E"),
        leg_upper=dict(slate="trousers", teal="#6B563F", wine="leather", moss="#4A3B2A",
                       bone="#C9A582", porcelain="#D8B888", gold="#9A7B3E",
                       amber="#B08A3E"),
        leg_lower=dict(slate="trousers", teal="#6B563F", wine="leather", moss="#4A3B2A",
                       bone="#C9A582", porcelain="#D8B888", gold="#9A7B3E",
                       amber="#B08A3E"),
        foot=dict(slate="boot", teal="boot_hi", wine="boot", moss="boot_hi",
                  deep="sole", bone="leather_hi", porcelain="leather",
                  gold="brass", amber="brass", candle="#D8C8A0"),
    ),
    warp=dict(
        torso=[(0.0, 1.0), (0.14, 1.10), (0.30, 1.18), (0.55, 1.04), (0.85, 1.0), (1.0, 1.02)],
        arm_upper=[(0.0, 1.2), (0.25, 1.12), (0.8, 0.98), (1.0, 1.0)],
        arm_lower=[(0.0, 1.0), (0.6, 1.04), (1.0, 1.12)],
        leg_upper=[(0.0, 1.04), (0.5, 1.06), (1.0, 1.0)],
    ),
    post=dict(torso=porter_torso, arm_upper=porter_arm_upper, arm_lower=porter_arm_lower,
              leg_upper=porter_leg_upper,
              leg_lower=lambda im, p: leg_style(im, p, "boot", top=64),
              foot=lambda im, p: foot_style(im, p, "work", seed=605)),
    with_scarf=False,
    silhouette=("Широкие плечи (1.2x) и тяжёлый низ: кожаный фартук-биб с карманом, "
                "перекрещенные ремни, заклёпки, широкий ремень с латунной пряжкой; "
                "закатанные грубые рукава и голые предплечья, тяжёлые рабочие сапоги с "
                "толстой подошвой. Силуэт грузчика — шире и массивнее базового."),
    costume_id="foyer_porter",
)


# ============================================================================
# 7. foyer_guard — Бутафор-щитоносец (Фойе, foyer.guard)
# ============================================================================


def guard_torso(img, pal):
    W, H = img.size
    lift = L.Layer((W, H))
    # neck guard + shoulder tabs
    for pts in ([(38, 34), (58, 26), (66, 40), (58, 58), (42, 54)],
                ([(122, 34), (102, 26), (94, 40), (102, 58), (118, 54)])):
        lift.poly(pts, pal["metal"], smooth=True)
        lift.line(pts[:3], pal["metal_hi"], width=0.9)
    img = paint(img, lift, seed=701, outline=1.2, rim=pal["rim"], rim_strength=0.35)

    top = L.Layer((W, H))
    # breastplate
    plate = [(52, 64), (78, 56), (106, 64), (114, 96), (112, 132), (106, 164),
             (82, 174), (54, 164), (48, 132), (46, 96)]
    top.poly(plate, pal["metal"], smooth=True)
    top.poly([(54, 66), (80, 58), (104, 66), (110, 94), (108, 128), (102, 160),
              (82, 168), (58, 160), (52, 128), (50, 94)], pal["metal_hi"], smooth=True)
    top.poly([(56, 68), (80, 60), (102, 68), (106, 92), (104, 124), (98, 154),
              (82, 162), (62, 154), (56, 124), (54, 92)], pal["metal"], smooth=True)
    # centre ridge
    top.line([(80, 60), (78, 162)], L.mix(pal["metal"], L.CANDLE, 0.5), width=1.5)
    top.line([(82, 60), (84, 162)], L.mix(pal["metal"], INK, 0.4), width=0.9)
    # rivets
    for ry in (74, 96, 118, 140, 156):
        for rx in (60, 100):
            top.ellipse(rx, ry, 1.4, 1.4, pal["metal_hi"])
            top.ellipse(rx - 0.4, ry - 0.4, 0.5, 0.5, L.CANDLE)
    # leather straps over the plate
    top.poly([(56, 78), (62, 76), (66, 168), (58, 168)], pal["leather"], smooth=True)
    top.poly([(98, 78), (104, 76), (102, 168), (94, 168)], pal["leather"], smooth=True)
    top.line([(58, 80), (62, 166)], L.mix(pal["leather"], L.CANDLE, 0.2), width=0.6)
    top.line([(100, 80), (100, 166)], L.mix(pal["leather"], L.CANDLE, 0.2), width=0.6)
    # wide belt
    belt = [(40, 150), (80, 146), (120, 150), (117, 166), (80, 162), (43, 166)]
    top.poly(belt, pal["leather"], smooth=True)
    top.poly([(72, 149), (88, 149), (88, 164), (72, 164)], (0, 0, 0, 0),
             outline=pal["brass"], width=1.4)
    img = paint(img, top, seed=702, outline=1.2, rim=pal["rim"], rim_strength=0.45,
                shade=((255, 245, 225), 55, (0, 0, 0), 60))
    return img


def guard_arm_upper(img, pal):
    lay = L.Layer(img.size)
    # pauldron: rounded dome + two overlapping lames
    p1 = [(10, 20), (12, 8), (22, 1), (42, 1), (52, 8), (54, 20), (32, 24)]
    lay.poly(p1, pal["metal"], smooth=True)
    lay.poly([(14, 6), (26, 2), (40, 2), (50, 8), (32, 15)], pal["metal_hi"], smooth=True)
    lay.line([(12, 16), (24, 21), (32, 22), (44, 21), (52, 16)], L.mix(pal["metal"], INK, 0.4),
             width=0.8)
    l1 = [(12, 20), (52, 20), (50, 32), (34, 36), (16, 32)]
    lay.poly(l1, pal["metal"], smooth=True)
    lay.line([(14, 25), (34, 29), (50, 25)], pal["metal_hi"], width=0.9)
    l2 = [(18, 32), (48, 32), (44, 42), (32, 45), (22, 42)]
    lay.poly(l2, pal["metal"], smooth=True)
    lay.line([(20, 36), (32, 39), (44, 36)], pal["metal_hi"], width=0.8)
    for (rx, ry) in ((20, 9), (32, 6), (44, 9), (20, 28), (44, 28), (26, 39), (38, 39)):
        lay.ellipse(rx, ry, 1.3, 1.3, pal["metal_hi"])
        lay.ellipse(rx - 0.35, ry - 0.35, 0.45, 0.45, L.CANDLE)
    # leather arm strap + elbow cop
    lay.poly([(13, 56), (51, 54), (51, 64), (13, 66)], pal["leather"], smooth=True)
    lay.line([(14, 58), (50, 56)], L.mix(pal["leather"], L.CANDLE, 0.2), width=0.7)
    lay.ellipse(32, 100, 11, 8, pal["metal"], outline=L.mix(pal["metal"], INK, 0.4), width=0.8)
    lay.ellipse(32, 99, 7, 5, pal["metal_hi"])
    return paint(img, lay, seed=703, outline=1.15, rim=pal["rim"], rim_strength=0.5,
                 shade=((255, 245, 225), 55, (0, 0, 0), 62))


def guard_leg_upper(img, pal):
    lay = L.Layer(img.size)
    # thigh: knee cop + two lames + leather straps (no big slab)
    lay.ellipse(36, 96, 15, 11, pal["metal"], outline=L.mix(pal["metal"], INK, 0.4), width=0.8)
    lay.ellipse(36, 94, 10, 7, pal["metal_hi"])
    lay.line([(36, 34), (35, 86)], L.mix(pal["metal"], L.CANDLE, 0.4), width=1.0)
    for (yy, w) in ((40, 30), (58, 32), (76, 30)):
        lay.poly([(36 - w / 2, yy), (36 + w / 2, yy - 1), (36 + w / 2 - 1, yy + 9),
                  (36 - w / 2 + 1, yy + 10)], pal["metal"], smooth=True)
        lay.line([(36 - w / 2 + 2, yy + 2), (36 + w / 2 - 2, yy + 1)], pal["metal_hi"], width=0.7)
    for (rx, ry) in ((26, 42), (46, 41), (25, 60), (47, 59), (28, 78), (44, 77)):
        lay.ellipse(rx, ry, 1.2, 1.2, L.CANDLE)
    lay.poly([(18, 22), (54, 20), (54, 30), (18, 32)], pal["leather"], smooth=True)
    lay.line([(19, 24), (53, 22)], L.mix(pal["leather"], L.CANDLE, 0.2), width=0.6)
    return paint(img, lay, seed=704, outline=1.0, rim=pal["rim"], rim_strength=0.4)


register(
    id="foyer_guard",
    name_ru="Бутафор-щитоносец",
    name_en="Prop Shieldbearer",
    owner="enemy",
    location="foyer",
    head="head_brute.png",
    pal=dict(
        metal="#3E454E", metal_hi="#6A737E", metal_light="#98A0AA",
        leather="#2A2118", leather_hi="#3E3226", brass="#8A7A50",
        boot="#2A2420", boot_hi="#3E3830", sole="#141210", rim="#D8E0EA",
    ),
    mapping=dict(
        ink="ink", deep="#1A1E24", slate="metal", teal="metal_hi", moss="#2E3338",
        wine="leather", ember="#5A5040", amber="#B0A070", candle="#C8CCD2",
        bone="metal_light", porcelain="#A8ADB4", gold="#8A7A50",
    ),
    tone=dict(desaturate=0.10),
    warp=dict(
        torso=[(0.0, 1.0), (0.14, 1.14), (0.30, 1.24), (0.55, 0.96), (0.85, 1.0), (1.0, 1.04)],
        arm_upper=[(0.0, 1.28), (0.22, 1.2), (0.8, 1.02), (1.0, 1.04)],
        arm_lower=[(0.0, 1.0), (0.6, 1.08), (1.0, 1.2)],
        leg_upper=[(0.0, 1.02), (0.5, 1.1), (1.0, 1.0)],
        leg_lower=[(0.0, 1.02), (0.5, 1.08), (1.0, 1.12)],
    ),
    post=dict(torso=guard_torso, arm_upper=guard_arm_upper, leg_upper=guard_leg_upper,
              arm_lower=lambda im, p: gauntlet(im, p, seed=705),
              leg_lower=lambda im, p: leg_style(im, p, "greave", seed=706, top=26),
              foot=lambda im, p: foot_style(im, p, "sabaton", seed=707)),
    with_scarf=False,
    silhouette=("Стальные наплечники в два слоя с заклёпками, кираса с центральным "
                "ребром и кожаными ремнями крест-накрест, тяжёлые латные рукавицы, "
                "набедренные и наголенные пластины, сабатоны. Самые широкие плечи в "
                "Фойе; силуэт-«башня»."),
    costume_id="foyer_guard",
)


# ============================================================================
# 8. foyer_mirror — Зеркальный двойник (Фойе, foyer.mirror_double)
# ============================================================================


def mirror_torso(img, pal):
    W, H = img.size
    top = L.Layer((W, H))
    # jagged mirror shards breaking the silhouette
    shards = [
        [(30, 66), (18, 48), (36, 52), (40, 62)],
        [(126, 96), (142, 84), (136, 110), (128, 108)],
        [(44, 150), (28, 140), (32, 162), (46, 164)],
        [(118, 170), (134, 176), (126, 192), (114, 186)],
        [(96, 44), (110, 30), (112, 46), (102, 52)],
    ]
    for s in shards:
        top.poly(s, pal["porcelain"], smooth=False)
        top.line(s[:3], pal["crack"], width=0.8)
    # cracks over the costume
    img = paint(img, top, seed=801, outline=1.2, rim=pal["rim"], rim_strength=0.5,
                shade=((255, 252, 246), 55, (0, 0, 0), 42))
    img = cracks(img, pal, 802, [
        (56, 60, 1.1, 26), (98, 72, 2.4, 30), (70, 100, 0.2, 34),
        (110, 128, 1.7, 24), (60, 146, -0.4, 26), (88, 160, 2.9, 20),
    ], color=pal["crack"], width=0.9, pale=True)
    # chipped hole at the left flank
    img = L.chip_holes(img, 803, count=2, rmin=2.0, rmax=3.6, region=(34, 112, 52, 130))
    return img


def mirror_arm_upper(img, pal):
    lay = L.Layer(img.size)
    lay.poly([(4, 20), (14, 8), (22, 22), (14, 28)], pal["porcelain"], smooth=False)
    lay.line([(6, 20), (20, 10)], pal["crack"], width=0.8)
    img = paint(img, lay, seed=804, outline=1.1, rim=pal["rim"], rim_strength=0.5)
    img = cracks(img, pal, 805, [(36, 40, 1.4, 24), (28, 80, 2.6, 18)],
                color=pal["crack"], width=0.8, pale=True)
    return img


def mirror_arm_lower(img, pal):
    lay = L.Layer(img.size)
    lay.poly([(2, 78), (12, 70), (16, 84), (6, 90)], pal["porcelain"], smooth=False)
    img = paint(img, lay, seed=806, outline=1.0, rim=pal["rim"], rim_strength=0.4)
    img = cracks(img, pal, 807, [(32, 46, 1.2, 22), (24, 86, 2.2, 16)],
                color=pal["crack"], width=0.8, pale=True)
    return img


def mirror_leg_upper(img, pal):
    lay = L.Layer(img.size)
    lay.poly([(20, 56), (10, 44), (26, 48), (28, 58)], pal["porcelain"], smooth=False)
    img = paint(img, lay, seed=808, outline=1.0, rim=pal["rim"], rim_strength=0.4)
    img = cracks(img, pal, 809, [(34, 30, 1.6, 22), (28, 90, 2.4, 24)],
                color=pal["crack"], width=0.8, pale=True)
    return img


def mirror_leg_lower(img, pal):
    lay = L.Layer(img.size)
    img = cracks(img, pal, 811, [(32, 30, 1.0, 20), (28, 70, 2.0, 18)],
                 color=pal["crack"], width=0.8, pale=True)
    shard = L.Layer(img.size)
    shard.poly([(46, 92), (58, 84), (54, 100), (48, 100)], pal["porcelain"], smooth=False)
    shard.line([(47, 93), (55, 87)], pal["crack"], width=0.7)
    return paint(img, shard, seed=813, outline=1.0, rim=pal["rim"], rim_strength=0.4)


def mirror_foot(img, pal):
    img = foot_style(img, pal, "polish", seed=812)
    lay = L.Layer(img.size)
    lay.poly([(50, 14), (64, 8), (60, 18), (52, 20)], pal["porcelain"], smooth=False)
    lay.line([(51, 15), (61, 10)], pal["crack"], width=0.7)
    return paint(img, lay, seed=814, outline=1.0, rim=pal["rim"], rim_strength=0.4)


register(
    id="foyer_mirror",
    name_ru="Зеркальный двойник",
    name_en="Mirror Double",
    owner="enemy",
    location="foyer",
    head="head.png",
    pal=dict(
        coat="#6C7A88", coat_dark="#39434E", trousers="#4A5560", vest="#5C2630",
        porcelain="#E8EDF2", ivory="#F2F6FA", trim="#A8B4C0", trim_dark="#6A7888",
        trim_hi="#E8F2FA", leather="#2A3138", boot="#3A4550", boot_hi="#5A6878",
        sole="#1A2028", crack="#5A6A7A", crack_hi="#F2F6FA", rim="#CFE2F5",
        metal="#8A98A8", metal_hi="#C8D4E0",
    ),
    mapping=dict(
        ink="#080A0E", deep="coat_dark", slate="coat", teal="#7A8794", moss="#4A5560",
        wine="vest", ember="#7A8898", amber="#C8D2DC", candle="#F2F6FA",
        bone="porcelain", porcelain="ivory", gold="trim",
    ),
    tone=dict(desaturate=0.35, value=1.02, contrast=1.02),
    warp=dict(
        torso=[(0.0, 1.0), (0.2, 0.98), (0.5, 0.94), (0.85, 0.98), (1.0, 1.0)],
        arm_upper=[(0.0, 1.0), (0.5, 0.95), (1.0, 0.94)],
        arm_lower=[(0.0, 1.0), (0.55, 0.97), (1.0, 1.02)],
        leg_upper=[(0.0, 1.0), (0.5, 0.96), (1.0, 0.96)],
        leg_lower=[(0.0, 1.0), (0.55, 0.96), (1.0, 1.02)],
    ),
    post=dict(torso=mirror_torso, arm_upper=mirror_arm_upper, arm_lower=mirror_arm_lower,
              leg_upper=mirror_leg_upper, leg_lower=mirror_leg_lower,
              foot=mirror_foot),
    with_scarf=False,
    silhouette=("Копия героя, но холодная: фарфорово-стальной сюртук с серо-синими "
                "тенями, тёмно-винный жилет, трещины по всему костюму и осколки "
                "зеркала, торчащие из плеч и подола; без шарфа. Силуэт — герой плюс "
                "колючие осколки."),
    costume_id="foyer_mirror",
)


# ============================================================================
# 9. opera_conductor — Дирижёр «Мэтр Такт» (Опера, opera.conductor)
# ============================================================================


def conductor_torso(img, pal):
    W, H = img.size
    lift = L.Layer((W, H))
    # very long slim tails ending in sharp points
    left = [(44, 148), (60, 156), (68, 168), (64, 186), (56, 208), (38, 208),
            (30, 192), (32, 172), (36, 156)]
    right = [(116, 148), (100, 156), (92, 168), (96, 186), (104, 208), (122, 208),
             (130, 192), (128, 172), (124, 156)]
    for pts in (left, right):
        lift.poly(pts, pal["coat"], smooth=True)
        edge = L.catmull_rom(pts, closed=True, samples=8)
        lift.line(edge + [edge[0]], L.mix(pal["coat"], INK, 0.5), width=1.0)
        lift.line([pts[3], pts[4], pts[5]], L.mix(pal["coat"], pal["ivory"], 0.18), width=0.8)
    # waist seam over the base belt
    lift.poly([(48, 150), (80, 146), (112, 150), (112, 164), (80, 160), (48, 164)],
              pal["coat"], smooth=True)
    lift.line([(50, 162), (80, 158), (110, 162)], L.mix(pal["coat"], L.CANDLE, 0.2), width=0.7)

    top = L.Layer((W, H))
    # tall thin collar
    for pts in ([(58, 72), (50, 48), (48, 28), (56, 22), (64, 40), (66, 62)],
                ([(102, 72), (110, 48), (112, 28), (104, 22), (96, 40), (94, 62)])):
        lift.poly(pts, pal["coat"], smooth=True)
        lift.line(pts[:4], pal["trim"], width=0.8)
        lift.line([pts[3], pts[4], pts[5]], pal["ivory"], width=0.9)
    # ivory stock
    top.poly([(74, 50), (80, 47), (86, 50), (87, 64), (80, 78), (73, 64)], pal["ivory"], smooth=True)
    top.line([(76, 54), (78, 68), (80, 76)], L.mix(pal["ivory"], INK, 0.3), width=0.6)
    top.line([(84, 54), (82, 68), (80, 76)], L.mix(pal["ivory"], INK, 0.3), width=0.6)
    # one slim row of gold buttons
    btn_rows(top, (80,), (94, 110, 126), pal["trim"], pal["trim_hi"], r=2.2)
    top.line([(80, 84), (79, 146)], L.mix(pal["coat"], L.CANDLE, 0.18), width=0.7)
    img = paint(img, lift, seed=901, outline=1.3, rim=pal["rim"], rim_strength=0.3)
    img = paint(img, top, seed=911, outline=1.1, rim=pal["rim"], rim_strength=0.4)
    return img


def conductor_arm_upper(img, pal):
    lay = L.Layer(img.size)
    lay.line([(16, 26), (48, 24)], L.mix(pal["coat"], L.CANDLE, 0.28), width=0.8)
    lay.line([(15, 106), (49, 104)], pal["trim"], width=1.0)
    return paint(img, lay, seed=902, outline=1.0, rim=pal["rim"], rim_strength=0.4)


def conductor_arm_lower(img, pal):
    lay = L.Layer(img.size)
    lay.line([(15, 40), (42, 38.6)], pal["trim"], width=1.1)
    btn(lay, 28, 46, pal["trim"], pal["trim_hi"], r=1.5)
    lay.line([(17, 78), (16, 95), (20, 104)], L.mix(pal["ivory"], pal["coat"], 0.25), width=0.55)
    lay.line([(37, 80), (38, 95), (35, 104)], L.mix(pal["ivory"], pal["coat"], 0.25), width=0.55)
    return paint(img, lay, seed=903, outline=1.0)


def conductor_leg_upper(img, pal):
    lay = L.Layer(img.size)
    lay.line([(26, 34), (24, 76), (26, 120)], L.mix(pal["trousers"], INK, 0.35), width=0.7)
    lay.line([(44, 36), (42, 78), (44, 122)], L.mix(pal["trousers"], L.CANDLE, 0.18), width=0.6)
    return clipped(img, lay, seed=904)


register(
    id="opera_conductor",
    name_ru="Дирижёр «Мэтр Такт»",
    name_en="The Conductor",
    owner="enemy",
    location="opera",
    head="head_staff.png",
    pal=dict(
        coat="#0F1116", coat_dark="#08090C", trousers="#101218",
        trim="#B08A3E", trim_dark="#7A5E2A", trim_hi="#E0A45C",
        ivory="#F0E9DC", leather="#120F0C", boot="#0E0C0A", boot_hi="#2A2420",
        sole="#080808", rim="#FFE3B0", wine="#3C141C",
    ),
    mapping=dict(
        ink="ink", deep="coat_dark", slate="coat", teal="#1A1C22", moss="#23201C",
        wine="wine", ember="#6A2A26", amber="trim", candle="trim_hi",
        bone="ivory", porcelain="#F7F2E8", gold="trim_dark",
    ),
    part_mapping=dict(
        arm_lower=dict(wine="coat", bone="ivory", porcelain="#F7F2E8", moss="trim", gold="trim"),
        leg_upper=dict(slate="trousers", teal="#181A20", wine="coat", moss="#1E1C18",
                       bone="#DED2BC", porcelain="#E8DEC8", gold="trim_dark"),
        leg_lower=dict(slate="trousers", teal="#181A20", wine="coat", moss="#1E1C18",
                       bone="#DED2BC", porcelain="#E8DEC8", gold="trim_dark"),
        foot=dict(slate="boot", teal="boot_hi", wine="boot", moss="boot", deep="sole",
                  bone="ivory", porcelain="#F0E6D2", gold="trim_dark", amber="trim"),
    ),
    warp=dict(
        torso=[(0.0, 1.0), (0.14, 0.88), (0.30, 0.84), (0.55, 0.80), (0.85, 0.94), (1.0, 1.0)],
        arm_upper=[(0.0, 0.92), (0.3, 0.86), (1.0, 0.9)],
        arm_lower=[(0.0, 0.95), (0.5, 0.9), (1.0, 0.94)],
        leg_upper=[(0.0, 0.96), (0.4, 0.9), (1.0, 0.92)],
        leg_lower=[(0.0, 0.96), (0.5, 0.92), (1.0, 0.96)],
    ),
    post=dict(torso=conductor_torso, arm_upper=conductor_arm_upper,
              arm_lower=conductor_arm_lower, leg_upper=conductor_leg_upper,
              leg_lower=lambda im, p: leg_style(im, p, "boot", top=46),
              foot=lambda im, p: foot_style(im, p, "slim", seed=905)),
    with_scarf=False,
    silhouette=("Очень тонкий вытянутый силуэт (плечи 0.85x, талия 0.8x): чёрный фрак с "
                "длинными острыми фалдами, высокий воротник с белой манишкой-стоком, "
                "одна линия золотых пуговиц, белые перчатки, узкие брюки, остроносые "
                "туфли. Самый узкий набор Опера."),
    costume_id="opera_conductor",
)


# ============================================================================
# 10. opera_violinist — Скрипач «Первая скрипка» (Опера, opera.violinist)
# ============================================================================


def violinist_torso(img, pal):
    W, H = img.size
    lift = L.Layer((W, H))
    # worn, shorter torn tails
    left = [(36, 156), (58, 164), (66, 176), (60, 194), (46, 205), (30, 202), (26, 184), (30, 168)]
    right = [(124, 156), (102, 164), (94, 176), (100, 194), (114, 205), (130, 202), (134, 184), (130, 168)]
    for pts in (left, right):
        lift.poly(pts, pal["coat"], smooth=True)
        edge = L.catmull_rom(pts, closed=True, samples=8)
        lift.line(edge + [edge[0]], L.mix(pal["coat"], INK, 0.45), width=1.0)
    lift.line([(80, 172), (78, 206)], pal["trim_dark"], width=0.7)
    img = paint(img, lift, seed=1001, outline=1.3, rim=pal["rim"], rim_strength=0.35)

    top = L.Layer((W, H))
    # asymmetric padded shoulder: one raised pad on the visible side
    top.poly([(40, 48), (30, 34), (42, 28), (56, 38), (54, 54), (46, 58)], pal["coat"],
             smooth=True)
    top.line([(41, 48), (33, 36), (43, 32), (54, 40)], pal["trim"], width=0.9)
    top.line([(56, 52), (110, 46)], L.mix(pal["coat"], L.CANDLE, 0.2), width=0.7)
    # the bow-strap across the chest: amber strap that reads as a violin bow
    top.poly([(44, 60), (52, 56), (110, 128), (104, 134)], pal["bow"], smooth=True)
    top.line([(46, 60), (106, 130)], pal["bow_hi"], width=0.9)
    top.line([(50, 62), (108, 128)], L.mix(pal["bow"], INK, 0.35), width=0.6)
    # bow frog + tip
    top.poly([(104, 128), (113, 122), (117, 130), (108, 136)], pal["gold"], smooth=False)
    top.poly([(42, 58), (48, 54), (51, 62), (45, 66)], pal["gold"], smooth=False)
    # worn collar + ivory shirt
    top.poly([(66, 50), (80, 46), (94, 50), (92, 62), (80, 68), (68, 62)], pal["ivory"],
             smooth=True)
    top.line([(68, 52), (80, 66), (92, 52)], L.mix(pal["ivory"], pal["coat"], 0.35), width=0.6)
    # mismatched buttons + old patch
    btn_rows(top, (76,), (88, 110, 132), pal["trim"], pal["trim_hi"], r=2.2)
    top.poly([(92, 104), (110, 100), (114, 122), (98, 126)], L.mix(pal["coat"], pal["ivory"], 0.28),
             smooth=True)
    top.line([(94, 106), (110, 102), (112, 120)], pal["trim_dark"], width=0.7)
    for i in range(4):
        top.line([(95 + i * 3, 108), (97 + i * 3, 120)], L.rgba(pal["thread"], 120), width=0.45)
    # scuffs
    for (sx, sy, ex, ey) in ((58, 78, 66, 86), (100, 140, 108, 148), (56, 132, 64, 140)):
        top.line([(sx, sy), (ex, ey)], L.mix(pal["coat"], L.CANDLE, 0.22), width=0.6)
    img = paint(img, top, seed=1002, outline=1.2, rim=pal["rim"], rim_strength=0.4)
    return img


def violinist_arm_upper(img, pal):
    lay = L.Layer(img.size)
    lay.line([(15, 30), (49, 28)], L.mix(pal["coat"], L.CANDLE, 0.2), width=0.7)
    # elbow patch
    lay.poly([(14, 70), (34, 68), (36, 86), (16, 88)], L.mix(pal["coat"], pal["ivory"], 0.22),
             smooth=True)
    for i in range(3):
        lay.line([(16, 73 + i * 4), (33, 71 + i * 4)], L.rgba(pal["thread"], 130), width=0.45)
    lay.line([(15, 106), (49, 104)], pal["trim"], width=1.0)
    return paint(img, lay, seed=1003, outline=1.1, rim=pal["rim"], rim_strength=0.4)


def violinist_arm_lower(img, pal):
    lay = L.Layer(img.size)
    lay.line([(16, 40), (42, 38.6)], L.mix(pal["coat"], pal["candle"], 0.3), width=0.9)
    lay.line([(15, 78), (38, 76)], pal["trim_dark"], width=0.7)
    lay.poly([(12, 88), (30, 86), (32, 98), (14, 100)], L.mix(pal["coat"], pal["ivory"], 0.2),
             smooth=True)
    return paint(img, lay, seed=1004, outline=1.0, rim=pal["rim"], rim_strength=0.35)


register(
    id="opera_violinist",
    name_ru="Скрипач «Первая скрипка»",
    name_en="The First Violin",
    owner="enemy",
    location="opera",
    head="head.png",
    pal=dict(
        coat="#3A2A20", coat_dark="#241A14", trousers="#2E2118",
        trim="#A87A3E", trim_dark="#6E4E28", trim_hi="#C99A5C",
        ivory="#D9CDB8", leather="#241A12", boot="#2A1E14", boot_hi="#4A3728",
        sole="#100C0A", bow="#C99A5C", bow_hi="#E8C888", gold="#C9A45C",
        rim="#FFE3B0", thread="#D9C8A0",
    ),
    mapping=dict(
        ink="ink", deep="coat_dark", slate="coat", teal="#4A3728", moss="#3C3A28",
        wine="#5A2A22", ember="#8A4A28", amber="#C99A5C", candle="#FFE9BE",
        bone="#D9CDB8", porcelain="#E8DECC", gold="trim",
    ),
    part_mapping=dict(
        arm_lower=dict(wine="coat", bone="ivory", porcelain="#E8DECC", moss="trim",
                       gold="trim"),
        leg_upper=dict(slate="trousers", teal="#3A2A20", wine="leather", moss="#3C3A28",
                       bone="#D9CDB8", porcelain="#E8DECC", gold="trim_dark"),
        leg_lower=dict(slate="trousers", teal="#3A2A20", wine="leather", moss="#3C3A28",
                       bone="#D9CDB8", porcelain="#E8DECC", gold="trim_dark"),
        foot=dict(slate="boot", teal="boot_hi", wine="boot", moss="boot", deep="sole",
                  bone="ivory", porcelain="#E8DECC", gold="trim_dark", amber="trim"),
    ),
    tone=dict(desaturate=0.08, value=0.98),
    warp=dict(
        torso=[(0.0, 1.0), (0.14, 1.06), (0.30, 1.04), (0.55, 0.96), (0.85, 1.0), (1.0, 1.0)],
        arm_upper=[(0.0, 1.04), (0.3, 1.0), (1.0, 0.96)],
        arm_lower=[(0.0, 1.0), (0.5, 1.0), (1.0, 1.08)],
        leg_upper=[(0.0, 1.0), (0.4, 0.94), (1.0, 0.94)],
        leg_lower=[(0.0, 0.98), (0.5, 0.94), (1.0, 0.98)],
    ),
    post=dict(torso=violinist_torso, arm_upper=violinist_arm_upper,
              arm_lower=violinist_arm_lower,
              leg_upper=lambda im, p: leg_style(im, p, "worn", seed=1005, top=36),
              leg_lower=lambda im, p: leg_style(im, p, "worn", seed=1006, top=64),
              foot=lambda im, p: foot_style(im, p, "work", seed=1007)),
    with_scarf=False,
    silhouette=("Поношенный тёмно-коричневый фрак: один плечевой валик поднят "
                "асимметрично, через грудь — янтарный ремень-смычок с колодкой и "
                "кончиком, рваные короткие фалды, заплаты и потёртости, тяжёлые "
                "стоптанные туфли."),
    costume_id="opera_violinist",
)


# ============================================================================
# 11. opera_chandelier — Люстра-обманка «Погасшая» (Опера, opera.chandelier)
# ============================================================================


def chandelier_torso(img, pal):
    W, H = img.size
    top = L.Layer((W, H))
    # brass hoop around the torso (left/right arcs seen from the front)
    top.arc(80, 96, 58, 22, 168, 372, pal["brass"], width=2.0)
    top.arc(80, 96, 58, 22, 168, 372, pal["brass_hi"], width=0.7)
    top.arc(80, 142, 50, 18, 172, 368, pal["brass"], width=1.8)
    top.arc(80, 142, 50, 18, 172, 368, L.mix(pal["brass"], L.CANDLE, 0.4), width=0.6)
    # candle cups on the hoop
    for (cx, cy) in ((22, 96), (138, 96), (30, 142), (130, 142)):
        top.ellipse(cx, cy, 3.6, 2.2, pal["brass"])
        top.ellipse(cx, cy - 1.2, 2.6, 1.2, pal["brass_hi"])
    # three candle stubs (shoulders + chest), melted wax running down
    for (cx, cy, hh, rr) in ((34, 48, 16, 4.2), (126, 46, 18, 4.4), (66, 34, 14, 3.9)):
        candle(top, cx, cy, hh, rr, pal["wax"], L.mix(pal["wax"], INK, 0.35), pal["flame"])
    wax_drips(top, 26, 136, 60, pal["wax"], pal["wax_hi"], count=7, seed=1101, lo=6.0, hi_ln=22.0)
    wax_drips(top, 34, 126, 150, pal["wax"], pal["wax_hi"], count=5, seed=1102, lo=5.0, hi_ln=16.0)
    # soot + ember specks
    for (sx, sy, sr) in ((48, 112, 12), (110, 150, 14), (78, 80, 9), (36, 168, 10)):
        top.ellipse(sx, sy, sr, sr * 0.8, L.rgba(pal["soot"], 120))
    for i in range(9):
        ex = 30 + (i * 13) % 100
        ey = 60 + (i * 37) % 130
        top.ellipse(ex, ey, 1.2, 1.2, L.rgba(pal["ember"], 210))
    img = paint(img, top, seed=1103, outline=1.2, rim=pal["rim"], rim_strength=0.5,
                shade=((255, 226, 170), 60, (0, 0, 0), 70))
    # charred ragged hem and holes
    img = L.ragged_bottom(img, 1104, amount=10, region=(0.0, 0.36), side="bottom")
    img = L.ragged_bottom(img, 1105, amount=10, region=(0.64, 1.0), side="bottom")
    img = L.chip_holes(img, 1106, count=4, rmin=1.5, rmax=3.5, region=(40, 70, 120, 190))
    return img


def chandelier_arm_upper(img, pal):
    lay = L.Layer(img.size)
    # brass ring cuff at the elbow + wax drips
    lay.arc(32, 100, 22, 6, 0, 360, pal["brass"], width=1.8)
    lay.arc(32, 100, 22, 6, 190, 350, pal["brass_hi"], width=0.6)
    wax_drips(lay, 12, 52, 40, pal["wax"], pal["wax_hi"], count=4, seed=1107, lo=4.0, hi_ln=13.0)
    wax_drips(lay, 14, 50, 76, pal["wax"], pal["wax_hi"], count=3, seed=1108, lo=3.0, hi_ln=9.0)
    img = paint(img, lay, seed=1109, outline=1.1, rim=pal["rim"], rim_strength=0.45)
    return img


def chandelier_arm_lower(img, pal):
    lay = L.Layer(img.size)
    lay.arc(28, 82, 20, 5.5, 0, 360, pal["brass"], width=1.6)
    wax_drips(lay, 10, 46, 50, pal["wax"], pal["wax_hi"], count=4, seed=1110, lo=4.0, hi_ln=12.0)
    img = paint(img, lay, seed=1111, outline=1.0, rim=pal["rim"], rim_strength=0.4)
    img = L.chip_holes(img, 1112, count=3, rmin=1.4, rmax=3.0, region=(10, 40, 46, 100))
    return img


def chandelier_leg_upper(img, pal):
    lay = L.Layer(img.size)
    wax_drips(lay, 16, 52, 40, pal["wax"], pal["wax_hi"], count=4, seed=1113, lo=4.0, hi_ln=14.0)
    wax_drips(lay, 18, 50, 104, pal["wax"], pal["wax_hi"], count=3, seed=1114, lo=3.0, hi_ln=8.0)
    img = paint(img, lay, seed=1115, outline=1.0, rim=pal["rim"], rim_strength=0.35)
    return img


register(
    id="opera_chandelier",
    name_ru="Люстра-обманка «Погасшая»",
    name_en="The Burnt Chandelier",
    owner="enemy",
    location="opera",
    head="head_staff.png",
    pal=dict(
        coat="#1A1612", coat_dark="#100D0A", trousers="#181410",
        brass="#A07830", brass_hi="#E0A45C", wax="#D8C8A8", wax_hi="#FFE3B0",
        flame="#FFD27A", ember="#C4552E", soot="#0E0C0A", trim="#A07830",
        trim_dark="#6A4E1E", trim_hi="#E0A45C", boot="#1A1512", boot_hi="#2E251C",
        sole="#080606", rim="#FFB860", metal="#A07830", metal_hi="#E0A45C",
    ),
    mapping=dict(
        ink="ink", deep="coat_dark", slate="coat", teal="#2A231C", moss="#22201A",
        wine="#4A2418", ember="#C4552E", amber="#E0A45C", candle="#FFD27A",
        bone="#4A4238", porcelain="#6A5F50", gold="brass",
    ),
    tone=dict(desaturate=0.15, value=0.97, contrast=1.05),
    warp=dict(
        torso=[(0.0, 1.0), (0.15, 1.1), (0.32, 1.14), (0.55, 1.0), (0.85, 1.02), (1.0, 1.0)],
        arm_upper=[(0.0, 1.06), (0.4, 1.0), (1.0, 1.0)],
        leg_upper=[(0.0, 1.0), (0.35, 1.05), (0.8, 0.97), (1.0, 0.96)],
    ),
    post=dict(torso=chandelier_torso, arm_upper=chandelier_arm_upper,
              arm_lower=chandelier_arm_lower, leg_upper=chandelier_leg_upper,
              leg_lower=lambda im, p: leg_style(im, p, "melt", seed=1116, top=36),
              foot=lambda im, p: foot_style(im, p, "melt", seed=1117)),
    with_scarf=False,
    silhouette=("Обгоревший оплавленный костюм: латунные обручи-кольца вокруг торса, "
                "три свечных огарка с огоньками на плечах и груди, потёки воска по "
                "рукавам и подолу, сажа и угли, рваный обугленный низ. Силуэт с "
                "торчащими кольцами и свечами — не спутать с человеком."),
    costume_id="opera_chandelier",
)







# ============================================================================
# 12. circus_juggler — Жонглёр «Трибль» (Цирк, circus.juggler)
# ============================================================================


def juggler_torso(img, pal):
    W, H = img.size
    lay = L.Layer((W, H))
    # diagonal asymmetric stripes
    dx = 26
    for (a, b) in ((-4, 6), (14, 22), (38, 44), (60, 74), (96, 102), (118, 128), (142, 154)):
        lay.poly([(a, 0), (b, 0), (b + dx, H), (a + dx, H)], pal["ivory"])
    img = clipped_op(img, lay, opacity=0.62, seed=1201)
    top = L.Layer((W, H))
    # pointed collar
    top.poly([(64, 48), (80, 44), (96, 48), (86, 60), (80, 64), (74, 60)], pal["coat"], smooth=True)
    top.line([(66, 50), (80, 62), (94, 50)], pal["trim"], width=0.8)
    # belt with three bells
    belt = [(40, 152), (80, 148), (120, 152), (117, 166), (80, 162), (43, 166)]
    top.poly(belt, pal["belt"], smooth=True)
    top.line([(42, 154), (80, 150), (118, 154)], pal["trim"], width=0.7)
    top.ellipse(80, 158, 5.0, 4.0, pal["trim"], outline=INK, width=0.6)
    top.ellipse(80, 158, 2.0, 1.6, pal["trim_hi"])
    for bx in (58, 102):
        top.line([(bx, 156), (bx, 164)], pal["trim_dark"], width=0.9)
        top.poly([(bx - 4, 164), (bx - 2.6, 156), (bx + 2.6, 156), (bx + 4, 164)],
                 pal["trim"], smooth=True)
        top.ellipse(bx, 164.4, 3.8, 1.2, pal["trim_dark"])
        top.ellipse(bx, 165, 0.8, 0.8, pal["trim_hi"])
    # small tails + gold edge
    top.poly([(45, 166), (63, 174), (58, 196), (40, 190)], pal["coat_dark"], smooth=True)
    top.poly([(115, 166), (97, 174), (102, 196), (120, 190)], pal["coat_dark"], smooth=True)
    top.line([(42, 168), (58, 176), (56, 192)], pal["trim"], width=0.7)
    top.line([(118, 168), (102, 176), (104, 192)], pal["trim"], width=0.7)
    img = paint(img, top, seed=1202, outline=1.2, rim=pal["rim"], rim_strength=0.4)
    return img


def juggler_arm_upper(img, pal):
    lay = L.Layer(img.size)
    # puffed short sleeve (flares above the elbow, then tapers into the arm)
    puff = [(15, 26), (25, 21), (41, 21), (50, 27), (51, 36), (47, 42), (41, 45),
            (32, 46), (22, 44), (16, 39), (13, 33)]
    lay.poly(puff, L.mix(pal["coat"], pal["ivory"], 0.62), smooth=True)
    lay.line([(17, 29), (26, 24), (41, 24), (49, 30)], pal["trim"], width=0.9)
    lay.line([(15, 39), (32, 45), (48, 39)], L.mix(pal["ivory"], pal["trim"], 0.5), width=0.7)
    for i in range(3):
        lay.line([(21 + i * 9, 26), (19 + i * 9, 42)], L.mix(pal["coat"], INK, 0.28), width=0.5)
    lay.line([(15, 100), (49, 98)], pal["trim"], width=1.0)
    return paint(img, lay, seed=1203, outline=1.1, rim=pal["rim"], rim_strength=0.4)


def juggler_arm_lower(img, pal):
    lay = L.Layer(img.size)
    trumpet_cuff(lay, 15, 41, 71, 82, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5),
                 flare=4.0, n=5)
    trumpet_cuff(lay, 16, 40, 81, 88, pal["trim"], pal["trim_hi"], flare=3.5, n=4)
    lay.line([(15, 46), (41, 44.5)], pal["trim"], width=0.9)
    return paint(img, lay, seed=1204, outline=1.1, rim=pal["rim"], rim_strength=0.4)


def juggler_leg_upper(img, pal):
    lay = L.Layer((img.width, img.height))
    stripe_bands(lay, img.size, [(2, 13), (26, 34), (50, 62)], pal["ivory"], slant=0.0)
    img = clipped_op(img, lay, opacity=0.6, seed=1205)
    lay2 = L.Layer(img.size)
    lay2.line([(24, 28), (22, 72), (26, 120)], L.mix(pal["coat"], INK, 0.3), width=0.6)
    return clipped(img, lay2, seed=1206)


def juggler_leg_lower(img, pal):
    lay = L.Layer((img.width, img.height))
    stripe_bands(lay, img.size, [(4, 16), (28, 38), (52, 60)], pal["ivory"], slant=0.0)
    img = clipped_op(img, lay, opacity=0.58, seed=1207)
    lay2 = L.Layer(img.size)
    lay2.arc(32, 96, 17, 4.2, 0, 360, pal["trim"], width=1.6)
    return paint(img, lay2, seed=1208, outline=1.1, rim=pal["rim"], rim_strength=0.4)


register(
    id="circus_juggler",
    name_ru="Жонглёр «Трибль»",
    name_en="The Juggler",
    owner="enemy",
    location="circus",
    head="head.png",
    pal=dict(
        coat="#5C2630", coat_dark="#3A1218", trousers="#5C2630",
        ivory="#EFE4CC", trim="#C9A45C", trim_dark="#8A6A2E", trim_hi="#FFE3B0",
        belt="#4A1622", boot="#3A1A20", boot_hi="#6E3440", sole="#1A0C10",
        rim="#FFD9A0",
    ),
    mapping=dict(
        ink="ink", deep="coat_dark", slate="coat", teal="#7A3340", moss="#4E3A2E",
        wine="trim", ember="#B4552E", amber="#D8B46A", candle="#FFF4D8",
        bone="ivory", porcelain="#F6EFE0", gold="trim_dark",
    ),
    part_mapping=dict(
        arm_lower=dict(wine="coat", bone="ivory", porcelain="#F6EFE0", moss="trim"),
        leg_upper=dict(slate="coat", teal="#7A3340", wine="trim", moss="#4E3A2E",
                       bone="#EFE4CC", porcelain="#F6EFE0", gold="trim_dark"),
        leg_lower=dict(slate="coat", teal="#7A3340", wine="trim", moss="#4E3A2E",
                       bone="#EFE4CC", porcelain="#F6EFE0", gold="trim_dark"),
        foot=dict(slate="boot", teal="boot_hi", wine="boot", moss="boot", deep="sole",
                  bone="ivory", porcelain="#F6EFE0", gold="trim_dark", amber="trim"),
    ),
    tone=dict(desaturate=0.10, value=0.99),
    warp=dict(
        torso=[(0.0, 1.0), (0.16, 0.96), (0.32, 0.94), (0.55, 0.86), (0.85, 0.94), (1.0, 0.98)],
        arm_upper=[(0.0, 1.14), (0.3, 1.0), (0.8, 0.92), (1.0, 0.94)],
        arm_lower=[(0.0, 0.95), (0.5, 0.9), (1.0, 0.96)],
        leg_upper=[(0.0, 1.0), (0.4, 0.9), (1.0, 0.88)],
        leg_lower=[(0.0, 0.94), (0.5, 0.88), (1.0, 0.92)],
    ),
    post=dict(torso=juggler_torso, arm_upper=juggler_arm_upper, arm_lower=juggler_arm_lower,
              leg_upper=juggler_leg_upper, leg_lower=juggler_leg_lower,
              foot=lambda im, p: foot_style(im, p, "curl", seed=1209)),
    with_scarf=False,
    silhouette=("Лёгкий узкий силуэт (талия 0.86x) с диагональными полосами вино/крем, "
                "острым воротником, поясом с тремя бубенцами и хвостиками; рюши на "
                "манжетах, полосатые чулки, загнутые кверху остроносые туфли с "
                "бубенцом. Самый «прыгучий» силуэт Цирка."),
    costume_id="circus_juggler",
)


# ============================================================================
# 13. circus_strongman — Силач «Штанга» (Цирк, circus.strongman)
# ============================================================================


def strong_torso(img, pal):
    W, H = img.size
    # leopard singlet
    img = leopard_pass(img, pal, 1301, count=30, scale=1.1, opacity=0.92)
    top = L.Layer((W, H))
    # massive belt: burgundy with gold buckle
    belt = [(30, 146), (80, 140), (130, 146), (128, 172), (80, 168), (32, 172)]
    top.poly(belt, pal["belt"], smooth=True)
    top.line([(32, 148), (80, 142), (128, 148)], L.mix(pal["belt"], L.CANDLE, 0.3), width=1.0)
    top.poly([(66, 145), (94, 145), (94, 170), (66, 170)], (0, 0, 0, 0),
             outline=pal["trim"], width=2.0)
    top.poly([(74, 149), (86, 149), (86, 166), (74, 166)], pal["trim"], smooth=False)
    top.poly([(77, 152), (83, 152), (83, 163), (77, 163)], L.mix(pal["trim"], INK, 0.35),
             smooth=False)
    # V-neck: skin chest
    top.poly([(64, 52), (80, 46), (96, 52), (80, 92)], pal["skin"], smooth=True)
    top.line([(66, 54), (80, 90)], L.mix(pal["skin"], INK, 0.35), width=0.8)
    top.line([(94, 54), (80, 90)], L.mix(pal["skin"], INK, 0.35), width=0.8)
    top.line([(80, 58), (79, 84)], L.mix(pal["skin"], L.CANDLE, 0.3), width=0.8)
    # shoulder seams + muscle shading
    top.line([(48, 60), (58, 90), (54, 130)], L.mix(pal["spot"], INK, 0.2), width=0.9)
    top.line([(112, 60), (102, 90), (106, 130)], L.mix(pal["spot"], INK, 0.2), width=0.9)
    top.line([(58, 96), (70, 108), (80, 112)], L.mix(pal["skin"], L.CANDLE, 0.35), width=0.8)
    # wrist/arm straps over the singlet edge
    top.line([(40, 78), (46, 96)], pal["leather"], width=2.0)
    top.line([(120, 78), (114, 96)], pal["leather"], width=2.0)
    img = paint(img, top, seed=1302, outline=1.2, rim=pal["rim"], rim_strength=0.5)
    return img


def strong_arm_upper(img, pal):
    lay = L.Layer(img.size)
    # bronze muscle contours (bare arms) + wrist band
    lay.line([(24, 20), (20, 50), (24, 84)], L.mix(pal["skin"], L.CANDLE, 0.3), width=1.0)
    lay.line([(40, 22), (43, 52), (40, 86)], L.mix(pal["skin"], INK, 0.3), width=0.8)
    lay.line([(26, 78), (38, 84)], L.mix(pal["skin"], INK, 0.3), width=0.7)
    lay.poly([(12, 96), (52, 94), (52, 106), (12, 108)], pal["leather"], smooth=True)
    lay.line([(13, 98), (51, 96)], L.mix(pal["leather"], L.CANDLE, 0.25), width=0.7)
    return paint(img, lay, seed=1303, outline=1.05, rim=pal["rim"], rim_strength=0.45)


def strong_arm_lower(img, pal):
    lay = L.Layer(img.size)
    lay.line([(18, 22), (16, 52), (20, 78)], L.mix(pal["skin"], L.CANDLE, 0.28), width=0.9)
    lay.line([(40, 30), (42, 56), (38, 80)], L.mix(pal["skin"], INK, 0.3), width=0.7)
    # leather wrist band
    lay.poly([(10, 84), (46, 82), (46, 96), (10, 98)], pal["leather"], smooth=True)
    lay.line([(11, 86), (45, 84)], L.mix(pal["leather"], L.CANDLE, 0.3), width=0.7)
    return paint(img, lay, seed=1304, outline=1.0, rim=pal["rim"], rim_strength=0.4)


def strong_leg_upper(img, pal):
    # leopard on the upper thigh (singlet), bare below
    lay = L.Layer((img.width, img.height))
    lay.rect(0, 0, img.width, 74, (255, 255, 255, 255))
    img = leopard_pass(img, pal, 1305, count=14, scale=1.0,
                       region=lay.image(), opacity=0.92)
    lay2 = L.Layer(img.size)
    lay2.line([(28, 80), (26, 120)], L.mix(pal["skin"], L.CANDLE, 0.3), width=1.0)
    lay2.line([(44, 84), (43, 122)], L.mix(pal["skin"], INK, 0.3), width=0.8)
    return clipped(img, lay2, seed=1306)


def strong_leg_lower(img, pal):
    lay = L.Layer(img.size)
    lay.line([(26, 24), (24, 70), (28, 112)], L.mix(pal["skin"], L.CANDLE, 0.3), width=1.0)
    lay.line([(40, 30), (42, 74), (38, 112)], L.mix(pal["skin"], INK, 0.3), width=0.8)
    lay.line([(30, 58), (40, 64)], L.mix(pal["skin"], L.CANDLE, 0.25), width=0.8)
    return clipped(img, lay, seed=1307)


register(
    id="circus_strongman",
    name_ru="Силач «Штанга»",
    name_en="The Strongman",
    owner="enemy",
    location="circus",
    head="head_brute.png",
    pal=dict(
        skin="#A8763E", skin_hi="#C99A62", leopard="#C9A45C", spot="#3A2A18",
        belt="#4A1622", belt_hi="#6E2430", trim="#C9A45C", trim_dark="#8A6A2E",
        trim_hi="#FFE3B0", leather="#3A2A1C", boot="#3A2A1C", boot_hi="#5A4030",
        sole="#1A120C", rim="#FFD9A0",
    ),
    mapping=dict(
        ink="ink", deep="#2A1E12", slate="leopard", teal="#B08A4E", moss="#8A6A3E",
        wine="belt", ember="#A85A2E", amber="#D8B46A", candle="#FFE3B0",
        bone="skin", porcelain="skin_hi", gold="trim",
    ),
    part_mapping=dict(
        arm_upper=dict(slate="skin", teal="skin_hi", deep="#2A1E12", moss="#8A6A3E",
                       wine="leather", ember="#A85A2E", amber="#D8B46A",
                       candle="#FFE3B0", bone="skin", porcelain="skin_hi", gold="trim"),
        arm_lower=dict(slate="skin", teal="skin_hi", deep="#2A1E12", moss="#8A6A3E",
                       wine="leather", ember="#A85A2E", amber="#D8B46A",
                       candle="#FFE3B0", bone="skin", porcelain="skin_hi", gold="trim"),
        leg_upper=dict(slate="leopard", teal="#B08A4E", wine="belt", moss="#8A6A3E",
                       bone="skin", porcelain="skin_hi", gold="trim"),
        leg_lower=dict(slate="leopard", teal="#B08A4E", wine="leather", moss="#8A6A3E",
                       bone="skin", porcelain="skin_hi", gold="trim"),
        foot=dict(slate="skin", teal="skin_hi", wine="skin", moss="skin",
                  deep="#6A4A28", bone="skin", porcelain="skin_hi", gold="trim",
                  amber="#D8B46A"),
    ),
    warp=dict(
        torso=[(0.0, 1.0), (0.12, 1.18), (0.28, 1.34), (0.45, 1.18), (0.62, 0.74),
               (0.85, 0.86), (1.0, 0.9)],
        arm_upper=[(0.0, 1.36), (0.25, 1.3), (0.7, 1.14), (1.0, 1.06)],
        arm_lower=[(0.0, 1.1), (0.5, 1.14), (1.0, 1.2)],
        leg_upper=[(0.0, 1.16), (0.4, 1.12), (1.0, 0.94)],
        leg_lower=[(0.0, 1.06), (0.4, 1.16), (1.0, 1.22)],
    ),
    post=dict(torso=strong_torso, arm_upper=strong_arm_upper, arm_lower=strong_arm_lower,
              leg_upper=strong_leg_upper, leg_lower=strong_leg_lower,
              foot=lambda im, p: foot_style(im, p, "bare", seed=1308)),
    with_scarf=False,
    silhouette=("Трапеция: огромные плечи (1.35x), крошечная талия (0.72x) и широкий "
                "ремень с пряжкой; леопардовое трико с пятнами-розетками, бронзовые "
                "голые руки и ноги с рельефом, кожаные напульсники, босые ступни. "
                "Самый массивный верх и самый резкий перепад талии."),
    costume_id="circus_strongman",
)


# ============================================================================
# 14. circus_clown — Клоун-хлопушка «Пистон» (Цирк, circus.clown)
# ============================================================================


def clown_torso(img, pal):
    W, H = img.size
    # polka dots + one small check panel (faded, like an old clown suit)
    img = dots_pass(img, [pal["ivory"]], spacing=14.5, radius=2.5, opacity=0.55)
    panel = L.Layer((W, H))
    panel.poly([(92, 96), (120, 92), (124, 130), (96, 136)], (255, 255, 255, 255), smooth=True)
    chk = L.pattern_checks((W, H), [pal["green"], pal["ivory"]], cell=10.0)
    chk = L.clip_to(chk, panel.image())
    chk.putalpha(chk.getchannel("A").point(lambda v: int(v * 0.45)))
    img = L.over(img, L.clip_to(chk, img))
    top = L.Layer((W, H))
    # ruffle collar
    frill(top, 46, 114, 52, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5), n=10, r=4.6)
    frill(top, 52, 108, 58, pal["green"], L.mix(pal["green"], L.CANDLE, 0.4), n=8, r=3.6)
    # three pompom buttons
    for (x, y, r) in ((80, 96, 7.0), (80, 120, 6.2), (80, 144, 5.4)):
        pompom(top, x, y, r, pal["pomp"], pal["pom_hi"], spikes=9)
    # shoulder pompom + rounded hip ruffles
    pompom(top, 32, 50, 8.0, pal["pomp"], pal["pom_hi"], spikes=9)
    frill(top, 44, 116, 176, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5), n=9, r=5.0)
    # belt
    top.poly([(42, 158), (80, 154), (118, 158), (116, 170), (80, 167), (44, 170)],
             pal["belt"], smooth=True)
    img = paint(img, top, seed=1401, outline=1.2, rim=pal["rim"], rim_strength=0.4)
    img = L.ragged_bottom(img, 1402, amount=7, region=(0.0, 0.36), side="bottom")
    img = L.ragged_bottom(img, 1403, amount=7, region=(0.64, 1.0), side="bottom")
    return img


def clown_arm_upper(img, pal):
    lay = L.Layer((img.width, img.height))
    stripe_bands(lay, img.size, [(6, 20), (30, 42), (50, 58)], pal["green"])
    img = clipped_op(img, lay, opacity=0.55, seed=1404)
    lay2 = L.Layer(img.size)
    # puffed short sleeve
    puff = [(13, 28), (25, 23), (41, 23), (50, 29), (51, 38), (47, 44), (41, 47),
            (32, 48), (22, 46), (16, 41), (13, 35)]
    lay2.poly(puff, L.mix(pal["coat"], pal["ivory"], 0.55), smooth=True)
    lay2.line([(15, 31), (26, 26), (41, 26), (49, 32)], pal["trim"], width=0.9)
    lay2.line([(14, 41), (32, 47), (48, 41)], L.mix(pal["green"], L.CANDLE, 0.3), width=0.8)
    for i in range(3):
        lay2.line([(20 + i * 10, 28), (18 + i * 10, 44)], L.mix(pal["coat"], INK, 0.28), width=0.5)
    return paint(img, lay2, seed=1405, outline=1.1, rim=pal["rim"], rim_strength=0.4)


def clown_arm_lower(img, pal):
    lay = L.Layer(img.size)
    trumpet_cuff(lay, 14, 42, 69, 81, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5),
                 flare=4.8, n=5)
    trumpet_cuff(lay, 15, 41, 80, 88, pal["green"], L.mix(pal["green"], L.CANDLE, 0.4),
                 flare=4.5, n=4)
    return paint(img, lay, seed=1406, outline=1.1, rim=pal["rim"], rim_strength=0.4)


def clown_leg_upper(img, pal):
    chk = L.pattern_checks(img.size, [pal["green"], pal["ivory"]], cell=11.0)
    chk = L.clip_to(chk, img)
    chk.putalpha(chk.getchannel("A").point(lambda v: int(v * 0.38)))
    img = L.over(img, chk)
    lay = L.Layer(img.size)
    lay.line([(24, 30), (22, 74), (26, 120)], L.mix(pal["green"], INK, 0.3), width=0.7)
    return clipped(img, lay, seed=1407)


def clown_leg_lower(img, pal):
    lay = L.Layer((img.width, img.height))
    stripe_bands(lay, img.size, [(4, 16), (28, 38), (52, 60)], pal["ivory"])
    img = clipped_op(img, lay, opacity=0.5, seed=1408)
    lay2 = L.Layer(img.size)
    trumpet_cuff(lay2, 12, 52, 100, 114, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5),
                 flare=6.5, n=5)
    return paint(img, lay2, seed=1409, outline=1.1, rim=pal["rim"], rim_strength=0.4)


register(
    id="circus_clown",
    name_ru="Клоун-хлопушка «Пистон»",
    name_en="The Clown",
    owner="enemy",
    location="circus",
    head="head_bonnie.png",
    pal=dict(
        coat="#6E3440", coat_dark="#4A2028", trousers="#6E3440",
        green="#3F5B4E", green_hi="#5A7A68", ivory="#E8DCC0",
        trim="#B08A3E", trim_dark="#7A5E2A", trim_hi="#FFE3B0",
        belt="#4A1622", pomp="#6E3440", pom_hi="#C9A45C",
        shoe="#6E3440", shoe_hi="#8A4A50", sole="#3A1A20", boot="#6E3440",
        boot_hi="#8A4A50", rim="#FFD9A0",
    ),
    mapping=dict(
        ink="ink", deep="coat_dark", slate="coat", teal="green", moss="#3F5B4E",
        wine="trim", ember="#B4552E", amber="#D8B46A", candle="#FFF4D8",
        bone="ivory", porcelain="#F6EFE0", gold="trim_dark",
    ),
    part_mapping=dict(
        arm_lower=dict(wine="coat", bone="ivory", porcelain="#F6EFE0", moss="green"),
        leg_upper=dict(slate="coat", teal="green", wine="trim", moss="#3F5B4E",
                       bone="#E8DCC0", porcelain="#F6EFE0", gold="trim_dark"),
        leg_lower=dict(slate="coat", teal="green", wine="trim", moss="#3F5B4E",
                       bone="#E8DCC0", porcelain="#F6EFE0", gold="trim_dark"),
        foot=dict(slate="shoe", teal="shoe_hi", wine="shoe", moss="green", deep="sole",
                  bone="ivory", porcelain="#F6EFE0", gold="trim_dark", amber="trim"),
    ),
    tone=dict(desaturate=0.18, value=0.98),
    warp=dict(
        torso=[(0.0, 1.0), (0.15, 1.06), (0.34, 1.14), (0.55, 1.20), (0.82, 1.12), (1.0, 1.04)],
        arm_upper=[(0.0, 1.26), (0.2, 1.12), (0.75, 0.96), (1.0, 0.98)],
        arm_lower=[(0.0, 1.0), (0.5, 1.04), (1.0, 1.1)],
        leg_upper=[(0.0, 1.08), (0.4, 1.1), (1.0, 1.04)],
        leg_lower=[(0.0, 1.04), (0.6, 1.1), (1.0, 1.14)],
    ),
    post=dict(torso=clown_torso, arm_upper=clown_arm_upper, arm_lower=clown_arm_lower,
              leg_upper=clown_leg_upper, leg_lower=clown_leg_lower,
              foot=lambda im, p: foot_style(im, p, "big", seed=1410)),
    with_scarf=False,
    silhouette=("Круглый клоунский силуэт: горох по всему костюму, клетчатая вставка, "
                "огромный рюшевый воротник, три пуговицы-помпона, помпон на плече, "
                "рюши на манжетах и щиколотках, полосатые чулки; непомерно большие "
                "туфли с помпоном. Узнаваемо «круглый» силуэт."),
    costume_id="circus_clown",
)

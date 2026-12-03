# -*- coding: utf-8 -*-
"""
act2_heads.py — три головы Акта II «Кукольная мастерская» (160×160, P.Head).

  * head_puppeteer  — Кукловод/Мастер: вытянутая бледная маска с пустыми глазницами,
                      нитями из суставов челюсти и виска, ключ-завод на правом виске,
                      высокий цилиндр с винной лентой и латунной шестернёй;
  * head_apprentice — Подмастерье: молодая маска, защитные очки на лбу (одно стекло
                      треснуло), стружка и опилки, ссадина со стежками, рабочая косынка;
  * head_doll       — незаконченная кукла: маска без лица (две вертикальные прорези),
                      швы через темя и щёку, скол-«сырое дерево» на щеке, потёки
                      грунтовки, деревянный шейный шарнир, нити.

Рисуется в 4× суперсэмплинге «кистями» heads_lib (read-only) и финишируется
как отгруженные головы: контур 2 px, тёплый rim-light, царапины, зерно,
непрозрачная шея-пробка до нижней кромки по центру.
"""

from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image, ImageDraw

import act2_lib as A

HL = A.HL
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

mix = A.mix
P = HL.P
RGBA = HL.RGBA
new_canvas = HL.new_canvas
draw_neck = HL.draw_neck
poly = HL.poly
line = HL.line
ellipse = HL.ellipse
arc = HL.arc
paint_face = HL.paint_face
paint_mask = HL.paint_mask
poly_mask = HL.poly_mask
blur_mask = HL.blur_mask
imask = HL.imask
smooth = HL.smooth
draw_eye = HL.draw_eye
draw_brow = HL.draw_brow
draw_nose = HL.draw_nose
draw_mouth = HL.draw_mouth
draw_crack = HL.draw_crack
draw_kintsugi = HL.draw_kintsugi
draw_stitches = HL.draw_stitches
finish_head = HL.finish_head
brass_band = HL.brass_band
rivets = HL.rivets
metal_panel = HL.metal_panel
add_frayed_thread = HL.add_frayed_thread


def ring(d, cx, cy, rx, ry, color, width=1.0, alpha=255):
    pts = P(HL.ellipse_points(cx, cy, rx, ry, n=64)) + [P(HL.ellipse_points(cx, cy, rx, ry, n=64))[0]]
    d.line(pts, fill=RGBA(color, alpha), width=HL.W(width), joint="curve")


def wood_grain(d, x0, y0, x1, y1, color, seed=1, count=5, alpha=70):
    rng = random.Random(seed)
    for _ in range(count):
        y = rng.uniform(y0, y1)
        pts = [(x0, y)]
        n = 4
        for i in range(1, n + 1):
            pts.append((x0 + (x1 - x0) * i / n, y + rng.uniform(-1.6, 1.6)))
        d.line(P(pts), fill=RGBA(color, alpha), width=HL.W(0.5), joint="curve")


def gear(d, cx, cy, r, teeth, color, inner=None, alpha=255):
    """Простая латунная шестерня (вид сбоку): тело, зубья, ступица."""
    for i in range(teeth):
        a = math.tau * i / teeth
        x = cx + math.cos(a) * r
        y = cy + math.sin(a) * r
        box = HL.B(x, y, 2.0, 2.0)
        d.rectangle(box, fill=RGBA(color, alpha))
    ellipse(d, cx, cy, r * 0.82, r * 0.82, fill=color, alpha=alpha)
    ellipse(d, cx, cy, r * 0.30, r * 0.30, fill=inner or INK, alpha=255)


# ============================================================================
# 1. head_puppeteer — Кукловод/Мастер
# ============================================================================


def make_head_puppeteer():
    seed = 6101
    hi = new_canvas()
    hi = draw_neck(hi, width=38, top=108, seed=seed)
    d = ImageDraw.Draw(hi)

    # ---- высокий воротник сюртука с винной подкладкой и золотым кантом ----
    collar = [(38, 154), (44, 118), (60, 104), (80, 112), (100, 104), (116, 118),
              (122, 154)]
    poly(d, collar, mix(mix(SLATE, DEEP, 0.55), INK, 0.45))
    poly(d, [(48, 150), (54, 122), (80, 132), (106, 122), (112, 150)],
         mix(WINE, INK, 0.52))
    line(d, [(44, 120), (60, 106), (80, 114), (100, 106), (116, 120)],
         mix(GOLD, AMBER, 0.2), 1.1, 200)
    line(d, [(46, 150), (50, 126)], mix(GOLD, AMBER, 0.15), 0.7, 140)
    line(d, [(114, 150), (110, 126)], mix(GOLD, AMBER, 0.15), 0.7, 140)
    # латунная брошь-шестерёнка на воротнике
    gear(d, 80, 132, 5.4, 8, mix(GOLD, INK, 0.22), mix(INK, WINE, 0.2))
    ellipse(d, 80, 132, 2.0, 2.0, fill=mix(AMBER, CANDLE, 0.4), alpha=230)

    # ---- вытянутая маска (профиль «skull»): холоднее и темнее обычных масок --
    hi, fmask = paint_face(hi, 80, 46, 132, 46, "skull", seed=seed,
                           base_dark=mix(SLATE, BONE, 0.40),
                           base_light=mix(PORCELAIN, CANDLE, 0.08),
                           cool=0.42, warm=0.28, mottle=16,
                           chin_shadow=0.40, left_shadow=0.40)
    d = ImageDraw.Draw(hi)

    # скульптура черепа: виски, скулы, челюсть
    for sx in (-1, 1):
        line(d, smooth([(80 + sx * 26, 66), (80 + sx * 40, 80),
                        (80 + sx * 36, 100), (80 + sx * 24, 118)], samples=8),
             mix(SLATE, WINE, 0.22), 0.9, 60)
    line(d, [(64, 122), (72, 128), (80, 130), (88, 128), (96, 122)],
         mix(SLATE, WINE, 0.18), 0.8, 55)
    # тёмные швы-морщины у глазниц
    for cx in (58, 102):
        line(d, [(cx - 14, 74), (cx - 6, 72), (cx + 12, 74)],
             mix(SLATE, INK, 0.4), 0.8, 110)

    # ---- пустые глазницы (без огонька: он ещё не зажжён) -----------------
    hi = draw_eye(hi, 58, 84, "hollow", seed=seed + 1, scale=1.05)
    hi = draw_eye(hi, 102, 84, "hollow", seed=seed + 2, scale=1.05)
    d = ImageDraw.Draw(hi)
    for cx, sign in ((58, -1), (102, 1)):
        # нить, уходящая в глубину глазницы, и пара стежков по её краю
        line(d, [(cx, 86), (cx - sign * 2, 78), (cx + sign * 3, 72)],
             RGBA(mix(BONE, GOLD, 0.3), 150), 0.6)
        draw_stitches(d, [(cx - 11, 90), (cx - 4, 92), (cx + 5, 91)],
                      mix(SLATE, BONE, 0.25), width=0.5, dash=2.2, gap=2.4, alpha=120)
    # тонкая золотая трещина от правой глазницы к виску (след ремонта)
    draw_kintsugi(d, [(112, 80), (118, 88), (116, 98)], width=1.0, alpha=210)
    draw_crack(d, [(44, 66), (48, 74), (46, 82)], width=0.7, alpha=140,
               highlight=None)
    draw_brow(d, 58, 70, half=13, tilt=2.0, width=1.4, alpha=150)
    draw_brow(d, 102, 70, half=13, tilt=-2.0, width=1.4, alpha=150)
    draw_nose(d, 80, 94, length=15, width=1.2, alpha=125)

    # ---- шарниры челюсти и нити из них -----------------------------------
    for hx in (46, 114):
        ellipse(d, hx, 114, 5.2, 5.2, fill=mix(mix(SLATE, INK, 0.45), GOLD, 0.22))
        ellipse(d, hx, 114, 5.2, 5.2, outline=mix(INK, GOLD, 0.3), width=0.9,
                outline_alpha=220)
        ellipse(d, hx - 1.3, 112.6, 1.4, 1.4, fill=mix(CANDLE, GOLD, 0.45), alpha=220)
        line(d, [(hx, 119), (hx + (2 if hx < 80 else -2), 132)],
             RGBA(mix(BONE, GOLD, 0.35), 150), 0.6)

    # ---- рот: шов «на живую», без улыбки ---------------------------------
    mouth = [(60, 110), (70, 114), (80, 115), (90, 114), (100, 110)]
    line(d, smooth(mouth, samples=12), mix(INK, WINE, 0.25), 1.1, 210)
    draw_stitches(d, smooth(mouth, samples=10), mix(BONE, SLATE, 0.35),
                  width=0.55, dash=2.6, gap=2.6, alpha=170)
    for x in (64, 74, 86, 96):
        line(d, [(x, 108), (x + 1.6, 116)], mix(BONE, SLATE, 0.3), 0.5, 150)

    # ---- ключ-завод на правом виске --------------------------------------
    key_cx, key_cy = 120, 96
    ellipse(d, key_cx, key_cy, 7.4, 7.4, fill=mix(GOLD, INK, 0.35))
    ellipse(d, key_cx, key_cy, 7.4, 7.4, outline=mix(INK, GOLD, 0.35), width=0.9,
            outline_alpha=235)
    gear(d, key_cx - 1, key_cy - 1, 5.0, 9, mix(GOLD, AMBER, 0.18),
         mix(INK, WINE, 0.3))
    # вал ключа и бабочка-бородка
    line(d, [(key_cx + 4, key_cy), (140, 90)], mix(GOLD, AMBER, 0.12), 2.2, 250)
    line(d, [(key_cx + 4, key_cy - 0.6), (140, 89.4)], mix(CANDLE, GOLD, 0.35), 0.6,
         200)
    for sign in (-1, 1):
        ring(d, 146, 88 + sign * 5.5, 6.0, 4.2, mix(GOLD, INK, 0.15), 1.6, 245)
        ellipse(d, 146, 88 + sign * 5.5, 2.2, 2.2, fill=mix(INK, WINE, 0.25))
    ellipse(d, 143, 89, 2.6, 3.4, fill=mix(GOLD, AMBER, 0.22))
    ellipse(d, 142.4, 87.6, 0.9, 0.9, fill=mix(CANDLE, PORCELAIN, 0.4), alpha=230)
    # гнездо ключа: царапины вокруг
    for a in (0.4, 1.1, 2.6):
        line(d, [(key_cx + math.cos(a) * 9, key_cy + math.sin(a) * 9),
                 (key_cx + math.cos(a) * 13, key_cy + math.sin(a) * 13)],
             mix(INK, WINE, 0.3), 0.45, 150)

    # ---- цилиндр с винной лентой и латунной шестернёй --------------------
    hat = [(48, 46), (50, 12), (54, 4), (66, 1), (94, 1), (106, 4), (110, 12),
           (112, 46)]
    poly(d, hat, mix(SLATE, DEEP, 0.62))
    # тулья: цилиндр с бликом справа
    poly(d, [(52, 10), (56, 3), (66, 1), (94, 1), (104, 3), (108, 10)],
         mix(DEEP, INK, 0.25))
    line(d, [(54, 4), (62, 1.5)], mix(BONE, SLATE, 0.35), 0.7, 150)
    line(d, [(50, 14), (112, 14)], mix(INK, DEEP, 0.2), 0.7, 150)
    # винная лента
    poly(d, [(49, 28), (111, 28), (111, 37), (49, 37)], mix(WINE, INK, 0.42))
    line(d, [(49, 28), (111, 28)], mix(GOLD, AMBER, 0.3), 0.8, 220)
    line(d, [(49, 37), (111, 37)], mix(GOLD, INK, 0.35), 0.8, 220)
    # латунная шестерня-кокарда
    gear(d, 80, 32.5, 6.2, 10, mix(GOLD, INK, 0.18), mix(INK, WINE, 0.25))
    ellipse(d, 80, 32.5, 2.0, 2.0, fill=mix(CANDLE, GOLD, 0.4), alpha=230)
    # поля цилиндра
    poly(d, [(30, 46), (48, 42), (112, 42), (130, 46), (126, 54), (80, 57),
             (34, 54)], mix(DEEP, INK, 0.35))
    line(d, [(30, 46), (80, 50), (130, 46)], mix(GOLD, AMBER, 0.2), 0.9, 200)
    line(d, [(34, 53), (80, 56), (126, 53)], mix(INK, DEEP, 0.1), 0.8, 170)
    line(d, [(120, 44), (127, 47)], mix(AMBER, SLATE, 0.4), 0.6, 100)
    # пыль на тулье
    for _ in range(14):
        rng = random.Random(seed + 40 + _)
        x, y = rng.uniform(56, 104), rng.uniform(4, 40)
        ellipse(d, x, y, rng.uniform(0.4, 0.9), rng.uniform(0.3, 0.7),
                fill=mix(SLATE, BONE, 0.25), alpha=rng.randint(20, 55))

    # ---- тень от полей на маске ------------------------------------------
    brim_shadow = poly_mask(hi.size, [(32, 54), (80, 58), (128, 54), (120, 66),
                                      (80, 70), (40, 66)])
    hi = paint_mask(hi, imask(blur_mask(brim_shadow, 3.4), fmask),
                    mix(SLATE, INK, 0.4), 0.5)
    d = ImageDraw.Draw(hi)

    # ---- нити из висков и со дна глазниц (внутри силуэта) ----------------
    for cx, cy in ((58, 84), (102, 84)):
        line(d, [(cx, 88), (cx + 1.2, 96)], RGBA(mix(BONE, GOLD, 0.3), 120), 0.5)
    # сажа у шеи
    hi = paint_mask(hi, blur_mask(poly_mask(hi.size, [(58, 130), (70, 122),
                                                     (94, 122), (104, 132),
                                                     (100, 150), (60, 150)]), 4),
                    mix(SLATE, INK, 0.55), 0.22)
    d = ImageDraw.Draw(hi)

    out = finish_head(hi, seed, neck_width=38, scratches=16, rim=135)
    dd = ImageDraw.Draw(out)

    # ---- финальные нити: из суставов, поверх контура ---------------------
    thread = mix(BONE, GOLD, 0.35)
    # от шарниров челюсти вниз-наружу
    for hx, sgn in ((46, -1), (114, 1)):
        dd.line([(hx, 118), (hx + sgn * 8, 130), (hx + sgn * 12, 146)],
                fill=RGBA(thread, 140), width=1)
        dd.line([(hx + sgn * 8, 130), (hx + sgn * 17, 133)],
                fill=RGBA(thread, 90), width=1)
    # управляющие нити: из виска/ключа вверх, за верхнюю кромку
    for (x0, y0, x1, y1) in ((124, 88, 132, 60), (120, 90, 116, 58),
                             (80, 2, 74, 0), (92, 2, 98, 0)):
        dd.line([(x0, y0), (x1, y1)], fill=RGBA(thread, 110), width=1)
    # от пустых глазниц — тонкие обрывки
    for cx in (58, 102):
        dd.line([(cx, 78), (cx - 6, 66), (cx - 4, 58)], fill=RGBA(thread, 80), width=1)
    # латунное кольцо-крепление над цилиндром
    dd.ellipse([76, 0, 92, 8], outline=RGBA(mix(GOLD, INK, 0.2), 150), width=1)
    # холодная подсветка пустых глазниц (нити «ловят» свет)
    out = HL.add_glow_final(out, 58, 84, 13, 10, mix(TEAL, BONE, 0.35), 26, 2.0)
    out = HL.add_glow_final(out, 102, 84, 13, 10, mix(TEAL, BONE, 0.35), 26, 2.0)
    return out


# ============================================================================
# 2. head_apprentice — Подмастерье
# ============================================================================


def make_head_apprentice():
    seed = 6202
    hi = new_canvas()
    hi = draw_neck(hi, width=36, top=112, seed=seed, warm=False)
    d = ImageDraw.Draw(hi)

    # ---- рубаха, косынка и ремень фартука у шеи --------------------------
    collar = [(42, 154), (48, 126), (62, 116), (80, 124), (98, 116), (112, 126),
              (118, 154)]
    poly(d, collar, mix(A.BONE, SLATE, 0.42))
    poly(d, [(52, 150), (60, 124), (80, 134), (100, 124), (108, 150)],
         mix(WINE, EMBER, 0.32))
    line(d, [(48, 128), (62, 118), (80, 126), (98, 118), (112, 128)],
         mix(BONE, CANDLE, 0.2), 0.8, 170)
    # кожаный ремешок фартука через рубаху
    line(d, [(46, 146), (58, 130)], mix(A.LEATHER, INK, 0.25), 3.2, 230)
    line(d, [(46, 145), (58, 129)], mix(A.LEATHER_LIGHT, INK, 0.1), 1.2, 170)
    ellipse(d, 50, 141, 1.8, 1.8, fill=mix(GOLD, INK, 0.30), alpha=225)

    # ---- молодая круглая маска -------------------------------------------
    hi, fmask = paint_face(hi, 80, 30, 132, 43, "round", seed=seed,
                           base_dark=mix(SLATE, BONE, 0.50),
                           base_light=mix(PORCELAIN, CANDLE, 0.18),
                           cool=0.30, warm=0.42, mottle=9,
                           chin_shadow=0.28, left_shadow=0.28)
    d = ImageDraw.Draw(hi)

    # мягкие скулы и подбородок (лёгкие, без «морщин»)
    for sx in (-1, 1):
        line(d, smooth([(80 + sx * 26, 96), (80 + sx * 33, 102),
                        (80 + sx * 28, 112), (80 + sx * 18, 118)], samples=8),
             mix(SLATE, WINE, 0.14), 0.7, 32)
    line(d, [(68, 122), (74, 126), (80, 127), (86, 126), (92, 122)],
         mix(SLATE, WINE, 0.15), 0.7, 32)

    # ---- волосы: тёплая каштановая шапка с чёлкой ------------------------
    hair = [(36, 62), (34, 40), (46, 22), (64, 14), (82, 13), (102, 18), (116, 30),
            (124, 46), (122, 60), (114, 52), (108, 40), (98, 34), (88, 40),
            (78, 34), (66, 36), (56, 44), (48, 56)]
    poly(d, hair, mix(WINE, AMBER, 0.38))
    line(d, smooth([(40, 46), (54, 26), (74, 18), (96, 22), (114, 38)], samples=10),
         mix(AMBER, WINE, 0.2), 1.0, 120)
    # пряди
    for i in range(7):
        rng = random.Random(seed + 10 + i)
        x0 = 46 + i * 11
        line(d, [(x0, 20 + rng.uniform(-3, 4)),
                 (x0 + rng.uniform(-4, 4), 46 + rng.uniform(-4, 6))],
             mix(WINE, INK, 0.22), 0.55, 120)
    # чёлка, падающая на лоб
    for i in range(5):
        x = 60 + i * 9
        line(d, [(x, 36), (x + 2, 54 + (i % 2) * 3)], mix(WINE, AMBER, 0.30),
             1.6, 200)
        line(d, [(x + 0.6, 38), (x + 2.2, 52)], mix(AMBER, CANDLE, 0.25), 0.5, 110)

    # ---- защитные очки на лбу (подняты) ----------------------------------
    strap_y = 40.0
    line(d, [(38, strap_y + 6), (56, strap_y - 1), (104, strap_y - 1),
             (122, strap_y + 6)], mix(A.LEATHER, INK, 0.35), 4.0, 240)
    line(d, [(38, strap_y + 5), (56, strap_y - 2), (104, strap_y - 2),
             (122, strap_y + 5)], mix(A.LEATHER_LIGHT, INK, 0.1), 1.0, 160)
    for cx, cy, r in ((53, 44, 13.5), (107, 42, 13.0)):
        ellipse(d, cx, cy, r, r * 1.02, fill=mix(SLATE, TEAL, 0.35))
        ring(d, cx, cy, r, r * 1.02, mix(GOLD, AMBER, 0.18), 2.4, 250)
        ring(d, cx, cy, r * 0.72, r * 0.74, mix(AMBER, CANDLE, 0.3), 0.8, 180)
        # стекло
        ellipse(d, cx, cy, r * 0.62, r * 0.64, fill=mix(TEAL, BONE, 0.30), alpha=170)
        # блик
        arc(d, cx - 2, cy - 2, r * 0.5, r * 0.5, 195, 300,
            mix(PORCELAIN, CANDLE, 0.4), 1.1, 190)
        # крепёжные заклёпки
        for a in (-0.7, 0.7, math.pi - 0.7, math.pi + 0.7):
            ellipse(d, cx + math.cos(a) * r * 1.02, cy + math.sin(a) * r * 1.02,
                    1.1, 1.1, fill=mix(GOLD, INK, 0.28), alpha=230)
    # треснувшее левое (от зрителя) стекло
    draw_crack(d, [(47, 36), (52, 41), (49, 47), (55, 50)], width=0.8,
               alpha=200, highlight=mix(PORCELAIN, CANDLE, 0.4), hl_alpha=110)
    # переносица очков
    line(d, [(64, 46), (72, 44), (88, 43), (96, 45)], mix(GOLD, INK, 0.2), 1.8, 230)

    # ---- лицо: глаза, брови, нос, улыбка ---------------------------------
    draw_brow(d, 60, 66, half=11, tilt=0.5, width=1.5, alpha=175,
              color=mix(WINE, INK, 0.25))
    draw_brow(d, 100, 65, half=11, tilt=-0.5, width=1.5, alpha=175,
              color=mix(WINE, INK, 0.25))
    hi = draw_eye(hi, 60, 78, "round", seed=seed + 1, scale=0.92)
    hi = draw_eye(hi, 100, 77, "round", seed=seed + 2, scale=0.92)
    d = ImageDraw.Draw(hi)
    draw_nose(d, 80, 92, length=13, width=1.2, alpha=125)
    draw_mouth(d, 80, 112, width=20, curve=2.0, thickness=1.5, alpha=205)
    # щербинка в улыбке
    line(d, [(84, 114), (87, 112)], mix(INK, WINE, 0.2), 0.7, 160)
    # ссадина на левой щеке со стежками
    draw_crack(d, [(110, 96), (114, 102), (111, 108)], width=0.9, alpha=180,
               highlight=None)
    draw_stitches(d, [(110, 96), (114, 102), (111, 108)], mix(WINE, EMBER, 0.3),
                  width=0.6, dash=2.2, gap=2.0, alpha=185)
    # масляное пятно на скуле
    hi = paint_mask(hi, imask(blur_mask(poly_mask(hi.size, [(52, 92), (64, 88),
                                                          (70, 98), (58, 104)]), 3),
                             fmask), mix(SLATE, INK, 0.35), 0.20)
    d = ImageDraw.Draw(hi)
    # редкие веснушки-опилки на носу и щеках
    rng = random.Random(seed + 30)
    for _ in range(11):
        x = rng.uniform(62, 98)
        y = rng.uniform(86, 104)
        ellipse(d, x, y, rng.uniform(0.4, 0.8), rng.uniform(0.3, 0.6),
                fill=mix(A.SAWDUST, AMBER, 0.2), alpha=rng.randint(45, 95))
    # царапина на подбородке
    draw_crack(d, [(74, 116), (78, 122)], width=0.6, alpha=130, highlight=None)

    # ---- стружка/опилки на волосах и плече -------------------------------
    for (x, y, s, rot) in ((44, 30, 1.0, 0.5), (118, 34, 0.9, -0.6),
                           (36, 58, 0.85, 0.8), (126, 70, 0.8, 1.2)):
        # завиток стружки: спираль из двух дуг
        for k in range(2):
            a0 = rot + k * 2.2
            arc(d, x + math.cos(a0) * 2.4 * s, y + math.sin(a0) * 2.4 * s,
                4.2 * s, 2.6 * s, 0, 300, mix(A.SAWDUST, AMBER, 0.2), 0.9, 220)
        line(d, [(x - 2, y + 1), (x + 2.4, y - 1)], mix(A.SAWDUST, BONE, 0.3),
             0.7, 180)
    # опилки, прилипшие к волосам
    rng = random.Random(seed + 50)
    for _ in range(16):
        x = rng.uniform(40, 120)
        y = rng.uniform(16, 60)
        ellipse(d, x, y, rng.uniform(0.5, 1.3), rng.uniform(0.4, 0.8),
                fill=mix(A.SAWDUST, CANDLE, 0.2), alpha=rng.randint(70, 170))
    # потёк пота у виска
    line(d, [(112, 66), (114, 78), (113, 86)], mix(TEAL, BONE, 0.4), 0.7, 110)

    # ---- тень от очков на лбу --------------------------------------------
    goggle_shadow = poly_mask(hi.size, [(40, 40), (56, 34), (106, 33), (122, 40),
                                        (118, 50), (80, 54), (42, 48)])
    hi = paint_mask(hi, imask(blur_mask(goggle_shadow, 2.6), fmask),
                    mix(SLATE, INK, 0.3), 0.30)
    d = ImageDraw.Draw(hi)

    out = finish_head(hi, seed, neck_width=36, scratches=11, rim=125)
    dd = ImageDraw.Draw(out)
    # пара стружек у волос (внутри силуэта головы, а не «пузыри» в пустоте)
    for (x, y, s, rot) in ((42, 62, 0.85, 0.4), (122, 66, 0.8, -0.5)):
        for k in range(2):
            a0 = rot + k * 2.3
            dd.arc([int(x - 5 * s), int(y - 3 * s), int(x + 5 * s), int(y + 3 * s)],
                   int(math.degrees(a0)), int(math.degrees(a0) + 290),
                   fill=RGBA(mix(A.SAWDUST, AMBER, 0.25), 210), width=1)
        dd.line([(x - 3, y + 1), (x + 3, y - 1)],
                fill=RGBA(mix(A.SAWDUST, BONE, 0.3), 160), width=1)
    # тёплый блик завода-мастерской на виске
    out = HL.add_glow_final(out, 118, 60, 18, 14, mix(AMBER, CANDLE, 0.3), 22, 2.0)
    return out


# ============================================================================
# 3. head_doll — незаконченная кукла
# ============================================================================


def make_head_doll():
    seed = 6303
    hi = new_canvas()
    hi = draw_neck(hi, width=34, top=112, seed=seed, warm=False)
    d = ImageDraw.Draw(hi)

    # ---- деревянный шейный шарнир и грунтовочный ворот -------------------
    collar = [(50, 154), (54, 128), (66, 120), (80, 126), (94, 120), (106, 128),
              (110, 154)]
    poly(d, collar, A.PRIMER)
    line(d, [(54, 130), (66, 122), (80, 128), (94, 122), (106, 130)],
         A.PRIMER_DARK, 0.8, 190)
    # деревянный шар шеи с латунным кольцом
    ellipse(d, 80, 124, 15.5, 10.0, fill=mix(A.WOOD, A.WOOD_DARK, 0.25))
    ellipse(d, 80, 124, 15.5, 10.0, outline=A.WOOD_DARK, width=0.9, outline_alpha=235)
    ellipse(d, 76, 121, 5.0, 3.0, fill=mix(A.WOOD, CANDLE, 0.25), alpha=150)
    brass_band(d, 66, 94, 130, 132, seed=seed)
    # зазор и стежки по краю грунтовки
    draw_stitches(d, [(52, 134), (60, 146), (80, 150), (100, 146), (108, 134)],
                  A.THREAD_DIM, width=0.55, dash=2.6, gap=2.6, alpha=150)

    # ---- маска без лица (профиль «mask»), бледная, почти без эмоции ------
    hi, fmask = paint_face(hi, 80, 24, 128, 44, "mask", seed=seed,
                           base_dark=mix(SLATE, BONE, 0.54),
                           base_light=mix(PORCELAIN, CANDLE, 0.14),
                           cool=0.34, warm=0.30, mottle=7,
                           chin_shadow=0.20, left_shadow=0.22)
    d = ImageDraw.Draw(hi)

    # лёгкая скульптура: без эмоций, только объём
    for sx in (-1, 1):
        line(d, smooth([(80 + sx * 26, 78), (80 + sx * 33, 92),
                        (80 + sx * 28, 104), (80 + sx * 18, 114)], samples=8),
             mix(SLATE, WINE, 0.14), 0.7, 38)

    # ---- лицо не нарисовано: две вертикальные прорези вместо глаз --------
    for cx in (58, 102):
        slot = [(cx - 3.4, 70), (cx + 3.4, 70), (cx + 3.0, 92), (cx, 94),
                (cx - 3.0, 92)]
        poly(d, slot, INK)
        # внутренний край прорези и блик
        line(d, [(cx - 3.4, 71), (cx - 3.0, 91)], mix(SLATE, TEAL, 0.35), 0.6, 140)
        line(d, [(cx + 3.4, 71), (cx + 3.0, 91)], mix(SLATE, BONE, 0.30), 0.5, 120)
        # стежки по краю прорези — глаз ещё не вставлен
        for dy in (74, 80, 86):
            line(d, [(cx - 3.6, dy), (cx - 5.4, dy - 0.5)], A.THREAD, 0.45, 160)
            line(d, [(cx + 3.6, dy), (cx + 5.4, dy - 0.5)], A.THREAD, 0.45, 160)
        # нить, выходящая из прорези
        line(d, [(cx, 92), (cx + (2 if cx < 80 else -2), 104), (cx, 112)],
             RGBA(A.THREAD, 150), 0.55)
    # ---- вместо рта — горизонтальный шов, намеченный грунтовкой ----------
    mouth = [(64, 112), (72, 115), (80, 116), (88, 115), (96, 112)]
    line(d, smooth(mouth, samples=12), mix(A.PRIMER_DARK, INK, 0.35), 0.9, 150)
    draw_stitches(d, smooth(mouth, samples=10), A.THREAD_DIM, width=0.55,
                  dash=2.6, gap=2.8, alpha=165)
    # нос не вырезан: только карандашная разметка
    line(d, [(80, 94), (80, 104)], A.PENCIL, 0.5, 130)
    line(d, [(76, 104), (84, 104)], A.PENCIL, 0.5, 110)
    # крестик-разметка на лбу и скуле
    for (x, y, s) in ((80, 60, 1.0), (112, 92, 0.8), (52, 104, 0.7)):
        line(d, [(x - 3 * s, y - 3 * s), (x + 3 * s, y + 3 * s)], A.PENCIL, 0.6, 170)
        line(d, [(x - 3 * s, y + 3 * s), (x + 3 * s, y - 3 * s)], A.PENCIL, 0.6, 170)

    # ---- шов через темя (голова склеена из половин) ----------------------
    crown = [(40, 46), (52, 34), (66, 28), (80, 30), (96, 26), (110, 34), (120, 46)]
    line(d, smooth(crown, samples=14), mix(A.PRIMER_DARK, SLATE, 0.3), 1.1, 210)
    draw_stitches(d, smooth(crown, samples=12), mix(A.THREAD, SLATE, 0.2),
                  width=0.65, dash=3.0, gap=2.8, alpha=195)
    # шов по правой щеке вниз
    cheek_seam = [(116, 52), (120, 66), (118, 80), (114, 92)]
    line(d, smooth(cheek_seam, samples=10), mix(A.PRIMER_DARK, SLATE, 0.3), 0.8, 170)
    draw_stitches(d, smooth(cheek_seam, samples=10), A.THREAD_DIM, width=0.5,
                  dash=2.4, gap=2.6, alpha=165)
    draw_crack(d, [(46, 74), (50, 82), (47, 90)], width=0.7, alpha=140,
               highlight=mix(PORCELAIN, CANDLE, 0.4), hl_alpha=55)
    draw_crack(d, [(88, 120), (92, 126)], width=0.6, alpha=120, highlight=None)

    # ---- скол на правой щеке: грунтовка содрана до светлого дерева ---------
    chip_pts = [(119, 97), (126, 92), (134, 99), (136, 109), (130, 117),
                (122, 115), (117, 106)]
    poly(d, chip_pts, A.WOOD_LIGHT)
    line(d, chip_pts + [chip_pts[0]], A.WOOD_DARK, 1.1, 240)
    # волокна и скол на дереве
    wood_grain(d, 121, 98, 132, 114, A.WOOD, seed=seed + 3, count=5, alpha=150)
    wood_grain(d, 123, 100, 130, 110, A.WOOD_DARK, seed=seed + 4, count=3, alpha=90)
    line(d, [(124, 104), (131, 101)], A.WOOD_DARK, 0.7, 210)
    line(d, [(126, 110), (133, 108)], A.WOOD_DARK, 0.6, 190)
    # рваная кромка грунтовки вокруг скола (зубцы)
    for px, py, dx, dy in ((118, 96, -3, -3), (126, 92, 2, -4), (135, 99, 3, 1),
                           (135, 110, 2, 3), (129, 118, -2, 4), (121, 116, -3, 2)):
        line(d, [(px, py), (px + dx, py + dy)], A.PRIMER, 1.4, 240)
    line(d, [(117, 94), (121, 95), (119, 99)], A.PRIMER_DARK, 0.7, 210)
    line(d, [(136, 101), (138, 106), (134, 110)], A.PRIMER_DARK, 0.7, 200)
    # щепка, торчащая из скола
    line(d, [(127, 95), (130, 88)], A.WOOD_DARK, 0.7, 200)
    line(d, [(127, 95), (131, 89)], A.WOOD_LIGHT, 0.4, 170)

    # ---- потёки грунтовки с маски ----------------------------------------
    for x, y0, ln, w in ((50, 112, 16, 2.4), (44, 104, 10, 1.8),
                         (106, 116, 12, 2.0), (112, 108, 8, 1.6)):
        line(d, [(x, y0), (x - 1, y0 + ln * 0.6), (x, y0 + ln)],
             A.PRIMER, width=w, alpha=250)
        ellipse(d, x, y0 + ln, w * 0.6, w * 0.75, fill=A.PRIMER)
        line(d, [(x + w * 0.4, y0 + 1), (x + w * 0.2, y0 + ln * 0.7)],
             A.PRIMER_WARM, 0.5, 180)
    # капли на лбу
    for x, y in ((62, 36), (98, 34)):
        line(d, [(x, y), (x, y + 6)], A.PRIMER, 1.3, 230)
        ellipse(d, x, y + 6, 1.2, 1.4, fill=A.PRIMER)
    # царапины и пыль
    for i in range(7):
        rng = random.Random(seed + 70 + i)
        x, y = rng.uniform(44, 118), rng.uniform(40, 120)
        line(d, [(x, y), (x + rng.uniform(-6, 6), y + rng.uniform(2, 8))],
             mix(SLATE, BONE, 0.3), 0.45, rng.randint(30, 70))
    # опилки и пыль в воздухе у маски
    rng = random.Random(seed + 90)
    for _ in range(18):
        x = rng.uniform(34, 128)
        y = rng.uniform(30, 126)
        ellipse(d, x, y, rng.uniform(0.4, 1.1), rng.uniform(0.35, 0.8),
                fill=mix(A.SAWDUST, AMBER, 0.25), alpha=rng.randint(35, 90))

    out = finish_head(hi, seed, neck_width=34, scratches=13, rim=110)
    dd = ImageDraw.Draw(out)
    # ---- финальные нити: из темени и из шейного шарнира ------------------
    thread = mix(A.THREAD, SLATE, 0.15)
    for (x0, y0, x1, y1, x2, y2) in ((64, 26, 58, 14, 54, 2),
                                     (96, 26, 104, 12, 108, 1),
                                     (80, 30, 80, 16, 76, 0)):
        dd.line([(x0, y0), (x1, y1), (x2, y2)], fill=RGBA(thread, 150), width=1)
        dd.line([(x1, y1), (x1 + 5, y1 - 4)], fill=RGBA(thread, 95), width=1)
    # нить из левой прорези глаза, свисает
    dd.line([(58, 94), (54, 106), (56, 116)], fill=RGBA(thread, 120), width=1)
    # обрывок нити у шейного шарнира
    dd.line([(66, 132), (60, 142), (62, 152)], fill=RGBA(thread, 100), width=1)
    # холодная подсветка пустых прорезей
    out = HL.add_glow_final(out, 58, 82, 10, 16, mix(TEAL, BONE, 0.35), 20, 2.0)
    out = HL.add_glow_final(out, 102, 82, 10, 16, mix(TEAL, BONE, 0.35), 20, 2.0)
    return out


# ============================================================================
# Реестр голов
# ============================================================================

HEADS = {
    "puppeteer": make_head_puppeteer,
    "apprentice": make_head_apprentice,
    "doll": make_head_doll,
}

HEAD_META = {
    "puppeteer": {
        "id": "head_puppeteer",
        "whoRu": "Кукловод/Мастер (Акт II)",
        "whoEn": "The Puppeteer / Master",
        "owner": "boss",
        "bossId": "boss.puppeteer",
        "costumeId": "boss_puppeteer",
        "weaponSprite": "weapons/weapon_needle",
        "location": "workshop",
        "headScaleRecommendation": 1.18,
        "palette": ["ink", "deep", "slate", "teal", "wine", "ember", "amber",
                    "candle", "bone", "porcelain", "gold"],
        "silhouetteRu": "высокий цилиндр с винной лентой и латунной шестернёй-кокардой, "
                        "вытянутая бледная маска с пустыми глазницами, шарниры челюсти с "
                        "нитями, ключ-завод с бабочкой на правом виске, зашитый рот, "
                        "высокий воротник с винной подкладкой",
        "notesRu": "канон акта I (цилиндр, нити) + акт II: лица ещё нет — есть пустые "
                   "глазницы и завод; жёлтый огонёк глаз не зажжён",
    },
    "apprentice": {
        "id": "head_apprentice",
        "whoRu": "Подмастерье мастерской (Акт II)",
        "whoEn": "The Workshop Apprentice",
        "owner": "enemy",
        "enemyKind": "Apprentice",
        "costumeId": "workshop_apprentice",
        "weaponSprite": "weapons/weapon_hammer",
        "location": "workshop",
        "headScaleRecommendation": 1.02,
        "palette": ["ink", "deep", "slate", "teal", "moss", "wine", "ember",
                    "amber", "candle", "bone", "porcelain", "gold"],
        "silhouetteRu": "каштановые волосы с чёлкой, защитные очки на лбу (одно стекло "
                        "треснуло), круглая молодая маска, ссадина со стежками на щеке, "
                        "опилки и стружки в волосах, рабочая косынка и ремень фартука",
        "notesRu": "самая «живая» голова пакета: тёплая, усталая улыбка; контраст с "
                   "масками-куклами",
    },
    "doll": {
        "id": "head_doll",
        "whoRu": "Незаконченная кукла (Акт II)",
        "whoEn": "The Unfinished Doll",
        "owner": "enemy",
        "enemyKind": "Doll",
        "costumeId": "workshop_doll",
        "weaponSprite": None,
        "location": "workshop",
        "headScaleRecommendation": 1.0,
        "palette": ["ink", "deep", "slate", "teal", "moss", "wine", "ember",
                    "amber", "candle", "bone", "porcelain", "gold"],
        "silhouetteRu": "маска без лица: две вертикальные прорези вместо глаз, шов через "
                        "темя и щёку, скол на щеке с сырым деревом, потёки белой "
                        "грунтовки, деревянный шаровой шарнир шеи, нити из темени",
        "notesRu": "читается как «кукла до лица»; прорези и швы — единственные черты",
    },
}

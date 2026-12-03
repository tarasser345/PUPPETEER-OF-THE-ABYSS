# -*- coding: utf-8 -*-
"""
act2_costumes.py — три костюма Акта II «Кукольная мастерская».

  * boss_puppeteer     — Кукловод/Мастер: высокий тёмный сюртук с нитями, кожаный
                         фартук, наплечники-катушки, длинные рукава-нити (+шарф из нитей);
  * workshop_apprentice — Подмастерье: фартук, закатанные рукава, деревянный протез
                         предплечья, рабочие штаны и тяжёлые ботинки;
  * workshop_doll      — незаконченная кукла: деревянные шарниры, белая грунтовка,
                         нити, отсутствующие детали (скол силуэта, открытая панель).

Части строятся из базовых player-частей (перекраска сохраняет живопись/потёртости),
затем — варп силуэта и нарисованные оверлеи в 4× суперсэмплинге, финишинг как у
базового арта: тёмный контур, тёплый rim-light, зерно, царапины.
"""

from __future__ import annotations

import math

import numpy as np
from PIL import Image

import act2_lib as A

CL = A.CL
CD = A.CD   # готовые примитивы прошлого арт-агента (read-only импорт)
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
rgba = A.rgba
btn = CD.btn
btn_rows = CD.btn_rows
clipped = CD.clipped
paint = CD.paint
chain_dots = CD.chain_dots
cracks = CD.cracks
tatter_threads = CD.tatter_threads
wax_drips = CD.wax_drips
foot_style = CD.foot_style
leg_style = CD.leg_style
epaulette = CD.epaulette


def hexc(c):
    c = tuple(int(v) for v in c[:3])
    return "#%02X%02X%02X" % c


def palette_hex(pal):
    return {k: hexc(v) for k, v in pal.items() if isinstance(v, (tuple, list))}


def _with_common(pal):
    """Дополнить палитру ключами, которых ждут общие примитивы CD.foot_style/leg_style."""
    common = dict(
        trim=pal.get("trim", pal.get("brass", GOLD)),
        trim_dark=pal.get("trim_dark", A.BRASS_DARK),
        trim_hi=pal.get("trim_hi", A.BRASS_LIGHT),
        shoe=pal.get("shoe", pal.get("boot", mix(INK, WINE, 0.3))),
        shoe_hi=pal.get("shoe_hi", pal.get("boot_hi", mix(SLATE, TEAL, 0.3))),
        pomp=pal.get("pomp", mix(WINE, INK, 0.35)),
        pom_hi=pal.get("pom_hi", GOLD),
        metal=pal.get("metal", A.STEEL),
        metal_hi=pal.get("metal_hi", A.STEEL_LIGHT),
        skin=pal.get("skin", A.WOOD),
        skin_hi=pal.get("skin_hi", A.WOOD_LIGHT),
        thread=pal.get("thread", A.THREAD_DIM),
        wax=pal.get("wax", mix(BONE, INK, 0.2)),
        wax_hi=pal.get("wax_hi", CANDLE),
        crack=pal.get("crack", mix(PORCELAIN, CANDLE, 0.4)),
        crack_hi=pal.get("crack_hi", PORCELAIN),
        cuff=pal.get("cuff", pal.get("lining", WINE)),
        boot=pal.get("boot", mix(INK, WINE, 0.3)),
        boot_hi=pal.get("boot_hi", mix(SLATE, TEAL, 0.3)),
        sole=pal.get("sole", INK),
    )
    out = dict(common)
    out.update(pal)
    return out


# ----------------------------------------------------------------------------
# Общие «мастерские» примитивы (катушки, иглы, нити, деревянные шарниры)
# ----------------------------------------------------------------------------


def spool(lay, cx, cy, half_len, half_h, wood, wood_dark, thread, thread_hi,
          windings=5, pin=True):
    """Горизонтальная катушка: два деревянных торца + намотанная нить."""
    x0, x1 = cx - half_len, cx + half_len
    y0, y1 = cy - half_h, cy + half_h
    # деревянная шейка катушки
    lay.rect(x0 + 3.0, y0 + half_h * 0.28, x1 - 3.0, y1 - half_h * 0.28, wood)
    # намотка нити
    n = max(3, windings)
    for i in range(n):
        t = (i + 0.5) / n
        y = cy - half_h * 0.62 + half_h * 1.24 * t
        lay.line([(x0 + 5.0, y), (x1 - 5.0, y)], thread, width=half_h * 0.34)
        lay.line([(x0 + 5.0, y - half_h * 0.12), (x1 - 5.0, y - half_h * 0.12)],
                 thread_hi, width=max(0.5, half_h * 0.10))
    # торцы-щёчки
    for xx in (x0 + 3.0, x1 - 3.0):
        lay.ellipse(xx, cy, 3.4, half_h, wood)
        ring(lay, xx, cy, 3.4, half_h, wood_dark, 0.7)
        lay.ellipse(xx - 0.8, cy - half_h * 0.25, 1.3, half_h * 0.35,
                    A.mix(wood, CANDLE, 0.30))
    # ось с латунной шляпкой
    lay.line([(x0 + 1.0, cy), (x1 - 1.0, cy)], wood_dark, width=1.0)
    if pin:
        lay.ellipse(x1 + 0.4, cy, 1.5, 1.5, A.BRASS)
        lay.ellipse(x1 + 0.0, cy - 0.4, 0.6, 0.6, A.BRASS_LIGHT)


def needle(lay, x, y0, y1, ang=0.0, steel=None, eye=True):
    """Игла: тонкая стальная спица с ушком и головкой."""
    steel = steel or A.STEEL_LIGHT
    dx = math.tan(ang) * (y1 - y0)
    lay.line([(x, y0), (x + dx, y1)], A.STEEL_DARK, width=1.9)
    lay.line([(x, y0), (x + dx, y1)], steel, width=1.1)
    lay.line([(x - 0.35, y0 + 1), (x + dx - 0.35, y1 - 1)], A.mix(steel, CANDLE, 0.5),
             width=0.4)
    if eye:
        ring(lay, x + dx * 0.18, y0 + (y1 - y0) * 0.18, 1.5, 2.4, A.BRASS_DARK, 0.7)
    lay.ellipse(x + dx * 0.02, y0, 1.6, 1.6, A.BRASS)
    lay.ellipse(x + dx * 0.02 - 0.4, y0 - 0.4, 0.6, 0.6, A.BRASS_LIGHT)


def needle_thread(lay, pts, color, width=0.6, alpha=165):
    lay.line(CL.catmull_rom(pts, samples=12), rgba(color, alpha), width=width)


def ball_joint(lay, cx, cy, r, wood, wood_dark, brass=True, plates=True):
    """Деревянный шаровой шарнир с латунной осью и накладками."""
    lay.ellipse(cx, cy, r, r, wood)
    lay.ellipse(cx - r * 0.25, cy - r * 0.28, r * 0.55, r * 0.55,
                A.mix(wood, CANDLE, 0.30))
    ring(lay, cx, cy, r, r, wood_dark, 0.9)
    # линия стыка половинок
    lay.line([(cx - r * 0.8, cy + r * 0.1), (cx + r * 0.8, cy - r * 0.1)],
             A.mix(wood_dark, INK, 0.35), width=0.7)
    if brass:
        lay.ellipse(cx, cy, r * 0.28, r * 0.28, A.BRASS)
        lay.ellipse(cx - r * 0.08, cy - r * 0.08, r * 0.10, r * 0.10, A.BRASS_LIGHT)
    if plates:
        for sx in (-1, 1):
            lay.ellipse(cx + sx * r * 1.02, cy, r * 0.35, r * 0.62, A.STEEL_LIGHT,
                        outline=A.STEEL_DARK, width=0.5)


def crack_lay(lay, pts, color=None, width=1.0, alpha=210):
    color = color or A.mix(INK, WINE, 0.25)
    lay.line(CL.catmull_rom(pts, samples=10), rgba(color, alpha), width=width)
    lay.line([(x + 0.6, y + 0.5) for x, y in CL.catmull_rom(pts, samples=10)],
             rgba(PORCELAIN, 90), width=max(0.35, width * 0.35))


def ring(lay, cx, cy, rx, ry, color, width=0.8, alpha=255, rot=0.0):
    """Контур эллипса (Layer.ellipse не умеет fill=None)."""
    pts = CL.ellipse_pts(cx, cy, rx, ry, rot, n=48)
    lay.line(pts + [pts[0]], rgba(color, alpha), width=width)


# ============================================================================
# 1. boss_puppeteer — Кукловод/Мастер (Акт II, boss.puppeteer)
# ============================================================================

PAL_PUPPETEER = _with_common(dict(
    coat=mix(SLATE, DEEP, 0.55),
    coat_dark=mix(INK, DEEP, 0.40),
    coat_hi=mix(SLATE, TEAL, 0.38),
    lining=mix(WINE, INK, 0.32),
    lining_hi=mix(WINE, EMBER, 0.22),
    leather=A.LEATHER,
    leather_hi=A.LEATHER_LIGHT,
    leather_dark=A.LEATHER_DARK,
    thread=A.THREAD,
    thread_dim=A.THREAD_DIM,
    brass=GOLD,
    brass_dark=A.BRASS_DARK,
    brass_hi=A.BRASS_LIGHT,
    trim=mix(GOLD, AMBER, 0.24),
    trousers=mix(DEEP, INK, 0.32),
    trousers_dark=mix(INK, DEEP, 0.25),
    boot=mix(INK, DEEP, 0.34),
    boot_hi=mix(SLATE, DEEP, 0.42),
    sole=INK,
    wood=A.WOOD,
    wood_dark=A.WOOD_DARK,
    ivory=mix(BONE, PORCELAIN, 0.5),
    skin=A.WOOD,
    rim=A.RIM,
))


def puppeteer_torso(img, pal):
    W, H = img.size
    lift = CL.Layer((W, H))
    top = CL.Layer((W, H))

    # ---- длинные фалды сюртука: почти до пола, винная подкладка -----------
    left = [(26, 138), (52, 148), (64, 160), (62, 186), (52, 206), (28, 208),
            (10, 200), (16, 178), (18, 156)]
    right = [(134, 138), (108, 148), (96, 160), (98, 186), (108, 206), (132, 208),
             (150, 200), (144, 178), (142, 156)]
    for pts in (left, right):
        lift.poly(pts, pal["coat"], smooth=True)
        edge = CL.catmull_rom(pts, closed=True, samples=8)
        lift.line(edge + [edge[0]], mix(pal["coat"], INK, 0.55), width=1.0)
        # винная подкладка по внутренней кромке
        lift.line([pts[0], pts[1], pts[2], pts[3]], pal["lining"], width=2.2)
        lift.line([pts[1], pts[2]], pal["lining_hi"], width=0.7)
    # «юбка» сюртука поверх базового пояса
    lift.poly([(38, 140), (80, 134), (122, 140), (126, 164), (80, 158), (34, 164)],
              pal["coat"], smooth=True)
    lift.line([(34, 162), (80, 156), (126, 162)], pal["trim"], width=0.8)

    # ---- высокий воротник-стойка с винной подкладкой ----------------------
    # плотная «пробка» ворота под головой: без просвета фона
    lift.poly([(60, 0), (100, 0), (104, 26), (96, 56), (80, 66), (64, 56),
               (56, 26)], pal["lining"], smooth=True)
    lift.poly([(56, 10), (66, 0), (74, 10), (68, 34), (58, 40)],
              pal["coat"], smooth=True)
    lift.poly([(104, 10), (94, 0), (86, 10), (92, 34), (102, 40)],
              pal["coat"], smooth=True)
    for pts, flip in (
            ([(50, 84), (38, 58), (34, 24), (44, 12), (56, 22), (62, 52), (66, 78)], 1),
            ([(110, 84), (122, 58), (126, 24), (116, 12), (104, 22), (98, 52), (94, 78)], -1)):
        lift.poly(pts, pal["coat"], smooth=True)
        lift.line(pts[:4], pal["trim"], width=0.9)
        lift.line([pts[3], pts[4], pts[5]], pal["lining"], width=1.3)
        lift.line([pts[4], pts[5]], pal["lining_hi"], width=0.45)
    # воротник смыкается у шеи
    lift.poly([(56, 84), (80, 74), (104, 84), (96, 96), (80, 90), (64, 96)],
              pal["coat_dark"], smooth=True)
    lift.line([(60, 86), (80, 78), (100, 86)], pal["trim"], width=0.6)
    # жабо и винный галстук под подбородком: шея не «теряется» в тёмном сюртуке
    lift.poly([(62, 46), (98, 46), (94, 68), (80, 78), (66, 68)], pal["lining"],
              smooth=True)
    lift.line([(64, 48), (80, 58), (96, 48)], pal["lining_hi"], width=0.7)
    for i in range(4):
        y = 56 + i * 7
        lift.poly([(70, y), (90, y), (86, y + 6), (74, y + 6)], pal["ivory"],
                  smooth=True)
        lift.line([(71, y + 1), (89, y + 1)], mix(pal["ivory"], pal["trim"], 0.4),
                  width=0.4)
    lift.ellipse(80, 52, 3.0, 3.4, pal["brass"])
    lift.ellipse(79.4, 51.4, 1.0, 1.0, pal["brass_hi"])

    # ---- кожаный фартук мастера поверх жилета -----------------------------
    apron = [(54, 96), (106, 96), (114, 158), (118, 204), (42, 204), (46, 158)]
    top.poly(apron, pal["leather"], smooth=True)
    top.line([(54, 96), (106, 96)], pal["leather_hi"], width=1.0)
    top.line([(46, 158), (52, 200)], pal["leather_dark"], width=0.7)
    top.line([(114, 158), (108, 200)], pal["leather_dark"], width=0.7)
    # вертикальная складка и потёртость фартука
    top.line([(80, 100), (78, 150), (81, 198)], mix(pal["leather"], INK, 0.25), width=0.6)
    for i in range(4):
        y = 112 + i * 22
        top.line([(56 + i * 0.6, y), (104 - i * 0.4, y + 1.5)],
                 mix(pal["leather"], pal["leather_hi"], 0.25), width=0.4)
    # карман с линейкой и иглами
    top.poly([(60, 150), (100, 149), (102, 178), (58, 179)], pal["leather_dark"],
             smooth=True)
    top.line([(60, 151), (100, 150)], pal["leather_hi"], width=0.7)
    ruler = [(64, 156), (97, 155), (97, 162), (64, 163)]
    top.poly(ruler, mix(A.WOOD, AMBER, 0.25), smooth=False)
    for i in range(7):
        x = 67 + i * 4.2
        top.line([(x, 156.5), (x, 159.5 if i % 2 == 0 else 158.2)],
                 mix(A.WOOD_DARK, INK, 0.35), width=0.35)
    needle(top, 70, 176, 158, ang=0.14)
    needle(top, 91, 178, 160, ang=-0.18)
    # шнур-пояс фартука
    top.line([(44, 158), (80, 154), (116, 158)], pal["leather_dark"], width=2.0)
    top.line([(44, 157), (80, 153), (116, 157)], pal["leather_hi"], width=0.45)
    # латунная пряжка-шестерёнка на поясе
    top.ellipse(80, 156, 4.6, 4.6, pal["brass"])
    top.ellipse(80, 156, 2.2, 2.2, pal["leather_dark"])
    top.ellipse(80, 156, 0.9, 0.9, pal["brass_hi"])
    for i in range(8):
        a = math.tau * i / 8
        top.ellipse(80 + math.cos(a) * 5.0, 156 + math.sin(a) * 5.0, 0.8, 0.8,
                    pal["brass_dark"])

    # ---- лямки фартука через плечи ---------------------------------------
    for (x0, y0, x1, y1) in ((48, 44, 58, 98), (112, 44, 102, 98)):
        top.line([(x0, y0), (x1, y1)], pal["leather_dark"], width=3.0)
        top.line([(x0, y0), (x1, y1)], pal["leather"], width=1.6)
        top.ellipse(x0, y0 + 1, 2.2, 2.2, pal["brass"])
        top.ellipse(x0 - 0.5, y0 + 0.5, 0.8, 0.8, pal["brass_hi"])

    # ---- наплечники-катушки ----------------------------------------------
    for cx in (30, 130):
        spool(top, cx, 40, 26, 15.5, pal["wood"], pal["wood_dark"],
              pal["lining"], pal["lining_hi"], windings=5)
    # игла, приколотая к катушке
    needle(top, 46, 34, 66, ang=0.10)
    needle(top, 110, 34, 66, ang=-0.12)

    # ---- нити Мастера: паутина над фартуком и фалдами ---------------------
    thread_pts = [
        [(30, 42), (48, 66), (60, 96), (58, 132), (54, 156), (60, 182), (66, 204)],
        [(130, 42), (112, 66), (104, 96), (106, 130), (110, 156), (104, 182), (98, 204)],
        [(58, 96), (70, 112), (66, 136), (76, 152)],
        [(104, 96), (94, 116), (98, 140), (88, 156)],
        [(80, 76), (80, 92), (76, 112), (84, 128)],
        [(44, 160), (34, 176), (38, 196), (30, 204)],
        [(116, 160), (128, 178), (122, 196), (130, 204)],
    ]
    for pts in thread_pts:
        needle_thread(top, pts, pal["thread"], width=0.7, alpha=170)
        needle_thread(top, [(x + 0.4, y + 0.5) for x, y in pts], pal["thread_dim"],
                      width=0.35, alpha=110)
        # узелки на концах нитей
        ex, ey = pts[-1]
        top.ellipse(ex, ey, 1.2, 1.2, pal["thread"])
        top.ellipse(ex - 0.3, ey - 0.3, 0.5, 0.5, pal["brass_hi"])
    # свободные петли нитей (читаются как «нити управления»)
    for cx, cy, r in ((64, 70, 9), (96, 74, 8), (46, 118, 7), (116, 122, 8),
                      (72, 140, 6), (94, 176, 9)):
        ring(top, cx, cy, r, r * 0.7, pal["thread"], 0.55, alpha=150)

    # ---- лацканы и пуговицы сюртука по краям фартука ---------------------
    top.line([(48, 96), (42, 130), (44, 158)], pal["coat_hi"], width=1.2)
    top.line([(112, 96), (118, 130), (116, 158)], pal["coat_hi"], width=1.2)
    for y in (102, 118, 134, 150):
        top.ellipse(41, y, 1.4, 1.4, pal["brass"])
        top.ellipse(119, y, 1.4, 1.4, pal["brass"])
    # кант по фалдам
    top.line([(24, 160), (30, 186), (36, 204)], pal["trim"], width=0.7)
    top.line([(136, 160), (130, 186), (124, 204)], pal["trim"], width=0.7)

    img = paint(img, lift, seed=5101, outline=1.35, rim=pal["rim"], rim_strength=0.30)
    img = paint(img, top, seed=5102, outline=1.25, rim=pal["rim"], rim_strength=0.38)
    img = clipped(img, _dust_layer(W, H, seed=5103, count=26, color=A.SAWDUST,
                                   alpha=(14, 40), region=(30, 120, 130, 208)))
    return img


def puppeteer_arm_upper(img, pal):
    W, H = img.size
    lay = CL.Layer((W, H))
    # катушка-наплечник на плече
    spool(lay, W * 0.5, 15, 22, 11.0, pal["wood"], pal["wood_dark"],
          pal["lining"], pal["lining_hi"], windings=4)
    # тёмный рукав и латунная манжета
    lay.line([(12, 34), (14, 122)], pal["coat_hi"], width=0.9)
    lay.line([(50, 34), (48, 122)], mix(pal["coat"], INK, 0.4), width=0.9)
    for i in range(3):
        y = 86 + i * 12
        lay.line([(13, y), (51, y - 1)], pal["trim"], width=0.55)
    # нити, обвивающие рукав
    for k in range(3):
        pts = [(16 + k * 3, 40), (30, 58 + k * 6), (44 - k * 2, 78 + k * 8),
               (34, 104 + k * 4), (24, 122)]
        needle_thread(lay, pts, pal["thread"], width=0.55, alpha=150)
    # латунные пуговицы у плеча
    for y in (44, 56):
        lay.ellipse(46, y, 1.4, 1.4, pal["brass"])
    return paint(img, lay, seed=5104, outline=1.1, rim=pal["rim"], rim_strength=0.36)


def puppeteer_arm_lower(img, pal):
    W, H = img.size
    lay = CL.Layer((W, H))
    # длинный рукав-нить: манжета с бахромой из нитей
    for i in range(5):
        x = 14 + i * 7
        lay.line([(x, 6), (x + 2, 44)], mix(pal["coat"], INK, 0.3), width=0.8)
    lay.poly([(12, 4), (44, 4), (46, 46), (10, 46)], pal["coat"], smooth=True)
    lay.line([(12, 44), (46, 44)], pal["trim"], width=0.9)
    # латунный напальчник-напёрсток
    lay.poly([(18, 78), (38, 78), (36, 98), (20, 98)], pal["brass_dark"], smooth=True)
    for i in range(3):
        lay.line([(20 + i * 6, 80), (20 + i * 6, 96)], pal["brass"], width=0.6)
    # кисть-марионетка: фарфор с суставными швами
    lay.line([(20, 88), (17, 102)], mix(pal["ivory"], INK, 0.35), width=0.6)
    lay.line([(36, 88), (39, 102)], mix(pal["ivory"], INK, 0.35), width=0.6)
    lay.line([(22, 104), (36, 104)], mix(pal["ivory"], INK, 0.3), width=0.5)
    # нити, свисающие с манжеты
    for k, x in enumerate((15, 28, 41)):
        lay.line([(x, 45), (x + (k - 1) * 2, 62)], rgba(pal["thread"], 170), width=0.6)
        lay.line([(x + (k - 1) * 2, 62), (x + (k - 1) * 3, 72)],
                 rgba(pal["thread"], 120), width=0.45)
    return paint(img, lay, seed=5105, outline=1.1, rim=pal["rim"], rim_strength=0.36)


def puppeteer_leg_upper(img, pal):
    lay = CL.Layer(img.size)
    lay.line([(36, 12), (34, 60), (36, 140)], mix(pal["trousers"], CANDLE, 0.16), width=0.8)
    lay.line([(22, 16), (20, 80), (24, 140)], mix(pal["trousers"], INK, 0.4), width=0.6)
    # штрипка/подвязка с нитями
    lay.line([(14, 30), (58, 28)], pal["leather"], width=2.2)
    lay.line([(14, 29), (58, 27)], pal["leather_hi"], width=0.6)
    return clipped(img, lay, seed=5106)


def puppeteer_leg_lower(img, pal):
    lay = CL.Layer(img.size)
    # высокий сапог с отворотом (закрывает коленный сустав на верхней кромке)
    lay.poly([(13, 14), (51, 12), (52, 112), (46, 124), (18, 124), (12, 112)],
             pal["boot"], smooth=True)
    lay.poly([(14, 14), (50, 12), (50, 26), (14, 28)], pal["boot_hi"], smooth=True)
    lay.line([(14, 15), (50, 13)], pal["trim"], width=0.8)
    lay.line([(15, 27), (49, 25)], mix(pal["boot"], CANDLE, 0.25), width=0.6)
    lay.line([(31, 32), (33, 118)], mix(pal["boot"], CANDLE, 0.18), width=0.9)
    lay.line([(20, 120), (46, 118)], mix(pal["boot"], INK, 0.5), width=1.2)
    # латунная пряжка на отвороте
    lay.rect(26, 18, 38, 23, pal["brass_dark"])
    lay.rect(29, 20, 35, 21.5, pal["boot"])
    return paint(img, lay, seed=5107, outline=1.1, rim=pal["rim"], rim_strength=0.34)


def puppeteer_foot(img, pal):
    return foot_style(img, pal, "formal", seed=5108)


def puppeteer_scarf(pal):
    """Шарф-нити: три рваные ленты, провисающие вправо-вниз, + длинные нити.

    Пивот (0.06, 0.55) — узел у левого края; в бою шарф уходит за спину.
    Нити и ленты с просветами, чтобы читался «пучок управляющих нитей»,
    а не цельный плащ.
    """
    W, H = 320, 112
    lay = CL.Layer((W, H))

    def strip(control, widths, color, edge=None):
        pts = []
        dense = CL.catmull_rom(control, samples=18)
        ws = np.interp(np.linspace(0, 1, len(dense)),
                       np.linspace(0, 1, len(widths)), widths)
        upper, lower = [], []
        for i, (x, y) in enumerate(dense):
            if i == 0:
                nx, ny = dense[1][0] - x, dense[1][1] - y
            elif i == len(dense) - 1:
                nx, ny = x - dense[-2][0], y - dense[-2][1]
            else:
                nx, ny = dense[i + 1][0] - dense[i - 1][0], dense[i + 1][1] - dense[i - 1][1]
            ln = math.hypot(nx, ny) or 1.0
            nx, ny = -ny / ln, nx / ln
            w = ws[i] * 0.5
            upper.append((x + nx * w, y + ny * w))
            lower.append((x - nx * w, y - ny * w))
        lay.poly(upper + list(reversed(lower)), color, smooth=True)
        if edge:
            lay.line(dense, edge, width=0.7)

    # верхняя лента: от узла к правому краю, провисает
    strip([(14, 54), (60, 42), (130, 48), (200, 66), (270, 84), (316, 92)],
          [16, 15, 13, 10, 6, 2], pal["coat"], pal["trim"])
    # средняя — винная подкладка, короче
    strip([(16, 62), (70, 58), (140, 70), (210, 88), (270, 98)],
          [14, 13, 10, 7, 2], pal["lining"], pal["lining_hi"])
    # нижняя — рваная, уходит вниз
    strip([(18, 70), (60, 76), (120, 92), (180, 104)], [10, 9, 6, 1],
          pal["coat_dark"], mix(pal["coat"], CANDLE, 0.18))
    # поперечные нити-перемычки между лентами
    for x0, y0, x1, y1 in ((60, 46, 58, 74), (130, 54, 128, 86),
                           (200, 72, 196, 96), (270, 86, 266, 100)):
        needle_thread(lay, [(x0, y0), ((x0 + x1) / 2 + 4, (y0 + y1) / 2 + 3),
                            (x1, y1)], pal["thread_dim"], width=0.4, alpha=120)
    # бахрома-нити по нижним кромкам
    tatter_threads(lay, 24, 300, 88, pal["thread"], count=16, lo=4.0, hi_ln=13.0,
                   seed=5109, width=0.55)
    tatter_threads(lay, 40, 250, 46, pal["thread_dim"], count=10, lo=3.0, hi_ln=9.0,
                   seed=5110, width=0.45)
    # узел у пивота
    lay.ellipse(16, 60, 6.5, 7.0, pal["coat"])
    lay.ellipse(16, 60, 4.2, 4.6, pal["lining"])
    ring(lay, 16, 60, 6.5, 7.0, pal["coat_dark"], 0.8)
    lay.ellipse(14.5, 58.5, 1.6, 1.6, pal["brass"])
    lay.ellipse(14.1, 58.1, 0.6, 0.6, pal["brass_hi"])
    # свободные управляющие нити от узла
    for k, (dy, ln) in enumerate(((-20, 26), (-10, 34), (6, 30), (18, 24))):
        pts = [(12, 60 + dy * 0.2), (4, 60 + dy * 0.6), (8, 60 + dy + ln * 0.4)]
        needle_thread(lay, pts, pal["thread"], width=0.55, alpha=160)
        lay.ellipse(pts[-1][0], pts[-1][1], 1.0, 1.0, pal["thread"])
    # петли нитей внутри полотнища
    for cx, cy, r in ((60, 58, 8), (140, 50, 10), (230, 58, 7), (104, 78, 6),
                      (196, 76, 9), (280, 86, 6)):
        ring(lay, cx, cy, r, r * 0.55, pal["thread"], 0.5, alpha=150)
    img = lay.image()
    # рваные просветы: шарф не должен быть цельным полотном
    img = CL.chip_holes(img, 5112, count=16, rmin=2.0, rmax=6.0)
    img = CL.add_outline(img, 1.25)
    img = CL.add_rim(img, pal["rim"], 2, 0.35)
    return CL.add_grain(img, 5111, grain=0.03)


# ============================================================================
# 2. workshop_apprentice — Подмастерье (Акт II, enemy.apprentice)
# ============================================================================

PAL_APPRENTICE = _with_common(dict(
    shirt=mix(BONE, SLATE, 0.62),
    shirt_hi=mix(BONE, CANDLE, 0.22),
    shirt_dark=mix(SLATE, BONE, 0.28),
    apron=A.LEATHER,
    apron_hi=A.LEATHER_LIGHT,
    apron_dark=A.LEATHER_DARK,
    trousers=mix(SLATE, TEAL, 0.32),
    trousers_dark=mix(SLATE, INK, 0.30),
    boot=mix(INK, WINE, 0.28),
    boot_hi=mix(SLATE, TEAL, 0.25),
    sole=mix(INK, DEEP, 0.2),
    wood=A.WOOD,
    wood_hi=A.WOOD_LIGHT,
    wood_dark=A.WOOD_DARK,
    brass=GOLD,
    brass_dark=A.BRASS_DARK,
    brass_hi=A.BRASS_LIGHT,
    thread=A.THREAD_DIM,
    kerchief=mix(WINE, EMBER, 0.28),
    patch=mix(BONE, SLATE, 0.46),
    sawdust=A.SAWDUST,
    rim=A.RIM,
))


def apprentice_torso(img, pal):
    W, H = img.size
    lift = CL.Layer((W, H))
    top = CL.Layer((W, H))

    # ---- рубаха: воротник-стойка и косой ворот ----------------------------
    # плотная «пробка» ворота: голова садится в неё без просвета фона
    lift.poly([(62, 0), (98, 0), (102, 28), (94, 50), (80, 56), (66, 50),
               (58, 28)], pal["shirt"], smooth=True)
    lift.poly([(56, 52), (66, 36), (80, 44), (94, 36), (104, 52), (96, 66),
               (80, 60), (64, 66)], pal["shirt"], smooth=True)
    lift.line([(64, 52), (80, 46), (96, 52)], pal["shirt_dark"], width=0.6)
    # воротник-стойка: мягкие складки у шеи вместо острых уголков
    lift.line([(66, 22), (70, 40)], pal["shirt_dark"], width=0.7)
    lift.line([(94, 22), (90, 40)], pal["shirt_dark"], width=0.7)
    lift.line([(68, 20), (74, 32)], pal["shirt_hi"], width=0.5)
    # узел косынки под подбородком
    lift.poly([(68, 34), (92, 34), (90, 50), (80, 56), (70, 50)], pal["kerchief"],
              smooth=True)
    lift.ellipse(80, 40, 7.0, 5.4, pal["kerchief"])
    lift.ellipse(78.4, 38.4, 3.0, 2.2, mix(pal["kerchief"], CANDLE, 0.25))
    lift.poly([(74, 46), (86, 46), (82, 62), (78, 62)], pal["kerchief"], smooth=True)
    lift.line([(78, 52), (80, 60)], mix(pal["kerchief"], CANDLE, 0.2), width=0.4)

    # ---- большой рабочий фартук ------------------------------------------
    apron = [(52, 78), (108, 78), (120, 148), (124, 202), (38, 204), (42, 148)]
    top.poly(apron, pal["apron"], smooth=True)
    # шейный ремень и талия
    top.line([(62, 78), (56, 40)], pal["apron_dark"], width=2.6)
    top.line([(98, 78), (104, 40)], pal["apron_dark"], width=2.6)
    top.line([(38, 152), (80, 146), (124, 150)], pal["apron_dark"], width=3.2)
    top.line([(38, 151), (80, 145), (124, 149)], pal["apron_hi"], width=0.7)
    # завязка-бантик сзади, свисающая сбоку
    top.line([(116, 152), (128, 168), (122, 184)], pal["apron_dark"], width=1.6)
    top.line([(116, 152), (104, 170), (110, 186)], pal["apron_dark"], width=1.6)
    top.ellipse(116, 152, 2.4, 2.4, pal["apron_dark"])
    # нагрудный карман
    top.poly([(62, 108), (98, 107), (100, 140), (60, 141)], pal["apron_hi"],
             smooth=True)
    top.line([(62, 108), (98, 107)], pal["apron_dark"], width=0.7)
    top.line([(61, 124), (99, 123)], pal["apron_dark"], width=0.6)
    # инструменты в кармане: карандаш, стамеска, маленький молоток
    top.line([(70, 104), (72, 90)], mix(A.WOOD, AMBER, 0.3), width=1.8)
    top.line([(72, 90), (72, 86)], CANDLE, width=1.2)
    top.line([(88, 104), (87, 88)], pal["brass_dark"], width=1.4)
    top.poly([(83, 88), (91, 88), (91, 84), (83, 84)], A.STEEL, smooth=False)
    top.line([(92, 104), (95, 96)], pal["wood_dark"], width=1.6)
    top.poly([(91, 96), (99, 92), (101, 97), (94, 100)], A.STEEL_DARK, smooth=False)
    # петля для молотка
    ring(top, 54, 150, 5.0, 3.2, pal["apron_dark"], 1.0)
    # швы по краям фартука
    for (x0, y0, x1, y1) in ((56, 84, 50, 146), (104, 84, 112, 146)):
        top.line([(x0, y0), (x1, y1)], pal["thread"], width=0.5)
    # латунные люверсы на ремне
    for x, y in ((58, 82), (102, 82), (42, 146), (122, 146)):
        top.ellipse(x, y, 1.7, 1.7, pal["brass_dark"])
        top.ellipse(x - 0.4, y - 0.4, 0.6, 0.6, pal["brass_hi"])
    # заплатки на рубахе
    top.poly([(36, 104), (52, 102), (54, 122), (38, 124)], pal["patch"], smooth=True)
    for i in range(4):
        top.line([(38, 106 + i * 4), (52, 104 + i * 4)], pal["thread"], width=0.45)
    # косынка на шее
    top.poly([(64, 52), (80, 58), (96, 52), (92, 68), (80, 74), (68, 68)],
             pal["kerchief"], smooth=True)
    top.line([(68, 56), (80, 62), (92, 56)], mix(pal["kerchief"], CANDLE, 0.25),
             width=0.6)
    top.ellipse(80, 64, 2.0, 2.0, pal["kerchief"])
    # опилки на фартуке
    img = paint(img, lift, seed=5201, outline=1.3, rim=pal["rim"], rim_strength=0.30)
    img = paint(img, top, seed=5202, outline=1.2, rim=pal["rim"], rim_strength=0.36)
    img = clipped(img, _dust_layer(W, H, seed=5203, count=34, color=pal["sawdust"],
                                   alpha=(18, 60), region=(36, 90, 124, 204)))
    return img


def apprentice_arm_upper(img, pal):
    """Закатанный рукав: рубаха до локтя, манжета-валик, ниже — дерево."""
    W, H = img.size
    lay = CL.Layer((W, H))
    # рукав: сужается от плеча к локтю, скруглённый верх
    lay.poly([(16, 0), (48, 0), (50, 18), (49, 56), (45, 68), (19, 68),
              (15, 56), (14, 18)], pal["shirt"], smooth=True)
    lay.line([(18, 6), (32, 3), (44, 8)], pal["shirt_hi"], width=0.9)
    lay.line([(17, 60), (45, 58)], pal["shirt_dark"], width=0.6)
    # валик манжеты
    lay.poly([(15, 58), (49, 56), (50, 72), (45, 80), (19, 80), (14, 72)],
             pal["shirt_dark"], smooth=True)
    lay.line([(16, 60), (48, 58)], pal["shirt_hi"], width=0.7)
    lay.line([(18, 78), (46, 76)], mix(pal["shirt"], INK, 0.3), width=0.5)
    for i in range(3):
        x = 22 + i * 9
        lay.line([(x, 61), (x + 2, 78)], mix(pal["shirt_dark"], pal["shirt"], 0.4),
                 width=0.5)
    # дерево предплечья ниже манжеты
    lay.poly([(20, 80), (44, 78), (42, 128), (22, 128)], pal["wood"], smooth=True)
    lay.line([(24, 84), (23, 126)], pal["wood_dark"], width=0.6)
    lay.line([(40, 82), (41, 126)], pal["wood_hi"], width=0.6)
    lay.line([(20, 84), (44, 82)], pal["brass_dark"], width=1.8)
    lay.line([(20, 83), (44, 81)], pal["brass_hi"], width=0.45)
    # заплатка на рукаве
    lay.poly([(24, 28), (38, 26), (40, 42), (26, 44)], pal["patch"], smooth=True)
    for i in range(3):
        lay.line([(26, 31 + i * 4), (38, 29 + i * 4)], pal["thread"], width=0.4)
    return paint(img, lay, seed=5204, outline=1.1, rim=pal["rim"], rim_strength=0.34)


def apprentice_arm_lower(img, pal):
    """Деревянный протез предплечья: шарнир локтя, резная кисть, латунь."""
    W, H = img.size
    lay = CL.Layer((W, H))
    # латунная муфта локтя у верхней кромки (пивот)
    lay.poly([(12, 0), (44, 0), (46, 14), (10, 14)], pal["brass_dark"], smooth=True)
    lay.line([(12, 2), (44, 2)], pal["brass_hi"], width=0.8)
    lay.line([(10, 13), (46, 13)], pal["brass"], width=0.6)
    # дерево предплечья
    lay.poly([(12, 14), (44, 13), (42, 78), (14, 78)], pal["wood"], smooth=True)
    # волокна
    for k, off in enumerate((-7, -2, 3, 8)):
        pts = [(28 + off, 18), (27 + off + k, 36), (29 + off - k, 56), (28 + off, 76)]
        lay.line(pts, rgba(pal["wood_dark"], 150), width=0.45)
    lay.line([(16, 20), (15, 74)], pal["wood_hi"], width=0.6)
    lay.line([(40, 18), (41, 72)], mix(pal["wood"], INK, 0.35), width=0.6)
    # шов склейки и латунные штифты
    lay.line([(28, 22), (28, 74)], mix(pal["wood_dark"], INK, 0.3), width=0.5)
    for y in (30, 50, 68):
        lay.ellipse(28, y, 1.2, 1.2, pal["brass"])
        lay.ellipse(27.6, y - 0.4, 0.45, 0.45, pal["brass_hi"])
    # запястный шарнир
    ball_joint(lay, 28, 80, 5.4, pal["wood"], pal["wood_dark"], brass=True,
               plates=False)
    # резная деревянная кисть: пальцы-сегменты
    for i in range(4):
        x = 18 + i * 5.6
        lay.poly([(x, 86), (x + 4.4, 86), (x + 4.0, 106 + (i % 2) * 3),
                  (x + 0.6, 106 + (i % 2) * 3)], pal["wood"], smooth=True)
        lay.line([(x + 0.8, 88), (x + 0.8, 104)], pal["wood_hi"], width=0.4)
        lay.line([(x + 0.4, 92), (x + 4.0, 92)], pal["wood_dark"], width=0.4)
    # большой палец
    lay.poly([(38, 86), (44, 88), (46, 98), (41, 100), (37, 92)], pal["wood"],
             smooth=True)
    lay.line([(24, 84), (34, 84)], pal["brass_dark"], width=1.2)
    return paint(img, lay, seed=5205, outline=1.1, rim=pal["rim"], rim_strength=0.34)


def apprentice_leg_upper(img, pal):
    lay = CL.Layer(img.size)
    # рабочие штаны: складки, заплата
    lay.line([(36, 10), (34, 70), (36, 142)], mix(pal["trousers"], CANDLE, 0.16),
             width=0.8)
    lay.line([(20, 14), (18, 84), (22, 142)], mix(pal["trousers"], INK, 0.4), width=0.6)
    lay.poly([(22, 54), (42, 52), (44, 74), (24, 76)], pal["patch"], smooth=True)
    for i in range(4):
        lay.line([(24, 57 + i * 5), (42, 55 + i * 5)], pal["thread"], width=0.45)
    # подвёрнутый край штанины
    lay.line([(14, 128), (58, 126)], pal["trousers_dark"], width=2.0)
    lay.line([(14, 127), (58, 125)], mix(pal["trousers"], CANDLE, 0.25), width=0.6)
    return clipped(img, lay, seed=5206)


def apprentice_leg_lower(img, pal):
    lay = CL.Layer(img.size)
    # тяжёлый рабочий ботинок с отворотом и шнуровкой
    lay.poly([(11, 44), (52, 42), (54, 118), (50, 126), (13, 126), (9, 118)],
             pal["boot"], smooth=True)
    lay.line([(11, 46), (52, 44)], pal["boot_hi"], width=1.1)
    lay.line([(11, 50), (52, 48)], mix(pal["boot"], INK, 0.4), width=0.6)
    # шнуровка
    for i in range(4):
        y = 56 + i * 8
        lay.line([(20, y), (30, y + 3)], pal["thread"], width=0.6)
        lay.line([(30, y + 3), (40, y)], pal["thread"], width=0.6)
    # кожаная заплатка
    lay.poly([(30, 88), (48, 86), (49, 106), (32, 108)], pal["patch"], smooth=True)
    for i in range(3):
        lay.line([(32, 92 + i * 5), (47, 90 + i * 5)], pal["thread"], width=0.4)
    lay.line([(14, 122), (50, 120)], pal["sole"], width=1.6)
    return paint(img, lay, seed=5207, outline=1.1, rim=pal["rim"], rim_strength=0.32)


def apprentice_foot(img, pal):
    return foot_style(img, pal, "work", seed=5208)


# ============================================================================
# 3. workshop_doll — незаконченная кукла (Акт II, enemy.doll)
# ============================================================================

PAL_DOLL = _with_common(dict(
    primer=A.PRIMER,
    primer_dark=A.PRIMER_DARK,
    primer_warm=A.PRIMER_WARM,
    wood=A.WOOD,
    wood_hi=A.WOOD_LIGHT,
    wood_dark=A.WOOD_DARK,
    joint=mix(A.WOOD_GREY, INK, 0.15),
    joint_dark=mix(A.WOOD_GREY, INK, 0.55),
    thread=A.THREAD,
    thread_dim=A.THREAD_DIM,
    brass=GOLD,
    brass_dark=A.BRASS_DARK,
    brass_hi=A.BRASS_LIGHT,
    steel=A.STEEL,
    steel_dark=A.STEEL_DARK,
    pencil=A.PENCIL,
    rim=A.RIM,
    rim_cool=A.RIM_COOL,
))


def _dust_layer(W, H, seed, count, color, alpha, region):
    import random
    rng = random.Random(seed)
    lay = CL.Layer((W, H))
    x0, y0, x1, y1 = region
    for _ in range(count):
        x = rng.uniform(x0, x1)
        y = rng.uniform(y0, y1)
        r = rng.uniform(0.5, 1.8)
        lay.ellipse(x, y, r, r * rng.uniform(0.6, 1.2),
                    rgba(color, rng.randint(*alpha)))
    return lay.image()


def doll_torso(img, pal):
    W, H = img.size
    top = CL.Layer((W, H))

    # ---- шея-гнездо: кукла ещё не собрана, видно посадочное место ---------
    top.poly([(60, 0), (100, 0), (102, 26), (92, 46), (80, 52), (68, 46),
              (58, 26)], pal["primer"], smooth=True)
    top.ellipse(80, 30, 20.0, 13.0, mix(pal["primer"], pal["primer_dark"], 0.35))
    top.ellipse(80, 30, 13.0, 9.0, mix(pal["primer_dark"], INK, 0.30))
    top.ellipse(80, 30, 9.4, 6.4, mix(pal["wood"], pal["wood_dark"], 0.45))
    top.ellipse(80, 30, 5.6, 3.8, mix(pal["joint"], INK, 0.35))
    ring(top, 80, 30, 20.0, 13.0, pal["primer_dark"], 0.8)
    # латунные болты крепления гнезда
    for bx, by in ((62, 26), (98, 26), (60, 38), (100, 38)):
        top.ellipse(bx, by, 2.2, 2.2, pal["brass_dark"])
        top.ellipse(bx - 0.5, by - 0.5, 0.8, 0.8, pal["brass_hi"])
    # потёки грунтовки по плечам от гнезда
    for x, ln in ((56, 16), (104, 14)):
        top.line([(x, 34), (x - 1, 34 + ln), (x + 1, 34 + ln + 8)],
                 pal["primer"], width=1.6)
        top.ellipse(x + 1, 42 + ln, 1.4, 1.6, pal["primer"])

    # ---- открытая грудная панель: дерево, шарнир, шестерня, нити ---------
    panel = [(56, 84), (104, 84), (108, 150), (100, 160), (60, 160), (52, 150)]
    top.poly(panel, pal["wood"], smooth=True)
    top.line([(56, 84), (104, 84)], pal["primer"], width=1.6)
    top.line([(52, 150), (60, 160), (100, 160), (108, 150)], pal["primer_dark"],
             width=1.0)
    # двойная обводка панели
    top.line([(56, 84), (52, 150)], pal["joint_dark"], width=1.0)
    top.line([(104, 84), (108, 150)], pal["joint_dark"], width=1.0)
    # волокна дерева внутри панели
    for k, off in enumerate((-9, -4, 2, 8)):
        pts = [(60 + off, 88), (62 + off + k, 108), (58 + off - k, 128),
               (62 + off, 148)]
        needle_thread(top, pts, mix(pal["wood"], pal["wood_dark"], 0.45),
                      width=0.45, alpha=120)
    top.line([(58, 140), (102, 139)], pal["wood_dark"], width=0.5)
    # рёбра-распорки
    for y in (100, 118, 136):
        top.line([(58, y), (102, y - 1)], pal["wood_dark"], width=0.8)
        top.line([(58, y + 1), (102, y)], pal["wood_hi"], width=0.35)
    # центральный шаровой шарнир и шестерня
    ball_joint(top, 80, 118, 9.0, pal["joint"], pal["joint_dark"], brass=True,
               plates=False)
    ring(top, 80, 118, 13.0, 13.0, pal["brass_dark"], 0.8)
    for i in range(10):
        a = math.tau * i / 10
        x = 80 + math.cos(a) * 15.4
        y = 118 + math.sin(a) * 15.4
        top.rect(x - 1.1, y - 1.1, x + 1.1, y + 1.1, pal["brass_dark"])
    # нити, выходящие из шарнира
    for pts in ([(80, 112), (68, 96), (54, 88)],
                [(80, 112), (94, 98), (106, 90)],
                [(80, 126), (88, 146), (96, 160)]):
        needle_thread(top, pts, pal["thread"], width=0.6, alpha=180)
    # разметка сборщика: красные стрелки и засечки
    top.line([(62, 92), (72, 100)], pal["pencil"], width=0.7)
    top.line([(72, 100), (72, 94)], pal["pencil"], width=0.7)
    top.line([(72, 100), (66, 101)], pal["pencil"], width=0.7)
    top.line([(94, 92), (104, 98)], pal["pencil"], width=0.6)
    top.line([(94, 92), (98, 88)], pal["pencil"], width=0.6)
    # ---- белая грунтовка: потёки и граница прокраса ----------------------
    top.line([(52, 120), (48, 142), (52, 160)], pal["primer"], width=2.4)
    top.line([(108, 126), (112, 146), (110, 162)], pal["primer"], width=2.0)
    for x, ln in ((50, 18), (56, 14), (104, 16), (112, 20)):
        top.line([(x, 150), (x + 1.5, 150 + ln)], pal["primer"], width=1.4)
        top.ellipse(x + 1.5, 150 + ln, 1.3, 1.5, pal["primer"])
    # ---- швы на «шкуре» куклы -------------------------------------------
    for i in range(4):
        y = 62 + i * 3
        top.line([(46, y), (54, y + 1)], pal["thread"], width=0.5)
        top.line([(106, y + 1), (114, y)], pal["thread"], width=0.5)
    top.line([(40, 170), (58, 166)], pal["thread_dim"], width=0.5)
    top.line([(102, 166), (120, 170)], pal["thread_dim"], width=0.5)
    # засечки-меридианы на боку
    for i in range(5):
        y = 100 + i * 14
        top.line([(38, y), (42, y + 2)], pal["pencil"], width=0.45)
    img = paint(img, top, seed=5301, outline=1.2, rim=pal["rim"], rim_strength=0.34)

    # ---- отсутствующий фрагмент: скол на правом плече --------------------
    a = np.asarray(img.getchannel("A")).copy()
    yy, xx = np.mgrid[0:H, 0:W]
    bite = (((xx - 132) / 16.0) ** 2 + ((yy - 74) / 20.0) ** 2) < 1.0
    a[bite] = 0
    # лёгкая эрозия края у скола
    for r in range(3):
        ring_shape = (((xx - 132) / (16.0 + r * 2)) ** 2 + ((yy - 74) / (20.0 + r * 2)) ** 2)
        m = (ring_shape < 1.0) & (ring_shape > 0.72)
        a[m] = (a[m] * (1.0 - 0.16 * (r + 1))).astype(np.uint8)
    img.putalpha(Image.fromarray(a, "L"))

    # грунтовочные брызги и пыль
    img = clipped(img, _dust_layer(W, H, seed=5302, count=30, color=pal["primer"],
                                   alpha=(20, 70), region=(34, 60, 128, 204)))
    return img


def doll_arm_upper(img, pal):
    W, H = img.size
    lay = CL.Layer((W, H))
    # плечевой шаровой шарнир прямо на пивоте (верх по центру)
    ball_joint(lay, W * 0.5, 13, 11.0, pal["joint"], pal["joint_dark"], brass=True)
    # деревянное плечо с грунтовкой и волокнами
    lay.poly([(14, 22), (50, 22), (46, 92), (16, 92)], pal["wood"], smooth=True)
    lay.line([(18, 28), (17, 88)], pal["wood_hi"], width=0.7)
    lay.line([(44, 26), (45, 86)], pal["wood_dark"], width=0.6)
    for k in range(3):
        lay.line([(22 + k * 8, 26), (20 + k * 7, 88)], rgba(pal["wood_dark"], 130),
                 width=0.4)
    # грунтовка полосой
    lay.poly([(16, 52), (48, 50), (47, 76), (17, 78)], pal["primer"], smooth=True)
    lay.line([(16, 52), (48, 50)], pal["primer_warm"], width=0.8)
    lay.line([(17, 77), (47, 75)], pal["primer_dark"], width=0.6)
    lay.line([(28, 54), (30, 74)], pal["thread"], width=0.5)
    # потёк грунтовки
    lay.line([(41, 76), (43, 90), (42, 96)], pal["primer"], width=1.2)
    lay.ellipse(42, 97, 1.1, 1.3, pal["primer"])
    # шов и разметка
    for i in range(3):
        lay.line([(34, 30 + i * 4), (42, 32 + i * 4)], pal["thread"], width=0.45)
    lay.line([(44, 34), (40, 44)], pal["pencil"], width=0.6)
    return paint(img, lay, seed=5303, outline=1.1, rim=pal["rim"], rim_strength=0.34)


def doll_arm_lower(img, pal):
    W, H = img.size
    lay = CL.Layer((W, H))
    # локтевой шарнир на верхней кромке
    ball_joint(lay, W * 0.5, 11, 9.5, pal["joint"], pal["joint_dark"], brass=True,
               plates=False)
    # предплечье: половина дерево, половина грунтовка
    lay.poly([(14, 20), (42, 19), (40, 76), (16, 76)], pal["wood"], smooth=True)
    lay.poly([(14, 46), (42, 45), (40, 76), (16, 76)], pal["primer"], smooth=True)
    lay.line([(14, 46), (42, 45)], pal["primer_dark"], width=0.7)
    lay.line([(17, 24), (16, 72)], pal["wood_hi"], width=0.6)
    lay.line([(39, 22), (38, 58)], pal["wood_dark"], width=0.5)
    # шарнир запястья + резная кисть
    ball_joint(lay, 28, 82, 5.0, pal["joint"], pal["joint_dark"], brass=True,
               plates=False)
    for i in range(4):
        x = 19 + i * 5.2
        lay.poly([(x, 88), (x + 4.0, 88), (x + 3.6, 104 + (i % 2) * 2),
                  (x + 0.5, 104 + (i % 2) * 2)], pal["wood"], smooth=True)
        lay.line([(x + 0.6, 90), (x + 0.6, 102)], pal["wood_hi"], width=0.35)
        lay.line([(x + 0.4, 94), (x + 3.6, 94)], pal["joint_dark"], width=0.35)
    # нить, привязанная к запястью
    needle_thread(lay, [(28, 84), (20, 96), (14, 108)], pal["thread"], width=0.55)
    # разметка
    lay.line([(30, 24), (28, 40)], pal["pencil"], width=0.55)
    lay.line([(28, 40), (24, 39)], pal["pencil"], width=0.5)
    # трещинка
    crack_lay(lay, [(34, 48), (36, 56), (33, 62)], width=0.5, alpha=150)
    return paint(img, lay, seed=5304, outline=1.1, rim=pal["rim"], rim_strength=0.34)


def doll_leg_upper(img, pal):
    lay = CL.Layer(img.size)
    # тазобедренный шарнир на верхней кромке
    ball_joint(lay, 36, 13, 10.0, pal["joint"], pal["joint_dark"], brass=True)
    # бедро: дерево с грунтовкой
    lay.poly([(22, 24), (50, 23), (48, 88), (24, 88)], pal["wood"], smooth=False)
    lay.line([(26, 28), (25, 84)], pal["wood_hi"], width=0.6)
    lay.line([(46, 26), (45, 82)], pal["wood_dark"], width=0.5)
    lay.poly([(23, 58), (49, 57), (48, 88), (24, 88)], pal["primer"], smooth=False)
    lay.line([(23, 58), (49, 57)], pal["primer_dark"], width=0.7)
    # коленный шарнир снизу (для чтения конечности)
    lay.ellipse(36, 140, 6.0, 5.0, pal["joint"])
    ring(lay, 36, 140, 6.0, 5.0, pal["joint_dark"], 0.8)
    # потёк и шов
    lay.line([(30, 60), (32, 82), (31, 90)], pal["primer"], width=1.2)
    for i in range(3):
        lay.line([(34, 32 + i * 4), (42, 34 + i * 4)], pal["thread"], width=0.4)
    return paint(img, lay, seed=5305, outline=1.1, rim=pal["rim"], rim_strength=0.32)


def doll_leg_lower(img, pal):
    lay = CL.Layer(img.size)
    ball_joint(lay, 32, 12, 8.5, pal["joint"], pal["joint_dark"], brass=True,
               plates=False)
    lay.poly([(22, 20), (44, 19), (42, 96), (24, 96)], pal["wood"], smooth=False)
    lay.line([(26, 24), (25, 92)], pal["wood_hi"], width=0.5)
    lay.line([(41, 22), (40, 90)], pal["wood_dark"], width=0.5)
    # наполовину проклеенная грунтовка
    lay.poly([(23, 60), (43, 59), (42, 96), (24, 96)], pal["primer"], smooth=False)
    lay.line([(23, 60), (43, 59)], pal["primer_dark"], width=0.6)
    lay.line([(28, 62), (30, 86)], pal["thread"], width=0.4)
    # голеностопный шарнир
    lay.ellipse(33, 122, 5.0, 4.2, pal["joint"])
    ring(lay, 33, 122, 5.0, 4.2, pal["joint_dark"], 0.7)
    # скол края
    lay.line([(40, 40), (43, 52), (41, 62)], pal["joint_dark"], width=0.5)
    return paint(img, lay, seed=5306, outline=1.1, rim=pal["rim"], rim_strength=0.32)


def doll_foot(img, pal):
    """Необутая деревянная ступня: колодка, шарнир, грунтовка."""
    W, H = img.size
    lay = CL.Layer((W, H))
    # колодка
    lay.poly([(12, 8), (38, 6), (56, 14), (70, 22), (68, 30), (52, 34),
              (30, 36), (14, 32), (8, 24)], pal["wood"], smooth=True)
    lay.line([(16, 12), (40, 10)], pal["wood_hi"], width=0.8)
    lay.line([(14, 30), (34, 33), (56, 32)], pal["wood_dark"], width=0.6)
    # резной носок: сегменты-пальцы
    for i in range(3):
        x = 54 + i * 4.4
        lay.line([(x, 22), (x + 1.5, 30)], pal["joint_dark"], width=0.5)
    # грунтовка на пятке
    lay.poly([(10, 18), (26, 16), (28, 32), (12, 34)], pal["primer"], smooth=False)
    lay.line([(10, 18), (26, 16)], pal["primer_warm"], width=0.7)
    # голеностопный шарнир у пивота
    ball_joint(lay, 0.35 * W, 0.30 * H, 5.2, pal["joint"], pal["joint_dark"],
               brass=True, plates=False)
    # потёк грунтовки
    lay.line([(26, 30), (28, 38)], pal["primer"], width=1.0)
    return paint(img, lay, seed=5307, outline=1.1, rim=pal["rim"], rim_strength=0.34)


# ============================================================================
# Реестр костюмов (формат как Tools/staging/costumes/costume_defs.py)
# ============================================================================

COSTUMES = [
    dict(
        id="boss_puppeteer",
        name_ru="Кукловод/Мастер (Акт II)",
        name_en="The Puppeteer / Master",
        owner="boss",
        location="workshop",
        head="head_puppeteer.png",
        head_scale=1.18,
        weapon="weapon_needle.png",
        weapon_preview_angle=-36,
        palette=PAL_PUPPETEER,
        mapping=dict(
            ink="coat_dark", deep="coat", slate="coat_hi", teal="lining",
            moss="coat_dark", wine="lining", ember="brass_dark", amber="trim",
            candle="thread", bone="ivory", porcelain="ivory", gold="brass",
        ),
        part_mapping=dict(
            arm_upper=dict(wine="coat", teal="lining", bone="thread", gold="brass",
                           deep="coat_dark"),
            arm_lower=dict(wine="coat", teal="coat", bone="ivory", gold="brass",
                           deep="coat_dark"),
            leg_upper=dict(slate="trousers", teal="trousers_dark", wine="boot",
                           moss="boot", gold="brass_dark", bone="ivory"),
            leg_lower=dict(slate="trousers", teal="trousers_dark", wine="boot",
                           moss="boot", gold="brass_dark", bone="ivory"),
            foot=dict(slate="boot", teal="boot_hi", wine="boot", moss="boot",
                      deep="sole", bone="ivory", porcelain="ivory", gold="brass_dark",
                      ember="brass_dark", amber="trim", candle="thread"),
        ),
        warp=dict(
            torso=[(0.0, 1.0), (0.14, 1.10), (0.30, 1.14), (0.55, 0.92),
                   (0.82, 1.04), (1.0, 1.10)],
            arm_upper=[(0.0, 1.12), (0.2, 1.06), (0.8, 0.98), (1.0, 1.0)],
            arm_lower=[(0.0, 1.02), (0.6, 1.0), (1.0, 1.08)],
            leg_upper=[(0.0, 1.0), (0.4, 0.97), (1.0, 0.94)],
            leg_lower=[(0.0, 1.0), (1.0, 0.98)],
        ),
        post=dict(torso=puppeteer_torso, arm_upper=puppeteer_arm_upper,
                  arm_lower=puppeteer_arm_lower, leg_upper=puppeteer_leg_upper,
                  leg_lower=puppeteer_leg_lower, foot=puppeteer_foot),
        scarf=puppeteer_scarf,
        with_scarf=True,
        palette_names=["ink", "deep", "slate", "teal", "wine", "ember", "amber",
                       "candle", "bone", "porcelain", "gold"],
        silhouette=("Очень высокий тёмный сюртук с длинными фалдами и винной подкладкой, "
                    "высокий воротник-стойка, кожаный фартук мастера с линейкой и иглами, "
                    "наплечники-катушки с нитью, длинные рукава-нити с бахромой; шарф-нити "
                    "тянутся за спиной. Силуэт выше и «острее» всех костюмов акта I."),
    ),
    dict(
        id="workshop_apprentice",
        name_ru="Подмастерье мастерской (Акт II)",
        name_en="The Workshop Apprentice",
        owner="enemy",
        location="workshop",
        head="head_apprentice.png",
        head_scale=1.02,
        weapon="weapon_hammer.png",
        weapon_preview_angle=-22,
        palette=PAL_APPRENTICE,
        mapping=dict(
            ink="apron_dark", deep="apron_dark", slate="shirt_dark",
            teal="trousers", moss="trousers_dark", wine="kerchief",
            ember="kerchief", amber="apron_hi", candle="shirt_hi",
            bone="shirt", porcelain="shirt_hi", gold="brass",
        ),
        part_mapping=dict(
            arm_upper=dict(wine="kerchief", teal="shirt_dark", moss="shirt_dark",
                           amber="shirt_hi", bone="shirt", porcelain="shirt_hi",
                           gold="brass", deep="shirt_dark", slate="shirt_dark"),
            arm_lower=dict(wine="kerchief", teal="wood_dark", moss="wood",
                           amber="wood_hi", bone="wood", porcelain="wood_hi",
                           gold="brass", deep="wood_dark", slate="wood_dark"),
            leg_upper=dict(slate="trousers", teal="trousers_dark", wine="trousers_dark",
                           moss="trousers", gold="brass_dark", bone="wood",
                           porcelain="wood_hi", ember="wood_dark", candle="wood_hi",
                           amber="wood_dark"),
            leg_lower=dict(slate="boot", teal="boot_hi", wine="apron_dark", moss="boot",
                           amber="wood_dark", bone="wood", porcelain="wood_hi",
                           gold="brass_dark", candle="boot_hi"),
            foot=dict(slate="boot", teal="boot_hi", wine="boot", moss="boot",
                      deep="sole", bone="boot_hi", porcelain="boot_hi",
                      gold="brass_dark", ember="boot_hi", amber="boot_hi",
                      candle="boot_hi"),
        ),
        warp=dict(
            torso=[(0.0, 1.02), (0.2, 1.06), (0.5, 1.0), (0.85, 1.0), (1.0, 1.02)],
            arm_upper=[(0.0, 1.06), (0.5, 1.0), (1.0, 0.96)],
            arm_lower=[(0.0, 1.0), (1.0, 1.02)],
            leg_upper=[(0.0, 1.0), (0.5, 0.99), (1.0, 0.95)],
            leg_lower=[(0.0, 1.0), (1.0, 0.98)],
        ),
        post=dict(torso=apprentice_torso, arm_upper=apprentice_arm_upper,
                  arm_lower=apprentice_arm_lower, leg_upper=apprentice_leg_upper,
                  leg_lower=apprentice_leg_lower, foot=apprentice_foot),
        with_scarf=False,
        palette_names=["ink", "deep", "slate", "teal", "wine", "ember", "amber",
                       "candle", "bone", "porcelain", "gold"],
        silhouette=("Рубаха с закатанными рукавами и косынкой, большой кожаный рабочий "
                    "фартук с карманом и инструментами, заплаты, деревянные протезы обоих "
                    "предплечий с резными кистями и латунными муфтами, рабочие штаны и "
                    "тяжёлые ботинки. Приземистее и «мясистее» базового героя."),
    ),
    dict(
        id="workshop_doll",
        name_ru="Незаконченная кукла (Акт II)",
        name_en="The Unfinished Doll",
        owner="enemy",
        location="workshop",
        head="head_doll.png",
        head_scale=1.0,
        weapon=None,
        palette=PAL_DOLL,
        mapping=dict(
            ink="joint_dark", deep="joint", slate="primer_dark",
            teal="wood_dark", moss="wood", wine="joint_dark", ember="wood_dark",
            amber="primer_warm", candle="primer", bone="primer",
            porcelain="primer_warm", gold="brass",
        ),
        part_mapping=dict(
            arm_upper=dict(wine="pencil", teal="wood_dark", moss="wood",
                           gold="brass", bone="primer", porcelain="primer"),
            arm_lower=dict(wine="pencil", teal="wood_dark", moss="wood",
                           gold="brass", bone="primer", porcelain="primer"),
            leg_upper=dict(wine="pencil", teal="wood_dark", moss="wood",
                           gold="brass", bone="primer", porcelain="primer",
                           slate="primer_dark"),
            leg_lower=dict(wine="pencil", teal="wood_dark", moss="wood",
                           gold="brass", bone="primer", porcelain="primer",
                           slate="primer_dark"),
            foot=dict(wine="pencil", teal="wood_dark", moss="wood", gold="brass",
                      bone="primer", porcelain="primer", deep="joint_dark",
                      slate="primer_dark", ember="wood_dark", amber="primer_warm",
                      candle="primer"),
        ),
        warp=dict(
            torso=[(0.0, 1.0), (0.2, 1.02), (0.5, 0.9), (0.85, 0.94), (1.0, 0.98)],
            arm_upper=[(0.0, 1.0), (0.6, 0.94), (1.0, 0.92)],
            arm_lower=[(0.0, 1.0), (1.0, 0.96)],
            leg_upper=[(0.0, 1.0), (0.5, 0.95), (1.0, 0.9)],
            leg_lower=[(0.0, 1.0), (1.0, 0.94)],
        ),
        post=dict(torso=doll_torso, arm_upper=doll_arm_upper,
                  arm_lower=doll_arm_lower, leg_upper=doll_leg_upper,
                  leg_lower=doll_leg_lower, foot=doll_foot),
        with_scarf=False,
        palette_names=["ink", "deep", "slate", "teal", "moss", "wine", "ember",
                       "amber", "candle", "bone", "porcelain", "gold"],
        silhouette=("Голое дерево и белая грунтовка: открытая грудная панель с шаровым "
                    "шарниром, шестернёй и нитями, скол правого плеча (отсутствующая "
                    "деталь), потёки грунтовки, разметка сборщика, деревянные кисти и "
                    "колодка вместо обуви. Самый «худой» силуэт, заметно уже базового."),
    ),
]

COSTUME_BY_ID = {c["id"]: c for c in COSTUMES}

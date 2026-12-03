#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_trophies.py — детерминированный генератор арта для витрины трофеев хаба
и меню «Книга зала» (Puppeteer of the Abyss).

Выход (всё в Tools/staging/trophies/, в Assets/ ничего не пишется):
    trophy_score.png     192x160  P.Center  партитура без нот
    trophy_ticket.png    192x128  P.Center  половинка билета № 000013
    trophy_candle.png     96x160  P.Center  свеча в латунном подсвечнике
    book_cover.png       256x320  P.Center  «КНИГА ЗАЛА»
    stamp_occupied.png   160x160  P.Center  круглый штамп «ЗАНЯТО»
    stamp_director.png   256x96   P.Center  штамп «РЕЖИССЁРСКИЙ ЭКЗЕМПЛЯР»

Стиль — как у уже отгруженных афиш/оружия: палитра Palette.cs, тёмная
чернильная обводка, тёплый контровой свет справа, потёртости, зерно.
Запуск:
    python Tools/staging/trophies/gen_trophies.py
    python Tools/staging/trophies/gen_trophies.py --only=score,ticket
"""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trophy_lib as L  # noqa: E402
from trophy_lib import (AMBER, BONE, CANDLE, DEEP, EMBER, GOLD, INK, MOSS,  # noqa: E402
                        PORCELAIN, SLATE, TEAL, WINE, Paint, mix)

STAGE = HERE
PREVIEW = STAGE / "preview"
SEED = 20261203
random.seed(SEED)
np.random.seed(SEED)

# ----------------------------------------------------------------------------
# Материалы
# ----------------------------------------------------------------------------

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

WAX = [
    (0.00, mix(BONE, AMBER, 0.34)),
    (0.22, mix(BONE, PORCELAIN, 0.30)),
    (0.50, mix(PORCELAIN, CANDLE, 0.42)),
    (0.72, mix(CANDLE, PORCELAIN, 0.38)),
    (0.88, mix(BONE, CANDLE, 0.28)),
    (1.00, mix(BONE, AMBER, 0.38)),
]

LEATHER = [
    (0.00, mix(WINE, INK, 0.90)),
    (0.18, mix(WINE, INK, 0.56)),
    (0.40, mix(WINE, INK, 0.26)),
    (0.58, mix(WINE, EMBER, 0.08)),
    (0.72, mix(WINE, AMBER, 0.10)),
    (0.86, mix(WINE, EMBER, 0.06)),
    (1.00, mix(WINE, INK, 0.86)),
]

SILK = [
    (0.00, mix(WINE, INK, 0.88)),
    (0.16, mix(WINE, INK, 0.36)),
    (0.34, mix(WINE, EMBER, 0.16)),
    (0.48, mix(WINE, CANDLE, 0.20)),
    (0.60, mix(WINE, EMBER, 0.22)),
    (0.78, mix(WINE, INK, 0.22)),
    (1.00, mix(WINE, INK, 0.84)),
]

PAGE = [
    (0.00, mix(BONE, INK, 0.48)),
    (0.22, mix(BONE, PORCELAIN, 0.30)),
    (0.55, mix(PORCELAIN, CANDLE, 0.35)),
    (0.82, mix(PORCELAIN, AMBER, 0.16)),
    (1.00, mix(BONE, AMBER, 0.20)),
]

INK_VIOLET = (76, 46, 86)
INK_VIOLET_DEEP = (32, 20, 44)
INK_VIOLET_BRIGHT = (112, 72, 114)
INK_RED = (152, 58, 46)
INK_RED_DEEP = (78, 30, 28)
INK_RED_BRIGHT = (188, 94, 68)


# ----------------------------------------------------------------------------
# Общие детали
# ----------------------------------------------------------------------------


def ribbon_layer(length: float, width: float, seed: int, angle: float = 0.0) -> Image.Image:
    """Винная шёлковая лента с рваными концами (готовая повёрнутая картинка)."""
    pad_x, pad_y = 4.0, 5.0
    w = int(math.ceil(length + pad_x * 2))
    h = int(math.ceil(width + pad_y * 2))
    p = Paint((w, h), seed)
    x0, y0 = pad_x, pad_y
    x1, y1 = x0 + length, y0 + width
    m = p.mask_rect(x0, y0, x1, y1)
    rng = random.Random(seed + 1)
    cut = p.blank()
    cd = ImageDraw.Draw(cut)
    wedge = width * 0.62
    cd.polygon(L.P([(x1 + 1, y0 - 1), (x1 + 1, y1 + 1), (x1 - wedge, y0 + width / 2)]), fill=255)
    cd.polygon(L.P([(x0 - 1, y0 - 1), (x0 - 1, y1 + 1), (x0 + wedge, y0 + width / 2)]), fill=255)
    # бахрома на концах
    for _ in range(16):
        side = rng.randrange(2)
        t = rng.uniform(0.08, 0.92)
        depth = rng.uniform(0.8, 2.6)
        if side == 0:
            x = x0 + rng.uniform(-0.4, 0.6)
            y = y0 + width * t
            cd.polygon(L.P([(x - 1, y), (x + depth, y + 0.6),
                            (x - 0.2, y + 1.1)]), fill=255)
        else:
            x = x1 + rng.uniform(-0.6, 0.4)
            y = y0 + width * t
            cd.polygon(L.P([(x + 1, y), (x - depth, y + 0.6),
                            (x + 0.2, y + 1.1)]), fill=255)
    m = ImageChops.subtract(m, cut)
    p.vshade(m, SILK)
    # продольный блик и тень складки
    mid = y0 + width * 0.42
    L.soft_line(p, [(x0 + 3, mid), (x1 - 3, mid)], mix(CANDLE, WINE, 0.45),
                width=0.55, alpha=70, blur=0.5)
    L.soft_line(p, [(x0 + 3, y0 + width * 0.76), (x1 - 3, y0 + width * 0.78)],
                mix(INK, WINE, 0.40), width=0.8, alpha=52, blur=0.6)
    # золотая нить по кромкам
    p.line([(x0 + 1.2, y0 + width * 0.17), (x1 - 1.2, y0 + width * 0.17)],
           mix(GOLD, WINE, 0.50), width=0.32, alpha=90)
    p.line([(x0 + 1.2, y0 + width * 0.83), (x1 - 1.2, y0 + width * 0.83)],
           mix(GOLD, WINE, 0.50), width=0.32, alpha=90)
    p.edge_specks(m, seed + 2, count=9, color=INK, alpha=(16, 62), radius=(0.4, 1.0))
    img = p.finish(contour=2, rim=True, rim_color=AMBER, rim_strength=105,
                   rim_width=2, rim_side="right", scratches=0, edge_wear=4,
                   grain=True, grain_strength=0.5)
    return L.rotate_rgba(img, angle)


def clip_layer(seed: int) -> Image.Image:
    """Латунная скрепка (готовая повёрнутая картинка)."""
    p = Paint((26, 54), seed)

    def wire(pts, width=2.0, dark=0.0):
        m = p.mask_capsule(pts, width)
        p.paint(m, mix(GOLD, INK, 0.34 + dark))
        p.hshade(m, BRASS)
        k = 3
        er = m.filter(ImageFilter.MinFilter(k))
        ring = ImageChops.subtract(m, er)
        p.paint(ring, mix(GOLD, INK, 0.62), alpha=110)

    # внешняя петля (заходит за верхний край листа)
    wire([(9.2, 9.0), (9.2, 34.0), (10.4, 39.0), (13.3, 42.2), (16.4, 40.0),
          (18.0, 34.0), (18.0, 10.0), (16.0, 6.6), (13.2, 6.4), (10.8, 9.4)], 2.0)
    # внутренняя петля
    wire([(12.6, 13.6), (12.6, 31.0), (13.6, 34.2), (16.2, 33.0), (16.2, 12.8)],
         1.7, 0.10)
    # верхняя дуга через край листа — тёплый блик
    L.soft_line(p, [(10.2, 7.6), (13.2, 5.8), (16.2, 7.4)], mix(CANDLE, GOLD, 0.4),
                width=0.9, alpha=150, blur=0.4)
    L.soft_line(p, [(10.4, 40.6), (13.2, 44.6), (16.4, 40.8)],
                mix(GOLD, INK, 0.60), width=0.9, alpha=110, blur=0.4)
    img = p.finish(contour=1, rim=True, rim_color=AMBER, rim_strength=150,
                   rim_width=2, rim_side="right", scratches=3, edge_wear=3,
                   grain=True, grain_strength=0.45)
    return L.rotate_rgba(img, -8.0)


# ----------------------------------------------------------------------------
# 1. Партитура без нот
# ----------------------------------------------------------------------------


def score_page(w: int, h: int, seed: int, groups: int, title: str | None = None,
               subtitle: str | None = None, page_no: str | None = None,
               clef: bool = False, tear: float = 1.2,
               dogear: str | None = None, tone=(1.0, 1.0, 1.0)) -> Image.Image:
    p = Paint((w, h), seed)
    m = L.torn_mask(p, 4.2, 4.2, w - 4.2, h - 4.2, seed, tear=tear, holes=0.8)
    # загнутый уголок: срезаем угол и оставляем сложенный клапан
    flap = None
    if dogear == "tr":
        size = 17.0
        cut = p.blank()
        ImageDraw.Draw(cut).polygon(
            L.P([(w - 4, 4), (w - 4, 4 + size), (w - 4 - size, 4)]), fill=255)
        m = ImageChops.subtract(m, cut.filter(ImageFilter.GaussianBlur(0.18 * L.SS)))
        A, B = (w - 4 - size, 4), (w - 4, 4 + size)
        flap = p.mask_poly([(A[0] + 0.6, A[1] + 0.6), (B[0] - 0.6, B[1] - 0.6),
                            (A[0] + 0.6, B[1] - 0.6)])
    L.paper_paint(p, m, seed, stain_count=4, foxing=9)

    ink = mix(INK, AMBER, 0.28)
    left, right = 13.0, w - 11.0
    line_gap = 4.1
    group_h = line_gap * 4.0
    gap = 7.4
    total_h = groups * group_h + (groups - 1) * gap
    head = 31.0 if title else 10.0
    foot = 12.0 if page_no else 6.0
    top = head + max(0.0, (h - head - foot - total_h) / 2.0)
    top = min(top, h - total_h - foot)

    for g in range(groups):
        y0 = top + g * (group_h + gap)
        for i in range(5):
            y = y0 + i * line_gap
            p.line([(left, y), (right, y)], ink, width=0.55,
                   alpha=122 if i in (0, 4) else 138)
        # скобка системы слева и тактовые черты
        p.line([(left - 1.6, y0 - 0.5), (left - 1.6, y0 + group_h + 0.5)],
               ink, width=0.45, alpha=112)
        bars = int((right - left) // 27)
        for b in range(1, bars):
            bx = left + (right - left) * b / bars
            p.line([(bx, y0 - 0.6), (bx, y0 + group_h + 0.6)], ink,
                   width=0.5, alpha=105)
        if clef and g == 0:
            L.paint_text(p, left + 1.0, y0 + group_h + 3.4, "\U0001D11E",
                         "seguisym", 17.5, mix(INK, AMBER, 0.20), alpha=180)

    # красная линия поля
    p.line([(left - 4.2, top - 3), (left - 4.2, top + total_h + 3)],
           mix(WINE, AMBER, 0.30), width=0.42, alpha=78)

    if title:
        L.paint_text(p, w / 2.0, 20.0, title, "georgia_b", 10.2,
                     mix(INK, AMBER, 0.16), tracking=2.6, align="center", alpha=190)
        p.line([(w / 2.0 - 30, 23.4), (w / 2.0 + 30, 23.4)],
               mix(INK, AMBER, 0.32), width=0.4, alpha=118)
    if subtitle:
        L.paint_text(p, w / 2.0, 28.6, subtitle, "georgia", 4.7,
                     mix(INK, AMBER, 0.26), tracking=1.5, align="center", alpha=135)
    if page_no:
        L.paint_text(p, right - 0.5, h - 9.0, page_no, "georgia", 5.5,
                     mix(INK, AMBER, 0.24), tracking=0.9, align="right", alpha=145)
    # лёгкие карандашные пометки в углу
    L.soft_line(p, [(w - 25, h - 18), (w - 18, h - 21), (w - 13, h - 17)],
                mix(INK, BONE, 0.45), width=0.4, alpha=36, blur=0.35)

    if flap is not None:
        p.paint(flap, mix(PORCELAIN, CANDLE, 0.35), alpha=215)
        p.hshade(flap, [(0.0, mix(PORCELAIN, CANDLE, 0.5)),
                        (1.0, mix(BONE, AMBER, 0.25))])
        p.line([(w - 4, 4), (w - 4 - 17, 4), (w - 4, 4 + 17)],
               mix(INK, BONE, 0.45), width=0.4, alpha=80)
        L.soft_line(p, [(w - 5, 5), (w - 20, 20)], mix(INK, BONE, 0.4),
                    width=0.7, alpha=55, blur=0.45)

    img = L.paper_finish(p, seed, contour=2, rim_strength=78,
                         edge_wear=9, grain=0.58, outline_alpha=232)
    if tuple(tone) != (1.0, 1.0, 1.0):
        arr = np.asarray(img).astype(np.float32)
        arr[..., :3] *= np.array(tone, np.float32)[None, None, :]
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    return img


def build_score() -> Image.Image:
    back = score_page(120, 100, SEED + 1, groups=4, tear=1.35,
                      tone=(0.92, 0.89, 0.83))
    mid = score_page(124, 102, SEED + 2, groups=4, page_no="№ 13",
                     clef=True, tear=1.2, tone=(0.97, 0.95, 0.90))
    front = score_page(128, 106, SEED + 3, groups=3, title="ПАРТИТУРА",
                       subtitle="ЛОЖА ДЛЯ ГЛУХИХ", page_no="ЛОЖА 13",
                       clef=True, dogear="tr", tear=1.1)
    ribbon = ribbon_layer(70, 12, SEED + 4, angle=-42.0)
    clip = clip_layer(SEED + 5)

    canvas = Image.new("RGBA", (192, 160), (0, 0, 0, 0))
    canvas = L.add_drop_shadow(canvas, back, 78, 68, offset=(2.4, 3.2), blur=2.0, alpha=110)
    canvas = L.paste_center(canvas, back, 78, 68)
    canvas = L.add_drop_shadow(canvas, mid, 104, 80, offset=(2.4, 3.4), blur=2.0, alpha=115)
    canvas = L.paste_center(canvas, mid, 104, 80)
    canvas = L.add_drop_shadow(canvas, front, 89, 88, offset=(2.6, 3.6), blur=2.1, alpha=120)
    canvas = L.paste_center(canvas, front, 89, 88)
    # обрывок ленты поверх листов (слева-снизу), скрепка справа сверху
    canvas = L.add_drop_shadow(canvas, ribbon, 47, 126, offset=(1.6, 2.2), blur=1.5, alpha=90)
    canvas = L.paste_center(canvas, ribbon, 47, 126)
    clip_rot = L.rotate_rgba(clip, -12.0)
    clip_rot = L.resize_rgba(clip_rot, (int(round(clip_rot.width * 0.88)),
                                        int(round(clip_rot.height * 0.88))))
    canvas = L.paste_center(canvas, clip_rot, 161, 31)
    canvas = L.apply_watercolor(canvas, SEED + 6, grain=0.016, blotch=0.030,
                                speckle=0.0012, edge_jitter=0.6)
    arr = np.asarray(canvas).astype(np.uint8).copy()
    arr[..., 3][arr[..., 3] < 5] = 0
    return Image.fromarray(arr, "RGBA")


# ----------------------------------------------------------------------------
# 2. Половинка билета № 000013
# ----------------------------------------------------------------------------


def ticket_body() -> Image.Image:
    w, h = 158, 96
    seed = SEED + 10
    p = Paint((w, h), seed)
    m = L.torn_mask(p, 4.0, 4.0, w - 4.0, h - 4.0, seed, tear=0.65,
                    serrate="r", serrate_depth=4.5)
    # перфорация: полукруглые вырезы сверху/снизу
    notch = p.blank()
    nd = ImageDraw.Draw(notch)
    nd.ellipse(L.B(39.0, 4.0, 3.0, 3.0), fill=255)
    nd.ellipse(L.B(39.0, h - 4.0, 3.0, 3.0), fill=255)
    notch = notch.filter(ImageFilter.GaussianBlur(0.15 * L.SS))
    m = ImageChops.subtract(m, notch)
    # вырванный кусок у нижнего правого края
    bite = p.blank()
    ImageDraw.Draw(bite).ellipse(L.B(w - 6.0, h - 13.0, 7.5, 5.5), fill=255)
    m = ImageChops.subtract(m, bite.filter(ImageFilter.GaussianBlur(0.22 * L.SS)))
    L.paper_paint(p, m, seed, stain_count=3, foxing=7)
    # билетная бумага чуть светлее партитуры
    p.paint(m, mix(PORCELAIN, CANDLE, 0.30), alpha=22)

    frame = mix(WINE, INK, 0.24)
    p.line([(7.5, 7.5), (w - 7.5, 7.5), (w - 7.5, h - 7.5), (7.5, h - 7.5),
            (7.5, 7.5)], frame, width=0.95, alpha=205)
    p.line([(10.2, 10.2), (w - 10.2, 10.2), (w - 10.2, h - 10.2),
            (10.2, h - 10.2), (10.2, 10.2)], frame, width=0.4, alpha=150)
    # ромбики в углах рамки
    for xx, yy in ((13.0, 13.0), (w - 13.0, 13.0), (13.0, h - 13.0)):
        p.paint(p.mask_poly([(xx, yy - 2.3), (xx + 2.1, yy), (xx, yy + 2.3),
                             (xx - 2.1, yy)]), frame, alpha=185)
    # лёгкий сгиб билета
    L.soft_line(p, [(112.0, 12.0), (117.0, 44.0), (114.0, 84.0)],
                mix(INK, BONE, 0.42), width=0.8, alpha=34, blur=0.55)
    L.soft_line(p, [(113.2, 12.0), (118.2, 44.0), (115.2, 84.0)],
                mix(PORCELAIN, CANDLE, 0.4), width=0.6, alpha=42, blur=0.5)
    # перфорация (пунктир)
    for yy in np.arange(9.5, h - 8.0, 3.0):
        p.ellipse(39.0, float(yy), 0.45, 0.45, frame, alpha=170)
    # серийный номер на корешке (вертикально, слева от ленты)
    paint_rot_text(p, 33.5, 48.0, "000013", "georgia_b", 4.6,
                   mix(WINE, INK, 0.34), -90.0, alpha=150)

    # выцветшая круглая печать (сверху справа, не мешает номеру)
    fstamp = mix(EMBER, WINE, 0.45)
    p.ring(133.0, 32.0, 13.6, 13.6, fstamp, width=0.9, alpha=46)
    p.ring(133.0, 32.0, 10.8, 10.8, fstamp, width=0.4, alpha=34)
    L.paint_text(p, 133.0, 36.5, "13", "georgia_b", 8.6, fstamp,
                 align="center", alpha=48)
    L.paint_text(p, 133.0, 24.6, "ЛОЖА", "arial_nb", 3.3, fstamp,
                 tracking=0.8, align="center", alpha=38)

    # шапка
    L.paint_text(p, 94.0, 18.6, "КУКОЛЬНЫЙ ТЕАТР", "georgia_b", 5.9,
                 mix(INK, AMBER, 0.16), tracking=1.55, align="center", alpha=210)
    p.line([(41.0, 21.6), (w - 12.0, 21.6)], frame, width=0.4, alpha=145)
    L.paint_text(p, 94.0, 32.0, "ПОЛБИЛЕТА", "georgia", 5.3,
                 mix(INK, AMBER, 0.22), tracking=1.8, align="center", alpha=170)

    # НОМЕР 000013 — главный акцент
    num_color = mix(WINE, INK, 0.22)
    L.paint_text(p, 41.0, 57.0, "№", "georgia_b", 11.0, num_color, alpha=240)
    L.paint_text(p, 52.5, 57.0, "000013", "georgia_b", 20.0, num_color,
                 tracking=1.0, alpha=248)
    p.line([(40.0, 61.5), (w - 12.0, 61.5)], frame, width=0.4, alpha=135)

    L.paint_text(p, 94.0, 73.5, "ЛОЖА 13 · РЯД IV", "georgia", 6.4,
                 mix(INK, AMBER, 0.20), tracking=1.15, align="center", alpha=205)
    L.paint_text(p, 41.0, 84.5, "ЦЕНА: ДВЕ ДУШИ", "georgia", 4.9,
                 mix(INK, AMBER, 0.26), tracking=0.7, alpha=175)
    L.paint_text(p, w - 12.0, 84.5, "СЕЗОН 1913", "georgia", 4.9,
                 mix(INK, AMBER, 0.26), tracking=0.7, align="right", alpha=160)

    # бумажные волокна на линии обрыва
    rng = random.Random(seed + 4)
    for _ in range(14):
        yy = rng.uniform(12, h - 12)
        ln = rng.uniform(1.5, 5.0)
        p.line([(w - 6.0, yy), (w - 6.0 - ln, yy + rng.uniform(-0.7, 0.7))],
               mix(BONE, CANDLE, 0.4), width=0.35, alpha=50)
    return L.paper_finish(p, seed, contour=2, rim_strength=76,
                          edge_wear=8, grain=0.55, outline_alpha=232)


def build_ticket() -> Image.Image:
    body = L.rotate_rgba(ticket_body(), -4.0)
    band = ribbon_layer(104, 9, SEED + 11, angle=86.0)
    canvas = Image.new("RGBA", (192, 128), (0, 0, 0, 0))
    canvas = L.add_drop_shadow(canvas, body, 96, 64, offset=(2.0, 2.8), blur=2.0, alpha=100)
    canvas = L.paste_center(canvas, body, 96, 64)
    # лента обёрнута вокруг корешка билета
    canvas = L.add_drop_shadow(canvas, band, 21, 58, offset=(1.6, 2.2), blur=1.4, alpha=95)
    canvas = L.paste_center(canvas, band, 21, 58)
    # маленький латунный глазок-заклёпка на ленте
    pin = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pin)
    pd.ellipse([3, 3, 13, 13], fill=(GOLD[0], GOLD[1], GOLD[2], 255),
               outline=(INK[0], INK[1], INK[2], 255), width=1)
    pd.ellipse([6, 5, 10, 9], fill=(CANDLE[0], CANDLE[1], CANDLE[2], 255))
    pin = pin.filter(ImageFilter.GaussianBlur(0.3))
    canvas = L.paste_center(canvas, pin, 21, 14)
    canvas = L.apply_watercolor(canvas, SEED + 12, grain=0.014, blotch=0.028,
                                speckle=0.0010, edge_jitter=0.5)
    arr = np.asarray(canvas).astype(np.uint8).copy()
    arr[..., 3][arr[..., 3] < 5] = 0
    return Image.fromarray(arr, "RGBA")


# ----------------------------------------------------------------------------
# 3. Свеча в латунном подсвечнике (трофей Тени)
# ----------------------------------------------------------------------------


def teardrop(cx: float, bottom: float, height: float, width: float,
             lean: float = 0.0, n: int = 26):
    pts = []
    for i in range(n + 1):
        t = i / n
        w = width * 0.5 * math.sin(math.pi * (t ** 0.72)) ** 0.92
        xoff = lean * math.sin(math.pi * t)
        pts.append((cx - w + xoff, bottom - height * t))
    for i in range(n, -1, -1):
        t = i / n
        w = width * 0.5 * math.sin(math.pi * (t ** 0.72)) ** 0.92
        xoff = lean * math.sin(math.pi * t)
        pts.append((cx + w + xoff, bottom - height * t))
    return pts


def candle_flame(p, cx: float, bottom: float, height: float, width: float) -> None:
    outer = p.mask_poly(teardrop(cx, bottom, height, width, lean=0.9))
    p.paint(outer, mix(EMBER, WINE, 0.30), alpha=235)
    p.vshade(outer, [(0.0, mix(EMBER, WINE, 0.32)), (0.40, mix(EMBER, AMBER, 0.25)),
                     (0.66, mix(AMBER, EMBER, 0.55)), (0.86, mix(CANDLE, AMBER, 0.55)),
                     (1.0, mix(AMBER, EMBER, 0.28))])
    inner = p.mask_poly(teardrop(cx + 0.2, bottom - 1.2, height * 0.70, width * 0.60,
                                 lean=0.8))
    p.paint(inner, mix(AMBER, CANDLE, 0.35), alpha=240)
    p.vshade(inner, [(0.0, mix(AMBER, EMBER, 0.25)), (0.5, mix(AMBER, CANDLE, 0.55)),
                     (1.0, mix(CANDLE, PORCELAIN, 0.35))])
    core = p.mask_poly(teardrop(cx + 0.3, bottom - 3.0, height * 0.40, width * 0.30,
                                lean=0.6))
    p.paint(core, mix(CANDLE, PORCELAIN, 0.40), alpha=252)
    tip = p.mask_poly(teardrop(cx + 1.1, bottom - height * 0.24, height * 0.26,
                               width * 0.22, lean=1.0))
    p.paint(tip, mix(CANDLE, PORCELAIN, 0.6), alpha=235)


def build_candle() -> Image.Image:
    W, H = 96, 160
    seed = SEED + 20
    p = Paint((W, H), seed)
    rng = random.Random(seed + 1)
    cx = 48.0
    top = 34.0
    body_bottom = 95.0
    x0, x1 = 39.0, 57.0

    # --- свеча: корпус, оплавленная кромка, потёки ---
    body = p.blank()
    bd = ImageDraw.Draw(body)
    top_pts = []
    for i in range(15):
        x = x0 + (x1 - x0) * i / 14.0
        y = top + 0.75 * math.sin(i * 1.55 + 0.4) + rng.uniform(-0.25, 0.25)
        top_pts.append((x, y))
    bd.polygon(L.P([(x1, body_bottom), (x0, body_bottom)] + top_pts), fill=255)
    drips = [
        (40.2, 8.5, 2.7), (43.6, 16.0, 3.2), (46.6, 7.0, 2.3),
        (51.3, 13.0, 2.9), (55.2, 21.0, 3.3), (56.6, 6.5, 2.1),
    ]
    drip_paths = []
    for dx, ln, wd in drips:
        dy = top + 1.1
        pts = [(dx, dy), (dx + rng.uniform(-0.3, 0.3), dy + ln * 0.5),
               (dx + rng.uniform(-0.25, 0.25), dy + ln)]
        drip_paths.append((pts, wd, ln))
        body = ImageChops.lighter(body, p.mask_ribbon(pts, [wd * 0.8, wd, wd * 0.5]))
        end = pts[-1]
        body = ImageChops.lighter(body, p.mask_ellipse(end[0], end[1] + wd * 0.18,
                                                       wd * 0.52, wd * 0.62))
    body = body.filter(ImageFilter.GaussianBlur(0.09 * L.SS))
    p.paint(body, mix(PORCELAIN, CANDLE, 0.30))
    p.hshade(body, WAX)
    p.radial(body, cx, top + 10.0, 12.0, 12.0, mix(CANDLE, PORCELAIN, 0.35),
             alpha=80, power=1.9)
    p.radial(body, cx, body_bottom - 6.0, 14.0, 8.0, mix(AMBER, BONE, 0.35),
             alpha=34, power=2.0)
    # объёмные потёки поверх воска: светлый жёлоб, тень, блик и капля
    for pts, wd, ln in drip_paths:
        sx, sy = pts[0]
        ex, ey = pts[-1]
        dm = p.mask_ribbon(pts, [wd * 0.78, wd * 0.95, wd * 0.55])
        dm = ImageChops.lighter(dm, p.mask_ellipse(ex, ey + wd * 0.15,
                                                   wd * 0.5, wd * 0.6))
        p.paint(dm, mix(PORCELAIN, CANDLE, 0.48), alpha=150)
        p.hshade(dm, [(0.0, mix(BONE, AMBER, 0.32)), (0.3, mix(PORCELAIN, CANDLE, 0.4)),
                      (0.7, mix(CANDLE, PORCELAIN, 0.5)), (1.0, mix(BONE, AMBER, 0.30))])
        L.soft_line(p, [(sx - wd * 0.42, sy + 0.8), (ex - wd * 0.36, ey - 0.3)],
                    mix(BONE, INK, 0.28), width=0.6, alpha=125, blur=0.35)
        L.soft_line(p, [(sx + wd * 0.36, sy + 0.8), (ex + wd * 0.30, ey - 0.5)],
                    mix(CANDLE, PORCELAIN, 0.6), width=0.5, alpha=190, blur=0.3)
        p.paint(p.mask_ellipse(ex + wd * 0.12, ey + wd * 0.08, wd * 0.26, wd * 0.26),
                mix(CANDLE, PORCELAIN, 0.55), alpha=170)
    # цилиндрический блик и затенение корпуса
    L.soft_line(p, [(52.6, top + 4.0), (53.3, top + 22.0), (52.9, body_bottom - 6.0)],
                mix(CANDLE, PORCELAIN, 0.5), width=1.0, alpha=105, blur=0.7)
    L.soft_line(p, [(42.0, top + 5.0), (41.4, top + 24.0), (41.8, body_bottom - 8.0)],
                mix(BONE, AMBER, 0.32), width=1.1, alpha=95, blur=0.8)
    # талая кромка: неровные наплывы и лужица воска
    for lx, ly, rx, ry in ((40.8, top + 0.6, 2.8, 1.5), (46.4, top - 0.2, 3.2, 1.6),
                           (51.6, top + 0.2, 2.7, 1.4), (55.6, top + 1.0, 2.5, 1.3)):
        p.paint(p.mask_ellipse(lx, ly, rx, ry), mix(BONE, CANDLE, 0.35), alpha=232)
    p.paint(p.mask_ellipse(cx, top + 0.9, 8.8, 2.1),
            mix(BONE, CANDLE, 0.42), alpha=238)
    p.paint(p.mask_ellipse(cx + 0.8, top + 1.1, 6.5, 1.25),
            mix(CANDLE, PORCELAIN, 0.42), alpha=220)
    p.paint(p.mask_ellipse(cx + 2.2, top + 1.4, 2.2, 0.6),
            mix(AMBER, INK, 0.40), alpha=95)
    p.line(top_pts, mix(CANDLE, PORCELAIN, 0.45), width=0.45, alpha=185)
    # фитиль
    p.line([(cx, top + 0.6), (cx + 0.4, top - 2.6), (cx - 0.8, top - 4.2)],
           mix(INK, WINE, 0.25), width=1.25, alpha=245)
    p.line([(cx - 0.7, top - 4.2), (cx - 1.6, top - 5.4)],
           mix(INK, EMBER, 0.25), width=0.85, alpha=205)
    # тлеющий уголёк у основания пламени (связка фитиль-пламя)
    p.paint(p.mask_ellipse(cx + 0.1, top - 4.8, 1.7, 1.1),
            mix(EMBER, AMBER, 0.45), alpha=215)
    p.paint(p.mask_ellipse(cx + 0.1, top - 4.8, 0.8, 0.55),
            mix(CANDLE, AMBER, 0.5), alpha=225)
    # блик на капле-бирке и винный бант
    band = p.mask_rect(x0 - 0.9, 62.0, x1 + 0.9, 68.4, radius=0.45)
    p.paint(band, mix(WINE, INK, 0.26))
    p.hshade(band, SILK)
    p.line([(x0 - 0.9, 62.35), (x1 + 0.9, 62.35)], mix(GOLD, WINE, 0.45),
           width=0.26, alpha=160)
    p.line([(x0 - 0.9, 68.05), (x1 + 0.9, 68.05)], mix(GOLD, WINE, 0.45),
           width=0.26, alpha=150)
    L.soft_line(p, [(41.0, 62.8), (42.2, 67.6)], mix(INK, WINE, 0.5), width=0.4,
                alpha=65, blur=0.3)
    L.soft_line(p, [(54.0, 62.8), (52.8, 67.6)], mix(INK, WINE, 0.5), width=0.4,
                alpha=65, blur=0.3)
    tag = p.mask_capsule([(58.3, 68.7), (58.9, 74.0)], 2.5)
    p.paint(tag, mix(GOLD, INK, 0.36))
    p.hshade(tag, BRASS)
    p.paint(p.mask_ellipse(58.7, 73.4, 0.56, 0.56), INK, alpha=225)

    # --- латунный подсвечник ---
    # тарелка-капельница
    cup_top = p.mask_ellipse(cx, 97.0, 19.6, 4.6)
    cup = ImageChops.lighter(cup_top, p.mask_rect(30.0, 97.0, 66.0, 102.2, radius=3.0))
    cup = ImageChops.lighter(cup, p.mask_ellipse(cx, 102.2, 17.2, 3.6))
    p.paint(cup, mix(GOLD, INK, 0.48))
    p.hshade(cup, BRASS)
    p.paint(cup_top, mix(GOLD, AMBER, 0.22), alpha=235)
    p.hshade(cup_top, [(0.0, mix(GOLD, INK, 0.42)), (0.35, mix(GOLD, AMBER, 0.30)),
                       (0.62, mix(AMBER, GOLD, 0.45)), (0.85, mix(CANDLE, AMBER, 0.42)),
                       (1.0, mix(GOLD, INK, 0.55))])
    p.ring(cx, 97.0, 19.6, 4.6, mix(CANDLE, AMBER, 0.40), width=0.55, alpha=170)
    p.ring(cx, 97.0, 17.2, 3.6, mix(GOLD, INK, 0.55), width=0.4, alpha=140)
    p.ring(cx, 102.2, 17.2, 3.6, mix(INK, GOLD, 0.45), width=0.35, alpha=120)
    # гнездо под свечу
    socket = p.mask_rect(41.2, 90.0, 54.8, 97.6, radius=0.9)
    p.paint(socket, mix(GOLD, INK, 0.54))
    p.hshade(socket, BRASS_DARK)
    p.paint(p.mask_ellipse(cx, 90.2, 7.6, 1.7), mix(GOLD, INK, 0.34), alpha=240)
    p.paint(p.mask_ellipse(cx, 90.2, 6.2, 1.0), mix(INK, WINE, 0.35), alpha=185)
    # стойка-балясина
    stem = p.mask_ribbon([(cx, 102.0), (cx, 107.0), (cx, 112.0), (cx, 118.0),
                          (cx, 124.0), (cx, 130.0), (cx, 137.0)],
                         [7.0, 9.0, 5.4, 8.6, 5.6, 8.0, 10.5])
    p.paint(stem, mix(GOLD, INK, 0.46))
    p.hshade(stem, BRASS)
    L.soft_line(p, [(cx + 2.0, 104.0), (cx + 2.2, 118.0), (cx + 2.6, 134.0)],
                mix(CANDLE, AMBER, 0.40), width=0.6, alpha=175, blur=0.3)
    L.soft_line(p, [(cx - 2.2, 104.0), (cx - 2.4, 118.0), (cx - 2.9, 134.0)],
                mix(INK, GOLD, 0.5), width=0.55, alpha=130, blur=0.3)
    # основание: широкая тарелка одним силуэтом
    base_top = p.mask_ellipse(cx, 138.5, 30.0, 6.2)
    base = ImageChops.lighter(base_top, p.mask_rect(19.0, 138.5, 77.0, 144.5, radius=4.0))
    base = ImageChops.lighter(base, p.mask_ellipse(cx, 142.8, 26.5, 4.2))
    base = ImageChops.lighter(base, p.mask_ellipse(cx, 145.6, 20.5, 2.4))
    p.paint(base, mix(GOLD, INK, 0.50))
    p.hshade(base, BRASS_DARK)
    p.paint(base_top, mix(GOLD, AMBER, 0.22), alpha=235)
    p.hshade(base_top, [(0.0, mix(GOLD, INK, 0.40)), (0.28, mix(GOLD, AMBER, 0.30)),
                        (0.55, mix(AMBER, GOLD, 0.45)), (0.80, mix(CANDLE, AMBER, 0.42)),
                        (1.0, mix(GOLD, INK, 0.52))])
    p.ring(cx, 138.5, 30.0, 6.2, mix(CANDLE, AMBER, 0.42), width=0.58, alpha=165)
    p.ring(cx, 138.5, 23.4, 4.6, mix(INK, GOLD, 0.42), width=0.35, alpha=125)
    p.ring(cx, 138.5, 15.2, 3.1, mix(CANDLE, AMBER, 0.30), width=0.3, alpha=105)
    p.ring(cx, 142.8, 25.9, 3.8, mix(GOLD, INK, 0.58), width=0.38, alpha=140)
    # свет на переднем ободе тарелки и тень под ним
    p.paint(p.mask_arc(cx, 138.5, 29.4, 5.8, 18.0, 162.0, 0.9),
            mix(CANDLE, AMBER, 0.40), alpha=170)
    p.paint(p.mask_arc(cx, 142.8, 25.7, 3.7, 198.0, 342.0, 0.8),
            mix(INK, GOLD, 0.55), alpha=115)
    p.paint(p.mask_ellipse(cx, 145.7, 18.6, 1.3), mix(INK, GOLD, 0.42), alpha=110)
    # ручка-кольцо
    handle = p.mask_ring(84.5, 137.0, 5.3, 5.0, width=2.3)
    conn = p.mask_capsule([(75.0, 142.0), (81.0, 139.4)], 2.3)
    handle = ImageChops.lighter(handle, conn)
    p.paint(handle, mix(GOLD, INK, 0.42))
    p.hshade(handle, BRASS)
    L.soft_line(p, [(82.6, 132.9), (86.6, 134.4), (88.2, 136.8)],
                mix(CANDLE, AMBER, 0.42), width=0.5, alpha=185, blur=0.25)
    # патина и царапины на латуни
    p.scratches_in(cup, seed + 3, count=8, color=mix(AMBER, CANDLE, 0.3),
                   alpha=(22, 62), length=(2.0, 7.0), width=(0.22, 0.4))
    p.scratches_in(base, seed + 5, count=10, color=mix(CANDLE, AMBER, 0.35),
                   alpha=(20, 55), length=(2.0, 8.0), width=(0.22, 0.4))
    p.speckle(base, seed + 4, count=26, color=mix(INK, WINE, 0.35),
              alpha=(16, 50), radius=(0.3, 0.9), blur=0.25)
    p.speckle(stem, seed + 6, count=10, color=mix(INK, WINE, 0.35),
              alpha=(16, 45), radius=(0.25, 0.7), blur=0.2)
    # пламя
    candle_flame(p, cx, top - 5.2, 21.8, 10.3)

    img = p.finish(contour=2, rim=True, rim_color=AMBER, rim_strength=120,
                   rim_width=2, rim_side="right", scratches=0, edge_wear=6,
                   grain=True, grain_strength=0.55)

    # тёплое свечение вокруг пламени (полупрозрачное, вне силуэта)
    canvas = img
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cxg, cyg = 48.6, 20.4
    for rad, col, al, pw in ((23.0, CANDLE, 54, 2.3), (12.0, AMBER, 70, 2.1),
                             (5.2, CANDLE, 78, 1.9)):
        d = np.sqrt(((xx - cxg) / rad) ** 2 + ((yy - cyg) / (rad * 1.15)) ** 2)
        a = np.clip(1.0 - d, 0, 1) ** pw * al
        layer = Image.new("RGBA", (W, H), (col[0], col[1], col[2], 0))
        layer.putalpha(Image.fromarray(a.astype(np.uint8), "L"))
        glow = Image.alpha_composite(glow, layer)
    canvas = Image.alpha_composite(glow, canvas)
    # пара искр над пламенем
    rng2 = random.Random(seed + 7)
    sparks = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sparks)
    for _ in range(3):
        sx = 48.0 + rng2.uniform(-4.5, 5.5)
        sy = rng2.uniform(5.5, 13.0)
        r = rng2.uniform(0.35, 0.6)
        sd.ellipse([sx - r, sy - r, sx + r, sy + r],
                   fill=(CANDLE[0], CANDLE[1], CANDLE[2], rng2.randint(50, 90)))
    canvas = Image.alpha_composite(canvas, sparks)
    # контактная тень
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse([20, 145.0, 76, 152.0],
                                   fill=(INK[0], INK[1], INK[2], 85))
    shadow = shadow.filter(ImageFilter.GaussianBlur(2.0))
    canvas = Image.alpha_composite(shadow, canvas)
    arr = np.asarray(canvas).astype(np.uint8).copy()
    arr[..., 3][arr[..., 3] < 4] = 0
    return Image.fromarray(arr, "RGBA")


# ----------------------------------------------------------------------------
# 4. «КНИГА ЗАЛА» — толстый театральный гроссбух
# ----------------------------------------------------------------------------


def paint_rot_text(p, cx, cy, text, key, size, color, angle,
                   alpha=255, tracking=0.0):
    """Повёрнутый текст на суперсэмплированном полотне Paint (вертикальный корешок)."""
    f = L.font(key, int(round(size * L.SS)))
    widths = [L._PROBE.textlength(ch, font=f) / L.SS for ch in text]
    total = sum(widths) + tracking * max(0, len(text) - 1)
    tw = int(math.ceil((total + size * 2) * L.SS))
    th = int(math.ceil(size * 2.2 * L.SS))
    tile = Image.new("RGBA", (max(8, tw), max(8, th)), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    x = (tw - total * L.SS) / 2.0
    base = th * 0.70
    for ch, wch in zip(text, widths):
        d.text((x, base), ch, font=f, fill=L.rgba(color, alpha), anchor="ls")
        x += wch * L.SS + tracking * L.SS
    tile = tile.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True,
                       fillcolor=(0, 0, 0, 0))
    layer = Image.new("RGBA", p.hi_size, (0, 0, 0, 0))
    layer = L.paste_center(layer, tile, cx * L.SS, cy * L.SS)
    p._blit(layer)


def build_book() -> Image.Image:
    W, H = 226, 292
    seed = SEED + 30
    p = Paint((W, H), seed)
    rng = random.Random(seed + 1)
    pages = (36, 22, 220, 278)
    spine = (16, 18, 34, 272)
    cover = (30, 16, 214, 266)

    # --- блок страниц ---
    pm = p.mask_rect(*pages, radius=1.4)
    # волнистые, потрёпанные кромки страниц справа и снизу
    rngp = random.Random(seed + 2)
    cutp = p.blank()
    cpd = ImageDraw.Draw(cutp)
    for yy in np.arange(pages[1] + 2.0, pages[3] - 2.0, 2.7):
        r = rngp.uniform(0.35, 0.95)
        cpd.ellipse(L.B(pages[2] + 0.1, float(yy), r * 1.35, r), fill=255)
    for xx in np.arange(pages[0] + 2.0, pages[2] - 2.0, 3.3):
        r = rngp.uniform(0.3, 0.9)
        cpd.ellipse(L.B(float(xx), pages[3] + 0.1, r, r * 1.35), fill=255)
    pm = ImageChops.subtract(pm, cutp.filter(ImageFilter.GaussianBlur(0.12 * L.SS)))
    p.paint(pm, mix(BONE, PORCELAIN, 0.35))
    p.hshade(pm, PAGE)
    p.radial(pm, 200.0, 250.0, 26.0, 34.0, mix(AMBER, INK, 0.38), alpha=62, power=1.8)
    p.radial(pm, 60.0, 250.0, 30.0, 30.0, mix(AMBER, INK, 0.32), alpha=36, power=1.9)
    for i, yy in enumerate(np.arange(pages[1] + 1.3, pages[3] - 0.8, 2.15)):
        p.line([(pages[0] + 1.5, float(yy)), (pages[2] - 1.2, float(yy))],
               mix(INK, BONE, 0.40), width=0.26,
               alpha=72 if i % 3 == 0 else (52 if i % 2 else 38))
    # утолщённая пачка страниц: тень и грязь по кромкам
    p.paint(p.mask_rect(pages[2] - 6.5, pages[1], pages[2], pages[3]),
            mix(AMBER, INK, 0.34), alpha=44)
    p.paint(p.mask_rect(pages[0], pages[3] - 12.0, pages[2], pages[3]),
            mix(AMBER, INK, 0.34), alpha=48)
    for xx in np.arange(pages[0] + 2.0, pages[2] - 2.0, 4.6):
        p.line([(float(xx), pages[3] - 12.5), (float(xx), pages[3] - 0.5)],
               mix(INK, AMBER, 0.25), width=0.35, alpha=48)
    p.edge_specks(pm, seed + 2, count=34, color=mix(INK, AMBER, 0.3),
                  alpha=(24, 84), radius=(0.4, 1.3))

    # --- закладка (под крышкой, поверх страниц) ---
    bm_x = 148.0
    bm = p.mask_rect(bm_x, 246.0, bm_x + 12.0, 291.0, radius=0.5)
    cut = p.blank()
    cd = ImageDraw.Draw(cut)
    cd.polygon(L.P([(bm_x - 1, 291.5), (bm_x + 13, 291.5), (bm_x + 6, 279.5)]), fill=255)
    cd.polygon(L.P([(bm_x + 1.0, 291.5), (bm_x + 4.4, 284.0), (bm_x + 7.8, 291.5)]),
               fill=255)
    bm = ImageChops.subtract(bm, cut)
    p.paint(bm, mix(BONE, CANDLE, 0.25))
    p.vshade(bm, [(0.0, mix(BONE, INK, 0.34)), (0.30, mix(PORCELAIN, CANDLE, 0.42)),
                  (0.58, mix(PORCELAIN, CANDLE, 0.62)), (1.0, mix(BONE, AMBER, 0.26))])
    p.line([(bm_x + 1.4, 248.0), (bm_x + 1.4, 290.0)], mix(WINE, INK, 0.30),
           width=0.3, alpha=115)
    p.line([(bm_x + 10.6, 248.0), (bm_x + 10.6, 290.0)], mix(WINE, INK, 0.30),
           width=0.3, alpha=115)
    p.line([(bm_x + 3.2, 249.0), (bm_x + 3.2, 289.0)], mix(GOLD, AMBER, 0.4),
           width=0.25, alpha=130)
    p.line([(bm_x + 8.8, 249.0), (bm_x + 8.8, 289.0)], mix(GOLD, AMBER, 0.4),
           width=0.25, alpha=130)

    # --- корешок ---
    sm = p.mask_rect(*spine, radius=2.2)
    p.paint(sm, mix(WINE, INK, 0.55))
    p.hshade(sm, [(0.0, mix(WINE, INK, 0.90)), (0.30, mix(WINE, INK, 0.62)),
                  (0.65, mix(WINE, EMBER, 0.14)), (0.86, mix(WINE, AMBER, 0.12)),
                  (1.0, mix(WINE, INK, 0.80))])
    for by in (52.0, 148.0, 238.0):
        band = p.mask_rect(spine[0] - 0.6, by - 2.6, spine[2] + 0.4, by + 2.6,
                           radius=1.0)
        p.paint(band, mix(WINE, INK, 0.48))
        p.vshade(band, [(0.0, mix(GOLD, INK, 0.6)), (0.45, mix(GOLD, AMBER, 0.25)),
                        (1.0, mix(GOLD, INK, 0.7))])
        p.line([(spine[0] - 0.4, by - 2.7), (spine[2], by - 2.7)],
               mix(GOLD, AMBER, 0.2), width=0.35, alpha=150)
        p.line([(spine[0] - 0.4, by + 2.7), (spine[2], by + 2.7)],
               mix(GOLD, INK, 0.45), width=0.35, alpha=140)
    # потёртый верхний/нижний каптал
    p.paint(p.mask_rect(spine[0], spine[1] - 0.5, spine[2], spine[1] + 2.8),
            mix(BONE, WINE, 0.35), alpha=80)
    p.paint(p.mask_rect(spine[0], spine[3] - 2.8, spine[2], spine[3] + 0.5),
            mix(BONE, WINE, 0.3), alpha=70)
    # плетёный каптал (полоски)
    for i, xx in enumerate(np.arange(spine[0] + 0.6, spine[2] - 1.2, 1.9)):
        col = mix(BONE, PORCELAIN, 0.3) if i % 2 == 0 else mix(WINE, EMBER, 0.30)
        p.paint(p.mask_rect(float(xx), spine[1] + 0.2, float(xx + 1.15),
                            spine[1] + 3.1, radius=0.3), col, alpha=205)
        p.paint(p.mask_rect(float(xx), spine[3] - 3.1, float(xx + 1.15),
                            spine[3] - 0.2, radius=0.3), col, alpha=185)

    # --- крышка ---
    cm = p.mask_rect(*cover, radius=2.4)
    # сколы/затёртые кромки крышки
    chips = p.blank()
    chd = ImageDraw.Draw(chips)
    rngc = random.Random(seed + 11)
    for cxx, cyy, crx, cry in ((cover[2] - 1.0, cover[1] + 1.5, 3.2, 2.6),
                               (cover[2] - 18.0, cover[1] - 0.5, 2.8, 1.9),
                               (cover[0] + 1.0, cover[3] - 1.0, 3.4, 2.4),
                               (cover[0] - 0.5, cover[1] + 60.0, 1.6, 3.6),
                               (cover[2] + 0.2, cover[1] + 150.0, 1.5, 4.2),
                               (cover[1], cover[3] + 0.2, 4.0, 1.6)):
        chd.ellipse(L.B(cxx, cyy, crx, cry), fill=255)
    cm = ImageChops.subtract(cm, chips.filter(ImageFilter.GaussianBlur(0.10 * L.SS)))
    p.paint(cm, mix(WINE, INK, 0.48))
    p.hshade(cm, LEATHER)
    # крупный кожаный моттлинг (потёртая, неровно выкрашенная кожа)
    hw, hh = p.hi_size[0], p.hi_size[1]
    low = L._smooth_noise(seed + 301, hw, hh, max(8.0, min(hw, hh) / 9.0), octaves=4)
    am = np.clip(np.maximum(low - 0.30, 0.0) ** 1.25 * 180.0, 0, 88)
    lay = Image.new("RGBA", p.hi_size, L.rgba(mix(INK, WINE, 0.35), 0))
    lay.putalpha(Image.fromarray(am.astype(np.uint8), "L"))
    lay.putalpha(ImageChops.multiply(lay.getchannel("A"),
                                     cm.point(lambda v: 255 if v > 96 else 0)))
    p._blit(lay)
    low2 = L._smooth_noise(seed + 302, hw, hh, max(4.0, min(hw, hh) / 26.0), octaves=2)
    am2 = np.clip(np.maximum(low2 - 0.34, 0.0) ** 1.3 * 120.0, 0, 46)
    lay = Image.new("RGBA", p.hi_size, L.rgba(mix(EMBER, WINE, 0.35), 0))
    lay.putalpha(Image.fromarray(am2.astype(np.uint8), "L"))
    lay.putalpha(ImageChops.multiply(lay.getchannel("A"),
                                     cm.point(lambda v: 255 if v > 96 else 0)))
    p._blit(lay)
    # царапины и затёртости кожи
    p.radial(cm, 196.0, 60.0, 60.0, 80.0, mix(AMBER, WINE, 0.28), alpha=20, power=1.6)
    p.radial(cm, 60.0, 232.0, 70.0, 60.0, mix(INK, WINE, 0.35), alpha=34, power=1.8)
    p.speckle(cm, seed + 3, count=200, color=mix(INK, WINE, 0.35),
              alpha=(6, 30), radius=(0.35, 1.5), blur=0.35)
    p.scratches_in(cm, seed + 4, count=34, color=mix(AMBER, BONE, 0.35),
                   alpha=(10, 40), length=(4, 24), width=(0.22, 0.55))
    p.scratches_in(cm, seed + 8, count=14, color=mix(INK, WINE, 0.4),
                   alpha=(10, 34), length=(5, 20), width=(0.3, 0.6))
    # затёртые рёбра и углы (кожа светлеет от трения)
    k = max(5, int(round(1.6 * L.SS)) * 2 + 1)
    ring = ImageChops.subtract(cm, cm.filter(ImageFilter.MinFilter(k)))
    ring = ring.filter(ImageFilter.GaussianBlur(0.7 * L.SS))
    p.paint(ring, mix(EMBER, BONE, 0.32), alpha=66)
    p.radial(cm, 36.0, 240.0, 42.0, 26.0, mix(AMBER, INK, 0.40), alpha=46, power=1.7)
    # затёртые пятна у углов
    for ccx, ccy, crx, cry in ((cover[0] + 15, cover[1] + 15, 24, 20),
                               (cover[2] - 15, cover[1] + 15, 24, 20),
                               (cover[0] + 15, cover[3] - 15, 22, 18)):
        p.radial(cm, ccx, ccy, crx, cry, mix(EMBER, BONE, 0.30),
                 alpha=38, power=2.2)

    # --- золотой обрез и уголки ---
    inset = 12.0
    frame_col = GOLD
    p.line([(cover[0] + inset, cover[1] + inset), (cover[2] - inset, cover[1] + inset),
            (cover[2] - inset, cover[3] - inset), (cover[0] + inset, cover[3] - inset),
            (cover[0] + inset, cover[1] + inset)], frame_col, width=1.35, alpha=225)
    inset2 = 15.6
    p.line([(cover[0] + inset2, cover[1] + inset2), (cover[2] - inset2, cover[1] + inset2),
            (cover[2] - inset2, cover[3] - inset2), (cover[0] + inset2, cover[3] - inset2),
            (cover[0] + inset2, cover[1] + inset2)], mix(GOLD, AMBER, 0.25),
           width=0.5, alpha=165)

    def corner_mould(cx, cy, sx, sy):
        size = 23.0
        tri = p.mask_poly([(cx, cy), (cx + sx * size, cy), (cx, cy + sy * size)])
        p.paint(tri, mix(GOLD, INK, 0.34))
        p.hshade(tri, BRASS)
        p.line([(cx + sx * (size - 1.0), cy + sy * 1.0),
                (cx + sx * 1.0, cy + sy * (size - 1.0))],
               mix(GOLD, INK, 0.55), width=0.55, alpha=200)
        p.line([(cx + sx * (size - 4.2), cy + sy * 3.2),
                (cx + sx * 3.2, cy + sy * (size - 4.2))],
               mix(CANDLE, GOLD, 0.4), width=0.45, alpha=150)
        for rx, ry in ((5.0, 5.0), (9.2, 3.4), (3.4, 9.2)):
            p.paint(p.mask_ellipse(cx + sx * rx, cy + sy * ry, 0.75, 0.75),
                    mix(INK, GOLD, 0.35), alpha=190)
        p.paint(p.mask_ellipse(cx + sx * 5.0, cy + sy * 5.0, 0.5, 0.5),
                mix(CANDLE, PORCELAIN, 0.5), alpha=170)

    corner_mould(cover[0] + 2.5, cover[1] + 2.5, 1, 1)
    corner_mould(cover[2] - 2.5, cover[1] + 2.5, -1, 1)
    corner_mould(cover[0] + 2.5, cover[3] - 2.5, 1, -1)
    corner_mould(cover[2] - 2.5, cover[3] - 2.5, -1, -1)

    # --- золотое тиснение: глаз, название, орнамент ---
    ecx, ecy = (cover[0] + cover[2]) / 2.0, 56.0
    ew, eh = 21.0, 8.8
    gold_t = mix(GOLD, INK, 0.16)
    upper = [(ecx - ew + 2 * ew * (i / 12.0),
              ecy - eh * math.sin(math.pi * (i / 12.0))) for i in range(13)]
    lower = [(ecx - ew + 2 * ew * (i / 12.0),
              ecy + eh * 0.82 * math.sin(math.pi * (i / 12.0))) for i in range(13)]
    p.line(upper, gold_t, width=1.3, alpha=235)
    p.line(lower, gold_t, width=1.05, alpha=225)
    p.line([(ecx - ew * 0.84, ecy - 1.2), (ecx, ecy - eh * 0.58),
            (ecx + ew * 0.84, ecy - 1.2)], mix(GOLD, INK, 0.30),
           width=0.42, alpha=110)
    # радужка с бликом
    p.paint(p.mask_ellipse(ecx, ecy + 0.6, 5.1, 4.7), mix(INK, WINE, 0.30), alpha=232)
    p.ring(ecx, ecy + 0.6, 5.1, 4.7, gold_t, width=0.75, alpha=238)
    p.paint(p.mask_ellipse(ecx, ecy + 0.6, 3.2, 3.0),
            mix(GOLD, AMBER, 0.22), alpha=238)
    p.paint(p.mask_ellipse(ecx, ecy + 0.6, 1.1, 1.1), INK, alpha=252)
    p.paint(p.mask_ellipse(ecx - 1.7, ecy - 0.8, 0.85, 0.85),
            mix(CANDLE, PORCELAIN, 0.5), alpha=238)
    # реснички-штрихи по уголкам
    for sx in (-1, 1):
        for k2 in range(3):
            x0 = ecx + sx * (ew - 0.8)
            y0 = ecy - 1.2 + k2 * 1.5
            p.line([(x0, y0), (x0 + sx * (2.6 + k2 * 0.5), y0 - 2.2 + k2 * 1.1)],
                   mix(GOLD, INK, 0.25), width=0.38, alpha=175)
    L.paint_text(p, ecx, 75.0, "ТЕАТР КУКОЛ", "georgia_b", 5.4,
                 mix(GOLD, AMBER, 0.28), tracking=2.1, align="center", alpha=180)
    # название
    L.paint_emboss(p, ecx, 122.0, "КНИГА", "georgia_b", 33.5,
                   main=mix(GOLD, AMBER, 0.30), hi=mix(CANDLE, PORCELAIN, 0.35),
                   lo=INK, depth=1.15, tracking=4.2, align="center",
                   alpha=245, hi_alpha=185, lo_alpha=205)
    L.paint_emboss(p, ecx, 170.0, "ЗАЛА", "georgia_b", 40.0,
                   main=mix(GOLD, AMBER, 0.30), hi=mix(CANDLE, PORCELAIN, 0.35),
                   lo=INK, depth=1.25, tracking=6.0, align="center",
                   alpha=245, hi_alpha=185, lo_alpha=205)
    # орнамент-разделитель
    p.line([(ecx - 34, 190.0), (ecx - 6, 190.0)], GOLD, width=0.8, alpha=220)
    p.line([(ecx + 6, 190.0), (ecx + 34, 190.0)], GOLD, width=0.8, alpha=220)
    p.paint(p.mask_poly([(ecx, 186.0), (ecx + 4.0, 190.0), (ecx, 194.0),
                         (ecx - 4.0, 190.0)]), GOLD, alpha=235)
    p.paint(p.mask_ellipse(ecx - 40.0, 190.0, 1.15, 1.15), GOLD, alpha=210)
    p.paint(p.mask_ellipse(ecx + 40.0, 190.0, 1.15, 1.15), GOLD, alpha=210)
    L.paint_text(p, ecx, 208.0, "ЗАПИСИ · СЕЗОН 1913", "georgia", 6.2,
                 mix(GOLD, AMBER, 0.35), tracking=2.1, align="center", alpha=195)
    L.paint_text(p, ecx, 242.0, "№ 13", "georgia_b", 6.0,
                 mix(GOLD, AMBER, 0.3), tracking=2.0, align="center", alpha=165)
    # тонкие потёртости поверх золота: тиснение теряет блеск
    p.scratches_in(cm, seed + 6, count=22, color=mix(BONE, CANDLE, 0.4),
                   alpha=(8, 28), length=(3, 16), width=(0.2, 0.45))
    p.speckle(cm, seed + 7, count=90, color=INK, alpha=(8, 26),
              radius=(0.3, 1.0), blur=0.3)
    p.speckle(cm, seed + 9, count=40, color=mix(AMBER, BONE, 0.35),
              alpha=(10, 34), radius=(0.3, 0.9), blur=0.3)
    # патина на золотых уголках и рамке
    for ccx, ccy in ((cover[0] + 10, cover[1] + 10),
                     (cover[2] - 10, cover[1] + 10),
                     (cover[0] + 10, cover[3] - 10),
                     (cover[2] - 10, cover[3] - 10)):
        p.paint(p.mask_ellipse(ccx, ccy, 4.2, 3.2), mix(INK, WINE, 0.35), alpha=42)

    img = p.finish(contour=2, rim=True, rim_color=AMBER, rim_strength=140,
                   rim_width=2, rim_side="right", scratches=0, edge_wear=16,
                   grain=True, grain_strength=0.6)
    img = L.rotate_rgba(img, -3.0)
    canvas = Image.new("RGBA", (256, 320), (0, 0, 0, 0))
    canvas = L.paste_center(canvas, img, 128, 160)
    arr = np.asarray(canvas).astype(np.uint8).copy()
    arr[..., 3][arr[..., 3] < 5] = 0
    return Image.fromarray(arr, "RGBA")


# ----------------------------------------------------------------------------
# 4b. Корешок/уголок билета ложи № 13 (афиша box13)
# ----------------------------------------------------------------------------


def build_box13() -> Image.Image:
    W, H = 128, 128
    seed = SEED + 60
    w, h = 106, 102
    p = Paint((w, h), seed)
    m = L.torn_mask(p, 4.0, 4.0, w - 4.0, h - 4.0, seed, tear=0.95,
                    serrate="r", serrate_depth=3.6)
    # дополнительно вырван низ и правый нижний угол
    bites = p.blank()
    bd = ImageDraw.Draw(bites)
    bd.ellipse(L.B(w - 5.0, h - 8.0, 8.0, 6.5), fill=255)
    bd.ellipse(L.B(w - 26.0, h - 3.5, 7.0, 5.0), fill=255)
    bd.ellipse(L.B(w - 3.5, h - 34.0, 4.5, 7.0), fill=255)
    m = ImageChops.subtract(m, bites.filter(ImageFilter.GaussianBlur(0.16 * L.SS)))
    L.paper_paint(p, m, seed, stain_count=3, foxing=8)
    p.paint(m, mix(PORCELAIN, CANDLE, 0.30), alpha=20)

    frame = mix(WINE, INK, 0.22)
    # рамка сохранилась только по верхнему и левому краю угла
    p.line([(7.5, 7.5), (w - 7.5, 7.5)], frame, width=1.0, alpha=210)
    p.line([(7.5, 7.5), (7.5, h - 8.0)], frame, width=1.0, alpha=210)
    p.line([(10.2, 10.2), (w - 10.2, 10.2)], frame, width=0.4, alpha=155)
    p.line([(10.2, 10.2), (10.2, h - 11.0)], frame, width=0.4, alpha=155)
    # угловой росчерк
    p.paint(p.mask_poly([(13.0, 10.6), (16.4, 14.0), (13.0, 17.4),
                         (9.6, 14.0)]), frame, alpha=200)
    p.paint(p.mask_ellipse(13.0, 14.0, 1.3, 1.3), mix(INK, GOLD, 0.35), alpha=200)
    # след перфорации
    for yy in np.arange(12.0, h - 12.0, 3.0):
        p.ellipse(93.0, float(yy), 0.42, 0.42, frame, alpha=115)

    # тексты
    L.paint_text(p, 53.0, 20.0, "КУКОЛЬНЫЙ ТЕАТР", "georgia_b", 4.8,
                 mix(INK, AMBER, 0.18), tracking=1.2, align="center", alpha=200)
    p.line([(20.0, 23.2), (86.0, 23.2)], frame, width=0.35, alpha=130)
    L.paint_text(p, 53.0, 35.0, "ЛОЖА", "georgia", 5.6,
                 mix(INK, AMBER, 0.22), tracking=2.2, align="center", alpha=175)
    num = mix(WINE, INK, 0.20)
    L.paint_text(p, 28.0, 62.0, "№", "georgia_b", 12.0, num, alpha=240)
    L.paint_text(p, 40.0, 63.0, "13", "georgia_b", 27.0, num, alpha=248)
    p.line([(20.0, 68.0), (86.0, 68.0)], frame, width=0.35, alpha=120)
    L.paint_text(p, 20.0, 82.0, "ЦЕНА: ДВЕ ДУШИ", "georgia", 4.2,
                 mix(INK, AMBER, 0.26), tracking=0.4, alpha=170)
    L.paint_text(p, 86.0, 82.0, "СЕЗОН 1913", "georgia", 4.2,
                 mix(INK, AMBER, 0.26), tracking=0.4, align="right", alpha=150)
    L.paint_text(p, 20.0, 92.0, "BOX 13 · РЯД IV", "georgia", 4.2,
                 mix(INK, AMBER, 0.22), tracking=0.5, alpha=145)
    # выцветший штамп ложи (дуга окружности, обрезанная обрывом)
    fstamp = mix(EMBER, WINE, 0.45)
    p.ring(92.0, 50.0, 24.0, 24.0, fstamp, width=1.0, alpha=52)
    p.ring(92.0, 50.0, 19.6, 19.6, fstamp, width=0.5, alpha=40)
    L.paint_text(p, 92.0, 54.0, "13", "georgia_b", 10.0, fstamp,
                 align="center", alpha=48)
    # серийный номер вдоль перфорации
    paint_rot_text(p, 99.0, 48.0, "000013", "georgia_b", 4.4,
                   mix(INK, AMBER, 0.28), -90.0, alpha=130)
    # волокна на обрывах
    rng = random.Random(seed + 4)
    for _ in range(14):
        yy = rng.uniform(12, h - 12)
        ln = rng.uniform(1.2, 4.0)
        p.line([(w - 6.0, yy), (w - 6.0 - ln, yy + rng.uniform(-0.6, 0.6))],
               mix(BONE, CANDLE, 0.4), width=0.32, alpha=48)
    for _ in range(10):
        xx = rng.uniform(12, w - 14)
        ln = rng.uniform(1.2, 3.6)
        p.line([(xx, h - 6.0), (xx + rng.uniform(-0.6, 0.6), h - 6.0 - ln)],
               mix(BONE, CANDLE, 0.4), width=0.32, alpha=46)
    # сгиб-залом
    L.soft_line(p, [(58.0, 12.0), (63.0, 50.0), (59.0, 90.0)],
                mix(INK, BONE, 0.40), width=0.8, alpha=30, blur=0.5)
    L.soft_line(p, [(59.2, 12.0), (64.2, 50.0), (60.2, 90.0)],
                mix(PORCELAIN, CANDLE, 0.4), width=0.55, alpha=38, blur=0.45)

    body = L.paper_finish(p, seed, contour=2, rim_strength=80,
                          edge_wear=9, grain=0.58, outline_alpha=232)
    body = L.rotate_rgba(body, -6.0)
    ribbon = ribbon_layer(54, 10, SEED + 61, angle=-34.0)

    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    canvas = L.add_drop_shadow(canvas, ribbon, 30, 99, offset=(1.6, 2.2),
                               blur=1.5, alpha=85)
    canvas = L.paste_center(canvas, ribbon, 30, 99)
    canvas = L.add_drop_shadow(canvas, body, 65, 63, offset=(2.0, 2.6),
                               blur=1.9, alpha=100)
    canvas = L.paste_center(canvas, body, 65, 63)
    canvas = L.apply_watercolor(canvas, SEED + 62, grain=0.014, blotch=0.028,
                                speckle=0.0010, edge_jitter=0.5)
    arr = np.asarray(canvas).astype(np.uint8).copy()
    arr[..., 3][arr[..., 3] < 5] = 0
    return Image.fromarray(arr, "RGBA")


# ----------------------------------------------------------------------------
# 5. Круглый штамп «ЗАНЯТО» (афиша box13)
# ----------------------------------------------------------------------------


def fit_size(text: str, key: str, max_w: float, start: float, floor: float,
             tracking_ratio: float = 0.0) -> float:
    size = start
    while size > floor:
        if L.text_width(text, key, size, size * tracking_ratio) <= max_w:
            return size
        size -= 0.5
    return floor


def clear_border(img: Image.Image, margin: int = 2) -> Image.Image:
    """Обнуляет альфу у самой кромки холста (убирает ореол чернил у углов)."""
    arr = np.asarray(img).astype(np.uint8).copy()
    a = arr[..., 3]
    a[:margin, :] = 0
    a[-margin:, :] = 0
    a[:, :margin] = 0
    a[:, -margin:] = 0
    arr[..., 3] = a
    return Image.fromarray(arr, "RGBA")


def build_stamp_occupied() -> Image.Image:
    W = 160
    S = 2
    big = Image.new("RGBA", (W * S, W * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    white = (255, 255, 255, 255)
    cx = cy = 80.0
    # кольца: широкое внешнее и тонкое внутреннее, между ними — дуговой текст
    d.ellipse([(cx - 63.5) * S, (cy - 63.5) * S, (cx + 63.5) * S, (cy + 63.5) * S],
              outline=white, width=int(8.5 * S))
    d.ellipse([(cx - 50.0) * S, (cy - 50.0) * S, (cx + 50.0) * S, (cy + 50.0) * S],
              outline=white, width=int(2.4 * S))
    # дуговой текст
    L.arc_text(big, cx, cy, 55.9, "КУКОЛЬНЫЙ ТЕАТР · ЛОЖА 13", "arial_nb", 6.1,
               white, top=True, alpha=255, tracking=0.35)
    L.arc_text(big, cx, cy, 55.9, "BOX 13 · СЕЗОН 1913", "arial_nb", 5.7,
               white, top=False, alpha=255, tracking=0.3)
    # ромбы в свободных секторах кольца
    for ang in (math.radians(45), math.radians(135), math.radians(225),
                math.radians(315)):
        dx0, dy0 = math.cos(ang) * 55.4, math.sin(ang) * 55.4
        d.polygon([((cx + dx0) * S, (cy + dy0 - 2.6) * S),
                   ((cx + dx0 + 2.3) * S, (cy + dy0) * S),
                   ((cx + dx0) * S, (cy + dy0 + 2.6) * S),
                   ((cx + dx0 - 2.3) * S, (cy + dy0) * S)], fill=white)
    # брызги ink (фактура резинового штампа)
    rngs = random.Random(SEED + 41)
    for _ in range(12):
        ang = rngs.uniform(0, math.tau)
        rr = rngs.uniform(43.0, 48.5)
        bx, by = cx + math.cos(ang) * rr, cy + math.sin(ang) * rr
        br = rngs.uniform(0.6, 1.6)
        d.ellipse([(bx - br) * S, (by - br) * S, (bx + br) * S, (by + br) * S],
                  fill=white)
    # ЗАНЯТО
    size_z = fit_size("ЗАНЯТО", "arial_nb", 82.0, 30.0, 18.0, tracking_ratio=0.06)
    f = L.font("arial_nb", int(round(size_z * S)))
    tr = 1.5
    tw = sum(L._PROBE.textlength(ch, font=f) for ch in "ЗАНЯТО") + tr * S * 5
    x = cx * S - tw / 2.0
    for ch in "ЗАНЯТО":
        d.text((x, 64.0 * S), ch, font=f, fill=white, anchor="ls")
        x += L._PROBE.textlength(ch, font=f) + tr * S
    # центральная эмблема-глаз: зрачок ровно в P.Center (80, 80)
    ew, eh = 19.0, 8.0
    up = [(cx - ew + 2 * ew * (i / 12.0),
           cy - eh * math.sin(math.pi * (i / 12.0))) for i in range(13)]
    lo = [(cx - ew + 2 * ew * (i / 12.0),
           cy + eh * 0.88 * math.sin(math.pi * (i / 12.0))) for i in range(13)]
    d.line([(px * S, py * S) for px, py in up], fill=white, width=int(1.7 * S))
    d.line([(px * S, py * S) for px, py in lo], fill=white, width=int(1.4 * S))
    d.ellipse([(cx - 4.9) * S, (cy - 4.6) * S, (cx + 4.9) * S, (cy + 4.6) * S],
              outline=white, width=int(1.3 * S))
    d.ellipse([(cx - 2.2) * S, (cy - 2.2) * S, (cx + 2.2) * S, (cy + 2.2) * S],
              fill=white)
    for sx in (-1, 1):
        for k2 in range(2):
            x0 = cx + sx * (ew - 0.4)
            y0 = cy - 1.2 + k2 * 2.0
            d.line([(x0 * S, y0 * S),
                    ((x0 + sx * (2.4 + k2 * 0.4)) * S, (y0 - 2.0 + k2 * 1.5) * S)],
                   fill=white, width=int(1.0 * S))
    # OCCUPIED
    f2 = L.font("arial_b", int(round(9.4 * S)))
    text2 = "OCCUPIED"
    tr2 = 2.2
    tw2 = sum(L._PROBE.textlength(ch, font=f2) for ch in text2) + tr2 * S * (len(text2) - 1)
    x = cx * S - tw2 / 2.0
    for ch in text2:
        d.text((x, 101.0 * S), ch, font=f2, fill=white, anchor="ls")
        x += L._PROBE.textlength(ch, font=f2) + tr2 * S
    # серийный номер
    f3 = L.font("georgia_b", int(round(5.2 * S)))
    text3 = "№ 000013"
    tw3 = sum(L._PROBE.textlength(ch, font=f3) for ch in text3)
    d.text((cx * S - tw3 / 2.0, 115.0 * S), text3, font=f3, fill=white, anchor="ls")

    flat = L.resize_rgba(big, (W, W))
    ink = L.inkify(flat, SEED + 40, INK_RED_DEEP, INK_RED, INK_RED_BRIGHT,
                   density_lo=0.82, holes=0.055, grain=0.14, edge_soften=0.34)
    rot = L.rotate_rgba(ink, -5.0)
    canvas = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    # второй, более слабый оттиск (резиновый штамп «дважды»)
    ghost = L.rotate_rgba(ink, -3.4)
    canvas = L.paste_center(canvas, ghost, cx + 2.0, cy + 2.2, alpha=38)
    canvas = L.paste_center(canvas, rot, cx, cy)
    canvas = clear_border(canvas, 3)
    return canvas


# ----------------------------------------------------------------------------
# 6. Продолговатый штамп «РЕЖИССЁРСКИЙ ЭКЗЕМПЛЯР»
# ----------------------------------------------------------------------------


def build_stamp_director() -> Image.Image:
    W, H = 256, 96
    S = 2
    big = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    white = (255, 255, 255, 255)
    # рамка (с запасом от углов холста: штамп поворачивается в готовом виде)
    d.rounded_rectangle([18 * S, 14 * S, 238 * S, 82 * S], radius=int(4.5 * S),
                        outline=white, width=int(3.0 * S))
    d.rounded_rectangle([22 * S, 18 * S, 234 * S, 78 * S], radius=int(2.0 * S),
                        outline=white, width=int(1.25 * S))
    # угловые ромбы и короткие насечки
    for xx, yy in ((18.0, 14.0), (238.0, 14.0), (18.0, 82.0), (238.0, 82.0)):
        d.polygon([(xx * S, (yy - 3.2) * S), ((xx + 3.6) * S, yy * S),
                   (xx * S, (yy + 3.2) * S), ((xx - 3.6) * S, yy * S)], fill=white)
    for xx in (26.0, 230.0):
        d.line([(xx * S, 44 * S), (xx * S, 48 * S)], fill=white, width=int(1.0 * S))

    def centered(text, key, size, tracking, baseline):
        f = L.font(key, int(round(size * S)))
        tw = sum(L._PROBE.textlength(ch, font=f) for ch in text) + tracking * S * (len(text) - 1)
        x = W * S / 2.0 - tw / 2.0
        for ch in text:
            d.text((x, baseline * S), ch, font=f, fill=white, anchor="ls")
            x += L._PROBE.textlength(ch, font=f) + tracking * S

    centered("РЕЖИССЁРСКИЙ", "arial_nb", 25.0, 1.6, 39.0)
    centered("ЭКЗЕМПЛЯР", "arial_nb", 28.0, 2.8, 62.5)
    d.line([(72 * S, 68.0 * S), (184 * S, 68.0 * S)], fill=white, width=int(0.9 * S))
    centered("DIRECTOR'S COPY · № 13", "arial_b", 8.2, 1.7, 76.5)
    # ромбы по краям нижней строки
    for xx in (60.0, 196.0):
        d.polygon([(xx * S, (74.0 - 2.2) * S), ((xx + 2.5) * S, 74.0 * S),
                   (xx * S, (74.0 + 2.2) * S), ((xx - 2.5) * S, 74.0 * S)], fill=white)

    flat = L.resize_rgba(big, (W, H))
    ink = L.inkify(flat, SEED + 50, INK_VIOLET_DEEP, INK_VIOLET, INK_VIOLET_BRIGHT,
                   density_lo=0.80, holes=0.055, grain=0.15, edge_soften=0.36)
    rot = L.rotate_rgba(ink, -1.2)
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ghost = L.rotate_rgba(ink, -0.6)
    canvas = L.paste_center(canvas, ghost, W / 2.0 + 1.4, H / 2.0 + 1.5, alpha=30)
    canvas = L.paste_center(canvas, rot, W / 2.0, H / 2.0)
    return clear_border(canvas, 3)


# ----------------------------------------------------------------------------
# Сборка / валидация
# ----------------------------------------------------------------------------

ITEMS = [
    ("score", "trophy_score", "trophy_score.png", (192, 160), build_score),
    ("ticket", "trophy_ticket", "trophy_ticket.png", (192, 128), build_ticket),
    ("candle", "trophy_candle", "trophy_candle.png", (96, 160), build_candle),
    ("book", "book_cover", "book_cover.png", (256, 320), build_book),
    ("box13", "trophy_box13", "trophy_box13.png", (128, 128), build_box13),
    ("occupied", "stamp_occupied", "stamp_occupied.png", (160, 160), build_stamp_occupied),
    ("director", "stamp_director", "stamp_director.png", (256, 96), build_stamp_director),
]


def validate(img: Image.Image, size) -> dict:
    errors = []
    warnings = []
    if img.mode != "RGBA":
        errors.append(f"mode {img.mode}, expected RGBA")
    if tuple(img.size) != tuple(size):
        errors.append(f"size {img.size}, expected {tuple(size)}")
    a = np.asarray(img)[..., 3]
    h, w = a.shape
    cov16 = float((a > 16).mean())
    cov128 = float((a >= 128).mean())
    if cov128 < 0.15:
        errors.append(f"opaque share {cov128:.3f} < 0.15")
    if cov128 > 0.70:
        errors.append(f"opaque share {cov128:.3f} > 0.70")
    if int(a.min()) != 0:
        errors.append(f"alpha_min={int(a.min())}, expected 0")
    if int(a.max()) < 250:
        errors.append(f"alpha_max={int(a.max())}, expected >= 250")
    if not ((a > 0) & (a < 250)).any():
        warnings.append("no semi-transparent pixels (no AA edge?)")
    # углы прозрачны
    m = 12
    corners = {
        "tl": a[0:m, 0:m], "tr": a[0:m, w - m:w],
        "bl": a[h - m:h, 0:m], "br": a[h - m:h, w - m:w],
    }
    corner_max = {k: int(v.max()) for k, v in corners.items()}
    for k, v in corner_max.items():
        if v > 8:
            errors.append(f"corner {k} not transparent (max alpha {v})")
    # пивот P.Center
    if int(a[h // 2, w // 2]) < 64:
        errors.append("P.Center not attached: centre pixel transparent")
    # поля
    ys, xs = np.where(a > 16)
    bbox = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None
    margins = None
    if bbox:
        margins = [bbox[0], bbox[1], w - 1 - bbox[2], h - 1 - bbox[3]]
        if min(margins) < 1:
            warnings.append(f"silhouette touches canvas edge: margins {margins}")
    return {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "metrics": {
            "size": [int(w), int(h)],
            "mode": img.mode,
            "bbox": bbox,
            "coverage16": round(cov16, 4),
            "coverage128": round(cov128, 4),
            "alpha_min": int(a.min()),
            "alpha_max": int(a.max()),
            "alpha_semi_share": round(float(((a > 0) & (a < 250)).mean()), 4),
            "corner_max_alpha": corner_max,
            "edge_margins": margins,
        },
    }


def main(argv):
    only = None
    for arg in argv[1:]:
        if arg.startswith("--only="):
            only = [s.strip() for s in arg.split("=", 1)[1].split(",") if s.strip()]
    print("PUPPETEERS OF THE ABYSS — trophy staging generator")
    print("-" * 62)
    report = {}
    for key, sid, fname, size, fn in ITEMS:
        if only and key not in only and sid not in only:
            continue
        img = fn()
        res = validate(img, size)
        path = STAGE / fname
        img.save(path, "PNG", optimize=True)
        report[sid] = res
        print(f"  {sid:<16} {size[0]:>3}x{size[1]:<3}  "
              f"opaque={res['metrics']['coverage128'] * 100:5.1f}%  "
              f"alpha_max={res['metrics']['alpha_max']:>3}  "
              f"corners={max(res['metrics']['corner_max_alpha'].values()):>2}  "
              f"{'OK' if res['ok'] else 'FAIL'}")
        for e in res["errors"]:
            print("    ERROR:", e)
        for w_ in res["warnings"]:
            print("    WARN :", w_)
    print("-" * 62)
    bad = [k for k, v in report.items() if not v["ok"]]
    print(f"items: {len(report)}; errors: {len(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

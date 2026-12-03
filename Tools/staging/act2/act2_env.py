# -*- coding: utf-8 -*-
"""
act2_env.py — окружение Акта II: живописный задник мастерской и два пропа.

  * env/painted_workshop.png   1024×512 — верстаки, полки, подвесные куклы, шестерни;
  * props/prop_gear.png        96×96    — латунно-железная шестерня, P.Center;
  * props/prop_puppet_hanging.png 128×192 — подвешенная незаконченная кукла,
                                            пивот верх-центр (за нить/гвоздь).

Стиль painted-фонов акта I (Tools/gen_painted_art.py): тёмная «чернильная»
живопись, тёплые свечные пятна света, мазки, виньетка, зерно; бесшовность по
горизонтали (запас PAD, финальное смешивание краёв).

ВАЖНО: painted_workshop — непрозрачный задник (как env/painted_* акта I:
alpha=255). Общий контракт «прозрачный фон / непрозрачная доля 10–80%» относится
к спрайтам (костюмы/головы/оружие/пропы); для фона он неприменим по смыслу.
"""

from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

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
mix = A.mix
rgba = A.rgba

W, H = A.ENV_SIZE          # 1024 x 512
PAD = 160                  # запас для бесшовной укладки по X


# ----------------------------------------------------------------------------
# Живописные пассы (адаптация Tools/gen_painted_art.py под 1024×512)
# ----------------------------------------------------------------------------


def vertical_gradient(size, top, bottom):
    w, h = size
    t = np.linspace(1.0, 0.0, h, dtype=np.float32)[:, None]
    arr = np.array(top, dtype=np.float32)[None, :] * t + \
        np.array(bottom, dtype=np.float32)[None, :] * (1.0 - t)
    arr = np.repeat(arr[:, None, :], w, axis=1)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def add_washes(img, rng):
    washes = [(WINE, 120), (mix(WINE, INK, 0.55), 150), (SLATE, 80),
              (TEAL, 55), (GOLD, 26), (DEEP, 90)]
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    w, h = img.size
    for _ in range(40):
        c, amax = rng.choice(washes)
        cx = rng.randint(-PAD, w + PAD)
        cy = rng.randint(0, h)
        rw = rng.randint(70, 280)
        rh = rng.randint(26, 150)
        d.ellipse([cx - rw, cy - rh, cx + rw, cy + rh],
                  fill=(c[0], c[1], c[2], rng.randint(8, max(10, amax // 3))))
    layer = layer.filter(ImageFilter.GaussianBlur(30))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def draw_wall(img, rng):
    """Задняя стена: вертикальные доски, балки, гвозди."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for x in range(-40, W + 80, 62):
        sh = rng.randint(-6, 8)
        d.rectangle([x, 0, x + 60, H], fill=(24 + sh, 20 + sh, 22 + sh, 26))
        d.line([x, 0, x, H], fill=(8, 7, 9, 90), width=3)
        d.line([x + 2, 0, x + 2, H], fill=(70, 58, 52, 22), width=1)
    # горизонтальный брус под потолком
    d.rectangle([-20, 0, W + 20, 26], fill=(10, 9, 11, 190))
    d.line([-20, 26, W + 20, 26], fill=(mix(GOLD, INK, 0.6)[0:3] + (60,)), width=2)
    # балки
    for bx in range(90, W, 300):
        d.rectangle([bx, 0, bx + 26, H], fill=(11, 10, 12, 150))
        d.line([bx + 12, 0, bx + 12, H], fill=(GOLD[0], GOLD[1], GOLD[2], 18), width=2)
        d.line([bx + 2, 26, bx + 22, 36], fill=(70, 58, 52, 30), width=1)
    # гвозди
    for _ in range(24):
        x = rng.randint(0, W)
        y = rng.randint(30, H - 120)
        d.ellipse([x - 1, y - 1, x + 1, y + 1], fill=(160, 130, 100, 40))
    layer = layer.filter(ImageFilter.GaussianBlur(1.2))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def draw_gears(img, rng):
    """Шестерни на стене: большая и две малые, латунь в темноте."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    def gear(cx, cy, r, teeth, color, alpha_rim=70):
        for i in range(teeth):
            a = math.tau * i / teeth
            x = cx + math.cos(a) * r
            y = cy + math.sin(a) * r
            pts = []
            for da in (-0.16, 0.16):
                aa = a + da
                pts.append((cx + math.cos(aa) * (r + 7), cy + math.sin(aa) * (r + 7)))
            for da in (0.16, -0.16):
                aa = a + da
                pts.append((cx + math.cos(aa) * (r - 4), cy + math.sin(aa) * (r - 4)))
            d.polygon(pts, fill=(color[0], color[1], color[2], 78))
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(color[0], color[1], color[2], 34))
        d.ellipse([cx - r, cy - r, cx + r, cy + r],
                  outline=(color[0], color[1], color[2], alpha_rim), width=3)
        d.ellipse([cx - r * 0.22, cy - r * 0.22, cx + r * 0.22, cy + r * 0.22],
                  fill=(10, 9, 11, 180))
        d.ellipse([cx - r * 0.66, cy - r * 0.66, cx + r * 0.66, cy + r * 0.66],
                  outline=(color[0], color[1], color[2], 40), width=2)
        for k in range(6):
            a = math.tau * k / 6 + 0.3
            x0 = cx + math.cos(a) * r * 0.26
            y0 = cy + math.sin(a) * r * 0.26
            x1 = cx + math.cos(a) * r * 0.62
            y1 = cy + math.sin(a) * r * 0.62
            d.line([x0, y0, x1, y1], fill=(color[0], color[1], color[2], 34), width=2)

    gear(830, 128, 74, 14, GOLD, 80)
    gear(700, 196, 42, 11, mix(GOLD, INK, 0.35), 55)
    gear(940, 238, 34, 10, mix(GOLD, INK, 0.45), 45)
    layer = layer.filter(ImageFilter.GaussianBlur(1.6))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def draw_shelves(img, rng):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    shelves = [(50, 520, 150), (570, 990, 252)]
    for x0, x1, y in shelves:
        # доска и кронштейны
        d.rectangle([x0, y, x1, y + 9], fill=(46, 33, 26, 235))
        d.line([x0, y, x1, y], fill=(GOLD[0], GOLD[1], GOLD[2], 90), width=2)
        d.line([x0, y + 9, x1, y + 9], fill=(12, 10, 12, 220), width=2)
        for bx in range(int(x0) + 30, int(x1), 120):
            d.polygon([(bx, y + 9), (bx + 26, y + 9), (bx + 26, y + 34)],
                      fill=(30, 22, 18, 200))
        # банки с формалином/краской
        x = x0 + 18
        while x < x1 - 30:
            kind = rng.random()
            bw = rng.randint(18, 30)
            bh = rng.randint(24, 52)
            if kind < 0.45:
                c = rng.choice([(96, 40, 48), (54, 76, 70), (108, 82, 48),
                                (64, 54, 84)])
                d.rectangle([x, y - bh, x + bw, y], fill=(c[0], c[1], c[2], 200))
                d.rectangle([x - 2, y - bh - 4, x + bw + 2, y - bh + 1],
                            fill=(GOLD[0], GOLD[1], GOLD[2], 110))
                d.line([x + 3, y - bh + 4, x + 3, y - 4],
                       fill=(BONE[0], BONE[1], BONE[2], 40), width=2)
            elif kind < 0.72:
                # голова куклы на полке
                hr = rng.randint(13, 17)
                hx = x + hr
                hy = y - hr
                d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr],
                          fill=(210, 198, 178, 225))
                d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr],
                          outline=(60, 50, 44, 220), width=2)
                d.ellipse([hx - 6, hy - 3, hx - 2, hy + 2], fill=(16, 14, 16, 255))
                d.ellipse([hx + 2, hy - 3, hx + 6, hy + 2], fill=(16, 14, 16, 255))
                d.line([hx - 5, hy + 8, hx + 5, hy + 8], fill=(80, 60, 50, 220), width=1)
                x += hr * 2 + rng.randint(4, 14)
                continue
            else:
                # катушки и мотки нитей
                c = rng.choice([(110, 36, 48), (200, 164, 92), (70, 98, 90)])
                d.rectangle([x, y - bh, x + bw, y], fill=(40, 30, 24, 210))
                for yy in range(y - bh + 4, y - 2, 5):
                    d.ellipse([x + 2, yy - 2, x + bw - 2, yy + 2],
                              fill=(c[0], c[1], c[2], 120))
            x += bw + rng.randint(10, 26)

    # инструменты, подвешенные на стене между полками
    for (tx, ty, kind) in ((300, 300, "scissors"), (388, 316, "hammer"),
                           (470, 300, "needle")):
        d.line([tx, 26, tx, ty - 10], fill=(160, 130, 100, 60), width=2)
        if kind == "scissors":
            d.line([tx - 18, ty, tx + 6, ty + 40], fill=(150, 156, 160, 200), width=4)
            d.line([tx + 18, ty, tx - 6, ty + 40], fill=(150, 156, 160, 200), width=4)
            d.ellipse([tx - 22, ty + 36, tx - 6, ty + 52],
                      outline=(201, 164, 92, 190), width=2)
            d.ellipse([tx + 6, ty + 36, tx + 22, ty + 52],
                      outline=(201, 164, 92, 190), width=2)
        elif kind == "hammer":
            d.line([tx, ty, tx, ty + 44], fill=(120, 92, 60, 210), width=4)
            d.rectangle([tx - 14, ty - 4, tx + 14, ty + 10],
                        fill=(90, 96, 104, 230))
            d.line([tx - 14, ty - 4, tx + 14, ty - 4], fill=(190, 160, 110, 110), width=1)
        else:
            d.line([tx, ty - 6, tx, ty + 54], fill=(190, 196, 200, 210), width=2)
            d.ellipse([tx - 2, ty - 10, tx + 2, ty - 2], outline=(201, 164, 92, 180), width=1)
    layer = layer.filter(ImageFilter.GaussianBlur(0.9))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def draw_hanging(img, rng):
    """Подвесные куклы и лампы под потолком."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    def puppet(cx, top, s, tint, kind):
        body = mix(BONE, tint, 0.45)
        d.line([cx, 0, cx, top + 26 * s], fill=(170, 140, 100, 90), width=2)
        # крест-вага
        d.rectangle([cx - 13 * s, top, cx + 13 * s, top + 3 * s],
                    fill=(90, 68, 48, 230))
        for sg in (-1, 1):
            d.line([cx + sg * 12 * s, top, cx + sg * 10 * s, top + 8 * s],
                   fill=(170, 140, 100, 70), width=1)
        if kind == "doll":
            hy = top + 30 * s
            hr = 11 * s
            d.ellipse([cx - hr, hy - hr, cx + hr, hy + hr],
                      fill=(body[0], body[1], body[2], 210))
            d.ellipse([cx - hr, hy - hr, cx + hr, hy + hr],
                      outline=(40, 34, 30, 210), width=2)
            d.line([cx - 4 * s, hy - 2 * s, cx - 4 * s, hy + 4 * s],
                   fill=(16, 14, 16, 240), width=int(max(1, 2 * s)))
            d.line([cx + 4 * s, hy - 2 * s, cx + 4 * s, hy + 4 * s],
                   fill=(16, 14, 16, 240), width=int(max(1, 2 * s)))
            d.rectangle([cx - 7 * s, hy + hr + 2, cx + 7 * s, hy + hr + 22 * s],
                        fill=(body[0], body[1], body[2], 190))
            for sg in (-1, 1):
                d.line([cx + sg * 7 * s, hy + hr + 5, cx + sg * 13 * s,
                        hy + hr + 20 * s], fill=(body[0], body[1], body[2], 170),
                       width=max(1, int(2 * s)))
            # нити
            for sg in (-1, 1):
                d.line([cx + sg * 7 * s, hy + hr + 2, cx + sg * 11 * s, top + 3],
                       fill=(170, 140, 100, 55), width=1)
        else:
            # кукла-туловище в мешке
            d.polygon([(cx - 10 * s, top + 14), (cx + 10 * s, top + 14),
                       (cx + 12 * s, top + 44 * s), (cx, top + 52 * s),
                       (cx - 12 * s, top + 44 * s)],
                      fill=(body[0], body[1], body[2], 170))
            d.ellipse([cx - 8 * s, top + 34 * s, cx - 2 * s, top + 40 * s],
                      fill=(16, 14, 16, 200))
            d.ellipse([cx + 2 * s, top + 34 * s, cx + 8 * s, top + 40 * s],
                      fill=(16, 14, 16, 200))

    puppet(150, 34, 1.0, WINE, "doll")
    puppet(410, 26, 0.85, TEAL, "sack")
    puppet(620, 40, 0.9, MOSS, "doll")
    puppet(905, 30, 1.05, WINE, "sack")

    # висящие лампы: тёплые пятна и металлические абажуры
    for lx, ly in ((250, 96), (540, 120), (760, 90), (980, 110)):
        d.line([lx, 26, lx, ly - 16], fill=(150, 120, 90, 80), width=2)
        d.polygon([(lx - 16, ly - 14), (lx + 16, ly - 14), (lx + 9, ly),
                   (lx - 9, ly)], fill=(46, 40, 34, 240))
        d.ellipse([lx - 7, ly, lx + 7, ly + 10],
                  fill=(CANDLE[0], CANDLE[1], CANDLE[2], 45))
    layer = layer.filter(ImageFilter.GaussianBlur(1.1))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def draw_workbench(img, rng):
    """Передний план: верстаки, инструменты, стружка, свечи."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # пол
    d.rectangle([0, H - 92, W, H], fill=(9, 8, 10, 235))
    for x in range(-20, W + 40, 76):
        d.line([x, H - 88, x - 40, H], fill=(70, 58, 50, 26), width=2)
    # верстак слева
    bench_top = H - 118
    d.rectangle([-10, bench_top, 560, bench_top + 14], fill=(58, 42, 32, 245))
    d.line([-10, bench_top, 560, bench_top], fill=(GOLD[0], GOLD[1], GOLD[2], 70), width=2)
    d.line([-10, bench_top + 14, 560, bench_top + 14], fill=(12, 10, 12, 230), width=3)
    for lx in (60, 300, 520):
        d.rectangle([lx, bench_top + 14, lx + 18, H - 20], fill=(30, 23, 19, 235))
    # ящик с инструментом
    d.rectangle([150, bench_top - 26, 290, bench_top], fill=(36, 27, 22, 240))
    d.line([150, bench_top - 26, 290, bench_top - 26],
           fill=(GOLD[0], GOLD[1], GOLD[2], 80), width=2)
    for i in range(4):
        d.rectangle([160 + i * 32, bench_top - 20, 172 + i * 32, bench_top - 4],
                    fill=(90, 96, 104, 200))
    # молоток на верстаке
    d.line([330, bench_top - 3, 372, bench_top - 21], fill=(120, 92, 60, 235), width=5)
    d.rectangle([368, bench_top - 30, 398, bench_top - 14],
                fill=(70, 76, 84, 240))
    # ножницы
    d.line([430, bench_top - 4, 470, bench_top - 22], fill=(160, 166, 170, 220), width=3)
    d.line([430, bench_top - 22, 470, bench_top - 4], fill=(160, 166, 170, 220), width=3)
    d.ellipse([420, bench_top - 10, 434, bench_top + 2],
              outline=(201, 164, 92, 180), width=2)
    d.ellipse([466, bench_top - 10, 480, bench_top + 2],
              outline=(201, 164, 92, 180), width=2)
    # катушки
    for cx in (100, 122, 210):
        d.rectangle([cx, bench_top - 16, cx + 14, bench_top - 2],
                    fill=(46, 34, 26, 240))
        for yy in range(bench_top - 15, bench_top - 2, 4):
            d.line([cx + 2, yy, cx + 12, yy], fill=(110, 36, 48, 190), width=2)
    # свеча с огоньком
    d.rectangle([250, bench_top - 44, 262, bench_top - 2],
                fill=(218, 208, 188, 230))
    d.ellipse([252, bench_top - 52, 260, bench_top - 40],
              fill=(255, 227, 176, 120))
    d.ellipse([253.5, bench_top - 49, 258.5, bench_top - 42],
              fill=(255, 240, 200, 220))
    # стружка и опилки на верстаке
    for _ in range(46):
        x = rng.uniform(20, 540)
        y = rng.uniform(bench_top - 22, bench_top + 8)
        s = rng.uniform(1.0, 3.2)
        d.arc([x - s * 2, y - s, x + s * 2, y + s], rng.randint(0, 180),
              rng.randint(220, 340), fill=(216, 198, 160, rng.randint(40, 110)),
              width=1)
        d.ellipse([x - 0.8, y - 0.8, x + 0.8, y + 0.8],
                  fill=(201, 164, 92, rng.randint(30, 80)))
    # второй верстак справа
    bench_top2 = H - 138
    d.rectangle([600, bench_top2, W + 10, bench_top2 + 12], fill=(54, 39, 30, 245))
    d.line([600, bench_top2, W + 10, bench_top2],
           fill=(GOLD[0], GOLD[1], GOLD[2], 65), width=2)
    for lx in (650, 900):
        d.rectangle([lx, bench_top2 + 12, lx + 16, H - 20],
                    fill=(28, 22, 18, 235))
    # недостроенная кукла на верстаке справа (силуэт)
    d.ellipse([790, bench_top2 - 34, 826, bench_top2 - 2],
              fill=(204, 194, 176, 210))
    d.ellipse([790, bench_top2 - 34, 826, bench_top2 - 2],
              outline=(40, 34, 30, 220), width=2)
    d.line([800, bench_top2 - 20, 802, bench_top2 - 10],
           fill=(16, 14, 16, 220), width=2)
    d.line([812, bench_top2 - 20, 814, bench_top2 - 10],
           fill=(16, 14, 16, 220), width=2)
    d.rectangle([780, bench_top2 - 4, 840, bench_top2 + 2],
                fill=(90, 68, 48, 240))
    layer = layer.filter(ImageFilter.GaussianBlur(0.8))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def add_strokes(img, rng, count=70):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(count):
        c = rng.choice([WINE, GOLD, CANDLE, SLATE, PORCELAIN, (20, 16, 20)])
        x = rng.randint(-PAD, W + PAD)
        y = rng.randint(0, H)
        ln = rng.randint(30, 200)
        ang = rng.uniform(-0.5, 0.5)
        d.line([x, y, x + math.cos(ang) * ln, y + math.sin(ang) * ln],
               fill=(c[0], c[1], c[2], rng.randint(5, 16)), width=rng.randint(2, 8))
    layer = layer.filter(ImageFilter.GaussianBlur(3.2))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def add_glows(img, rng):
    arr = np.array(img.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    yy, xx = np.mgrid[0:h, 0:w]
    lights = [
        (250, 420, 300, CANDLE, 0.16),
        (760, 430, 340, CANDLE, 0.14),
        (830, 128, 260, GOLD, 0.10),
        (540, 120, 240, AMBER, 0.08),
        (150, 140, 220, CANDLE, 0.07),
    ]
    for cx, cy, r, color, strength in lights:
        dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        falloff = np.clip(1.0 - dist / r, 0.0, 1.0) ** 2
        arr += falloff[:, :, None] * np.array(color, dtype=np.float32) * strength
    for _ in range(8):
        cx = rng.randint(0, w)
        cy = rng.randint(0, h)
        r = rng.randint(70, 220)
        dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        falloff = np.clip(1.0 - dist / r, 0.0, 1.0) ** 2
        color = np.array(rng.choice([CANDLE, GOLD, (120, 140, 170)]),
                         dtype=np.float32)
        arr += falloff[:, :, None] * color * 0.06
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def add_dark_edges(img):
    arr = np.array(img.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    yy, xx = np.mgrid[0:h, 0:w]
    nx = (xx - w * 0.5) / (w * 0.5)
    ny = (yy - h * 0.5) / (h * 0.5)
    r = np.clip(np.sqrt(nx * nx + ny * ny), 0, 1.6) / 1.6
    dark = np.clip((r - 0.34) / 0.66, 0, 1) ** 1.3
    arr *= (1.0 - dark[:, :, None] * 0.58)
    top = np.clip(1.0 - yy / (h * 0.60), 0, 1)[:, :, None]
    arr += top * np.array([18, 12, 7], dtype=np.float32) * 0.55
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def add_grain(img, rng, amount=4.5):
    arr = np.array(img.convert("RGB"), dtype=np.float32)
    noise = np.random.default_rng(rng.randint(0, 1 << 30)).normal(0, amount, arr.shape)
    return Image.fromarray(np.clip(arr + noise, 0, 255).astype(np.uint8), "RGB")


def grade_to_mood(img, floor_mean=22.5):
    """Приглушить задник до яркости отгруженных painted_* акта I (~21–26 средней)."""
    arr = np.array(img.convert("RGB"), dtype=np.float32)
    lum = arr @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    mean = float(lum.mean())
    k = max(0.55, min(1.0, (floor_mean - 2.0) / max(1e-5, mean)))
    arr = arr * k
    # лёгкая десатурация и тёплый подъём теней
    lum2 = arr @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    arr = arr * 0.84 + lum2[..., None] * 0.16
    arr = arr * 0.94 + np.array([8.0, 6.0, 5.0], dtype=np.float32) * 0.16
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def wrap_horizontal(img):
    left = img.crop((0, 0, PAD, H))
    right = img.crop((W - PAD, 0, W, H))
    canvas = img.copy()
    canvas.paste(Image.blend(left, right, 0.5), (0, 0))
    canvas.paste(Image.blend(right, left, 0.5), (W - PAD, 0))
    return canvas


def make_painted_workshop():
    rng = random.Random(7401)
    base = vertical_gradient((W, H), (24, 19, 25), (9, 8, 11))
    base = add_washes(base, rng)
    base = draw_wall(base, rng)
    base = draw_gears(base, rng)
    base = draw_shelves(base, rng)
    base = draw_hanging(base, rng)
    base = draw_workbench(base, rng)
    base = add_strokes(base, rng)
    base = add_glows(base, rng)
    base = add_dark_edges(base)
    base = wrap_horizontal(base)
    base = grade_to_mood(base)
    base = add_grain(base, rng, 4.2)
    base = base.filter(ImageFilter.GaussianBlur(0.5))
    img = base.convert("RGBA")
    # непрозрачный задник: alpha=255 (как env/painted_* акта I)
    img.putalpha(Image.new("L", img.size, 255))
    return img


# ============================================================================
# Пропы (спрайты с прозрачным фоном, стиль оружия/декора)
# ============================================================================

BRASS = [
    (0.00, mix(GOLD, INK, 0.86)),
    (0.20, mix(GOLD, INK, 0.40)),
    (0.46, mix(GOLD, AMBER, 0.32)),
    (0.66, mix(AMBER, GOLD, 0.35)),
    (0.80, mix(CANDLE, AMBER, 0.42)),
    (0.91, mix(AMBER, GOLD, 0.30)),
    (1.00, mix(GOLD, INK, 0.72)),
]
IRON = [
    (0.00, mix(SLATE, INK, 0.84)),
    (0.24, mix(SLATE, INK, 0.45)),
    (0.50, mix(SLATE, TEAL, 0.30)),
    (0.70, mix(SLATE, BONE, 0.34)),
    (0.83, mix(SLATE, BONE, 0.50)),
    (0.93, mix(SLATE, TEAL, 0.40)),
    (1.00, mix(SLATE, INK, 0.76)),
]
WOOD = [
    (0.00, mix(A.WOOD, INK, 0.72)),
    (0.26, mix(A.WOOD, INK, 0.30)),
    (0.54, mix(A.WOOD, AMBER, 0.22)),
    (0.72, mix(A.WOOD, AMBER, 0.36)),
    (0.86, mix(A.WOOD, GOLD, 0.24)),
    (1.00, mix(A.WOOD, INK, 0.64)),
]


def make_prop_gear():
    """96×96, P.Center: латунно-железная шестерня с зубьями и облегчающими окнами."""
    p = WL.Paint((96, 96), seed=7501)
    cx = cy = 48.0
    # зубья
    teeth = p.blank()
    for i in range(12):
        a = math.tau * i / 12
        pts = []
        for da, r in ((-0.10, 34.0), (0.10, 34.0), (0.13, 43.0), (-0.13, 43.0)):
            pts.append((cx + math.cos(a + da) * r, cy + math.sin(a + da) * r))
        p.poly(pts, mix(GOLD, INK, 0.4))
        teeth = p.union(teeth, p.mask_poly(pts))
    # тело-диск
    body = p.mask_ellipse(cx, cy, 34.0, 34.0)
    body = p.union(body, teeth)
    # облегчающие отверстия
    for i in range(6):
        a = math.tau * i / 6 + 0.26
        body = p.subtract(body, p.mask_ellipse(cx + math.cos(a) * 20.0,
                                               cy + math.sin(a) * 20.0, 7.0, 7.0))
    # ступица
    hub = p.mask_ellipse(cx, cy, 9.5, 9.5)
    body = p.union(body, hub)
    p.paint(body, mix(GOLD, INK, 0.30))
    p.hshade(body, BRASS)
    p.inner_rim(body, mix(CANDLE, AMBER, 0.35), 150, 0.8)
    # спицы
    for i in range(3):
        a = math.tau * i / 3 + 0.1
        sp = p.mask_capsule([(cx + math.cos(a) * 8.0, cy + math.sin(a) * 8.0),
                             (cx + math.cos(a) * 28.0, cy + math.sin(a) * 28.0)], 7.0)
        sp = p.finalize_masks(sp, p.mask_ellipse(cx, cy, 33.0, 33.0))
        p.paint(sp, mix(GOLD, INK, 0.18))
        p.hshade(sp, BRASS)
        p.inner_rim(sp, mix(AMBER, CANDLE, 0.3), 100, 0.5)
    # центр: тёмная ось с латунной гайкой
    p.ellipse(cx, cy, 6.2, 6.2, mix(GOLD, INK, 0.20))
    p.hshade(p.mask_ellipse(cx, cy, 6.2, 6.2), BRASS)
    p.ellipse(cx, cy, 2.6, 2.6, mix(INK, WINE, 0.3))
    for i in range(6):
        a = math.tau * i / 6
        p.line([(cx + math.cos(a) * 3.0, cy + math.sin(a) * 3.0),
                (cx + math.cos(a) * 5.6, cy + math.sin(a) * 5.6)],
               mix(INK, GOLD, 0.35), 0.4, 200)
    # патина и износ
    p.speckle(body, 7502, 26, mix(TEAL, MOSS, 0.4), alpha=(14, 44), radius=(0.4, 1.3))
    p.scratches_in(body, 7503, 14, color=mix(BONE, AMBER, 0.3),
                   alpha=(16, 50), length=(2, 8), width=(0.3, 0.5))
    p.edge_specks(body, 7504, 10, INK, (40, 120), (0.5, 1.3))
    # блики по зубьям
    for i in range(12):
        a = math.tau * i / 12
        if -1.2 < a < 1.2:
            p.line([(cx + math.cos(a) * 36.0, cy + math.sin(a) * 36.0),
                    (cx + math.cos(a) * 42.0, cy + math.sin(a) * 42.0)],
                   mix(CANDLE, AMBER, 0.4), 0.6, 170)
    return p.finish(contour=2, rim_strength=140,
                    rim_color=mix(AMBER, CANDLE, 0.22), scratches=10, edge_wear=8)


def make_prop_puppet_hanging():
    """128×192, пивот верх-центр: нить -> вага -> незаконченная кукла."""
    p = WL.Paint((128, 192), seed=7601)
    cx = 64.0
    # гвоздь/ушко у пивота
    p.ellipse(cx, 4.0, 4.2, 4.2, mix(GOLD, INK, 0.25))
    p.ellipse(cx, 4.0, 1.8, 1.8, mix(INK, WINE, 0.3))
    p.ring(cx, 4.0, 4.2, 4.2, mix(CANDLE, GOLD, 0.3), 0.6)
    # главная нить вниз к ваге
    p.line([(cx, 8), (cx, 24)], mix(BONE, CANDLE, 0.35), 0.7, 210)
    # деревянная крест-вага
    bar = p.mask_rect(36.0, 22.0, 92.0, 28.0, radius=2.0)
    p.paint(bar, mix(A.WOOD, INK, 0.12))
    p.hshade(bar, WOOD)
    p.inner_rim(bar, mix(AMBER, CANDLE, 0.3), 90, 0.4)
    for bx in (36.0, 92.0):
        p.ellipse(bx, 25.0, 2.0, 2.6, mix(GOLD, INK, 0.3))
        p.ellipse(bx - 0.4, 24.2, 0.7, 0.7, mix(CANDLE, AMBER, 0.35), alpha=210)
    # нити от ваги к суставам
    strings = [
        ([(40.0, 28.0), (44.0, 46.0), (46.0, 56.0)], 0.55),
        ([(88.0, 28.0), (84.0, 46.0), (82.0, 56.0)], 0.55),
        ([(cx, 28.0), (cx, 44.0)], 0.65),
        ([(50.0, 28.0), (52.0, 88.0), (50.0, 112.0)], 0.45),
        ([(78.0, 28.0), (76.0, 88.0), (78.0, 112.0)], 0.45),
        ([(cx, 28.0), (cx + 14.0, 70.0), (cx + 18.0, 92.0)], 0.4),
    ]
    for pts, w in strings:
        p.line(pts, mix(BONE, CANDLE, 0.35), w, 180)
    # голова: деревянный шар, лицо не вырезано
    head = p.mask_ellipse(cx, 68.0, 16.5, 17.5)
    p.paint(head, mix(A.WOOD, INK, 0.10))
    p.hshade(head, WOOD)
    p.inner_rim(head, mix(AMBER, CANDLE, 0.28), 110, 0.6)
    # шов через темя и две прорези-глазницы (как у head_doll, но в профиль)
    p.line([(cx - 15.0, 58.0), (cx - 6.0, 52.0), (cx + 4.0, 52.5), (cx + 14.0, 58.0)],
           mix(INK, WINE, 0.3), 0.7, 190)
    for sx in (-5.5, 5.5):
        p.line([(cx + sx, 64.0), (cx + sx, 73.0)], mix(INK, DEEP, 0.2), 1.6, 240)
    # шея-шарнир
    p.ellipse(cx, 86.0, 5.0, 4.2, mix(A.WOOD, INK, 0.35))
    p.ring(cx, 86.0, 5.0, 4.2, mix(INK, GOLD, 0.3), 0.5)
    # туловище-заготовка: дерево + грунтовка
    torso = p.mask_poly([(cx - 17.0, 92.0), (cx + 17.0, 92.0), (cx + 15.0, 128.0),
                         (cx - 15.0, 128.0)])
    p.paint(torso, mix(A.WOOD, INK, 0.16))
    p.hshade(torso, WOOD)
    p.inner_rim(torso, mix(AMBER, CANDLE, 0.25), 90, 0.5)
    prim = p.mask_poly([(cx - 17.0, 92.0), (cx - 1.0, 92.0), (cx - 3.0, 118.0),
                        (cx - 15.0, 128.0)])
    p.paint(p.finalize_masks(prim, torso), A.PRIMER, 235)
    p.line([(cx - 1.0, 92.0), (cx - 3.0, 118.0)], A.PRIMER_DARK, 0.7, 210)
    # шарнир-крестовина на груди
    p.ellipse(cx, 108.0, 4.6, 4.6, mix(A.WOOD, INK, 0.45))
    p.ring(cx, 108.0, 4.6, 4.6, mix(INK, GOLD, 0.3), 0.5)
    p.ellipse(cx, 108.0, 1.5, 1.5, mix(GOLD, INK, 0.2))
    # руки: деревянные сегменты с шаровыми шарнирами
    for sgn in (-1, 1):
        sh = (cx + sgn * 15.0, 96.0)
        p.ellipse(sh[0], sh[1], 4.0, 4.0, mix(A.WOOD, INK, 0.40))
        p.ring(sh[0], sh[1], 4.0, 4.0, mix(INK, GOLD, 0.3), 0.5)
        upper = p.mask_ribbon([(sh[0], sh[1] + 2.0),
                               (cx + sgn * 22.0, 110.0),
                               (cx + sgn * 25.0, 122.0)], [7.0, 6.0, 5.0])
        p.paint(upper, mix(A.WOOD, INK, 0.18))
        p.hshade(upper, WOOD)
        p.inner_rim(upper, mix(AMBER, CANDLE, 0.25), 80, 0.45)
        p.ellipse(cx + sgn * 25.0, 122.0, 3.6, 3.6, mix(A.WOOD, INK, 0.42))
        p.ring(cx + sgn * 25.0, 122.0, 3.6, 3.6, mix(INK, GOLD, 0.3), 0.45)
        fore = p.mask_ribbon([(cx + sgn * 25.0, 125.0),
                              (cx + sgn * 27.0, 136.0),
                              (cx + sgn * 26.0, 144.0)], [5.0, 4.4, 3.8])
        p.paint(fore, mix(A.WOOD, INK, 0.24))
        p.hshade(fore, WOOD)
        # пальцы-сегменты
        for f in (-1.5, 1.5):
            p.line([(cx + sgn * 26.0 + f, 146.0),
                    (cx + sgn * 26.0 + f, 152.0)], A.WOOD_DARK, 1.6, 230)
    # левая нога: бедро/голень/колодка; правая — отсутствует (только нить и крюк)
    hip = (cx - 8.0, 128.0)
    p.ellipse(hip[0], hip[1], 4.6, 4.6, mix(A.WOOD, INK, 0.42))
    p.ring(hip[0], hip[1], 4.6, 4.6, mix(INK, GOLD, 0.3), 0.5)
    leg_u = p.mask_ribbon([(hip[0], 131.0), (cx - 10.0, 148.0), (cx - 10.0, 160.0)],
                          [6.4, 5.6, 5.0])
    p.paint(leg_u, mix(A.WOOD, INK, 0.20))
    p.hshade(leg_u, WOOD)
    p.inner_rim(leg_u, mix(AMBER, CANDLE, 0.25), 80, 0.45)
    p.ellipse(cx - 10.0, 160.0, 3.6, 3.6, mix(A.WOOD, INK, 0.42))
    leg_l = p.mask_ribbon([(cx - 10.0, 163.0), (cx - 9.0, 176.0), (cx - 9.0, 184.0)],
                          [4.8, 4.2, 3.6])
    p.paint(leg_l, mix(A.WOOD, INK, 0.24))
    p.hshade(leg_l, WOOD)
    foot = p.mask_poly([(cx - 15.0, 184.0), (cx - 9.0, 182.0), (cx - 1.0, 186.0),
                        (cx - 3.0, 190.0), (cx - 14.0, 190.0)])
    p.paint(foot, mix(A.WOOD, INK, 0.22))
    p.hshade(foot, WOOD)
    p.inner_rim(foot, mix(AMBER, CANDLE, 0.25), 80, 0.4)
    # правая нога отсутствует: нить с крюком
    p.line([(cx + 8.0, 128.0), (cx + 11.0, 150.0), (cx + 10.0, 168.0)],
           mix(BONE, CANDLE, 0.3), 0.5, 170)
    hook = [(cx + 10.0 + 4.0 * math.cos(math.radians(a)),
             172.0 + 4.0 * math.sin(math.radians(a))) for a in range(80, 300, 18)]
    p.line(hook, mix(INK, GOLD, 0.4), 0.8)
    p.line([(cx + 10.0, 168.0), (cx + 10.0, 172.0)], mix(INK, GOLD, 0.45), 0.7)
    # нити от ваги к запястьям (управление)
    p.line([(40.0, 28.0), (cx - 25.0, 120.0)], mix(BONE, CANDLE, 0.3), 0.35, 120)
    p.line([(88.0, 28.0), (cx + 25.0, 120.0)], mix(BONE, CANDLE, 0.3), 0.35, 120)
    # опилки и царапины
    p.speckle(torso, 7602, 16, mix(AMBER, BONE, 0.4), alpha=(20, 60), radius=(0.4, 1.1))
    p.scratches_in(head, 7603, 6, color=mix(BONE, AMBER, 0.3),
                   alpha=(16, 44), length=(2, 6), width=(0.3, 0.5))
    p.scratches_in(torso, 7604, 5, color=mix(BONE, AMBER, 0.3),
                   alpha=(16, 40), length=(2, 6), width=(0.28, 0.45))
    return p.finish(contour=2, rim_strength=120,
                    rim_color=mix(AMBER, CANDLE, 0.18), scratches=8, edge_wear=6)


# ============================================================================
# Реестр окружения
# ============================================================================

ENVIRONMENT = [
    dict(
        id="painted_workshop",
        file="env/painted_workshop.png",
        make=make_painted_workshop,
        size=A.ENV_SIZE,
        pivot_kind="env",
        pivot=[0.5, 0.5],
        usage=("Задник «Кукольная мастерская» для ParallaxBackdrop (акт II). "
               "Загружать как Art.Get(\"env/painted_workshop\", P.Center, 64f). "
               "Непрозрачный (alpha=255), бесшовен по горизонтали — как painted_* акта I."),
        opaque_by_design=True,
    ),
    dict(
        id="prop_gear",
        file="props/prop_gear.png",
        make=make_prop_gear,
        size=(96, 96),
        pivot_kind="center",
        pivot=[0.5, 0.5],
        usage=("Вращающаяся шестерня-декор мастерской: Art.Get(\"props/prop_gear\", "
               "P.Center); анимация вращения по Z, масштаб 0.5–1.5."),
        opaque_by_design=False,
    ),
    dict(
        id="prop_puppet_hanging",
        file="props/prop_puppet_hanging.png",
        make=make_prop_puppet_hanging,
        size=(128, 192),
        pivot_kind="top-center",
        pivot=[0.5, 0.0],
        usage=("Подвешенная незаконченная кукла: Art.Get(\"props/prop_puppet_hanging\", "
               "P.Head) или отдельный пивот (0.5, 0.0); качание маятником вокруг верха."),
        opaque_by_design=False,
    ),
]

ENV_BY_ID = {e["id"]: e for e in ENVIRONMENT}


def build_env(item):
    img = item["make"]()
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    return img

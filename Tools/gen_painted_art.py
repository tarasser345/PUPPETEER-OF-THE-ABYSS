# -*- coding: utf-8 -*-
"""Финальная живопись фонов для Puppeteers of the Abyss.

Генерирует бесшовные по горизонтали painted-тайлы театральных задников
(Фойе, закулисье, Оперный театр, Цирк, комната испытаний) и кинематографичную
виньетку с зерном. Палитра согласована с Palette.cs (вино, золото, свеча, чернила).

Запуск: python Tools/gen_painted_art.py
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(ROOT, "Assets", "Game", "Resources", "Art")
ENV = os.path.join(ART, "env")
FX = os.path.join(ART, "fx")

W, H = 1024, 1024
PAD = 256  # запас для бесшовной укладки по горизонтали

INK = (14, 11, 16)
WINE = (74, 22, 34)
WINE_DARK = (34, 12, 18)
GOLD = (201, 164, 92)
CANDLE = (242, 199, 126)
SLATE = (58, 70, 82)
PORCELAIN = (222, 214, 200)

THEMES = {
    "foyer": {
        "top": (24, 18, 24), "bottom": (10, 8, 12),
        "washes": [(WINE, 120), (WINE_DARK, 140), (GOLD, 40), (SLATE, 70)],
        "kind": "arches",
    },
    "backstage": {
        "top": (16, 18, 22), "bottom": (8, 9, 12),
        "washes": [(SLATE, 90), (WINE_DARK, 90), (GOLD, 30), (32, 40, 48)],
        "kind": "backstage",
    },
    "opera": {
        "top": (30, 14, 20), "bottom": (12, 7, 10),
        "washes": [(WINE, 140), (WINE_DARK, 160), (GOLD, 55), (SLATE, 40)],
        "kind": "opera",
    },
    "circus": {
        "top": (26, 14, 28), "bottom": (10, 7, 12),
        "washes": [(96, 24, 44), (140, 52, 60), (GOLD, 45), (40, 20, 60)],
        "kind": "circus",
    },
    "trial": {
        "top": (14, 20, 28), "bottom": (7, 10, 14),
        "washes": [(40, 70, 96), (24, 44, 60), (GOLD, 35), (SLATE, 50)],
        "kind": "trial",
    },
}


def vertical_gradient(size, top, bottom):
    w, h = size
    t = np.linspace(1.0, 0.0, h, dtype=np.float32)[:, None]
    top_arr = np.array(top, dtype=np.float32)
    bot_arr = np.array(bottom, dtype=np.float32)
    grad = top_arr[None, :] * t + bot_arr[None, :] * (1.0 - t)
    img = np.repeat(grad[:, None, :], w, axis=1)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")


def add_washes(img, washes, rng):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    w, h = img.size
    for _ in range(46):
        color = rng.choice(washes)
        if len(color) == 2 and isinstance(color[0], tuple):
            c = color[0]
            alpha = rng.randint(10, max(12, int(color[1] * 0.5)))
        elif len(color) >= 4:
            c = color[:3]
            alpha = rng.randint(10, max(12, int(color[3])))
        else:
            c = color[:3]
            alpha = rng.randint(12, 40)
        cx = rng.randint(-PAD, w + PAD)
        cy = rng.randint(0, h)
        rw = rng.randint(60, 260)
        rh = rng.randint(30, 200)
        d.ellipse([cx - rw, cy - rh, cx + rw, cy + rh], fill=(c[0], c[1], c[2], alpha))
    layer = layer.filter(ImageFilter.GaussianBlur(28))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def draw_arches(img, rng):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    w, h = img.size
    period = 320
    for base in range(-1, w // period + 3):
        cx = base * period + rng.randint(-20, 20)
        for row in range(2):
            top = 90 + row * 300 + rng.randint(-10, 10)
            width = 190
            body = [cx - width // 2, top + 110, cx + width // 2, top + 470]
            arch = [cx - width // 2, top, cx + width // 2, top + 230]
            d.rectangle(body, fill=(12, 10, 14, 150))
            d.pieslice(arch, 180, 360, fill=(12, 10, 14, 150))
            # золотой обод арки и тонкие колонны
            d.arc([cx - width // 2, top - 10, cx + width // 2, top + 240], 180, 360,
                  fill=(GOLD[0], GOLD[1], GOLD[2], 60), width=4)
            d.line([body[0], top + 120, body[0], top + 470], fill=(GOLD[0], GOLD[1], GOLD[2], 40), width=3)
            d.line([body[2], top + 120, body[2], top + 470], fill=(GOLD[0], GOLD[1], GOLD[2], 40), width=3)
            # тусклый свет внутри арки
            d.ellipse([cx - 45, top + 190, cx + 45, top + 300], fill=(CANDLE[0], CANDLE[1], CANDLE[2], 16))
    layer = layer.filter(ImageFilter.GaussianBlur(1.4))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def draw_backstage(img, rng):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    w, h = img.size
    # кирпичная кладка
    for y in range(40, h, 54):
        for x in range(-40, w + 40, 96):
            off = 48 if (y // 54) % 2 else 0
            d.rectangle([x + off, y, x + off + 84, y + 44], outline=(90, 82, 78, 24), width=2)
    # канаты и балки
    for rx in range(60, w, 140):
        d.line([rx, -40, rx + rng.randint(-30, 30), h], fill=(120, 104, 88, 46), width=rng.randint(3, 6))
    for bx in range(0, w, 340):
        d.rectangle([bx, 0, bx + 70, h], fill=(10, 9, 11, 110))
        d.line([bx + 34, 0, bx + 34, h], fill=(GOLD[0], GOLD[1], GOLD[2], 20), width=3)
    # фонари
    for lx in range(150, w, 300):
        d.ellipse([lx - 60, 300, lx + 60, 420], fill=(CANDLE[0], CANDLE[1], CANDLE[2], 28))
        d.rectangle([lx - 18, 250, lx + 18, 300], fill=(GOLD[0], GOLD[1], GOLD[2], 90))
    layer = layer.filter(ImageFilter.GaussianBlur(2.2))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def draw_opera(img, rng):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    w, h = img.size
    # тяжёлый занавес из мягких складок
    for x in range(-40, w + 80, 46):
        shade = rng.randint(0, 26)
        d.rectangle([x, 120, x + 40, h - 120],
                    fill=(WINE_DARK[0] + shade, WINE_DARK[1] + shade // 2, WINE_DARK[2] + shade // 2, 120))
        d.line([x + 8, 120, x + 8 + rng.randint(-6, 6), h - 120],
               fill=(WINE[0] + 40, WINE[1] + 20, WINE[2] + 30, 60), width=6)
    # золотой портал сцены
    d.rectangle([-20, 90, w + 20, 150], fill=(GOLD[0], GOLD[1], GOLD[2], 46))
    d.rectangle([-20, h - 170, w + 20, h - 120], fill=(GOLD[0], GOLD[1], GOLD[2], 40))
    for cx in (170, 854):
        d.rectangle([cx - 90, 70, cx + 90, h - 140], outline=(GOLD[0], GOLD[1], GOLD[2], 34), width=4)
    # сцена и рампы
    d.rectangle([0, h - 150, w, h], fill=(20, 14, 16, 160))
    for lx in range(140, w, 240):
        d.ellipse([lx - 90, h - 190, lx + 90, h - 120], fill=(CANDLE[0], CANDLE[1], CANDLE[2], 24))
    layer = layer.filter(ImageFilter.GaussianBlur(3.0))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def draw_circus(img, rng):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    w, h = img.size
    # купол шатра: радиальные полосы от верхней точки
    cx, cy = w * 0.5, -140
    for i in range(24):
        a0 = math.pi * (0.06 + i * 0.038)
        a1 = math.pi * (0.06 + (i + 1) * 0.038)
        color = (120, 26, 48, 70) if i % 2 == 0 else (36, 16, 30, 90)
        pts = [(cx, cy)]
        for a in (a0, a1):
            pts.append((cx + math.cos(a) * 1600, cy + math.sin(a) * 1600))
        d.polygon(pts, fill=color)
    # прожекторы и публика
    for lx in (180, 512, 844):
        d.polygon([(lx - 30, 0), (lx + 30, 0), (lx + 260, h - 240), (lx - 260, h - 240)],
                  fill=(CANDLE[0], CANDLE[1], CANDLE[2], 10))
        d.ellipse([lx - 70, -40, lx + 70, 100], fill=(CANDLE[0], CANDLE[1], CANDLE[2], 40))
    for px in range(30, w, 46):
        d.ellipse([px, h - 210, px + 40, h - 130], fill=(8, 6, 9, 110))
    # барьер манежа
    d.arc([100, h - 420, w - 100, h + 60], 200, 340, fill=(GOLD[0], GOLD[1], GOLD[2], 60), width=10)
    layer = layer.filter(ImageFilter.GaussianBlur(2.4))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def draw_trial(img, rng):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    w, h = img.size
    # каменные арки склепа
    for base in range(-1, w // 280 + 3):
        cx = base * 280 + 140
        d.rectangle([cx - 90, 220, cx + 90, 760], fill=(9, 12, 16, 130))
        d.pieslice([cx - 90, 120, cx + 90, 330], 180, 360, fill=(9, 12, 16, 130))
        d.arc([cx - 98, 112, cx + 98, 338], 180, 360, fill=(110, 150, 190, 50), width=4)
    # рунический круг в центре
    d.ellipse([w // 2 - 180, 470, w // 2 + 180, 830], outline=(GOLD[0], GOLD[1], GOLD[2], 70), width=6)
    d.ellipse([w // 2 - 130, 520, w // 2 + 130, 780], outline=(120, 170, 210, 60), width=3)
    for i in range(12):
        a = math.pi * 2 * i / 12
        x = w // 2 + math.cos(a) * 180
        y = 650 + math.sin(a) * 180
        d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=(CANDLE[0], CANDLE[1], CANDLE[2], 80))
    layer = layer.filter(ImageFilter.GaussianBlur(2.0))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def add_strokes(img, rng, count=90):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    w, h = img.size
    for _ in range(count):
        c = rng.choice([WINE, GOLD, CANDLE, SLATE, PORCELAIN, (20, 16, 20)])
        alpha = rng.randint(6, 20)
        x = rng.randint(-PAD, w + PAD)
        y = rng.randint(0, h)
        length = rng.randint(40, 240)
        width = rng.randint(2, 9)
        angle = rng.uniform(-0.5, 0.5)
        x2 = x + math.cos(angle) * length
        y2 = y + math.sin(angle) * length
        d.line([x, y, x2, y2], fill=(c[0], c[1], c[2], alpha), width=width)
    layer = layer.filter(ImageFilter.GaussianBlur(3.6))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def add_glows(img, rng):
    arr = np.array(img.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    yy, xx = np.mgrid[0:h, 0:w]
    for _ in range(10):
        cx = rng.randint(0, w)
        cy = rng.randint(0, h)
        r = rng.randint(90, 300)
        dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        falloff = np.clip(1.0 - dist / r, 0.0, 1.0) ** 2
        color = np.array(rng.choice([CANDLE, GOLD, (120, 140, 170)]), dtype=np.float32)
        arr += falloff[:, :, None] * color * 0.10
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def add_dark_edges(img):
    arr = np.array(img.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    yy, xx = np.mgrid[0:h, 0:w]
    nx = (xx - w * 0.5) / (w * 0.5)
    ny = (yy - h * 0.5) / (h * 0.5)
    r = np.clip(np.sqrt(nx * nx + ny * ny), 0, 1.6) / 1.6
    dark = np.clip((r - 0.42) / 0.58, 0, 1) ** 1.4
    arr *= (1.0 - dark[:, :, None] * 0.55)
    # лёгкий тёплый градиент сверху
    top = np.clip(1.0 - yy / (h * 0.55), 0, 1)[:, :, None]
    arr += top * np.array([16, 11, 7], dtype=np.float32) * 0.5
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def add_grain(img, rng, amount=5.0):
    arr = np.array(img.convert("RGB"), dtype=np.float32)
    noise = np.random.default_rng(rng.randint(0, 1 << 30)).normal(0, amount, arr.shape)
    return Image.fromarray(np.clip(arr + noise, 0, 255).astype(np.uint8), "RGB")


def wrap_horizontal(img):
    w, h = img.size
    left = img.crop((0, 0, PAD, h))
    right = img.crop((w - PAD, 0, w, h))
    # выравниваем края лёгким смешиванием с противоположной стороной
    canvas = img.copy()
    canvas.paste(Image.blend(left, right, 0.5), (0, 0))
    canvas.paste(Image.blend(right, left, 0.5), (w - PAD, 0))
    return canvas


def make_tile(name, cfg, rng):
    base = vertical_gradient((W, H), cfg["top"], cfg["bottom"])
    base = add_washes(base, cfg["washes"], rng)
    kind = cfg["kind"]
    if kind == "arches":
        base = draw_arches(base, rng)
    elif kind == "backstage":
        base = draw_backstage(base, rng)
    elif kind == "opera":
        base = draw_opera(base, rng)
    elif kind == "circus":
        base = draw_circus(base, rng)
    elif kind == "trial":
        base = draw_trial(base, rng)
    base = add_strokes(base, rng)
    base = add_glows(base, rng)
    base = add_dark_edges(base)
    base = wrap_horizontal(base)
    base = add_grain(base, rng, 4.5)
    base = base.filter(ImageFilter.GaussianBlur(0.6))
    path = os.path.join(ENV, "painted_" + name + ".png")
    base.save(path, optimize=True)
    print("SAVED", path, base.size)


def make_reception_wall():
    """«Прикольная» стена за стойкой Кристиана: афиши, маски, граммофон, полка диковинок."""
    w, h = 1024, 768
    rng = random.Random(4242)
    base = vertical_gradient((w, h), (30, 20, 26), (12, 10, 14))
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    # обои с ромбами
    for y in range(0, h, 64):
        for x in range(0, w, 64):
            off = 32 if (y // 64) % 2 else 0
            d.polygon([(x + off, y + 8), (x + off + 26, y + 32), (x + off, y + 56), (x + off - 26, y + 32)],
                      outline=(120, 90, 70, 22), width=2)

    # три рамы с «афишами»
    posters = [
        (140, 120, 260, 300, (96, 24, 44)),
        (430, 90, 220, 250, (58, 70, 82)),
        (760, 140, 220, 260, (74, 22, 34)),
    ]
    for (px, py, pw, ph, color) in posters:
        d.rectangle([px - 12, py - 12, px + pw + 12, py + ph + 12], fill=(28, 20, 18, 220))
        d.rectangle([px - 12, py - 12, px + pw + 12, py + ph + 12], outline=(GOLD[0], GOLD[1], GOLD[2], 120), width=5)
        d.rectangle([px, py, px + pw, py + ph], fill=(color[0], color[1], color[2], 220))
        # силуэты на афишах: маска, глаз, кукла
        d.ellipse([px + pw * 0.3, py + ph * 0.22, px + pw * 0.7, py + ph * 0.62], outline=(CANDLE[0], CANDLE[1], CANDLE[2], 90), width=4)
        d.ellipse([px + pw * 0.44, py + ph * 0.36, px + pw * 0.5, py + ph * 0.42], fill=(CANDLE[0], CANDLE[1], CANDLE[2], 160))
        d.ellipse([px + pw * 0.56, py + ph * 0.36, px + pw * 0.62, py + ph * 0.42], fill=(CANDLE[0], CANDLE[1], CANDLE[2], 160))

    # висящие маски
    for mx, my, tint in ((620, 400, (222, 214, 200)), (880, 430, (200, 170, 130))):
        d.line([mx, my - 80, mx, my - 10], fill=(160, 130, 90, 120), width=3)
        d.ellipse([mx - 42, my - 10, mx + 42, my + 96], fill=(tint[0], tint[1], tint[2], 210))
        d.ellipse([mx - 20, my + 22, mx - 8, my + 34], fill=(20, 16, 18, 220))
        d.ellipse([mx + 8, my + 22, mx + 20, my + 34], fill=(20, 16, 18, 220))
        d.arc([mx - 20, my + 50, mx + 20, my + 80], 20, 160, fill=(20, 16, 18, 220), width=4)

    # полка с диковинками: банки, свечи, граммофон
    d.rectangle([80, 560, 944, 584], fill=(36, 24, 20, 230))
    d.rectangle([80, 560, 944, 584], outline=(GOLD[0], GOLD[1], GOLD[2], 90), width=3)
    for i in range(7):
        bx = 130 + i * 110 + rng.randint(-10, 10)
        bh = rng.randint(40, 96)
        bw = rng.randint(26, 44)
        color = rng.choice([(90, 40, 60), (60, 80, 74), (110, 80, 60), (70, 60, 90)])
        d.rectangle([bx, 560 - bh, bx + bw, 560], fill=(color[0], color[1], color[2], 220))
        d.rectangle([bx - 4, 552 - bh, bx + bw + 4, 560 - bh], fill=(GOLD[0], GOLD[1], GOLD[2], 110))
    # граммофон
    gx, gy = 820, 560
    d.rectangle([gx - 42, gy - 46, gx + 42, gy], fill=(60, 40, 28, 235))
    d.polygon([(gx - 10, gy - 46), (gx + 10, gy - 46), (gx + 78, gy - 150), (gx + 30, gy - 150)],
              fill=(GOLD[0], GOLD[1], GOLD[2], 200))
    d.ellipse([gx + 24, gy - 176, gx + 92, gy - 128], fill=(GOLD[0], GOLD[1], GOLD[2], 220))
    # гирлянда
    for i in range(14):
        lx = 40 + i * 74
        ly = 40 + int(math.sin(i * 0.8) * 18)
        d.ellipse([lx - 6, ly - 6, lx + 6, ly + 6], fill=(CANDLE[0], CANDLE[1], CANDLE[2], 150))
        d.line([lx - 6, ly - 6, lx - 20, ly - 34], fill=(160, 130, 90, 60), width=2)

    layer = layer.filter(ImageFilter.GaussianBlur(0.8))
    img = Image.alpha_composite(base.convert("RGBA"), layer).convert("RGB")
    img = add_glows(img, rng)
    img = add_dark_edges(img)
    img = add_grain(img, rng, 4.0)
    path = os.path.join(ENV, "painted_reception.png")
    img.save(path, optimize=True)
    print("SAVED", path, img.size)


def make_vignette():
    size = 512
    yy, xx = np.mgrid[0:size, 0:size]
    nx = (xx - size * 0.5) / (size * 0.5)
    ny = (yy - size * 0.5) / (size * 0.5)
    r = np.clip(np.sqrt(nx * nx + ny * ny), 0, 1.8) / 1.8
    alpha = np.clip((r - 0.30) / 0.55, 0, 1) ** 1.5 * 0.80
    rgb = np.zeros((size, size, 3), dtype=np.float32) + np.array([6, 4, 7], dtype=np.float32)
    grain = np.random.default_rng(7).normal(0, 7, (size, size, 1))
    rgb = np.clip(rgb + grain, 0, 255)
    arr = np.dstack([rgb.astype(np.uint8), (alpha * 255).astype(np.uint8)])
    img = Image.fromarray(arr, "RGBA")
    path = os.path.join(FX, "vignette.png")
    img.save(path, optimize=True)
    print("SAVED", path, img.size)


def main():
    os.makedirs(ENV, exist_ok=True)
    os.makedirs(FX, exist_ok=True)
    for name, cfg in THEMES.items():
        rng = random.Random(hash(name) & 0xFFFF)
        make_tile(name, cfg, rng)
    make_vignette()
    make_reception_wall()
    print("PAINTED ART DONE")


if __name__ == "__main__":
    main()

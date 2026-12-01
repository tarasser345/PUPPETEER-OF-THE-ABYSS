"""Концепт-портрет куклы для пятого слайда: Presentation/art/hero_concept.png

Крупный портрет: жемчужная маска с золотой трещиной, светящиеся глаза,
викторианский ворот и плащ, нити марионетки, софит сверху.
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "art", "hero_concept.png")
W, H = 1420, 2000

INK = (9, 11, 14)
PEARL = (240, 231, 216)
PEARL_MID = (206, 194, 176)
PEARL_DARK = (150, 138, 120)
GOLD = (201, 162, 39)
CANDLE = (255, 232, 178)

random.seed(11)
rng = np.random.default_rng(5)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def background():
    img = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        d.line([(0, y), (W, y)], fill=lerp((30, 25, 28), (5, 6, 8), min(1.0, t * 1.25)))

    # свет за головой
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse([W * 0.05, H * 0.12, W * 0.95, H * 0.78], fill=110)
    glow = glow.filter(ImageFilter.GaussianBlur(170))
    img = Image.composite(Image.new("RGB", (W, H), (86, 60, 34)), img,
                          glow.point(lambda p: int(p * 0.6)))

    # конус софита сверху
    beam = Image.new("L", (W, H), 0)
    bd = ImageDraw.Draw(beam)
    bd.polygon([(W * 0.42, -50), (W * 0.58, -50), (W * 0.92, H * 0.95), (W * 0.08, H * 0.95)], fill=42)
    beam = beam.filter(ImageFilter.GaussianBlur(70))
    img = Image.composite(Image.new("RGB", (W, H), (120, 96, 62)), img, beam)

    # пыль
    d = ImageDraw.Draw(img, "RGBA")
    for _ in range(220):
        x, y = random.uniform(0, W), random.uniform(0, H)
        r = random.uniform(0.6, 2.2)
        a = random.randint(14, 46)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 226, 180, a))
    return img.convert("RGBA")


def soft_shape(size, draw_fn, blur):
    layer = Image.new("L", (W, H), 0)
    draw_fn(ImageDraw.Draw(layer))
    return layer.filter(ImageFilter.GaussianBlur(blur))


def bust_mask(tilt=0.0):
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    cx, cy = 710, 700

    # плечи и мантия
    d.polygon([(cx - 470, 1620), (cx - 400, 1320), (cx - 250, 1200), (cx - 120, 1150),
               (cx + 120, 1150), (cx + 250, 1200), (cx + 420, 1340), (cx + 480, 1620),
               (cx + 420, 1680), (cx - 420, 1680)], fill=255)

    # воротник-стойка (широкая полоса за шеей, без «ушей»)
    d.polygon([(cx - 235, 1200), (cx - 165, 1000), (cx + 165, 1000), (cx + 235, 1200)], fill=255)

    # шея
    d.rectangle([cx - 54, 1040, cx + 54, 1210], fill=255)

    # маска (яйцо) с лёгким наклоном
    head = Image.new("L", (W, H), 0)
    ImageDraw.Draw(head).ellipse([cx - 268, cy - 342, cx + 268, cy + 342], fill=255)
    head = head.rotate(tilt, center=(cx, cy), resample=Image.BICUBIC)
    m = Image.fromarray(np.maximum(np.array(m), np.array(head)).astype("uint8"))
    return m


def rim(base, mask, dx, dy, color, strength, blur=2.0):
    a = np.array(mask, dtype="int16")
    shifted = Image.new("L", (W, H), 0)
    shifted.paste(mask, (dx, dy))
    edge = Image.fromarray((a - np.array(shifted, dtype="int16")).clip(0, 255).astype("uint8"))
    edge = edge.filter(ImageFilter.GaussianBlur(blur))
    return Image.composite(Image.new("RGB", (W, H), color), base,
                           edge.point(lambda p: int(p * strength)))


def draw_mask(img, tilt=0.0):
    cx, cy = 710, 700
    head = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(head)

    bbox = [cx - 262, cy - 336, cx + 262, cy + 336]
    hd.ellipse(bbox, fill=PEARL + (255,))

    # объём: затемнение по краю (маска выпуклая, свет сверху-слева)
    from PIL import ImageChops
    outer = Image.new("L", (W, H), 0)
    ImageDraw.Draw(outer).ellipse(bbox, fill=255)
    inner = Image.new("L", (W, H), 0)
    ImageDraw.Draw(inner).ellipse(
        [bbox[0] + 46, bbox[1] + 52, bbox[2] - 34, bbox[3] - 40], fill=255)
    rim_mask = ImageChops.subtract(outer, inner).filter(ImageFilter.GaussianBlur(46))
    shade_rim = Image.new("RGBA", (W, H), (74, 56, 40, 255))
    head.paste(shade_rim, (0, 0), rim_mask.point(lambda p: int(p * 0.62)))

    head = head.rotate(tilt, center=(cx, cy), resample=Image.BICUBIC)
    img.alpha_composite(head)

    # мягкая тень по правому краю и снизу — объём
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    sd.ellipse([cx + 40, cy - 350, cx + 330, cy + 350], fill=(52, 34, 22, 120))
    sd.ellipse([cx - 280, cy + 120, cx + 300, cy + 390], fill=(40, 26, 18, 70))
    shade = shade.filter(ImageFilter.GaussianBlur(60))
    img.alpha_composite(shade)

    # тёплый отблеск снизу (свет со сцены)
    bounce = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bounce)
    bd.ellipse([cx - 230, cy + 160, cx + 230, cy + 380], fill=(226, 150, 82, 46))
    bounce = bounce.filter(ImageFilter.GaussianBlur(46))
    img.alpha_composite(bounce)

    # блик сверху-слева
    hi = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hid = ImageDraw.Draw(hi)
    hid.ellipse([cx - 210, cy - 300, cx - 70, cy - 40], fill=(255, 250, 236, 120))
    hi = hi.filter(ImageFilter.GaussianBlur(34))
    img.alpha_composite(hi)

    d = ImageDraw.Draw(img, "RGBA")

    # глаза
    for ex, ey in ((cx - 108, cy + 4), (cx + 108, cy + 4)):
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gd.ellipse([ex - 64, ey - 64, ex + 64, ey + 64], fill=(255, 186, 60, 80))
        glow = glow.filter(ImageFilter.GaussianBlur(24))
        img.alpha_composite(glow)
        d.ellipse([ex - 21, ey - 15, ex + 21, ey + 15], fill=(255, 232, 150, 235))
        d.ellipse([ex - 9, ey - 7, ex + 9, ey + 7], fill=(255, 255, 224, 255))

    # золотая трещина
    crack = [(cx + 34, cy - 336), (cx + 4, cy - 268), (cx + 46, cy - 208), (cx + 12, cy - 128),
             (cx + 40, cy - 66), (cx + 10, cy + 18), (cx + 32, cy + 96), (cx + 2, cy + 200),
             (cx + 16, cy + 300)]
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.line(crack, fill=(255, 176, 52, 150), width=12, joint="curve")
    glow = glow.filter(ImageFilter.GaussianBlur(10))
    img.alpha_composite(glow)
    d.line(crack, fill=(196, 150, 64, 255), width=5, joint="curve")
    d.line(crack, fill=(255, 226, 150, 255), width=2, joint="curve")

    branches = [
        [(cx + 46, cy - 208), (cx + 118, cy - 238)],
        [(cx + 40, cy - 66), (cx + 112, cy - 34)],
        [(cx + 32, cy + 96), (cx + 102, cy + 138)],
    ]
    for b in branches:
        d.line(b, fill=(176, 134, 54, 200), width=3)
        d.line(b, fill=(255, 218, 140, 120), width=1)


def draw_costume(img):
    cx = 710
    d = ImageDraw.Draw(img, "RGBA")

    # свет на левом плече
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).ellipse([cx - 430, 1180, cx - 90, 1460], fill=(226, 150, 86, 34))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(70)))

    # мантия: мягкие пятна объёма
    for (x0, y0, x1, y1, a) in [
        (cx - 430, 1200, cx - 120, 1600, 40),
        (cx + 120, 1200, cx + 440, 1600, 55),
        (cx - 120, 1320, cx + 140, 1620, 12),
    ]:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(lay).ellipse([x0, y0, x1, y1], fill=(0, 0, 0, a))
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(60)))

    for (x0, y0, x1, y1, a) in [
        (cx - 380, 1240, cx - 160, 1420, 34),
        (cx + 160, 1260, cx + 380, 1450, 26),
    ]:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(lay).ellipse([x0, y0, x1, y1], fill=(150, 96, 92, a))
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(55)))

    # воротник: тёмная подкладка и золотая кромка
    d.polygon([(cx - 235, 1200), (cx - 165, 1000), (cx + 165, 1000), (cx + 235, 1200)],
              fill=(18, 13, 16, 255))
    d.line([(cx - 165, 1000), (cx - 235, 1200)], fill=(150, 116, 62, 190), width=3)
    d.line([(cx + 165, 1000), (cx + 235, 1200)], fill=(112, 84, 46, 160), width=3)

    # лацканы — узкий вырез плаща
    d.polygon([(cx - 205, 1195), (cx - 55, 1310), (cx - 115, 1500), (cx - 250, 1370)],
              fill=(20, 14, 17, 255))
    d.polygon([(cx + 205, 1195), (cx + 55, 1310), (cx + 115, 1500), (cx + 250, 1370)],
              fill=(16, 11, 14, 255))
    d.line([(cx - 205, 1195), (cx - 55, 1310), (cx - 115, 1500)], fill=(120, 92, 52, 150), width=2)
    d.line([(cx + 205, 1195), (cx + 55, 1310), (cx + 115, 1500)], fill=(96, 72, 40, 120), width=2)

    # ремень снизу
    d.polygon([(cx - 360, 1490), (cx + 360, 1520), (cx + 360, 1580), (cx - 360, 1550)],
              fill=(26, 18, 16, 255))
    d.line([(cx - 350, 1496), (cx + 350, 1526)], fill=(132, 98, 56, 170), width=2)
    d.rounded_rectangle([cx - 26, 1500, cx + 34, 1572], radius=7, outline=(201, 162, 39, 220), width=3)

    # сломанная правая рука — только намёк: складка и шов
    d.line([(cx + 322, 1330), (cx + 356, 1436), (cx + 330, 1520)], fill=(8, 8, 10, 140), width=6)
    d.line([(cx + 330, 1420), (cx + 398, 1452)], fill=(84, 58, 34, 80), width=2)

    # нити: одна к маске, две к плечам
    def string(x0, y0, x1, y1, sag=10):
        pts = []
        for i in range(24):
            t = i / 23
            x = x0 + (x1 - x0) * t + math.sin(t * math.pi) * sag
            y = y0 + (y1 - y0) * t
            pts.append((x, y))
        d.line(pts, fill=(214, 190, 146, 62), width=2)

    string(cx - 34, -20, cx - 20, 372, 6)
    string(cx - 330, -20, cx - 300, 1170, 12)
    string(cx + 336, -20, cx + 304, 1150, 12)

    for (ax, ay) in ((cx - 20, 372), (cx - 300, 1170), (cx + 304, 1150)):
        d.ellipse([ax - 5, ay - 5, ax + 5, ay + 5], outline=(201, 162, 39, 130), width=2)


def grade(img):
    arr = np.array(img.convert("RGB")).astype("float32")

    # зерно
    noise = rng.normal(0, 6.5, (H, W, 1))
    arr = np.clip(arr + noise, 0, 255)

    # виньетка
    y, x = np.ogrid[:H, :W]
    r = np.sqrt(((x - W * 0.5) / (W * 0.75)) ** 2 + ((y - H * 0.46) / (H * 0.78)) ** 2)
    v = np.clip(1.18 - r * 1.0, 0, 1)[:, :, None]
    arr = arr * v

    # низ уходит в темноту, чтобы бюст не обрывался
    fade = np.ones((H, 1, 1))
    for yy in range(H):
        if yy > H * 0.72:
            fade[yy] = max(0.12, 1.0 - (yy - H * 0.72) / (H * 0.28) * 0.95)
    arr = arr * fade

    # тёплый тон
    arr[:, :, 0] *= 1.04
    arr[:, :, 2] *= 0.97
    return Image.fromarray(np.clip(arr, 0, 255).astype("uint8"), "RGB")


def main():
    img = background()
    mask = bust_mask(-2.0)

    body = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    body.paste(Image.new("RGBA", (W, H), (41, 30, 34, 255)), (0, 0), mask)
    img = Image.alpha_composite(img, body)

    rgb = img.convert("RGB")
    rgb = rim(rgb, mask, -9, -6, (208, 150, 84), 0.55, 1.6)
    rgb = rim(rgb, mask, 8, 4, (78, 104, 112), 0.22, 2.4)
    img = rgb.convert("RGBA")

    draw_costume(img)
    draw_mask(img, -2.0)

    img = grade(img)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT, "PNG", optimize=True)
    print("saved:", OUT, img.size)


if __name__ == "__main__":
    main()

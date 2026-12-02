#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_posters.py — старые оборванные театральные афиши для заднего плана
заброшенного кукольного театра (Puppeteer of the Abyss).

Выход:
    <id>.png — PNG RGBA 768x1024, прозрачный внешний фон,
    бумага с неровными рваными краями, выцветшая литография.

Запуск (из корня проекта):
    C:\\Users\\xee\\.dsh\\dsh-runtimes\\dsh-primary-runtime\\dependencies\\python\\python.exe \
        Tools\\staging\\posters\\gen_posters.py

Скрипт детерминированный: seed фиксирован для каждой афиши.
"""

import json
import math
import os
import sys
import zlib

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

# --------------------------------------------------------------------------- #
#  константы
# --------------------------------------------------------------------------- #
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = HERE
FONT_DIR = r"C:\Windows\Fonts"
W, H = 768, 1024
K = 2                      # суперсэмплинг печатного слоя (2x -> downsample)

FONT_FILES = {
    "geo": "georgia.ttf", "geo_b": "georgiab.ttf",
    "geo_i": "georgiai.ttf", "geo_bi": "georgiaz.ttf",
    "times": "times.ttf", "times_b": "timesbd.ttf", "times_i": "timesi.ttf",
    "const": "constan.ttf", "const_b": "constanb.ttf", "const_i": "constani.ttf",
    "gara": "gara.ttf", "gara_b": "garabd.ttf", "gara_i": "garait.ttf",
    "arial": "arial.ttf", "arial_b": "arialbd.ttf", "arial_i": "ariali.ttf",
}

INK = (26, 20, 22)          # #1A1416
WINE = (74, 22, 34)         # #4A1622
GOLD = (201, 164, 92)       # #C9A45C
PARCH = (216, 199, 164)     # #D8C7A4
COLD = (146, 158, 168)      # блеклый холодный серо-синий
COLD_D = (104, 118, 128)
PALE = (239, 230, 214)
PINK = (150, 112, 108)      # грязно-розовый
RUST = (118, 72, 46)
MOLD = (86, 88, 58)
STAIN = (140, 112, 76)
SEPIA = (150, 122, 86)

FRAME = (70, 64, 698, 906)  # внешняя рамка; ниже ~906 — чистая полоса под подпись «ПАЛ»
CLEAN_ZONE_Y = 922          # нижние 10% листа не занимаем печатью (подпись «ПАЛ»)

# --------------------------------------------------------------------------- #
#  базовые утилиты
# --------------------------------------------------------------------------- #
def stable_seed(s):
    return zlib.crc32(s.encode("utf-8")) & 0x7FFFFFFF


def norm01(a):
    a = np.asarray(a, np.float32)
    lo, hi = np.percentile(a, 1.0), np.percentile(a, 99.0)
    return np.clip((a - lo) / max(hi - lo, 1e-6), 0.0, 1.0)


def noise2d(rng, w, h, scale, octaves=3, persistence=0.55):
    """Гладкий фрактальный шум 0..1 (через ресайз случайных сеток)."""
    out = np.zeros((h, w), np.float32)
    amp, total = 1.0, 0.0
    sc = float(scale)
    for _ in range(octaves):
        sw = max(2, int(w / sc) + 2)
        sh = max(2, int(h / sc) + 2)
        arr = rng.random((sh, sw)).astype(np.float32)
        im = Image.fromarray((arr * 255.0).astype(np.uint8), "L")
        im = im.resize((w, h), Image.BICUBIC)
        out += np.asarray(im, np.float32) / 255.0 * amp
        total += amp
        amp *= persistence
        sc = max(1.0, sc / 2.0)
    return out / max(total, 1e-6)


def arr_to_L(a):
    return Image.fromarray(np.clip(a * 255.0, 0, 255).astype(np.uint8), "L")


def tint(canvas, rgb, mask, strength=1.0):
    """Наложить цвет rgb на canvas с альфой из L-маски mask."""
    m = mask
    if strength != 1.0:
        m = m.point(lambda v: int(min(255, v * strength)))
    solid = Image.new("RGBA", canvas.size, (int(rgb[0]), int(rgb[1]), int(rgb[2]), 255))
    solid.putalpha(m)
    return Image.alpha_composite(canvas, solid)


def blend_mask(drawfn, blur=0.0):
    m = Image.new("L", (W, H), 0)
    drawfn(ImageDraw.Draw(m))
    if blur > 0:
        m = m.filter(ImageFilter.GaussianBlur(blur))
    return m


def resize_rgba(im, size):
    """Ресайз RGBA без тёмной каймы (premultiplied alpha)."""
    arr = np.asarray(im, np.float32)
    a = arr[..., 3:4] / 255.0
    rgb = arr[..., :3] * a
    pre = Image.fromarray(np.clip(np.concatenate([rgb, arr[..., 3:4]], axis=2), 0, 255).astype(np.uint8), "RGBA")
    pre = pre.resize(size, Image.LANCZOS)
    arr = np.asarray(pre, np.float32)
    a2 = np.maximum(arr[..., 3:4] / 255.0, 1e-4)
    arr[..., :3] = np.clip(arr[..., :3] / a2, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


# --------------------------------------------------------------------------- #
#  перо: рисуем в design-координатах, внутри — суперсэмплинг K
# --------------------------------------------------------------------------- #
class Pen:
    def __init__(self, img):
        self.img = img
        self.d = ImageDraw.Draw(img)

    def _xy(self, p):
        return (int(round(p[0] * K)), int(round(p[1] * K)))

    def _box(self, b):
        return (int(round(b[0] * K)), int(round(b[1] * K)),
                int(round(b[2] * K)), int(round(b[3] * K)))

    @staticmethod
    def _w(w):
        return max(1, int(round(w * K)))

    def line(self, pts, fill=None, width=1, joint=None):
        self.d.line([self._xy(p) for p in pts], fill=fill, width=self._w(width), joint=joint)

    def polygon(self, pts, fill=None, outline=None, width=0):
        self.d.polygon([self._xy(p) for p in pts], fill=fill, outline=outline,
                       width=self._w(width) if width else 0)

    def ellipse(self, box, fill=None, outline=None, width=0):
        self.d.ellipse(self._box(box), fill=fill, outline=outline,
                       width=self._w(width) if width else 0)

    def rectangle(self, box, fill=None, outline=None, width=0):
        self.d.rectangle(self._box(box), fill=fill, outline=outline,
                         width=self._w(width) if width else 0)

    def arc(self, box, start, end, fill=None, width=1):
        self.d.arc(self._box(box), start, end, fill=fill, width=self._w(width))

    def pieslice(self, box, start, end, fill=None, outline=None, width=0):
        self.d.pieslice(self._box(box), start, end, fill=fill, outline=outline,
                        width=self._w(width) if width else 0)

    def text(self, xy, text, font, fill, anchor=None, stroke_width=0, stroke_fill=None):
        self.d.text(self._xy(xy), text, font=font, fill=fill, anchor=anchor,
                    stroke_width=int(round(stroke_width * K)) if stroke_width else 0,
                    stroke_fill=stroke_fill)

    def composite(self, layer):
        self.img = Image.alpha_composite(self.img, layer)
        self.d = ImageDraw.Draw(self.img)


_FONT_CACHE = {}


def font2(key, size):
    """Шрифт в пикселях 2x (size задаётся в design px)."""
    size = max(6, int(round(size)))
    ck = (key, size)
    if ck not in _FONT_CACHE:
        _FONT_CACHE[ck] = ImageFont.truetype(os.path.join(FONT_DIR, FONT_FILES[key]), int(size * K))
    return _FONT_CACHE[ck]


_MEAS = ImageDraw.Draw(Image.new("L", (8, 8)))


def tw(text, fkey, size, tracking=0.0):
    f = font2(fkey, size)
    w = sum(_MEAS.textlength(ch, font=f) for ch in text) / K
    return w + tracking * max(0, len(text) - 1)


def ascent_of(fkey, size):
    return font2(fkey, size).getmetrics()[0] / K


def descent_of(fkey, size):
    return font2(fkey, size).getmetrics()[1] / K


def dtext_left(pen, x, bl, text, fkey, size, fill, tracking=0.0, **kw):
    f = font2(fkey, size)
    pos = x
    for ch in text:
        pen.text((pos, bl), ch, f, fill, anchor="ls", **kw)
        pos += _MEAS.textlength(ch, font=f) / K + tracking
    return pos - tracking


def dtext_center(pen, cx, bl, text, fkey, size, fill, tracking=0.0, **kw):
    total = tw(text, fkey, size, tracking)
    return dtext_left(pen, cx - total / 2.0, bl, text, fkey, size, fill, tracking, **kw)


def dtext_right(pen, rx, bl, text, fkey, size, fill, tracking=0.0, **kw):
    total = tw(text, fkey, size, tracking)
    return dtext_left(pen, rx - total, bl, text, fkey, size, fill, tracking, **kw)


def fit_title(lines, fkey, maxw, start, floor, track_ratio):
    size = start
    while size >= floor:
        tr = size * track_ratio
        if max(tw(l, fkey, size, tr) for l in lines) <= maxw:
            return size
        size -= 2
    return floor


def A(c, a):
    return (int(c[0]), int(c[1]), int(c[2]), int(max(0, min(255, a))))


# --------------------------------------------------------------------------- #
#  бумага: рваная маска
# --------------------------------------------------------------------------- #
def make_paper_mask(seed, tear=1.0):
    rng = np.random.default_rng(seed)
    ss = 2
    w, h = W * ss, H * ss
    base = (21.0 + 6.0 * tear) * ss
    amt_lo = (7.0 + 7.5 * tear) * ss
    amt_hi = (1.3 + 1.1 * tear) * ss
    n = 220

    def edge(length, cap=None):
        k = 7
        ctrl = rng.random(k)
        lo = np.interp(np.linspace(0, k - 1, length), np.arange(k), ctrl) * 2 - 1
        k2 = 19
        ctrl2 = rng.random(k2)
        lo2 = np.interp(np.linspace(0, k2 - 1, length), np.arange(k2), ctrl2) * 2 - 1
        vals = base + lo * amt_lo * 0.65 + lo2 * amt_lo * 0.30 + rng.normal(0, amt_hi, length)
        for _ in range(int(rng.integers(2, 6))):
            i = int(rng.integers(2, length - 2))
            wid = int(rng.integers(2, 7))
            depth = rng.uniform(amt_lo * 1.0, amt_lo * 2.8)
            for j in range(wid):
                idx = min(max(i - wid // 2 + j, 0), length - 1)
                f = 1.0 - abs(j - wid / 2.0) / (wid / 2.0 + 0.7)
                vals[idx] += depth * f
        vals = np.maximum(vals, 2.5 * ss)
        if cap is not None:
            vals = np.minimum(vals, cap)
        return vals

    xs = np.linspace(0, w - 1, n)
    ys = np.linspace(0, h - 1, n)
    top, left, right = edge(n), edge(n), edge(n)
    # низ не рвём глубоко: нижние ~10% листа — чистая полоса под подпись «ПАЛ»
    bottom_cap = (0.055 * H if tear > 1.6 else 0.045 * H) * ss
    bottom = edge(n, cap=bottom_cap)
    pts = []
    pts += [(xs[i], top[i]) for i in range(n)]
    pts += [(w - 1 - right[i], ys[i]) for i in range(n)]
    pts += [(xs[n - 1 - i], h - 1 - bottom[n - 1 - i]) for i in range(n)]
    pts += [(left[n - 1 - i], ys[n - 1 - i]) for i in range(n)]

    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    md.polygon([(float(x), float(y)) for x, y in pts], fill=255)

    def blob(cx, cy, r, fill=0):
        ph1, ph2 = rng.uniform(0, 6.28, 2)
        k1, k2 = int(rng.integers(2, 5)), int(rng.integers(4, 8))
        bp = []
        for i in range(22):
            t = 2 * math.pi * i / 22
            rr = r * (1 + 0.16 * math.sin(k1 * t + ph1) + 0.10 * math.sin(k2 * t + ph2))
            bp.append((cx + math.cos(t) * rr, cy + math.sin(t) * rr))
        md.polygon(bp, fill=fill)

    # вырванные куски по периметру (низ — мельче, чтобы не задеть полосу «ПАЛ»)
    n_bites = int(3 + 4 * tear)
    for _ in range(n_bites):
        side = int(rng.integers(0, 4))
        r = rng.uniform(10, 34) * ss * (0.7 + 0.6 * rng.random())
        if side == 2:
            r *= 0.45
        if side == 0:
            cx, cy = rng.uniform(0, w), base * 0.6
        elif side == 1:
            cx, cy = w - base * 0.6, rng.uniform(0, h)
        elif side == 2:
            cx, cy = rng.uniform(0, w), h - base * 0.6
        else:
            cx, cy = base * 0.6, rng.uniform(0, h)
        blob(cx, cy, r, 0)

    # большие оторванные области для «сильно оборванных» вариантов — только верх
    if tear > 1.6:
        for _ in range(int(rng.integers(1, 3))):
            corner = int(rng.integers(0, 2))
            rr = rng.uniform(55, 110) * ss
            if corner == 0:
                cx, cy = 0.0, 0.0
            else:
                cx, cy = w, 0.0
            blob(cx, cy, rr, 0)
            blob(cx + rng.uniform(-40, 40) * ss, cy + rng.uniform(-40, 40) * ss, rr * 0.55, 0)

    # разрывы/трещины, идущие вглубь от края
    for _ in range(int(1 + 2 * tear)):
        side = int(rng.integers(0, 4))
        if side == 0:
            x0, y0, ang = rng.uniform(0, w), base, math.pi / 2
        elif side == 1:
            x0, y0, ang = w - base, rng.uniform(0, h), math.pi
        elif side == 2:
            x0, y0, ang = rng.uniform(0, w), h - base, -math.pi / 2
        else:
            x0, y0, ang = base, rng.uniform(0, h), 0.0
        ang += rng.uniform(-0.6, 0.6)
        length = rng.uniform(25, 85) * ss
        if side == 2:
            length *= 0.45
        pos = [x0, y0]
        steps = 6
        for i in range(steps):
            ang += rng.uniform(-0.35, 0.35)
            pos = [pos[0] + math.cos(ang) * length / steps, pos[1] + math.sin(ang) * length / steps]
            seg = [x0, y0]
        # ломаная
        walk = [(x0, y0)]
        px, py = x0, y0
        a = ang - math.pi / 2.0
        for i in range(steps):
            a += rng.uniform(-0.5, 0.5)
            px += math.cos(a) * length / steps
            py += math.sin(a) * length / steps
            walk.append((px, py))
        md.line(walk, fill=0, width=int(rng.uniform(1.2, 2.8) * ss))

    # внутренние дыры (нижнюю чистую полосу не трогаем)
    n_holes = int(2 + 2 * tear)
    for _ in range(n_holes):
        if tear > 1.6 and rng.random() < 0.45:
            cx, cy = rng.uniform(w * 0.2, w * 0.8), rng.uniform(h * 0.55, h * 0.86)
            r = rng.uniform(14, 34) * ss
        else:
            cx, cy = rng.uniform(w * 0.12, w * 0.88), rng.uniform(h * 0.16, h * 0.90)
            if cy < h * 0.42:
                r = rng.uniform(2.5, 9) * ss
            else:
                r = rng.uniform(3, 16) * ss
        blob(cx, cy, r, 0)
    # мелкие проколы
    for _ in range(int(4 + 6 * tear)):
        cx, cy = rng.uniform(w * 0.08, w * 0.92), rng.uniform(h * 0.08, h * 0.90)
        r = rng.uniform(0.8, 2.6) * ss
        md.ellipse([cx - r, cy - r, cx + r, cy + r], fill=0)

    mask = mask.resize((W, H), Image.LANCZOS)
    a = np.asarray(mask, np.float32) / 255.0
    rng2 = np.random.default_rng(seed + 7)
    nz = norm01(noise2d(rng2, W, H, 2.6, 2))
    zone = a < 0.97
    a2 = a.copy()
    a2[zone] = np.clip(a[zone] * (0.55 + 0.75 * nz[zone]), 0, 1)
    a2[a2 < 0.055] = 0.0
    a2 = np.clip(a2, 0, 1) ** 0.92
    return Image.fromarray((a2 * 255).astype(np.uint8), "L")


# --------------------------------------------------------------------------- #
#  бумага: фактура
# --------------------------------------------------------------------------- #
def make_paper_rgb(seed, cfg, rng):
    base = np.array(cfg["paper_rgb"], np.float32)
    low = norm01(noise2d(rng, W, H, 170, 3, 0.6))
    mid = norm01(noise2d(rng, W, H, 42, 3, 0.55))
    fine = norm01(noise2d(rng, W, H, 2.6, 2, 0.5))
    warm = norm01(noise2d(rng, W, H, 105, 2, 0.6))
    f = 1.0 + 0.085 * (low - 0.5) * 2 + 0.050 * (mid - 0.5) * 2 + 0.020 * (fine - 0.5) * 2
    rgb = base[None, None, :] * f[..., None]
    tintvec = np.array(cfg.get("paper_tint", (8, -2, -10)), np.float32)
    rgb += (warm - 0.5)[..., None] * 2.0 * tintvec[None, None, :] * 0.65
    # тонкая зернистость
    rgb += rng.normal(0, 2.0, (H, W, 1)).astype(np.float32)
    rgb += rng.normal(0, 1.3, (H, W, 3)).astype(np.float32)
    # лёгкая вертикальная неравномерность + виньетка
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    d2 = ((xx - 0.5) * 1.5) ** 2 + ((yy - 0.5) * 1.1) ** 2
    rgb *= (1.0 - 0.10 * d2)[..., None]
    rgb *= (1.0 - 0.07 * np.clip((yy - 0.35) / 0.65, 0, 1))[..., None]
    # волокна
    fibr = norm01(noise2d(rng, W, H, 1.3, 1))
    rgb += (fibr[..., None] - 0.5) * 6.0
    return Image.fromarray(np.clip(rgb, 6, 250).astype(np.uint8), "RGB")


# --------------------------------------------------------------------------- #
#  старение: пятна, плесень, сгибы, следы
# --------------------------------------------------------------------------- #
def blob_pts(cx, cy, rx, ry, rng, n=36, wob=0.11):
    ph1, ph2 = rng.uniform(0, 6.28, 2)
    k1, k2 = int(rng.integers(2, 5)), int(rng.integers(4, 8))
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        r = 1.0 + wob * math.sin(k1 * t + ph1) + wob * 0.65 * math.sin(k2 * t + ph2)
        pts.append((cx + math.cos(t) * rx * r, cy + math.sin(t) * ry * r))
    return pts


def add_water_stains(canvas, rng, cfg, n, strength=1.0, under=False):
    dark = cfg.get("dark", False)
    for _ in range(n):
        cx = rng.uniform(70, W - 70)
        cy = rng.uniform(80, H - 80)
        rx = rng.uniform(24, 128)
        ry = rx * rng.uniform(0.45, 1.25)
        sa = (0.55 if under else 1.0) * strength

        def body(dr, pts=blob_pts(cx, cy, rx, ry, rng)):
            dr.polygon(pts, fill=int(210 * sa))

        m = blend_mask(body, blur=rng.uniform(6, 16))
        col = (118, 126, 128) if dark else (134, 108, 72)
        canvas = tint(canvas, col, m, 0.24 * sa)
        # тёмный затёк по краю (tide line)
        pts = blob_pts(cx, cy, rx, ry, rng)
        ring = blend_mask(lambda dr: dr.line(pts + [pts[0]], fill=210,
                                             width=int(rng.uniform(2, 3)), joint="curve"), blur=2.2)
        colr = (84, 88, 88) if dark else (96, 74, 48)
        canvas = tint(canvas, colr, ring, 0.38 * sa)
        # более тёмный серп внутри
        ox, oy = rng.uniform(-rx * 0.3, rx * 0.3), rng.uniform(-ry * 0.3, ry * 0.3)
        m2 = blend_mask(lambda dr: dr.ellipse([cx - rx * 0.55 + ox, cy - ry * 0.5 + oy,
                                               cx + rx * 0.55 + ox, cy + ry * 0.55 + oy],
                                              fill=150), blur=rng.uniform(10, 22))
        canvas = tint(canvas, col, m2, 0.13 * sa)
    return canvas


def add_mold(canvas, rng, cfg, n):
    dark = cfg.get("dark", False)
    for _ in range(n):
        if rng.random() < 0.55:
            side = int(rng.integers(0, 4))
            if side == 0:
                cx, cy = rng.uniform(60, 180), rng.uniform(80, H - 120)
            elif side == 1:
                cx, cy = rng.uniform(W - 180, W - 60), rng.uniform(80, H - 120)
            elif side == 2:
                cx, cy = rng.uniform(80, W - 80), rng.uniform(60, 170)
            else:
                cx, cy = rng.uniform(80, W - 80), rng.uniform(H - 180, H - 60)
        else:
            cx, cy = rng.uniform(70, W - 70), rng.uniform(70, H - 70)
        rad = rng.uniform(10, 42)
        cnt = int(rng.integers(25, 80))

        def draw(dr, cx=cx, cy=cy, rad=rad, cnt=cnt):
            for _i in range(cnt):
                a = rng.uniform(0, 2 * math.pi)
                d = abs(rng.normal(0, rad * 0.45))
                x, y = cx + math.cos(a) * d, cy + math.sin(a) * d
                r = rng.uniform(0.6, 2.6)
                dr.ellipse([x - r, y - r, x + r, y + r], fill=int(rng.uniform(70, 170)))

        m = blend_mask(draw, blur=rng.uniform(0.4, 1.1))
        col = (58, 60, 44) if not dark else (44, 46, 40)
        canvas = tint(canvas, col, m, 0.50)
    return canvas


def add_foxing(canvas, rng, cfg, n):
    dark = cfg.get("dark", False)

    def draw(dr):
        for _ in range(n):
            x, y = rng.uniform(0, W), rng.uniform(0, H)
            r = rng.uniform(0.4, 1.5)
            dr.ellipse([x - r, y - r, x + r, y + r], fill=int(rng.uniform(40, 120)))

    m = blend_mask(draw, blur=0.35)
    col = (132, 100, 62) if not dark else (156, 148, 128)
    return tint(canvas, col, m, 0.45)


def add_folds(canvas, rng, cfg):
    dark = cfg.get("dark", False)
    folds = cfg.get("folds", [(0.33, "h"), (0.67, "h")])
    strength = cfg.get("fold_strength", 1.0)
    for frac, axis in folds:
        if axis == "h":
            y0 = H * frac
            xs = np.linspace(60, W - 60, 26)
            ys = y0 + rng.normal(0, 2.2, xs.size)
            path = [(float(x), float(y)) for x, y in zip(xs, ys)]
        else:
            x0 = W * frac
            ys = np.linspace(60, H - 60, 30)
            xs = x0 + rng.normal(0, 2.2, ys.size)
            path = [(float(x), float(y)) for x, y in zip(xs, ys)]
        m_dark = blend_mask(lambda dr: dr.line(path, fill=190, width=2, joint="curve"), blur=1.0)
        m_light = ImageChops.offset(m_dark, 0 if axis == "h" else 2, 2 if axis == "h" else 0)
        m_light = m_light.filter(ImageFilter.GaussianBlur(1.4))
        canvas = tint(canvas, (54, 40, 30) if not dark else (14, 14, 16), m_dark, 0.20 * strength)
        canvas = tint(canvas, (250, 242, 224) if not dark else (130, 134, 138), m_light, 0.16 * strength)
        m_soft = blend_mask(lambda dr: dr.line(path, fill=255, width=10, joint="curve"), blur=8)
        canvas = tint(canvas, (60, 46, 34) if not dark else (12, 12, 14), m_soft, 0.07 * strength)
    return canvas


def add_tape(canvas, rng, cfg, n):
    for _ in range(n):
        top = rng.random() < 0.6
        cx = rng.uniform(130, W - 130)
        cy = rng.uniform(80, 150) if top else rng.uniform(860, 950)
        w, h = rng.uniform(65, 120), rng.uniform(22, 34)
        ang = math.radians(rng.uniform(-24, 24))
        ca, sa = math.cos(ang), math.sin(ang)

        def rot(px, py):
            return (cx + px * ca - py * sa, cy + px * sa + py * ca)

        pts = [rot(-w / 2, -h / 2), rot(w / 2, -h / 2 + rng.uniform(-2, 2)),
               rot(w / 2, h / 2), rot(-w / 2, h / 2 + rng.uniform(-2, 2))]
        m = blend_mask(lambda dr: dr.polygon(pts, fill=255), blur=0.5)
        canvas = tint(canvas, (232, 220, 194), m, 0.26)
        edge = blend_mask(lambda dr: dr.polygon(pts, outline=200, width=1), blur=0.4)
        canvas = tint(canvas, (168, 148, 116), edge, 0.20)
    return canvas


def add_nails(canvas, rng, cfg, n):
    dark = cfg.get("dark", False)
    for _ in range(n):
        if rng.random() < 0.7:
            cx = rng.choice([rng.uniform(90, 210), rng.uniform(W - 210, W - 90)])
            cy = rng.uniform(80, 260) if rng.random() < 0.6 else rng.uniform(H - 260, H - 80)
        else:
            cx, cy = rng.uniform(100, W - 100), rng.uniform(90, H - 90)
        r = rng.uniform(1.8, 3.6)

        def draw(dr, cx=cx, cy=cy, r=r):
            dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=230)
            pts = [(cx + rng.uniform(-1.5, 1.5), cy + rng.uniform(-1.5, 1.5))]
            a = rng.uniform(0, 6.28)
            for _i in range(4):
                a += rng.uniform(-0.6, 0.6)
                pts.append((pts[-1][0] + math.cos(a) * 5, pts[-1][1] + math.sin(a) * 5))
            dr.line(pts, fill=150, width=1)

        m = blend_mask(draw, blur=0.45)
        canvas = tint(canvas, (40, 28, 22) if not dark else (10, 10, 12), m, 0.85)
        ring = blend_mask(lambda dr: dr.ellipse([cx - r - 2.4, cy - r - 2.4, cx + r + 2.4, cy + r + 2.4],
                                                outline=150, width=1), blur=0.6)
        canvas = tint(canvas, (150, 90, 52) if not dark else (120, 116, 104), ring, 0.45)
        halo = blend_mask(lambda dr: dr.ellipse([cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6],
                                                outline=110, width=1), blur=1.2)
        canvas = tint(canvas, (244, 232, 206) if not dark else (168, 170, 172), halo, 0.30)
    return canvas


def add_scratches(canvas, rng, cfg, n):
    dark = cfg.get("dark", False)
    for _ in range(n):
        x, y = rng.uniform(40, W - 40), rng.uniform(40, H - 40)
        ang = rng.uniform(0, 2 * math.pi)
        ln = rng.uniform(10, 70)
        pts = [(x, y)]
        for _i in range(3):
            ang += rng.uniform(-0.4, 0.4)
            x += math.cos(ang) * ln / 3
            y += math.sin(ang) * ln / 3
            pts.append((x, y))
        m = blend_mask(lambda dr, pts=pts: dr.line(pts, fill=160, width=1), blur=0.4)
        if rng.random() < 0.5:
            canvas = tint(canvas, (246, 238, 220) if not dark else (170, 174, 176), m, 0.22)
        else:
            canvas = tint(canvas, (64, 48, 34) if not dark else (8, 8, 10), m, 0.22)
    return canvas


def add_streaks(canvas, rng, cfg, n):
    dark = cfg.get("dark", False)
    for _ in range(n):
        x = rng.uniform(60, W - 60)
        y = rng.uniform(80, H - 180)
        ln = rng.uniform(40, 210)
        steps = 7
        pts = [(x, y)]
        for i in range(steps):
            x += rng.uniform(-3, 3)
            y += ln / steps
            pts.append((x, y))
        wdt = int(rng.uniform(1, 3))
        m = blend_mask(lambda dr, pts=pts, wdt=wdt: dr.line(pts, fill=170, width=wdt, joint="curve"),
                       blur=1.6)
        col = (120, 100, 76) if not dark else (108, 108, 104)
        canvas = tint(canvas, col, m, 0.24)
        start = blend_mask(lambda dr, p=pts[0]: dr.ellipse([p[0] - 2, p[1] - 2, p[0] + 2, p[1] + 2],
                                                           fill=170), blur=1.0)
        canvas = tint(canvas, (86, 66, 44) if not dark else (70, 70, 72), start, 0.35)
    return canvas


def add_bleach(canvas, rng, cfg, n):
    for _ in range(n):
        cx, cy = rng.uniform(80, W - 80), rng.uniform(80, H - 80)
        rx, ry = rng.uniform(45, 135), rng.uniform(45, 135)
        m = blend_mask(lambda dr, cx=cx, cy=cy, rx=rx, ry=ry: dr.ellipse(
            [cx - rx, cy - ry, cx + rx, cy + ry], fill=210), blur=rng.uniform(26, 52))
        canvas = tint(canvas, (243, 234, 214), m, 0.11)
    return canvas


def add_dust(canvas, rng, cfg, n):
    dark = cfg.get("dark", False)

    def draw(dr):
        for _ in range(n):
            x, y = rng.uniform(0, W), rng.uniform(0, H)
            r = rng.uniform(0.4, 1.4)
            dr.ellipse([x - r, y - r, x + r, y + r], fill=int(rng.uniform(30, 110)))

    m = blend_mask(draw, blur=0.3)
    canvas = tint(canvas, (44, 34, 26) if not dark else (16, 16, 18), m, 0.35)
    return canvas


def add_edge_burn(canvas, alpha, rng, cfg):
    dark = cfg.get("dark", False)
    blur = alpha.filter(ImageFilter.GaussianBlur(16))
    band = ImageChops.subtract(alpha, blur)
    band = band.filter(ImageFilter.GaussianBlur(9))
    nz = arr_to_L(norm01(noise2d(rng, W, H, 9, 2)))
    band = ImageChops.multiply(band, nz.point(lambda v: int(120 + v * 0.55)))
    col = (46, 34, 26) if not dark else (8, 8, 10)
    canvas = tint(canvas, col, band, 1.15)
    blur2 = alpha.filter(ImageFilter.GaussianBlur(3.2))
    band2 = ImageChops.subtract(alpha, blur2)
    canvas = tint(canvas, (28, 20, 16) if not dark else (4, 4, 6), band2, 0.55)
    # тёплый/холодный блик на самом краю
    rim = ImageChops.subtract(alpha.filter(ImageFilter.GaussianBlur(2)), alpha.filter(ImageFilter.GaussianBlur(12)))
    canvas = tint(canvas, (236, 222, 196) if not dark else (128, 132, 136), rim, 0.20)
    return canvas


def add_fibers(canvas, alpha, rng, cfg):
    eroded = alpha.filter(ImageFilter.MinFilter(5))
    band = ImageChops.subtract(alpha, eroded)
    arr = np.asarray(band)
    ys, xs = np.where(arr > 130)
    if len(xs) == 0:
        return canvas
    dark = cfg.get("dark", False)
    m = Image.new("L", (W, H), 0)
    dr = ImageDraw.Draw(m)
    idx = rng.choice(len(xs), size=min(46, len(xs)), replace=False)
    for i in idx:
        x, y = int(xs[i]), int(ys[i])
        ang = rng.uniform(0, 2 * math.pi)
        ln = rng.uniform(2.5, 9)
        dr.line([(x, y), (x + math.cos(ang) * ln, y + math.sin(ang) * ln)],
                fill=int(rng.uniform(90, 190)), width=1)
    m = m.filter(ImageFilter.GaussianBlur(0.35))
    canvas = tint(canvas, (245, 235, 216) if not dark else (160, 164, 166), m, 0.45)
    return canvas


# --------------------------------------------------------------------------- #
#  типографика / декоративные элементы
# --------------------------------------------------------------------------- #
def fleuron(pen, cx, cy, width, color, alpha, style="diamond"):
    c = A(color, alpha)
    c2 = A(color, alpha * 0.8)
    half = width / 2.0
    pen.line([(cx - half, cy), (cx - 13, cy)], fill=c, width=1)
    pen.line([(cx + 13, cy), (cx + half, cy)], fill=c, width=1)
    if style == "diamond":
        s = 7
        pen.polygon([(cx, cy - s), (cx + s * 0.8, cy), (cx, cy + s), (cx - s * 0.8, cy)], fill=c)
        pen.ellipse([cx - s - 4, cy - 2, cx - s, cy + 2], fill=c2)
        pen.ellipse([cx + s, cy - 2, cx + s + 4, cy + 2], fill=c2)
        pen.ellipse([cx - 1.2, cy - 1.2, cx + 1.2, cy + 1.2], fill=A((250, 244, 230), 220))
    else:
        s = 6
        pen.polygon([(cx, cy - s), (cx + s, cy), (cx, cy + s), (cx - s, cy)], outline=c, width=1)


def draw_frame(pen, cfg, rng):
    col = cfg["frame_color"]
    alpha = cfg.get("frame_alpha", 205)
    x0, y0, x1, y1 = FRAME
    pen.rectangle([x0, y0, x1, y1], outline=A(col, alpha), width=2.2)
    # (ниже рамки — чистая полоса под подпись «ПАЛ»)
    pen.rectangle([x0 + 7, y0 + 7, x1 - 7, y1 - 7], outline=A(col, alpha * 0.62), width=1)
    # угловые завитки
    r = 27
    ix0, iy0, ix1, iy1 = x0 + 7, y0 + 7, x1 - 7, y1 - 7
    pen.arc([ix0, iy0, ix0 + 2 * r, iy0 + 2 * r], 0, 90, fill=A(col, alpha * 0.85), width=1.6)
    pen.arc([ix1 - 2 * r, iy0, ix1, iy0 + 2 * r], 90, 180, fill=A(col, alpha * 0.85), width=1.6)
    pen.arc([ix1 - 2 * r, iy1 - 2 * r, ix1, iy1], 180, 270, fill=A(col, alpha * 0.85), width=1.6)
    pen.arc([ix0, iy1 - 2 * r, ix0 + 2 * r, iy1], 270, 360, fill=A(col, alpha * 0.85), width=1.6)
    for (cx, cy) in [(ix0, iy0), (ix1, iy0), (ix1, iy1), (ix0, iy1)]:
        pen.ellipse([cx - 2.2, cy - 2.2, cx + 2.2, cy + 2.2], fill=A(col, alpha * 0.9))
    # ромбы в серединах сторон
    for (cx, cy) in [(W // 2, y0), (W // 2, y1), (x0, H // 2), (x1, H // 2)]:
        s = 6
        pen.polygon([(cx, cy - s), (cx + s * 0.8, cy), (cx, cy + s), (cx - s * 0.8, cy)],
                    fill=A(col, alpha * 0.9))
        pen.ellipse([cx - s * 2.6, cy - 1.2, cx - s * 1.7, cy + 1.2], fill=A(col, alpha * 0.6))
        pen.ellipse([cx + s * 1.7, cy - 1.2, cx + s * 2.6, cy + 1.2], fill=A(col, alpha * 0.6))


def draw_header(pen, cfg):
    gold = cfg.get("gold_deep", cfg["gold"])
    ink = cfg["ink"]
    rule_col = cfg["frame_color"]
    # линия с надписью
    base_y = 96
    title = cfg.get("header", "КУКОЛЬНЫЙ ТЕАТРЪ")
    size = 15.0
    tracking = 5.0
    tw_ = tw(title, "geo_b", size, tracking)
    dtext_center(pen, W // 2, base_y, title, "geo_b", size, A(gold, 235), tracking)
    x_l = W / 2 - tw_ / 2 - 16
    x_r = W / 2 + tw_ / 2 + 16
    pen.line([(108, base_y - 5), (x_l, base_y - 5)], fill=A(rule_col, 165), width=1)
    pen.line([(x_r, base_y - 5), (W - 108, base_y - 5)], fill=A(rule_col, 165), width=1)
    # подпись действия
    act = cfg.get("act", "")
    if act:
        dtext_center(pen, W // 2, 130, act, "geo_i", 12.5, A(ink, 200), 3.0)
    # тонкая линия
    pen.line([(108, 140), (W - 108, 140)], fill=A(rule_col, 135), width=1)
    fleuron(pen, W // 2, 155, 200, cfg["gold"], 190)


def draw_title(pen, cfg, lay, rng):
    key = cfg.get("title_font", "geo_b")
    size = lay["title_size"]
    tr = size * cfg.get("title_track", 0.022)
    fill, stroke = cfg["title_fill"], cfg.get("title_stroke")
    sw = cfg.get("title_stroke_w", 0.0)
    ghost = cfg.get("title_ghost")
    asc = ascent_of(key, size)
    for i, line in enumerate(cfg["title_lines"]):
        bl = 176 + asc + i * lay["line_h"]
        jx = rng.uniform(-0.8, 0.8)
        if ghost:
            dtext_center(pen, W // 2 + jx + 1.6, bl + 1.8, line, key, size,
                         A(ghost, 62), tr)
        dtext_center(pen, W // 2 + jx, bl, line, key, size, A(fill, 242), tr,
                     stroke_width=sw, stroke_fill=A(stroke, 235) if stroke else None)


def draw_subtitle(pen, cfg, lay):
    sub = cfg.get("subtitle", "")
    if not sub:
        return
    size = cfg.get("sub_size", 22)
    key = cfg.get("sub_font", "geo_i")
    tr = cfg.get("sub_track", 1.4)
    total = tw(sub, key, size, tr)
    bl = lay["sub_bl"]
    dtext_center(pen, W // 2, bl, sub, key, size, A(cfg["sub_fill"], 225), tr)
    lx0 = 112
    lx1 = W / 2 - total / 2 - 16
    rx0 = W / 2 + total / 2 + 16
    rx1 = W - 112
    if lx1 > lx0 + 20:
        pen.line([(lx0, bl - 7), (lx1, bl - 7)], fill=A(cfg["sub_fill"], 130), width=1)
        pen.line([(rx0, bl - 7), (rx1, bl - 7)], fill=A(cfg["sub_fill"], 130), width=1)


def draw_caption(pen, cfg, lay):
    cap = cfg.get("caption", "")
    if cap:
        dtext_center(pen, W // 2, lay["cap_bl"], cap, "geo_i", 12.5,
                     A(cfg["small_fill"], 185), 1.6)


def draw_cast(pen, cfg, lay):
    ink = cfg["small_fill"]
    gold = cfg["gold"]
    head = cfg.get("cast_title", "ДЕЙСТВУЮЩИЕ ЛИЦА")
    dtext_center(pen, W // 2, lay["cast_head_bl"], head, "geo_b", 13.5, A(ink, 195), 4.0)
    y = lay["cast_head_bl"] + 24
    role_x, name_rx = 116, W - 116
    for role, name in cfg.get("cast", []):
        bl = y
        end = dtext_left(pen, role_x, bl, role, "geo_b", 15.5, A(ink, 200), 0.6)
        start = dtext_right(pen, name_rx, bl, name, "geo_i", 15.5, A(ink, 175), 0.4)
        # отточие
        if start > end + 14:
            xd = end + 8
            while xd < start - 8:
                pen.ellipse([xd, bl - 3.2, xd + 1.7, bl - 1.5], fill=A(ink, 120))
                xd += 6.0
        y += 22
    # линия под составом
    pen.line([(110, lay["rule2_y"]), (W - 110, lay["rule2_y"])], fill=A(cfg["frame_color"], 120), width=1)
    fleuron(pen, W // 2, lay["rule2_y"], 120, gold, 120)


def draw_price(pen, cfg, lay):
    ink = cfg["ink"]
    gold = cfg["gold"]
    price = cfg.get("price", "ЦЕНА: ДУШИ")
    size = 27
    tracking = 3.2
    total = tw(price, "geo_b", size, tracking)
    bl = lay["price_bl"]
    dtext_center(pen, W // 2, bl, price, "geo_b", size, A(cfg.get("price_fill", ink), 230), tracking)
    lx = W / 2 - total / 2 - 26
    rx = W / 2 + total / 2 + 26
    for x in (lx, rx):
        s = 5.5
        pen.polygon([(x, bl - 10 - s), (x + s, bl - 10), (x, bl - 10 + s), (x - s, bl - 10)],
                    fill=A(gold, 190))
    dtext_center(pen, W // 2, lay["date_bl"], cfg.get("date", ""), "geo_b", 14.5,
                 A(cfg["sub_fill"], 200), 2.4)
    # ниже даты печать не идёт: чистая полоса под подпись «ПАЛ» (y >= CLEAN_ZONE_Y)


# --------------------------------------------------------------------------- #
#  штампы
# --------------------------------------------------------------------------- #
def draw_arc_text(tile_pen, text, fkey, size, fill, cx, cy, radius, start_deg, end_deg):
    d = tile_pen.d
    f = font2(fkey, size)
    widths = [d.textlength(ch, font=f) for ch in text]
    total = max(sum(widths), 1.0)
    ang = math.radians(start_deg)
    span = math.radians(end_deg - start_deg)
    for ch, w in zip(text, widths):
        step = span * w / total
        mid = ang + step / 2.0
        x = cx + radius * math.sin(mid)
        y = cy - radius * math.cos(mid)
        pad = int(size * K * 1.6) + 8
        ct = Image.new("RGBA", (pad, pad), (0, 0, 0, 0))
        cd = ImageDraw.Draw(ct)
        cd.text((pad // 2, pad // 2), ch, font=f, fill=fill, anchor="mm")
        rot = ct.rotate(-math.degrees(mid), resample=Image.BICUBIC, center=(pad // 2, pad // 2))
        layer = Image.new("RGBA", tile_pen.img.size, (0, 0, 0, 0))
        layer.paste(rot, (int(round(x * K - pad / 2)), int(round(y * K - pad / 2))))
        tile_pen.composite(layer)
        ang += step


def distress_tile(tile, rng, amount=0.35):
    arr = np.asarray(tile, np.float32)
    a = arr[..., 3] / 255.0
    nz = norm01(noise2d(rng, tile.width, tile.height, 2.2, 2))
    a = a * np.clip((nz - 0.06) / 0.55, 0.0, 1.0) ** 0.6
    arr[..., 3] = np.clip(a * 255 * (1.0 - amount * 0.15), 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def make_circle_stamp(cfg, rng):
    col = cfg.get("stamp_color") or (tuple(int(v * 0.72) for v in cfg["wine"]))
    top, bottom, num = cfg.get("stamp", ("ТЕАТРЪ", "КОНТРОЛЬ", "№ 7"))
    r = cfg.get("stamp_r", 41)
    pad = 26
    S = int((r * 2 + pad) * K)
    tile = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    pen = Pen(tile)
    cx = cy = (r + pad / 2.0)
    a0 = cfg.get("stamp_alpha", 150)
    pen.ellipse([cx - r, cy - r, cx + r, cy + r], outline=A(col, a0), width=2.0)
    pen.ellipse([cx - r + 4.5, cy - r + 4.5, cx + r - 4.5, cy + r - 4.5],
                outline=A(col, a0 * 0.55), width=0.9)
    # насечки по кругу
    for i in range(28):
        ang = 2 * math.pi * i / 28
        rr1, rr2 = r - 2.2, r + 0.4
        pen.line([(cx + math.cos(ang) * rr1, cy + math.sin(ang) * rr1),
                  (cx + math.cos(ang) * rr2, cy + math.sin(ang) * rr2)],
                 fill=A(col, a0 * 0.5), width=0.8)
    draw_arc_text(pen, top, "geo_b", 12.0, A(col, a0), cx, cy, r - 10.5, -62, 62)
    draw_arc_text(pen, bottom, "geo_b", 10.0, A(col, a0 * 0.95), cx, cy, r - 10.5, 118, 242)
    nsize = 21 if len(num) <= 4 else 17
    dtext_center(pen, cx, cy + 7, num, "geo_b", nsize, A(col, a0 * 1.1), 1.2)
    dtext_center(pen, cx, cy - 10, "·", "geo_b", 13, A(col, a0 * 0.9), 0)
    tile = distress_tile(tile, rng, 0.4)
    return tile, (cfg.get("stamp_xy", (128, 836))), cfg.get("stamp_angle", -8)


def make_rect_stamp(cfg, rng):
    col = cfg.get("stamp_color") or (tuple(int(v * 0.72) for v in cfg["wine"]))
    text = cfg.get("rect_stamp")
    if not text:
        return None
    w, h = 148.0, 38.0
    pad = 18
    tile = Image.new("RGBA", (int((w + 2 * pad) * K), int((h + 2 * pad) * K)), (0, 0, 0, 0))
    pen = Pen(tile)
    cx, cy = (w / 2 + pad), (h / 2 + pad)
    a0 = cfg.get("rect_stamp_alpha", 130)
    pen.rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2],
                  outline=A(col, a0), width=1.8)
    pen.rectangle([cx - w / 2 + 3.5, cy - h / 2 + 3.5, cx + w / 2 - 3.5, cy + h / 2 - 3.5],
                  outline=A(col, a0 * 0.55), width=0.8)
    dtext_center(pen, cx, cy + 6, text, "arial_b", 13.5, A(col, a0 * 1.05), 2.2)
    dtext_center(pen, cx, cy + 16.5, "· ТЕАТРЪ ·", "geo_b", 5.8, A(col, a0 * 0.9), 2.0)
    tile = distress_tile(tile, rng, 0.45)
    return tile, cfg.get("rect_stamp_xy", (612, 126)), cfg.get("rect_stamp_angle", 8)


def paste_tile(pen, tile, center, angle):
    tile = tile.rotate(angle, resample=Image.BICUBIC, expand=True)
    layer = Image.new("RGBA", pen.img.size, (0, 0, 0, 0))
    pos = (int(round(center[0] * K - tile.width / 2)),
           int(round(center[1] * K - tile.height / 2)))
    layer.paste(tile, pos)
    pen.composite(layer)


# --------------------------------------------------------------------------- #
#  вспомогательная графика для эмблем
# --------------------------------------------------------------------------- #
def capsule(pen, a, b, r, fill, outline=None, ow=0, endcaps=True):
    ax, ay = a
    bx, by = b
    L = math.hypot(bx - ax, by - ay) or 1.0
    nx, ny = -(by - ay) / L * r, (bx - ax) / L * r
    pts = [(ax + nx, ay + ny), (bx + nx, by + ny), (bx - nx, by - ny), (ax - nx, ay - ny)]
    pen.polygon(pts, fill=fill, outline=outline, width=ow)
    if endcaps:
        pen.ellipse([ax - r, ay - r, ax + r, ay + r], fill=fill, outline=outline, width=ow)
        pen.ellipse([bx - r, by - r, bx + r, by + r], fill=fill, outline=outline, width=ow)


def qbez(p0, p1, p2, n=24):
    out = []
    for i in range(n + 1):
        t = i / n
        mt = 1 - t
        out.append((mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0],
                    mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]))
    return out


def almond_pts(cx, cy, w, h, angle_deg=0.0, n=26):
    pts = []
    for i in range(n + 1):
        x = (i / n) * 2 - 1
        y = (1 - abs(x) ** 1.7) ** 0.62 * (h / 2)
        pts.append((x * w / 2, y))
    for i in range(n, -1, -1):
        x = (i / n) * 2 - 1
        pts.append((x * w / 2, -((1 - abs(x) ** 1.7) ** 0.62) * (h / 2)))
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + px * ca - py * sa, cy + px * sa + py * ca) for px, py in pts]


def almond(pen, cx, cy, w, h, angle, fill, outline=None, width=0):
    pen.polygon(almond_pts(cx, cy, w, h, angle), fill=fill, outline=outline, width=width)


def crack_line(pen, start, end, rng, color, width=1.6, steps=7, wob=5.0):
    pts = [start]
    for i in range(1, steps):
        t = i / steps
        pts.append((start[0] + (end[0] - start[0]) * t + rng.uniform(-wob, wob),
                    start[1] + (end[1] - start[1]) * t + rng.uniform(-wob, wob)))
    pts.append(end)
    pen.line(pts, fill=color, width=width)


def soft_shadow(pen, cx, cy, rx, ry, color, blur=12):
    layer = Image.new("RGBA", pen.img.size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(layer)
    dr.ellipse([(cx - rx) * K, (cy - ry) * K, (cx + rx) * K, (cy + ry) * K], fill=color)
    layer = layer.filter(ImageFilter.GaussianBlur(blur * K))
    pen.composite(layer)


def soft_layer(pen, drawfn, blur=8):
    layer = Image.new("RGBA", pen.img.size, (0, 0, 0, 0))
    lp = Pen(layer)
    drawfn(lp)
    layer = layer.filter(ImageFilter.GaussianBlur(blur * K))
    pen.composite(layer)


def rot_rect(cx, cy, w, h, ang_deg, rng=None, jitter=0.0):
    a = math.radians(ang_deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for px, py in [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]:
        if rng is not None and jitter:
            px += rng.uniform(-jitter, jitter)
            py += rng.uniform(-jitter, jitter)
        pts.append((cx + px * ca - py * sa, cy + px * sa + py * ca))
    return pts


# --------------------------------------------------------------------------- #
#  эмблемы
# --------------------------------------------------------------------------- #
def emblem_kris(pen, cfg, rng, y0, y1):
    ink, gold, wine = cfg["ink"], cfg["gold"], cfg["wine"]
    pale, paper = cfg["pale"], tuple(cfg["paper_rgb"])
    cx, cy = W // 2, (y0 + y1) // 2
    s = min(1.06, (y1 - y0) / 300.0)

    def P(x, y):
        return (cx + x * s, cy + y * s)

    soft_shadow(pen, cx - 4 * s, cy + 6 * s, 200 * s, 148 * s, A((28, 18, 16), 62), blur=16)
    # нити
    for dx in (-88, -36, 34, 84):
        pen.line([P(dx * 0.94, -152), P(dx, -106)], fill=A(ink, 195), width=1.4)
        p = P(dx, -106)
        pen.ellipse([p[0] - 3.6 * s, p[1] - 3.6 * s, p[0] + 3.6 * s, p[1] + 3.6 * s],
                    outline=A(ink, 205), width=1.2)
    # ключ (позади маски)
    ka, kb = P(-122, 120), P(106, -42)
    capsule(pen, ka, kb, 7.0 * s, A(ink, 235), A(gold, 145), 1.2)
    bc = P(128, -58)
    pen.ellipse([bc[0] - 37 * s, bc[1] - 37 * s, bc[0] + 37 * s, bc[1] + 37 * s],
                outline=A(gold, 235), width=11.5 * s)
    pen.ellipse([bc[0] - 25 * s, bc[1] - 25 * s, bc[0] + 25 * s, bc[1] + 25 * s],
                outline=A(ink, 205), width=1.4 * s)
    for ang in range(0, 360, 90):
        a = math.radians(ang)
        bx, by = bc[0] + math.cos(a) * 37 * s, bc[1] + math.sin(a) * 37 * s
        pen.ellipse([bx - 5 * s, by - 5 * s, bx + 5 * s, by + 5 * s],
                    fill=A(gold, 225), outline=A(ink, 200), width=0.9 * s)
    L = math.hypot(ka[0] - kb[0], ka[1] - kb[1])
    ux, uy = (ka[0] - kb[0]) / L, (ka[1] - kb[1]) / L
    nx, ny = -uy, ux
    for t in (4, 24, 44):
        bx, by = ka[0] + ux * t * s, ka[1] + uy * t * s
        pen.line([(bx, by), (bx + nx * 17 * s, by + ny * 17 * s)], fill=A(ink, 235), width=8.0 * s)
    # маска смотрителя
    mw, mh = 104 * s, 120 * s
    mcx, mcy = P(-10, 14)
    pts = []
    for i in range(96):
        t = 2 * math.pi * i / 96
        x = math.cos(t) * mw / 2
        y = math.sin(t) * mh / 2
        if y > 0:
            x *= 1.0 - 0.22 * (y / (mh / 2))
        if y < -mh * 0.34:
            y = -mh * 0.40 + (y + mh * 0.34) * 0.5
        pts.append((mcx + x, mcy + y))
    pen.polygon(pts, fill=A(wine, 238), outline=A(ink, 250), width=4.2 * s)
    pts2 = [(mcx + (x - mcx) * 0.90, mcy + (y - mcy) * 0.90) for x, y in pts]
    pen.polygon(pts2, outline=A(gold, 165), width=1.2 * s)
    # глаза
    almond(pen, mcx - 34 * s, mcy - 24 * s, 42 * s, 21 * s, 14,
           A(paper, 255), A(ink, 235), 1.5 * s)
    almond(pen, mcx + 34 * s, mcy - 24 * s, 42 * s, 21 * s, -14,
           A(paper, 255), A(ink, 235), 1.5 * s)
    # нос/рот
    pen.line([(mcx, mcy - 8 * s), (mcx - 3 * s, mcy + 20 * s)], fill=A(ink, 190), width=1.4 * s)
    pen.line([(mcx - 13 * s, mcy + 40 * s), (mcx + 13 * s, mcy + 40 * s)], fill=A(ink, 175), width=1.3 * s)
    # трещинка и золотой орнамент
    crack_line(pen, (mcx + 8 * s, mcy + 42 * s), (mcx + 22 * s, mcy + 76 * s), rng,
               A(ink, 180), 1.1 * s, 5, 3 * s)
    s_ = 7 * s
    pen.polygon([(mcx, mcy - 84 * s - s_), (mcx + s_ * 0.8, mcy - 84 * s),
                 (mcx, mcy - 84 * s + s_), (mcx - s_ * 0.8, mcy - 84 * s)], fill=A(gold, 210))
    pen.arc([mcx - 52 * s, mcy - 2 * s, mcx - 16 * s, mcy + 46 * s], 300, 40,
            fill=A(gold, 150), width=1.3 * s)
    pen.arc([mcx + 16 * s, mcy - 2 * s, mcx + 52 * s, mcy + 46 * s], 140, 240,
            fill=A(gold, 150), width=1.3 * s)


def emblem_richter(pen, cfg, rng, y0, y1):
    ink, gold, cold = cfg["ink"], cfg["gold"], cfg["cold"]
    pale = cfg["pale"]
    cx, cy = W // 2, (y0 + y1) // 2
    s = min(1.04, (y1 - y0) / 300.0)

    def P(x, y):
        return (cx + x * s, cy + y * s)

    soft_shadow(pen, cx, cy + 8 * s, 190 * s, 145 * s, A((28, 18, 16), 55), blur=16)
    # сорванная нота (позади)
    gx, gy = P(128, 92)
    ang = -14.0
    sheet = rot_rect(gx, gy, 96 * s, 64 * s, ang)
    # рваный правый край
    sheet = [sheet[0], sheet[1], (sheet[1][0] + 8 * s, sheet[1][1] + 6 * s),
             (sheet[1][0] + 2 * s, sheet[1][1] + 14 * s), sheet[2],
             (sheet[2][0] - 6 * s, sheet[2][1] + 8 * s), sheet[3]]
    pen.polygon(sheet, fill=A(pale, 225), outline=A(ink, 160), width=1.1 * s)
    # нотный стан
    for i in range(5):
        yy = gy - 16 * s + i * 7.5 * s
        a = math.radians(ang)
        ca, sa = math.cos(a), math.sin(a)
        x0, x1 = -44 * s, 40 * s
        p0 = (gx + x0 * ca - (yy - gy) * sa, gy + x0 * sa + (yy - gy) * ca)
        p1 = (gx + x1 * ca - (yy - gy) * sa, gy + x1 * sa + (yy - gy) * ca)
        pen.line([p0, p1], fill=A(ink, 135), width=0.8 * s)
    # нота
    nh = P(150, 100)
    pen.ellipse([nh[0] - 7 * s, nh[1] - 5 * s, nh[0] + 7 * s, nh[1] + 5 * s], fill=A(ink, 225))
    pen.line([(nh[0] + 6 * s, nh[1]), (nh[0] + 6 * s, nh[1] - 34 * s)], fill=A(ink, 225), width=1.6 * s)
    pen.line([(nh[0] + 6 * s, nh[1] - 34 * s), (nh[0] + 18 * s, nh[1] - 26 * s)],
             fill=A(ink, 225), width=2.4 * s)
    # смычок (по диагонали)
    a0, b0 = P(-210, 116), P(204, -92)
    L = math.hypot(b0[0] - a0[0], b0[1] - a0[1])
    ux, uy = (b0[0] - a0[0]) / L, (b0[1] - a0[1]) / L
    nx, ny = -uy, ux
    w1, w2 = 5.2 * s, 2.4 * s
    pen.polygon([(a0[0] + nx * w1, a0[1] + ny * w1), (b0[0] + nx * w2, b0[1] + ny * w2),
                 (b0[0] - nx * w2, b0[1] - ny * w2), (a0[0] - nx * w1, a0[1] - ny * w1)],
                fill=A(ink, 230))
    pen.line([(a0[0] + nx * (w1 + 2.2 * s), a0[1] + ny * (w1 + 2.2 * s)),
              (b0[0] + nx * (w2 + 1.4 * s), b0[1] + ny * (w2 + 1.4 * s))],
             fill=A(pale, 130), width=1.0 * s)
    # колодка смычка
    pen.polygon(rot_rect(a0[0] + ux * 10 * s, a0[1] + uy * 10 * s, 16 * s, 24 * s,
                         math.degrees(math.atan2(uy, ux)) + 90), fill=A(ink, 235))
    pen.ellipse([a0[0] - 16 * s, a0[1] - 16 * s, a0[0] + 16 * s, a0[1] + 16 * s],
                outline=A(gold, 150), width=1.2 * s)
    # монокль
    mc = P(-12, -18)
    r = 86 * s
    pen.ellipse([mc[0] - r, mc[1] - r, mc[0] + r, mc[1] + r], fill=A(cold, 34))
    pen.ellipse([mc[0] - r, mc[1] - r, mc[0] + r, mc[1] + r], outline=A(gold, 238), width=7.5 * s)
    pen.ellipse([mc[0] - r + 10 * s, mc[1] - r + 10 * s, mc[0] + r - 10 * s, mc[1] + r - 10 * s],
                outline=A(ink, 185), width=1.2 * s)
    pen.arc([mc[0] - r + 16 * s, mc[1] - r + 16 * s, mc[0] + r - 16 * s, mc[1] + r - 16 * s],
            205, 255, fill=A(pale, 160), width=2.4 * s)
    # дужка и цепочка
    hx, hy = mc[0] + r - 2 * s, mc[1] + 10 * s
    pen.line([(hx, hy), (hx + 16 * s, hy + 8 * s)], fill=A(gold, 210), width=3.2 * s)
    pen.ellipse([hx + 12 * s, hy + 2 * s, hx + 24 * s, hy + 16 * s], outline=A(gold, 210), width=1.8 * s)
    px, py = hx + 20 * s, hy + 22 * s
    for i in range(9):
        px += 12 * s + rng.uniform(-2, 2) * s
        py += (8.0 + i * 1.4) * s
        rr = 4.6 * s
        pen.ellipse([px - rr, py - rr * 1.4, px + rr, py + rr * 1.4],
                    outline=A(gold, 175), width=1.1 * s)


def emblem_bonnie(pen, cfg, rng, y0, y1):
    ink, gold, wine, pink = cfg["ink"], cfg["gold"], cfg["wine"], cfg["pink"]
    cx, cy = W // 2, (y0 + y1) // 2
    s = min(1.04, (y1 - y0) / 300.0)

    def P(x, y):
        return (cx + x * s, cy + y * s)

    soft_shadow(pen, cx, cy + 20 * s, 190 * s, 150 * s, A((28, 18, 16), 58), blur=16)
    base = P(0, -34)
    # основа колпака
    pen.ellipse([base[0] - 78 * s, base[1] - 40 * s, base[0] + 78 * s, base[1] + 40 * s],
                fill=A(wine, 240), outline=A(ink, 245), width=3.2 * s)
    # зубчатая оборка
    zig = []
    for i in range(13):
        x = -78 + i * 13
        zig.append(P(x, -14 if i % 2 == 0 else -2))
    zig.append(P(78, -36))
    zig.append(P(-78, -36))
    pen.polygon(zig, fill=A(pink, 205), outline=A(ink, 210), width=1.5 * s)
    # рога
    horns = [((-62, -40), (-118, -74), (-132, -176), (36, -30)),
             ((-6, -52), (8, -112), (2, -196), (-9, -30)),
             ((62, -40), (122, -68), (130, -158), (-36, -30))]
    for ba, ca_, tip, bb in horns:
        p0, p1, p2 = P(*ba), P(*ca_), P(*tip)
        q0, q1, q2 = P(*bb), P(*ca_), P(*tip)
        outer = qbez(p0, p1, p2, 26)
        inner = qbez(q2, q1, p2, 26)
        pts = outer + list(reversed(inner))
        pen.polygon(pts, fill=A(wine, 240), outline=A(ink, 240), width=2.4 * s)
        bell = P(*tip)
        br = 11.5 * s
        pen.ellipse([bell[0] - br, bell[1] - br, bell[0] + br, bell[1] + br],
                    fill=A(gold, 235), outline=A(ink, 225), width=1.8 * s)
        pen.line([(bell[0], bell[1] - br * 0.6), (bell[0], bell[1] + br * 0.55)],
                 fill=A(ink, 170), width=1.1 * s)
        pen.ellipse([bell[0] - 2.2 * s, bell[1] + br * 0.5, bell[0] + 2.2 * s, bell[1] + br * 0.5 + 3 * s],
                    fill=A(ink, 210))
        # заплатка
        if rng.random() < 0.75:
            pp = P(ba[0] * 0.65 + tip[0] * 0.35, ba[1] * 0.6 + tip[1] * 0.4)
            pen.polygon(rot_rect(pp[0], pp[1], 22 * s, 16 * s, rng.uniform(-30, 30), rng, 1.2),
                        fill=A(pink, 150), outline=A(ink, 130), width=0.8 * s)
    # глаза
    almond(pen, *P(-48, 16), 34 * s, 15 * s, 16, A(ink, 235))
    almond(pen, *P(42, 16), 34 * s, 15 * s, -16, A(ink, 235))
    pen.arc([P(-70, -16)[0], P(-70, -16)[1], P(-22, 22)[0], P(-22, 22)[1]], 200, 340,
            fill=A(ink, 200), width=2.0 * s)
    pen.arc([P(22, -16)[0], P(22, -16)[1], P(70, 22)[0], P(70, 22)[1]], 200, 340,
            fill=A(ink, 200), width=2.0 * s)
    # ухмылка
    gcx, gcy = P(0, 8)
    outer_r, inner_r = 96 * s, 64 * s
    pts = []
    for i in range(31):
        a = math.radians(18 + (144 * i / 30))
        pts.append((gcx + math.cos(a) * outer_r, gcy + math.sin(a) * outer_r))
    for i in range(30, -1, -1):
        a = math.radians(18 + (144 * i / 30))
        pts.append((gcx + math.cos(a) * inner_r, gcy + math.sin(a) * inner_r))
    pen.polygon(pts, fill=A(ink, 228))
    for a_deg in (38, 64, 90, 116, 142):
        a = math.radians(a_deg)
        p0 = (gcx + math.cos(a) * inner_r, gcy + math.sin(a) * inner_r)
        p1 = (gcx + math.cos(a) * outer_r, gcy + math.sin(a) * outer_r)
        pen.line([p0, p1], fill=A(cfg["pale"], 235), width=2.6 * s)
    # бубенцы на оборочке
    for x in (-40, 0, 40):
        p = P(x, 8)
        pen.line([p, (p[0], p[1] + 12 * s)], fill=A(ink, 190), width=1.0 * s)
        pen.ellipse([p[0] - 5 * s, p[1] + 10 * s, p[0] + 5 * s, p[1] + 20 * s],
                    fill=A(gold, 225), outline=A(ink, 200), width=1.0 * s)


def emblem_soulless(pen, cfg, rng, y0, y1):
    ink, gold = cfg["ink"], cfg["gold"]
    pale, bone = cfg["pale"], (237, 228, 209)
    cx, cy = W // 2, (y0 + y1) // 2
    s = min(1.04, (y1 - y0) / 300.0)

    def P(x, y):
        return (cx + x * s, cy + y * s)

    soft_shadow(pen, cx, cy + 12 * s, 185 * s, 150 * s, A((28, 18, 16), 60), blur=16)
    # нити
    for i, dx in enumerate((-82, -42, 0, 42, 82)):
        at = P(dx * 0.86, -112)
        top = P(dx, -152)
        if i == 3:  # порванная нить
            mid = ((top[0] + at[0]) / 2, (top[1] + at[1]) / 2)
            pen.line([top, (mid[0], mid[1] - 7 * s)], fill=A(ink, 190), width=1.3)
            pen.line([(mid[0] + 2 * s, mid[1] + 6 * s), at], fill=A(ink, 190), width=1.3)
        else:
            pen.line([top, at], fill=A(ink, 195), width=1.3)
        pen.ellipse([at[0] - 3.2 * s, at[1] - 3.2 * s, at[0] + 3.2 * s, at[1] + 3.2 * s],
                    outline=A(ink, 200), width=1.0)
    # фарфоровая маска
    mcx, mcy = P(0, 10)
    mw, mh = 194 * s, 238 * s
    pts = []
    for i in range(110):
        t = 2 * math.pi * i / 110
        x = math.cos(t) * mw / 2
        y = math.sin(t) * mh / 2
        if y > 0:
            x *= 1.0 - 0.24 * (y / (mh / 2))
        if y < -mh * 0.30:
            y = -mh * 0.38 + (y + mh * 0.30) * 0.55
        pts.append((mcx + x, mcy + y))
    pen.polygon(pts, fill=A(bone, 242), outline=A(ink, 245), width=4.0 * s)
    pts2 = [(mcx + (x - mcx) * 0.92, mcy + (y - mcy) * 0.92) for x, y in pts]
    pen.polygon(pts2, outline=A(gold, 135), width=1.1 * s)
    # пустые глазницы
    almond(pen, mcx - 36 * s, mcy - 30 * s, 44 * s, 25 * s, 14, A(ink, 235), A(ink, 245), 1.0 * s)
    almond(pen, mcx + 36 * s, mcy - 30 * s, 44 * s, 25 * s, -14, A(ink, 235), A(ink, 245), 1.0 * s)
    # нос и рот
    pen.line([(mcx, mcy - 8 * s), (mcx - 2 * s, mcy + 16 * s)], fill=A(ink, 175), width=1.3 * s)
    pen.line([(mcx + 2 * s, mcy + 16 * s), (mcx - 1 * s, mcy + 26 * s)], fill=A(ink, 170), width=1.2 * s)
    pen.line([(mcx - 14 * s, mcy + 50 * s), (mcx + 14 * s, mcy + 50 * s)], fill=A(ink, 165), width=1.2 * s)
    # трещины
    crack_line(pen, P(-6, -102), P(16, 8), rng, A(ink, 200), 1.7 * s, 8, 5 * s)
    crack_line(pen, P(16, 8), P(-10, 104), rng, A(ink, 200), 1.6 * s, 7, 4 * s)
    crack_line(pen, P(16, 8), P(62, 62), rng, A(ink, 190), 1.2 * s, 5, 4 * s)
    crack_line(pen, P(-6, -102), P(-46, -50), rng, A(ink, 180), 1.1 * s, 5, 4 * s)
    # отколотый кусок справа
    sh = [P(64, 44), P(104, 36), P(112, 76), P(82, 96), P(58, 82)]
    pen.polygon([(x + 9 * s, y + 7 * s) for x, y in sh], fill=A(bone, 240), outline=A(ink, 225),
                width=1.6 * s)
    # фарфоровый блик
    pen.arc([mcx - 78 * s, mcy - 100 * s, mcx - 28 * s, mcy + 30 * s], 300, 30,
            fill=A((255, 251, 242), 110), width=2.0 * s)


def emblem_box13(pen, cfg, rng, y0, y1):
    ink, gold = cfg["ink"], cfg["gold"]
    cx, cy = W // 2, (y0 + y1) // 2
    s = min(1.03, (y1 - y0) / 300.0)

    def P(x, y):
        return (cx + x * s, cy + y * s)

    soft_shadow(pen, cx, cy + 4 * s, 225 * s, 150 * s, A((10, 8, 10), 110), blur=16)
    x0, y0_, x1, y1_ = cx - 232 * s, cy - 142 * s, cx + 232 * s, cy + 142 * s
    # тёмная плашка
    pen.rectangle([x0 + 8 * s, y0_ + 8 * s, x1 - 8 * s, y1_ - 8 * s], fill=A((20, 15, 18), 240))
    # золотая рама
    pen.rectangle([x0, y0_, x1, y1_], outline=A(gold, 235), width=3.2)
    pen.rectangle([x0 + 7 * s, y0_ + 7 * s, x1 - 7 * s, y1_ - 7 * s], outline=A(gold, 145), width=1.1)
    for (gx, gy, sx, sy) in [(x0, y0_, 1, 1), (x1, y0_, -1, 1), (x1, y1_, -1, -1), (x0, y1_, 1, -1)]:
        pen.arc([min(gx, gx + sx * 34 * s), min(gy, gy + sy * 34 * s),
                 max(gx, gx + sx * 34 * s), max(gy, gy + sy * 34 * s)],
                0 if sx > 0 and sy > 0 else (90 if sx < 0 and sy > 0 else (180 if sx < 0 and sy < 0 else 270)),
                (90 if sx > 0 and sy > 0 else (180 if sx < 0 and sy > 0 else (270 if sx < 0 and sy < 0 else 360))),
                fill=A(gold, 210), width=1.8)
        d = 18 * s
        pen.ellipse([gx - d - 3 * s, gy - 3 * s, gx - d + 3 * s, gy + 3 * s], fill=A(gold, 200))
    px0, py0, px1, py1 = x0 + 15 * s, y0_ + 15 * s, x1 - 15 * s, y1_ - 15 * s
    # занавес: две створки
    wav = [(0.0, 0.2, 0.7), (1.0, 0.0, 0.9), (2.0, 0.4, 0.5)]
    for side in (-1, 1):
        inner_x = cx + side * 22 * s
        pts = [P(-232 + 15 if side < 0 else 232 - 15, -142 + 15)]
        steps = 16
        for i in range(steps + 1):
            t = i / steps
            yy = py0 + (py1 - py0) * t
            xx = cx + side * (22 * s + 9 * s * math.sin(t * 7.5 + 1.1) + 6 * s * math.sin(t * 2.3))
            pts.append((xx, yy))
        outer_x = (x0 + 15 * s) if side < 0 else (x1 - 15 * s)
        pts += [(outer_x, py1), (outer_x, py0)]
        pen.polygon(pts, fill=A((32, 19, 24), 248), outline=A((18, 12, 15), 235), width=1.0)
        # складки
        for k in range(6):
            ox = (-1 if side < 0 else 1) * (34 + k * 30) * s
            xx = cx + ox
            if (side < 0 and xx < px0) or (side > 0 and xx > px1):
                continue
            pen.line([(xx, py0 + 4 * s), (xx + 5 * s * math.sin(k), py1 - 6 * s)],
                     fill=A(gold, 40), width=1.3 * s)
    # глаз в щели
    ecx, ecy = P(2, -6)
    pen.ellipse([ecx - 34 * s, ecy - 34 * s, ecx + 34 * s, ecy + 34 * s], fill=A((12, 9, 12), 245))
    almond(pen, ecx, ecy, 84 * s, 46 * s, -6, A(gold, 200), A(gold, 245), 2.6 * s)
    pen.ellipse([ecx - 17 * s, ecy - 17 * s, ecx + 17 * s, ecy + 17 * s],
                fill=A((150, 116, 58), 240), outline=A(ink, 220), width=1.4 * s)
    pen.ellipse([ecx - 6.5 * s, ecy - 6.5 * s, ecx + 6.5 * s, ecy + 6.5 * s], fill=A((10, 8, 11), 250))
    pen.ellipse([ecx - 4 * s, ecy - 6 * s, ecx + 1 * s, ecy - 1 * s], fill=A((246, 238, 218), 200))
    pen.arc([ecx - 42 * s, ecy - 40 * s, ecx + 42 * s, ecy + 34 * s], 200, 340,
            fill=A(gold, 210), width=1.6 * s)
    # ресницы
    for k in range(5):
        a = math.radians(205 + k * 7)
        p0 = (ecx + math.cos(a) * 38 * s, ecy + math.sin(a) * 38 * s)
        p1 = (ecx + math.cos(a) * 50 * s, ecy + math.sin(a) * 50 * s)
        pen.line([p0, p1], fill=A(gold, 190), width=1.2 * s)
    # пылинки в свете
    for _ in range(26):
        x = rng.uniform(px0, px1)
        y = rng.uniform(py0, py1)
        r = rng.uniform(0.6, 1.8) * s
        pen.ellipse([x - r, y - r, x + r, y + r], fill=A(gold, rng.uniform(60, 150)))


def emblem_intermission(pen, cfg, rng, y0, y1):
    ink, gold, cold = cfg["ink"], cfg["gold"], cfg["cold"]
    pale = cfg["pale"]
    slate = (34, 42, 50)
    cx, cy = W // 2, (y0 + y1) // 2
    s = min(1.04, (y1 - y0) / 300.0)

    def P(x, y):
        return (cx + x * s, cy + y * s)

    soft_shadow(pen, cx + 10 * s, cy + 10 * s, 200 * s, 150 * s, A((18, 24, 30), 62), blur=16)
    # холодный свет на фоне
    soft_layer(pen, lambda lp: lp.ellipse(
        [P(-200, -130)[0], P(-200, -130)[1], P(210, 140)[0], P(210, 140)[1]],
        fill=A(cold, 26)), blur=16)
    # сломанный стул (позади)
    sxc, syc = P(58, 30)
    seat = rot_rect(sxc, syc, 150 * s, 26 * s, -17, rng, 1.0)
    pen.polygon(seat, fill=A(slate, 235), outline=A(ink, 240), width=2.0 * s)
    for k in range(4):
        t = -0.45 + k * 0.3
        p0 = P(58 + 150 * t * 0.9, 30 - 150 * t * (0.3) + 14)
        p1 = P(58 + 150 * t * 0.9 + 30, -104 - 80 * t)
        pen.line([p0, p1], fill=A(slate, 225), width=4.0 * s)
    spin = P(58, 12)
    pen.line([spin, P(-30, 128)], fill=A(slate, 230), width=6.0 * s)
    pen.line([spin, P(150, 120)], fill=A(slate, 230), width=6.0 * s)
    # сломанная ножка
    bk = P(58, 12)
    pen.line([bk, P(24, 84)], fill=A(slate, 230), width=5.0 * s)
    pen.line([P(24, 84), P(12, 96)], fill=A(slate, 230), width=4.0 * s)
    crack = [P(24, 84), P(30, 92), P(22, 100), P(28, 108)]
    pen.line(crack, fill=A((16, 20, 24), 230), width=1.8 * s)
    # карманные часы
    wc = P(-62, -22)
    r = 88 * s
    pen.ellipse([wc[0] - r, wc[1] - r, wc[0] + r, wc[1] + r], outline=A(gold, 235), width=8.0 * s)
    pen.ellipse([wc[0] - r + 9 * s, wc[1] - r + 9 * s, wc[0] + r - 9 * s, wc[1] + r - 9 * s],
                fill=A(pale, 244), outline=A(ink, 200), width=1.4 * s)
    pen.ellipse([wc[0] - r + 9 * s, wc[1] - r + 9 * s, wc[0] + r - 9 * s, wc[1] + r - 9 * s],
                outline=A(cold, 120), width=1.2 * s)
    # деления
    for i in range(60):
        a = 2 * math.pi * i / 60 - math.pi / 2
        ro = r - 20 * s
        ri = ro - (9 * s if i % 5 == 0 else 4 * s)
        pen.line([(wc[0] + math.cos(a) * ri, wc[1] + math.sin(a) * ri),
                  (wc[0] + math.cos(a) * ro, wc[1] + math.sin(a) * ro)],
                 fill=A(ink, 170 if i % 5 == 0 else 110), width=1.5 * s if i % 5 == 0 else 0.8 * s)
    # стрелки: без пяти двенадцать
    ah = math.radians(-90 - 30)
    am = math.radians(-90 + 12)
    pen.line([wc, (wc[0] + math.cos(ah) * (r - 52 * s), wc[1] + math.sin(ah) * (r - 52 * s))],
             fill=A(ink, 230), width=3.6 * s)
    pen.line([wc, (wc[0] + math.cos(am) * (r - 30 * s), wc[1] + math.sin(am) * (r - 30 * s))],
             fill=A(ink, 215), width=2.2 * s)
    pen.ellipse([wc[0] - 5 * s, wc[1] - 5 * s, wc[0] + 5 * s, wc[1] + 5 * s],
                fill=A(gold, 240), outline=A(ink, 220), width=1.0 * s)
    # трещина по стеклу
    crack_line(pen, P(-118, -76), P(-34, 30), rng, A((70, 82, 90), 170), 1.2 * s, 6, 5 * s)
    crack_line(pen, P(-34, 30), P(-88, 58), rng, A((70, 82, 90), 150), 0.9 * s, 4, 4 * s)
    # головка и цепочка
    pen.rectangle([wc[0] - 9 * s, wc[1] - r - 12 * s, wc[0] + 9 * s, wc[1] - r + 1 * s],
                  fill=A(gold, 230), outline=A(ink, 210), width=1.2 * s)
    pen.ellipse([wc[0] - 11 * s, wc[1] - r - 25 * s, wc[0] + 11 * s, wc[1] - r - 7 * s],
                outline=A(gold, 220), width=2.4 * s)
    px, py = wc[0] - 12 * s, wc[1] - r - 30 * s
    for i in range(9):
        px -= (16 + i * 1.6) * s
        py += (5 - i * 1.2) * s
        rr = 5.2 * s
        pen.ellipse([px - rr, py - rr * 1.35, px + rr, py + rr * 1.35],
                    outline=A(gold, 170), width=1.2 * s)


def emblem_workshop(pen, cfg, rng, y0, y1):
    ink, gold = cfg["ink"], cfg["gold"]
    ochre = (150, 118, 62)
    cx, cy = W // 2, (y0 + y1) // 2
    s = min(1.03, (y1 - y0) / 300.0)

    def P(x, y):
        return (cx + x * s, cy + y * s)

    soft_shadow(pen, cx, cy + 14 * s, 200 * s, 148 * s, A((28, 18, 16), 55), blur=16)
    # верстак
    pen.line([P(-215, 122), P(215, 124)], fill=A(ink, 150), width=2.2)
    for k in range(5):
        x = -190 + k * 95
        pen.line([P(x, 124), P(x + 30, 138)], fill=A(ink, 100), width=1.0)
    # кукольная рука
    sh = P(-150, -78)
    el = P(-38, -18)
    wr = P(88, 44)
    capsule(pen, sh, el, 15 * s, A(ink, 228), A(ink, 240), 1.0)
    capsule(pen, el, wr, 12 * s, A(ink, 228), A(ink, 240), 1.0)
    for jp in (sh, el, wr):
        pen.ellipse([jp[0] - 15 * s, jp[1] - 15 * s, jp[0] + 15 * s, jp[1] + 15 * s],
                    fill=A(ink, 235), outline=A(gold, 150), width=1.2)
        pen.ellipse([jp[0] - 4 * s, jp[1] - 4 * s, jp[0] + 4 * s, jp[1] + 4 * s],
                    fill=A((240, 230, 210), 180))
    # кисть руки
    palm = P(104, 54)
    pen.ellipse([palm[0] - 20 * s, palm[1] - 16 * s, palm[0] + 22 * s, palm[1] + 18 * s],
                fill=A(ink, 230), outline=A(ink, 240), width=1.0)
    for k in range(4):
        a = math.radians(-58 + k * 26)
        tip = (palm[0] + math.cos(a) * 44 * s, palm[1] + math.sin(a) * 44 * s)
        capsule(pen, palm, tip, 5.0 * s, A(ink, 228))
    # нога
    hip = P(150, -92)
    kn = P(74, 24)
    an = P(96, 120)
    capsule(pen, hip, kn, 16 * s, A(ink, 225), A(ink, 240), 1.0)
    capsule(pen, kn, an, 13 * s, A(ink, 225), A(ink, 240), 1.0)
    for jp in (hip, kn, an):
        pen.ellipse([jp[0] - 15 * s, jp[1] - 15 * s, jp[0] + 15 * s, jp[1] + 15 * s],
                    fill=A(ink, 232), outline=A(gold, 140), width=1.1)
        pen.ellipse([jp[0] - 3.5 * s, jp[1] - 3.5 * s, jp[0] + 3.5 * s, jp[1] + 3.5 * s],
                    fill=A((235, 224, 202), 170))
    # нити
    for i, (jp, top) in enumerate([(sh, -148), (el, -140), (wr, -132), (kn, -146)]):
        tx = P(jp[0] / s * 0.0 + (jp[0] - cx) / s * 0.25, jp[1] * 0.0 + top)
        top_p = P((jp[0] - cx) / s * 0.35, top)
        if i == 2:
            mid = ((top_p[0] + jp[0]) / 2, (top_p[1] + jp[1]) / 2)
            pen.line([top_p, (mid[0], mid[1] - 6 * s)], fill=A(ink, 175), width=1.1)
            pen.line([(mid[0] + 2 * s, mid[1] + 8 * s), jp], fill=A(ink, 175), width=1.1)
        else:
            pen.line([top_p, jp], fill=A(ink, 180), width=1.1)
        pen.ellipse([jp[0] - 4.5 * s, jp[1] - 4.5 * s, jp[0] + 4.5 * s, jp[1] + 4.5 * s],
                    outline=A(ink, 195), width=1.0)
    # молоток
    ha = P(-192, 118)
    hb = P(-70, 56)
    capsule(pen, ha, hb, 6.0 * s, A(ink, 235), A(ink, 245), 0.8)
    head = rot_rect(hb[0] + 8 * s, hb[1] - 12 * s, 58 * s, 26 * s, -26, rng, 0.8)
    pen.polygon(head, fill=A(ink, 240), outline=A(ink, 250), width=1.0)
    pen.line([(head[0][0] + 4 * s, head[0][1] + 4 * s), (head[1][0] - 4 * s, head[1][1] + 4 * s)],
             fill=A(gold, 130), width=1.0)
    # стружка
    for _ in range(12):
        x, y = P(rng.uniform(-200, 200), rng.uniform(120, 146))
        a0 = rng.uniform(0, 6.28)
        pen.arc([x - 5 * s, y - 5 * s, x + 5 * s, y + 5 * s],
                math.degrees(a0), math.degrees(a0) + rng.uniform(60, 160),
                fill=A(ochre, 150), width=1.0)


def emblem_shadow(pen, cfg, rng, y0, y1):
    ink, gold, cold = cfg["ink"], cfg["gold"], cfg["cold"]
    cx, cy = W // 2, (y0 + y1) // 2
    s = min(1.04, (y1 - y0) / 300.0)

    def P(x, y):
        return (cx + x * s, cy + y * s)

    # тёмная кулиса
    soft_layer(pen, lambda lp: lp.ellipse(
        [P(-235, -150)[0], P(-235, -150)[1], P(250, 150)[0], P(250, 150)[1]],
        fill=A((14, 16, 22), 130)), blur=18)
    # луч света
    beam = [P(46, -160), P(-186, 152), P(262, 152)]
    soft_layer(pen, lambda lp: lp.polygon(beam, fill=A(cold, 52)), blur=10)
    pen.polygon(beam, fill=A(cold, 16))
    beam2 = [P(40, -160), P(-96, 152), P(150, 152)]
    soft_layer(pen, lambda lp: lp.polygon(beam2, fill=A(cold, 40)), blur=7)
    # пыль в луче
    for _ in range(44):
        t = rng.random()
        y = -150 + t * 300
        half = 40 + t * 210
        x = rng.uniform(-half + 40, half)
        p = P(x, y)
        r = rng.uniform(0.6, 1.8) * s
        pen.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=A((206, 210, 208), rng.uniform(70, 170)))
    # силуэт
    blk = A((14, 12, 16), 248)
    head = P(-14, -44)
    pen.ellipse([head[0] - 34 * s, head[1] - 40 * s, head[0] + 34 * s, head[1] + 36 * s], fill=blk)
    # шляпа
    pen.ellipse([head[0] - 54 * s, head[1] - 54 * s, head[0] + 54 * s, head[1] - 38 * s], fill=blk)
    pen.ellipt[0] if False else None
    pen.ellipse([head[0] - 22 * s, head[1] - 76 * s, head[0] + 22 * s, head[1] - 46 * s], fill=blk)
    # плечи и сюртук
    body = [P(-84, -8), P(-64, -2), P(-58, 24), P(-78, 150), P(-30, 142),
            P(-12, 128), P(6, 146), P(34, 138), P(58, 150), P(58, 22),
            P(52, -2), P(76, -10), P(40, 22), P(-46, 22)]
    pen.polygon(body, fill=blk)
    # рука
    capsule(pen, P(54, 16), P(96, 108), 10 * s, blk)
    capsule(pen, P(96, 108), P(112, 150), 7 * s, blk)
    # кайма света по краю силуэта
    pen.arc([head[0] - 37 * s, head[1] - 43 * s, head[0] + 37 * s, head[1] + 39 * s],
            200, 340, fill=A(cold, 120), width=1.6 * s)
    pen.line([P(60, 20), P(62, 148)], fill=A(cold, 80), width=1.2)
    # софиты
    for (lx, ly) in [(-186, -150), (150, -158)]:
        p = P(lx, ly)
        pen.ellipse([p[0] - 17 * s, p[1] - 17 * s, p[0] + 17 * s, p[1] + 17 * s],
                    fill=A((28, 30, 34), 235), outline=A(gold, 170), width=1.4)
        for k in range(6):
            a = math.radians(k * 60 + 20)
            pen.line([(p[0] + math.cos(a) * 22 * s, p[1] + math.sin(a) * 22 * s),
                      (p[0] + math.cos(a) * 38 * s, p[1] + math.sin(a) * 38 * s)],
                     fill=A(gold, 110), width=1.0)


def emblem_bow(pen, cfg, rng, y0, y1):
    ink, gold, wine = cfg["ink"], cfg["gold"], cfg["wine"]
    cx, cy = W // 2, (y0 + y1) // 2
    s = min(1.03, (y1 - y0) / 300.0)

    def P(x, y):
        return (cx + x * s, cy + y * s)

    soft_shadow(pen, cx, cy + 14 * s, 210 * s, 150 * s, A((28, 16, 14), 60), blur=16)
    # кулисы по краям
    for side in (-1, 1):
        outer = 214 * side
        pts = [P(outer, -152)]
        for i in range(13):
            t = i / 12
            pts.append(P(outer + side * (12 * math.sin(t * 8) + 16), -152 + t * 300))
        pts.append(P(outer + side * 10, 150))
        pts.append(P(outer + side * 58, 150))
        pts.append(P(outer + side * 52, -152))
        pen.polygon(pts, fill=A(wine, 200), outline=A(ink, 180), width=1.0)
        for k in range(4):
            x = outer + side * (10 + k * 12)
            pen.line([P(x, -140), P(x + side * 8, 146)], fill=A(gold, 45), width=1.2)
    # пустой зал: ряды кресел
    for row, (yy, r, step, alpha) in enumerate([(142, 19, 42, 150), (104, 16, 34, 110), (70, 13, 28, 72)]):
        start = -238 + (row % 2) * 12
        x = start
        while x < 226:
            c = P(x, yy)
            pen.arc([c[0] - r * s, c[1] - r * s, c[0] + r * s, c[1] + r * s],
                    180, 360, fill=A(wine, alpha), width=2.4 * s)
            pen.line([(c[0] - r * s, c[1]), (c[0] - r * s, c[1] + 13 * s)], fill=A(wine, alpha), width=1.6)
            pen.line([(c[0] + r * s, c[1]), (c[0] + r * s, c[1] + 13 * s)], fill=A(wine, alpha), width=1.6)
            x += step
    # руки, хлопающие в пустом зале
    for side in (-1, 1):
        wrist = P(side * 34, 72)
        palm_c = P(side * 30, 26)
        ang = math.radians(8 * (1 if side > 0 else -1))
        # ладонь
        pw, ph = 46 * s, 62 * s
        pts = []
        for i in range(30):
            t = 2 * math.pi * i / 30
            x = math.cos(t) * pw / 2
            y = math.sin(t) * ph / 2
            if y < -ph * 0.2:
                x *= 0.85
            ca, sa = math.cos(ang), math.sin(ang)
            pts.append((palm_c[0] + x * ca - y * sa, palm_c[1] + x * sa + y * ca))
        pen.polygon(pts, fill=A(ink, 242), outline=A(gold, 170), width=1.6)
        # пальцы
        top_y = palm_c[1] - ph / 2
        for k in range(4):
            fx = palm_c[0] + side * (-16 + k * 11) * s
            base = (fx, top_y + 6 * s)
            tip = (fx - side * rng.uniform(4, 12) * s, top_y - rng.uniform(20, 34) * s)
            capsule(pen, base, tip, 5.0 * s, A(ink, 242), A(gold, 140), 1.1)
        # большой палец
        thumb_b = (palm_c[0] + side * 14 * s, palm_c[1] - 4 * s)
        thumb_t = (palm_c[0] + side * 34 * s, palm_c[1] - 26 * s)
        capsule(pen, thumb_b, thumb_t, 6.0 * s, A(ink, 242), A(gold, 140), 1.1)
        # рукав
        cuff = [P(side * 20, 62), P(side * 74, 76), P(side * 70, 104), P(side * 16, 86)]
        pen.polygon(cuff, fill=A(wine, 235), outline=A(ink, 220), width=1.3)
        pen.line([(wrist[0], wrist[1]), (palm_c[0], palm_c[1] + 22 * s)], fill=A(gold, 90), width=1.2)
    # хлопок: линии движения
    for rr in (26, 42, 58):
        pen.arc([P(0, 22)[0] - rr * s, P(0, 22)[1] - rr * s,
                 P(0, 22)[0] + rr * s, P(0, 22)[1] + rr * s],
                rng.uniform(150, 190), rng.uniform(350, 390), fill=A(gold, 95), width=1.3)
    for _ in range(10):
        p = P(rng.uniform(-34, 34), rng.uniform(-8, 40))
        r = rng.uniform(0.8, 2.0) * s
        pen.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=A(gold, rng.uniform(80, 160)))


def emblem_voice(pen, cfg, rng, y0, y1):
    """Пустая сцена, рупор к пустым креслам, туман над рядами."""
    ink, gold, wine, cold = cfg["ink"], cfg["gold"], cfg["wine"], cfg["cold"]
    cx, cy = W // 2, (y0 + y1) // 2
    s = min(1.04, (y1 - y0) / 300.0)

    def P(x, y):
        return (cx + x * s, cy + y * s)

    soft_shadow(pen, cx, cy + 10 * s, 230 * s, 132 * s, A((22, 20, 24), 55), blur=16)
    # задник-занавес
    pen.polygon([P(-222, -138), P(222, -138), P(222, 46), P(-222, 46)], fill=A(wine, 140),
                outline=A(ink, 160), width=1.2)
    for k in range(9):
        x = -198 + k * 50
        pen.line([P(x, -136), P(x + (7 if k % 2 else -7), 44)], fill=A((46, 20, 28), 85), width=3.0)
    # план сцены
    pen.line([P(-230, 46), P(230, 46)], fill=A(ink, 160), width=2.0)
    # пустые кресла: три ряда
    for row, (yy, r, step, alpha) in enumerate([(118, 18, 42, 150), (90, 15, 34, 115), (66, 12, 28, 85)]):
        x = -230 + (row % 2) * 14
        while x < 230:
            c = P(x, yy)
            pen.arc([c[0] - r * s, c[1] - r * s, c[0] + r * s, c[1] + r * s],
                    180, 360, fill=A(wine, alpha), width=2.2 * s)
            pen.line([(c[0] - r * s, c[1]), (c[0] - r * s, c[1] + 11 * s)],
                     fill=A(wine, alpha), width=1.5)
            pen.line([(c[0] + r * s, c[1]), (c[0] + r * s, c[1] + 11 * s)],
                     fill=A(wine, alpha), width=1.5)
            x += step
    # туман над рядами
    soft_layer(pen, lambda lp: lp.ellipse(
        [P(-248, 30)[0], P(-248, 30)[1], P(248, 150)[0], P(248, 150)[1]],
        fill=A(cold, 72)), blur=14)
    soft_layer(pen, lambda lp: lp.ellipse(
        [P(-205, 62)[0], P(-205, 62)[1], P(205, 124)[0], P(205, 124)[1]],
        fill=A((228, 224, 212), 48)), blur=10)
    # рупор, повёрнутый раструбом к пустым креслам
    mouth = P(-176, -34)
    bell = P(-18, 40)
    L = math.hypot(bell[0] - mouth[0], bell[1] - mouth[1])
    ux, uy = (bell[0] - mouth[0]) / L, (bell[1] - mouth[1]) / L
    nx, ny = -uy, ux
    r_m, r_b = 7 * s, 52 * s
    cone = [(mouth[0] + nx * r_m, mouth[1] + ny * r_m),
            (bell[0] + nx * r_b, bell[1] + ny * r_b),
            (bell[0] - nx * r_b, bell[1] - ny * r_b),
            (mouth[0] - nx * r_m, mouth[1] - ny * r_m)]
    pen.polygon(cone, fill=A(gold, 205), outline=A(ink, 220), width=1.5)
    ring = []
    for i in range(40):
        t = 2 * math.pi * i / 40
        ring.append((bell[0] + nx * r_b * math.cos(t) + ux * 15 * s * math.sin(t),
                     bell[1] + ny * r_b * math.cos(t) + uy * 15 * s * math.sin(t)))
    pen.polygon(ring, fill=A((20, 15, 18), 235), outline=A(gold, 235), width=2.4)
    for t in (0.32, 0.62):
        p = (mouth[0] + (bell[0] - mouth[0]) * t, mouth[1] + (bell[1] - mouth[1]) * t)
        rr = r_m + (r_b - r_m) * t
        pen.line([(p[0] + nx * rr, p[1] + ny * rr), (p[0] - nx * rr, p[1] - ny * rr)],
                 fill=A(ink, 200), width=1.8)
    pen.ellipse([mouth[0] - 5 * s, mouth[1] - 5 * s, mouth[0] + 5 * s, mouth[1] + 5 * s],
                fill=A((22, 16, 18), 230), outline=A(gold, 180), width=1.0)
    # подставка рупора
    pen.line([P(-88, 44), P(-88, 116)], fill=A(ink, 195), width=1.8)
    pen.line([P(-110, 116), P(-58, 116)], fill=A(ink, 200), width=2.2)
    pen.line([P(-88, 44), P(-60, 18)], fill=A(ink, 175), width=1.3)
    # звуковые волны к креслам
    b_ang = math.degrees(math.atan2(uy, ux))
    for rr in (30, 46, 64):
        pen.arc([bell[0] - rr * s, bell[1] - rr * s, bell[0] + rr * s, bell[1] + rr * s],
                b_ang - 55, b_ang + 55, fill=A(gold, 100), width=1.4)
    # туман поверх нижней части сцены
    soft_layer(pen, lambda lp: lp.ellipse(
        [P(-250, 64)[0], P(-250, 64)[1], P(250, 150)[0], P(250, 150)[1]],
        fill=A((216, 214, 204), 36)), blur=12)
    # пылинки
    for _ in range(28):
        p = P(rng.uniform(-215, 215), rng.uniform(-120, 130))
        r = rng.uniform(0.6, 1.6) * s
        pen.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r],
                    fill=A((226, 220, 204), rng.uniform(50, 120)))


EMBLEMS = {
    "kris": emblem_kris, "richter": emblem_richter, "bonnie": emblem_bonnie,
    "soulless": emblem_soulless, "box13": emblem_box13, "intermission": emblem_intermission,
    "workshop": emblem_workshop, "shadow": emblem_shadow, "bow": emblem_bow,
    "voice": emblem_voice,
}


# --------------------------------------------------------------------------- #
#  сборка печатного слоя
# --------------------------------------------------------------------------- #
def compute_layout(cfg):
    lines = cfg["title_lines"]
    key = cfg.get("title_font", "geo_b")
    start = cfg.get("title_start", 120 if len(lines) == 1 else 90)
    size = fit_title(lines, key, 560, start, 42, cfg.get("title_track", 0.022))
    line_h = int(round(size * 1.10))
    title_bottom = 176 + len(lines) * line_h
    sub_size = cfg.get("sub_size", 22)
    sub_top = title_bottom + 8
    sub_bl = sub_top + int(round(ascent_of(cfg.get("sub_font", "geo_i"), sub_size)))
    sub_bottom = sub_bl + int(round(descent_of(cfg.get("sub_font", "geo_i"), sub_size))) + 2
    em_top = max(sub_bottom + 12, 366)
    em_bottom = 640
    return dict(title_size=size, line_h=line_h, title_bottom=title_bottom,
                sub_bl=sub_bl, em_top=em_top, em_bottom=em_bottom,
                cap_bl=656, rule_y=670, cast_head_bl=690, rule2_y=792,
                price_bl=818, date_bl=848)


def build_print(cfg, rng):
    main2 = Image.new("RGBA", (W * K, H * K), (0, 0, 0, 0))
    fine2 = Image.new("RGBA", (W * K, H * K), (0, 0, 0, 0))
    lay = compute_layout(cfg)
    pen = Pen(main2)
    fpen = Pen(fine2)

    draw_frame(pen, cfg, rng)
    draw_header(pen, cfg)
    draw_title(pen, cfg, lay, rng)
    draw_subtitle(pen, cfg, lay)
    draw_caption(pen, cfg, lay)
    draw_cast(fpen, cfg, lay)
    draw_price(pen, cfg, lay)

    # эмблема
    em = EMBLEMS[cfg["emblem"]]
    em(pen, cfg, rng, lay["em_top"], lay["em_bottom"])

    draw_cast(fpen, cfg, lay) if False else None
    # разделители
    pen.line([(108, lay["rule_y"]), (W - 108, lay["rule_y"])], fill=A(cfg["frame_color"], 125), width=1)
    fleuron(pen, W // 2, lay["rule_y"], 210, cfg["gold"], 150)

    # штампы
    stamp = make_circle_stamp(cfg, rng)
    if stamp:
        paste_tile(pen, stamp[0], stamp[1], stamp[2])
    rect = make_rect_stamp(cfg, rng)
    if rect:
        paste_tile(pen, rect[0], rect[1], rect[2])
    # pen.img / fpen.img могли быть заменены при alpha-композитинге — возвращаем актуальные
    return pen.img, fpen.img, lay


def age_ink(layer, rng, fade_low, fade_high, holes, seed_extra=0, crisp=1.0):
    arr = np.asarray(layer, np.float32)
    alpha = arr[..., 3] / 255.0
    if alpha.max() <= 0:
        return layer
    rng2 = np.random.default_rng(int(rng.integers(1, 2 ** 31)) + seed_extra)
    low = norm01(noise2d(rng2, W, H, 130, 3, 0.6))
    mid = norm01(noise2d(rng2, W, H, 34, 2, 0.55))
    fine = norm01(noise2d(rng2, W, H, 2.1, 2, 0.5))
    field = fade_low + (fade_high - fade_low) * (0.55 * low + 0.45 * mid)
    alpha = alpha * field
    # выпадение краски
    thr = holes
    keep = np.clip((fine - thr) / 0.30, 0.0, 1.0) * 0.75 + 0.25
    alpha *= keep
    # крупные проплешины
    patch = norm01(noise2d(rng2, W, H, 55, 2, 0.6))
    alpha *= np.clip(0.55 + 0.85 * patch, 0.35, 1.0)
    rgb = arr[..., :3] * (0.85 + 0.22 * (0.6 * low + 0.4 * fine))[..., None]
    arr[..., 3] = np.clip(alpha * 255, 0, 255)
    arr[..., :3] = np.clip(rgb, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def add_ink(canvas, layer, bleed=0.4):
    if bleed > 0:
        a = layer.getchannel("A").point(lambda v: int(v * bleed))
        bl = layer.filter(ImageFilter.GaussianBlur(1.1))
        bl.putalpha(a)
        canvas = Image.alpha_composite(canvas, bl)
    return Image.alpha_composite(canvas, layer)


def finalize(canvas, alpha, rng, cfg):
    arr = np.asarray(canvas, np.float32)
    rgb = arr[..., :3].copy()
    low = norm01(noise2d(rng, W, H, 160, 3, 0.6))
    mid = norm01(noise2d(rng, W, H, 38, 2, 0.55))
    light = 1.0 + 0.085 * (low - 0.5) * 2 + 0.040 * (mid - 0.5) * 2
    rgb *= light[..., None]
    warm = norm01(noise2d(rng, W, H, 120, 2, 0.6))
    tintvec = np.array(cfg.get("age_tint", (10, -2, -13)), np.float32)
    rgb += (warm - 0.5)[..., None] * 2.0 * tintvec[None, None, :]
    # влажное затемнение снизу
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    damp = np.clip((yy - 0.5) / 0.5, 0, 1) ** 1.3
    rgb *= (1.0 - 0.10 * damp * cfg.get("damp", 1.0))[..., None]
    # десатурация
    luma = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    rgb = rgb + (luma[..., None] - rgb) * cfg.get("desat", 0.07)
    # зерно
    g = cfg.get("grain", 2.3)
    rgb += rng.normal(0, 1.0, (H, W, 1)).astype(np.float32) * g
    rgb += rng.normal(0, 1.0, (H, W, 3)).astype(np.float32) * g * 0.5
    out = np.clip(rgb, 0, 255)
    a = np.asarray(alpha, np.float32)
    outside = a < 1.0
    paper = np.array(cfg["paper_rgb"], np.float32)
    out[outside] = out[outside] * 0.35 + paper * 0.65
    res = np.concatenate([out, a[..., None]], axis=2).astype(np.uint8)
    return Image.fromarray(res, "RGBA")


def build_poster(cfg, verbose=False):
    cid = cfg["id"]
    seed = stable_seed(cid)
    rng = np.random.default_rng(seed)
    tear = cfg.get("tear", 1.0)
    alpha = make_paper_mask(seed + 11, tear)
    paper = make_paper_rgb(seed + 22, cfg, rng).convert("RGBA")
    paper.putalpha(alpha)
    canvas = paper

    # лёгкие пятна «насквозь» до печати
    canvas = add_water_stains(canvas, rng, cfg, int(cfg.get("bleed_through", 3)), 0.7, under=True)

    main2, fine2, lay = build_print(cfg, rng)
    main1 = resize_rgba(main2, (W, H))
    fine1 = resize_rgba(fine2, (W, H))
    main1 = age_ink(main1, rng, cfg.get("main_fade", (0.76, 1.0))[0],
                    cfg.get("main_fade", (0.76, 1.0))[1],
                    cfg.get("main_holes", 0.045), seed_extra=101)
    fine1 = age_ink(fine1, rng, cfg.get("fine_fade", (0.50, 0.95))[0],
                    cfg.get("fine_fade", (0.50, 0.95))[1],
                    cfg.get("fine_holes", 0.24), seed_extra=202)
    canvas = add_ink(canvas, fine1, bleed=0.35)
    canvas = add_ink(canvas, main1, bleed=0.42)

    # вымытые/затуманенные участки (для почти выцветших афиш)
    for (wx, wy, wrx, wry, wstr, wblur) in cfg.get("washes", []):
        m = blend_mask(lambda dr, wx=wx, wy=wy, wrx=wrx, wry=wry: dr.ellipse(
            [wx - wrx, wy - wry, wx + wrx, wy + wry], fill=255), blur=wblur)
        wcol = cfg.get("wash_color", tuple(min(255, c + 14) for c in cfg["paper_rgb"]))
        canvas = tint(canvas, wcol, m, wstr)

    # верхнее старение (поверх краски)
    ag = cfg.get("age", {})
    canvas = add_water_stains(canvas, rng, cfg, ag.get("water", 6), 1.0)
    canvas = add_bleach(canvas, rng, cfg, ag.get("bleach", 3))
    canvas = add_streaks(canvas, rng, cfg, ag.get("streaks", 5))
    canvas = add_mold(canvas, rng, cfg, ag.get("mold", 4))
    canvas = add_foxing(canvas, rng, cfg, ag.get("foxing", 800))
    canvas = add_folds(canvas, rng, cfg)
    if rng.random() < ag.get("tape", 0.35):
        canvas = add_tape(canvas, rng, cfg, 1)
    canvas = add_nails(canvas, rng, cfg, ag.get("nails", 4))
    canvas = add_scratches(canvas, rng, cfg, ag.get("scratches", 12))
    canvas = add_dust(canvas, rng, cfg, ag.get("dust", 120))
    canvas = add_edge_burn(canvas, alpha, rng, cfg)
    canvas = add_fibers(canvas, alpha, rng, cfg)
    out = finalize(canvas, alpha, rng, cfg)
    path = os.path.join(OUT_DIR, cid + ".png")
    out.save(path, optimize=True)
    if verbose:
        print("  [%s] %dx%d tear=%.1f em=%s" % (cid, out.width, out.height, tear, cfg["emblem"]))
    return path


# --------------------------------------------------------------------------- #
#  конфигурация афиш
# --------------------------------------------------------------------------- #
DEFAULTS = dict(
    paper_rgb=PARCH, paper_tint=(8, -2, -10), dark=False,
    ink=INK, gold=GOLD, wine=WINE, pale=PALE, cold=COLD, pink=PINK,
    frame_color=GOLD, frame_alpha=215, gold_deep=(168, 133, 74),
    title_font="geo_b", title_track=0.022, title_fill=WINE,
    title_stroke=GOLD, title_stroke_w=1.0, title_ghost=None,
    sub_font="geo_i", sub_fill=(52, 40, 34), sub_size=22, sub_track=1.4,
    small_fill=(44, 34, 28),
    cast_title="ДЕЙСТВУЮЩИЕ ЛИЦА", cast=[], fine=(),
    price="ЦЕНА: ДУШИ", date="", header="КУКОЛЬНЫЙ ТЕАТРЪ",
    stamp=("ТЕАТРЪ", "КОНТРОЛЬ", "№ 1"), stamp_color=None, stamp_r=34,
    stamp_xy=(128, 836), stamp_angle=-8, stamp_alpha=150,
    rect_stamp=None, rect_stamp_xy=(612, 126), rect_stamp_angle=8,
    caption="", tear=1.0,
    main_fade=(0.82, 1.0), fine_fade=(0.52, 0.95),
    main_holes=0.032, fine_holes=0.24,
    folds=[(0.33, "h"), (0.67, "h")], fold_strength=1.0,
    age=dict(water=6, bleach=3, streaks=5, mold=4, foxing=800,
             tape=0.35, nails=4, scratches=12, dust=120),
    bleed_through=3, damp=1.0, desat=0.07, grain=2.3,
    age_tint=(10, -2, -13),
)


def merged(cfg):
    out = dict(DEFAULTS)
    age = dict(DEFAULTS["age"])
    age.update(cfg.get("age", {}))
    out.update(cfg)
    out["age"] = age
    return out


BASE_POSTERS = [
    dict(
        id="kris", emblem="kris",
        title_lines=["АДМИНИСТРАТОР", "КРИСТИАН"],
        subtitle="представление в одном действии",
        act="АКТ ПЕРВЫЙ · ПРЕДСТАВЛЕНИЕ",
        cast=[("СМОТРИТЕЛЬ", "г. Кристиан"), ("ШВЕЙЦАР", "без реплик"),
              ("КУКЛОВОД", "не значится"), ("ПУБЛИКА", "места проданы")],
        fine=["Вход по билетам из кассы напротив.",
              "Администрация за души не отвечает."],
        date="СУББОТА, 13 ОКТЯБРЯ · СЕЗОН 1913/14",
        stamp=("ТЕАТРЪ", "КОНТРОЛЬ", "№ 7"), rect_stamp="№ 013",
        caption="литография № 4 · фойе",
        paper_rgb=(218, 201, 167), title_fill=WINE, title_stroke=GOLD,
        title_stroke_w=1.0, stamp_color=WINE,
        age=dict(water=8, mold=5, foxing=950, nails=5, scratches=14, dust=140),
    ),
    dict(
        id="richter", emblem="richter",
        title_lines=["РИХТЕР,", "ХРАНИТЕЛЬ ТЕАТРА"],
        subtitle="опера в двух действиях · для монокля и смычка",
        act="АКТ ВТОРОЙ · ОПЕРА",
        cast=[("ХРАНИТЕЛЬ", "г. Рихтер"), ("ПЕРВАЯ СКРИПКА", "сорвана"),
              ("МОНОКЛЬ", "разбит"), ("ЗАЛ", "пуст")],
        fine=["Антракт не предусмотрен. Свет не гасят.",
              "Просьба не трогать нити руками."],
        date="ПЯТНИЦА, 1 НОЯБРЯ · СЕЗОН 1914/15",
        stamp=("ТЕАТРЪ", "ОПЕРА", "№ 2"),
        caption="литография № 11 · опера",
        paper_rgb=(212, 194, 161), title_fill=GOLD, title_stroke=INK,
        title_stroke_w=2.2, title_ghost=INK, stamp_color=WINE,
        title_font="const_b", title_track=0.018,
        age=dict(water=7, mold=4, foxing=820, nails=4, scratches=13),
    ),
    dict(
        id="bonnie", emblem="bonnie",
        title_lines=["ОМЕРЗИТЕЛЬНЫЙ", "БОННИ"],
        subtitle="гротеск-буффонада с бубенцами",
        act="АКТ ТРЕТИЙ · ЦИРК НА ВЫЕЗДЕ",
        cast=[("ШУТ", "г. Бонни"), ("БУБЕНЦЫ", "без умолку"),
              ("ЗЕРКАЛО", "треснуло"), ("СМЕХ", "не кончается")],
        fine=["Представление без антракта.",
              "Детям до шестнадцати — не смеяться."],
        date="ВОСКРЕСЕНЬЕ, 3 ДЕКАБРЯ · СЕЗОН 1915/16",
        stamp=("ТЕАТРЪ", "БАЛАГАН", "№ 3"), rect_stamp="ВХОДЪ",
        caption="с натуры · без репетиций",
        paper_rgb=(208, 188, 156), title_fill=WINE, title_stroke=GOLD,
        title_stroke_w=1.4, stamp_color=WINE,
        age=dict(water=9, mold=6, foxing=900, nails=5, scratches=15, tape=0.5),
    ),
    dict(
        id="soulless", emblem="soulless",
        title_lines=["ДЕВЯТЫЙ", "БЕЗДУШНЫЙ"],
        subtitle="фарфоровая драма в пяти явлениях",
        act="АКТ ЧЕТВЁРТЫЙ · ДРАМА",
        cast=[("ДЕВЯТЫЙ", "без имени"), ("МАСКА", "фарфор, трещина"),
              ("НИТИ", "пять, одна порвана"), ("ПУБЛИКА", "не требуется")],
        fine=["Куклы не возвращаются в ящик.",
              "Бездушным вход воспрещён."],
        date="СРЕДА, 9 ФЕВРАЛЯ · СЕЗОН 1916/17",
        stamp=("ТЕАТРЪ", "ДРАМА", "№ 9"),
        caption="литография № 9 · фарфор",
        paper_rgb=(211, 195, 165), title_fill=(50, 38, 30), title_stroke=GOLD,
        title_stroke_w=1.0, stamp_color=(92, 58, 40), title_font="const_b",
        age=dict(water=9, mold=6, foxing=1050, nails=5, scratches=16, bleach=5),
        main_fade=(0.70, 0.98), fine_fade=(0.42, 0.9),
    ),
    dict(
        id="box13", emblem="box13",
        title_lines=["ЛОЖА", "№ 13"],
        subtitle="представление, которого не было",
        act="АКТ ПЯТЫЙ · ТАЙНА",
        cast=[("ЛОЖА", "№ 13, одна"), ("ЗРИТЕЛЬ", "один"),
              ("ЗАНАВЕС", "не поднят"), ("ГЛАЗ", "наблюдает")],
        fine=["Место одно. Билет не предъявлять.",
              "Не оборачивайтесь к сцене."],
        date="СУББОТА, 13 ОКТЯБРЯ · СЕЗОН 1917/18",
        stamp=("ТЕАТРЪ", "КОНТРОЛЬ", "№ 13"), rect_stamp="№ 013",
        caption="один зритель · ложа № 13",
        paper_rgb=(49, 42, 43), paper_tint=(8, 0, 2), dark=True,
        ink=(16, 12, 15), gold=GOLD, wine=(74, 22, 34), pale=(226, 213, 186),
        cold=(128, 140, 150), frame_color=GOLD, frame_alpha=225, gold_deep=(212, 180, 122),
        title_fill=GOLD, title_stroke=INK, title_stroke_w=2.0, title_ghost=INK,
        sub_fill=(196, 178, 140), small_fill=(178, 163, 132),
        price_fill=GOLD, stamp_color=GOLD, stamp_alpha=175,
        header="КУКОЛЬНЫЙ ТЕАТРЪ", cast_title="ДЕЙСТВУЮЩИЕ ЛИЦА",
        age=dict(water=7, mold=3, foxing=520, nails=4, scratches=14, dust=160, bleach=2),
        age_tint=(5, 1, -3), desat=0.06, grain=2.1, damp=1.2,
        main_fade=(0.86, 1.0), fine_fade=(0.55, 0.95),
    ),
    dict(
        id="intermission", emblem="intermission",
        title_lines=["АНТРАКТ"],
        subtitle="между действиями · без конца",
        act="АКТ ШЕСТОЙ · ПАУЗА",
        cast=[("ЧАСЫ", "стоят"), ("СТУЛ", "сломан"),
              ("ЗАЛ", "пуст"), ("ЗВОНОК", "не прозвенит")],
        fine=["Продолжение не последует.",
              "Просьба оставаться на местах."],
        date="ЧЕТВЕРГ, 30 АПРЕЛЯ · СЕЗОН 1918/19",
        stamp=("ТЕАТРЪ", "АНТРАКТ", "№ 6"),
        caption="время остановлено · антракт",
        paper_rgb=(191, 194, 189), paper_tint=(-6, 2, 8), dark=False,
        ink=(36, 44, 52), frame_color=(96, 112, 122), frame_alpha=210,
        title_fill=(34, 44, 52), title_stroke=(150, 165, 175), title_stroke_w=1.0,
        sub_fill=(44, 54, 62), small_fill=(40, 48, 56), title_font="const_b",
        cold=(112, 128, 140), price_fill=(36, 46, 54), stamp_color=(62, 84, 98),
        age_tint=(-5, 2, 9), folds=[(0.33, "h"), (0.67, "h"), (0.5, "v")],
        age=dict(water=10, mold=5, foxing=760, nails=4, scratches=15, dust=140, bleach=3),
        damp=1.3,
    ),
    dict(
        id="workshop", emblem="workshop",
        title_lines=["КУКОЛЬНАЯ", "МАСТЕРСКАЯ"],
        subtitle="где чинят сломанных кукол",
        act="АКТ СЕДЬМОЙ · МАСТЕРСКАЯ",
        cast=[("МАСТЕР", "г. Кукловод"), ("МОЛОТОК", "удар, ещё удар"),
              ("НИТИ", "связаны"), ("ЗАКАЗ", "принят")],
        fine=["Живые не принимаются.",
              "Ремонт души — по предоплате."],
        date="ПОНЕДЕЛЬНИК, 12 МАЯ · СЕЗОН 1919/20",
        stamp=("ТЕАТРЪ", "МАСТЕРСКАЯ", "№ 7"), rect_stamp="ПРИНЯТО",
        caption="мастерская кукол · вход со двора",
        paper_rgb=(206, 181, 137), paper_tint=(10, 2, -14),
        title_fill=INK, title_stroke=GOLD, title_stroke_w=1.0,
        stamp_color=(96, 60, 36),
        age=dict(water=8, mold=6, foxing=900, nails=5, scratches=16, tape=0.45),
    ),
    dict(
        id="shadow", emblem="shadow",
        title_lines=["ТЕНЬ", "ЗА СОФИТАМИ"],
        subtitle="премьера при свечах",
        act="АКТ ВОСЬМОЙ · ПРЕМЬЕРА",
        cast=[("СОФИТ", "один, холодный"), ("ТЕНЬ", "без хозяина"),
              ("СВЕТ", "не гаснет"), ("ЗАЛ", "не видит")],
        fine=["Не смотрите в софиты.",
              "Тень помнит больше, чем вы."],
        date="ПЯТНИЦА, 31 ОКТЯБРЯ · СЕЗОН 1920/21",
        stamp=("ТЕАТРЪ", "СОФИТ", "№ 8"),
        caption="свет и тень · без антракта",
        paper_rgb=(44, 48, 57), paper_tint=(2, 4, 12), dark=True,
        ink=(12, 12, 16), gold=(196, 170, 118), wine=(74, 22, 34),
        pale=(222, 216, 200), cold=(132, 150, 162), pink=PINK,
        frame_color=(170, 158, 132), frame_alpha=220, gold_deep=(196, 178, 140),
        title_font="const_b", title_fill=(206, 186, 146), title_stroke=(20, 24, 30),
        title_stroke_w=2.0, title_ghost=(8, 8, 12),
        sub_fill=(170, 176, 174), small_fill=(156, 156, 148),
        price_fill=(196, 170, 118), stamp_color=(150, 150, 140), stamp_alpha=165,
        age=dict(water=8, mold=3, foxing=480, nails=4, scratches=15, dust=170, bleach=2),
        age_tint=(2, 3, 8), desat=0.06, grain=2.2, damp=1.3,
        main_fade=(0.84, 1.0), fine_fade=(0.52, 0.94),
    ),
    dict(
        id="bow", emblem="bow",
        title_lines=["ПОКЛОН"],
        subtitle="финал сезона · зал не аплодирует",
        act="АКТ ДЕВЯТЫЙ · ФИНАЛ",
        cast=[("РУКИ", "две"), ("ХЛОПКИ", "тишина"),
              ("ЗАЛ", "пуст"), ("ПОКЛОН", "последний")],
        fine=["Аплодисменты не принимаются.",
              "Свет гаснет по окончании."],
        date="ВОСКРЕСЕНЬЕ, 21 ИЮНЯ · СЕЗОН 1921/22",
        stamp=("ТЕАТРЪ", "ФИНАЛ", "№ 9"), rect_stamp="№ 9",
        caption="поклон пустому залу",
        paper_rgb=(215, 196, 161), title_fill=WINE, title_stroke=GOLD,
        title_stroke_w=1.2, stamp_color=WINE,
        age=dict(water=8, mold=5, foxing=880, nails=5, scratches=14),
    ),
    dict(
        id="voice", emblem="voice",
        title_lines=["ГОЛОС", "ИЗ ЗАЛА"],
        subtitle="монолог без актёра · зал отвечает",
        act="АКТ ДЕСЯТЫЙ · ГОЛОС",
        cast=[("РУПОР", "пуст"), ("ГОЛОС", "из зала"),
              ("КРЕСЛА", "не заняты"), ("ОТВЕТ", "не получен")],
        fine=["Слушайте внимательно.",
              "Вас слышат лучше, чем вы думаете."],
        date="ВТОРНИК, 4 АВГУСТА · СЕЗОН 1922/23",
        stamp=("ТЕАТРЪ", "ЗАЛ", "№ 10"), caption="VOICE FROM THE HALL",
        paper_rgb=(207, 200, 185), paper_tint=(2, 1, 2),
        gold=(176, 148, 100), frame_color=(172, 150, 110), frame_alpha=185, gold_deep=(148, 120, 78),
        title_fill=(88, 44, 50), title_stroke=GOLD, title_stroke_w=1.0,
        title_ghost=INK, sub_fill=(64, 60, 54), small_fill=(70, 64, 56),
        price_fill=(86, 52, 54), stamp_color=(120, 92, 68), stamp_alpha=125,
        # почти выцветшая: печать вымыта, крупный заголовок держится
        main_fade=(0.88, 1.0), main_holes=0.025,
        fine_fade=(0.28, 0.72), fine_holes=0.34,
        washes=[(384, 512, 305, 200, 0.55, 34), (384, 750, 300, 90, 0.38, 24)],
        age=dict(water=14, bleach=8, streaks=9, mold=6, foxing=1450,
                 tape=0.3, nails=4, scratches=18, dust=230),
        folds=[(0.31, "h"), (0.66, "h")],
        desat=0.18, damp=1.1, age_tint=(4, -1, -7), grain=2.6,
    ),
]

TORN_VARIANTS = [
    dict(base="kris", extra=dict(
        id="kris_torn", tear=2.45,
        main_fade=(0.66, 0.95), fine_fade=(0.38, 0.85),
        main_holes=0.085, fine_holes=0.32,
        age=dict(water=14, bleach=5, streaks=9, mold=8, foxing=1400,
                 tape=0.8, nails=7, scratches=22, dust=220),
        folds=[(0.3, "h"), (0.62, "h"), (0.47, "v")],
    )),
    dict(base="bonnie", extra=dict(
        id="bonnie_torn", tear=2.55,
        main_fade=(0.64, 0.94), fine_fade=(0.36, 0.84),
        main_holes=0.09, fine_holes=0.33,
        age=dict(water=13, bleach=4, streaks=10, mold=8, foxing=1350,
                 tape=0.6, nails=7, scratches=23, dust=230),
        folds=[(0.34, "h"), (0.69, "h"), (0.52, "v")],
    )),
]

POSTERS = []
for c in BASE_POSTERS:
    POSTERS.append(merged(c))
for v in TORN_VARIANTS:
    base = merged(next(c for c in BASE_POSTERS if c["id"] == v["base"]))
    upd = dict(base)
    upd.update(v["extra"])
    POSTERS.append(merged(upd))


# --------------------------------------------------------------------------- #
#  проверка и превью
# --------------------------------------------------------------------------- #
def verify(paths):
    rows = []
    for p in paths:
        im = Image.open(p)
        im.load()
        arr = np.asarray(im)
        a = arr[..., 3]
        rows.append(dict(
            file=os.path.basename(p),
            mode=im.mode,
            size=list(im.size),
            corners=[int(a[0, 0]), int(a[0, -1]), int(a[-1, 0]), int(a[-1, -1])],
            coverage=round(float((a > 0).mean()), 4),
            opaque=round(float((a > 200).mean()), 4),
            border_transparent=round(float((a[:18, :] == 0).mean()), 3),
            mean_rgb=[round(float(arr[..., i][a > 0].mean()), 1) for i in range(3)],
            bytes=os.path.getsize(p),
        ))
    return rows


def contact_sheet(paths, out_path):
    cols, rows = 4, 3
    cw, ch = 300, 420
    pad = 14
    sheet = Image.new("RGBA", (cols * cw + pad, rows * ch + pad + 40), (24, 22, 22, 255))
    dr = ImageDraw.Draw(sheet)
    try:
        lab = ImageFont.truetype(os.path.join(FONT_DIR, "arial.ttf"), 17)
        lab_b = ImageFont.truetype(os.path.join(FONT_DIR, "arialbd.ttf"), 20)
    except Exception:
        lab = lab_b = ImageFont.load_default()
    dr.text((pad, 8), "Puppeteer of the Abyss — torn theatre posters (staging preview)",
            font=lab_b, fill=(214, 198, 168, 255))
    for i, p in enumerate(paths):
        im = Image.open(p).convert("RGBA")
        im.thumbnail((cw - 2 * pad, ch - 34), Image.LANCZOS)
        cx = pad + (i % cols) * cw + (cw - 2 * pad - im.width) // 2
        cy = 40 + (i // cols) * ch + (ch - 34 - im.height) // 2
        # лёгкая тень
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        sh.putalpha(im.getchannel("A").point(lambda v: int(v * 0.55)))
        sh = sh.filter(ImageFilter.GaussianBlur(6))
        sheet.alpha_composite(sh, (cx + 4, cy + 6))
        sheet.alpha_composite(im, (cx, cy))
        name = os.path.splitext(os.path.basename(p))[0]
        nw = dr.textlength(name, font=lab)
        dr.text((cx + (im.width - nw) / 2, cy + im.height + 4), name,
                font=lab, fill=(196, 182, 160, 255))
    sheet.convert("RGB").save(out_path, optimize=True)
    return out_path


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    os.makedirs(OUT_DIR, exist_ok=True)
    print("Poster generation: %d images -> %s" % (len(POSTERS), OUT_DIR))
    paths = []
    for cfg in POSTERS:
        print("  drawing %s ..." % cfg["id"])
        paths.append(build_poster(cfg, verbose=True))
    print("generated %d files" % len(paths))
    rows = verify(paths)
    ok = True
    print("\n%-18s %-5s %-9s %-8s %-8s %-7s %-s" %
          ("file", "mode", "size", "corners", "cover", "kbytes", "meanRGB"))
    for r in rows:
        good = (r["mode"] == "RGBA" and r["size"] == [W, H]
                and max(r["corners"]) == 0 and 0.70 <= r["coverage"] <= 0.94)
        ok = ok and good
        print("%-18s %-5s %-9s %-8s %-8.3f %-7d %s %s" % (
            r["file"], r["mode"], "x".join(map(str, r["size"])),
            ",".join(map(str, r["corners"])), r["coverage"],
            r["bytes"] // 1024, r["mean_rgb"], "OK" if good else "!!"))
    report = dict(ok=ok, count=len(rows), images=rows, fonts={
        "titles": "Georgia Bold (georgiab.ttf), Constantia Bold (constanb.ttf)",
        "subtitles": "Georgia Italic (georgiai.ttf)",
        "cast/fine": "Georgia Bold + Georgia Italic (georgiab/georgiai)",
        "stamp small caps": "Arial Bold (arialbd.ttf)",
    })
    with open(os.path.join(OUT_DIR, "_verify.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    cs = contact_sheet(paths, os.path.join(OUT_DIR, "_preview_contact_sheet.png"))
    print("\npreview: %s" % cs)
    print("verification:", "ALL OK" if ok else "PROBLEMS FOUND")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

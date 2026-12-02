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

    def tear_hole(cx, cy, r):
        ang = rng.uniform(0, 6.28)
        ca, sa = math.cos(ang), math.sin(ang)
        sx, sy = rng.uniform(0.7, 1.35), rng.uniform(0.7, 1.35)
        ph1, ph2 = rng.uniform(0, 6.28, 2)
        k1, k2 = int(rng.integers(2, 5)), int(rng.integers(5, 9))
        bp = []
        for i in range(40):
            t = 2 * math.pi * i / 40
            rr = r * (1 + 0.20 * math.sin(k1 * t + ph1) + 0.09 * math.sin(k2 * t + ph2))
            px, py = math.cos(t) * rr * sx, math.sin(t) * rr * sy
            bp.append((cx + px * ca - py * sa, cy + px * sa + py * ca))
        md.polygon(bp, fill=0)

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
            cx, cy = rng.uniform(0, w), base * 0.6 - r * 0.55
        elif side == 1:
            cx, cy = w - base * 0.6 + r * 0.55, rng.uniform(0, h)
        elif side == 2:
            cx, cy = rng.uniform(0, w), h - base * 0.6 + r * 0.55
        else:
            cx, cy = base * 0.6 - r * 0.55, rng.uniform(0, h)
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

    # внутренние дыры (центр заголовка/эмблему и нижнюю полосу не трогаем)
    def hole_ok(cx, cy, r):
        if cy < h * 0.445 and 0.06 * w < cx < 0.94 * w:
            return r < 3.5 * ss
        if h * 0.34 < cy < h * 0.70 and 0.18 * w < cx < 0.82 * w:
            return False
        if cy > h * 0.72 and 0.14 * w < cx < 0.86 * w:
            return r < 4.0 * ss
        return True

    n_holes = int(2 + 2 * tear)
    for _ in range(n_holes):
        if tear > 1.6 and rng.random() < 0.5:
            r = rng.uniform(11, 22) * ss
        elif rng.random() < 0.5:
            r = rng.uniform(2.5, 7.5) * ss
        else:
            r = rng.uniform(3, 14) * ss
        cx = cy = None
        for _try in range(40):
            tx = rng.uniform(w * 0.10, w * 0.90)
            ty = rng.uniform(h * 0.14, h * 0.90)
            if hole_ok(tx, ty, r):
                cx, cy = tx, ty
                break
        if cx is None:
            side = int(rng.integers(0, 4))
            if side == 0:
                cx, cy = rng.uniform(0.04, 0.14) * w, rng.uniform(0.2, 0.85) * h
            elif side == 1:
                cx, cy = rng.uniform(0.86, 0.96) * w, rng.uniform(0.2, 0.85) * h
            elif side == 2:
                cx, cy = rng.uniform(0.1, 0.9) * w, rng.uniform(0.10, 0.20) * h
            else:
                cx, cy = rng.uniform(0.1, 0.9) * w, rng.uniform(0.86, 0.90) * h
        tear_hole(cx, cy, r * 0.82)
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
        # большую часть пятен — ближе к краям/углам (так сохнет старая бумага)
        if rng.random() < 0.68:
            side = int(rng.integers(0, 4))
            if side == 0:
                cx, cy = rng.uniform(30, 190), rng.uniform(60, H - 60)
            elif side == 1:
                cx, cy = rng.uniform(W - 190, W - 30), rng.uniform(60, H - 60)
            elif side == 2:
                cx, cy = rng.uniform(60, W - 60), rng.uniform(40, 175)
            else:
                cx, cy = rng.uniform(60, W - 60), rng.uniform(H - 175, H - 40)
        else:
            cx = rng.uniform(70, W - 70)
            cy = rng.uniform(80, H - 80)
        rx = rng.uniform(24, 128)
        ry = rx * rng.uniform(0.45, 1.25)
        sa = (0.55 if under else 1.0) * strength

        def body(dr, pts=blob_pts(cx, cy, rx, ry, rng)):
            dr.polygon(pts, fill=int(210 * sa))

        m = blend_mask(body, blur=rng.uniform(6, 16))
        col = (118, 126, 128) if dark else (134, 108, 72)
        canvas = tint(canvas, col, m, 0.17 * sa)
        # тёмный затёк по краю (tide line)
        pts = blob_pts(cx, cy, rx, ry, rng)
        ring = blend_mask(lambda dr: dr.line(pts + [pts[0]], fill=210,
                                             width=int(rng.uniform(2, 3)), joint="curve"), blur=3.0)
        colr = (84, 88, 88) if dark else (96, 74, 48)
        canvas = tint(canvas, colr, ring, 0.29 * sa)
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
    return tint(canvas, col, m, 0.62)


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
        canvas = tint(canvas, (54, 40, 30) if not dark else (14, 14, 16), m_dark, 0.26 * strength)
        canvas = tint(canvas, (250, 242, 224) if not dark else (130, 134, 138), m_light, 0.20 * strength)
        m_soft = blend_mask(lambda dr: dr.line(path, fill=255, width=10, joint="curve"), blur=8)
        canvas = tint(canvas, (60, 46, 34) if not dark else (12, 12, 14), m_soft, 0.09 * strength)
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
        canvas = tint(canvas, (238, 227, 202), m, 0.075)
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
    pen.rectangle([x0, y0, x1, y1], outline=A(col, alpha), width=2.6)
    # (ниже рамки — чистая полоса под подпись «ПАЛ»)
    pen.rectangle([x0 + 7, y0 + 7, x1 - 7, y1 - 7], outline=A(col, alpha * 0.72), width=1.2)
    # угловые завитки
    r = 27
    ix0, iy0, ix1, iy1 = x0 + 7, y0 + 7, x1 - 7, y1 - 7
    pen.arc([ix0, iy0, ix0 + 2 * r, iy0 + 2 * r], 0, 90, fill=A(col, alpha * 0.92), width=1.8)
    pen.arc([ix1 - 2 * r, iy0, ix1, iy0 + 2 * r], 90, 180, fill=A(col, alpha * 0.92), width=1.8)
    pen.arc([ix1 - 2 * r, iy1 - 2 * r, ix1, iy1], 180, 270, fill=A(col, alpha * 0.92), width=1.8)
    pen.arc([ix0, iy1 - 2 * r, ix0 + 2 * r, iy1], 270, 360, fill=A(col, alpha * 0.92), width=1.8)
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
    base_y = 90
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
        dtext_center(pen, W // 2, 122, act, "geo_i", 12.5, A(ink, 200), 3.0)
    # тонкая линия
    pen.line([(108, 132), (W - 108, 132)], fill=A(rule_col, 135), width=1)
    fleuron(pen, W // 2, 146, 200, cfg["gold"], 190)


def draw_title(pen, cfg, lay, rng):
    key = cfg.get("title_font", "geo_b")
    size = lay["title_size"]
    tr = size * cfg.get("title_track", 0.022)
    fill, stroke = cfg["title_fill"], cfg.get("title_stroke")
    sw = cfg.get("title_stroke_w", 0.0)
    ghost = cfg.get("title_ghost")
    asc = ascent_of(key, size)
    for i, line in enumerate(cfg["title_lines"]):
        bl = 162 + asc + i * lay["line_h"]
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
    """Очень мягкая подложка-виньетка под эмблемой (не должна «сорить»)."""
    layer = Image.new("RGBA", pen.img.size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(layer)
    softened = (color[0], color[1], color[2], int(color[3] * 0.34))
    dr.ellipse([(cx - rx) * K, (cy - ry) * K, (cx + rx) * K, (cy + ry) * K], fill=softened)
    layer = layer.filter(ImageFilter.GaussianBlur(min(blur, 9) * K))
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

    soft_shadow(pen, cx - 4 * s, cy + 6 * s, 275 * s, 172 * s, A((28, 18, 16), 62), blur=16)
    # нити
    for dx in (-126, -50, 46, 122):
        pen.line([(cx + dx * 0.94 * s, y0 + 4), P(dx, -102)], fill=A(ink, 195), width=1.5)
        p = P(dx, -102)
        pen.ellipse([p[0] - 3.6 * s, p[1] - 3.6 * s, p[0] + 3.6 * s, p[1] + 3.6 * s],
                    outline=A(ink, 205), width=1.2)
    # ключ (позади маски)
    ka, kb = P(-186, 150), P(170, -70)
    capsule(pen, ka, kb, 9.5 * s, A(ink, 235), A(gold, 150), 1.4)
    bc = P(176, -76)
    pen.ellipse([bc[0] - 56 * s, bc[1] - 56 * s, bc[0] + 56 * s, bc[1] + 56 * s],
                outline=A(gold, 235), width=15.0 * s)
    pen.ellipse([bc[0] - 40 * s, bc[1] - 40 * s, bc[0] + 40 * s, bc[1] + 40 * s],
                outline=A(ink, 210), width=2.0 * s)
    for ang in range(0, 360, 90):
        a = math.radians(ang)
        bx, by = bc[0] + math.cos(a) * 56 * s, bc[1] + math.sin(a) * 56 * s
        pen.ellipse([bx - 7.5 * s, by - 7.5 * s, bx + 7.5 * s, by + 7.5 * s],
                    fill=A(gold, 225), outline=A(ink, 200), width=1.2 * s)
    L = math.hypot(ka[0] - kb[0], ka[1] - kb[1])
    ux, uy = (ka[0] - kb[0]) / L, (ka[1] - kb[1]) / L
    nx, ny = -uy, ux
    for t in (14, 48, 82):
        bx, by = ka[0] + ux * t * s, ka[1] + uy * t * s
        pen.line([(bx, by), (bx + nx * 30 * s, by + ny * 30 * s)], fill=A(ink, 235), width=13.0 * s)
    # маска смотрителя
    mw, mh = 192 * s, 216 * s
    mcx, mcy = P(-14, 4)
    pts = []
    for i in range(96):
        t = 2 * math.pi * i / 96
        x = math.cos(t) * mw / 2
        y = math.sin(t) * mh / 2
        if y > 0:
            x *= 1.0 - 0.26 * (y / (mh / 2))
        if y < -mh * 0.34:
            y = -mh * 0.40 + (y + mh * 0.34) * 0.5
        pts.append((mcx + x, mcy + y))
    pen.polygon(pts, fill=A(wine, 238), outline=A(ink, 250), width=5.6 * s)
    pts2 = [(mcx + (x - mcx) * 0.90, mcy + (y - mcy) * 0.90) for x, y in pts]
    pen.polygon(pts2, outline=A(gold, 175), width=1.8 * s)
    # глаза
    almond(pen, mcx - 54 * s, mcy - 40 * s, 70 * s, 34 * s, 14,
           A(paper, 255), A(ink, 235), 1.8 * s)
    almond(pen, mcx + 54 * s, mcy - 40 * s, 70 * s, 34 * s, -14,
           A(paper, 255), A(ink, 235), 1.8 * s)
    # нос/рот
    pen.line([(mcx, mcy - 20 * s), (mcx - 5 * s, mcy + 34 * s)], fill=A(ink, 190), width=1.8 * s)
    pen.line([(mcx - 22 * s, mcy + 64 * s), (mcx + 22 * s, mcy + 64 * s)], fill=A(ink, 175), width=1.6 * s)
    # трещинка и золотой орнамент
    crack_line(pen, (mcx + 14 * s, mcy + 72 * s), (mcx + 34 * s, mcy + 100 * s), rng,
               A(ink, 180), 1.4 * s, 5, 4 * s)
    s_ = 9 * s
    pen.polygon([(mcx, mcy - 66 * s - s_), (mcx + s_ * 0.8, mcy - 66 * s),
                 (mcx, mcy - 66 * s + s_), (mcx - s_ * 0.8, mcy - 66 * s)], fill=A(gold, 210))
    pen.arc([mcx - 84 * s, mcy - 6 * s, mcx - 24 * s, mcy + 76 * s], 300, 40,
            fill=A(gold, 155), width=1.8 * s)
    pen.arc([mcx + 24 * s, mcy - 6 * s, mcx + 84 * s, mcy + 76 * s], 140, 240,
            fill=A(gold, 155), width=1.8 * s)


def emblem_richter(pen, cfg, rng, y0, y1):
    ink, gold, cold = cfg["ink"], cfg["gold"], cfg["cold"]
    pale = cfg["pale"]
    cx, cy = W // 2, (y0 + y1) // 2
    s = min(1.04, (y1 - y0) / 300.0)

    def P(x, y):
        return (cx + x * s, cy + y * s)

    soft_shadow(pen, cx, cy + 8 * s, 262 * s, 162 * s, A((28, 18, 16), 55), blur=16)
    # сорванная нота (позади)
    gx, gy = P(198, 116)
    ang = -14.0
    sheet = rot_rect(gx, gy, 128 * s, 86 * s, ang)
    # рваный правый край
    sheet = [sheet[0], sheet[1], (sheet[1][0] + 8 * s, sheet[1][1] + 6 * s),
             (sheet[1][0] + 2 * s, sheet[1][1] + 14 * s), sheet[2],
             (sheet[2][0] - 6 * s, sheet[2][1] + 8 * s), sheet[3]]
    pen.polygon(sheet, fill=A(pale, 225), outline=A(ink, 160), width=1.1 * s)
    # нотный стан
    for i in range(5):
        yy = gy - 22 * s + i * 10 * s
        a = math.radians(ang)
        ca, sa = math.cos(a), math.sin(a)
        x0, x1 = -60 * s, 54 * s
        p0 = (gx + x0 * ca - (yy - gy) * sa, gy + x0 * sa + (yy - gy) * ca)
        p1 = (gx + x1 * ca - (yy - gy) * sa, gy + x1 * sa + (yy - gy) * ca)
        pen.line([p0, p1], fill=A(ink, 135), width=0.8 * s)
    # нота
    nh = P(232, 128)
    pen.ellipse([nh[0] - 10 * s, nh[1] - 7 * s, nh[0] + 10 * s, nh[1] + 7 * s], fill=A(ink, 225))
    pen.line([(nh[0] + 9 * s, nh[1]), (nh[0] + 9 * s, nh[1] - 48 * s)], fill=A(ink, 225), width=2.0 * s)
    pen.line([(nh[0] + 9 * s, nh[1] - 48 * s), (nh[0] + 26 * s, nh[1] - 36 * s)],
             fill=A(ink, 225), width=3.0 * s)
    # смычок (по диагонали)
    a0, b0 = P(-258, 148), P(250, -118)
    L = math.hypot(b0[0] - a0[0], b0[1] - a0[1])
    ux, uy = (b0[0] - a0[0]) / L, (b0[1] - a0[1]) / L
    nx, ny = -uy, ux
    w1, w2 = 7.0 * s, 3.2 * s
    pen.polygon([(a0[0] + nx * w1, a0[1] + ny * w1), (b0[0] + nx * w2, b0[1] + ny * w2),
                 (b0[0] - nx * w2, b0[1] - ny * w2), (a0[0] - nx * w1, a0[1] - ny * w1)],
                fill=A(ink, 230))
    pen.line([(a0[0] + nx * (w1 + 2.2 * s), a0[1] + ny * (w1 + 2.2 * s)),
              (b0[0] + nx * (w2 + 1.4 * s), b0[1] + ny * (w2 + 1.4 * s))],
             fill=A(pale, 130), width=1.0 * s)
    # колодка смычка
    pen.polygon(rot_rect(a0[0] + ux * 14 * s, a0[1] + uy * 14 * s, 22 * s, 34 * s,
                         math.degrees(math.atan2(uy, ux)) + 90), fill=A(ink, 235))
    pen.ellipse([a0[0] - 22 * s, a0[1] - 22 * s, a0[0] + 22 * s, a0[1] + 22 * s],
                outline=A(gold, 160), width=1.6 * s)
    # монокль
    mc = P(-24, -28)
    r = 112 * s
    pen.ellipse([mc[0] - r, mc[1] - r, mc[0] + r, mc[1] + r], fill=A(cold, 34))
    pen.ellipse([mc[0] - r, mc[1] - r, mc[0] + r, mc[1] + r], outline=A(gold, 238), width=9.5 * s)
    pen.ellipse([mc[0] - r + 14 * s, mc[1] - r + 14 * s, mc[0] + r - 14 * s, mc[1] + r - 14 * s],
                outline=A(ink, 185), width=1.6 * s)
    pen.arc([mc[0] - r + 24 * s, mc[1] - r + 24 * s, mc[0] + r - 24 * s, mc[1] + r - 24 * s],
            205, 255, fill=A(pale, 170), width=3.2 * s)
    # дужка и цепочка
    hx, hy = mc[0] + r - 2 * s, mc[1] + 16 * s
    pen.line([(hx, hy), (hx + 20 * s, hy + 10 * s)], fill=A(gold, 210), width=4.0 * s)
    pen.ellipse([hx + 15 * s, hy + 3 * s, hx + 30 * s, hy + 20 * s], outline=A(gold, 210), width=2.2 * s)
    px, py = hx + 26 * s, hy + 28 * s
    for i in range(9):
        px += 15 * s + rng.uniform(-2, 2) * s
        py += (9.0 + i * 1.8) * s
        rr = 6.2 * s
        pen.ellipse([px - rr, py - rr * 1.4, px + rr, py + rr * 1.4],
                    outline=A(gold, 175), width=1.1 * s)


def emblem_bonnie(pen, cfg, rng, y0, y1):
    ink, gold, wine, pink = cfg["ink"], cfg["gold"], cfg["wine"], cfg["pink"]
    bone = (238, 229, 210)
    cx, cy = W // 2, (y0 + y1) // 2
    s = min(1.06, (y1 - y0) / 300.0)

    def P(x, y):
        return (cx + x * s, cy + y * s)

    soft_shadow(pen, cx, cy + 16 * s, 262 * s, 160 * s, A((28, 18, 16), 58), blur=16)
    # фарфоровая физиономия шута
    fc = P(0, 36)
    fw, fh = 240 * s, 208 * s
    face_pts = []
    for i in range(90):
        t = 2 * math.pi * i / 90
        x = math.cos(t) * fw / 2
        y = math.sin(t) * fh / 2
        if y > 0:
            x *= 1.0 - 0.10 * (y / (fh / 2))
        face_pts.append((fc[0] + x, fc[1] + y))
    pen.polygon(face_pts, fill=A(bone, 236), outline=A(ink, 245), width=4.6 * s)
    # глаза
    almond(pen, *P(-56, 24), 62 * s, 28 * s, 15, A(ink, 238))
    almond(pen, *P(54, 24), 62 * s, 28 * s, -15, A(ink, 238))
    # брови
    pen.arc([P(-98, -6)[0], P(-98, -6)[1], P(-18, 48)[0], P(-18, 48)[1]], 200, 340,
            fill=A(wine, 230), width=3.4 * s)
    pen.arc([P(18, -6)[0], P(18, -6)[1], P(98, 48)[0], P(98, 48)[1]], 200, 340,
            fill=A(wine, 230), width=3.4 * s)
    # нос
    pen.polygon([P(0, 32), P(-10, 58), P(10, 58)], fill=A(ink, 225))
    # ухмылка
    gcx, gcy = P(0, 60)
    outer_r, inner_r = 92 * s, 60 * s
    pts = []
    for i in range(31):
        a = math.radians(16 + (148 * i / 30))
        pts.append((gcx + math.cos(a) * outer_r, gcy + math.sin(a) * outer_r))
    for i in range(30, -1, -1):
        a = math.radians(16 + (148 * i / 30))
        pts.append((gcx + math.cos(a) * inner_r, gcy + math.sin(a) * inner_r))
    pen.polygon(pts, fill=A(ink, 234))
    for a_deg in (36, 62, 90, 118, 144):
        a = math.radians(a_deg)
        p0 = (gcx + math.cos(a) * inner_r, gcy + math.sin(a) * inner_r)
        p1 = (gcx + math.cos(a) * outer_r, gcy + math.sin(a) * outer_r)
        pen.line([p0, p1], fill=A(bone, 242), width=3.2 * s)
    # грязно-розовые румяна
    for side in (-1, 1):
        cc = P(side * 94, 56)
        pen.ellipse([cc[0] - 28 * s, cc[1] - 18 * s, cc[0] + 28 * s, cc[1] + 18 * s],
                    fill=A(pink, 62))
    # колпак
    cap = P(0, -60)
    pen.ellipse([cap[0] - 132 * s, cap[1] - 50 * s, cap[0] + 132 * s, cap[1] + 50 * s],
                fill=A(wine, 242), outline=A(ink, 245), width=3.6 * s)
    # зубчатая оборка по низу колпака
    zig = []
    for i in range(15):
        x = -126 + i * (252 / 14)
        zig.append(P(x, -14 if i % 2 == 0 else 2))
    zig.append(P(130, -58))
    zig.append(P(-130, -58))
    pen.polygon(zig, fill=A((34, 18, 24), 240), outline=A(ink, 235), width=2.0 * s)
    # рога с бубенцами
    horns = [((-106, -66), (-188, -84), (-208, -136), (54, -50)),
             ((-10, -78), (14, -126), (2, -156), (-18, -50)),
             ((104, -66), (196, -84), (216, -128), (-62, -50))]
    for ba, ca_, tip, bb in horns:
        p0, p1, p2 = P(*ba), P(*ca_), P(*tip)
        q0 = P(*bb)
        pts = qbez(p0, p1, p2, 26) + list(reversed(qbez(q0, p1, p2, 26)))
        pen.polygon(pts, fill=A(wine, 242), outline=A(ink, 240), width=2.8 * s)
        bell = P(*tip)
        br = 15.0 * s
        pen.ellipse([bell[0] - br, bell[1] - br, bell[0] + br, bell[1] + br],
                    fill=A(gold, 238), outline=A(ink, 230), width=2.0 * s)
        pen.line([(bell[0], bell[1] - br * 0.6), (bell[0], bell[1] + br * 0.55)],
                 fill=A(ink, 180), width=1.3 * s)
        pen.ellipse([bell[0] - 2.6 * s, bell[1] + br * 0.5,
                     bell[0] + 2.6 * s, bell[1] + br * 0.5 + 3.6 * s], fill=A(ink, 215))
        if rng.random() < 0.8:
            pp = P(ba[0] * 0.62 + tip[0] * 0.38, ba[1] * 0.62 + tip[1] * 0.38)
            pen.polygon(rot_rect(pp[0], pp[1], 28 * s, 20 * s, rng.uniform(-32, 32), rng, 1.4),
                        fill=A(pink, 165), outline=A(ink, 140), width=1.0 * s)
    # бубенцы на оборочке
    for x in (-66, 0, 66):
        p = P(x, 6)
        pen.line([p, (p[0], p[1] + 16 * s)], fill=A(ink, 190), width=1.2 * s)
        pen.ellipse([p[0] - 6.5 * s, p[1] + 14 * s, p[0] + 6.5 * s, p[1] + 27 * s],
                    fill=A(gold, 228), outline=A(ink, 205), width=1.1 * s)


def emblem_soulless(pen, cfg, rng, y0, y1):
    ink, gold = cfg["ink"], cfg["gold"]
    pale, bone = cfg["pale"], (237, 228, 209)
    cx, cy = W // 2, (y0 + y1) // 2
    s = min(1.04, (y1 - y0) / 300.0)

    def P(x, y):
        return (cx + x * s, cy + y * s)

    soft_shadow(pen, cx, cy + 12 * s, 262 * s, 160 * s, A((28, 18, 16), 60), blur=16)
    # нити
    for i, dx in enumerate((-104, -54, 0, 54, 104)):
        at = P(dx * 0.88, -122)
        top = (cx + dx * 0.95 * s, y0 + 4)
        if i == 3:  # порванная нить
            mid = ((top[0] + at[0]) / 2, (top[1] + at[1]) / 2)
            pen.line([top, (mid[0], mid[1] - 7 * s)], fill=A(ink, 190), width=1.3)
            pen.line([(mid[0] + 2 * s, mid[1] + 6 * s), at], fill=A(ink, 190), width=1.3)
        else:
            pen.line([top, at], fill=A(ink, 195), width=1.3)
        pen.ellipse([at[0] - 3.2 * s, at[1] - 3.2 * s, at[0] + 3.2 * s, at[1] + 3.2 * s],
                    outline=A(ink, 200), width=1.0)
    # фарфоровая маска
    mcx, mcy = P(0, 4)
    mw, mh = 268 * s, 278 * s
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
    pen.polygon(pts, fill=A(bone, 242), outline=A(ink, 245), width=5.2 * s)
    pts2 = [(mcx + (x - mcx) * 0.92, mcy + (y - mcy) * 0.92) for x, y in pts]
    pen.polygon(pts2, outline=A(gold, 145), width=1.6 * s)
    # пустые глазницы
    almond(pen, mcx - 62 * s, mcy - 46 * s, 68 * s, 40 * s, 14, A(ink, 235), A(ink, 245), 1.4 * s)
    almond(pen, mcx + 62 * s, mcy - 46 * s, 68 * s, 40 * s, -14, A(ink, 235), A(ink, 245), 1.4 * s)
    # нос и рот
    pen.line([(mcx, mcy - 18 * s), (mcx - 3 * s, mcy + 20 * s)], fill=A(ink, 180), width=1.6 * s)
    pen.line([(mcx + 3 * s, mcy + 20 * s), (mcx - 1 * s, mcy + 34 * s)], fill=A(ink, 175), width=1.5 * s)
    pen.line([(mcx - 22 * s, mcy + 66 * s), (mcx + 22 * s, mcy + 66 * s)], fill=A(ink, 170), width=1.6 * s)
    # трещины
    crack_line(pen, P(-10, -126), P(20, 6), rng, A(ink, 205), 2.2 * s, 8, 6 * s)
    crack_line(pen, P(20, 6), P(-14, 126), rng, A(ink, 205), 2.0 * s, 7, 5 * s)
    crack_line(pen, P(20, 6), P(86, 82), rng, A(ink, 195), 1.6 * s, 5, 5 * s)
    crack_line(pen, P(-10, -126), P(-64, -66), rng, A(ink, 185), 1.5 * s, 5, 5 * s)
    # отколотый кусок справа
    sh = [P(86, 58), P(136, 48), P(146, 98), P(106, 124), P(76, 104)]
    pen.polygon([(x + 12 * s, y + 9 * s) for x, y in sh], fill=A(bone, 240), outline=A(ink, 225),
                width=1.8 * s)
    # фарфоровый блик
    pen.arc([mcx - 104 * s, mcy - 124 * s, mcx - 34 * s, mcy + 44 * s], 300, 30,
            fill=A((255, 251, 242), 120), width=2.4 * s)


def emblem_box13(pen, cfg, rng, y0, y1):
    ink, gold = cfg["ink"], cfg["gold"]
    cx, cy = W // 2, (y0 + y1) // 2
    s = min(1.03, (y1 - y0) / 300.0)

    def P(x, y):
        return (cx + x * s, cy + y * s)

    soft_shadow(pen, cx, cy + 4 * s, 275 * s, 160 * s, A((10, 8, 10), 110), blur=16)
    hw, hh = 212 * s, 138 * s
    x0, x1 = cx - hw, cx + hw
    ry0, ry1 = cy - hh, cy + hh
    pen.rectangle([x0 + 9 * s, ry0 + 9 * s, x1 - 9 * s, ry1 - 9 * s], fill=A((20, 15, 18), 242))
    pen.rectangle([x0, ry0, x1, ry1], outline=A(gold, 238), width=3.4)
    pen.rectangle([x0 + 8 * s, ry0 + 8 * s, x1 - 8 * s, ry1 - 8 * s], outline=A(gold, 150), width=1.3)
    for (gx, gy, sx, sy, a0, a1) in [(x0 + 8 * s, ry0 + 8 * s, 1, 1, 0, 90),
                                     (x1 - 8 * s, ry0 + 8 * s, -1, 1, 90, 180),
                                     (x1 - 8 * s, ry1 - 8 * s, -1, -1, 180, 270),
                                     (x0 + 8 * s, ry1 - 8 * s, 1, -1, 270, 360)]:
        r = 30 * s
        pen.arc([min(gx, gx + sx * 2 * r), min(gy, gy + sy * 2 * r),
                 max(gx, gx + sx * 2 * r), max(gy, gy + sy * 2 * r)],
                a0, a1, fill=A(gold, 215), width=2.0)
        pen.ellipse([gx - 3 * s, gy - 3 * s, gx + 3 * s, gy + 3 * s], fill=A(gold, 210))
        d = 22 * s
        dx, dy = gx + sx * d, gy + sy * d
        pen.ellipse([dx - 3.5 * s, dy - 3.5 * s, dx + 3.5 * s, dy + 3.5 * s], fill=A(gold, 200))
    px0, py0, px1, py1 = x0 + 16 * s, ry0 + 16 * s, x1 - 16 * s, ry1 - 16 * s
    gap = 40 * s
    # створки занавеса
    for side in (-1, 1):
        pts = []
        steps = 24
        for i in range(steps + 1):
            t = i / steps
            yy = py0 + (py1 - py0) * t
            xx = cx + side * (gap + 16 * s * math.sin(t * 5.6 + 1.2)
                              + 9 * s * math.sin(t * 1.8 + 0.3) + 6 * s * math.sin(t * 9.0))
            pts.append((xx, yy))
        outer_x = px0 if side < 0 else px1
        pts += [(outer_x, py1), (outer_x, py0)]
        pen.polygon(pts, fill=A((36, 21, 27), 250), outline=A((16, 10, 14), 235), width=1.2)
    # мягкие складки-тени
    def _drape_shading(lp):
        for side in (-1, 1):
            for k in range(4):
                ox = side * (gap + 46 * s + k * 46 * s)
                xx = cx + ox
                if (side < 0 and xx - 20 * s < px0) or (side > 0 and xx + 20 * s > px1):
                    continue
                pts = [(xx - 14 * s, py0), (xx + 14 * s, py0),
                       (xx + 14 * s + side * 18 * s, py1), (xx - 14 * s + side * 18 * s, py1)]
                lp.polygon(pts, fill=A((8, 5, 7), 110))
            for k in range(3):
                ox = side * (gap + 68 * s + k * 46 * s)
                xx = cx + ox
                if (side < 0 and xx - 10 * s < px0) or (side > 0 and xx + 10 * s > px1):
                    continue
                pts = [(xx - 5 * s, py0), (xx + 5 * s, py0),
                       (xx + 5 * s + side * 10 * s, py1), (xx - 5 * s + side * 10 * s, py1)]
                lp.polygon(pts, fill=A((88, 52, 58), 80))
    soft_layer(pen, _drape_shading, blur=5)
    # тонкие блики складок
    for side in (-1, 1):
        for k in range(3):
            ox = side * (gap + 62 * s + k * 46 * s)
            xx = cx + ox
            if (side < 0 and xx < px0 + 8 * s) or (side > 0 and xx > px1 - 8 * s):
                continue
            top = (xx + 5 * s * math.sin(k * 1.6), py0 + 6 * s)
            bot = (xx - 5 * s * math.sin(k * 1.1) + side * 20 * s, py1 - 6 * s)
            ctrl = ((top[0] + bot[0]) / 2 + side * 8 * s, (top[1] + bot[1]) / 2)
            pen.line(qbez(top, ctrl, bot, 16), fill=A(gold, 80), width=1.8 * s)
    # ламбрекен по верху
    for side in (-1, 1):
        p0 = (cx + side * gap, py0 + 1 * s)
        p2 = (px0 if side < 0 else px1, py0 + 16 * s)
        path = qbez(p0, (cx + side * 120 * s, py0 + 46 * s), p2, 20)
        pen.line(path, fill=A(gold, 85), width=2.4 * s)
        pen.line([(p0[0], p0[1]), (p0[0], p0[1] + 8 * s)], fill=A(gold, 120), width=1.4 * s)
    # тёмная щель между створками
    pen.polygon([(cx - gap - 10 * s, py0 + 2 * s), (cx + gap + 10 * s, py0 + 2 * s),
                 (cx + gap - 4 * s, py1 - 2 * s), (cx - gap + 4 * s, py1 - 2 * s)],
                fill=A((8, 6, 8), 250))
    # глаз
    ecx, ecy = P(0, -14)
    almond(pen, ecx, ecy, 132 * s, 70 * s, -5, A(gold, 200), A(gold, 248), 3.2 * s)
    pen.ellipse([ecx - 28 * s, ecy - 28 * s, ecx + 28 * s, ecy + 28 * s],
                fill=A((152, 118, 60), 242), outline=A(ink, 225), width=1.8 * s)
    pen.ellipse([ecx - 11 * s, ecy - 11 * s, ecx + 11 * s, ecy + 11 * s], fill=A((8, 6, 9), 250))
    pen.ellipse([ecx - 7 * s, ecy - 10 * s, ecx + 2 * s, ecy - 1 * s],
                fill=A((246, 238, 218), 205))
    pen.arc([ecx - 70 * s, ecy - 66 * s, ecx + 70 * s, ecy + 48 * s], 198, 342,
            fill=A(gold, 215), width=2.0 * s)
    for k in range(7):
        a = math.radians(200 + k * 6.5)
        p0 = (ecx + math.cos(a) * 62 * s, ecy + math.sin(a) * 62 * s)
        p1 = (ecx + math.cos(a) * 82 * s, ecy + math.sin(a) * 82 * s)
        pen.line([p0, p1], fill=A(gold, 190), width=1.5 * s)
    for _ in range(30):
        x = rng.uniform(px0, px1)
        y = rng.uniform(py0, py1)
        r = rng.uniform(0.6, 1.8) * s
        pen.ellipse([x - r, y - r, x + r, y + r], fill=A(gold, rng.uniform(50, 140)))


def emblem_intermission(pen, cfg, rng, y0, y1):
    ink, gold, cold = cfg["ink"], cfg["gold"], cfg["cold"]
    slate = (36, 44, 52)
    cx, cy = W // 2, (y0 + y1) // 2
    s = min(1.06, (y1 - y0) / 300.0)

    def P(x, y):
        return (cx + x * s, cy + y * s)

    soft_shadow(pen, cx + 10 * s, cy + 10 * s, 268 * s, 160 * s, A((18, 24, 30), 62), blur=16)
    # холодный свет из глубины сцены
    soft_layer(pen, lambda lp: lp.ellipse(
        [P(-255, -140)[0], P(-255, -140)[1], P(265, 152)[0], P(265, 152)[1]],
        fill=A(cold, 26)), blur=18)
    # сломанный стул в профиль (позади часов)
    seat = rot_rect(P(122, 58)[0], P(122, 58)[1], 180 * s, 26 * s, -14, rng, 1.2)
    pen.polygon(seat, fill=A(slate, 238), outline=A(ink, 245), width=2.4 * s)
    for sx_ in (40, 84):
        pen.line([P(sx_, 48), P(sx_ - 28, -76)], fill=A(slate, 240), width=10 * s)
    pen.line([P(8, -78), P(58, -88)], fill=A(slate, 240), width=11 * s)
    pen.line([P(38, 68), P(22, 150)], fill=A(slate, 238), width=11 * s)
    pen.line([P(154, 60), P(182, 142)], fill=A(slate, 238), width=11 * s)
    # сломанная ножка
    pen.line([P(196, 54), P(214, 96)], fill=A(slate, 238), width=10 * s)
    pen.line([P(214, 96), P(206, 112)], fill=A(slate, 230), width=7 * s)
    pen.line([P(214, 96), P(226, 104)], fill=A(slate, 230), width=5 * s)
    for k in range(4):
        y = 52 + k * 4
        pen.line([P(44, y), P(202, y - 8)], fill=A((78, 88, 96), 90), width=1.2)
    # карманные часы
    wc = P(-92, -18)
    r = 110 * s
    pen.ellipse([wc[0] - r, wc[1] - r, wc[0] + r, wc[1] + r], outline=A(gold, 238), width=9.0 * s)
    pen.ellipse([wc[0] - r + 10 * s, wc[1] - r + 10 * s, wc[0] + r - 10 * s, wc[1] + r - 10 * s],
                fill=A(cfg["pale"], 244), outline=A(ink, 205), width=1.8 * s)
    pen.ellipse([wc[0] - r + 10 * s, wc[1] - r + 10 * s, wc[0] + r - 10 * s, wc[1] + r - 10 * s],
                outline=A(cold, 130), width=1.4 * s)
    for i in range(60):
        a = 2 * math.pi * i / 60 - math.pi / 2
        ro = r - 23 * s
        ri = ro - (11 * s if i % 5 == 0 else 5 * s)
        pen.line([(wc[0] + math.cos(a) * ri, wc[1] + math.sin(a) * ri),
                  (wc[0] + math.cos(a) * ro, wc[1] + math.sin(a) * ro)],
                 fill=A(ink, 185 if i % 5 == 0 else 115),
                 width=1.8 * s if i % 5 == 0 else 0.9 * s)
    for i in range(0, 60, 15):
        a = 2 * math.pi * i / 60 - math.pi / 2
        px_, py_ = wc[0] + math.cos(a) * (r - 42 * s), wc[1] + math.sin(a) * (r - 42 * s)
        d = 6.5 * s
        pen.polygon([(px_, py_ - d), (px_ + d, py_), (px_, py_ + d), (px_ - d, py_)],
                    fill=A(ink, 155))
    ah = math.radians(-90 - 30)
    am = math.radians(-90 + 12)
    pen.line([wc, (wc[0] + math.cos(ah) * (r - 62 * s), wc[1] + math.sin(ah) * (r - 62 * s))],
             fill=A(ink, 232), width=4.4 * s)
    pen.line([wc, (wc[0] + math.cos(am) * (r - 38 * s), wc[1] + math.sin(am) * (r - 38 * s))],
             fill=A(ink, 215), width=2.6 * s)
    pen.ellipse([wc[0] - 6 * s, wc[1] - 6 * s, wc[0] + 6 * s, wc[1] + 6 * s],
                fill=A(gold, 240), outline=A(ink, 220), width=1.2 * s)
    crack_line(pen, P(-162, -98), P(-58, 0), rng, A((62, 74, 84), 175), 1.4 * s, 6, 6 * s)
    crack_line(pen, P(-58, 0), P(-106, 46), rng, A((62, 74, 84), 150), 1.0 * s, 4, 5 * s)
    pen.rectangle([wc[0] - 11 * s, wc[1] - r - 15 * s, wc[0] + 11 * s, wc[1] - r + 1 * s],
                  fill=A(gold, 232), outline=A(ink, 210), width=1.4 * s)
    pen.ellipse([wc[0] - 13 * s, wc[1] - r - 32 * s, wc[0] + 13 * s, wc[1] - r - 9 * s],
                outline=A(gold, 222), width=3.0 * s)
    px, py = wc[0] - 14 * s, wc[1] - r - 36 * s
    for i in range(9):
        px -= (19 + i * 1.6) * s
        py += (4 - i * 1.1) * s
        rr = 6.2 * s
        pen.ellipse([px - rr, py - rr * 1.3, px + rr, py + rr * 1.3],
                    outline=A(gold, 180), width=1.4 * s)


def emblem_workshop(pen, cfg, rng, y0, y1):
    ink, gold = cfg["ink"], cfg["gold"]
    ochre = (150, 118, 62)
    cx, cy = W // 2, (y0 + y1) // 2
    s = min(1.04, (y1 - y0) / 300.0)

    def P(x, y):
        return (cx + x * s, cy + y * s)

    soft_shadow(pen, cx, cy + 14 * s, 272 * s, 158 * s, A((28, 18, 16), 55), blur=16)
    # верстак
    pen.line([P(-240, 128), P(240, 131)], fill=A(ink, 165), width=2.6)
    for k in range(5):
        x = -210 + k * 105
        pen.line([P(x, 130), P(x + 34, 146)], fill=A(ink, 105), width=1.1)
    # нити марионетки сверху
    for jp, tx in [(P(-178, -88), -120), (P(-44, -22), 30), (P(118, 52), 180), (P(92, 16), -20)]:
        top_p = (cx + tx * s, y0 + 4)
        pen.line([top_p, jp], fill=A(ink, 175), width=1.3)
        pen.ellipse([jp[0] - 5 * s, jp[1] - 5 * s, jp[0] + 5 * s, jp[1] + 5 * s],
                    outline=A(ink, 195), width=1.1)
    # кукольная рука
    sh = P(-178, -88)
    el = P(-44, -22)
    wr = P(118, 52)
    capsule(pen, sh, el, 19 * s, A(ink, 228), A(ink, 240), 1.2)
    capsule(pen, el, wr, 15 * s, A(ink, 228), A(ink, 240), 1.2)
    for jp in (sh, el, wr):
        pen.ellipse([jp[0] - 20 * s, jp[1] - 20 * s, jp[0] + 20 * s, jp[1] + 20 * s],
                    fill=A(ink, 235), outline=A(gold, 155), width=1.4)
        pen.ellipse([jp[0] - 5.5 * s, jp[1] - 5.5 * s, jp[0] + 5.5 * s, jp[1] + 5.5 * s],
                    fill=A((240, 230, 210), 185))
    palm = P(134, 62)
    pen.ellipse([palm[0] - 27 * s, palm[1] - 22 * s, palm[0] + 29 * s, palm[1] + 24 * s],
                fill=A(ink, 230), outline=A(ink, 240), width=1.2)
    for k in range(4):
        a = math.radians(-64 + k * 20)
        base = (palm[0] + math.cos(a) * 20 * s, palm[1] + math.sin(a) * 20 * s)
        tip = (palm[0] + math.cos(a) * 66 * s, palm[1] + math.sin(a) * 66 * s)
        capsule(pen, base, tip, 7.0 * s, A(ink, 226))
    thumb = (palm[0] + math.cos(math.radians(150)) * 58 * s,
             palm[1] + math.sin(math.radians(150)) * 58 * s)
    capsule(pen, (palm[0] - 16 * s, palm[1] - 4 * s), thumb, 8.0 * s, A(ink, 226))
    # кукольная нога
    hip = P(196, -104)
    kn = P(96, 18)
    an = P(122, 138)
    capsule(pen, hip, kn, 20 * s, A(ink, 225), A(ink, 240), 1.2)
    capsule(pen, kn, an, 16 * s, A(ink, 225), A(ink, 240), 1.2)
    for jp in (hip, kn, an):
        pen.ellipse([jp[0] - 19 * s, jp[1] - 19 * s, jp[0] + 19 * s, jp[1] + 19 * s],
                    fill=A(ink, 232), outline=A(gold, 145), width=1.3)
        pen.ellipse([jp[0] - 4.5 * s, jp[1] - 4.5 * s, jp[0] + 4.5 * s, jp[1] + 4.5 * s],
                    fill=A((235, 224, 202), 175))
    # управляющая крестовина
    bx, by = P(-52, -128)
    pen.line([(bx - 62 * s, by - 12 * s), (bx + 62 * s, by + 12 * s)],
             fill=A(ink, 225), width=8 * s)
    pen.line([(bx - 40 * s, by + 26 * s), (bx + 40 * s, by - 26 * s)],
             fill=A(ink, 225), width=7 * s)
    pen.ellipse([bx - 6 * s, by - 6 * s, bx + 6 * s, by + 6 * s], fill=A(gold, 200))
    # молоток
    ha = P(-238, 152)
    hb = P(-86, 74)
    capsule(pen, ha, hb, 10 * s, A(ink, 235), A(ink, 245), 1.0)
    head = rot_rect(hb[0] + 10 * s, hb[1] - 16 * s, 84 * s, 34 * s, -26, rng, 1.2)
    pen.polygon(head, fill=A(ink, 240), outline=A(ink, 250), width=1.2)
    pen.line([(head[0][0] + 5 * s, head[0][1] + 5 * s), (head[1][0] - 5 * s, head[1][1] + 5 * s)],
             fill=A(gold, 140), width=1.2)
    # стружка
    for _ in range(14):
        x, y = P(rng.uniform(-225, 225), rng.uniform(128, 152))
        a0 = rng.uniform(0, 6.28)
        pen.arc([x - 6 * s, y - 6 * s, x + 6 * s, y + 6 * s],
                math.degrees(a0), math.degrees(a0) + rng.uniform(60, 160),
                fill=A(ochre, 155), width=1.2)


def emblem_shadow(pen, cfg, rng, y0, y1):
    ink, gold, cold = cfg["ink"], cfg["gold"], cfg["cold"]
    cx, cy = W // 2, (y0 + y1) // 2
    s = min(1.06, (y1 - y0) / 300.0)

    def P(x, y):
        return (cx + x * s, cy + y * s)

    # тёмная кулиса
    soft_layer(pen, lambda lp: lp.ellipse(
        [P(-270, -160)[0], P(-270, -160)[1], P(280, 160)[0], P(280, 160)[1]],
        fill=A((13, 15, 21), 135)), blur=18)
    # луч света сверху
    beam = [(cx + 48 * s, y0 + 6), P(-190, 152), P(250, 152)]
    soft_layer(pen, lambda lp: lp.polygon(beam, fill=A(cold, 58)), blur=11)
    pen.polygon(beam, fill=A(cold, 18))
    beam2 = [(cx + 42 * s, y0 + 6), P(-88, 152), P(140, 152)]
    soft_layer(pen, lambda lp: lp.polygon(beam2, fill=A(cold, 44)), blur=8)
    # пыль в луче
    for _ in range(50):
        t = rng.random()
        y = y0 + 8 + t * (y1 - y0 - 12)
        half = 40 + t * 220
        x = rng.uniform(-half + 40, half)
        p = P(x, (y - cy) / s)
        r = rng.uniform(0.6, 1.9) * s
        pen.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r],
                    fill=A((206, 210, 208), rng.uniform(70, 175)))
    # силуэт
    blk = A((14, 12, 16), 250)
    head = P(-28, -52)
    hr = 46 * s
    pen.ellipse([head[0] - hr, head[1] - hr * 1.1, head[0] + hr, head[1] + hr * 1.0], fill=blk)
    # широкополая шляпа
    pen.ellipse([head[0] - 78 * s, head[1] - 74 * s, head[0] + 78 * s, head[1] - 50 * s], fill=blk)
    pen.ellipse([head[0] - 30 * s, head[1] - 104 * s, head[0] + 30 * s, head[1] - 58 * s], fill=blk)
    # плечи и сюртук
    body = [P(-118, -6), P(-92, 4), P(-84, 34), P(-104, 152), P(-42, 144),
            P(-18, 130), P(4, 148), P(38, 138), P(72, 152), P(74, 30),
            P(68, 2), P(100, -8), P(54, 30), P(-66, 30)]
    pen.polygon(body, fill=blk)
    # рука
    capsule(pen, P(70, 26), P(118, 118), 13 * s, blk)
    capsule(pen, P(118, 118), P(136, 152), 9 * s, blk)
    # кайма света по краю силуэта
    pen.arc([head[0] - hr - 4 * s, head[1] - hr * 1.1 - 4 * s,
             head[0] + hr + 4 * s, head[1] + hr + 4 * s], 200, 340,
            fill=A(cold, 130), width=2.0 * s)
    pen.line([P(76, 28), P(80, 150)], fill=A(cold, 90), width=1.6)
    pen.line([P(-104, 36), P(-108, 150)], fill=A(cold, 80), width=1.4)
    # софиты по краям
    for (lx, ly) in [(-232, -150), (196, -158)]:
        p = P(lx, ly)
        pen.ellipse([p[0] - 21 * s, p[1] - 21 * s, p[0] + 21 * s, p[1] + 21 * s],
                    fill=A((28, 30, 34), 235), outline=A(gold, 175), width=1.6)
        for k in range(6):
            a = math.radians(k * 60 + 20)
            pen.line([(p[0] + math.cos(a) * 27 * s, p[1] + math.sin(a) * 27 * s),
                      (p[0] + math.cos(a) * 46 * s, p[1] + math.sin(a) * 46 * s)],
                     fill=A(gold, 115), width=1.2)


def emblem_bow(pen, cfg, rng, y0, y1):
    ink, gold, wine = cfg["ink"], cfg["gold"], cfg["wine"]
    cx, cy = W // 2, (y0 + y1) // 2
    s = min(1.06, (y1 - y0) / 300.0)

    def P(x, y):
        return (cx + x * s, cy + y * s)

    soft_shadow(pen, cx, cy + 14 * s, 270 * s, 158 * s, A((28, 16, 14), 60), blur=16)
    # кулисы по краям
    for side in (-1, 1):
        outer = 248 * side
        pts = [(cx + outer * s, y0 + 4)]
        for i in range(13):
            t = i / 12
            pts.append(P(outer + side * (14 * math.sin(t * 8) + 18), -150 + t * 300))
        pts.append(P(outer + side * 12, 152))
        pts.append(P(outer + side * 66, 152))
        pts.append((cx + (outer + side * 60) * s, y0 + 4))
        pen.polygon(pts, fill=A(wine, 205), outline=A(ink, 190), width=1.2)
        for k in range(4):
            x = outer + side * (12 + k * 14)
            pen.line([P(x, -144), P(x + side * 10, 148)], fill=A(gold, 50), width=1.4)
    # пустой зал: ряды кресел
    for row, (yy, r, step, alpha) in enumerate([(150, 26, 58, 175), (110, 21, 46, 135), (76, 17, 36, 95)]):
        start = -280 + (row % 2) * 18
        x = start
        while x < 280:
            c = P(x, yy)
            pen.arc([c[0] - r * s, c[1] - r * s, c[0] + r * s, c[1] + r * s],
                    180, 360, fill=A(wine, alpha), width=3.0 * s)
            pen.line([(c[0] - r * s, c[1]), (c[0] - r * s, c[1] + 16 * s)], fill=A(wine, alpha), width=2.0)
            pen.line([(c[0] + r * s, c[1]), (c[0] + r * s, c[1] + 16 * s)], fill=A(wine, alpha), width=2.0)
            x += step
    # руки, хлопающие в пустом зале
    for side in (-1, 1):
        wrist = P(side * 44, 82)
        palm_c = P(side * 42, 18)
        ang = math.radians(9 * (1 if side > 0 else -1))
        pw, ph = 74 * s, 98 * s
        pts = []
        for i in range(34):
            t = 2 * math.pi * i / 34
            x = math.cos(t) * pw / 2
            y = math.sin(t) * ph / 2
            if y < -ph * 0.2:
                x *= 0.86
            ca, sa = math.cos(ang), math.sin(ang)
            pts.append((palm_c[0] + x * ca - y * sa, palm_c[1] + x * sa + y * ca))
        pen.polygon(pts, fill=A(ink, 242), outline=A(gold, 175), width=2.0)
        # пальцы
        top_y = palm_c[1] - ph / 2
        for k in range(4):
            fx = palm_c[0] + side * (-27 + k * 18) * s
            base = (fx, top_y + 8 * s)
            tip = (fx - side * rng.uniform(5, 14) * s, top_y - rng.uniform(34, 52) * s)
            capsule(pen, base, tip, 8.0 * s, A(ink, 242), A(gold, 145), 1.3)
        thumb_b = (palm_c[0] + side * 24 * s, palm_c[1] - 8 * s)
        thumb_t = (palm_c[0] + side * 58 * s, palm_c[1] - 42 * s)
        capsule(pen, thumb_b, thumb_t, 9.5 * s, A(ink, 242), A(gold, 145), 1.3)
        # рукав
        cuff = [P(side * 30, 72), P(side * 116, 88), P(side * 110, 122), P(side * 24, 100)]
        pen.polygon(cuff, fill=A(wine, 235), outline=A(ink, 225), width=1.6)
        pen.line([(wrist[0], wrist[1]), (palm_c[0], palm_c[1] + 38 * s)], fill=A(gold, 95), width=1.5)
    # хлопок: линии движения
    for rr in (32, 52, 72):
        pen.arc([P(0, 14)[0] - rr * s, P(0, 14)[1] - rr * s,
                 P(0, 14)[0] + rr * s, P(0, 14)[1] + rr * s],
                rng.uniform(150, 190), rng.uniform(350, 390), fill=A(gold, 100), width=1.5)
    for _ in range(12):
        p = P(rng.uniform(-42, 42), rng.uniform(-16, 52))
        r = rng.uniform(0.8, 2.2) * s
        pen.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=A(gold, rng.uniform(80, 160)))


def emblem_voice(pen, cfg, rng, y0, y1):
    """Пустая сцена, рупор к пустым креслам, туман над рядами."""
    ink, gold, wine, cold = cfg["ink"], cfg["gold"], cfg["wine"], cfg["cold"]
    cx, cy = W // 2, (y0 + y1) // 2
    s = min(1.06, (y1 - y0) / 300.0)

    def P(x, y):
        return (cx + x * s, cy + y * s)

    soft_shadow(pen, cx, cy + 12 * s, 272 * s, 158 * s, A((22, 20, 24), 55), blur=16)
    # задник-занавес с провисшим краем
    drape = [(cx - 270 * s, y0 + 4), (cx + 270 * s, y0 + 4)]
    for i in range(17):
        t = i / 16
        drape.append(P(268 - t * 536, 50 + 16 * math.sin(t * math.pi)))
    pen.polygon(drape, fill=A(wine, 226), outline=A(ink, 205), width=1.8)
    trim = [P(-268 + i * 33.5, 50 + 16 * math.sin((i / 16) * math.pi)) for i in range(17)]
    pen.line(trim, fill=A(gold, 130), width=2.0)
    for k in range(11):
        x = -255 + k * 51
        top = (cx + x * s, y0 + 6)
        bot = P(x + (9 if k % 2 else -9), 48)
        ctrl = ((top[0] + bot[0]) / 2 + 10 * s, (top[1] + bot[1]) / 2)
        pen.line(qbez(top, ctrl, bot, 12), fill=A((36, 16, 24), 145), width=5.4)
    # план сцены
    pen.line([P(-260, 54), P(260, 54)], fill=A(ink, 190), width=2.6)
    # пустые кресла: четыре ряда
    for row, (yy, r, step, alpha) in enumerate([(150, 22, 52, 215), (120, 19, 44, 180),
                                                (94, 16, 36, 145), (72, 13, 29, 110)]):
        x = -272 + (row % 2) * 16
        while x < 272:
            c = P(x, yy)
            pen.arc([c[0] - r * s, c[1] - r * s, c[0] + r * s, c[1] + r * s],
                    180, 360, fill=A(wine, alpha), width=2.8 * s)
            pen.line([(c[0] - r * s, c[1]), (c[0] - r * s, c[1] + 14 * s)],
                     fill=A(wine, alpha), width=1.8)
            pen.line([(c[0] + r * s, c[1]), (c[0] + r * s, c[1] + 14 * s)],
                     fill=A(wine, alpha), width=1.8)
            x += step
    # туман над рядами
    soft_layer(pen, lambda lp: lp.ellipse(
        [P(-290, 30)[0], P(-290, 30)[1], P(290, 160)[0], P(290, 160)[1]],
        fill=A(cold, 44)), blur=15)
    soft_layer(pen, lambda lp: lp.ellipse(
        [P(-240, 70)[0], P(-240, 70)[1], P(240, 138)[0], P(240, 138)[1]],
        fill=A((228, 224, 212), 28)), blur=11)
    # рупор, повёрнутый раструбом к пустым креслам
    mouth = P(-224, -92)
    bell = P(-6, 58)
    L = math.hypot(bell[0] - mouth[0], bell[1] - mouth[1])
    ux, uy = (bell[0] - mouth[0]) / L, (bell[1] - mouth[1]) / L
    nx, ny = -uy, ux
    r_m, r_b = 11 * s, 78 * s
    cone = [(mouth[0] + nx * r_m, mouth[1] + ny * r_m),
            (bell[0] + nx * r_b, bell[1] + ny * r_b),
            (bell[0] - nx * r_b, bell[1] - ny * r_b),
            (mouth[0] - nx * r_m, mouth[1] - ny * r_m)]
    pen.polygon(cone, fill=A(gold, 236), outline=A(ink, 240), width=2.2)
    ring = []
    for i in range(44):
        t = 2 * math.pi * i / 44
        ring.append((bell[0] + nx * r_b * math.cos(t) + ux * 22 * s * math.sin(t),
                     bell[1] + ny * r_b * math.cos(t) + uy * 22 * s * math.sin(t)))
    pen.polygon(ring, fill=A((20, 15, 18), 238), outline=A(gold, 238), width=2.8)
    for t in (0.30, 0.60):
        p = (mouth[0] + (bell[0] - mouth[0]) * t, mouth[1] + (bell[1] - mouth[1]) * t)
        rr = r_m + (r_b - r_m) * t
        pen.line([(p[0] + nx * rr, p[1] + ny * rr), (p[0] - nx * rr, p[1] - ny * rr)],
                 fill=A(ink, 205), width=2.2)
    pen.ellipse([mouth[0] - 8 * s, mouth[1] - 8 * s, mouth[0] + 8 * s, mouth[1] + 8 * s],
                fill=A((22, 16, 18), 232), outline=A(gold, 185), width=1.2)
    # подставка рупора
    pen.line([P(-124, 44), P(-124, 122)], fill=A(ink, 200), width=2.2)
    pen.line([P(-150, 122), P(-96, 122)], fill=A(ink, 205), width=2.6)
    pen.line([P(-124, 44), P(-86, 16)], fill=A(ink, 180), width=1.6)
    # звуковые волны к креслам
    b_ang = math.degrees(math.atan2(uy, ux))
    for rr in (46, 68, 92):
        pen.arc([bell[0] - rr * s, bell[1] - rr * s, bell[0] + rr * s, bell[1] + rr * s],
                b_ang - 52, b_ang + 52, fill=A(gold, 110), width=1.7)
    # туман поверх нижней части сцены
    soft_layer(pen, lambda lp: lp.ellipse(
        [P(-290, 72)[0], P(-290, 72)[1], P(290, 165)[0], P(290, 165)[1]],
        fill=A((216, 214, 204), 20)), blur=13)
    # пылинки
    for _ in range(34):
        p = P(rng.uniform(-250, 250), rng.uniform(-140, 148))
        r = rng.uniform(0.6, 1.7) * s
        pen.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r],
                    fill=A((226, 220, 204), rng.uniform(50, 130)))


EMBLEMS = {
    "kris": emblem_kris, "richter": emblem_richter, "bonnie": emblem_bonnie,
    "soulless": emblem_soulless, "box13": emblem_box13, "intermission": emblem_intermission,
    "workshop": emblem_workshop, "shadow": emblem_shadow, "bow": emblem_bow,
    "voice": emblem_voice,
}


EMBLEM_XSTRETCH = {
    # афиша — плакатная: центральную литографию слегка «растягиваем» по ширине,
    # чтобы она держала плакат, не вылезая за вертикальный лимит
    "kris": 1.26, "richter": 1.14, "bonnie": 1.18, "soulless": 1.16,
    "box13": 1.30, "intermission": 1.25, "workshop": 1.30,
    "shadow": 1.32, "bow": 1.27, "voice": 1.34,
}


# --------------------------------------------------------------------------- #
#  сборка печатного слоя
# --------------------------------------------------------------------------- #
def compute_layout(cfg):
    lines = cfg["title_lines"]
    key = cfg.get("title_font", "geo_b")
    start = cfg.get("title_start", 120 if len(lines) == 1 else 90)
    size = fit_title(lines, key, 560, start, 42, cfg.get("title_track", 0.022))
    line_h = int(round(size * 1.05))
    title_bottom = 162 + len(lines) * line_h
    sub_size = cfg.get("sub_size", 22)
    sub_top = title_bottom + 6
    sub_bl = sub_top + int(round(ascent_of(cfg.get("sub_font", "geo_i"), sub_size)))
    sub_bottom = sub_bl + int(round(descent_of(cfg.get("sub_font", "geo_i"), sub_size))) + 2
    em_top = max(sub_bottom + 10, 352)
    em_bottom = 686
    return dict(title_size=size, line_h=line_h, title_bottom=title_bottom,
                sub_bl=sub_bl, em_top=em_top, em_bottom=em_bottom,
                cap_bl=700, rule_y=714, cast_head_bl=732, rule2_y=822,
                price_bl=846, date_bl=872)


def build_print(cfg, rng, lay=None):
    main2 = Image.new("RGBA", (W * K, H * K), (0, 0, 0, 0))
    fine2 = Image.new("RGBA", (W * K, H * K), (0, 0, 0, 0))
    if lay is None:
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

    # эмблема — на отдельном слое, затем плакатное растяжение по ширине
    em_layer = Image.new("RGBA", (W * K, H * K), (0, 0, 0, 0))
    epen = Pen(em_layer)
    EMBLEMS[cfg["emblem"]](epen, cfg, rng, lay["em_top"], lay["em_bottom"])
    em_layer = epen.img
    st = EMBLEM_XSTRETCH.get(cfg["emblem"], 1.2)
    if abs(st - 1.0) > 0.01:
        nw = int(round(em_layer.width * st))
        wide = em_layer.resize((nw, em_layer.height), Image.BICUBIC)
        x0 = (nw - em_layer.width) // 2
        em_layer = wide.crop((x0, 0, x0 + em_layer.width, em_layer.height))
    pen.composite(em_layer)

    # разделители
    pen.line([(108, lay["rule_y"]), (W - 108, lay["rule_y"])], fill=A(cfg["frame_color"], 135), width=1)
    fleuron(pen, W // 2, lay["rule_y"], 210, cfg["gold"], 160)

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
    rgb = rgb + (luma[..., None] - rgb) * cfg.get("desat", 0.045)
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


def add_emblem_vignette(canvas, cfg, lay):
    """Лёгкая тень-виньетка под центральной литографией (на бумаге, до печати)."""
    dark = cfg.get("dark", False)
    cy = (lay["em_top"] + lay["em_bottom"]) // 2
    m = blend_mask(lambda dr: dr.ellipse(
        [96, lay["em_top"] - 24, W - 96, lay["em_bottom"] + 8], fill=255),
        blur=52)
    col = (150, 126, 92) if not dark else (26, 26, 30)
    return tint(canvas, col, m, 0.13 if not dark else 0.20)


def build_poster(cfg, verbose=False):
    cid = cfg["id"]
    seed = stable_seed(cid)
    rng = np.random.default_rng(seed)
    tear = cfg.get("tear", 1.0)
    alpha = make_paper_mask(seed + 11, tear)
    paper = make_paper_rgb(seed + 22, cfg, rng).convert("RGBA")
    paper.putalpha(alpha)
    canvas = paper
    lay = compute_layout(cfg)
    canvas = add_emblem_vignette(canvas, cfg, lay)

    # лёгкие пятна «насквозь» до печати
    canvas = add_water_stains(canvas, rng, cfg, int(cfg.get("bleed_through", 3)), 0.7, under=True)

    main2, fine2, lay = build_print(cfg, rng, lay)
    # контроль: нижние ~10% листа (полоса под подпись «ПАЛ») не должны содержать печати
    cy0 = CLEAN_ZONE_Y * K
    ink_below = int(np.count_nonzero(np.asarray(main2.getchannel("A"))[cy0:])) + \
                int(np.count_nonzero(np.asarray(fine2.getchannel("A"))[cy0:]))
    if ink_below:
        print("  !! WARNING %s: print inside clean bottom zone (%d px)" % (cid, ink_below))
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
    if (not cfg.get("dark")) and rng.random() < ag.get("tape", 0.35):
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
    stamp_xy=(128, 850), stamp_angle=-8, stamp_alpha=198,
    rect_stamp=None, rect_stamp_xy=(612, 126), rect_stamp_angle=8,
    caption="", tear=1.0,
    main_fade=(0.82, 1.0), fine_fade=(0.52, 0.95),
    main_holes=0.032, fine_holes=0.24,
    folds=[(0.33, "h"), (0.67, "h")], fold_strength=1.0,
    age=dict(water=6, bleach=3, streaks=5, mold=4, foxing=800,
             tape=0.35, nails=4, scratches=12, dust=120),
    bleed_through=2, damp=1.0, desat=0.045, grain=2.4,
    age_tint=(12, -2, -15),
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
        sub_fill=(184, 188, 182), small_fill=(178, 176, 162),
        price_fill=(196, 170, 118), stamp_color=(184, 172, 150), stamp_alpha=200,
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
        gold=(192, 158, 102), frame_color=(176, 152, 110), frame_alpha=190, gold_deep=(158, 128, 84),
        title_fill=(88, 44, 50), title_stroke=GOLD, title_stroke_w=1.0,
        title_ghost=INK, sub_fill=(64, 60, 54), small_fill=(70, 64, 56),
        price_fill=(86, 52, 54), stamp_color=(132, 104, 76), stamp_alpha=155,
        # почти выцветшая: печать вымыта, крупный заголовок держится
        main_fade=(0.92, 1.0), main_holes=0.020,
        fine_fade=(0.26, 0.70), fine_holes=0.34,
        washes=[(384, 512, 305, 200, 0.38, 30), (384, 750, 300, 90, 0.22, 22)],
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
            clean_zone_paper=round(float((a[CLEAN_ZONE_Y:, :] > 0).mean()), 3),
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
    expected = [
        "kris.png", "richter.png", "bonnie.png", "soulless.png", "box13.png",
        "intermission.png", "workshop.png", "shadow.png", "bow.png", "voice.png",
        "kris_torn.png", "bonnie_torn.png",
    ]
    names = [os.path.basename(p) for p in paths]
    missing = [e for e in expected if e not in names]
    extra = [n for n in names if n not in expected]
    print("names:", "OK (all %d ids present)" % len(expected) if not missing and not extra
          else "MISSING=%s EXTRA=%s" % (missing, extra))
    rows = verify(paths)
    ok = not missing
    print("\n%-18s %-5s %-9s %-8s %-8s %-8s %-7s %-s" %
          ("file", "mode", "size", "corners", "cover", "cleanZ", "kbytes", "meanRGB"))
    for r in rows:
        good = (r["mode"] == "RGBA" and r["size"] == [W, H]
                and max(r["corners"]) == 0 and 0.70 <= r["coverage"] <= 0.94
                and r["clean_zone_paper"] >= 0.40)
        ok = ok and good
        print("%-18s %-5s %-9s %-8s %-8.3f %-8.3f %-7d %s %s" % (
            r["file"], r["mode"], "x".join(map(str, r["size"])),
            ",".join(map(str, r["corners"])), r["coverage"],
            r["clean_zone_paper"], r["bytes"] // 1024, r["mean_rgb"],
            "OK" if good else "!!"))
    report = dict(ok=ok, count=len(rows), clean_zone_y=CLEAN_ZONE_Y,
                  expected_files=expected, images=rows, fonts={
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

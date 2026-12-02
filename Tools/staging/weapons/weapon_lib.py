# -*- coding: utf-8 -*-
"""
weapon_lib.py — общий «paint kit» для спрайтов оружия PUPPETEERS OF THE ABYSS.

Стиль повторяет уже отгруженный базовый арт
(`Assets/Game/Resources/Art/player/blade.png`, `baton.png`; исходник —
`Tools/gen_art_characters.py`, функции finish_sprite / add_rim_light / add_ink_outline /
add_scratches / apply_watercolor): рисование в 4x суперсэмплинге, только цвета
`Assets/Game/Scripts/Core/Palette.cs`, тёплый контровой свет справа, чернильная
обводка, нарисованные царапины и бумажное зерно.

Контракт холста (см. docs/03_ART_PIPELINE.md, Assets/Game/Scripts/Core/Art.cs):
  * оружие — пивот `P.Blade = (0.5, 0.0)`: низ-центр PNG = кисть руки,
    рукоять снизу, рабочая часть вверх (как у blade/baton);
  * щит — пивот `P.Center = (0.5, 0.5)`;
  * PPU = 256 (Art.Ppu).

Модуль самодостаточен: не импортирует другие Tools-скрипты и ничего не пишет в Assets.
"""

from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

# ----------------------------------------------------------------------------
# Палитра (Assets/Game/Scripts/Core/Palette.cs)
# ----------------------------------------------------------------------------

SS = 4  # суперсэмплинг


def hx(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


INK = hx("0A0C10")
DEEP = hx("12161F")
SLATE = hx("1C2431")
TEAL = hx("2C4A52")
MOSS = hx("3F5B4E")
WINE = hx("6E2430")
EMBER = hx("C4552E")
AMBER = hx("E0A45C")
CANDLE = hx("FFE3B0")
BONE = hx("D9CDB8")
PORCELAIN = hx("EFE6D6")
GOLD = hx("B08A3E")

PALETTE = {
    "ink": INK,
    "deep": DEEP,
    "slate": SLATE,
    "teal": TEAL,
    "moss": MOSS,
    "wine": WINE,
    "ember": EMBER,
    "amber": AMBER,
    "candle": CANDLE,
    "bone": BONE,
    "porcelain": PORCELAIN,
    "gold": GOLD,
}


# ----------------------------------------------------------------------------
# Мелкая математика / координаты
# ----------------------------------------------------------------------------


def clamp(v: float, a: float = 0.0, b: float = 1.0) -> float:
    return a if v < a else (b if v > b else v)


def mix(a, b, t: float):
    t = clamp(float(t))
    return tuple(int(round(a[i] * (1.0 - t) + b[i] * t)) for i in range(3))


def shade(c, amount: float):
    return mix(c, INK, amount) if amount >= 0 else mix(c, CANDLE, -amount)


def rgba(c, a: int = 255):
    return (int(c[0]), int(c[1]), int(c[2]), int(max(0, min(255, a))))


def P(points, ox: float = 0.0, oy: float = 0.0, s: int = SS):
    """Points in final-sprite coordinates -> supersampled integer points."""
    return [(int(round((x + ox) * s)), int(round((y + oy) * s))) for x, y in points]


def B(cx: float, cy: float, rx: float, ry: float, s: int = SS):
    return [
        int(round((cx - rx) * s)), int(round((cy - ry) * s)),
        int(round((cx + rx) * s)), int(round((cy + ry) * s)),
    ]


def W(v: float, s: int = SS) -> int:
    return max(1, int(round(v * s)))


def ellipse_points(cx, cy, rx, ry, rot=0.0, n=64):
    co, si = math.cos(rot), math.sin(rot)
    pts = []
    for i in range(n):
        a = math.tau * i / n
        x, y = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + x * co - y * si, cy + x * si + y * co))
    return pts


def bezier(p0, p1, p2, p3, n=48):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1.0 - t
        x = u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0]
        y = u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]
        out.append((x, y))
    return out


def catmull_rom(points, closed=False, samples=16, tension=0.5):
    pts = [(float(x), float(y)) for x, y in points]
    if len(pts) < 2:
        return pts
    if closed:
        p = [pts[-1]] + pts + [pts[0], pts[1]]
        segments = len(pts)
    else:
        p = [pts[0]] + pts + [pts[-1]]
        segments = len(pts) - 1
    out = []
    for i in range(segments):
        p0, p1, p2, p3 = p[i], p[i + 1], p[i + 2], p[i + 3]
        for j in range(samples):
            t = j / samples
            t2, t3 = t * t, t * t * t
            m1 = tension * (p2[0] - p0[0]), tension * (p2[1] - p0[1])
            m2 = tension * (p3[0] - p1[0]), tension * (p3[1] - p1[1])
            h00 = 2 * t3 - 3 * t2 + 1
            h10 = t3 - 2 * t2 + t
            h01 = -2 * t3 + 3 * t2
            h11 = t3 - t2
            out.append((h00 * p1[0] + h10 * m1[0] + h01 * p2[0] + h11 * m2[0],
                        h00 * p1[1] + h10 * m1[1] + h01 * p2[1] + h11 * m2[1]))
    if not closed:
        out.append(pts[-1])
    return out


def ribbon(centerline, widths, samples=16):
    """Полигон-лента вокруг сглаженной осевой линии (крюки, струи, ремни)."""
    dense = catmull_rom(centerline, samples=samples)
    if len(widths) == 2:
        wdense = np.linspace(widths[0], widths[1], len(dense)).tolist()
    else:
        wdense = np.interp(np.linspace(0, 1, len(dense)),
                           np.linspace(0, 1, len(widths)), widths).tolist()
    upper, lower = [], []
    n = len(dense)
    for i, (x, y) in enumerate(dense):
        if i == 0:
            nx, ny = dense[1][0] - x, dense[1][1] - y
        elif i == n - 1:
            nx, ny = x - dense[-2][0], y - dense[-2][1]
        else:
            nx, ny = dense[i + 1][0] - dense[i - 1][0], dense[i + 1][1] - dense[i - 1][1]
        ln = math.hypot(nx, ny) or 1.0
        nx, ny = -ny / ln, nx / ln
        w = wdense[i] * 0.5
        upper.append((x + nx * w, y + ny * w))
        lower.append((x - nx * w, y - ny * w))
    return upper + list(reversed(lower))


# ----------------------------------------------------------------------------
# Финишные пассы (1:1 к финальному разрешению; адаптированы из gen_art_characters.py)
# ----------------------------------------------------------------------------


def add_rim_light(img, color=AMBER, strength=165, width=2, side="right", top_bias=0.25):
    alpha = img.getchannel("A")
    k = 3 if width <= 1 else 5 if width <= 2 else 7
    eroded = alpha.filter(ImageFilter.MinFilter(k))
    ring = ImageChops.subtract(alpha, eroded)
    arr = np.asarray(ring, dtype=np.float32) / 255.0
    h, w = arr.shape
    x = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    y = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    if side == "left":
        sw = np.clip((0.92 - x) / 0.85, 0, 1) ** 1.5
    else:
        sw = np.clip((x - 0.08) / 0.85, 0, 1) ** 1.5
    vw = 0.72 + top_bias * (1.0 - y)
    weight = sw * vw
    a = np.clip(arr * weight * strength, 0, 255).astype(np.uint8)
    layer = Image.new("RGBA", img.size, rgba(color, 0))
    layer.putalpha(Image.fromarray(a, "L"))
    return Image.alpha_composite(img, layer)


def add_ink_outline(img, color=INK, thickness=2, alpha=255, soft=0.35):
    a = img.getchannel("A")
    k = max(3, int(thickness) * 2 + 1)
    outline = a.filter(ImageFilter.MaxFilter(k))
    if soft:
        outline = outline.filter(ImageFilter.GaussianBlur(soft))
    if alpha < 255:
        outline = outline.point(lambda v: int(v * alpha / 255))
    layer = Image.new("RGBA", img.size, rgba(color, 0))
    layer.putalpha(outline)
    return Image.alpha_composite(layer, img)


def add_scratches(img, seed, count=18, color=BONE, low=18, high=58,
                  length=(2, 10), thickness=1):
    rng = random.Random(seed)
    alpha = img.getchannel("A")
    bbox = alpha.getbbox()
    if not bbox:
        return img
    x0, y0, x1, y1 = bbox
    w, h = img.size
    layer = Image.new("RGBA", img.size, rgba(color, 0))
    d = ImageDraw.Draw(layer)
    made, tries = 0, 0
    while made < count and tries < count * 16:
        tries += 1
        cx, cy = rng.uniform(x0, x1), rng.uniform(y0, y1)
        ix, iy = int(clamp(cx, 0, w - 1)), int(clamp(cy, 0, h - 1))
        if alpha.getpixel((ix, iy)) < 90:
            continue
        ang = rng.uniform(0, math.tau)
        ll = rng.uniform(*length)
        aa = rng.randint(low, high)
        d.line([(cx, cy), (cx + math.cos(ang) * ll, cy + math.sin(ang) * ll)],
               fill=rgba(color, aa), width=max(1, thickness))
        made += 1
    support = alpha.point(lambda v: 255 if v > 72 else 0)
    la = ImageChops.multiply(layer.getchannel("A"), support)
    layer.putalpha(la)
    return Image.alpha_composite(img, layer)


def add_edge_wear(img, seed, count=14, color=INK, alpha=(40, 120)):
    rng = random.Random(seed)
    a = img.getchannel("A")
    er = a.filter(ImageFilter.MinFilter(5))
    ring = ImageChops.subtract(a, er)
    pts = [(x, y) for y in range(img.height) for x in range(img.width)
           if ring.getpixel((x, y)) > 80]
    if not pts:
        return img
    layer = Image.new("RGBA", img.size, rgba(color, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(count):
        x, y = rng.choice(pts)
        r = rng.choice([0, 0, 1])
        d.ellipse([x - r, y - r, x + r + 1, y + r + 1],
                  fill=rgba(color, rng.randint(*alpha)))
    return Image.alpha_composite(img, layer)


def apply_watercolor(img, seed, grain=0.027, blotch=0.065, speckle=0.0016,
                     edge_jitter=1.4):
    """Живописное зерно; строго внутри существующей альфы."""
    rng = np.random.default_rng(seed)
    arr = np.asarray(img).astype(np.float32).copy()
    h, w = arr.shape[:2]
    a0 = arr[..., 3]
    visible = a0 > 0
    lw, lh = max(2, w // 8), max(2, h // 8)
    low = rng.normal(0, 1, (lh, lw)).astype(np.float32)
    low = (low - low.min()) / (np.ptp(low) + 1e-6)
    low_img = Image.fromarray((low * 255).astype(np.uint8), "L").resize(
        (w, h), Image.Resampling.BILINEAR)
    low_arr = np.asarray(low_img, dtype=np.float32) / 255.0 - 0.5
    fine = rng.normal(0, 1, (h, w)).astype(np.float32)
    fine_img = Image.fromarray(np.clip(128 + fine * 34, 0, 255).astype(np.uint8), "L")
    fine_img = fine_img.filter(ImageFilter.GaussianBlur(0.55))
    fine = (np.asarray(fine_img, dtype=np.float32) - 128.0) / 34.0
    factor = 1.0 + grain * fine + blotch * low_arr * 2.0
    arr[..., :3] = np.clip(arr[..., :3] * factor[..., None], 0, 255)
    mask = rng.random((h, w)) < speckle
    mask &= visible & (a0 > 160)
    arr[..., :3][mask] *= 0.81
    mask2 = (rng.random((h, w)) < speckle * 0.55) & visible & (a0 > 180)
    arr[..., :3][mask2] = np.clip(arr[..., :3][mask2] * 1.09 + 4, 0, 255)
    edge = visible & (a0 < 252)
    if edge_jitter > 0 and np.any(edge):
        n = rng.normal(0, edge_jitter, size=int(edge.sum())).astype(np.float32)
        arr[..., 3][edge] = np.clip(a0[edge] + n, 0, 255)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


# ----------------------------------------------------------------------------
# Полотно: рисуем в 4x, в конце даунсэмплим и прогоняем финишные пассы
# ----------------------------------------------------------------------------


class Paint:
    """Суперсэмплированное полотно с масками и управляемой живописью."""

    def __init__(self, size, seed=1):
        self.wt, self.ht = int(size[0]), int(size[1])
        self.hi_size = (self.wt * SS, self.ht * SS)
        self.seed = int(seed)
        self.im = Image.new("RGBA", self.hi_size, (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    # ---------------- маски ----------------

    def blank(self):
        return Image.new("L", self.hi_size, 0)

    def mask_poly(self, pts, mask=None):
        m = mask if mask is not None else self.blank()
        ImageDraw.Draw(m).polygon(P(pts), fill=255)
        return m

    def mask_rect(self, x0, y0, x1, y1, mask=None, radius=0.0):
        if radius <= 0:
            return self.mask_poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], mask)
        pts = []
        r = min(radius, abs(x1 - x0) / 2, abs(y1 - y0) / 2)
        pts += [(x0 + r, y0), (x1 - r, y0)]
        pts += [p for p in ellipse_points(x1 - r, y0 + r, r, r, 0, 12) if p[1] <= y0 + r + 0.01 and p[0] >= x1 - r - 0.01]
        pts += [(x1, y0 + r), (x1, y1 - r)]
        pts += [p for p in ellipse_points(x1 - r, y1 - r, r, r, 0, 12) if p[0] >= x1 - r - 0.01 and p[1] >= y1 - r - 0.01]
        pts += [(x1 - r, y1), (x0 + r, y1)]
        pts += [p for p in ellipse_points(x0 + r, y1 - r, r, r, 0, 12) if p[0] <= x0 + r + 0.01 and p[1] >= y1 - r - 0.01]
        pts += [(x0, y1 - r), (x0, y0 + r)]
        pts += [p for p in ellipse_points(x0 + r, y0 + r, r, r, 0, 12) if p[0] <= x0 + r + 0.01 and p[1] <= y0 + r + 0.01]
        return self.mask_poly(pts, mask)

    def mask_ellipse(self, cx, cy, rx, ry, rot=0.0, mask=None):
        m = mask if mask is not None else self.blank()
        ImageDraw.Draw(m).polygon(P(ellipse_points(cx, cy, rx, ry, rot)), fill=255)
        return m

    def mask_capsule(self, pts, width, mask=None):
        m = mask if mask is not None else self.blank()
        d = ImageDraw.Draw(m)
        d.line(P(pts), fill=255, width=W(width), joint="curve")
        r = width / 2.0
        for x, y in (pts[0], pts[-1]):
            d.ellipse(B(x, y, r, r), fill=255)
        return m

    def mask_ring(self, cx, cy, rx, ry, width, rot=0.0, mask=None):
        m = mask if mask is not None else self.blank()
        pts = P(ellipse_points(cx, cy, rx, ry, rot))
        ImageDraw.Draw(m).line(pts + [pts[0]], fill=255, width=W(width), joint="curve")
        return m

    def mask_arc(self, cx, cy, rx, ry, a0, a1, width, mask=None):
        m = mask if mask is not None else self.blank()
        box = B(cx, cy, rx, ry)
        ImageDraw.Draw(m).arc(box, a0, a1, fill=255, width=W(width))
        return m

    def mask_ribbon(self, centerline, widths, mask=None):
        return self.mask_poly(ribbon(centerline, widths), mask)

    @staticmethod
    def union(*masks):
        out = masks[0]
        for m in masks[1:]:
            out = ImageChops.lighter(out, m)
        return out

    @staticmethod
    def subtract(a, b):
        return ImageChops.subtract(a, b)

    @staticmethod
    def intersect(a, b):
        return ImageChops.multiply(a, b)

    @staticmethod
    def shift(mask, dx, dy):
        out = Image.new("L", mask.size, 0)
        out.paste(mask, (int(round(dx * SS)), int(round(dy * SS))))
        return out

    # ---------------- живопись ----------------

    def _blit(self, layer):
        self.im = Image.alpha_composite(self.im, layer)
        self.d = ImageDraw.Draw(self.im)

    def paint(self, mask, color, alpha=255, blur=0.0):
        if alpha <= 0:
            return
        m = mask
        if blur > 0:
            m = m.filter(ImageFilter.GaussianBlur(blur * SS))
        if alpha < 255:
            m = m.point(lambda v: int(round(v * alpha / 255.0)))
        layer = Image.new("RGBA", self.hi_size, rgba(color, 0))
        layer.putalpha(m)
        self._blit(layer)

    def hshade(self, mask, stops, alpha=255):
        """Цилиндрическая тень по горизонтали: stops = [(t, color), ...], t in 0..1."""
        m = np.asarray(mask, dtype=np.float32) / 255.0
        if not np.any(m > 0.004):
            return
        h, w = m.shape
        xs = np.arange(w, dtype=np.float32)[None, :]
        valid = m > 0.004
        left = np.where(valid, xs, w + 16.0).min(axis=1)
        right = np.where(valid, xs, -16.0).max(axis=1)
        span = np.maximum(1.0, right - left)[:, None]
        t = np.clip((xs - left[:, None]) / span, 0.0, 1.0)
        t = np.where(valid, t, 0.0)
        ts = [float(s[0]) for s in stops]
        cols = np.stack(
            [np.interp(t, ts, [float(s[1][i]) for s in stops]) for i in range(3)],
            axis=-1)
        arr = np.empty((h, w, 4), dtype=np.uint8)
        arr[..., :3] = np.clip(cols, 0, 255).astype(np.uint8)
        arr[..., 3] = np.clip(m * alpha, 0, 255).astype(np.uint8)
        self._blit(Image.fromarray(arr, "RGBA"))

    def vshade(self, mask, stops, alpha=255):
        """Тень по вертикали (для горизонтальных цилиндров: голова молотка и т.п.)."""
        m = np.asarray(mask, dtype=np.float32) / 255.0
        if not np.any(m > 0.004):
            return
        h, w = m.shape
        ys = np.arange(h, dtype=np.float32)[:, None]
        valid = m > 0.004
        top = np.where(valid, ys, h + 16.0).min(axis=0)
        bot = np.where(valid, ys, -16.0).max(axis=0)
        span = np.maximum(1.0, bot - top)[None, :]
        t = np.clip((ys - top[None, :]) / span, 0.0, 1.0)
        t = np.where(valid, t, 0.0)
        ts = [float(s[0]) for s in stops]
        cols = np.stack(
            [np.interp(t, ts, [float(s[1][i]) for s in stops]) for i in range(3)],
            axis=-1)
        arr = np.empty((h, w, 4), dtype=np.uint8)
        arr[..., :3] = np.clip(cols, 0, 255).astype(np.uint8)
        arr[..., 3] = np.clip(m * alpha, 0, 255).astype(np.uint8)
        self._blit(Image.fromarray(arr, "RGBA"))

    def radial(self, mask, cx, cy, rx, ry, color, alpha=120, power=2.0, inner=0.0):
        """Мягкое пятно света/патины внутри маски."""
        m = np.asarray(mask, dtype=np.float32) / 255.0
        h, w = m.shape
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        d = np.sqrt(((xx - cx * SS) / max(1.0, rx * SS)) ** 2 +
                    ((yy - cy * SS) / max(1.0, ry * SS)) ** 2)
        f = np.clip((1.0 - d) / max(1e-5, 1.0 - inner), 0.0, 1.0)
        a = np.clip(m * (f ** power) * alpha, 0, 255).astype(np.uint8)
        layer = Image.new("RGBA", self.hi_size, rgba(color, 0))
        layer.putalpha(Image.fromarray(a, "L"))
        self._blit(layer)

    def glow(self, cx, cy, rx, ry, color, alpha=120, power=2.0):
        """Свет снаружи силуэта (пламя свечи, блик стекла)."""
        h, w = self.hi_size
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        d = np.sqrt(((xx - cx * SS) / max(1.0, rx * SS)) ** 2 +
                    ((yy - cy * SS) / max(1.0, ry * SS)) ** 2)
        f = np.clip(1.0 - d, 0.0, 1.0) ** power
        a = np.clip(f * alpha, 0, 255).astype(np.uint8)
        layer = Image.new("RGBA", self.hi_size, rgba(color, 0))
        layer.putalpha(Image.fromarray(a, "L"))
        self._blit(layer)

    def inner_rim(self, mask, color, alpha=150, width=1.2, side="right", top_bias=0.2):
        k = max(3, int(round(width * SS)) * 2 + 1)
        er = mask.filter(ImageFilter.MinFilter(k))
        ring = ImageChops.subtract(mask, er)
        arr = np.asarray(ring, dtype=np.float32) / 255.0
        h, w = arr.shape
        x = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
        y = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
        if side == "left":
            sw = np.clip((0.92 - x) / 0.82, 0, 1) ** 1.3
        elif side == "top":
            sw = np.clip((0.92 - y) / 0.82, 0, 1) ** 1.3
        elif side == "bottom":
            sw = np.clip((y - 0.08) / 0.82, 0, 1) ** 1.3
        else:
            sw = np.clip((x - 0.08) / 0.82, 0, 1) ** 1.3
        vw = 0.78 + top_bias * (1.0 - y)
        a = np.clip(arr * sw * vw * alpha, 0, 255).astype(np.uint8)
        layer = Image.new("RGBA", self.hi_size, rgba(color, 0))
        layer.putalpha(Image.fromarray(a, "L"))
        self._blit(layer)

    def line(self, pts, color, width=1.0, alpha=255, joint="curve", caps=True):
        if alpha <= 0:
            return
        self.d.line(P(pts), fill=rgba(color, alpha), width=W(width), joint=joint)
        if caps:
            r = width / 2.0
            for x, y in (pts[0], pts[-1]):
                self.d.ellipse(B(x, y, r, r), fill=rgba(color, alpha))

    def poly(self, pts, color, alpha=255, outline=None, width=0.0):
        self.d.polygon(P(pts), fill=rgba(color, alpha))
        if outline is not None and width > 0:
            self.d.line(P(pts + [pts[0]]), fill=rgba(outline, 255), width=W(width),
                        joint="curve")

    def ellipse(self, cx, cy, rx, ry, color, alpha=255, outline=None, width=0.0, rot=0.0):
        pts = P(ellipse_points(cx, cy, rx, ry, rot))
        self.d.polygon(pts, fill=rgba(color, alpha))
        if outline is not None and width > 0:
            self.d.line(pts + [pts[0]], fill=rgba(outline, 255), width=W(width), joint="curve")

    def ring(self, cx, cy, rx, ry, color, width, alpha=255, rot=0.0):
        self.d.line(P(ellipse_points(cx, cy, rx, ry, rot)) + [P(ellipse_points(cx, cy, rx, ry, rot))[0]],
                    fill=rgba(color, alpha), width=W(width), joint="curve")

    # ---------------- износ ----------------

    def edge_specks(self, mask, seed, count=18, color=INK, alpha=(36, 118), radius=(0.7, 1.8)):
        k = 5
        er = mask.filter(ImageFilter.MinFilter(k))
        ring = ImageChops.subtract(mask, er)
        ring_np = np.asarray(ring)
        ys, xs = np.where(ring_np > 90)
        if len(xs) == 0:
            return
        rng = random.Random(seed)
        layer = Image.new("RGBA", self.hi_size, rgba(color, 0))
        d = ImageDraw.Draw(layer)
        for _ in range(count):
            i = rng.randrange(len(xs))
            x, y = xs[i], ys[i]
            r = rng.uniform(*radius) * SS
            d.ellipse([x - r, y - r, x + r, y + r], fill=rgba(color, rng.randint(*alpha)))
        layer.putalpha(ImageChops.multiply(layer.getchannel("A"), mask))
        self._blit(layer)

    def speckle(self, mask, seed, count=30, color=INK, alpha=(20, 70),
                radius=(0.5, 1.6), blur=0.4):
        ys, xs = np.where(np.asarray(mask) > 140)
        if len(xs) == 0:
            return
        rng = random.Random(seed)
        layer = Image.new("RGBA", self.hi_size, rgba(color, 0))
        d = ImageDraw.Draw(layer)
        for _ in range(count):
            i = rng.randrange(len(xs))
            x, y = xs[i], ys[i]
            r = rng.uniform(*radius) * SS
            d.ellipse([x - r, y - r, x + r, y + r], fill=rgba(color, rng.randint(*alpha)))
        if blur:
            layer = layer.filter(ImageFilter.GaussianBlur(blur * SS))
        layer.putalpha(ImageChops.multiply(layer.getchannel("A"), mask))
        self._blit(layer)

    def scratches_in(self, mask, seed, count=16, color=BONE, alpha=(20, 70),
                    length=(3, 14), width=(0.35, 0.7), angle=None):
        ys, xs = np.where(np.asarray(mask) > 120)
        if len(xs) == 0:
            return
        rng = random.Random(seed)
        layer = Image.new("RGBA", self.hi_size, rgba(color, 0))
        d = ImageDraw.Draw(layer)
        for _ in range(count):
            i = rng.randrange(len(xs))
            x, y = xs[i], ys[i]
            ang = angle if angle is not None else rng.uniform(0, math.tau)
            ll = rng.uniform(*length) * SS
            d.line([(x, y), (x + math.cos(ang) * ll, y + math.sin(ang) * ll)],
                   fill=rgba(color, rng.randint(*alpha)), width=W(rng.uniform(*width)))
        layer.putalpha(ImageChops.multiply(layer.getchannel("A"), mask))
        self._blit(layer)

    def bite(self, mask, seed, count=8, radius=(0.8, 2.2), where=None):
        """Сколоть силуэт по краю: случайные выемки из маски."""
        k = 5
        er = mask.filter(ImageFilter.MinFilter(k))
        ring = np.asarray(ImageChops.subtract(mask, er))
        ys, xs = np.where(ring > 60)
        if len(xs) == 0:
            return mask
        rng = random.Random(seed)
        cut = self.blank()
        d = ImageDraw.Draw(cut)
        for _ in range(count):
            i = rng.randrange(len(xs))
            x, y = xs[i], ys[i]
            if where is not None and not where(x / SS, y / SS):
                continue
            r = rng.uniform(*radius) * SS
            d.ellipse([x - r, y - r, x + r, y + r], fill=255)
        return ImageChops.subtract(mask, cut)

    # ---------------- финал ----------------

    def finish(self, contour=2, rim=True, rim_color=AMBER, rim_strength=140,
               rim_width=2, rim_side="right", scratches=14, edge_wear=12,
               grain=True, outline_alpha=255, grain_strength=1.0):
        img = self.im.resize((self.wt, self.ht), Image.Resampling.LANCZOS)
        if rim:
            img = add_rim_light(img, rim_color, rim_strength, rim_width, rim_side)
        if scratches:
            img = add_scratches(img, self.seed + 7, count=scratches)
        if contour:
            img = add_ink_outline(img, thickness=contour, alpha=outline_alpha, soft=0.35)
        if edge_wear:
            img = add_edge_wear(img, self.seed + 11, count=edge_wear)
        if grain:
            img = apply_watercolor(img, self.seed + 3, grain=0.027 * grain_strength,
                                   blotch=0.065 * grain_strength)
        arr = np.asarray(img).astype(np.uint8).copy()
        arr[..., 3][arr[..., 3] < 6] = 0
        return Image.fromarray(arr, "RGBA")

    def finalize_masks(self, *masks):
        """Пересечение набора масок (чтобы детали не вылезали за силуэт)."""
        out = masks[0]
        for m in masks[1:]:
            out = ImageChops.multiply(out, m)
        return out


# ----------------------------------------------------------------------------
# Валидация контракта
# ----------------------------------------------------------------------------


def measure(img: Image.Image):
    arr = np.asarray(img.convert("RGBA"))
    alpha = arr[..., 3]
    ys, xs = np.where(alpha > 16)
    bbox = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if len(xs) else None
    return {
        "size": [int(img.width), int(img.height)],
        "mode": img.mode,
        "bbox": list(bbox) if bbox else None,
        "coverage16": round(float((alpha > 16).mean()), 4),
        "coverage128": round(float((alpha > 128).mean()), 4),
        "alpha_min": int(alpha.min()),
        "alpha_max": int(alpha.max()),
    }


def validate(img: Image.Image, size, pivot="blade", min_cov=0.05, max_cov=0.70):
    """Проверка контракта PNG: RGBA, точный размер, альфа, доля, пивот на холсте."""
    errors = []
    warnings = []
    if img.mode != "RGBA":
        errors.append(f"mode {img.mode}, expected RGBA")
    if tuple(img.size) != tuple(size):
        errors.append(f"size {img.size}, expected {tuple(size)}")
    m = measure(img)
    a = np.asarray(img)[..., 3]
    if m["coverage128"] < min_cov:
        errors.append(f"opaque {m['coverage128']:.3f} < {min_cov}")
    if m["coverage128"] > max_cov:
        errors.append(f"opaque {m['coverage128']:.3f} > {max_cov}")
    if m["alpha_max"] < 250:
        warnings.append(f"alpha_max={m['alpha_max']} (no fully opaque pixels?)")
    w, h = img.size
    if pivot == "blade":
        cx = w // 2
        window = a[max(0, h - 3):h, max(0, cx - 3):min(w, cx + 4)]
        if int(window.max()) < 64:
            errors.append("pivot not attached: bottom-centre rows are transparent "
                          "(grip must touch the pivot at the bottom edge)")
        # рукоять должна быть по центру, а не сбоку
        if m["bbox"]:
            bx0, _, bx1, _ = m["bbox"]
            if not (bx0 - 2 <= cx <= bx1 + 2):
                errors.append("pivot x outside sprite bbox")
    elif pivot == "center":
        if int(a[h // 2, w // 2]) < 64:
            errors.append("pivot not attached: centre pixel is transparent")
    return {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "metrics": m,
    }

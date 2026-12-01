#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Procedural placeholder art generator for "PUPPETEERS OF THE ABYSS".

Deterministic Pillow/numpy painter. Draws a small, unified set of
ink-and-amber puppet / UI / FX sprites. Everything is generated from scratch.

Run with:
    C:\\Users\\xee\\.dsh\\dsh-runtimes\\dsh-primary-runtime\\dependencies\\python\\python.exe
        Tools\\gen_art_characters.py
"""

from __future__ import annotations

import math
import os
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

# ----------------------------------------------------------------------------
# Paths / deterministic seed
# ----------------------------------------------------------------------------

ROOT = Path(r"E:\PUPPETEERS OF THE ABYSS")
ART_ROOT = ROOT / "Assets" / "Game" / "Resources" / "Art"
TOOLS = ROOT / "Tools"
OUT_DIRS = {
    "player": ART_ROOT / "player",
    "ui": ART_ROOT / "ui",
    "fx": ART_ROOT / "fx",
}
CONTACT_SHEET = TOOLS / "contact_characters.png"

SEED = 20261021
random.seed(SEED)
np.random.seed(SEED)

SS = 4  # high-resolution supersampling factor for hand-drawn shapes

# ----------------------------------------------------------------------------
# Palette. Only these colours (and blends of them) are used.
# ----------------------------------------------------------------------------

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
    "ink": INK, "deep": DEEP, "slate": SLATE, "teal": TEAL, "moss": MOSS,
    "wine": WINE, "ember": EMBER, "amber": AMBER, "candle": CANDLE,
    "bone": BONE, "porcelain": PORCELAIN, "gold": GOLD,
}


def mix(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, float(t)))
    return tuple(int(round(a[i] * (1.0 - t) + b[i] * t)) for i in range(3))


def shade(c: tuple[int, int, int], amount: float) -> tuple[int, int, int]:
    return mix(c, INK, amount) if amount >= 0 else mix(c, CANDLE, -amount)


def RGBA(c: tuple[int, int, int], a: int = 255) -> tuple[int, int, int, int]:
    return (int(c[0]), int(c[1]), int(c[2]), int(max(0, min(255, a))))


def P(points, ox: float = 0.0, oy: float = 0.0, s: int = SS):
    return [(int(round((x + ox) * s)), int(round((y + oy) * s))) for x, y in points]


def B(cx: float, cy: float, rx: float, ry: float, s: int = SS):
    return [int(round((cx - rx) * s)), int(round((cy - ry) * s)),
            int(round((cx + rx) * s)), int(round((cy + ry) * s))]


def W(v: float, s: int = SS) -> int:
    return max(1, int(round(v * s)))


# ----------------------------------------------------------------------------
# Geometry helpers
# ----------------------------------------------------------------------------

def ellipse_points(cx, cy, rx, ry, rot=0.0, n=80):
    co, si = math.cos(rot), math.sin(rot)
    pts = []
    for i in range(n):
        a = math.tau * i / n
        x, y = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + x * co - y * si, cy + x * si + y * co))
    return pts


def catmull_rom(points, closed=False, samples=18, tension=0.5):
    """Smooth an ordered list of control points. Returns a dense polyline."""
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
            # standard Catmull-Rom basis, tension-adjusted
            m1 = tension * (p2[0] - p0[0]), tension * (p2[1] - p0[1])
            m2 = tension * (p3[0] - p1[0]), tension * (p3[1] - p1[1])
            h00 = 2 * t3 - 3 * t2 + 1
            h10 = t3 - 2 * t2 + t
            h01 = -2 * t3 + 3 * t2
            h11 = t3 - t2
            x = h00 * p1[0] + h10 * m1[0] + h01 * p2[0] + h11 * m2[0]
            y = h00 * p1[1] + h10 * m1[1] + h01 * p2[1] + h11 * m2[1]
            out.append((x, y))
    if not closed:
        out.append(pts[-1])
    return out


def catmull_path(points, samples=22):
    return catmull_rom(points, closed=False, samples=samples)


def ribbon_polygon(centerline, widths, samples=22, edge_jitter=0.0, rng=None):
    """Build an open ribbon around a smooth centreline with a width profile."""
    dense = catmull_path(centerline, samples=samples)
    if len(widths) == 2:
        wdense = np.linspace(widths[0], widths[1], len(dense)).tolist()
    else:
        # width profile is supplied at control points; interpolate over dense
        wdense = np.interp(np.linspace(0, 1, len(dense)),
                           np.linspace(0, 1, len(widths)), widths).tolist()
    upper, lower = [], []
    n = len(dense)
    for i, (x, y) in enumerate(dense):
        if i == 0:
            dx, dy = dense[1][0] - x, dense[1][1] - y
        elif i == n - 1:
            dx, dy = x - dense[-2][0], y - dense[-2][1]
        else:
            dx, dy = dense[i + 1][0] - dense[i - 1][0], dense[i + 1][1] - dense[i - 1][1]
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length, dx / length
        w = wdense[i]
        j1 = j2 = 0.0
        if edge_jitter and rng is not None:
            j1 = rng.uniform(-edge_jitter, edge_jitter)
            j2 = rng.uniform(-edge_jitter, edge_jitter)
        upper.append((x + nx * (w + j1), y + ny * (w + j1)))
        lower.append((x - nx * (w + j2), y - ny * (w + j2)))
    return upper + list(reversed(lower))


def polygon_mask(size, points, fill=255, value=255):
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    d.polygon(P(points), fill=value)
    return m


def union_masks(size, draws):
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    for pts in draws:
        d.polygon(P(pts), fill=255)
    return m


def blur_mask(mask, pixels, s=1):
    return mask.filter(ImageFilter.GaussianBlur(max(0.01, pixels * s)))


def intersect_mask(mask, other):
    return ImageChops.multiply(mask, other)


def paint_mask(img, mask, color, opacity=1.0):
    if opacity <= 0:
        return img
    if opacity < 1.0:
        mask = mask.point(lambda v: int(round(v * opacity)))
    layer = Image.new("RGBA", img.size, RGBA(color, 0))
    layer.putalpha(mask)
    return Image.alpha_composite(img, layer)


def gradient_mask(img, mask, c1, c2, direction="h", opacity=1.0, gamma=1.0):
    w, h = img.size
    arr = np.empty((h, w, 4), dtype=np.uint8)
    if direction == "h":
        t = np.linspace(0, 1, w, dtype=np.float32)[None, :]
        t = np.repeat(t, h, axis=0)
    elif direction == "v":
        t = np.linspace(0, 1, h, dtype=np.float32)[:, None]
        t = np.repeat(t, w, axis=1)
    else:  # diagonal
        yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
        xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
        t = (xx * 0.6 + yy * 0.4).astype(np.float32)
    if gamma != 1.0:
        t = np.power(np.clip(t, 0, 1), gamma)
    col = np.asarray(c1, dtype=np.float32)[None, None, :] * (1 - t[..., None]) + \
          np.asarray(c2, dtype=np.float32)[None, None, :] * t[..., None]
    arr[..., :3] = np.clip(col, 0, 255).astype(np.uint8)
    a = np.asarray(mask, dtype=np.float32) * float(opacity)
    arr[..., 3] = np.clip(a, 0, 255).astype(np.uint8)
    layer = Image.fromarray(arr, "RGBA")
    return Image.alpha_composite(img, layer)


def radial_glow_layer(size, cx, cy, rx, ry, color, max_alpha=255,
                      power=2.0, inner_hold=0.0):
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx - cx) / max(1.0, rx)) ** 2 + ((yy - cy) / max(1.0, ry)) ** 2)
    if inner_hold > 0:
        f = np.clip((1.0 - r) / max(1e-5, 1.0 - inner_hold), 0, 1)
    else:
        f = np.clip(1.0 - r, 0, 1)
    a = (np.power(f, power) * max_alpha).astype(np.uint8)
    arr = np.empty((h, w, 4), dtype=np.uint8)
    arr[..., :3] = color
    arr[..., 3] = a
    return Image.fromarray(arr, "RGBA")


def add_glow(img, cx, cy, rx, ry, color, max_alpha=90, power=2.0, inner_hold=0.0):
    layer = radial_glow_layer(img.size, cx, cy, rx, ry, color, max_alpha, power, inner_hold)
    return Image.alpha_composite(img, layer)


# ----------------------------------------------------------------------------
# Post-processing (operates at final sprite resolution)
# ----------------------------------------------------------------------------

def _np_alpha(img):
    return np.asarray(img)[..., 3]


def add_rim_light(img, color=AMBER, strength=165, width=2, side="right", top_bias=0.25):
    alpha = img.getchannel("A")
    k = 3 if width <= 1 else 5 if width <= 2 else 7
    eroded = alpha.filter(ImageFilter.MinFilter(k))
    ring = ImageChops.subtract(alpha, eroded)
    if width > 2:
        ring = ImageChops.lighter(ring, alpha.filter(ImageFilter.MinFilter(k + 2))
                                  .point(lambda v: 0))  # keep API stable / no-op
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
    layer = Image.new("RGBA", img.size, RGBA(color, 0))
    layer.putalpha(Image.fromarray(a, "L"))
    return Image.alpha_composite(img, layer)


def add_ink_outline(img, color=INK, thickness=3, alpha=255, soft=0.35):
    a = img.getchannel("A")
    k = max(3, int(thickness) * 2 + 1)
    outline = a.filter(ImageFilter.MaxFilter(k))
    if soft:
        outline = outline.filter(ImageFilter.GaussianBlur(soft))
    if alpha < 255:
        outline = outline.point(lambda v: int(v * alpha / 255))
    layer = Image.new("RGBA", img.size, RGBA(color, 0))
    layer.putalpha(outline)
    return Image.alpha_composite(layer, img)


def add_scratches(img, seed, count=18, color=BONE, low=18, high=58,
                  length=(2, 11), thickness=1, bias=None):
    """Fine painted wear, clipped to the sprite's alpha."""
    rng = random.Random(seed)
    alpha = img.getchannel("A")
    bbox = alpha.getbbox()
    if not bbox:
        return img
    x0, y0, x1, y1 = bbox
    w, h = img.size
    layer = Image.new("RGBA", img.size, RGBA(color, 0))
    d = ImageDraw.Draw(layer)
    tries = 0
    made = 0
    while made < count and tries < count * 14:
        tries += 1
        if bias:
            cx = (x0 + x1) / 2 + rng.uniform(-1, 1) * (x1 - x0) * 0.34
            cy = (y0 + y1) / 2 + rng.uniform(-1, 1) * (y1 - y0) * 0.34
        else:
            cx = rng.uniform(x0, x1)
            cy = rng.uniform(y0, y1)
        if alpha.getpixel((int(cx), int(cy))) < 90:
            continue
        ang = rng.uniform(0, math.tau)
        ll = rng.uniform(*length)
        dx, dy = math.cos(ang) * ll, math.sin(ang) * ll
        aa = rng.randint(low, high)
        d.line([(cx, cy), (cx + dx, cy + dy)], fill=RGBA(color, aa), width=max(1, thickness))
        made += 1
    support = alpha.point(lambda v: 255 if v > 72 else 0)
    la = ImageChops.multiply(layer.getchannel("A"), support)
    layer.putalpha(la)
    return Image.alpha_composite(img, layer)


def add_edge_wear(img, seed, count=16, color=INK, alpha=(40, 120)):
    rng = random.Random(seed)
    a = img.getchannel("A")
    er = a.filter(ImageFilter.MinFilter(5))
    ring = ImageChops.subtract(a, er)
    pts = [(x, y) for y in range(img.height) for x in range(img.width)
           if ring.getpixel((x, y)) > 80]
    if not pts:
        return img
    layer = Image.new("RGBA", img.size, RGBA(color, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(count):
        x, y = rng.choice(pts)
        aa = rng.randint(*alpha)
        r = rng.choice([0, 0, 1])
        d.ellipse([x - r, y - r, x + r + 1, y + r + 1], fill=RGBA(color, aa))
    return Image.alpha_composite(img, layer)


def apply_watercolor(img, seed, grain=0.027, blotch=0.072, speckle=0.0017,
                     edge_jitter=1.8):
    """Paint-like grain, staying strictly inside existing alpha."""
    rng = np.random.default_rng(seed)
    arr = np.asarray(img).astype(np.float32).copy()
    h, w = arr.shape[:2]
    a0 = arr[..., 3]
    visible = a0 > 0
    lw, lh = max(2, w // 8), max(2, h // 8)
    low = rng.normal(0, 1, (lh, lw)).astype(np.float32)
    low = (low - low.min()) / (np.ptp(low) + 1e-6)
    low_img = Image.fromarray((low * 255).astype(np.uint8), "L").resize((w, h), Image.Resampling.BILINEAR)
    low_arr = np.asarray(low_img, dtype=np.float32) / 255.0 - 0.5
    fine = rng.normal(0, 1, (h, w)).astype(np.float32)
    # Soften the finest grain by one pixel; the eye should read paper tooth,
    # not television static.
    fine_img = Image.fromarray(np.clip(128 + fine * 34, 0, 255).astype(np.uint8), "L")
    fine_img = fine_img.filter(ImageFilter.GaussianBlur(0.55))
    fine = (np.asarray(fine_img, dtype=np.float32) - 128.0) / 34.0
    factor = 1.0 + grain * fine + blotch * low_arr * 2.0
    arr[..., :3] = np.clip(arr[..., :3] * factor[..., None], 0, 255)
    # Some slightly darker pigment pools / lighter dry-brush flecks.
    mask = rng.random((h, w)) < speckle
    mask &= visible & (a0 > 160)
    arr[..., :3][mask] *= 0.81
    mask2 = (rng.random((h, w)) < speckle * 0.55) & visible & (a0 > 180)
    arr[..., :3][mask2] = np.clip(arr[..., :3][mask2] * 1.09 + 4, 0, 255)
    # Ragged, watercolour-ish alpha only on antialiased edge pixels.
    edge = visible & (a0 < 252)
    if edge_jitter > 0 and np.any(edge):
        n = rng.normal(0, edge_jitter, size=int(edge.sum())).astype(np.float32)
        arr[..., 3][edge] = np.clip(a0[edge] + n, 0, 255)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def finish_sprite(img_hi, size, seed, contour=3, rim=True, rim_strength=155,
                  scratches=18, grain_seed=None, outline_alpha=255,
                  draw_rim_after=False):
    w, h = size
    img = img_hi.resize((w, h), Image.Resampling.LANCZOS).convert("RGBA")
    if rim and not draw_rim_after:
        img = add_rim_light(img, strength=rim_strength, width=2, side="right")
    if scratches:
        img = add_scratches(img, (grain_seed or seed) + 7, count=scratches,
                            color=mix(BONE, CANDLE, 0.12), low=12, high=40,
                            length=(2, 9))
    if contour:
        img = add_ink_outline(img, thickness=contour, alpha=outline_alpha, soft=0.3)
    if rim and draw_rim_after:
        img = add_rim_light(img, strength=rim_strength, width=2, side="right")
    img = apply_watercolor(img, grain_seed if grain_seed is not None else seed)
    return img


# ----------------------------------------------------------------------------
# Shared material / decorative helpers (high-res target-space coords)
# ----------------------------------------------------------------------------

def paint_porcelain_ball(img, cx, cy, r, seed, rings=True, light=0.72):
    """A pale segmented-doll joint ball, with shading and a crack."""
    m = Image.new("L", img.size, 0)
    md = ImageDraw.Draw(m)
    md.ellipse(B(cx, cy, r, r), fill=255)
    base = mix(BONE, SLATE, 0.28)
    out = paint_mask(img, m, base)
    grad = gradient_mask(out, m, mix(SLATE, BONE, 0.42), mix(PORCELAIN, CANDLE, 0.12),
                         "h", opacity=0.82)
    # local radial shading: cool lower-left, amber upper-right
    out = add_glow(grad, (cx - r * 0.35) * SS, (cy + r * 0.45) * SS, r * 1.1 * SS,
                   r * 0.9 * SS, mix(SLATE, TEAL, 0.25), 98, power=1.8)
    out = add_glow(out, (cx + r * 0.30) * SS, (cy - r * 0.38) * SS, r * 0.95 * SS,
                   r * 0.8 * SS, mix(CANDLE, PORCELAIN, 0.2), 86, power=2.2)
    d = ImageDraw.Draw(out)
    if rings:
        # socket ring / metal collar
        d.arc(B(cx, cy, r * 1.04, r * 1.04), 195, 350,
              fill=RGBA(mix(TEAL, BONE, 0.38), 190), width=W(1.1))
    # a hairline crack
    if r > 8:
        cx0 = cx - r * 0.2
        pts = [(cx0, cy - r * 0.82), (cx0 + r * 0.14, cy - r * 0.45),
               (cx0 - r * 0.08, cy - r * 0.13), (cx0 + r * 0.22, cy + r * 0.2),
               (cx0 + r * 0.03, cy + r * 0.44)]
        d.line(P(pts), fill=RGBA(INK, 190), width=W(1.05), joint="curve")
        d.line(P([(x + 0.8, y + 0.4) for x, y in pts[:-1]]),
               fill=RGBA(mix(PORCELAIN, CANDLE, 0.5), 90), width=W(0.45), joint="curve")
    # chip glint
    d.arc(B(cx + r * 0.15, cy - r * 0.2, r * 0.52, r * 0.48), 200, 305,
          fill=RGBA(CANDLE, 95), width=W(0.8))
    return out


def draw_stitches(d, points, color, width=0.8, dash=3.2, gap=3.0, alpha=150,
                  jitter=0.25):
    """Dashed seam following a dense polyline."""
    if len(points) < 2:
        return
    acc = 0.0
    drawing = True
    for (x1, y1), (x2, y2) in zip(points[:-1], points[1:]):
        seg = math.hypot(x2 - x1, y2 - y1)
        if seg < 1e-4:
            continue
        t = 0.0
        while t < seg:
            target = dash if drawing else gap
            step = min(target - acc, seg - t)
            if drawing:
                u1, u2 = t / seg, (t + step) / seg
                a = (x1 + (x2 - x1) * u1, y1 + (y2 - y1) * u1)
                b = (x1 + (x2 - x1) * u2, y1 + (y2 - y1) * u2)
                d.line([(a[0] * SS, a[1] * SS), (b[0] * SS, b[1] * SS)],
                       fill=RGBA(color, alpha), width=W(width))
            acc += step
            t += step
            if acc >= target - 1e-4:
                acc = 0.0
                drawing = not drawing


def draw_crack(d, points, dark=INK, highlight=mix(PORCELAIN, CANDLE, 0.5),
               width=1.8, alpha=225, hl_alpha=105, scale=1.0):
    pts = [(x * scale, y * scale) for x, y in points]
    d.line(P(pts), fill=RGBA(dark, alpha), width=W(width), joint="curve")
    if highlight:
        hp = [(x + 0.75 * scale, y + 0.55 * scale) for x, y in pts]
        d.line(P(hp), fill=RGBA(highlight, hl_alpha), width=W(max(0.45, width * 0.34)),
               joint="curve")
        # little branch highlights
        if len(pts) >= 4:
            mid = pts[len(pts) // 2]
            d.line(P([mid, (mid[0] + 2.2 * scale, mid[1] - 1.5 * scale)]),
                   fill=RGBA(dark, int(alpha * 0.7)), width=W(max(0.5, width * 0.5)))


def add_frayed_thread(img, points, color=BONE, width=1.0, alpha=130, seed=1):
    d = ImageDraw.Draw(img)
    rng = random.Random(seed)
    d.line(P(points), fill=RGBA(color, alpha), width=W(width), joint="curve")
    end = points[-1]
    for i in range(3):
        a = rng.uniform(-0.8, 0.8)
        l = rng.uniform(1.8, 5.0)
        d.line(P([end, (end[0] + math.cos(a) * l, end[1] + math.sin(a) * l)]),
               fill=RGBA(color, int(alpha * 0.7)), width=W(0.6))
    return img


# ----------------------------------------------------------------------------
# PLAYER: head
# ----------------------------------------------------------------------------

def make_head() -> Image.Image:
    Wt, Ht = 160, 160
    hi = Image.new("RGBA", (Wt * SS, Ht * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(hi)
    seed = SEED + 101
    rng = random.Random(seed)

    # ---- neck, collar and the joint that sits on the pivot -----------------
    neck_pts = [(66, 128), (75, 122), (87, 122), (96, 129), (95, 151),
                (99, 160), (60, 160), (65, 151)]
    d.polygon(P(neck_pts), fill=RGBA(mix(SLATE, INK, 0.45)))
    # collar / torn lace (behind chin)
    collar = [(55, 132), (66, 123), (80, 136), (93, 122), (106, 132),
              (100, 146), (89, 139), (80, 148), (70, 139), (59, 148)]
    d.polygon(P(collar), fill=RGBA(mix(WINE, INK, 0.55)))
    collar_hi = [(58, 136), (69, 129), (80, 140), (92, 128), (103, 136)]
    d.line(P(collar_hi), fill=RGBA(mix(GOLD, WINE, 0.35), 125), width=W(1.1))
    # neck wrap
    for yy in (138, 145):
        d.line(P([(66, yy), (79, yy + 2), (94, yy)]),
               fill=RGBA(mix(BONE, SLATE, 0.45), 95), width=W(0.8))
    # metal attachment pin / socket, exactly anchored at bottom-centre pivot
    d.line(P([(80, 148), (80, 160)]), fill=RGBA(mix(GOLD, AMBER, 0.35), 235), width=W(2.4))
    d.ellipse(B(80, 159.3, 5.2, 3.0), fill=RGBA(mix(GOLD, INK, 0.25)))
    d.ellipse(B(80, 157.5, 8.5, 5.0), outline=RGBA(mix(AMBER, INK, 0.35), 190), width=W(1.1))
    # ball joint
    hi = paint_porcelain_ball(hi, 80, 149, 10.5, seed, rings=True)
    d = ImageDraw.Draw(hi)
    d.arc(B(80, 149, 9.2, 8.5), 20, 155, fill=RGBA(mix(AMBER, CANDLE, 0.2), 180), width=W(1.2))

    # ---- skull silhouette --------------------------------------------------
    skull = [(78, 15), (94, 17), (111, 24), (123, 39), (130, 59),
             (131, 78), (127, 98), (119, 114), (108, 128), (96, 137),
             (82, 141), (68, 136), (56, 127), (45, 113), (35, 98),
             (29, 81), (29, 61), (35, 42), (47, 27), (62, 18)]
    skull_dense = catmull_rom(skull, closed=True, samples=16)
    d.polygon(P(skull_dense), fill=RGBA(mix(BONE, SLATE, 0.15)))
    skull_mask = polygon_mask(hi.size, skull_dense)
    # porcelain gradient + warm right side
    hi = gradient_mask(hi, skull_mask, mix(SLATE, BONE, 0.52),
                       mix(PORCELAIN, CANDLE, 0.18), "h", opacity=0.96)
    # cool temple shadow, left cheek and under-chin
    left_shadow = Image.new("L", hi.size, 0)
    ld = ImageDraw.Draw(left_shadow)
    ld.polygon(P([(29, 58), (50, 43), (53, 76), (43, 99), (33, 95), (29, 78)]), fill=185)
    left_shadow = blur_mask(left_shadow, 5 * SS)
    hi = paint_mask(hi, intersect_mask(left_shadow, skull_mask), mix(SLATE, TEAL, 0.35), 0.36)
    jaw_shadow = Image.new("L", hi.size, 0)
    jd = ImageDraw.Draw(jaw_shadow)
    jd.ellipse(B(74, 132, 38, 15), fill=185)
    hi = paint_mask(hi, intersect_mask(blur_mask(jaw_shadow, 6 * SS), skull_mask),
                    mix(SLATE, WINE, 0.18), 0.33)
    # warm rim / bloom on the right temple and cheek
    warm = Image.new("L", hi.size, 0)
    wd = ImageDraw.Draw(warm)
    wd.ellipse(B(119, 64, 26, 37), fill=130)
    wd.ellipse(B(93, 112, 20, 16), fill=65)
    hi = paint_mask(hi, intersect_mask(blur_mask(warm, 7 * SS), skull_mask),
                    mix(AMBER, CANDLE, 0.33), 0.38)
    d = ImageDraw.Draw(hi)

    # porcelain mottling / age spots
    for _ in range(11):
        ex = rng.uniform(42, 118)
        ey = rng.uniform(29, 124)
        rx = rng.uniform(2.0, 8.0)
        ry = rng.uniform(1.1, 4.3)
        col = mix(SLATE, WINE, rng.uniform(0.05, 0.25))
        spot = Image.new("L", hi.size, 0)
        ImageDraw.Draw(spot).ellipse(B(ex, ey, rx, ry), fill=rng.randint(15, 40))
        hi = paint_mask(hi, intersect_mask(blur_mask(spot, 1.2 * SS), skull_mask),
                        col, 0.5)
    d = ImageDraw.Draw(hi)

    # ---- breaks and hairline cracks ----------------------------------------
    # Missing chip near the left temple, with pale fractured lip.
    chip = [(35, 52), (40, 46), (45, 50), (42, 57), (48, 60), (41, 66), (34, 61)]
    d.polygon(P(chip), fill=RGBA(mix(INK, SLATE, 0.25)))
    d.line(P([(34, 61), (41, 66), (48, 60), (42, 57), (45, 50)]),
           fill=RGBA(mix(BONE, CANDLE, 0.25), 150), width=W(0.7))
    # Main theatrical crack through the forehead.
    main_crack = [(82, 16), (78, 24), (84, 31), (76, 39), (80, 47),
                  (71, 52), (74, 60), (68, 65)]
    draw_crack(d, main_crack, width=1.9, alpha=225, hl_alpha=80)
    draw_crack(d, [(84, 31), (92, 34), (95, 42), (100, 47)],
               width=1.2, alpha=170, hl_alpha=60)
    draw_crack(d, [(76, 39), (66, 42), (61, 48)], width=1.0, alpha=160, hl_alpha=50)
    draw_crack(d, [(108, 29), (112, 38), (107, 44)], width=0.9, alpha=135, hl_alpha=40)
    # cheek fissure, running from the dark socket
    cheek_crack = [(114, 92), (119, 99), (114, 105), (117, 113), (110, 120)]
    draw_crack(d, cheek_crack, width=1.35, alpha=195, hl_alpha=65)
    draw_crack(d, [(68, 117), (65, 123), (58, 126)], width=0.9, alpha=130, hl_alpha=35)

    # ---- eyes --------------------------------------------------------------
    # Left: ember eye. Wide amber bloom behind a dark porcelain socket.
    hi = add_glow(hi, 59 * SS, 80 * SS, 25 * SS, 23 * SS,
                  CANDLE, 72, power=2.25)
    socket_l = [(45, 80), (49, 73), (56, 69), (65, 70), (72, 75),
                (72, 82), (66, 88), (57, 90), (49, 87)]
    socket_l = catmull_rom(socket_l, closed=True, samples=14)
    sock_mask = polygon_mask(hi.size, socket_l)
    hi = paint_mask(hi, blur_mask(sock_mask, 2.2 * SS), mix(INK, WINE, 0.18), 0.85)
    hi = paint_mask(hi, sock_mask, mix(INK, DEEP, 0.35), 0.93)
    d = ImageDraw.Draw(hi)
    # inner eyelids
    eye_shape = [(49, 81), (54, 75), (61, 73), (68, 77), (69, 82),
                 (63, 87), (56, 87), (50, 84)]
    eye_dense = catmull_rom(eye_shape, closed=True, samples=14)
    d.polygon(P(eye_dense), fill=RGBA(mix(EMBER, AMBER, 0.42)))
    hi = add_glow(hi, 59 * SS, 80 * SS, 13 * SS, 11 * SS, AMBER, 190, 1.9)
    hi = add_glow(hi, 59 * SS, 79 * SS, 7 * SS, 6.6 * SS, CANDLE, 235, 1.5)
    d = ImageDraw.Draw(hi)
    # flame-like vertical pupil
    flame = [(58.4, 85.8), (57.2, 82.0), (58.8, 79.2), (59.4, 76.0),
             (61.1, 80.0), (61.3, 83.8)]
    d.polygon(P(flame), fill=RGBA(mix(CANDLE, PORCELAIN, 0.52)))
    d.ellipse(B(59.6, 81.8, 2.1, 2.7), fill=RGBA(mix(CANDLE, PORCELAIN, 0.7)))
    d.ellipse(B(58.7, 83.3, 1.1, 1.3), fill=RGBA(INK, 155))
    # lids / lashes
    d.line(P([(48, 78), (52, 73), (60, 71), (69, 74)]),
           fill=RGBA(INK, 210), width=W(1.6), joint="curve")
    d.line(P([(69, 75), (71, 80), (64, 88)]),
           fill=RGBA(mix(WINE, INK, 0.35), 145), width=W(0.9))
    d.arc(B(59, 81, 13.8, 11.2), 200, 346, fill=RGBA(mix(INK, SLATE, 0.3), 125),
          width=W(0.7))
    # delicately painted brow
    d.line(P([(42, 63), (50, 59), (60, 59), (69, 61)]),
           fill=RGBA(mix(INK, SLATE, 0.4), 105), width=W(1.4), joint="curve")
    # Right: hollow, empty socket and a vertical doll crack.
    socket_r = [(87, 81), (92, 73), (101, 69), (111, 71), (118, 78),
                (115, 87), (107, 93), (98, 92), (91, 87)]
    socket_r = catmull_rom(socket_r, closed=True, samples=14)
    sock_mask_r = polygon_mask(hi.size, socket_r)
    hi = paint_mask(hi, blur_mask(sock_mask_r, 2.4 * SS), mix(SLATE, DEEP, 0.4), 0.72)
    hi = paint_mask(hi, sock_mask_r, INK, 0.98)
    d = ImageDraw.Draw(hi)
    # a shallow hollow, no eye
    d.arc(B(104, 82, 10.2, 8.6), 10, 178, fill=RGBA(mix(TEAL, BONE, 0.15), 56), width=W(0.9))
    d.arc(B(104, 83, 7.6, 6.4), 192, 322, fill=RGBA(mix(SLATE, TEAL, 0.5), 130), width=W(1.0))
    d.ellipse(B(101.2, 81.2, 1.1, 1.0), fill=RGBA(mix(TEAL, CANDLE, 0.2), 95))
    # cracked socket rim
    d.line(P([(91, 73), (97, 70), (106, 70), (113, 75), (115, 82), (110, 91)]),
           fill=RGBA(mix(BONE, SLATE, 0.3), 145), width=W(0.75), joint="curve")
    d.line(P([(111, 92), (113, 98), (108, 103)]), fill=RGBA(INK, 190), width=W(1.0))
    d.line(P([(92, 75), (89, 71), (91, 67)]), fill=RGBA(INK, 170), width=W(0.7))
    d.line(P([(87, 62), (96, 59), (105, 60), (114, 63)]),
           fill=RGBA(mix(INK, SLATE, 0.4), 100), width=W(1.3), joint="curve")
    # stitch holding the split socket closed
    for sx in (95.0, 100.0, 105.0):
        d.line(P([(sx, 71.5), (sx + 1.4, 75.5)]), fill=RGBA(BONE, 110), width=W(0.55))
    # fine tear-track from the empty socket
    d.line(P([(108, 93), (109, 102), (106, 111)]), fill=RGBA(mix(SLATE, BONE, 0.25), 85),
           width=W(0.55), joint="curve")

    # ---- nose and mouth -----------------------------------------------------
    # nose: just a sculpted break of shadow
    d.line(P([(80, 91), (77, 102), (82, 104)]), fill=RGBA(mix(SLATE, WINE, 0.18), 130),
           width=W(1.0), joint="curve")
    d.line(P([(82, 104), (86, 102)]), fill=RGBA(CANDLE, 55), width=W(0.6))
    d.ellipse(B(77.4, 100.5, 1.2, 1.8), fill=RGBA(SLATE, 95))
    # painted mouth, chipped at one end, sewn at the other
    d.line(P([(67, 116), (73, 119), (81, 118), (89, 115), (93, 112)]),
           fill=RGBA(mix(WINE, INK, 0.30), 210), width=W(1.7), joint="curve")
    d.line(P([(68, 115), (74, 117), (81, 116), (89, 113)]),
           fill=RGBA(mix(EMBER, WINE, 0.35), 90), width=W(0.55), joint="curve")
    d.line(P([(83, 119), (85, 123)]), fill=RGBA(INK, 150), width=W(0.55))
    d.line(P([(86, 118), (88, 122)]), fill=RGBA(INK, 130), width=W(0.45))
    d.line(P([(88.5, 113.8), (91.5, 116.3)]), fill=RGBA(BONE, 125), width=W(0.6))
    # chin crack / little chip
    d.line(P([(88, 124), (85, 129), (89, 133)]), fill=RGBA(INK, 140), width=W(0.6),
           joint="curve")
    d.line(P([(78, 139), (77, 132)]), fill=RGBA(mix(SLATE, WINE, 0.3), 105), width=W(0.55))

    # thin grime creeping up from the neck
    grime = Image.new("L", hi.size, 0)
    gd = ImageDraw.Draw(grime)
    gd.polygon(P([(62, 160), (69, 133), (82, 142), (95, 133), (98, 160)]), fill=105)
    hi = paint_mask(hi, intersect_mask(blur_mask(grime, 4 * SS), skull_mask),
                    mix(SLATE, INK, 0.45), 0.46)

    # subtle gilded crack repair on the forehead
    d = ImageDraw.Draw(hi)
    d.line(P([(77, 24), (78, 27)]), fill=RGBA(GOLD, 120), width=W(0.7))
    d.line(P([(71, 52), (73, 53)]), fill=RGBA(GOLD, 100), width=W(0.7))

    # finish: dark contour + one-sided amber edge + grain
    out = finish_sprite(hi, (Wt, Ht), seed, contour=3, rim=True, rim_strength=180,
                        scratches=13)
    # broken marionette string rising from the skull (drawn above the contour)
    dd = ImageDraw.Draw(out)
    string_pts = [(103, 16), (110, 7), (116, 3)]
    dd.line(string_pts, fill=RGBA(mix(BONE, GOLD, 0.45), 145), width=1)
    dd.line([(110, 7), (106, 2)], fill=RGBA(BONE, 100), width=1)
    dd.line([(110, 7), (114, 1)], fill=RGBA(BONE, 70), width=1)
    dd.line([(113, 4), (117, 2)], fill=RGBA(BONE, 80), width=1)
    dd.ellipse([100, 13, 106, 19], outline=RGBA(GOLD, 170), width=1)
    dd.ellipse([102, 15, 104, 17], fill=RGBA(AMBER, 180))
    # a second tiny loose thread from the left cheek chip
    dd.line([(36, 62), (31, 66), (29, 71)], fill=RGBA(BONE, 75), width=1)
    return out


# ----------------------------------------------------------------------------
# PLAYER: torso
# ----------------------------------------------------------------------------

def make_torso() -> Image.Image:
    Wt, Ht = 160, 208
    hi = Image.new("RGBA", (Wt * SS, Ht * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(hi)
    seed = SEED + 202
    rng = random.Random(seed)

    # ---- back coat tails ----------------------------------------------------
    tails = [(45, 147), (58, 142), (70, 160), (67, 190), (56, 202),
             (44, 189), (39, 166)]
    tails_r = [(99, 151), (112, 143), (122, 158), (123, 184), (112, 203),
               (101, 191), (97, 170)]
    d.polygon(P(tails), fill=RGBA(mix(DEEP, INK, 0.30)))
    d.polygon(P(tails_r), fill=RGBA(mix(DEEP, INK, 0.20)))
    d.line(P([(52, 162), (49, 187), (57, 196)]), fill=RGBA(SLATE, 95), width=W(0.8))
    d.line(P([(114, 162), (117, 186), (110, 198)]), fill=RGBA(SLATE, 110), width=W(0.8))

    # ---- main torso / jacket silhouette ------------------------------------
    body = [(62, 40), (76, 32), (88, 33), (101, 39), (112, 43),
            (126, 53), (133, 68), (130, 82), (121, 91), (118, 108),
            (117, 127), (121, 143), (115, 161), (121, 182), (114, 198),
            (108, 193), (102, 202), (94, 193), (87, 203), (80, 195),
            (72, 202), (64, 191), (55, 199), (47, 185), (52, 167),
            (46, 151), (50, 131), (43, 114), (45, 94), (34, 85),
            (30, 69), (39, 54), (51, 44)]
    body_dense = catmull_rom(body[:3], closed=False, samples=2)  # placeholder unused
    # Keep the broad silhouette crisp but slightly organic on its top edge.
    d.polygon(P(body), fill=RGBA(mix(SLATE, INK, 0.46)))
    body_mask = polygon_mask(hi.size, body)
    hi = gradient_mask(hi, body_mask, mix(DEEP, SLATE, 0.72),
                       mix(SLATE, MOSS, 0.16), "h", opacity=0.95)
    # underarm / side shading
    side_sh = Image.new("L", hi.size, 0)
    sd = ImageDraw.Draw(side_sh)
    sd.polygon(P([(30, 66), (53, 55), (49, 91), (45, 112), (51, 139),
                  (47, 175), (58, 190), (42, 181), (41, 144), (36, 112)]), fill=200)
    hi = paint_mask(hi, intersect_mask(blur_mask(side_sh, 4 * SS), body_mask),
                    mix(INK, TEAL, 0.22), 0.40)
    # broad warm right-facing plane
    warm = Image.new("L", hi.size, 0)
    wd = ImageDraw.Draw(warm)
    wd.polygon(P([(102, 41), (127, 53), (134, 74), (121, 95), (116, 135),
                  (119, 170), (108, 196), (116, 147), (112, 113), (104, 82)]), fill=150)
    hi = paint_mask(hi, intersect_mask(blur_mask(warm, 7 * SS), body_mask),
                    mix(AMBER, CANDLE, 0.25), 0.30)
    d = ImageDraw.Draw(hi)

    # ---- shirt, high collar, cravat ----------------------------------------
    shirt = [(66, 47), (80, 39), (95, 47), (93, 66), (80, 78), (66, 65)]
    d.polygon(P(shirt), fill=RGBA(mix(BONE, SLATE, 0.38)))
    d.polygon(P([(65, 47), (52, 41), (46, 55), (57, 65), (67, 61)]),
              fill=RGBA(mix(WINE, INK, 0.55)))
    d.polygon(P([(95, 47), (108, 40), (116, 53), (104, 65), (93, 61)]),
              fill=RGBA(mix(WINE, INK, 0.55)))
    # collar edges and gold piping
    d.line(P([(65, 47), (52, 41), (46, 55), (57, 65), (69, 59)]),
           fill=RGBA(mix(INK, SLATE, 0.2)), width=W(2.0), joint="curve")
    d.line(P([(95, 47), (108, 40), (116, 53), (104, 65), (91, 59)]),
           fill=RGBA(mix(INK, SLATE, 0.2)), width=W(2.0), joint="curve")
    d.line(P([(97, 46), (109, 41), (115, 53)]), fill=RGBA(mix(GOLD, AMBER, 0.25), 190),
           width=W(0.8), joint="curve")
    d.line(P([(63, 48), (53, 43), (47, 54)]), fill=RGBA(mix(GOLD, AMBER, 0.20), 130),
           width=W(0.8), joint="curve")
    # collar inner shadow
    d.line(P([(70, 48), (79, 61), (90, 48)]), fill=RGBA(INK, 175), width=W(1.0),
           joint="curve")
    # shirt pleats and old stain
    for sx in (72, 80, 88):
        d.line(P([(sx, 48), (sx - 1, 64)]), fill=RGBA(mix(SLATE, BONE, 0.25), 85),
               width=W(0.5))
    d.ellipse(B(76, 59, 5, 3.5), fill=RGBA(mix(WINE, INK, 0.25), 38))
    # cravat / ragged neck ribbon
    d.polygon(P([(76, 53), (86, 54), (85, 64), (79, 82), (73, 73), (77, 63)]),
              fill=RGBA(mix(WINE, EMBER, 0.16)))
    d.line(P([(77, 58), (82, 72), (77, 80)]), fill=RGBA(mix(INK, WINE, 0.25), 170),
           width=W(0.7), joint="curve")
    d.line(P([(84, 56), (83, 66)]), fill=RGBA(mix(GOLD, AMBER, 0.3), 105), width=W(0.5))
    # little neck-button, off centre
    d.ellipse(B(84, 50, 2.4, 2.2), fill=RGBA(mix(GOLD, AMBER, 0.35)))
    d.ellipse(B(83.4, 49.3, 1.1, 0.8), fill=RGBA(CANDLE, 170))

    # ---- waistcoat / vest front -------------------------------------------
    vest = [(64, 67), (80, 77), (96, 66), (104, 89), (100, 111),
            (105, 133), (101, 155), (98, 176), (92, 169), (88, 184),
            (82, 174), (75, 187), (70, 174), (63, 181), (60, 158),
            (63, 137), (58, 117), (61, 94)]
    d.polygon(P(vest), fill=RGBA(mix(WINE, DEEP, 0.46)))
    vest_mask = polygon_mask(hi.size, vest)
    hi = gradient_mask(hi, vest_mask, mix(WINE, INK, 0.42), mix(WINE, EMBER, 0.30),
                       "v", opacity=0.45)
    d = ImageDraw.Draw(hi)
    # frayed vest hem
    d.line(P([(98, 176), (92, 169), (88, 184), (82, 174), (75, 187),
              (70, 174), (63, 181)]),
           fill=RGBA(mix(INK, WINE, 0.25)), width=W(1.2), joint="curve")
    # gold / amber piping along the lapel and hem
    d.line(P([(65, 69), (75, 79), (80, 83), (89, 77)]),
           fill=RGBA(mix(AMBER, GOLD, 0.32), 195), width=W(1.1), joint="curve")
    d.line(P([(95, 68), (100, 91), (96, 112), (101, 133), (97, 154), (94, 174)]),
           fill=RGBA(mix(AMBER, GOLD, 0.30), 170), width=W(1.0), joint="curve")
    d.line(P([(61, 94), (58, 117), (63, 137), (60, 158), (63, 179)]),
           fill=RGBA(mix(AMBER, WINE, 0.45), 110), width=W(0.7), joint="curve")
    # worn edges of the vest
    for _ in range(10):
        ex, ey = rng.choice([(rng.uniform(60, 72), rng.uniform(70, 175)),
                             (rng.uniform(92, 103), rng.uniform(72, 175))])
        d.ellipse(B(ex, ey, rng.uniform(0.7, 2.2), rng.uniform(0.5, 1.2)),
                  fill=RGBA(mix(INK, WINE, 0.2), rng.randint(35, 90)))
    # buttons, one lost
    for i, by in enumerate((90, 113, 136)):
        bx = 82 + math.sin(i * 1.7) * 0.8
        d.ellipse(B(bx, by, 2.6, 2.6), fill=RGBA(mix(GOLD, INK, 0.12)))
        d.ellipse(B(bx - 0.6, by - 0.8, 1.0, 0.8), fill=RGBA(CANDLE, 170))
        d.line(P([(bx - 2.8, by + 0.2), (bx, by - 0.2)]), fill=RGBA(INK, 120),
               width=W(0.45))
    # empty buttonhole / dangling thread where one button was torn off
    d.line(P([(83, 160), (82, 166), (86, 172)]), fill=RGBA(mix(INK, WINE, 0.2), 150),
           width=W(0.8), joint="curve")
    d.line(P([(86, 172), (83, 176)]), fill=RGBA(BONE, 100), width=W(0.45))

    # ---- patches, seams and repairs ---------------------------------------
    # moss patch, lower left
    patch1 = [(58, 118), (74, 113), (78, 130), (76, 146), (60, 149), (55, 132)]
    d.polygon(P(patch1), fill=RGBA(mix(MOSS, INK, 0.30)))
    d.line(P(patch1 + [patch1[0]]), fill=RGBA(mix(INK, MOSS, 0.2)), width=W(0.9))
    seam1 = catmull_rom([(59, 121), (68, 117), (76, 123), (75, 138), (62, 144)],
                        samples=8)
    draw_stitches(d, seam1, mix(BONE, MOSS, 0.35), width=0.6, alpha=125)
    # pale porcelain showing through a torn left flank
    tear = [(39, 113), (49, 107), (57, 110), (53, 121), (58, 127),
            (46, 132), (38, 126)]
    d.polygon(P(tear), fill=RGBA(mix(BONE, SLATE, 0.30)))
    d.line(P([(45, 112), (49, 117), (47, 121), (52, 124)]), fill=RGBA(INK, 160),
           width=W(0.8), joint="curve")
    d.line(P([(48, 117), (48, 122)]), fill=RGBA(BONE, 110), width=W(0.5))
    d.line(P(tear + [tear[0]]), fill=RGBA(mix(INK, SLATE, 0.2), 190), width=W(0.8))
    # teal patch, chest right
    patch2 = [(97, 93), (111, 89), (114, 101), (111, 111), (98, 110), (95, 100)]
    d.polygon(P(patch2), fill=RGBA(mix(TEAL, INK, 0.28)))
    d.line(P(patch2 + [patch2[0]]), fill=RGBA(INK, 135), width=W(0.7))
    draw_stitches(d, catmull_rom([(99, 95), (108, 92), (112, 100), (103, 108), (97, 100)]),
                  mix(BONE, TEAL, 0.3), width=0.6, alpha=110)
    # central seam + vertical stitches
    seam = catmull_rom([(80, 49), (78, 84), (81, 119), (78, 151), (81, 185)],
                       samples=10)
    d.line(P(seam), fill=RGBA(mix(INK, WINE, 0.15), 130), width=W(0.8))
    draw_stitches(d, seam[8::3], mix(BONE, GOLD, 0.32), width=0.55, alpha=95,
                  dash=2.4, gap=4.0)
    # shoulder seams, both sides
    for sx, sy, ex, ey in ((49, 52, 58, 74), (111, 50, 109, 78)):
        d.line(P([(sx, sy), (sx + 4, sy + 10), (ex, ey)]),
               fill=RGBA(mix(INK, SLATE, 0.18), 160), width=W(1.0), joint="curve")
        d.line(P([(sx + 1.8, sy + 1.2), (ex + 1.5, ey)]),
               fill=RGBA(BONE, 55), width=W(0.45), joint="curve")

    # ---- leather belt / buckle ---------------------------------------------
    belt = [(51, 154), (76, 152), (101, 151), (111, 157), (108, 166),
            (100, 162), (76, 163), (55, 165), (47, 161)]
    d.polygon(P(belt), fill=RGBA(mix(INK, WINE, 0.28)))
    d.line(P([(52, 155), (78, 153), (104, 152)]), fill=RGBA(mix(AMBER, GOLD, 0.25), 100),
           width=W(0.6), joint="curve")
    d.line(P([(53, 163), (78, 161), (103, 160)]), fill=RGBA(INK, 170), width=W(0.8),
           joint="curve")
    # buckle (off-centre, antique)
    d.rectangle(B(80, 159, 8, 6), outline=RGBA(mix(GOLD, INK, 0.15)), width=W(1.4))
    d.line(P([(80, 154), (80, 164)]), fill=RGBA(mix(GOLD, AMBER, 0.2)), width=W(0.8))
    d.ellipse(B(80, 159, 1.5, 1.3), fill=RGBA(INK, 160))
    # belt holes
    for x in (58, 64, 70, 93):
        d.ellipse(B(x, 158, 0.8, 0.8), fill=RGBA(INK, 190))

    # ---- shoulder tatters and loose threads --------------------------------
    # torn shoulder fringe
    fringe = [(35, 50), (30, 58), (37, 62), (33, 69), (43, 67), (44, 77),
              (50, 69), (56, 75), (53, 62)]
    d.polygon(P(fringe), fill=RGBA(mix(WINE, INK, 0.58)))
    d.line(P([(35, 50), (30, 58), (37, 62), (33, 69), (43, 67), (44, 77)]),
           fill=RGBA(mix(INK, SLATE, 0.18)), width=W(0.8), joint="curve")
    fringe_r = [(111, 48), (126, 57), (119, 63), (128, 68), (117, 75),
                (121, 85), (112, 78), (104, 82), (107, 66)]
    d.polygon(P(fringe_r), fill=RGBA(mix(TEAL, INK, 0.50)))
    d.line(P([(111, 48), (126, 57), (119, 63), (128, 68), (117, 75), (121, 85)]),
           fill=RGBA(mix(INK, TEAL, 0.2)), width=W(0.8), joint="curve")
    # shoulder joint hint on the left
    d.arc(B(46, 73, 11, 11), 195, 350, fill=RGBA(mix(BONE, SLATE, 0.55), 155),
          width=W(1.1))
    d.arc(B(46, 73, 8, 8), 25, 140, fill=RGBA(INK, 150), width=W(0.8))
    d.arc(B(116, 72, 9, 10), 10, 168, fill=RGBA(mix(BONE, SLATE, 0.45), 130),
          width=W(1.0))
    # a torn strap across the back, seen at one side
    d.line(P([(39, 69), (32, 82), (38, 89)]), fill=RGBA(mix(SLATE, TEAL, 0.35), 175),
           width=W(2.0), joint="curve")

    # ---- soot, speckle, dry paint -----------------------------------------
    soot = Image.new("L", hi.size, 0)
    sod = ImageDraw.Draw(soot)
    sod.ellipse(B(54, 183, 23, 18), fill=80)
    sod.ellipse(B(114, 121, 13, 28), fill=60)
    sod.ellipse(B(82, 104, 18, 10), fill=35)
    hi = paint_mask(hi, intersect_mask(blur_mask(soot, 6 * SS), body_mask),
                    mix(INK, TEAL, 0.15), 0.30)
    d = ImageDraw.Draw(hi)
    # little scraped gold / dust marks
    for _ in range(18):
        x, y = rng.uniform(35, 128), rng.uniform(45, 195)
        d.line(P([(x, y), (x + rng.uniform(-3, 3), y + rng.uniform(1, 4))]),
               fill=RGBA(mix(BONE, AMBER, 0.45), rng.randint(18, 55)), width=W(0.4))

    # ---- central hip attachment at the bottom pivot ------------------------
    hip_ring = ellipse_points(80, 198, 13, 9)
    d.ellipse(B(80, 199, 13, 10), fill=RGBA(mix(INK, DEEP, 0.35)))
    d.ellipse(B(80, 199, 10, 7.2), outline=RGBA(mix(GOLD, INK, 0.22), 180), width=W(1.1))
    d.ellipse(B(80, 199, 5.2, 4.0), fill=RGBA(mix(DEEP, SLATE, 0.45)))
    d.line(P([(80, 198), (80, 208)]), fill=RGBA(mix(GOLD, AMBER, 0.25), 210), width=W(2.2))
    d.ellipse(B(80, 207.3, 4.6, 2.6), fill=RGBA(mix(GOLD, AMBER, 0.35)))
    d.arc(B(80, 199, 10, 7.2), 200, 340, fill=RGBA(mix(AMBER, CANDLE, 0.2), 160),
          width=W(0.8))
    # ragged centre tail over the hip ring, split for movement
    d.polygon(P([(70, 184), (80, 194), (72, 207), (61, 193)]),
              fill=RGBA(mix(SLATE, INK, 0.34)))
    d.polygon(P([(89, 185), (81, 195), (89, 205), (98, 191)]),
              fill=RGBA(mix(DEEP, INK, 0.25)))
    d.line(P([(70, 184), (80, 194), (72, 207)]), fill=RGBA(INK, 175), width=W(0.8),
           joint="curve")

    # finish
    out = finish_sprite(hi, (Wt, Ht), seed, contour=3, rim=True, rim_strength=175,
                        scratches=22)
    dd = ImageDraw.Draw(out)
    # loose marionette threads at the shoulders / torn cuff (over the contour)
    thread_col = mix(BONE, GOLD, 0.3)
    for pts, a in (
        ([(31, 58), (27, 70), (31, 83), (26, 91)], 100),
        ([(124, 61), (129, 76), (124, 84)], 80),
        ([(55, 190), (51, 199), (53, 204)], 70),
        ([(72, 200), (67, 205), (69, 208)], 60),
    ):
        dd.line([(x, y) for x, y in pts], fill=RGBA(thread_col, a), width=1)
    return out


# ----------------------------------------------------------------------------
# PLAYER: arms
# ----------------------------------------------------------------------------

def make_arm_upper() -> Image.Image:
    Wt, Ht = 64, 128
    hi = Image.new("RGBA", (Wt * SS, Ht * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(hi)
    seed = SEED + 303
    rng = random.Random(seed)

    # attachment pin at the exact top-centre pivot
    d.line(P([(32, 0), (32, 9)]), fill=RGBA(mix(GOLD, INK, 0.15)), width=W(2.0))
    d.ellipse(B(32, 3.2, 4.2, 2.6), fill=RGBA(mix(GOLD, AMBER, 0.35)))
    d.arc(B(32, 3.2, 4.2, 2.6), 190, 340, fill=RGBA(CANDLE, 175), width=W(0.6))
    # socket shadow and shoulder ball
    d.ellipse(B(32, 15, 14, 14), fill=RGBA(mix(INK, DEEP, 0.25)))
    hi = paint_porcelain_ball(hi, 32, 14, 12.2, seed + 1, rings=True)
    d = ImageDraw.Draw(hi)
    d.arc(B(32, 14, 12.2, 12.2), 190, 330, fill=RGBA(mix(INK, TEAL, 0.35), 210), width=W(1.2))

    # torn upper sleeve, slightly bowed
    sleeve = [(21, 19), (32, 17), (43, 23), (43, 38), (39, 53), (41, 68),
              (39, 82), (41, 94), (35, 101), (37, 105), (30, 101),
              (25, 106), (21, 98), (22, 86), (20, 71), (22, 55), (20, 38)]
    d.polygon(P(sleeve), fill=RGBA(mix(SLATE, TEAL, 0.18)))
    smask = polygon_mask(hi.size, sleeve)
    hi = gradient_mask(hi, smask, mix(INK, SLATE, 0.75), mix(TEAL, MOSS, 0.28),
                       "h", opacity=0.90)
    # shaded inner side and warm outer edge
    side = Image.new("L", hi.size, 0)
    sd = ImageDraw.Draw(side)
    sd.polygon(P([(18, 22), (30, 22), (27, 48), (29, 80), (24, 105),
                  (16, 102), (18, 76), (16, 47)]), fill=180)
    hi = paint_mask(hi, intersect_mask(blur_mask(side, 3 * SS), smask),
                    mix(INK, TEAL, 0.25), 0.44)
    warm = Image.new("L", hi.size, 0)
    wd = ImageDraw.Draw(warm)
    wd.polygon(P([(35, 19), (45, 28), (41, 60), (44, 91), (37, 103), (32, 96),
                  (36, 66), (33, 35)]), fill=130)
    hi = paint_mask(hi, intersect_mask(blur_mask(warm, 5 * SS), smask),
                    mix(AMBER, CANDLE, 0.24), 0.31)
    d = ImageDraw.Draw(hi)

    # cloth folds
    d.line(P([(25, 26), (27, 45), (24, 65), (26, 87)]),
           fill=RGBA(mix(INK, SLATE, 0.18)), width=W(1.15), joint="curve")
    d.line(P([(26, 31), (27, 48), (25, 66)]), fill=RGBA(mix(BONE, TEAL, 0.32), 62),
           width=W(0.55), joint="curve")
    d.line(P([(36, 27), (34, 45), (38, 68), (35, 88)]),
           fill=RGBA(mix(INK, WINE, 0.15)), width=W(0.9), joint="curve")
    d.line(P([(37, 31), (35, 48), (38, 67)]), fill=RGBA(mix(AMBER, BONE, 0.4), 50),
           width=W(0.45), joint="curve")
    # wrist / upper-arm binding
    band = [(21, 42), (32, 40), (42, 43), (42, 49), (32, 47), (21, 49)]
    d.polygon(P(band), fill=RGBA(mix(WINE, INK, 0.45)))
    d.line(P([(21, 43), (32, 41), (42, 44)]), fill=RGBA(mix(GOLD, AMBER, 0.25), 115),
           width=W(0.6), joint="curve")
    d.line(P([(21, 48), (32, 46), (42, 49)]), fill=RGBA(INK, 130), width=W(0.7))
    for x in (25, 30, 36):
        d.line(P([(x, 42), (x + 0.5, 47)]), fill=RGBA(BONE, 70), width=W(0.5))
    # torn hole exposing porcelain and a fracture
    hole = [(23, 60), (31, 57), (36, 62), (33, 71), (27, 74), (22, 68)]
    d.polygon(P(hole), fill=RGBA(mix(BONE, SLATE, 0.22)))
    d.line(P(hole + [hole[0]]), fill=RGBA(mix(INK, SLATE, 0.15)), width=W(0.9))
    draw_crack(d, [(26, 61), (29, 65), (27, 69), (31, 71)], width=0.8, alpha=160,
               hl_alpha=45)
    d.line(P([(21, 58), (25, 60), (22, 66)]), fill=RGBA(mix(WINE, INK, 0.2), 145),
           width=W(0.7), joint="curve")
    # small repair patch
    patch = [(31, 76), (41, 74), (42, 84), (35, 86), (30, 83)]
    d.polygon(P(patch), fill=RGBA(mix(MOSS, INK, 0.38)))
    d.line(P(patch + [patch[0]]), fill=RGBA(INK, 120), width=W(0.6))
    draw_stitches(d, [(32, 78), (38, 76), (41, 81), (34, 84)],
                  mix(BONE, MOSS, 0.25), width=0.55, alpha=100, dash=2.0, gap=3.0)
    # frayed sleeve cuff
    cuff = [(20, 91), (29, 96), (36, 92), (42, 97), (37, 102), (31, 100),
            (27, 106), (23, 100), (18, 98)]
    d.polygon(P(cuff), fill=RGBA(mix(WINE, INK, 0.60)))
    d.line(P([(20, 91), (29, 96), (36, 92), (42, 97)]), fill=RGBA(mix(INK, WINE, 0.2)),
           width=W(0.8), joint="curve")
    # elbow joint ball
    hi = paint_porcelain_ball(hi, 32, 112, 11.3, seed + 2, rings=True)
    d = ImageDraw.Draw(hi)
    d.arc(B(32, 112, 11, 11), 18, 153, fill=RGBA(mix(AMBER, CANDLE, 0.25), 160),
          width=W(0.9))
    # torn cuff overlapping the joint
    d.polygon(P([(20, 100), (25, 106), (30, 103), (35, 107), (40, 102),
                 (44, 107), (37, 112), (28, 114), (20, 108)]),
              fill=RGBA(mix(WINE, INK, 0.52)))
    d.line(P([(20, 104), (27, 109), (35, 106), (43, 111)]),
           fill=RGBA(INK, 170), width=W(0.7), joint="curve")
    # a thin fracture down the porcelain joint
    draw_crack(d, [(29, 105), (31, 109), (30, 114), (34, 118)], width=0.8, alpha=165,
               hl_alpha=40)

    out = finish_sprite(hi, (Wt, Ht), seed, contour=2, rim=True, rim_strength=170,
                        scratches=9)
    # fragile threads from cuff and shoulder
    dd = ImageDraw.Draw(out)
    for pts, a in (([(21, 98), (16, 103), (18, 112)], 110),
                   ([(42, 19), (47, 26), (44, 32)], 90),
                   ([(38, 93), (44, 99), (43, 107)], 75)):
        dd.line(pts, fill=RGBA(mix(BONE, WINE, 0.25), a), width=1)
    return out


def make_arm_lower() -> Image.Image:
    Wt, Ht = 56, 112
    hi = Image.new("RGBA", (Wt * SS, Ht * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(hi)
    seed = SEED + 304
    rng = random.Random(seed)

    # pivot pin / small cap
    d.line(P([(28, 0), (28, 7)]), fill=RGBA(mix(GOLD, INK, 0.2)), width=W(1.9))
    d.ellipse(B(28, 2.6, 3.8, 2.2), fill=RGBA(mix(GOLD, AMBER, 0.32)))
    d.ellipse(B(28, 13, 12, 12), fill=RGBA(mix(INK, DEEP, 0.2)))
    hi = paint_porcelain_ball(hi, 28, 13, 10.8, seed + 1, rings=True)
    d = ImageDraw.Draw(hi)

    # porcelain forearm, slim and slightly crooked
    forearm = [(19, 22), (29, 18), (38, 25), (37, 42), (34, 59), (31, 77),
               (27, 84), (22, 77), (19, 59), (20, 40)]
    d.polygon(P(forearm), fill=RGBA(mix(BONE, SLATE, 0.20)))
    fmask = polygon_mask(hi.size, forearm)
    hi = gradient_mask(hi, fmask, mix(BONE, SLATE, 0.34),
                       mix(PORCELAIN, CANDLE, 0.18), "h", opacity=0.93)
    left = Image.new("L", hi.size, 0)
    ImageDraw.Draw(left).polygon(P([(17, 27), (25, 22), (25, 51), (22, 82),
                                    (16, 77), (15, 45)]), fill=180)
    hi = paint_mask(hi, intersect_mask(blur_mask(left, 3 * SS), fmask),
                    mix(SLATE, TEAL, 0.28), 0.36)
    hi = add_glow(hi, 26 * SS, 47 * SS, 15 * SS, 31 * SS,
                  mix(CANDLE, AMBER, 0.35), 60, power=2.2)
    d = ImageDraw.Draw(hi)
    # torn cloth sleeve stub
    d.polygon(P([(17, 22), (30, 17), (40, 24), (37, 34), (36, 44),
                 (29, 39), (23, 45), (19, 37), (17, 30)]),
              fill=RGBA(mix(WINE, INK, 0.50)))
    d.line(P([(18, 27), (27, 22), (37, 28), (35, 37), (27, 34), (21, 41)]),
           fill=RGBA(mix(INK, WINE, 0.2)), width=W(0.9), joint="curve")
    draw_stitches(d, [(22, 31), (29, 27), (35, 31), (32, 38)],
                  mix(BONE, GOLD, 0.35), width=0.5, alpha=105, dash=2.0, gap=2.8)
    # fine porcelain cracks
    draw_crack(d, [(29, 47), (26, 54), (29, 60), (25, 66), (28, 73)],
               width=1.1, alpha=165, hl_alpha=55)
    draw_crack(d, [(33, 55), (36, 60), (34, 65)], width=0.7, alpha=120, hl_alpha=35)
    # a long chip in the glaze
    d.line(P([(20, 50), (23, 47), (25, 51), (22, 58)]), fill=RGBA(SLATE, 120),
           width=W(0.6), joint="curve")
    # stitched wrist wrap
    wrap = [(19, 73), (30, 71), (38, 76), (38, 82), (30, 80), (21, 83), (16, 79)]
    d.polygon(P(wrap), fill=RGBA(mix(MOSS, INK, 0.32)))
    d.line(P([(18, 74), (28, 72), (39, 78)]), fill=RGBA(mix(BONE, MOSS, 0.3), 115),
           width=W(0.7), joint="curve")
    d.line(P([(17, 79), (26, 77), (35, 81)]), fill=RGBA(INK, 145), width=W(0.7),
           joint="curve")
    for x in (21, 26, 31, 36):
        d.line(P([(x, 73), (x - 0.7, 81)]), fill=RGBA(BONE, 80), width=W(0.45))
    # a loose wrap end
    d.polygon(P([(35, 79), (41, 84), (45, 97), (41, 99), (37, 88), (33, 83)]),
              fill=RGBA(mix(MOSS, BONE, 0.22)))

    # hand: pale porcelain palm with segmented, slightly curled fingers
    palm = [(19, 80), (28, 78), (36, 83), (38, 91), (34, 97), (25, 99),
            (18, 93), (16, 86)]
    d.polygon(P(palm), fill=RGBA(mix(BONE, SLATE, 0.18)))
    digits = [
        [(18, 90), (21, 95), (20, 104), (16, 107), (14, 101), (15, 94)],
        [(22, 94), (26, 97), (25, 108), (21, 110), (20, 103)],
        [(27, 96), (31, 97), (31, 106), (28, 109), (25, 104)],
        [(32, 87), (37, 85), (41, 90), (40, 96), (35, 97), (32, 93)],
    ]
    for finger in digits:
        d.polygon(P(finger), fill=RGBA(mix(BONE, SLATE, 0.14)))
        d.line(P(finger + [finger[0]]), fill=RGBA(mix(INK, WINE, 0.2), 180),
               width=W(0.75))
        d.line(P([(finger[0][0] + 1.2, finger[0][1] + 1),
                  (finger[1][0], finger[1][1] + 1)]),
               fill=RGBA(CANDLE, 50), width=W(0.4))
    # palm knuckles / seam
    d.line(P([(19, 89), (26, 91), (35, 88)]), fill=RGBA(mix(SLATE, WINE, 0.2), 120),
           width=W(0.65), joint="curve")
    d.line(P([(22, 84), (26, 88), (32, 87)]), fill=RGBA(CANDLE, 45), width=W(0.4),
           joint="curve")
    d.arc(B(28, 91, 8, 5), 200, 335, fill=RGBA(SLATE, 80), width=W(0.5))
    draw_crack(d, [(22, 83), (24, 87), (22, 91)], width=0.6, alpha=125, hl_alpha=35)
    # wrist joint ring
    d.arc(B(28, 79, 9, 5), 185, 350, fill=RGBA(mix(GOLD, INK, 0.25), 155), width=W(0.8))

    out = finish_sprite(hi, (Wt, Ht), seed, contour=2, rim=True, rim_strength=160,
                        scratches=8)
    dd = ImageDraw.Draw(out)
    # thread tied around the ring finger, trailing inside the canvas
    dd.line([(40, 95), (47, 98), (45, 106), (48, 108)], fill=RGBA(mix(BONE, WINE, 0.2), 95),
            width=1)
    dd.line([(47, 98), (50, 101)], fill=RGBA(BONE, 70), width=1)
    return out


# ----------------------------------------------------------------------------
# PLAYER: legs / foot
# ----------------------------------------------------------------------------

def make_leg_upper() -> Image.Image:
    Wt, Ht = 72, 144
    hi = Image.new("RGBA", (Wt * SS, Ht * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(hi)
    seed = SEED + 305
    rng = random.Random(seed)

    d.line(P([(36, 0), (36, 9)]), fill=RGBA(mix(GOLD, INK, 0.15)), width=W(2.0))
    d.ellipse(B(36, 3.4, 4.5, 2.8), fill=RGBA(mix(GOLD, AMBER, 0.32)))
    d.ellipse(B(36, 16, 16, 16), fill=RGBA(mix(INK, DEEP, 0.24)))
    hi = paint_porcelain_ball(hi, 36, 15, 14.2, seed + 1, rings=True)
    d = ImageDraw.Draw(hi)
    d.arc(B(36, 15, 14, 14), 190, 340, fill=RGBA(mix(INK, TEAL, 0.3), 205), width=W(1.2))

    # loose breeches / torn stocking
    thigh = [(21, 27), (35, 22), (52, 27), (54, 45), (51, 65), (48, 86),
             (46, 102), (42, 112), (37, 116), (33, 109), (27, 115),
             (21, 105), (20, 87), (22, 64), (20, 44)]
    d.polygon(P(thigh), fill=RGBA(mix(SLATE, TEAL, 0.14)))
    tmask = polygon_mask(hi.size, thigh)
    hi = gradient_mask(hi, tmask, mix(INK, SLATE, 0.72), mix(TEAL, MOSS, 0.24),
                       "h", opacity=0.90)
    side = Image.new("L", hi.size, 0)
    sd = ImageDraw.Draw(side)
    sd.polygon(P([(18, 28), (30, 24), (30, 54), (28, 88), (25, 111),
                  (17, 102), (18, 77), (21, 50)]), fill=175)
    hi = paint_mask(hi, intersect_mask(blur_mask(side, 3 * SS), tmask),
                    mix(INK, TEAL, 0.22), 0.43)
    warm = Image.new("L", hi.size, 0)
    wd = ImageDraw.Draw(warm)
    wd.polygon(P([(39, 23), (53, 31), (51, 60), (48, 88), (43, 110), (35, 114),
                  (39, 80), (39, 48)]), fill=135)
    hi = paint_mask(hi, intersect_mask(blur_mask(warm, 6 * SS), tmask),
                    mix(AMBER, CANDLE, 0.22), 0.31)
    d = ImageDraw.Draw(hi)
    # long cloth folds and a centre seam
    d.line(P([(29, 29), (31, 52), (28, 76), (30, 104), (33, 112)]),
           fill=RGBA(mix(INK, SLATE, 0.15)), width=W(1.0), joint="curve")
    d.line(P([(30, 36), (32, 56), (29, 78)]), fill=RGBA(mix(BONE, TEAL, 0.2), 52),
           width=W(0.5), joint="curve")
    d.line(P([(45, 31), (44, 57), (41, 80), (39, 102)]),
           fill=RGBA(mix(INK, WINE, 0.12)), width=W(0.8), joint="curve")
    d.line(P([(46, 38), (45, 60), (42, 82)]), fill=RGBA(mix(AMBER, BONE, 0.3), 45),
           width=W(0.5), joint="curve")
    # wine garter with small buckle
    garter = [(20, 55), (36, 52), (52, 56), (52, 64), (36, 61), (20, 64)]
    d.polygon(P(garter), fill=RGBA(mix(WINE, INK, 0.42)))
    d.line(P([(20, 56), (36, 53), (52, 57)]), fill=RGBA(mix(GOLD, AMBER, 0.2), 105),
           width=W(0.6), joint="curve")
    d.line(P([(20, 63), (36, 60), (52, 64)]), fill=RGBA(INK, 140), width=W(0.7),
           joint="curve")
    d.rectangle(B(51, 59, 3.8, 3.0), outline=RGBA(mix(GOLD, INK, 0.18)), width=W(0.8))
    d.line(P([(51, 56), (51, 62)]), fill=RGBA(mix(GOLD, AMBER, 0.25)), width=W(0.55))
    # torn patch revealing porcelain
    tear = [(38, 74), (48, 70), (51, 82), (46, 90), (39, 88), (36, 81)]
    d.polygon(P(tear), fill=RGBA(mix(BONE, SLATE, 0.28)))
    d.line(P(tear + [tear[0]]), fill=RGBA(INK, 145), width=W(0.8))
    draw_crack(d, [(41, 75), (44, 81), (41, 85)], width=0.6, alpha=135, hl_alpha=40)
    # repairs and stitches near the hem
    patch = [(21, 92), (31, 89), (35, 101), (25, 105), (18, 99)]
    d.polygon(P(patch), fill=RGBA(mix(MOSS, INK, 0.35)))
    d.line(P(patch + [patch[0]]), fill=RGBA(INK, 120), width=W(0.6))
    draw_stitches(d, [(22, 95), (28, 91), (33, 98), (25, 102)],
                  mix(BONE, MOSS, 0.25), width=0.5, alpha=90, dash=2.0, gap=3.0)
    # ragged hem
    hem = [(21, 101), (26, 109), (29, 105), (33, 116), (36, 109), (40, 114),
           (43, 105), (48, 101), (51, 89)]
    d.line(P(hem), fill=RGBA(mix(INK, WINE, 0.15)), width=W(1.0), joint="curve")
    for hx, hy in ((26, 109), (33, 116), (40, 114)):
        d.line(P([(hx, hy), (hx - 1.0, hy + 5)]), fill=RGBA(mix(WINE, INK, 0.2), 100),
               width=W(0.5))
    # knee joint
    hi = paint_porcelain_ball(hi, 34, 130, 12.0, seed + 2, rings=True)
    d = ImageDraw.Draw(hi)
    d.arc(B(34, 130, 12, 12), 15, 154, fill=RGBA(mix(AMBER, CANDLE, 0.22), 145),
          width=W(0.9))
    # tattered fabric above the knee
    d.polygon(P([(22, 108), (30, 116), (35, 111), (40, 117), (46, 109),
                 (42, 121), (34, 125), (25, 119)]),
              fill=RGBA(mix(WINE, INK, 0.55)))
    d.line(P([(22, 113), (31, 120), (39, 115), (45, 119)]),
           fill=RGBA(INK, 170), width=W(0.7), joint="curve")
    draw_crack(d, [(31, 121), (33, 125), (32, 130), (36, 135)], width=0.8,
               alpha=155, hl_alpha=40)

    out = finish_sprite(hi, (Wt, Ht), seed, contour=2, rim=True, rim_strength=172,
                        scratches=11)
    dd = ImageDraw.Draw(out)
    for pts, a in (([(21, 108), (17, 117), (19, 124)], 105),
                   ([(48, 29), (52, 36), (50, 43)], 80),
                   ([(46, 106), (51, 112), (49, 119)], 70)):
        dd.line(pts, fill=RGBA(mix(BONE, WINE, 0.25), a), width=1)
    return out


def make_leg_lower() -> Image.Image:
    Wt, Ht = 64, 128
    hi = Image.new("RGBA", (Wt * SS, Ht * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(hi)
    seed = SEED + 306
    rng = random.Random(seed)

    d.line(P([(32, 0), (32, 7)]), fill=RGBA(mix(GOLD, INK, 0.2)), width=W(1.9))
    d.ellipse(B(32, 2.8, 4.0, 2.4), fill=RGBA(mix(GOLD, AMBER, 0.32)))
    d.ellipse(B(32, 12, 12.5, 12.5), fill=RGBA(mix(INK, DEEP, 0.22)))
    hi = paint_porcelain_ball(hi, 32, 12, 10.9, seed + 1, rings=True)
    d = ImageDraw.Draw(hi)

    # slim porcelain shin
    shin = [(24, 19), (32, 16), (41, 22), (40, 38), (37, 57), (35, 76),
            (36, 93), (34, 108), (30, 116), (25, 109), (23, 92),
            (22, 72), (21, 50), (21, 33)]
    d.polygon(P(shin), fill=RGBA(mix(BONE, SLATE, 0.19)))
    smask = polygon_mask(hi.size, shin)
    hi = gradient_mask(hi, smask, mix(BONE, SLATE, 0.32),
                       mix(PORCELAIN, CANDLE, 0.14), "h", opacity=0.94)
    shadow = Image.new("L", hi.size, 0)
    ImageDraw.Draw(shadow).polygon(P([(18, 24), (28, 18), (27, 49), (26, 80),
                                      (28, 108), (20, 99), (20, 65)]), fill=170)
    hi = paint_mask(hi, intersect_mask(blur_mask(shadow, 3 * SS), smask),
                    mix(SLATE, TEAL, 0.25), 0.37)
    hi = add_glow(hi, 33 * SS, 47 * SS, 13 * SS, 36 * SS,
                  mix(CANDLE, AMBER, 0.35), 50, power=2.2)
    d = ImageDraw.Draw(hi)
    # pale glaze chips / hairline fractures
    draw_crack(d, [(30, 24), (27, 31), (30, 38), (27, 44)], width=0.9, alpha=145,
               hl_alpha=40)
    draw_crack(d, [(36, 86), (33, 92), (35, 99), (31, 105)], width=0.7, alpha=125,
               hl_alpha=32)
    d.line(P([(23, 30), (26, 35), (23, 40)]), fill=RGBA(SLATE, 100), width=W(0.6),
           joint="curve")
    # improvised bandage wraps, ragged diagonal strips
    wraps = [
        ([(22, 43), (41, 38), (42, 44), (22, 49)], mix(MOSS, INK, 0.26)),
        ([(22, 56), (40, 51), (41, 58), (23, 63)], mix(BONE, SLATE, 0.40)),
        ([(23, 68), (40, 64), (41, 71), (24, 76)], mix(TEAL, INK, 0.20)),
        ([(24, 80), (40, 76), (41, 83), (25, 87)], mix(MOSS, BONE, 0.25)),
    ]
    for i, (poly, col) in enumerate(wraps):
        d.polygon(P(poly), fill=RGBA(col))
        d.line(P([poly[0], poly[1]]), fill=RGBA(mix(BONE, col, 0.45), 75),
               width=W(0.5))
        d.line(P([poly[3], poly[2]]), fill=RGBA(INK, 125), width=W(0.6))
        # thin stitches along each bandage
        draw_stitches(d, [(poly[0][0] + 3, poly[0][1] + 1),
                          (poly[1][0] - 3, poly[1][1] + 1)],
                      mix(BONE, col, 0.3), width=0.45, alpha=85, dash=2.2, gap=2.6)
    # a loose bandage tail
    d.polygon(P([(35, 84), (43, 87), (49, 99), (46, 104), (39, 92), (33, 89)]),
              fill=RGBA(mix(BONE, SLATE, 0.36)))
    d.line(P([(35, 86), (43, 90), (48, 100)]), fill=RGBA(INK, 110), width=W(0.6),
           joint="curve")
    draw_stitches(d, [(37, 87), (42, 93), (46, 101)], mix(MOSS, INK, 0.2),
                  width=0.45, alpha=90, dash=2.0, gap=3.4)
    # ragged cloth above the ankle
    d.polygon(P([(25, 100), (32, 104), (36, 99), (41, 103), (37, 109),
                 (32, 107), (27, 112)]),
              fill=RGBA(mix(WINE, INK, 0.55)))
    d.line(P([(25, 103), (32, 107), (38, 103)]), fill=RGBA(INK, 145), width=W(0.6),
           joint="curve")
    # ankle joint
    hi = paint_porcelain_ball(hi, 31, 118, 8.7, seed + 2, rings=True)
    d = ImageDraw.Draw(hi)
    d.arc(B(31, 118, 8.5, 8.5), 15, 164, fill=RGBA(mix(AMBER, CANDLE, 0.2), 150),
          width=W(0.8))
    d.arc(B(31, 118, 8.7, 8.7), 190, 335, fill=RGBA(INK, 140), width=W(0.9))

    out = finish_sprite(hi, (Wt, Ht), seed, contour=2, rim=True, rim_strength=155,
                        scratches=8)
    dd = ImageDraw.Draw(out)
    for pts, a in (([(48, 100), (53, 105), (52, 112)], 95),
                   ([(23, 48), (18, 53), (20, 60)], 85),
                   ([(23, 66), (17, 69), (19, 75)], 60)):
        dd.line(pts, fill=RGBA(mix(BONE, MOSS, 0.3), a), width=1)
    return out


def make_foot() -> Image.Image:
    Wt, Ht = 72, 40
    hi = Image.new("RGBA", (Wt * SS, Ht * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(hi)
    seed = SEED + 307
    rng = random.Random(seed)
    px, py = 25.2, 12.0  # exact Unity pivot -> image-local position

    # boot body, toe pointing right
    boot = [(15, 10), (24, 8), (34, 10), (38, 16), (45, 19), (56, 21),
            (65, 24), (69, 27), (69, 31), (64, 33), (58, 34), (48, 36),
            (36, 37), (24, 38), (14, 36), (9, 33), (9, 28), (13, 24),
            (12, 18), (14, 13)]
    d.polygon(P(boot), fill=RGBA(mix(SLATE, INK, 0.42)))
    bmask = polygon_mask(hi.size, boot)
    hi = gradient_mask(hi, bmask, mix(INK, WINE, 0.16), mix(SLATE, TEAL, 0.30),
                       "v", opacity=0.55)
    # top light and toe highlight
    hi = add_glow(hi, 48 * SS, 25 * SS, 24 * SS, 10 * SS,
                  mix(AMBER, CANDLE, 0.25), 55, power=1.8)
    d = ImageDraw.Draw(hi)
    # ankle ball exactly at pivot
    hi = paint_porcelain_ball(hi, px, py, 7.2, seed + 1, rings=True)
    d = ImageDraw.Draw(hi)
    # boot cuff over the base of the ankle
    d.polygon(P([(16, 13), (23, 11), (31, 13), (36, 18), (31, 22), (22, 21),
                 (16, 19)]), fill=RGBA(mix(WINE, INK, 0.48)))
    d.line(P([(16, 14), (23, 12), (31, 14), (35, 18)]),
           fill=RGBA(mix(GOLD, AMBER, 0.22), 100), width=W(0.6), joint="curve")
    d.line(P([(17, 19), (23, 17), (30, 18)]), fill=RGBA(INK, 135), width=W(0.6),
           joint="curve")
    # strap + buckle across the instep
    strap = [(30, 17), (43, 20), (47, 25), (42, 29), (31, 25), (29, 21)]
    d.polygon(P(strap), fill=RGBA(mix(WINE, INK, 0.30)))
    d.line(P([(30, 18), (44, 22)]), fill=RGBA(mix(GOLD, AMBER, 0.2), 100),
           width=W(0.55))
    d.rectangle(B(39, 23, 3.4, 2.8), outline=RGBA(mix(GOLD, INK, 0.12)), width=W(0.8))
    d.line(P([(39, 20.5), (39, 25.5)]), fill=RGBA(mix(AMBER, CANDLE, 0.2)), width=W(0.5))
    # stitched toe cap and sole
    d.line(P([(53, 22), (58, 24), (64, 25), (68, 28), (66, 32), (57, 34)]),
           fill=RGBA(mix(INK, SLATE, 0.15)), width=W(1.0), joint="curve")
    d.line(P([(48, 35), (59, 34), (65, 32), (69, 30)]),
           fill=RGBA(mix(BONE, INK, 0.48)), width=W(1.1), joint="curve")
    d.line(P([(14, 35), (25, 37), (36, 37), (47, 36)]),
           fill=RGBA(INK, 205), width=W(1.1), joint="curve")
    # sole/heel blocks
    d.polygon(P([(9, 32), (25, 34), (29, 38), (12, 38), (8, 35)]),
              fill=RGBA(mix(INK, SLATE, 0.18)))
    d.line(P([(11, 35), (24, 37), (29, 37)]), fill=RGBA(mix(DEEP, SLATE, 0.4)),
           width=W(0.7), joint="curve")
    # toe creases and scuffs
    for _ in range(9):
        x = rng.uniform(33, 66)
        y = rng.uniform(23, 34)
        d.line(P([(x, y), (x + rng.uniform(2, 8), y + rng.uniform(-1, 3))]),
               fill=RGBA(mix(BONE, AMBER, 0.35), rng.randint(20, 65)), width=W(0.4))
    d.line(P([(20, 24), (18, 28), (21, 31)]), fill=RGBA(mix(TEAL, INK, 0.2), 110),
           width=W(0.6), joint="curve")
    d.line(P([(29, 28), (35, 30), (40, 29)]), fill=RGBA(INK, 105), width=W(0.5),
           joint="curve")
    # tiny hanging lace / thread
    d.line(P([(33, 16), (38, 13), (43, 15)]), fill=RGBA(mix(BONE, SLATE, 0.2), 115),
           width=W(0.55), joint="curve")

    out = finish_sprite(hi, (Wt, Ht), seed, contour=2, rim=True, rim_strength=165,
                        scratches=8)
    dd = ImageDraw.Draw(out)
    dd.line([(14, 13), (10, 10), (8, 12)], fill=RGBA(mix(BONE, WINE, 0.2), 90), width=1)
    dd.line([(34, 31), (30, 35), (31, 38)], fill=RGBA(INK, 90), width=1)
    return out


# ----------------------------------------------------------------------------
# PLAYER: scarf
# ----------------------------------------------------------------------------

def make_scarf() -> Image.Image:
    Wt, Ht = 320, 112
    hi = Image.new("RGBA", (Wt * SS, Ht * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(hi)
    seed = SEED + 308
    rng = random.Random(seed)

    # Under-tail: a long, faded teal ghost of the scarf.
    back_center = [(25, 59), (49, 69), (83, 68), (118, 79), (154, 70),
                   (186, 83), (220, 74), (249, 80), (278, 75)]
    back_widths = [5, 11, 16, 13, 17, 12, 14, 10, 5]
    back_poly = ribbon_polygon(back_center, back_widths, samples=16,
                               edge_jitter=0.75, rng=rng)
    # pointed, split end for the back tail
    back_poly = back_poly[:-14] + [(301, 73), (293, 78), (298, 84), (286, 81),
                                   (281, 88), (274, 81)] + back_poly[-14:]
    d.polygon(P(back_poly), fill=RGBA(mix(TEAL, INK, 0.34)))
    bmask = polygon_mask(hi.size, back_poly)
    hi = gradient_mask(hi, bmask, mix(TEAL, INK, 0.46), mix(TEAL, MOSS, 0.24),
                       "h", opacity=0.55)
    # shadow from the main tail above
    sh = Image.new("L", hi.size, 0)
    sd = ImageDraw.Draw(sh)
    sd.polygon(P([(22, 49), (80, 43), (146, 49), (214, 47), (286, 47),
                  (286, 54), (209, 57), (141, 58), (79, 54), (25, 60)]), fill=130)
    hi = paint_mask(hi, intersect_mask(blur_mask(sh, 4 * SS), bmask),
                    mix(INK, TEAL, 0.25), 0.45)
    d = ImageDraw.Draw(hi)

    # Main scarf ribbon, faded wine with ragged ribbon edges.
    main_center = [(23, 47), (51, 37), (84, 37), (117, 46), (151, 34),
                   (184, 42), (218, 33), (249, 39), (279, 32), (296, 39)]
    main_widths = [6, 14, 21, 16, 22, 17, 19, 13, 10, 5]
    main_poly = ribbon_polygon(main_center, main_widths, samples=17,
                               edge_jitter=1.0, rng=rng)
    d.polygon(P(main_poly), fill=RGBA(mix(WINE, INK, 0.32)))
    mmask = polygon_mask(hi.size, main_poly)
    hi = gradient_mask(hi, mmask, mix(WINE, SLATE, 0.22),
                       mix(WINE, EMBER, 0.26), "h", opacity=0.90)
    # dark folds and warm upper-edge sheen
    folds = Image.new("L", hi.size, 0)
    fd = ImageDraw.Draw(folds)
    for pts, wdt in (
        ([(28, 48), (60, 40), (96, 43), (128, 51)], 3.2),
        ([(110, 53), (145, 41), (177, 48), (208, 39)], 2.8),
        ([(206, 45), (239, 38), (269, 42), (296, 35)], 2.5),
    ):
        fd.line(P(pts), fill=145, width=W(wdt), joint="curve")
    hi = paint_mask(hi, intersect_mask(blur_mask(folds, 2.2 * SS), mmask),
                    mix(INK, WINE, 0.28), 0.50)
    hi = add_glow(hi, 148 * SS, 33 * SS, 160 * SS, 23 * SS,
                  mix(AMBER, CANDLE, 0.28), 55, power=1.9)
    d = ImageDraw.Draw(hi)
    # ragged main end: split into torn ribbons
    end_tails = [
        ([(277, 27), (291, 25), (306, 21), (312, 24), (303, 29), (288, 32), (277, 34)],
         mix(WINE, EMBER, 0.20)),
        ([(280, 35), (295, 34), (307, 33), (301, 41), (289, 42), (280, 42)],
         mix(WINE, INK, 0.25)),
        ([(279, 43), (292, 44), (301, 49), (291, 52), (280, 50)],
         mix(WINE, TEAL, 0.22)),
    ]
    for poly, col in end_tails:
        d.polygon(P(poly), fill=RGBA(col))
        d.line(P([poly[-2], poly[-1]]), fill=RGBA(INK, 120), width=W(0.6))
    # a few torn notches along the top edge
    for x, y in ((112, 30), (166, 28), (226, 26), (263, 28)):
        d.polygon(P([(x, y), (x + 5, y - 6), (x + 9, y + 2), (x + 5, y + 4)]),
                  fill=(0, 0, 0, 0))
    # seam stitches along the top and lower folds
    top_seam = catmull_rom([(32, 43), (63, 35), (93, 41), (122, 48),
                            (153, 38), (185, 46), (218, 37), (253, 43),
                            (279, 37)], samples=8)
    draw_stitches(d, top_seam, mix(BONE, WINE, 0.32), width=0.6, alpha=120,
                  dash=3.2, gap=3.4)
    low_seam = catmull_rom([(34, 52), (68, 45), (96, 51), (127, 55),
                            (158, 46), (190, 52), (225, 45), (258, 48)], samples=8)
    draw_stitches(d, low_seam, mix(GOLD, BONE, 0.35), width=0.5, alpha=85,
                  dash=2.6, gap=4.0)
    # faded patch and tiny repair
    patch = [(122, 47), (138, 45), (143, 57), (136, 65), (124, 62), (119, 55)]
    d.polygon(P(patch), fill=RGBA(mix(MOSS, TEAL, 0.35)))
    d.line(P(patch + [patch[0]]), fill=RGBA(INK, 110), width=W(0.7))
    draw_stitches(d, [(124, 49), (134, 47), (140, 56), (129, 62)],
                  mix(BONE, MOSS, 0.28), width=0.55, alpha=105, dash=2.2, gap=3.0)
    # pale worn spots / paint loss
    for _ in range(14):
        x = rng.uniform(58, 285)
        y = rng.uniform(34, 67)
        d.ellipse(B(x, y, rng.uniform(0.8, 3.5), rng.uniform(0.4, 1.2)),
                  fill=RGBA(mix(BONE, WINE, 0.30), rng.randint(18, 55)))
    # loose fibers at the trailing end
    for i in range(5):
        sy = rng.uniform(33, 52)
        d.line(P([(300, sy), (311, sy + rng.uniform(-4, 4)),
                  (318, sy + rng.uniform(-3, 4))]),
               fill=RGBA(mix(BONE, WINE, 0.35), rng.randint(60, 125)), width=W(0.5))

    # Knot, centered exactly on the pivot. Make it read as a hand-tied scarf.
    knot_outer = [(10, 46), (18, 37), (28, 38), (35, 46), (34, 56), (26, 63),
                  (16, 61), (9, 55)]
    d.polygon(P(knot_outer), fill=RGBA(mix(WINE, INK, 0.38)))
    knot_mask = polygon_mask(hi.size, knot_outer)
    hi = gradient_mask(hi, knot_mask, mix(WINE, EMBER, 0.12),
                       mix(WINE, INK, 0.48), "v", opacity=0.65)
    d = ImageDraw.Draw(hi)
    # folded bands across the knot
    d.polygon(P([(12, 42), (24, 39), (32, 45), (27, 53), (16, 51), (10, 47)]),
              fill=RGBA(mix(TEAL, INK, 0.42)))
    d.line(P([(12, 42), (24, 39), (32, 45)]), fill=RGBA(mix(BONE, TEAL, 0.3), 85),
           width=W(0.6), joint="curve")
    d.polygon(P([(12, 52), (22, 50), (33, 55), (28, 61), (18, 61), (10, 56)]),
              fill=RGBA(mix(WINE, EMBER, 0.16)))
    d.line(P([(9, 49), (19, 46), (30, 49)]), fill=RGBA(INK, 120), width=W(0.65),
           joint="curve")
    d.line(P([(14, 57), (23, 54), (31, 58)]), fill=RGBA(mix(CANDLE, WINE, 0.35), 68),
           width=W(0.5), joint="curve")
    # small gold pin exactly on the Unity pivot (19.2, 50.4)
    d.ellipse(B(19.2, 50.4, 3.6, 3.0), fill=RGBA(mix(GOLD, INK, 0.18)))
    d.ellipse(B(18.6, 49.6, 1.4, 1.0), fill=RGBA(CANDLE, 175))
    d.arc(B(19.2, 50.4, 4.0, 3.3), 200, 345, fill=RGBA(INK, 155), width=W(0.6))
    # short loose tail below the knot
    short_tail = [(12, 59), (21, 64), (25, 77), (21, 87), (17, 83), (15, 70),
                  (8, 64)]
    d.polygon(P(short_tail), fill=RGBA(mix(WINE, INK, 0.45)))
    d.line(P([(12, 61), (17, 68), (15, 78)]), fill=RGBA(mix(AMBER, WINE, 0.30), 65),
           width=W(0.5), joint="curve")
    draw_stitches(d, [(11, 67), (16, 72), (19, 81)], mix(BONE, WINE, 0.3),
                  width=0.5, alpha=85, dash=2.0, gap=3.3)

    out = finish_sprite(hi, (Wt, Ht), seed, contour=2, rim=True, rim_strength=165,
                        scratches=14)
    dd = ImageDraw.Draw(out)
    # trailing threads at the ragged end and the knot
    for pts, a in (
        ([(307, 24), (315, 19), (319, 22)], 90),
        ([(304, 34), (314, 31), (318, 35)], 80),
        ([(295, 51), (306, 55), (311, 52)], 70),
        ([(11, 62), (7, 71), (10, 79)], 70),
        ([(26, 44), (30, 35), (29, 29)], 55),
    ):
        dd.line(pts, fill=RGBA(mix(BONE, WINE, 0.28), a), width=1)
    return out


# ----------------------------------------------------------------------------
# PLAYER: scissor blade
# ----------------------------------------------------------------------------

def make_blade() -> Image.Image:
    Wt, Ht = 64, 256
    hi = Image.new("RGBA", (Wt * SS, Ht * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(hi)
    seed = SEED + 309
    rng = random.Random(seed)

    # Long broken scissor blade. The left side is the blunt spine,
    # the right side the cutting bevel. Apex near the top.
    left = [(22, 225), (24, 208), (22, 190), (24, 171), (22, 154),
            (27, 148), (23, 139), (26, 122), (24, 105), (28, 88),
            (30, 69), (34, 51), (35, 37), (38, 24), (39, 15), (41, 8)]
    right = [(44, 19), (43, 34), (46, 49), (43, 64), (47, 80), (44, 97),
             (47, 114), (44, 131), (46, 148), (44, 165), (46, 181),
             (43, 198), (45, 214), (43, 226)]
    blade = left + list(reversed(right))
    d.polygon(P(blade), fill=RGBA(mix(SLATE, TEAL, 0.42)))
    bmask = polygon_mask(hi.size, blade)
    hi = gradient_mask(hi, bmask, mix(INK, SLATE, 0.80),
                       mix(BONE, SLATE, 0.48), "h", opacity=0.98)
    # a central steel highlight and shadowed spine
    spine = Image.new("L", hi.size, 0)
    ImageDraw.Draw(spine).polygon(P([(19, 225), (29, 22), (36, 10), (34, 62),
                                      (30, 120), (30, 190)]), fill=155)
    hi = paint_mask(hi, intersect_mask(blur_mask(spine, 2.0 * SS), bmask),
                    INK, 0.36)
    ridge = [(30, 222), (33, 190), (32, 155), (36, 120), (35, 82),
             (39, 45), (42, 15)]
    d = ImageDraw.Draw(hi)
    d.line(P(ridge), fill=RGBA(mix(BONE, AMBER, 0.35), 95), width=W(1.2),
           joint="curve")
    d.line(P([(x + 1.4, y) for x, y in ridge]),
           fill=RGBA(CANDLE, 55), width=W(0.5), joint="curve")
    # cutting-edge bevel, bright
    bevel = [(39, 24), (41, 51), (38, 81), (41, 112), (38, 144), (40, 176),
             (38, 205), (37, 225), (44, 226), (47, 212), (44, 181), (47, 147),
             (45, 112), (46, 80), (44, 48), (44, 20), (42, 9)]
    d.polygon(P(bevel), fill=RGBA(mix(AMBER, BONE, 0.32), 200))
    d.line(P([(41, 13), (43, 49), (41, 80), (44, 113), (42, 146), (44, 179),
              (42, 209), (41, 224)]),
           fill=RGBA(mix(CANDLE, PORCELAIN, 0.30), 235), width=W(1.25), joint="curve")
    d.line(P([(39, 26), (41, 53), (39, 82), (42, 113), (40, 147), (42, 178),
              (40, 207), (39, 222)]),
           fill=RGBA(mix(AMBER, EMBER, 0.20), 130), width=W(0.7), joint="curve")
    # edge nicks and a chipped notch in the spine
    d.polygon(P([(25, 150), (32, 146), (29, 140), (23, 143)]),
              fill=RGBA(mix(INK, DEEP, 0.25)))
    d.line(P([(25, 150), (32, 146), (29, 140)]), fill=RGBA(mix(BONE, AMBER, 0.35), 95),
           width=W(0.55), joint="curve")
    for x, y in ((39, 65), (37, 101), (41, 137), (39, 169), (42, 201), (36, 217)):
        d.line(P([(x - 1, y), (x + 0.6, y + 3), (x + 2.2, y + 1)]),
               fill=RGBA(INK, 160), width=W(0.4))
    # narrow fracture running across the blade
    draw_crack(d, [(31, 112), (36, 118), (33, 125), (40, 131), (37, 136)],
               width=1.0, alpha=200, hl_alpha=65)
    # old wine-dark residue near the guard
    stain = Image.new("L", hi.size, 0)
    ImageDraw.Draw(stain).ellipse(B(34, 208, 13, 22), fill=110)
    hi = paint_mask(hi, intersect_mask(blur_mask(stain, 7 * SS), bmask),
                    mix(WINE, INK, 0.25), 0.34)
    d = ImageDraw.Draw(hi)
    # scratches in the steel, mostly along the length
    for _ in range(16):
        x1 = rng.uniform(25, 43)
        y1 = rng.uniform(30, 221)
        l = rng.uniform(3, 17)
        d.line(P([(x1, y1), (x1 + rng.uniform(-1.8, 1.8), y1 - l)]),
               fill=RGBA(mix(BONE, CANDLE, 0.25), rng.randint(20, 70)),
               width=W(rng.choice([0.35, 0.45, 0.6])))
    # tiny glints along the cutting edge
    for y in (54, 90, 156, 194):
        d.line(P([(43, y), (42, y + 5)]), fill=RGBA(CANDLE, 145), width=W(0.5))

    # broken guard / scissor screw at base
    guard = [(17, 225), (25, 223), (31, 226), (43, 222), (49, 226),
             (43, 231), (34, 230), (27, 233), (21, 230)]
    d.polygon(P(guard), fill=RGBA(mix(GOLD, INK, 0.30)))
    d.line(P([(17, 225), (25, 223), (31, 226), (43, 222), (49, 226)]),
           fill=RGBA(mix(AMBER, CANDLE, 0.25), 190), width=W(0.8), joint="curve")
    d.line(P([(21, 230), (29, 227), (39, 229), (45, 227)]),
           fill=RGBA(INK, 160), width=W(0.8), joint="curve")
    # screw head with a turned slot
    d.ellipse(B(32, 227, 4.6, 3.5), fill=RGBA(mix(GOLD, AMBER, 0.16)))
    d.ellipse(B(32, 227, 3.0, 2.2), fill=RGBA(mix(GOLD, INK, 0.22)))
    d.line(P([(29.5, 226.2), (34.6, 227.7)]), fill=RGBA(INK, 180), width=W(0.5))
    d.arc(B(32, 227, 4.4, 3.2), 190, 330, fill=RGBA(CANDLE, 120), width=W(0.4))
    # leather-wrapped handle
    grip = [(27, 232), (38, 231), (37, 246), (35, 254), (28, 254), (25, 246)]
    d.polygon(P(grip), fill=RGBA(mix(WINE, INK, 0.55)))
    hi = gradient_mask(hi, polygon_mask(hi.size, grip),
                       mix(WINE, INK, 0.67), mix(WINE, EMBER, 0.20), "h", opacity=0.45)
    d = ImageDraw.Draw(hi)
    for yy in (236, 241, 246, 251):
        d.line(P([(26, yy), (37, yy - 1)]), fill=RGBA(mix(GOLD, AMBER, 0.25), 135),
               width=W(0.45))
        d.line(P([(27, yy + 1), (36, yy)]), fill=RGBA(INK, 100), width=W(0.3))
    # pommel / lower cap, touching the pivot at bottom-centre (32, 256)
    d.ellipse(B(32, 254, 5.2, 4.2), fill=RGBA(mix(GOLD, INK, 0.18)))
    d.ellipse(B(31.1, 253.1, 2.2, 1.5), fill=RGBA(mix(AMBER, CANDLE, 0.25), 190))
    d.line(P([(32, 253), (32, 256)]), fill=RGBA(mix(GOLD, AMBER, 0.3), 230),
           width=W(1.6))
    d.ellipse(B(32, 255.8, 2.2, 1.4), fill=RGBA(mix(GOLD, INK, 0.25)))

    out = finish_sprite(hi, (Wt, Ht), seed, contour=2, rim=True, rim_strength=130,
                        scratches=12)
    # Re-assert the cutting edge at final resolution: a clean glint.
    dd = ImageDraw.Draw(out)
    edge = [(41, 13), (43, 48), (41, 79), (44, 112), (42, 145), (44, 178),
            (42, 208), (41, 223)]
    dd.line(edge, fill=RGBA(mix(CANDLE, PORCELAIN, 0.35), 150), width=1)
    dd.line([(41, 13), (43, 48), (41, 79)], fill=RGBA(CANDLE, 100), width=1)
    return out


# ----------------------------------------------------------------------------
# PLAYER: dash silhouette
# ----------------------------------------------------------------------------

def make_silhouette() -> Image.Image:
    Wt, Ht = 256, 320
    scale = 4
    m = Image.new("L", (Wt * scale, Ht * scale), 0)
    md = ImageDraw.Draw(m)

    def poly(pts):
        md.polygon(P(pts, s=scale), fill=255)

    def ell(cx, cy, rx, ry, rot=0.0):
        md.polygon(P(ellipse_points(cx, cy, rx, ry, rot, n=64), s=scale), fill=255)

    def capsule(a, b, ra, rb):
        ax, ay = a
        bx, by = b
        dx, dy = bx - ax, by - ay
        l = math.hypot(dx, dy) or 1
        nx, ny = -dy / l, dx / l
        pts = [(ax + nx * ra, ay + ny * ra), (bx + nx * rb, by + ny * rb),
               (bx - nx * rb, by - ny * rb), (ax - nx * ra, ay - ny * ra)]
        poly(pts)
        ell(ax, ay, ra, ra)
        ell(bx, by, rb, rb)

    # pose: low, forward, blade drawn high, scarf whipping back
    # head, neck and spiked collar
    ell(125, 91, 25, 31, -0.10)
    poly([(117, 114), (134, 112), (138, 126), (119, 129), (112, 123)])
    poly([(106, 121), (117, 115), (126, 123), (120, 134), (108, 130)])
    poly([(135, 116), (149, 122), (151, 136), (137, 128), (128, 134)])

    # torso and ragged coat
    poly([(95, 127), (112, 119), (141, 118), (157, 128), (163, 145),
          (152, 159), (151, 176), (157, 194), (145, 211), (115, 216),
          (95, 204), (91, 185), (84, 168), (89, 149)])
    # coat tails / motion fins
    poly([(91, 196), (73, 215), (58, 239), (65, 250), (82, 224), (98, 214)])
    poly([(147, 197), (163, 217), (176, 240), (181, 245), (177, 221),
          (164, 204), (154, 203)])
    poly([(105, 207), (98, 229), (88, 249), (99, 236), (109, 220)])
    # legs: back and front, with visible spherical joints
    capsule((111, 207), (92, 246), 15, 11)
    ell(92, 246, 12, 12)
    capsule((92, 246), (101, 284), 10, 8)
    ell(101, 284, 9, 9)
    ell(147, 207, 13, 13)
    capsule((146, 208), (164, 245), 15, 11)
    ell(165, 245, 11.5, 11.5)
    capsule((165, 245), (177, 284), 9, 8)
    ell(177, 284, 9, 9)
    # boots, one toe left, one toe right
    poly([(92, 281), (103, 283), (105, 292), (113, 299), (105, 305),
          (88, 303), (79, 311), (68, 306), (82, 298), (90, 289)])
    poly([(168, 280), (181, 284), (197, 292), (211, 297), (215, 303),
          (201, 307), (182, 306), (167, 310), (159, 300), (168, 293)])
    # arms and ball joints
    ell(100, 139, 10.5, 10.5)
    capsule((99, 140), (76, 162), 10, 8)
    ell(76, 162, 8.5, 8.5)
    capsule((76, 162), (66, 190), 8, 6.5)
    ell(66, 190, 8, 8)
    capsule((66, 191), (57, 201), 7, 4.5)
    ell(156, 139, 10.5, 10.5)
    capsule((155, 139), (181, 160), 10, 8)
    ell(181, 160, 8.5, 8.5)
    capsule((181, 160), (197, 188), 8, 7)
    ell(199, 192, 8, 8)
    # fingers / sword hand
    capsule((199, 192), (207, 199), 6, 4.5)
    capsule((199, 193), (205, 205), 5, 4)
    capsule((199, 192), (193, 203), 5, 3.5)
    # sword: a long dark shard from the fist to upper-right
    poly([(196, 198), (205, 201), (207, 192), (214, 183), (221, 151),
          (228, 121), (232, 91), (237, 66), (235, 58), (226, 80),
          (218, 109), (210, 141), (200, 171), (191, 191)])
    # guard and hilt nub
    poly([(190, 191), (201, 202), (211, 197), (207, 190), (199, 188)])
    poly([(194, 199), (190, 207), (195, 211), (201, 201)])
    # scarf: two torn banners trailing back-left
    poly([(112, 122), (96, 119), (78, 127), (61, 125), (45, 136),
          (29, 134), (18, 143), (29, 150), (47, 142), (63, 148),
          (81, 137), (98, 142), (111, 133)])
    poly([(108, 131), (92, 139), (81, 155), (69, 168), (58, 166),
          (47, 181), (35, 179), (28, 188), (43, 190), (55, 181),
          (66, 186), (77, 171), (90, 158), (103, 146)])
    poly([(139, 122), (152, 128), (167, 126), (183, 135), (197, 133),
          (211, 143), (202, 150), (186, 145), (170, 148), (154, 137),
          (139, 134)])
    # tiny ragged ribbons torn from the shoulders
    poly([(88, 151), (79, 160), (84, 169), (76, 179), (87, 175), (89, 162)])
    poly([(159, 151), (169, 160), (164, 169), (173, 176), (160, 173),
          (156, 162)])
    # marionette strings, cut and curling away
    for pts, wd in (
        ([(123, 60), (131, 38), (142, 21), (151, 12)], 1.4),
        ([(138, 70), (151, 54), (165, 47), (179, 38)], 1.0),
        ([(101, 135), (83, 110), (74, 88)], 0.9),
    ):
        md.line(P(pts, s=scale), fill=255, width=W(wd, scale), joint="curve")

    # downsample, soften and flatten to one dark translucent colour
    mask = m.resize((Wt, Ht), Image.Resampling.LANCZOS)
    mask = mask.filter(ImageFilter.GaussianBlur(0.55))
    alpha = np.asarray(mask).astype(np.float32) * 0.85
    arr = np.empty((Ht, Wt, 4), dtype=np.uint8)
    col = mix(DEEP, SLATE, 0.72)
    arr[..., :3] = col
    arr[..., 3] = np.clip(alpha, 0, 217).astype(np.uint8)
    # Keep the form homogeneous, but add a whisper of edge granulation.
    im = Image.fromarray(arr, "RGBA")
    return im


# ----------------------------------------------------------------------------
# UI: sewn heart
# ----------------------------------------------------------------------------

def heart_outline_points():
    """A slightly handmade classic heart, in final target coordinates."""
    pts = []
    n = 420
    for i in range(n):
        t = math.tau * i / n
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        # barely perceptible handmade asymmetry: left lobe a touch fuller
        x *= 1.0 + 0.012 * math.sin(t + 0.8)
        y += 0.18 * math.sin(3 * t + 0.4)
        # rotate the whole heart slightly (2.5 degrees), a little off-axis
        a = math.radians(-2.8)
        xr = x * math.cos(a) - y * math.sin(a)
        yr = x * math.sin(a) + y * math.cos(a)
        pts.append((64.0 + xr * 3.30, 59.8 - yr * 3.30))
    return pts


def scale_points(points, factor, center=(64.0, 67.0)):
    cx, cy = center
    return [(cx + (x - cx) * factor, cy + (y - cy) * factor) for x, y in points]


def heart_shape_mask(size, points):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).polygon(P(points), fill=255)
    return m


def draw_heart(level: int) -> Image.Image:
    """level 0..4. 4=full, 3=upper quarter empty, etc."""
    Wt, Ht = 128, 128
    hi = Image.new("RGBA", (Wt * SS, Ht * SS), (0, 0, 0, 0))
    seed = SEED + 400 + level
    rng = random.Random(seed)
    outer = heart_outline_points()
    inner = scale_points(outer, 0.928, center=(64.0, 66.5))
    # Shift the inner border slightly to keep the gold rim even at the bottom.
    inner = [(x, y - 0.2) for x, y in inner]
    outer_mask = heart_shape_mask(hi.size, outer)
    inner_mask = heart_shape_mask(hi.size, inner)
    bbox = inner_mask.getbbox()
    bx0, by0, bx1, by1 = [v / SS for v in bbox]

    # outer gold / tarnish body
    d = ImageDraw.Draw(hi)
    base_gold = mix(GOLD, AMBER, 0.14) if level > 0 else mix(GOLD, INK, 0.45)
    d.polygon(P(outer), fill=RGBA(base_gold))
    # make the gold border shaded and antique
    gold_mask = ImageChops.subtract(outer_mask, inner_mask)
    hi = gradient_mask(hi, gold_mask, mix(GOLD, CANDLE, 0.25), mix(GOLD, INK, 0.36),
                       "diag", opacity=0.55)
    gold_hi = Image.new("L", hi.size, 0)
    ImageDraw.Draw(gold_hi).polygon(P([(21, 51), (49, 23), (72, 24), (35, 60)]),
                                    fill=85)
    hi = paint_mask(hi, intersect_mask(gold_hi, gold_mask),
                    mix(CANDLE, GOLD, 0.30), 0.5)
    # dark inner cavity / fabric lining
    cavity = mix(INK, DEEP, 0.52) if level > 0 else mix(INK, DEEP, 0.80)
    hi = paint_mask(hi, inner_mask, cavity, 1.0)
    # inner shadow just inside the gold frame
    rim_shadow = ImageChops.subtract(inner_mask,
                                     heart_shape_mask(hi.size, scale_points(inner, 0.82,
                                                                            center=(64.0, 66.5))))
    rim_shadow = rim_shadow.filter(ImageFilter.GaussianBlur(2.0 * SS))
    hi = paint_mask(hi, rim_shadow, mix(INK, DEEP, 0.2), 0.48)
    # soft, mottled plush texture inside the empty cavity
    stain = Image.new("L", hi.size, 0)
    sd = ImageDraw.Draw(stain)
    sd.ellipse(B(84, 88, 32, 26), fill=55)
    sd.ellipse(B(46, 52, 24, 18), fill=32)
    hi = paint_mask(hi, intersect_mask(blur_mask(stain, 7 * SS), inner_mask),
                    mix(SLATE, WINE, 0.18), 0.30)
    d = ImageDraw.Draw(hi)

    # ---- dark cavity top stitching / old seams ----------------------------
    # vertical repaired seam, off-centre, so the heart feels handmade
    seam = [(61, 38), (60, 50), (62, 61), (60, 72), (63, 86)]
    d.line(P(seam), fill=RGBA(mix(INK, WINE, 0.15), 170), width=W(0.8), joint="curve")
    d.line(P([(x + 0.9, y) for x, y in seam]), fill=RGBA(mix(BONE, WINE, 0.35), 48),
           width=W(0.4), joint="curve")
    for k in range(4):
        y = 45 + k * 9
        d.line(P([(57, y + 2), (64, y - 2)]), fill=RGBA(mix(BONE, GOLD, 0.30), 95),
               width=W(0.7))
        d.line(P([(57, y - 2), (64, y + 2)]), fill=RGBA(mix(BONE, GOLD, 0.30), 80),
               width=W(0.6))
    # tiny cloth weave embossing in the empty region
    for _ in range(20):
        x = rng.uniform(bx0 + 7, bx1 - 7)
        y = rng.uniform(by0 + 7, by1 - 5)
        d.line(P([(x, y), (x + rng.uniform(-2, 2), y + rng.uniform(1, 3))]),
               fill=RGBA(mix(SLATE, BONE, 0.2), rng.randint(10, 30)), width=W(0.3))

    # ---- blood fill -------------------------------------------------------
    if level > 0:
        hh = by1 - by0
        if level >= 4:
            fill_mask = inner_mask.copy()
            surface_y = by0 + 4.0
        else:
            frac_empty = (4 - level) / 4.0
            surface_y = by0 + hh * frac_empty
            below = Image.new("L", hi.size, 0)
            bd = ImageDraw.Draw(below)
            wave = []
            for i in range(0, Wt + 1, 4):
                yy = surface_y + 1.2 * math.sin(i * 0.28 + level * 1.7) + \
                     0.8 * math.sin(i * 0.11 + 0.5)
                wave.append((i, yy))
            wave += [(Wt, Ht), (0, Ht)]
            bd.polygon(P(wave), fill=255)
            fill_mask = intersect_mask(inner_mask, below)
        hi = gradient_mask(hi, fill_mask, mix(WINE, EMBER, 0.38),
                           mix(WINE, EMBER, 0.72), "v", opacity=1.0)
        # wet inner glow, kept inside the liquid silhouette
        glow_layer = radial_glow_layer(hi.size, 65 * SS,
                                       (max(by0, surface_y) + 30) * SS,
                                       47 * SS, 42 * SS,
                                       mix(EMBER, AMBER, 0.55), 60, 2.2)
        glow_alpha = ImageChops.multiply(glow_layer.getchannel("A"), fill_mask)
        glow_layer.putalpha(glow_alpha)
        hi = Image.alpha_composite(hi, glow_layer)
        # mask the glow back to the filled cavity
        # (the glow is subtle enough that its falloff on empty rim is intentional)
        d = ImageDraw.Draw(hi)
        # dark depth at the bottom point
        depth = Image.new("L", hi.size, 0)
        ImageDraw.Draw(depth).ellipse(B(66, 111, 35, 21), fill=90)
        hi = paint_mask(hi, intersect_mask(blur_mask(depth, 6 * SS), fill_mask),
                        mix(INK, WINE, 0.24), 0.35)
        d = ImageDraw.Draw(hi)
        # surface glint / meniscus
        if level < 4:
            for i in range(0, Wt, 2):
                yy = surface_y + 1.2 * math.sin(i * 0.28 + level * 1.7) + \
                     0.8 * math.sin(i * 0.11 + 0.5)
                # only above actual heart interior is clipped visually by line below
                if inner_mask.getpixel((int(i * SS), int(yy * SS))) > 80:
                    d.line(P([(i, yy), (i + 2.0, yy + 0.25)]),
                           fill=RGBA(mix(CANDLE, EMBER, 0.28), 155), width=W(0.55))
        # dark fabric rim where the liquid meets the empty upper part
        if level < 4:
            for i in range(0, Wt, 4):
                yy = surface_y + 1.2 * math.sin(i * 0.28 + level * 1.7) + \
                     0.8 * math.sin(i * 0.11 + 0.5)
                if inner_mask.getpixel((int(i * SS), int(yy * SS))) > 80:
                    d.line(P([(i, yy + 0.6), (i + 3, yy + 0.8)]),
                           fill=RGBA(mix(INK, WINE, 0.2), 100), width=W(0.7))
        # little stitched repair on the fill, plus faint ember bubbles
        for (bx, by, br) in ((39, 83, 1.0), (84, 96, 0.8), (52, 104, 0.7),
                             (76, 74, 0.6), (43, 66, 0.5)):
            d.ellipse(B(bx, by, br, br), fill=RGBA(mix(CANDLE, EMBER, 0.35), 55))
        d.line(P([(88, 63), (84, 68), (89, 73)]), fill=RGBA(mix(INK, WINE, 0.2), 45),
               width=W(0.5), joint="curve")
        # specular highlight on the upper left of the liquid/full heart
        hl = Image.new("L", hi.size, 0)
        hd = ImageDraw.Draw(hl)
        hd.ellipse(B(42, 48, 10, 16), fill=90)
        hd.ellipse(B(36, 50, 4, 7), fill=50)
        hi = paint_mask(hi, intersect_mask(blur_mask(hl, 2.2 * SS), fill_mask),
                        mix(CANDLE, PORCELAIN, 0.3), 0.38)
        d = ImageDraw.Draw(hi)

    # ---- gold border engraving / scratches --------------------------------
    # thin inner bright edge
    d.line(P(inner + [inner[0]]), fill=RGBA(mix(GOLD, CANDLE, 0.38), 145),
           width=W(0.6), joint="curve")
    d.line(P(outer + [outer[0]]), fill=RGBA(mix(INK, GOLD, 0.30), 145),
           width=W(0.8), joint="curve")
    # chips / pitting in the gilding
    for _ in range(14 if level > 0 else 9):
        ang_idx = rng.randrange(len(outer))
        x, y = outer[ang_idx]
        x = 64 + (x - 64) * rng.uniform(0.90, 0.99)
        y = 59 + (y - 59) * rng.uniform(0.90, 0.99)
        d.ellipse(B(x, y, rng.uniform(0.6, 1.8), rng.uniform(0.4, 1.1)),
                  fill=RGBA(mix(INK, GOLD, 0.24), rng.randint(80, 170)))
    # Border stitches are drawn on a separate layer and clipped to the heart
    # so no thread can leak into the transparent corners.
    stitch_layer = Image.new("RGBA", hi.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(stitch_layer)
    n = len(outer)
    stitch_count = 15
    for k in range(stitch_count):
        i = int((k + 0.4) * n / stitch_count) % n
        x, y = outer[i]
        x2, y2 = outer[(i + 5) % n]
        tx, ty = x2 - x, y2 - y
        l = math.hypot(tx, ty) or 1.0
        tx, ty = tx / l, ty / l
        nx, ny = -ty, tx
        f = 0.952 if level > 0 else 0.944
        cx = 64 + (x - 64) * f
        cy = 66 + (y - 66) * f
        if level == 0 and k > 10:
            continue
        st = 2.9
        thread = mix(BONE, CANDLE, 0.20) if level > 0 else mix(BONE, SLATE, 0.28)
        # fine dark bed, then a large, clearly pale cross stitch
        sd.line(P([(cx - tx * st - nx * st, cy - ty * st - ny * st),
                   (cx + tx * st + nx * st, cy + ty * st + ny * st)]),
                fill=RGBA(INK, 115), width=W(0.75))
        sd.line(P([(cx - tx * st + nx * st, cy - ty * st + ny * st),
                   (cx + tx * st - nx * st, cy + ty * st - ny * st)]),
                fill=RGBA(INK, 100), width=W(0.7))
        sd.line(P([(cx - tx * st - nx * st, cy - ty * st - ny * st),
                   (cx + tx * st + nx * st, cy + ty * st + ny * st)]),
                fill=RGBA(thread, 235), width=W(0.92))
        sd.line(P([(cx - tx * st + nx * st, cy - ty * st + ny * st),
                   (cx + tx * st - nx * st, cy + ty * st - ny * st)]),
                fill=RGBA(mix(thread, GOLD, 0.15), 220), width=W(0.78))
        sd.ellipse(B(cx, cy, 0.65, 0.65), fill=RGBA(INK, 120))
    clipped = ImageChops.multiply(stitch_layer.getchannel("A"), outer_mask)
    stitch_layer.putalpha(clipped)
    hi = Image.alpha_composite(hi, stitch_layer)
    d = ImageDraw.Draw(hi)

    # ---- empty / broken state --------------------------------------------
    if level == 0:
        # tarnish dimming the border
        tarnish = Image.new("L", hi.size, 0)
        td = ImageDraw.Draw(tarnish)
        td.ellipse(B(83, 51, 31, 20), fill=75)
        td.ellipse(B(48, 93, 22, 28), fill=55)
        hi = paint_mask(hi, intersect_mask(blur_mask(tarnish, 6 * SS), outer_mask),
                        mix(TEAL, INK, 0.42), 0.34)
        d = ImageDraw.Draw(hi)
        # major crack through the empty heart
        draw_crack(d, [(68, 34), (64, 45), (68, 53), (61, 64), (66, 74),
                       (60, 84), (64, 96), (59, 108)],
                   dark=mix(INK, BONE, 0.23), highlight=mix(BONE, SLATE, 0.30),
                   width=1.4, alpha=215, hl_alpha=125)
        draw_crack(d, [(66, 74), (74, 81), (71, 90), (80, 96)],
                   width=0.9, alpha=155, hl_alpha=70)
        d.line(P([(45, 58), (41, 66), (44, 75)]), fill=RGBA(mix(SLATE, BONE, 0.25), 95),
               width=W(0.6), joint="curve")
        # a rusted needle hole at the top notch
        d.ellipse(B(64, 33, 2.4, 2.1), fill=RGBA(INK, 180))
        d.arc(B(64, 33, 2.4, 2.1), 190, 335, fill=RGBA(mix(GOLD, BONE, 0.2), 100),
              width=W(0.5))
        # a broken, unraveled seam at the bottom point
        d.line(P([(58, 109), (54, 115), (56, 120)]),
               fill=RGBA(mix(BONE, WINE, 0.2), 100), width=W(0.55), joint="curve")
        # dirt in the cracks
        d.ellipse(B(63, 64, 1.4, 1.8), fill=RGBA(INK, 95))

    # dark outside contour and a final watercolour pass
    out = hi.resize((Wt, Ht), Image.Resampling.LANCZOS).convert("RGBA")
    out = add_ink_outline(out, thickness=2, alpha=255, soft=0.25)
    out = apply_watercolor(out, seed + 91, grain=0.028, blotch=0.05,
                           speckle=0.0012, edge_jitter=1.2)
    if level == 0:
        # Loose thread is added after the outline so it stays a single strand,
        # not a thick black nub.
        dd = ImageDraw.Draw(out)
        dd.line([(64, 112), (67, 120), (64, 125)],
                fill=RGBA(mix(BONE, GOLD, 0.3), 195), width=1)
        dd.line([(67, 120), (71, 124)], fill=RGBA(BONE, 150), width=1)
        dd.line([(67, 120), (68, 126)], fill=RGBA(BONE, 115), width=1)
        dd.line([(64, 125), (61, 126)], fill=RGBA(BONE, 100), width=1)
        dd.ellipse([62, 110, 66, 114], outline=RGBA(mix(GOLD, BONE, 0.3), 130), width=1)
    return out


# ----------------------------------------------------------------------------
# UI: stretchable dark hint frame
# ----------------------------------------------------------------------------

def make_frame() -> Image.Image:
    Wt, Ht = 512, 160
    hi = Image.new("RGBA", (Wt * SS, Ht * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(hi)
    seed = SEED + 410
    rng = random.Random(seed)

    # drop shadow inside the canvas
    sh = Image.new("L", hi.size, 0)
    ImageDraw.Draw(sh).polygon(P([(27, 22), (487, 22), (500, 34), (500, 137),
                                  (487, 151), (24, 151), (12, 138), (12, 34)]),
                               fill=95)
    hi = paint_mask(hi, blur_mask(sh, 5 * SS), INK, 0.62)
    d = ImageDraw.Draw(hi)

    panel = [(26, 12), (487, 12), (501, 26), (501, 134), (487, 148),
             (25, 148), (11, 134), (11, 26)]
    d.polygon(P(panel), fill=RGBA(DEEP))
    pmask = polygon_mask(hi.size, panel)
    hi = gradient_mask(hi, pmask, mix(SLATE, DEEP, 0.36), mix(INK, DEEP, 0.44),
                       "v", opacity=0.53)
    # subtle soot/amber atmosphere inside the panel
    inner = Image.new("L", hi.size, 0)
    idd = ImageDraw.Draw(inner)
    idd.rectangle(B(256, 80, 235, 57), fill=255)
    tint = Image.new("L", hi.size, 0)
    td = ImageDraw.Draw(tint)
    td.ellipse(B(256, 121, 200, 47), fill=44)
    td.ellipse(B(74, 61, 80, 53), fill=35)
    td.ellipse(B(437, 95, 96, 48), fill=28)
    hi = paint_mask(hi, intersect_mask(blur_mask(tint, 12 * SS), pmask),
                    mix(AMBER, WINE, 0.38), 0.36)
    # panel edge highlights: cool top bevel, warm bottom shadow
    d = ImageDraw.Draw(hi)
    d.line(P([(27, 13), (486, 13)]), fill=RGBA(mix(AMBER, BONE, 0.30), 70), width=W(0.7))
    d.line(P([(12, 27), (12, 133)]), fill=RGBA(mix(TEAL, BONE, 0.25), 50), width=W(0.6))
    d.line(P([(25, 147), (486, 147)]), fill=RGBA(INK, 190), width=W(1.0))
    d.line(P([(500, 27), (500, 134)]), fill=RGBA(mix(AMBER, INK, 0.30), 60), width=W(0.7))
    # faint old stains / soot brushing
    stain = Image.new("L", hi.size, 0)
    sd = ImageDraw.Draw(stain)
    sd.ellipse(B(154, 122, 88, 28), fill=55)
    sd.ellipse(B(400, 38, 72, 22), fill=35)
    hi = paint_mask(hi, intersect_mask(blur_mask(stain, 9 * SS), pmask),
                    mix(WINE, INK, 0.25), 0.26)
    d = ImageDraw.Draw(hi)

    # ---- gold frame -------------------------------------------------------
    # Frame geometry is deliberately straight in the middle so simple
    # horizontal stretching keeps the border clean.
    gold_outer = mix(GOLD, AMBER, 0.12)
    for inset, op, wd in ((22, 255, 2.0), (27, 160, 0.8), (29, 110, 0.5)):
        col = mix(gold_outer, INK, 0.35) if inset == 27 else gold_outer
        x0, x1 = inset, Wt - inset
        y0, y1 = inset + 2, Ht - inset - 2
        d.line(P([(x0 + 11, y0), (x1 - 11, y0)]), fill=RGBA(col, op), width=W(wd))
        d.line(P([(x0 + 11, y1), (x1 - 11, y1)]), fill=RGBA(col, op), width=W(wd))
        d.line(P([(x0, y0 + 11), (x0, y1 - 11)]), fill=RGBA(col, op), width=W(wd))
        d.line(P([(x1, y0 + 11), (x1, y1 - 11)]), fill=RGBA(col, op), width=W(wd))
    # bright gold top edges and shadowed underside
    d.line(P([(34, 23), (478, 23)]), fill=RGBA(mix(GOLD, CANDLE, 0.30), 150), width=W(0.4))
    d.line(P([(34, 136), (478, 136)]), fill=RGBA(mix(GOLD, INK, 0.35), 165), width=W(0.6))
    # corner brackets and little scrolls, mirrored at all four corners
    corner_curves = [
        [(73, 25), (53, 26), (38, 31), (31, 43), (33, 54), (42, 58), (50, 51),
         (46, 44), (38, 42), (36, 49)],
        [(71, 33), (56, 34), (45, 42), (49, 50)],
        [(58, 27), (53, 34), (60, 39), (66, 33)],
    ]
    for cy in (0, 1):
        for cx in (0, 1):
            for curve_i, curve in enumerate(corner_curves):
                pts = [(Wt - x, y) if cx else (x, y) for x, y in curve]
                pts = [(x, Ht - y) if cy else (x, y) for x, y in pts]
                if curve_i == 0:
                    d.line(P(pts), fill=RGBA(mix(INK, GOLD, 0.24)), width=W(3.0),
                           joint="curve")
                    d.line(P(pts), fill=RGBA(gold_outer, 235), width=W(1.8),
                           joint="curve")
                    d.line(P([(x - 0.8, y - 0.8) for x, y in pts]),
                           fill=RGBA(mix(GOLD, CANDLE, 0.25), 100), width=W(0.5),
                           joint="curve")
                else:
                    d.line(P(pts), fill=RGBA(mix(GOLD, INK, 0.20), 195), width=W(1.0),
                           joint="curve")
                    d.line(P(pts), fill=RGBA(mix(AMBER, CANDLE, 0.22), 100),
                           width=W(0.45), joint="curve")
            # tiny gold leaf / pin at each corner
            lx, ly = (57, 30) if not cx else (Wt - 57, 30)
            ly = ly if not cy else Ht - ly
            leaf = [(lx, ly - 4), (lx + 4, ly), (lx, ly + 4), (lx - 4, ly)]
            d.polygon(P(leaf), fill=RGBA(mix(GOLD, AMBER, 0.25), 220))
            d.line(P([(lx - 4, ly), (lx + 4, ly)]), fill=RGBA(INK, 105), width=W(0.45))
            d.ellipse(B(lx, ly, 1.1, 1.1), fill=RGBA(mix(CANDLE, GOLD, 0.3), 160))
    # two pairs of small studs along the long rails, confined to the ends
    for sx in (90, 422):
        for sy in (22.0, 138.0):
            d.ellipse(B(sx, sy, 2.5, 2.5), fill=RGBA(mix(GOLD, INK, 0.25)))
            d.ellipse(B(sx - 0.6, sy - 0.8, 1.0, 0.9), fill=RGBA(CANDLE, 125))
    # short rosette / diamond at the left and right centre (kept away from middle)
    for side in (-1, 1):
        x = 256 + side * 222
        d.line(P([(x, 60), (x + 6, 80), (x, 100), (x - 6, 80), (x, 60)]),
               fill=RGBA(mix(INK, GOLD, 0.38), 140), width=W(0.7), joint="curve")
        d.line(P([(x, 61), (x + 5, 80), (x, 99), (x - 5, 80), (x, 61)]),
               fill=RGBA(mix(GOLD, AMBER, 0.2), 95), width=W(0.4), joint="curve")
        d.ellipse(B(x, 80, 1.8, 1.8), fill=RGBA(mix(GOLD, BONE, 0.3), 120))

    # ---- age, chips, scratches, dust --------------------------------------
    # chipped/lost gilding
    for _ in range(20):
        side = rng.randrange(4)
        if side in (0, 1):
            x = rng.uniform(45, 467)
            y = rng.choice([22, 23, 137, 138]) + rng.uniform(-1, 1)
        else:
            x = rng.choice([22, 23, 488, 489]) + rng.uniform(-1, 1)
            y = rng.uniform(43, 117)
        d.ellipse(B(x, y, rng.uniform(0.8, 2.8), rng.uniform(0.5, 1.2)),
                  fill=RGBA(mix(DEEP, INK, 0.35), rng.randint(120, 230)))
    # pale worn metal glints and dark scratches
    for _ in range(70):
        x = rng.uniform(16, 497)
        y = rng.uniform(17, 143)
        d.line(P([(x, y), (x + rng.uniform(-7, 7), y + rng.uniform(-2, 2))]),
               fill=RGBA(mix(BONE, AMBER, 0.35), rng.randint(12, 42)), width=W(0.35))
    for _ in range(16):
        x = rng.uniform(20, 492)
        y = rng.uniform(20, 140)
        d.line(P([(x, y), (x + rng.uniform(-11, 11), y + rng.uniform(-3, 3))]),
               fill=RGBA(INK, rng.randint(35, 90)), width=W(0.5))
    # a few pinprick holes in the velvet
    for _ in range(24):
        x = rng.uniform(39, 474)
        y = rng.uniform(33, 128)
        d.ellipse(B(x, y, rng.uniform(0.4, 1.1), rng.uniform(0.3, 0.8)),
                  fill=RGBA(INK, rng.randint(40, 110)))

    out = hi.resize((Wt, Ht), Image.Resampling.LANCZOS).convert("RGBA")
    out = add_ink_outline(out, thickness=2, alpha=255, soft=0.30)
    out = apply_watercolor(out, seed + 17, grain=0.038, blotch=0.045,
                           speckle=0.0012, edge_jitter=1.0)
    # Last tiny glints on the gold (outside texture pass).
    dd = ImageDraw.Draw(out)
    for pts, aa in (([(34, 23), (150, 23)], 55),
                    ([(365, 137), (478, 137)], 30),
                    ([(22, 43), (22, 88)], 38)):
        dd.line(pts, fill=RGBA(mix(CANDLE, GOLD, 0.25), aa), width=1)
    return out


# ----------------------------------------------------------------------------
# FX
# ----------------------------------------------------------------------------

def bezier(p0, p1, p2, p3, t):
    u = 1.0 - t
    return (u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
            u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1])


def add_polygon_mask_hr(size, target_points, color, opacity=1.0):
    lay = Image.new("RGBA", size, color + (0,))
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).polygon(P(target_points), fill=int(255 * opacity))
    lay.putalpha(m)
    return lay


def make_slash() -> Image.Image:
    Wt = Ht = 256
    hi = Image.new("RGBA", (Wt * SS, Ht * SS), (0, 0, 0, 0))
    seed = SEED + 501
    rng = random.Random(seed)

    # Cubic sweep, with a tapered hand-drawn brush body. The strong bow makes
    # a crescent rather than a leaf.
    p0, p1, p2, p3 = (31, 224), (63, 94), (173, 62), (236, 33)
    steps = 130
    dense = [bezier(p0, p1, p2, p3, i / steps) for i in range(steps + 1)]
    halfw = []
    width_controls = [0.3, 5.0, 13.0, 18.0, 14.0, 6.0, 0.15]
    wc_x = np.linspace(0, 1, len(width_controls))
    for i in range(steps + 1):
        t = i / steps
        base = float(np.interp(t, wc_x, width_controls))
        base += 1.0 * math.sin(t * 18.0 + 1.3) * (0.4 + 0.6 * math.sin(math.pi * t))
        base = max(0.15, base)
        halfw.append(base)
    normals = []
    for i in range(steps + 1):
        j0 = max(0, i - 1)
        j1 = min(steps, i + 1)
        dx = dense[j1][0] - dense[j0][0]
        dy = dense[j1][1] - dense[j0][1]
        l = math.hypot(dx, dy) or 1
        normals.append((-dy / l, dx / l))
    upper = [(x + nx * hw, y + ny * hw) for (x, y), (nx, ny), hw in zip(dense, normals, halfw)]
    lower = [(x - nx * hw, y - ny * hw) for (x, y), (nx, ny), hw in zip(dense, normals, halfw)]
    band = upper + list(reversed(lower))

    # soft outer halo / bruise of warmth
    halo = Image.new("L", hi.size, 0)
    hd = ImageDraw.Draw(halo)
    extra = 9.0
    hu = [(x + nx * (hw + extra), y + ny * (hw + extra))
          for (x, y), (nx, ny), hw in zip(dense, normals, halfw)]
    hl = [(x - nx * (hw + extra), y - ny * (hw + extra))
          for (x, y), (nx, ny), hw in zip(dense, normals, halfw)]
    hd.polygon(P(hu + list(reversed(hl))), fill=1)
    halo = blur_mask(halo, 8.0)
    hi = paint_mask(hi, halo, mix(EMBER, AMBER, 0.40), 0.22)
    # base wash, deliberately faint so the swing fades toward its inner edge
    d = ImageDraw.Draw(hi)
    d.polygon(P(band), fill=RGBA(mix(EMBER, AMBER, 0.34), 82))
    # mid-tone, biased to the outer edge
    for frac, col, op in ((0.56, mix(AMBER, EMBER, 0.34), 112),
                          (0.30, mix(AMBER, CANDLE, 0.50), 150),
                          (0.12, mix(CANDLE, PORCELAIN, 0.35), 235)):
        u2, l2 = [], []
        for (x, y), (nx, ny), hw in zip(dense, normals, halfw):
            # outer edge retains frac of the half-width, inner edge moves outward
            outer_w = hw
            inner_w = -hw + 2.0 * hw * (1.0 - frac)
            # Actually build a ribbon hugging the outer edge:
            # offsets from outer toward the inside.
            up = hw
            low = hw - 2.0 * hw * frac
            u2.append((x + nx * up, y + ny * up))
            l2.append((x + nx * low, y + ny * low))
        ribbon = u2 + list(reversed(l2))
        d.polygon(P(ribbon), fill=RGBA(col, op))
    # crisp bright outer edge, with a soft additive bloom just behind it
    d.line(P(upper), fill=RGBA(mix(CANDLE, AMBER, 0.22), 150), width=W(4.6),
           joint="curve")
    d.line(P(upper), fill=RGBA(mix(CANDLE, PORCELAIN, 0.45), 255), width=W(1.5),
           joint="curve")
    d.line(P([(x - nx * 1.0, y - ny * 1.0) for (x, y), (nx, ny) in zip(upper, normals)]),
           fill=RGBA(CANDLE, 190), width=W(0.55), joint="curve")
    # a few thin side-slip streaks and sparks
    for _ in range(5):
        t0 = rng.uniform(0.2, 0.8)
        i = int(t0 * steps)
        x, y = dense[i]
        nx, ny = normals[i]
        hw = halfw[i]
        d.line(P([(x + nx * hw * 0.4, y + ny * hw * 0.4),
                  (x - nx * hw * 0.2, y - ny * hw * 0.3)]),
               fill=RGBA(mix(AMBER, CANDLE, 0.4), rng.randint(28, 70)),
               width=W(rng.uniform(0.35, 0.55)))
    for (fx, fy, fr) in ((236, 49, 1.8), (231, 62, 1.1), (225, 34, 0.8),
                         (37, 213, 1.0), (48, 205, 0.7)):
        d.ellipse(B(fx, fy, fr, fr), fill=RGBA(CANDLE, 120))
    # roughen the inner fringe
    fringe = Image.new("L", hi.size, 0)
    fd = ImageDraw.Draw(fringe)
    for _ in range(28):
        t0 = rng.uniform(0.0, 0.95)
        i = int(t0 * steps)
        x, y = dense[i]
        nx, ny = normals[i]
        hw = halfw[i]
        ox, oy = x - nx * hw * rng.uniform(0.3, 1.0), y - ny * hw * rng.uniform(0.3, 1.0)
        fd.line(P([(ox, oy), (ox + rng.uniform(-3, 3), oy + rng.uniform(-3, 3))]),
                fill=rng.randint(30, 90), width=W(0.5))
    fringe = fringe.filter(ImageFilter.GaussianBlur(0.8 * SS))
    hi = paint_mask(hi, fringe, mix(EMBER, AMBER, 0.3), 0.22)

    out = hi.resize((Wt, Ht), Image.Resampling.LANCZOS).convert("RGBA")
    out = apply_watercolor(out, seed, grain=0.04, blotch=0.04, speckle=0.001,
                           edge_jitter=1.3)
    return out


def make_spark() -> Image.Image:
    Wt = Ht = 128
    hi = Image.new("RGBA", (Wt * SS, Ht * SS), (0, 0, 0, 0))
    seed = SEED + 502
    rng = random.Random(seed)
    cx, cy = 64.0, 64.0

    # warm amber halo, then a tighter candle halo
    hi = add_glow(hi, cx * SS, cy * SS, 58 * SS, 58 * SS,
                  mix(AMBER, EMBER, 0.26), 92, power=2.4)
    hi = add_glow(hi, cx * SS, cy * SS, 28 * SS, 28 * SS,
                  mix(AMBER, CANDLE, 0.28), 118, power=2.2)
    d = ImageDraw.Draw(hi)
    # eight uneven, needle-sharp rays
    ray_specs = [
        (90, 57, 4.2, 2.2, CANDLE),
        (45, 39, 3.7, 1.6, mix(CANDLE, AMBER, 0.22)),
        (3, 51, 4.0, 1.8, CANDLE),
        (-42, 33, 3.3, 1.5, mix(CANDLE, AMBER, 0.30)),
        (-88, 50, 3.8, 1.9, CANDLE),
        (-133, 30, 3.1, 1.4, mix(CANDLE, PORCELAIN, 0.25)),
        (178, 45, 3.5, 1.7, mix(CANDLE, AMBER, 0.15)),
        (136, 26, 2.8, 1.2, mix(AMBER, CANDLE, 0.5)),
    ]
    for ang_deg, length, base_w, tip_w, col in ray_specs:
        a = math.radians(ang_deg)
        ux, uy = math.cos(a), math.sin(a)
        nx, ny = -uy, ux
        # slightly bent / handmade spikes
        bend = rng.uniform(-1.8, 1.8)
        bx, by = cx + ux * length + nx * bend, cy + uy * length + ny * bend
        pts = [
            (cx + nx * base_w, cy + ny * base_w),
            (cx + ux * length * 0.62 + nx * (base_w * 0.5 + 0.3), cy + uy * length * 0.62 + ny * (base_w * 0.5 + 0.3)),
            (bx, by),
            (cx + ux * length * 0.58 - nx * (base_w * 0.35 + 0.3), cy + uy * length * 0.58 - ny * (base_w * 0.35 + 0.3)),
            (cx - nx * base_w, cy - ny * base_w),
        ]
        d.polygon(P(pts), fill=RGBA(col, 235))
        d.line(P([(cx + nx * base_w, cy + ny * base_w), (bx, by)]),
               fill=RGBA(mix(CANDLE, PORCELAIN, 0.25), 150), width=W(0.55))
    # bright core, deliberately uneven
    core = []
    for i in range(20):
        a = math.tau * i / 20
        r = 5.0 if i % 2 == 0 else 3.0
        core.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    d.polygon(P(core), fill=RGBA(mix(CANDLE, PORCELAIN, 0.45), 255))
    d.ellipse(B(cx, cy, 2.2, 2.6), fill=RGBA(mix(PORCELAIN, CANDLE, 0.55), 255))
    # tiny satellite sparks / dust drawn into the halo
    for (sx, sy, sr, aa) in ((89, 45, 1.2, 125), (35, 84, 0.9, 95),
                             (100, 93, 0.7, 75), (28, 39, 0.6, 65)):
        d.ellipse(B(sx, sy, sr, sr), fill=RGBA(mix(AMBER, CANDLE, 0.35), aa))
    # faint crossed horizontal/vertical flare
    d.line(P([(5, 64), (28, 64)]), fill=RGBA(AMBER, 45), width=W(0.5))
    d.line(P([(99, 64), (122, 64)]), fill=RGBA(AMBER, 40), width=W(0.5))

    out = hi.resize((Wt, Ht), Image.Resampling.LANCZOS).convert("RGBA")
    out = apply_watercolor(out, seed, grain=0.035, blotch=0.02, speckle=0.0008,
                           edge_jitter=0.8)
    return out


def make_dust() -> Image.Image:
    Wt = Ht = 96
    scale = 4
    seed = SEED + 503
    rng = random.Random(seed)
    size = (Wt * scale, Ht * scale)

    # Dense, lumpy heart of the cloud.
    m = Image.new("L", size, 0)
    md = ImageDraw.Draw(m)
    main = [(48, 55, 21, 13), (35, 53, 14, 11), (60, 51, 15, 10),
            (43, 61, 17, 9), (57, 61, 14, 8), (49, 46, 13, 9),
            (31, 59, 9, 6), (68, 58, 9, 6)]
    for cx, cy, rx, ry in main:
        md.ellipse(B(cx, cy, rx, ry, s=scale), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(1.8 * scale))
    base = np.asarray(m.resize((Wt, Ht), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0

    # Separate, thinner smoke curls. These keep the cloud from reading as one
    # blurred blob.
    w = Image.new("L", size, 0)
    wd = ImageDraw.Draw(w)
    wisp_paths = [
        ([(20, 62), (25, 54), (29, 46), (28, 38), (34, 31), (42, 29)], 4.4, 220),
        ([(69, 47), (76, 50), (79, 58), (76, 65), (70, 69)], 4.0, 210),
        ([(48, 66), (43, 73), (34, 77), (25, 75), (20, 71)], 4.6, 190),
        ([(55, 42), (60, 36), (66, 34), (70, 28)], 3.0, 180),
        ([(38, 44), (32, 41), (27, 44), (24, 49)], 2.6, 160),
        ([(63, 64), (69, 68), (73, 75)], 2.4, 145),
    ]
    for path, wdt, aa in wisp_paths:
        dense = catmull_path(path, samples=14)
        wd.line(P(dense, s=scale), fill=aa, width=W(wdt, scale), joint="curve")
    for path, wdt, aa in wisp_paths[:4]:
        dense = catmull_path(path, samples=14)
        for p in dense[::3]:
            wd.ellipse(B(p[0], p[1], wdt * 0.55, wdt * 0.48, s=scale), fill=int(aa * 0.7))
    w = w.filter(ImageFilter.GaussianBlur(2.0 * scale))
    wisps = np.asarray(w.resize((Wt, Ht), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0

    # Break the envelope with low-frequency air pockets and fine grain.
    rng_np = np.random.default_rng(seed)
    low = Image.fromarray((np.clip(rng_np.normal(0.5, 0.16, (Wt // 10 + 3, Ht // 10 + 3)),
                                   0, 1) * 255).astype(np.uint8), "L")
    low = low.resize((Wt, Ht), Image.Resampling.BICUBIC)
    pockets = np.asarray(low, dtype=np.float32) / 255.0
    grain = rng_np.normal(0, 0.045, (Ht, Wt)).astype(np.float32)
    alpha = np.clip(base * (0.40 + 0.72 * pockets) + wisps * 0.44 + grain, 0, 1)
    alpha = np.power(alpha, 1.08) * 0.68
    alpha = np.clip(alpha, 0, 1)

    # Dust colours: warm bleached top, cooler ash beneath, uneven pigment.
    yy, xx = np.mgrid[0:Ht, 0:Wt].astype(np.float32)
    warm = np.clip(1.08 - yy / Ht + 0.12 * np.sin(xx / 13.2) + 0.08 * pockets, 0, 1.3)
    base_col = mix(SLATE, BONE, 0.58)
    col = np.zeros((Ht, Wt, 3), dtype=np.float32)
    for k in range(3):
        col[..., k] = base_col[k] * (0.87 + 0.27 * warm) + \
                      AMBER[k] * 0.085 * np.clip(warm - 0.25, 0, 1)
    # light caught by the upper-left face of the cloud
    hl = np.clip(1.0 - (np.hypot(xx - 36, yy - 42) / 48.0), 0, 1) ** 1.9
    for k in range(3):
        col[..., k] += (BONE[k] - col[..., k]) * hl * 0.19
    col = np.clip(col, 0, 255)
    arr = np.dstack([col, alpha * 255]).astype(np.uint8)
    im = Image.fromarray(arr, "RGBA")

    # Sharper motes around and within the curl, plus a few pale fibres.
    d = ImageDraw.Draw(im)
    for _ in range(24):
        x = rng.uniform(12, 84)
        y = rng.uniform(18, 82)
        if im.getpixel((int(x), int(y)))[3] < 22:
            continue
        r = rng.uniform(0.4, 1.35)
        d.ellipse(B(x, y, r, r), fill=RGBA(mix(BONE, CANDLE, 0.22), rng.randint(38, 110)))
    for _ in range(6):
        x, y = rng.uniform(16, 80), rng.uniform(24, 78)
        if im.getpixel((int(x), int(y)))[3] < 20:
            continue
        x2 = x + rng.uniform(-8, 8)
        y2 = y + rng.uniform(-3, 3)
        d.line([(x, y), (x2, y2)], fill=RGBA(mix(BONE, SLATE, 0.35),
                                             rng.randint(24, 55)), width=1)
    # A whisper of warm bounce-light; no outline, dust must stay permeable.
    im = add_glow(im, 37, 39, 38, 26, mix(AMBER, CANDLE, 0.35), 18, power=2.3)
    # A few darker ash grains settle toward the base.
    im = add_glow(im, 55, 69, 35, 20, mix(SLATE, INK, 0.25), 16, power=2.1)

    im = apply_watercolor(im, seed + 3, grain=0.025, blotch=0.055,
                          speckle=0.0014, edge_jitter=1.2)
    # Round, granular silhouette without a crisp cut. Feather the outermost
    # two pixels so the corner contract (alpha=0) is always respected.
    a = np.asarray(im.getchannel("A"), dtype=np.float32)
    a = np.clip((a - 4) * 1.02, 0, 255)
    yy, xx = np.mgrid[0:Ht, 0:Wt].astype(np.float32)
    edge_x = np.clip(np.minimum(xx, Wt - 1 - xx) / 2.2, 0, 1)
    edge_y = np.clip(np.minimum(yy, Ht - 1 - yy) / 2.2, 0, 1)
    a *= edge_x * edge_y
    im.putalpha(Image.fromarray(a.astype(np.uint8), "L"))
    return im


def make_ring() -> Image.Image:
    Wt = Ht = 256
    scale = 4
    ss = Wt * scale
    seed = SEED + 504
    yy, xx = np.mgrid[0:ss, 0:ss].astype(np.float32)
    cx = cy = (ss - 1) / 2.0
    dx = (xx - cx) / scale
    dy = (yy - cy) / scale
    theta = np.arctan2(dy, dx)
    r = np.sqrt(dx * dx + dy * dy)
    radius = 99.0
    radius += 2.1 * np.sin(3.0 * theta + 0.9)
    radius += 1.2 * np.sin(7.0 * theta - 1.4)
    radius += 0.7 * np.sin(15.0 * theta + 2.2)
    radius += 0.5 * np.sin(23.0 * theta + 0.2)
    # elliptical wobble
    radius += 1.2 * (dx / (r + 1e-4)) ** 2
    thickness = 1.55 + 0.9 * (0.5 + 0.5 * np.sin(9.0 * theta + 1.6)) + \
                0.4 * np.sin(19.0 * theta - 0.7)
    d = np.abs(r - radius)
    core = np.clip(1.0 - d / np.maximum(thickness, 0.8), 0, 1.0)
    # torn / broken segments and ragged inner edge
    gap_centers = [0.7, 2.7, 4.2, 5.65]
    gap_widths = [0.045, 0.028, 0.060, 0.024]
    gap = np.ones_like(theta, dtype=np.float32)
    for gc, gw in zip(gap_centers, gap_widths):
        diff = np.arctan2(np.sin(theta - gc), np.cos(theta - gc))
        gap *= 1.0 - 0.92 * np.exp(-(diff / gw) ** 2)
    # fine high-frequency raggedness
    rng = np.random.default_rng(seed)
    noise_line = Image.fromarray((rng.normal(0.5, 0.12, (ss // 16 + 2, ss // 16 + 2))
                                 * 255).clip(0, 255).astype(np.uint8), "L")
    noise_line = noise_line.resize((ss, ss), Image.Resampling.BICUBIC)
    n = np.asarray(noise_line, dtype=np.float32) / 255.0
    gap *= np.clip(0.7 + 0.55 * n, 0, 1.0)
    a = core * gap
    # soft glow
    aa = (a * 255).clip(0, 255).astype(np.uint8)
    alpha_img = Image.fromarray(aa, "L")
    glow = alpha_img.filter(ImageFilter.GaussianBlur(5.0 * scale))
    glow = np.asarray(glow, dtype=np.float32) / 255.0
    # colour: near-white core with a pale amber falloff
    core_col = mix(CANDLE, PORCELAIN, 0.55)
    edge_col = mix(CANDLE, AMBER, 0.38)
    col = np.zeros((ss, ss, 3), dtype=np.float32)
    mixfac = np.clip(d / 5.0, 0, 1)[..., None]
    col[:] = np.asarray(core_col, dtype=np.float32) * (1 - mixfac) + \
             np.asarray(edge_col, dtype=np.float32) * mixfac
    out_a = np.clip(a * 245 + glow * 45, 0, 255)
    hdr = np.dstack([col, np.clip(out_a, 0, 255)]).astype(np.uint8)
    hi = Image.fromarray(hdr, "RGBA").resize((Wt, Ht), Image.Resampling.LANCZOS)
    # a second, much fainter inner ripple for impact debris
    d2 = Image.new("RGBA", (Wt, Ht), (0, 0, 0, 0))
    dd = ImageDraw.Draw(d2)
    for k in range(26):
        ang = math.radians(k * 360 / 26 + 4.0)
        rr = 85 + 2.0 * math.sin(3 * ang + 0.5)
        if k in (4, 12, 19):
            continue
        x = 128 + math.cos(ang) * rr
        y = 128 + math.sin(ang) * rr
        if 0 < x < 255 and 0 < y < 255:
            dd.ellipse(B(x, y, 0.7, 0.7), fill=RGBA(mix(CANDLE, AMBER, 0.25), 72))
    hi = Image.alpha_composite(hi, d2)
    # a few outward splinters
    dd = ImageDraw.Draw(hi)
    for ang_deg, length, aa2 in ((37, 8, 95), (152, 6, 70), (278, 9, 80), (320, 5, 60)):
        ang = math.radians(ang_deg)
        x0 = 128 + math.cos(ang) * 104
        y0 = 128 + math.sin(ang) * 104
        x1 = x0 + math.cos(ang) * length
        y1 = y0 + math.sin(ang) * length
        dd.line([(x0, y0), (x1, y1)], fill=RGBA(CANDLE, aa2), width=1)
    hi = apply_watercolor(hi, seed + 2, grain=0.04, blotch=0.025,
                          speckle=0.001, edge_jitter=1.2)
    return hi


def make_glow() -> Image.Image:
    Wt = Ht = 256
    yy, xx = np.mgrid[0:Ht, 0:Wt].astype(np.float32)
    cx = (Wt - 1) / 2.0
    cy = (Ht - 1) / 2.0
    r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    maxr = min(Wt, Ht) / 2.0
    t = np.clip(r / maxr, 0, 1)
    a = np.power(np.clip(1.0 - t, 0, 1), 2.25)
    a = np.where(r < 5.0, 1.0, a)
    alpha = (a * 255).clip(0, 255).astype(np.uint8)
    # candle core -> amber middle -> ember edge, all fading
    col = np.zeros((Ht, Wt, 3), dtype=np.float32)
    t0 = np.clip(r / (maxr * 0.42), 0, 1)
    c0 = np.asarray(CANDLE, dtype=np.float32)
    c1 = np.asarray(AMBER, dtype=np.float32)
    c2 = np.asarray(EMBER, dtype=np.float32)
    mid = c0[None, None, :] * (1 - t0[..., None]) + c1[None, None, :] * t0[..., None]
    t1 = np.clip((r - maxr * 0.35) / (maxr * 0.65), 0, 1)
    col = mid * (1 - t1[..., None]) + c2[None, None, :] * t1[..., None]
    arr = np.dstack([np.clip(col, 0, 255), alpha]).astype(np.uint8)
    im = Image.fromarray(arr, "RGBA")
    # very subtle soft grain so it does not band on dark scenes
    arr2 = np.asarray(im).astype(np.float32)
    rng = np.random.default_rng(SEED + 505)
    grain = rng.normal(0, 1.0, (Ht, Wt)).astype(np.float32)
    arr2[..., :3] = np.clip(arr2[..., :3] + grain[..., None] * 0.45, 0, 255)
    return Image.fromarray(np.clip(arr2, 0, 255).astype(np.uint8), "RGBA")


def make_vignette() -> Image.Image:
    Wt = Ht = 512
    yy, xx = np.mgrid[0:Ht, 0:Wt].astype(np.float32)
    cx = (Wt - 1) / 2.0
    cy = (Ht - 1) / 2.0
    nx = (xx - cx) / cx
    ny = (yy - cy) / cy
    r = np.sqrt(nx * nx + ny * ny) / math.sqrt(2.0)
    # soft, slightly irregular falloff; fully transparent at the centre
    inner, outer = 0.24, 1.0
    t = np.clip((r - inner) / (outer - inner), 0, 1)
    smooth = t * t * (3 - 2 * t)
    edge_noise = (np.sin(nx * 5.2 + ny * 2.7) * 0.012 +
                  np.sin(ny * 8.1 - nx * 3.3) * 0.008)
    a = np.clip(smooth + edge_noise * smooth, 0, 1) * 0.85
    a = np.clip(a, 0, 0.85)
    alpha = (a * 255).astype(np.uint8)
    arr = np.empty((Ht, Wt, 4), dtype=np.uint8)
    arr[..., :3] = INK
    arr[..., 3] = alpha
    # Dither the gradient very slightly to avoid banding in Unity.
    rng = np.random.default_rng(SEED + 506)
    dither = (rng.random((Ht, Wt)) - 0.5)
    band = (arr[..., 3] > 5) & (arr[..., 3] < 212)
    arr[..., 3][band] = np.clip(arr[..., 3][band].astype(np.float32) + dither[band], 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


# ----------------------------------------------------------------------------
# Asset table / build / validation / contact sheet
# ----------------------------------------------------------------------------

PLAYER_SPECS = [
    ("head.png", (160, 160), (0.50, 0.00), make_head),
    ("torso.png", (160, 208), (0.50, 0.00), make_torso),
    ("arm_upper.png", (64, 128), (0.50, 1.00), make_arm_upper),
    ("arm_lower.png", (56, 112), (0.50, 1.00), make_arm_lower),
    ("leg_upper.png", (72, 144), (0.50, 1.00), make_leg_upper),
    ("leg_lower.png", (64, 128), (0.50, 1.00), make_leg_lower),
    ("foot.png", (72, 40), (0.35, 0.70), make_foot),
    ("scarf.png", (320, 112), (0.06, 0.55), make_scarf),
    ("blade.png", (64, 256), (0.50, 0.00), make_blade),
    ("silhouette.png", (256, 320), (0.50, 0.00), make_silhouette),
]

UI_SPECS = [
    ("heart_4.png", (128, 128), (0.50, 0.50), lambda: draw_heart(4)),
    ("heart_3.png", (128, 128), (0.50, 0.50), lambda: draw_heart(3)),
    ("heart_2.png", (128, 128), (0.50, 0.50), lambda: draw_heart(2)),
    ("heart_1.png", (128, 128), (0.50, 0.50), lambda: draw_heart(1)),
    ("heart_0.png", (128, 128), (0.50, 0.50), lambda: draw_heart(0)),
    ("frame.png", (512, 160), (0.50, 0.50), make_frame),
]

FX_SPECS = [
    ("slash.png", (256, 256), (0.50, 0.50), make_slash),
    ("spark.png", (128, 128), (0.50, 0.50), make_spark),
    ("dust.png", (96, 96), (0.50, 0.50), make_dust),
    ("ring.png", (256, 256), (0.50, 0.50), make_ring),
    ("glow.png", (256, 256), (0.50, 0.50), make_glow),
    ("vignette.png", (512, 512), (0.50, 0.50), make_vignette),
]


def all_specs():
    out = []
    for group, specs in (("player", PLAYER_SPECS), ("ui", UI_SPECS), ("fx", FX_SPECS)):
        for filename, size, pivot, fn in specs:
            out.append({
                "group": group,
                "name": filename,
                "size": size,
                "pivot": pivot,
                "fn": fn,
                "path": OUT_DIRS[group] / filename,
            })
    return out


def build_assets():
    for folder in OUT_DIRS.values():
        folder.mkdir(parents=True, exist_ok=True)
    specs = all_specs()
    images = {}
    for spec in specs:
        image = spec["fn"]()
        if image.mode != "RGBA":
            image = image.convert("RGBA")
        if image.size != spec["size"]:
            raise RuntimeError(f"Bad canvas for {spec['group']}/{spec['name']}: "
                               f"{image.size}, expected {spec['size']}")
        images[(spec["group"], spec["name"])] = image.copy()
        spec["path"].parent.mkdir(parents=True, exist_ok=True)
        image.save(spec["path"], "PNG", optimize=True)
        print(f"  {spec['group']:<6} {spec['name']:<16} {image.size[0]:>3}x{image.size[1]:<3} "
              f"pivot=({spec['pivot'][0]:.2f},{spec['pivot'][1]:.2f})")
    return images


def validate_assets(images):
    specs = all_specs()
    print("\nValidation")
    print("----------")
    errors = []
    if len(specs) != 22:
        errors.append(f"Internal asset count is {len(specs)}, expected 22 table rows")
    for spec in specs:
        path = spec["path"]
        key = (spec["group"], spec["name"])
        if key not in images:
            errors.append(f"missing in-memory image {key}")
            continue
        if not path.is_file():
            errors.append(f"missing file {path}")
            continue
        im = Image.open(path)
        im.load()
        if im.mode != "RGBA":
            errors.append(f"{path.name}: mode {im.mode}, expected RGBA")
        if im.size != spec["size"]:
            errors.append(f"{path.name}: size {im.size}, expected {spec['size']}")
        arr = np.asarray(im.convert("RGBA"))
        alpha = arr[..., 3]
        amin, amax = int(alpha.min()), int(alpha.max())
        if amin != 0:
            errors.append(f"{path.name}: no fully transparent pixels")
        if amax == 0:
            errors.append(f"{path.name}: image is empty")
        corners = [int(alpha[0, 0]), int(alpha[0, -1]),
                   int(alpha[-1, 0]), int(alpha[-1, -1])]
        if spec["name"] != "vignette.png" and any(c != 0 for c in corners):
            errors.append(f"{path.name}: corner alpha not transparent {corners}")
        # The vignette is the one deliberate exception: its whole design is a
        # dark frame with transparent centre, so its corners are ~85% opacity.
        if spec["name"] == "vignette.png" and int(alpha[0, 0]) < 190:
            errors.append(f"vignette.png: edge alpha unexpectedly weak ({int(alpha[0, 0])})")
        # Report the anchor point for manual component-pivot inspection.
        w, h = im.size
        px = min(w - 1, max(0, int(round(spec["pivot"][0] * w))))
        py = min(h - 1, max(0, int(round((1.0 - spec["pivot"][1]) * h))))
        pivot_alpha = int(alpha[py, px])
        print(f"  {spec['group']:<6} {spec['name']:<16} RGBA {im.size[0]:>3}x{im.size[1]:<3} "
              f"alpha={amin:>3}..{amax:<3} corners={corners} pivot_px=({px:>3},{py:>3}) a={pivot_alpha:<3}")
    files = sorted(OUT_DIRS["player"].glob("*.png")) + sorted(OUT_DIRS["ui"].glob("*.png")) + \
            sorted(OUT_DIRS["fx"].glob("*.png"))
    expected = {s["path"].resolve() for s in specs}
    extra = [p for p in files if p.resolve() not in expected]
    if extra:
        print(f"  Note: extra PNGs present in art folders: {[p.name for p in extra]}")
    if errors:
        raise RuntimeError("Validation failed:\n" + "\n".join(errors))
    print(f"  OK: {len(specs)}/22 table entries present, dimensions and transparency checks passed.")


# ----------------------------------------------------------------------------
# Contact sheet (labels live only in this QA image)
# ----------------------------------------------------------------------------

def _font(size):
    try:
        return ImageFont.load_default(size=size)
    except Exception:
        return ImageFont.load_default()


def _fit(img, max_w, max_h):
    scale = min(1.0, max_w / img.width, max_h / img.height)
    if scale >= 0.999:
        return img.copy(), 1.0
    nw = max(1, int(round(img.width * scale)))
    nh = max(1, int(round(img.height * scale)))
    return img.resize((nw, nh), Image.Resampling.LANCZOS), scale


def build_contact_sheet(images):
    page_w = 1520
    margin = 28
    gutter = 12
    header_h = 88
    section_gap = 18
    section_title_h = 34
    label_space = 50
    groups = [
        ("PLAYER — MARIONETTE PARTS", "player", PLAYER_SPECS, 5, 268),
        ("UI — HEALTH & FRAME", "ui", UI_SPECS, 3, 206),
        ("FX — COMBAT READABILITY", "fx", FX_SPECS, 3, 292),
    ]
    counts = [len(PLAYER_SPECS), len(UI_SPECS), len(FX_SPECS)]
    heights = []
    for (_, _, specs, cols, cell_h) in groups:
        rows = math.ceil(len(specs) / cols)
        heights.append(section_title_h + rows * cell_h)
    page_h = header_h + sum(heights) + section_gap * 2 + margin

    sheet = Image.new("RGBA", (page_w, page_h), RGBA(INK, 255))
    sd = ImageDraw.Draw(sheet)
    # Subtle painted background: an almost invisible warm bloom top-left and
    # a slightly lighter slate band behind the title.
    sheet = add_glow(sheet, 255, 105, 440, 230, mix(AMBER, WINE, 0.38), 19, power=2.0)
    sd = ImageDraw.Draw(sheet)
    sd.rectangle([0, 0, page_w, header_h], fill=RGBA(mix(INK, DEEP, 0.45), 255))
    sd.line([(margin, header_h - 1), (page_w - margin, header_h - 1)],
            fill=RGBA(mix(GOLD, INK, 0.32), 255), width=1)
    sd.line([(margin, header_h - 4), (margin + 320, header_h - 4)],
            fill=RGBA(mix(AMBER, GOLD, 0.35), 175), width=1)
    sd.text((margin, 19), "PUPPETEERS OF THE ABYSS", font=_font(29),
            fill=RGBA(CANDLE, 255))
    sd.text((margin, 57), "PROCEDURAL SPRITE PLACEHOLDERS / CONTACT SHEET", font=_font(14),
            fill=RGBA(mix(BONE, SLATE, 0.32), 255))
    sd.text((page_w - margin, 24), "RGBA 8-BIT", font=_font(15),
            fill=RGBA(AMBER, 220), anchor="ra")
    sd.text((page_w - margin, 45), "22 SPRITES", font=_font(14),
            fill=RGBA(mix(BONE, SLATE, 0.30), 220), anchor="ra")
    sd.text((page_w - margin, 65), "PIVOT IN UNITY COORDS", font=_font(11),
            fill=RGBA(mix(BONE, SLATE, 0.40), 190), anchor="ra")

    y = header_h + 8
    for (title, group, specs, cols, cell_h), sec_h in zip(groups, heights):
        sd = ImageDraw.Draw(sheet)
        # section heading
        sd.text((margin, y + 4), title, font=_font(19), fill=RGBA(AMBER, 245))
        count = len(specs)
        sd.text((page_w - margin, y + 7), f"{count} ASSETS", font=_font(12),
                fill=RGBA(mix(BONE, SLATE, 0.42), 215), anchor="ra")
        sd.line([(margin, y + 26), (page_w - margin, y + 26)],
                fill=RGBA(mix(SLATE, TEAL, 0.35), 190), width=1)
        y += section_title_h
        available = page_w - 2 * margin
        cell_w = (available - (cols - 1) * gutter) / cols
        for idx, (filename, size, pivot, fn) in enumerate(specs):
            col = idx % cols
            row = idx // cols
            x = margin + col * (cell_w + gutter)
            cy = y + row * cell_h
            panel = [x, cy, x + cell_w, cy + cell_h]
            # The silhouette is near-black; give its tile a slightly lighter
            # charcoal field so the silhouette remains legible.
            field = mix(DEEP, SLATE, 0.24 if group != "player" or filename != "silhouette.png" else 0.44)
            sd.rounded_rectangle(panel, radius=8, fill=RGBA(field, 255),
                                 outline=RGBA(mix(SLATE, TEAL, 0.30), 220), width=1)
            sd.line([(x + 8, cy + 7), (x + cell_w - 8, cy + 7)],
                    fill=RGBA(mix(BONE, GOLD, 0.35), 32), width=1)
            image = images[(group, filename)]
            max_w = cell_w - 22
            max_h = cell_h - label_space - 16
            fitted, scale = _fit(image, max_w, max_h)
            ix = int(round(x + (cell_w - fitted.width) / 2))
            iy = int(round(cy + 10 + (max_h - fitted.height) / 2))
            # Checker/alpha is intentionally suppressed in this QA image: all
            # tiles sit on the same dark stage from the game's palette.
            sheet.alpha_composite(fitted, (ix, iy))
            label_y = cy + cell_h - label_space + 8
            sd.text((x + cell_w / 2, label_y), filename, font=_font(17),
                    fill=RGBA(mix(BONE, CANDLE, 0.18), 255), anchor="ma")
            meta = f"{size[0]}x{size[1]}   pivot {pivot[0]:.2f}, {pivot[1]:.2f}"
            sd.text((x + cell_w / 2, label_y + 22), meta, font=_font(11),
                    fill=RGBA(mix(BONE, SLATE, 0.45), 225), anchor="ma")
        y += math.ceil(len(specs) / cols) * cell_h + section_gap

    footer = page_h - margin + 2
    sd = ImageDraw.Draw(sheet)
    sd.line([(margin, footer - 8), (page_w - margin, footer - 8)],
            fill=RGBA(mix(SLATE, TEAL, 0.26), 170), width=1)
    sd.text((margin, footer - 1), "INK / DEEP / SLATE / TEAL / MOSS / WINE / EMBER / AMBER / CANDLE / BONE / PORCELAIN / GOLD",
            font=_font(10), fill=RGBA(mix(BONE, SLATE, 0.47), 190))
    sd.text((page_w - margin, footer - 3), "gen_art_characters.py", font=_font(10),
            fill=RGBA(mix(BONE, SLATE, 0.45), 170), anchor="ra")

    TOOLS.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(CONTACT_SHEET, "PNG", optimize=True)
    print(f"\nContact sheet: {CONTACT_SHEET} ({page_w}x{page_h})")
    return sheet


def main():
    print("PUPPETEERS OF THE ABYSS — procedural placeholder generation")
    print(f"seed={SEED}  Supersampling={SS}x")
    print(f"Art root: {ART_ROOT}")
    print("\nRendering")
    print("---------")
    images = build_assets()
    validate_assets(images)
    build_contact_sheet(images)
    print("\nDone. The Python script is the only non-PNG artifact it creates.")


if __name__ == "__main__":
    main()



# -*- coding: utf-8 -*-
"""Shared painting helpers for the Puppeteers of the Abyss head-staging pass.

Same "ink and amber" language as Tools/gen_art_characters.py: porcelain masks,
brass / leather / iron costume pieces, hairline cracks, stitched repairs, a dark
ink contour and a light watercolour grain.  Everything is deterministic.

Canvas contract (must match the shipped player heads):
  * 160 x 160 RGBA, PPU 256  ->  0.625 world units tall
  * pivot P.Head = (0.5, 0.0) -> the bottom-centre of the canvas is the neck
    attachment point, exactly like Art.player/head.png
  * the neck is a dark, flat-sided stem that runs into the bottom edge; the
    bottom row stays fully opaque so the head plugs into the torso collar
    without a seam.
"""
from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

# ---------------------------------------------------------------------------
# Palette (mirrors Assets/Game/Scripts/Core/Palette.cs)
# ---------------------------------------------------------------------------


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

# ---------------------------------------------------------------------------
# Canvas / supersampling
# ---------------------------------------------------------------------------

SPRITE_W = 160
SPRITE_H = 160
SS = 4


def new_canvas(w: int = SPRITE_W, h: int = SPRITE_H) -> Image.Image:
    return Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))


def mix(a, b, t: float):
    t = max(0.0, min(1.0, float(t)))
    return tuple(int(round(a[i] * (1.0 - t) + b[i] * t)) for i in range(3))


def shade(c, amount: float):
    """amount > 0 darkens toward ink, < 0 lightens toward candle."""
    return mix(c, INK, amount) if amount >= 0 else mix(c, CANDLE, -amount)


def RGBA(c, a: int = 255):
    return (int(c[0]), int(c[1]), int(c[2]), int(max(0, min(255, a))))


def P(points, s: int = SS):
    return [(int(round(x * s)), int(round(y * s))) for x, y in points]


def B(cx: float, cy: float, rx: float, ry: float, s: int = SS):
    return [int(round((cx - rx) * s)), int(round((cy - ry) * s)),
            int(round((cx + rx) * s)), int(round((cy + ry) * s))]


def W(v: float, s: int = SS) -> int:
    return max(1, int(round(v * s)))


# ---------------------------------------------------------------------------
# Geometry
# ---------------------------------------------------------------------------


def ellipse_points(cx, cy, rx, ry, rot=0.0, n=80):
    co, si = math.cos(rot), math.sin(rot)
    pts = []
    for i in range(n):
        a = math.tau * i / n
        x, y = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + x * co - y * si, cy + x * si + y * co))
    return pts


def catmull_rom(points, closed=False, samples=18, tension=0.5):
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
            x = h00 * p1[0] + h10 * m1[0] + h01 * p2[0] + h11 * m2[0]
            y = h00 * p1[1] + h10 * m1[1] + h01 * p2[1] + h11 * m2[1]
            out.append((x, y))
    if not closed:
        out.append(pts[-1])
    return out


def smooth(pts, closed=False, samples=14):
    return catmull_rom(pts, closed=closed, samples=samples)


# ---------------------------------------------------------------------------
# Mask helpers (operate at supersampled resolution)
# ---------------------------------------------------------------------------


def poly_mask(size, pts, value=255):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).polygon(P(pts), fill=value)
    return m


def blur_mask(mask, px):
    return mask.filter(ImageFilter.GaussianBlur(max(0.01, px * SS)))


def imask(a, b):
    return ImageChops.multiply(a, b)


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
    else:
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
    return Image.alpha_composite(img, Image.fromarray(arr, "RGBA"))


def radial_glow(size, cx, cy, rx, ry, color, max_alpha=255, power=2.0, scale=SS):
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx - cx * scale) / max(1.0, rx * scale)) ** 2 +
                ((yy - cy * scale) / max(1.0, ry * scale)) ** 2)
    f = np.clip(1.0 - r, 0, 1)
    a = (np.power(f, power) * max_alpha).astype(np.uint8)
    arr = np.empty((h, w, 4), dtype=np.uint8)
    arr[..., :3] = color
    arr[..., 3] = a
    return Image.fromarray(arr, "RGBA")


def add_glow(img, cx, cy, rx, ry, color, max_alpha=90, power=2.0, scale=SS):
    return Image.alpha_composite(img, radial_glow(img.size, cx, cy, rx, ry,
                                                  color, max_alpha, power, scale))


def add_glow_final(img, cx, cy, rx, ry, color, max_alpha=90, power=2.0):
    """Glow on an already-downscaled sprite (pixel coordinates, no SS scale)."""
    return add_glow(img, cx, cy, rx, ry, color, max_alpha, power, scale=1)


# ---------------------------------------------------------------------------
# Shape drawing (target-space coordinates)
# ---------------------------------------------------------------------------


def poly(d: ImageDraw.ImageDraw, pts, color, alpha=255):
    d.polygon(P(pts), fill=RGBA(color, alpha))


def line(d: ImageDraw.ImageDraw, pts, color, width=1.2, alpha=255, joint="curve"):
    d.line(P(pts), fill=RGBA(color, alpha), width=W(width), joint=joint)


def ellipse(d: ImageDraw.ImageDraw, cx, cy, rx, ry, fill=None, outline=None,
            width=1.2, alpha=255, outline_alpha=255):
    if fill is not None:
        d.ellipse(B(cx, cy, rx, ry), fill=RGBA(fill, alpha))
    if outline is not None:
        d.ellipse(B(cx, cy, rx, ry), outline=RGBA(outline, outline_alpha), width=W(width))


def filled_ellipse(img, cx, cy, rx, ry, color, alpha=255):
    d = ImageDraw.Draw(img)
    d.ellipse(B(cx, cy, rx, ry), fill=RGBA(color, alpha))
    return img


def arc(d: ImageDraw.ImageDraw, cx, cy, rx, ry, start, end, color, width=1.2, alpha=255):
    d.arc(B(cx, cy, rx, ry), start, end, fill=RGBA(color, alpha), width=W(width))


# ---------------------------------------------------------------------------
# Faces: silhouette profiles
# ---------------------------------------------------------------------------

PROFILES = {
    # u -> half-width multiplier; u = (y - top) / (bottom - top)
    "mask": [(0.00, 0.40), (0.05, 0.62), (0.12, 0.80), (0.22, 0.93),
             (0.34, 1.00), (0.48, 1.00), (0.60, 0.97), (0.72, 0.90),
             (0.82, 0.78), (0.90, 0.62), (0.96, 0.44), (1.00, 0.24)],
    "narrow": [(0.00, 0.36), (0.06, 0.58), (0.16, 0.78), (0.30, 0.92),
               (0.44, 0.99), (0.58, 1.00), (0.70, 0.94), (0.80, 0.82),
               (0.89, 0.65), (0.95, 0.46), (1.00, 0.22)],
    "wide": [(0.00, 0.46), (0.06, 0.70), (0.14, 0.86), (0.26, 0.96),
             (0.40, 1.00), (0.55, 1.00), (0.68, 0.99), (0.80, 0.96),
             (0.88, 0.90), (0.94, 0.78), (1.00, 0.46)],
    "round": [(0.00, 0.30), (0.05, 0.56), (0.12, 0.78), (0.24, 0.93),
              (0.38, 1.00), (0.54, 1.00), (0.68, 0.97), (0.80, 0.88),
              (0.90, 0.72), (0.96, 0.50), (1.00, 0.26)],
    "skull": [(0.00, 0.42), (0.05, 0.68), (0.13, 0.88), (0.24, 0.98),
              (0.34, 1.00), (0.50, 1.00), (0.64, 0.98), (0.76, 0.90),
              (0.85, 0.80), (0.92, 0.66), (0.97, 0.50), (1.00, 0.32)],
    "hero": [(0.00, 0.26), (0.04, 0.50), (0.10, 0.74), (0.19, 0.92),
             (0.30, 1.00), (0.44, 1.00), (0.57, 0.98), (0.69, 0.92),
             (0.79, 0.84), (0.87, 0.72), (0.93, 0.56), (1.00, 0.32)],
}


def face_outline(cx, top, bottom, half_w, profile="mask"):
    prof = PROFILES[profile]
    us = np.array([p[0] for p in prof])
    ws = np.array([p[1] for p in prof])
    dense_u = np.linspace(0.0, 0.985, 26)
    dense_w = np.interp(dense_u, us, ws)
    right = [(cx + half_w * w, top + (bottom - top) * u)
             for u, w in zip(dense_u, dense_w)]
    left = [(cx - half_w * w, top + (bottom - top) * u)
            for u, w in zip(dense_u, dense_w)]
    pts = [(cx, top)] + right + [(cx, bottom)] + list(reversed(left))
    return catmull_rom(pts, closed=True, samples=10)


def paint_face(img, cx, top, bottom, half_w, profile="mask", seed=0,
               base_dark=None, base_light=None, cool=0.36, warm=0.34,
               mottle=10, chin_shadow=0.34, left_shadow=0.34,
               light_from="right"):
    """Paint a porcelain / bone doll face and return (image, face_mask)."""
    rng = random.Random(seed)
    pts = face_outline(cx, top, bottom, half_w, profile)
    base_dark = base_dark or mix(SLATE, BONE, 0.48)
    base_light = base_light or mix(PORCELAIN, CANDLE, 0.16)
    hi = img
    d = ImageDraw.Draw(hi)
    d.polygon(P(pts), fill=RGBA(mix(BONE, SLATE, 0.12)))
    mask = poly_mask(hi.size, pts)

    # broad light gradient: cool left, warm ivory right
    c1 = mix(SLATE, BONE, 0.55) if light_from == "right" else mix(PORCELAIN, CANDLE, 0.2)
    c2 = mix(PORCELAIN, CANDLE, 0.18) if light_from == "right" else mix(SLATE, BONE, 0.5)
    hi = gradient_mask(hi, mask, c1, c2, "h", opacity=0.95)

    # cool temple / left cheek shadow
    sh = Image.new("L", hi.size, 0)
    sd = ImageDraw.Draw(sh)
    sd.polygon(P([(cx - half_w * 1.05, top + 14), (cx - half_w * 0.45, top + 8),
                  (cx - half_w * 0.38, top + (bottom - top) * 0.55),
                  (cx - half_w * 0.66, bottom - 8),
                  (cx - half_w * 0.98, bottom - 18)]), fill=190)
    hi = paint_mask(hi, imask(blur_mask(sh, 4.5), mask),
                    mix(SLATE, TEAL, 0.28), left_shadow)

    # jaw / under-chin shadow
    jsh = Image.new("L", hi.size, 0)
    ImageDraw.Draw(jsh).ellipse(
        B(cx, bottom - 12, half_w * 0.82, (bottom - top) * 0.16), fill=175)
    hi = paint_mask(hi, imask(blur_mask(jsh, 5.5), mask),
                    mix(SLATE, WINE, 0.18), chin_shadow)

    # warm bloom on the right temple / cheek
    hi = add_glow(hi, cx + half_w * 0.55, top + (bottom - top) * 0.30,
                  half_w * 0.6, (bottom - top) * 0.34,
                  mix(AMBER, CANDLE, 0.38), 90, power=2.1)
    hi = add_glow(hi, cx - half_w * 0.52, top + (bottom - top) * 0.5,
                  half_w * 0.5, (bottom - top) * 0.3,
                  mix(SLATE, TEAL, 0.3), 42, power=2.0)

    # age spots / porcelain mottling inside the face
    d = ImageDraw.Draw(hi)
    for _ in range(mottle):
        ex = cx + rng.uniform(-half_w * 0.8, half_w * 0.8)
        ey = rng.uniform(top + 8, bottom - 10)
        rx = rng.uniform(1.6, 5.6)
        ry = rng.uniform(0.9, 3.0)
        col = mix(SLATE, WINE, rng.uniform(0.04, 0.22))
        spot = Image.new("L", hi.size, 0)
        ImageDraw.Draw(spot).ellipse(B(ex, ey, rx, ry), fill=rng.randint(14, 34))
        hi = paint_mask(hi, imask(blur_mask(spot, 1.1), mask), col, 0.5)

    # a faint painted blush on both cheeks
    for side in (-1, 1):
        hi = add_glow(hi, cx + side * half_w * 0.58,
                      top + (bottom - top) * 0.67,
                      half_w * 0.22, (bottom - top) * 0.09,
                      mix(EMBER, WINE, 0.35), 30, 2.2)
    return hi, mask


# ---------------------------------------------------------------------------
# Neck: the exact sprite-to-torso plug
# ---------------------------------------------------------------------------


def draw_neck(img, width=34, top=118, seed=0, warm=True, bands=True):
    """Dark flat-sided neck stem that reaches the bottom edge of the canvas.

    width is the opaque width at the bottom edge; sides are straight so that
    rotation around P.Head never opens a gap at the collar.
    """
    d = ImageDraw.Draw(img)
    x0, x1 = 80 - width / 2, 80 + width / 2
    neck = [(x0, 161), (x0 + 1, top), (80 - width * 0.32, top - 6),
            (80 + width * 0.32, top - 6), (x1 - 1, top), (x1, 161)]
    d.polygon(P(neck), fill=RGBA(mix(SLATE, INK, 0.62)))
    # vertical shading: darker left, cool sheen right
    lg = Image.new("L", img.size, 0)
    ImageDraw.Draw(lg).rectangle(B(80 - width * 0.5, 159, width * 0.28, 161 - top),
                                 fill=150)
    img = paint_mask(img, lg, mix(INK, DEEP, 0.2), 0.35)
    rg = Image.new("L", img.size, 0)
    ImageDraw.Draw(rg).rectangle(B(80 + width * 0.30, 158, width * 0.16, 160 - top),
                                 fill=120)
    img = paint_mask(img, rg, mix(TEAL, SLATE, 0.4), 0.28)
    d = ImageDraw.Draw(img)
    if bands:
        for yy, a in ((top + 8, 58), (top + 15, 42)):
            line(d, [(x0 + 2, yy), (80, yy + 1.5), (x1 - 2, yy)],
                 mix(SLATE, BONE, 0.28), 0.7, a)
    # warm edge light on the right side of the stem
    if warm:
        line(d, [(x1 - 1.4, 158), (x1 - 1.8, top + 2)],
             mix(AMBER, GOLD, 0.35), 0.8, 55)
    return img


def draw_metal_neck(img, width=38, top=116, color=None):
    color = color or mix(SLATE, DEEP, 0.35)
    d = ImageDraw.Draw(img)
    x0, x1 = 80 - width / 2, 80 + width / 2
    neck = [(x0, 161), (x0, top), (x1, top), (x1, 161)]
    d.polygon(P(neck), fill=RGBA(color))
    line(d, [(x0 + 2, 158), (x0 + 2, top + 2)], mix(color, INK, 0.4), 1.2, 200)
    line(d, [(x1 - 2, 158), (x1 - 2, top + 2)], mix(color, BONE, 0.22), 1.0, 110)
    return img


# ---------------------------------------------------------------------------
# Cracks / gold seams / stitches / frayed thread
# ---------------------------------------------------------------------------


def draw_crack(d, pts, dark=INK, highlight=None, width=1.6, alpha=220, hl_alpha=95,
               scale=1.0):
    pts = [(x * scale, y * scale) for x, y in pts]
    d.line(P(pts), fill=RGBA(dark, alpha), width=W(width), joint="curve")
    if highlight:
        hp = [(x + 0.7, y + 0.5) for x, y in pts]
        d.line(P(hp), fill=RGBA(highlight, hl_alpha),
               width=W(max(0.45, width * 0.36)), joint="curve")


def draw_kintsugi(d, pts, width=2.0, alpha=255, glow=True):
    """Gold-repaired crack: dark lip, gold body, candle highlight."""
    d.line(P(pts), fill=RGBA(mix(INK, WINE, 0.25), 200), width=W(width + 1.2),
           joint="curve")
    d.line(P(pts), fill=RGBA(GOLD, alpha), width=W(width), joint="curve")
    if glow:
        hp = [(x + 0.55, y - 0.45) for x, y in pts]
        d.line(P(hp), fill=RGBA(mix(CANDLE, GOLD, 0.35), 170),
               width=W(max(0.4, width * 0.38)), joint="curve")


def draw_stitches(d, points, color, width=0.8, dash=3.0, gap=2.8, alpha=150):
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


def add_frayed_thread(d, start, direction, color=BONE, length=7.0, alpha=120, seed=1,
                      strands=3):
    rng = random.Random(seed)
    ang = math.atan2(direction[1], direction[0])
    line(d, [start, (start[0] + math.cos(ang) * length,
                     start[1] + math.sin(ang) * length)], color, 0.6, alpha)
    end = (start[0] + math.cos(ang) * length, start[1] + math.sin(ang) * length)
    for i in range(strands):
        a = ang + rng.uniform(-0.7, 0.7)
        ll = rng.uniform(2.0, 5.0)
        line(d, [end, (end[0] + math.cos(a) * ll, end[1] + math.sin(a) * ll)],
             color, 0.5, int(alpha * 0.75))


# ---------------------------------------------------------------------------
# Eyes / brows / mouths
# ---------------------------------------------------------------------------


def eye_glow(img, cx, cy, r=5.5, color=CANDLE, strength=150):
    return add_glow(img, cx, cy, r * 2.4, r * 2.1, color, strength, 2.0)


def draw_eye(img, cx, cy, style="slot", seed=0, scale=1.0, glow=False):
    """style: slot | hollow | ember | tired | round | pin"""
    d = ImageDraw.Draw(img)
    if style == "slot":
        rng = random.Random(seed)
        pts = [(cx - 13 * scale, cy - 1), (cx - 8 * scale, cy - 5.5 * scale),
               (cx + 6 * scale, cy - 5 * scale), (cx + 12 * scale, cy - 1.5),
               (cx + 7 * scale, cy + 3.5 * scale), (cx - 7 * scale, cy + 3.5 * scale)]
        pts = smooth(pts, closed=True, samples=10)
        d.polygon(P(pts), fill=RGBA(INK, 240))
        draw_crack(d, [(cx - 12 * scale, cy - 5), (cx - 6 * scale, cy - 3),
                       (cx + 3 * scale, cy - 4.5)], width=0.7, alpha=150,
                   highlight=None)
        line(d, [(cx - 11 * scale, cy - 5.2 * scale), (cx - 4 * scale, cy - 7 * scale),
                 (cx + 8 * scale, cy - 5.5 * scale)], mix(INK, WINE, 0.3), 1.0, 220)
        if glow:
            img = eye_glow(img, cx - 1, cy, 4.2 * scale, CANDLE, 115)
            d = ImageDraw.Draw(img)
            ellipse(d, cx - 1, cy - 0.5, 2.2 * scale, 2.6 * scale,
                    fill=mix(CANDLE, PORCELAIN, 0.3))
            ellipse(d, cx - 1.4, cy + 0.9, 0.9 * scale, 1.1 * scale, fill=INK, alpha=170)
        return img
    if style == "hollow":
        pts = [(cx - 13 * scale, cy), (cx - 9 * scale, cy - 6.5 * scale),
               (cx + 5 * scale, cy - 7 * scale), (cx + 12 * scale, cy - 2 * scale),
               (cx + 11 * scale, cy + 5 * scale), (cx + 2 * scale, cy + 8 * scale),
               (cx - 8 * scale, cy + 5 * scale)]
        d.polygon(P(smooth(pts, closed=True, samples=10)), fill=RGBA(INK, 250))
        arc(d, cx - 0.5 * scale, cy + 1, 10.5 * scale, 7.5 * scale, 15, 168,
            mix(SLATE, TEAL, 0.5), 0.8, 90)
        arc(d, cx + 0.5 * scale, cy + 0.5, 7.5 * scale, 5.5 * scale, 190, 320,
            mix(SLATE, TEAL, 0.5), 0.8, 120)
        return img
    if style == "ember":
        pts = [(cx - 12 * scale, cy), (cx - 8 * scale, cy - 6 * scale),
               (cx + 6 * scale, cy - 6.5 * scale), (cx + 12 * scale, cy - 1),
               (cx + 9 * scale, cy + 5.5 * scale), (cx - 7 * scale, cy + 5 * scale)]
        d.polygon(P(smooth(pts, closed=True, samples=10)), fill=RGBA(INK, 250))
        img = add_glow(img, cx, cy, 13 * scale, 11 * scale, CANDLE, 120, 2.1)
        d = ImageDraw.Draw(img)
        flame = [(cx - 1.6 * scale, cy + 5.0 * scale), (cx - 2.6 * scale, cy + 1.5 * scale),
                 (cx - 0.8 * scale, cy - 2.2 * scale), (cx + 0.4 * scale, cy - 5.6 * scale),
                 (cx + 2.2 * scale, cy - 1.0 * scale), (cx + 2.6 * scale, cy + 2.6 * scale),
                 (cx + 1.0 * scale, cy + 5.2 * scale)]
        d.polygon(P(flame), fill=RGBA(mix(AMBER, CANDLE, 0.35)))
        ellipse(d, cx + 0.4 * scale, cy + 0.4 * scale, 2.0 * scale, 3.0 * scale,
                fill=mix(CANDLE, PORCELAIN, 0.45))
        ellipse(d, cx + 0.1 * scale, cy + 1.9 * scale, 0.9 * scale, 1.2 * scale,
                fill=INK, alpha=170)
        line(d, [(cx - 12 * scale, cy - 6.2 * scale), (cx - 3 * scale, cy - 8.4 * scale),
                 (cx + 9 * scale, cy - 6.4 * scale)], mix(INK, WINE, 0.25), 1.1, 210)
        return img
    if style == "tired":
        pts = [(cx - 12 * scale, cy), (cx - 6 * scale, cy - 3.4 * scale),
               (cx + 4 * scale, cy - 3.2 * scale), (cx + 12 * scale, cy - 0.5),
               (cx + 7 * scale, cy + 2.8 * scale), (cx - 5 * scale, cy + 2.8 * scale)]
        d.polygon(P(smooth(pts, closed=True, samples=10)), fill=RGBA(INK, 235))
        img = add_glow(img, cx - 1, cy + 0.5, 9 * scale, 5.5 * scale,
                       mix(AMBER, EMBER, 0.5), 110, 2.0)
        d = ImageDraw.Draw(img)
        ellipse(d, cx - 1, cy + 1.0, 2.4 * scale, 1.6 * scale,
                fill=mix(AMBER, BONE, 0.3), alpha=220)
        ellipse(d, cx - 1, cy + 1.0, 1.0 * scale, 1.2 * scale, fill=INK, alpha=210)
        line(d, [(cx - 12 * scale, cy - 3.6 * scale), (cx - 1 * scale, cy - 5.2 * scale),
                 (cx + 11 * scale, cy - 2.8 * scale)], mix(INK, SLATE, 0.3), 1.0, 225)
        # dark under-eye
        line(d, [(cx - 9 * scale, cy + 5.2 * scale), (cx, cy + 6.2 * scale),
                 (cx + 8 * scale, cy + 4.6 * scale)], mix(SLATE, WINE, 0.3), 1.2, 70)
        return img
    if style == "round":
        img = add_glow(img, cx, cy, 6.5 * scale, 6.0 * scale, CANDLE, 55, 2.0)
        d = ImageDraw.Draw(img)
        ellipse(d, cx, cy, 6.0 * scale, 6.6 * scale, fill=mix(INK, DEEP, 0.25))
        ellipse(d, cx - 1.4 * scale, cy - 1.6 * scale, 2.2 * scale, 2.6 * scale,
                fill=mix(CANDLE, PORCELAIN, 0.35), alpha=235)
        ellipse(d, cx + 1.8 * scale, cy + 1.9 * scale, 1.0 * scale, 1.2 * scale,
                fill=INK, alpha=150)
        arc(d, cx, cy, 7.0 * scale, 7.2 * scale, 200, 340,
            mix(SLATE, BONE, 0.4), 0.7, 80)
        return img
    if style == "pin":
        img = add_glow(img, cx, cy, 5.0 * scale, 4.6 * scale, CANDLE, 85, 2.0)
        d = ImageDraw.Draw(img)
        ellipse(d, cx, cy, 3.4 * scale, 3.8 * scale, fill=INK)
        ellipse(d, cx, cy, 1.5 * scale, 1.8 * scale,
                fill=mix(CANDLE, AMBER, 0.25), alpha=235)
        return img
    raise ValueError(style)


def draw_brow(d, cx, cy, half=13.0, tilt=0.0, color=None, width=1.8, alpha=190,
              arch=2.2):
    color = color or mix(INK, SLATE, 0.35)
    pts = [(cx - half, cy + tilt + arch * 0.3),
           (cx - half * 0.4, cy - arch),
           (cx + half * 0.35, cy - arch * 0.8),
           (cx + half, cy + tilt * 0.5)]
    line(d, catmull_rom(pts, samples=8), color, width, alpha)


def draw_nose(d, cx, cy, length=14.0, width=1.4, color=None, alpha=140,
              highlight=True):
    color = color or mix(SLATE, WINE, 0.2)
    pts = [(cx + 1.2, cy - length * 0.45), (cx - 1.0, cy + length * 0.15),
           (cx + 0.4, cy + length * 0.55), (cx + 3.4, cy + length * 0.45)]
    line(d, catmull_rom(pts, samples=8), color, width, alpha)
    if highlight:
        line(d, [(cx + 2.2, cy + length * 0.5), (cx + 4.2, cy + length * 0.34)],
             CANDLE, 0.6, 55)


def draw_mouth(d, cx, cy, width=22.0, curve=-1.5, color=None, thickness=1.6,
               alpha=205, paint=False):
    color = color or mix(WINE, INK, 0.3)
    pts = [(cx - width / 2, cy + curve * 0.5),
           (cx - width * 0.2, cy + curve),
           (cx + width * 0.2, cy + curve),
           (cx + width / 2, cy + curve * 0.5)]
    line(d, catmull_rom(pts, samples=8), color, thickness, alpha)
    if paint:
        line(d, [(x, y + 0.8) for x, y in catmull_rom(pts, samples=8)[1:-1]],
             mix(EMBER, WINE, 0.4), thickness * 0.4, 80)


# ---------------------------------------------------------------------------
# Post-processing to the final 160x160 sprite
# ---------------------------------------------------------------------------


def add_rim_light(img, color=AMBER, strength=120, width=2, side="right",
                  top_bias=0.2):
    alpha = img.getchannel("A")
    k = 5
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
    vw = 0.74 + top_bias * (1.0 - y)
    a = np.clip(arr * sw * vw * strength, 0, 255).astype(np.uint8)
    layer = Image.new("RGBA", img.size, RGBA(color, 0))
    layer.putalpha(Image.fromarray(a, "L"))
    return Image.alpha_composite(img, layer)


def add_ink_outline(img, color=INK, thickness=2, alpha=255, soft=0.25):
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


def add_scratches(img, seed, count=13, color=None, low=10, high=38,
                  length=(2, 8), thickness=1):
    color = color or mix(BONE, CANDLE, 0.18)
    rng = random.Random(seed)
    alpha = img.getchannel("A")
    bbox = alpha.getbbox()
    if not bbox:
        return img
    x0, y0, x1, y1 = bbox
    layer = Image.new("RGBA", img.size, RGBA(color, 0))
    d = ImageDraw.Draw(layer)
    tries = 0
    made = 0
    while made < count and tries < count * 14:
        tries += 1
        cx = rng.uniform(x0, x1)
        cy = rng.uniform(y0, y1)
        if alpha.getpixel((int(cx), int(cy))) < 120:
            continue
        ang = rng.uniform(0, math.tau)
        ll = rng.uniform(*length)
        aa = rng.randint(low, high)
        d.line([(cx, cy), (cx + math.cos(ang) * ll, cy + math.sin(ang) * ll)],
               fill=RGBA(color, aa), width=max(1, thickness))
        made += 1
    support = alpha.point(lambda v: 255 if v > 90 else 0)
    layer.putalpha(ImageChops.multiply(layer.getchannel("A"), support))
    return Image.alpha_composite(img, layer)


def apply_watercolor(img, seed, grain=0.024, blotch=0.05, speckle=0.0012,
                     edge_jitter=1.4):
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
    mask &= visible & (a0 > 170)
    arr[..., :3][mask] *= 0.84
    mask2 = (rng.random((h, w)) < speckle * 0.55) & visible & (a0 > 190)
    arr[..., :3][mask2] = np.clip(arr[..., :3][mask2] * 1.07 + 3, 0, 255)
    edge = visible & (a0 < 252)
    if edge_jitter > 0 and np.any(edge):
        n = rng.normal(0, edge_jitter, size=int(edge.sum())).astype(np.float32)
        arr[..., 3][edge] = np.clip(a0[edge] + n, 0, 255)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def finish_head(hi, seed, outline=2, rim=120, rim_color=None, scratches=12,
                grain_seed=None, outline_alpha=255, neck_width=34):
    img = hi.resize((SPRITE_W, SPRITE_H), Image.Resampling.LANCZOS).convert("RGBA")
    if rim:
        img = add_rim_light(img, color=rim_color or mix(AMBER, CANDLE, 0.3),
                            strength=rim, width=2, side="right")
    if scratches:
        img = add_scratches(img, (grain_seed or seed) + 7, count=scratches,
                            length=(2, 8))
    if outline:
        img = add_ink_outline(img, thickness=outline, alpha=outline_alpha, soft=0.25)
    img = apply_watercolor(img, grain_seed if grain_seed is not None else seed)
    # Re-assert the solid neck plug at the bottom edge: the join with the torso
    # must never show a transparent line, no matter what the grain pass did.
    # The neck has straight sides all the way down, so this rectangle is exactly
    # the neck stem (nothing else reaches the bottom rows).
    a = np.array(img.getchannel("A"))
    half = int(round(neck_width / 2.0))
    x0, x1 = 80 - half, 80 + half
    a[150:160, x0:x1] = 255
    img.putalpha(Image.fromarray(a, "L"))
    return img


# ---------------------------------------------------------------------------
# Small decorative helpers used by several heads
# ---------------------------------------------------------------------------


def brass_band(d, x0, x1, y0, y1, seed=0, bright=0.0):
    """A horizontal brass band with a candle highlight and rivets."""
    rng = random.Random(seed)
    line(d, [(x0, y0), (x1, y0)], mix(GOLD, INK, 0.25), 2.0, 240)
    line(d, [(x0, y1), (x1, y1)], mix(GOLD, INK, 0.35), 1.6, 220)
    xs = np.linspace(x0 + 8, x1 - 8, 7)
    for i, x in enumerate(xs):
        ellipse(d, x, (y0 + y1) / 2, 1.5, 1.5,
                fill=mix(AMBER, CANDLE, 0.25 + i * bright))
        ellipse(d, x - 0.4, (y0 + y1) / 2 - 0.5, 0.5, 0.5, fill=CANDLE, alpha=170)
    if rng.random() < 2:
        line(d, [(x0 + 3, y0 + 1.2), (x1 - 4, y0 + 1.2)],
             mix(CANDLE, AMBER, 0.4), 0.6, 80)


def rivets(d, xs, y, color=None, r=1.4, alpha=230):
    color = color or mix(GOLD, AMBER, 0.3)
    for x in xs:
        ellipse(d, x, y, r, r, fill=color)
        ellipse(d, x - 0.35, y - 0.35, r * 0.35, r * 0.35, fill=CANDLE, alpha=alpha)


def metal_panel(d, pts, base, seed=0, edge_hi=None, alpha=255):
    base = tuple(base)
    rng = random.Random(seed)
    d.polygon(P(pts), fill=RGBA(base, alpha))
    edge_hi = edge_hi or mix(base, BONE, 0.25)
    line(d, pts + [pts[0]], edge_hi, 0.8, 130)
    # a few darker pitting spots
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    for _ in range(max(3, int((max(xs) - min(xs)) * (max(ys) - min(ys)) / 900))):
        x = rng.uniform(min(xs) + 3, max(xs) - 3)
        y = rng.uniform(min(ys) + 3, max(ys) - 3)
        ellipse(d, x, y, rng.uniform(0.6, 1.6), rng.uniform(0.5, 1.2),
                fill=mix(base, INK, 0.45), alpha=rng.randint(40, 90))

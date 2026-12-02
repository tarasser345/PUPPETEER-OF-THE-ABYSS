# -*- coding: utf-8 -*-
"""
costume_lib.py — procedural "costume kit" engine for PUPPETEERS OF THE ABYSS.

Generates full puppet costume part sets that reuse the EXACT canvases and pivots of
`Assets/Game/Resources/Art/player/*.png`, so `PuppetRig` can assemble them unchanged.

Technique:
  * base part recolor: every pixel is decomposed into a blend of the 12 game palette
    colours (the base art is painted from exactly that palette) and re-composed from a
    per-costume palette mapping. This keeps every crack, stitch and shading gradient.
  * silhouette sculpting: per-row horizontal remap (wide shoulders, tiny waist, puffy
    sleeves...), alpha masks (slim shoes), alpha chipping (tattered hems).
  * painted overlays: epaulettes, tails, aprons, plates, strips, candles, shards...
    drawn at 4x supersampling with the same ink outline / rim light / grain as the base.
"""

from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

# ----------------------------------------------------------------------------
# palette (identical to Assets/Game/Scripts/Core/Palette.cs + docs/13 poster ink)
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

PAL = {
    "ink": INK, "deep": DEEP, "slate": SLATE, "teal": TEAL, "moss": MOSS,
    "wine": WINE, "ember": EMBER, "amber": AMBER, "candle": CANDLE,
    "bone": BONE, "porcelain": PORCELAIN, "gold": GOLD,
}

# the 12 colours the base sprites are painted from; order matters for the mapper
BASE_PALETTE_NAMES = [
    "ink", "deep", "slate", "teal", "moss", "wine",
    "ember", "amber", "candle", "bone", "porcelain", "gold",
]
BASE_PALETTE = np.array([PAL[n] for n in BASE_PALETTE_NAMES], dtype=np.float32)

# canvas contract (docs/03_ART_PIPELINE.md, Tools/gen_art_characters.py)
PART_SPECS = {
    "torso": ((160, 208), (0.50, 0.00)),
    "arm_upper": ((64, 128), (0.50, 1.00)),
    "arm_lower": ((56, 112), (0.50, 1.00)),
    "leg_upper": ((72, 144), (0.50, 1.00)),
    "leg_lower": ((64, 128), (0.50, 1.00)),
    "foot": ((72, 40), (0.35, 0.70)),
    "scarf": ((320, 112), (0.06, 0.55)),
}
CORE_PARTS = ["torso", "arm_upper", "arm_lower", "leg_upper", "leg_lower", "foot"]

SS = 4  # overlay supersampling

# ----------------------------------------------------------------------------
# tiny math helpers
# ----------------------------------------------------------------------------


def clamp(v, a=0.0, b=1.0):
    return a if v < a else (b if v > b else v)


def mix(a, b, t):
    t = clamp(float(t))
    return tuple(int(round(a[i] * (1.0 - t) + b[i] * t)) for i in range(3))


def shade(c, amount):
    return mix(c, INK, amount) if amount >= 0 else mix(c, CANDLE, -amount)


def tintc(c, k):
    return tuple(int(clamp(c[i] * k, 0, 255)) for i in range(3))


def rgba(c, a=255):
    return (int(c[0]), int(c[1]), int(c[2]), int(clamp(a, 0, 255)))


def resolve_color(c):
    """accept hex string, (r,g,b) or palette name"""
    if isinstance(c, str):
        if c.startswith("#"):
            return hx(c)
        return PAL[c.lower()]
    return tuple(c[:3])


def pal_from_hexes(d):
    """{palette_name: '#rrggbb'} -> {name: (r,g,b)} with fallback to base colours"""
    out = {}
    for n in BASE_PALETTE_NAMES:
        out[n] = PAL[n]
    for k, v in d.items():
        out[k.lower()] = resolve_color(v)
    return out


def catmull_rom(points, closed=False, samples=16):
    """Smooth an ordered list of control points -> dense polyline."""
    pts = [(float(x), float(y)) for x, y in points]
    if len(pts) < 3:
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
            t = j / float(samples)
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                       (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                       (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                       (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                       (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    if not closed:
        out.append(pts[-1])
    return out


def ellipse_pts(cx, cy, rx, ry, rot=0.0, n=48):
    co, si = math.cos(rot), math.sin(rot)
    out = []
    for i in range(n):
        a = math.tau * i / n
        x, y = rx * math.cos(a), ry * math.sin(a)
        out.append((cx + x * co - y * si, cy + x * si + y * co))
    return out


# ----------------------------------------------------------------------------
# resampling (alpha-aware, so no dark fringes appear)
# ----------------------------------------------------------------------------


def resize_rgba(img: Image.Image, size) -> Image.Image:
    if img.size == size:
        return img.copy()
    arr = np.asarray(img.convert("RGBA")).astype(np.float32)
    a = arr[..., 3]
    pm = np.clip(arr[..., :3] * (a[..., None] / 255.0), 0, 255).astype(np.uint8)
    im_pm = Image.fromarray(pm, "RGB").resize(size, Image.LANCZOS)
    im_a = Image.fromarray(a.astype(np.uint8), "L").resize(size, Image.LANCZOS)
    oa = np.asarray(im_a).astype(np.float32)
    opm = np.asarray(im_pm).astype(np.float32)
    rgb = np.where(oa[..., None] > 0.5, opm / (oa[..., None] / 255.0 + 1e-5), 0.0)
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), oa]).astype(np.uint8), "RGBA")


def remap_bilinear(img: Image.Image, srcx: np.ndarray, srcy: np.ndarray) -> Image.Image:
    arr = np.asarray(img.convert("RGBA")).astype(np.float32)
    a = arr[..., 3]
    pm = arr[..., :3] * (a[..., None] / 255.0)
    H, W = a.shape
    x0 = np.floor(srcx).astype(np.int32)
    y0 = np.floor(srcy).astype(np.int32)
    fx = (srcx - x0)[..., None]
    fy = (srcy - y0)[..., None]
    x0c = np.clip(x0, 0, W - 1)
    x1c = np.clip(x0 + 1, 0, W - 1)
    y0c = np.clip(y0, 0, H - 1)
    y1c = np.clip(y0 + 1, 0, H - 1)
    a00 = a[y0c, x0c][..., None]
    a10 = a[y0c, x1c][..., None]
    a01 = a[y1c, x0c][..., None]
    a11 = a[y1c, x1c][..., None]
    out_a = (a00 * (1 - fx) * (1 - fy) + a10 * fx * (1 - fy) +
             a01 * (1 - fx) * fy + a11 * fx * fy)[..., 0]
    p = (pm[y0c, x0c] * (1 - fx) * (1 - fy) + pm[y0c, x1c] * fx * (1 - fy) +
         pm[y1c, x0c] * (1 - fx) * fy + pm[y1c, x1c] * fx * fy)
    rgb = np.where(out_a[..., None] > 0.4, p / (out_a[..., None] / 255.0 + 1e-5), 0.0)
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), out_a]).astype(np.uint8), "RGBA")


def warp_rows(img: Image.Image, pivot_x: float, profile) -> Image.Image:
    """Per-row horizontal stretch about pivot_x. profile=[(t, k), ...], t=0 top .. 1 bottom."""
    W, H = img.size
    ts = np.linspace(0.0, 1.0, H)
    ks = np.interp(ts, [p[0] for p in profile], [p[1] for p in profile]).astype(np.float32)
    xs = np.arange(W, dtype=np.float32)[None, :]
    piv = float(pivot_x)
    srcx = piv + (xs - piv) / ks[:, None]
    srcy = np.repeat(np.arange(H, dtype=np.float32)[:, None], W, axis=1)
    # rows must resample vertically too when k != 1? no: y untouched
    return remap_bilinear(img, srcx, srcy)


# ----------------------------------------------------------------------------
# palette transfer (the heart of the recolor)
# ----------------------------------------------------------------------------


def recolor(img: Image.Image, mapping, strength=1.0, contrast=1.0, sat=1.0,
            value=1.0, gamma=1.0, desaturate=0.0) -> Image.Image:
    arr = np.asarray(img.convert("RGBA")).astype(np.float32)
    rgb = arr[..., :3]
    alpha = arr[..., 3:]
    H, W = rgb.shape[:2]
    pal = BASE_PALETTE
    tgt = np.array([mapping.get(n, PAL[n]) for n in BASE_PALETTE_NAMES], dtype=np.float32)

    flat = rgb.reshape(-1, 3)
    # chunk to keep memory sane
    out = np.empty_like(flat)
    step = 65536
    for i in range(0, flat.shape[0], step):
        chunk = flat[i:i + step]
        d = np.linalg.norm(chunk[:, None, :] - pal[None, :, :], axis=-1)  # N x 12
        idx3 = np.argpartition(d, 2, axis=-1)[:, :3]
        d3 = np.take_along_axis(d, idx3, -1)
        order = np.argsort(d3, axis=-1)
        idx3 = np.take_along_axis(idx3, order, -1)
        d3 = np.take_along_axis(d3, order, -1)
        w = 1.0 / (d3 + 1.0) ** 2
        w = w / np.maximum(w.sum(axis=-1, keepdims=True), 1e-8)
        c0 = tgt[idx3[:, 0]]
        c1 = tgt[idx3[:, 1]]
        c2 = tgt[idx3[:, 2]]
        mixed = c0 * w[:, 0:1] + c1 * w[:, 1:2] + c2 * w[:, 2:3]
        out[i:i + step] = mixed

    out = out.reshape(H, W, 3)
    out = rgb * (1.0 - strength) + out * strength

    # tone controls ---------------------------------------------------------
    lum = out @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    if desaturate > 0.0:
        out = out * (1.0 - desaturate) + lum[..., None] * desaturate
        lum = out @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    if sat != 1.0:
        out = lum[..., None] + (out - lum[..., None]) * sat
    if contrast != 1.0:
        out = (out - 128.0) * contrast + 128.0
    if value != 1.0:
        out = out * value
    if gamma != 1.0:
        out = 255.0 * np.clip(out / 255.0, 0, 1) ** gamma
    res = Image.fromarray(np.dstack([np.clip(out, 0, 255), alpha]).astype(np.uint8), "RGBA")
    return res


# ----------------------------------------------------------------------------
# supersampled overlay layer
# ----------------------------------------------------------------------------


class Layer:
    """Draw in final-canvas coordinates, rasterise at SS scale with AA."""

    def __init__(self, size, ss=SS):
        self.size = tuple(size)
        self.ss = ss
        self.im = Image.new("RGBA", (self.size[0] * ss, self.size[1] * ss), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    # -- primitives ---------------------------------------------------------
    def _p(self, pts):
        return [(x * self.ss, y * self.ss) for x, y in pts]

    def poly(self, pts, fill, outline=None, width=0.0, smooth=False, samples=14):
        pts = list(pts)
        if smooth and len(pts) >= 3:
            pts = catmull_rom(pts, closed=True, samples=samples)
        self.d.polygon(self._p(pts), fill=rgba(fill) if len(fill) == 3 else fill)
        if outline is not None and width > 0:
            ring = self._p(pts + [pts[0]])
            self.d.line(ring, fill=rgba(outline) if len(outline) == 3 else outline,
                        width=max(1, int(round(width * self.ss))), joint="curve")

    def ellipse(self, cx, cy, rx, ry, fill, outline=None, width=0.0, rot=0.0, smooth=True):
        pts = ellipse_pts(cx, cy, rx, ry, rot, n=64)
        self.poly(pts, fill, outline, width, smooth=False)

    def rect(self, x0, y0, x1, y1, fill, outline=None, width=0.0):
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill, outline, width)

    def line(self, pts, fill, width=1.5, joint="curve"):
        self.d.line(self._p(pts), fill=rgba(fill) if len(fill) == 3 else fill,
                    width=max(1, int(round(width * self.ss))), joint=joint)

    def arc(self, cx, cy, rx, ry, a0, a1, fill, width=1.5):
        box = [(cx - rx) * self.ss, (cy - ry) * self.ss, (cx + rx) * self.ss, (cy + ry) * self.ss]
        self.d.arc(box, a0, a1, fill=rgba(fill) if len(fill) == 3 else fill,
                   width=max(1, int(round(width * self.ss))))

    # -- output ------------------------------------------------------------
    def image(self) -> Image.Image:
        return resize_rgba(self.im, self.size)


# ----------------------------------------------------------------------------
# gradients / shading
# ----------------------------------------------------------------------------


def grad_v(size, c_top, c_bot, alpha=255) -> Image.Image:
    W, H = size
    t = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None, None]
    top = np.array(c_top, dtype=np.float32)
    bot = np.array(c_bot, dtype=np.float32)
    arr = top[None, None, :] * (1 - t) + bot[None, None, :] * t
    arr = np.repeat(arr, W, axis=1)
    a = np.full((H, W, 1), alpha, dtype=np.float32)
    return Image.fromarray(np.dstack([arr, a]).astype(np.uint8), "RGBA")


def grad_v_alpha(size, c_top, c_bot, a_top, a_bot) -> Image.Image:
    W, H = size
    t = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    top = np.array(c_top, dtype=np.float32)
    bot = np.array(c_bot, dtype=np.float32)
    rgb = top[None, :] * (1 - t) + bot[None, :] * t
    rgb = np.repeat(rgb[:, None, :], W, axis=1)
    al = (a_top * (1 - t) + a_bot * t)
    al = np.repeat(al[:, :, None], W, axis=1)
    return Image.fromarray(np.dstack([rgb, al]).astype(np.uint8), "RGBA")


def shade_layer(layer: Image.Image, top_color=(255, 244, 214), top_alpha=42,
                bottom_color=(0, 0, 0), bottom_alpha=52) -> Image.Image:
    """Painted vertical lighting pass for an overlay: warm light above, ink below."""
    g = grad_v_alpha(layer.size, top_color, bottom_color, top_alpha, bottom_alpha)
    g = clip_to(g, layer)
    return over(layer, g)


def grad_h(size, c_left, c_right, alpha=255) -> Image.Image:
    W, H = size
    t = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :, None]
    left = np.array(c_left, dtype=np.float32)
    right = np.array(c_right, dtype=np.float32)
    arr = left[None, None, :] * (1 - t) + right[None, None, :] * t
    arr = np.repeat(arr, H, axis=0)
    a = np.full((H, W, 1), alpha, dtype=np.float32)
    return Image.fromarray(np.dstack([arr, a]).astype(np.uint8), "RGBA")


def alpha_mul(img: Image.Image, mask: Image.Image) -> Image.Image:
    out = img.copy()
    m = mask.getchannel("A") if mask.mode == "RGBA" else mask
    out.putalpha(ImageChops.multiply(img.getchannel("A"), m))
    return out


def clip_to(img: Image.Image, clip: Image.Image) -> Image.Image:
    return alpha_mul(img, clip)


def over(base: Image.Image, layer: Image.Image) -> Image.Image:
    return Image.alpha_composite(base.convert("RGBA"), layer.convert("RGBA"))


# ----------------------------------------------------------------------------
# finishing passes (match the base sprite treatment)
# ----------------------------------------------------------------------------


def add_outline(img: Image.Image, px=1.3, color=INK) -> Image.Image:
    a = img.getchannel("A")
    k = max(3, int(round(px * 2 + 1)))
    if k % 2 == 0:
        k += 1
    dil = a.filter(ImageFilter.MaxFilter(k))
    ring = ImageChops.subtract(dil, a)
    ring = ring.filter(ImageFilter.GaussianBlur(0.55))
    ol = Image.new("RGBA", img.size, rgba(color, 0))
    ol.putalpha(ring)
    return Image.alpha_composite(ol, img)


def add_rim(img: Image.Image, color, px=2, strength=0.55) -> Image.Image:
    a = np.asarray(img.getchannel("A")).astype(np.float32) / 255.0
    shifted = np.zeros_like(a)
    if px > 0:
        shifted[:, px:] = a[:, :-px]
    rim = np.clip(a - shifted, 0, 1) * strength
    lay = Image.new("RGBA", img.size, rgba(color, 0))
    lay.putalpha(Image.fromarray((rim * 255).astype(np.uint8)))
    return Image.alpha_composite(img, lay)


def add_grain(img, seed, grain=0.035, blotch=0.06, speckle=0.0016) -> Image.Image:
    rng = np.random.default_rng(seed)
    arr = np.asarray(img).astype(np.float32)
    rgb, a = arr[..., :3], arr[..., 3]
    H, W = a.shape
    n = rng.normal(0, 1, (H, W)).astype(np.float32)
    n_img = Image.fromarray(((n * 0.25 + 0.5) * 255).clip(0, 255).astype(np.uint8), "L")
    n = np.asarray(n_img.filter(ImageFilter.GaussianBlur(0.7))).astype(np.float32) / 255.0 * 2 - 1
    rgb = rgb * (1 + n[..., None] * grain)
    lo = rng.normal(0, 1, (max(3, H // 8), max(3, W // 8))).astype(np.float32)
    lo_img = Image.fromarray(((lo * 0.25 + 0.5) * 255).clip(0, 255).astype(np.uint8), "L")
    lo_img = lo_img.resize((W, H), Image.BICUBIC)
    lb = np.asarray(lo_img).astype(np.float32) / 255.0 * 2 - 1
    rgb = rgb * (1 + lb[..., None] * blotch)
    if speckle > 0:
        sp = rng.random((H, W))
        mask = sp < speckle
        rgb[mask] = rgb[mask] * 1.25 + 12
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a]).astype(np.uint8), "RGBA")


def add_scratches(img, seed, count=16, color=BONE, alpha=(18, 55), region=None) -> Image.Image:
    rng = random.Random(seed)
    W, H = img.size
    lay = Layer(img.size)
    for _ in range(count):
        if region:
            x = rng.uniform(region[0], region[2])
            y = rng.uniform(region[1], region[3])
        else:
            x, y = rng.uniform(0, W), rng.uniform(0, H)
        ln = rng.uniform(2.0, 9.0)
        ang = rng.uniform(-1.2, 1.9)
        pts = [(x, y)]
        for i in range(3):
            x += math.cos(ang) * ln / 3 + rng.uniform(-1, 1)
            y += math.sin(ang) * ln / 3 + rng.uniform(-1, 1)
            pts.append((x, y))
        lay.line(pts, rgba(color, rng.randint(*alpha)), width=rng.uniform(0.4, 0.9))
    return over(img, clip_to(lay.image(), img))


def add_edge_wear(img, seed, count=26, color=INK, alpha=(30, 110)) -> Image.Image:
    """Dark specks hugging the silhouette edge (handled after outline)."""
    rng = random.Random(seed)
    W, H = img.size
    a = np.asarray(img.getchannel("A")).astype(np.float32) / 255.0
    lay = Layer(img.size)
    for _ in range(count):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        ix, iy = int(clamp(x, 0, W - 1)), int(clamp(y, 0, H - 1))
        if a[iy, ix] < 0.5:
            continue
        # only near the edge
        r = 2
        y0, y1 = max(0, iy - r), min(H, iy + r + 1)
        x0, x1 = max(0, ix - r), min(W, ix + r + 1)
        if a[y0:y1, x0:x1].min() > 0.9:
            continue
        lay.ellipse(x, y, rng.uniform(0.7, 2.0), rng.uniform(0.5, 1.4),
                    rgba(color, rng.randint(*alpha)))
    return over(img, clip_to(lay.image(), img))


def ragged_bottom(img, seed, amount=7, region=(0.0, 1.0), side="bottom") -> Image.Image:
    """Bite random triangular chips out of the alpha channel along one edge."""
    rng = random.Random(seed)
    W, H = img.size
    mask = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(mask)
    t0, t1 = region
    x0, x1 = int(t0 * W), int(t1 * W)
    if side == "bottom":
        for x in range(x0, x1, 4):
            deep = rng.randint(0, amount)
            if deep <= 0:
                continue
            d.polygon([(x - 3, H + 1), (x + 5, H + 1), (x + 1, H - deep)], fill=0)
    elif side == "top":
        for x in range(x0, x1, 4):
            deep = rng.randint(0, amount)
            if deep <= 0:
                continue
            d.polygon([(x - 3, -1), (x + 5, -1), (x + 1, deep)], fill=0)
    elif side == "right":
        for y in range(int(t0 * H), int(t1 * H), 4):
            deep = rng.randint(0, amount)
            if deep <= 0:
                continue
            d.polygon([(W + 1, y - 3), (W + 1, y + 5), (W - deep, y + 1)], fill=0)
    elif side == "left":
        for y in range(int(t0 * H), int(t1 * H), 4):
            deep = rng.randint(0, amount)
            if deep <= 0:
                continue
            d.polygon([(-1, y - 3), (-1, y + 5), (deep, y + 1)], fill=0)
    out = img.copy()
    out.putalpha(ImageChops.multiply(img.getchannel("A"), mask))
    return out


def chip_holes(img, seed, count=6, rmin=1.5, rmax=5.0, region=None) -> Image.Image:
    rng = random.Random(seed)
    W, H = img.size
    mask = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(mask)
    for _ in range(count):
        if region:
            x = rng.uniform(region[0], region[2])
            y = rng.uniform(region[1], region[3])
        else:
            x, y = rng.uniform(0, W), rng.uniform(0, H)
        r = rng.uniform(rmin, rmax)
        n = rng.randint(5, 8)
        pts = []
        for i in range(n):
            a = math.tau * i / n + rng.uniform(-0.3, 0.3)
            rr = r * rng.uniform(0.55, 1.15)
            pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
        d.polygon([(int(px), int(py)) for px, py in pts], fill=0)
    out = img.copy()
    out.putalpha(ImageChops.multiply(img.getchannel("A"), mask))
    return out


# ----------------------------------------------------------------------------
# patterns
# ----------------------------------------------------------------------------


def pattern_vstripes(size, colors, widths, slant=0.0, y0=None, y1=None) -> Image.Image:
    W, H = size
    y0 = 0 if y0 is None else y0
    y1 = H if y1 is None else y1
    lay = Layer(size)
    x = -W * 2.0
    i = 0
    while x < W + W:
        w = widths[i % len(widths)]
        c = colors[i % len(colors)]
        dx = slant * (y1 - y0)
        lay.poly([(x, y0), (x + w, y0), (x + w + dx, y1), (x + dx, y1)], fill=c)
        x += w
        i += 1
    return lay.image()


def pattern_dots(size, colors, spacing=10.0, radius=3.0, offset=0.5) -> Image.Image:
    W, H = size
    lay = Layer(size)
    row = 0
    y = radius
    while y < H + spacing:
        xs = radius + (spacing * offset if row % 2 else 0.0)
        x = xs - spacing
        i = 0
        while x < W + spacing:
            lay.ellipse(x, y, radius, radius, colors[(row + i) % len(colors)])
            x += spacing
            i += 1
        y += spacing * 0.72
        row += 1
    return lay.image()


def pattern_checks(size, colors, cell=9.0) -> Image.Image:
    W, H = size
    lay = Layer(size)
    ny = int(H // cell) + 2
    nx = int(W // cell) + 2
    for j in range(ny):
        for i in range(nx):
            lay.rect(i * cell, j * cell, (i + 1) * cell, (j + 1) * cell,
                     colors[(i + j) % len(colors)])
    return lay.image()


def pattern_rosettes(size, base_color, spot_color, seed, count=26, scale=1.0) -> Image.Image:
    """Leopard-ish rosettes: 3-4 dark arcs around a lighter centre, painted on skin."""
    rng = random.Random(seed)
    W, H = size
    lay = Layer(size)
    for _ in range(count):
        x = rng.uniform(0, W)
        y = rng.uniform(0, H)
        r = rng.uniform(2.6, 5.2) * scale
        n = rng.randint(3, 4)
        a0 = rng.uniform(0, math.tau)
        for k in range(n):
            a = a0 + math.tau * k / n + rng.uniform(-0.2, 0.2)
            cx = x + math.cos(a) * r * 0.55
            cy = y + math.sin(a) * r * 0.55
            lay.ellipse(cx, cy, r * 0.42, r * 0.30, rgba(spot_color, 235),
                        rot=a + math.pi / 2, smooth=True)
        if rng.random() < 0.35:
            lay.ellipse(x, y, r * 0.22, r * 0.18, rgba(spot_color, 200))
    return lay.image()


def stitch_line(lay: Layer, pts, color, width=0.7, dash=2.6, gap=3.2, alpha=150):
    """Dashed hand-stitch along a polyline."""
    dense = catmull_rom(pts, samples=10) if len(pts) > 2 else pts
    total = 0.0
    segs = []
    for i in range(len(dense) - 1):
        x0, y0 = dense[i]
        x1, y1 = dense[i + 1]
        d = math.hypot(x1 - x0, y1 - y0)
        segs.append((d, x0, y0, x1, y1))
        total += d
    pos = 0.0
    on = True
    acc = 0.0
    for d, x0, y0, x1, y1 in segs:
        if d < 1e-6:
            continue
        step = 1.0 / d
        t = 0.0
        while t < 1.0:
            need = (dash if on else gap)
            remain = need - acc
            adv = min(remain / d, 1.0 - t)
            if on:
                lay.line([(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t),
                          (x0 + (x1 - x0) * (t + adv), y0 + (y1 - y0) * (t + adv))],
                         rgba(color, alpha), width=width)
            t += adv
            acc += adv * d
            if acc >= need - 1e-6:
                acc = 0.0
                on = not on


def thread(lay: Layer, pts, color, width=0.6, alpha=120):
    dense = catmull_rom(pts, samples=14)
    lay.line(dense, rgba(color, alpha), width=width)


# ----------------------------------------------------------------------------
# shape rendering helpers
# ----------------------------------------------------------------------------


def render_shape(size, polys, top=None, bottom=None, outline=1.3, rim=None, rim_px=2,
                 rim_strength=0.5, seed=None, grain=0.03) -> Image.Image:
    """Draw a multi-polygon shape, shade it vertically, outline it like the base art."""
    lay = Layer(size)
    for item in polys:
        pts, col = item[0], item[1]
        sm = item[2] if len(item) > 2 else True
        lay.poly(pts, col, smooth=sm)
    img = lay.image()
    if top is not None or bottom is not None:
        top = top if top is not None else (255, 255, 255)
        bottom = bottom if bottom is not None else (0, 0, 0)
        g = grad_v(size, top, bottom, alpha=110)
        g = clip_to(g, img)
        img = over(img, g)
    if rim is not None:
        img = add_rim(img, rim, rim_px, rim_strength)
    img = add_outline(img, outline)
    if seed is not None:
        img = add_grain(img, seed, grain=grain)
    return img


def darkened(img, color, opacity=1.0, mask=None) -> Image.Image:
    lay = Image.new("RGBA", img.size, rgba(color, 0))
    lay.putalpha(Image.new("L", img.size, int(255 * clamp(opacity))))
    lay = clip_to(lay, mask if mask is not None else img)
    return over(img, lay)


def compose_overlay(base, lay, seed=None, outline=1.25, rim=None, rim_px=2,
                    rim_strength=0.5, grain=0.03, clip=False, smooth_blur=0.0):
    """Rasterise a Layer (or use an RGBA image), treat it like a painted patch, composite."""
    img = lay.image() if isinstance(lay, Layer) else lay
    if smooth_blur > 0:
        img = img.filter(ImageFilter.GaussianBlur(smooth_blur))
    if clip:
        img = clip_to(img, base)
    if outline and outline > 0 and not clip:
        img = add_outline(img, outline)
    if rim is not None:
        img = add_rim(img, rim, rim_px, rim_strength)
    if seed is not None:
        img = add_grain(img, seed, grain=grain)
    return over(base, img)


# ----------------------------------------------------------------------------
# metrics
# ----------------------------------------------------------------------------


def alpha_array(img):
    return np.asarray(img.getchannel("A")).astype(np.float32) / 255.0


def opaque_fraction(img):
    return float((np.asarray(img.getchannel("A")) > 8).mean())


def bbox(img):
    return img.getchannel("A").getbbox()


def silhouette_delta(base, new, thr=0.5):
    """1 - IoU of the opaque silhouettes (0 = identical)."""
    a = alpha_array(base) > thr
    b = alpha_array(new) > thr
    inter = np.logical_and(a, b).sum()
    union = np.logical_or(a, b).sum()
    if union == 0:
        return 0.0
    return float(1.0 - inter / union)

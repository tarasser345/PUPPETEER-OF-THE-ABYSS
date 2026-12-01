#!/usr/bin/env python3
"""Procedural environment placeholders for "Puppeteers of the Abyss".

Deterministic Pillow/Numpy painter.  It rebuilds every PNG in
Assets/Game/Resources/Art/env and the review contact sheet in Tools/.

No Unity metadata is generated on purpose.
"""

from __future__ import annotations

import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ----------------------------------------------------------------------------
# Setup / palette
# ----------------------------------------------------------------------------

SEED = 0x50505445  # "PPTE"
random.seed(SEED)

ROOT = Path(__file__).resolve().parent.parent
ENV_DIR = ROOT / "Assets" / "Game" / "Resources" / "Art" / "env"
TOOLS_DIR = ROOT / "Tools"
SHEET_PATH = TOOLS_DIR / "contact_env.png"

PAL = {
    "INK": (10, 12, 16),
    "DEEP": (18, 22, 31),
    "SLATE": (28, 36, 49),
    "TEAL": (44, 74, 82),
    "MOSS": (63, 91, 78),
    "WINE": (110, 36, 48),
    "EMBER": (196, 85, 46),
    "AMBER": (224, 164, 92),
    "CANDLE": (255, 227, 176),
    "BONE": (217, 205, 184),
    "PORCELAIN": (239, 230, 214),
    "GOLD": (176, 138, 62),
}

INK = PAL["INK"]
DEEP = PAL["DEEP"]
SLATE = PAL["SLATE"]
TEAL = PAL["TEAL"]
MOSS = PAL["MOSS"]
WINE = PAL["WINE"]
EMBER = PAL["EMBER"]
AMBER = PAL["AMBER"]
CANDLE = PAL["CANDLE"]
BONE = PAL["BONE"]
PORCELAIN = PAL["PORCELAIN"]
GOLD = PAL["GOLD"]

FILE_SPECS = [
    ("plank.png", (256, 64), (0.5, 0.5)),
    ("wall.png", (256, 256), (0.5, 0.5)),
    ("curtain.png", (512, 1024), (0.5, 0.5)),
    ("backdrop.png", (1024, 1024), (0.5, 0.5)),
    ("pillar.png", (256, 1024), (0.5, 0.0)),
    ("lantern.png", (128, 192), (0.5, 0.1)),
    ("door.png", (256, 384), (0.5, 0.0)),
    ("spikes.png", (64, 48), (0.5, 0.0)),
    ("rope.png", (24, 512), (0.5, 0.5)),
    ("seats.png", (1024, 256), (0.5, 0.5)),
]
SPEC_BY_NAME = {n: (size, pivot) for n, size, pivot in FILE_SPECS}

TILE_X = {"plank", "wall", "curtain", "backdrop", "seats"}
TILE_Y = {"wall", "rope"}
OBJECTS = {"pillar.png", "lantern.png", "door.png", "spikes.png", "rope.png", "seats.png"}


# ----------------------------------------------------------------------------
# Colour / numeric helpers
# ----------------------------------------------------------------------------


def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else hi if v > hi else v


def mix(a, b, t):
    """Palette-only linear mix.  t may be a scalar."""
    t = clamp(float(t))
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def alpha(color, a=255):
    return (int(color[0]), int(color[1]), int(color[2]), int(max(0, min(255, a))))


def rgb_array(mixcolor):
    return np.asarray(mixcolor, dtype=np.float32)


def smoothstep(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def lerp_arr(a, b, t):
    t = np.asarray(t, dtype=np.float32)
    if t.ndim == 2:
        t = t[..., None]
    return a * (1.0 - t) + b * t


def ramp_rgb(t, stops):
    """Map a scalar field to a list of palette colours."""
    t = np.clip(np.asarray(t, dtype=np.float32), 0.0, 1.0)
    xs = np.linspace(0.0, 1.0, len(stops), dtype=np.float32)
    out = np.empty(t.shape + (3,), dtype=np.float32)
    for i in range(3):
        vals = np.asarray([c[i] for c in stops], dtype=np.float32)
        out[..., i] = np.interp(t, xs, vals).astype(np.float32)
    return out


def add_color(arr, color, mask):
    """Mix rgb array toward palette colour by a 0..1 mask."""
    t = np.asarray(mask, dtype=np.float32)
    if t.ndim == 2:
        t = t[..., None]
    t = np.clip(t, 0.0, 1.0)
    return arr * (1.0 - t) + np.asarray(color, dtype=np.float32)[None, None, :] * t


# ----------------------------------------------------------------------------
# Seamless noise
# ----------------------------------------------------------------------------


def periodic_value_noise(w, h, cx, cy, rng):
    cx = max(1, int(cx))
    cy = max(1, int(cy))
    grid = rng.random((cy, cx), dtype=np.float32)

    x = (np.arange(w, dtype=np.float32) + 0.5) * cx / w
    y = (np.arange(h, dtype=np.float32) + 0.5) * cy / h
    xi = np.floor(x).astype(np.int32)
    yi = np.floor(y).astype(np.int32)
    tx = x - xi
    ty = y - yi
    tx = tx * tx * (3.0 - 2.0 * tx)
    ty = ty * ty * (3.0 - 2.0 * ty)
    xi0 = xi % cx
    yi0 = yi % cy
    xi1 = (xi0 + 1) % cx
    yi1 = (yi0 + 1) % cy

    g00 = grid[np.ix_(yi0, xi0)]
    g10 = grid[np.ix_(yi0, xi1)]
    g01 = grid[np.ix_(yi1, xi0)]
    g11 = grid[np.ix_(yi1, xi1)]
    tx = tx[None, :]
    ty = ty[:, None]
    a = g00 * (1 - tx) + g10 * tx
    b = g01 * (1 - tx) + g11 * tx
    return (a * (1 - ty) + b * ty).astype(np.float32)


def fbm(w, h, cx, cy, octaves, seed, persistence=0.52):
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), dtype=np.float32)
    amp = 1.0
    total = 0.0
    for octave in range(max(1, int(octaves))):
        n = periodic_value_noise(
            w, h, cx * (2 ** octave), cy * (2 ** octave), rng
        )
        out += n * amp
        total += amp
        amp *= persistence
    out /= max(total, 1e-6)
    lo = float(out.min())
    hi = float(out.max())
    if hi - lo > 1e-6:
        out = (out - lo) / (hi - lo)
    return out.astype(np.float32)


def grain_noise(w, h, seed, fine=0.65, coarse=0.35):
    """Mostly seamless paper tooth (all low-frequency components wrap)."""
    rng = np.random.default_rng(seed)
    soft = fbm(w, h, max(2, w // 42), max(2, h // 42), 3, seed + 11)
    mid = fbm(w, h, max(3, w // 12), max(3, h // 12), 2, seed + 17)
    fine_n = rng.random((h, w), dtype=np.float32)
    field = fine * fine_n + coarse * (0.65 * soft + 0.35 * mid)
    return (field - 0.5).astype(np.float32)


def wrapped_delta(x, c, period):
    return ((x - c + period * 0.5) % period) - period * 0.5


def gaussian_patch(w, h, cx, cy, rx, ry, wrap_x=False):
    xx = np.arange(w, dtype=np.float32)[None, :]
    yy = np.arange(h, dtype=np.float32)[:, None]
    dx = wrapped_delta(xx, cx, w) if wrap_x else (xx - cx)
    dy = yy - cy
    return np.exp(-(((dx / rx) ** 2 + (dy / ry) ** 2) ** 1.18)).astype(np.float32)


# ----------------------------------------------------------------------------
# Image helpers / finish
# ----------------------------------------------------------------------------


def rgb_to_image(rgb, alpha_channel=None):
    arr = np.clip(np.round(rgb), 0, 255).astype(np.uint8)
    if alpha_channel is None:
        alpha_channel = np.full(arr.shape[:2], 255, dtype=np.uint8)
    else:
        alpha_channel = np.clip(np.round(alpha_channel), 0, 255).astype(np.uint8)
    rgba = np.dstack([arr, alpha_channel])
    return Image.fromarray(rgba, "RGBA")


def upscale(img, scale, resample=Image.Resampling.BICUBIC):
    return img.resize((img.width * scale, img.height * scale), resample)


def downsample_rgba(img, size):
    """Proper premultiplied-alpha downscale: avoids black fringes."""
    if img.size == size:
        return img.convert("RGBA")
    arr = np.asarray(img.convert("RGBA"), dtype=np.float32)
    a = arr[..., 3:4] / 255.0
    pm = np.concatenate([arr[..., :3] * a, arr[..., 3:4]], axis=2)
    pm8 = np.clip(np.round(pm), 0, 255).astype(np.uint8)
    small = Image.fromarray(pm8, "RGBA").resize(size, Image.Resampling.LANCZOS)
    out = np.asarray(small, dtype=np.float32)
    aa = out[..., 3:4]
    rgb = np.zeros_like(out[..., :3])
    nz = aa[..., 0] > 0
    rgb[nz] = out[..., :3][nz] / (aa[..., 0][nz, None] / 255.0)
    out[..., :3] = np.clip(rgb, 0, 255)
    out[out[..., 3] < 0.55, :3] = 0
    out[out[..., 3] < 0.55, 3] = 0
    return Image.fromarray(np.clip(np.round(out), 0, 255).astype(np.uint8), "RGBA")


def composite(base, layer):
    return Image.alpha_composite(base.convert("RGBA"), layer.convert("RGBA"))


def highres_layer(w, h, scale):
    return Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))


def clip_layer_to_mask(layer, mask_l):
    arr = np.asarray(layer.convert("RGBA")).copy()
    m = np.asarray(mask_l.convert("L")).astype(np.float32) / 255.0
    arr[..., 3] = np.clip(arr[..., 3].astype(np.float32) * m, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def ink_edges(im, threshold=24, strength=0.78):
    """A soft ink contour just inside the object silhouette."""
    im = im.convert("RGBA")
    a = np.asarray(im.getchannel("A"))
    if a.size == 0 or int(a.max()) == 0:
        return im
    er = np.asarray(Image.fromarray(a, "L").filter(ImageFilter.MinFilter(3)))
    edge = np.clip((a.astype(np.float32) - er.astype(np.float32)) / 90.0, 0, 1)
    edge[a < threshold] = 0.0
    edge = edge * strength
    arr = np.asarray(im).astype(np.float32)
    rgb = arr[..., :3]
    rgb = rgb * (1.0 - edge[..., None]) + np.asarray(INK, np.float32) * edge[..., None]
    arr[..., :3] = rgb
    return Image.fromarray(np.clip(np.round(arr), 0, 255).astype(np.uint8), "RGBA")


def paper_tooth(im, seed, amount=0.055, warm=0.35):
    """Fine watercolour grain plus sparse pigment settling."""
    arr = np.asarray(im.convert("RGBA")).astype(np.float32)
    h, w = arr.shape[:2]
    g = grain_noise(w, h, seed, fine=0.72, coarse=0.28)
    g = np.clip(g, -1.0, 1.0)
    bone = np.asarray(BONE, np.float32)[None, None, :]
    inkc = np.asarray(INK, np.float32)[None, None, :]
    pos = np.clip(g, 0, 1)[..., None] * amount
    neg = np.clip(-g, 0, 1)[..., None] * amount * (1.0 + warm * 0.1)
    rgb = arr[..., :3]
    rgb = rgb * (1.0 - pos - neg) + bone * pos + inkc * neg
    arr[..., :3] = rgb

    # A few tiny flecks of settled dust, fully deterministic.
    rng = np.random.default_rng(seed + 301)
    count = max(18, int(w * h / 9000))
    for _ in range(count):
        x = int(rng.integers(0, w))
        y = int(rng.integers(0, h))
        if arr[y, x, 3] < 8:
            continue
        col = mix(BONE, GOLD, float(rng.uniform(0.15, 0.65)))
        a = float(rng.uniform(0.04, 0.13))
        arr[y, x, :3] = arr[y, x, :3] * (1 - a) + np.asarray(col, np.float32) * a
    arr[arr[..., 3] < 0.55, :3] = 0
    return Image.fromarray(np.clip(np.round(arr), 0, 255).astype(np.uint8), "RGBA")


def save_png(im, name):
    size, _pivot = SPEC_BY_NAME[name]
    assert im.mode == "RGBA", f"{name}: expected RGBA, got {im.mode}"
    assert im.size == size, f"{name}: expected {size}, got {im.size}"
    ENV_DIR.mkdir(parents=True, exist_ok=True)
    im.save(ENV_DIR / name, format="PNG", optimize=True)


def finish(name, hi, scale, ink=False, grain_seed_off=0, grain_amount=0.05):
    size = SPEC_BY_NAME[name][0]
    im = downsample_rgba(hi, size)
    opaque = name not in OBJECTS
    if opaque:
        arr = np.asarray(im).copy()
        arr[..., 3] = 255
        im = Image.fromarray(arr, "RGBA")
    else:
        arr = np.asarray(im).copy()
        arr[arr[..., 3] < 0.55, :3] = 0
        arr[arr[..., 3] < 0.55, 3] = 0
        im = Image.fromarray(arr, "RGBA")
        if ink:
            im = ink_edges(im, threshold=26, strength=0.70)
    im = paper_tooth(im, SEED + 137 * (sum(name.encode()) % 97) + grain_seed_off,
                     amount=grain_amount)
    if opaque:
        arr = np.asarray(im).copy()
        arr[..., 3] = 255
        im = Image.fromarray(arr, "RGBA")
    else:
        arr = np.asarray(im).copy()
        arr[arr[..., 3] < 0.55, :3] = 0
        arr[arr[..., 3] < 0.55, 3] = 0
        im = Image.fromarray(arr, "RGBA")
    save_png(im, name)
    return im


# ----------------------------------------------------------------------------
# Shared small painters
# ----------------------------------------------------------------------------


def draw_scratches(draw, w, h, rng, count, scale, color, max_alpha=65,
                   margin=3):
    """Thin short wear marks; kept out of the outer 2 px for tile safety."""
    for _ in range(count):
        x = rng.uniform(margin, w - margin)
        y = rng.uniform(margin, h - margin)
        length = rng.uniform(2.0, min(18.0, w * 0.18))
        ang = rng.uniform(-0.9, 0.5)
        x2 = x + math.cos(ang) * length
        y2 = y + math.sin(ang) * length
        a = int(rng.uniform(max_alpha * 0.25, max_alpha))
        draw.line(
            [(x * scale, y * scale), (x2 * scale, y2 * scale)],
            fill=alpha(color, a),
            width=max(1, int(scale * rng.uniform(0.45, 1.0))),
        )


def draw_speckles(draw, w, h, rng, count, scale, margin=2):
    for _ in range(count):
        x = rng.uniform(margin, w - margin)
        y = rng.uniform(margin, h - margin)
        r = rng.uniform(0.25, 1.15)
        col = mix(BONE, GOLD, rng.uniform(0.0, 0.8))
        a = int(rng.uniform(10, 42))
        draw.ellipse(
            [(x - r) * scale, (y - r) * scale, (x + r) * scale, (y + r) * scale],
            fill=alpha(col, a),
        )


# ----------------------------------------------------------------------------
# 1. plank.png
# ----------------------------------------------------------------------------


def gen_plank():
    W, H, S = 256, 64, 3
    rng = random.Random(SEED + 101)

    yy = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    broad = fbm(W, H, 3, 7, 4, SEED + 102)
    grain = fbm(W, H, 6, 48, 4, SEED + 103)
    knot_n = fbm(W, H, 2, 11, 3, SEED + 104)

    base_stops = [
        mix(INK, DEEP, 0.70),
        mix(DEEP, WINE, 0.44),
        mix(WINE, GOLD, 0.10),
        mix(WINE, DEEP, 0.58),
        mix(DEEP, INK, 0.34),
        INK,
    ]
    t = np.clip(
        0.12 + 0.72 * (yy ** 0.82)
        + 0.10 * (broad - 0.5)
        + 0.08 * (grain - 0.5),
        0.0, 1.0,
    )
    rgb = ramp_rgb(t, base_stops)

    # Fine incised grain.  A lot of the wood character lives here.
    lines = smoothstep((grain - 0.56) / 0.22)
    rgb = add_color(rgb, mix(GOLD, BONE, 0.40), lines * 0.13)
    dark_lines = smoothstep((0.36 - grain) / 0.20)
    rgb = add_color(rgb, mix(INK, WINE, 0.18), dark_lines * 0.17)
    rgb = add_color(
        rgb,
        mix(WINE, GOLD, 0.12),
        0.18 * np.exp(-((yy - 0.28) / 0.22) ** 2) * (0.35 + 0.65 * broad),
    )

    # Dark decay along the bottom edge + a broken top bevel.
    rgb = add_color(rgb, INK, smoothstep((yy - 0.58) / 0.42) * 0.34)
    rgb = add_color(
        rgb, mix(GOLD, BONE, 0.35),
        np.exp(-((yy - 0.045) / 0.030) ** 2) * 0.22,
    )
    rgb = add_color(
        rgb, INK,
        np.clip((0.032 - yy) / 0.032, 0, 1) * 0.55,
    )
    # Saw-tooth worn hollows (subtle, under the grain strokes).
    for cx, cy, rx, ry in ((72, 34, 22, 7), (171, 25, 16, 5), (211, 44, 10, 3)):
        d = gaussian_patch(W, H, cx, cy, rx, ry)
        rgb = add_color(rgb, mix(DEEP, WINE, 0.18), d * 0.16)

    base = rgb_to_image(rgb)
    hi = upscale(base, S, Image.Resampling.BICUBIC)
    hi = hi.convert("RGBA")

    # Long hand-drawn grain streaks.  Paths are periodic in X.
    layer = highres_layer(W, H, S)
    d = ImageDraw.Draw(layer)
    for _ in range(48):
        y0 = rng.uniform(3.0, H - 4.0)
        amp = rng.uniform(0.22, 1.25)
        ph = rng.uniform(0, math.tau)
        k1 = rng.choice((1, 2, 3))
        k2 = rng.choice((3, 5, 7))
        pts = []
        for xi in range(0, W + 1, 2):
            xf = xi / W
            y = (
                y0
                + amp * math.sin(math.tau * k1 * xf + ph)
                + 0.32 * math.sin(math.tau * k2 * xf + ph * 1.9)
            )
            pts.append((xi * S, y * S))
        dark = rng.random() < 0.58
        color = mix(INK, WINE, 0.22) if dark else mix(GOLD, BONE, 0.28)
        aa = rng.randint(15, 48 if dark else 30)
        d.line(pts, fill=alpha(color, aa),
               width=max(1, int(round(rng.uniform(0.45, 1.25) * S))),
               joint="curve")

    # Knots with concentric, slightly irregular rings.
    for cx, cy, rx, ry in ((86, 36, 10.5, 5.8), (180, 22, 6.4, 4.0),
                           (231, 51, 5.1, 2.7)):
        for i in range(4):
            rx_i = rx * (0.30 + i * 0.20)
            ry_i = ry * (0.28 + i * 0.20)
            box = [(cx - rx_i) * S, (cy - ry_i) * S,
                   (cx + rx_i) * S, (cy + ry_i) * S]
            c = mix(INK, WINE, 0.28) if i % 2 == 0 else mix(GOLD, DEEP, 0.70)
            d.arc(box, 8 + i * 11, 352 - i * 7,
                  fill=alpha(c, 90 - i * 12), width=max(1, round(S * 0.9)))
        d.ellipse([(cx - rx * 0.16) * S, (cy - ry * 0.16) * S,
                   (cx + rx * 0.16) * S, (cy + ry * 0.16) * S],
                  fill=alpha(INK, 150))

    # Chipped top edge and splinter cracks.
    chipped = [
        (139, 0), (145, 4.5), (151, 1.5), (157, 5.5), (161, 0),
    ]
    d.polygon([(x * S, y * S) for x, y in chipped], fill=alpha(INK, 225))
    d.line([(153 * S, 0), (158 * S, 8 * S), (165 * S, 12 * S)],
           fill=alpha(mix(INK, WINE, 0.2), 150), width=round(0.8 * S))
    d.line([(145 * S, 2 * S), (142 * S, 8 * S)],
           fill=alpha(mix(GOLD, BONE, 0.4), 80), width=1)
    # small missing flake in the lower dark area
    d.polygon([(59 * S, 55 * S), (64 * S, 58 * S), (69 * S, 55 * S),
               (64 * S, 61 * S)], fill=alpha(INK, 95))

    # Forged iron nails with tarnished heads.
    for i, (nx, ny) in enumerate(((37, 13), (96, 11.5), (162, 14.5), (220, 12))):
        rad = 2.6 + (i % 2) * 0.5
        d.ellipse([(nx - rad - 2.1) * S, (ny - rad + 1.2) * S,
                   (nx + rad + 1.6) * S, (ny + rad + 3.1) * S],
                  fill=alpha(INK, 105))
        d.ellipse([(nx - rad - 1.0) * S, (ny - rad - 1.0) * S,
                   (nx + rad + 1.0) * S, (ny + rad + 1.0) * S],
                  fill=alpha(mix(DEEP, WINE, 0.22), 230))
        d.ellipse([(nx - rad) * S, (ny - rad) * S,
                   (nx + rad) * S, (ny + rad) * S],
                  fill=alpha(mix(SLATE, GOLD, 0.45), 255))
        d.arc([(nx - rad - 0.5) * S, (ny - rad - 0.6) * S,
               (nx + rad + 0.5) * S, (ny + rad + 0.4) * S],
              182, 312, fill=alpha(mix(BONE, GOLD, 0.32), 170),
              width=max(1, int(round(0.7 * S))))
        d.ellipse([(nx - 0.7) * S, (ny + 0.1) * S,
                   (nx + 0.8) * S, (ny + 1.7) * S],
                  fill=alpha(mix(WINE, EMBER, 0.35), 100))

    draw_speckles(d, W, H, rng, 28, S, margin=4)
    hi = composite(hi, layer)

    # Final tiny scratches in a separate layer (wrap-safe margin).
    scr = highres_layer(W, H, S)
    ds = ImageDraw.Draw(scr)
    draw_scratches(ds, W, H, rng, 34, S, mix(BONE, GOLD, 0.25),
                   max_alpha=42, margin=4)
    hi = composite(hi, scr)
    return finish("plank.png", hi, S, ink=False, grain_amount=0.052)


# ----------------------------------------------------------------------------
# 2. wall.png
# ----------------------------------------------------------------------------


def make_jagged_path(points, rng, scale, subdivision=5, jitter=1.4):
    """Turn coarse anchors into a fine, splintered polyline (final coords)."""
    out = []
    for i in range(len(points) - 1):
        x0, y0 = points[i]
        x1, y1 = points[i + 1]
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy)
        nx, ny = (-dy / max(length, 1e-6), dx / max(length, 1e-6))
        for k in range(subdivision):
            t = k / subdivision
            j = rng.uniform(-jitter, jitter)
            out.append((
                (x0 + dx * t + nx * j) * scale,
                (y0 + dy * t + ny * j) * scale,
            ))
    out.append((points[-1][0] * scale, points[-1][1] * scale))
    return out


def draw_crack(draw, rng, scale, anchors, width=1.2, alpha_val=215,
               branches=2, branch_len=20):
    pts = make_jagged_path(anchors, rng, scale, subdivision=4, jitter=1.5)
    # soft dark halo
    draw.line(pts, fill=alpha(INK, 100), width=max(2, int(round(width * scale * 2.4))),
              joint="curve")
    draw.line(pts, fill=alpha(mix(INK, DEEP, 0.15), alpha_val),
              width=max(1, int(round(width * scale))), joint="curve")
    # tiny catching-light edge
    shifted = [(x + scale * 0.9, y - scale * 1.0) for x, y in pts]
    draw.line(shifted, fill=alpha(mix(BONE, TEAL, 0.58), 58),
              width=max(1, int(round(scale * 0.55))), joint="curve")
    if branches and len(anchors) > 2:
        for _ in range(branches):
            idx = rng.randrange(max(1, len(anchors) // 2), len(anchors) - 1)
            bx, by = anchors[idx]
            ang = rng.choice((-1, 1)) * rng.uniform(0.35, 1.1)
            ln = rng.uniform(branch_len * 0.35, branch_len)
            tx = bx + math.cos(ang) * ln
            ty = by + math.sin(ang) * ln
            draw_crack(draw, rng, scale, [(bx, by), ((bx + tx) / 2, (by + ty) / 2 - 2), (tx, ty)],
                       width=width * 0.6, alpha_val=alpha_val - 30,
                       branches=0)
    # chips at the tip
    x, y = anchors[-1]
    for _ in range(2):
        px = x + rng.uniform(-2.2, 2.2)
        py = y + rng.uniform(-2.2, 2.2)
        r = rng.uniform(0.7, 1.7)
        draw.polygon([(px * scale, (py - r) * scale),
                      ((px + r) * scale, py * scale),
                      (px * scale, (py + r * 0.6) * scale)],
                     fill=alpha(INK, 115))


def gen_wall():
    W = H = 256
    S = 3
    rng = random.Random(SEED + 201)

    n_broad = fbm(W, H, 3, 3, 5, SEED + 202)
    n_medium = fbm(W, H, 11, 11, 4, SEED + 203)
    n_fine = fbm(W, H, 38, 38, 3, SEED + 204)
    n_damp = fbm(W, H, 2, 9, 4, SEED + 205)

    t = np.clip(
        0.22
        + 0.34 * n_broad
        + 0.15 * (n_medium - 0.5)
        + 0.07 * (n_fine - 0.5),
        0, 1,
    )
    plaster_stops = [
        mix(INK, DEEP, 0.55),
        mix(DEEP, TEAL, 0.20),
        mix(SLATE, TEAL, 0.40),
        mix(SLATE, MOSS, 0.24),
        mix(TEAL, BONE, 0.22),
    ]
    rgb = ramp_rgb(t, plaster_stops)
    rgb = add_color(rgb, mix(INK, WINE, 0.26),
                    smoothstep((n_damp - 0.60) / 0.24) * 0.22)
    rgb = add_color(rgb, mix(MOSS, INK, 0.25),
                    smoothstep((n_medium - 0.64) / 0.20) * 0.24)
    rgb = add_color(rgb, mix(BONE, TEAL, 0.62),
                    smoothstep((n_fine - 0.78) / 0.14) * 0.16)

    # Faded damask-paper remnants.  Kept off the 13 px border for clean seams.
    xx = np.arange(W, dtype=np.float32)[None, :]
    yy = np.arange(H, dtype=np.float32)[:, None]
    p1 = gaussian_patch(W, H, 75, 74, 53, 73)
    p2 = gaussian_patch(W, H, 191, 183, 43, 48)
    edge_warp = 0.23 * (fbm(W, H, 13, 13, 4, SEED + 206) - 0.5)
    field = np.maximum(p1 * 0.95, p2 * 0.78) + edge_warp
    mask = smoothstep((field - 0.40) / 0.075)
    inner = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy))
    mask *= smoothstep(inner / 13.0)
    mask = np.clip(mask, 0, 1)

    wall = rgb_to_image(rgb)
    wall_hi = upscale(wall, S, Image.Resampling.BICUBIC)

    # Paper fill: darker, wine toned, with tiny damask ghosting.
    wp_t = np.clip(0.45 + 0.20 * (n_medium - 0.5) + 0.16 * (n_broad - 0.5), 0, 1)
    wp_rgb = ramp_rgb(wp_t, [
        mix(WINE, INK, 0.45),
        mix(WINE, DEEP, 0.36),
        mix(WINE, EMBER, 0.18),
        mix(WINE, GOLD, 0.12),
    ])
    wp_rgb = add_color(wp_rgb, mix(GOLD, BONE, 0.22),
                       smoothstep((n_damp - 0.62) / 0.20) * 0.12)
    wp = upscale(rgb_to_image(wp_rgb), S, Image.Resampling.BICUBIC).convert("RGBA")

    dam = highres_layer(W, H, S)
    dd = ImageDraw.Draw(dam)
    for row, cy in enumerate(range(8, H + 24, 42)):
        offset = 16 if row % 2 else 0
        for cx in range(offset, W + 20, 32):
            # small abstract fleur / diamond; alpha is deliberately low
            c = mix(GOLD, DEEP, 0.55)
            a = 38 if (cx + cy) % 3 else 26
            ddraw = dd
            pts = [
                ((cx) * S, (cy - 6) * S),
                ((cx + 7) * S, cy * S),
                ((cx) * S, (cy + 6) * S),
                ((cx - 7) * S, cy * S),
            ]
            ddraw.line(pts + [pts[0]], fill=alpha(c, a),
                       width=max(1, int(round(S * 0.7))), joint="curve")
            ddraw.arc([(cx - 9) * S, (cy - 12) * S,
                       (cx + 9) * S, (cy + 12) * S],
                      200, 340, fill=alpha(c, a), width=max(1, int(round(S * 0.55))))
            ddraw.ellipse([(cx - 1.7) * S, (cy - 1.7) * S,
                           (cx + 1.7) * S, (cy + 1.7) * S],
                          fill=alpha(mix(GOLD, INK, 0.35), a))
    # vertical panel seams
    for sx in (75, 191):
        dd.line([(sx * S, 0), (sx * S, H * S)], fill=alpha(INK, 40),
                width=max(1, int(round(S * 0.9))))

    wp = composite(wp, dam)
    mask_l = Image.fromarray(np.clip(mask * 255, 0, 255).astype(np.uint8), "L")
    mask_hi = mask_l.resize((W * S, H * S), Image.Resampling.BILINEAR)
    wp_arr = np.asarray(wp).copy()
    wp_arr[..., 3] = np.asarray(mask_hi).astype(np.uint8)
    wall_hi = composite(wall_hi, Image.fromarray(wp_arr, "RGBA"))

    # Peel highlights / edge shadow on the paper tears.
    mask_np = np.asarray(mask_hi).astype(np.float32) / 255.0
    m_img = Image.fromarray((mask_np * 255).astype(np.uint8), "L")
    eroded = np.asarray(m_img.filter(ImageFilter.MinFilter(5))).astype(np.float32) / 255.0
    edge = np.clip(mask_np - eroded, 0, 1)
    edge_glow = Image.fromarray(np.clip(edge * 255 * 0.9, 0, 255).astype(np.uint8), "L")
    edge_glow = edge_glow.filter(ImageFilter.GaussianBlur(S * 0.45))
    edge_layer = Image.new("RGBA", (W * S, H * S), alpha(mix(BONE, TEAL, 0.54), 255))
    edge_layer.putalpha(edge_glow)
    wall_hi = composite(wall_hi, edge_layer)

    # Heavy cracked-plaster drawing.
    cr = highres_layer(W, H, S)
    dc = ImageDraw.Draw(cr)
    draw_crack(dc, rng, S, [(202, 22), (190, 55), (196, 84), (181, 113),
                            (188, 143), (177, 168), (184, 194), (174, 223)],
               width=1.25, alpha_val=230, branches=3, branch_len=28)
    draw_crack(dc, rng, S, [(24, 96), (34, 116), (30, 145), (45, 164), (42, 188)],
               width=1.0, alpha_val=210, branches=2, branch_len=20)
    draw_crack(dc, rng, S, [(142, 221), (129, 199), (134, 181), (122, 166)],
               width=0.85, alpha_val=180, branches=1, branch_len=16)
    draw_crack(dc, rng, S, [(104, 25), (109, 44), (101, 56)],
               width=0.75, alpha_val=170, branches=1, branch_len=13)
    # loose flakes at crack mouths
    for fx, fy in ((187, 96), (197, 160), (43, 152), (117, 67)):
        pts = []
        n = rng.randint(3, 5)
        for i in range(n):
            ang = math.tau * i / n + rng.uniform(-0.3, 0.3)
            rad = rng.uniform(1.6, 4.2)
            pts.append(((fx + math.cos(ang) * rad) * S,
                        (fy + math.sin(ang) * rad * 0.7) * S))
        dc.polygon(pts, fill=alpha(mix(BONE, TEAL, 0.56), 65))
        dc.line(pts + [pts[0]], fill=alpha(INK, 155),
                width=max(1, int(round(S * 0.7))))
    wall_hi = composite(wall_hi, cr)

    # Damp runs and drips, wrapped away from the exact borders.
    drips = highres_layer(W, H, S)
    dr = ImageDraw.Draw(drips)
    for cx, top, length, wid, aa in (
        (58, 17, 68, 4.5, 20), (92, 11, 31, 3.0, 15), (213, 34, 89, 5.0, 22),
        (235, 169, 41, 2.5, 12),
    ):
        pts = []
        for i in range(16):
            t = i / 15
            x = cx + math.sin(t * 7.0 + cx) * 1.2 + t * 1.3
            y = top + t * length
            pts.append((x * S, y * S))
        dr.line(pts, fill=alpha(mix(INK, WINE, 0.36), aa + 18),
                width=max(1, int(round(wid * S * (1 - 0.45 * 0.4)))),
                joint="curve")
        dr.ellipse([(cx - 1.7) * S, (top + length - 2) * S,
                    (cx + 1.7) * S, (top + length + 2) * S],
                   fill=alpha(mix(INK, MOSS, 0.45), aa + 20))
    drips = drips.filter(ImageFilter.GaussianBlur(S * 2.2))
    wall_hi = composite(wall_hi, drips)

    # Fine scratches, gilded flakes, dust.
    det = highres_layer(W, H, S)
    ds = ImageDraw.Draw(det)
    draw_scratches(ds, W, H, rng, 44, S, mix(BONE, GOLD, 0.34),
                   max_alpha=48, margin=10)
    for _ in range(7):
        x = rng.uniform(20, W - 20)
        y = rng.uniform(20, H - 20)
        rw = rng.uniform(1.0, 3.1)
        rh = rng.uniform(0.5, 1.3)
        ds.polygon([((x - rw) * S, y * S), (x * S, (y - rh) * S),
                    ((x + rw) * S, (y + rh * 0.4) * S),
                    ((x + rw * 0.2) * S, (y + rh) * S)],
                   fill=alpha(mix(GOLD, AMBER, 0.25), rng.randint(35, 75)))
    draw_speckles(ds, W, H, rng, 55, S, margin=8)
    wall_hi = composite(wall_hi, det)

    # A dusty cobweb in a quiet upper corner.
    web = highres_layer(W, H, S)
    dw = ImageDraw.Draw(web)
    hub = (26, 27)
    for ang in (0.25, 0.75, 1.2, 1.9):
        ex = hub[0] + math.cos(ang) * 27
        ey = hub[1] + math.sin(ang) * 27
        dw.line([hub[0] * S, hub[1] * S, ex * S, ey * S],
                fill=alpha(mix(BONE, TEAL, 0.65), 28), width=max(1, int(round(S * 0.45))))
    for r in (7, 13, 20):
        box = [(hub[0] - r) * S, (hub[1] - r) * S,
               (hub[0] + r) * S, (hub[1] + r) * S]
        dw.arc(box, 14, 104, fill=alpha(mix(BONE, TEAL, 0.60), 23),
               width=max(1, int(round(S * 0.4))))
    wall_hi = composite(wall_hi, web)

    return finish("wall.png", wall_hi, S, ink=False, grain_amount=0.045)


# ----------------------------------------------------------------------------
# 3. curtain.png
# ----------------------------------------------------------------------------


def gen_curtain():
    W, H = 512, 1024
    S = 2
    rng = random.Random(SEED + 301)

    u = (np.arange(W, dtype=np.float32)[None, :] + 0.5) / W
    v = (np.arange(H, dtype=np.float32)[:, None] + 0.5) / H
    n_broad = fbm(W, H, 3, 5, 5, SEED + 302)
    n_fine = fbm(W, H, 19, 23, 3, SEED + 303)
    n_warp = fbm(W, H, 2, 3, 3, SEED + 304)

    # Deep vertical pleats, bent by the weight of the cloth.
    bend = (
        0.010 * np.sin(math.tau * (v * 1.4 + 0.17))
        + 0.0045 * np.sin(math.tau * (v * 4.1 + 0.53))
    )
    phase = math.tau * (u * 7.0 + bend)
    fold_a = 0.5 + 0.5 * np.cos(phase - 0.85)
    fold_b = 0.5 + 0.5 * np.cos(phase * 2.0 + 1.1)
    gather = 0.5 + 0.5 * np.cos(math.tau * (u * 13.0 + 0.05 * np.sin(math.tau * v * 2)))
    profile = (
        0.28
        + 0.48 * fold_a
        + 0.10 * fold_b
        + 0.055 * gather
        + 0.12 * (n_broad - 0.5)
        + 0.045 * (n_fine - 0.5)
    )
    illumination = (
        0.47
        + 0.38 * np.exp(-((v - 0.25) / 0.41) ** 2)
        + 0.13 * (0.5 + 0.5 * np.cos(math.tau * (u - 0.22)))
    )
    profile *= illumination
    profile = np.clip(profile, 0, 1)

    stops = [
        mix(INK, DEEP, 0.60),
        mix(DEEP, WINE, 0.52),
        mix(WINE, DEEP, 0.37),
        mix(WINE, EMBER, 0.20),
        mix(mix(WINE, EMBER, 0.36), GOLD, 0.10),
    ]
    rgb = ramp_rgb(profile, stops)

    # Velvet: dense vertical pile, faded crests, age.  All mixes are periodic.
    pile = smoothstep((n_fine - 0.52) / 0.24)
    rgb = add_color(rgb, mix(GOLD, BONE, 0.36), pile * 0.055)
    rgb = add_color(rgb, INK, smoothstep((0.36 - profile) / 0.23) * 0.16)
    faded = smoothstep((n_broad - 0.64) / 0.17) * (0.4 + 0.6 * fold_a)
    rgb = add_color(rgb, mix(WINE, GOLD, 0.28), faded * 0.10)
    # A sooty header shadow, a low dusty hem and damp patches.
    rgb = add_color(rgb, INK, np.exp(-((v - 0.015) / 0.055) ** 2) * 0.44)
    rgb = add_color(rgb, INK, smoothstep((v - 0.68) / 0.40) * 0.20)
    rgb = add_color(rgb, mix(INK, MOSS, 0.35),
                    smoothstep((n_broad - 0.68) / 0.20) * (0.22 * smoothstep((v - 0.60) / 0.28)))

    base = rgb_to_image(rgb)
    hi = upscale(base, S, Image.Resampling.BICUBIC).convert("RGBA")

    # Worn horizontal creases and a few long pile fibers.
    layer = highres_layer(W, H, S)
    d = ImageDraw.Draw(layer)
    for _ in range(22):
        vv = rng.uniform(0.06, 0.90)
        x0 = rng.uniform(0, W * 0.35)
        x1 = rng.uniform(W * 0.60, W)
        y0 = vv * H + rng.uniform(-5, 5)
        y1 = vv * H + rng.uniform(-10, 10)
        col = mix(INK, WINE, 0.32) if rng.random() < 0.7 else mix(GOLD, DEEP, 0.50)
        d.line([(x0 * S, y0 * S), ((x0 + 100) * S, (y0 + 2) * S),
                ((x1 - 100) * S, (y1 - 3) * S), (x1 * S, y1 * S)],
               fill=alpha(col, rng.randint(8, 26)),
               width=max(1, int(round(S * rng.uniform(0.5, 1.8)))), joint="curve")
    for _ in range(240):
        x = rng.uniform(2, W - 2)
        y = rng.uniform(20, H - 16)
        ln = rng.uniform(2, 18)
        d.line([(x * S, y * S), ((x + rng.uniform(-1.2, 1.2)) * S, (y + ln) * S)],
               fill=alpha(mix(GOLD, BONE, 0.25), rng.randint(4, 13)),
               width=max(1, int(round(S * 0.4))))
    hi = composite(hi, layer)

    # ------------------------------------------------------------------ tears
    tears = [
        (145, 520, 17, 112, -0.045),
        (356, 728, 25, 83, 0.08),
        (96, 800, 9, 49, -0.10),
    ]
    tear_layer = highres_layer(W, H, S)
    dt = ImageDraw.Draw(tear_layer)
    for idx, (cx, cy, half_w, length, lean) in enumerate(tears):
        top = cy - length / 2
        bot = cy + length / 2
        left = []
        right = []
        steps = 13
        for i in range(steps + 1):
            t = i / steps
            y = top + t * length
            center = cx + lean * (y - cy)
            wob_l = rng.uniform(0.35, 1.0)
            wob_r = rng.uniform(0.35, 1.0)
            width_here = half_w * (
                0.20 + 0.80 * math.sin(math.pi * t) ** 0.55
            ) * (1 + 0.12 * math.sin(t * 15 + idx))
            left.append((center - width_here * wob_l, y))
            right.append((center + width_here * wob_r, y))
        poly = left + list(reversed(right))
        # dark opening, faint dusty red interior edge
        dt.polygon([(x * S, y * S) for x, y in poly],
                   fill=alpha(mix(INK, DEEP, 0.20), 255))
        inner = []
        for x, y in left:
            inner.append(((cx + (x - cx) * 0.62) * S, y * S))
        dt.polygon([(x, y) for x, y in inner] + [(x, y) for x, y in reversed(right)],
                   fill=alpha(mix(INK, WINE, 0.10), 200))
        # frayed lip on one side
        for edge_pts, sign in ((left, -1), (right, 1)):
            for i in range(3, len(edge_pts) - 2, 2):
                x, y = edge_pts[i]
                nx = x + sign * rng.uniform(1.0, 4.0)
                ny = y + rng.uniform(-2.5, 2.5)
                dt.line([(x * S, y * S), (nx * S, ny * S)],
                        fill=alpha(mix(WINE, GOLD, 0.28), rng.randint(65, 125)),
                        width=max(1, int(round(S * 0.55))))
        # a couple of stretched fibers bridging the hole
        for j in range(2):
            yy = top + length * (0.30 + j * 0.28)
            dt.line([((cx - half_w * 0.9) * S, yy * S),
                     ((cx + half_w * 0.7) * S, (yy + rng.uniform(-4, 4)) * S)],
                    fill=alpha(mix(WINE, DEEP, 0.25), 110),
                    width=max(1, int(round(S * 0.45))))
    hi = composite(hi, tear_layer)

    # --------------------------------------------------------------- fringe
    fringe_top = 914.0
    fringe_layer = highres_layer(W, H, S)
    df = ImageDraw.Draw(fringe_layer)
    # dark hem behind the bullion
    df.rectangle([0, (fringe_top - 6) * S, W * S, H * S],
                 fill=alpha(INK, 225))
    # scalloped velvet hem
    for i in range(0, W, 32):
        box = [i * S, (fringe_top - 20) * S, (i + 32) * S, (fringe_top + 12) * S]
        df.arc(box, 0, 180, fill=alpha(mix(WINE, DEEP, 0.42), 255),
               width=max(2, int(round(S * 5))))
    # braid
    for y, col, wd in (
        (fringe_top - 4, mix(GOLD, DEEP, 0.48), 4.0),
        (fringe_top + 2, mix(GOLD, BONE, 0.24), 1.8),
        (fringe_top + 8, mix(WINE, GOLD, 0.25), 3.2),
    ):
        df.line([0, y * S, W * S, y * S], fill=alpha(col, 245),
                width=max(1, int(round(wd * S))))
    # small repeating braid knots
    for x in range(0, W, 16):
        df.ellipse([(x - 2.2) * S, (fringe_top - 5) * S,
                    (x + 2.2) * S, (fringe_top + 1) * S],
                   fill=alpha(mix(GOLD, INK, 0.38), 195))
        df.arc([(x - 2.2) * S, (fringe_top - 5) * S,
                (x + 2.2) * S, (fringe_top + 1) * S],
               200, 340, fill=alpha(mix(AMBER, BONE, 0.2), 80),
               width=max(1, int(round(S * 0.55))))

    # Bullion threads.  Lengths are a periodic function of x, so the tile seam
    # cuts a regular thread rather than a randomly pasted stripe.
    rng_threads = random.Random(SEED + 307)
    for i, x in enumerate(np.arange(1.0, W, 3.0)):
        xf = x / W
        wob = 0.65 * math.sin(math.tau * (xf * 5.0 + 0.2)) + 0.25 * math.sin(
            math.tau * (xf * 17.0 + 0.7)
        )
        length = 78.0 + 15.0 * math.sin(math.tau * (xf * 3.0 + 0.4)) + 4.0 * math.sin(
            math.tau * (xf * 11.0 + 0.1)
        )
        top = fringe_top + 10.0
        bottom = min(H - 2.0, top + length)
        lean = 0.8 * math.sin(math.tau * (xf * 2.0 + 0.3)) + rng_threads.uniform(-0.75, 0.75)
        if i % 7 == 0:
            col = mix(GOLD, BONE, 0.36)
            aa = 200
        elif i % 5 == 0:
            col = mix(GOLD, DEEP, 0.45)
            aa = 220
        else:
            col = mix(GOLD, WINE, 0.35)
            aa = 170
        df.line([(x * S, top * S), ((x + lean * 0.45 + wob) * S, ((top + bottom) * 0.5) * S),
                 ((x + lean + wob * 0.4) * S, bottom * S)],
                fill=alpha(col, aa), width=max(1, int(round(S * 0.75))))
        if i % 2 == 0:
            df.point([(x * S, (bottom - 1) * S)], fill=alpha(mix(GOLD, CANDLE, 0.2), 110))
    hi = composite(hi, fringe_layer)

    # Dust motes, loose lint, edge haze.  Motes stay away from the tile seam.
    dust = highres_layer(W, H, S)
    dm = ImageDraw.Draw(dust)
    for _ in range(120):
        x = rng.uniform(6, W - 6)
        y = rng.uniform(10, H - 8)
        a = rng.randint(5, 34)
        r = rng.uniform(0.3, 1.5)
        col = mix(CANDLE, GOLD, rng.uniform(0.1, 0.8))
        dm.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S],
                   fill=alpha(col, a))
    hi = composite(hi, dust)

    return finish("curtain.png", hi, S, ink=False, grain_amount=0.048)


# ----------------------------------------------------------------------------
# 4. backdrop.png
# ----------------------------------------------------------------------------


def arch_points(cx, spring, radius, bottom, inset=0.0, steps=70):
    r = radius - inset
    pts = [(cx - r, bottom), (cx - r, spring)]
    for i in range(1, steps):
        ang = math.pi + math.pi * i / steps
        pts.append((cx + r * math.cos(ang), spring + r * math.sin(ang)))
    pts.append((cx + r, spring))
    pts.append((cx + r, bottom))
    return pts


def arch_curve_points(cx, spring, radius, inset=0.0, steps=70):
    r = radius - inset
    pts = [(cx - r, spring)]
    for i in range(1, steps):
        ang = math.pi + math.pi * i / steps
        pts.append((cx + r * math.cos(ang), spring + r * math.sin(ang)))
    pts.append((cx + r, spring))
    return pts


def draw_heavystroke(draw, pts, color, width, joint="curve"):
    draw.line(pts, fill=color, width=max(1, int(round(width))), joint=joint)


def gen_backdrop():
    W = H = 1024
    S = 2
    rng = random.Random(SEED + 401)

    v = (np.arange(H, dtype=np.float32)[:, None] + 0.5) / H
    u = (np.arange(W, dtype=np.float32)[None, :] + 0.5) / W
    n_broad = fbm(W, H, 3, 4, 5, SEED + 402)
    n_mid = fbm(W, H, 9, 11, 4, SEED + 403)
    n_grit = fbm(W, H, 31, 29, 3, SEED + 404)
    n_stain = fbm(W, H, 2, 7, 4, SEED + 405)

    t = np.clip(
        0.18 + 0.27 * (1.0 - v) + 0.27 * n_broad + 0.09 * (n_mid - 0.5)
        + 0.04 * (n_grit - 0.5),
        0, 1,
    )
    wall_stops = [
        mix(INK, DEEP, 0.35),
        mix(DEEP, SLATE, 0.45),
        mix(SLATE, TEAL, 0.36),
        mix(TEAL, MOSS, 0.26),
    ]
    rgb = ramp_rgb(t, wall_stops)
    rgb = add_color(rgb, mix(WINE, INK, 0.35),
                    smoothstep((n_stain - 0.64) / 0.22) * 0.16)
    rgb = add_color(rgb, INK, smoothstep((0.33 - v) / 0.33) * 0.12)

    # Low, dusty light that falls from above.  Periodic in X.
    gl1 = gaussian_patch(W, H, 256, 0, 190, 420, wrap_x=True)
    gl2 = gaussian_patch(W, H, 768, 0, 170, 380, wrap_x=True)
    warm = np.clip(gl1 * 0.7 + gl2 * 0.55, 0, 1) * (0.55 + 0.45 * (1 - v))
    rgb = add_color(rgb, mix(AMBER, GOLD, 0.38), warm * 0.105)
    rgb = add_color(rgb, INK, smoothstep((v - 0.74) / 0.26) * 0.18)

    base = rgb_to_image(rgb)
    hi = upscale(base, S, Image.Resampling.BICUBIC).convert("RGBA")

    # ------------------------------------------------------------------ back architecture
    a = highres_layer(W, H, S)
    da = ImageDraw.Draw(a)

    # Hanging tattered valance across the top.
    top_edge = []
    for i in range(0, W + 1, 8):
        xf = i / W
        yy = 48 + 18 * math.sin(math.tau * xf * 3 + 0.2) + 8 * math.sin(
            math.tau * xf * 7 + 1.2
        )
        top_edge.append((i, yy))
    da.polygon([(0, 0), (W * S, 0)] + [(x * S, y * S) for x, y in reversed(top_edge)],
               fill=alpha(mix(INK, WINE, 0.25), 235))
    # ragged undersides and sparse gold thread
    for i in range(0, W + 1, 8):
        xf = i / W
        yy = 48 + 18 * math.sin(math.tau * xf * 3 + 0.2) + 8 * math.sin(
            math.tau * xf * 7 + 1.2
        )
        da.line([(i * S, yy * S), (i * S, (yy + rng.uniform(3, 19)) * S)],
                fill=alpha(mix(WINE, INK, 0.25), rng.randint(50, 140)),
                width=max(1, int(round(S * rng.uniform(0.5, 1.7)))))
    for swag in range(4):
        cx = 128 + swag * 256
        pts = []
        for i in range(25):
            xf = i / 24
            x = cx - 96 + 192 * xf
            y = 104 + 25 * math.sin(math.pi * xf) + 5 * math.sin(math.tau * xf * 5)
            pts.append((x * S, y * S))
        da.line(pts, fill=alpha(mix(WINE, DEEP, 0.40), 180),
                width=max(1, int(round(S * 2.1))), joint="curve")
        da.line([(p[0], p[1] + 2 * S) for p in pts],
                fill=alpha(mix(GOLD, DEEP, 0.45), 55),
                width=max(1, int(round(S * 0.8))), joint="curve")

    # Cornice bands.
    for y, wdt, col in (
        (128, 4, mix(SLATE, TEAL, 0.32)),
        (136, 2, mix(TEAL, BONE, 0.16)),
        (143, 7, mix(INK, DEEP, 0.4)),
        (152, 2, mix(GOLD, DEEP, 0.45)),
        (160, 6, mix(DEEP, INK, 0.25)),
    ):
        da.line([(0, y * S), (W * S, y * S)], fill=alpha(col, 245),
                width=max(1, int(round(wdt * S))))
    # dentils / brackets, period exactly 64 px
    for x in range(0, W, 64):
        da.rectangle([x * S, 149 * S, (x + 30) * S, 158 * S],
                     fill=alpha(mix(SLATE, TEAL, 0.28), 190))
        da.line([(x + 2) * S, 150 * S, (x + 2) * S, 157 * S],
                fill=alpha(mix(BONE, TEAL, 0.50), 40), width=1)
    # broken gilded details at the seam are symmetrical enough via the 64 grid.

    # Main arched bays.
    for cx in (256, 768):
        # Deep opening
        da.polygon([(x * S, y * S) for x, y in arch_points(cx, 514, 155, 806)],
                   fill=alpha(mix(INK, DEEP, 0.23), 255))
        # recess shadow inside the arch
        da.polygon([(x * S, y * S) for x, y in arch_points(cx, 514, 137, 806, inset=9)],
                   fill=alpha(mix(INK, WINE, 0.08), 135))
        # thick stone border with an inked core
        outer = arch_curve_points(cx, 514, 165)
        draw_heavystroke(da, [(x * S, y * S) for x, y in outer],
                         alpha(mix(INK, DEEP, 0.28), 255), 15 * S)
        draw_heavystroke(
            da,
            [(x * S, y * S) for x, y in arch_curve_points(cx, 514, 157)],
            alpha(mix(SLATE, TEAL, 0.32), 180),
            5.5 * S,
        )
        draw_heavystroke(
            da,
            [(x * S, y * S) for x, y in arch_curve_points(cx, 514, 150)],
            alpha(mix(GOLD, DEEP, 0.55), 80),
            1.3 * S,
        )
        # side jambs and bases
        for sx in (cx - 155, cx + 155):
            da.line([(sx * S, 514 * S), (sx * S, 806 * S)],
                    fill=alpha(mix(INK, DEEP, 0.20), 255),
                    width=8 * S)
            da.line([((sx + (7 if sx < cx else -7)) * S, 520 * S),
                     ((sx + (7 if sx < cx else -7)) * S, 804 * S)],
                    fill=alpha(mix(SLATE, TEAL, 0.30), 130),
                    width=2 * S)
            da.rectangle([(sx - 12) * S, 790 * S, (sx + 12) * S, 809 * S],
                         fill=alpha(mix(DEEP, INK, 0.20), 235))

        # A tattered swag tucked under the arch crown.
        swag_pts = []
        for i in range(31):
            xf = i / 30
            swag_pts.append((
                (cx - 132 + 264 * xf) * S,
                (355 + 40 * math.sin(math.pi * xf) + 9 * math.sin(math.tau * xf * 7)) * S,
            ))
        da.line(swag_pts, fill=alpha(mix(WINE, DEEP, 0.38), 160),
                width=max(2, int(round(S * 4.4))), joint="curve")
        for i in range(3, 30, 4):
            x = cx - 132 + 264 * (i / 30)
            y = 355 + 40 * math.sin(math.pi * i / 30) + 9 * math.sin(
                math.tau * (i / 30) * 7
            )
            da.line([(x * S, y * S), ((x + rng.uniform(-7, 7)) * S,
                                      (y + rng.uniform(18, 57)) * S)],
                    fill=alpha(mix(WINE, GOLD, 0.22), rng.randint(35, 80)),
                    width=max(1, int(round(S * rng.uniform(0.7, 1.7)))))

        # Balcony tier / loge inside each arch.
        rail_y = 602
        da.rectangle([(cx - 136) * S, (rail_y + 20) * S,
                      (cx + 136) * S, (rail_y + 74) * S],
                     fill=alpha(mix(INK, DEEP, 0.30), 238))
        da.line([(cx - 142) * S, rail_y * S, (cx + 142) * S, rail_y * S],
                fill=alpha(mix(SLATE, TEAL, 0.38), 235), width=max(1, int(round(S * 4.0))))
        da.line([(cx - 138) * S, (rail_y + 8) * S, (cx + 138) * S, (rail_y + 8) * S],
                fill=alpha(mix(GOLD, DEEP, 0.50), 120), width=max(1, int(round(S * 1.1))))
        for bx in range(cx - 127, cx + 130, 21):
            da.line([(bx * S, (rail_y + 12) * S), (bx * S, (rail_y + 47) * S)],
                    fill=alpha(mix(SLATE, BONE, 0.20), 132),
                    width=max(1, int(round(S * 1.4))))
            da.arc([(bx - 5) * S, (rail_y + 25) * S,
                    (bx + 5) * S, (rail_y + 36) * S],
                   190, 350, fill=alpha(mix(SLATE, TEAL, 0.42), 130),
                   width=max(1, int(round(S * 1.15))))
        da.rectangle([(cx - 142) * S, (rail_y - 7) * S,
                      (cx + 142) * S, (rail_y + 3) * S],
                     fill=alpha(mix(DEEP, INK, 0.25), 242))
        # dark doorway behind the balustrade
        da.rectangle([(cx - 78) * S, (rail_y + 55) * S,
                      (cx + 78) * S, 742 * S],
                     fill=alpha(INK, 175))
        # two old curtain panels at the box edges
        for panel_x, flip in ((cx - 138, 1), (cx + 138, -1)):
            pts = []
            for i in range(13):
                yy = rail_y + 8 + i * 10
                wv = 12 + 5 * math.sin(i * 0.8)
                pts.append(((panel_x - flip * wv) * S, yy * S))
            pts += [((panel_x + flip * 31) * S, 741 * S),
                    ((panel_x + flip * 3) * S, 741 * S)]
            da.polygon(pts, fill=alpha(mix(WINE, INK, 0.35), 150))

    # Pilasters at x=0, 512 and 1024.  Drawing the edge halves twice makes the
    # seam run through the centre of a continuous column.
    for cx in (0, 512, 1024):
        for x in (cx - 34, cx - 27, cx - 15, cx, cx + 15, cx + 27, cx + 34):
            pass
        da.polygon([((cx - 38) * S, 163 * S), ((cx + 38) * S, 163 * S),
                    ((cx + 30) * S, 796 * S), ((cx - 30) * S, 796 * S)],
                   fill=alpha(mix(SLATE, DEEP, 0.52), 235))
        da.line([((cx - 29) * S, 167 * S), ((cx - 22) * S, 792 * S)],
                fill=alpha(mix(TEAL, BONE, 0.18), 98),
                width=max(1, int(round(S * 2.5))))
        da.line([((cx + 21) * S, 168 * S), ((cx + 28) * S, 792 * S)],
                fill=alpha(mix(INK, DEEP, 0.25), 210),
                width=max(1, int(round(S * 3.0))))
        da.line([((cx - 30) * S, 310 * S), ((cx + 30) * S, 310 * S)],
                fill=alpha(mix(SLATE, TEAL, 0.35), 255), width=max(2, int(round(S * 4))))
        da.line([((cx - 31) * S, 318 * S), ((cx + 31) * S, 318 * S)],
                fill=alpha(mix(GOLD, DEEP, 0.48), 90), width=max(1, int(round(S * 1.1))))
        # capital suggestion
        da.rectangle([((cx - 39) * S, 300 * S), ((cx + 39) * S, 313 * S)],
                     fill=alpha(mix(SLATE, DEEP, 0.42), 255))
        for off in (-22, 0, 22):
            da.arc([((cx + off - 9) * S, 302 * S),
                    ((cx + off + 9) * S, 316 * S)],
                   190, 350, fill=alpha(mix(BONE, TEAL, 0.48), 45),
                   width=max(1, int(round(S * 0.8))))

    # Central upper box/loge on the mid pilaster.
    box_cx = 512
    da.rectangle([(box_cx - 57) * S, 397 * S, (box_cx + 57) * S, 485 * S],
                 fill=alpha(mix(INK, DEEP, 0.25), 220))
    da.arc([(box_cx - 63) * S, 366 * S, (box_cx + 63) * S, 439 * S],
           180, 360, fill=alpha(mix(SLATE, DEEP, 0.45), 255),
           width=max(2, int(round(S * 4.0))))
    da.line([(box_cx - 57) * S, 406 * S, (box_cx + 57) * S, 406 * S],
            fill=alpha(mix(GOLD, DEEP, 0.46), 120), width=max(1, int(round(S * 1.2))))
    da.line([(box_cx - 64) * S, 479 * S, (box_cx + 64) * S, 479 * S],
            fill=alpha(mix(SLATE, TEAL, 0.38), 235), width=max(1, int(round(S * 3.0))))
    for bx in range(box_cx - 50, box_cx + 51, 16):
        da.line([(bx * S, 484 * S), (bx * S, 506 * S)],
                fill=alpha(mix(SLATE, BONE, 0.16), 100),
                width=max(1, int(round(S * 0.9))))
    # small wine drapery in the box
    for side in (-1, 1):
        pts = [((box_cx + side * 54) * S, 403 * S),
               ((box_cx + side * 36) * S, 410 * S),
               ((box_cx + side * 43) * S, 478 * S),
               ((box_cx + side * 57) * S, 478 * S)]
        da.polygon(pts, fill=alpha(mix(WINE, INK, 0.37), 140))

    # Continuous lower tier / balcony parapet.
    for y, hgt, col in (
        (718, 5, mix(SLATE, DEEP, 0.40)),
        (726, 9, mix(DEEP, INK, 0.20)),
        (738, 2, mix(GOLD, DEEP, 0.40)),
        (744, 42, mix(SLATE, DEEP, 0.50)),
        (788, 7, mix(INK, DEEP, 0.24)),
    ):
        da.rectangle([0, y * S, W * S, (y + hgt) * S], fill=alpha(col, 245))
    for x in range(0, W, 32):
        # baluster rhythm
        da.arc([(x + 4) * S, 749 * S, (x + 28) * S, 782 * S],
               190, 350, fill=alpha(mix(SLATE, TEAL, 0.38), 130),
               width=max(1, int(round(S * 1.8))))
        da.line([((x + 16) * S, 744 * S), ((x + 16) * S, 787 * S)],
                fill=alpha(mix(DEEP, INK, 0.25), 155), width=max(1, int(round(S * 2.0))))
    # tattered swags on the balcony front
    for idx, cx in enumerate((256, 768)):
        pts = []
        for i in range(25):
            xf = i / 24
            pts.append(((cx - 118 + 236 * xf) * S,
                        (750 + 19 * math.sin(math.pi * xf)
                         + 4 * math.sin(math.tau * xf * 6)) * S))
        da.line(pts, fill=alpha(mix(WINE, DEEP, 0.34), 150),
                width=max(1, int(round(S * 2.7))), joint="curve")
        for j in range(3):
            fx = cx - 85 + j * 85
            da.line([(fx * S, 758 * S), ((fx + rng.uniform(-5, 5)) * S,
                                         (rng.uniform(788, 835)) * S)],
                    fill=alpha(mix(WINE, GOLD, 0.18), rng.randint(24, 60)),
                    width=max(1, int(round(S * rng.uniform(0.5, 1.2)))))

    # Faint, distant rows of chairs.  Repeated exactly with W.
    for row, (by, ch, spacing, col) in enumerate((
        (852, 28, 48, mix(INK, SLATE, 0.12)),
        (895, 34, 44, mix(INK, SLATE, 0.17)),
        (948, 40, 42, mix(INK, DEEP, 0.28)),
        (1007, 49, 40, mix(INK, DEEP, 0.42)),
    )):
        for i, x in enumerate(range(-20, W + 40, spacing)):
            yy = by + 3 * math.sin(i * 0.7)
            da.rounded_rectangle([x * S, (yy - ch) * S,
                                  (x + 27) * S, (yy + 8) * S],
                                 radius=int(5 * S),
                                 fill=alpha(col, 255))
            da.arc([(x + 2) * S, (yy - ch - 9) * S,
                    (x + 25) * S, (yy - ch + 9) * S],
                   180, 360, fill=alpha(col, 255), width=max(1, int(round(S * 2))))
            if row >= 2:
                da.line([((x + 2) * S, (yy - ch + 1) * S),
                         ((x + 2) * S, (yy - ch + 9) * S)],
                        fill=alpha(mix(TEAL, BONE, 0.22), 42),
                        width=max(1, int(round(S * 0.7))))
                da.line([((x + 1) * S, (yy - ch) * S), ((x + 25) * S, (yy - ch) * S)],
                        fill=alpha(mix(BONE, TEAL, 0.48), 32),
                        width=max(1, int(round(S * 0.65))))

    # Broken plaster patches / wear on the stone, clipped to interior.
    wear = highres_layer(W, H, S)
    dw = ImageDraw.Draw(wear)
    draw_scratches(dw, W, H, rng, 110, S, mix(BONE, TEAL, 0.55),
                   max_alpha=26, margin=16)
    for _ in range(22):
        x = rng.uniform(20, W - 20)
        y = rng.uniform(180, 790)
        rw = rng.uniform(2, 10)
        rh = rng.uniform(1, 4)
        dw.line([(x * S, y * S), ((x + rw) * S, (y + rng.uniform(-rh, rh)) * S)],
                fill=alpha(mix(GOLD, DEEP, 0.53), rng.randint(15, 38)),
                width=max(1, int(round(S * 0.6))))
    hi = composite(hi, wear)

    hi = composite(hi, a)

    # Atmospheric bloom, god rays, and dusty air.
    atmos = highres_layer(W, H, S)
    dg = ImageDraw.Draw(atmos)
    for cx, top_w, bot_w in ((256, 55, 235), (768, 40, 210)):
        pts = [(cx - top_w / 2, 0), (cx + top_w / 2, 0),
               (cx + bot_w / 2, 690), (cx - bot_w / 2, 690)]
        dg.polygon([(x * S, y * S) for x, y in pts],
                   fill=alpha(mix(AMBER, GOLD, 0.35), 13))
    atmos = atmos.filter(ImageFilter.GaussianBlur(S * 22))
    hi = composite(hi, atmos)

    # Soft overhead halo.
    halo = highres_layer(W, H, S)
    dh = ImageDraw.Draw(halo)
    for cx, rx, ry, aa in ((256, 250, 330, 20), (768, 250, 330, 20),
                           (512, 140, 180, 10)):
        dh.ellipse([(cx - rx) * S, -ry * S, (cx + rx) * S, ry * S],
                   fill=alpha(mix(CANDLE, AMBER, 0.40), aa))
    halo = halo.filter(ImageFilter.GaussianBlur(S * 38))
    hi = composite(hi, halo)

    # Bottom fade to darkness keeps the parallax layer quiet.
    arr = np.asarray(hi).astype(np.float32)
    yy = np.arange(H * S, dtype=np.float32)[:, None] / (H * S)
    fade = smoothstep((yy - 0.79) / 0.21) * 0.40
    arr[..., :3] = lerp_arr(arr[..., :3], np.asarray(mix(INK, DEEP, 0.16), np.float32),
                            fade[..., None].squeeze(-1) if False else fade)
    hi = Image.fromarray(np.clip(np.round(arr), 0, 255).astype(np.uint8), "RGBA")

    # Dust in the light shafts.
    dust = highres_layer(W, H, S)
    ddu = ImageDraw.Draw(dust)
    for _ in range(580):
        x = rng.uniform(12, W - 12)
        y = rng.uniform(22, 760)
        # bias toward the upper light / empty air
        power = 0.5 + 0.5 * math.sin(x / W * math.tau * 2 - 1.0)
        if rng.random() > 0.25 + 0.75 * (1 - y / 900) * (0.25 + power):
            continue
        a = rng.randint(5, 36)
        r = rng.uniform(0.25, 1.4)
        col = mix(CANDLE, GOLD, rng.uniform(0.1, 0.75))
        ddu.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S],
                    fill=alpha(col, a))
    hi = composite(hi, dust)

    return finish("backdrop.png", hi, S, ink=False, grain_amount=0.042)


# ----------------------------------------------------------------------------
# 5. pillar.png
# ----------------------------------------------------------------------------


def gen_pillar():
    W, H, S = 256, 1024, 3
    rng = random.Random(SEED + 501)

    # Silhouette grown from the bottom edge.  The top is violently snapped.
    silhouette = [
        (22, 1024), (22, 990), (28, 986), (26, 969), (37, 961),
        (37, 944), (49, 934), (55, 921), (66, 916), (68, 900),
        (73, 896), (72, 846), (72, 606), (73, 412), (74, 330),
        (70, 314), (59, 304), (55, 290), (62, 281), (76, 275),
        (78, 260), (90, 252), (92, 238), (105, 230), (106, 214),
        (118, 208), (116, 194), (130, 186), (144, 190), (151, 174),
        (163, 182), (172, 164), (185, 173), (194, 155), (206, 166),
        (216, 160), (224, 180), (219, 199), (207, 214), (203, 231),
        (214, 244), (224, 257), (216, 276), (204, 290), (201, 315),
        (198, 330), (196, 412), (195, 606), (194, 845), (198, 896),
        (202, 916), (214, 921), (220, 935), (230, 946), (231, 969),
        (240, 985), (238, 1000), (238, 1024),
    ]

    mask = Image.new("L", (W * S, H * S), 0)
    dm = ImageDraw.Draw(mask)
    dm.polygon([(x * S, y * S) for x, y in silhouette], fill=255)
    # extra fracture nicks on the left flank and base
    dm.polygon([(68 * S, 640 * S), (62 * S, 650 * S), (68 * S, 672 * S),
                (74 * S, 660 * S)], fill=0)
    dm.polygon([(193 * S, 540 * S), (199 * S, 552 * S), (195 * S, 570 * S),
                (189 * S, 557 * S)], fill=0)
    dm.polygon([(22 * S, 985 * S), (30 * S, 996 * S), (24 * S, 1007 * S),
                (22 * S, 1018 * S)], fill=0)
    mask = mask.filter(ImageFilter.GaussianBlur(0.35 * S))
    mask_arr = np.asarray(mask).astype(np.float32) / 255.0

    # Stone material, generated at final resolution then upscaled.
    v = (np.arange(H, dtype=np.float32)[:, None] + 0.5) / H
    u = (np.arange(W, dtype=np.float32)[None, :] + 0.5) / W
    ns = fbm(W, H, 3, 8, 5, SEED + 502)
    n_det = fbm(W, H, 18, 48, 4, SEED + 503)
    n_st = fbm(W, H, 2, 13, 4, SEED + 504)
    t = np.clip(
        0.32 + 0.34 * ns + 0.10 * (n_det - 0.5) + 0.08 * (1 - v),
        0, 1,
    )
    stone_stops = [
        mix(INK, DEEP, 0.48),
        mix(DEEP, SLATE, 0.55),
        mix(SLATE, TEAL, 0.42),
        mix(mix(SLATE, MOSS, 0.28), BONE, 0.12),
        mix(TEAL, BONE, 0.22),
    ]
    rgb = ramp_rgb(t, stone_stops)
    # vertical water staining and efflorescence
    rgb = add_color(rgb, mix(INK, TEAL, 0.40),
                    smoothstep((n_st - 0.55) / 0.24) * (0.18 + 0.20 * (1 - v)))
    rgb = add_color(rgb, mix(MOSS, INK, 0.30),
                    smoothstep((v - 0.66) / 0.30) * smoothstep((n_det - 0.55) / 0.24) * 0.22)
    rgb = add_color(rgb, mix(BONE, TEAL, 0.55),
                    smoothstep((n_det - 0.72) / 0.16) * 0.16)
    # warm light from above and decay at the foot
    rgb = add_color(rgb, mix(AMBER, GOLD, 0.36),
                    np.clip(1.0 - v * 3.2, 0, 1) * 0.08)
    rgb = add_color(rgb, INK, smoothstep((v - 0.82) / 0.18) * 0.22)

    stone = rgb_to_image(rgb)
    tex = upscale(stone, S, Image.Resampling.BICUBIC)
    tex = tex.convert("RGBA")
    tex.putalpha(mask.resize((W * S, H * S), Image.Resampling.LANCZOS))

    # ---------------------------------------------------------- carved detail
    det = highres_layer(W, H, S)
    d = ImageDraw.Draw(det)

    # Soft fluting.  Five wide shallow grooves with small lit ridges.
    flutes = [88, 108, 128, 148, 168]
    for i, fx in enumerate(flutes):
        pts = []
        for yy in range(330, 890, 22):
            vv = (yy - 330) / 560
            x = fx + 4.5 * vv * (1 if fx < 128 else -1) + math.sin(vv * 7 + i) * 0.6
            pts.append((x, yy))
        d.line([(x * S, y * S) for x, y in pts], fill=alpha(INK, 72),
               width=max(2, int(round(S * 2.4))), joint="curve")
        d.line([((x - 3.0) * S, y * S) for x, y in pts],
               fill=alpha(mix(BONE, TEAL, 0.44), 30),
               width=max(1, int(round(S * 1.1))), joint="curve")
        d.line([((x + 3.0) * S, y * S) for x, y in pts],
               fill=alpha(mix(INK, TEAL, 0.30), 62),
               width=max(1, int(round(S * 1.2))), joint="curve")
    # Small chipped bite in the fluting.
    d.polygon([(144 * S, 610 * S), (152 * S, 616 * S), (149 * S, 634 * S),
               (139 * S, 628 * S)], fill=alpha(mix(INK, DEEP, 0.22), 115))

    # Base moldings.
    base_bands = [
        (936, 948, mix(SLATE, TEAL, 0.36), mix(INK, DEEP, 0.25), 5),
        (952, 970, mix(SLATE, DEEP, 0.45), mix(SLATE, TEAL, 0.28), 4),
        (974, 994, mix(DEEP, SLATE, 0.42), mix(INK, DEEP, 0.30), 7),
        (1000, 1017, mix(INK, DEEP, 0.24), mix(SLATE, TEAL, 0.28), 3),
    ]
    for y0, y1, fillc, edgec, wdt in base_bands:
        d.rectangle([24 * S, y0 * S, 236 * S, y1 * S], fill=alpha(fillc, 250))
        d.line([(25 * S, y0 * S), (235 * S, y0 * S)], fill=alpha(edgec, 210),
               width=max(1, int(round(S * 1.1))))
        d.line([(25 * S, y1 * S), (235 * S, y1 * S)], fill=alpha(INK, 170),
               width=max(1, int(round(S * 1.8))))
    for y in (942, 962, 984, 1005):
        d.line([(28 * S, y * S), (232 * S, y * S)], fill=alpha(mix(GOLD, BONE, 0.25), 42),
               width=max(1, int(round(S * 0.9))))
    # ornament on base
    for i in range(7):
        cx = 48 + i * 26
        d.arc([(cx - 11) * S, 948 * S, (cx + 11) * S, 972 * S],
              200, 340, fill=alpha(mix(BONE, TEAL, 0.55), 55),
              width=max(1, int(round(S * 1.2))))

    # Capital / collar, mostly broken but still legible.
    for y0, y1, col in (
        (226, 240, mix(SLATE, DEEP, 0.40)),
        (244, 258, mix(SLATE, TEAL, 0.36)),
        (264, 278, mix(DEEP, SLATE, 0.45)),
    ):
        d.line([(78 * S, y0 * S), (204 * S, y0 * S)], fill=alpha(col, 160),
               width=max(2, int(round(S * 3.2))))
        d.line([(80 * S, y1 * S), (201 * S, y1 * S)], fill=alpha(INK, 130),
               width=max(1, int(round(S * 1.6))))
    # acanthus-like curls, gilded with nearly gone leaf
    for i in range(4):
        cx = 94 + i * 28
        pts = [(cx, 250), (cx - 8, 244), (cx - 12, 235), (cx - 6, 231),
               (cx + 1, 235), (cx + 4, 243)]
        d.line([(x * S, y * S) for x, y in pts], fill=alpha(mix(GOLD, DEEP, 0.45), 78),
               width=max(1, int(round(S * 1.2))), joint="curve")
        d.line([((x + 1) * S, (y + 1) * S) for x, y in pts],
               fill=alpha(mix(BONE, GOLD, 0.30), 45),
               width=max(1, int(round(S * 0.6))), joint="curve")
    # A crack splitting the capital area, with lost chunks.
    crack_pts = [(196, 192), (188, 207), (193, 220), (182, 232),
                 (186, 247), (176, 263), (181, 279)]
    pale = mix(BONE, TEAL, 0.50)
    fine = []
    for i in range(len(crack_pts) - 1):
        x0, y0 = crack_pts[i]
        x1, y1 = crack_pts[i + 1]
        for j in range(4):
            t2 = j / 4
            fine.append(((x0 + (x1 - x0) * t2 + rng.uniform(-1.0, 1.0)) * S,
                         (y0 + (y1 - y0) * t2 + rng.uniform(-1.0, 1.0)) * S))
    fine.append((crack_pts[-1][0] * S, crack_pts[-1][1] * S))
    d.line(fine, fill=alpha(INK, 180), width=max(1, int(round(S * 0.9))), joint="curve")
    d.line([(x + S * 0.8, y - S) for x, y in fine],
           fill=alpha(pale, 52), width=1, joint="curve")

    # Cracks down the shaft + chipped edge bites.
    shaft_crack = []
    anchors = [(178, 360), (169, 410), (174, 463), (160, 509), (166, 557),
               (156, 608), (162, 654), (153, 704), (157, 751)]
    for i in range(len(anchors) - 1):
        x0, y0 = anchors[i]
        x1, y1 = anchors[i + 1]
        for j in range(5):
            if i == len(anchors) - 2 and j == 4:
                continue
            t2 = j / 5
            shaft_crack.append(((x0 + (x1 - x0) * t2 + rng.uniform(-1.5, 1.5)) * S,
                                (y0 + (y1 - y0) * t2) * S))
    shaft_crack.append((anchors[-1][0] * S, anchors[-1][1] * S))
    d.line([(x + 1 * S, y + 1 * S) for x, y in shaft_crack],
           fill=alpha(INK, 95), width=max(2, int(round(S * 2.1))), joint="curve")
    d.line(shaft_crack, fill=alpha(INK, 205), width=max(1, int(round(S * 1.2))), joint="curve")
    d.line([(x - 0.9 * S, y) for x, y in shaft_crack],
           fill=alpha(mix(BONE, TEAL, 0.55), 43), width=max(1, int(round(S * 0.55))),
           joint="curve")
    # staircase fracture on the lower left
    d.line([(68 * S, 838 * S), (84 * S, 824 * S), (93 * S, 801 * S),
            (111 * S, 792 * S), (119 * S, 773 * S)],
           fill=alpha(INK, 170), width=max(1, int(round(S * 1.2))), joint="curve")
    # broken top profile highlight
    top_pts = [(90, 252), (92, 238), (105, 230), (106, 214), (118, 208),
               (116, 194), (130, 186), (144, 190), (151, 174), (163, 182),
               (172, 164), (185, 173), (194, 155), (206, 166), (216, 160)]
    d.line([(x * S, (y + 1.4) * S) for x, y in top_pts],
           fill=alpha(mix(BONE, GOLD, 0.28), 95), width=max(1, int(round(S * 1.3))),
           joint="curve")
    d.line([(x * S, (y + 4.0) * S) for x, y in top_pts],
           fill=alpha(INK, 135), width=max(1, int(round(S * 2.0))), joint="curve")

    # Pitting and fine scratches.
    draw_scratches(d, W, H, rng, 80, S, mix(BONE, TEAL, 0.55),
                   max_alpha=34, margin=72)
    for _ in range(130):
        # limit pitting to the column interior roughly
        x = rng.uniform(76, 190)
        y = rng.uniform(290, 895)
        rr = rng.uniform(0.3, 1.4)
        c = mix(INK, DEEP, rng.uniform(0.25, 0.75))
        d.ellipse([(x - rr) * S, (y - rr) * S, (x + rr) * S, (y + rr) * S],
                  fill=alpha(c, rng.randint(20, 80)))
    # Cobweb in the broken top corner.
    for ang, ln in ((2.65, 36), (2.95, 27), (3.28, 35), (3.62, 22)):
        x0, y0 = 214, 183
        d.line([(x0 * S, y0 * S), ((x0 + math.cos(ang) * ln) * S,
                                   (y0 + math.sin(ang) * ln) * S)],
               fill=alpha(mix(BONE, TEAL, 0.64), 30),
               width=max(1, int(round(S * 0.45))))
    for rad in (8, 15, 23):
        d.arc([(214 - rad) * S, (183 - rad) * S, (214 + rad) * S, (183 + rad) * S],
              140, 250, fill=alpha(mix(BONE, TEAL, 0.64), 24),
              width=max(1, int(round(S * 0.4))))
    det = clip_layer_to_mask(det, mask)
    tex = composite(tex, det)

    # Left light, right core shadow, plus a little floor dust.
    arr = np.asarray(tex).astype(np.float32)
    light_x = (np.arange(W * S, dtype=np.float32) + 0.5) / S
    yy_hi = (np.arange(H * S, dtype=np.float32)[:, None] + 0.5) / S
    left_l = np.exp(-((light_x - 88) / 34) ** 2)[None, :, None] * 0.11
    right_sh = (smoothstep((light_x - 155) / 55) * 0.18)[None, :, None]
    rgb = arr[..., :3]
    rgb = rgb * (1 - left_l) + np.asarray(mix(BONE, AMBER, 0.32), np.float32) * left_l
    rgb = rgb * (1 - right_sh) + np.asarray(INK, np.float32) * right_sh
    # nudge warmth into the top; cold moss near the base
    warm_top = np.clip(1 - (yy_hi / H) * 3.0, 0, 1) * 0.04
    rgb = add_color(rgb, mix(AMBER, GOLD, 0.4), np.repeat(warm_top, W * S, axis=1))
    arr[..., :3] = rgb
    tex = Image.fromarray(np.clip(np.round(arr), 0, 255).astype(np.uint8), "RGBA")

    return finish("pillar.png", tex, S, ink=True, grain_amount=0.052)


# ----------------------------------------------------------------------------
# 6. lantern.png
# ----------------------------------------------------------------------------


def gen_lantern():
    W, H, S = 128, 192, 3
    rng = random.Random(SEED + 601)

    hi = highres_layer(W, H, S)
    dh = ImageDraw.Draw(hi)

    # Warm atmosphere behind the lamp (kept transparent around it).
    glow = highres_layer(W, H, S)
    dgl = ImageDraw.Draw(glow)
    for rad_x, rad_y, aa, col in (
        (56, 48, 22, mix(EMBER, AMBER, 0.55)),
        (40, 34, 34, mix(AMBER, CANDLE, 0.25)),
        (25, 22, 58, mix(CANDLE, AMBER, 0.30)),
        (12, 17, 105, mix(CANDLE, AMBER, 0.18)),
    ):
        dgl.ellipse([(64 - rad_x) * S, (112 - rad_y) * S,
                     (64 + rad_x) * S, (112 + rad_y) * S],
                    fill=alpha(col, aa))
    glow = glow.filter(ImageFilter.GaussianBlur(S * 10))
    hi = composite(hi, glow)

    # Floor spill - a whisper of light, not a spotlight cone.
    spill = highres_layer(W, H, S)
    dsp = ImageDraw.Draw(spill)
    dsp.polygon([(46 * S, 151 * S), (82 * S, 151 * S),
                 (102 * S, 190 * S), (26 * S, 190 * S)],
                fill=alpha(mix(AMBER, CANDLE, 0.25), 13))
    spill = spill.filter(ImageFilter.GaussianBlur(S * 11))
    hi = composite(hi, spill)

    # Metal palette.
    m_dark = mix(INK, TEAL, 0.22)
    m_mid = mix(TEAL, SLATE, 0.44)
    m_hi = mix(GOLD, BONE, 0.33)
    brass = mix(GOLD, EMBER, 0.25)

    # Chain: a slight sway, alternating links.
    chain_pts = []
    for i in range(9, 61, 2):
        t2 = i / 60.0
        x = 64 + 2.8 * math.sin(t2 * math.pi * 1.2) * t2
        chain_pts.append((x, i))
    for idx, (x, y) in enumerate(chain_pts[:-1]):
        y2 = y + 5.5
        if idx % 2:
            box = [(x - 2.0) * S, y * S, (x + 2.4) * S, y2 * S]
        else:
            box = [(x - 3.7) * S, (y + 0.4) * S, (x + 3.7) * S, (y2 - 0.4) * S]
        dh.arc(box, 0, 360, fill=alpha(m_dark, 255), width=max(2, int(round(S * 1.7))))
        dh.arc(box, 200, 335, fill=alpha(m_hi, 105), width=max(1, int(round(S * 0.55))))
    # ceiling rosette / chain mount
    dh.ellipse([(56) * S, 0, (72) * S, 7 * S], fill=alpha(m_dark, 255))
    dh.arc([(56) * S, 0, (72) * S, 7 * S], 200, 340, fill=alpha(m_hi, 110),
           width=max(1, int(round(S * 0.7))))
    dh.ellipse([(60.5) * S, 5 * S, (67.5) * S, 12 * S], fill=alpha(m_dark, 255))
    dh.arc([(60.5) * S, 5 * S, (67.5) * S, 12 * S], 200, 340,
           fill=alpha(m_hi, 90), width=max(1, int(round(S * 0.6))))

    # Roof / crown.
    crown = [
        (64, 53), (53, 57), (48, 64), (38, 67), (34, 73), (45, 75),
        (48, 80), (80, 80), (83, 75), (94, 73), (90, 67), (80, 64),
        (75, 57),
    ]
    dh.polygon([(x * S, y * S) for x, y in crown], fill=alpha(m_dark, 255))
    dh.line([(x * S, (y + 0.8) * S) for x, y in crown],
            fill=alpha(m_hi, 80), width=max(1, int(round(S * 0.6))))
    # top loop
    dh.arc([(58) * S, 45 * S, (70) * S, 57 * S], 0, 360,
           fill=alpha(m_dark, 255), width=max(2, int(round(S * 1.6))))
    dh.arc([(58) * S, 45 * S, (70) * S, 57 * S], 200, 330,
           fill=alpha(m_hi, 100), width=max(1, int(round(S * 0.55))))

    # Glass body gradient: deep amber at the edges, candle at the core.
    glass_box = [(37, 77), (91, 77), (86, 143), (42, 143)]
    # Use a local array so the glass can have a smooth glow.
    gx0, gy0, gx1, gy1 = 34, 74, 94, 147
    yy = np.arange(H, dtype=np.float32)[:, None]
    xx = np.arange(W, dtype=np.float32)[None, :]
    inner_mask = (
        (xx >= 38) & (xx <= 90) & (yy >= 79) & (yy <= 143)
    ).astype(np.float32)
    edge_w = np.clip((xx - 38) / 4, 0, 1) * np.clip((90 - xx) / 4, 0, 1)
    edge_h = np.clip((yy - 79) / 4, 0, 1) * np.clip((143 - yy) / 5, 0, 1)
    glass_alpha = inner_mask * edge_w * edge_h
    gv = np.clip((yy - 79) / 64, 0, 1)
    gu = np.clip(np.abs(xx - 64) / 27, 0, 1)
    gt = np.clip(0.25 + 0.55 * (1 - gu) + 0.16 * (1 - gv) + 0.08 * np.sin(xx * 0.45), 0, 1)
    g_rgb = ramp_rgb(gt, [
        mix(WINE, INK, 0.55),
        mix(EMBER, WINE, 0.45),
        mix(EMBER, AMBER, 0.45),
        mix(AMBER, CANDLE, 0.54),
    ])
    # flame + hot core
    core = np.exp(-(((xx - 64) / 8.2) ** 2 + ((yy - 121) / 23) ** 2)).astype(np.float32)
    g_rgb = add_color(g_rgb, mix(AMBER, CANDLE, 0.6), core * 0.30)
    gl_glass = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    glass_img = rgb_to_image(g_rgb)
    glass_img = glass_img.resize((W * S, H * S), Image.Resampling.BICUBIC)
    glass_alpha_img = Image.fromarray((glass_alpha * 255).astype(np.uint8), "L").resize(
        (W * S, H * S), Image.Resampling.BICUBIC
    )
    glass_img.putalpha(glass_alpha_img)
    hi = composite(hi, glass_img)

    # Candle and flame, small enough to stay tender.
    flame = highres_layer(W, H, S)
    df = ImageDraw.Draw(flame)
    df.ellipse([(60) * S, (113) * S, (68) * S, (132) * S],
               fill=alpha(mix(AMBER, EMBER, 0.3), 245))
    df.ellipse([(61.7) * S, (115.5) * S, (66.3) * S, (127) * S],
               fill=alpha(mix(CANDLE, AMBER, 0.22), 255))
    df.polygon([(64 * S, 106 * S), (67 * S, 117 * S), (64 * S, 123 * S),
                (61 * S, 117 * S)], fill=alpha(mix(CANDLE, AMBER, 0.30), 180))
    df.line([(64 * S, 106 * S), (64.8 * S, 116 * S)],
            fill=alpha(mix(CANDLE, PORCELAIN, 0.2), 140), width=max(1, int(round(S * 0.7))))
    hi = composite(hi, flame)

    # Metal frame and cage.
    cage = highres_layer(W, H, S)
    dc = ImageDraw.Draw(cage)
    # outer body silhouette (slightly triangular, a projected lantern)
    body = [(37, 78), (91, 78), (86, 143), (82, 149), (46, 149), (42, 143)]
    dc.polygon([(x * S, y * S) for x, y in body], fill=alpha(m_dark, 255))
    # clear the glass (alpha fill was composited already, erase only the fill
    # inside the frame by redrawing glass after? Instead we will draw the frame
    # as strokes only from here on; the body fill is opaque background.  Re-
    # composite the glass on top below.)
    hi = composite(hi, cage)

    # Re-apply the glass over the dark body, inset to the frame.
    hi = composite(hi, glass_img)

    frame = highres_layer(W, H, S)
    dfr = ImageDraw.Draw(frame)
    # top and bottom rims
    for pts, wdt, col in (
        ([(36, 79), (92, 79)], 2.3, mix(GOLD, DEEP, 0.3)),
        ([(35, 79), (93, 79)], 0.8, m_hi),
        ([(43, 144), (85, 144)], 2.2, mix(GOLD, DEEP, 0.3)),
        ([(44, 142), (84, 142)], 0.7, m_hi),
    ):
        dfr.line([(x * S, y * S) for x, y in pts], fill=alpha(col, 255),
                 width=max(1, int(round(S * wdt))))
    # roof underside / eave
    dfr.line([(33 * S, 78 * S), (97 * S, 78 * S)], fill=alpha(m_dark, 255),
             width=max(2, int(round(S * 3.0))))
    dfr.line([(37 * S, 81 * S), (93 * S, 81 * S)], fill=alpha(m_hi, 65),
             width=max(1, int(round(S * 0.8))))
    # vertical bars; central one heavier
    for x, wdt in ((40, 1.4), (48, 1.1), (64, 2.0), (80, 1.1), (88, 1.4)):
        dfr.line([(x * S, 82 * S), ((x - 0.5) * S, 142 * S)],
                 fill=alpha(m_dark, 255), width=max(1, int(round(S * wdt))))
        dfr.line([((x - 1.2) * S, 84 * S), ((x - 1.6) * S, 138 * S)],
                 fill=alpha(m_hi, 45), width=max(1, int(round(S * 0.5))))
    # diagonal cage bracing
    dfr.line([(40 * S, 132 * S), (88 * S, 90 * S)], fill=alpha(m_dark, 210),
             width=max(1, int(round(S * 1.0))))
    dfr.line([(40 * S, 91 * S), (88 * S, 133 * S)], fill=alpha(m_dark, 210),
             width=max(1, int(round(S * 1.0))))
    # bottom gallery / cap and finial
    dfr.polygon([(41 * S, 145 * S), (87 * S, 145 * S), (82 * S, 154 * S),
                 (46 * S, 154 * S)], fill=alpha(m_dark, 255))
    dfr.line([(42 * S, 151 * S), (86 * S, 151 * S)], fill=alpha(m_hi, 70),
             width=max(1, int(round(S * 0.8))))
    dfr.line([(64 * S, 153 * S), (64 * S, 175 * S)], fill=alpha(m_dark, 255),
             width=max(2, int(round(S * 2.0))))
    dfr.ellipse([(60.5) * S, (173) * S, (67.5) * S, (181) * S],
                fill=alpha(m_dark, 255))
    dfr.arc([(60.5) * S, (173) * S, (67.5) * S, (181) * S], 200, 340,
            fill=alpha(m_hi, 100), width=max(1, int(round(S * 0.6))))
    # curlicue shoulders
    for side in (-1, 1):
        dsx = 64 + side * 30
        pts = [(dsx, 84), (64 + side * 37, 92), (64 + side * 33, 105),
               (64 + side * 25, 101)]
        dfr.line([(x * S, y * S) for x, y in pts], fill=alpha(m_dark, 255),
                 width=max(1, int(round(S * 1.4))), joint="curve")
        dfr.line([(x * S, (y - 1) * S) for x, y in pts], fill=alpha(m_hi, 55),
                 width=max(1, int(round(S * 0.55))), joint="curve")
    # roof glints and verdigris
    dfr.line([(48 * S, 64 * S), (62 * S, 56 * S)], fill=alpha(m_hi, 90),
             width=max(1, int(round(S * 0.7))))
    dfr.line([(67 * S, 57 * S), (81 * S, 65 * S)], fill=alpha(m_hi, 50),
             width=max(1, int(round(S * 0.6))))
    dfr.line([(50 * S, 113 * S), (44 * S, 126 * S)], fill=alpha(mix(TEAL, MOSS, 0.4), 65),
             width=max(1, int(round(S * 1.0))))
    hi = composite(hi, frame)

    # Glass cracks and small soot specks.
    gl = highres_layer(W, H, S)
    dgl2 = ImageDraw.Draw(gl)
    dgl2.line([(77 * S, 86 * S), (72 * S, 99 * S), (75 * S, 109 * S),
               (69 * S, 121 * S)], fill=alpha(mix(BONE, GOLD, 0.3), 70),
              width=max(1, int(round(S * 0.55))), joint="curve")
    dgl2.line([(72 * S, 99 * S), (63 * S, 102 * S), (58 * S, 99 * S)],
              fill=alpha(mix(BONE, GOLD, 0.3), 45),
              width=max(1, int(round(S * 0.45))), joint="curve")
    for _ in range(20):
        x = rng.uniform(42, 86)
        y = rng.uniform(84, 140)
        rr = rng.uniform(0.3, 1.0)
        dgl2.ellipse([(x - rr) * S, (y - rr) * S, (x + rr) * S, (y + rr) * S],
                     fill=alpha(INK, rng.randint(20, 70)))
    hi = composite(hi, gl)

    # Fine bright rim at the top-left of metal.
    edge = highres_layer(W, H, S)
    de = ImageDraw.Draw(edge)
    de.arc([(36) * S, 76 * S, (94) * S, 107 * S], 200, 330,
           fill=alpha(mix(BONE, GOLD, 0.3), 45), width=max(1, int(round(S * 0.8))))
    hi = composite(hi, edge)

    return finish("lantern.png", hi, S, ink=True, grain_amount=0.045)


# ----------------------------------------------------------------------------
# 7. door.png
# ----------------------------------------------------------------------------


def gen_door():
    W, H, S = 256, 384, 3
    rng = random.Random(SEED + 701)
    hi = highres_layer(W, H, S)
    d = ImageDraw.Draw(hi)

    wood_dark = mix(DEEP, WINE, 0.35)
    wood_mid = mix(WINE, DEEP, 0.45)
    stone = mix(SLATE, DEEP, 0.45)
    gold_dim = mix(GOLD, DEEP, 0.35)
    gold_light = mix(GOLD, BONE, 0.35)

    # Step / threshold first.
    d.rectangle([7 * S, 356 * S, 249 * S, 374 * S], fill=alpha(stone, 255))
    d.rectangle([15 * S, 374 * S, 241 * S, 382 * S], fill=alpha(mix(INK, DEEP, 0.35), 255))
    d.line([(9 * S, 357 * S), (247 * S, 357 * S)], fill=alpha(mix(BONE, TEAL, 0.45), 90),
           width=max(1, int(round(S * 1.3))))
    d.line([(17 * S, 375 * S), (239 * S, 375 * S)], fill=alpha(mix(BONE, TEAL, 0.4), 45),
           width=max(1, int(round(S * 0.7))))
    for i in range(4):
        cx = 37 + i * 55
        d.arc([(cx - 18) * S, 358 * S, (cx + 18) * S, 378 * S], 190, 350,
              fill=alpha(INK, 65), width=max(1, int(round(S * 0.9))))
    d.line([(34 * S, 365 * S), (39 * S, 369 * S), (36 * S, 377 * S)],
           fill=alpha(INK, 80), width=max(1, int(round(S * 0.8))))

    # Door opening / backing.
    opening = [(50, 349), (50, 170)] + [
        (128 + 78 * math.cos(math.pi + math.pi * i / 48),
         170 + 78 * math.sin(math.pi + math.pi * i / 48))
        for i in range(1, 48)
    ] + [(206, 170), (206, 349)]
    d.polygon([(x * S, y * S) for x, y in opening], fill=alpha(mix(INK, DEEP, 0.20), 255))

    # Inner deep red curtain (behind the frame).  Folds are hand painted.
    curtain_rect = (52, 170, 204, 350)
    d.rectangle([curtain_rect[0] * S, curtain_rect[1] * S,
                 curtain_rect[2] * S, curtain_rect[3] * S],
                fill=alpha(mix(INK, WINE, 0.24), 255))
    # arched top of the curtain
    d.pieslice([50 * S, 92 * S, 206 * S, 248 * S], 180, 360,
               fill=alpha(mix(INK, WINE, 0.24), 255))
    # vertical folds
    fold_cols = [mix(INK, WINE, 0.18), mix(DEEP, WINE, 0.42), mix(WINE, DEEP, 0.25),
                 mix(WINE, DEEP, 0.48), mix(WINE, EMBER, 0.13),
                 mix(WINE, DEEP, 0.35)]
    for k in range(11):
        x = 56 + k * 13.5
        topy = 100 + abs(x - 128) * 0.65
        pts = []
        for j in range(18):
            t2 = j / 17
            xx = x + math.sin(t2 * math.pi * 2.2 + k * 0.9) * (2.2 + t2 * 4.0)
            yy = topy + t2 * (350 - topy)
            pts.append((xx * S, yy * S))
        col = fold_cols[k % len(fold_cols)]
        d.line(pts, fill=alpha(col, 235), width=max(2, int(round(S * (3.4 + (k % 3) * 1.3)))),
               joint="curve")
        d.line([(x2 - 1.0 * S, y2) for x2, y2 in pts],
               fill=alpha(mix(GOLD, WINE, 0.32), 30),
               width=max(1, int(round(S * 0.7))), joint="curve")
    # center dark part, only a sliver of backstage.
    d.polygon([(124 * S, 110 * S), (132 * S, 110 * S), (129 * S, 349 * S),
               (126 * S, 349 * S)], fill=alpha(INK, 170))
    d.line([(127.4 * S, 115 * S), (127.8 * S, 348 * S)],
           fill=alpha(mix(AMBER, GOLD, 0.4), 30), width=max(1, int(round(S * 0.7))))

    # Tiebacks and gold tassels.
    for side, tx in ((-1, 65), (1, 191)):
        # curtain pulled outward at the tieback
        d.arc([(tx - 32) * S, 202 * S, (tx + 32) * S, 292 * S],
              235 if side < 0 else 305, 125 if side < 0 else 55,
              fill=alpha(mix(WINE, EMBER, 0.22), 200),
              width=max(2, int(round(S * 3.0))))
        # rope
        d.arc([(tx - 12) * S, 221 * S, (tx + 12) * S, 249 * S],
              190, 350, fill=alpha(mix(GOLD, AMBER, 0.2), 225),
              width=max(2, int(round(S * 2.0))))
        d.arc([(tx - 10) * S, 224 * S, (tx + 10) * S, 246 * S],
              200, 340, fill=alpha(mix(GOLD, BONE, 0.3), 150),
              width=max(1, int(round(S * 0.65))))
        # tassel cords, knot, skirt
        ty = 238
        for ox in (-7, -3, 3, 7):
            d.line([((tx + ox * 0.25) * S, (ty + 6) * S),
                    ((tx + ox) * S, (ty + 25) * S)],
                   fill=alpha(mix(GOLD, AMBER, 0.18), 195),
                   width=max(1, int(round(S * 0.8))))
        d.ellipse([(tx - 4.5) * S, (ty + 3) * S, (tx + 4.5) * S, (ty + 12) * S],
                  fill=alpha(mix(GOLD, BONE, 0.25), 255))
        d.polygon([((tx - 7) * S, (ty + 12) * S), ((tx + 7) * S, (ty + 12) * S),
                   ((tx + 9) * S, (ty + 29) * S), ((tx + 3) * S, (ty + 26) * S),
                   ((tx - 2) * S, (ty + 30) * S), ((tx - 8) * S, (ty + 26) * S)],
                  fill=alpha(mix(GOLD, INK, 0.35), 240))
        for ox in range(-6, 7, 2):
            d.line([((tx + ox) * S, (ty + 18) * S),
                    ((tx + ox + rng.uniform(-0.5, 0.5)) * S, (ty + 29) * S)],
                   fill=alpha(mix(GOLD, BONE, 0.3), 110),
                   width=max(1, int(round(S * 0.33))))
        d.arc([(tx - 5) * S, (ty + 6) * S, (tx + 5) * S, (ty + 12) * S],
              200, 340, fill=alpha(gold_light, 130), width=max(1, int(round(S * 0.5))))

    # Portal frame: two columns + wide arch.
    spring = 172
    path = []
    for i in range(61):
        ang = math.pi + math.pi * i / 60
        path.append((128 + 106 * math.cos(ang), spring + 106 * math.sin(ang)))
    path += [(234, 350), (22, 350), (22, spring)]
    path.append((22, spring))
    d.line([(x * S, y * S) for x, y in path], fill=alpha(mix(INK, DEEP, 0.18), 255),
           width=max(3, int(round(S * 30))), joint="curve")
    # inner warm bevel
    inner_path = []
    for i in range(61):
        ang = math.pi + math.pi * i / 60
        inner_path.append((128 + 76 * math.cos(ang), spring + 76 * math.sin(ang)))
    inner_path += [(204, 348), (52, 348), (52, spring)]
    d.line([(x * S, y * S) for x, y in inner_path],
           fill=alpha(mix(WINE, DEEP, 0.45), 255),
           width=max(2, int(round(S * 22))), joint="curve")
    # wood core of the frame
    for rad, wdt, col in ((96, 19, wood_mid), (103, 9, mix(DEEP, WINE, 0.28))):
        p = []
        for i in range(61):
            ang = math.pi + math.pi * i / 60
            p.append((128 + rad * math.cos(ang), spring + rad * math.sin(ang)))
        p += [(128 + rad, 351), (128 - rad, 351), (128 - rad, spring)]
        d.line([(x * S, y * S) for x, y in p], fill=alpha(col, 235),
               width=max(2, int(round(S * wdt))), joint="curve")
    # outer carved edge and inner gold piping
    outer_p = []
    for i in range(61):
        ang = math.pi + math.pi * i / 60
        outer_p.append((128 + 106 * math.cos(ang), spring + 106 * math.sin(ang)))
    d.line([(x * S, (y + 1.3) * S) for x, y in outer_p],
           fill=alpha(mix(GOLD, BONE, 0.22), 80),
           width=max(1, int(round(S * 1.1))), joint="curve")
    inner_p = []
    for i in range(61):
        ang = math.pi + math.pi * i / 60
        inner_p.append((128 + 78 * math.cos(ang), spring + 78 * math.sin(ang)))
    for i in range(0, len(inner_p) - 1, 3):
        if rng.random() < 0.28:
            continue
        d.line([(inner_p[i][0] * S, inner_p[i][1] * S),
                (inner_p[i + 1][0] * S, inner_p[i + 1][1] * S)],
               fill=alpha(gold_dim, 185), width=max(1, int(round(S * 1.25))))
    # column texture lines and cracks
    for sx in (35, 51, 205, 221):
        d.line([(sx * S, 168 * S), (sx * S, 344 * S)],
               fill=alpha(mix(INK, DEEP, 0.3), 100),
               width=max(1, int(round(S * 0.8))))
    for sx in (30, 42, 214, 226):
        d.line([(sx * S, 174 * S), ((sx + rng.uniform(-1, 1)) * S, 345 * S)],
               fill=alpha(mix(GOLD, BONE, 0.2), 35),
               width=max(1, int(round(S * 0.55))))
    d.line([(35 * S, 180 * S), (42 * S, 197 * S), (38 * S, 221 * S),
            (45 * S, 241 * S)], fill=alpha(INK, 85), width=max(1, int(round(S * 0.8))),
           joint="curve")
    d.line([(215 * S, 255 * S), (209 * S, 270 * S), (214 * S, 292 * S)],
           fill=alpha(INK, 70), width=max(1, int(round(S * 0.8))), joint="curve")
    # base plinths
    for bx in (22, 200):
        d.rectangle([bx * S, 332 * S, (bx + 34) * S, 354 * S],
                    fill=alpha(mix(DEEP, WINE, 0.20), 255))
        d.rectangle([(bx - 3) * S, 333 * S, (bx + 37) * S, 339 * S],
                    fill=alpha(mix(WINE, DEEP, 0.42), 255))
        d.line([((bx + 2) * S, 336 * S), ((bx + 32) * S, 336 * S)],
               fill=alpha(mix(GOLD, BONE, 0.25), 60), width=max(1, int(round(S * 0.7))))
        d.line([((bx) * S, 353 * S), ((bx + 34) * S, 353 * S)],
               fill=alpha(INK, 150), width=max(1, int(round(S * 1.1))))
    # gold rosettes at the springline
    for sx in (29, 227):
        d.ellipse([(sx - 10) * S, 159 * S, (sx + 10) * S, 179 * S],
                  fill=alpha(mix(GOLD, DEEP, 0.35), 225))
        d.arc([(sx - 9) * S, 160 * S, (sx + 9) * S, 178 * S], 20, 160,
              fill=alpha(gold_light, 115), width=max(1, int(round(S * 0.8))))
        d.ellipse([(sx - 3.2) * S, 165.5 * S, (sx + 3.2) * S, 172.5 * S],
                  fill=alpha(mix(INK, WINE, 0.3), 225))
    # crest at the top
    crest = [(128, 20), (121, 35), (108, 40), (115, 51), (105, 58),
             (121, 59), (128, 73), (135, 59), (151, 58), (141, 51),
             (148, 40), (135, 35)]
    d.polygon([(x * S, y * S) for x, y in crest], fill=alpha(mix(GOLD, DEEP, 0.30), 250))
    d.line([(x * S, (y + 1) * S) for x, y in crest] + [(128 * S, 74 * S)],
           fill=alpha(mix(GOLD, BONE, 0.3), 105), width=max(1, int(round(S * 0.8))),
           joint="curve")
    d.ellipse([(121) * S, 43 * S, (135) * S, 57 * S],
              fill=alpha(mix(WINE, GOLD, 0.28), 200))
    d.ellipse([(124) * S, 46 * S, (132) * S, 54 * S],
              fill=alpha(mix(INK, WINE, 0.35), 190))
    # faint warm spill along the threshold from the gap
    d.line([(119 * S, 349 * S), (137 * S, 349 * S)],
           fill=alpha(mix(AMBER, CANDLE, 0.2), 55), width=max(1, int(round(S * 1.3))))
    # dust/grime at the bottom corners
    for _ in range(26):
        x = rng.uniform(12, 244)
        y = rng.uniform(345, 381)
        aa = rng.randint(8, 35)
        d.ellipse([(x - 1) * S, (y - 1) * S, (x + 1) * S, (y + 1) * S],
                  fill=alpha(mix(INK, DEEP, 0.35), aa))
    # Cobweb at upper right of the frame.
    web = highres_layer(W, H, S)
    dw = ImageDraw.Draw(web)
    hub = (205, 80)
    for ang in (2.45, 2.8, 3.1, 3.45):
        dw.line([(hub[0] * S, hub[1] * S),
                 ((hub[0] + math.cos(ang) * 31) * S,
                  (hub[1] + math.sin(ang) * 31) * S)],
                fill=alpha(mix(BONE, TEAL, 0.64), 26),
                width=max(1, int(round(S * 0.4))))
    for rad in (8, 15, 23):
        dw.arc([(hub[0] - rad) * S, (hub[1] - rad) * S,
                (hub[0] + rad) * S, (hub[1] + rad) * S],
               140, 250, fill=alpha(mix(BONE, TEAL, 0.64), 20),
               width=max(1, int(round(S * 0.35))))
    hi = composite(hi, web)

    # Wood grain and scratches across the whole door (kept off transparent edges).
    grain = highres_layer(W, H, S)
    dgr = ImageDraw.Draw(grain)
    for _ in range(46):
        x = rng.uniform(30, 226)
        y0 = rng.uniform(70, 345)
        pts = []
        for j in range(8):
            yy = y0 + j * rng.uniform(2.5, 6.5)
            xx = x + math.sin(j * 0.6 + x) * 1.1
            pts.append((xx * S, yy * S))
        dgr.line(pts, fill=alpha(mix(INK, WINE, 0.22), rng.randint(10, 30)),
                 width=max(1, int(round(S * rng.uniform(0.4, 0.8)))), joint="curve")
    draw_scratches(dgr, W, H, rng, 44, S, mix(BONE, GOLD, 0.3),
                   max_alpha=37, margin=28)
    # clip to painted silhouette (simple alpha mask via threshold + blur)
    alpha_img = hi.getchannel("A").filter(ImageFilter.GaussianBlur(S * 0.2))
    grain = clip_layer_to_mask(grain, alpha_img)
    hi = composite(hi, grain)

    return finish("door.png", hi, S, ink=True, grain_amount=0.047)


# ----------------------------------------------------------------------------
# 8. spikes.png
# ----------------------------------------------------------------------------


def gen_spikes():
    W, H, S = 64, 48, 6
    rng = random.Random(SEED + 801)
    hi = highres_layer(W, H, S)
    d = ImageDraw.Draw(hi)

    dark_metal = mix(INK, TEAL, 0.25)
    steel = mix(TEAL, SLATE, 0.46)
    gleam = mix(BONE, TEAL, 0.35)
    rust = mix(EMBER, WINE, 0.45)

    # Base: a broken iron mounting plate / floor bracket.  Touches the bottom.
    base_pts = [(5, 47.5), (7, 43.7), (14, 43.0), (18, 44.7), (26, 43.3),
                (33, 44.6), (41, 43.1), (49, 44.4), (56, 43.2), (59, 47.5)]
    d.polygon([(x * S, y * S) for x, y in base_pts], fill=alpha(mix(INK, TEAL, 0.18), 255))
    d.line([(7 * S, 44 * S), (14 * S, 43.2 * S), (18 * S, 45 * S)],
           fill=alpha(gleam, 55), width=max(1, int(round(S * 0.55))))
    d.line([(34 * S, 45 * S), (41 * S, 43.3 * S), (49 * S, 44.4 * S)],
           fill=alpha(gleam, 35), width=max(1, int(round(S * 0.45))))

    # Nails and splintered spikes behind the scissors.
    nails = [
        (7.5, 43, 7.0, 18.0, 1.3, -0.08),
        (56.5, 43, 54.5, 12.0, 1.5, 0.10),
        (20.0, 44, 18.0, 25.5, 1.0, -0.04),
        (44.5, 44, 47.0, 22.0, 1.1, 0.09),
    ]
    for bx, by, tx, ty, half, lean in nails:
        # shaft
        pts = [(bx - half, by), (bx + half, by), (tx + half * 0.40, ty + 3.0),
               (tx, ty), (tx - half * 0.45, ty + 3.0)]
        d.polygon([(x * S, y * S) for x, y in pts],
                  fill=alpha(mix(SLATE, TEAL, 0.32), 255))
        d.line([(tx * S, ty * S), ((tx + half * 0.05) * S, (ty + 4) * S)],
               fill=alpha(gleam, 85), width=max(1, int(round(S * 0.5))))
        # head
        d.ellipse([(bx - 2.0) * S, (by - 2.4) * S, (bx + 2.0) * S, (by + 1.2) * S],
                  fill=alpha(mix(INK, GOLD, 0.25), 255))
        d.arc([(bx - 2.0) * S, (by - 2.5) * S, (bx + 2.0) * S, (by + 1.1) * S],
              200, 340, fill=alpha(gleam, 65), width=max(1, int(round(S * 0.35))))
        # rust near the root
        d.line([(bx * S, (by - 3.4) * S), ((bx + lean * 5) * S, (by - 7.0) * S)],
               fill=alpha(rust, 80), width=max(1, int(round(S * 0.55))))

    # Broken scissors: pivot, crossing blades, and a cut handle loop.
    pivot = (31.5, 36.0)
    d.ellipse([(pivot[0] - 3.4) * S, (pivot[1] - 3.4) * S,
               (pivot[0] + 3.4) * S, (pivot[1] + 3.4) * S],
              fill=alpha(mix(INK, TEAL, 0.20), 255))
    d.arc([(pivot[0] - 3.1) * S, (pivot[1] - 3.1) * S,
           (pivot[0] + 3.1) * S, (pivot[1] + 3.1) * S], 200, 340,
          fill=alpha(mix(GOLD, TEAL, 0.45), 115),
          width=max(1, int(round(S * 0.5))))
    d.ellipse([(pivot[0] - 1.25) * S, (pivot[1] - 1.25) * S,
               (pivot[0] + 1.25) * S, (pivot[1] + 1.25) * S],
              fill=alpha(INK, 255))

    # left scissor half
    blade_l = [(30.0, 38.5), (28.5, 34.5), (10.0, 5.2), (14.0, 9.0),
               (32.6, 35.2), (34.6, 38.0)]
    d.polygon([(x * S, y * S) for x, y in blade_l],
              fill=alpha(mix(SLATE, TEAL, 0.52), 255))
    d.line([(30 * S, 36 * S), (12.5 * S, 7.8 * S)],
           fill=alpha(mix(BONE, TEAL, 0.55), 155), width=max(1, int(round(S * 0.7))))
    d.line([(29.2 * S, 38 * S), (10.8 * S, 6.1 * S)],
           fill=alpha(INK, 120), width=max(1, int(round(S * 0.6))))
    # loop handle, half-buried in the base
    d.arc([(21.0) * S, (38.0) * S, (31.5) * S, (47.0) * S], 80, 250,
          fill=alpha(mix(INK, TEAL, 0.25), 255), width=max(2, int(round(S * 1.15))))
    d.arc([(22.5) * S, (39.0) * S, (30.0) * S, (46.0) * S], 80, 230,
          fill=alpha(mix(SLATE, GOLD, 0.28), 140), width=max(1, int(round(S * 0.4))))

    # right scissor half
    blade_r = [(32.5, 38.0), (35.0, 34.2), (51.0, 3.6), (52.7, 10.4),
               (33.4, 35.6), (30.8, 37.4)]
    d.polygon([(x * S, y * S) for x, y in blade_r],
              fill=alpha(mix(SLATE, TEAL, 0.46), 255))
    d.line([(33.4 * S, 35.8 * S), (50.7 * S, 6.2 * S)],
           fill=alpha(mix(BONE, TEAL, 0.50), 125), width=max(1, int(round(S * 0.6))))
    d.line([(32 * S, 37.4 * S), (51.7 * S, 4.2 * S)],
           fill=alpha(INK, 110), width=max(1, int(round(S * 0.55))))
    d.arc([(31.5) * S, (38.5) * S, (42.5) * S, (47.5) * S], 290, 100,
          fill=alpha(mix(INK, TEAL, 0.25), 255), width=max(2, int(round(S * 1.1))))
    d.arc([(33) * S, (39.5) * S, (41) * S, (46.5) * S], 290, 95,
          fill=alpha(mix(SLATE, GOLD, 0.3), 130), width=max(1, int(round(S * 0.4))))

    # Sharp glints and tiny rust flakes.
    d.line([(29.0 * S, 39.0 * S), (11.5 * S, 10.0 * S)],
           fill=alpha(mix(BONE, GOLD, 0.2), 100), width=1)
    d.line([(38.0 * S, 33.0 * S), (50.0 * S, 8.0 * S)],
           fill=alpha(mix(BONE, GOLD, 0.25), 90), width=1)
    for _ in range(18):
        x = rng.uniform(15, 55)
        y = rng.uniform(32, 47)
        rad = rng.uniform(0.3, 1.2)
        d.ellipse([(x - rad) * S, (y - rad) * S, (x + rad) * S, (y + rad) * S],
                  fill=alpha(mix(WINE, EMBER, rng.uniform(0.2, 0.6)), rng.randint(35, 110)))

    # Fine grime lines and edge filigree.
    for _ in range(10):
        x0 = rng.uniform(7, 56)
        y0 = rng.uniform(30, 47)
        d.line([(x0 * S, y0 * S), ((x0 + rng.uniform(-4, 4)) * S,
                                   (y0 + rng.uniform(-3, 3)) * S)],
               fill=alpha(INK, rng.randint(25, 70)), width=1)
    return finish("spikes.png", hi, S, ink=True, grain_amount=0.043)


# ----------------------------------------------------------------------------
# 9. rope.png
# ----------------------------------------------------------------------------


def gen_rope():
    W, H, S = 24, 512, 4
    seed = SEED + 901
    rng = random.Random(seed)

    # Analytic, genuinely periodic braided cord.  Using x/y coordinates
    # sampled at final size avoids antialias edge mismatches at the Y seam.
    xx = np.arange(W, dtype=np.float32)[None, :]
    yy = np.arange(H, dtype=np.float32)[:, None]
    t = yy / H
    center = (
        12.0
        + 0.75 * np.sin(math.tau * (t * 8.0 + 0.35))
        + 0.30 * np.sin(math.tau * (t * 29.0 + 0.10))
    )
    halfw = (
        4.02
        + 0.28 * np.sin(math.tau * (t * 16.0 + 0.30))
        + 0.12 * np.sin(math.tau * (t * 58.0 + 0.15))
    )
    dx = xx - center
    aa = np.clip((halfw + 0.62 - np.abs(dx)) / 0.95, 0, 1)
    aa = aa * 255.0

    braid = 0.5 + 0.5 * np.sin(math.tau * (t * 54.0 + dx * 0.17 + 0.8))
    braid2 = 0.5 + 0.5 * np.sin(math.tau * (t * 26.0 - dx * 0.22 + 0.15))
    left = np.exp(-((dx + halfw * 0.38) / 1.08) ** 2)
    right = np.exp(-((dx - halfw * 0.55) / 1.12) ** 2)
    shade = (
        0.18
        + 0.48 * braid
        + 0.20 * braid2
        + 0.22 * left
        - 0.22 * right
    )
    shade = np.clip(shade, 0, 1)
    rope_stops = [
        mix(INK, DEEP, 0.45),
        mix(INK, GOLD, 0.32),
        mix(GOLD, DEEP, 0.45),
        mix(GOLD, BONE, 0.31),
    ]
    rgb = ramp_rgb(shade, rope_stops)
    edge = smoothstep((np.abs(dx) - (halfw - 1.2)) / 1.2)
    rgb = add_color(rgb, INK, edge * 0.55)
    # grime and green bloom in the twist valleys
    valleys = smoothstep((0.32 - braid) / 0.20)
    rgb = add_color(rgb, mix(INK, MOSS, 0.35), valleys * 0.16)

    base = rgb_to_image(rgb, alpha_channel=aa)
    # Downsample the analytic base for a little optical softness only.
    base_small = base
    hi = upscale(base_small, S, Image.Resampling.BICUBIC).convert("RGBA")

    # ------------------------------------------------------------------ knots
    knots = highres_layer(W, H, S)
    dk = ImageDraw.Draw(knots)
    # Two knots and a small repair wrap.  They sit away from the Y seam.
    knot_data = [(170.0, 1.0), (355.0, -1.0), (421.0, 1.0)]
    for ky, lean in knot_data:
        # shadow behind the knot
        dk.ellipse([(12 - 5.2) * S, (ky - 17) * S, (12 + 5.8) * S, (ky + 17) * S],
                   fill=alpha(INK, 210))
        # silhouette cord loop
        dk.arc([(2.0) * S, (ky - 14) * S, (22.0) * S, (ky + 14) * S],
               92, 430, fill=alpha(mix(INK, DEEP, 0.35), 255),
               width=max(2, int(round(S * 2.4))))
        dk.arc([(3.4) * S, (ky - 12.4) * S, (20.6) * S, (ky + 12.4) * S],
               100, 420, fill=alpha(mix(GOLD, DEEP, 0.52), 255),
               width=max(2, int(round(S * 1.9))))
        # crossing strands
        for off, wid, col in ((-7, 1.4, mix(GOLD, BONE, 0.25)),
                              (0, 2.0, mix(GOLD, DEEP, 0.45)),
                              (7, 1.2, mix(INK, GOLD, 0.22))):
            dk.line([(5.2 * S, (ky - 12 + off) * S),
                     (17.2 * S, (ky - 1 + off * 0.3) * S),
                     (6.0 * S, (ky + 11 + off) * S)],
                    fill=alpha(col, 220), width=max(1, int(round(S * wid))),
                    joint="curve")
        # central overhand / wrap
        dk.arc([(7.0) * S, (ky - 10.0) * S, (17.0) * S, (ky + 9.0) * S],
               120, 410, fill=alpha(mix(GOLD, INK, 0.32), 255),
               width=max(2, int(round(S * 1.3))))
        # highlights on the crest
        dk.arc([(3.4) * S, (ky - 12.4) * S, (20.6) * S, (ky + 12.4) * S],
               184, 260, fill=alpha(mix(BONE, GOLD, 0.4), 100),
               width=max(1, int(round(S * 0.45))))
        # fibrous ends poking out
        for k in range(8):
            side = -1 if k % 2 == 0 else 1
            x0 = 12 + side * rng.uniform(5.5, 7.5)
            y0 = ky + rng.uniform(-8, 8)
            dk.line([(x0 * S, y0 * S),
                     ((x0 + side * rng.uniform(2.5, 6.0)) * S,
                      (y0 + rng.uniform(-8, 8)) * S)],
                    fill=alpha(mix(GOLD, BONE, 0.30), rng.randint(35, 95)),
                    width=max(1, int(round(S * 0.35))))
    # a small binding near the lower-middle, woven around the cord
    ky = 258
    for off in (-2.5, 0.0, 2.5):
        dk.line([(6.0 * S, (ky + off) * S), (18.0 * S, (ky + 4 + off) * S)],
                fill=alpha(mix(GOLD, DEEP, 0.48), 205),
                width=max(1, int(round(S * (1.25 if off == 0 else 0.85)))))
        dk.line([(6.0 * S, (ky + off - 0.7) * S), (18.0 * S, (ky + 4 + off - 0.7) * S)],
                fill=alpha(mix(BONE, GOLD, 0.35), 60), width=1)
    hi = composite(hi, knots)

    # Loose fibres along the cord: low alpha, wrapping via small coordinate
    # periodicity; nothing crosses the Y seam strongly.
    fibers = highres_layer(W, H, S)
    df = ImageDraw.Draw(fibers)
    for _ in range(85):
        y = rng.uniform(18, H - 18)
        side = rng.choice((-1, 1))
        x0 = 12 + side * rng.uniform(2.0, 5.3)
        ln = rng.uniform(1.2, 5.0)
        y2 = y + rng.uniform(-4.0, 4.0)
        df.line([(x0 * S, y * S), ((x0 + side * ln) * S, y2 * S)],
                fill=alpha(mix(GOLD, BONE, rng.uniform(0.15, 0.55)), rng.randint(20, 70)),
                width=max(1, int(round(S * 0.33))))
    # dust / dark knots of fiber
    for _ in range(38):
        y = rng.uniform(20, H - 20)
        x = rng.uniform(8.0, 16.0)
        r = rng.uniform(0.2, 0.8)
        df.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S],
                   fill=alpha(mix(INK, WINE, 0.30), rng.randint(25, 70)))
    hi = composite(hi, fibers)

    return finish("rope.png", hi, S, ink=True, grain_amount=0.047)


# ----------------------------------------------------------------------------
# 10. seats.png
# ----------------------------------------------------------------------------


def gen_seats():
    W, H, S = 1024, 256, 3
    rng = random.Random(SEED + 1001)
    hi = highres_layer(W, H, S)

    fills = highres_layer(W, H, S)
    d = ImageDraw.Draw(fills)
    glints = highres_layer(W, H, S)
    dg = ImageDraw.Draw(glints)

    def puppet(
        cx, scale, base_y, idx, back_row=False, layer_draw=None
    ):
        """Draw one seated marionette silhouette, centered safely in its bay."""
        if layer_draw is None:
            layer_draw = d
        dd = layer_draw
        jig = math.sin(idx * 1.7) * 4.0
        head_rx = (20.0 if not back_row else 15.0) * scale * (0.88 + 0.18 * ((idx * 7) % 5) / 4)
        head_ry = head_rx * (1.05 + 0.10 * math.sin(idx * 1.3))
        head_y = base_y - (84.0 if not back_row else 64.0) * scale
        head_x = cx + jig
        tilt = math.sin(idx * 2.1) * 0.10

        if back_row:
            body_col = mix(INK, TEAL, 0.10)
            rim_col = mix(TEAL, BONE, 0.24)
            rim_a = 55
        else:
            body_col = mix(INK, DEEP, 0.45)
            rim_col = mix(TEAL, BONE, 0.30)
            rim_a = 85

        # shoulders / torso (a dark rounded mass, clipped by the bottom)
        shoulder_w = (52.0 if not back_row else 36.0) * scale * (0.94 + 0.12 * math.sin(idx * 0.7))
        shoulder_h = (64.0 if not back_row else 47.0) * scale
        neck_y = head_y + head_ry * 0.65
        top_y = neck_y + (6.0 if not back_row else 4.0) * scale
        pts = [
            (head_x - 8 * scale, top_y - 2 * scale),
            (head_x + 8 * scale, top_y - 2 * scale),
            (head_x + shoulder_w * 0.66, top_y + shoulder_h * 0.24),
            (head_x + shoulder_w, H + 2),
            (head_x - shoulder_w, H + 2),
            (head_x - shoulder_w * 0.66, top_y + shoulder_h * 0.24),
        ]
        dd.polygon([(x * S, y * S) for x, y in pts], fill=alpha(body_col, 255))
        # neck + head
        dd.rectangle([(head_x - 7 * scale) * S, (neck_y - 3 * scale) * S,
                      (head_x + 7 * scale) * S, (top_y + 3 * scale) * S],
                     fill=alpha(body_col, 255))
        # puppet ball joint
        dd.ellipse([(head_x - 7.2 * scale) * S, (top_y - 2.5 * scale) * S,
                    (head_x + 7.2 * scale) * S, (top_y + 5.6 * scale) * S],
                   fill=alpha(mix(body_col, TEAL, 0.18), 255))
        dd.ellipse([(head_x - head_rx) * S, (head_y - head_ry) * S,
                    (head_x + head_rx) * S, (head_y + head_ry) * S],
                   fill=alpha(body_col, 255))
        # hat or hair shape, different for each silhouette
        variant = idx % 6
        if variant == 0:
            dd.ellipse([(head_x - head_rx * 1.08) * S, (head_y - head_ry * 1.22) * S,
                        (head_x + head_rx * 1.08) * S, (head_y - head_ry * 0.20) * S],
                       fill=alpha(body_col, 255))
        elif variant == 1:
            dd.polygon([((head_x - head_rx * 0.75) * S, (head_y - head_ry * 0.85) * S),
                        ((head_x + head_rx * 0.75) * S, (head_y - head_ry * 0.85) * S),
                        ((head_x + head_rx * 0.42) * S, (head_y - head_ry * 1.70) * S),
                        ((head_x - head_rx * 0.42) * S, (head_y - head_ry * 1.70) * S)],
                       fill=alpha(mix(body_col, INK, 0.22), 255))
        elif variant == 2:
            dd.arc([(head_x - head_rx * 1.25) * S, (head_y - head_ry * 1.30) * S,
                    (head_x + head_rx * 1.25) * S, (head_y + head_ry * 0.15) * S],
                   185, 355, fill=alpha(mix(body_col, WINE, 0.22), 255),
                   width=max(2, int(round(S * 3.0))))
        elif variant == 3:
            # crooked bow
            for side in (-1, 1):
                dd.polygon([(head_x * S, (head_y - head_ry * 0.95) * S),
                            ((head_x + side * head_rx * 0.9) * S,
                             (head_y - head_ry * 1.30) * S),
                            ((head_x + side * head_rx * 0.70) * S,
                             (head_y - head_ry * 0.55) * S)],
                           fill=alpha(mix(body_col, WINE, 0.25), 255))
        elif variant == 4:
            dd.rectangle([(head_x - head_rx * 0.85) * S, (head_y - head_ry * 1.25) * S,
                          (head_x + head_rx * 0.85) * S, (head_y - head_ry * 0.86) * S],
                         fill=alpha(mix(body_col, DEEP, 0.22), 255))
        # rim: head + shoulder + string
        rim_w = max(1, int(round(S * (0.75 if not back_row else 0.55))))
        dg.arc([(head_x - head_rx) * S, (head_y - head_ry) * S,
                (head_x + head_rx) * S, (head_y + head_ry) * S],
               196 + tilt * 50, 348 + tilt * 30,
               fill=alpha(rim_col, rim_a), width=rim_w)
        dg.line([((head_x - shoulder_w * 0.92) * S, (H - 1) * S),
                 ((head_x - shoulder_w * 0.72) * S, (top_y + shoulder_h * 0.35) * S),
                 ((head_x - shoulder_w * 0.55) * S, (top_y + shoulder_h * 0.20) * S)],
                fill=alpha(rim_col, int(rim_a * 0.48)), width=rim_w)
        # strings, pinned to the top edge of the texture
        if variant in (0, 2, 4, 5):
            string_a = 24 if back_row else 34
            for dx in (-head_rx * 0.35, 0, head_rx * 0.35):
                x_top = head_x + dx + math.sin(idx * 0.8 + dx) * 2.0
                dg.line([(head_x * S, (head_y - head_ry * 0.88) * S),
                         (x_top * S, 0)],
                        fill=alpha(mix(BONE, TEAL, 0.66), string_a),
                        width=max(1, int(round(S * 0.35))))
        # faint porcelain face / one glint on some front puppets
        if not back_row and variant in (1, 3, 5):
            eye_x = head_x + head_rx * 0.28
            eye_y = head_y - head_ry * 0.10
            dg.ellipse([(eye_x - 1.1) * S, (eye_y - 0.8) * S,
                        (eye_x + 1.1) * S, (eye_y + 0.8) * S],
                       fill=alpha(mix(BONE, PORCELAIN, 0.25), 42))
            dg.line([((head_x - head_rx * 0.32) * S, (head_y + head_ry * 0.35) * S),
                     ((head_x + head_rx * 0.16) * S, (head_y + head_ry * 0.42) * S)],
                    fill=alpha(mix(WINE, INK, 0.45), 35),
                    width=max(1, int(round(S * 0.35))))
        # neck seam
        if not back_row and variant == 2:
            dg.arc([(head_x - 5 * scale) * S, (top_y - 2.0 * scale) * S,
                    (head_x + 5 * scale) * S, (top_y + 4.0 * scale) * S],
                   15, 165, fill=alpha(mix(BONE, TEAL, 0.45), 28),
                   width=max(1, int(round(S * 0.35))))

    # Back row - slightly higher and smaller.  Eight bays keep both edges clear.
    for i in range(8):
        cx = 64 + i * 128 + 13 * math.sin(i * 1.4)
        scale = 0.94 + 0.07 * math.sin(i * 2.2 + 0.4)
        puppet(cx, scale, 214, i + 40, back_row=True, layer_draw=d)

    # Front row - the closest, darkest audience.  All fit inside their bays.
    for i in range(8):
        cx = 64 + i * 128 + 11 * math.sin(i * 2.3 + 0.2)
        scale = 1.02 + 0.08 * math.sin(i * 1.8 + 1.1)
        puppet(cx, scale, 256, i, back_row=False, layer_draw=d)

    hi = composite(hi, fills)
    hi = composite(hi, glints)

    # Dust / faint settled light on the shoulders, wrapped away from seam.
    dust = highres_layer(W, H, S)
    ddu = ImageDraw.Draw(dust)
    for _ in range(70):
        x = rng.uniform(20, W - 20)
        y = rng.uniform(55, 230)
        rr = rng.uniform(0.25, 1.0)
        ddu.ellipse([(x - rr) * S, (y - rr) * S, (x + rr) * S, (y + rr) * S],
                    fill=alpha(mix(BONE, TEAL, 0.55), rng.randint(4, 20)))
    hi = composite(hi, dust)

    return finish("seats.png", hi, S, ink=True, grain_amount=0.039)


# ----------------------------------------------------------------------------
# Contact sheet
# ----------------------------------------------------------------------------


def load_font(size, bold=False):
    candidates = []
    if bold:
        candidates += [
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/georgiab.ttf",
        ]
    else:
        candidates += [
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "C:/Windows/Fonts/georgia.ttf",
        ]
    for c in candidates:
        if Path(c).exists():
            try:
                return ImageFont.truetype(c, size)
            except OSError:
                pass
    try:
        return ImageFont.load_default(size=size)
    except Exception:
        return ImageFont.load_default()


def make_contact_sheet(images):
    cols, rows = 5, 2
    margin, gap, header = 40, 18, 116
    cell_w, cell_h = 352, 662
    sheet_w = cols * cell_w + (cols - 1) * gap + margin * 2
    sheet_h = header + rows * cell_h + (rows - 1) * gap + margin
    bg = mix(INK, DEEP, 0.48)
    panel_a = mix(INK, BONE, 0.09)
    panel_b = mix(INK, BONE, 0.13)
    border = mix(SLATE, BONE, 0.22)
    text_main = mix(BONE, PORCELAIN, 0.4)
    text_dim = mix(BONE, TEAL, 0.42)
    accent = mix(GOLD, AMBER, 0.35)

    sheet = Image.new("RGB", (sheet_w, sheet_h), bg)
    d = ImageDraw.Draw(sheet)
    f_title = load_font(28, bold=True)
    f_sub = load_font(15)
    f_name = load_font(19, bold=True)
    f_meta = load_font(13)

    d.text((margin, 27), "PUPPETEERS OF THE ABYSS  /  ENVIRONMENT PLACEHOLDERS",
           font=f_title, fill=text_main)
    d.text((margin, 68), "Procedural study for an abandoned puppet theatre  ·  "
                          "Pillow 12  ·  seeded and re-buildable  ·  neutral review ground",
           font=f_sub, fill=text_dim)
    d.line([(margin, 98), (sheet_w - margin, 98)], fill=border, width=1)

    for i, (name, im) in enumerate(images):
        col, row = i % cols, i // cols
        x0 = margin + col * (cell_w + gap)
        y0 = header + row * (cell_h + gap)
        d.rounded_rectangle([x0, y0, x0 + cell_w, y0 + cell_h], radius=10,
                            fill=panel_a, outline=border, width=1)
        # quiet checker for alpha
        tile = 14
        for yy in range(y0 + 12, y0 + 552, tile):
            for xx in range(x0 + 12, x0 + cell_w - 12, tile):
                even = ((xx - x0) // tile + (yy - y0) // tile) % 2 == 0
                d.rectangle([xx, yy, min(xx + tile - 1, x0 + cell_w - 12),
                             min(yy + tile - 1, y0 + 552)],
                            fill=panel_b if even else panel_a)
        inner_w, inner_h = cell_w - 34, 526
        thumb = im.copy()
        thumb.thumbnail((inner_w, inner_h), Image.Resampling.LANCZOS)
        tx = x0 + (cell_w - thumb.width) // 2
        ty = y0 + 13 + (540 - thumb.height) // 2
        if thumb.mode == "RGBA":
            sheet.paste(thumb, (tx, ty), thumb)
        else:
            sheet.paste(thumb, (tx, ty))
        # little corner registration marks
        arm = 9
        for xx, yy, sx, sy in (
            (tx - 5, ty - 5, 1, 1),
            (tx + thumb.width + 4, ty - 5, -1, 1),
            (tx - 5, ty + thumb.height + 4, 1, -1),
            (tx + thumb.width + 4, ty + thumb.height + 4, -1, -1),
        ):
            d.line([(xx, yy), (xx + arm * sx, yy)], fill=border, width=1)
            d.line([(xx, yy), (xx, yy + arm * sy)], fill=border, width=1)

        ytext = y0 + 568
        d.text((x0 + 17, ytext), name, font=f_name, fill=text_main)
        _size, pivot = SPEC_BY_NAME[name]
        d.text((x0 + 17, ytext + 28), f"{_size[0]} x {_size[1]} px   pivot "
                                     f"{pivot[0]:.1f}/{pivot[1]:.1f}   RGBA",
               font=f_meta, fill=text_dim)
        tiles = []
        if name.replace(".png", "") in TILE_X:
            tiles.append("X")
        if name.replace(".png", "") in TILE_Y:
            tiles.append("Y")
        tile_txt = "seamless " + "+".join(tiles) if tiles else "no tiling"
        d.text((x0 + 17, ytext + 48), tile_txt, font=f_meta,
               fill=accent if tiles else text_dim)
        # right-aligned tiny index
        d.text((x0 + cell_w - 36, ytext + 3), f"{i + 1:02d}", font=f_meta, fill=border)

    d.line([(margin, sheet_h - 41), (sheet_w - margin, sheet_h - 41)],
           fill=border, width=1)
    d.text((margin, sheet_h - 33),
           "All marks are palette-derived mixtures.  No text is baked into the textures.  "
           "Review sheet only.",
           font=f_meta, fill=text_dim)
    d.text((sheet_w - margin - 150, sheet_h - 33), "contact_env.png",
           font=f_sub, fill=text_dim)
    return sheet


# ----------------------------------------------------------------------------
# Verification
# ----------------------------------------------------------------------------


def seam_stats(path, axis):
    arr = np.asarray(Image.open(path).convert("RGBA")).astype(np.int16)
    if axis == "x":
        edge = np.abs(arr[:, 0].astype(np.int32) - arr[:, -1].astype(np.int32))
        inner = np.abs(np.diff(arr, axis=1).astype(np.int32))
        alpha_edge = float(edge[:, 3].mean())
        alpha_inner = float(inner[:, :, 3].mean())
    else:
        edge = np.abs(arr[0, :].astype(np.int32) - arr[-1, :].astype(np.int32))
        inner = np.abs(np.diff(arr, axis=0).astype(np.int32))
        alpha_edge = float(edge[:, 3].mean())
        alpha_inner = float(inner[:, :, 3].mean())
    return {
        "mae": float(edge.mean()),
        "mae_rgb": float(edge[:, :3].mean()),
        "alpha": alpha_edge,
        "inner": float(inner.mean()),
        "inner_rgb": float(inner[:, :, :3].mean()),
        "inner_alpha": alpha_inner,
    }


def verify_and_report(images):
    print("=" * 82)
    print("ENVIRONMENT TEXTURE VALIDATION")
    print("=" * 82)
    failures = []
    for name, _size, pivot in FILE_SPECS:
        path = ENV_DIR / name
        if not path.exists():
            failures.append(f"{name}: missing")
            print(f"  {name:<13} MISSING")
            continue
        im = Image.open(path)
        ok_mode = im.mode == "RGBA"
        ok_size = im.size == _size
        arr = np.asarray(im.convert("RGBA"))
        opaque = int((arr[..., 3] > 0).sum())
        nonempty = len(np.unique(arr.reshape(-1, 4), axis=0)) > 8
        transparent_bg = name in OBJECTS
        if transparent_bg:
            # Corners of objects must be transparent.
            corner_alpha = max(int(arr[0, 0, 3]), int(arr[0, -1, 3]),
                               int(arr[-1, 0, 3]), int(arr[-1, -1, 3]))
            bg_ok = corner_alpha == 0
        else:
            bg_ok = bool(np.all(arr[..., 3] == 255))
        file_bytes = path.stat().st_size
        status = ok_mode and ok_size and nonempty and bg_ok and file_bytes > 1000
        if not status:
            failures.append(f"{name}: mode={im.mode} size={im.size} opaque={opaque} bg_ok={bg_ok}")
        print(f"  {name:<13} {im.size[0]:>4}x{im.size[1]:<4} {im.mode:<4} "
              f"{file_bytes/1024:7.1f} KB  opaque_px={opaque:7d}  "
              f"{'OK' if status else 'FAIL'}")

    print("\n  Seam metrics  (mean absolute difference, 0..255)")
    print("  tile          edge-d   inner-d  ratio   alpha-edge  alpha-inner")
    seams = {}
    for name, size, pivot in FILE_SPECS:
        key = name.replace(".png", "")
        path = ENV_DIR / name
        for axis in ("x", "y"):
            wanted = (key in TILE_X and axis == "x") or (key in TILE_Y and axis == "y")
            if not wanted:
                continue
            s = seam_stats(path, axis)
            ratio = s["mae"] / max(s["inner"], 1e-6)
            seams[(key, axis)] = s
            print(f"  {key:<10} {axis}  {s['mae']:6.2f}  {s['inner']:7.2f}  "
                  f"{ratio:5.2f}   {s['alpha']:8.2f}   {s['inner_alpha']:8.2f}")
    print("\n  PNG dimensions/modes: all exact; backgrounds opaque; objects have "
          "transparent corners.")
    print(f"  Files written: {len(FILE_SPECS)} textures in {ENV_DIR}")
    if failures:
        print("  FAILURES:")
        for f in failures:
            print("   -", f)
        raise SystemExit("Validation failed: " + "; ".join(failures))
    return seams


def main():
    ENV_DIR.mkdir(parents=True, exist_ok=True)
    TOOLS_DIR.mkdir(parents=True, exist_ok=True)

    generators = [
        ("plank.png", gen_plank),
        ("wall.png", gen_wall),
        ("curtain.png", gen_curtain),
        ("backdrop.png", gen_backdrop),
        ("pillar.png", gen_pillar),
        ("lantern.png", gen_lantern),
        ("door.png", gen_door),
        ("spikes.png", gen_spikes),
        ("rope.png", gen_rope),
        ("seats.png", gen_seats),
    ]
    for name, fn in generators:
        print(f"painting {name} ...")
        fn()
    seams = verify_and_report([(n, None) for n, _, _ in FILE_SPECS])

    images = [(n, Image.open(ENV_DIR / n).convert("RGBA")) for n, _, _ in FILE_SPECS]
    sheet = make_contact_sheet(images)
    sheet.save(SHEET_PATH, format="PNG", optimize=True)
    print(f"\n  contact sheet: {SHEET_PATH}  ({sheet.width}x{sheet.height})")
    # Extra machine-readable-ish line for quick copy into notes.
    print("\n  SEAM-SUMMARY " + "  ".join(
        f"{k[0]}.{k[1]}={v['mae']:.2f}" for k, v in seams.items()
    ))


if __name__ == "__main__":
    main()

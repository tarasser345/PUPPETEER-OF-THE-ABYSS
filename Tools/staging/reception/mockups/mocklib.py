# -*- coding: utf-8 -*-
"""
mocklib.py — общие примитивы для мокапов ресепшна Кристиана (staging). v2.

Всё рисуется в «рабочем» разрешении 3200x1800 (SS=2), затем даунскейл в 1600x900.
Стиль-основа: painted_foyer / painted_reception + реальные ассеты игры:
posters/*, trophies/*, npc/christian_sitting, env/desk, env/wardrobe, env/lantern,
env/curtain, env/plank, env/pillar, weapons/boss_usher_bell, heads/*, player/silhouette.
"""
import os
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageFont

# ---------------------------------------------------------------- пути/константы
ROOT = r"E:\PUPPETEERS OF THE ABYSS"
ART = os.path.join(ROOT, "Assets", "Game", "Resources", "Art")
STAGE = os.path.join(ROOT, "Tools", "staging", "reception")
OUT = os.path.join(STAGE, "mockups")

W, H = 1600, 900
SS = 2
WW, HH = W * SS, H * SS


def hx(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


INK = hx("0A0C10")
DEEP = hx("12161F")
SLATE = hx("1C2431")
TEAL = hx("2C4A52")
MOSS = hx("3F5B4E")
WINE = hx("6E2430")
WINE_D = hx("4A1622")
EMBER = hx("C4552E")
AMBER = hx("E0A45C")
CANDLE = hx("FFE3B0")
BONE = hx("D9CDB8")
PORC = hx("EFE6D6")
GOLD = hx("B08A3E")
BRASS = hx("C9A45C")
DUST = hx("8C8173")
PATINA = hx("4E6B5E")

FONTS = r"C:\Windows\Fonts"
F_GEORGIA = os.path.join(FONTS, "georgia.ttf")
F_GEORGIA_B = os.path.join(FONTS, "georgiab.ttf")
F_CONSTAN = os.path.join(FONTS, "constan.ttf")
F_CONSTAN_B = os.path.join(FONTS, "constanb.ttf")
F_SEGOE = os.path.join(FONTS, "segoeui.ttf")
F_SEGOE_L = os.path.join(FONTS, "segoeuil.ttf")

_font_cache = {}


def font(path, size):
    key = (path, int(size))
    if key not in _font_cache:
        try:
            _font_cache[key] = ImageFont.truetype(path, int(size))
        except Exception:
            _font_cache[key] = ImageFont.load_default()
    return _font_cache[key]


class Cam:
    """Ортографическая side-view камера: U px на юнит, пол (y=2) на floor px, центр cx."""
    def __init__(self, U=100.0, floor=688.0, cx=13.4):
        self.U = U
        self.floor = floor
        self.cx = cx

    def X(self, wx):
        return (W / 2.0 + (wx - self.cx) * self.U) * SS

    def Y(self, wy):
        return (self.floor - (wy - 2.0) * self.U) * SS

    def L(self, units):
        return units * self.U * SS

    def YB(self, wy_top, wy_bot):
        a, b = self.Y(wy_top), self.Y(wy_bot)
        return (min(a, b), max(a, b))


# ---------------------------------------------------------------- ассеты
_asset_cache = {}


def asset(rel):
    if rel not in _asset_cache:
        p = os.path.join(ART, rel.replace("/", os.sep))
        _asset_cache[rel] = Image.open(p).convert("RGBA")
    return _asset_cache[rel]


# ---------------------------------------------------------------- градиенты/текстуры
def vgrad(stops, w=None, h=None):
    w = w or WW
    h = h or HH
    h = max(1, int(h))
    w = max(1, int(w))
    pos = [s[0] for s in stops]
    ys = np.linspace(0.0, 1.0, h, dtype=np.float32)
    arr = np.zeros((h, w, 3), np.float32)
    for c in range(3):
        arr[:, :, c] = np.interp(ys, pos, [s[1][c] for s in stops])[:, None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def radial_L(cx, cy, r, power=2.0, aspect=1.0, w=None, h=None):
    w = w or WW
    h = h or HH
    xx = np.arange(w, dtype=np.float32)[None, :]
    yy = np.arange(h, dtype=np.float32)[:, None]
    d = np.sqrt(((xx - cx) / aspect) ** 2 + (yy - cy) ** 2) / max(r, 1e-3)
    m = np.clip(1.0 - d, 0.0, 1.0) ** power
    return Image.fromarray((m * 255.0).astype(np.uint8), "L")


def glow(base, cx, cy, r, color, strength=1.0, power=2.0, aspect=1.0):
    m = radial_L(cx, cy, r, power=power, aspect=aspect)
    if strength != 1.0:
        m = m.point(lambda v: int(min(255, v * strength)))
    tint = Image.new("RGB", (WW, HH), color)
    g = ImageChops.multiply(tint, Image.merge("RGB", (m, m, m)))
    return ImageChops.add(base, g)


def noise_L(w, h, cell, octaves=4, seed=0, contrast=1.0):
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), np.float32)
    amp, total, c = 1.0, 0.0, float(cell)
    for _ in range(octaves):
        gw = max(2, int(w / c) + 1)
        gh = max(2, int(h / c) + 1)
        base = rng.random((gh, gw)).astype(np.float32)
        im = Image.fromarray((base * 255).astype(np.uint8), "L").resize((w, h), Image.BICUBIC)
        acc += amp * np.asarray(im, np.float32) / 255.0
        total += amp
        amp *= 0.5
        c = max(1.0, c / 2.0)
    acc /= max(total, 1e-6)
    acc = 0.5 + (acc - 0.5) * contrast
    return Image.fromarray(np.clip(acc * 255, 0, 255).astype(np.uint8), "L")


def blur(img, r):
    return img if r <= 0 else img.filter(ImageFilter.GaussianBlur(r))


def paste_rgba(base, spr, x, y, alpha=1.0):
    if alpha < 0.999:
        spr = spr.copy()
        a = spr.getchannel("A").point(lambda v: int(v * alpha))
        spr.putalpha(a)
    base.paste(spr, (int(round(x)), int(round(y))), spr)


def tint_sprite(spr, mul=(1.0, 1.0, 1.0), add=(0, 0, 0), alpha=1.0):
    arr = np.asarray(spr, np.float32)
    rgb = arr[:, :, :3] * np.array(mul, np.float32) + np.array(add, np.float32)
    a = arr[:, :, 3] * alpha
    out = np.dstack([np.clip(rgb, 0, 255), np.clip(a, 0, 255)]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def paste_units(base, spr, cam, wx, wy, h_units=None, w_units=None, anchor="bottom",
                alpha=1.0, mul=(1.0, 1.0, 1.0), add=(0, 0, 0), rot=0.0, blur_r=0.0):
    s = spr
    if rot:
        s = s.rotate(rot, resample=Image.BICUBIC, expand=True)
    if blur_r:
        s = s.filter(ImageFilter.GaussianBlur(blur_r))
    if h_units is not None:
        k = cam.L(h_units) / float(s.height)
    else:
        k = cam.L(w_units) / float(s.width)
    nw = max(1, int(round(s.width * k)))
    nh = max(1, int(round(s.height * k)))
    s = s.resize((nw, nh), Image.LANCZOS)
    if mul != (1.0, 1.0, 1.0) or add != (0, 0, 0):
        s = tint_sprite(s, mul=mul, add=add)
    x = cam.X(wx) - nw / 2.0
    y = cam.Y(wy) - (nh if anchor == "bottom" else nh / 2.0)
    paste_rgba(base, s, x, y, alpha=alpha)
    return (x, y, nw, nh)


def cast_shadow(base, spr, cam, wx, wy, dx=10, dy=14, blur_r=14, opacity=0.55,
                color=INK, h_units=None, w_units=None, scale=1.0, anchor="bottom"):
    if h_units is not None:
        k = cam.L(h_units) / float(spr.height)
    else:
        k = cam.L(w_units) / float(spr.width)
    nw = max(1, int(round(spr.width * k * scale)))
    nh = max(1, int(round(spr.height * k * scale)))
    s = spr.resize((nw, nh), Image.LANCZOS)
    a = s.getchannel("A").filter(ImageFilter.GaussianBlur(blur_r))
    a = a.point(lambda v: int(v * opacity))
    sh = Image.new("RGBA", (nw, nh), color + (255,))
    sh.putalpha(a)
    x = cam.X(wx) - nw / 2.0 + dx
    y = (cam.Y(wy) - nh + dy) if anchor == "bottom" else (cam.Y(wy) - nh / 2.0 + dy)
    paste_rgba(base, sh, x, y)


def ellipse_shadow(base, cam, wx, wy, rx_units, ry_units, opacity=0.7, blur_r=0.06,
                   dx=0.0, color=INK):
    sh = Image.new("RGBA", (WW, HH), (0, 0, 0, 0))
    d = ImageDraw.Draw(sh)
    x0 = cam.X(wx) - cam.L(rx_units) + cam.L(dx)
    x1 = cam.X(wx) + cam.L(rx_units) + cam.L(dx)
    y0 = cam.Y(wy) - cam.L(ry_units)
    y1 = cam.Y(wy) + cam.L(ry_units)
    d.ellipse((x0, y0, x1, y1), fill=color + (int(255 * opacity),))
    sh = sh.filter(ImageFilter.GaussianBlur(cam.L(blur_r)))
    base.paste(sh, (0, 0), sh)


# ---------------------------------------------------------------- фигуры/текст
def bevel(img, box, fill, hi, lo, r=2, light=2, dark=2):
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    if x1 <= x0 or y1 <= y0:
        return
    d.rounded_rectangle((x0, y0, x1, y1), radius=r, fill=fill)
    for i in range(light):
        d.line([(x0 + r, y0 + i), (x1 - r, y0 + i)], fill=hi, width=1)
        d.line([(x0 + i, y0 + r), (x0 + i, y1 - r)], fill=hi, width=1)
    for i in range(dark):
        d.line([(x0 + r, y1 - i), (x1 - r, y1 - i)], fill=lo, width=1)
        d.line([(x1 - i, y0 + r), (x1 - i, y1 - r)], fill=lo, width=1)


def text_tracked(draw, xy, text, fnt, fill, tracking=0.0, anchor="lm"):
    if not text:
        return 0
    if abs(tracking) < 0.01:
        draw.text(xy, text, font=fnt, fill=fill, anchor=anchor)
        return draw.textlength(text, font=fnt)
    widths = [draw.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + tracking * max(0, len(text) - 1)
    x = xy[0]
    if anchor[0] == "m":
        x -= total / 2.0
    elif anchor[0] == "r":
        x -= total
    va = "m" if anchor[1:2] == "m" else ("s" if anchor[1:2] == "s" else "a")
    for ch, wd in zip(text, widths):
        draw.text((x, xy[1]), ch, font=fnt, fill=fill, anchor="l" + va)
        x += wd + tracking
    return total


# ---------------------------------------------------------------- рамы/плашки
def draw_poster_frame(base, cam, cx, bottom_y, w_units, h_units, poster_rel,
                      label=None, glass=0.13):
    U = cam.U
    x0 = cam.X(cx) - cam.L(w_units) / 2.0
    x1 = cam.X(cx) + cam.L(w_units) / 2.0
    yb = cam.Y(bottom_y)
    yt = yb - cam.L(h_units)
    side = cam.L(0.085)
    side_tb = cam.L(0.105)

    # тень рамы на стене
    sh = Image.new("RGBA", (WW, HH), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    ds.rounded_rectangle((x0 + cam.L(0.06), yt + cam.L(0.075), x1 + cam.L(0.105),
                          yb + cam.L(0.10)), radius=int(cam.L(0.02)), fill=(4, 4, 6, 165))
    sh = sh.filter(ImageFilter.GaussianBlur(cam.L(0.07)))
    base.paste(sh, (0, 0), sh)

    d = ImageDraw.Draw(base)
    d.rounded_rectangle((x0, yt, x1, yb), radius=int(cam.L(0.014)), fill=hx("2A1712"))
    gold_hi = hx("E4C382")
    gold_mid = hx("A87E3C")
    gold_lo = hx("5E431C")
    wood_hi = hx("5E3A2A")
    wood_lo = hx("180D0A")

    def ring(box, col, w):
        d.rounded_rectangle(box, radius=int(cam.L(0.012)), outline=col, width=max(1, int(w)))

    # профиль рамы: тёмное дерево + золото + внутренний откос
    d.rectangle((x0, yt, x1, yb), fill=hx("241310"))
    ring((x0, yt, x1, yb), gold_lo, cam.L(0.018))
    ring((x0 + cam.L(0.011), yt + cam.L(0.011), x1 - cam.L(0.011), yb - cam.L(0.011)),
         gold_mid, cam.L(0.010))
    ring((x0 + cam.L(0.024), yt + cam.L(0.024), x1 - cam.L(0.024), yb - cam.L(0.024)),
         wood_hi, cam.L(0.016))
    ring((x0 + cam.L(0.038), yt + cam.L(0.038), x1 - cam.L(0.038), yb - cam.L(0.038)),
         gold_mid, cam.L(0.008))
    ring((x0 + cam.L(0.050), yt + cam.L(0.050), x1 - cam.L(0.050), yb - cam.L(0.050)),
         wood_lo, cam.L(0.020))
    # блики на верхней/левой кромке золота
    d.line((x0 + cam.L(0.03), yt + cam.L(0.013), x1 - cam.L(0.03), yt + cam.L(0.013)),
           fill=gold_hi, width=max(1, int(cam.L(0.006))))
    d.line((x0 + cam.L(0.013), yt + cam.L(0.03), x0 + cam.L(0.013), yb - cam.L(0.03)),
           fill=gold_hi, width=max(1, int(cam.L(0.005))))
    d.line((x1 - cam.L(0.010), yt + cam.L(0.03), x1 - cam.L(0.010), yb - cam.L(0.03)),
           fill=hx("3A2A14"), width=max(1, int(cam.L(0.005))))

    # проём 3:4 + подложка
    ix0 = x0 + side
    ix1 = x1 - side
    iy0 = yt + side_tb
    iy1 = yb - side_tb
    iw = int(ix1 - ix0)
    ih = int(iy1 - iy0)
    d.rectangle((ix0, iy0, ix1, iy1), fill=hx("241611"))
    bg = vgrad([(0.0, hx("3A2A1E")), (0.5, hx("2E2118")), (1.0, hx("1E1410"))],
               w=iw, h=ih)
    base.paste(bg, (int(ix0), int(iy0)))

    post = asset(poster_rel)
    inner_w = int(iw * 0.955)
    inner_h = int(inner_w * 4.0 / 3.0)
    if inner_h > ih * 0.955:
        inner_h = int(ih * 0.955)
        inner_w = int(inner_h * 3.0 / 4.0)
    pw, ph = post.size
    crop_w, crop_h = pw, int(pw * 4.0 / 3.0)
    if crop_h > ph:
        crop_h, crop_w = ph, int(ph * 3.0 / 4.0)
    cx0 = (pw - crop_w) // 2
    cy0 = (ph - crop_h) // 2
    post_c = post.crop((cx0, cy0, cx0 + crop_w, cy0 + crop_h))
    post_s = post_c.resize((inner_w, inner_h), Image.LANCZOS)
    # постер чуть притушен под старую живопись
    post_s = tint_sprite(post_s, mul=(0.97, 0.94, 0.90), add=(2, 1, 0))
    px = int(ix0 + (iw - inner_w) / 2)
    py = int(iy0 + (ih - inner_h) / 2)
    paste_rgba(base, post_s, px, py)

    d = ImageDraw.Draw(base)
    d.rectangle((ix0, iy0, ix1, iy1), outline=hx("120A08"), width=max(1, int(cam.L(0.006))))
    # внутренняя тень рамы на бумагу
    shade = Image.new("RGBA", (iw + 10, ih + 10), (0, 0, 0, 0))
    dsh = ImageDraw.Draw(shade)
    steps = max(2, int(cam.L(0.14)))
    for i in range(steps):
        a = int(125 * (1 - i / float(steps)))
        dsh.rectangle((i, i, iw + 10 - i, i + 1), fill=(0, 0, 0, a))
        dsh.rectangle((i, i, i + 1, ih + 10 - i), fill=(0, 0, 0, a))
    shade = shade.filter(ImageFilter.GaussianBlur(cam.L(0.012)))
    base.paste(shade, (int(ix0) - 5, int(iy0) - 5), shade)

    # стекло
    glass_img = Image.new("L", (iw, ih), 0)
    dg = ImageDraw.Draw(glass_img)
    dg.line((-iw * 0.2, ih * 0.55, iw * 1.2, -ih * 0.35), fill=64,
            width=int(cam.L(0.20)))
    dg.line((-iw * 0.2, ih * 0.88, iw * 1.2, -ih * 0.02), fill=38,
            width=int(cam.L(0.09)))
    glass_img = glass_img.filter(ImageFilter.GaussianBlur(cam.L(0.05)))
    gl = Image.new("RGBA", (iw, ih), (255, 241, 218, 255))
    gl.putalpha(glass_img.point(lambda v: int(v * glass)))
    base.paste(gl, (int(ix0), int(iy0)), gl)
    refl = radial_L(iw * 0.20, ih * 0.12, iw * 0.6, power=2.0, w=iw, h=ih)
    rl = Image.new("RGBA", (iw, ih), (255, 226, 176, 255))
    rl.putalpha(refl.point(lambda v: int(v * 0.09)))
    base.paste(rl, (int(ix0), int(iy0)), rl)

    if label:
        plate_w = cam.L(1.28)
        plate_h = cam.L(0.170)
        pxc = cam.X(cx)
        py0 = cam.Y(bottom_y) + cam.L(0.020)
        brass_plate(base, pxc - plate_w / 2, py0, plate_w, plate_h, label, cam,
                    fsize=cam.L(0.100))
    return (x0, yt, x1, yb)


def brass_plate(base, x, y, w, h, text, cam, fsize, tracking=None, dark=hx("3A2A16")):
    x0, y0, x1, y1 = int(x), int(y), int(x + w), int(y + h)
    sh = Image.new("RGBA", (int(w) + 24, int(h) + 24), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    ds.rounded_rectangle((8, 10, w + 16, h + 18), radius=max(2, int(h * 0.25)),
                         fill=(0, 0, 0, 120))
    sh = sh.filter(ImageFilter.GaussianBlur(max(2, h * 0.18)))
    base.paste(sh, (x0 - 12, y0 - 12), sh)
    d = ImageDraw.Draw(base)
    grad = vgrad([(0.0, hx("DCC084")), (0.16, hx("C9A45C")), (0.5, hx("A87F3D")),
                  (0.82, hx("7E5C28")), (1.0, hx("5A3F1C"))], w=int(w), h=int(h))
    m = Image.new("L", (int(w), int(h)), 0)
    dm = ImageDraw.Draw(m)
    dm.rounded_rectangle((0, 0, w - 1, h - 1), radius=max(2, int(h * 0.26)), fill=255)
    base.paste(grad, (x0, y0), m)
    d.rounded_rectangle((x0, y0, x1, y1), radius=max(2, int(h * 0.26)),
                        outline=hx("33240F"), width=max(1, int(h * 0.10)))
    d.line((x0 + h * 0.3, y0 + 1, x1 - h * 0.3, y0 + 1), fill=hx("F4DFA8"),
           width=max(1, int(h * 0.08)))
    if text:
        fnt = font(F_GEORGIA, fsize)
        tr = tracking if tracking is not None else fsize * 0.20
        ink = hx("221505")
        hi = hx("EDD49B")
        ty = y0 + h * 0.55
        text_tracked(d, (x0 + w / 2, ty + max(1, h * 0.055)), text, fnt, hi, tr, "mm")
        text_tracked(d, (x0 + w / 2, ty), text, fnt, ink, tr, "mm")


def draw_sign(base, cam, x0, y0, x1, y1, title, subtitle):
    X0, Y0 = cam.X(x0), cam.Y(y1)
    X1, Y1 = cam.X(x1), cam.Y(y0)
    sh = Image.new("RGBA", (WW, HH), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    ds.rounded_rectangle((X0 + cam.L(0.04), Y0 + cam.L(0.06), X1 + cam.L(0.09),
                          Y1 + cam.L(0.10)), radius=int(cam.L(0.02)), fill=(4, 3, 5, 175))
    sh = sh.filter(ImageFilter.GaussianBlur(cam.L(0.06)))
    base.paste(sh, (0, 0), sh)
    d = ImageDraw.Draw(base)
    grad = vgrad([(0.0, hx("2A1810")), (0.40, hx("3A2317")), (0.8, hx("2A1810")),
                  (1.0, hx("1C100B"))], w=int(X1 - X0), h=int(Y1 - Y0))
    m = Image.new("L", (int(X1 - X0), int(Y1 - Y0)), 0)
    dm = ImageDraw.Draw(m)
    dm.rounded_rectangle((0, 0, m.width - 1, m.height - 1), radius=int(cam.L(0.018)),
                         fill=255)
    base.paste(grad, (int(X0), int(Y0)), m)
    d.rounded_rectangle((X0, Y0, X1, Y1), radius=int(cam.L(0.018)),
                        outline=hx("8C6A2C"), width=max(2, int(cam.L(0.016))))
    d.rounded_rectangle((X0 + cam.L(0.05), Y0 + cam.L(0.05), X1 - cam.L(0.05),
                         Y1 - cam.L(0.05)), radius=int(cam.L(0.012)),
                        outline=hx("5A4222"), width=max(1, int(cam.L(0.007))))
    for sx in (X0 + cam.L(0.085), X1 - cam.L(0.085)):
        for sy in (Y0 + cam.L(0.085), Y1 - cam.L(0.085)):
            d.ellipse((sx - cam.L(0.016), sy - cam.L(0.016), sx + cam.L(0.016),
                       sy + cam.L(0.016)), outline=hx("B08A3E"), width=1)

    f1 = font(F_CONSTAN_B, cam.L(0.285))
    f2 = font(F_CONSTAN, cam.L(0.150))
    ccx = (X0 + X1) / 2
    y1c = Y0 + (Y1 - Y0) * 0.38
    y2c = Y0 + (Y1 - Y0) * 0.71
    tr1 = cam.L(0.055)
    tr2 = cam.L(0.032)
    mask = Image.new("L", (WW, HH), 0)
    dmask = ImageDraw.Draw(mask)
    text_tracked(dmask, (ccx, y1c), title, f1, 255, tr1, "mm")
    text_tracked(dmask, (ccx, y2c), subtitle, f2, 255, tr2, "mm")
    bloom = mask.filter(ImageFilter.GaussianBlur(cam.L(0.035)))
    tint = Image.new("RGB", (WW, HH), (255, 198, 116))
    g = ImageChops.multiply(tint, Image.merge("RGB", (bloom, bloom, bloom)))
    g = g.point(lambda v: int(v * 0.55))
    base.paste(ImageChops.add(base, g), (0, 0))
    d = ImageDraw.Draw(base)
    text_tracked(d, (ccx + 1, y1c + 1), title, f1, hx("160B03"), tr1, "mm")
    text_tracked(d, (ccx, y1c), title, f1, hx("EACB8A"), tr1, "mm")
    text_tracked(d, (ccx + 1, y2c + 1), subtitle, f2, hx("160B03"), tr2, "mm")
    text_tracked(d, (ccx, y2c), subtitle, f2, hx("CBA65E"), tr2, "mm")
    for sx in (X0 + cam.L(0.10), X1 - cam.L(0.10)):
        for sy in (Y0 + cam.L(0.10), Y1 - cam.L(0.10)):
            d.ellipse((sx - cam.L(0.013), sy - cam.L(0.013), sx + cam.L(0.013),
                       sy + cam.L(0.013)), fill=hx("C9A45C"), outline=hx("3A2A10"))


# ---------------------------------------------------------------- окружение
def draw_foyer_bg(base, cam):
    """фойе: тёмная винная стена с арками (painted_foyer), пыль, портьера слева."""
    base.paste(vgrad([(0.0, hx("0A0A0E")), (0.30, hx("120D12")), (0.55, hx("1A1118")),
                      (0.80, hx("140E13")), (1.0, hx("0C090D"))]), (0, 0))

    # живопись фойе как фактура (умягчённая)
    src = asset("env/painted_foyer.png").convert("RGB")
    scale = max(WW / src.width, HH / src.height) * 1.06
    tw, th = int(src.width * scale), int(src.height * scale)
    tex = src.resize((tw, th), Image.LANCZOS).filter(ImageFilter.GaussianBlur(2.0))
    ox = (WW - tw) // 2
    oy = (HH - th) // 2
    tex_canvas = Image.new("RGB", (WW, HH), hx("151016"))
    tex_canvas.paste(tex, (ox, oy))
    # модуляция: 0.82..1.18
    g = np.asarray(tex_canvas.convert("L"), np.float32) / 255.0
    mod = 0.74 + 0.52 * g
    base_arr = np.asarray(base, np.float32) * mod[:, :, None]
    base.paste(Image.fromarray(np.clip(base_arr, 0, 255).astype(np.uint8), "RGB"), (0, 0))
    d = ImageDraw.Draw(base)

    # большие арки фойе (структурные, едва видны) — по краям за нишей
    arch_col = (150, 116, 64, 60)
    for ax in (cam.X(4.55), cam.X(22.4)):
        aw = cam.L(2.35)
        ah = cam.L(5.9)
        top = cam.Y(2.0) - ah
        lay = Image.new("RGBA", (int(aw * 2) + 8, int(ah) + int(cam.L(0.2))), (0, 0, 0, 0))
        dl = ImageDraw.Draw(lay)
        dl.arc((4, 4, aw * 2, ah), 180, 360, fill=arch_col,
               width=max(2, int(cam.L(0.05))))
        dl.line((4 + aw * 0.05, ah * 0.5, 4 + aw * 0.05, ah + cam.L(0.18)),
                fill=arch_col, width=max(2, int(cam.L(0.045))))
        dl.line((aw * 2 - aw * 0.05, ah * 0.5, aw * 2 - aw * 0.05, ah + cam.L(0.18)),
                fill=arch_col, width=max(2, int(cam.L(0.045))))
        lay = lay.filter(ImageFilter.GaussianBlur(cam.L(0.015)))
        base.paste(lay, (int(ax - aw), int(top)), lay)
        d = ImageDraw.Draw(base)

    # смутные медальоны/арки под painted_foyer между нишами (по бокам кадра)
    for ax, aw, ah in ((cam.X(1.9), cam.L(1.6), cam.L(3.4)),
                       (cam.X(11.0), cam.L(1.8), cam.L(3.9))):
        lay = Image.new("RGBA", (int(aw * 2) + 6, int(ah * 2) + 6), (0, 0, 0, 0))
        dl = ImageDraw.Draw(lay)
        dl.arc((3, 3, aw * 2, ah * 2), 170, 370, fill=(120, 92, 54, 34),
               width=max(2, int(cam.L(0.035))))
        lay = lay.filter(ImageFilter.GaussianBlur(cam.L(0.03)))
        base.paste(lay, (int(ax - aw), int(cam.Y(2.0) - ah * 1.8)), lay)

    # вертикальные тёмные пилястры-арки на дальнем плане (правый край)
    for px_ in (cam.X(21.2), cam.X(5.3)):
        w = cam.L(0.30)
        d.rectangle((px_ - w / 2, 0, px_ + w / 2, cam.Y(2.0)), fill=(9, 7, 10, 0))

    # портьера слева (реальный ассет env/curtain)
    cur = asset("env/curtain.png")
    ch = int(cam.L(6.4))
    cw = int(ch * cur.width / cur.height)
    cs = cur.resize((cw, ch), Image.LANCZOS)
    cs = tint_sprite(cs, mul=(0.58, 0.47, 0.52), add=(7, 2, 7))
    cx0 = int(-cw * 0.60)
    cy0 = int(cam.Y(2.0) - ch)
    base.paste(cs, (cx0, cy0), cs)
    # тень от портьеры вправо
    sh = Image.new("RGBA", (int(cw * 0.7), ch), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    ds.rectangle((0, 0, sh.width, ch), fill=(0, 0, 0, 130))
    sh = sh.filter(ImageFilter.GaussianBlur(cam.L(0.35)))
    base.paste(sh, (int(cx0 + cw * 0.55), cy0), sh)
    # тёмный «занавес» сверху-слева для глубины
    d = ImageDraw.Draw(base)


def draw_floor(base, cam):
    """пол: латунный кант у стены, тёмный ковёр с бордовым узором, глубина и контактные тени."""
    fy = int(cam.Y(2.0))
    d = ImageDraw.Draw(base)
    # база пола
    fl = vgrad([(0.0, hx("3A2A30")), (0.08, hx("45313A")), (0.30, hx("372C3C")),
                (0.62, hx("2A2130")), (0.86, hx("1A1420")), (1.0, hx("0C0910"))],
               w=WW, h=HH - fy)
    base.paste(fl, (0, fy))
    d = ImageDraw.Draw(base)

    # узор ковра: тёмный сланец + бордовые ромбы + латунные точки
    rng = random.Random(21)
    step = cam.L(0.30)
    row = 0
    y = fy + cam.L(0.18)
    while y < HH:
        x = (-step * 0.5 if row % 2 else 0.0)
        while x < WW:
            cxp = x + step * 0.5
            rh = step * 0.30
            rw = step * 0.38
            d.polygon([(cxp, y - rh), (cxp + rw, y), (cxp, y + rh), (cxp - rw, y)],
                      fill=(104, 38, 52), outline=(156, 68, 84))
            d.polygon([(cxp, y - rh * 0.58), (cxp + rw * 0.58, y),
                       (cxp, y + rh * 0.58), (cxp - rw * 0.58, y)],
                      fill=(126, 46, 60), outline=(58, 24, 32))
            d.ellipse((cxp - cam.L(0.011), y - cam.L(0.011), cxp + cam.L(0.011),
                       y + cam.L(0.011)), fill=(170, 132, 76))
            x += step * 2.0
        y += step * 0.95
        row += 1
    # горизонтальные полосы узора (ковровые дорожки)
    for k in range(12):
        yy = fy + cam.L(0.55) * (k + 1)
        if yy > HH:
            break
        d.line((0, yy, WW, yy), fill=(112, 52, 64), width=max(1, int(cam.L(0.008))))
        d.line((0, yy + cam.L(0.010), WW, yy + cam.L(0.010)), fill=(44, 26, 30),
               width=max(1, int(cam.L(0.006))))

    # линия у стены: латунный кант + тень
    d.rectangle((0, fy, WW, fy + cam.L(0.06)), fill=hx("2E2018"))
    d.line((0, fy + cam.L(0.014), WW, fy + cam.L(0.014)), fill=hx("C09A5C"),
           width=max(1, int(cam.L(0.014))))
    d.line((0, fy + cam.L(0.048), WW, fy + cam.L(0.048)), fill=hx("0E090A"),
           width=max(1, int(cam.L(0.012))))
    d.line((0, fy, WW, fy), fill=hx("080507"), width=max(1, int(cam.L(0.012))))

    # тень от стены на пол
    sh = Image.new("RGBA", (WW, HH), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    ds.rectangle((0, fy + cam.L(0.06), WW, fy + cam.L(0.70)), fill=(0, 0, 0, 160))
    sh = sh.filter(ImageFilter.GaussianBlur(cam.L(0.24)))
    base.paste(sh, (0, 0), sh)

    # передний тёмный край (подпись) — мягким градиентом
    edge = Image.new("RGBA", (WW, int(cam.L(1.9))), (0, 0, 0, 0))
    de = ImageDraw.Draw(edge)
    for i in range(edge.height):
        a = int(228 * (i / float(edge.height)) ** 1.4)
        de.rectangle((0, i, WW, i + 1), fill=(6, 4, 7, a))
    base.paste(edge, (0, HH - edge.height), edge)


def draw_mezzanine(base, cam):
    """планка мезонина (env/plank-подобная), тень на нишу, верхняя галерея в темноте."""
    y0 = cam.Y(8.0)
    band = cam.L(0.215)
    if y0 - cam.L(0.08) <= 0:
        if y0 < HH:
            ImageDraw.Draw(base).rectangle((0, 0, WW, max(0, int(y0))), fill=(9, 7, 10))
        return
    d = ImageDraw.Draw(base)
    # тень под планкой
    sh = Image.new("RGBA", (WW, HH), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    ds.rectangle((0, y0 - cam.L(0.02), WW, y0 + cam.L(0.95)), fill=(0, 0, 0, 205))
    sh = sh.filter(ImageFilter.GaussianBlur(cam.L(0.20)))
    base.paste(sh, (0, 0), sh)
    # тёмная верхняя галерея: затемняем живопись фойе, а не заливаем чёрным
    galh = int(y0 - cam.L(0.055))
    if galh > 4:
        reg = base.crop((0, 0, WW, galh)).convert("RGB")
        arr = np.asarray(reg, np.float32)
        fac = np.linspace(0.34, 0.88, galh, dtype=np.float32)[:, None, None]
        tint = np.array([1.06, 0.86, 0.84], np.float32)
        arr = arr * fac * tint + np.linspace(0, 8, galh, dtype=np.float32)[:, None, None]
        base.paste(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB"), (0, 0))
    d = ImageDraw.Draw(base)
    # тёплый карниз-софит под галереей
    d.rectangle((0, galh, WW, y0 - cam.L(0.055)), fill=hx("3A1A18"))
    d.line((0, galh, WW, galh), fill=hx("8A5A38"), width=max(1, int(cam.L(0.012))))
    d.line((0, y0 - cam.L(0.055), WW, y0 - cam.L(0.055)), fill=hx("C08A4A"),
           width=max(1, int(cam.L(0.016))))
    d.line((0, y0 - cam.L(0.085), WW, y0 - cam.L(0.085)), fill=hx("5E3A20"),
           width=max(1, int(cam.L(0.010))))
    # свисающая бархатная драпировка-фестон у галереи
    fest_n = 16
    fw = WW / fest_n
    shade = Image.new("RGBA", (WW, HH), (0, 0, 0, 0))
    df = ImageDraw.Draw(shade)
    for i in range(fest_n):
        x0f = i * fw
        df.polygon([(x0f, y0 - cam.L(0.42)), (x0f + fw, y0 - cam.L(0.42)),
                    (x0f + fw, y0 - cam.L(0.16)), (x0f, y0 - cam.L(0.16))],
                   fill=(58, 12, 18, 120))
        df.arc((x0f - fw * 0.1, y0 - cam.L(0.30), x0f + fw * 1.1, y0 - cam.L(0.10)),
               0, 180, fill=(74, 18, 24, 150), width=max(2, int(cam.L(0.03))))
    shade = shade.filter(ImageFilter.GaussianBlur(cam.L(0.03)))
    base.paste(shade, (0, 0), shade)
    d = ImageDraw.Draw(base)
    # световой кант под мезонином + сама доска
    grad = vgrad([(0.0, hx("120A0C")), (0.25, hx("3A1218")), (0.55, hx("4A161C")),
                  (0.82, hx("2A0F12")), (1.0, hx("6E3A24"))], w=WW, h=int(band))
    base.paste(grad, (0, int(y0)))
    d = ImageDraw.Draw(base)
    d.line((0, y0, WW, y0), fill=hx("C08A4A"), width=max(1, int(cam.L(0.012))))
    d.line((0, y0 + band * 0.42, WW, y0 + band * 0.42), fill=hx("8C5A34"),
           width=max(1, int(cam.L(0.008))))
    d.line((0, y0 + band, WW, y0 + band), fill=hx("0D0708"),
           width=max(1, int(cam.L(0.016))))
    # латунные болты в ряд
    k = 0
    while k * cam.L(0.66) < WW:
        bx = k * cam.L(0.66) + cam.L(0.33)
        by = y0 + band * 0.40
        d.ellipse((bx - cam.L(0.024), by - cam.L(0.024), bx + cam.L(0.024),
                   by + cam.L(0.024)), fill=hx("8C6A2C"), outline=hx("2E2008"))
        d.ellipse((bx - cam.L(0.015), by - cam.L(0.017), bx - cam.L(0.002),
                   by - cam.L(0.003)), fill=hx("E8CE90"))
        k += 1
    # верхний срез галереи (тонкая тёплая полоса)
    d.line((0, y0 - cam.L(0.055), WW, y0 - cam.L(0.055)), fill=hx("3A2A20"),
           width=max(1, int(cam.L(0.05))))
    d.line((0, y0 - cam.L(0.075), WW, y0 - cam.L(0.075)), fill=hx("1A1216"),
           width=max(1, int(cam.L(0.02))))
    # редкие болты-заклёпки на верхней полосе
    k = 0
    while k * cam.L(1.3) < WW:
        bx = k * cam.L(1.3) + cam.L(0.5)
        d.ellipse((bx - cam.L(0.012), y0 - cam.L(0.12), bx + cam.L(0.012),
                   y0 - cam.L(0.095)), fill=hx("6A5228"))
        k += 1


def draw_niche_wall(base, cam):
    """стена ниши: пыльно-винные обои с дамаском, дубовый панельный низ, карниз,
    пилястры по краям, глубокие тени под мезонином."""
    X0, X1 = cam.X(7.4), cam.X(19.4)
    YT, YF = cam.Y(8.0), cam.Y(2.0)
    nw, nh = int(X1 - X0), int(YF - YT)
    wall = Image.new("RGB", (nw, nh), hx("2A1218"))
    base.paste(wall, (int(X0), int(YT)))

    # основной вертикальный градиент ниши: темнее вверху/по краям, теплее в центре
    g = np.zeros((nh, nw, 3), np.float32)
    yy = np.linspace(0, 1, nh, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, nw, dtype=np.float32)[None, :]
    top = np.array([26, 13, 15], np.float32)
    mid = np.array([78, 36, 36], np.float32)
    bot = np.array([54, 26, 26], np.float32)
    t = np.clip((yy - 0.05) / 0.55, 0, 1)[:, :, None]
    base_col = top + (mid - top) * t
    t2 = np.clip((yy - 0.55) / 0.45, 0, 1)[:, :, None]
    base_col = base_col + (bot - mid) * t2
    # теплое пятно в центре (от ламп)
    cx = 0.52
    lens = np.exp(-(((xx - cx) / 0.36) ** 2 + ((yy - 0.36) / 0.42) ** 2))[:, :, None]
    base_col = base_col + lens * np.array([34, 20, 8], np.float32)
    # затемнить края
    edge = (np.abs(xx - 0.5) * 2.0) ** 2.2
    base_col = base_col * (1.0 - 0.33 * edge)[:, :, None]
    g = base_col
    base.paste(Image.fromarray(np.clip(g, 0, 255).astype(np.uint8), "RGB"), (int(X0), int(YT)))
    d = ImageDraw.Draw(base)

    # фактура: мягкая живопись фойе (painted_foyer, сильно размытая) + фрактальный шум
    tex = asset("env/painted_foyer.png").convert("L")
    tex = tex.resize((nw, nh), Image.LANCZOS).filter(
        ImageFilter.GaussianBlur(max(6, cam.L(0.14))))
    tg = np.asarray(tex, np.float32) / 255.0
    fb = np.asarray(noise_L(nw, nh, 34, 4, seed=3), np.float32) / 255.0
    mod = 0.86 + 0.22 * tg + 0.14 * (fb - 0.5)
    reg = np.asarray(base.convert("RGB").crop(
        (int(X0), int(YT), int(X0) + nw, int(YT) + nh)), np.float32) * mod[:, :, None]
    base.paste(Image.fromarray(np.clip(reg, 0, 255).astype(np.uint8), "RGB"),
               (int(X0), int(YT)))
    d = ImageDraw.Draw(base)

    # обои: вертикальные полосы-шпалеры с ромбовидным дамаском
    stripe = cam.L(1.15)
    xs = X0
    k = 0
    while xs < X1:
        d.line((xs, YT, xs, YF), fill=hx("241016"), width=max(1, int(cam.L(0.006))))
        d.line((xs + cam.L(0.010), YT, xs + cam.L(0.010), YF), fill=hx("52242A"),
               width=1)
        xs += stripe
        k += 1
    yb = YT + cam.L(0.30)
    row = 0
    while yb < YF - cam.L(0.5):
        xb = X0 + (stripe * 0.5 if row % 2 else 0.0)
        while xb < X1:
            rr = cam.L(0.052)
            d.polygon([(xb, yb - rr * 1.7), (xb + rr, yb), (xb, yb + rr * 1.7),
                       (xb - rr, yb)], outline=hx("4E2029"))
            d.ellipse((xb - rr * 0.26, yb - rr * 0.26, xb + rr * 0.26,
                       yb + rr * 0.26), fill=hx("5A2830"))
            xb += stripe
        yb += cam.L(0.62)
        row += 1

    # потёртости, подтёки, сажа
    rng = random.Random(9)
    for i in range(26):
        bx = X0 + rng.uniform(0, nw)
        by = YT + rng.uniform(0, nh * 0.62)
        w = cam.L(rng.uniform(0.25, 1.3))
        h = cam.L(rng.uniform(0.10, 0.55))
        stain = Image.new("RGBA", (int(w * 2), int(h * 2)), (0, 0, 0, 0))
        ds = ImageDraw.Draw(stain)
        ds.ellipse((0, 0, w * 2, h * 2), fill=(10, 6, 8, rng.randint(18, 48)))
        stain = stain.filter(ImageFilter.GaussianBlur(cam.L(0.10)))
        base.paste(stain, (int(bx - w), int(by - h)), stain)
    d = ImageDraw.Draw(base)

    # нижняя дубовая панель (высотой до y=2.95) — видна по краям стойки
    wtop = cam.Y(2.98)
    wbot = cam.Y(2.0)
    d.rectangle((X0, wtop, X1, wbot), fill=hx("1E110C"))
    xw = X0 + cam.L(0.15)
    while xw < X1 - cam.L(0.2):
        pw = cam.L(1.55)
        bevel(base, (xw, wtop + cam.L(0.055), xw + pw, wbot - cam.L(0.05)),
              hx("2C1A12"), hx("5A3A26"), hx("0F0806"), r=int(cam.L(0.008)),
              light=max(1, int(cam.L(0.012))), dark=max(1, int(cam.L(0.012))))
        d = ImageDraw.Draw(base)
        d.rectangle((xw + cam.L(0.10), wtop + cam.L(0.13), xw + pw - cam.L(0.10),
                     wbot - cam.L(0.13)), outline=hx("150C08"),
                    width=max(1, int(cam.L(0.008))))
        d.line((xw + cam.L(0.10), wtop + cam.L(0.13), xw + pw - cam.L(0.10),
                wtop + cam.L(0.13)), fill=hx("4A2E1C"), width=1)
        xw += pw + cam.L(0.14)
    # латунный кант над панелью (dado rail)
    d.rectangle((X0, wtop - cam.L(0.035), X1, wtop + cam.L(0.035)), fill=hx("3A2414"))
    d.line((X0, wtop - cam.L(0.035), X1, wtop - cam.L(0.035)), fill=hx("B08A3E"),
           width=max(1, int(cam.L(0.010))))
    d.line((X0, wtop + cam.L(0.035), X1, wtop + cam.L(0.035)), fill=hx("160C07"),
           width=max(1, int(cam.L(0.010))))

    # карниз под мезонином
    ctop, cbot = cam.Y(7.90), cam.Y(7.62)
    d.rectangle((X0, ctop, X1, cbot), fill=hx("221209"))
    d.rectangle((X0, cbot, X1, cbot + cam.L(0.05)), fill=hx("2E1A10"))
    d.line((X0, ctop, X1, ctop), fill=hx("8A6A3E"), width=max(1, int(cam.L(0.012))))
    d.line((X0, ctop + cam.L(0.075), X1, ctop + cam.L(0.075)), fill=hx("5A4020"),
           width=max(1, int(cam.L(0.014))))
    d.line((X0, cbot + cam.L(0.05), X1, cbot + cam.L(0.05)), fill=hx("0C0607"),
           width=max(1, int(cam.L(0.016))))
    xk = X0
    while xk < X1:
        d.polygon([(xk, cbot), (xk + cam.L(0.055), cbot),
                   (xk + cam.L(0.055), cbot + cam.L(0.05)), (xk, cbot + cam.L(0.05))],
                  fill=hx("3A2414"))
        xk += cam.L(0.13)

    # (пилястры и мезонинную тень рисуем отдельно поверх, см. draw_pilasters)


def draw_pilasters(base, cam):
    """пилястры, обрамляющие нишу (поверх стены, не фейдятся)."""
    d = ImageDraw.Draw(base)
    for (px0, px1) in ((7.70, 8.06), (18.84, 19.20)):
        PX0, PX1 = cam.X(px0), cam.X(px1)
        ptop, pbot = cam.Y(7.60), cam.Y(2.0)
        base.paste(vgrad([(0.0, hx("1A0E0B")), (0.35, hx("3A2018")),
                          (0.75, hx("2E1812")), (1.0, hx("150B09"))],
                         w=int(PX1 - PX0), h=int(pbot - ptop)), (int(PX0), int(ptop)))
        d = ImageDraw.Draw(base)
        d.rectangle((PX0, ptop, PX1, pbot), outline=hx("0C0706"),
                    width=max(1, int(cam.L(0.012))))
        for kk in range(3):
            fx = PX0 + (PX1 - PX0) * (0.25 + 0.25 * kk)
            d.line((fx, ptop + cam.L(0.18), fx, pbot - cam.L(0.28)),
                   fill=hx("120A07"), width=max(1, int(cam.L(0.016))))
            d.line((fx + cam.L(0.020), ptop + cam.L(0.18), fx + cam.L(0.020),
                    pbot - cam.L(0.28)), fill=hx("543724"), width=1)
        d.rectangle((PX0 - cam.L(0.02), ptop, PX1 + cam.L(0.02), ptop + cam.L(0.16)),
                    fill=hx("3A2414"))
        d.line((PX0 - cam.L(0.02), ptop + cam.L(0.01), PX1 + cam.L(0.02),
                ptop + cam.L(0.01)), fill=hx("A87E3C"), width=max(1, int(cam.L(0.012))))
        d.rectangle((PX0 - cam.L(0.02), pbot - cam.L(0.20), PX1 + cam.L(0.02), pbot),
                    fill=hx("25150E"))
        d.line((PX0 - cam.L(0.02), pbot - cam.L(0.20), PX1 + cam.L(0.02),
                pbot - cam.L(0.20)), fill=hx("8C6A3A"), width=max(1, int(cam.L(0.012))))
        d.line((PX0 + cam.L(0.012), ptop + cam.L(0.2), PX0 + cam.L(0.012),
                pbot - cam.L(0.3)), fill=hx("6A4426"), width=max(1, int(cam.L(0.012))))


def draw_wardrobe(base, cam):
    spr = asset("env/wardrobe.png")
    cast_shadow(base, spr, cam, 8.45, 2.0, dx=cam.L(0.05), dy=-cam.L(0.01),
                blur_r=cam.L(0.05), opacity=0.75, color=INK, h_units=1.55)
    paste_units(base, spr, cam, 8.45, 2.00, h_units=1.55,
                mul=(0.46, 0.37, 0.37), add=(5, 2, 3))
    d = ImageDraw.Draw(base)
    # блик лампы по левой кромке шкафа
    x0 = cam.X(8.45) - cam.L(0.93) / 2
    d.line((x0 + 2, cam.Y(3.50), x0 + 2, cam.Y(2.08)), fill=hx("8A5A38"),
           width=max(1, int(cam.L(0.012))))
    # шляпные коробки на шкафу (2 шт со сдвигом, с крышками)
    for dxx, wy0, hh, ww in [(-0.10, 3.55, 0.23, 0.42), (0.13, 3.55 + 0.23, 0.18, 0.32)]:
        bw = cam.L(ww)
        bx0 = cam.X(8.45 + dxx) - bw / 2
        by_top = cam.Y(wy0 + hh)
        by_bot = cam.Y(wy0)
        base.paste(vgrad([(0.0, hx("4A3A2E")), (0.5, hx("36281E")),
                          (1.0, hx("1C130E"))], w=int(bw), h=int(by_bot - by_top)),
                   (int(bx0), int(by_top)))
        d = ImageDraw.Draw(base)
        d.rectangle((bx0, by_top, bx0 + bw, by_bot), outline=hx("100A07"), width=1)
        d.line((bx0 + 2, by_top + 2, bx0 + bw - 2, by_top + 2), fill=hx("7A6250"), width=1)
        d.rectangle((bx0 + bw * 0.42, by_top + 2, bx0 + bw * 0.58, by_bot),
                    fill=hx("57412F"))
        # крышка
        d.ellipse((bx0 - cam.L(0.012), by_top - cam.L(0.055), bx0 + bw + cam.L(0.012),
                   by_top + cam.L(0.022)), fill=hx("3A2C22"), outline=hx("100A07"))
        d.arc((bx0 - cam.L(0.010), by_top - cam.L(0.052), bx0 + bw + cam.L(0.010),
               by_top + cam.L(0.018)), 185, 330, fill=hx("8A7060"),
              width=max(1, int(cam.L(0.010))))
        # крышка-кружок сверху
        d.ellipse((cam.X(8.45 + dxx) - cam.L(0.075), by_top - cam.L(0.075),
                   cam.X(8.45 + dxx) + cam.L(0.075), by_top - cam.L(0.035)),
                  fill=hx("2C211A"), outline=hx("0E0906"))
    # чемоданы на полу слева от шкафа
    for k, (dxx, ww, hh) in enumerate([(-0.78, 0.52, 0.30), (-0.76, 0.46, 0.24)]):
        bx = cam.X(8.45 + dxx)
        by = cam.Y(2.0) - cam.L(hh * (k + 1)) - cam.L(0.02)
        bw = cam.L(ww)
        bh = cam.L(hh)
        bevel(base, (bx - bw / 2, by, bx + bw / 2, by + bh), hx("261A16"),
              hx("5A4030"), hx("0E0806"), r=int(cam.L(0.015)),
              light=1, dark=max(1, int(cam.L(0.008))))
        d = ImageDraw.Draw(base)
        d.line((bx - bw / 2 + cam.L(0.03), by + bh * 0.45, bx + bw / 2 - cam.L(0.03),
                by + bh * 0.45), fill=hx("8C6A2C"), width=1)
        d.rectangle((bx - cam.L(0.03), by + bh * 0.40, bx + cam.L(0.03), by + bh * 0.52),
                    fill=hx("8C6A2C"))


def draw_key_rack(base, cam, x0, y0, x1, y1):
    X0, Y0 = cam.X(x0), cam.Y(y1)
    X1, Y1 = cam.X(x1), cam.Y(y0)
    bevel(base, (X0, Y0, X1, Y1), hx("2C1A12"), hx("6E4A32"), hx("120A07"),
          r=int(cam.L(0.012)), light=max(1, int(cam.L(0.012))),
          dark=max(1, int(cam.L(0.012))))
    d = ImageDraw.Draw(base)
    d.rectangle((X0, Y0, X1, Y1), outline=hx("8A6A3E"), width=max(1, int(cam.L(0.008))))
    d.rectangle((X0 - cam.L(0.02), Y0 - cam.L(0.04), X1 + cam.L(0.02), Y0),
                fill=hx("38230F"), outline=hx("140B06"))
    d.line((X0, Y0 + cam.L(0.012), X1, Y0 + cam.L(0.012)), fill=hx("A07C48"),
           width=max(1, int(cam.L(0.008))))
    for r in range(3):
        for c in range(3):
            hx_ = X0 + (X1 - X0) * (0.22 + 0.28 * c)
            hy_ = Y0 + (Y1 - Y0) * (0.30 + 0.24 * r)
            d.ellipse((hx_ - cam.L(0.014), hy_ - cam.L(0.014), hx_ + cam.L(0.014),
                       hy_ + cam.L(0.014)), fill=hx("C9A45C"), outline=hx("3A2A10"))
            d.arc((hx_ - cam.L(0.045), hy_ - cam.L(0.018), hx_ + cam.L(0.018),
                   hy_ + cam.L(0.07)), 300, 120, fill=hx("9C7A48"),
                  width=max(1, int(cam.L(0.007))))
            ky = hy_ + cam.L(0.035)
            d.ellipse((hx_ - cam.L(0.024), ky - cam.L(0.024), hx_ + cam.L(0.024),
                       ky + cam.L(0.024)), outline=hx("B9924E"),
                      width=max(1, int(cam.L(0.009))))
            d.line((hx_, ky + cam.L(0.024), hx_, ky + cam.L(0.12)),
                   fill=hx("B9924E"), width=max(1, int(cam.L(0.010))))
            d.line((hx_, ky + cam.L(0.09), hx_ + cam.L(0.028), ky + cam.L(0.09)),
                   fill=hx("B9924E"), width=max(1, int(cam.L(0.008))))
            d.line((hx_, ky + cam.L(0.12), hx_ + cam.L(0.020), ky + cam.L(0.12)),
                   fill=hx("B9924E"), width=max(1, int(cam.L(0.008))))


def draw_sconce(base, cam, wx, wy, candles=3, lit=1.0):
    """настенный подсвечник: латунная накладка на стене, изогнутые рожки, свечи, пламя."""
    cx, cy = cam.X(wx), cam.Y(wy)
    # мягкая тень на стене за подсвечником
    sh = Image.new("RGBA", (int(cam.L(1.6)), int(cam.L(1.5))), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    ds.ellipse((cam.L(0.25), cam.L(0.20), cam.L(1.35), cam.L(1.30)), fill=(0, 0, 0, 135))
    sh = sh.filter(ImageFilter.GaussianBlur(cam.L(0.08)))
    base.paste(sh, (int(cx - cam.L(0.8)), int(cy - cam.L(0.55))), sh)
    d = ImageDraw.Draw(base)

    # накладка на стене (латунь, вертикальная)
    bp_w = cam.L(0.115)
    bp_top = cy + cam.L(0.02)
    bp_bot = cy + cam.L(0.52)
    base.paste(vgrad([(0.0, hx("C9A45C")), (0.3, hx("8C6A2C")),
                      (0.85, hx("4A3816")), (1.0, hx("2A1E0C"))],
                     w=int(bp_w), h=int(bp_bot - bp_top)),
               (int(cx - bp_w / 2), int(bp_top)))
    d = ImageDraw.Draw(base)
    d.rounded_rectangle((cx - bp_w / 2, bp_top, cx + bp_w / 2, bp_bot),
                        radius=int(cam.L(0.02)), outline=hx("241806"),
                        width=max(1, int(cam.L(0.010))))
    d.ellipse((cx - cam.L(0.045), bp_bot - cam.L(0.02), cx + cam.L(0.045),
               bp_bot + cam.L(0.07)), fill=hx("8C6A2C"), outline=hx("241806"))
    d.line((cx - cam.L(0.028), bp_top + cam.L(0.03), cx - cam.L(0.028),
            bp_bot - cam.L(0.05)), fill=hx("EBD196"), width=1)

    # рожки (дуги от накладки к чашам)
    for k in range(candles):
        offs = (k - (candles - 1) / 2.0) * cam.L(0.20)
        ax0 = min(cx, cx + offs) - cam.L(0.02)
        ax1 = max(cx, cx + offs) + cam.L(0.02)
        d.arc((ax0, cy + cam.L(0.02), ax1, cy + cam.L(0.34)),
              180, 360, fill=hx("8C6A2C"), width=max(1, int(cam.L(0.014))))
        # чаша
        d.ellipse((cx + offs - cam.L(0.062), cy - cam.L(0.028),
                   cx + offs + cam.L(0.062), cy + cam.L(0.032)),
                  fill=hx("8C6A2C"), outline=hx("241806"))
        d.ellipse((cx + offs - cam.L(0.046), cy - cam.L(0.022),
                   cx + offs + cam.L(0.046), cy + cam.L(0.016)),
                  fill=hx("6E5424"))
        # свеча
        ch = cam.L(0.20 + 0.03 * (k % 2))
        d.rectangle((cx + offs - cam.L(0.026), cy - ch, cx + offs + cam.L(0.026), cy),
                    fill=hx("E9DCC0"))
        d.rectangle((cx + offs - cam.L(0.026), cy - ch, cx + offs - cam.L(0.012), cy),
                    fill=hx("FBF2DE"))
        d.rectangle((cx + offs + cam.L(0.012), cy - ch, cx + offs + cam.L(0.026), cy),
                    fill=hx("B4A184"))
        if k == 0 or lit > 0.9:
            fl = cam.L(0.078)
            d.ellipse((cx + offs - fl * 0.80, cy - ch - fl * 1.55,
                       cx + offs + fl * 0.80, cy - ch + fl * 0.40),
                      fill=hx("7A4A1A"))
            d.ellipse((cx + offs - fl * 0.42, cy - ch - fl * 1.15,
                       cx + offs + fl * 0.42, cy - ch + fl * 0.15),
                      fill=hx("FFD79A"))
            d.ellipse((cx + offs - fl * 0.17, cy - ch - fl * 0.88,
                       cx + offs + fl * 0.17, cy - ch + fl * 0.02),
                      fill=hx("FFF9EA"))
            d.arc((cx + offs - cam.L(0.055), cy - cam.L(0.024),
                   cx + offs + cam.L(0.055), cy + cam.L(0.030)), 190, 320,
                  fill=hx("E4C784"), width=max(1, int(cam.L(0.008))))
    # сажа над лампами
    soot = Image.new("RGBA", (int(cam.L(1.5)), int(cam.L(1.1))), (0, 0, 0, 0))
    dso = ImageDraw.Draw(soot)
    dso.ellipse((cam.L(0.15), cam.L(0.02), cam.L(1.35), cam.L(0.85)), fill=(6, 4, 5, 95))
    soot = soot.filter(ImageFilter.GaussianBlur(cam.L(0.14)))
    base.paste(soot, (int(cx - cam.L(0.75)), int(cy - cam.L(1.05))), soot)


def draw_gramophone(base, cam, cxw, cab_top, cab_bot):
    xw = 0.42
    X0, X1 = cam.X(cxw - xw), cam.X(cxw + xw)
    YT, YB = cam.Y(cab_top), cam.Y(cab_bot)
    ellipse_shadow(base, cam, cxw, 2.0, 0.62, 0.10, opacity=0.8, blur_r=0.07)
    d = ImageDraw.Draw(base)
    # корпус
    base.paste(vgrad([(0.0, hx("1B1419")), (0.45, hx("241A20")), (1.0, hx("0C080A"))],
                     w=int(X1 - X0), h=int(YB - YT)), (int(X0), int(YT)))
    d = ImageDraw.Draw(base)
    d.rectangle((X0, YT, X1, YT + cam.L(0.07)), fill=hx("2E2228"))
    d.line((X0, YT + cam.L(0.07), X1, YT + cam.L(0.07)), fill=hx("8C6A2C"),
           width=max(1, int(cam.L(0.010))))
    d.rectangle((X0, YB - cam.L(0.045), X1, YB), fill=hx("080607"))
    for k in range(2):
        mx = (X0 + X1) / 2 + (k - 0.5) * cam.L(0.36)
        d.rectangle((mx - cam.L(0.165), YT + cam.L(0.12), mx + cam.L(0.165),
                     YB - cam.L(0.115)), outline=hx("8C6A2C"),
                    width=max(1, int(cam.L(0.007))))
        d.ellipse((mx - cam.L(0.018), YT + cam.L(0.24), mx + cam.L(0.018),
                   YT + cam.L(0.275)), fill=hx("C9A45C"))
    d.rectangle((X0 + cam.L(0.12), YT + cam.L(0.095), X1 - cam.L(0.12),
                 YT + cam.L(0.135)), fill=hx("8C6A2C"))
    # стопка пластинок
    for k in range(3):
        rx = X0 + cam.L(0.14)
        ry = YT - cam.L(0.022) - k * cam.L(0.026)
        d.ellipse((rx - cam.L(0.13), ry - cam.L(0.026), rx + cam.L(0.13),
                   ry + cam.L(0.026)), fill=hx("100C10"), outline=hx("4A3A22"))
    # граммофон: корпус, тарелка
    bx = cam.X(cxw - 0.05)
    by = YT - cam.L(0.08)
    d.rectangle((bx - cam.L(0.26), by - cam.L(0.17), bx + cam.L(0.26), by),
                fill=hx("251811"), outline=hx("0C0705"))
    d.polygon([(bx - cam.L(0.26), by - cam.L(0.17)), (bx + cam.L(0.26), by - cam.L(0.17)),
               (bx + cam.L(0.20), by - cam.L(0.235)), (bx - cam.L(0.20), by - cam.L(0.235))],
              fill=hx("5A3A24"))
    d.ellipse((bx - cam.L(0.185), by - cam.L(0.275), bx + cam.L(0.185), by - cam.L(0.215)),
              fill=hx("141014"), outline=hx("8C6A2C"))
    d.ellipse((bx - cam.L(0.035), by - cam.L(0.265), bx + cam.L(0.035), by - cam.L(0.225)),
              fill=hx("2A2026"))
    d.ellipse((bx + cam.L(0.26), by - cam.L(0.13), bx + cam.L(0.35), by - cam.L(0.04)),
              fill=hx("8C6A2C"), outline=hx("2E2008"))
    # труба (патч, поворот)
    hs = int(cam.L(1.02))
    horn = Image.new("RGBA", (hs, hs), (0, 0, 0, 0))
    dh = ImageDraw.Draw(horn)
    S = hs
    mcy = S * 0.19
    # раструб
    dh.ellipse((S * 0.06, mcy - S * 0.135, S * 0.82, mcy + S * 0.135),
               fill=hx("1A110A"), outline=hx("8C6A2C"), width=max(1, int(cam.L(0.020))))
    dh.ellipse((S * 0.10, mcy - S * 0.108, S * 0.78, mcy + S * 0.108),
               fill=hx("0C0806"))
    dh.arc((S * 0.06, mcy - S * 0.135, S * 0.82, mcy + S * 0.135), 185, 320,
           fill=hx("E8C88A"), width=max(1, int(cam.L(0.022))))
    dh.arc((S * 0.07, mcy - S * 0.128, S * 0.81, mcy + S * 0.128), 200, 300,
           fill=hx("FFF0CE"), width=max(1, int(cam.L(0.008))))
    # конус
    dh.polygon([(S * 0.13, mcy + S * 0.095), (S * 0.75, mcy + S * 0.095),
                (S * 0.62, S * 0.78), (S * 0.52, S * 0.82)], fill=hx("7E5C28"))
    dh.polygon([(S * 0.16, mcy + S * 0.055), (S * 0.52, mcy + S * 0.10),
                (S * 0.55, S * 0.82), (S * 0.26, S * 0.52)], fill=hx("A87F3D"))
    dh.polygon([(S * 0.21, mcy + S * 0.015), (S * 0.40, mcy + S * 0.05),
                (S * 0.40, S * 0.68), (S * 0.30, S * 0.40)], fill=hx("C9A45C"))
    dh.line((S * 0.35, mcy + S * 0.14, S * 0.47, S * 0.70), fill=hx("6E4E22"),
            width=max(1, int(cam.L(0.010))))
    # горловина и колено
    dh.line((S * 0.53, S * 0.78, S * 0.57, S * 0.90), fill=hx("8C6A2C"),
            width=max(2, int(cam.L(0.035))))
    dh.ellipse((S * 0.46, S * 0.86, S * 0.68, S * 0.97), fill=hx("8C6A2C"),
               outline=hx("2E2008"))
    horn = horn.rotate(20, resample=Image.BICUBIC, expand=True)
    base.paste(horn, (int(bx - horn.width * 0.42), int(by - cam.L(0.30) - horn.height * 0.88)),
               horn)
    # блик на трубе
    d = ImageDraw.Draw(base)
    d.line((cam.X(cxw + 0.06), cam.Y(4.42), cam.X(cxw - 0.12), cam.Y(4.86)),
           fill=(255, 236, 190, 80), width=max(1, int(cam.L(0.014))))


def draw_wall_masks(base, cam, spots):
    names = ["heads/head_judge.png", "heads/head_doll.png",
             "heads/head_usher.png", "heads/head_porter.png"]
    for i, (wx, wy, hgt) in enumerate(spots):
        spr = asset(names[i % len(names)])
        k = cam.L(hgt) / spr.height
        wpx = spr.width * k
        hpx = spr.height * k
        x = cam.X(wx) - wpx / 2
        y = cam.Y(wy) - hpx
        d = ImageDraw.Draw(base)
        pad = cam.L(0.042)
        # тень плашки на стене
        sh = Image.new("RGBA", (WW, HH), (0, 0, 0, 0))
        ds = ImageDraw.Draw(sh)
        ds.rounded_rectangle((x - pad + cam.L(0.03), y - pad + cam.L(0.03),
                              x + wpx + pad + cam.L(0.05), y + hpx + pad + cam.L(0.05)),
                             radius=int(cam.L(0.02)), fill=(4, 3, 5, 120))
        sh = sh.filter(ImageFilter.GaussianBlur(cam.L(0.035)))
        base.paste(sh, (0, 0), sh)
        d = ImageDraw.Draw(base)
        bevel(base, (x - pad, y - pad, x + wpx + pad, y + hpx + pad),
              hx("22140F"), hx("6A4A33"), hx("100806"), r=int(cam.L(0.018)),
              light=1, dark=max(1, int(cam.L(0.009))))
        d = ImageDraw.Draw(base)
        d.ellipse((cam.X(wx) - cam.L(0.012), y - pad - cam.L(0.045),
                   cam.X(wx) + cam.L(0.012), y - pad - cam.L(0.021)),
                  fill=hx("8C6A2C"), outline=hx("2A1E08"))
        d.line((cam.X(wx), y - pad - cam.L(0.021), cam.X(wx), y - pad),
               fill=hx("2E2414"), width=1)
        wpi, hpi = int(wpx), int(hpx)
        paste_rgba(base, spr.resize((wpi, hpi), Image.LANCZOS), x, y, alpha=0.97)
        # тёплый блик на маске
        hl = Image.new("RGBA", (wpi, hpi), (255, 225, 180, 0))
        hm = radial_L(wpi * 0.28, hpi * 0.18, wpi * 0.75, w=wpi, h=hpi)
        hl.putalpha(hm.point(lambda v: int(v * 0.16)))
        base.paste(hl, (int(x), int(y)), hl)


def draw_shelves(base, cam):
    """две витринные полки с трофеями: дуб, латунь, пустые латунные плашки, пыль."""
    for side in ("L", "R"):
        if side == "L":
            x0, x1 = 8.95, 10.95
            items = [("trophies/trophy_box13.png", 9.36, 0.44, 0.44),
                     ("trophies/trophy_score.png", 10.22, 0.38, 0.62)]
        else:
            x0, x1 = 16.05, 18.15
            items = [("trophies/trophy_ticket.png", 16.50, 0.36, 0.62),
                     ("trophies/trophy_candle.png", 17.55, 0.50, 0.40)]
        X0, X1 = cam.X(x0), cam.X(x1)
        Y0, Y1 = cam.YB(4.15, 3.93)
        bw = X1 - X0
        bh = Y1 - Y0

        # тень полки на стене
        sh = Image.new("RGBA", (WW, HH), (0, 0, 0, 0))
        ds = ImageDraw.Draw(sh)
        ds.rectangle((X0 + cam.L(0.03), Y1, X1 + cam.L(0.05), Y1 + cam.L(0.24)),
                     fill=(0, 0, 0, 125))
        sh = sh.filter(ImageFilter.GaussianBlur(cam.L(0.05)))
        base.paste(sh, (0, 0), sh)

        # кронштейны
        d = ImageDraw.Draw(base)
        for bx in (X0 + cam.L(0.14), X1 - cam.L(0.26)):
            d.polygon([(bx, Y1), (bx + cam.L(0.22), Y1), (bx + cam.L(0.05), Y1 + cam.L(0.26))],
                      fill=hx("1E1109"))
            d.line((bx, Y1, bx + cam.L(0.05), Y1 + cam.L(0.26)), fill=hx("6E4A2A"),
                   width=max(1, int(cam.L(0.010))))
            d.line((bx + cam.L(0.05), Y1 + cam.L(0.26), bx + cam.L(0.22), Y1),
                   fill=hx("3A2414"), width=max(1, int(cam.L(0.008))))

        # доска полки
        base.paste(vgrad([(0.0, hx("6E4A2E")), (0.35, hx("4A2E1A")),
                          (1.0, hx("2A1810"))], w=int(bw), h=int(bh)),
                   (int(X0), int(Y0)))
        d = ImageDraw.Draw(base)
        d.line((X0, Y0, X1, Y0), fill=hx("9C7444"), width=max(1, int(cam.L(0.010))))
        d.line((X0, Y0 + bh * 0.30, X1, Y0 + bh * 0.30), fill=hx("6E4A2E"), width=1)
        d.line((X0, Y1, X1, Y1), fill=hx("0C0705"), width=max(1, int(cam.L(0.010))))
        # латунная кромка спереди
        d.line((X0 + cam.L(0.02), Y0 + cam.L(0.035), X1 - cam.L(0.02),
                Y0 + cam.L(0.035)), fill=hx("B08A3E"), width=max(1, int(cam.L(0.010))))
        # носилки/выступы по краям доски
        d.rectangle((X0 - cam.L(0.02), Y0 - cam.L(0.012), X0 + cam.L(0.10), Y1),
                    fill=hx("2E1B12"))
        d.rectangle((X1 - cam.L(0.10), Y0 - cam.L(0.012), X1 + cam.L(0.02), Y1),
                    fill=hx("2E1B12"))
        d.line((X0 - cam.L(0.02), Y0 - cam.L(0.012), X0 + cam.L(0.10), Y0 - cam.L(0.012)),
               fill=hx("8C6A3C"), width=1)
        d.line((X1 - cam.L(0.10), Y0 - cam.L(0.012), X1 + cam.L(0.02), Y0 - cam.L(0.012)),
               fill=hx("8C6A3C"), width=1)

        # трофеи
        for rel, wx, hgt, wid in items:
            spr = asset(rel)
            cast_shadow(base, spr, cam, wx, 4.155, dx=cam.L(0.025), dy=cam.L(0.015),
                        blur_r=cam.L(0.025), opacity=0.6, color=INK, h_units=hgt)
            paste_units(base, spr, cam, wx, 4.155, h_units=hgt,
                        mul=(1.10, 1.00, 0.90), add=(10, 5, 0))
            # тёплый блик на металле
            by = cam.Y(4.155) - cam.L(hgt) * 0.62
            d = ImageDraw.Draw(base, "RGBA")
            d.ellipse((cam.X(wx) - cam.L(0.026), by - cam.L(0.026),
                       cam.X(wx) + cam.L(0.026), by + cam.L(0.026)),
                      fill=(255, 234, 182, 90))
            # тень-контакт на полке
            d.ellipse((cam.X(wx) - cam.L(wid) * 0.45, Y0 - cam.L(0.012),
                       cam.X(wx) + cam.L(wid) * 0.42, Y0 + cam.L(0.030)),
                      fill=(0, 0, 0, 120))
            # латунная плашка под трофеем (пустая, TMP на интеграции)
            pw = cam.L(wid) * 0.62
            py = Y1 + cam.L(0.035)
            ph = cam.L(0.085)
            m = Image.new("L", (int(pw), int(ph)), 0)
            ImageDraw.Draw(m).rounded_rectangle((0, 0, pw - 1, ph - 1),
                                                radius=max(1, int(ph * 0.3)), fill=255)
            base.paste(vgrad([(0.0, hx("C9A45C")), (0.5, hx("8A6A2C")),
                              (1.0, hx("5E4520"))], w=int(pw), h=int(ph)),
                       (int(cam.X(wx) - pw / 2), int(py)), m)
            d = ImageDraw.Draw(base)
            d.line((cam.X(wx) - pw / 2 + ph * 0.4, py + 1,
                    cam.X(wx) + pw / 2 - ph * 0.4, py + 1), fill=hx("EBD196"), width=1)

        # пыль на полке
        dust = Image.new("RGBA", (int(bw), int(cam.L(0.14))), (0, 0, 0, 0))
        dd = ImageDraw.Draw(dust)
        for k in range(80):
            px = random.uniform(2, dust.width - 2)
            py = random.uniform(0, dust.height)
            dd.point((px, py), fill=(206, 190, 164, 38))
        dust = dust.filter(ImageFilter.GaussianBlur(1))
        base.paste(dust, (int(X0), int(Y0 - dust.height)), dust)


# ---------------------------------------------------------------- стойка
def build_desk_layer(cam):
    """Стойка регистрации (передний слой, RGBA full canvas): тёмный дуб, латунь,
    звонок на подносе, Книга зала на пюпитре, касса, счёты, свеча, кот."""
    layer = Image.new("RGBA", (WW, HH), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x_l, x_r = 9.8, 17.0
    top, bot = 3.30, 2.0
    X0, X1 = cam.X(x_l), cam.X(x_r)
    YT, YB = cam.Y(top), cam.Y(bot)
    wpx = X1 - X0
    stile = cam.L(0.29)
    slab = cam.L(0.205)
    nosing = cam.L(0.034)
    plinth = cam.L(0.155)
    frieze = cam.L(0.255)

    # контактная тень на полу
    ellipse_shadow(layer, cam, 13.4, 2.0, 3.7, 0.135, opacity=0.72, blur_r=0.075)
    d = ImageDraw.Draw(layer)

    # --- корпус
    d.rectangle((X0, YT, X1, YB), fill=hx("1A100C"))
    body_top = YT + slab + nosing
    body_bot = YB - plinth
    frieze_bot = body_top + frieze

    # --- фриз с ящиками (под столешницей)
    bevel(layer, (X0 + stile, body_top, X1 - stile, frieze_bot), hx("2C1A11"),
          hx("6E4C33"), hx("0C0705"), r=int(cam.L(0.006)),
          light=max(1, int(cam.L(0.010))), dark=max(1, int(cam.L(0.012))))
    d = ImageDraw.Draw(layer)
    for cx_draw in (11.30, 15.70):
        dw = cam.L(1.34)
        dx0 = cam.X(cx_draw) - dw / 2
        dx1 = dx0 + dw
        dy0 = body_top + cam.L(0.035)
        dy1 = frieze_bot - cam.L(0.035)
        bevel(layer, (dx0, dy0, dx1, dy1), hx("3A2416"), hx("7A5636"), hx("140C06"),
              r=int(cam.L(0.004)), light=1, dark=1)
        d = ImageDraw.Draw(layer)
        d.rectangle((dx0, dy0, dx1, dy1), outline=hx("0E0806"), width=1)
        # латунная ручка
        hx_ = (dx0 + dx1) / 2
        hy_ = dy0 + (dy1 - dy0) * 0.55
        d.line((hx_ - cam.L(0.19), hy_, hx_ + cam.L(0.19), hy_), fill=hx("7E5C24"),
               width=max(2, int(cam.L(0.028))))
        d.line((hx_ - cam.L(0.19), hy_ - cam.L(0.008), hx_ + cam.L(0.19),
                hy_ - cam.L(0.008)), fill=hx("EBD196"), width=max(1, int(cam.L(0.010))))
        for mx_ in (hx_ - cam.L(0.19), hx_ + cam.L(0.19)):
            d.ellipse((mx_ - cam.L(0.030), hy_ - cam.L(0.030), mx_ + cam.L(0.030),
                       hy_ + cam.L(0.030)), fill=hx("8C6A2C"), outline=hx("2A1D08"))
        # замочная скважина
        d.ellipse((hx_ - cam.L(0.020), hy_ + cam.L(0.045), hx_ + cam.L(0.020),
                   hy_ + cam.L(0.085)), fill=hx("0A0705"))
        d.rectangle((hx_ - cam.L(0.008), hy_ + cam.L(0.075), hx_ + cam.L(0.008),
                     hy_ + cam.L(0.115)), fill=hx("0A0705"))
    # центральный резной картуш фриза (латунный ромб)
    ccx = cam.X(13.5)
    ccy = (body_top + frieze_bot) / 2
    rw, rh = cam.L(0.30), (frieze_bot - body_top) * 0.30
    d.polygon([(ccx, ccy - rh), (ccx + rw, ccy), (ccx, ccy + rh), (ccx - rw, ccy)],
              fill=hx("3E2614"), outline=hx("8C6A2C"))
    d.polygon([(ccx, ccy - rh * 0.55), (ccx + rw * 0.55, ccy), (ccx, ccy + rh * 0.55),
               (ccx - rw * 0.55, ccy)], fill=hx("523420"), outline=hx("B08A3E"))
    d.ellipse((ccx - cam.L(0.035), ccy - cam.L(0.035), ccx + cam.L(0.035),
               ccy + cam.L(0.035)), fill=hx("C9A45C"))

    # --- 4 филёнки-двери
    body_x0, body_x1 = X0 + stile, X1 - stile
    n_pan = 4
    gap = cam.L(0.105)
    pw = (body_x1 - body_x0 - gap * (n_pan - 1)) / n_pan
    for i in range(n_pan):
        px0 = body_x0 + i * (pw + gap)
        px1 = px0 + pw
        bevel(layer, (px0, frieze_bot + cam.L(0.045), px1, body_bot - cam.L(0.045)),
              hx("2E1B13"), hx("6E4C33"), hx("0C0705"), r=int(cam.L(0.010)),
              light=max(1, int(cam.L(0.014))), dark=max(1, int(cam.L(0.016))))
        ix0, ix1 = px0 + cam.L(0.075), px1 - cam.L(0.075)
        iy0, iy1 = frieze_bot + cam.L(0.135), body_bot - cam.L(0.135)
        layer.paste(vgrad([(0.0, hx("43131C")), (0.42, hx("521824")),
                           (1.0, hx("2C0B12"))], w=int(ix1 - ix0),
                          h=int(iy1 - iy0)), (int(ix0), int(iy0)))
        d = ImageDraw.Draw(layer)
        d.rectangle((ix0, iy0, ix1, iy1), outline=hx("100A08"),
                    width=max(1, int(cam.L(0.010))))
        d.line((ix0 + 1, iy0 + 1, ix1 - 1, iy0 + 1), fill=hx("7E4046"),
               width=max(1, int(cam.L(0.008))))
        d.line((ix0 + 1, iy1 - 1, ix1 - 1, iy1 - 1), fill=hx("160A0A"),
               width=max(1, int(cam.L(0.008))))
        # ромб-картуш с латунью
        mx, my = (ix0 + ix1) / 2, (iy0 + iy1) / 2
        rw, rh = (ix1 - ix0) * 0.20, (iy1 - iy0) * 0.25
        d.polygon([(mx, my - rh), (mx + rw, my), (mx, my + rh), (mx - rw, my)],
                  fill=hx("43141C"), outline=hx("8C6A2C"))
        d.polygon([(mx, my - rh * 0.58), (mx + rw * 0.58, my), (mx, my + rh * 0.58),
                   (mx - rw * 0.58, my)], fill=hx("531A25"), outline=hx("6E5424"))
        d.line((mx - rw * 0.55, my - rh * 0.45, mx + rw * 0.55, my + rh * 0.45),
               fill=hx("8A6430"), width=1)
        d.line((mx - rw * 0.55, my + rh * 0.45, mx + rw * 0.55, my - rh * 0.45),
               fill=hx("2A0E12"), width=1)
        d.line((ix0 + cam.L(0.03), iy0 + cam.L(0.03), ix1 - cam.L(0.03),
                iy0 + cam.L(0.03)), fill=hx("8A5A46"), width=1)
        # латунная планка с замочной скважиной (на 1-й и 4-й створке)
        if i in (0, 3):
            kx = mx
            ky = iy1 - cam.L(0.10)
            d.ellipse((kx - cam.L(0.045), ky - cam.L(0.045), kx + cam.L(0.045),
                       ky + cam.L(0.045)), fill=hx("8C6A2C"), outline=hx("2A1D08"))
            d.ellipse((kx - cam.L(0.014), ky - cam.L(0.020), kx + cam.L(0.014),
                       ky + cam.L(0.020)), fill=hx("0A0705"))

    # --- боковые стойки-пилястры
    for (sx0, sx1) in ((X0, X0 + stile), (X1 - stile, X1)):
        bevel(layer, (sx0, body_top, sx1, YB - plinth), hx("33200F"),
              hx("6E4C33"), hx("0C0705"), r=int(cam.L(0.008)),
              light=max(1, int(cam.L(0.012))), dark=max(1, int(cam.L(0.012))))
        d = ImageDraw.Draw(layer)
        for k in range(3):
            fx = sx0 + stile * (0.26 + 0.24 * k)
            d.line((fx, body_top + cam.L(0.05), fx, YB - plinth - cam.L(0.04)),
                   fill=hx("150B06"), width=max(1, int(cam.L(0.012))))
            d.line((fx + cam.L(0.014), body_top + cam.L(0.05), fx + cam.L(0.014),
                    YB - plinth - cam.L(0.04)), fill=hx("573A26"), width=1)
        # капитель
        d.rectangle((sx0 - cam.L(0.012), body_top - cam.L(0.014), sx1 + cam.L(0.012),
                     body_top + cam.L(0.024)), fill=hx("7E5C24"))
        d.line((sx0, body_top, sx1, body_top), fill=hx("D8B672"),
               width=max(1, int(cam.L(0.010))))
        d.line((sx0, body_top + cam.L(0.024), sx1, body_top + cam.L(0.024)),
               fill=hx("2A1D0C"), width=1)

    # --- цоколь + латунный поручень
    bevel(layer, (X0 + cam.L(0.02), YB - plinth, X1 - cam.L(0.02), YB), hx("120B08"),
          hx("3C2818"), hx("060303"), r=int(cam.L(0.006)),
          light=1, dark=max(1, int(cam.L(0.010))))
    rail_y = YB - cam.L(0.48)
    d = ImageDraw.Draw(layer)
    d.line((X0 + cam.L(0.22), rail_y, X1 - cam.L(0.22), rail_y), fill=hx("4E3B18"),
           width=max(2, int(cam.L(0.030))))
    d.line((X0 + cam.L(0.22), rail_y - cam.L(0.010), X1 - cam.L(0.22),
            rail_y - cam.L(0.010)), fill=hx("B08A3E"), width=max(1, int(cam.L(0.012))))
    for k in range(7):
        bx = X0 + cam.L(0.45) + k * (X1 - X0 - cam.L(0.9)) / 6.0
        d.ellipse((bx - cam.L(0.028), rail_y - cam.L(0.038), bx + cam.L(0.028),
                   rail_y + cam.L(0.038)), fill=hx("6E5222"), outline=hx("241806"))
        d.ellipse((bx - cam.L(0.014), rail_y - cam.L(0.026), bx - cam.L(0.002),
                   rail_y - cam.L(0.010)), fill=hx("B08A3E"))

    # --- столешница (толстый дубовый срез)
    layer.paste(vgrad([(0.0, hx("8A6240")), (0.16, hx("6E4A2E")),
                       (0.58, hx("40260F")), (1.0, hx("241608"))],
                      w=int(wpx), h=int(slab)), (int(X0), int(YT)))
    d = ImageDraw.Draw(layer)
    rng = random.Random(7)
    for k in range(int(wpx / 18)):
        gx = X0 + rng.uniform(0, wpx)
        gy0 = YT + slab * rng.uniform(0.10, 0.45)
        gy1 = YT + slab * rng.uniform(0.55, 0.95)
        d.line((gx, gy0, gx + rng.uniform(-8, 8), gy1),
               fill=hx("A07A52") if rng.random() < 0.30 else hx("1A0F07"), width=1)
    # верхняя светлая грань + тень под столешницей
    d.line((X0, YT + 1, X1, YT + 1), fill=hx("C79B5C"),
           width=max(1, int(cam.L(0.018))))
    d.line((X0, YT, X1, YT), fill=hx("5E4224"), width=max(1, int(cam.L(0.008))))
    # латунная кромка
    d.rectangle((X0, YT + slab, X1, YT + slab + nosing), fill=hx("5E4720"))
    d.line((X0, YT + slab + 1, X1, YT + slab + 1), fill=hx("E8C88A"),
           width=max(1, int(cam.L(0.012))))
    d.line((X0, YT + slab + nosing - 1, X1, YT + slab + nosing - 1),
           fill=hx("2E2208"), width=1)
    # тень от столешницы на фриз
    sh = Image.new("RGBA", (int(wpx), int(cam.L(0.22))), (0, 0, 0, 0))
    dsh = ImageDraw.Draw(sh)
    for i in range(sh.height):
        a = int(150 * (1 - i / sh.height) ** 1.6)
        dsh.rectangle((0, i, sh.width, i + 1), fill=(0, 0, 0, a))
    layer.paste(sh, (int(X0), int(body_top + cam.L(0.01))), sh)
    d = ImageDraw.Draw(layer)

    # --- фактура и потёртости
    for k in range(26):
        wx0 = X0 + rng.uniform(cam.L(0.1), wpx - cam.L(0.1))
        wy0 = body_top + rng.uniform(0, body_bot - body_top)
        ln = rng.uniform(cam.L(0.03), cam.L(0.16))
        d.line((wx0, wy0, wx0 + ln, wy0 + rng.uniform(-2, 2)),
               fill=(20, 12, 8, 120), width=1)
    for k in range(10):
        cx0 = X0 + rng.uniform(cam.L(0.2), wpx - cam.L(0.2))
        cy0 = body_top + rng.uniform(0, body_bot - body_top)
        r = cam.L(rng.uniform(0.012, 0.035))
        d.ellipse((cx0 - r, cy0 - r, cx0 + r, cy0 + r), fill=(74, 52, 34, 90))

    # ============ натюрморт на стойке ============
    # пюпитр + Книга зала
    lect_x = cam.X(10.72)
    d.polygon([(lect_x - cam.L(0.30), YT - cam.L(0.01)),
               (lect_x + cam.L(0.28), YT - cam.L(0.01)),
               (lect_x + cam.L(0.18), YT - cam.L(0.17)),
               (lect_x - cam.L(0.20), YT - cam.L(0.17))], fill=hx("22140E"))
    d.line((lect_x - cam.L(0.30), YT - cam.L(0.01), lect_x + cam.L(0.28), YT - cam.L(0.01)),
           fill=hx("8E6A3E"), width=max(1, int(cam.L(0.014))))
    book = asset("trophies/book_cover.png")
    paste_units(layer, book, cam, 10.72, 3.30, h_units=0.64,
                mul=(1.0, 0.93, 0.86), add=(5, 2, 0))
    # стопка бумаг + чернильница + перо
    for bx, by, ang in [(11.42, 3.315, -6), (11.60, 3.320, 7)]:
        sheet = Image.new("RGBA", (int(cam.L(0.36)), int(cam.L(0.24))), (0, 0, 0, 0))
        ds2 = ImageDraw.Draw(sheet)
        ds2.polygon([(2, 2), (sheet.width - 4, 5), (sheet.width - 6, sheet.height - 2),
                     (4, sheet.height - 4)], fill=hx("C9B58E"))
        for ln in range(3):
            yy = 10 + ln * 9
            ds2.line((8, yy, sheet.width - 12, yy + 1), fill=hx("463626"), width=1)
        sheet = sheet.rotate(ang, resample=Image.BICUBIC, expand=True)
        paste_rgba(layer, sheet, cam.X(bx) - sheet.width / 2,
                   cam.Y(3.30) - sheet.height)
    ix = cam.X(11.90)
    d = ImageDraw.Draw(layer)
    d.ellipse((ix - cam.L(0.085), YT - cam.L(0.115), ix + cam.L(0.085), YT - cam.L(0.005)),
              fill=hx("140F11"), outline=hx("8C6A2C"), width=max(1, int(cam.L(0.007))))
    d.ellipse((ix - cam.L(0.05), YT - cam.L(0.105), ix + cam.L(0.05), YT - cam.L(0.04)),
              fill=hx("060404"))
    d.line((ix + cam.L(0.04), YT - cam.L(0.09), ix + cam.L(0.20), YT - cam.L(0.36)),
           fill=hx("C9A45C"), width=max(1, int(cam.L(0.010))))
    d.line((ix + cam.L(0.20), YT - cam.L(0.36), ix + cam.L(0.26), YT - cam.L(0.30)),
           fill=hx("8C6A2C"), width=max(1, int(cam.L(0.008))))

    # звонок на лакированном подносе
    tray_x = cam.X(12.15)
    d.ellipse((tray_x - cam.L(0.34), YT - cam.L(0.055), tray_x + cam.L(0.34),
               YT + cam.L(0.015)), fill=hx("120D0A"), outline=hx("8C6A2C"),
              width=max(1, int(cam.L(0.008))))
    d.arc((tray_x - cam.L(0.32), YT - cam.L(0.048), tray_x + cam.L(0.32),
           YT + cam.L(0.010)), 185, 320, fill=hx("C9A45C"),
          width=max(1, int(cam.L(0.008))))
    bell = asset("weapons/boss_usher_bell.png")
    ellipse_shadow(layer, cam, 12.15, 3.29, 0.19, 0.030, opacity=0.7, blur_r=0.015)
    paste_units(layer, bell, cam, 12.15, 3.295, h_units=0.46,
                mul=(1.0, 0.94, 0.78), add=(6, 3, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse((cam.X(12.11) - cam.L(0.06), YT - cam.L(0.31), cam.X(12.11) - cam.L(0.02),
               YT - cam.L(0.22)), fill=(255, 242, 202, 130))

    # КАССА
    rx = cam.X(14.88)
    ry = YT
    rw = cam.L(0.82)
    rh = cam.L(0.52)
    ellipse_shadow(layer, cam, 14.88, 3.295, 0.44, 0.045, opacity=0.65, blur_r=0.018)
    d = ImageDraw.Draw(layer)
    d.rectangle((rx - rw / 2, ry - rh, rx + rw / 2, ry), fill=hx("4A3818"))
    d.rectangle((rx - rw / 2 + cam.L(0.028), ry - rh + cam.L(0.028),
                 rx + rw / 2 - cam.L(0.028), ry - cam.L(0.02)), fill=hx("2A1D0B"))
    d.rectangle((rx - rw / 2 + cam.L(0.028), ry - rh + cam.L(0.028),
                 rx + rw / 2 - cam.L(0.028), ry - cam.L(0.02)), outline=hx("0E0904"),
                width=1)
    for kr in range(3):
        for kc in range(4):
            kx = rx - rw / 2 + cam.L(0.115) + kc * cam.L(0.157)
            ky = ry - rh + cam.L(0.105) + kr * cam.L(0.105)
            d.ellipse((kx - cam.L(0.026), ky - cam.L(0.026), kx + cam.L(0.026),
                       ky + cam.L(0.026)), fill=hx("DCC48E"), outline=hx("241806"))
            d.ellipse((kx - cam.L(0.012), ky - cam.L(0.016), kx - cam.L(0.002),
                       ky - cam.L(0.006)), fill=hx("F6E8C2"))
    d.rectangle((rx - rw / 2 - cam.L(0.03), ry - rh - cam.L(0.115),
                 rx + rw / 2 + cam.L(0.03), ry - rh), fill=hx("8A6A2C"))
    d.rectangle((rx - rw / 2 + cam.L(0.06), ry - rh - cam.L(0.100),
                 rx + rw / 2 - cam.L(0.06), ry - rh - cam.L(0.022)),
                fill=hx("241A0E"), outline=hx("100A04"))
    d.line((rx - rw / 2 - cam.L(0.03), ry - rh - cam.L(0.115),
            rx + rw / 2 + cam.L(0.03), ry - rh - cam.L(0.115)),
           fill=hx("EBD196"), width=max(1, int(cam.L(0.012))))
    d.ellipse((rx + rw / 2 - cam.L(0.04), ry - rh - cam.L(0.03),
               rx + rw / 2 + cam.L(0.10), ry - rh + cam.L(0.11)),
              fill=hx("8C6A2C"), outline=hx("2A1D08"))
    d.line((rx + rw / 2 - cam.L(0.01), ry - rh + cam.L(0.02),
            rx + rw / 2 + cam.L(0.11), ry - rh + cam.L(0.13)),
           fill=hx("3A2A0E"), width=max(1, int(cam.L(0.012))))
    # отражения на латуни кассы
    d.line((rx - rw / 2 + cam.L(0.05), ry - rh - cam.L(0.108),
            rx - rw / 2 + cam.L(0.36), ry - rh - cam.L(0.108)),
           fill=(255, 240, 200, 90), width=max(1, int(cam.L(0.008))))

    # СВЕЧА (ref: trophies/trophy_candle.png)
    cand_x = 15.62
    paste_units(layer, asset("trophies/trophy_candle.png"), cam, cand_x, 3.30,
                h_units=0.58, mul=(1.05, 0.99, 0.90), add=(3, 2, 0))
    cxw = cam.X(cand_x)
    d = ImageDraw.Draw(layer)
    d.ellipse((cxw - cam.L(0.024), cam.Y(4.03), cxw + cam.L(0.024), cam.Y(3.89)),
              fill=hx("FFE7B4"))
    d.ellipse((cxw - cam.L(0.011), cam.Y(3.985), cxw + cam.L(0.011), cam.Y(3.92)),
              fill=hx("FFF9EC"))

    # СЧЁТЫ
    abx = cam.X(16.30)
    abw = cam.L(0.36)
    abh = cam.L(0.28)
    d.rectangle((abx - abw / 2, YT - abh, abx + abw / 2, YT), fill=hx("2E1B0D"),
                outline=hx("100A05"))
    for k in range(4):
        ry2 = YT - abh + cam.L(0.045) + k * cam.L(0.048)
        d.line((abx - abw / 2 + cam.L(0.02), ry2, abx + abw / 2 - cam.L(0.02), ry2),
               fill=hx("8A6A2C"), width=1)
        for b in range(5):
            bxp = abx - abw / 2 + cam.L(0.065) + b * cam.L(0.062)
            d.ellipse((bxp - cam.L(0.018), ry2 - cam.L(0.021), bxp + cam.L(0.018),
                       ry2 + cam.L(0.021)), fill=hx("DED0B0"), outline=hx("3A2C18"))

    # КОТ на правом краю
    catx = cam.X(16.62)
    caty = YT
    body = Image.new("RGBA", (int(cam.L(0.66)), int(cam.L(0.46))), (0, 0, 0, 0))
    dcb = ImageDraw.Draw(body)
    bw, bh = body.size
    dcb.ellipse((bw * 0.12, bh * 0.42, bw * 0.97, bh * 0.99), fill=hx("0E0B0E"))
    dcb.ellipse((bw * 0.08, bh * 0.28, bw * 0.44, bh * 0.82), fill=hx("141014"))
    dcb.polygon([(bw * 0.11, bh * 0.34), (bw * 0.15, bh * 0.04), (bw * 0.28, bh * 0.26)],
                fill=hx("141014"))
    dcb.polygon([(bw * 0.31, bh * 0.24), (bw * 0.39, bh * 0.01), (bw * 0.46, bh * 0.28)],
                fill=hx("141014"))
    dcb.arc((bw * 0.70, bh * 0.32, bw * 1.02, bh * 0.90), 280, 60, fill=hx("0E0B0E"),
            width=max(2, int(cam.L(0.040))))
    ex = bw * 0.175
    dcb.ellipse((ex, bh * 0.435, ex + bh * 0.052, bh * 0.487), fill=hx("F0BC60"))
    dcb.ellipse((ex + bw * 0.105, bh * 0.435, ex + bw * 0.105 + bh * 0.052,
                 bh * 0.487), fill=hx("F0BC60"))
    dcb.arc((bw * 0.10, bh * 0.40, bw * 0.97, bh * 0.99), 182, 300,
            fill=hx("C9A45C"), width=max(1, int(cam.L(0.014))))
    ellipse_shadow(layer, cam, 16.62, 3.295, 0.32, 0.030, opacity=0.6, blur_r=0.02)
    layer.paste(body, (int(catx - bw / 2), int(caty - bh)), body)

    # тёплый блик по латунной кромке у свечи
    d = ImageDraw.Draw(layer, "RGBA")
    d.line((cam.X(15.0), YT + slab + 1, cam.X(16.4), YT + slab + 1),
           fill=(255, 228, 170, 70), width=max(1, int(cam.L(0.014))))
    return layer


# ---------------------------------------------------------------- паутина
def draw_gallery_lamps(base, cam):
    """три подвесные лампы верхней галереи (фон над мезонином) — тёплые точки в глубине."""
    for wx in (10.15, 13.50, 16.85):
        cx = cam.X(wx)
        top = cam.Y(9.36) - cam.L(0.05)
        y_chain_end = cam.Y(8.74)
        d = ImageDraw.Draw(base)
        # цепь
        d.line((cx, top, cx, y_chain_end), fill=hx("4A3A22"),
               width=max(1, int(cam.L(0.012))))
        # колпак-абажур
        sw = cam.L(0.30)
        sh = cam.L(0.20)
        d.polygon([(cx - sw * 0.35, y_chain_end - sh * 0.2),
                   (cx + sw * 0.35, y_chain_end - sh * 0.2),
                   (cx + sw, y_chain_end + sh * 0.7),
                   (cx - sw, y_chain_end + sh * 0.7)],
                  fill=hx("2A1D0E"), outline=hx("6E5424"))
        d.line((cx - sw, y_chain_end + sh * 0.7, cx + sw, y_chain_end + sh * 0.7),
               fill=hx("C9A45C"), width=max(1, int(cam.L(0.012))))
        # ламповое стекло и огонёк
        d.ellipse((cx - cam.L(0.065), y_chain_end + sh * 0.64,
                   cx + cam.L(0.065), y_chain_end + sh * 1.40),
                  fill=hx("FFD9A0"))
        d.ellipse((cx - cam.L(0.030), y_chain_end + sh * 0.78,
                   cx + cam.L(0.030), y_chain_end + sh * 1.20),
                  fill=hx("FFF6E0"))
        d.line((cx, y_chain_end + sh * 1.30, cx, y_chain_end + sh * 1.62),
               fill=hx("3A2C18"), width=1)


def draw_cobweb(base, cam, wx, wy, size_units, flip=False):
    cx, cy = cam.X(wx), cam.Y(wy)
    s = cam.L(size_units)
    layer = Image.new("RGBA", (int(s), int(s)), (0, 0, 0, 0))
    dl = ImageDraw.Draw(layer)
    for k in range(5):
        a = -math.pi / 2 + (k / 4.0) * (math.pi / 2)
        dl.line((0, 0, math.cos(a) * s * 0.98, math.sin(a) * s * 0.98),
                fill=(168, 156, 132, 64), width=1)
    for r in (0.28, 0.50, 0.72, 0.92):
        box = (s * (1 - r), s * (1 - r), s * (1 + r), s * (1 + r))
        dl.arc(box, 270, 360, fill=(160, 148, 126, 44), width=1)
    if flip:
        layer = layer.transpose(Image.FLIP_LEFT_RIGHT)
    layer = layer.filter(ImageFilter.GaussianBlur(0.5))
    base.paste(layer, (int(cx), int(cy)), layer)

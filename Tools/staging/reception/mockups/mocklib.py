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
    """пол: латунная линия плинтуса, тёмный ковёр с бордовым узором, паркет-перспектива."""
    fy = int(cam.Y(2.0))
    d = ImageDraw.Draw(base)
    # база
    fl = vgrad([(0.0, hx("191316")), (0.10, hx("201A1F")), (0.30, hx("191520")),
                (0.62, hx("14121A")), (1.0, hx("0A080C"))],
               w=WW, h=HH - fy)
    base.paste(fl, (0, fy))
    d = ImageDraw.Draw(base)

    # узор ковра (как в фойе: тёмный сланец + бордовые ромбы, еле читаемо)
    rng = random.Random(21)
    step = cam.L(0.46)
    row = 0
    y = fy + cam.L(0.16)
    while y < HH - cam.L(0.15):
        x = (-step * 0.5 if row % 2 else 0.0)
        while x < WW:
            cxp = x + step * 0.5
            rh = step * 0.34
            rw = step * 0.24
            d.polygon([(cxp, y - rh), (cxp + rw, y), (cxp, y + rh), (cxp - rw, y)],
                      outline=(84, 34, 44))
            d.polygon([(cxp, y - rh * 0.55), (cxp + rw * 0.55, y),
                       (cxp, y + rh * 0.55), (cxp - rw * 0.55, y)],
                      fill=(58, 26, 33))
            d.ellipse((cxp - cam.L(0.018), y - cam.L(0.018), cxp + cam.L(0.018),
                       y + cam.L(0.018)), fill=(110, 82, 46))
            x += step * 2.0
        y += step * 1.25
        row += 1
    # линия у стены: латунный кант + тень
    d.rectangle((0, fy, WW, fy + cam.L(0.055)), fill=hx("2A1C16"))
    d.line((0, fy + cam.L(0.012), WW, fy + cam.L(0.012)), fill=hx("A87E3C"),
           width=max(1, int(cam.L(0.012))))
    d.line((0, fy, WW, fy), fill=hx("070507"), width=max(1, int(cam.L(0.012))))
    # мягкая тень от стены на пол
    sh = Image.new("RGBA", (WW, HH), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    ds.rectangle((0, fy + cam.L(0.05), WW, fy + cam.L(0.62)), fill=(0, 0, 0, 150))
    sh = sh.filter(ImageFilter.GaussianBlur(cam.L(0.22)))
    base.paste(sh, (0, 0), sh)
    d = ImageDraw.Draw(base)
    # тёмный передний план (нижние ~80 px) для подписи
    d.rectangle((0, HH - cam.L(0.80), WW, HH), fill=(8, 6, 9))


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
    # тёмная верхняя галерея
    base.paste(vgrad([(0.0, hx("07060A")), (0.55, hx("0C090D")),
                      (0.85, hx("1A1014")), (1.0, hx("2A1518"))],
                     w=WW, h=int(y0 - cam.L(0.055))), (0, 0))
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
    top = np.array([22, 11, 15], np.float32)
    mid = np.array([64, 28, 36], np.float32)
    bot = np.array([44, 22, 28], np.float32)
    t = np.clip((yy - 0.05) / 0.55, 0, 1)[:, :, None]
    base_col = top + (mid - top) * t
    t2 = np.clip((yy - 0.55) / 0.45, 0, 1)[:, :, None]
    base_col = base_col + (bot - mid) * t2
    # теплое пятно в центре (от ламп)
    cx = 0.52
    lens = np.exp(-(((xx - cx) / 0.36) ** 2 + ((yy - 0.36) / 0.42) ** 2))[:, :, None]
    base_col = base_col + lens * np.array([30, 20, 10], np.float32)
    # затемнить края
    edge = (np.abs(xx - 0.5) * 2.0) ** 2.2
    base_col = base_col * (1.0 - 0.35 * edge)[:, :, None]
    g = base_col
    base.paste(Image.fromarray(np.clip(g, 0, 255).astype(np.uint8), "RGB"), (int(X0), int(YT)))
    d = ImageDraw.Draw(base)

    # фактура: смесь painted_reception (шум) + фрактальный шум
    tex = asset("env/painted_reception.png").convert("RGB")
    tex = tex.resize((nw, nh), Image.LANCZOS).filter(ImageFilter.GaussianBlur(2.5))
    tg = np.asarray(tex.convert("L"), np.float32) / 255.0
    fb = np.asarray(noise_L(nw, nh, 30, 4, seed=3), np.float32) / 255.0
    mod = 0.80 + 0.30 * tg + 0.16 * (fb - 0.5)
    reg = np.asarray(base.crop((int(X0), int(YT), int(X0) + nw, int(YT) + nh)),
                     np.float32) * mod[:, :, None]
    base.paste(Image.fromarray(np.clip(reg, 0, 255).astype(np.uint8), "RGB"),
               (int(X0), int(YT)))
    d = ImageDraw.Draw(base)

    # обои: вертикальные полосы-шпалеры с ромбовидным дамаском
    stripe = cam.L(1.15)
    xs = X0
    k = 0
    while xs < X1:
        if k % 2 == 0:
            d.rectangle((xs, YT, xs + stripe, YF), fill=None)
        d.line((xs, YT, xs, YF), fill=hx("2A1017"), width=max(1, int(cam.L(0.008))))
        d.line((xs + cam.L(0.012), YT, xs + cam.L(0.012), YF), fill=hx("3E1A22"),
               width=1)
        xs += stripe
        k += 1
    yb = YT + cam.L(0.30)
    row = 0
    while yb < YF - cam.L(0.5):
        xb = X0 + (stripe * 0.5 if row % 2 else 0.0)
        while xb < X1:
            rr = cam.L(0.055)
            d.polygon([(xb, yb - rr * 1.7), (xb + rr, yb), (xb, yb + rr * 1.7),
                       (xb - rr, yb)], outline=hx("3E1922"))
            d.ellipse((xb - rr * 0.28, yb - rr * 0.28, xb + rr * 0.28,
                       yb + rr * 0.28), fill=hx("461F27"))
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
                mul=(0.72, 0.62, 0.60), add=(6, 3, 4))
    d = ImageDraw.Draw(base)
    # блик лампы по левой кромке шкафа
    x0 = cam.X(8.45) - cam.L(0.93) / 2
    d.line((x0 + 2, cam.Y(3.50), x0 + 2, cam.Y(2.08)), fill=hx("8A5A38"),
           width=max(1, int(cam.L(0.012))))
    # шляпные коробки на шкафу
    top = 3.55
    for k, (dxx, hh, ww) in enumerate([(-0.09, 0.27, 0.42), (0.16, 0.21, 0.33)]):
        bx = cam.X(8.45 + dxx)
        by = cam.Y(top + hh * (k + 1) * 0.92)
        bw = cam.L(ww)
        bh = cam.L(hh)
        bevel(base, (bx - bw / 2, by, bx + bw / 2, by + bh), hx("33221C"),
              hx("6A5040"), hx("150C08"), r=int(cam.L(0.01)),
              light=1, dark=max(1, int(cam.L(0.008))))
        d = ImageDraw.Draw(base)
        d.arc((bx - bw / 2, by, bx + bw / 2, by + bh * 1.5), 180, 360,
              fill=hx("7A5E4E"), width=max(1, int(cam.L(0.012))))
        d.line((bx, by, bx, by + bh), fill=hx("5E4436"),
               width=max(1, int(cam.L(0.012))))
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
    cx, cy = cam.X(wx), cam.Y(wy)
    w = cam.L(0.60)
    # тень на стене
    sh = Image.new("RGBA", (int(w * 2.4), int(cam.L(1.4))), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    ds.ellipse((w * 0.45, cam.L(0.25), w * 1.95, cam.L(1.25)), fill=(0, 0, 0, 130))
    sh = sh.filter(ImageFilter.GaussianBlur(cam.L(0.07)))
    base.paste(sh, (int(cx - w), int(cy - cam.L(1.1))), sh)
    d = ImageDraw.Draw(base)
    # настенный кронштейн
    d.rectangle((cx - cam.L(0.028), cy - cam.L(0.09), cx + cam.L(0.028),
                 cy + cam.L(0.30)), fill=hx("2E2312"))
    d.rectangle((cx - cam.L(0.028), cy - cam.L(0.09), cx + cam.L(0.028),
                 cy + cam.L(0.30)), outline=hx("8C6A2C"), width=max(1, int(cam.L(0.008))))
    d.polygon([(cx - cam.L(0.055), cy + cam.L(0.30)), (cx + cam.L(0.055), cy + cam.L(0.30)),
               (cx + cam.L(0.085), cy + cam.L(0.40)), (cx - cam.L(0.085), cy + cam.L(0.40))],
              fill=hx("4A3818"))
    # рожки подсвечника
    for k in range(candles):
        offs = (k - (candles - 1) / 2.0) * cam.L(0.20)
        d.arc((cx - cam.L(0.10) + offs, cy - cam.L(0.10), cx + cam.L(0.10) + offs,
               cy + cam.L(0.12)), 200, 340, fill=hx("8C6A2C"),
              width=max(1, int(cam.L(0.012))))
        d.ellipse((cx + offs - cam.L(0.055), cy - cam.L(0.03),
                   cx + offs + cam.L(0.055), cy + cam.L(0.03)),
                  fill=hx("8C6A2C"), outline=hx("2A1F08"))
        d.ellipse((cx + offs - cam.L(0.040), cy - cam.L(0.026),
                   cx + offs + cam.L(0.040), cy + cam.L(0.014)), fill=hx("6E5424"))
        ch = cam.L(0.19 + 0.03 * (k % 2))
        d.rectangle((cx + offs - cam.L(0.026), cy - ch, cx + offs + cam.L(0.026), cy),
                    fill=hx("E9DCC0"))
        d.rectangle((cx + offs - cam.L(0.026), cy - ch, cx + offs - cam.L(0.012), cy),
                    fill=hx("FBF2DE"))
        d.rectangle((cx + offs + cam.L(0.012), cy - ch, cx + offs + cam.L(0.026), cy),
                    fill=hx("B4A184"))
        if k == 0 or lit > 0.9:
            fl = cam.L(0.075)
            # ореол пламени
            d.ellipse((cx + offs - fl * 0.75, cy - ch - fl * 1.5,
                       cx + offs + fl * 0.75, cy - ch + fl * 0.4),
                      fill=hx("7A4A1A"))
            d.ellipse((cx + offs - fl * 0.42, cy - ch - fl * 1.1,
                       cx + offs + fl * 0.42, cy - ch + fl * 0.15),
                      fill=hx("FFD79A"))
            d.ellipse((cx + offs - fl * 0.18, cy - ch - fl * 0.85,
                       cx + offs + fl * 0.18, cy - ch + fl * 0.02),
                      fill=hx("FFF9EA"))
            # блик на чаше
            d.arc((cx + offs - cam.L(0.05), cy - cam.L(0.03),
                   cx + offs + cam.L(0.05), cy + cam.L(0.03)), 190, 320,
                  fill=hx("E4C784"), width=max(1, int(cam.L(0.008))))
    # сажа над лампами
    soot = Image.new("RGBA", (int(cam.L(1.5)), int(cam.L(1.1))), (0, 0, 0, 0))
    dso = ImageDraw.Draw(soot)
    dso.ellipse((cam.L(0.15), cam.L(0.02), cam.L(1.35), cam.L(0.85)), fill=(6, 4, 5, 90))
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
    for side in ("L", "R"):
        if side == "L":
            x0, x1 = 8.95, 10.95
            items = [("trophies/trophy_box13.png", 9.38, 0.42),
                     ("trophies/trophy_score.png", 10.24, 0.36)]
        else:
            x0, x1 = 16.05, 18.15
            items = [("trophies/trophy_ticket.png", 16.52, 0.34),
                     ("trophies/trophy_candle.png", 17.55, 0.48)]
        X0, X1 = cam.X(x0), cam.X(x1)
        Y0, Y1 = cam.YB(4.15, 3.95)
        # тень полки
        sh = Image.new("RGBA", (WW, HH), (0, 0, 0, 0))
        ds = ImageDraw.Draw(sh)
        ds.rectangle((X0, Y1, X1, Y1 + cam.L(0.20)), fill=(0, 0, 0, 115))
        sh = sh.filter(ImageFilter.GaussianBlur(cam.L(0.05)))
        base.paste(sh, (0, 0), sh)
        bevel(base, (X0, Y0, X1, Y1), hx("382214"), hx("7A5636"), hx("120A06"),
              r=int(cam.L(0.008)), light=max(1, int(cam.L(0.010))),
              dark=max(1, int(cam.L(0.012))))
        d = ImageDraw.Draw(base)
        d.line((X0, Y1, X1, Y1), fill=hx("A87F3D"), width=max(1, int(cam.L(0.012))))
        for bx in (X0 + cam.L(0.16), X1 - cam.L(0.20)):
            d.polygon([(bx, Y1), (bx + cam.L(0.19), Y1), (bx + cam.L(0.04), Y1 + cam.L(0.20))],
                      fill=hx("221208"))
        # трофеи
        for rel, wx, hgt in items:
            spr = asset(rel)
            cast_shadow(base, spr, cam, wx, 4.155, dx=cam.L(0.02), dy=cam.L(0.012),
                        blur_r=cam.L(0.02), opacity=0.55, color=INK, h_units=hgt)
            paste_units(base, spr, cam, wx, 4.155, h_units=hgt,
                        mul=(1.02, 0.94, 0.84), add=(6, 3, 0))
            by = cam.Y(4.155) - cam.L(hgt) * 0.62
            d = ImageDraw.Draw(base, "RGBA")
            d.ellipse((cam.X(wx) - cam.L(0.022), by - cam.L(0.022),
                       cam.X(wx) + cam.L(0.022), by + cam.L(0.022)),
                      fill=(255, 230, 176, 70))
        # пустые гнёзда: гвоздики
        for gx in (X0 + cam.L(0.10), X1 - cam.L(0.10)):
            d = ImageDraw.Draw(base)
            d.ellipse((gx - cam.L(0.010), Y0 - cam.L(0.024), gx + cam.L(0.010),
                       Y0 - cam.L(0.004)), fill=hx("0A0607"))
        # пыль на полке
        dust = Image.new("RGBA", (int(X1 - X0), int(cam.L(0.14))), (0, 0, 0, 0))
        dd = ImageDraw.Draw(dust)
        for k in range(70):
            px = random.uniform(2, dust.width - 2)
            py = random.uniform(0, dust.height)
            dd.point((px, py), fill=(200, 184, 158, 34))
        dust = dust.filter(ImageFilter.GaussianBlur(1))
        base.paste(dust, (int(X0), int(Y0 - dust.height)), dust)


# ---------------------------------------------------------------- стойка
def build_desk_layer(cam):
    """Стойка регистрации (передний слой, RGBA full canvas): тёмный дуб, латунь,
    звонок, Книга зала на пюпитре, касса, счёты, свеча, кот."""
    layer = Image.new("RGBA", (WW, HH), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x_l, x_r = 9.8, 17.0
    top, bot = 3.30, 2.0
    X0, X1 = cam.X(x_l), cam.X(x_r)
    YT, YB = cam.Y(top), cam.Y(bot)
    stile = cam.L(0.30)
    slab = cam.L(0.155)
    nosing = cam.L(0.040)
    plinth = cam.L(0.17)

    # контактная тень на полу + отражение
    ellipse_shadow(layer, cam, 13.4, 2.0, 3.85, 0.16, opacity=0.85, blur_r=0.08)
    d = ImageDraw.Draw(layer)

    # корпус
    d.rectangle((X0, YT, X1, YB), fill=hx("1E120E"))
    body_x0, body_x1 = X0 + stile, X1 - stile
    body_top = YT + slab + nosing
    body_bot = YB - plinth
    n_pan = 4
    gap = cam.L(0.105)
    pw = (body_x1 - body_x0 - gap * (n_pan - 1)) / n_pan
    for i in range(n_pan):
        px0 = body_x0 + i * (pw + gap)
        px1 = px0 + pw
        # профиль панели
        bevel(layer, (px0, body_top + cam.L(0.055), px1, body_bot - cam.L(0.055)),
              hx("2E1B13"), hx("6E4C33"), hx("0E0806"), r=int(cam.L(0.010)),
              light=max(1, int(cam.L(0.014))), dark=max(1, int(cam.L(0.016))))
        ix0, ix1 = px0 + cam.L(0.075), px1 - cam.L(0.075)
        iy0, iy1 = body_top + cam.L(0.145), body_bot - cam.L(0.145)
        # винная филёнка
        layer.paste(vgrad([(0.0, hx("3A121B")), (0.45, hx("4A1721")), (1.0, hx("2A0D13"))],
                         w=int(ix1 - ix0), h=int(iy1 - iy0)), (int(ix0), int(iy0)))
        d = ImageDraw.Draw(layer)
        d.rectangle((ix0, iy0, ix1, iy1), outline=hx("120A08"),
                    width=max(1, int(cam.L(0.010))))
        d.line((ix0 + 1, iy0 + 1, ix1 - 1, iy0 + 1), fill=hx("6E3A3A"),
               width=max(1, int(cam.L(0.008))))
        d.line((ix0 + 1, iy1 - 1, ix1 - 1, iy1 - 1), fill=hx("150A0A"),
               width=max(1, int(cam.L(0.008))))
        # ромб-картуш с латунной обводкой
        mx, my = (ix0 + ix1) / 2, (iy0 + iy1) / 2
        rw, rh = (ix1 - ix0) * 0.20, (iy1 - iy0) * 0.24
        d.polygon([(mx, my - rh), (mx + rw, my), (mx, my + rh), (mx - rw, my)],
                  fill=hx("3E141C"), outline=hx("8C6A2C"))
        d.polygon([(mx, my - rh * 0.60), (mx + rw * 0.60, my), (mx, my + rh * 0.60),
                   (mx - rw * 0.60, my)], fill=hx("4E1A24"), outline=hx("5E4222"))
        d.line((mx - rw * 0.55, my - rh * 0.45, mx + rw * 0.55, my + rh * 0.45),
               fill=hx("7E5C2E"), width=1)
        d.line((mx - rw * 0.55, my + rh * 0.45, mx + rw * 0.55, my - rh * 0.45),
               fill=hx("2A0E12"), width=1)
        # блик на верхней кромке филёнки
        d.line((ix0 + cam.L(0.03), iy0 + cam.L(0.03), ix1 - cam.L(0.03),
                iy0 + cam.L(0.03)), fill=hx("8A5A46"), width=1)

    # боковые стойки-пилястры
    for (sx0, sx1) in ((X0, X0 + stile), (X1 - stile, X1)):
        bevel(layer, (sx0, YT + slab + nosing, sx1, YB - plinth), hx("33200F"),
              hx("6E4C33"), hx("0E0806"), r=int(cam.L(0.008)),
              light=max(1, int(cam.L(0.012))), dark=max(1, int(cam.L(0.012))))
        for k in range(3):
            fx = sx0 + stile * (0.28 + 0.22 * k)
            d = ImageDraw.Draw(layer)
            d.line((fx, YT + slab + nosing + cam.L(0.05), fx, YB - plinth - cam.L(0.04)),
                   fill=hx("160C07"), width=max(1, int(cam.L(0.012))))
            d.line((fx + cam.L(0.014), YT + slab + nosing + cam.L(0.05),
                    fx + cam.L(0.014), YB - plinth - cam.L(0.04)), fill=hx("543826"),
                   width=1)
        d = ImageDraw.Draw(layer)
        d.rectangle((sx0 - cam.L(0.012), body_top - cam.L(0.012), sx1 + cam.L(0.012),
                     body_top + cam.L(0.028)), fill=hx("7E5C24"))
        d.line((sx0, body_top, sx1, body_top), fill=hx("D8B672"),
               width=max(1, int(cam.L(0.010))))
        d.line((sx0, body_top + cam.L(0.028), sx1, body_top + cam.L(0.028)),
               fill=hx("2A1D0C"), width=1)
        # база пилястры
        d.rectangle((sx0 - cam.L(0.006), YB - plinth - cam.L(0.02), sx1 + cam.L(0.006),
                     YB - plinth + cam.L(0.02)), fill=hx("2A1A10"))

    # цоколь + латунный поручень
    bevel(layer, (X0 + cam.L(0.02), YB - plinth, X1 - cam.L(0.02), YB), hx("150D09"),
          hx("3C2818"), hx("070404"), r=int(cam.L(0.006)),
          light=1, dark=max(1, int(cam.L(0.010))))
    rail_y = YB - cam.L(0.55)
    d = ImageDraw.Draw(layer)
    d.line((X0 + cam.L(0.22), rail_y, X1 - cam.L(0.22), rail_y), fill=hx("5E4720"),
           width=max(2, int(cam.L(0.030))))
    d.line((X0 + cam.L(0.22), rail_y - cam.L(0.010), X1 - cam.L(0.22),
            rail_y - cam.L(0.010)), fill=hx("C9A45C"), width=max(1, int(cam.L(0.012))))
    for k in range(7):
        bx = X0 + cam.L(0.45) + k * (X1 - X0 - cam.L(0.9)) / 6.0
        d.ellipse((bx - cam.L(0.030), rail_y - cam.L(0.040), bx + cam.L(0.030),
                   rail_y + cam.L(0.040)), fill=hx("7E5C24"), outline=hx("2A1D08"))

    # столешница
    base.paste(vgrad([(0.0, hx("6E4A2E")), (0.22, hx("54371F")), (0.6, hx("35200F")),
                      (1.0, hx("1E120A"))], w=int(X1 - X0), h=int(slab)),
               (int(X0), int(YT)))
    d = ImageDraw.Draw(layer)
    rng = random.Random(7)
    for k in range(int((X1 - X0) / 20)):
        gx = X0 + rng.uniform(0, X1 - X0)
        gy0 = YT + slab * rng.uniform(0.1, 0.5)
        gy1 = YT + slab * rng.uniform(0.55, 0.95)
        d.line((gx, gy0, gx + rng.uniform(-10, 10), gy1),
               fill=hx("8A6242") if rng.random() < 0.35 else hx("1C1008"), width=1)
    # латунная кромка столешницы (тонкая, с бликом)
    d.rectangle((X0, YT + slab, X1, YT + slab + nosing), fill=hx("6E5424"))
    d.line((X0, YT + slab + 1, X1, YT + slab + 1), fill=hx("F6DCA0"),
           width=max(1, int(cam.L(0.014))))
    d.line((X0, YT + slab + nosing - 1, X1, YT + slab + nosing - 1),
           fill=hx("3A2A10"), width=1)
    # верхний срез (тонкий, светлый)
    d.line((X0 + 2, YT + 2, X1 - cam.L(0.7), YT + 2), fill=hx("C79B5C"),
           width=max(1, int(cam.L(0.024))))
    d.line((X0, YT, X1, YT), fill=hx("7E5C34"), width=max(1, int(cam.L(0.008))))

    # ---------- натюрморт
    # пюпитр + Книга зала
    lect_x = cam.X(10.72)
    d.polygon([(lect_x - cam.L(0.30), YT - cam.L(0.01)),
               (lect_x + cam.L(0.28), YT - cam.L(0.01)),
               (lect_x + cam.L(0.18), YT - cam.L(0.17)),
               (lect_x - cam.L(0.20), YT - cam.L(0.17))], fill=hx("251610"))
    d.line((lect_x - cam.L(0.30), YT - cam.L(0.01), lect_x + cam.L(0.28), YT - cam.L(0.01)),
           fill=hx("8E6A3E"), width=max(1, int(cam.L(0.016))))
    book = asset("trophies/book_cover.png")
    paste_units(layer, book, cam, 10.72, 3.30, h_units=0.66,
                mul=(0.98, 0.90, 0.84), add=(4, 2, 0))

    # бумаги + чернильница
    for bx, by, ang in [(11.38, 3.315, -5), (11.55, 3.320, 7)]:
        sheet = Image.new("RGBA", (int(cam.L(0.36)), int(cam.L(0.24))), (0, 0, 0, 0))
        ds2 = ImageDraw.Draw(sheet)
        ds2.polygon([(2, 2), (sheet.width - 4, 5), (sheet.width - 6, sheet.height - 2),
                     (4, sheet.height - 4)], fill=hx("C4B08A"))
        for ln in range(3):
            yy = 10 + ln * 9
            ds2.line((8, yy, sheet.width - 12, yy + 1), fill=hx("4A3A28"), width=1)
        sheet = sheet.rotate(ang, resample=Image.BICUBIC, expand=True)
        paste_rgba(layer, sheet, cam.X(bx) - sheet.width / 2,
                   cam.Y(3.30) - sheet.height)
    ix = cam.X(11.85)
    d.ellipse((ix - cam.L(0.085), YT - cam.L(0.115), ix + cam.L(0.085), YT - cam.L(0.005)),
              fill=hx("161012"), outline=hx("8C6A2C"), width=max(1, int(cam.L(0.007))))
    d.ellipse((ix - cam.L(0.05), YT - cam.L(0.105), ix + cam.L(0.05), YT - cam.L(0.04)),
              fill=hx("070505"))
    d.line((ix + cam.L(0.04), YT - cam.L(0.09), ix + cam.L(0.18), YT - cam.L(0.34)),
           fill=hx("C9A45C"), width=max(1, int(cam.L(0.010))))

    # звонок (12.15)
    bell = asset("weapons/boss_usher_bell.png")
    ellipse_shadow(layer, cam, 12.15, 3.305, 0.20, 0.035, opacity=0.6, blur_r=0.02)
    paste_units(layer, bell, cam, 12.15, 3.30, h_units=0.42,
                mul=(1.0, 0.93, 0.76), add=(8, 5, 0))
    bx = cam.X(12.15)
    d = ImageDraw.Draw(layer, "RGBA")
    d.ellipse((bx - cam.L(0.075), YT - cam.L(0.29), bx - cam.L(0.02),
               YT - cam.L(0.20)), fill=(255, 240, 200, 120))

    # КАССА (14.85)
    rx = cam.X(14.85)
    ry = YT
    rw = cam.L(0.80)
    rh = cam.L(0.52)
    ellipse_shadow(layer, cam, 14.85, 3.305, 0.42, 0.05, opacity=0.6, blur_r=0.02)
    d = ImageDraw.Draw(layer)
    d.rectangle((rx - rw / 2, ry - rh, rx + rw / 2, ry), fill=hx("6E5424"))
    d.rectangle((rx - rw / 2 + cam.L(0.03), ry - rh + cam.L(0.03),
                 rx + rw / 2 - cam.L(0.03), ry - cam.L(0.02)), fill=hx("33240E"))
    d.rectangle((rx - rw / 2 + cam.L(0.03), ry - rh + cam.L(0.03),
                 rx + rw / 2 - cam.L(0.03), ry - cam.L(0.02)), outline=hx("100A05"),
                width=1)
    for kr in range(3):
        for kc in range(4):
            kx = rx - rw / 2 + cam.L(0.11) + kc * cam.L(0.155)
            ky = ry - rh + cam.L(0.10) + kr * cam.L(0.105)
            d.ellipse((kx - cam.L(0.026), ky - cam.L(0.026), kx + cam.L(0.026),
                       ky + cam.L(0.026)), fill=hx("D9C28C"), outline=hx("241806"))
    d.rectangle((rx - rw / 2 - cam.L(0.03), ry - rh - cam.L(0.115),
                 rx + rw / 2 + cam.L(0.03), ry - rh), fill=hx("8A6A2C"))
    d.rectangle((rx - rw / 2 + cam.L(0.06), ry - rh - cam.L(0.10),
                 rx + rw / 2 - cam.L(0.06), ry - rh - cam.L(0.02)), fill=hx("241A0E"))
    d.line((rx - rw / 2 - cam.L(0.03), ry - rh - cam.L(0.115),
            rx + rw / 2 + cam.L(0.03), ry - rh - cam.L(0.115)),
           fill=hx("EBD196"), width=max(1, int(cam.L(0.012))))
    d.ellipse((rx + rw / 2 - cam.L(0.04), ry - rh - cam.L(0.03),
               rx + rw / 2 + cam.L(0.10), ry - rh + cam.L(0.11)),
              fill=hx("8C6A2C"), outline=hx("2A1D08"))

    # СВЕЧА (15.92)
    cand = asset("trophies/trophy_candle.png")
    paste_units(layer, cand, cam, 15.92, 3.30, h_units=0.56,
                mul=(1.03, 0.97, 0.88), add=(3, 2, 0))
    cxw = cam.X(15.92)
    d = ImageDraw.Draw(layer)
    d.ellipse((cxw - cam.L(0.024), cam.Y(4.00), cxw + cam.L(0.024), cam.Y(3.86)),
              fill=hx("FFE7B4"))
    d.ellipse((cxw - cam.L(0.011), cam.Y(3.955), cxw + cam.L(0.011), cam.Y(3.89)),
              fill=hx("FFF9EC"))

    # СЧЁТЫ (16.50)
    abx = cam.X(16.50)
    abw = cam.L(0.36)
    abh = cam.L(0.28)
    d.rectangle((abx - abw / 2, YT - abh, abx + abw / 2, YT), fill=hx("34200F"),
                outline=hx("120A05"))
    for k in range(4):
        ry2 = YT - abh + cam.L(0.045) + k * cam.L(0.048)
        d.line((abx - abw / 2 + cam.L(0.02), ry2, abx + abw / 2 - cam.L(0.02), ry2),
               fill=hx("8A6A2C"), width=1)
        for b in range(5):
            bxp = abx - abw / 2 + cam.L(0.065) + b * cam.L(0.062)
            d.ellipse((bxp - cam.L(0.018), ry2 - cam.L(0.021), bxp + cam.L(0.018),
                       ry2 + cam.L(0.021)), fill=hx("DED0B0"), outline=hx("3A2C18"))

    # КОТ на правом краю
    catx = cam.X(16.38)
    caty = YT
    body = Image.new("RGBA", (int(cam.L(0.62)), int(cam.L(0.44))), (0, 0, 0, 0))
    dcb = ImageDraw.Draw(body)
    bw, bh = body.size
    dcb.ellipse((bw * 0.14, bh * 0.44, bw * 0.96, bh * 0.99), fill=hx("100C0F"))
    dcb.ellipse((bw * 0.10, bh * 0.30, bw * 0.43, bh * 0.80), fill=hx("151015"))
    dcb.polygon([(bw * 0.13, bh * 0.36), (bw * 0.16, bh * 0.05), (bw * 0.28, bh * 0.28)],
                fill=hx("151015"))
    dcb.polygon([(bw * 0.31, bh * 0.26), (bw * 0.39, bh * 0.02), (bw * 0.45, bh * 0.30)],
                fill=hx("151015"))
    dcb.arc((bw * 0.70, bh * 0.34, bw * 1.02, bh * 0.88), 280, 60, fill=hx("100C0F"),
            width=max(2, int(cam.L(0.040))))
    ex = bw * 0.185
    dcb.ellipse((ex, bh * 0.445, ex + bh * 0.050, bh * 0.495), fill=hx("E8B45A"))
    dcb.ellipse((ex + bw * 0.105, bh * 0.445, ex + bw * 0.105 + bh * 0.050,
                 bh * 0.495), fill=hx("E8B45A"))
    dcb.arc((bw * 0.13, bh * 0.43, bw * 0.96, bh * 0.99), 185, 305,
            fill=hx("B98F55"), width=max(1, int(cam.L(0.012))))
    ellipse_shadow(layer, cam, 16.38, 3.305, 0.30, 0.035, opacity=0.55, blur_r=0.02)
    layer.paste(body, (int(catx - bw / 2), int(caty - bh)), body)

    # тёплые блики по столешнице от свечи и лампы
    d = ImageDraw.Draw(layer, "RGBA")
    d.line((X0 + cam.L(0.4), YT + cam.L(0.03), cam.X(15.4), YT + cam.L(0.03)),
           fill=(255, 224, 168, 45), width=max(1, int(cam.L(0.02))))
    return layer


# ---------------------------------------------------------------- паутина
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

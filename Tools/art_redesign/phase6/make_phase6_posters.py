#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PUPPETEERS OF THE ABYSS - Phase 6A (task-20): new poster series
'СЕЗОН, КОТОРЫЙ НЕ ЗАКРЫЛСЯ'  (10 posters + kris_torn + bonnie_torn).

New unified baroque-noir playbill series, 768x1024 RGBA with transparent torn edges.
Front = the official lie (seasons, titles, official lore, seal, price).
Bottom torn strip = truth (the 'Из-под оторванного края' quote).
Visual degradation grows through the series: red-pencil director edits, needles,
threads/stitches, censor bars, burns, bigger tears. One accent colour per act:
  Act I  (kris, workshop, richter, bonnie)      - sealing-wax crimson (#9a2622)
  Act II (intermission, box13, soulless)        - rusted gold (#a26a28)
  Act III(shadow, voice, bow)                   - icy azure (#2c6a86)

Art: character cut-outs from Assets characters (boss_* / etc.) rendered as
engraved duotone cameos in an arch medallion; concept posters get drawn emblems.

Backups: Tools/art_redesign/phase6_backup/posters/ (gitignored).
Input texts: Tools/art_redesign/phase6/posters_ru.json (read-only).
Run: python Tools/art_redesign/phase6/make_phase6_posters.py
"""
import os
import json
import math
import hashlib
import random
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
PHASE6 = os.path.join(ROOT, 'Tools', 'art_redesign', 'phase6')
OUT_POSTERS = os.path.join(ROOT, 'Assets', 'Game', 'Resources', 'Art', 'posters')
OUT_PREVIEW = os.path.join(ROOT, 'Tools', 'art_redesign', 'preview')
BACKUP = os.path.join(ROOT, 'Tools', 'art_redesign', 'phase6_backup', 'posters')
CHARS = os.path.join(ROOT, 'Assets', 'Game', 'Resources', 'Art', 'characters')
POSTERS_JSON = os.path.join(PHASE6, 'posters_ru.json')

W, H = 768, 1024
BUILD_SHAPES = {}
FONTS = 'C:/Windows/Fonts/'

IDS = ['kris', 'workshop', 'richter', 'bonnie', 'intermission', 'box13', 'soulless', 'shadow', 'voice', 'bow']
TORN = ['kris_torn', 'bonnie_torn']

# act per poster (for the accent colour) and degradation level 0..9
ACT = dict(kris=1, workshop=1, richter=1, bonnie=1,
           intermission=2, box13=2, soulless=2,
           shadow=3, voice=3, bow=3)
ACT_NAME = {1: 'АКТ I', 2: 'АКТ II', 3: 'АКТ III'}
ACCENT = {1: (154, 38, 34), 2: (162, 106, 40), 3: (44, 106, 134)}
ACCENT_DARK = {1: (92, 20, 20), 2: (95, 58, 18), 3: (22, 56, 74)}
ACCENT_LIGHT = {1: (206, 118, 96), 2: (214, 166, 92), 3: (132, 182, 202)}
DEG = dict(kris=0, workshop=1, richter=2, bonnie=3, intermission=4, box13=5,
           soulless=6, shadow=7, voice=8, bow=9)
# the in-game 'torn' variants are used on the wall for kris and bonnie
TORN_DEG = dict(kris_torn=2, bonnie_torn=5)

# illustration per poster: ('char', character_id) or ('emblem', emblem key)
ART = dict(kris=('char', 'boss_usher'), workshop=('char', 'boss_puppeteer'),
           richter=('char', 'boss_richter'), bonnie=('char', 'boss_bonnie'),
           intermission=('emblem', 'doors'), box13=('emblem', 'chair'),
           soulless=('emblem', 'dolls'), shadow=('char', 'boss_shadow'),
           voice=('emblem', 'mic'), bow=('char', 'boss_director'))

INK = (33, 25, 20)
INK_SOFT = (62, 50, 40)
PAPER = (233, 223, 199)
PAPER_DARK = (206, 192, 162)


def font(name, size):
    return ImageFont.truetype(FONTS + name, size)


def hexstr(c):
    return '#%02x%02x%02x' % tuple(int(v) for v in c[:3])


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


# ----------------------------------------------------------------------------- noise helpers
def noise2(shape, wl, seed, octaves=1, persistence=0.5):
    h, w = shape
    wlx, wly = (wl, wl) if np.isscalar(wl) else wl
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for i in range(octaves):
        rng = np.random.default_rng(seed + 1009 * i)
        white = rng.standard_normal((h, w)).astype(np.float32)
        F = np.fft.rfft2(white)
        fy = np.fft.fftfreq(h).astype(np.float32)[:, None]
        fx = np.fft.rfftfreq(w).astype(np.float32)[None, :]
        env = np.exp(-0.5 * ((fx * wlx) ** 2 + (fy * wly) ** 2))
        n = np.fft.irfft2(F * env, s=(h, w)).astype(np.float32)
        n = (n - n.mean()) / (n.std() + 1e-9)
        out += n * amp
        tot += amp
        amp *= persistence
        wlx *= 0.5
        wly *= 0.5
    return out / tot


def smooth1d(n, seed, knots, amp, jag=0.0):
    rng = np.random.default_rng(seed)
    xs = np.linspace(0, n - 1, knots)
    ys = rng.standard_normal(knots)
    v = np.interp(np.arange(n), xs, ys).astype(np.float32)
    if jag > 0:
        v = v + rng.standard_normal(n).astype(np.float32) * jag
    return v * amp


# ----------------------------------------------------------------------------- paper + torn alpha
def paper_alpha(seed, deg, torn=False):
    rng = np.random.default_rng(seed + 77)
    xs = np.arange(W, dtype=np.float32)
    ys = np.arange(H, dtype=np.float32)
    amp = 3.0 + deg * 0.55 + (2.6 if torn else 0.0)
    top = 14.0 + smooth1d(W, seed + 1, 15, amp, 0.6)
    bot = (H - 14.0) + smooth1d(W, seed + 2, 15, amp, 0.6)
    lef = 18.0 + smooth1d(H, seed + 3, 19, amp, 0.6)
    rig = (W - 18.0) + smooth1d(H, seed + 4, 19, amp, 0.6)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    m = (yy >= top[None, :]) & (yy <= bot[None, :]) & (xx >= lef[:, None]) & (xx <= rig[:, None])
    # tears: polygons cut out of the sheet (bigger with degradation)
    im = Image.fromarray((m * 255).astype(np.uint8), 'L')
    d = ImageDraw.Draw(im)
    if deg >= 1:
        # small edge notch top-right
        d.polygon([(W - 44, 0), (W - 10, 36 + deg * 2), (W - 52, 44), (W - 30, 12)], fill=0)
    if deg >= 2:
        d.polygon([(0, 128), (30 + deg * 2, 146), (20, 178), (0, 172)], fill=0)
    if deg >= 3:
        d.polygon([(W - 4, 700), (W - 44 - deg * 2, 726), (W - 18, 772), (W - 4, 768)], fill=0)
    if deg >= 4:
        d.polygon([(60, H), (66, H - 34), (112 + deg, H - 20), (150, H)], fill=0)
    if deg >= 5:
        d.polygon([(0, 420), (26, 430), (20, 470 + deg), (0, 480)], fill=0)
    if deg >= 6:
        d.polygon([(W - 2, 260), (W - 30, 280), (W - 8, 330), (W - 2, 320)], fill=0)
        d.polygon([(180, 0), (206, 20), (242, 4), (300, 0)], fill=0)
    if deg >= 7:
        d.polygon([(0, 760), (30, 780), (24, 840), (0, 850)], fill=0)
        d.polygon([(620, H), (630, H - 40), (700, H - 22), (720, H)], fill=0)
    if deg >= 8:
        d.polygon([(W - 6, 480), (W - 70, 500), (W - 40, 560), (W - 6, 566)], fill=0)
        d.polygon([(0, 300), (44, 330), (26, 360), (0, 350)], fill=0)
    if deg >= 9:
        d.polygon([(0, H), (0, H - 96), (46, H - 80), (72, H - 30), (92, H)], fill=0)
        d.polygon([(360, 0), (392, 32), (438, 12), (470, 0)], fill=0)
        d.polygon([(W - 4, 60), (W - 60, 84), (W - 26, 130), (W - 4, 120)], fill=0)
    if torn:
        d.polygon([(W - 4, H - 30), (W - 58, H - 78), (W - 104, H - 14), (W - 70, H), (W - 4, H)], fill=0)
        d.polygon([(0, 560), (34, 566), (28, 610), (0, 620)], fill=0)
        d.polygon([(520, 0), (544, 26), (596, 16), (620, 0)], fill=0)
    a = np.asarray(im, dtype=np.float32) / 255.0
    # soft anti-aliased edge
    ai = Image.fromarray((a * 255).astype(np.uint8), 'L').filter(ImageFilter.GaussianBlur(0.8))
    a = np.asarray(ai, dtype=np.float32) / 255.0
    a = np.clip((a - 0.18) / 0.64, 0.0, 1.0)  # tighten the blurred edge a bit
    return a


def paper_rgb(seed, deg):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    base = np.array(PAPER, dtype=np.float32)[None, None, :]
    mott = noise2((H, W), 130, seed + 11, 3, 0.55)
    mid = noise2((H, W), 26, seed + 12, 2, 0.5)
    grain = noise2((H, W), 2.2, seed + 13, 2, 0.5)
    col = base * (1.0 + 0.060 * mott[..., None] + 0.028 * mid[..., None]) + grain[..., None] * 3.2
    # age darkening toward the edges
    ed = np.minimum.reduce([xx, W - 1 - xx, yy, H - 1 - yy]) / 48.0
    ed = np.clip(ed, 0, 1)
    col *= (0.86 + 0.14 * ed)[..., None]
    # faint foxing spots
    rng = np.random.default_rng(seed + 21)
    spots = noise2((H, W), 8, seed + 31, 2, 0.5)
    fox = np.clip((spots - 1.9) * 1.6, 0, 1)
    col = col * (1 - 0.16 * fox[..., None]) + np.array([120, 84, 40], np.float32) * (0.16 * fox[..., None])
    # fold creases (horizontal + vertical) - subtle
    fx = 384.0 + 2.5 * np.sin(yy / 97.0)
    fy = 512.0 + 2.0 * np.sin(xx / 83.0)
    crease = np.exp(-((xx - fx) / 1.7) ** 2) * 0.055 + np.exp(-((yy - fy) / 1.7) ** 2) * 0.045
    col *= (1.0 - crease[..., None])
    col += (np.exp(-((xx - fx - 2.0) / 2.4) ** 2) * 0.045 + np.exp(-((yy - fy - 2.0) / 2.4) ** 2) * 0.035)[..., None] * 255.0 * 0.4
    return np.clip(col, 0, 255).astype(np.float32)


# ----------------------------------------------------------------------------- text helpers
def text_width(fnt, s, tracking=0.0):
    if tracking == 0:
        return fnt.getlength(s)
    return sum(fnt.getlength(ch) for ch in s) + tracking * max(0, len(s) - 1)


def draw_tracked(draw, cx, y, s, fnt, fill, tracking=0.0):
    w = text_width(fnt, s, tracking)
    x = cx - w * 0.5
    if tracking == 0:
        draw.text((x, y), s, font=fnt, fill=fill)
        return w
    for ch in s:
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += fnt.getlength(ch) + tracking
    return w


def fit_font(path, s, max_w, start, minimum, tracking=0.0):
    size = start
    while size > minimum:
        f = font(path, size)
        if text_width(f, s, tracking) <= max_w:
            return f, size
        size -= 1
    return font(path, minimum), minimum


def wrap_lines(s, fnt, max_w):
    words = s.split()
    lines, cur = [], ''
    for wd in words:
        t = (cur + ' ' + wd).strip()
        if fnt.getlength(t) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def load_texts():
    with open(POSTERS_JSON, encoding='utf-8') as f:
        arr = json.load(f)
    out = {}
    for it in arr:
        lines = it['lore'].split('\n')
        season = lines[0].split('·')[-1].strip()
        i = lines.index('Из-под оторванного края:')
        official = lines[1:i]
        quote = ' '.join(lines[i + 1:]).strip()
        kicker, _, head = it['title'].partition(' · ')
        out[it['id']] = dict(id=it['id'], kicker=kicker.strip(), head=head.strip(),
                             season=season, official=official, quote=quote, after=it.get('after', ''))
    return out


# ----------------------------------------------------------------------------- ornaments
def diamond(d, cx, cy, r, fill=None, outline=None, width=1):
    pts = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
    d.polygon(pts, fill=fill, outline=outline, width=width)


def rule_ornament(d, cx, y, half, color, r=4):
    d.line([(cx - half, y), (cx - r * 2 - 4, y)], fill=color, width=1)
    d.line([(cx + r * 2 + 4, y), (cx + half, y)], fill=color, width=1)
    diamond(d, cx, y, r, fill=color)
    diamond(d, cx - half - 6, y, 2, fill=color)
    diamond(d, cx + half + 6, y, 2, fill=color)


def corner_flourish(d, x, y, dx, dy, color, accent):
    # simple baroque corner: L bracket + leaf curls + diamond
    d.line([(x, y), (x + dx * 46, y)], fill=color, width=2)
    d.line([(x, y), (x, y + dy * 46)], fill=color, width=2)
    d.line([(x + dx * 8, y + dy * 8), (x + dx * 30, y + dy * 8)], fill=accent, width=1)
    d.line([(x + dx * 8, y + dy * 8), (x + dx * 8, y + dy * 30)], fill=accent, width=1)
    diamond(d, x + dx * 16, y + dy * 16, 4.2, fill=accent)
    d.arc([x + dx * 22 - 12, y + dy * 22 - 12, x + dx * 22 + 12, y + dy * 22 + 12],
          start=0 if dx > 0 and dy > 0 else (270 if dx > 0 else (90 if dy > 0 else 180)), end=180, fill=accent, width=1)


# ----------------------------------------------------------------------------- duotone cameo
def char_portrait(char_id, target_h, accent, ac_dark, ac_light, seed=0):
    'Return RGBA portrait (duotone engraved) cut to alpha bbox, scaled to target_h.'
    for cand in ('poses/idle.png', 'body.png'):
        p = os.path.join(CHARS, char_id, cand)
        if os.path.exists(p):
            break
    im = Image.open(p).convert('RGBA')
    a = np.asarray(im, dtype=np.float32) / 255.0
    al = a[..., 3]
    ys, xs = np.where(al > 0.04)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    crop = a[y0:y1, x0:x1]
    bh, bw = crop.shape[:2]
    sc = target_h / float(bh)
    tw, th = max(1, int(round(bw * sc))), max(1, int(round(bh * sc)))
    # premultiplied resize
    prem = crop[..., :3] * crop[..., 3:4]
    def rs(ch):
        return np.asarray(Image.fromarray(ch.astype(np.float32), 'F').resize((tw, th), Image.LANCZOS), dtype=np.float32)
    ra = np.clip(rs(crop[..., 3]), 0, 1)
    rp = np.clip(np.stack([rs(prem[..., i]) for i in range(3)], -1), 0, 1)
    rgb = np.where(ra[..., None] > 1e-4, rp / np.maximum(ra[..., None], 1e-4), 0)
    lum = rgb @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    # normalise luminance range inside the figure
    lo, hi = np.percentile(lum[ra > 0.5], 4), np.percentile(lum[ra > 0.5], 96)
    t = np.clip((lum - lo) / max(0.05, hi - lo), 0, 1) ** 0.82
    # 4-stop engraved ramp: ink -> accent dark -> accent light -> paper cream
    c0 = np.array([15, 11, 9], np.float32) / 255.0
    c1 = np.array(ac_dark, np.float32) / 255.0 * 0.85
    c2 = np.array(accent, np.float32) / 255.0 * 1.15
    c3 = np.array([244, 234, 210], np.float32) / 255.0
    def seg(a0, a1, t0, t1):
        u = np.clip((t - t0) / (t1 - t0), 0, 1)
        return a0 + (a1 - a0) * u[..., None]
    out = seg(c0, c1, 0.0, 0.34)
    out = np.where((t >= 0.34)[..., None], seg(c1, c2, 0.34, 0.68), out)
    out = np.where((t >= 0.68)[..., None], seg(c2, c3, 0.68, 1.0), out)
    # subtle colour variation from the source (keep 18% of original chroma)
    out = out * 0.86 + rgb * 0.14
    res = np.dstack([np.clip(out, 0, 1), ra[..., None]])
    return Image.fromarray((res * 255).astype(np.uint8), 'RGBA')


# placeholder emblems filled below
def _rga(c, a=255):
    return (int(c[0]), int(c[1]), int(c[2]), a)


def _tone(c, f):
    return (max(0, min(255, int(c[0] * f))), max(0, min(255, int(c[1] * f))), max(0, min(255, int(c[2] * f))))


def emblem_layer(key, accent, ac_dark, ac_light):
    'Drawn duotone emblems (RGBA, ~300x290) for the non-character posters.'
    cream = (240, 231, 210)
    dark = (16, 11, 9)
    em = Image.new('RGBA', (300, 300), (0, 0, 0, 0))
    d = ImageDraw.Draw(em)
    if key == 'doors':
        # side pillars
        for x0 in (14, 262):
            d.rectangle([x0, 52, x0 + 24, 272], fill=_rga(_tone(accent, 0.55)))
            d.rectangle([x0 + 3, 60, x0 + 21, 266], outline=_rga(ac_light), width=1)
            d.rectangle([x0 - 4, 44, x0 + 28, 56], fill=_rga(accent))
            d.rectangle([x0 - 5, 268, x0 + 29, 278], fill=_rga(accent))
        # arch lintel
        d.arc([16, 14, 284, 112], 180, 360, fill=_rga(accent), width=7)
        d.arc([25, 23, 275, 103], 180, 360, fill=_rga(ac_light), width=1)
        # two door leaves
        for (a, b) in ((54, 148), (152, 246)):
            d.rounded_rectangle([a, 54, b, 272], radius=26, fill=_rga(_tone(accent, 0.62)), outline=_rga(ac_light), width=2)
            d.rounded_rectangle([a + 10, 70, b - 10, 128], radius=14, outline=_rga(ac_light), width=1)
            d.rounded_rectangle([a + 10, 140, b - 10, 200], radius=6, outline=_rga(ac_light), width=1)
            d.rounded_rectangle([a + 10, 212, b - 10, 260], radius=6, outline=_rga(ac_light), width=1)
            # door knob
        d.ellipse([139, 158, 151, 170], fill=_rga(cream))
        d.ellipse([149, 158, 161, 170], fill=_rga(cream))
        # hanging plaque with 'АНТРАКТ'
        d.line([(120, 34), (120, 52)], fill=_rga(ac_light), width=2)
        d.line([(180, 34), (180, 52)], fill=_rga(ac_light), width=2)
        d.rounded_rectangle([94, 26, 206, 54], radius=5, fill=_rga(dark), outline=_rga(ac_light), width=2)
        try:
            f = font('georgiab.ttf', 15)
            draw_tracked(d, 150, 31, 'АНТРАКТ', f, cream, tracking=2.2)
        except Exception:
            pass
        # velvet rope with sag
        pts = []
        for i in range(61):
            t = i / 60.0
            x = 30 + 240 * t
            y = 138 + 62 * math.sin(math.pi * t)
            pts.append((x, y))
        d.line(pts, fill=_rga(_tone(accent, 0.9)), width=8, joint='curve')
        d.line(pts, fill=_rga(ac_light), width=2, joint='curve')
        for x in (30, 270):
            d.ellipse([x - 7, 132, x + 7, 146], fill=_rga(accent))
            for k in (-5, 0, 5):
                d.line([(x + k, 150), (x + k * 1.5, 196)], fill=_rga(ac_light), width=3)
            d.rectangle([x - 9, 192, x + 9, 204], fill=_rga(accent))
        # floor line
        d.line([(8, 286), (292, 286)], fill=_rga(_tone(ac_light, 0.7)), width=2)
    elif key == 'chair':
        # spotlight cone
        d.polygon([(136, 0), (164, 0), (256, 286), (44, 286)], fill=(240, 231, 210, 20))
        d.polygon([(143, 0), (157, 0), (206, 286), (94, 286)], fill=(240, 231, 210, 22))
        # hanging threads from above
        for (xa, xb, yb) in ((126, 150, 98), (145, 152, 92), (160, 156, 92), (176, 168, 100), (188, 196, 150)):
            d.line([(xa, 0), (xb, yb)], fill=_rga(cream, 190), width=1)
        # chair: back
        d.rounded_rectangle([104, 74, 196, 226], radius=30, fill=_rga(_tone(accent, 0.58)), outline=_rga(ac_light), width=3)
        d.rounded_rectangle([116, 88, 184, 202], radius=20, outline=_rga(ac_light), width=1)
        # tufting buttons
        for bx in (134, 150, 166):
            for byy in (120, 146, 172):
                d.ellipse([bx - 3, byy - 3, bx + 3, byy + 3], fill=_rga(ac_light))
        # '13' on the back
        f13 = font('georgiab.ttf', 30)
        d.text((150, 98), '13', font=f13, fill=_rga(cream), anchor='ma')
        # crest
        diamond(d, 150, 62, 9, fill=_rga(cream))
        # seat + arms
        d.rounded_rectangle([86, 224, 214, 250], radius=10, fill=_rga(accent), outline=_rga(ac_light), width=2)
        for x0 in (68, 200):
            d.rounded_rectangle([x0, 180, x0 + 32, 252], radius=14, fill=_rga(_tone(accent, 0.7)), outline=_rga(ac_light), width=2)
        # legs
        for x0 in (92, 192):
            d.rectangle([x0, 250, x0 + 16, 284], fill=_rga(_tone(accent, 0.5)), outline=_rga(ac_light), width=1)
        d.ellipse([60, 276, 240, 292], fill=(10, 8, 7, 130))
    elif key == 'dolls':
        # top control rail
        d.rounded_rectangle([14, 12, 286, 26], radius=6, fill=_rga(_tone(accent, 0.65)), outline=_rga(ac_light), width=2)
        for cx in (78, 150, 222):
            # strings
            for (xa, ya) in ((cx, 28), (cx - 40, 148), (cx + 40, 148)):
                d.line([(cx + (xa - cx) * 0.45, 28), (xa, ya)], fill=_rga(cream, 210), width=1)
            # head
            d.ellipse([cx - 21, 64, cx + 21, 112], fill=_rga(cream), outline=_rga(ac_light), width=2)
            # soot smeared face
            d.ellipse([cx - 15, 78, cx + 15, 106], fill=(24, 17, 13, 150))
            d.ellipse([cx - 8, 86, cx - 4, 90], fill=_rga(cream))
            d.ellipse([cx + 4, 86, cx + 8, 90], fill=_rga(cream))
            d.arc([cx - 6, 94, cx + 6, 104], 20, 160, fill=_rga(cream), width=2)
            # collar / body
            d.polygon([(cx - 22, 118), (cx + 22, 118), (cx + 30, 196), (cx - 30, 196)], fill=_rga(_tone(accent, 0.75)))
            d.line([(cx - 22, 118), (cx - 30, 196)], fill=_rga(ac_light), width=2)
            d.line([(cx + 22, 118), (cx + 30, 196)], fill=_rga(ac_light), width=2)
            # buttons
            for byy in (136, 156, 176):
                d.ellipse([cx - 3, byy - 3, cx + 3, byy + 3], fill=_rga(cream))
            # arms out (same angle for all)
            d.line([(cx - 24, 128), (cx - 44, 152)], fill=_rga(accent), width=7)
            d.line([(cx + 24, 128), (cx + 44, 152)], fill=_rga(accent), width=7)
            d.ellipse([cx - 49, 147, cx - 37, 159], fill=_rga(cream))
            d.ellipse([cx + 37, 147, cx + 49, 159], fill=_rga(cream))
            # legs
            d.line([(cx - 14, 196), (cx - 14, 256)], fill=_rga(accent), width=8)
            d.line([(cx + 14, 196), (cx + 14, 256)], fill=_rga(accent), width=8)
            d.ellipse([cx - 24, 252, cx - 4, 264], fill=_rga(ac_light))
            d.ellipse([cx + 4, 252, cx + 24, 264], fill=_rga(ac_light))
        d.line([(6, 286), (294, 286)], fill=_rga(_tone(ac_light, 0.7)), width=2)
    elif key == 'mic':
        # voice arcs
        for r in (32, 46, 60):
            d.arc([150 - r - 70, 110 - r, 150 - 70 + r, 110 + r], 120, 240, fill=_rga(ac_light, 170), width=2)
            d.arc([150 + 70 - r, 110 - r, 150 + 70 + r, 110 + r], -60, 60, fill=_rga(ac_light, 170), width=2)
        # stand
        d.ellipse([82, 270, 218, 294], fill=_rga(_tone(accent, 0.55)), outline=_rga(ac_light), width=2)
        d.line([(150, 196), (150, 280)], fill=_rga(accent), width=7)
        d.line([(150, 196), (150, 280)], fill=_rga(ac_light), width=2)
        d.ellipse([139, 184, 161, 206], fill=_rga(ac_dark), outline=_rga(ac_light), width=2)
        # mic capsule
        d.rounded_rectangle([106, 58, 194, 190], radius=42, fill=_rga(_tone(accent, 0.55)), outline=_rga(ac_light), width=3)
        # grille
        for gy in range(76, 170, 13):
            d.line([(122, gy), (178, gy)], fill=_rga(ac_light, 160), width=2)
        for gx in (132, 150, 168):
            d.line([(gx, 74), (gx, 178)], fill=_rga(ac_light, 80), width=1)
        # bandage wraps (diagonal cream strips)
        for i, (y0, wgt) in enumerate(((88, 26), (122, 20), (152, 22))):
            pts = [(102, y0 + 26), (150, y0), (198, y0 - 22), (198, y0 - 22 + wgt), (150, y0 + wgt), (102, y0 + 26 + wgt)]
            d.polygon(pts, fill=_rga((224, 211, 184)))
            d.line([pts[0], pts[1], pts[2]], fill=_rga(_tone(accent, 0.8)), width=1)
            d.line([pts[5], pts[4], pts[3]], fill=_rga(_tone(accent, 0.8)), width=1)
        # loose bandage tail
        d.polygon([(190, 116), (238, 150), (232, 168), (186, 140)], fill=_rga((224, 211, 184)))
        d.line([(190, 116), (238, 150)], fill=_rga(_tone(accent, 0.8)), width=1)
        d.line([(186, 140), (232, 168)], fill=_rga(_tone(accent, 0.8)), width=1)
        # small cross on the bandage
        d.line([(142, 102), (158, 102)], fill=_rga(accent), width=2)
        d.line([(150, 94), (150, 110)], fill=_rga(accent), width=2)
        d.line([(6, 286), (294, 286)], fill=_rga(_tone(ac_light, 0.7)), width=2)
    else:
        return None
    return em

def arch_mask(y_top=256, y_bot=560, half_w=150, cx=384):
    k = 2
    im = Image.new('L', (W * k, H * k), 0)
    d = ImageDraw.Draw(im)
    r = half_w * k
    d.ellipse([(cx - half_w) * k, y_top * k, (cx + half_w) * k, (y_top + 2 * half_w) * k], fill=255)
    d.rectangle([(cx - half_w) * k, (y_top + half_w) * k, (cx + half_w) * k, y_bot * k], fill=255)
    return np.asarray(im.resize((W, H), Image.LANCZOS), dtype=np.float32) / 255.0


# ----------------------------------------------------------------------------- template pieces
def make_medallion(img_arr, am, art, accent, ac_dark, ac_light, seed, med_top=252, med_bot=532):
    'img_arr: float HxWx3; am: arch mask; returns img_arr with medallion painted (before arch frame).'
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cy = (med_top + med_bot) * 0.5 + 6.0
    glow = np.exp(-(((xx - 384) / 175.0) ** 2 + ((yy - cy) / 180.0) ** 2))
    grain = noise2((H, W), 3.0, seed + 51, 2, 0.5)
    fill = np.array([17, 12, 10], np.float32)[None, None, :] * 1.0
    fill = fill + np.array(accent, np.float32)[None, None, :] * (0.36 * glow[..., None])
    fill = fill + np.array(ac_light, np.float32)[None, None, :] * (0.10 * np.clip(glow - 0.5, 0, 1)[..., None])
    fill += grain[..., None] * 4.0
    fill = np.clip(fill, 0, 255)
    layer = fill.copy()
    if art[0] == 'char':
        target_h = med_bot - med_top - 8
        pt = char_portrait(art[1], target_h, accent, ac_dark, ac_light)
        pw, ph = pt.size
        px = 384 - pw // 2
        py = med_bot - 8 - ph
        arr = np.asarray(pt, dtype=np.float32) / 255.0
        x0, x1 = max(0, px), min(W, px + pw)
        y0, y1 = max(0, py), min(H, py + ph)
        sub = arr[y0 - py:y1 - py, x0 - px:x1 - px]
        if x1 > x0 and y1 > y0:
            layer[y0:y1, x0:x1] = layer[y0:y1, x0:x1] * (1 - sub[..., 3:4]) + sub[..., :3] * sub[..., 3:4] * 255.0
    else:
        em = emblem_layer(art[1], accent, ac_dark, ac_light)
        if em is not None:
            eh = med_bot - med_top - 8
            ew = 276
            sc = min(eh / float(em.height), ew / float(em.width))
            if sc < 1.0:
                em = em.resize((max(1, int(em.width * sc)), max(1, int(em.height * sc))), Image.LANCZOS)
            arr = np.asarray(em.convert('RGBA'), dtype=np.float32) / 255.0
            ex = 384 - arr.shape[1] // 2
            ey = med_bot - 8 - arr.shape[0]
            layer[ey:ey + arr.shape[0], ex:ex + arr.shape[1]] = (
                layer[ey:ey + arr.shape[0], ex:ex + arr.shape[1]] * (1 - arr[..., 3:4])
                + arr[..., :3] * arr[..., 3:4] * 255.0)
    out = img_arr * (1 - am[..., None]) + layer * am[..., None]
    return out

def draw_arch_frame(d, top, bot, hw, cx, accent, ac_light, ink):
    # outer thick accent arch + hairline + bottom rule
    d.arc([cx - hw, top, cx + hw, top + 2 * hw], 180, 360, fill=accent, width=5)
    d.line([(cx - hw, top + hw), (cx - hw, bot)], fill=accent, width=5)
    d.line([(cx + hw, top + hw), (cx + hw, bot)], fill=accent, width=5)
    d.line([(cx - hw, bot), (cx + hw, bot)], fill=accent, width=5)
    i = 8
    d.arc([cx - hw + i, top + i, cx + hw - i, top + 2 * hw - i], 180, 360, fill=ac_light, width=1)
    d.line([(cx - hw + i, top + hw), (cx - hw + i, bot - i)], fill=ac_light, width=1)
    d.line([(cx + hw - i, top + hw), (cx + hw - i, bot - i)], fill=ac_light, width=1)
    d.line([(cx - hw + i, bot - i), (cx + hw - i, bot - i)], fill=ac_light, width=1)
    # keystone diamond at the apex
    diamond(d, cx, top + 2, 7.5, fill=accent)
    diamond(d, cx, top + 2, 3.2, fill=ac_light)


HEAD2 = {'intermission': ['ПРОСИМ ОСТАВАТЬСЯ', 'НА МЕСТАХ'],
         'box13': ['ТОЛЬКО ДЛЯ', 'ПОЧЁТНЫХ ГОСТЕЙ']}


def draw_title_block(d, t, accent, ink):
    cx = W // 2
    fk, sk = fit_font('pala.ttf', t['kicker'].upper(), 600, 32, 20, tracking=4.5)
    y = 120
    kw = text_width(fk, t['kicker'].upper(), 4.5)
    draw_tracked(d, cx, y, t['kicker'].upper(), fk, accent, tracking=4.5)
    boxes = {'kicker': dict(text=t['kicker'].upper(), x0=cx - kw / 2, x1=cx + kw / 2, y0=y, y1=y + sk, size=sk), 'head': []}
    y += sk + 8
    head = t['head'].upper()
    lines = HEAD2.get(t['id'])
    if lines:
        size = 74
        while size > 36:
            f = font('georgiab.ttf', size)
            if max(text_width(f, l, 0.5) for l in lines) <= 620:
                break
            size -= 1
        fh = font('georgiab.ttf', size)
        for ln in lines:
            w = text_width(fh, ln, 0.5)
            draw_tracked(d, cx, y, ln, fh, ink, tracking=0.5)
            boxes['head'].append(dict(text=ln, x0=cx - w / 2, x1=cx + w / 2, y0=y, y1=y + size, size=size))
            y += int(round(size * 1.03))
        return y + 10, 2, boxes
    fh, sh = fit_font('georgiab.ttf', head, 652, 76, 40, tracking=0.5)
    w = text_width(fh, head, 0.5)
    draw_tracked(d, cx, y, head, fh, ink, tracking=0.5)
    boxes['head'].append(dict(text=head, x0=cx - w / 2, x1=cx + w / 2, y0=y, y1=y + sh, size=sh))
    y += sh
    return y + 10, 1, boxes

def draw_header(d, t, act, accent, ink, ink_soft, ac_light):
    cx = W // 2
    fh = font('pala.ttf', 25)
    # flanking rules for the theatre name
    name = 'КУКОЛЬНЫЙ ТЕАТРЪ'
    tw = text_width(fh, name, 5.6)
    draw_tracked(d, cx, 46, name, fh, ink, tracking=5.6)
    for sgn in (-1, 1):
        x0 = cx + sgn * (tw * 0.5 + 16)
        x1 = cx + sgn * 250
        d.line([(x0, 63), (x1, 63)], fill=ink_soft, width=1)
        diamond(d, x0 + sgn * 7, 63, 2.6, fill=accent)
        diamond(d, x1 + sgn * 4, 63, 2.0, fill=accent)
    # season line
    fs = font('georgiai.ttf', 18)
    draw_tracked(d, cx, 81, t['season'], fs, accent, tracking=3.2)
    # corners: number + act
    fnum = font('georgiab.ttf', 16)
    d.text((62, 50), '№ %d' % (IDS.index(t['id']) + 1), font=fnum, fill=ink)
    d.text((W - 55, 50), ACT_NAME[act].replace('Ъ', ''), font=fnum, fill=ink, anchor='ra')
    d.line([(48, 86), (120, 86)], fill=ink_soft, width=1)
    d.line([(W - 120, 86), (W - 48, 86)], fill=ink_soft, width=1)
    # header rule with ornament
    rule_ornament(d, cx, 108, 250, ink_soft, 3.5)


def draw_frame(d, accent, ac_light, ink):
    d.rectangle([40, 30, W - 40, H - 30], outline=ink, width=2)
    d.rectangle([46, 36, W - 46, H - 36], outline=accent, width=1)
    for (x, y, dx, dy) in [(46, 36, 1, 1), (W - 46, 36, -1, 1), (46, H - 36, 1, -1), (W - 46, H - 36, -1, -1)]:
        corner_flourish(d, x, y, dx, dy, ink, accent)


def draw_body(d, t, ink_soft, accent, y):
    cx = W // 2
    f = font('pala.ttf', 20)
    boxes = []
    for i, ln in enumerate(t['official']):
        is_rule = ln.startswith('Детям и куклам')
        ff = font('palai.ttf', 19) if is_rule else f
        col = accent if is_rule else ink_soft
        for wl in wrap_lines(ln, ff, 600):
            w = text_width(ff, wl, 0.0)
            draw_tracked(d, cx, y, wl, ff, col, tracking=0.0)
            boxes.append(dict(text=wl, x0=cx - w / 2, x1=cx + w / 2, y0=y, y1=y + 23, size=19 if is_rule else 20, rule=is_rule))
            y += 27
        if i < len(t['official']) - 1:
            y += 1
    return y, boxes

def draw_hidden_slip(base_img, t, accent, ac_dark, ac_light, ink, deg, seed, cx=384, cy=None):
    'Torn darker slip with the handwriting truth, slightly rotated, alpha-composited.'
    sw, sh = 632, 108
    rng = np.random.default_rng(seed + 601)
    ys = np.arange(sh, dtype=np.float32)
    xs = np.arange(sw, dtype=np.float32)
    top = 6.0 + smooth1d(sw, seed + 611, 22, 3.2, 0.8)
    bot = (sh - 6.0) + smooth1d(sw, seed + 612, 24, 3.2, 0.8)
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    m = (yy >= top[None, :]) & (yy <= bot[None, :])
    ma = np.asarray(Image.fromarray((m * 255).astype(np.uint8), 'L').filter(ImageFilter.GaussianBlur(0.7)), dtype=np.float32) / 255.0
    slip_rgb = np.empty((sh, sw, 3), np.float32)
    slip_rgb[:] = np.array([216, 201, 170], np.float32)
    n = noise2((sh, sw), 60, seed + 613, 2, 0.5)
    ng = noise2((sh, sw), 2.0, seed + 614, 1)
    slip_rgb *= (1 + 0.05 * n[..., None])
    slip_rgb += ng[..., None] * 2.5
    slip = Image.fromarray(np.clip(slip_rgb, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')
    ds = ImageDraw.Draw(slip)
    lab = 'ИЗ-ПОД ОТОРВАННОГО КРАЯ'
    fl = font('pala.ttf', 11)
    draw_tracked(ds, sw // 2, 12, lab, fl, ac_dark, tracking=3.2)
    ds.line([(sw // 2 - 90, 26), (sw // 2 + 90, 26)], fill=ac_dark, width=1)
    fq, _ = fit_font('Inkfree.ttf', t['quote'], sw - 70, 25, 17)
    lines = wrap_lines(t['quote'], fq, sw - 70)
    qy = 30
    for ln in lines:
        draw_tracked(ds, sw // 2, qy, ln, fq, ink, 0.0)
        qy += 29
    arr = np.asarray(slip, dtype=np.float32).copy()
    arr[..., 3] *= ma
    slip = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')
    slip = slip.rotate(1.1, resample=Image.BICUBIC, expand=True)
    if cy is None:
        cy = 700
    base_img.alpha_composite(slip, (cx - slip.width // 2, cy - slip.height // 2))
    return cy + slip.height // 2


def draw_footer(d, t, act, accent, ac_dark, ac_light, ink, ink_soft, idx):
    cx = W // 2
    y = 822
    rule_ornament(d, cx, y, 280, ink_soft, 3.5)
    fbig = font('georgiab.ttf', 30)
    draw_tracked(d, cx, 842, 'ЦЕНА: ДУШИ', fbig, accent, tracking=3.0)
    fsm = font('pala.ttf', 12)
    draw_tracked(d, cx, 886, 'БИЛЕТЫ ПРОДАЮТСЯ ТОЛЬКО ВЪ ФОЙЕ', fsm, ink_soft, tracking=2.6)
    # round seal left
    sx, sy, r = 96, 918, 36
    d.ellipse([sx - r, sy - r, sx + r, sy + r], outline=accent, width=3)
    d.ellipse([sx - r + 5, sy - r + 5, sx + r - 5, sy + r - 5], outline=accent, width=1)
    fseal = font('georgiab.ttf', 21)
    d.text((sx, sy - 13), 'КТ', font=fseal, fill=accent, anchor='ma')
    d.text((sx, sy + 8), t['season'].split()[-1], font=font('pala.ttf', 10), fill=accent, anchor='ma')
    # right round stamp: act
    sx2, sy2, r2 = W - 96, 918, 36
    d.ellipse([sx2 - r2, sy2 - r2, sx2 + r2, sy2 + r2], outline=accent, width=3)
    d.ellipse([sx2 - r2 + 5, sy2 - r2 + 5, sx2 + r2 - 5, sy2 + r2 - 5], outline=accent, width=1)
    fa = font('georgiab.ttf', 15)
    d.text((sx2, sy2 - 12), ACT_NAME[act], font=fa, fill=accent, anchor='ma')
    d.text((sx2, sy2 + 7), 'ЯВЛЕНИЕ %d' % (idx + 1), font=font('pala.ttf', 9), fill=accent, anchor='ma')
    # colophon
    fc = font('pala.ttf', 10)
    draw_tracked(d, cx, 962, 'ЛИТОГРАФИЯ № 4 · ФОЙЕ · ' + t['season'], fc, ink_soft, tracking=2.2)


def build_poster(pid, texts, out_dir, proto=False):
    torn = pid.endswith('_torn')
    base = pid[:-5] if torn else pid
    t = texts[base]
    idx = IDS.index(base)
    act = ACT[base]
    deg = TORN_DEG[pid] if torn else DEG[base]
    accent = ACCENT[act]
    ac_dark = ACCENT_DARK[act]
    ac_light = ACCENT_LIGHT[act]
    seed = 4000 + idx * 137 + (555 if torn else 0)
    alpha = paper_alpha(seed, deg, torn)
    arr = paper_rgb(seed, deg)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')
    d = ImageDraw.Draw(img)
    # --- frame + header first (title metrics decide the arch position)
    draw_frame(d, accent, ac_light, INK)
    draw_header(d, t, act, accent, INK, INK_SOFT, ac_light)
    ty, nlines, tboxes = draw_title_block(d, t, accent, INK)
    arch_h = 250 if nlines == 2 else 280
    hw = 142
    med_top = int(round(ty + 14))
    med_bot = med_top + arch_h
    am = arch_mask(med_top, med_bot, hw, 384)
    arr2 = make_medallion(np.asarray(img.convert('RGB'), dtype=np.float32), am, ART[base], accent, ac_dark, ac_light, seed, med_top, med_bot)
    img = Image.fromarray(np.clip(arr2, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')
    d = ImageDraw.Draw(img)
    draw_arch_frame(d, med_top, med_bot, hw, 384, accent, ac_light, INK)
    # --- official body text under the medallion
    by, bboxes = draw_body(d, t, INK_SOFT, accent, med_bot + 30)
    # divider before slip
    rule_ornament(d, 384, by + 2, 200, INK_SOFT, 3.0)
    # --- hidden slip
    endy = draw_hidden_slip(img, t, accent, ac_dark, ac_light, INK, deg, seed, cx=384, cy=by + 68)
    d = ImageDraw.Draw(img)
    draw_footer(d, t, act, accent, ac_dark, ac_light, INK, INK_SOFT, idx)
    # --- degradation marks (red pencil, needles, threads, censor bars, burns)
    geom = dict(arch=(med_top, med_bot), title=tboxes, body=bboxes, by=by, slip_cy=by + 68)
    BUILD_SHAPES[pid] = {'headline_boxes': [dict(text=b['text'], x0=round(b['x0'], 1), x1=round(b['x1'], 1), y0=round(b['y0'], 1), y1=round(b['y1'], 1)) for b in tboxes['head']]}
    img = apply_degradation(img, base, deg, torn, seed, accent, ac_dark, ac_light, geom)
    # --- final clip by torn alpha
    out = np.asarray(img, dtype=np.float32).copy()
    out[..., 3] = np.minimum(out[..., 3], alpha * 255.0)
    out8 = np.clip(np.rint(out), 0, 255).astype(np.uint8)
    res = Image.fromarray(out8, 'RGBA')
    path = os.path.join(out_dir, pid + '.png')
    res.save(path, optimize=True)
    print('built', pid, res.size, 'deg', deg, '->', path)
    return path


# ----------------------------------------------------------------------------- degradation marks
RED = (176, 34, 28)
THREAD = (52, 38, 28)


def _rot_text(ov, text, cx, cy, size=26, angle=-4, fill=RED, fname='Inkfree.ttf'):
    f = font(fname, size)
    w = int(text_width(f, text)) + 16
    h = size + 18
    tmp = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    td.text((8, 2), text, font=f, fill=fill + (240,))
    tmp = tmp.rotate(angle, expand=True, resample=Image.BICUBIC)
    ov.alpha_composite(tmp, (int(cx - tmp.width / 2), int(cy - tmp.height / 2)))


def _wob(pts, amp, seed):
    rng = np.random.default_rng(seed)
    return [(x + rng.uniform(-amp, amp), y + rng.uniform(-amp, amp)) for x, y in pts]


def _underline(od, x0, x1, y, seed=0, width=3):
    mid = (x0 + x1) * 0.5
    od.line(_wob([(x0, y), (mid, y + 2.0), (x1, y - 1.5)], 1.6, seed), fill=RED + (235,), width=width, joint='curve')
    od.line(_wob([(x0 + 5, y + 5), (x1 - 3, y + 3)], 1.2, seed + 1), fill=RED + (170,), width=1)


def _strike(od, x0, x1, y, seed=0):
    od.line(_wob([(x0, y), ((x0 + x1) / 2, y - 1), (x1, y + 1)], 1.3, seed), fill=RED + (232,), width=3)


def _ellipse_pts(x0, y0, x1, y1, pad, n=56):
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    rx, ry = (x1 - x0) / 2 + pad, (y1 - y0) / 2 + pad
    return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _circle(od, x0, y0, x1, y1, seed=0, pad=8):
    pts = _ellipse_pts(x0, y0, x1, y1, pad)
    rng = np.random.default_rng(seed)
    pts = [(x + rng.uniform(-1.6, 1.6), y + rng.uniform(-1.6, 1.6)) for x, y in pts]
    od.line(pts + [pts[0]], fill=RED + (230,), width=3, joint='curve')
    pts2 = _ellipse_pts(x0, y0, x1, y1, pad + 5)
    od.line(pts2[20:46], fill=RED + (170,), width=1)


def _arrow(od, x0, y0, x1, y1, seed=0):
    od.line(_wob([(x0, y0), (x1, y1)], 1.2, seed), fill=RED + (230,), width=3)
    ang = math.atan2(y1 - y0, x1 - x0)
    for da in (2.55, -2.55):
        od.line([(x1, y1), (x1 + 15 * math.cos(ang + da), y1 + 15 * math.sin(ang + da))], fill=RED + (230,), width=3)


def _needle(od, x, y):
    od.ellipse([x - 4.5, y - 4.5, x + 4.5, y + 4.5], outline=(240, 228, 200, 70), width=1)
    od.ellipse([x - 2.4, y - 2.4, x + 2.4, y + 2.4], fill=(26, 18, 14, 245))


def _thread(od, pts, width=2, color=THREAD, alpha=235):
    od.line(pts, fill=color + (alpha,), width=width, joint='curve')


def _stitch(od, x0, y0, x1, y1, n=12, dash=14, width=3, seed=0, color=THREAD):
    rng = np.random.default_rng(seed)
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    px, py = -uy, ux
    # faint seam line
    od.line(_wob([(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2), (x1, y1)], 1.2, seed), fill=color + (120,), width=1)
    for i in range(n):
        t = (i + 0.5) / n
        cx = x0 + dx * t + rng.uniform(-1.5, 1.5)
        cy = y0 + dy * t + rng.uniform(-1.5, 1.5)
        h = dash * rng.uniform(0.8, 1.2) * 0.5
        od.line([(cx - px * h, cy - py * h), (cx + px * h, cy + py * h)], fill=color + (245,), width=width)
    for (hx, hy) in ((x0, y0), (x1, y1)):
        od.ellipse([hx - 2.6, hy - 2.6, hx + 2.6, hy + 2.6], fill=(26, 18, 14, 245))


def _censor_bar(ov, x0, y0, x1, y1, seed=0, angle=0.0, label='ЦЕНЗУРА', small=False):
    w = int(max(40, x1 - x0))
    h = int(max(18, y1 - y0))
    rng = np.random.default_rng(seed + 900)
    bar = Image.new('RGBA', (w + 24, h + 14), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bar)
    xa, xb = 10, w + 14
    ya, yb = 6, h + 8
    top = [(xa + (xb - xa) * t, ya + rng.uniform(-1.2, 1.2)) for t in np.linspace(0, 1, 9)]
    bot = [(xb - (xb - xa) * t, yb + rng.uniform(-1.2, 1.2)) for t in np.linspace(0, 1, 9)]
    left = [(xa + rng.uniform(-3, 2), ya + (yb - ya) * t) for t in np.linspace(0.1, 0.9, 6)]
    right = [(xb + rng.uniform(-2, 3), ya + (yb - ya) * t) for t in np.linspace(0.1, 0.9, 6)]
    bd.polygon(top + right + bot + left, fill=(22, 18, 16, 252))
    bd.line(top, fill=(64, 52, 40, 220), width=1)
    bd.line(bot, fill=(64, 52, 40, 220), width=1)
    try:
        fl = font('pala.ttf', 10 if not small else 9)
        draw_tracked(bd, (xa + xb) / 2, (ya + yb) / 2 - 7, label, fl, (206, 190, 158, 205), tracking=2.4)
    except Exception:
        pass
    bar = bar.rotate(angle, expand=True, resample=Image.BICUBIC)
    ov.alpha_composite(bar, (int(x0 - 12), int(y0 - 7)))


def _burn(arr, cx, cy, rx, ry=None, seed=0, strength=0.9):
    if ry is None:
        ry = rx
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    n = noise2((H, W), 22, seed + 320, 2, 0.6)
    dd = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2) + 0.12 * n
    m = np.clip(1.0 - dd, 0, 1)
    m = m * m * (3 - 2 * m)
    arr *= (1.0 - strength * m)[..., None]
    ring = np.clip(1.0 - np.abs(dd - 0.86) / 0.16, 0, 1)
    arr += np.array([92, 52, 22], np.float32)[None, None, :] * (0.5 * np.clip(ring * m * 1.2, 0, 1))[..., None]
    return arr


def _word_box(box, word, fname='georgiab.ttf', tracking=0.5):
    s = box['text']
    i = s.find(word)
    if i < 0:
        return None
    f = font(fname, int(round(box['size'])))
    def tw(t):
        return sum(f.getlength(c) for c in t) + tracking * len(t)
    x0 = box['x0'] + tw(s[:i])
    x1 = box['x0'] + tw(s[:i + len(word)])
    return (x0, box['y0'], x1, box['y1'])

def apply_degradation(img, base, deg, torn, seed, accent, ac_dark, ac_light, geom):
    if deg == 0 and not torn:
        return img
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    arr = np.asarray(img.convert('RGB'), dtype=np.float32).copy()
    at, ab = geom['arch']
    kick = geom['title']['kicker']
    hs = geom['title']['head']
    bd = geom['body']

    def bi(sub):
        for i, b in enumerate(bd):
            if sub in b['text']:
                return i
        return None

    if base == 'kris' and torn:
        _underline(od, kick['x0'] + 30, kick['x1'] - 20, kick['y1'] + 3, seed + 1)
        _rot_text(ov, 'он не моргает', 618, 338, 28, -5)
        _arrow(od, 560, 332, 505, 308, seed + 2)
        _needle(od, 662, 128)
        _thread(od, [(662, 128), (677, 158), (670, 194)])
        _needle(od, 670, 194)
        _needle(od, 88, 290)
        _thread(od, [(88, 290), (100, 322), (92, 350)])
    elif base == 'workshop':
        wb = _word_box(hs[0], 'БОЛИ')
        if wb:
            _underline(od, wb[0], wb[2], wb[3] + 2, seed + 1)
        _rot_text(ov, 'не бывает', 614, 334, 28, -4)
        _arrow(od, 558, 334, 496, 306, seed + 2)
        _needle(od, 650, 620)
        _thread(od, [(650, 620), (660, 654), (648, 690)])
        _needle(od, 648, 690)
        _needle(od, 84, 700)
    elif base == 'richter':
        wb = _word_box(kick, 'ТИШИНЫ', 'pala.ttf', 4.5)
        if wb:
            _underline(od, wb[0], wb[2], wb[3] + 3, seed + 1)
        _rot_text(ov, 'громче!', 630, 340, 30, -5)
        for (x, y) in [(706, 560), (690, 600), (706, 640), (692, 680), (704, 720)]:
            _needle(od, x, y)
        _thread(od, [(706, 560), (690, 600), (706, 640), (692, 680), (704, 720)], 2)
        arr = _burn(arr, 78, 786, 46, 50, seed + 7, 0.85)
    elif base == 'bonnie' and not torn:
        wb = _word_box(hs[0], 'ОМЕРЗИТЕЛЬНЫЙ')
        if wb:
            _circle(od, wb[0], wb[1], wb[2], wb[3], seed + 1, 7)
        _rot_text(ov, 'не смешно', 622, 336, 28, 4)
        for (x, y) in [(690, 560), (700, 610), (688, 660)]:
            _needle(od, x, y)
        _thread(od, [(690, 560), (700, 610), (688, 660), (694, 700)])
        arr = _burn(arr, 684, 748, 40, 42, seed + 7, 0.8)
    elif base == 'bonnie' and torn:
        wb = _word_box(hs[0], 'ОМЕРЗИТЕЛЬНЫЙ')
        if wb:
            _circle(od, wb[0], wb[1], wb[2], wb[3], seed + 1, 7)
        _rot_text(ov, 'не смешно', 622, 336, 28, 4)
        i = bi('Жонглирование')
        if i is not None:
            _censor_bar(ov, bd[i]['x0'] - 8, bd[i]['y0'] - 3, bd[i]['x1'] + 8, bd[i]['y1'] + 3, seed + 3, -0.8)
        _stitch(od, 268, 392, 500, 380, 11, 16, 3, seed + 5)
        for (x, y) in [(690, 560), (700, 610), (688, 660), (84, 620), (350, 250)]:
            _needle(od, x, y)
        _thread(od, [(690, 560), (700, 610), (688, 660), (694, 700)])
        _thread(od, [(84, 620), (100, 650), (92, 688)])
        arr = _burn(arr, 684, 748, 44, 46, seed + 7, 0.85)
        arr = _burn(arr, 80, 600, 28, 32, seed + 8, 0.7)
    elif base == 'intermission':
        wb = _word_box(kick, 'ПРОДЛЁН', 'pala.ttf', 4.5)
        if wb:
            _strike(od, wb[0], wb[2], (wb[1] + wb[3]) / 2 + 6, seed + 1)
        _rot_text(ov, 'НАВСЕГДА', 624, 360, 30, -4)
        _arrow(od, 575, 344, 510, 300, seed + 2)
        i = bi('Двери фойе')
        if i is not None:
            _censor_bar(ov, bd[i]['x0'] - 10, bd[i]['y0'] - 3, bd[i]['x1'] + 10, bd[i]['y1'] + 3, seed + 3, -0.6)
        _stitch(od, 270, 400, 500, 400, 11, 14, 3, seed + 5)
        for (x, y) in [(686, 560), (700, 620), (690, 680)]:
            _needle(od, x, y)
        _thread(od, [(686, 560), (700, 620), (690, 680), (696, 710)])
        arr = _burn(arr, 652, 716, 42, 44, seed + 7, 0.85)
    elif base == 'box13':
        _underline(od, kick['x0'], kick['x1'], kick['y1'] + 3, seed + 1)
        _rot_text(ov, 'он всё ещё здесь', 622, 336, 24, -3)
        i = bi('подлежит')
        if i is not None:
            _censor_bar(ov, bd[i]['x0'] - 20, bd[i]['y0'] - 3, bd[i]['x1'] + 20, bd[i]['y1'] + 3, seed + 3, 0.8)
        for (x, y) in [(340, 382), (430, 382), (350, 466), (425, 466)]:
            _needle(od, x, y)
        for (x, y), (tx, ty) in zip([(340, 382), (430, 382), (350, 466), (425, 466)],
                                    [(350, 300), (422, 300), (365, 300), (440, 300)]):
            _thread(od, [(x, y), ((x + tx) / 2, (y + ty) / 2 - 12), (tx, ty)])
        _needle(od, 680, 600)
        _thread(od, [(680, 600), (690, 640), (682, 680)])
        arr = _burn(arr, 86, 640, 34, 40, seed + 7, 0.8)
    elif base == 'soulless':
        _stitch(od, 252, 362, 514, 352, 12, 15, 3, seed + 5)
        i = bi('Труппа работает')
        if i is not None:
            _censor_bar(ov, bd[i]['x0'] - 12, bd[i]['y0'] - 3, bd[i]['x1'] + 12, bd[i]['y1'] + 3, seed + 3, -0.7)
        _rot_text(ov, 'ноль?', 640, 336, 32, -4)
        _underline(od, hs[0]['x0'] + 30, hs[0]['x1'] - 30, hs[0]['y1'] + 5, seed + 1)
        for (x, y) in [(682, 560), (694, 610), (684, 660)]:
            _needle(od, x, y)
        _thread(od, [(682, 560), (694, 610), (684, 660), (690, 700)])
        arr = _burn(arr, 660, 742, 40, 42, seed + 7, 0.85)
    elif base == 'shadow':
        _needle(od, 300, 232)
        _thread(od, [(300, 232), (325, 265), (350, 300)])
        _needle(od, 350, 300)
        _needle(od, 470, 232)
        _thread(od, [(470, 232), (445, 268), (425, 300)])
        _needle(od, 425, 300)
        _needle(od, 362, 388)
        _needle(od, 412, 430)
        _thread(od, [(362, 388), (390, 420), (412, 430)])
        i = bi('Смотрите')
        if i is not None:
            _censor_bar(ov, 372, bd[i]['y0'] - 3, bd[i]['x1'] + 10, bd[i]['y1'] + 3, seed + 3, -0.8)
        _rot_text(ov, 'не прав', 636, 336, 32, -5)
        _needle(od, 682, 590)
        _thread(od, [(682, 590), (694, 630), (684, 672)])
        arr = _burn(arr, 656, 742, 40, 42, seed + 7, 0.85)
    elif base == 'voice':
        _stitch(od, 306, 388, 462, 388, 10, 15, 3, seed + 5)
        i = bi('Открытый микрофон')
        if i is not None:
            _censor_bar(ov, bd[i]['x0'] - 10, bd[i]['y0'] - 3, bd[i]['x1'] + 10, bd[i]['y1'] + 3, seed + 3, 0.7)
        i = bi('маске')
        if i is not None:
            _censor_bar(ov, bd[i]['x0'] - 22, bd[i]['y0'] - 3, bd[i]['x1'] + 22, bd[i]['y1'] + 3, seed + 4, -1.0)
        _rot_text(ov, 'а зритель?', 630, 336, 27, -4)
        _underline(od, hs[0]['x0'] + 24, hs[0]['x1'] - 24, hs[0]['y1'] + 5, seed + 1)
        for (x, y) in [(300, 250), (468, 250), (680, 590), (694, 640), (84, 540)]:
            _needle(od, x, y)
        _thread(od, [(300, 250), (330, 290), (360, 330)])
        _thread(od, [(468, 250), (440, 290), (420, 330)])
        _thread(od, [(680, 590), (694, 640), (686, 680)])
        arr = _burn(arr, 700, 780, 30, 32, seed + 7, 0.85)
        arr = _burn(arr, 80, 540, 28, 32, seed + 8, 0.7)
    elif base == 'bow':
        _stitch(od, 252, 372, 516, 360, 13, 15, 3, seed + 5)
        _stitch(od, 268, 480, 502, 306, 11, 14, 3, seed + 6)
        for sub in ('Грандиозный', 'Режиссёр лично'):
            i = bi(sub)
            if i is not None:
                _censor_bar(ov, bd[i]['x0'] - 10, bd[i]['y0'] - 3, bd[i]['x1'] + 10, bd[i]['y1'] + 3, seed + 3 + 1, -0.5)
        _censor_bar(ov, 110, geom['slip_cy'] - 32, 660, geom['slip_cy'] - 2, seed + 9, 0.8)
        _rot_text(ov, 'сезон не закрыт', 624, 332, 25, -5)
        _underline(od, hs[0]['x0'] + 18, hs[0]['x1'] - 18, hs[0]['y1'] + 5, seed + 1)
        for (x, y) in [(300, 282), (470, 288), (340, 500), (430, 500), (680, 560), (690, 620), (80, 700)]:
            _needle(od, x, y)
        _thread(od, [(300, 282), (330, 330), (400, 400), (470, 288)])
        _thread(od, [(340, 500), (390, 430), (430, 500)])
        _thread(od, [(680, 560), (690, 620), (684, 660)])
        arr = _burn(arr, 80, 600, 34, 38, seed + 7, 0.85)
        arr = _burn(arr, 660, 730, 40, 42, seed + 8, 0.9)

    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')
    out.alpha_composite(ov)
    return out



# ----------------------------------------------------------------------------- finalisation: backup, manifest, sheet, notes
BACKUP_ROOT = os.path.join(ROOT, 'Tools', 'art_redesign', 'phase6_backup')


def ensure_backup():
    os.makedirs(BACKUP, exist_ok=True)
    gi = os.path.join(BACKUP_ROOT, '.gitignore')
    if not os.path.exists(gi):
        with open(gi, 'w', encoding='utf-8', newline='\n') as f:
            f.write('# phase6 local backups - not for commit\n*\n!.gitignore\n')
    copied = 0
    for name in sorted(os.listdir(OUT_POSTERS)):
        if not name.lower().endswith('.png'):
            continue
        srcp = os.path.join(OUT_POSTERS, name)
        dstp = os.path.join(BACKUP, name)
        if not os.path.exists(dstp):
            shutil.copyfile(srcp, dstp)
            copied += 1
    print('backup: kept in', BACKUP, '(new copies:', copied, ')')


def validate_outputs(manifest, texts):
    problems = []
    for m in manifest['posters']:
        pth = os.path.join(OUT_POSTERS, m['file'])
        im = Image.open(pth)
        if im.size != (768, 1024) or im.mode != 'RGBA':
            problems.append('%s: %s %s' % (m['file'], im.size, im.mode))
        a = np.asarray(im)[..., 3]
        corners = [int(a[0, 0]), int(a[0, -1]), int(a[-1, 0]), int(a[-1, -1])]
        if any(c > 0 for c in corners):
            problems.append('%s: corner alpha %s' % (m['file'], corners))
        m['corners_alpha'] = corners
        m['transparent_pct'] = round(float((a < 16).mean() * 100.0), 1)
        m['opaque_pct'] = round(float((a > 240).mean() * 100.0), 1)
        # headline inside frame (46..722) and not censored
        for hb in m['headline_boxes']:
            if hb['x0'] < 48 or hb['x1'] > 720:
                problems.append('%s: headline outside frame %s' % (m['file'], hb['text']))
        # season must be present in the texts and in the manifest
        if m['season'] != texts[m['base']]['season']:
            problems.append('%s: season mismatch' % m['file'])
        if m['title_kicker'] != texts[m['base']]['kicker'] or m['title_head'] != texts[m['base']]['head']:
            problems.append('%s: title mismatch' % m['file'])
    return problems


def build_contact_sheet(manifest):
    from PIL import Image as I2
    WD = 1812
    margin = 24
    gap = 16
    cols = 5
    tw = (WD - margin * 2 - gap * (cols - 1)) // cols
    th = int(round(tw * 1024 / 768.0))
    header_h = 104
    row_h = th + 46
    torn_h = th + 56
    footer_h = 64
    H = header_h + row_h * 2 + 10 + 34 + torn_h + footer_h + 22
    sheet = Image.new('RGB', (WD, H), (15, 14, 17))
    d = ImageDraw.Draw(sheet)
    f_title = font('georgiab.ttf', 32)
    f_sub = font('segoeui.ttf', 13)
    f_sec = font('segoeuib.ttf', 16)
    f_lab = font('segoeuib.ttf', 13)
    f_small = font('segoeui.ttf', 11.5)
    d.text((margin, 14), '«СЕЗОН, КОТОРЫЙ НЕ ЗАКРЫЛСЯ»  —  PHASE 6A  /  новая серия афиш (10 + 2 torn)', font=f_title, fill=(243, 230, 200))
    d.text((margin, 58), '768×1024 RGBA, прозрачные рваные края. Официальная ложь спереди → правки красным, иглы, нитки, цензурные полосы, ожоги и надрывы к финалу.', font=f_sub, fill=(170, 164, 150))
    d.text((margin, 76), 'Один акцентный цвет на акт: I — сургуч  ·  II — ржавое золото  ·  III — ледяная лазурь.   Тексты: Tools/art_redesign/phase6/posters_ru.json.', font=f_sub, fill=(170, 164, 150))
    by_id = {m['id']: m for m in manifest['posters']}
    for i, pid in enumerate(IDS):
        m = by_id[pid]
        im = Image.open(os.path.join(OUT_POSTERS, pid + '.png')).convert('RGBA').resize((tw, th), Image.LANCZOS)
        col = i % cols
        row = i // cols
        x = margin + col * (tw + gap)
        y = header_h + row * row_h
        d.rectangle([x - 1, y - 1, x + tw, y + th], fill=(42, 39, 43))
        sheet.paste(im, (x, y), im)
        accent = ACCENT[m['act']]
        d.rectangle([x, y + th + 6, x + tw, y + th + 8], fill=accent)
        d.text((x + 2, y + th + 13), '%02d  %s' % (i + 1, pid), font=f_lab, fill=(240, 226, 190))
        d.text((x + 2, y + th + 29), 'АКТ %s · deg %d · %s' % ('I' if m['act'] == 1 else ('II' if m['act'] == 2 else 'III'), m['deg'], m['marks_short']), font=f_small, fill=(160, 155, 142))
    # torn variants row
    ty = header_h + row_h * 2 + 12
    d.text((margin, ty), 'ОБОРВАННЫЕ ВАРИАНТЫ  ·  kris_torn.png и bonnie_torn.png  —  именно они показываются на стене для kris и bonnie (PosterWall)', font=f_sec, fill=(245, 222, 170))
    ty += 28
    for j, pid in enumerate(TORN):
        m = by_id[pid]
        im = Image.open(os.path.join(OUT_POSTERS, pid + '.png')).convert('RGBA').resize((tw, th), Image.LANCZOS)
        x = margin + j * (tw + gap)
        d.rectangle([x - 1, ty - 1, x + tw, ty + th], fill=(42, 39, 43))
        sheet.paste(im, (x, ty), im)
        accent = ACCENT[m['act']]
        d.rectangle([x, ty + th + 6, x + tw, ty + th + 8], fill=accent)
        d.text((x + 2, ty + th + 13), '%s  ·  deg %d  ·  АКТ %s' % (pid, m['deg'], 'I' if m['act'] == 1 else 'III'), font=f_lab, fill=(240, 226, 190))
        d.text((x + 2, ty + th + 29), m['marks_short'], font=f_small, fill=(160, 155, 142))
    tx = margin + 2 * (tw + gap) + 6
    lines = [
        'kris_torn — kris (deg 2):',
        '  • надорваны правый нижний и верхний правый угол;',
        '  • красное подчёркивание «ОТКРЫТИЕ СЕЗОНА»;',
        '  • рукописная правка режиссёра «он не моргает» со стрелкой к портрету;',
        '  • 2 прокола с ниткой (верх-право, лево).',
        '',
        'bonnie_torn — bonnie (deg 5):',
        '  • обводка «ОМЕРЗИТЕЛЬНЫЙ», приписка «не смешно»;',
        '  • цензурная полоса на строке «Жонглирование…»;',
        '  • шов-стёжка через медальон, 5 проколов, 2 подпалины;',
        '  • большие надрывы по краям (правый низ, левый борт, верх).',
    ]
    for k, ln in enumerate(lines):
        d.text((tx, ty + 6 + k * 19), ln, font=f_small if not ln.endswith(':') else f_lab, fill=(205, 196, 176) if not ln.endswith(':') else (255, 214, 140))

    # footer
    fy = ty + torn_h + 6
    d.line([(margin, fy), (WD - margin, fy)], fill=(70, 62, 52), width=1)
    d.text((margin, fy + 8), 'Деградация: 0 kris → 1 workshop → 2 richter → 3 bonnie → 4 intermission → 5 box13 → 6 soulless → 7 shadow → 8 voice → 9 bow.   Бэкапы: Tools/art_redesign/phase6_backup/posters/.', font=f_small, fill=(150, 145, 132))
    d.text((margin, fy + 26), 'Восстановление/повтор: python Tools/art_redesign/phase6/make_phase6_posters.py.   Отчёт: phase6/phase6_POSTER_NOTES.md · манифест: phase6/phase6_posters_manifest.json', font=f_small, fill=(150, 145, 132))
    out = os.path.join(OUT_PREVIEW, 'phase6_posters_preview.jpg')
    os.makedirs(OUT_PREVIEW, exist_ok=True)
    sheet.save(out, quality=90, optimize=True)
    print('CONTACT SHEET', out, sheet.size)
    return out


MARK_SHORT = {
    'kris': 'чистая (эталон)',
    'kris_torn': 'надрывы · «он не моргает» · 2 иглы',
    'workshop': 'подчёрк «БОЛИ», «не бывает», 2 иглы',
    'richter': 'подчёрк, «громче!», иглы+нить, ожог',
    'bonnie': 'обводка, «не смешно», иглы, ожог',
    'bonnie_torn': 'обводка, цензура, стёжка, 2 ожога',
    'intermission': '«ПРОДЛЁН»→«НАВСЕГДА», цензура, стёжка',
    'box13': 'подчёрк, «он всё ещё здесь», цензура',
    'soulless': 'стёжка, цензура, «ноль?», ожог',
    'shadow': 'нити, цензура, «не прав», ожог',
    'voice': 'стёжка, 2 цензуры, «а зритель?», ожоги',
    'bow': 'крест-стёжка, цензура×3, «сезон не закрыт»',
}


MARK_LONG = {
    'kris': 'Эталон серии: без правок. Чистая бумага, аккуратная рамка, портрет-камея.',
    'kris_torn': 'Надрывы (правый низ, верх-право, лево). Красное подчёркивание «ОТКРЫТИЕ СЕЗОНА»; рукописная правка «он не моргает» со стрелкой к портрету; 2 прокола с ниткой. Используется на стене для kris (PosterWall).',
    'workshop': 'Красное подчёркивание «БОЛИ», приписка «не бывает» со стрелкой; 2 прокола с ниткой.',
    'richter': 'Подчёркивание «ТИШИНЫ», приписка «громче!»; 5 проколов с нитью по правому краю; подпалина слева внизу.',
    'bonnie': 'Обводка слова «ОМЕРЗИТЕЛЬНЫЙ», приписка «не смешно»; 3 прокола с нитью; подпалина справа внизу.',
    'bonnie_torn': 'Обводка «ОМЕРЗИТЕЛЬНЫЙ», «не смешно»; цензурная полоса на «Жонглирование…»; шов-стёжка через медальон; 5 проколов; 2 подпалины; большие надрывы. Используется на стене для bonnie.',
    'intermission': 'Зачёркнуто «ПРОДЛЁН», приписка «НАВСЕГДА» со стрелкой; цензурная полоса на «Двери фойе…»; стёжка в арке; 3 прокола с нитью; подпалина.',
    'box13': 'Подчёркивание «ЛОЖА №13», «он всё ещё здесь»; цензура на «подлежит.»; 4 прокола с нитями к вершине арки (нити из кресла); прокол/нить справа; подпалина слева.',
    'soulless': 'Стёжка через весь медальон (по лицам кукол); цензура «Труппа работает…»; подчёркивание заголовка, «ноль?»; 3 прокола с нитью; подпалина.',
    'shadow': 'Две нити с иглами сверху в медальон; цензура правой половины строки «…не поднимайте глаз к балкам.»; «не прав»; прокол/нить; подпалина.',
    'voice': 'Стёжка через микрофон; цензура «Открытый микрофон…» и «маске.»; подчёркивание заголовка, «а зритель?»; 5 проколов с нитью; 2 подпалины.',
    'bow': 'Максимум деградации: две стёжки крест-накрест через медальон; цензура «Грандиозный…», «Режиссёр лично…» и строки цитаты; подчёркивание заголовка, «сезон не закрыт»; 7 проколов и нити; 2 подпалины; максимальные надрывы углов и бортов.',
}


def write_manifest(texts, shapes, problems):
    items = []
    for pid in IDS + TORN:
        torn = pid.endswith('_torn')
        base = pid[:-5] if torn else pid
        t = texts[base]
        act = ACT[base]
        f = pid + '.png'
        pth = os.path.join(OUT_POSTERS, f)
        im = Image.open(pth)
        boxes = shapes[pid]['headline_boxes']
        items.append(dict(id=pid, file=f, base=base, torn=torn, act=act, act_name=ACT_NAME[act],
                          accent_hex=hexstr(ACCENT[act]), deg=(TORN_DEG[pid] if torn else DEG[base]),
                          size=list(im.size), mode=im.mode, bytes=os.path.getsize(pth), sha256=sha256(pth),
                          title_kicker=t['kicker'], title_head=t['head'], season=t['season'],
                          official_lines=t['official'], quote=t['quote'],
                          headline_boxes=boxes, marks_short=MARK_SHORT[pid], marks_long=MARK_LONG[pid],
                          art=ART[base]))
    manifest = dict(schema='puppeteers.phase6.posters.v1', task='task-20', series='Сезон, который не закрылся',
                    generated_by='Tools/art_redesign/phase6/make_phase6_posters.py',
                    source_text='Tools/art_redesign/phase6/posters_ru.json',
                    size=[768, 1024], mode='RGBA', count=len(items),
                    accent={'1': hexstr(ACCENT[1]), '2': hexstr(ACCENT[2]), '3': hexstr(ACCENT[3])},
                    acts={'1': ['kris', 'workshop', 'richter', 'bonnie'], '2': ['intermission', 'box13', 'soulless'], '3': ['shadow', 'voice', 'bow']},
                    order=IDS, torn=TORN, posters=items,
                    backups={n: sha256(os.path.join(BACKUP, n)) for n in sorted(os.listdir(BACKUP)) if n.endswith('.png')},
                    validation=dict(problems=problems, passed=(len(problems) == 0)))
    outp = os.path.join(PHASE6, 'phase6_posters_manifest.json')
    with open(outp, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print('MANIFEST', outp)
    return manifest


def write_notes(manifest):
    L = []
    L.append('# Phase 6A — новая серия афиш «Сезон, который не закрылся» (task-20)')
    L.append('')
    L.append('Полная замена арта 10 афиш + 2 torn-вариантов. 768×1024 RGBA, прозрачные рваные края.')
    L.append('Код, локализация и другие ассеты не трогались. Unity не запускалась. Тексты — из Tools/art_redesign/phase6/posters_ru.json.')
    L.append('')
    L.append('## Идея')
    L.append('- **Лицевая сторона — официальная ложь**: «КУКОЛЬНЫЙ ТЕАТРЪ», сезон, парадный заголовок, официальные строки лора, «Детям и куклам вход воспрещён…», печать «КТ», цена «ЦЕНА: ДУШИ».')
    L.append('- **Оборванный край — правда**: внизу тёмная надорванная полоса «ИЗ-ПОД ОТОРВАННОГО КРАЯ» с рукописной цитатой из posters_ru.json.')
    L.append('- **Деградация по ходу серии** (deg 0→9): чистая бумага → красный карандаш режиссёра → проколы игл и нити → швы-стёжки → цензурные полосы → ожоги → сильнее рваные края.')
    L.append('- **Один акцентный цвет на акт**: I — сургуч #9a2622 (kris, workshop, richter, bonnie); II — ржавое золото #a26a28 (intermission, box13, soulless); III — ледяная лазурь #2c6a86 (shadow, voice, bow).')
    L.append('- **Единая типографика/рамка**: Palatino Linotype (капитель, сезон, тело), Georgia Bold (заголовки), Palatino Italic (строка «Детям…»), Inkfree (рукописные правки и цитата); двойная рамка с уголками-завитками, орнамент-ромб, арка-камея, круглая печать «КТ», штамп акта.')
    L.append('- **Иллюстрации**: портреты-камеи в дуотоне (акцент/кремний по чёрному) из character cut-outs: kris→boss_usher, workshop→boss_puppeteer, richter→boss_richter, bonnie→boss_bonnie, shadow→boss_shadow, bow→boss_director. Для intermission/box13/soulless/voice — нарисованные эмблемы (двери с канатом, кресло №13 под лучом, три марионетки на нитях, микрофон в бинтах).')
    L.append('')
    L.append('## Серия (порядок, акт, деградация, метки)')
    L.append('')
    L.append('| # | id | акт | акцент | deg | что испорчено |')
    L.append('|---|----|-----|--------|-----|----------------|')
    for i, pid in enumerate(IDS + TORN):
        m = next(x for x in manifest['posters'] if x['id'] == pid)
        L.append('| %d | **%s** | %s | %s | %d | %s |' % (i + 1, pid, m['act_name'], m['accent_hex'], m['deg'], m['marks_short']))
    L.append('')
    L.append('### Подробно')
    for pid in IDS + TORN:
        m = next(x for x in manifest['posters'] if x['id'] == pid)
        L.append('- **%s** (deg %d): %s' % (pid, m['deg'], m['marks_long']))
    L.append('')
    L.append('## Тексты и сезоны — сверены с posters_ru.json')
    L.append('')
    L.append('| id | сезон (сверху и в колофоне) | заголовок |')
    L.append('|----|-----------------------------|-----------|')
    for pid in IDS:
        m = next(x for x in manifest['posters'] if x['id'] == pid)
        L.append('| %s | %s | %s · %s |' % (pid, m['season'], m['title_kicker'], m['title_head']))
    L.append('')
    L.append('Сезон берётся из первой строки lore в posters_ru.json и печатается дважды: в шапке под «КУКОЛЬНЫЙ ТЕАТРЪ» и в колофоне внизу. Фиксированного сезона в коде нет (старый артефакт «1906/07» исправлен).')
    L.append('')
    L.append('## Файлы')
    L.append('- Assets/Game/Resources/Art/posters/<id>.png — 10 шт. (те же имена/ID; .meta не менялись)')
    L.append('- Assets/Game/Resources/Art/posters/kris_torn.png, bonnie_torn.png — 2 шт. (используются PosterWall для kris/bonnie)')
    L.append('- Tools/art_redesign/preview/phase6_posters_preview.jpg — contact sheet (10 + 2 torn, подписи, акты/deg)')
    L.append('- Tools/art_redesign/phase6/phase6_posters_manifest.json — sha256, размеры, deg, боксы заголовков, сезоны, проверки')
    L.append('- Tools/art_redesign/phase6/make_phase6_posters.py — генератор (детерминированный; Pillow/numpy)')
    L.append('- Tools/art_redesign/phase6_backup/posters/ — 15 старых PNG (12 заменённых + 3 playbill) — local only, .gitignore')
    L.append('')
    L.append('## Проверки (автоматически, см. manifest.validation)')
    L.append('- 12 PNG: 768×1024, RGBA.')
    L.append('- Углы: alpha=0 во всех четырёх углах каждого PNG; прозрачные края/надрывы.')
    L.append('- Заголовки: боксы всех строк лежат внутри рамки (x 48..720); ни одна цензурная полоса/помарка не перекрывает заголовок (цензура только тело/цитата).')
    L.append('- Заголовки, kicker и сезон совпадают с posters_ru.json (assert в validate_outputs).')
    L.append('- Бэкапы: sha256 старых файлов в manifest.backups; .meta не изменялись.')
    L.append('- Повторный запуск генератора → те же байты (фиксированные seed).')
    L.append('')
    L.append('## Восстановление')
    L.append('Скопировать Tools/art_redesign/phase6_backup/posters/*.png обратно в Assets/Game/Resources/Art/posters/ (или вернуть только нужные id).')
    L.append('')
    L.append('## Заметки по интеграции')
    L.append('- PosterWall берёт posters/<id>.png; для kris и bonnie — <id>_torn.png. Поэтому оба torn-варианта обязательны и уже новогo дизайна.')
    L.append('- Размер 768×1024 и имена совпадают со старыми → позиции/масштабы/rotation в коде не требуют изменений.')
    L.append('- .meta не изменялись: Unity переимпортирует PNG по смене содержимого, GUID/PPU/пивот те же.')
    L.append('- В игре спрайт тонируется (0.86, 0.82, 0.75, 0.92) и масштабируется 0.56–0.66 — тёмный текст/красный карандаш останутся читаемыми (проверено на контрасте).')
    L.append('- Прототипы в Tools/art_redesign/phase6/*.png удалены; там только исходники/манифест/заметки.')
    L.append('')
    outp = os.path.join(PHASE6, 'phase6_POSTER_NOTES.md')
    with open(outp, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(L) + '\n')
    print('NOTES', outp)


def finalize():
    import shutil as _sh
    texts = load_texts()
    with open(POSTERS_JSON, encoding='utf-8') as f:
        arr = json.load(f)
    assert [a['id'] for a in arr] == IDS, 'posters_ru.json ids differ from IDS'
    ensure_backup()
    shapes = {}
    for pid in IDS + TORN:
        build_poster(pid, texts, OUT_POSTERS)
        shapes[pid] = {'headline_boxes': BUILD_SHAPES[pid]['headline_boxes']}
    problems = validate_outputs({'posters': []}, texts) if False else None
    # build manifest then validate (validate fills corner/pct fields into items)
    manifest = write_manifest(texts, shapes, [])
    problems = validate_outputs(manifest, texts)
    manifest['validation']['problems'] = problems
    manifest['validation']['passed'] = (len(problems) == 0)
    with open(os.path.join(PHASE6, 'phase6_posters_manifest.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print('VALIDATION', 'OK' if not problems else problems)
    build_contact_sheet(manifest)
    write_notes(manifest)
    print('DONE phase 6A')


def main():
    import sys
    texts = load_texts()
    ids = [a for a in sys.argv[1:] if not a.startswith('--')]
    proto = '--proto' in sys.argv
    if proto:
        out_dir = PHASE6
        os.makedirs(out_dir, exist_ok=True)
        for pid in (ids or IDS + TORN):
            build_poster(pid, texts, out_dir, proto=True)
        return
    finalize()


if __name__ == '__main__':
    main()

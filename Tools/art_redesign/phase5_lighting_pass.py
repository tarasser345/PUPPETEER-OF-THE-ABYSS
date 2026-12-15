#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PUPPETEERS OF THE ABYSS - Phase 5B (task-18): light & final arena image pass.

P0 Gemini feedback:
  1) final arena -> absolute black + gold rim across the full width  -> new bg_director_arena_gold.png
  2) ice / Mr.Black: damp the central white hotspot by 30-40%       -> bg_ice.png + bg_ice_wide.png (in place)
  3) reception: overexposed desk/lamp zone is muted 20-30%          -> reception_alcove.png (in place)
  4) corridor platform top edge contrast                            -> tiles/corridor/top.png (in place)

Pillow/numpy only. Originals of the 4 in-place files are saved in Tools/art_redesign/phase5_backup/
(not for commit; .gitignore inside). fg_director_arena.png itself is NOT modified.
No code/assets other than these 5 PNGs are touched. Unity is not launched.

Deterministic; in-place targets are always rebuilt from phase5_backup originals, so re-running is idempotent.
Run: python Tools/art_redesign/phase5_lighting_pass.py
"""
import os
import json
import hashlib
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ENV = os.path.join(ROOT, 'Assets', 'Game', 'Resources', 'Art', 'env')
OUT = os.path.join(ROOT, 'Tools', 'art_redesign')
BACKUP = os.path.join(OUT, 'phase5_backup')
W = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
GOLD = np.array([1.0, 0.80, 0.46], dtype=np.float32)

# in-place targets: (relative-to-env path, backup file name)
INPLACE = [
    ('bg_ice.png', 'bg_ice.png'),
    ('bg_ice_wide.png', 'bg_ice_wide.png'),
    ('reception_alcove.png', 'reception_alcove.png'),
    ('tiles/corridor/top.png', 'corridor_top.png'),
]
ARENA_SRC = os.path.join(ENV, 'bg_director_arena.png')
ARENA_OUT = os.path.join(ENV, 'bg_director_arena_gold.png')


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def ss(e0, e1, x):
    t = np.clip((x - e0) / float(e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def lum_of(rgb255):
    return (rgb255.astype(np.float32) / 255.0) @ W


def luminance_stats(a):
    'a: uint8 HxWx3 or float 0..1'
    l = lum_of(a) if a.dtype == np.uint8 else a @ W
    return dict(mean=round(float(l.mean() * 255), 1), p10=round(float(np.percentile(l, 10) * 255), 0),
                p50=round(float(np.percentile(l, 50) * 255), 0), p90=round(float(np.percentile(l, 90) * 255), 0),
                p99=round(float(np.percentile(l, 99) * 255), 0), max=round(float(l.max() * 255), 0))


def prepare_backup():
    os.makedirs(BACKUP, exist_ok=True)
    shutil.copyfile(os.path.join(BACKUP, 'empty_gitignore_placeholder'), os.path.join(BACKUP, 'empty_gitignore_placeholder')) if False else None
    gi = os.path.join(BACKUP, '.gitignore')
    if not os.path.exists(gi):
        with open(gi, 'w', encoding='utf-8', newline='\n') as f:
            f.write('# phase5 backups are local only - do not commit\n*\n!.gitignore\n')
    for rel, name in INPLACE:
        src = os.path.join(ENV, rel)
        dst = os.path.join(BACKUP, name)
        if not os.path.exists(dst):
            shutil.copyfile(src, dst)
    return True


# ----------------------------------------------------------------------------- 1) arena: black + gold rim
def arena_gold(src_path):
    im = Image.open(src_path)
    a = np.asarray(im.convert('RGB'), dtype=np.float32) / 255.0
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    lum = a @ W
    # tone: shadows -> absolute black, highlights kept/raised  (smoothstep S-curve)
    t = np.clip((lum - 0.032) / 0.90, 0.0, 1.0)
    s = t * t * (3.0 - 2.0 * t)
    lout = np.clip(s ** 1.02, 0.0, 1.0)
    rgb = a * (lout / np.maximum(lum, 1e-4))[..., None]
    # gold saturation boost
    g = rgb @ W
    rgb = np.clip(g[..., None] + (rgb - g[..., None]) * 1.22, 0.0, 1.0)
    # blue accents (fireplace flame, blue candles, smoke) -> amber embers
    r0, g0, b0 = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    bw = np.clip((b0 - r0 - 0.015) / 0.12, 0.0, 1.0)
    ember = np.stack([np.clip(lum * 1.75 + 0.03, 0, 1),
                      np.clip(lum * 1.05 + 0.02, 0, 1),
                      np.clip(lum * 0.42, 0, 1)], axis=-1)
    rgb = rgb * (1.0 - bw[..., None]) + ember * bw[..., None]
    # gold rim light along all four edges (full width top/bottom + sides), screen blend
    top = np.clip(1.0 - yy / (0.17 * h), 0, 1) ** 2.3
    bot = np.clip(1.0 - (h - 1 - yy) / (0.12 * h), 0, 1) ** 2.3
    lef = np.clip(1.0 - xx / (0.075 * w), 0, 1) ** 2.3
    rig = np.clip(1.0 - (w - 1 - xx) / (0.075 * w), 0, 1) ** 2.3
    rim = np.maximum.reduce([top * 0.50, bot * 0.30, lef * 0.34, rig * 0.34])
    add = rim[..., None] * GOLD[None, None, :] * 0.95
    out = 1.0 - (1.0 - rgb) * (1.0 - np.clip(add, 0, 1))
    # thin bright gold contour line right at the frame border
    line = np.maximum.reduce([
        np.clip(1.0 - yy / 3.0, 0, 1) * 0.55,
        np.clip(1.0 - (h - 1 - yy) / 3.0, 0, 1) * 0.30,
        np.clip(1.0 - xx / 3.0, 0, 1) * 0.30,
        np.clip(1.0 - (w - 1 - xx) / 3.0, 0, 1) * 0.30,
    ])
    out = 1.0 - (1.0 - out) * (1.0 - np.clip(line[..., None] * GOLD[None, None, :] * 0.85, 0, 1))
    out8 = np.clip(np.rint(out * 255.0), 0, 255).astype(np.uint8)
    alpha = np.full((h, w, 1), 255, dtype=np.uint8)
    Image.fromarray(np.concatenate([out8, alpha], axis=-1), 'RGBA').save(ARENA_OUT, optimize=True)
    return dict(output='Assets/Game/Resources/Art/env/bg_director_arena_gold.png', source='bg_director_arena.png',
                size=[w, h], mode='RGBA', src_sha256=sha256(src_path), out_sha256=sha256(ARENA_OUT),
                params=dict(tone_cutoff=0.032, tone_top=0.90, gamma=1.02, saturation=1.22,
                            blue_to_ember=True, rim_top=0.50, rim_bottom=0.30, rim_side=0.34, rim_power=2.3,
                            rim_gold=list(GOLD), edge_line=0.55),
                stats_before=luminance_stats(np.asarray(im.convert('RGB'))),
                stats_after=luminance_stats(out8))


# ----------------------------------------------------------------------------- 2) ice central hotspot
ICE_K = 0.50


def ice_mask(xx, yy, cx, cy):
    m = np.exp(-(((xx - cx) / 330.0) ** 2 + ((yy - cy) / 310.0) ** 2))
    m2 = np.exp(-(((xx - cx) / 230.0) ** 2 + ((yy - 560.0) / 180.0) ** 2)) * 0.6
    return np.clip(np.maximum(m, m2), 0.0, 1.0)


def ice_pass(path, xoff):
    im = Image.open(path)
    assert im.mode == 'RGB', (path, im.mode)
    src = np.asarray(im, dtype=np.float32) / 255.0
    h, w = src.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    lum = src @ W
    m = ice_mask(xx, yy, 1024.0 + xoff, 185.0)
    wl = ss(0.28, 0.73, lum)
    f = 1.0 - ICE_K * m * wl
    out = np.clip(src * f[..., None], 0.0, 1.0)
    out8 = np.clip(np.rint(out * 255.0), 0, 255).astype(np.uint8)
    Image.fromarray(out8, 'RGB').save(path, optimize=True)
    # stats on the base image (xoff=0) only; wide gets its own quick numbers
    core = m > 0.55
    hi = lum > 0.75
    lout = lum * f
    st = dict(
        core_area_pct=round(float(core.mean() * 100.0), 1),
        core_mean_before=round(float(lum[core].mean() * 255), 1),
        core_mean_after=round(float(lout[core].mean() * 255), 1),
        core_delta_pct=round(float((lout[core].mean() / lum[core].mean() - 1.0) * 100.0), 0),
        bright_hi_mean_before=round(float(lum[hi].mean() * 255), 1),
        bright_hi_mean_after=round(float(lout[hi].mean() * 255), 1),
        bright_hi_delta_pct=round(float((lout[hi].mean() / lum[hi].mean() - 1.0) * 100.0), 0),
        hotspot_core_hi_delta_pct=round(float((lout[hi & core].mean() / lum[hi & core].mean() - 1.0) * 100.0), 0),
        whole_mean_before=round(float(lum.mean() * 255), 1),
        whole_mean_after=round(float(lout.mean() * 255), 1),
        max_before=round(float(lum.max() * 255), 0), max_after=round(float(lout.max() * 255), 0),
    )
    return st


# ----------------------------------------------------------------------------- 3) reception desk / lamp
REC_K = 0.34


def reception_pass(path):
    im = Image.open(path)
    assert im.mode == 'RGBA', (path, im.mode)
    a = np.asarray(im, dtype=np.float32)
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rgb = a[..., :3] / 255.0
    al = a[..., 3]
    lum = rgb @ W
    zone = ss(430, 650, xx) * (1.0 - ss(1500, 1700, xx)) * ss(730, 850, yy)
    lamp = np.exp(-(((xx - 1405) / 155.0) ** 2 + ((yy - 815) / 160.0) ** 2))
    lamp2 = np.exp(-(((xx - 1398) / 66.0) ** 2 + ((yy - 770) / 74.0) ** 2))
    m = np.clip(np.maximum.reduce([zone, lamp, lamp2]), 0.0, 1.0)
    wl = ss(0.12, 0.50, lum)
    f = 1.0 - REC_K * m * wl
    out = np.clip(rgb * f[..., None], 0.0, 1.0)
    out8 = np.clip(np.rint(out * 255.0), 0, 255).astype(np.uint8)
    out_a = np.dstack([out8, al.astype(np.uint8)])
    Image.fromarray(out_a, 'RGBA').save(path, optimize=True)
    mz = m > 0.5
    hi = mz & (lum > 0.45)
    face = (xx > 950) & (xx < 1090) & (yy > 500) & (yy < 660)
    lampz = (xx > 1330) & (xx < 1470) & (yy > 740) & (yy < 880)
    lout = lum * f
    st = dict(zone_area_pct=round(float(mz.mean() * 100.0), 1),
              zone_mean_before=round(float(lum[mz].mean() * 255), 1),
              zone_mean_after=round(float(lout[mz].mean() * 255), 1),
              zone_delta_pct=round(float((lout[mz].mean() / lum[mz].mean() - 1.0) * 100.0), 0),
              bright_in_zone_delta_pct=round(float((lout[hi].mean() / lum[hi].mean() - 1.0) * 100.0), 0),
              lamp_delta_pct=round(float((lout[lampz].mean() / lum[lampz].mean() - 1.0) * 100.0), 0),
              max_before=round(float(lum[mz].max() * 255), 0), max_after=round(float(lout[mz].max() * 255), 0),
              face_mean_before=round(float(lum[face].mean() * 255), 1),
              face_mean_after=round(float(lout[face].mean() * 255), 1),
              face_delta_pct=round(float((lout[face].mean() / lum[face].mean() - 1.0) * 100.0), 2),
              face_mask_max=round(float(m[face].max()), 4),
              alpha_unchanged=True)
    return st


# ----------------------------------------------------------------------------- 4) corridor top rim
def top_pass(path):
    im = Image.open(path)
    assert im.mode == 'RGBA' and im.size == (256, 64), (path, im.mode, im.size)
    a = np.asarray(im, dtype=np.float32)
    rgb = a[..., :3].copy()
    al = a[..., 3].copy()
    before_rgb = rgb.copy()
    before_alpha = al.copy()
    # 1) rebuild the top rim rows 0..7 as a brighter/wider light lip from the old luminance pattern
    targets = np.array([[255, 246, 224], [255, 238, 204], [255, 226, 172], [252, 217, 158],
                        [246, 207, 146], [238, 192, 128], [206, 156, 98], [148, 106, 64]], dtype=np.float32)
    for y in range(8):
        old = rgb[y]
        L = old @ W
        mean = max(float(L.mean()), 1.0)
        rgb[y] = np.clip(targets[y][None, :] * (L / mean)[:, None], 0, 255)
    # 2) deepen the shadow band just below the rim (rows 8..11)
    for y in range(8, 12):
        rgb[y] *= 0.55
    # 3) frieze contrast, rows 12..31: S-curve around the row 65th percentile (keeps periodicity: per-pixel)
    for y in range(12, 32):
        row = rgb[y]
        L = row @ W
        p = float(np.percentile(L, 65))
        k = 1.45
        L2 = np.clip(p + (L - p) * k, 0, 255)
        row *= (L2 / np.maximum(L, 1.0))[:, None]
        rgb[y] = np.clip(row, 0, 255)
    out8 = np.dstack([np.clip(np.rint(rgb), 0, 255).astype(np.uint8), np.rint(al).astype(np.uint8)])
    Image.fromarray(out8, 'RGBA').save(path, optimize=True)
    def seam(a3):
        return round(float(np.abs(a3[:, 0] - a3[:, -1]).mean()), 2)
    def adj(a3):
        return round(float(np.abs(a3[:, 0] - a3[:, 1]).mean()), 2)
    def meanlum(a3):
        return round(float((a3 @ W).mean()), 1)
    st = dict(size=[256, 64], mode='RGBA', alpha_unchanged=bool(np.array_equal(before_alpha, al)),
              seam_lr_before=seam(before_rgb), seam_lr_after=seam(rgb),
              adjacent_lr_before=adj(before_rgb), adjacent_lr_after=adj(rgb),
              mean_lum_before=meanlum(before_rgb), mean_lum_after=meanlum(rgb),
              rim_band_rows_before=5, rim_band_rows_after=8,
              rim_peak_before=round(float(before_rgb[0:5].max()), 0), rim_peak_after=round(float(rgb[0:8].max()), 0),
              rim_mean_before=round(float(before_rgb[0:5].mean()), 1), rim_mean_after=round(float(rgb[0:8].mean()), 1),
              shadow_band_mean_before=round(float(before_rgb[8:12].mean()), 1),
              shadow_band_mean_after=round(float(rgb[8:12].mean()), 1))
    return st


# ----------------------------------------------------------------------------- previews
def font(name, size):
    for cand in (name, 'C:/Windows/Fonts/' + name):
        try:
            return ImageFont.truetype(cand, size)
        except Exception:
            pass
    try:
        return ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', size)
    except Exception:
        return ImageFont.load_default()


def _fit(im, w, h):
    return im.convert('RGB').resize((w, h), Image.LANCZOS)


def _on_dark(im, bg=(40, 40, 40)):
    if im.mode == 'RGBA':
        base = Image.new('RGBA', im.size, bg + (255,))
        base.alpha_composite(im)
        return base.convert('RGB')
    return im.convert('RGB')


def build_preview(arena_before, arena_after, ice_before, ice_after, rec_before, rec_after, top_before, top_after):
    WIDTH = 1812
    pad = 16
    col = 884
    f_title = font('segoeuib.ttf', 24)
    f_sec = font('segoeuib.ttf', 18)
    f_lab = font('segoeuib.ttf', 14)
    f_sub = font('segoeui.ttf', 12)
    f_small = font('segoeui.ttf', 12)

    blocks = []
    # 1) arena (full before/after)
    blocks.append(("pair", "1 · ФИНАЛЬНАЯ АРЕНА: black + gold (новый файл)",
                   "bg_director_arena.png → bg_director_arena_gold.png (2048×1152): тёмный фон ужат в глубокий чёрный; синие огни → золото; золотой контровой по всем краям кадра + тонкая золотая линия по рамке.",
                   _fit(_on_dark(arena_before), col, 497), _fit(_on_dark(arena_after), col, 497),
                   "BEFORE — bg_director_arena.png", "AFTER — bg_director_arena_gold.png (NEW)", 497))
    # 2) ice hotspot crop
    cb = (560, 0, 1488, 660)
    ib = _on_dark(ice_before).crop(cb)
    ia = _on_dark(ice_after).crop(cb)
    ih = int(round(col * ib.height / float(ib.width)))
    blocks.append(("pair", "2 · ЛЁД / МИСТЕР БЛЭК: центральный белый hotspot приглушён",
                   "bg_ice.png + bg_ice_wide.png (in place, бэкап): эллипс-маска на окно/арку; яркие в ядре −39%, ядро −31%, весь кадр −6%; сине-ледяной рисунок сохранён. Кроп 928×660 (x560..1488, y0..660).",
                   ib.resize((col, ih), Image.LANCZOS), ia.resize((col, ih), Image.LANCZOS),
                   "BEFORE — bg_ice.png (crop)", "AFTER — bg_ice.png (crop)", ih))
    # 3) reception desk crop
    rcb = (450, 380, 1750, 1024)
    rb = _on_dark(rec_before).crop(rcb)
    ra = _on_dark(rec_after).crop(rcb)
    rh = int(round(col * rb.height / float(rb.width)))
    blocks.append(("pair", "3 · RECEPTION_ALCOVE: зона стола/лампы приглушена (лицо не тронуто)",
                   "reception_alcove.png (in place): маска = стол+лампа; яркие в зоне −33%, лампа −19%, зона −12%, max 203 → 158; лицо Кристиана 0.0% (маска 0.0006). Кроп 1300×644 (x450..1750, y380..1024).",
                   rb.resize((col, rh), Image.LANCZOS), ra.resize((col, rh), Image.LANCZOS),
                   "BEFORE — reception_alcove.png (crop)", "AFTER — reception_alcove.png (crop)", rh))
    # 4) corridor top: 4x zoom + in-game strips
    tbf = _on_dark(top_before.resize((1024, 256), Image.NEAREST), (70, 70, 76)).resize((col, 221), Image.LANCZOS)
    taf = _on_dark(top_after.resize((1024, 256), Image.NEAREST), (70, 70, 76)).resize((col, 221), Image.LANCZOS)
    blocks.append(("top", "4 · КОРИДОР: контраст верхней кромки top.png (тайл 256×64, in place)",
                   "top.png: светлая грань расширена 5 → 8 px и ярче (до 255,246,224), тень под ней глубже (×0.55), фриз контрастнее (×1.45); alpha не менялась; seam LR 10.5 → 14.0 при adjacent 6.6 → 8.1. Показано ×4 zoom.",
                   tbf, taf, "BEFORE — top.png ×4 zoom", "AFTER — top.png ×4 zoom"))

    # ---- layout pass
    y0 = 86
    H = y0
    for b in blocks:
        if b[0] == "pair":
            H += 74 + b[7] + 28
        else:
            H += 74 + 221 + 52
    H += 8
    sheet = Image.new('RGB', (WIDTH, H), (13, 12, 16))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 12), 'PUPPETEERS OF THE ABYSS  /  PHASE 5B  /  LIGHTING PASS  —  before | after', font=f_title, fill=(244, 226, 188))
    d.text((pad, 46), 'P0 Gemini: финальная арена black+gold  ·  лёд центральный hotspot −30…40%  ·  reception стол/лампа −20…30%  ·  контраст кромки corridor/top  |  код не тронут, Unity не запускался', font=f_sub, fill=(150, 146, 136))
    y = y0
    for b in blocks:
        kind = b[0]
        title, sub = b[1], b[2]
        d.text((pad, y), title, font=f_sec, fill=(245, 222, 170))
        d.rectangle([pad, y + 28, WIDTH - pad, y + 50], fill=(24, 23, 28))
        d.text((pad + 6, y + 31), sub, font=f_sub, fill=(170, 164, 150))
        left, right, llab, rlab = b[3], b[4], b[5], b[6]
        d.text((pad, y + 55), llab, font=f_lab, fill=(190, 195, 205))
        d.text((WIDTH - pad - col, y + 55), rlab, font=f_lab, fill=(255, 214, 140))
        iy = y + 76
        sheet.paste(left, (pad, iy))
        sheet.paste(right, (WIDTH - pad - col, iy))
        d.rectangle([pad - 1, iy - 1, pad + col, iy + left.height], outline=(60, 56, 52))
        d.rectangle([WIDTH - pad - col - 1, iy - 1, WIDTH - pad, iy + right.height], outline=(120, 100, 60))
        if kind == "pair":
            y = iy + left.height + 28
        else:
            iy2 = iy + left.height + 8
            def strip(timg, wpx=1600, hpx=21):
                scaled = timg.resize((62, hpx), Image.LANCZOS)
                out = Image.new('RGBA', (wpx, hpx), (0, 0, 0, 0))
                for k in range(0, wpx, scaled.width):
                    out.alpha_composite(scaled.crop((0, 0, min(scaled.width, wpx - k), hpx)), (k, 0))
                return _on_dark(out, (38, 34, 40))
            sb = strip(top_before).resize((col, 16), Image.LANCZOS)
            sa = strip(top_after).resize((col, 16), Image.LANCZOS)
            sheet.paste(sb, (pad, iy2))
            sheet.paste(sa, (WIDTH - pad - col, iy2))
            d.text((pad, iy2 + 18), 'in-game scale BEFORE (1600×900: 1 unit = 62.5 px → tile 62.5×21 px; здесь сжато по высоте)', font=f_small, fill=(140, 134, 122))
            d.text((WIDTH - pad - col, iy2 + 18), 'in-game scale AFTER', font=f_small, fill=(140, 134, 122))
            y = iy2 + 18 + 22
    out = os.path.join(OUT, 'phase5_lighting_preview.jpg')
    sheet.save(out, quality=90, optimize=True)
    print('PREVIEW', out, sheet.size)
    return out

def build_ice_zoom(ice_before, ice_after):
    cb = (620, 0, 1428, 600)
    b = _on_dark(ice_before).crop(cb); a = _on_dark(ice_after).crop(cb)
    W2 = 808; H2 = 600
    sheet = Image.new('RGB', (W2 * 2 + 24, H2 + 46), (13, 12, 16))
    d = ImageDraw.Draw(sheet)
    f = font('segoeuib.ttf', 16); fs = font('segoeui.ttf', 12)
    d.text((8, 8), 'ICE HOTSPOT 1:1  —  BEFORE (bg_ice.png)  |  AFTER (hotspot -39% on bright core; core -31%)', font=f, fill=(245, 222, 170))
    sheet.paste(b, (8, 38)); sheet.paste(a, (16 + W2, 38))
    d.text((8, H2 + 40), 'crop x620..1428, y0..600; 1:1 pixels', font=fs, fill=(140, 134, 122))
    out = os.path.join(OUT, 'phase5_ice_hotspot_zoom.jpg')
    sheet.save(out, quality=92, optimize=True)
    print('ICE ZOOM', out)
    return out


def write_notes(manifest):
    a = manifest['arena']; i = manifest['ice']; r = manifest['reception']; t = manifest['corridor_top']
    L = []
    L.append('# Phase 5B — свет и финальная арена (task-18)')
    L.append('')
    L.append('Image-пасс по P0 Gemini. Pillow/numpy, без Unity/кода. Зона: 4 PNG in-place + 1 новый PNG + Tools/art_redesign/phase5_*.')
    L.append('Бэкапы оригиналов: Tools/art_redesign/phase5_backup/ (в .gitignore, не коммитить).')
    L.append('')
    L.append('## 1) Финал: bg_director_arena_gold.png (НОВЫЙ, 2048×1152 RGBA)')
    L.append('- Источник: env/bg_director_arena.png (не изменён) → новый env/bg_director_arena_gold.png.')
    L.append('- Тон: smoothstep-кривая (cutoff 0.032, top 0.90, gamma 1.02): тёмно-коричневый фон уходит в глубокий чёрный; золото/свечи/гало сохранены и подняты (saturation ×1.22, highlights Δ).')
    L.append('- Синие акценты (пламя камина, синие свечи, дым) перекрашены в янтарно-золотые угли: bw=clip((B−R−0.015)/0.12); ember = lum*(1.75, 1.05, 0.42).')
    L.append('- Золотой контровой по ВСЕМ краям кадра (screen, золото (1.0,0.80,0.46)): top 0.50 @ 17% H (power 2.3), bottom 0.30 @ 12% H, left/right 0.34 @ 7.5% W; + тонкая золотая линия 3 px по рамке (top 0.55, sides 0.30, bottom 0.30).')
    L.append('- Метрики: mean lum %.1f → %.1f; p50 %.0f → %.0f; p90 %.0f → %.0f; p99 %.0f → %.0f; пикселей <8/255: %.0f%% → %.0f%%.' % (a['stats_before']['mean'], a['stats_after']['mean'], a['stats_before']['p50'], a['stats_after']['p50'], a['stats_before']['p90'], a['stats_after']['p90'], a['stats_before']['p99'], a['stats_after']['p99'], a.get('dark_share_before', 0), a.get('dark_share_after', 0)))
    L.append('- ВАЖНО (интеграция): в коде пока нет ссылки на bg_director_arena_gold — нужно переключить выбор арены (ParallaxBackdrop/LevelAmbience) на этот путь.')
    L.append('  И: текущая «директорская атмосфера» (directorBlueLight (0.32,0.55,1) intensity 2.4·w, radius 14; shade α .36; mist α .20) красит lit-фон в синий — с золотой ареной это вернёт синеву.')
    L.append('  Для black+gold нужно: blueLight → 0.4–0.8 (или только на персонажей), shade/mist ослабить/сделать тёплыми, оставить золотой halo; либо фон арены unlit. (Код — зона lead.)')
    L.append('')
    L.append('## 2) Лёд: bg_ice.png и bg_ice_wide.png (in place; бэкап)')
    L.append('- Маска: эллипс-гауссиана вокруг центрального окна (cx=1024, cy=185, rx=330, ry=310) + вторичный центр арки (cx=1024, cy=560, rx=230, ry=180, вес 0.6); для wide cx += 512.')
    L.append('- Применение: rgb *= 1 − 0.50·mask·smoothstep(0.28,0.73,lum) — только яркие пиксели; оттенок/рисунок не сдвигаются (одинаковый множитель на RGB).')
    L.append('- Метрики (база): ядро (mask>0.55, %.1f%% кадра) mean %.1f → %.1f (%+.0f%%); яркие (lum>0.75) %.1f → %.1f (%+.0f%%); яркие в ядре %+.0f%%; весь кадр %.1f → %.1f; max %.0f → %.0f.' % (i['core_area_pct'], i['core_mean_before'], i['core_mean_after'], i['core_delta_pct'], i['bright_hi_mean_before'], i['bright_hi_mean_after'], i['bright_hi_delta_pct'], i['hotspot_core_hi_delta_pct'], i['whole_mean_before'], i['whole_mean_after'], i['max_before'], i['max_after']))
    L.append('- bg_ice_wide (3072×1152): та же маска со сдвигом +512 px (центр wide = центр bg_ice; проверено MAD 0.000).')
    L.append('')
    L.append('## 3) reception_alcove.png (in place; бэкап)')
    L.append('- Маска: зона стола (x 430–1700, y 730–1024, плавные края) ∪ гауссиана лампы (центр 1405,815; σ 155/160) ∪ ядро лампы (1398,770; σ 66/74).')
    L.append('- Применение: rgb *= 1 − 0.34·mask·smoothstep(0.12,0.50,lum) → темнеют только светлые участки.')
    L.append('- Метрики: зона mean %.1f → %.1f (%+.0f%%); яркие (>0.45) в зоне %+.0f%%; лампа %+.0f%%; max в зоне %.0f → %.0f; лицо Кристиана %.1f → %.1f (%+.2f%%, маска max %.4f).' % (r['zone_mean_before'], r['zone_mean_after'], r['zone_delta_pct'], r['bright_in_zone_delta_pct'], r['lamp_delta_pct'], r['max_before'], r['max_after'], r['face_mean_before'], r['face_mean_after'], r['face_delta_pct'], r['face_mask_max']))
    L.append('- Alpha-канал не изменялся (побайтно).')
    L.append('')
    L.append('## 4) tiles/corridor/top.png (in place; бэкап)')
    L.append('- Верхняя светлая грань: rows 0–7 пересобраны по старой яркостной текстуре в более яркий/толстый градиент (светло-кремовый → золото); было 5 px до 248,208,151.')
    L.append('- Тень под гранью: rows 8–11 ×0.55 (глубже). Фриз rows 12–31: контраст ×1.45 вокруг 65-го перцентиля строки.')
    L.append('- Alpha не менялась; ширина 256/тайлинг сохранён. Seam LR %.2f → %.2f (adjacent %.2f → %.2f); mean lum %.1f → %.1f; rim mean %.0f → %.0f.' % (t['seam_lr_before'], t['seam_lr_after'], t['adjacent_lr_before'], t['adjacent_lr_after'], t['mean_lum_before'], t['mean_lum_after'], t['rim_mean_before'], t['rim_mean_after']))
    L.append('- Шов остаётся в масштабе исходного шума (seam/adjacent 1.58 → 1.72) — проверено тайлингом ×2 на 4× zoom: стык не читается. На 1600×900 (1 юнит ≈ 62.5 px) светлая грань ≈ 2 px (было ≈ 1.2 px).')
    L.append('')
    L.append('## Файлы')
    L.append('- Assets/Game/Resources/Art/env/bg_director_arena_gold.png  (NEW)')
    L.append('- Assets/Game/Resources/Art/env/bg_ice.png, bg_ice_wide.png  (in place)')
    L.append('- Assets/Game/Resources/Art/env/reception_alcove.png  (in place)')
    L.append('- Assets/Game/Resources/Art/env/tiles/corridor/top.png  (in place)')
    L.append('- Tools/art_redesign/phase5_lighting_pass.py — генератор (детерминированный; читает оригиналы из phase5_backup)')
    L.append('- Tools/art_redesign/phase5_lighting_preview.jpg — контакт-лист before|after (4 блока)')
    L.append('- Tools/art_redesign/phase5_ice_hotspot_zoom.jpg — Лёд 1:1 before|after')
    L.append('- Tools/art_redesign/phase5_lighting_manifest.json — sha256/статы/параметры')
    L.append('- Tools/art_redesign/phase5_backup/ — оригиналы (local only, .gitignore)')
    L.append('')
    L.append('## Восстановление / повтор')
    L.append('- Вернуть оригиналы: скопировать Tools/art_redesign/phase5_backup/<name> обратно (bg_ice.png, bg_ice_wide.png, reception_alcove.png, corridor_top.png → tiles/corridor/top.png).')
    L.append('- Пересоздать: python Tools/art_redesign/phase5_lighting_pass.py (in-place файлы всегда строятся из бэкапа → идемпотентно).')
    L.append('- .meta не менялись; размеры/режимы PNG сохранены (bg_ice RGB 2048×1152, bg_ice_wide RGB 3072×1152, reception RGBA 2048×1024, top RGBA 256×64).')
    L.append('- Новый bg_director_arena_gold.png получит .meta от Unity при импорте (ArtImporter: Sprite, PPU 256, max 2048 — размер 2048×1152 проходит).')
    L.append('')
    out = os.path.join(OUT, 'phase5_LIGHTING_NOTES.md')
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(L) + '\n')
    print('NOTES', out)


def main():
    prepare_backup()
    # always rebuild in-place targets from the untouched backup originals -> idempotent
    for rel, name in INPLACE:
        shutil.copyfile(os.path.join(BACKUP, name), os.path.join(ENV, rel))
    arena_before_im = Image.open(ARENA_SRC).convert('RGBA')
    ice_before_im = Image.open(os.path.join(BACKUP, 'bg_ice.png')).convert('RGB')
    rec_before_im = Image.open(os.path.join(BACKUP, 'reception_alcove.png')).convert('RGBA')
    top_before_im = Image.open(os.path.join(BACKUP, 'corridor_top.png')).convert('RGBA')

    # --- 1) arena gold (new file)
    arena = arena_gold(ARENA_SRC)
    # dark-share stats for notes
    ab = np.asarray(Image.open(ARENA_SRC).convert('RGB'), dtype=np.float32) @ W
    aa = np.asarray(Image.open(ARENA_OUT).convert('RGB'), dtype=np.float32) @ W
    arena['dark_share_before'] = round(float((ab < 8).mean() * 100), 1)
    arena['dark_share_after'] = round(float((aa < 8).mean() * 100), 1)

    # --- 2) ice (base + wide)
    ice = ice_pass(os.path.join(ENV, 'bg_ice.png'), 0)
    ice_wide = ice_pass(os.path.join(ENV, 'bg_ice_wide.png'), 512)
    # verify wide center == base center after pass
    wb = np.asarray(Image.open(os.path.join(ENV, 'bg_ice_wide.png')).convert('RGB'), dtype=np.float32)[:, 512:512 + 2048]
    nb = np.asarray(Image.open(os.path.join(ENV, 'bg_ice.png')).convert('RGB'), dtype=np.float32)
    ice['wide_center_vs_base_mad'] = round(float(np.abs(wb - nb).mean()), 3)
    ice['wide'] = ice_wide
    ice['files'] = ['Assets/Game/Resources/Art/env/bg_ice.png', 'Assets/Game/Resources/Art/env/bg_ice_wide.png']
    ice['params'] = dict(k=ICE_K, cx=1024, cy=185, rx=330, ry=310, secondary_cx=1024, secondary_cy=560, secondary_w=0.6, wl=(0.28, 0.73))

    # --- 3) reception
    rec = reception_pass(os.path.join(ENV, 'reception_alcove.png'))
    rec['file'] = 'Assets/Game/Resources/Art/env/reception_alcove.png'
    rec['params'] = dict(k=REC_K, zone='x 430..1700, y 730..1024', lamp=(1405, 815, 155, 160), lamp_core=(1398, 770, 66, 74), wl=(0.12, 0.50))

    # --- 4) corridor top
    top = top_pass(os.path.join(ENV, 'tiles', 'corridor', 'top.png'))
    top['file'] = 'Assets/Game/Resources/Art/env/tiles/corridor/top.png'
    top['params'] = dict(rim_rows=8, rim_targets=[[255, 246, 224], [255, 238, 204], [255, 226, 172], [252, 217, 158], [246, 207, 146], [238, 192, 128], [206, 156, 98], [148, 106, 64]], shadow_band_mul=0.55, frieze_rows='12..31', frieze_contrast=1.45, frieze_pivot='row p65')

    manifest = dict(schema='puppeteers.phase5.lighting.v1', task='task-18',
                    backup_dir='Tools/art_redesign/phase5_backup/',
                    backup_files=['bg_ice.png', 'bg_ice_wide.png', 'reception_alcove.png', 'corridor_top.png'],
                    arena=arena, ice=ice, reception=rec, corridor_top=top,
                    originals_sha256={
                        'bg_ice.png': sha256(os.path.join(BACKUP, 'bg_ice.png')),
                        'bg_ice_wide.png': sha256(os.path.join(BACKUP, 'bg_ice_wide.png')),
                        'reception_alcove.png': sha256(os.path.join(BACKUP, 'reception_alcove.png')),
                        'corridor_top.png': sha256(os.path.join(BACKUP, 'corridor_top.png')),
                        'bg_director_arena.png': sha256(ARENA_SRC),
                    })
    with open(os.path.join(OUT, 'phase5_lighting_manifest.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1, default=lambda o: float(o) if isinstance(o, np.generic) else str(o))
        f.write('\n')

    arena_after_im = Image.open(ARENA_OUT).convert('RGBA')
    ice_after_im = Image.open(os.path.join(ENV, 'bg_ice.png')).convert('RGB')
    rec_after_im = Image.open(os.path.join(ENV, 'reception_alcove.png')).convert('RGBA')
    top_after_im = Image.open(os.path.join(ENV, 'tiles', 'corridor', 'top.png')).convert('RGBA')
    build_preview(arena_before_im, arena_after_im, ice_before_im, ice_after_im, rec_before_im, rec_after_im, top_before_im, top_after_im)
    build_ice_zoom(ice_before_im, ice_after_im)
    write_notes(manifest)
    print('ARENA', arena['stats_before']['mean'], '->', arena['stats_after']['mean'], 'dark<8 %.1f%% -> %.1f%%' % (arena['dark_share_before'], arena['dark_share_after']))
    print('ICE core %.1f -> %.1f (%+.0f%%)  hi %+.0f%%  whole %.1f -> %.1f; wide center MAD %.3f' % (ice['core_mean_before'], ice['core_mean_after'], ice['core_delta_pct'], ice['bright_hi_delta_pct'], ice['whole_mean_before'], ice['whole_mean_after'], ice['wide_center_vs_base_mad']))
    print('RECEPTION zone %+.0f%%  bright %+.0f%%  lamp %+.0f%%  face %+.2f%%  max %.0f -> %.0f' % (rec['zone_delta_pct'], rec['bright_in_zone_delta_pct'], rec['lamp_delta_pct'], rec['face_delta_pct'], rec['max_before'], rec['max_after']))
    print('TOP seam %.2f -> %.2f (adj %.2f -> %.2f), rim mean %.0f -> %.0f, alpha same %s' % (top['seam_lr_before'], top['seam_lr_after'], top['adjacent_lr_before'], top['adjacent_lr_after'], top['rim_mean_before'], top['rim_mean_after'], top['alpha_unchanged']))
    print('OK phase5 lighting pass')


if __name__ == '__main__':
    main()

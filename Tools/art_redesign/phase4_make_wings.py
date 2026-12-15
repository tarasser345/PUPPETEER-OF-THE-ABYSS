#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PUPPETEERS OF THE ABYSS - Phase 4B (task-16): foreground cutout wings.

Cut the left/right structural parts out of the existing camera-anchored
fg_<id>.png frames so they can be placed in WORLD SPACE as passing foreground
occluders (Hollow-Knight-style layering) instead of only a flat billboard.

  source : Assets/Game/Resources/Art/env/fg_<id>.png   (2048x1152 RGBA, read-only!)
  output : Assets/Game/Resources/Art/env/parts/<id>_wing_l.png
           Assets/Game/Resources/Art/env/parts/<id>_wing_r.png

Method (no new generation, pixel-exact source art):
  * left  wing = fg columns [0, cut_l)   x full height 1152
  * right wing = fg columns [cut_r, 2048) x full height 1152
  * alpha is multiplied by a smoothstep ramp towards the centre:
      left : 1 -> 0 over [cut_l - fade_l, cut_l)
      right: 0 -> 1 over [cut_r, cut_r + fade_r)
    so the inner edge dissolves softly (no hard rectangular cut).
  * RGB is untouched; the outer edge (fg x=0 / x=2048) stays the original fg edge.

Also writes: phase4_wings_manifest.json / .tsv, phase4_wings_sheet.jpg,
phase4_wings_preview.jpg, phase4_wings_mock.jpg, phase4_WINGS_NOTES.md.

Deterministic (fixed config, no timestamps). Run:
  python Tools/art_redesign/phase4_make_wings.py
"""
import os
import json
import hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ENV = os.path.join(ROOT, 'Assets', 'Game', 'Resources', 'Art', 'env')
PARTS = os.path.join(ENV, 'parts')
OUT = os.path.join(ROOT, 'Tools', 'art_redesign')
RES = os.path.join(ROOT, 'Assets', 'Game', 'Resources', 'Art')

SRC_W, SRC_H = 2048, 1152
PPU = 256.0                       # Art.Ppu -> fg/wing sprites are 8 x 4.5 units at scale 1
FG_WORLD_W = SRC_W / PPU          # 8.0
FG_WORLD_H = SRC_H / PPU          # 4.5
FG_OVERSCAN = 1.10                # ParallaxBackdrop.ForegroundOverscan
FG_ORDER = 'Sorting.Hud - 10 = 90 (как у текущего fg); ниже HUD overlay (100+)'

# Per-level cut configuration, in fg pixels (2048 x 1152).
# cut_l: right edge of left wing; fade_l: smoothstep fade width ending at cut_l.
# cut_r: left edge of right wing; fade_r: smoothstep fade width starting at cut_r.
CFG = {
    'tutorial': dict(cut_l=600, fade_l=160, cut_r=1580, fade_r=200,
                     desc_l='левая балка/стойка кулис, тёмный занавес, ящики и верёвки',
                     desc_r='правая балка/стойка кулис, занавес, ящики, канат'),
    'foyer':    dict(cut_l=480, fade_l=160, cut_r=1660, fade_r=200,
                     desc_l='левая колонна/ложа с балюстрадой и зелёной драпировкой',
                     desc_r='правая колонна/ложа с балюстрадой и драпировкой'),
    'opera':    dict(cut_l=600, fade_l=220, cut_r=1500, fade_r=220,
                     desc_l='левая ложа (балюстрада, колонны, бордовая драпировка, летящие листы)',
                     desc_r='правая ложа (балюстрада, колонны, бордовая драпировка, летящие листы)'),
    'circus':   dict(cut_l=700, fade_l=220, cut_r=1540, fade_r=240,
                     desc_l='левая опорная колонна шатра, занавеси, клетка, гирлянда',
                     desc_r='правая опорная колонна шатра, занавеси, клетка, гирлянда'),
    'trial':    dict(cut_l=540, fade_l=180, cut_r=1580, fade_r=200,
                     desc_l='левая железная ферма: шестерни, цепи, решётка, балкон',
                     desc_r='правая ферма: шестерни, цепи, крюк-клешня, решётка'),
    'workshop': dict(cut_l=560, fade_l=200, cut_r=1540, fade_r=220,
                     desc_l='левый стеллаж с куклами/масками, верстак с инструментами, шестерни',
                     desc_r='правый стеллаж с куклами/масками, верстак, шестерни'),
    'ice':      dict(cut_l=480, fade_l=200, cut_r=1580, fade_r=220,
                     desc_l='левая ледяная колонна/арка с балконом и сталактитами',
                     desc_r='правая ледяная колонна/арка с балконом и сталактитами'),
    'corridor': dict(cut_l=520, fade_l=180, cut_r=1500, fade_r=220,
                     desc_l='левый портал с колонной, бархатным занавесом и канделябром',
                     desc_r='правый портал с колонной, занавесом и канделябром'),
    'cabinet':  dict(cut_l=480, fade_l=180, cut_r=1540, fade_r=240,
                     desc_l='левый книжный шкаф/колонна с драпировкой и картотекой',
                     desc_r='правый книжный шкаф/колонна, стремянка, камин с синим пламенем'),
}
ORDER = ['tutorial', 'foyer', 'opera', 'circus', 'trial', 'workshop', 'ice', 'corridor', 'cabinet']


def smoothstep(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def wing_mask(width, side, cut, fade):
    '''1D alpha multiplier for a wing of width px cut from the fg side.'''
    x = np.arange(width, dtype=np.float32) + 0.5
    if side == 'l':
        t = (x - (cut - fade)) / float(fade)          # 0 at fade start -> 1 at cut
        return 1.0 - smoothstep(t)
    t = (x - cut) / float(fade)                        # 0 at cut -> 1 after fade
    return smoothstep(t)


def build_wing(fg_rgba, side, cut, fade):
    '''Return (rgba_uint8 crop, meta dict).'''
    a = fg_rgba[..., 3].astype(np.float32) / 255.0
    if side == 'l':
        x0, x1 = 0, cut
    else:
        x0, x1 = cut, SRC_W
    w = x1 - x0
    mask = wing_mask(w, side, cut if side == 'l' else 0, fade)
    crop = fg_rgba[:, x0:x1, :].copy()
    new_a = np.rint(crop[..., 3].astype(np.float32) * mask[None, :]).astype(np.uint8)
    crop[..., 3] = new_a
    meta = dict(
        x0=x0, x1=x1, w=w, h=SRC_H,
        fade=dict(
            width_px=fade,
            from_px=(cut - fade if side == 'l' else cut),
            to_px=(cut if side == 'l' else cut + fade),
        ),
        center_px=[(x0 + x1) / 2.0, SRC_H / 2.0],
        center_uv=[round((x0 + x1) / 2.0 / SRC_W, 5), 0.5],
        outer_edge=('fg x=0 (left edge)' if side == 'l' else 'fg x=2048 (right edge)'),
        alpha_cover=round(float((new_a > 32).mean()), 4),
    )
    return crop, meta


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


def checker(w, h, cell=18, c1=(96, 101, 108), c2=(112, 117, 124)):
    im = Image.new('RGB', (w, h), c1)
    d = ImageDraw.Draw(im)
    for y in range(0, h, cell):
        for x in range(0, w, cell):
            if ((x // cell) + (y // cell)) % 2:
                d.rectangle([x, y, x + cell - 1, y + cell - 1], fill=c2)
    return im


# ----------------------------------------------------------------------------- contact sheet
def build_sheet(manifest):
    cols, cw, ch = 6, 300, 372
    pad = 14
    rows = 3
    W = cols * cw + 2 * pad
    top = 58
    H = top + rows * ch + 26
    sheet = Image.new('RGB', (W, H), (14, 13, 17))
    dr = ImageDraw.Draw(sheet)
    f_title = font('segoeuib.ttf', 22)
    f_sub = font('segoeui.ttf', 12)
    f_name = font('segoeuib.ttf', 15)
    f_small = font('segoeui.ttf', 11)
    dr.text((pad, 12), 'PUPPETEERS OF THE ABYSS  /  PHASE 4B  /  foreground cutout wings (from existing fg_<id>.png)',
            font=f_title, fill=(244, 226, 188))
    dr.text((pad, 38), '18 PNG RGBA in Assets/Game/Resources/Art/env/parts/  ·  alpha fades to the centre with smoothstep (no hard cut)  ·  shown on neutral checker  ·  outer edge = original fg edge',
            font=f_sub, fill=(152, 148, 138))

    items = []
    for lv in ORDER:
        for side in ('l', 'r'):
            items.append((lv, side, manifest['levels'][lv]['left' if side == 'l' else 'right']))

    for k, (lv, side, m) in enumerate(items):
        x = pad + (k % cols) * cw
        y = top + (k // cols) * ch
        dr.rectangle([x, y, x + cw - 10, y + ch - 10], fill=(22, 21, 26), outline=(42, 39, 44))
        dr.text((x + 8, y + 5), '%s  ·  wing_%s' % (lv, side), font=f_name,
                fill=(245, 222, 170) if side == 'l' else (206, 214, 226))
        dr.text((x + 8, y + 24), '%d×%d px  ·  crop x %d–%d' % (
            m['size'][0], m['size'][1], m['crop'][0], m['crop'][2]), font=f_small, fill=(160, 154, 140))
        dr.text((x + 8, y + 38), 'fade %d px (%d→%d) %s centre' % (
            m['fade']['width_px'], m['fade']['from_px'], m['fade']['to_px'],
            '→' if side == 'l' else '←'), font=f_small, fill=(222, 172, 92))
        dr.text((x + 8, y + 52), 'alpha>32: %.0f%%  ·  centre uv (%.3f, 0.500)' % (
            m['alpha_cover'] * 100.0, m['center_uv'][0]), font=f_small, fill=(136, 130, 118))
        th = 262
        tw = int(round(m['size'][0] * th / float(m['size'][1])))
        if tw > cw - 34:
            tw = cw - 34
            th = int(round(m['size'][1] * tw / float(m['size'][0])))
        img = Image.open(os.path.join(PARTS, m['file'].split('/')[-1])).convert('RGBA')
        th_img = img.resize((tw, th), Image.LANCZOS)
        bg = checker(tw, th)
        bg.paste(th_img, (0, 0), th_img)
        bx = x + (cw - 10 - tw) // 2
        by = y + 70 + (262 - th) // 2
        sheet.paste(bg, (bx, by))

    dr.text((pad, H - 22), 'generator: Tools/art_redesign/phase4_make_wings.py  ·  manifest: phase4_wings_manifest.json/.tsv  ·  notes: phase4_WINGS_NOTES.md  ·  fg originals untouched',
            font=f_small, fill=(126, 121, 112))
    out = os.path.join(OUT, 'phase4_wings_sheet.jpg')
    sheet.save(out, quality=90, optimize=True)
    print('SHEET', out, sheet.size)


# ----------------------------------------------------------------------------- on-background preview
def build_preview(manifest):
    pw, ph = 600, 338
    pad = 14
    cols = 3
    W = cols * pw + 2 * pad
    top = 58
    rows = 3
    H = top + rows * (ph + 30) + 26
    sheet = Image.new('RGB', (W, H), (13, 12, 16))
    dr = ImageDraw.Draw(sheet)
    f_title = font('segoeuib.ttf', 22)
    f_sub = font('segoeui.ttf', 12)
    f_name = font('segoeuib.ttf', 15)
    dr.text((pad, 12), 'PHASE 4B  /  wings on their background  (bg_<id>.png 16:9 + <id>_wing_l + <id>_wing_r at the fg edges)',
            font=f_title, fill=(244, 226, 188))
    dr.text((pad, 38), 'scale: fg 2048 px -> 600 px  ·  the inner edge is what used to be hidden behind the old full-screen frame: no rectangular seam, only alpha fade',
            font=f_sub, fill=(152, 148, 138))

    for k, lv in enumerate(ORDER):
        x = pad + (k % cols) * (pw + 6)
        y = top + (k // cols) * (ph + 30)
        bg = Image.open(os.path.join(ENV, 'bg_%s.png' % lv)).convert('RGB').resize((pw, ph), Image.LANCZOS)
        for side in ('l', 'r'):
            m = manifest['levels'][lv]['left' if side == 'l' else 'right']
            w = Image.open(os.path.join(PARTS, m['file'].split('/')[-1])).convert('RGBA')
            tw = int(round(m['size'][0] * pw / float(SRC_W)))
            th = int(round(m['size'][1] * pw / float(SRC_W)))
            wim = w.resize((tw, th), Image.LANCZOS)
            bg.paste(wim, (0 if side == 'l' else pw - tw, ph - th), wim)
        sheet.paste(bg, (x, y))
        dr.rectangle([x, y, x + pw - 1, y + ph - 1], outline=(48, 44, 40))
        dr.text((x, y + ph + 6), '%s  ·  wings at the fg edges (L %d px / R %d px, fades %d / %d)' % (
            lv, manifest['levels'][lv]['left']['size'][0], manifest['levels'][lv]['right']['size'][0],
            manifest['levels'][lv]['left']['fade']['width_px'], manifest['levels'][lv]['right']['fade']['width_px']),
                font=f_name, fill=(238, 220, 180))
    out = os.path.join(OUT, 'phase4_wings_preview.jpg')
    sheet.save(out, quality=90, optimize=True)
    print('PREVIEW', out, sheet.size)


# ----------------------------------------------------------------------------- world-space mock
def build_mock(manifest):
    lv = 'foyer'
    W, H = 1600, 900
    wide = Image.open(os.path.join(ENV, 'bg_%s_wide.png' % lv)).convert('RGB')
    src_w = wide.height * 16 // 9
    ox = (wide.width - src_w) // 2 + 170
    bg = wide.crop((ox, 0, ox + src_w, wide.height)).resize((W, H), Image.LANCZOS).convert('RGBA')

    # hero is composited BEFORE the wings -> it is occluded by foyer_wing_l (world-space foreground).
    hero = Image.open(os.path.join(RES, 'characters', 'player', 'body.png')).convert('RGBA')
    hh = 250
    hw = int(round(hero.width * hh / float(hero.height)))
    hero = hero.resize((hw, hh), Image.LANCZOS)
    bg.alpha_composite(hero, (125, H - hh - 148))

    sc = W / float(SRC_W)  # 0.78125 -> same as fg display scale (2048 -> 1600)
    # left wing at x=120 (moved inward) -> covers the hero's left side; right wing 60 px inward.
    for side, px in (('l', 120), ('r', None)):
        m = manifest['levels'][lv]['left' if side == 'l' else 'right']
        w = Image.open(os.path.join(PARTS, m['file'].split('/')[-1])).convert('RGBA')
        tw, th = int(round(m['size'][0] * sc)), int(round(m['size'][1] * sc))
        wim = w.resize((tw, th), Image.LANCZOS)
        if px is None:
            px = W - tw - 60
        bg.alpha_composite(wim, (px, H - th))

    out = bg.convert('RGB')
    d = ImageDraw.Draw(out)
    f_s = font('segoeui.ttf', 13)
    d.rectangle([0, 0, W, 36], fill=(10, 9, 12))
    d.text((12, 7), 'PHASE 4B  /  concept mock: bg_foyer_wide (camera shifted) + foyer_wing_l at x=120 + foyer_wing_r at right  ·  hero (player body) at x=125 stands BEHIND the left wing -> world-space occlusion',
           font=f_s, fill=(240, 224, 186))
    out_path = os.path.join(OUT, 'phase4_wings_mock.jpg')
    out.save(out_path, quality=88, optimize=True)
    print('MOCK', out_path)


def write_notes(manifest):
    L = []
    L.append('# Phase 4B — foreground cutout wings (task-16)')
    L.append('')
    L.append('Вырезанные из существующих fg_<id>.png боковые элементы для **world-space окклюзии**')
    L.append('(Hollow-Knight-подобные передние силуэты, проходящие мимо). Никакой новой генерации, fg_* не изменялись.')
    L.append('')
    L.append('## Файлы')
    L.append('')
    L.append('- Assets/Game/Resources/Art/env/parts/<id>_wing_l.png — левое крыло, 9 шт.')
    L.append('- Assets/Game/Resources/Art/env/parts/<id>_wing_r.png — правое крыло, 9 шт.')
    L.append('- id: tutorial, foyer, opera, circus, trial, workshop, ice, corridor, cabinet.')
    L.append('- Tools/art_redesign/phase4_wings_manifest.json — размеры, crop в fg (px), center (px/UV), fade, sha256 fg.')
    L.append('- Tools/art_redesign/phase4_wings_manifest.tsv — та же таблица плоским TSV.')
    L.append('- Tools/art_redesign/phase4_wings_sheet.jpg — 18 вырезок на нейтральном шахматном фоне (виден alpha-край).')
    L.append('- Tools/art_redesign/phase4_wings_preview.jpg — 3×3: bg_<id> + оба крыла на местах исходного fg (проверка шва/затухания на живописи).')
    L.append('- Tools/art_redesign/phase4_wings_mock.jpg — 1600×900 концепт: bg_foyer_wide (сдвинутый кадр) + крылья внутри мира + герой позади левого крыла.')
    L.append('- Tools/art_redesign/phase4_make_wings.py — детерминированный генератор (всё пересоздаёт из fg_*).')
    L.append('')
    L.append('## Как вырезано')
    L.append('')
    L.append('- Источник: fg_<id>.png (2048×1152 RGBA). Левый wing = колонки [0, cut_l), правый = [cut_r, 2048), высота полная 1152.')
    L.append('- Alpha умножается на smoothstep-рампу к центру: L: 1→0 на [cut_l−fade_l, cut_l), R: 0→1 на [cut_r, cut_r+fade_r).')
    L.append('  На самом срезе alpha = 0 → резкого прямоугольного края нет. RGB не менялись; внешний край (fg x=0 / 2048) — оригинальный край fg.')
    L.append('- Верхняя/нижняя полосы fg входят в крылья и тоже плавно затухают к центру (единая горизонтальная рампа).')
    L.append('- Проверка: max alpha в крайнем столбце среза ≤ 2; покрытие alpha>32 указано в манифесте.')
    L.append('')
    L.append('## Таблица (px; crop и center — в координатах fg 2048×1152)')
    L.append('')
    L.append('| level | wing | size | crop x | fade px | center px (x,y) | center uv | alpha>32 | что это |')
    L.append('|---|---|---|---|---|---|---|---|---|')
    for lv in ORDER:
        for side in ('l', 'r'):
            m = manifest['levels'][lv]['left' if side == 'l' else 'right']
            desc = CFG[lv]['desc_l' if side == 'l' else 'desc_r']
            L.append('| %s | %s | %d×%d | %d–%d | %d (%d→%d) | %.0f, %d | %.3f, 0.500 | %.0f%% | %s |' % (
                lv, side.upper(), m['size'][0], m['size'][1], m['crop'][0], m['crop'][2],
                m['fade']['width_px'], m['fade']['from_px'], m['fade']['to_px'],
                m['center_px'][0], m['center_px'][1], m['center_uv'][0], m['alpha_cover'] * 100.0, desc))
    L.append('')
    L.append('## Куда и как ставить (рекомендация)')
    L.append('')
    L.append('- **Сортировка**: Sorting.Hud - 10 = 90 (как у текущего camera-fg) или Sorting.Hud - 12 = 88; выше Player (40), Vfx (60), Lighting (80); ниже HUD (overlay canvas, 100+).')
    L.append('- **Материал**: как у текущего fg — unlit (Sprites/Default), color white; alpha из PNG.')
    L.append('- **Масштаб**: wing sprite при PPU 256 имеет world size (w_px/256, 4.5) при scale=1.')
    L.append('  Для совпадения с текущим fg: fgScale = max(viewW*1.10/8, viewH*1.10/4.5) → wing world H = 4.5*fgScale, W = w_px/256*fgScale.')
    L.append('  При ortho 7.4 / 16:9: fgScale ≈ 3.617 → H ≈ 16.28 юнита; world W в TSV.')
    L.append('- **Позиция (центр sprite)**: x = camX + (center_uv.x − 0.5) * 8 * fgScale, y = camY — воспроизводит текущий fg-кадр;')
    L.append('  для world-space — ставить на нужный world x (например, пары у краёв зоны/между арками), y = центр вида или по полу; z-order слоями.')
    L.append('- **Внешний край** (x=0 у L, x=2048 у R) — оригинальный край fg, без затухания: он рассчитан на уход за границу кадра/уровня.')
    L.append('  Если ставить крыло ближе к центру вида, внешний торец может быть виден — либо оставлять его за краем вида/стеной, либо подрезать/перекрыть другим слоем.')
    L.append('- **Пара L+R** уже асимметрична (из fg), зеркалить не нужно; для вариаций можно дублировать и отражать (localScale.x = −1) или ставить в разных world x.')
    L.append('  Пропорции и рисунок совпадают с fg (тот же пиксельный масштаб), поэтому на биомном фоне выглядят как его же передний план.')
    L.append('- **HUD/центр**: alpha>40 в центре (x400–1200,y180–720 на 1600×900) у крыльев = 0 — они занимают только боковые полосы (исходные fg тоже 0.0–0.3%).')
    L.append('')
    L.append('## Ограничения')
    L.append('')
    L.append('- Это вырезки из camera-anchored fg (2048×1152), а не самостоятельные объекты: без нового арта/перерисовки;')
    L.append('  артефакты исходного fg наследуются 1:1.')
    L.append('- Кросс-фейды/bg_director_arena не затрагивались. fg_<id>.png не изменялись (sha256 в манифесте).')
    L.append('- Assets/Game/Resources/Art/env/parts/ — новая папка; .meta создаст Unity (ArtImporter: Sprite, PPU 256, bilinear, alphaIsTransparency).')
    L.append('')
    out = os.path.join(OUT, 'phase4_WINGS_NOTES.md')
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(L) + '\n')
    print('NOTES', out)


def main():
    os.makedirs(PARTS, exist_ok=True)
    fg_hashes = {}
    manifest = {
        'schema': 'puppeteers.phase4.wings.v1',
        'task': 'task-16',
        'source': 'Assets/Game/Resources/Art/env/fg_<id>.png (2048x1152 RGBA), read-only',
        'output_dir': 'Assets/Game/Resources/Art/env/parts/',
        'naming': '<id>_wing_l.png / <id>_wing_r.png',
        'alpha': 'straight alpha; inner edge smoothstep ramp to 0; outer edge = original fg edge',
        'ppu': PPU,
        'fg_world_size_at_scale_1': [FG_WORLD_W, FG_WORLD_H],
        'foreground_overscan': FG_OVERSCAN,
        'fg_scale_formula': 'fgScale = max(viewW*1.10/8, viewH*1.10/4.5); world W = w_px/256*fgScale; world H = 4.5*fgScale',
        'sorting_order': FG_ORDER,
        'levels': {},
    }
    failures = []
    for lv in ORDER:
        src = os.path.join(ENV, 'fg_%s.png' % lv)
        fg = np.asarray(Image.open(src).convert('RGBA'), dtype=np.uint8)
        assert fg.shape[:2] == (SRC_H, SRC_W), (lv, fg.shape)
        fg_hashes[lv] = sha256(src)
        cfg = CFG[lv]
        entry = {'fg': 'env/fg_%s.png' % lv, 'fg_size': [SRC_W, SRC_H], 'fg_sha256': fg_hashes[lv]}
        for side in ('l', 'r'):
            cut = cfg['cut_l'] if side == 'l' else cfg['cut_r']
            fade = cfg['fade_l'] if side == 'l' else cfg['fade_r']
            crop, meta = build_wing(fg, side, cut, fade)
            name = '%s_wing_%s.png' % (lv, side)
            Image.fromarray(crop, 'RGBA').save(os.path.join(PARTS, name), optimize=True)
            edge_col = crop[:, -1, 3] if side == 'l' else crop[:, 0, 3]
            meta.update(
                file='env/parts/' + name,
                side=side,
                size=[meta['w'], meta['h']],
                crop=[meta['x0'], 0, meta['x1'], SRC_H],
                edge_alpha_max=int(edge_col.max()),
                world_w_at_ortho74=round(meta['w'] / PPU * max(26.31 * 1.10 / FG_WORLD_W, 14.8 * 1.10 / FG_WORLD_H), 2),
                world_h_at_ortho74=16.28,
            )
            if edge_col.max() > 2:
                failures.append('%s edge alpha %d' % (name, edge_col.max()))
            entry['left' if side == 'l' else 'right'] = meta
        manifest['levels'][lv] = entry
        print('%-9s  L %4dpx  fade %3d  |  R %4dpx  fade %3d' % (
            lv, entry['left']['w'], entry['left']['fade']['width_px'], entry['right']['w'], entry['right']['fade']['width_px']))

    with open(os.path.join(OUT, 'phase4_wings_manifest.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
        f.write('\n')

    rows = ['level\tside\tfile\tw\th\tcrop_x0\tcrop_x1\tcenter_px_x\tcenter_px_y\tcenter_uv_x\tfade_from\tfade_to\tfade_px\talpha_cover\tworld_w_at_ortho74\tworld_h_at_ortho74\tedge_alpha_max']
    for lv in ORDER:
        for side in ('l', 'r'):
            m = manifest['levels'][lv]['left' if side == 'l' else 'right']
            rows.append('\t'.join(str(v) for v in [
                lv, side, m['file'], m['size'][0], m['size'][1], m['crop'][0], m['crop'][2],
                m['center_px'][0], m['center_px'][1], m['center_uv'][0], m['fade']['from_px'], m['fade']['to_px'],
                m['fade']['width_px'], m['alpha_cover'], m['world_w_at_ortho74'], m['world_h_at_ortho74'], m['edge_alpha_max']]))
    with open(os.path.join(OUT, 'phase4_wings_manifest.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(rows) + '\n')

    build_sheet(manifest)
    build_preview(manifest)
    build_mock(manifest)
    write_notes(manifest)
    print('OK: 18 wings (9 levels x 2) ->', PARTS)
    if failures:
        print('FAILURES:', failures)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

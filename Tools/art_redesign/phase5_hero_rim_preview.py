#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase 5A: PIL-модель rim-light (НЕ скриншот Unity) в игровом масштабе 66 px/мир-юнит.

Приближает то, что дадут 4 аддитивных дубля bodyRenderer (Art.AdditiveMaterial, золото,
offset 4x0.045 мира, alpha 0.62 -> здесь 0.62) + нормализованные k из phase5_hero_scale_manifest.json.
Текстура умножается на цвет (как в SpriteRenderer.color), складывается аддитивно, тело сверху.
Смотреть только для оценки силы/оттенка контура; финально — скриншоты из Unity (лид).

Запуск: python Tools/art_redesign/phase5_hero_rim_preview.py
"""
import os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ANIM = os.path.join(ROOT, 'Assets', 'Game', 'Resources', 'Art', 'characters', 'player', 'anim')
MANIFEST = os.path.join(HERE, 'phase5_hero_scale_manifest.json')
OUT = os.path.join(HERE, 'preview', 'phase5_hero_rim_preview.jpg')
PXW = 66.0          # screen px per world unit (1600x900, camera ~13.6 world high)
BODYNORM = 0.67965  # 2.4 / (904/256)
RIM_ALPHA = 0.62    # PuppetRig.RimLightColor.a
RIM_OFFSET = 0.045  # PuppetRig.RimLightOffset (world units, player k=1)
RIM_RGB = np.array([1.00, 0.88, 0.62], np.float32)
SAMPLES = ['idle_00', 'run_02', 'jump_00', 'dash_02', 'attack_02', 'hit_01', 'death_02']


def main():
    man = json.load(open(MANIFEST, encoding='utf-8'))
    kmap = {f['file'].replace('.png', ''): f['k'] for f in man['frames']}
    tiles = []
    for name in SAMPLES:
        k = kmap.get(name, 1.0)
        im = Image.open(os.path.join(ANIM, name + '.png')).convert('RGBA')
        if abs(k - 1.0) > 1e-4:
            im = im.resize((max(1, int(round(im.width * k))), max(1, int(round(im.height * k)))), Image.Resampling.LANCZOS)
        pp = PXW * BODYNORM / 256.0
        im = im.resize((max(1, int(round(im.width * pp))), max(1, int(round(im.height * pp)))), Image.Resampling.LANCZOS)
        a = np.asarray(im).astype(np.float32) / 255.0
        h, w = a.shape[:2]
        pad = 16
        bg = np.zeros((h + 2 * pad, w + 2 * pad, 3), np.float32)
        bg[:] = np.array([30, 28, 36], np.float32) / 255.0
        base = np.zeros((h + 2 * pad, w + 2 * pad, 4), np.float32)
        base[pad:pad + h, pad:pad + w] = a
        al = base[..., 3]; rgb = base[..., :3]
        ox = int(round(RIM_OFFSET * PXW)); oy = int(round(RIM_OFFSET * PXW))
        for sx, sy in [(-1, -1), (-1, 1), (1, -1), (1, 1)]:
            sh = np.roll(np.roll(al, sy * oy, axis=0), sx * ox, axis=1)
            sc = np.roll(np.roll(rgb, sy * oy, axis=0), sx * ox, axis=1)
            bg += sh[..., None] * sc * RIM_RGB * RIM_ALPHA
        bg = bg * (1 - al[..., None]) + rgb * al[..., None]
        tiles.append((name, k, Image.fromarray(np.clip(bg * 255, 0, 255).astype(np.uint8), 'RGB')))
    W = sum(t[2].width for t in tiles) + 6 * len(tiles) + 12
    H = max(t[2].height for t in tiles) + 46
    sh = Image.new('RGB', (W, H), (19, 19, 24))
    d = ImageDraw.Draw(sh)
    try: f1 = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 15); f2 = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 11)
    except Exception: f1 = f2 = ImageFont.load_default()
    d.text((8, 6), 'PHASE 5A — rim-light MOCK (PIL-модель, НЕ скриншот Unity): 4 аддитивных дубля bodyRenderer, золото, offset 0.045 мира, alpha 0.62; k из HeroAnimScale', font=f1, fill=(246, 228, 170))
    d.text((8, 25), 'Игровой масштаб 66 px/мир-юнит (1600x900, ortho ~13.6); фон тёмный #1e1c24. Финальная сила/оттенок — по скриншотам Unity.', font=f2, fill=(160, 175, 190))
    x = 6
    for name, k, im in tiles:
        sh.paste(im, (x, 44))
        d.text((x + 2, 44 + im.height + 1), '%s  k=%.3f' % (name, k), font=f2, fill=(210, 220, 230))
        x += im.width + 6
    sh.save(OUT, quality=92)
    print('rim preview:', OUT, sh.size)


if __name__ == '__main__':
    main()

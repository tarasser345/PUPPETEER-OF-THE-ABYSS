#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase 5A: нормализация масштаба кадров hero anim (P0 Gemini: hit 1586px vs idle 900px).

Read-only по PNG. Меряет 29 кадров characters/player/anim, находит landmark «маска-лица»
(самые верхние компактные светлые компоненты -> кластер головы, площадь A пикселей),
считает k(frame) = sqrt(A(idle_00) / A(frame)) (death_* -> 1.0, намеренное оседание).
Сверяет таблицу с PuppetRig.HeroAnimScale, пишет manifest и before/after лист.

Запуск: python Tools/art_redesign/phase5_hero_scale.py
"""
import os, sys, json, re, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ANIM = os.path.join(ROOT, 'Assets', 'Game', 'Resources', 'Art', 'characters', 'player', 'anim')
BODY = os.path.join(ROOT, 'Assets', 'Game', 'Resources', 'Art', 'characters', 'player', 'body.png')
RIG = os.path.join(ROOT, 'Assets', 'Game', 'Scripts', 'Player', 'PuppetRig.cs')
PREV = os.path.join(HERE, 'preview')
SHEET = os.path.join(PREV, 'phase5_hero_scale_sheet.jpg')
MANIFEST = os.path.join(HERE, 'phase5_hero_scale_manifest.json')
CLIPS = ['idle', 'run', 'jump', 'dash', 'attack', 'hit', 'death']

# --- пороги pale-маски (как в анализе): светлая низконасыщенная кость маски-лица ---
PALE_ALPHA = 128
PALE_MIN = 140
PALE_CHROMA = 75
PALE_MIN_AREA = 250
# доля ширины alpha-bbox: отсекает длинные светлые дуги/клинки от компактной головы
HEAD_MAX_W_FRAC = 0.24


def label_components(mask):
    h, w = mask.shape
    lab = np.zeros((h, w), np.int32)
    comps = []
    cid = 0
    for yy in range(h):
        for xx in np.where(mask[yy] & (lab[yy] == 0))[0]:
            cid += 1
            st = [(yy, int(xx))]
            lab[yy, xx] = cid
            a = 0; x0 = x1 = int(xx); y0 = y1 = yy
            while st:
                cy, cx = st.pop(); a += 1
                x0 = min(x0, cx); x1 = max(x1, cx); y0 = min(y0, cy); y1 = max(y1, cy)
                for dy in (-1, 0, 1):
                    ny = cy + dy
                    if ny < 0 or ny >= h: continue
                    for dx in (-1, 0, 1):
                        nx = cx + dx
                        if 0 <= nx < w and mask[ny, nx] and lab[ny, nx] == 0:
                            lab[ny, nx] = cid; st.append((ny, nx))
            comps.append(dict(area=a, x0=x0, x1=x1, y0=y0, y1=y1))
    return comps


def head_measure(im):
    """Кластер светлой маски-лица: самые верхние компактные pale-компоненты."""
    a = np.asarray(im).astype(np.float32)
    al = a[..., 3]
    ys = np.where((al > 30).any(axis=1))[0]
    xs = np.where((al > 30).any(axis=0))[0]
    y0, y1 = int(ys.min()), int(ys.max())
    x0, x1 = int(xs.min()), int(xs.max())
    aw, ah = x1 - x0 + 1, y1 - y0 + 1
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mn = np.minimum(np.minimum(r, g), b); mx = np.maximum(np.maximum(r, g), b)
    pale = (al > PALE_ALPHA) & (mn > PALE_MIN) & ((mx - mn) < PALE_CHROMA)
    comps = [c for c in label_components(pale) if c['area'] >= PALE_MIN_AREA]
    cand = [c for c in comps if (c['x1'] - c['x0'] + 1) <= HEAD_MAX_W_FRAC * aw]
    if not cand:
        return None
    seed = min(cand, key=lambda c: c['y0'])  # самая верхняя компактная светлая часть = лицо
    sw = seed['x1'] - seed['x0'] + 1; sh = seed['y1'] - seed['y0'] + 1
    # соседи по маске: перекрытие bbox с seed (голова может быть из 2–3 pale-компонент из-за трещин/бликов)
    lo_x = seed['x0'] - 0.35 * sw; hi_x = seed['x1'] + 0.35 * sw
    lo_y = seed['y0'] - 0.25 * sh; hi_y = seed['y1'] + 0.5 * sh
    cl = []
    for c in cand:
        overlap_x = (c['x1'] >= lo_x) and (c['x0'] <= hi_x)
        overlap_y = (c['y1'] >= lo_y) and (c['y0'] <= hi_y)
        if c is seed or (overlap_x and overlap_y):
            cl.append(c)
    return dict(area=sum(c['area'] for c in cl),
                x0=min(c['x0'] for c in cl), x1=max(c['x1'] for c in cl),
                y0=min(c['y0'] for c in cl), y1=max(c['y1'] for c in cl),
                n=len(cl))


def alpha_bbox(im):
    a = np.asarray(im)[..., 3]
    ys = np.where((a > 30).any(axis=1))[0]; xs = np.where((a > 30).any(axis=0))[0]
    return dict(x0=int(xs.min()), y0=int(ys.min()), x1=int(xs.max()), y1=int(ys.max()),
                w=int(xs.max() - xs.min() + 1), h=int(ys.max() - ys.min() + 1))


def main():
    body = Image.open(BODY).convert('RGBA')
    body_h = body.size[1]
    body_norm = 2.4 / (body_h / 256.0)
    frames = []
    for clip in CLIPS:
        fs = sorted(f for f in os.listdir(ANIM) if f.startswith(clip + '_') and f.endswith('.png'))
        for i, f in enumerate(fs):
            im = Image.open(os.path.join(ANIM, f)).convert('RGBA')
            bb = alpha_bbox(im)
            hm = head_measure(im)
            frames.append(dict(clip=clip, idx=i, file=f, canvas=list(im.size), bbox=bb,
                               head=hm, _im=im))
    idle0 = [x for x in frames if x['file'] == 'idle_00.png'][0]
    a0 = idle0['head']['area']
    print('idle_00 head mask area = %d px^2, bbox %dx%d (%d comps)' % (
        a0, idle0['head']['x1'] - idle0['head']['x0'] + 1, idle0['head']['y1'] - idle0['head']['y0'] + 1, idle0['head']['n']))
    print('body.png %dx%d -> bodyNorm=2.4/(%d/256)=%.5f' % (body.size[0], body_h, body_h, body_norm))
    print()
    print('%-13s %5s %9s %7s %8s %8s' % ('frame', 'idx', 'alphaH', 'headA', 'k', 'h*k'))
    rows = []
    for x in frames:
        hm = x['head']
        if x['clip'] == 'death':
            k = 1.0
        elif hm and a0 > 0:
            k = round(math.sqrt(a0 / float(hm['area'])), 3)
        else:
            k = 1.0
        x['k'] = k
        x['h_after'] = int(round(x['bbox']['h'] * k))
        print('%-13s %5d %9d %7s %8.3f %8d' % (x['file'].replace('.png', ''), x['idx'], x['bbox']['h'],
              hm['area'] if hm else '-', k, x['h_after']))
        rows.append(x)

    # --- сверка таблицы с PuppetRig.HeroAnimScale
    src = open(RIG, encoding='utf-8').read()
    m = re.search(r'HeroAnimScale\s*=\s*\{(.*?)\n\s*\};', src, re.S)
    cs_ok = False
    if m:
        arrs = re.findall(r'new float\[\]\s*\{([^}]*)\}', m.group(1))
        cs = []
        for a in arrs:
            cs.append([float(v.strip().rstrip('f')) for v in a.split(',') if v.strip()])
        mine = []
        for clip in CLIPS:
            mine.append([x['k'] for x in rows if x['clip'] == clip])
        cs_ok = cs == mine
    print()
    print('PuppetRig.HeroAnimScale matches measurement:', 'OK' if cs_ok else 'MISMATCH')
    if not cs_ok and m:
        print('  c#:', cs); print('  py:', mine)

    # --- manifest
    manifest = dict(
        phase='5A', anchor='idle_00 head-mask area (pale face cluster)', idle_head_area_px2=a0,
        body=dict(file='characters/player/body.png', size=list(body.size), bodyNorm=round(body_norm, 6)),
        formula='k = round(sqrt(A(idle_00)/A(frame)), 3); death_*: k=1.0',
        frames=[{k2: v for k2, v in x.items() if not k2.startswith('_')} for x in rows],
    )
    with open(MANIFEST, 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    print('manifest:', MANIFEST)

    # --- before/after sheet
    os.makedirs(PREV, exist_ok=True)
    PXW = 40.0  # экранных px на 1 мировой юнит (для компактного листа)
    F = PXW * body_norm / 256.0  # art px -> sheet px
    def font(sz, bold=False):
        try:
            return ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf' if bold else 'C:/Windows/Fonts/segoeui.ttf', sz)
        except Exception:
            return ImageFont.load_default()
    f_title = font(19, True); f_h = font(13, True); f_l = font(11); f_s = font(9)
    LABEL = 130; GAP = 5; PADX = 8; TOP = 70;
    # widths per clip: max frame width after scaling to sheet px
    rows_out = []
    for clip in CLIPS:
        xs = [x for x in rows if x['clip'] == clip]
        wmax = max(int(round(x['canvas'][0] * F)) for x in xs)
        hmax = max(int(round(x['bbox']['h'] * F)) for x in xs)  # before max (after <= before)
        rows_out.append((clip, xs, wmax, hmax))
    widths = []
    for clip, xs, wmax, hmax in rows_out:
        w = 0
        for x, x2 in zip(xs, [q for q in xs]):
            w += max(int(round(x['canvas'][0] * F * x['k'])), int(round(x['canvas'][0] * F))) + GAP
        widths.append(w)
    W = LABEL + max(widths) + 2 * PADX + 12
    # высоты: BEFORE (по alpha height) и AFTER
    def subrow_h(xs):
        return max(int(round(x['bbox']['h'] * F)) for x in xs) + 18
    H = TOP + 28
    for clip, xs, wmax, hmax in rows_out:
        H += subrow_h(xs) + subrow_h(xs) + 30
    H += 118
    sh = Image.new('RGB', (W, H), (26, 25, 32))
    d = ImageDraw.Draw(sh)
    d.text((10, 8), 'PHASE 5A — hero anim scale BEFORE / AFTER (per-frame normalization by head-mask area)', font=f_title, fill=(246, 228, 170))
    d.text((10, 34), 'BEFORE = current runtime (bodyNorm x 1.0): alpha-height 900–1586 px.   AFTER = bodyNorm x k(frame), k = sqrt(A_head(idle_00)/A_head(frame)); death_* untouched (k=1.0).', font=f_l, fill=(190, 205, 218))
    d.text((10, 50), 'Source: characters/player/anim (29 frames), bodyNorm=2.4/(%d/256)=%.5f; sheet %.0f px/world; зелёная линия = высота idle_00 (900 px = 2.4 мира).' % (body_h, body_norm, PXW), font=f_s, fill=(150, 160, 172))
    y = TOP
    ref_h = int(round(900 * F))
    for clip, xs, wmax, hmax in rows_out:
        for phase in ('BEFORE', 'AFTER'):
            rh = subrow_h(xs) + 12
            base = y + rh - 8
            # dashed idle-height reference
            dd = 5
            xx = LABEL
            while xx < W - 8:
                d.line([(xx, base - ref_h), (xx + dd, base - ref_h)], fill=(70, 130, 96), width=1); xx += dd * 2
            d.text((8, y + 6), ('%s' % clip) if phase == 'BEFORE' else '', font=f_h, fill=(240, 222, 165))
            d.text((8, y + 22), phase + ('  (k=1.0)' if phase == 'BEFORE' else '  (bodyNorm x k)'), font=f_s,
                   fill=(150, 165, 180) if phase == 'BEFORE' else (150, 210, 170))
            x = LABEL
            for q in xs:
                k = q['k'] if phase == 'AFTER' else 1.0
                im = q['_im']
                tw = max(1, int(round(im.width * F * k))); th = max(1, int(round(im.height * F * k)))
                sm = im.resize((tw, th), Image.Resampling.LANCZOS)
                cellw = max(int(round(q['canvas'][0] * F)), tw)
                px = x + (cellw - tw) // 2
                py = base - th
                sh.paste(sm, (px, py), sm)
                lab = q['file'].replace('.png', '')
                d.text((x + 1, y + 2), '%s' % lab.replace(clip + '_', ''), font=f_s, fill=(165, 185, 205))
                hh = q['bbox']['h'] if phase == 'BEFORE' else q['h_after']
                d.text((x + 1, y + 14), '%d px' % hh, font=f_s,
                       fill=(210, 220, 230) if phase == 'BEFORE' else (156, 226, 170))
                x += cellw + GAP
            y += rh + 8
        y += 14
    foot = 'AFTER heights: idle 900–908 · run 727–780 · jump 820–937 · dash 726–811 · attack 735–842 · hit 940 / 793 · death unchanged 863…398'
    d.text((10, H - 58), foot, font=f_l, fill=(230, 215, 165))
    d.text((10, H - 40), 'k-values: idle [1.000 0.999 0.969 0.964] · run [0.928 0.944 0.928 0.899 0.937 0.950] · jump [0.990 0.991 1.015 1.014] · dash [0.715 0.710 0.702] · attack [0.926 0.938 0.976 0.977 0.971] · hit [0.593 0.519] · death [1×5]',
           font=f_s, fill=(150, 160, 172))
    sh.save(SHEET, quality=90)
    print('sheet:', SHEET, sh.size)
    print('BEFORE alpha-height range:', min(x['bbox']['h'] for x in rows), '..', max(x['bbox']['h'] for x in rows))
    print('AFTER  alpha-height range (excluding death):', min(x['h_after'] for x in rows if x['clip'] != 'death'), '..', max(x['h_after'] for x in rows if x['clip'] != 'death'))
    return 0 if cs_ok else 1


if __name__ == '__main__':
    sys.exit(main())

"""Prepare Gemini Neo backgrounds for Unity (2048x1152, 16:9)."""
from PIL import Image, ImageEnhance, ImageFilter, ImageDraw, ImageFont
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, 'Tools', 'art_redesign', 'source')
OUT = os.path.join(ROOT, 'Tools', 'art_redesign', 'processed', 'env')
PREV = os.path.join(ROOT, 'Tools', 'art_redesign', 'preview')
os.makedirs(OUT, exist_ok=True)
os.makedirs(PREV, exist_ok=True)

# level id -> source filename (None = reuse another level)
SOURCES = {
    'tutorial': 'tutorial_neon.jpg',
    'foyer': 'foyer_neon.jpg',
    'opera': 'opera_neon.jpg',
    'circus': 'circus_neon.jpg',
    'trial': 'trial_neon.jpg',
    'workshop': 'workshop_neon.jpg',
    'ice': 'ice_neon.jpg',
    'corridor': 'corridor_neon.jpg',
    'cabinet': 'cabinet_neon.jpg',
}
ORDER = ['tutorial','foyer','opera','circus','trial','workshop','ice','corridor','cabinet']
TARGET = (2048, 1152)

def fit_16x9(im):
    w, h = im.size
    want = 16 / 9
    if abs(w / h - want) < 0.005:
        return im
    if w / h > want:
        nw = int(round(h * want)); x = (w - nw) // 2; return im.crop((x, 0, x + nw, h))
    nh = int(round(w / want)); y = (h - nh) // 2; return im.crop((0, y, w, y + nh))

def process(im, gamma=1.06, contrast=1.03, saturation=1.06):
    im = fit_16x9(im.convert('RGB')).resize(TARGET, Image.Resampling.LANCZOS)
    if gamma != 1.0:
        lut = [min(255, int(round(255 * ((i / 255.0) ** (1.0 / gamma))))) for i in range(256)]
        im = im.point(lut * 3)
    if contrast != 1.0: im = ImageEnhance.Contrast(im).enhance(contrast)
    if saturation != 1.0: im = ImageEnhance.Color(im).enhance(saturation)
    return im

def main():
    raw = os.path.join(PREV, 'raw'); os.makedirs(raw, exist_ok=True)
    done = []
    for lid in ORDER:
        name = SOURCES[lid]
        p = os.path.join(SRC, name)
        if not os.path.exists(p):
            print('SKIP missing', lid, name); continue
        im = Image.open(p)
        out = process(im, gamma=1.06, contrast=1.03, saturation=1.06)
        dst = os.path.join(OUT, 'bg_' + lid + '.png')
        out.save(dst, optimize=True)
        out.save(os.path.join(raw, 'bg_' + lid + '.jpg'), quality=92)
        done.append(lid)
        print('OK', lid, im.size, '->', TARGET, os.path.getsize(dst)//1024, 'KB')
    # preview sheet 3 columns
    if done:
        cols = 3; cw, ch = 640, 360; bar = 34
        import math
        rows = math.ceil(len(done) / cols)
        sheet = Image.new('RGB', (cols * cw, rows * (ch + bar)), (14, 12, 18)); dr = ImageDraw.Draw(sheet)
        try: font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 20)
        except Exception: font = ImageFont.load_default()
        for i, lid in enumerate(done):
            im = Image.open(os.path.join(OUT, 'bg_' + lid + '.png')).convert('RGB').resize((cw, ch), Image.Resampling.LANCZOS)
            x = (i % cols) * cw; y = (i // cols) * (ch + bar)
            sheet.paste(im, (x, y)); dr.text((x + 12, y + ch + 4), lid, fill=(245, 224, 180), font=font)
        sp = os.path.join(PREV, 'backgrounds_sheet.jpg'); sheet.save(sp, quality=92); print('SHEET', sp)

if __name__ == '__main__':
    main()
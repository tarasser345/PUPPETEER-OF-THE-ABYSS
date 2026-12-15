from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'Assets' / 'Game' / 'Resources' / 'Art' / 'trophies' / 'stamp_removed.png'
PREVIEW = ROOT / 'Tools' / 'art_redesign' / 'preview' / 'phase6_stamp_removed_preview.png'
W, H = 1024, 360
RED = (141, 30, 24)

def font(name, size):
    return ImageFont.truetype('C:/Windows/Fonts/' + name, size)

def centered(d, y, text, fnt, fill):
    bb = d.textbbox((0, 0), text, font=fnt)
    x = (W - (bb[2] - bb[0])) // 2 - bb[0]
    d.text((x, y), text, font=fnt, fill=fill)

def main():
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([26, 24, W - 26, H - 24], radius=18, outline=RED + (232,), width=7)
    d.rounded_rectangle([44, 42, W - 44, H - 42], radius=12, outline=RED + (185,), width=3)
    centered(d, 52, 'РЕЖИССЁРСКАЯ ПРАВКА', font('georgiab.ttf', 28), RED + (225,))
    centered(d, 105, 'СНЯТО С РЕПЕРТУАРА', font('georgiab.ttf', 70), RED + (245,))
    centered(d, 244, 'СЕЗОН ПРОДОЛЖАЕТСЯ · АКТЁР ЗАМЕНЁН', font('georgiai.ttf', 31), RED + (215,))
    arr = np.asarray(im).astype(np.float32)
    rng = np.random.default_rng(6016)
    # worn rubber-stamp ink: speckles + soft uneven patches
    small = rng.random((36, 102)).astype(np.float32)
    small = np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32) / 255.0
    speck = (rng.random((H, W)) > 0.13).astype(np.float32)
    mul = np.clip(0.50 + 0.70 * small, 0.0, 1.0) * (0.55 + 0.45 * speck)
    arr[:, :, 3] *= mul
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')
    out = out.resize((512, 180), Image.LANCZOS)
    out.save(OUT, optimize=True)
    print('saved', OUT, OUT.stat().st_size // 1024, 'KB')
    bg = Image.new('RGBA', (640, 260), (33, 25, 22, 255))
    bg.alpha_composite(out, (64, 40))
    bg.convert('RGB').save(PREVIEW)

if __name__ == '__main__':
    main()
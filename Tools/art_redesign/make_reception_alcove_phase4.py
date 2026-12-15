from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
ENV = ROOT / 'Assets' / 'Game' / 'Resources' / 'Art' / 'env'
SRC = ENV / 'reception_full.png'
DST = ENV / 'reception_alcove.png'
PREVIEW = ROOT / 'Tools' / 'art_redesign' / 'preview' / 'reception_alcove_preview.png'

def main():
    im = Image.open(SRC).convert('RGBA')
    w, h = im.size
    arr = np.asarray(im).astype(np.float32)
    alpha0 = arr[:, :, 3] / 255.0
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    t = np.abs(xx - (w - 1) * 0.5) / ((w - 1) * 0.5)
    # Gothic-ish alcove: a soft pointed arch cut into the upper corners of the reception plate.
    top = 34.0 + 276.0 * np.power(t, 2.35) + 7.0 * np.sin(xx * 0.013 + 0.4) + 4.0 * np.sin(xx * 0.041 + 1.3)
    arch = np.clip((yy - top) / 58.0, 0.0, 1.0)
    arch = arch * arch * (3.0 - 2.0 * arch)
    # Slightly organic ragged edge at the top of the arch (torn proscenium).
    ragged = np.clip((yy - top + 5.0 * np.sin(xx * 0.057 + 0.2)) / 24.0, 0.0, 1.0)
    ragged = ragged * ragged * (3.0 - 2.0 * ragged)
    arch = np.minimum(arch, ragged)
    a = alpha0 * arch

    # Seat the plate in the Foyer: darken the hot reception lamps, add a soft inner vignette.
    rgb = arr[:, :, :3].copy()
    rgb *= np.array([0.80, 0.81, 0.82], dtype=np.float32)
    # Warm/cool shift so the greens match the dimmed Foyer backdrop.
    rgb[:, :, 0] *= 0.96
    rgb[:, :, 1] *= 0.995
    rgb[:, :, 2] *= 1.03
    side = np.minimum(xx, w - 1 - xx) / 190.0
    side = np.clip(side, 0.0, 1.0)
    side = side * side * (3.0 - 2.0 * side)
    depth = 0.70 + 0.30 * np.clip((yy - top) / 150.0, 0.0, 1.0)
    vign = (0.76 + 0.24 * side) * depth
    rgb *= vign[:, :, None]
    rgb = np.clip(rgb, 0, 255)

    # Soft shadow halo outside the arch so the plate nests into the wall instead of sitting on it.
    mask_img = Image.fromarray((a * 255).astype(np.uint8), 'L')
    blur = np.asarray(mask_img.filter(ImageFilter.GaussianBlur(26))).astype(np.float32) / 255.0
    shadow_a = np.clip(blur * 1.35 - a * 0.7, 0.0, 1.0) * 0.60
    canvas = np.zeros((h, w, 4), dtype=np.float32)
    canvas[:, :, :3] = np.array([3.0, 3.5, 4.0], dtype=np.float32)
    canvas[:, :, 3] = shadow_a * 255.0
    out = canvas.copy()
    ai = np.clip(a, 0.0, 1.0)[:, :, None]
    out[:, :, :3] = rgb * ai + out[:, :, :3] * (1.0 - ai)
    out[:, :, 3] = np.clip(a * 255.0 + out[:, :, 3] * (1.0 - a), 0, 255)
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA').save(DST, optimize=True)
    print('saved', DST, DST.stat().st_size // 1024, 'KB')

    # Preview over a neutral dark foyer-like field (not part of the game).
    bg = Image.new('RGBA', (1600, 900), (28, 33, 28, 255))
    plate = Image.open(DST).convert('RGBA').resize((820, 410), Image.LANCZOS)
    bg.alpha_composite(plate, (390, 300))
    bg.convert('RGB').save(PREVIEW, quality=92)
    print('preview', PREVIEW)

if __name__ == '__main__':
    main()
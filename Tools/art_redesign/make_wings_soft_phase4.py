from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
PARTS = ROOT / 'Assets' / 'Game' / 'Resources' / 'Art' / 'env' / 'parts'
OUT = ROOT / 'Assets' / 'Game' / 'Resources' / 'Art' / 'env' / 'parts_soft'
OUT.mkdir(parents=True, exist_ok=True)
IDS = ['tutorial','foyer','opera','circus','trial','workshop','ice','corridor','cabinet']
FADE = 120

def main():
    for lid in IDS:
        for side in ('l', 'r'):
            src = PARTS / (lid + '_wing_' + side + '.png')
            im = Image.open(src).convert('RGBA')
            a = np.asarray(im).copy()
            w = a.shape[1]
            ramp = np.ones(w, dtype=np.float32)
            t = np.linspace(0.0, 1.0, FADE, dtype=np.float32)
            t = t * t * (3.0 - 2.0 * t)
            if side == 'l':
                ramp[:FADE] = t
            else:
                ramp[-FADE:] = t[::-1]
            a[:, :, 3] = (a[:, :, 3].astype(np.float32) * ramp[None, :]).astype(np.uint8)
            dst = OUT / src.name
            Image.fromarray(a, 'RGBA').save(dst, optimize=True)
            print(dst.name, a.shape[1], a.shape[0], dst.stat().st_size // 1024, 'KB')

if __name__ == '__main__':
    main()
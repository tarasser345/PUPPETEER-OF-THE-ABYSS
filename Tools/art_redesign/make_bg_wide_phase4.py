from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[2]
ENV = ROOT / 'Assets' / 'Game' / 'Resources' / 'Art' / 'env'
IDS = ['tutorial','foyer','opera','circus','trial','workshop','ice','corridor','cabinet']
EXT = 512

def main():
    report = []
    for lid in IDS:
        src = ENV / ('bg_' + lid + '.png')
        dst = ENV / ('bg_' + lid + '_wide.png')
        im = Image.open(src)
        w, h = im.size
        assert (w, h) == (2048, 1152), (src, im.size)
        left = ImageOps.mirror(im.crop((0, 0, EXT, h)))
        right = ImageOps.mirror(im.crop((w - EXT, 0, w, h)))
        wide = Image.new(im.mode, (w + 2 * EXT, h))
        wide.paste(left, (0, 0))
        wide.paste(im, (EXT, 0))
        wide.paste(right, (EXT + w, 0))
        wide.save(dst, optimize=True)
        report.append((lid, wide.size, dst.stat().st_size // 1024))
        print(lid, wide.size, dst.stat().st_size // 1024, 'KB')
    return report

if __name__ == '__main__':
    main()
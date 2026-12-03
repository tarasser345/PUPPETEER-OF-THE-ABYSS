"""Тесты пайплайна подготовки ассетов ресепшна (без Unity).

Запуск: python Tools/staging/reception/test_prepare_assets.py
"""
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "prepare_reception_assets.py")


def make_back(path, w=1600, h=900):
    im = Image.new("RGB", (w, h), (40, 24, 30))
    d = ImageDraw.Draw(im)
    d.rectangle((0, h // 2, w, h), fill=(70, 45, 35))
    d.rectangle((w // 3, h // 5, w // 3 + 300, h // 2), fill=(120, 90, 50))
    im.save(path)


def make_desk_green(path, w=1600, h=900):
    im = Image.new("RGB", (w, h), (0, 255, 0))
    d = ImageDraw.Draw(im)
    # Стойка в нижней части кадра
    d.rectangle((w // 3, int(h * 0.72), 2 * w // 3, h), fill=(90, 55, 30))
    d.rectangle((w // 3, int(h * 0.72), 2 * w // 3, int(h * 0.75)), fill=(190, 150, 70))
    im.save(path)


def alpha_stats(path):
    im = Image.open(path).convert("RGBA")
    a = im.getchannel("A")
    h = a.histogram()
    return im.size, h[0], h[255], sum(h[1:255])


def main():
    with tempfile.TemporaryDirectory() as td:
        back = os.path.join(td, "back.png")
        desk = os.path.join(td, "desk.png")
        out = os.path.join(td, "out")
        make_back(back)
        make_desk_green(desk)
        r = subprocess.run(
            [sys.executable, SCRIPT, "--back", back, "--desk", desk, "--out", out],
            capture_output=True, text=True, encoding="utf-8")
        print(r.stdout)
        print(r.stderr)
        assert r.returncode == 0, "prepare script failed"

        bpath = os.path.join(out, "reception_back.png")
        dpath = os.path.join(out, "reception_desk.png")
        assert os.path.exists(bpath) and os.path.exists(dpath), "outputs missing"

        bsize, b0, b255, bsemi = alpha_stats(bpath)
        dsize, d0, d255, dsemi = alpha_stats(dpath)
        print("back", bsize, "alpha0", b0, "alpha255", b255, "semi", bsemi)
        print("desk", dsize, "alpha0", d0, "alpha255", d255, "semi", dsemi)

        assert bsize == (2048, 1024), bsize
        assert dsize == (2048, 1024), dsize
        assert b0 > 1000, "background has no feathered transparent edge"
        assert bsemi > 1000, "background has no soft alpha edge"
        assert d0 > 1000000, "desk green background was not keyed out"
        assert d255 > 1000, "desk has no opaque pixels"
        assert dsemi > 100, "desk has no anti-aliased edge"
        # зелёного не должно остаться в непрозрачных пикселях
        dim = Image.open(dpath).convert("RGBA")
        px = dim.load()
        greenish = 0
        for y in range(0, dim.size[1], 7):
            for x in range(0, dim.size[0], 7):
                r_, g_, b_, a_ = px[x, y]
                if a_ > 200 and g_ > 200 and max(r_, b_) < 120:
                    greenish += 1
        print("greenish opaque samples", greenish)
        assert greenish < 50, "green spill remains"

        # стойка должна быть по центру и прижата к низу
        dim = Image.open(dpath).convert("RGBA")
        bbox = dim.getbbox()
        print("desk bbox", bbox)
        assert bbox[1] > 700, "desk is not near the bottom"
        cx = (bbox[0] + bbox[2]) / 2
        assert abs(cx - 1024) < 60, "desk is not centered: %s" % cx

    print("TESTS OK")


if __name__ == "__main__":
    main()

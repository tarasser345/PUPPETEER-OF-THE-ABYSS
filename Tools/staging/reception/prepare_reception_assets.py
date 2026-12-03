"""Подготовка финальных ассетов ресепшна Кристиана (B1 фон + B2 стойка).

Usage:
  python prepare_reception_assets.py --back B1.png --desk B2.png [--out DIR]

- crop 16:9 -> 2:1 (center), resize to 2048x1024;
- desk: chroma-key green (#00FF00), despill, alpha cleanup, same crop as back;
- background: optional soft alpha feather at edges;
- writes reception_back.png / reception_desk.png + report.
"""
import argparse
import os
import sys

from PIL import Image, ImageFilter

W, H = 2048, 1024


def center_crop_2x1(im):
    im = im.convert("RGB")
    w, h = im.size
    target = 2.0
    ratio = w / h
    if ratio > target:
        new_w = int(round(h * target))
        x = (w - new_w) // 2
        return im.crop((x, 0, x + new_w, h))
    new_h = int(round(w / target))
    y = (h - new_h) // 2
    return im.crop((0, y, w, y + new_h))


def feather_alpha(im, edge=40):
    """Мягкая альфа по краям, чтобы живопись вписывалась в тёмное Фойе."""
    im = im.convert("RGBA")
    w, h = im.size
    alpha = Image.new("L", (w, h), 255)
    px = alpha.load()
    for x in range(w):
        fx = min(1.0, x / edge, (w - 1 - x) / edge)
        for y in range(h):
            fy = min(1.0, y / edge, (h - 1 - y) / edge)
            px[x, y] = int(255 * min(fx, fy))
    im.putalpha(alpha)
    return im


def key_green(im, key=(0, 255, 0), soft=70):
    """Хромакей: alpha по расстоянию до зелёного, с despill."""
    im = im.convert("RGBA")
    px = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r, g, b, src_a = px[x, y]
            dominance = g - max(r, b)
            if dominance <= 0:
                a = 255
            elif dominance >= soft:
                a = 0
            else:
                a = int(255 * (1.0 - dominance / soft))
            # Уважаем уже готовую альфу (например, стойка сразу с прозрачным фоном).
            a = min(a, src_a)
            # despill: убираем зелёный из полупрозрачных/краевых пикселей
            if a < 255:
                g2 = min(g, max(r, b) + 8)
                px[x, y] = (r, g2, b, a)
            else:
                px[x, y] = (r, g, b, a)
    return im


def clean_alpha(im):
    """Лёгкая эрозия+блюр альфы, чтобы убрать зелёную кайму."""
    r, g, b, a = im.split()
    a = a.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.2))
    return Image.merge("RGBA", (r, g, b, a))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--back", required=True)
    ap.add_argument("--desk", default="")
    ap.add_argument("--out", default=os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument("--no-feather", action="store_true")
    ap.add_argument("--keep-desk-layout", action="store_true",
                    help="не масштабировать/центрировать стойку, сохранить кадр генератора")
    ap.add_argument("--desk-height", type=float, default=0.28,
                    help="целевая высота стойки как доля кадра (если не задана --desk-width)")
    ap.add_argument("--desk-width", type=float, default=0.0,
                    help="целевая ШИРИНА стойки как доля кадра (приоритетнее --desk-height)")
    ap.add_argument("--desk-height-frac", type=float, default=0.0,
                    help="дополнительно задать высоту стойки как долю кадра (вертикальный squash)")
    ap.add_argument("--feather", type=int, default=28, help="радиус feather краёв фона, px")
    ap.add_argument("--no-sharpen", action="store_true",
                    help="не применять unsharp после апскейла")
    ap.add_argument("--bg-y", type=float, default=0.0,
                    help="вертикальный сдвиг фона в юнитах (для подгонки рам/вывески)")
    args = ap.parse_args()

    out = args.out
    os.makedirs(out, exist_ok=True)

    back = Image.open(args.back).convert("RGB")
    back = center_crop_2x1(back).resize((W, H), Image.LANCZOS)
    if not args.no_sharpen:
        back = back.filter(ImageFilter.UnsharpMask(radius=2, percent=70, threshold=2))
    if not args.no_feather:
        back = feather_alpha(back, edge=args.feather)
    back_path = os.path.join(out, "reception_back.png")
    back.save(back_path)

    report = ["back: %s %s" % (args.back, back.size)]

    if args.desk:
        desk = Image.open(args.desk)
        desk = desk.convert("RGBA")
        # Кроп делаем по той же геометрии, что и фон, ДО кеинга.
        w, h = desk.size
        target = 2.0
        if w / h > target:
            nw = int(round(h * target))
            x = (w - nw) // 2
            desk = desk.crop((x, 0, x + nw, h))
        else:
            nh = int(round(w / target))
            y = (h - nh) // 2
            desk = desk.crop((0, y, w, y + nh))
        desk = key_green(desk)
        desk = clean_alpha(desk)
        desk = desk.resize((W, H), Image.LANCZOS)
        # Обрезаем прозрачный верх/пустые края.
        bbox = desk.getbbox()
        if bbox:
            desk = desk.crop(bbox)
            if not args.keep_desk_layout:
                if args.desk_width > 0:
                    target_w = max(1, min(W, int(round(args.desk_width * W))))
                    scale = target_w / desk.size[0]
                    target_h = max(1, int(round(desk.size[1] * scale)))
                    if args.desk_height_frac > 0:
                        target_h = max(1, int(round(args.desk_height_frac * H)))
                else:
                    target_h = max(1, int(round(args.desk_height * H)))
                    scale = target_h / desk.size[1]
                    target_w = max(1, min(W, int(round(desk.size[0] * scale))))
                desk = desk.resize((target_w, target_h), Image.LANCZOS)
                if not args.no_sharpen:
                    desk = desk.filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=2))
            canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            x = (W - desk.size[0]) // 2
            y = H - desk.size[1]
            canvas.alpha_composite(desk, (x, y))
            desk = canvas
        desk_path = os.path.join(out, "reception_desk.png")
        desk.save(desk_path)
        report.append("desk: %s %s bbox=%s" % (args.desk, desk.size, bbox))

    rep_path = os.path.join(out, "prepare_report.txt")
    with open(rep_path, "w", encoding="utf-8") as f:
        f.write("\n".join(report))
    print("\n".join(report))
    print("written to", out)


if __name__ == "__main__":
    main()

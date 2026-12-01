"""Концепт-листы куклы: вид спереди и профиль.

Запуск: python Presentation/draw_sheet.py
Пишет Presentation/art/doll_front.png, doll_side.png и общий лист doll_sheet.png
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(ROOT, "art")
W, H = 1000, 1520

IVORY = (238, 229, 209)
IVORY_MID = (206, 193, 170)
IVORY_SH = (164, 150, 128)
IVORY_HL = (252, 246, 232)
INK = (10, 11, 14)
JOINT = (17, 18, 22)
JOINT_HL = (70, 72, 82)
CLOAK_TOP = (44, 46, 55)
CLOAK_BOT = (10, 11, 15)
GOLD = (201, 162, 39)
GOLD_HL = (242, 208, 122)
EYE = (255, 210, 74)
EYE_CORE = (255, 249, 220)

rng = np.random.default_rng(11)


# --------------------------------------------------------------------------- helpers
def vgrad(size, top, bottom):
    w, h = size
    col = np.zeros((h, 1, 3), dtype="float32")
    for y in range(h):
        t = y / (h - 1)
        col[y, 0] = [top[i] + (bottom[i] - top[i]) * t for i in range(3)]
    return Image.fromarray(np.repeat(col, w, axis=1).astype("uint8"), "RGB")


def background(size):
    w, h = size
    img = vgrad(size, (36, 33, 36), (6, 6, 8)).convert("RGBA")
    glow = Image.new("L", size, 0)
    ImageDraw.Draw(glow).ellipse([w * 0.08, h * 0.04, w * 0.92, h * 0.9], fill=95)
    glow = glow.filter(ImageFilter.GaussianBlur(150))
    img = Image.composite(Image.new("RGBA", size, (72, 58, 44, 255)), img,
                          glow.point(lambda p: int(p * 0.5)))
    return img


def capsule(d, a, b, r, fill):
    d.line([a, b], fill=fill, width=max(1, int(r * 2)))
    d.ellipse([a[0] - r, a[1] - r, a[0] + r, a[1] + r], fill=fill)
    d.ellipse([b[0] - r, b[1] - r, b[0] + r, b[1] + r], fill=fill)


def limb(img, a, b, r, base=IVORY, ink=INK, w=3, light=True):
    d = ImageDraw.Draw(img, "RGBA")
    capsule(d, a, b, r + w, ink + (255,))
    capsule(d, a, b, r, base + (255,))
    if light:
        hl = Image.new("RGBA", img.size, (0, 0, 0, 0))
        hd = ImageDraw.Draw(hl)
        capsule(hd, (a[0] - r * 0.38, a[1] - r * 0.38), (b[0] - r * 0.38, b[1] - r * 0.38),
                r * 0.34, IVORY_HL + (95,))
        img.alpha_composite(hl.filter(ImageFilter.GaussianBlur(7)))
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        capsule(sd, (a[0] + r * 0.42, a[1] + r * 0.42), (b[0] + r * 0.42, b[1] + r * 0.42),
                r * 0.4, IVORY_SH + (105,))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))


def joint(img, c, r):
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=JOINT + (255,))
    hl = Image.new("RGBA", img.size, (0, 0, 0, 0))
    hd = ImageDraw.Draw(hl)
    hd.ellipse([c[0] - r * 0.65, c[1] - r * 0.75, c[0] + r * 0.15, c[1] - r * 0.1],
               fill=JOINT_HL + (130,))
    img.alpha_composite(hl.filter(ImageFilter.GaussianBlur(4)))
    d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], outline=(4, 4, 6, 255), width=2)


def poly_volume(img, poly, top, bottom, outline=INK, w=4):
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).polygon(poly, fill=255)
    img.paste(vgrad(img.size, top, bottom).convert("RGBA"), (0, 0), mask)
    d = ImageDraw.Draw(img, "RGBA")
    d.line(list(poly) + [poly[0]], fill=outline + (255,), width=w, joint="curve")
    return mask


def egg(img, bbox):
    cx = (bbox[0] + bbox[2]) / 2.0
    poly = []
    for i in range(72):
        a = math.tau * i / 72
        x = cx + (bbox[2] - cx) * math.cos(a)
        y = (bbox[1] + bbox[3]) / 2.0 + (bbox[3] - bbox[1]) / 2.0 * math.sin(a)
        # чуть уже к подбородку
        if y > (bbox[1] + bbox[3]) / 2.0:
            x = cx + (x - cx) * (1.0 - 0.16 * (y - (bbox[1] + bbox[3]) / 2.0) / ((bbox[3] - bbox[1]) / 2.0))
        poly.append((x, y))
    poly_volume(img, poly, IVORY_HL, IVORY_MID, w=4)

    # тень справа
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.ellipse([bbox[2] - 90, bbox[1], bbox[2] + 40, bbox[3]], fill=(120, 100, 74, 95))
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).polygon(poly, fill=255)
    sh = sh.filter(ImageFilter.GaussianBlur(34))
    sh.putalpha(Image.composite(sh.getchannel("A"), Image.new("L", img.size, 0), mask))
    img.alpha_composite(sh)


def aging(img, spots, seed=1):
    r = np.random.default_rng(seed)
    d = ImageDraw.Draw(img, "RGBA")
    for (x, y, rad) in spots:
        for _ in range(5):
            ang = r.uniform(0, math.tau)
            lx, ly = x + math.cos(ang) * r.uniform(0, rad), y + math.sin(ang) * r.uniform(0, rad)
            seg = [(lx, ly)]
            for _ in range(int(r.integers(2, 4))):
                ang += r.uniform(-0.8, 0.8)
                ln = r.uniform(4, 12)
                lx += math.cos(ang) * ln
                ly += math.sin(ang) * ln
                seg.append((lx, ly))
            d.line(seg, fill=(92, 78, 58, int(r.integers(60, 120))), width=1)
        sx, sy = x + r.uniform(-rad, rad), y + r.uniform(-rad, rad)
        d.ellipse([sx, sy, sx + 5, sy + 4], fill=(118, 102, 78, 24))


def crack(img, pts, width=4):
    g = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(g)
    gd.line(pts, fill=GOLD_HL + (110,), width=width * 3, joint="curve")
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(img, "RGBA")
    d.line(pts, fill=GOLD + (255,), width=width, joint="curve")
    d.line(pts, fill=GOLD_HL + (255,), width=max(1, width - 2), joint="curve")


def eye(img, c, rx=25, ry=19, halo_scale=1.0):
    halo = Image.new("RGBA", img.size, (0, 0, 0, 0))
    r_halo = 30 * halo_scale
    ImageDraw.Draw(halo).ellipse([c[0] - r_halo, c[1] - r_halo, c[0] + r_halo, c[1] + r_halo],
                                 fill=EYE + (120,))
    img.alpha_composite(halo.filter(ImageFilter.GaussianBlur(14)))

    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([c[0] - rx, c[1] - ry, c[0] + rx, c[1] + ry], fill=(5, 5, 7, 255))
    d.ellipse([c[0] - rx, c[1] - ry, c[0] + rx, c[1] + ry], outline=INK + (255,), width=3)
    # внутренняя тень выемки
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.ellipse([c[0] - rx, c[1] - ry - 8, c[0] + rx, c[1] + ry - 4], fill=(0, 0, 0, 150))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))

    d.ellipse([c[0] - 9, c[1] - 8, c[0] + 9, c[1] + 8], fill=EYE + (255,))
    d.ellipse([c[0] - 4, c[1] - 3, c[0] + 4, c[1] + 3], fill=EYE_CORE + (255,))


# --------------------------------------------------------------------------- front
def front_cloak(img):
    cx = 500
    poly = [
        (cx - 128, 452), (cx - 166, 470), (cx - 186, 520), (cx - 176, 600),
        (cx - 196, 760), (cx - 214, 940), (cx - 206, 1052),
    ]
    hem = [(cx - 206 + i * 412 / 9.0, 1060 - (26 if i % 2 == 0 else 2)) for i in range(10)]
    poly += hem
    poly += [
        (cx + 206, 1052), (cx + 214, 940), (cx + 196, 760), (cx + 176, 600),
        (cx + 186, 520), (cx + 166, 470), (cx + 128, 452),
    ]
    poly_volume(img, poly, CLOAK_TOP, CLOAK_BOT, w=4)

    d = ImageDraw.Draw(img, "RGBA")
    # складки
    for f in ([(cx - 120, 540), (cx - 150, 760), (cx - 140, 1000)],
              [(cx - 30, 620), (cx - 44, 830), (cx - 30, 1040)],
              [(cx + 96, 600), (cx + 118, 820), (cx + 104, 1030)],
              [(cx + 170, 540), (cx + 186, 720), (cx + 176, 980)]):
        d.line(f, fill=(3, 4, 6, 95), width=4, joint="curve")
        d.line([(x + 7, y) for x, y in f], fill=(72, 76, 88, 70), width=2, joint="curve")

    # застёжка плаща
    d.line([(cx, 500), (cx - 8, 700), (cx - 2, 900), (cx, 1040)],
           fill=(4, 4, 6, 190), width=4, joint="curve")

    # воротник-стойка вокруг шеи
    d.polygon([(cx - 110, 470), (cx - 78, 402), (cx - 34, 452), (cx + 34, 452),
               (cx + 78, 402), (cx + 110, 470)], fill=(20, 21, 27, 255),
              outline=(4, 4, 6, 255))
    d.line([(cx - 78, 402), (cx - 34, 452)], fill=(96, 72, 40, 150), width=2)
    d.line([(cx + 78, 402), (cx + 34, 452)], fill=(96, 72, 40, 150), width=2)


def band(img, a, b, w, fill, edge=(4, 4, 6, 220), hi=(88, 70, 48, 120)):
    from math import hypot
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln = hypot(dx, dy) or 1.0
    nx, ny = -dy / ln * w * 0.5, dx / ln * w * 0.5
    poly = [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny),
            (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)]
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon(poly, fill=fill, outline=edge)
    d.line([(a[0] + nx * 0.6, a[1] + ny * 0.6), (b[0] + nx * 0.6, b[1] + ny * 0.6)], fill=hi, width=2)


def front_belt(img):
    a, b = (318, 596), (684, 886)
    band(img, a, b, 44, (26, 22, 21, 255))
    d = ImageDraw.Draw(img, "RGBA")

    bx, by = 500, 742
    d.rounded_rectangle([bx - 34, by - 30, bx + 34, by + 30], radius=9,
                        fill=(24, 20, 18, 255), outline=GOLD + (255,), width=4)
    d.rounded_rectangle([bx - 14, by - 12, bx + 14, by + 12], radius=3,
                        outline=GOLD_HL + (235,), width=2)


def draw_front(img):
    cx = 500

    # --- ноги
    for dx in (-54, 54):
        hip = (cx + dx, 1000)
        knee = (cx + dx * 1.1, 1190)
        ankle = (cx + dx * 1.16, 1368)
        limb(img, hip, knee, 33)
        joint(img, knee, 22)
        limb(img, knee, ankle, 28)
        joint(img, ankle, 16)

        d = ImageDraw.Draw(img, "RGBA")
        x0 = ankle[0] - 34
        x1 = ankle[0] + 34 + (16 if dx > 0 else -16)
        d.rounded_rectangle([x0, 1376, x1, 1424], radius=13,
                            fill=IVORY_MID + (255,), outline=INK + (255,), width=4)
        d.rounded_rectangle([x0, 1410, x1, 1424], radius=6, fill=(20, 20, 24, 255))

    # --- рукава (под плащом): торчат только манжеты
    limb(img, (cx - 108, 500), (cx - 168, 780), 33, base=(32, 34, 41))
    limb(img, (cx + 108, 500), (cx + 168, 780), 33, base=(32, 34, 41))

    front_cloak(img)
    front_belt(img)

    # --- левая рука (справа от зрителя): предплечье из манжеты
    joint(img, (cx + 168, 782), 17)
    limb(img, (cx + 168, 782), (cx + 184, 930), 22)
    joint(img, (cx + 184, 930), 13)
    limb(img, (cx + 184, 930), (cx + 190, 968), 20)
    d = ImageDraw.Draw(img, "RGBA")
    for k in range(3):
        d.line([(cx + 178 + k * 8, 970), (cx + 175 + k * 8, 994)],
               fill=IVORY_SH + (220,), width=5)
    d.ellipse([cx + 168, 962, cx + 212, 1006], outline=INK + (255,), width=3)

    # --- правая рука (слева): сломана, спрятана под плащом — только намёк на культю
    d = ImageDraw.Draw(img, "RGBA")
    d.line([(cx - 178, 690), (cx - 196, 840), (cx - 176, 970)],
           fill=(3, 4, 6, 150), width=6, joint="curve")

    # --- шея
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([cx - 24, 400, cx + 24, 470], fill=JOINT + (255,))
    d.line([(cx - 14, 404), (cx - 14, 466)], fill=JOINT_HL + (120,), width=3)

    # --- голова
    egg(img, [cx - 96, 148, cx + 96, 418])
    eye(img, (cx - 44, 296), 25, 19)
    eye(img, (cx + 44, 296), 25, 19)

    # трещина у правого глаза героя (слева на картинке) + ответвления
    crack(img, [(cx - 44, 150), (cx - 58, 210), (cx - 36, 244), (cx - 54, 292), (cx - 40, 330),
                (cx - 48, 372)])
    d = ImageDraw.Draw(img, "RGBA")
    d.line([(cx - 36, 244), (cx + 6, 232)], fill=GOLD + (210,), width=3)
    d.line([(cx - 54, 292), (cx - 88, 310)], fill=GOLD + (190,), width=2)

    aging(img, [(cx + 34, 350, 34), (cx + 52, 196, 24), (cx - 74, 220, 20)], 3)


# --------------------------------------------------------------------------- side
def side_cloak(img):
    cx = 500
    poly = [
        (cx - 96, 452), (cx - 150, 480), (cx - 172, 560), (cx - 158, 700),
        (cx - 186, 880), (cx - 190, 1052),
    ]
    hem = [(cx - 190 + i * 300 / 7.0, 1058 - (24 if i % 2 == 0 else 2)) for i in range(8)]
    poly += hem
    poly += [(cx + 110, 1052), (cx + 128, 900), (cx + 116, 720),
             (cx + 122, 560), (cx + 96, 480), (cx + 70, 452)]
    poly_volume(img, poly, CLOAK_TOP, CLOAK_BOT, w=4)

    d = ImageDraw.Draw(img, "RGBA")
    for f in ([(cx - 110, 540), (cx - 140, 780), (cx - 130, 1010)],
              [(cx - 20, 600), (cx - 4, 820), (cx - 14, 1030)],
              [(cx + 80, 560), (cx + 96, 780), (cx + 84, 1000)]):
        d.line(f, fill=(3, 4, 6, 95), width=4, joint="curve")
        d.line([(x + 6, y) for x, y in f], fill=(70, 74, 86, 65), width=2, joint="curve")

    # воротник
    d.polygon([(cx - 90, 468), (cx - 58, 404), (cx + 10, 440), (cx + 96, 470),
               (cx + 96, 500), (cx - 90, 500)], fill=(20, 21, 27, 255), outline=(4, 4, 6, 255))


def side_belt(img):
    a, b = (354, 590), (576, 872)
    band(img, a, b, 42, (24, 20, 19, 255))
    d = ImageDraw.Draw(img, "RGBA")
    bx, by = 468, 734
    d.rounded_rectangle([bx - 32, by - 28, bx + 32, by + 28], radius=8,
                        fill=(24, 20, 18, 255), outline=GOLD + (255,), width=4)
    d.rounded_rectangle([bx - 13, by - 11, bx + 13, by + 11], radius=3,
                        outline=GOLD_HL + (230,), width=2)


def draw_side(img):
    cx = 500

    # ноги: дальняя и ближняя
    for (dx, shade) in ((-24, True), (46, False)):
        hip = (cx + dx, 1046)
        knee = (cx + dx + 14, 1246)
        ankle = (cx + dx + 22, 1424)
        limb(img, hip, knee, 29, base=IVORY_MID if shade else IVORY)
        joint(img, knee, 19)
        limb(img, knee, ankle, 25, base=IVORY_MID if shade else IVORY)
        joint(img, ankle, 14)
        d = ImageDraw.Draw(img, "RGBA")
        d.rounded_rectangle([ankle[0] - 26, 1430, ankle[0] + 56, 1474], radius=13,
                            fill=(IVORY_MID if shade else IVORY) + (255,),
                            outline=INK + (255,), width=4)
        d.rounded_rectangle([ankle[0] - 26, 1462, ankle[0] + 56, 1474], radius=6,
                            fill=(20, 20, 24, 255))

    # рукав под плащом
    limb(img, (cx + 40, 500), (cx + 104, 760), 32, base=(32, 34, 41))

    side_cloak(img)
    side_belt(img)

    # ближняя рука: предплечье из манжеты
    joint(img, (cx + 104, 762), 17)
    limb(img, (cx + 104, 762), (cx + 122, 920), 22)
    joint(img, (cx + 122, 920), 13)
    limb(img, (cx + 122, 920), (cx + 128, 966), 20)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([cx + 124, 964, cx + 176, 1016], outline=INK + (255,), width=3)
    for k in range(3):
        d.line([(cx + 136 + k * 8, 976), (cx + 134 + k * 8, 1004)], fill=IVORY_SH + (220,), width=6)

    # шея
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([cx - 22, 400, cx + 24, 470], fill=JOINT + (255,))
    d.line([(cx - 12, 404), (cx - 12, 466)], fill=JOINT_HL + (120,), width=3)

    # голова в профиль: яйцо, лицо чуть выступает вперёд
    egg(img, [cx - 92, 148, cx + 104, 418])
    soft = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(soft).ellipse([cx + 60, 210, cx + 126, 350], fill=IVORY_MID + (140,))
    img.alpha_composite(soft.filter(ImageFilter.GaussianBlur(16)))

    eye(img, (cx + 40, 292), 21, 16, 0.45)
    crack(img, [(cx + 62, 152), (cx + 44, 208), (cx + 66, 240), (cx + 44, 286), (cx + 56, 330)])
    d = ImageDraw.Draw(img, "RGBA")
    d.line([(cx + 66, 240), (cx + 96, 228)], fill=GOLD + (200,), width=3)

    aging(img, [(cx - 40, 350, 30), (cx - 60, 200, 22)], 7)

    # сзади — тень от спрятанной руки
    d.line([(cx - 150, 600), (cx - 172, 800), (cx - 158, 980)],
           fill=(4, 4, 6, 130), width=7, joint="curve")


# --------------------------------------------------------------------------- finish
def finish(img, size):
    img = img.filter(ImageFilter.GaussianBlur(0.3))
    arr = np.array(img.convert("RGB")).astype("float32")
    arr = np.clip(arr + rng.normal(0, 5, (size[1], size[0], 1)), 0, 255)

    y, x = np.ogrid[:size[1], :size[0]]
    r = np.sqrt(((x - size[0] * 0.5) / (size[0] * 0.75)) ** 2 +
                ((y - size[1] * 0.5) / (size[1] * 0.78)) ** 2)
    v = np.clip(1.22 - r * 1.05, 0, 1)[:, :, None]
    arr = arr * v
    return Image.fromarray(np.clip(arr, 0, 255).astype("uint8"), "RGB")


def shadow_under(img):
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([310, 1424, 706, 1486], fill=(0, 0, 0, 180))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(30)))


def main():
    os.makedirs(ART, exist_ok=True)

    front = background((W, H))
    shadow_under(front)
    draw_front(front)
    front_img = finish(front, (W, H))
    front_img.save(os.path.join(ART, "doll_front.png"), "PNG", optimize=True)

    side = background((W, H))
    shadow_under(side)
    draw_side(side)
    side_img = finish(side, (W, H))
    side_img.save(os.path.join(ART, "doll_side.png"), "PNG", optimize=True)

    sheet = Image.new("RGB", (W * 2, H), (16, 16, 20))
    sheet.paste(front_img, (0, 0))
    sheet.paste(side_img, (W, 0))
    sheet.save(os.path.join(ART, "doll_sheet.png"), "PNG", optimize=True)

    print("saved front/side/sheet")


if __name__ == "__main__":
    main()

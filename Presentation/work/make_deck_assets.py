# -*- coding: utf-8 -*-
"""Deck textures, overlays, cleaned concept sheet and a death screen."""
import os, math, random, sys
sys.path.insert(0, os.path.dirname(__file__))
import make_art as A
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageEnhance, ImageOps

ROOT = A.ROOT
OUT = A.OUT
R = random.Random(23)

INK = (10, 12, 16)
DEEP = (18, 22, 31)
GOLD = (201, 161, 90)
IVORY = (239, 230, 214)


def bg_content():
    W, H = 1920, 1080
    img = A.vgrad((W, H), (24, 28, 36), (7, 8, 11)).convert("RGBA")
    # soft theatrical light
    img = A.screen_glow(img, (1560, 60), 950, (200, 150, 80), 26)
    img = A.screen_glow(img, (240, 1040), 900, (96, 38, 48), 30)
    # faint smoke / uneven paint, no obvious pattern
    smoke = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(smoke)
    for _ in range(14):
        x = R.uniform(-200, W + 200); y = R.uniform(-100, H + 100)
        rw = R.uniform(300, 900); rh = R.uniform(120, 420)
        sd.ellipse((x, y, x + rw, y + rh), fill=(90, 76, 60, R.randint(3, 9)))
    smoke = smoke.filter(ImageFilter.GaussianBlur(80))
    img = Image.alpha_composite(img, smoke)
    img = Image.alpha_composite(img, A.grain((W, H), 9, 16))
    img = A.draw_vignette(img, 150)
    img.convert("RGB").save(os.path.join(OUT, "bg_content.png"), quality=95)
    print("bg_content")


def overlays():
    W, H = 1920, 1080
    for name, side in (("overlay_left", "left"), ("overlay_right", "right"), ("overlay_bottom", "bottom"), ("overlay_top", "top")):
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        px = img.load()
        for y in range(H):
            for x in range(W):
                if side == "left":
                    t = max(0.0, 1.0 - x / (W * 0.62))
                elif side == "right":
                    t = max(0.0, 1.0 - (W - x) / (W * 0.62))
                elif side == "bottom":
                    t = max(0.0, 1.0 - (H - y) / (H * 0.62))
                else:
                    t = max(0.0, 1.0 - y / (H * 0.55))
                a = int(245 * (t ** 1.45))
                px[x, y] = (5, 6, 9, a)
        img.save(os.path.join(OUT, name + ".png"))
    print("overlays")


def concept_sheet():
    src = Image.open(os.path.join(A.ROOT, "Presentation", "work", "concept_src.jpg")).convert("RGB")
    # crop tightly around the character, inside the paper frame
    crop = src.crop((600, 520, 1730, 2220))
    g = ImageOps.grayscale(crop)
    g = ImageOps.autocontrast(g, cutoff=0.5)
    # white paper -> warm ivory, ink -> soft charcoal
    tone = ImageOps.colorize(g, black=(38, 32, 27), white=(246, 237, 221), mid=(150, 130, 108))
    # keep a hint of the original gold crack
    tone = Image.blend(tone, crop, 0.18)
    tone = ImageEnhance.Contrast(tone).enhance(1.06)

    # trim to content inside the crop
    a = g.point(lambda v: 255 if v < 205 else 0)
    bbox = a.getbbox()
    if bbox:
        pad = 40
        bbox = (max(0, bbox[0] - pad), max(0, bbox[1] - pad),
                min(tone.width, bbox[2] + pad), min(tone.height, bbox[3] + pad))
        tone = tone.crop(bbox)
    # scale to sheet
    tw, th = 980, 1460
    s = min(tw / tone.width, th / tone.height)
    tone = tone.resize((int(tone.width * s), int(tone.height * s)), Image.LANCZOS)

    W, H = 1260, 1780
    paper = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # deckled paper shape
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    md.rectangle((40, 30, W - 40, H - 40), fill=255)
    # rough lower edge
    d = ImageDraw.Draw(paper)
    d.rectangle((48, 38, W - 48, H - 52), fill=(243, 234, 218, 255))
    # paper grain
    paper = Image.alpha_composite(paper, A.grain((W, H), 8, 18))
    # fibers
    fd = ImageDraw.Draw(paper, "RGBA")
    for _ in range(600):
        x = R.uniform(50, W - 50); y = R.uniform(40, H - 55)
        fd.line((x, y, x + R.uniform(2, 20), y + R.uniform(-1, 1)), fill=(120, 100, 80, R.randint(4, 10)), width=1)
    # soft stains
    for _ in range(6):
        x = R.uniform(100, W - 200); y = R.uniform(100, H - 200)
        rw = R.uniform(80, 220); rh = rw * R.uniform(0.5, 1.0)
        st = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(st)
        sd.ellipse((x, y, x + rw, y + rh), fill=(160, 120, 70, R.randint(5, 12)))
        st = st.filter(ImageFilter.GaussianBlur(35))
        paper = Image.alpha_composite(paper, st)
    # cut the drawing off its photographed grey sheet: keep ink, drop the paper
    gg = ImageOps.grayscale(tone)
    alpha = gg.point(lambda v: max(0, min(255, int((185 - v) * 2.6))))
    rgba = tone.convert("RGBA")
    rgba.putalpha(alpha)
    px = (W - tone.width) // 2
    py = 120
    paper.alpha_composite(rgba, (px, py))
    # caption
    from PIL import ImageFont
    f = ImageFont.truetype(r"C:\Windows\Fonts\segoesc.ttf", 44)
    d = ImageDraw.Draw(paper)
    d.text((92, H - 105), "концепт · кукла", font=f, fill=(110, 82, 48, 220))
    paper.save(os.path.join(OUT, "concept_sheet.png"))
    print("concept_sheet", paper.size)


def death_screen():
    W, H = 1920, 1080
    img = Image.new("RGBA", (W, H), (11, 11, 14, 255))
    # closing curtains, still catching the last light
    cur = A.load("env/curtain.png")
    left = cur.resize((900, 1800), Image.LANCZOS).crop((0, 300, 540, 1380))
    right = ImageOps.mirror(left)
    left = A.tint(left, (0.95, 0.78, 0.8)); right = A.tint(right, (0.85, 0.7, 0.74))
    img.alpha_composite(left, (-40, 0)); img.alpha_composite(right, (W - 460, 0))
    img = A.screen_glow(img, (W / 2, 360), 520, (170, 55, 45), 55)
    A.hud_text(img, "ЗАНАВЕС ОПУЩЕН", (W / 2, 420), 100, (214, 66, 56, 245), "georgia.ttf")
    A.hud_text(img, "Оркестр смолк. Куклу поднимут снова.", (W / 2, 540), 31, (214, 200, 180, 205), "georgia.ttf")
    for i in range(5):
        h = A.load("ui/heart_0.png").resize((96, 96), Image.LANCZOS)
        h = A.tint(h, (0.72, 0.6, 0.6)); h.putalpha(190)
        img.alpha_composite(h, (66 + i * 104, 56))
    img = A.dust(img, 90, (0, 0, W, H), (255, 220, 170), 35)
    img = A.draw_vignette(img, 205)
    img.convert("RGB").save(os.path.join(OUT, "shot_death.png"), quality=94)
    print("death")

def loc_foyer():
    W, H = 1000, 1250
    img = A.vgrad((W, H), (26, 30, 38), (8, 9, 12)).convert("RGBA")
    # wall panels
    d = ImageDraw.Draw(img, "RGBA")
    for x0 in (40, 300, 700, 960):
        d.rectangle((x0, 80, x0 + 220, 720), outline=(120, 95, 58, 22), width=2)
    # cornice
    d.rectangle((0, 0, W, 70), fill=(12, 13, 17, 255))
    d.line([(0, 70), (W, 70)], fill=(170, 132, 70, 90), width=4)
    d.line([(0, 78), (W, 78)], fill=(80, 62, 36, 100), width=1)
    # curtains at edges
    cur = A.load("env/curtain.png").resize((360, 1500), Image.LANCZOS).crop((0, 150, 250, 1250))
    cur = A.tint(cur, (0.55, 0.45, 0.48))
    img.alpha_composite(cur, (-30, 0))
    img.alpha_composite(ImageOps.mirror(cur), (W - 220, 0))
    # door
    door = A.load("env/door.png").resize((420, 630), Image.LANCZOS)
    img.alpha_composite(door, (290, 200))
    img = A.screen_glow(img, (500, 240), 440, (255, 185, 100), 65)
    # lanterns
    for x in (140, 760):
        lan = A.load("env/lantern.png").resize((120, 180), Image.LANCZOS)
        img.alpha_composite(lan, (x, 430))
        img = A.screen_glow(img, (x + 60, 500), 200, (255, 185, 95), 95)
    # posters
    for x, rot in ((70, -2), (830, 2)):
        po = Image.new("RGBA", (150, 230), (22, 18, 18, 230))
        pd = ImageDraw.Draw(po)
        pd.rectangle((4, 4, 145, 225), outline=(170, 132, 70, 160), width=3)
        pd.line((20, 50, 130, 50), fill=(190, 155, 90, 120), width=2)
        pd.line((20, 70, 110, 70), fill=(190, 155, 90, 90), width=2)
        pd.line((20, 90, 120, 90), fill=(190, 155, 90, 80), width=2)
        pd.ellipse((50, 120, 100, 190), outline=(160, 120, 60, 110), width=2)
        po = po.rotate(rot, expand=True, resample=Image.BICUBIC)
        img.alpha_composite(po, (x, 250))
    # perspective checker floor
    horizon = 760
    vx = 500
    floor = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(floor)
    rows = 9
    ys = [horizon + (H - horizon) * (i / rows) ** 1.55 for i in range(rows + 1)]
    for r in range(rows):
        y0, y1 = ys[r], ys[r + 1]
        for c in range(-12, 12):
            xb0 = vx + c * 170
            xb1 = vx + (c + 1) * 170
            t0 = (y0 - horizon) / (H - horizon)
            t1 = (y1 - horizon) / (H - horizon)
            xt0 = vx + c * 170 * (0.18 + 0.82 * t0)
            xt1 = vx + (c + 1) * 170 * (0.18 + 0.82 * t0)
            xb0b = vx + c * 170 * (0.18 + 0.82 * t1)
            xb1b = vx + (c + 1) * 170 * (0.18 + 0.82 * t1)
            if (r + c) % 2 == 0:
                col = (44, 40, 38, 120)
            else:
                col = (16, 17, 21, 150)
            fd.polygon([(xt0, y0), (xt1, y0), (xb1b, y1), (xb0b, y1)], fill=col)
    img.alpha_composite(floor)
    d = ImageDraw.Draw(img)
    d.line([(0, horizon), (W, horizon)], fill=(180, 140, 75, 160), width=4)
    d.line([(0, horizon + 6), (W, horizon + 6)], fill=(60, 48, 30, 160), width=2)
    # vignette + dust
    img = A.screen_glow(img, (500, 120), 600, (255, 190, 110), 35)
    img = A.dust(img, 110, (0, 0, W, 900), (255, 220, 170), 55)
    img = A.draw_vignette(img, 215)
    img.convert("RGB").save(os.path.join(OUT, "loc_foyer.png"), quality=93)
    print("loc_foyer")


def loc_backstage2():
    W, H = 1000, 1250
    img = A.vgrad((W, H), (25, 29, 37), (8, 9, 12)).convert("RGBA")
    # wooden back wall planks
    d = ImageDraw.Draw(img, "RGBA")
    for x in range(0, W, 155):
        d.rectangle((x, 0, x + 150, H), fill=(22, 22, 25, 70))
        d.line([(x + 150, 0), (x + 150, H)], fill=(8, 8, 10, 120), width=3)
    # ropes
    for x in (90, 300, 700, 910):
        rope = A.load("env/rope.png").resize((20, 1100), Image.LANCZOS)
        rope = A.tint(rope, (120, 100, 80)); rope.putalpha(190)
        img.alpha_composite(rope, (x, 0))
    # pillar left
    pillar = A.load("env/pillar.png").resize((250, 1000), Image.LANCZOS)
    pillar = A.tint(pillar, (0.7, 0.76, 0.86))
    img.alpha_composite(pillar, (60, 250))
    # catwalk planks
    for y, x0, w in ((360, 220, 720), (690, 140, 780), (1010, 220, 720)):
        p = A.load("env/plank.png").resize((w, 54), Image.LANCZOS)
        p = A.tint(p, (0.9, 0.84, 0.78))
        img.alpha_composite(p, (x0, y))
        d.line([(x0, y + 54), (x0 + w, y + 54)], fill=(5, 5, 7, 150), width=8)
    # hanging lantern
    lan = A.load("env/lantern.png").resize((110, 165), Image.LANCZOS)
    img.alpha_composite(lan, (745, 500))
    img = A.screen_glow(img, (800, 570), 270, (255, 190, 100), 95)
    img = A.screen_glow(img, (220, 180), 420, (255, 185, 100), 35)
    img = A.dust(img, 100, (0, 0, W, 1100), (255, 220, 170), 55)
    img = A.draw_vignette(img, 210)
    img.convert("RGB").save(os.path.join(OUT, "loc_backstage.png"), quality=93)
    print("loc_backstage")


def title_ornament():
    W, H = 900, 80
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = W // 2, H // 2
    d.line((40, cy, cx - 50, cy), fill=GOLD + (210,), width=2)
    d.line((cx + 50, cy, W - 40, cy), fill=GOLD + (210,), width=2)
    # diamond
    d.polygon([(cx, cy - 12), (cx + 12, cy), (cx, cy + 12), (cx - 12, cy)], outline=GOLD + (235,), width=2)
    d.polygon([(cx, cy - 5), (cx + 5, cy), (cx, cy + 5), (cx - 5, cy)], fill=GOLD + (235,))
    for x in (40, W - 40):
        d.ellipse((x - 3, cy - 3, x + 3, cy + 3), fill=GOLD + (235,))
    img.save(os.path.join(OUT, "ornament.png"))


def corner():
    S = 220
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = GOLD + (150,)
    d.line((8, 8, 90, 8), fill=c, width=2)
    d.line((8, 8, 8, 90), fill=c, width=2)
    d.arc((30, 30, 150, 150), 180, 270, fill=c, width=2)
    d.arc((55, 55, 125, 125), 180, 270, fill=GOLD + (80,), width=1)
    d.polygon([(8, 100), (14, 94), (20, 100), (14, 106)], outline=c)
    d.polygon([(100, 8), (94, 14), (100, 20), (106, 14)], outline=c)
    img.save(os.path.join(OUT, "corner.png"))


if __name__ == "__main__":
    bg_content()
    overlays()
    concept_sheet()
    death_screen()
    loc_foyer()
    loc_backstage2()
    title_ornament()
    corner()
    print("done")


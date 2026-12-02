# -*- coding: utf-8 -*-
"""Scratch append: circus costume definitions."""
import io

PATH = r"E:\PUPPETEERS OF THE ABYSS\Tools\staging\costumes\costume_defs.py"
with io.open(PATH, encoding="utf-8") as f:
    c = f.read()

BLOCK = r'''

# ============================================================================
# 12. circus_juggler — Жонглёр «Трибль» (Цирк, circus.juggler)
# ============================================================================


def juggler_torso(img, pal):
    W, H = img.size
    lay = L.Layer((W, H))
    # diagonal asymmetric stripes
    dx = 26
    for (a, b) in ((-4, 6), (14, 22), (38, 44), (60, 74), (96, 102), (118, 128), (142, 154)):
        lay.poly([(a, 0), (b, 0), (b + dx, H), (a + dx, H)], pal["ivory"])
    img = clipped_op(img, lay, opacity=0.62, seed=1201)
    top = L.Layer((W, H))
    # pointed collar
    top.poly([(64, 48), (80, 44), (96, 48), (86, 60), (80, 64), (74, 60)], pal["coat"], smooth=True)
    top.line([(66, 50), (80, 62), (94, 50)], pal["trim"], width=0.8)
    # belt with three bells
    belt = [(40, 152), (80, 148), (120, 152), (117, 166), (80, 162), (43, 166)]
    top.poly(belt, pal["belt"], smooth=True)
    top.line([(42, 154), (80, 150), (118, 154)], pal["trim"], width=0.7)
    top.ellipse(80, 158, 5.0, 4.0, pal["trim"], outline=INK, width=0.6)
    top.ellipse(80, 158, 2.0, 1.6, pal["trim_hi"])
    for bx in (58, 102):
        top.line([(bx, 156), (bx, 164)], pal["trim_dark"], width=0.9)
        top.poly([(bx - 4, 164), (bx - 2.6, 156), (bx + 2.6, 156), (bx + 4, 164)],
                 pal["trim"], smooth=True)
        top.ellipse(bx, 164.4, 3.8, 1.2, pal["trim_dark"])
        top.ellipse(bx, 165, 0.8, 0.8, pal["trim_hi"])
    # small tails + gold edge
    top.poly([(45, 166), (63, 174), (58, 196), (40, 190)], pal["coat_dark"], smooth=True)
    top.poly([(115, 166), (97, 174), (102, 196), (120, 190)], pal["coat_dark"], smooth=True)
    top.line([(42, 168), (58, 176), (56, 192)], pal["trim"], width=0.7)
    top.line([(118, 168), (102, 176), (104, 192)], pal["trim"], width=0.7)
    img = paint(img, top, seed=1202, outline=1.2, rim=pal["rim"], rim_strength=0.4)
    return img


def juggler_arm_upper(img, pal):
    lay = L.Layer(img.size)
    # puff sleeve band + stripe
    lay.poly([(8, 34), (56, 32), (56, 44), (8, 46)], pal["ivory"], smooth=True)
    lay.line([(9, 35), (55, 33)], pal["trim"], width=0.8)
    lay.line([(9, 44), (55, 42)], L.mix(pal["ivory"], INK, 0.3), width=0.6)
    lay.line([(15, 100), (49, 98)], pal["trim"], width=1.0)
    return paint(img, lay, seed=1203, outline=1.1, rim=pal["rim"], rim_strength=0.4)


def juggler_arm_lower(img, pal):
    lay = L.Layer(img.size)
    frill(lay, 9, 47, 82, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5), n=8, r=3.8)
    frill(lay, 12, 44, 87, pal["trim"], pal["trim_hi"], n=7, r=2.8)
    lay.line([(15, 46), (41, 44.5)], pal["trim"], width=0.9)
    return paint(img, lay, seed=1204, outline=1.1, rim=pal["rim"], rim_strength=0.4)


def juggler_leg_upper(img, pal):
    lay = L.Layer((img.width, img.height))
    stripe_bands(lay, img.size, [(2, 13), (26, 34), (50, 62)], pal["ivory"], slant=0.0)
    img = clipped_op(img, lay, opacity=0.6, seed=1205)
    lay2 = L.Layer(img.size)
    lay2.line([(24, 28), (22, 72), (26, 120)], L.mix(pal["coat"], INK, 0.3), width=0.6)
    return clipped(img, lay2, seed=1206)


def juggler_leg_lower(img, pal):
    lay = L.Layer((img.width, img.height))
    stripe_bands(lay, img.size, [(4, 16), (28, 38), (52, 60)], pal["ivory"], slant=0.0)
    img = clipped_op(img, lay, opacity=0.58, seed=1207)
    lay2 = L.Layer(img.size)
    lay2.arc(32, 96, 20, 5, 0, 360, pal["trim"], width=1.6)
    return paint(img, lay2, seed=1208, outline=1.1, rim=pal["rim"], rim_strength=0.4)


register(
    id="circus_juggler",
    name_ru="Жонглёр «Трибль»",
    name_en="The Juggler",
    owner="enemy",
    location="circus",
    head="head.png",
    pal=dict(
        coat="#5C2630", coat_dark="#3A1218", trousers="#5C2630",
        ivory="#EFE4CC", trim="#C9A45C", trim_dark="#8A6A2E", trim_hi="#FFE3B0",
        belt="#4A1622", boot="#3A1A20", boot_hi="#6E3440", sole="#1A0C10",
        rim="#FFD9A0",
    ),
    mapping=dict(
        ink="ink", deep="coat_dark", slate="coat", teal="#7A3340", moss="#4E3A2E",
        wine="trim", ember="#B4552E", amber="#D8B46A", candle="#FFF4D8",
        bone="ivory", porcelain="#F6EFE0", gold="trim_dark",
    ),
    part_mapping=dict(
        arm_lower=dict(wine="coat", bone="ivory", porcelain="#F6EFE0", moss="trim"),
        leg_upper=dict(slate="coat", teal="#7A3340", wine="trim", moss="#4E3A2E",
                       bone="#EFE4CC", porcelain="#F6EFE0", gold="trim_dark"),
        leg_lower=dict(slate="coat", teal="#7A3340", wine="trim", moss="#4E3A2E",
                       bone="#EFE4CC", porcelain="#F6EFE0", gold="trim_dark"),
        foot=dict(slate="boot", teal="boot_hi", wine="boot", moss="boot", deep="sole",
                  bone="ivory", porcelain="#F6EFE0", gold="trim_dark", amber="trim"),
    ),
    tone=dict(desaturate=0.10, value=0.99),
    warp=dict(
        torso=[(0.0, 1.0), (0.16, 0.96), (0.32, 0.94), (0.55, 0.86), (0.85, 0.94), (1.0, 0.98)],
        arm_upper=[(0.0, 1.14), (0.3, 1.0), (0.8, 0.92), (1.0, 0.94)],
        arm_lower=[(0.0, 0.95), (0.5, 0.9), (1.0, 0.96)],
        leg_upper=[(0.0, 1.0), (0.4, 0.9), (1.0, 0.88)],
        leg_lower=[(0.0, 0.94), (0.5, 0.88), (1.0, 0.92)],
    ),
    post=dict(torso=juggler_torso, arm_upper=juggler_arm_upper, arm_lower=juggler_arm_lower,
              leg_upper=juggler_leg_upper, leg_lower=juggler_leg_lower,
              foot=lambda im, p: foot_style(im, p, "curl", seed=1209)),
    with_scarf=False,
    silhouette=("Лёгкий узкий силуэт (талия 0.86x) с диагональными полосами вино/крем, "
                "острым воротником, поясом с тремя бубенцами и хвостиками; рюши на "
                "манжетах, полосатые чулки, загнутые кверху остроносые туфли с "
                "бубенцом. Самый «прыгучий» силуэт Цирка."),
    costume_id="circus_juggler",
)


# ============================================================================
# 13. circus_strongman — Силач «Штанга» (Цирк, circus.strongman)
# ============================================================================


def strong_torso(img, pal):
    W, H = img.size
    # leopard singlet
    img = leopard_pass(img, pal, 1301, count=30, scale=1.1, opacity=0.92)
    top = L.Layer((W, H))
    # massive belt: burgundy with gold buckle
    belt = [(30, 146), (80, 140), (130, 146), (128, 172), (80, 168), (32, 172)]
    top.poly(belt, pal["belt"], smooth=True)
    top.line([(32, 148), (80, 142), (128, 148)], L.mix(pal["belt"], L.CANDLE, 0.3), width=1.0)
    top.poly([(66, 145), (94, 145), (94, 170), (66, 170)], (0, 0, 0, 0),
             outline=pal["trim"], width=2.0)
    top.poly([(74, 149), (86, 149), (86, 166), (74, 166)], pal["trim"], smooth=False)
    top.poly([(77, 152), (83, 152), (83, 163), (77, 163)], L.mix(pal["trim"], INK, 0.35),
             smooth=False)
    # V-neck: skin chest
    top.poly([(64, 52), (80, 46), (96, 52), (80, 92)], pal["skin"], smooth=True)
    top.line([(66, 54), (80, 90)], L.mix(pal["skin"], INK, 0.35), width=0.8)
    top.line([(94, 54), (80, 90)], L.mix(pal["skin"], INK, 0.35), width=0.8)
    top.line([(80, 58), (79, 84)], L.mix(pal["skin"], L.CANDLE, 0.3), width=0.8)
    # shoulder seams + muscle shading
    top.line([(48, 60), (58, 90), (54, 130)], L.mix(pal["spot"], INK, 0.2), width=0.9)
    top.line([(112, 60), (102, 90), (106, 130)], L.mix(pal["spot"], INK, 0.2), width=0.9)
    top.line([(58, 96), (70, 108), (80, 112)], L.mix(pal["skin"], L.CANDLE, 0.35), width=0.8)
    # wrist/arm straps over the singlet edge
    top.line([(40, 78), (46, 96)], pal["leather"], width=2.0)
    top.line([(120, 78), (114, 96)], pal["leather"], width=2.0)
    img = paint(img, top, seed=1302, outline=1.2, rim=pal["rim"], rim_strength=0.5)
    return img


def strong_arm_upper(img, pal):
    lay = L.Layer(img.size)
    # bronze muscle contours (bare arms) + wrist band
    lay.line([(24, 20), (20, 50), (24, 84)], L.mix(pal["skin"], L.CANDLE, 0.3), width=1.0)
    lay.line([(40, 22), (43, 52), (40, 86)], L.mix(pal["skin"], INK, 0.3), width=0.8)
    lay.line([(26, 78), (38, 84)], L.mix(pal["skin"], INK, 0.3), width=0.7)
    lay.poly([(12, 96), (52, 94), (52, 106), (12, 108)], pal["leather"], smooth=True)
    lay.line([(13, 98), (51, 96)], L.mix(pal["leather"], L.CANDLE, 0.25), width=0.7)
    return paint(img, lay, seed=1303, outline=1.05, rim=pal["rim"], rim_strength=0.45)


def strong_arm_lower(img, pal):
    lay = L.Layer(img.size)
    lay.line([(18, 22), (16, 52), (20, 78)], L.mix(pal["skin"], L.CANDLE, 0.28), width=0.9)
    lay.line([(40, 30), (42, 56), (38, 80)], L.mix(pal["skin"], INK, 0.3), width=0.7)
    # leather wrist band
    lay.poly([(10, 84), (46, 82), (46, 96), (10, 98)], pal["leather"], smooth=True)
    lay.line([(11, 86), (45, 84)], L.mix(pal["leather"], L.CANDLE, 0.3), width=0.7)
    return paint(img, lay, seed=1304, outline=1.0, rim=pal["rim"], rim_strength=0.4)


def strong_leg_upper(img, pal):
    # leopard on the upper thigh (singlet), bare below
    lay = L.Layer((img.width, img.height))
    lay.rect(0, 0, img.width, 74, (255, 255, 255, 255))
    img = leopard_pass(img, pal, 1305, count=14, scale=1.0,
                       region=lay.image(), opacity=0.92)
    lay2 = L.Layer(img.size)
    lay2.line([(28, 80), (26, 120)], L.mix(pal["skin"], L.CANDLE, 0.3), width=1.0)
    lay2.line([(44, 84), (43, 122)], L.mix(pal["skin"], INK, 0.3), width=0.8)
    return clipped(img, lay2, seed=1306)


def strong_leg_lower(img, pal):
    lay = L.Layer(img.size)
    lay.line([(26, 24), (24, 70), (28, 112)], L.mix(pal["skin"], L.CANDLE, 0.3), width=1.0)
    lay.line([(40, 30), (42, 74), (38, 112)], L.mix(pal["skin"], INK, 0.3), width=0.8)
    lay.line([(30, 58), (40, 64)], L.mix(pal["skin"], L.CANDLE, 0.25), width=0.8)
    return clipped(img, lay, seed=1307)


register(
    id="circus_strongman",
    name_ru="Силач «Штанга»",
    name_en="The Strongman",
    owner="enemy",
    location="circus",
    head="head_brute.png",
    pal=dict(
        skin="#A8763E", skin_hi="#C99A62", leopard="#C9A45C", spot="#3A2A18",
        belt="#4A1622", belt_hi="#6E2430", trim="#C9A45C", trim_dark="#8A6A2E",
        trim_hi="#FFE3B0", leather="#3A2A1C", boot="#3A2A1C", boot_hi="#5A4030",
        sole="#1A120C", rim="#FFD9A0",
    ),
    mapping=dict(
        ink="ink", deep="#2A1E12", slate="leopard", teal="#B08A4E", moss="#8A6A3E",
        wine="belt", ember="#A85A2E", amber="#D8B46A", candle="#FFE3B0",
        bone="skin", porcelain="skin_hi", gold="trim",
    ),
    part_mapping=dict(
        arm_upper=dict(slate="skin", teal="skin_hi", deep="#2A1E12", moss="#8A6A3E",
                       wine="leather", ember="#A85A2E", amber="#D8B46A",
                       candle="#FFE3B0", bone="skin", porcelain="skin_hi", gold="trim"),
        arm_lower=dict(slate="skin", teal="skin_hi", deep="#2A1E12", moss="#8A6A3E",
                       wine="leather", ember="#A85A2E", amber="#D8B46A",
                       candle="#FFE3B0", bone="skin", porcelain="skin_hi", gold="trim"),
        leg_upper=dict(slate="leopard", teal="#B08A4E", wine="belt", moss="#8A6A3E",
                       bone="skin", porcelain="skin_hi", gold="trim"),
        leg_lower=dict(slate="leopard", teal="#B08A4E", wine="leather", moss="#8A6A3E",
                       bone="skin", porcelain="skin_hi", gold="trim"),
        foot=dict(slate="skin", teal="skin_hi", wine="skin", moss="skin",
                  deep="#6A4A28", bone="skin", porcelain="skin_hi", gold="trim",
                  amber="#D8B46A"),
    ),
    warp=dict(
        torso=[(0.0, 1.0), (0.12, 1.18), (0.28, 1.34), (0.45, 1.18), (0.62, 0.74),
               (0.85, 0.86), (1.0, 0.9)],
        arm_upper=[(0.0, 1.36), (0.25, 1.3), (0.7, 1.14), (1.0, 1.06)],
        arm_lower=[(0.0, 1.1), (0.5, 1.14), (1.0, 1.2)],
        leg_upper=[(0.0, 1.16), (0.4, 1.12), (1.0, 0.94)],
        leg_lower=[(0.0, 1.06), (0.4, 1.16), (1.0, 1.22)],
    ),
    post=dict(torso=strong_torso, arm_upper=strong_arm_upper, arm_lower=strong_arm_lower,
              leg_upper=strong_leg_upper, leg_lower=strong_leg_lower,
              foot=lambda im, p: foot_style(im, p, "bare", seed=1308)),
    with_scarf=False,
    silhouette=("Трапеция: огромные плечи (1.35x), крошечная талия (0.72x) и широкий "
                "ремень с пряжкой; леопардовое трико с пятнами-розетками, бронзовые "
                "голые руки и ноги с рельефом, кожаные напульсники, босые ступни. "
                "Самый массивный верх и самый резкий перепад талии."),
    costume_id="circus_strongman",
)


# ============================================================================
# 14. circus_clown — Клоун-хлопушка «Пистон» (Цирк, circus.clown)
# ============================================================================


def clown_torso(img, pal):
    W, H = img.size
    # polka dots + a check panel
    img = dots_pass(img, [pal["ivory"]], spacing=12.0, radius=3.1, opacity=0.82)
    panel = L.Layer((W, H))
    panel.poly([(90, 86), (124, 82), (128, 132), (94, 138)], (255, 255, 255, 255), smooth=True)
    chk = L.pattern_checks((W, H), [pal["green"], pal["ivory"]], cell=8.0)
    chk = L.clip_to(chk, panel.image())
    img = L.over(img, L.clip_to(chk, img))
    top = L.Layer((W, H))
    # ruffle collar
    frill(top, 46, 114, 52, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5), n=10, r=4.6)
    frill(top, 52, 108, 58, pal["green"], L.mix(pal["green"], L.CANDLE, 0.4), n=8, r=3.6)
    # three pompom buttons
    for (x, y, r) in ((80, 96, 7.0), (80, 120, 6.2), (80, 144, 5.4)):
        pompom(top, x, y, r, pal["pomp"], pal["pom_hi"], spikes=9)
    # shoulder pompom + rounded hip ruffles
    pompom(top, 32, 50, 8.0, pal["pomp"], pal["pom_hi"], spikes=9)
    frill(top, 44, 116, 176, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5), n=9, r=5.0)
    # belt
    top.poly([(42, 158), (80, 154), (118, 158), (116, 170), (80, 167), (44, 170)],
             pal["belt"], smooth=True)
    img = paint(img, top, seed=1401, outline=1.2, rim=pal["rim"], rim_strength=0.4)
    img = L.ragged_bottom(img, 1402, amount=7, region=(0.0, 0.36), side="bottom")
    img = L.ragged_bottom(img, 1403, amount=7, region=(0.64, 1.0), side="bottom")
    return img


def clown_arm_upper(img, pal):
    lay = L.Layer((img.width, img.height))
    stripe_bands(lay, img.size, [(6, 20), (30, 42), (50, 58)], pal["green"])
    img = clipped_op(img, lay, opacity=0.55, seed=1404)
    lay2 = L.Layer(img.size)
    # puffed sleeve band
    lay2.poly([(6, 40), (58, 38), (58, 52), (6, 54)], pal["ivory"], smooth=True)
    lay2.line([(7, 41), (57, 39)], pal["trim"], width=0.8)
    lay2.line([(7, 51), (57, 49)], L.mix(pal["ivory"], INK, 0.3), width=0.6)
    return paint(img, lay2, seed=1405, outline=1.1, rim=pal["rim"], rim_strength=0.4)


def clown_arm_lower(img, pal):
    lay = L.Layer(img.size)
    frill(lay, 6, 50, 80, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5), n=9, r=4.5)
    frill(lay, 10, 46, 86, pal["green"], L.mix(pal["green"], L.CANDLE, 0.4), n=7, r=3.3)
    return paint(img, lay, seed=1406, outline=1.1, rim=pal["rim"], rim_strength=0.4)


def clown_leg_upper(img, pal):
    lay = L.Layer((img.width, img.height))
    lay.rect(0, 0, img.width, img.height, (255, 255, 255, 255))
    chk = L.pattern_checks(img.size, [pal["green"], pal["ivory"]], cell=9.0)
    region = L.Layer(img.size)
    region.rect(0, 0, img.width, img.height, (255, 255, 255, 255))
    img = L.over(img, L.clip_to(L.clip_to(chk, region.image()), img))
    img = L.over(img, L.clip_to(L.darkened(img, pal["ivory"], 0.0), img))
    lay2 = L.Layer(img.size)
    lay2.line([(24, 30), (22, 74), (26, 120)], L.mix(pal["green"], INK, 0.3), width=0.7)
    return clipped(img, lay2, seed=1407)


def clown_leg_lower(img, pal):
    lay = L.Layer((img.width, img.height))
    stripe_bands(lay, img.size, [(4, 16), (28, 38), (52, 60)], pal["ivory"])
    img = clipped_op(img, lay, opacity=0.5, seed=1408)
    lay2 = L.Layer(img.size)
    frill(lay2, 6, 58, 112, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5), n=8, r=4.4)
    return paint(img, lay2, seed=1409, outline=1.1, rim=pal["rim"], rim_strength=0.4)


register(
    id="circus_clown",
    name_ru="Клоун-хлопушка «Пистон»",
    name_en="The Clown",
    owner="enemy",
    location="circus",
    head="head_bonnie.png",
    pal=dict(
        coat="#6E3440", coat_dark="#4A2028", trousers="#6E3440",
        green="#3F5B4E", green_hi="#5A7A68", ivory="#E8DCC0",
        trim="#B08A3E", trim_dark="#7A5E2A", trim_hi="#FFE3B0",
        belt="#4A1622", pomp="#6E3440", pom_hi="#C9A45C",
        shoe="#6E3440", shoe_hi="#8A4A50", sole="#3A1A20", boot="#6E3440",
        boot_hi="#8A4A50", rim="#FFD9A0",
    ),
    mapping=dict(
        ink="ink", deep="coat_dark", slate="coat", teal="green", moss="#3F5B4E",
        wine="trim", ember="#B4552E", amber="#D8B46A", candle="#FFF4D8",
        bone="ivory", porcelain="#F6EFE0", gold="trim_dark",
    ),
    part_mapping=dict(
        arm_lower=dict(wine="coat", bone="ivory", porcelain="#F6EFE0", moss="green"),
        leg_upper=dict(slate="coat", teal="green", wine="trim", moss="#3F5B4E",
                       bone="#E8DCC0", porcelain="#F6EFE0", gold="trim_dark"),
        leg_lower=dict(slate="coat", teal="green", wine="trim", moss="#3F5B4E",
                       bone="#E8DCC0", porcelain="#F6EFE0", gold="trim_dark"),
        foot=dict(slate="shoe", teal="shoe_hi", wine="shoe", moss="green", deep="sole",
                  bone="ivory", porcelain="#F6EFE0", gold="trim_dark", amber="trim"),
    ),
    tone=dict(desaturate=0.18, value=0.98),
    warp=dict(
        torso=[(0.0, 1.0), (0.15, 1.06), (0.34, 1.14), (0.55, 1.20), (0.82, 1.12), (1.0, 1.04)],
        arm_upper=[(0.0, 1.26), (0.2, 1.12), (0.75, 0.96), (1.0, 0.98)],
        arm_lower=[(0.0, 1.0), (0.5, 1.04), (1.0, 1.1)],
        leg_upper=[(0.0, 1.08), (0.4, 1.1), (1.0, 1.04)],
        leg_lower=[(0.0, 1.04), (0.6, 1.1), (1.0, 1.14)],
    ),
    post=dict(torso=clown_torso, arm_upper=clown_arm_upper, arm_lower=clown_arm_lower,
              leg_upper=clown_leg_upper, leg_lower=clown_leg_lower,
              foot=lambda im, p: foot_style(im, p, "big", seed=1410)),
    with_scarf=False,
    silhouette=("Круглый клоунский силуэт: горох по всему костюму, клетчатая вставка, "
                "огромный рюшевый воротник, три пуговицы-помпона, помпон на плече, "
                "рюши на манжетах и щиколотках, полосатые чулки; непомерно большие "
                "туфли с помпоном. Узнаваемо «круглый» силуэт."),
    costume_id="circus_clown",
)
'''

c = c + BLOCK
with io.open(PATH, "w", encoding="utf-8", newline="\n") as f:
    f.write(c)
print("appended circus, lines:", c.count("\n"))

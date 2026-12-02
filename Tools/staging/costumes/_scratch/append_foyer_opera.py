# -*- coding: utf-8 -*-
"""Scratch append: foyer + opera costume definitions."""
import io

PATH = r"E:\PUPPETEERS OF THE ABYSS\Tools\staging\costumes\costume_defs.py"
with io.open(PATH, encoding="utf-8") as f:
    c = f.read()

BLOCK = r'''

# ============================================================================
# 5. foyer_usher — Швейцар-ключник (Фойе, foyer.usher)
# ============================================================================


def fuser_torso(img, pal):
    W, H = img.size
    lift = L.Layer((W, H))
    # short uniform tails with gold trim
    left = [(32, 154), (56, 162), (66, 172), (62, 196), (44, 208), (26, 206), (20, 186), (24, 166)]
    right = [(128, 154), (104, 162), (94, 172), (98, 196), (116, 208), (134, 206), (140, 186), (136, 166)]
    for pts in (left, right):
        lift.poly(pts, pal["coat_dark"], smooth=True)
        edge = L.catmull_rom(pts, closed=True, samples=8)
        lift.line(edge + [edge[0]], pal["trim_dark"], width=1.0)
        lift.line(edge[3:8], pal["trim"], width=0.8)
    lift.line([(80, 176), (78, 208)], pal["trim_dark"], width=0.7)

    top = L.Layer((W, H))
    # high uniform collar with gold piping + ivory shirt
    for pts in ([(50, 74), (42, 52), (40, 34), (50, 28), (60, 44), (64, 64)],
                ([(110, 74), (118, 52), (120, 34), (110, 28), (100, 44), (96, 64)])):
        lift.poly(pts, pal["coat"], smooth=True)
        lift.line(pts[:4], pal["trim"], width=1.0)
        lift.line([pts[3], pts[4], pts[5]], pal["ivory"], width=1.0)
    # ivory stock
    top.poly([(73, 50), (80, 47), (87, 50), (88, 64), (80, 78), (72, 64)], pal["ivory"], smooth=True)
    top.line([(75, 54), (78, 68), (80, 76)], L.mix(pal["ivory"], pal["trim"], 0.5), width=0.7)
    top.line([(85, 54), (82, 68), (80, 76)], L.mix(pal["ivory"], pal["trim"], 0.5), width=0.7)
    # double row of brass buttons
    btn_rows(top, (67, 93), (86, 102, 118, 134, 148), pal["trim"], pal["trim_hi"], r=2.3)
    # gold piping
    top.line([(58, 52), (50, 80), (46, 120)], pal["trim"], width=0.8)
    top.line([(102, 52), (110, 80), (114, 120)], pal["trim"], width=0.8)
    # shoulder cords
    chain_dots(top, [(48, 48), (56, 60), (66, 74)], pal["trim"], pal["trim_hi"], gap=3.6, r=1.1)
    # leather belt + buckle
    belt = [(36, 156), (80, 152), (124, 156), (121, 170), (80, 167), (39, 170)]
    top.poly(belt, pal["leather"], smooth=True)
    top.poly([(72, 155), (88, 155), (88, 168), (72, 168)], (0, 0, 0, 0),
             outline=pal["trim"], width=1.3)
    top.line([(80, 154), (80, 169)], pal["trim_hi"], width=0.8)
    # THE KEYS: a ring of keys on the belt (his identity)
    ring_x, ring_y = 108, 170
    top.arc(ring_x, ring_y, 4.6, 4.6, 0, 360, pal["trim"], width=2.0)
    top.arc(ring_x, ring_y, 2.6, 2.6, 0, 360, pal["trim_hi"], width=0.7)
    for i, (ang, ln) in enumerate(((-0.15, 17), (0.18, 21), (0.52, 15))):
        key(top, ring_x - 1 + i * 1.5, ring_y + 3, math.pi * 0.5 + ang, pal["trim"],
            pal["trim_hi"], scale=0.95 - i * 0.06)
    img = paint(img, lift, seed=501, outline=1.3, rim=pal["rim"], rim_strength=0.35)
    img = paint(img, top, seed=511, outline=1.1, rim=pal["rim"], rim_strength=0.4)
    return img


def fuser_arm_upper(img, pal):
    lay = L.Layer(img.size)
    # small epaulette with brass fringe
    cap = [(9, 18), (11, 8), (20, 2), (44, 2), (53, 8), (55, 18), (46, 22), (32, 23), (18, 22)]
    lay.poly(cap, pal["coat"], smooth=True)
    lay.line([(11, 17), (20, 22), (32, 23), (44, 22), (53, 17)], pal["trim"], width=0.9)
    fringe(lay, 13, 51, 20, pal["trim"], count=7, length=7.0, width=1.2, spread=4.0,
           hi=pal["trim_hi"])
    lay.line([(15, 108), (49, 106)], pal["trim"], width=1.0)
    lay.line([(15, 112), (49, 110)], pal["trim_dark"], width=0.6)
    return paint(img, lay, seed=502, outline=1.1, rim=pal["rim"], rim_strength=0.4)


def fuser_arm_lower(img, pal):
    lay = L.Layer(img.size)
    lay.line([(15, 40), (42, 38.6)], pal["trim"], width=1.1)
    lay.line([(15, 43), (42, 41.6)], pal["trim_dark"], width=0.5)
    btn(lay, 18, 47, pal["trim"], pal["trim_hi"], r=1.5)
    lay.line([(16, 80), (15, 96), (19, 104)], L.mix(pal["ivory"], pal["coat"], 0.3), width=0.6)
    lay.line([(38, 82), (39, 96), (36, 104)], L.mix(pal["ivory"], pal["coat"], 0.3), width=0.6)
    return paint(img, lay, seed=503, outline=1.0)


def fuser_leg_upper(img, pal):
    lay = L.Layer(img.size)
    lay.line([(47, 34), (45, 62), (43, 100), (44, 130)], pal["trim"], width=1.1)
    lay.line([(26, 36), (24, 74), (26, 118)], L.mix(pal["trousers"], INK, 0.3), width=0.7)
    return clipped(img, lay, seed=504)


def fuser_foot(img, pal):
    return foot_style(img, pal, "formal", seed=505)


register(
    id="foyer_usher",
    name_ru="Швейцар-ключник",
    name_en="Keykeeper Usher",
    owner="enemy",
    location="foyer",
    head="head_staff.png",
    pal=dict(
        coat="#1E2A38", coat_dark="#131C26", trousers="#202A36",
        trim="#B08A3E", trim_dark="#7A5E2A", trim_hi="#D4B268",
        ivory="#EFE6D6", leather="#1C1712", boot="#141010", boot_hi="#2A2320",
        sole="#0C0A0A", rim="#FFD9A0",
    ),
    mapping=dict(
        ink="ink", deep="coat_dark", slate="coat", teal="#26384A", moss="#22303A",
        wine="trim", ember="#8A5A2E", amber="trim", candle="trim_hi",
        bone="ivory", porcelain="#F2EAD8", gold="trim_dark",
    ),
    part_mapping=dict(
        arm_lower=dict(wine="coat", bone="ivory", porcelain="#F2EAD8", moss="trim", gold="trim"),
        leg_upper=dict(slate="trousers", teal="#26323E", wine="leather", moss="#22283A",
                       bone="#DED2BC", porcelain="#E8DEC8", gold="trim_dark"),
        leg_lower=dict(slate="trousers", teal="#26323E", wine="leather", moss="#22283A",
                       bone="#DED2BC", porcelain="#E8DEC8", gold="trim_dark"),
        foot=dict(slate="boot", teal="boot_hi", wine="boot", moss="boot", deep="sole",
                  bone="ivory", porcelain="#F0E6D2", gold="trim_dark", amber="trim",
                  candle="trim_hi"),
    ),
    warp=dict(
        torso=[(0.0, 1.0), (0.15, 1.06), (0.30, 1.12), (0.55, 0.98), (0.85, 1.0), (1.0, 1.03)],
        arm_upper=[(0.0, 1.12), (0.22, 1.05), (0.8, 0.96), (1.0, 0.98)],
        leg_lower=[(0.0, 1.0), (0.6, 1.04), (1.0, 1.08)],
    ),
    post=dict(torso=fuser_torso, arm_upper=fuser_arm_upper, arm_lower=fuser_arm_lower,
              leg_upper=fuser_leg_upper,
              leg_lower=lambda im, p: leg_style(im, p, "boot", top=58),
              foot=fuser_foot),
    with_scarf=False,
    silhouette=("Мундир швейцара: тёмно-синий с золотым кантом, высокий воротник с "
                "воротничком-стойкой, эполеты с бахромой, двойной ряд латунных пуговиц, "
                "белые перчатки и связка ключей на поясе; чёрные брюки с кантом, "
                "полусапожки. Кивер — на голове, не в теле."),
    costume_id="foyer_usher",
)


# ============================================================================
# 6. foyer_porter — Носильщик с тележкой (Фойе, foyer.porter)
# ============================================================================


def porter_torso(img, pal):
    W, H = img.size
    top = L.Layer((W, H))
    # coarse shirt collar + rolled sleeves hint
    top.poly([(64, 50), (80, 46), (96, 50), (94, 62), (80, 68), (66, 62)],
             L.mix(pal["canvas"], pal["canvas_hi"], 0.4), smooth=True)
    # leather apron: bib + skirt
    apron = [(56, 88), (76, 82), (104, 88), (110, 118), (114, 160), (116, 208),
             (44, 208), (46, 160), (50, 118)]
    top.poly(apron, pal["leather"], smooth=True)
    top.line([(58, 90), (78, 84), (102, 90)], L.mix(pal["leather"], L.CANDLE, 0.25), width=0.9)
    # crossed straps over the shoulders
    top.poly([(62, 84), (70, 82), (52, 46), (44, 48)], pal["leather_hi"], smooth=True)
    top.poly([(90, 84), (98, 82), (116, 48), (108, 46)], pal["leather_hi"], smooth=True)
    top.line([(62, 84), (44, 48)], L.mix(pal["leather"], INK, 0.35), width=0.7)
    top.line([(98, 84), (116, 48)], L.mix(pal["leather"], INK, 0.35), width=0.7)
    # apron pocket + brass rivets + stitching
    top.poly([(68, 132), (94, 130), (96, 158), (70, 160)], L.mix(pal["leather"], pal["canvas"], 0.2),
             smooth=False)
    top.line([(70, 134), (92, 132), (94, 156), (72, 158)], L.mix(pal["leather"], INK, 0.4), width=0.7)
    for (rx, ry) in ((58, 96), (102, 96), (52, 130), (108, 130), (60, 168), (100, 168)):
        top.ellipse(rx, ry, 1.5, 1.5, pal["brass"])
        top.ellipse(rx - 0.4, ry - 0.5, 0.6, 0.6, L.CANDLE)
    # waist cord + wide belt
    belt = [(44, 156), (80, 152), (116, 156), (113, 170), (80, 166), (47, 170)]
    top.poly(belt, L.mix(pal["leather"], pal["leather_hi"], 0.4), smooth=True)
    top.poly([(70, 154), (90, 154), (90, 169), (70, 169)], (0, 0, 0, 0),
             outline=pal["brass"], width=1.3)
    top.line([(80, 153), (80, 169)], pal["brass"], width=0.8)
    # stitched X repair on the bib
    for i in range(4):
        top.line([(74 + i * 4, 98), (76 + i * 4, 112)], L.rgba(pal["thread"], 150), width=0.5)
    img = paint(img, top, seed=601, outline=1.2, rim=pal["rim"], rim_strength=0.4)
    return img


def porter_arm_upper(img, pal):
    lay = L.Layer(img.size)
    # rolled-up coarse sleeve: band above the elbow
    lay.poly([(10, 84), (54, 82), (54, 96), (10, 98)], L.mix(pal["canvas"], pal["canvas_hi"], 0.5),
             smooth=True)
    lay.line([(11, 85), (53, 83)], L.mix(pal["canvas"], INK, 0.3), width=0.8)
    lay.line([(11, 94), (53, 92)], L.mix(pal["canvas"], INK, 0.3), width=0.8)
    # shoulder strap of the apron
    lay.line([(14, 20), (30, 40)], pal["leather_hi"], width=2.6)
    lay.line([(14, 21), (30, 41)], L.mix(pal["leather"], L.CANDLE, 0.2), width=0.6)
    return paint(img, lay, seed=602, outline=1.1, rim=pal["rim"], rim_strength=0.4)


def porter_arm_lower(img, pal):
    lay = L.Layer(img.size)
    # leather wrist wrap
    lay.poly([(8, 86), (46, 84), (46, 96), (8, 98)], pal["leather"], smooth=True)
    lay.line([(9, 87), (45, 85)], L.mix(pal["leather"], L.CANDLE, 0.3), width=0.7)
    lay.line([(9, 95), (45, 93)], L.mix(pal["leather"], INK, 0.4), width=0.7)
    # coarse sleeve fold at the top
    lay.line([(13, 42), (42, 40)], L.mix(pal["canvas"], INK, 0.25), width=0.7)
    return paint(img, lay, seed=603, outline=1.0, rim=pal["rim"], rim_strength=0.35)


def porter_leg_upper(img, pal):
    lay = L.Layer(img.size)
    lay.poly([(18, 90), (36, 88), (38, 112), (20, 114)], L.mix(pal["canvas"], pal["canvas_hi"], 0.4),
             smooth=True)
    for i in range(3):
        lay.line([(20, 94 + i * 6), (37, 92 + i * 6)], L.rgba(pal["thread"], 140), width=0.5)
    lay.line([(25, 26), (24, 70), (27, 118)], L.mix(pal["canvas"], INK, 0.3), width=0.7)
    return paint(img, lay, seed=604, outline=1.0, rim=pal["rim"], rim_strength=0.3)


register(
    id="foyer_porter",
    name_ru="Носильщик с тележкой",
    name_en="Porter with the Cart",
    owner="enemy",
    location="foyer",
    head="head_brute.png",
    pal=dict(
        canvas="#6B563F", canvas_hi="#8A7458", trousers="#5A4A38",
        leather="#3E2A1C", leather_hi="#5A4030", boot="#2A1E14", boot_hi="#4A3728",
        sole="#16100C", brass="#9A7B3E", trim="#B08A3E", trim_hi="#D4B268",
        skin="#B08A6A", skin_hi="#C9A582", thread="#C9B48A", rim="#FFD9A0",
    ),
    mapping=dict(
        ink="ink", deep="#2A1E14", slate="canvas", teal="canvas_hi", moss="#4A3B2A",
        wine="leather", ember="#8A5A32", amber="#B08A3E", candle="#E8D6B0",
        bone="skin", porcelain="skin_hi", gold="#9A7B3E",
    ),
    part_mapping=dict(
        arm_upper=dict(slate="canvas", teal="canvas_hi", wine="leather", moss="#4A3B2A",
                       bone="skin", porcelain="skin_hi", gold="#9A7B3E"),
        arm_lower=dict(slate="canvas", teal="canvas_hi", wine="leather", moss="#4A3B2A",
                       bone="skin", porcelain="skin_hi", gold="#9A7B3E"),
        leg_upper=dict(slate="trousers", teal="#6B563F", wine="leather", moss="#4A3B2A",
                       bone="#C9A582", porcelain="#D8B888", gold="#9A7B3E",
                       amber="#B08A3E"),
        leg_lower=dict(slate="trousers", teal="#6B563F", wine="leather", moss="#4A3B2A",
                       bone="#C9A582", porcelain="#D8B888", gold="#9A7B3E",
                       amber="#B08A3E"),
        foot=dict(slate="boot", teal="boot_hi", wine="boot", moss="boot_hi",
                  deep="sole", bone="leather_hi", porcelain="leather",
                  gold="brass", amber="brass", candle="#D8C8A0"),
    ),
    warp=dict(
        torso=[(0.0, 1.0), (0.14, 1.10), (0.30, 1.18), (0.55, 1.04), (0.85, 1.0), (1.0, 1.02)],
        arm_upper=[(0.0, 1.2), (0.25, 1.12), (0.8, 0.98), (1.0, 1.0)],
        arm_lower=[(0.0, 1.0), (0.6, 1.04), (1.0, 1.12)],
        leg_upper=[(0.0, 1.04), (0.5, 1.06), (1.0, 1.0)],
    ),
    post=dict(torso=porter_torso, arm_upper=porter_arm_upper, arm_lower=porter_arm_lower,
              leg_upper=porter_leg_upper,
              leg_lower=lambda im, p: leg_style(im, p, "boot", top=64),
              foot=lambda im, p: foot_style(im, p, "work", seed=605)),
    with_scarf=False,
    silhouette=("Широкие плечи (1.2x) и тяжёлый низ: кожаный фартук-биб с карманом, "
                "перекрещенные ремни, заклёпки, широкий ремень с латунной пряжкой; "
                "закатанные грубые рукава и голые предплечья, тяжёлые рабочие сапоги с "
                "толстой подошвой. Силуэт грузчика — шире и массивнее базового."),
    costume_id="foyer_porter",
)


# ============================================================================
# 7. foyer_guard — Бутафор-щитоносец (Фойе, foyer.guard)
# ============================================================================


def guard_torso(img, pal):
    W, H = img.size
    lift = L.Layer((W, H))
    # neck guard + shoulder tabs
    for pts in ([(38, 34), (58, 26), (66, 40), (58, 58), (42, 54)],
                ([(122, 34), (102, 26), (94, 40), (102, 58), (118, 54)])):
        lift.poly(pts, pal["metal"], smooth=True)
        lift.line(pts[:3], pal["metal_hi"], width=0.9)
    img = paint(img, lift, seed=701, outline=1.2, rim=pal["rim"], rim_strength=0.35)

    top = L.Layer((W, H))
    # breastplate
    plate = [(52, 64), (78, 56), (106, 64), (114, 96), (112, 132), (106, 164),
             (82, 174), (54, 164), (48, 132), (46, 96)]
    top.poly(plate, pal["metal"], smooth=True)
    top.poly([(54, 66), (80, 58), (104, 66), (110, 94), (108, 128), (102, 160),
              (82, 168), (58, 160), (52, 128), (50, 94)], pal["metal_hi"], smooth=True)
    top.poly([(56, 68), (80, 60), (102, 68), (106, 92), (104, 124), (98, 154),
              (82, 162), (62, 154), (56, 124), (54, 92)], pal["metal"], smooth=True)
    # centre ridge
    top.line([(80, 60), (78, 162)], L.mix(pal["metal"], L.CANDLE, 0.5), width=1.5)
    top.line([(82, 60), (84, 162)], L.mix(pal["metal"], INK, 0.4), width=0.9)
    # rivets
    for ry in (74, 96, 118, 140, 156):
        for rx in (60, 100):
            top.ellipse(rx, ry, 1.4, 1.4, pal["metal_hi"])
            top.ellipse(rx - 0.4, ry - 0.4, 0.5, 0.5, L.CANDLE)
    # leather straps over the plate
    top.poly([(56, 78), (62, 76), (66, 168), (58, 168)], pal["leather"], smooth=True)
    top.poly([(98, 78), (104, 76), (102, 168), (94, 168)], pal["leather"], smooth=True)
    top.line([(58, 80), (62, 166)], L.mix(pal["leather"], L.CANDLE, 0.2), width=0.6)
    top.line([(100, 80), (100, 166)], L.mix(pal["leather"], L.CANDLE, 0.2), width=0.6)
    # wide belt
    belt = [(40, 150), (80, 146), (120, 150), (117, 166), (80, 162), (43, 166)]
    top.poly(belt, pal["leather"], smooth=True)
    top.poly([(72, 149), (88, 149), (88, 164), (72, 164)], (0, 0, 0, 0),
             outline=pal["brass"], width=1.4)
    img = paint(img, top, seed=702, outline=1.2, rim=pal["rim"], rim_strength=0.45,
                shade=((255, 245, 225), 55, (0, 0, 0), 60))
    return img


def guard_arm_upper(img, pal):
    lay = L.Layer(img.size)
    # layered pauldron: two steel plates with rivets
    p1 = [(4, 22), (8, 8), (20, 0), (44, 0), (56, 8), (60, 22), (46, 26), (32, 24), (16, 26)]
    lay.poly(p1, pal["metal"], smooth=True)
    lay.line([(8, 18), (20, 23), (32, 24), (44, 23), (56, 18)], pal["metal_hi"], width=1.2)
    lay.line([(10, 9), (22, 3), (42, 3), (54, 9)], L.mix(pal["metal"], INK, 0.35), width=0.8)
    p2 = [(10, 24), (54, 24), (52, 38), (46, 43), (32, 45), (18, 43), (12, 38)]
    lay.poly(p2, pal["metal"], smooth=True)
    lay.line([(12, 28), (32, 33), (52, 28)], pal["metal_hi"], width=1.0)
    for (rx, ry) in ((16, 12), (32, 10), (48, 12), (20, 30), (32, 33), (44, 30)):
        lay.ellipse(rx, ry, 1.4, 1.4, pal["metal_hi"])
        lay.ellipse(rx - 0.4, ry - 0.4, 0.5, 0.5, L.CANDLE)
    # arm strap + elbow plate band
    lay.line([(15, 60), (49, 58)], pal["leather"], width=2.2)
    lay.line([(15, 102), (49, 100)], pal["metal_hi"], width=1.0)
    return paint(img, lay, seed=703, outline=1.15, rim=pal["rim"], rim_strength=0.5,
                 shade=((255, 245, 225), 55, (0, 0, 0), 62))


def guard_leg_upper(img, pal):
    lay = L.Layer(img.size)
    # thigh plate + straps
    lay.poly([(18, 26), (52, 24), (55, 58), (52, 84), (20, 86), (16, 58)],
             pal["metal"], smooth=True)
    lay.line([(20, 30), (32, 34), (50, 30)], pal["metal_hi"], width=1.0)
    lay.line([(18, 60), (54, 58)], pal["metal_hi"], width=0.9)
    for ry in (38, 50, 72):
        for rx in (24, 48):
            lay.ellipse(rx, ry, 1.3, 1.3, pal["metal_hi"])
    lay.poly([(16, 90), (54, 88), (54, 98), (16, 100)], pal["leather"], smooth=True)
    return paint(img, lay, seed=704, outline=1.1, rim=pal["rim"], rim_strength=0.35)


register(
    id="foyer_guard",
    name_ru="Бутафор-щитоносец",
    name_en="Prop Shieldbearer",
    owner="enemy",
    location="foyer",
    head="head_brute.png",
    pal=dict(
        metal="#3E454E", metal_hi="#6A737E", metal_light="#98A0AA",
        leather="#2A2118", leather_hi="#3E3226", brass="#8A7A50",
        boot="#2A2420", boot_hi="#3E3830", sole="#141210", rim="#D8E0EA",
    ),
    mapping=dict(
        ink="ink", deep="#1A1E24", slate="metal", teal="metal_hi", moss="#2E3338",
        wine="leather", ember="#5A5040", amber="#B0A070", candle="#C8CCD2",
        bone="metal_light", porcelain="#A8ADB4", gold="#8A7A50",
    ),
    tone=dict(desaturate=0.10),
    warp=dict(
        torso=[(0.0, 1.0), (0.14, 1.14), (0.30, 1.24), (0.55, 0.96), (0.85, 1.0), (1.0, 1.04)],
        arm_upper=[(0.0, 1.28), (0.22, 1.2), (0.8, 1.02), (1.0, 1.04)],
        arm_lower=[(0.0, 1.0), (0.6, 1.08), (1.0, 1.2)],
        leg_upper=[(0.0, 1.02), (0.5, 1.1), (1.0, 1.0)],
        leg_lower=[(0.0, 1.02), (0.5, 1.08), (1.0, 1.12)],
    ),
    post=dict(torso=guard_torso, arm_upper=guard_arm_upper, leg_upper=guard_leg_upper,
              arm_lower=lambda im, p: gauntlet(im, p, seed=705),
              leg_lower=lambda im, p: leg_style(im, p, "greave", seed=706, top=26),
              foot=lambda im, p: foot_style(im, p, "sabaton", seed=707)),
    with_scarf=False,
    silhouette=("Стальные наплечники в два слоя с заклёпками, кираса с центральным "
                "ребром и кожаными ремнями крест-накрест, тяжёлые латные рукавицы, "
                "набедренные и наголенные пластины, сабатоны. Самые широкие плечи в "
                "Фойе; силуэт-«башня»."),
    costume_id="foyer_guard",
)


# ============================================================================
# 8. foyer_mirror — Зеркальный двойник (Фойе, foyer.mirror_double)
# ============================================================================


def mirror_torso(img, pal):
    W, H = img.size
    top = L.Layer((W, H))
    # jagged mirror shards breaking the silhouette
    shards = [
        [(30, 66), (18, 48), (36, 52), (40, 62)],
        [(126, 96), (142, 84), (136, 110), (128, 108)],
        [(44, 150), (28, 140), (32, 162), (46, 164)],
        [(118, 170), (134, 176), (126, 192), (114, 186)],
        [(96, 44), (110, 30), (112, 46), (102, 52)],
    ]
    for s in shards:
        top.poly(s, pal["porcelain"], smooth=False)
        top.line(s[:3], pal["crack"], width=0.8)
    # cracks over the costume
    img = paint(img, top, seed=801, outline=1.2, rim=pal["rim"], rim_strength=0.5,
                shade=((255, 252, 246), 55, (0, 0, 0), 42))
    img = cracks(img, pal, 802, [
        (56, 60, 1.1, 26), (98, 72, 2.4, 30), (70, 100, 0.2, 34),
        (110, 128, 1.7, 24), (60, 146, -0.4, 26), (88, 160, 2.9, 20),
    ], color=pal["crack"], width=0.9, pale=True)
    # chipped hole at the left flank
    img = L.chip_holes(img, 803, count=2, rmin=2.0, rmax=3.6, region=(34, 112, 52, 130))
    return img


def mirror_arm_upper(img, pal):
    lay = L.Layer(img.size)
    lay.poly([(4, 20), (14, 8), (22, 22), (14, 28)], pal["porcelain"], smooth=False)
    lay.line([(6, 20), (20, 10)], pal["crack"], width=0.8)
    img = paint(img, lay, seed=804, outline=1.1, rim=pal["rim"], rim_strength=0.5)
    img = cracks(img, pal, 805, [(36, 40, 1.4, 24), (28, 80, 2.6, 18)],
                color=pal["crack"], width=0.8, pale=True)
    return img


def mirror_arm_lower(img, pal):
    lay = L.Layer(img.size)
    lay.poly([(2, 78), (12, 70), (16, 84), (6, 90)], pal["porcelain"], smooth=False)
    img = paint(img, lay, seed=806, outline=1.0, rim=pal["rim"], rim_strength=0.4)
    img = cracks(img, pal, 807, [(32, 46, 1.2, 22), (24, 86, 2.2, 16)],
                color=pal["crack"], width=0.8, pale=True)
    return img


def mirror_leg_upper(img, pal):
    lay = L.Layer(img.size)
    lay.poly([(20, 56), (10, 44), (26, 48), (28, 58)], pal["porcelain"], smooth=False)
    img = paint(img, lay, seed=808, outline=1.0, rim=pal["rim"], rim_strength=0.4)
    img = cracks(img, pal, 809, [(34, 30, 1.6, 22), (28, 90, 2.4, 24)],
                color=pal["crack"], width=0.8, pale=True)
    return img


def mirror_leg_lower(img, pal):
    lay = L.Layer(img.size)
    img = cracks(img, pal, 811, [(32, 30, 1.0, 20), (28, 70, 2.0, 18)],
                 color=pal["crack"], width=0.8, pale=True)
    return img


register(
    id="foyer_mirror",
    name_ru="Зеркальный двойник",
    name_en="Mirror Double",
    owner="enemy",
    location="foyer",
    head="head.png",
    pal=dict(
        coat="#6C7A88", coat_dark="#39434E", trousers="#4A5560", vest="#5C2630",
        porcelain="#E8EDF2", ivory="#F2F6FA", trim="#A8B4C0", trim_dark="#6A7888",
        trim_hi="#E8F2FA", leather="#2A3138", boot="#3A4550", boot_hi="#5A6878",
        sole="#1A2028", crack="#5A6A7A", crack_hi="#F2F6FA", rim="#CFE2F5",
        metal="#8A98A8", metal_hi="#C8D4E0",
    ),
    mapping=dict(
        ink="#080A0E", deep="coat_dark", slate="coat", teal="#7A8794", moss="#4A5560",
        wine="vest", ember="#7A8898", amber="#C8D2DC", candle="#F2F6FA",
        bone="porcelain", porcelain="ivory", gold="trim",
    ),
    tone=dict(desaturate=0.35, value=1.02, contrast=1.02),
    warp=dict(
        torso=[(0.0, 1.0), (0.2, 0.98), (0.5, 0.94), (0.85, 0.98), (1.0, 1.0)],
        arm_upper=[(0.0, 1.0), (0.5, 0.95), (1.0, 0.94)],
        leg_upper=[(0.0, 1.0), (0.5, 0.96), (1.0, 0.96)],
    ),
    post=dict(torso=mirror_torso, arm_upper=mirror_arm_upper, arm_lower=mirror_arm_lower,
              leg_upper=mirror_leg_upper, leg_lower=mirror_leg_lower,
              foot=lambda im, p: foot_style(im, p, "polish", seed=812)),
    with_scarf=False,
    silhouette=("Копия героя, но холодная: фарфорово-стальной сюртук с серо-синими "
                "тенями, тёмно-винный жилет, трещины по всему костюму и осколки "
                "зеркала, торчащие из плеч и подола; без шарфа. Силуэт — герой плюс "
                "колючие осколки."),
    costume_id="foyer_mirror",
)


# ============================================================================
# 9. opera_conductor — Дирижёр «Мэтр Такт» (Опера, opera.conductor)
# ============================================================================


def conductor_torso(img, pal):
    W, H = img.size
    lift = L.Layer((W, H))
    # very long slim tails ending in sharp points
    left = [(44, 148), (60, 156), (68, 168), (64, 186), (56, 208), (38, 208),
            (30, 192), (32, 172), (36, 156)]
    right = [(116, 148), (100, 156), (92, 168), (96, 186), (104, 208), (122, 208),
             (130, 192), (128, 172), (124, 156)]
    for pts in (left, right):
        lift.poly(pts, pal["coat"], smooth=True)
        edge = L.catmull_rom(pts, closed=True, samples=8)
        lift.line(edge + [edge[0]], L.mix(pal["coat"], INK, 0.5), width=1.0)
        lift.line([pts[3], pts[4], pts[5]], L.mix(pal["coat"], pal["ivory"], 0.18), width=0.8)
    # waist seam over the base belt
    lift.poly([(48, 150), (80, 146), (112, 150), (112, 164), (80, 160), (48, 164)],
              pal["coat"], smooth=True)
    lift.line([(50, 162), (80, 158), (110, 162)], L.mix(pal["coat"], L.CANDLE, 0.2), width=0.7)

    top = L.Layer((W, H))
    # tall thin collar
    for pts in ([(58, 72), (50, 48), (48, 28), (56, 22), (64, 40), (66, 62)],
                ([(102, 72), (110, 48), (112, 28), (104, 22), (96, 40), (94, 62)])):
        lift.poly(pts, pal["coat"], smooth=True)
        lift.line(pts[:4], pal["trim"], width=0.8)
        lift.line([pts[3], pts[4], pts[5]], pal["ivory"], width=0.9)
    # ivory stock
    top.poly([(74, 50), (80, 47), (86, 50), (87, 64), (80, 78), (73, 64)], pal["ivory"], smooth=True)
    top.line([(76, 54), (78, 68), (80, 76)], L.mix(pal["ivory"], INK, 0.3), width=0.6)
    top.line([(84, 54), (82, 68), (80, 76)], L.mix(pal["ivory"], INK, 0.3), width=0.6)
    # one slim row of gold buttons
    btn_rows(top, (80,), (94, 110, 126), pal["trim"], pal["trim_hi"], r=2.2)
    top.line([(80, 84), (79, 146)], L.mix(pal["coat"], L.CANDLE, 0.18), width=0.7)
    img = paint(img, lift, seed=901, outline=1.3, rim=pal["rim"], rim_strength=0.3)
    img = paint(img, top, seed=911, outline=1.1, rim=pal["rim"], rim_strength=0.4)
    return img


def conductor_arm_upper(img, pal):
    lay = L.Layer(img.size)
    lay.line([(16, 26), (48, 24)], L.mix(pal["coat"], L.CANDLE, 0.28), width=0.8)
    lay.line([(15, 106), (49, 104)], pal["trim"], width=1.0)
    return paint(img, lay, seed=902, outline=1.0, rim=pal["rim"], rim_strength=0.4)


def conductor_arm_lower(img, pal):
    lay = L.Layer(img.size)
    lay.line([(15, 40), (42, 38.6)], pal["trim"], width=1.1)
    btn(lay, 28, 46, pal["trim"], pal["trim_hi"], r=1.5)
    lay.line([(17, 78), (16, 95), (20, 104)], L.mix(pal["ivory"], pal["coat"], 0.25), width=0.55)
    lay.line([(37, 80), (38, 95), (35, 104)], L.mix(pal["ivory"], pal["coat"], 0.25), width=0.55)
    return paint(img, lay, seed=903, outline=1.0)


def conductor_leg_upper(img, pal):
    lay = L.Layer(img.size)
    lay.line([(26, 34), (24, 76), (26, 120)], L.mix(pal["trousers"], INK, 0.35), width=0.7)
    lay.line([(44, 36), (42, 78), (44, 122)], L.mix(pal["trousers"], L.CANDLE, 0.18), width=0.6)
    return clipped(img, lay, seed=904)


register(
    id="opera_conductor",
    name_ru="Дирижёр «Мэтр Такт»",
    name_en="The Conductor",
    owner="enemy",
    location="opera",
    head="head_staff.png",
    pal=dict(
        coat="#0F1116", coat_dark="#08090C", trousers="#101218",
        trim="#B08A3E", trim_dark="#7A5E2A", trim_hi="#E0A45C",
        ivory="#F0E9DC", leather="#120F0C", boot="#0E0C0A", boot_hi="#2A2420",
        sole="#080808", rim="#FFE3B0", wine="#3C141C",
    ),
    mapping=dict(
        ink="ink", deep="coat_dark", slate="coat", teal="#1A1C22", moss="#23201C",
        wine="wine", ember="#6A2A26", amber="trim", candle="trim_hi",
        bone="ivory", porcelain="#F7F2E8", gold="trim_dark",
    ),
    part_mapping=dict(
        arm_lower=dict(wine="coat", bone="ivory", porcelain="#F7F2E8", moss="trim", gold="trim"),
        leg_upper=dict(slate="trousers", teal="#181A20", wine="coat", moss="#1E1C18",
                       bone="#DED2BC", porcelain="#E8DEC8", gold="trim_dark"),
        leg_lower=dict(slate="trousers", teal="#181A20", wine="coat", moss="#1E1C18",
                       bone="#DED2BC", porcelain="#E8DEC8", gold="trim_dark"),
        foot=dict(slate="boot", teal="boot_hi", wine="boot", moss="boot", deep="sole",
                  bone="ivory", porcelain="#F0E6D2", gold="trim_dark", amber="trim"),
    ),
    warp=dict(
        torso=[(0.0, 1.0), (0.14, 0.88), (0.30, 0.84), (0.55, 0.80), (0.85, 0.94), (1.0, 1.0)],
        arm_upper=[(0.0, 0.92), (0.3, 0.86), (1.0, 0.9)],
        arm_lower=[(0.0, 0.95), (0.5, 0.9), (1.0, 0.94)],
        leg_upper=[(0.0, 0.96), (0.4, 0.9), (1.0, 0.92)],
        leg_lower=[(0.0, 0.96), (0.5, 0.92), (1.0, 0.96)],
    ),
    post=dict(torso=conductor_torso, arm_upper=conductor_arm_upper,
              arm_lower=conductor_arm_lower, leg_upper=conductor_leg_upper,
              leg_lower=lambda im, p: leg_style(im, p, "boot", top=46),
              foot=lambda im, p: foot_style(im, p, "slim", seed=905)),
    with_scarf=False,
    silhouette=("Очень тонкий вытянутый силуэт (плечи 0.85x, талия 0.8x): чёрный фрак с "
                "длинными острыми фалдами, высокий воротник с белой манишкой-стоком, "
                "одна линия золотых пуговиц, белые перчатки, узкие брюки, остроносые "
                "туфли. Самый узкий набор Опера."),
    costume_id="opera_conductor",
)


# ============================================================================
# 10. opera_violinist — Скрипач «Первая скрипка» (Опера, opera.violinist)
# ============================================================================


def violinist_torso(img, pal):
    W, H = img.size
    lift = L.Layer((W, H))
    # worn, shorter torn tails
    left = [(36, 156), (58, 164), (66, 176), (60, 194), (46, 205), (30, 202), (26, 184), (30, 168)]
    right = [(124, 156), (102, 164), (94, 176), (100, 194), (114, 205), (130, 202), (134, 184), (130, 168)]
    for pts in (left, right):
        lift.poly(pts, pal["coat"], smooth=True)
        edge = L.catmull_rom(pts, closed=True, samples=8)
        lift.line(edge + [edge[0]], L.mix(pal["coat"], INK, 0.45), width=1.0)
    lift.line([(80, 172), (78, 206)], pal["trim_dark"], width=0.7)
    img = paint(img, lift, seed=1001, outline=1.3, rim=pal["rim"], rim_strength=0.35)

    top = L.Layer((W, H))
    # asymmetric padded shoulder: one raised pad on the visible side
    top.poly([(40, 48), (30, 34), (42, 28), (56, 38), (54, 54), (46, 58)], pal["coat"],
             smooth=True)
    top.line([(41, 48), (33, 36), (43, 32), (54, 40)], pal["trim"], width=0.9)
    top.line([(56, 52), (110, 46)], L.mix(pal["coat"], L.CANDLE, 0.2), width=0.7)
    # the bow-strap across the chest: amber strap that reads as a violin bow
    top.poly([(44, 60), (52, 56), (110, 128), (104, 134)], pal["bow"], smooth=True)
    top.line([(46, 60), (106, 130)], pal["bow_hi"], width=0.9)
    top.line([(50, 62), (108, 128)], L.mix(pal["bow"], INK, 0.35), width=0.6)
    # bow frog + tip
    top.poly([(104, 128), (113, 122), (117, 130), (108, 136)], pal["gold"], smooth=False)
    top.poly([(42, 58), (48, 54), (51, 62), (45, 66)], pal["gold"], smooth=False)
    # worn collar + ivory shirt
    top.poly([(66, 50), (80, 46), (94, 50), (92, 62), (80, 68), (68, 62)], pal["ivory"],
             smooth=True)
    top.line([(68, 52), (80, 66), (92, 52)], L.mix(pal["ivory"], pal["coat"], 0.35), width=0.6)
    # mismatched buttons + old patch
    btn_rows(top, (76,), (88, 110, 132), pal["trim"], pal["trim_hi"], r=2.2)
    top.poly([(92, 104), (110, 100), (114, 122), (98, 126)], L.mix(pal["coat"], pal["ivory"], 0.28),
             smooth=True)
    top.line([(94, 106), (110, 102), (112, 120)], pal["trim_dark"], width=0.7)
    for i in range(4):
        top.line([(95 + i * 3, 108), (97 + i * 3, 120)], L.rgba(pal["thread"], 120), width=0.45)
    # scuffs
    for (sx, sy, ex, ey) in ((58, 78, 66, 86), (100, 140, 108, 148), (56, 132, 64, 140)):
        top.line([(sx, sy), (ex, ey)], L.mix(pal["coat"], L.CANDLE, 0.22), width=0.6)
    img = paint(img, top, seed=1002, outline=1.2, rim=pal["rim"], rim_strength=0.4)
    return img


def violinist_arm_upper(img, pal):
    lay = L.Layer(img.size)
    lay.line([(15, 30), (49, 28)], L.mix(pal["coat"], L.CANDLE, 0.2), width=0.7)
    # elbow patch
    lay.poly([(14, 70), (34, 68), (36, 86), (16, 88)], L.mix(pal["coat"], pal["ivory"], 0.22),
             smooth=True)
    for i in range(3):
        lay.line([(16, 73 + i * 4), (33, 71 + i * 4)], L.rgba(pal["thread"], 130), width=0.45)
    lay.line([(15, 106), (49, 104)], pal["trim"], width=1.0)
    return paint(img, lay, seed=1003, outline=1.1, rim=pal["rim"], rim_strength=0.4)


def violinist_arm_lower(img, pal):
    lay = L.Layer(img.size)
    lay.line([(16, 40), (42, 38.6)], L.mix(pal["coat"], pal["candle"], 0.3), width=0.9)
    lay.line([(15, 78), (38, 76)], pal["trim_dark"], width=0.7)
    lay.poly([(12, 88), (30, 86), (32, 98), (14, 100)], L.mix(pal["coat"], pal["ivory"], 0.2),
             smooth=True)
    return paint(img, lay, seed=1004, outline=1.0, rim=pal["rim"], rim_strength=0.35)


register(
    id="opera_violinist",
    name_ru="Скрипач «Первая скрипка»",
    name_en="The First Violin",
    owner="enemy",
    location="opera",
    head="head.png",
    pal=dict(
        coat="#3A2A20", coat_dark="#241A14", trousers="#2E2118",
        trim="#A87A3E", trim_dark="#6E4E28", trim_hi="#C99A5C",
        ivory="#D9CDB8", leather="#241A12", boot="#2A1E14", boot_hi="#4A3728",
        sole="#100C0A", bow="#C99A5C", bow_hi="#E8C888", gold="#C9A45C",
        rim="#FFE3B0", thread="#D9C8A0",
    ),
    mapping=dict(
        ink="ink", deep="coat_dark", slate="coat", teal="#4A3728", moss="#3C3A28",
        wine="#5A2A22", ember="#8A4A28", amber="#C99A5C", candle="#FFE9BE",
        bone="#D9CDB8", porcelain="#E8DECC", gold="trim",
    ),
    part_mapping=dict(
        arm_lower=dict(wine="coat", bone="ivory", porcelain="#E8DECC", moss="trim",
                       gold="trim"),
        leg_upper=dict(slate="trousers", teal="#3A2A20", wine="leather", moss="#3C3A28",
                       bone="#D9CDB8", porcelain="#E8DECC", gold="trim_dark"),
        leg_lower=dict(slate="trousers", teal="#3A2A20", wine="leather", moss="#3C3A28",
                       bone="#D9CDB8", porcelain="#E8DECC", gold="trim_dark"),
        foot=dict(slate="boot", teal="boot_hi", wine="boot", moss="boot", deep="sole",
                  bone="ivory", porcelain="#E8DECC", gold="trim_dark", amber="trim"),
    ),
    tone=dict(desaturate=0.08, value=0.98),
    warp=dict(
        torso=[(0.0, 1.0), (0.14, 1.06), (0.30, 1.04), (0.55, 0.96), (0.85, 1.0), (1.0, 1.0)],
        arm_upper=[(0.0, 1.04), (0.3, 1.0), (1.0, 0.96)],
        leg_upper=[(0.0, 1.0), (0.4, 0.94), (1.0, 0.94)],
        leg_lower=[(0.0, 0.98), (0.5, 0.94), (1.0, 0.98)],
    ),
    post=dict(torso=violinist_torso, arm_upper=violinist_arm_upper,
              arm_lower=violinist_arm_lower,
              leg_upper=lambda im, p: leg_style(im, p, "worn", seed=1005, top=36),
              leg_lower=lambda im, p: leg_style(im, p, "worn", seed=1006, top=64),
              foot=lambda im, p: foot_style(im, p, "work", seed=1007)),
    with_scarf=False,
    silhouette=("Поношенный тёмно-коричневый фрак: один плечевой валик поднят "
                "асимметрично, через грудь — янтарный ремень-смычок с колодкой и "
                "кончиком, рваные короткие фалды, заплаты и потёртости, тяжёлые "
                "стоптанные туфли."),
    costume_id="opera_violinist",
)


# ============================================================================
# 11. opera_chandelier — Люстра-обманка «Погасшая» (Опера, opera.chandelier)
# ============================================================================


def chandelier_torso(img, pal):
    W, H = img.size
    top = L.Layer((W, H))
    # brass hoop around the torso (left/right arcs seen from the front)
    top.arc(80, 96, 58, 22, 168, 372, pal["brass"], width=2.0)
    top.arc(80, 96, 58, 22, 168, 372, pal["brass_hi"], width=0.7)
    top.arc(80, 142, 50, 18, 172, 368, pal["brass"], width=1.8)
    top.arc(80, 142, 50, 18, 172, 368, L.mix(pal["brass"], L.CANDLE, 0.4), width=0.6)
    # candle cups on the hoop
    for (cx, cy) in ((22, 96), (138, 96), (30, 142), (130, 142)):
        top.ellipse(cx, cy, 3.6, 2.2, pal["brass"])
        top.ellipse(cx, cy - 1.2, 2.6, 1.2, pal["brass_hi"])
    # three candle stubs (shoulders + chest), melted wax running down
    for (cx, cy, hh, rr) in ((34, 48, 16, 4.2), (126, 46, 18, 4.4), (66, 34, 14, 3.9)):
        candle(top, cx, cy, hh, rr, pal["wax"], L.mix(pal["wax"], INK, 0.35), pal["flame"])
    wax_drips(top, 26, 136, 60, pal["wax"], pal["wax_hi"], count=7, seed=1101, lo=6.0, hi=22.0)
    wax_drips(top, 34, 126, 150, pal["wax"], pal["wax_hi"], count=5, seed=1102, lo=5.0, hi=16.0)
    # soot + ember specks
    for (sx, sy, sr) in ((48, 112, 12), (110, 150, 14), (78, 80, 9), (36, 168, 10)):
        top.ellipse(sx, sy, sr, sr * 0.8, L.rgba(pal["soot"], 120))
    for i in range(9):
        ex = 30 + (i * 13) % 100
        ey = 60 + (i * 37) % 130
        top.ellipse(ex, ey, 1.2, 1.2, L.rgba(pal["ember"], 210))
    img = paint(img, top, seed=1103, outline=1.2, rim=pal["rim"], rim_strength=0.5,
                shade=((255, 226, 170), 60, (0, 0, 0), 70))
    # charred ragged hem and holes
    img = L.ragged_bottom(img, 1104, amount=10, region=(0.0, 0.36), side="bottom")
    img = L.ragged_bottom(img, 1105, amount=10, region=(0.64, 1.0), side="bottom")
    img = L.chip_holes(img, 1106, count=4, rmin=1.5, rmax=3.5, region=(40, 70, 120, 190))
    return img


def chandelier_arm_upper(img, pal):
    lay = L.Layer(img.size)
    # brass ring cuff at the elbow + wax drips
    lay.arc(32, 100, 22, 6, 0, 360, pal["brass"], width=1.8)
    lay.arc(32, 100, 22, 6, 190, 350, pal["brass_hi"], width=0.6)
    wax_drips(lay, 12, 52, 40, pal["wax"], pal["wax_hi"], count=4, seed=1107, lo=4.0, hi=13.0)
    wax_drips(lay, 14, 50, 76, pal["wax"], pal["wax_hi"], count=3, seed=1108, lo=3.0, hi=9.0)
    img = paint(img, lay, seed=1109, outline=1.1, rim=pal["rim"], rim_strength=0.45)
    return img


def chandelier_arm_lower(img, pal):
    lay = L.Layer(img.size)
    lay.arc(28, 82, 20, 5.5, 0, 360, pal["brass"], width=1.6)
    wax_drips(lay, 10, 46, 50, pal["wax"], pal["wax_hi"], count=4, seed=1110, lo=4.0, hi=12.0)
    img = paint(img, lay, seed=1111, outline=1.0, rim=pal["rim"], rim_strength=0.4)
    img = L.chip_holes(img, 1112, count=3, rmin=1.4, rmax=3.0, region=(10, 40, 46, 100))
    return img


def chandelier_leg_upper(img, pal):
    lay = L.Layer(img.size)
    wax_drips(lay, 16, 52, 40, pal["wax"], pal["wax_hi"], count=4, seed=1113, lo=4.0, hi=14.0)
    wax_drips(lay, 18, 50, 104, pal["wax"], pal["wax_hi"], count=3, seed=1114, lo=3.0, hi=8.0)
    img = paint(img, lay, seed=1115, outline=1.0, rim=pal["rim"], rim_strength=0.35)
    return img


register(
    id="opera_chandelier",
    name_ru="Люстра-обманка «Погасшая»",
    name_en="The Burnt Chandelier",
    owner="enemy",
    location="opera",
    head="head_staff.png",
    pal=dict(
        coat="#1A1612", coat_dark="#100D0A", trousers="#181410",
        brass="#A07830", brass_hi="#E0A45C", wax="#D8C8A8", wax_hi="#FFE3B0",
        flame="#FFD27A", ember="#C4552E", soot="#0E0C0A", trim="#A07830",
        trim_dark="#6A4E1E", trim_hi="#E0A45C", boot="#1A1512", boot_hi="#2E251C",
        sole="#080606", rim="#FFB860", metal="#A07830", metal_hi="#E0A45C",
    ),
    mapping=dict(
        ink="ink", deep="coat_dark", slate="coat", teal="#2A231C", moss="#22201A",
        wine="#4A2418", ember="#C4552E", amber="#E0A45C", candle="#FFD27A",
        bone="#4A4238", porcelain="#6A5F50", gold="brass",
    ),
    tone=dict(desaturate=0.15, value=0.97, contrast=1.05),
    warp=dict(
        torso=[(0.0, 1.0), (0.15, 1.1), (0.32, 1.14), (0.55, 1.0), (0.85, 1.02), (1.0, 1.0)],
        arm_upper=[(0.0, 1.06), (0.4, 1.0), (1.0, 1.0)],
    ),
    post=dict(torso=chandelier_torso, arm_upper=chandelier_arm_upper,
              arm_lower=chandelier_arm_lower, leg_upper=chandelier_leg_upper,
              leg_lower=lambda im, p: leg_style(im, p, "melt", seed=1116, top=36),
              foot=lambda im, p: foot_style(im, p, "melt", seed=1117)),
    with_scarf=False,
    silhouette=("Обгоревший оплавленный костюм: латунные обручи-кольца вокруг торса, "
                "три свечных огарка с огоньками на плечах и груди, потёки воска по "
                "рукавам и подолу, сажа и угли, рваный обугленный низ. Силуэт с "
                "торчащими кольцами и свечами — не спутать с человеком."),
    costume_id="opera_chandelier",
)
'''

c = c + BLOCK
with io.open(PATH, "w", encoding="utf-8", newline="\n") as f:
    f.write(c)
print("appended foyer+opera, lines:", c.count("\n"))

# -*- coding: utf-8 -*-
"""Polish patch: trumpet cuffs, guard armour shapes, wax drips."""
import io

PATH = r"E:\PUPPETEERS OF THE ABYSS\Tools\staging\costumes\costume_defs.py"
with io.open(PATH, encoding="utf-8") as f:
    c = f.read()


def rep(old, new):
    global c
    if old not in c:
        print("MISS:", old[:60].replace("\n", "\\n"))
        return
    c = c.replace(old, new, 1)


# ---------------------------------------------------------------- A. wax drips
rep('''def wax_drips(lay, x0, x1, y, color, hi_color, count=5, seed=1, lo=5.0, hi_ln=15.0):
    rng = __import__("random").Random(seed)
    for i in range(count):
        x = x0 + (x1 - x0) * (i + 0.5) / count + rng.uniform(-2.0, 2.0)
        ln = rng.uniform(lo, hi_ln)
        w = rng.uniform(1.6, 2.6)
        lay.line([(x, y - 2), (x, y + ln)], color, width=w)
        lay.ellipse(x, y + ln, w * 0.72, w * 0.82, color)
        lay.line([(x - w * 0.25, y - 1), (x - w * 0.25, y + ln * 0.8)], hi_color, width=0.5)''',
    '''def wax_drips(lay, x0, x1, y, color, hi_color, count=5, seed=1, lo=5.0, hi_ln=15.0):
    rng = __import__("random").Random(seed)
    for i in range(count):
        x = x0 + (x1 - x0) * (i + 0.5) / count + rng.uniform(-2.0, 2.0)
        ln = rng.uniform(lo, hi_ln)
        w = rng.uniform(2.4, 4.0)
        drift = rng.uniform(-2.2, 2.2)
        pts = [(x, y - 2), (x + drift * 0.5, y + ln * 0.68), (x + drift, y + ln)]
        lay.line(pts, L.mix(color, INK, 0.55), width=w + 1.3)
        lay.line(pts, color, width=w)
        lay.ellipse(x + drift, y + ln, w * 0.78, w * 0.9, color)
        lay.ellipse(x + drift, y + ln, w * 0.48, w * 0.58, L.mix(color, hi_color, 0.45))
        lay.line([(x - w * 0.15, y - 1), (x + drift * 0.5 - w * 0.15, y + ln * 0.55)],
                 hi_color, width=0.7)''')

# ---------------------------------------------------------------- B. trumpet cuff
rep('def ruffle_cuff(lay, pal, y=80, x0=8, x1=48, colour=None, hi=None, n=8):',
    '''def trumpet_cuff(lay, x0, x1, y0, y1, color, hi, flare=5.0, n=5, dark=None):
    """Flared ruffle cuff: narrow at the sleeve, wide + scalloped at the wrist."""
    dark = dark or L.mix(color, INK, 0.40)
    lay.poly([(x0, y0), (x1, y0), (x1 + flare, y1), (x0 - flare, y1)], color, smooth=False)
    w = (x1 - x0 + 2 * flare) / float(n)
    for i in range(n):
        t = (i + 0.5) / n
        cx = x0 - flare + (x1 - x0 + 2 * flare) * t
        lay.ellipse(cx, y1, w * 0.56, 3.4, color)
    for i in range(1, n):
        xt = x0 + (x1 - x0) * i / float(n)
        xb = x0 - flare + (x1 - x0 + 2 * flare) * i / float(n)
        lay.line([(xt, y0 + 1), (xb, y1 - 0.5)], dark, width=0.55)
    lay.line([(x0, y0), (x1, y0)], hi, width=0.9)
    lay.line([(x0 - flare * 0.7, y1 - 1), (x1 + flare * 0.7, y1 - 1)], dark, width=0.5)


def ruffle_cuff(lay, pal, y=80, x0=8, x1=48, colour=None, hi=None, n=8):''')

# bonnie arm_lower: trumpet cuff instead of frill
rep('''def bonnie_arm_lower(img, pal):
    lay = L.Layer(img.size)
    frill(lay, 8, 48, 82, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5), n=9, r=4.2)
    frill(lay, 11, 45, 87, pal["trim"], pal["trim_hi"], n=8, r=3.2)
    lay.line([(16, 60), (38, 58)], L.mix(pal["ivory"], pal["coat"], 0.35), width=0.7)
    return paint(img, lay, seed=306, outline=1.1, rim=pal["rim"], rim_strength=0.4)''',
    '''def bonnie_arm_lower(img, pal):
    lay = L.Layer(img.size)
    trumpet_cuff(lay, 13, 43, 70, 84, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5),
                 flare=6.0, n=5)
    trumpet_cuff(lay, 15, 41, 82, 90, pal["trim"], pal["trim_hi"], flare=4.0, n=4)
    lay.line([(16, 60), (38, 58)], L.mix(pal["ivory"], pal["coat"], 0.35), width=0.7)
    return paint(img, lay, seed=306, outline=1.1, rim=pal["rim"], rim_strength=0.4)''')

# juggler arm_lower: trumpet cuff
rep('''def juggler_arm_lower(img, pal):
    lay = L.Layer(img.size)
    frill(lay, 9, 47, 82, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5), n=8, r=3.8)
    frill(lay, 12, 44, 87, pal["trim"], pal["trim_hi"], n=7, r=2.8)
    lay.line([(15, 46), (41, 44.5)], pal["trim"], width=0.9)
    return paint(img, lay, seed=1204, outline=1.1, rim=pal["rim"], rim_strength=0.4)''',
    '''def juggler_arm_lower(img, pal):
    lay = L.Layer(img.size)
    trumpet_cuff(lay, 14, 42, 70, 83, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5),
                 flare=5.0, n=5)
    trumpet_cuff(lay, 16, 40, 81, 88, pal["trim"], pal["trim_hi"], flare=3.5, n=4)
    lay.line([(15, 46), (41, 44.5)], pal["trim"], width=0.9)
    return paint(img, lay, seed=1204, outline=1.1, rim=pal["rim"], rim_strength=0.4)''')

# clown arm_lower
rep('''def clown_arm_lower(img, pal):
    lay = L.Layer(img.size)
    frill(lay, 6, 50, 80, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5), n=9, r=4.5)
    frill(lay, 10, 46, 86, pal["green"], L.mix(pal["green"], L.CANDLE, 0.4), n=7, r=3.3)
    return paint(img, lay, seed=1406, outline=1.1, rim=pal["rim"], rim_strength=0.4)''',
    '''def clown_arm_lower(img, pal):
    lay = L.Layer(img.size)
    trumpet_cuff(lay, 13, 43, 68, 82, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5),
                 flare=6.5, n=5)
    trumpet_cuff(lay, 15, 41, 80, 88, pal["green"], L.mix(pal["green"], L.CANDLE, 0.4),
                 flare=4.5, n=4)
    return paint(img, lay, seed=1406, outline=1.1, rim=pal["rim"], rim_strength=0.4)''')

# bonnie leg_lower ankle cuff -> trumpet cuff
rep('''    frill(lay2, 6, 58, 112, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5), n=8, r=4.4)''',
    '''    trumpet_cuff(lay2, 14, 50, 102, 116, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5),
                 flare=6.0, n=5)''')

# clown leg_lower ankle cuff
rep('''    frill(lay2, 6, 58, 112, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5), n=8, r=4.4)
    return paint(img, lay2, seed=1409, outline=1.1, rim=pal["rim"], rim_strength=0.4)''',
    '''    trumpet_cuff(lay2, 12, 52, 100, 114, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5),
                 flare=6.5, n=5)
    return paint(img, lay2, seed=1409, outline=1.1, rim=pal["rim"], rim_strength=0.4)''')

# juggler leg_lower: keep ring but smaller
rep('''    lay2.arc(32, 96, 20, 5, 0, 360, pal["trim"], width=1.6)''',
    '''    lay2.arc(32, 96, 17, 4.2, 0, 360, pal["trim"], width=1.6)''')

# ---------------------------------------------------------------- C. guard armour
rep('''def guard_arm_upper(img, pal):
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
                 shade=((255, 245, 225), 55, (0, 0, 0), 62))''',
    '''def guard_arm_upper(img, pal):
    lay = L.Layer(img.size)
    # pauldron: rounded dome + two overlapping lames
    p1 = [(10, 20), (12, 8), (22, 1), (42, 1), (52, 8), (54, 20), (32, 24)]
    lay.poly(p1, pal["metal"], smooth=True)
    lay.poly([(14, 6), (26, 2), (40, 2), (50, 8), (32, 15)], pal["metal_hi"], smooth=True)
    lay.line([(12, 16), (24, 21), (32, 22), (44, 21), (52, 16)], L.mix(pal["metal"], INK, 0.4),
             width=0.8)
    l1 = [(12, 20), (52, 20), (50, 32), (34, 36), (16, 32)]
    lay.poly(l1, pal["metal"], smooth=True)
    lay.line([(14, 25), (34, 29), (50, 25)], pal["metal_hi"], width=0.9)
    l2 = [(18, 32), (48, 32), (44, 42), (32, 45), (22, 42)]
    lay.poly(l2, pal["metal"], smooth=True)
    lay.line([(20, 36), (32, 39), (44, 36)], pal["metal_hi"], width=0.8)
    for (rx, ry) in ((20, 9), (32, 6), (44, 9), (20, 28), (44, 28), (26, 39), (38, 39)):
        lay.ellipse(rx, ry, 1.3, 1.3, pal["metal_hi"])
        lay.ellipse(rx - 0.35, ry - 0.35, 0.45, 0.45, L.CANDLE)
    # leather arm strap + elbow cop
    lay.poly([(13, 56), (51, 54), (51, 64), (13, 66)], pal["leather"], smooth=True)
    lay.line([(14, 58), (50, 56)], L.mix(pal["leather"], L.CANDLE, 0.2), width=0.7)
    lay.ellipse(32, 100, 11, 8, pal["metal"], outline=L.mix(pal["metal"], INK, 0.4), width=0.8)
    lay.ellipse(32, 99, 7, 5, pal["metal_hi"])
    return paint(img, lay, seed=703, outline=1.15, rim=pal["rim"], rim_strength=0.5,
                 shade=((255, 245, 225), 55, (0, 0, 0), 62))''')

rep('''def guard_leg_upper(img, pal):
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
    return paint(img, lay, seed=704, outline=1.1, rim=pal["rim"], rim_strength=0.35)''',
    '''def guard_leg_upper(img, pal):
    lay = L.Layer(img.size)
    # thigh plate: rounded top, pointed bottom, leather straps above and below
    plate = [(20, 30), (30, 24), (44, 24), (52, 30), (53, 58), (50, 80),
             (36, 90), (22, 80), (19, 58)]
    lay.poly(plate, pal["metal"], smooth=True)
    lay.poly([(22, 32), (31, 26), (43, 26), (50, 32), (50, 58), (47, 76),
              (36, 84), (25, 76), (22, 58)], pal["metal_hi"], smooth=True)
    lay.line([(36, 28), (36, 84)], L.mix(pal["metal"], L.CANDLE, 0.45), width=1.0)
    for ry in (38, 54, 70):
        for rx in (27, 45):
            lay.ellipse(rx, ry, 1.3, 1.3, L.CANDLE)
    lay.poly([(17, 16), (54, 14), (54, 24), (17, 26)], pal["leather"], smooth=True)
    lay.poly([(16, 88), (54, 86), (54, 98), (16, 100)], pal["leather"], smooth=True)
    lay.line([(18, 18), (53, 16)], L.mix(pal["leather"], L.CANDLE, 0.2), width=0.6)
    return paint(img, lay, seed=704, outline=1.1, rim=pal["rim"], rim_strength=0.4)''')

# greave shape: modify leg_style "greave"
rep('''    elif style == "greave":
        plate = [(10, 30), (52, 28), (56, 58), (55, 100), (52, 122), (11, 122), (7, 100), (8, 58)]
        lay.poly(plate, a["metal"], smooth=True)
        lay.poly([(12, 32), (50, 30), (52, 52), (12, 54)], a["metal_hi"], smooth=True)
        lay.line([(12, 32), (50, 30)], a["metal_hi"], width=1.2)
        # central ridge + rivets
        lay.line([(32, 34), (31, 118)], L.mix(a["metal"], L.CANDLE, 0.45), width=1.4)
        lay.line([(34, 34), (33, 118)], L.mix(a["metal"], INK, 0.4), width=0.7)
        for ry in (44, 66, 88, 108):
            for rx in (17, 47):
                lay.ellipse(rx, ry, 1.4, 1.4, a["metal_hi"])
                lay.ellipse(rx - 0.4, ry - 0.4, 0.5, 0.5, L.CANDLE)
        lay.line([(9, 60), (54, 58)], L.mix(a["metal"], INK, 0.5), width=1.0)
        lay.line([(9, 61), (54, 59)], a["metal_hi"], width=0.5)''',
    '''    elif style == "greave":
        # knee cop + tapered greave
        lay.poly([(16, 26), (48, 24), (52, 40), (50, 74), (46, 110), (40, 122),
                  (24, 122), (18, 110), (14, 74), (12, 40)], a["metal"], smooth=True)
        lay.poly([(18, 28), (46, 26), (48, 40), (46, 72), (42, 104), (38, 116),
                  (26, 116), (22, 104), (18, 72), (16, 40)], a["metal_hi"], smooth=True)
        lay.ellipse(32, 26, 14, 8, a["metal"])
        lay.ellipse(32, 24, 10, 5, a["metal_hi"])
        lay.line([(32, 34), (32, 118)], L.mix(a["metal"], L.CANDLE, 0.45), width=1.2)
        lay.line([(34, 34), (34, 118)], L.mix(a["metal"], INK, 0.45), width=0.7)
        for ry in (48, 70, 92, 110):
            for rx in (21, 43):
                lay.ellipse(rx, ry, 1.3, 1.3, L.CANDLE)
        for yy in (58, 84):
            lay.line([(15, yy), (49, yy - 1)], L.mix(a["metal"], INK, 0.5), width=1.0)
            lay.line([(15, yy + 1), (49, yy)], a["metal_hi"], width=0.5)''')

# sabaton: less boxy
rep('''    elif style == "sabaton":
        lay.poly([(46, 16), (64, 18), (72, 24), (66, 32), (48, 33)], a["metal"], smooth=True)
        lay.poly([(18, 8), (46, 10), (52, 22), (44, 28), (18, 26)], a["metal"], smooth=True)
        lay.poly([(2, 12), (18, 6), (20, 26), (4, 30)], a["metal"], smooth=True)
        lay.line([(20, 10), (46, 12)], a["metal_hi"], width=1.1)
        lay.line([(46, 20), (68, 22)], a["metal_hi"], width=1.0)
        lay.line([(6, 30), (28, 33), (52, 32), (68, 30)], L.mix(a["metal"], INK, 0.5), width=1.3)
        for (rx, ry) in ((24, 14), (34, 15), (24, 22), (34, 23), (54, 24), (60, 26)):
            lay.ellipse(rx, ry, 1.1, 1.1, a["metal_hi"])''',
    '''    elif style == "sabaton":
        # layered steel plates over the foot: ankle, instep, long toe
        lay.poly([(14, 2), (36, 2), (40, 18), (34, 26), (14, 24), (10, 14)], a["metal"],
                 smooth=True)
        lay.poly([(16, 4), (34, 4), (36, 14), (16, 16)], a["metal_hi"], smooth=True)
        lay.poly([(28, 16), (56, 18), (60, 28), (50, 32), (28, 28)], a["metal"], smooth=True)
        lay.poly([(30, 18), (54, 20), (56, 26), (30, 25)], a["metal_hi"], smooth=True)
        lay.poly([(48, 20), (68, 22), (72, 27), (66, 32), (54, 31), (48, 28)], a["metal"],
                 smooth=True)
        lay.line([(50, 23), (68, 25)], L.mix(a["metal"], L.CANDLE, 0.5), width=0.9)
        lay.line([(8, 26), (28, 32), (50, 31), (68, 28)], L.mix(a["metal"], INK, 0.55), width=1.4)
        lay.line([(9, 28), (30, 33), (52, 32)], L.mix(a["metal"], L.CANDLE, 0.35), width=0.6)
        for (rx, ry) in ((18, 8), (30, 8), (34, 20), (46, 22), (58, 26)):
            lay.ellipse(rx, ry, 1.1, 1.1, L.CANDLE)''')

with io.open(PATH, "w", encoding="utf-8", newline="\n") as f:
    f.write(c)
print("polish patched")

# -*- coding: utf-8 -*-
"""Scratch patch helper: literal replacements in costume_defs.py"""
import io
import sys

PATH = r"E:\PUPPETEERS OF THE ABYSS\Tools\staging\costumes\costume_defs.py"

with io.open(PATH, encoding="utf-8") as f:
    c = f.read()


def rep(old, new, count=1):
    global c
    if old not in c:
        print("MISS:", old[:70].replace("\n", "\\n"))
        return False
    c = c.replace(old, new, count)
    return True


# ---- 1. better frill helper -------------------------------------------------
rep(
    'def fringe(lay, x0, x1, y, color, count=6, length=9.0, width=1.8, spread=6.0, hi=None):\n',
    '''def frill(lay, x0, x1, y, color, hi, n=8, r=4.2, arc=2.0, outline=None):
    """row of overlapping scallops - reads as a real frill at small size"""
    for i in range(n):
        t = i / max(1, n - 1)
        x = x0 + (x1 - x0) * t
        yy = y - math.sin(t * math.pi) * arc
        lay.ellipse(x, yy, r * 0.9, r, color,
                    outline=outline if outline is not None else L.mix(color, INK, 0.55),
                    width=0.45)
        lay.ellipse(x - r * 0.25, yy - r * 0.35, r * 0.34, r * 0.3, hi)
    for i in range(n - 1):
        t = (i + 0.5) / max(1, n - 1)
        x = x0 + (x1 - x0) * t
        lay.line([(x, y - r * 0.3), (x, y + r * 0.55)], L.mix(color, INK, 0.35), width=0.4)


def fringe(lay, x0, x1, y, color, count=6, length=9.0, width=1.8, spread=6.0, hi=None):
''')

# ---- 2. bonnie ruffles -> frills -------------------------------------------
rep('''    ruffle_strip(top, 46, 114, 44, 56, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5), n=9)
    ruffle_strip(top, 52, 108, 52, 62, pal["trim"], pal["trim_hi"], n=8)''',
    '''    frill(top, 48, 112, 52, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5), n=9, r=4.6)
    frill(top, 54, 106, 58, pal["trim"], pal["trim_hi"], n=8, r=3.6)''')

rep('''    ruffle_strip(lay2, 10, 54, 94, 104, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5), n=8)
    ruffle_strip(lay2, 12, 52, 100, 110, pal["trim"], pal["trim_hi"], n=7)''',
    '''    frill(lay2, 12, 52, 102, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5), n=8, r=4.2)
    frill(lay2, 15, 49, 107, pal["trim"], pal["trim_hi"], n=7, r=3.2)''')

rep('''    ruffle_strip(lay, 6, 50, 74, 84, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5), n=9)
    ruffle_strip(lay, 8, 48, 80, 90, pal["trim"], pal["trim_hi"], n=8)''',
    '''    frill(lay, 8, 48, 82, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5), n=9, r=4.2)
    frill(lay, 11, 45, 87, pal["trim"], pal["trim_hi"], n=8, r=3.2)''')

rep('''    ruffle_strip(lay2, 4, 60, 104, 116, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5), n=8)''',
    '''    frill(lay2, 6, 58, 112, pal["ivory"], L.mix(pal["ivory"], pal["trim"], 0.5), n=8, r=4.4)''')

# ---- 3. shadow: darker joints + stronger flattening -------------------------
rep('''    tone=dict(desaturate=0.45, value=0.86, contrast=0.96),''',
    '''    part_mapping=dict(
        arm_upper=dict(bone="#2E3A48", porcelain="#3A4A5C", gold="#26303C", amber="#2E3A48",
                       candle="#66788E", wine="#1B2230", moss="#101720"),
        arm_lower=dict(bone="#2E3A48", porcelain="#3A4A5C", gold="#26303C", amber="#2E3A48",
                       candle="#66788E", wine="#1B2230", moss="#101720"),
        leg_upper=dict(bone="#2E3A48", porcelain="#3A4A5C", gold="#26303C", amber="#2E3A48",
                       candle="#66788E", wine="#1B2230", moss="#101720"),
        leg_lower=dict(bone="#2E3A48", porcelain="#3A4A5C", gold="#26303C", amber="#2E3A48",
                       candle="#66788E", wine="#1B2230", moss="#101720"),
        foot=dict(bone="#2E3A48", porcelain="#3A4A5C", gold="#26303C", amber="#2E3A48",
                  candle="#66788E", wine="#1B2230", moss="#101720", slate="#11151C",
                  teal="#181E28", deep="#070A10"),
    ),
    tone=dict(desaturate=0.55, value=0.80, contrast=0.90),''')

rep('''    img = clipped_op(img, lay, opacity=0.62, seed=401)''',
    '''    img = clipped_op(img, lay, opacity=0.80, seed=401)''')
rep('''    img = paint(img, top, seed=402, outline=1.3, rim=pal["rim"], rim_strength=0.30)''',
    '''    img = paint(img, top, seed=402, outline=1.3, rim=pal["rim"], rim_strength=0.55)''')

# ---- 4. shadow scarf: thin wispy tatters -----------------------------------
start = c.index("def shadow_scarf(pal):")
end = c.index('register(\n    id="shadow"')
new_scarf = '''def shadow_scarf(pal):
    W, H = 320, 112
    lay = L.Layer((W, H))
    upper = [(10, 44), (46, 34), (110, 28), (180, 34), (240, 25), (290, 30),
             (316, 40), (308, 52), (250, 50), (200, 42), (150, 54), (96, 50),
             (44, 60), (16, 60)]
    lower = [(12, 52), (60, 54), (120, 48), (180, 54), (240, 48), (298, 56),
             (306, 68), (256, 74), (198, 66), (148, 76), (98, 70), (44, 82), (14, 78)]
    lay.poly(lower, pal["coat"], smooth=True)
    lay.poly(upper, pal["coat_dark"], smooth=True)
    lay.line(L.catmull_rom([(20, 48), (100, 30), (200, 34), (300, 40)], samples=12),
             L.mix(pal["thread"], pal["coat"], 0.55), width=0.9)
    for i in range(9):
        t = i / 8.0
        x = 30 + t * 260
        y = 34 + math.sin(t * 2.4) * 8
        lay.line([(x, y), (x + 14 + t * 12, y + 10 + (i % 3) * 5)],
                 L.rgba(pal["thread"], 90 + (i * 13) % 80), width=0.6)
    img = lay.image()
    img = L.add_outline(img, 1.2)
    img = L.add_rim(img, pal["rim"], 2, 0.5)
    img = L.add_grain(img, 414, grain=0.03)
    img = L.chip_holes(img, 416, count=6, rmin=1.2, rmax=3.2, region=(60, 30, 300, 80))
    return img


'''
c = c[:start] + new_scarf + c[end:]

with io.open(PATH, "w", encoding="utf-8", newline="\n") as f:
    f.write(c)
print("patched OK, len", len(c))

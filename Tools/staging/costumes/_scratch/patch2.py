# -*- coding: utf-8 -*-
"""Scratch patch: shadow scarf -> flying ragged strips."""
import io

PATH = r"E:\PUPPETEERS OF THE ABYSS\Tools\staging\costumes\costume_defs.py"
with io.open(PATH, encoding="utf-8") as f:
    c = f.read()

start = c.index("def shadow_scarf(pal):")
end = c.index('register(\n    id="shadow"')
new = '''def shadow_scarf(pal):
    """Flying ragged strips of the cloak: separate tatters, not a solid band."""
    W, H = 320, 112
    lay = L.Layer((W, H))
    strips = [
        # (x_end, y_start, y_end, half_start, half_end, wave)
        (296, 36, 22, 5.0, 2.2, 5.0),
        (312, 42, 38, 5.5, 2.6, 6.0),
        (270, 46, 56, 5.0, 2.4, 4.0),
        (318, 50, 70, 5.2, 2.0, 6.5),
        (250, 54, 76, 4.6, 2.2, 4.0),
        (300, 58, 88, 4.4, 1.8, 5.5),
        (222, 62, 92, 4.0, 1.8, 4.0),
    ]
    for k, (xe, ys, ye, hs, he, wave) in enumerate(strips):
        xs = 22
        n = 7
        top = []
        bot = []
        for i in range(n + 1):
            t = i / n
            x = xs + (xe - xs) * t
            y = ys + (ye - ys) * (t ** 1.3) + math.sin(t * math.pi * 2.2 + k) * wave
            hw = hs * (1 - t) + he * t
            top.append((x, y - hw))
            bot.append((x, y + hw))
        lay.poly(top + bot[::-1], pal["coat_dark"] if k % 2 else pal["coat"], smooth=True)
        # frayed tip
        lay.line([(xe, (top[-1][1] + bot[-1][1]) / 2),
                  (xe + 8 + (k % 3) * 4, (top[-1][1] + bot[-1][1]) / 2 + (k - 3) * 3)],
                 L.rgba(pal["thread"], 150), width=0.6)
    # knot at the neck
    lay.poly([(10, 38), (26, 32), (33, 44), (28, 60), (14, 62), (7, 50)], pal["coat_dark"],
             smooth=True)
    lay.line([(12, 44), (24, 42), (30, 50)], pal["trim"], width=0.8)
    img = lay.image()
    img = L.add_outline(img, 1.2)
    img = L.add_rim(img, pal["rim"], 2, 0.5)
    img = L.add_grain(img, 414, grain=0.03)
    img = L.chip_holes(img, 416, count=7, rmin=1.2, rmax=3.0, region=(40, 20, 300, 95))
    return img


'''
c = c[:start] + new + c[end:]
with io.open(PATH, "w", encoding="utf-8", newline="\n") as f:
    f.write(c)
print("ok")

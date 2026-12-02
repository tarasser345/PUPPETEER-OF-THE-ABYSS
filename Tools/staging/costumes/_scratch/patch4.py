# -*- coding: utf-8 -*-
"""Fix clown_leg_upper check pass."""
import io

PATH = r"E:\PUPPETEERS OF THE ABYSS\Tools\staging\costumes\costume_defs.py"
with io.open(PATH, encoding="utf-8") as f:
    c = f.read()

start = c.index("def clown_leg_upper(img, pal):")
end = c.index("def clown_leg_lower(img, pal):")
new = '''def clown_leg_upper(img, pal):
    chk = L.pattern_checks(img.size, [pal["green"], pal["ivory"]], cell=9.0)
    chk = L.clip_to(chk, img)
    chk.putalpha(chk.getchannel("A").point(lambda v: int(v * 0.55)))
    img = L.over(img, chk)
    lay = L.Layer(img.size)
    lay.line([(24, 30), (22, 74), (26, 120)], L.mix(pal["green"], INK, 0.3), width=0.7)
    return clipped(img, lay, seed=1407)


'''
c = c[:start] + new + c[end:]
with io.open(PATH, "w", encoding="utf-8", newline="\n") as f:
    f.write(c)
print("ok")

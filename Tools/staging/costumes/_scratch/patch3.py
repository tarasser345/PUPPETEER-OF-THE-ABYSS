# -*- coding: utf-8 -*-
"""Fix tatter_threads kwarg name."""
import io
import re

PATH = r"E:\PUPPETEERS OF THE ABYSS\Tools\staging\costumes\costume_defs.py"
with io.open(PATH, encoding="utf-8") as f:
    c = f.read()

c = c.replace(
    "def tatter_threads(lay, x0, x1, y, color, count=7, lo=5.0, hi=16.0, seed=3, width=0.7):",
    "def tatter_threads(lay, x0, x1, y, color, count=7, lo=5.0, hi_len=16.0, seed=3, width=0.7):")
c = c.replace("        ln = rng.uniform(lo, hi)\n",
              "        ln = rng.uniform(lo, hi_len)\n")
# fix call kwargs inside tatter_threads calls only: pattern "lo=..., hi=..." on those lines
def fix(m):
    return m.group(0).replace(" hi=", " hi_len=")
lines = []
for line in c.split("\n"):
    if "tatter_threads(" in line and " hi=" in line:
        line = line.replace(" hi=", " hi_len=")
    lines.append(line)
c = "\n".join(lines)
with io.open(PATH, "w", encoding="utf-8", newline="\n") as f:
    f.write(c)
print("ok")

"""Проверка уровней: у каждой сущности под ногами есть опора."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEVELS = os.path.join(ROOT, "Assets", "Game", "Resources", "Levels")

GROUNDED = set("abdPLD123456789^")
problems = []

for name in sorted(os.listdir(LEVELS)):
    if not name.endswith(".txt"):
        continue
    path = os.path.join(LEVELS, name)
    with open(path, encoding="utf-8") as f:
        lines = f.read().split("\n")
    i = lines.index("---")
    rows = [r for r in lines[i + 1:] if r.strip()]
    width = max(len(r) for r in rows)
    rows = [r.ljust(width, ".") for r in rows]
    height = len(rows)

    counts = {}
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            counts[ch] = counts.get(ch, 0) + 1
            if ch not in GROUNDED:
                continue
            below = rows[y + 1][x] if y + 1 < height else "."
            if below not in "#=":
                problems.append("%s: '%s' at col %d row %d — под ним '%s'" % (name, ch, x, y, below))

    print("%-14s %dx%d  solid=%d oneway=%d enemies=%d hazards=%d"
          % (name, width, height, counts.get("#", 0), counts.get("=", 0),
             sum(counts.get(c, 0) for c in "abdm"), counts.get("^", 0)))

for p in problems:
    print("  ПРОБЛЕМА:", p)

print("Проблем: %d" % len(problems))
sys.exit(1 if problems else 0)

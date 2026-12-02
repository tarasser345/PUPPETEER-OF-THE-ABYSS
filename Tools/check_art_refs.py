"""РџСЂРѕРІРµСЂРєР°, С‡С‚Рѕ РІСЃРµ РїСѓС‚Рё СЃРїСЂР°Р№С‚РѕРІ РёР· РєРѕРґР° СЃСѓС‰РµСЃС‚РІСѓСЋС‚ РІ Resources/Art."""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "Assets", "Game", "Scripts")
ART = os.path.join(ROOT, "Assets", "Game", "Resources", "Art")

pattern = re.compile(r'Art\.(?:Get|Tiled|Place|Sprite)\("([^"]+)"')
paths = set()
for dirpath, _, files in os.walk(SCRIPTS):
    for name in files:
        if not name.endswith(".cs"):
            continue
        with open(os.path.join(dirpath, name), encoding="utf-8") as f:
            for m in pattern.finditer(f.read()):
                paths.add(m.group(1))

missing = []
for p in sorted(paths):
    if p.endswith('_') or p.endswith('/'):
        continue  # динамический путь (ui/heart_ + pips, posters/ + id)
    full = os.path.join(ART, p.replace("/", os.sep) + ".png")
    if not os.path.exists(full):
        missing.append(p)

print("РЎСЃС‹Р»РѕРє РЅР° Р°СЂС‚: %d" % len(paths))
print("РћС‚СЃСѓС‚СЃС‚РІСѓРµС‚: %d" % len(missing))
for m in missing:
    print("  MISSING", m)

levels = os.path.join(ROOT, "Assets", "Game", "Resources", "Levels")
print("РЈСЂРѕРІРЅРё:", sorted(os.listdir(levels)) if os.path.isdir(levels) else "РќР•Рў РџРђРџРљР")
sys.exit(1 if missing else 0)

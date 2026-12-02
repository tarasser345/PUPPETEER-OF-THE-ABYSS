# -*- coding: utf-8 -*-
"""Р вЂњР ВµР Р…Р ВµРЎР‚Р В°РЎвЂљР С•РЎР‚ РЎС“РЎР‚Р С•Р Р†Р Р…РЎРЏ Р’В«Р С›Р С—Р ВµРЎР‚Р Р…РЎвЂ№Р в„– РЎвЂљР ВµР В°РЎвЂљРЎР‚Р’В» (Р В±Р С•РЎРѓРЎРѓ РІР‚вЂќ Р В Р С‘РЎвЂ¦РЎвЂљР ВµРЎР‚) Р Т‘Р В»РЎРЏ Puppeteers of the Abyss.

Р СџР С‘РЎв‚¬Р ВµРЎвЂљ Assets/Game/Resources/Levels/opera.txt Р С‘ Р С—РЎР‚Р ВµР Р†РЎРЉРЎР‹ Tools/level_opera.png.
Р вЂ”Р В°Р С—РЎС“РЎРѓР С”: python Tools/gen_opera.py
"""
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEVELS = os.path.join(ROOT, "Assets", "Game", "Resources", "Levels")
TOOLS = os.path.join(ROOT, "Tools")

W, H = 160, 22
GROUND = 18  # Р Р†Р ВµРЎР‚РЎвЂ¦Р Р…РЎРЏРЎРЏ РЎРѓРЎвЂљРЎР‚Р С•Р С”Р В° РЎвЂљР Р†РЎвЂРЎР‚Р Т‘Р С•Р С–Р С• Р С—Р С•Р В»Р В°


def make_grid():
    g = [["." for _ in range(W)] for _ in range(H)]

    def put(x, y, ch):
        if 0 <= x < W and 0 <= y < H:
            g[y][x] = ch

    def rect(x0, y0, x1, y1, ch):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                put(x, y, ch)

    # Р СџР С•Р В» Р Р…Р В° Р Р†РЎРѓРЎР‹ РЎв‚¬Р С‘РЎР‚Р С‘Р Р…РЎС“ РЎвЂљР ВµР В°РЎвЂљРЎР‚Р В°.
    rect(0, GROUND, W - 1, H - 1, "#")

    # --- Р вЂ™РЎвЂ¦Р С•Р Т‘Р Р…Р С•Р в„– Р Р†Р ВµРЎРѓРЎвЂљР С‘Р В±РЎР‹Р В»РЎРЉ (0РІР‚вЂњ40): РЎРѓРЎвЂљРЎР‚Р В°Р В¶Р В°, Р С”Р С•Р В»Р С•Р Р…Р Р…РЎвЂ№, Р С—Р ВµРЎР‚Р Р†РЎвЂ№Р Вµ Р С—Р В»Р В°РЎвЂљРЎвЂћР С•РЎР‚Р СРЎвЂ№.
    put(4, GROUND - 1, "P")
    put(9, GROUND - 1, "L")            # РЎРѓР С•РЎвЂћР С‘РЎвЂљ-РЎвЂЎР ВµР С”Р С—Р С•Р С‘Р Р…РЎвЂљ
    put(15, GROUND - 1, "p")
    put(19, GROUND - 1, "a")
    rect(22, 14, 26, 14, "=")
    put(24, 13, "p")
    put(30, GROUND - 1, "a")
    put(34, GROUND - 1, "C")
    put(36, GROUND - 1, "g")           # щитоносец закулисья
    put(38, GROUND - 1, "r")

    # --- Р вЂ”Р В°Р С”РЎС“Р В»Р С‘РЎРѓРЎРЉР Вµ (40РІР‚вЂњ100): Р С”Р В°Р Р…Р В°РЎвЂљРЎвЂ№, РЎРѓР С•РЎвЂћР С‘РЎвЂљРЎвЂ№, РЎвЂљРЎРЏР В¶РЎвЂР В»Р В°РЎРЏ РЎРѓРЎвЂљРЎР‚Р В°Р В¶Р В°.
    put(44, GROUND - 1, "b")
    put(46, GROUND - 1, "G")           # РїСЂРѕРіСЂР°РјРјРєР°-Р»РѕСЂ
    rect(46, 12, 52, 12, "=")
    put(50, 11, "p")
    put(54, GROUND - 1, "r")
    put(58, GROUND - 1, "C")
    put(62, GROUND - 1, "a")
    put(66, GROUND - 1, "S")           # Р С‘Р Р…РЎвЂљР ВµРЎР‚Р В°Р С”РЎвЂљР С‘Р Р†Р Р…РЎвЂ№Р в„– РЎРѓР С•РЎвЂћР С‘РЎвЂљ
    rect(68, 10, 74, 10, "=")
    put(72, 9, "p")
    put(78, GROUND - 1, "b")
    put(74, GROUND - 1, "g")
    put(82, GROUND - 1, "r")
    put(86, GROUND - 1, "a")
    put(90, GROUND - 1, "C")
    put(94, GROUND - 1, "L")           # Р Р†РЎвЂљР С•РЎР‚Р С•Р в„– РЎвЂЎР ВµР С”Р С—Р С•Р С‘Р Р…РЎвЂљ Р С—Р ВµРЎР‚Р ВµР Т‘ РЎРѓРЎвЂ Р ВµР Р…Р С•Р в„–
    put(98, GROUND - 1, "S")           # РЎРѓР С•РЎвЂћР С‘РЎвЂљ Р С—Р ВµРЎР‚Р ВµР Т‘ РЎРѓРЎвЂ Р ВµР Р…Р С•Р в„–

    # --- Р РЋРЎвЂ Р ВµР Р…Р В° (100РІР‚вЂњ160): Р С•РЎвЂљР С”РЎР‚РЎвЂ№РЎвЂљР В°РЎРЏ Р В°РЎР‚Р ВµР Р…Р В° Р В Р С‘РЎвЂ¦РЎвЂљР ВµРЎР‚Р В°.
    rect(104, 13, 110, 13, "=")
    put(108, 12, "p")
    put(114, GROUND - 1, "b")
    put(118, GROUND - 1, "p")
    put(122, GROUND - 1, "o")
    put(126, GROUND - 1, "z")
    put(128, GROUND - 1, "a")
    put(134, GROUND - 1, "o")
    put(138, GROUND - 1, "p")
    put(142, GROUND - 1, "C")
    put(148, GROUND - 1, "R")          # Р В Р С‘РЎвЂ¦РЎвЂљР ВµРЎР‚, Р ТђРЎР‚Р В°Р Р…Р С‘РЎвЂљР ВµР В»РЎРЉ РЎвЂљР ВµР В°РЎвЂљРЎР‚Р В°
    put(154, GROUND - 1, "o")

    # --- Р вЂєРЎР‹РЎРѓРЎвЂљРЎР‚РЎвЂ№ Р С‘ Р Р†РЎвЂ№РЎРѓР С•Р С”Р С‘Р в„– Р Т‘Р ВµР С”Р С•РЎР‚.
    for lx in (12, 40, 76, 116, 146):
        put(lx, 8, "z")
    for lx in (28, 60, 96, 132):
        put(lx, 16, "o")

    return g


COLORS = {
    "#": (56, 58, 64),
    "=": (120, 92, 58),
    "C": (96, 40, 56),
    "p": (110, 110, 120),
    "o": (200, 170, 90),
    "P": (80, 200, 120),
    "L": (240, 200, 110),
    "S": (240, 190, 90),
    "a": (170, 170, 180),
    "b": (130, 90, 100),
    "R": (220, 120, 80),
    "r": (90, 80, 70),
    "z": (200, 150, 80),
}


def preview(g, path, scale=6):
    img = Image.new("RGB", (W * scale, H * scale), (14, 16, 22))
    draw = ImageDraw.Draw(img)
    for y in range(H):
        for x in range(W):
            ch = g[y][x]
            if ch == ".":
                continue
            color = COLORS.get(ch, (200, 200, 200))
            draw.rectangle([x * scale, y * scale, x * scale + scale - 1, y * scale + scale - 1], fill=color)
    img.save(path)


def main():
    g = make_grid()
    rows = ["".join(row) for row in g]
    meta = [
        "id: opera",
        "name: level.opera",
        "next:",
        "background: hall",
        "camera: 7.8",
    ]
    text = "\n".join(meta) + "\n---\n" + "\n".join(rows) + "\n"
    os.makedirs(LEVELS, exist_ok=True)
    with open(os.path.join(LEVELS, "opera.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    preview(g, os.path.join(TOOLS, "level_opera.png"))
    print("opera.txt written: %dx%d, %d enemies" % (W, H, sum(row.count("a") + row.count("b") for row in rows)))


if __name__ == "__main__":
    main()

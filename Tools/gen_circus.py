# -*- coding: utf-8 -*-
"""Генератор уровня «Цирк» (финальный босс акта — Омерзительный Бонни).

Пишет Assets/Game/Resources/Levels/circus.txt и превью Tools/level_circus.png.
Запуск: python Tools/gen_circus.py
"""
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEVELS = os.path.join(ROOT, "Assets", "Game", "Resources", "Levels")
TOOLS = os.path.join(ROOT, "Tools")

W, H = 150, 20
GROUND = 16  # верхняя строка твёрдого пола


def make_grid():
    g = [["." for _ in range(W)] for _ in range(H)]

    def put(x, y, ch):
        if 0 <= x < W and 0 <= y < H:
            g[y][x] = ch

    def rect(x0, y0, x1, y1, ch):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                put(x, y, ch)

    # Пол арены.
    rect(0, GROUND, W - 1, H - 1, "#")

    # --- Вход (0–40): афиши, стража, первые шипы.
    put(4, GROUND - 1, "P")
    put(9, GROUND - 1, "L")            # софит-чекпоинт
    put(14, GROUND - 1, "p")
    put(18, GROUND - 1, "a")
    put(24, GROUND - 1, "^")           # шипы на входе
    put(30, GROUND - 1, "a")
    put(34, GROUND - 1, "C")
    put(38, GROUND - 1, "S")           # софит

    # --- Арена с ловушками (40–110): маятники, шипы, тяжёлые.
    put(44, GROUND - 1, "m")           # маятник
    put(50, GROUND - 1, "b")
    put(52, GROUND - 1, "g")           # щитоносец арены
    put(60, GROUND - 1, "G")           # программка-лор
    rect(52, 12, 58, 12, "=")
    put(56, 11, "p")
    put(62, GROUND - 1, "m")
    put(66, GROUND - 1, "^")
    put(72, GROUND - 1, "a")
    put(78, GROUND - 1, "m")
    put(84, GROUND - 1, "b")
    put(88, GROUND - 1, "C")
    put(92, GROUND - 1, "m")
    put(96, GROUND - 1, "a")
    put(100, GROUND - 1, "S")          # софит перед финалом
    put(104, GROUND - 1, "L")          # последний чекпоинт
    put(108, GROUND - 1, "m")
    put(106, GROUND - 1, "g")

    # --- Финал (110–150): клетка Бонни.
    rect(114, 13, 120, 13, "=")
    put(118, 12, "p")
    put(124, GROUND - 1, "b")
    put(128, GROUND - 1, "o")
    put(132, GROUND - 1, "C")
    put(136, GROUND - 1, "^")
    put(140, GROUND - 1, "B")          # Омерзительный Бонни
    put(146, GROUND - 1, "o")

    # --- Высокий цирковой декор.
    for lx in (12, 46, 80, 112, 144):
        put(lx, 7, "z")
    for lx in (26, 58, 90, 126):
        put(lx, 13, "o")

    return g


COLORS = {
    "#": (56, 58, 64),
    "=": (120, 92, 58),
    "^": (150, 60, 50),
    "C": (96, 40, 56),
    "p": (110, 110, 120),
    "o": (200, 170, 90),
    "P": (80, 200, 120),
    "L": (240, 200, 110),
    "S": (240, 190, 90),
    "a": (170, 170, 180),
    "b": (130, 90, 100),
    "B": (235, 120, 150),
    "m": (140, 120, 90),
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
        "id: circus",
        "name: level.circus",
        "next:",
        "background: hall",
        "camera: 7.6",
    ]
    text = "\n".join(meta) + "\n---\n" + "\n".join(rows) + "\n"
    os.makedirs(LEVELS, exist_ok=True)
    with open(os.path.join(LEVELS, "circus.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    preview(g, os.path.join(TOOLS, "level_circus.png"))
    print("circus.txt written: %dx%d, %d enemies" % (W, H, sum(row.count("a") + row.count("b") for row in rows)))


if __name__ == "__main__":
    main()

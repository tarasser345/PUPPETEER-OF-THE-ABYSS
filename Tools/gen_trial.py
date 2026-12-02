# -*- coding: utf-8 -*-
"""Генератор комнаты испытаний (3 волны врагов, награда — души).

Пишет Assets/Game/Resources/Levels/trial.txt и превью Tools/level_trial.png.
Запуск: python Tools/gen_trial.py
"""
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEVELS = os.path.join(ROOT, "Assets", "Game", "Resources", "Levels")
TOOLS = os.path.join(ROOT, "Tools")

W, H = 64, 18
GROUND = 14


def make_grid():
    g = [["." for _ in range(W)] for _ in range(H)]

    def put(x, y, ch):
        if 0 <= x < W and 0 <= y < H:
            g[y][x] = ch

    def rect(x0, y0, x1, y1, ch):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                put(x, y, ch)

    rect(0, GROUND, W - 1, H - 1, "#")

    # Вход и арена.
    put(4, GROUND - 1, "P")
    put(9, GROUND - 1, "p")
    put(12, GROUND - 1, "C")
    put(16, GROUND - 1, "o")
    put(32, GROUND - 1, "W")           # руна испытания
    put(52, GROUND - 1, "C")
    put(58, GROUND - 1, "p")
    put(22, GROUND - 1, "^")
    put(44, GROUND - 1, "^")

    # Платформы для уклонения.
    rect(20, 11, 26, 11, "=")
    rect(38, 11, 44, 11, "=")
    rect(28, 8, 36, 8, "=")
    put(24, 10, "p")
    put(40, 10, "p")

    # Свет и люстры.
    for lx in (8, 20, 44, 56):
        put(lx, 6, "z")
    put(26, 12, "o")
    put(38, 12, "o")

    return g


COLORS = {
    "#": (56, 58, 64),
    "=": (120, 92, 58),
    "^": (150, 60, 50),
    "C": (96, 40, 56),
    "p": (110, 110, 120),
    "o": (200, 170, 90),
    "P": (80, 200, 120),
    "W": (110, 180, 240),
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
        "id: trial",
        "name: level.trial",
        "next:",
        "background: hall",
        "camera: 7.2",
    ]
    text = "\n".join(meta) + "\n---\n" + "\n".join(rows) + "\n"
    os.makedirs(LEVELS, exist_ok=True)
    with open(os.path.join(LEVELS, "trial.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    preview(g, os.path.join(TOOLS, "level_trial.png"))
    print("trial.txt written: %dx%d" % (W, H))


if __name__ == "__main__":
    main()

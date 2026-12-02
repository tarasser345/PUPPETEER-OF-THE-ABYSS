# -*- coding: utf-8 -*-
"""Генератор уровня «Фойе» для Puppeteers of the Abyss.

Пишет Assets/Game/Resources/Levels/foyer.txt и превью Tools/level_foyer.png.
Запуск: python Tools/gen_foyer.py
"""
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEVELS = os.path.join(ROOT, "Assets", "Game", "Resources", "Levels")
TOOLS = os.path.join(ROOT, "Tools")

W, H = 140, 20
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

    # Пол на всю ширину зала.
    rect(0, GROUND, W - 1, H - 1, "#")

    # Ресепшн: стойка (односторонняя платформа), растения-колонны, софит.
    rect(10, 13, 14, 13, "=")          # стойка регистрации
    put(4, GROUND - 1, "P")            # старт игрока
    put(7, GROUND - 1, "L")            # софит-чекпоинт
    put(18, GROUND - 1, "a")           # служащий
    put(26, GROUND - 1, "g")           # бутафор-щитоносец
    put(46, GROUND - 1, "G")           # программка-лор
    rect(24, 13, 28, 13, "=")          # уступ у стойки

    # Гардероб: портьера, вешалки-канаты, уступы.
    put(30, GROUND - 1, "C")
    put(34, GROUND - 1, "r")
    put(38, GROUND - 1, "a")
    rect(36, 11, 40, 11, "=")
    rect(44, 9, 48, 9, "=")
    put(52, GROUND - 1, "b")           # грузчик-экзекутор
    put(56, GROUND - 1, "Y")           # памятный знак для поклонов (после победы)
    put(60, GROUND - 1, "a")
    put(64, GROUND - 1, "C")

    # Распределительная комната: перегородка, софит, стража, босс.
    put(70, GROUND - 1, "Q")           # вход в комнату испытаний (по моноклю)
    put(72, GROUND - 1, "L")
    put(80, GROUND - 1, "a")
    rect(86, 12, 90, 12, "=")
    put(88, GROUND - 1, "b")
    put(86, GROUND - 1, "g")           # второй щитоносец
    put(94, GROUND - 1, "p")
    put(100, GROUND - 1, "o")          # пятно света
    put(104, GROUND - 1, "a")
    put(112, GROUND - 1, "K")          # Администратор Кристиан
    put(120, GROUND - 1, "o")
    put(124, GROUND - 1, "p")
    put(132, GROUND - 1, "D")          # дверь в Оперный театр
    put(138, GROUND - 1, "X")          # финальная дверь (после всех боссов)

    # --- Blender-реквизит: стойка регистрации, гардероб, люстры ---
    put(12, GROUND - 1, "T")           # стойка регистрации
    put(13, GROUND - 1, "N")           # Кристиан за стойкой (появится после победы)
    put(36, GROUND - 1, "V")           # занавес-тайник (срезается)
    put(28, GROUND - 1, "S")           # интерактивный софит
    put(90, GROUND - 1, "S")           # второй софит
    put(32, GROUND - 1, "w")           # шкаф гардероба
    put(62, GROUND - 1, "w")
    for lx in (20, 48, 82, 112):
        put(lx, 9, "z")                # люстры над залом (высота задаётся строкой)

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
    "a": (170, 170, 180),
    "b": (130, 90, 100),
    "K": (200, 70, 70),
    "D": (220, 190, 90),
    "r": (90, 80, 70),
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
        "id: foyer",
        "name: level.foyer",
        "next: opera",
        "background: hall",
        "camera: 7.4",
    ]
    text = "\n".join(meta) + "\n---\n" + "\n".join(rows) + "\n"
    os.makedirs(LEVELS, exist_ok=True)
    with open(os.path.join(LEVELS, "foyer.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    preview(g, os.path.join(TOOLS, "level_foyer.png"))
    print("foyer.txt written: %dx%d, %d enemies" % (W, H, sum(row.count("a") + row.count("b") for row in rows)))


if __name__ == "__main__":
    main()

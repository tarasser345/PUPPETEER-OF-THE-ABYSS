"""Генератор ASCII-уровней Puppeteers of the Abyss.

Запуск: python Tools/gen_levels.py
Пишет Assets/Game/Resources/Levels/*.txt и превью Tools/level_*.png
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEVELS = os.path.join(ROOT, "Assets", "Game", "Resources", "Levels")
TOOLS = os.path.join(ROOT, "Tools")


class Grid:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.g = [["." for _ in range(w)] for _ in range(h)]

    def rect(self, x0, y0, x1, y1, ch="#"):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if 0 <= x < self.w and 0 <= y < self.h:
                    self.g[y][x] = ch

    def put(self, x, y, ch):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.g[y][x] = ch

    def floor(self, x0, x1, ch="#"):
        self.rect(x0, self.h - 4, x1, self.h - 1, ch)

    def rows(self):
        return ["".join(row) for row in self.g]

    def to_text(self, meta):
        head = "\n".join("%s: %s" % (k, v) for k, v in meta.items())
        return head + "\n---\n" + "\n".join(self.rows()) + "\n"


def tutorial():
    g = Grid(108, 20)
    H = g.h
    ground = H - 4  # строка верхней кромки пола

    # --- пол с провалами ---
    g.floor(0, 14)
    g.floor(18, 34)
    g.floor(38, 107)

    # ямы 15..17 и 35..37: дно на 2 клетки ниже, чтобы можно было выпрыгнуть
    for x0, x1 in ((15, 17), (35, 37)):
        g.rect(x0, ground, x1, ground + 1, ".")
        g.rect(x0, ground + 2, x1, H - 1, "#")
        for x in range(x0, x1 + 1):
            g.put(x, ground + 1, "^")

    # --- колодец для отскока от стен ---
    g.rect(57, 7, 57, 13)   # левая стена (проход снизу свободен)
    g.rect(61, 6, 61, 15)   # правая стена
    g.rect(61, 6, 76, 7)    # верхний уступ справа

    # --- обучающие односторонние платформы ---
    g.rect(24, 14, 28, 14, "=")
    g.rect(30, 12, 33, 12, "=")

    # --- декор ---
    for x in (8, 30, 50, 70, 95):
        g.put(x, ground - 1, "C")
    for x in (5, 24, 45, 55, 66, 84, 99):
        g.put(x, ground - 1, "o")

    # --- сущности стартовой площадки ---
    g.put(4, ground - 1, "P")
    g.put(9, ground - 1, "1")     # движение
    g.put(21, ground - 1, "2")    # прыжок
    g.put(52, ground - 1, "3")    # отскок от стен

    # --- уступ: комбо и сильный удар ---
    g.put(66, 5, "4")             # комбо
    g.put(70, 5, "d")             # манекен
    g.put(73, 5, "5")             # сильный удар

    # --- нижняя арена: парирование и уклонение ---
    g.put(78, ground - 1, "L")    # чекпоинт после падения
    g.put(81, ground - 1, "6")    # парирование
    g.put(87, ground - 1, "m")    # маятник
    g.put(91, ground - 1, "7")    # уклонение
    g.put(95, ground - 1, "^")
    g.put(96, ground - 1, "^")
    g.put(101, ground - 1, "8")   # дверь
    g.put(104, ground - 1, "D")

    return g, {
        "id": "tutorial",
        "name": "level.tutorial",
        "next": "arena",
        "background": "backstage",
        "camera": 6.8,
    }


def arena():
    g = Grid(84, 22)
    H = g.h
    ground = H - 4

    g.floor(0, 83)

    # платформы: ступеньки, до которых реально допрыгнуть
    g.rect(12, ground - 2, 18, ground - 2, "=")
    g.rect(19, ground - 4, 25, ground - 4, "=")
    g.rect(40, ground - 2, 46, ground - 2, "=")
    g.rect(60, ground - 2, 66, ground - 2, "=")

    # колонны и портьеры
    for x in (10, 25, 38, 52, 68):
        g.put(x, ground - 1, "C")
    for x in (6, 22, 44, 62, 76):
        g.put(x, ground - 1, "o")

    g.put(3, ground - 1, "P")
    g.put(6, ground - 1, "L")
    g.put(28, ground - 1, "a")
    g.put(36, ground - 1, "a")
    g.put(52, ground - 1, "b")
    g.put(72, ground - 1, "D")

    return g, {
        "id": "arena",
        "name": "level.arena",
        "next": "end",
        "background": "hall",
        "camera": 7.4,
    }


def render(g, path):
    from PIL import Image, ImageDraw
    cell = 10
    img = Image.new("RGB", (g.w * cell, g.h * cell), (12, 14, 18))
    d = ImageDraw.Draw(img)
    colors = {
        "#": (44, 52, 62),
        "=": (120, 96, 60),
        "^": (150, 40, 40),
        "P": (80, 220, 120),
        "L": (240, 200, 90),
        "D": (120, 160, 240),
        "1": (230, 230, 120), "2": (230, 230, 120), "3": (230, 230, 120),
        "4": (230, 230, 120), "5": (230, 230, 120), "6": (230, 230, 120),
        "7": (230, 230, 120), "8": (230, 230, 120), "9": (230, 230, 120),
        "a": (220, 90, 90), "b": (200, 60, 140), "d": (200, 160, 100),
        "m": (240, 120, 60),
        "C": (70, 40, 60), "o": (90, 70, 40),
    }
    for y in range(g.h):
        for x in range(g.w):
            ch = g.g[y][x]
            if ch == ".":
                continue
            c = colors.get(ch, (255, 0, 255))
            d.rectangle([x * cell, y * cell, x * cell + cell - 1, y * cell + cell - 1], fill=c)
    img.save(path)


def main():
    os.makedirs(LEVELS, exist_ok=True)
    os.makedirs(TOOLS, exist_ok=True)

    for name, builder in (("tutorial", tutorial), ("arena", arena)):
        g, meta = builder()
        text = g.to_text(meta)
        path = os.path.join(LEVELS, name + ".txt")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        render(g, os.path.join(TOOLS, "level_%s.png" % name))
        widths = set(len(r) for r in g.rows())
        print("%-8s %dx%d rows=%d widths=%s -> %s" % (name, g.w, g.h, len(g.rows()), widths, path))


if __name__ == "__main__":
    main()

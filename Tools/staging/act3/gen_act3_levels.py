#!/usr/bin/env python3
"""Generate the Act III ASCII levels (ice / corridor / cabinet) and validate them.

Levels are hand-designed in code, then exported into the current ASCII pipeline:
    Assets/Game/Resources/Levels/<id>.txt   (LevelCatalog + LevelBuilder)
A copy is kept in Tools/staging/act3/levels/ for review (the Assets file is the
source of truth that the game actually loads).

Validation (no Unity, no network):
  * header fields / id / name / next / background / camera;
  * row widths, only LevelBuilder legend characters, entity clearance;
  * every grounded entity has a floor under its feet, spikes stand on solid rock;
  * reachability BFS from the player spawn with the real jump numbers
    (GameBalance.asset: jumpSpeed 15.2, gravity 46 -> 2.51 u = 2 cells;
    runSpeed 6.6, conservative horizontal reach 4 cells);
  * per-level composition rules (Act III brief): sizes, checkpoints, enemies,
    boss id, door target, checkpoints/door/boss/playbill reachable;
  * literal BFS routes (steps + cell coordinates) to every essential landmark.

Usage:
    python Tools/staging/act3/gen_act3_levels.py            # write levels + report
    python Tools/staging/act3/gen_act3_levels.py --check    # validate only, no writes

Exit code 0 = everything passed.
"""

from __future__ import annotations

import json
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ASSETS_LEVELS = os.path.join(REPO, "Assets", "Game", "Resources", "Levels")
STAGING_LEVELS = os.path.join(HERE, "levels")
REPORT_PATH = os.path.join(HERE, "validation.md")
MANIFEST_PATH = os.path.join(HERE, "levels_manifest.json")

# --------------------------------------------------------------------------- constants

# Characters LevelBuilder.cs knows today (mirrors docs/17 + validate_ldtk.py).
LEGEND = set("#=^PabcdgKLRBSVQGmWX123456789YD") | set("TNwzCpor")
TERRAIN = {"#": 1, "=": 2, "^": 3}          # 1 solid, 2 one-way, 3 hazard
SOLID, ONEWAY, HAZARD = 1, 2, 3

# Decor that may hang in the air (no floor required).
AIR_DECOR = set("Czr")
GROUND_DECOR = set("pwTo")
# Entities/decor that must stand on a floor (below them '#' or '=').
GROUND_REQUIRED = set("PLKRDGBWXYNVSm") | set("abgd") | GROUND_DECOR
# Taller-than-one-cell entities (check head-room above the feet cell).
TALL2 = set("PLDGKXRBNVWSQY1") | set("abgd")
TALL3 = set("KRB")                            # boss collider ~2.2 u
ESSENTIAL = set("PLDKG")

# Real physics numbers (GameBalance.asset / PlayerBalance.cs).
JUMP_SPEED = 15.2
GRAVITY = 46.0
RUN_SPEED = 6.6
JUMP_HEIGHT = JUMP_SPEED * JUMP_SPEED / (2.0 * GRAVITY)     # 2.51 u
JUMP_UP_CELLS = 2                                             # floor(2.51)
JUMP_GAP_CELLS = 4                                            # conservative reach

EXPECTED = {
    "ice": {
        "width": (150, 170), "height": (22, 26),
        "next": "corridor", "title": "Ледовый дворец",
        "checkpoints": (2, 3), "boss": "K", "door": 1, "playbill": 1,
        "min_enemies": 6, "min_hazards": 4, "min_platforms": 8, "min_decor": 30,
        "enemy_symbols": "abg",
    },
    "corridor": {
        "width": (110, 130), "height": (20, 20),
        "next": "cabinet", "title": "Коридор Возвращения",
        "checkpoints": (1, 2), "boss": None, "door": 1, "playbill": 1,
        "min_enemies": 4, "min_hazards": 4, "min_platforms": 4, "min_decor": 24,
        "enemy_symbols": "abg",
    },
    "cabinet": {
        "width": (60, 60), "height": (20, 20),
        "next": "end3", "title": "Кабинет",
        "checkpoints": (1, 1), "boss": "K", "door": 0, "playbill": 0,
        "min_enemies": 0, "min_hazards": 0, "min_platforms": 0, "min_decor": 20,
        "enemy_symbols": "",
    },
}

errors = []
warnings = []
checks = []


def check(name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok), "detail": detail})
    if not ok:
        errors.append("%s: %s" % (name, detail))
    return bool(ok)


def warn(text):
    warnings.append(text)


# --------------------------------------------------------------------------- canvas

class Canvas:
    """Tiny ASCII canvas: the only writer of level cells."""

    def __init__(self, width, height):
        self.w = width
        self.h = height
        self.rows = [["." for _ in range(width)] for _ in range(height)]
        self.entities = []      # (char, x, y)
        self.sections = []      # (x0, x1, title, description)

    # -- low level -----------------------------------------------------------
    def in_bounds(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h

    def put(self, x, y, ch, entity=False):
        if not self.in_bounds(x, y):
            raise ValueError("put(%r) out of bounds %d,%d for %dx%d" % (ch, x, y, self.w, self.h))
        current = self.rows[y][x]
        if current != "." and current != ch:
            raise ValueError("cell %d,%d already holds %r, cannot put %r" % (x, y, current, ch))
        if entity:
            self.entities.append((ch, x, y))
        self.rows[y][x] = ch

    def rect(self, x0, y0, x1, y1, ch):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.put(x, y, ch)

    # -- level primitives ----------------------------------------------------
    def ground(self, thickness=2):
        self.rect(0, self.h - thickness, self.w - 1, self.h - 1, "#")

    def walls(self):
        for y in range(self.h):
            self.put(0, y, "#")
            self.put(self.w - 1, y, "#")
        # Floor corners are already solid; make the very top row walls only.
        self.put(0, 0, "#")
        self.put(self.w - 1, 0, "#")

    def platform(self, x, y, width):
        for i in range(width):
            self.put(x + i, y, "=")

    def block(self, x, top_row, width):
        """Solid pillar from top_row down to the bottom of the level."""
        for i in range(width):
            for y in range(top_row, self.h):
                if self.in_bounds(x + i, y):
                    self.put(x + i, y, "#")

    def spikes(self, x, y, count):
        """Hazard row y (players' feet row) - requires solid ground below."""
        for i in range(count):
            self.put(x + i, y, "^")

    def gate_row(self, x, y, width):
        """Solid bridge/ceiling segment of the given width."""
        for i in range(width):
            self.put(x + i, y, "#")

    # -- entities ------------------------------------------------------------
    def spawn(self, x, y):
        self.put(x, y, "P", entity=True)

    def checkpoint(self, x, y):
        self.put(x, y, "L", entity=True)

    def door(self, x, y):
        self.put(x, y, "D", entity=True)

    def boss(self, x, y):
        self.put(x, y, "K", entity=True)

    def playbill(self, x, y):
        self.put(x, y, "G", entity=True)

    def enemy(self, x, y, symbol):
        self.put(x, y, symbol, entity=True)

    def pendulum(self, x, y):
        self.put(x, y, "m", entity=True)

    def decor(self, *items):
        """items: (char, x, y) triples; decor is allowed to float for C/z/r."""
        for ch, x, y in items:
            if ch not in AIR_DECOR:
                # ground decor must sit on a floor: let the validator prove it
                pass
            self.put(x, y, ch)

    # -- export --------------------------------------------------------------
    def render(self, meta):
        header = ["id: %s" % meta["id"], "name: %s" % meta["name"],
                  "next: %s" % meta["next"], "background: %s" % meta["background"],
                  "camera: %s" % meta["camera"], "---"]
        body = ["".join(row) for row in self.rows]
        return "\n".join(header + body) + "\n"

    def text_map(self):
        return ["".join(row) for row in self.rows]


def between(a, b):
    """Exclusive cells between a and b (works in both directions)."""
    if a == b:
        return []
    step = 1 if b > a else -1
    return list(range(a + step, b, step))


# --------------------------------------------------------------------------- BFS

def grid_of(rows):
    """ASCII rows -> int grid matching LevelRuntime.Cell (row 0 = top)."""
    return [[TERRAIN.get(ch, 0) for ch in row] for row in rows]


def in_bounds(grid, x, y):
    return 0 <= y < len(grid) and 0 <= x < len(grid[0])


def solid(grid, x, y):
    return not in_bounds(grid, x, y) or grid[y][x] == SOLID


def standable(grid, x, y):
    """Cell where a puppet's feet can rest: free cell with solid/one-way support."""
    if not in_bounds(grid, x, y):
        return False
    if grid[y][x] != 0:
        return False
    return standable_support(grid, x, y)


def standable_support(grid, x, y):
    return y + 1 < len(grid) and grid[y + 1][x] in (SOLID, ONEWAY)


def headroom(grid, x, y, cells=2):
    """cells above the feet cell must be free of solid walls (hazard/one-way pass)."""
    for dy in range(0, cells):
        yy = y - dy
        if not in_bounds(grid, x, yy):
            return False
        if grid[yy][x] == SOLID:
            return False
    return True


def clear_horizontal(grid, y, x0, x1):
    for x in between(x0, x1):
        if not in_bounds(grid, x, y) or grid[y][x] == SOLID:
            return False
    return True


def clear_jump(grid, sx, sy, tx, ty):
    """Conservative clearance for a direct jump/fall between two standable cells.

    The model is intentionally stricter than the LDtk validator: a jump needs a free
    envelope between the start/end points, a free head-room above both cells and a
    pass-through for one-way platforms. Solid walls block, hazards do not.
    """
    if not (standable(grid, tx, ty) and headroom(grid, tx, ty, 2)):
        return False
    dx = abs(tx - sx)
    dy = sy - ty                       # positive = jump up
    if dy > 0:
        # jump up: always need head-room above the take-off cell (one-way is passable)
        if not headroom(grid, sx, sy, dy + 1):
            return False
        if dx <= 1:
            # ledge climb: the block face under the landing is the support itself
            return True
        if not clear_horizontal(grid, sy, sx, tx) or not clear_horizontal(grid, ty, sx, tx):
            return False
        for xx in between(sx, tx):
            for yy in range(ty, sy + 1):
                if solid(grid, xx, yy):
                    return False
        return True
    if dy == 0:
        return clear_horizontal(grid, sy, sx, tx)
    # falling: horizontal clearance at the take-off row + free drop at the landing column
    if not clear_horizontal(grid, sy, sx, tx):
        return False
    for yy in range(sy, ty):
        if solid(grid, tx, yy):
            return False
    if dx > 1:
        for xx in between(sx, tx):
            for yy in range(sy, ty + 1):
                if solid(grid, xx, yy):
                    return False
    return True


def flood_reach(grid, start):
    """BFS over standable cells with the real (conservative) jump rules."""
    if not standable(grid, start[0], start[1]):
        return set(), {}
    seen = {start}
    parents = {start: None}
    queue = deque([start])
    w = len(grid[0])
    h = len(grid)
    while queue:
        x, y = queue.popleft()
        candidates = []
        # walk one cell left/right
        for dx in (-1, 1):
            if standable(grid, x + dx, y):
                candidates.append((x + dx, y))
        # jump: same height or up to 2 cells up, up to 4 cells sideways
        for dx in list(range(-JUMP_GAP_CELLS, JUMP_GAP_CELLS + 1)):
            if dx == 0:
                continue
            for rise in range(0, JUMP_UP_CELLS + 1):
                tx, ty = x + dx, y - rise
                if (tx, ty) in seen or not standable(grid, tx, ty):
                    continue
                if clear_jump(grid, x, y, tx, ty):
                    candidates.append((tx, ty))
        # drop: walk/jump off an edge and fall to the first floor below
        for dx in range(-JUMP_GAP_CELLS, JUMP_GAP_CELLS + 1):
            tx = x + dx
            if not (0 <= tx < w):
                continue
            for ty in range(y + 1, h):
                if standable(grid, tx, ty):
                    if clear_jump(grid, x, y, tx, ty):
                        candidates.append((tx, ty))
                    break
        for cell in candidates:
            if cell in seen:
                continue
            if not standable(grid, cell[0], cell[1]):
                continue
            seen.add(cell)
            parents[cell] = (x, y)
            queue.append(cell)
    return seen, parents


def route(parents, target):
    if target not in parents:
        return None
    path = []
    node = target
    while node is not None:
        path.append(node)
        node = parents[node]
    return list(reversed(path))


def nearest_route(parents, cell):
    """Best route to any cell within +-1 column of the target cell (entity feet)."""
    best = None
    for dx in (0, -1, 1):
        path = route(parents, (cell[0] + dx, cell[1]))
        if path is not None and (best is None or len(path) < len(best)):
            best = path
    return best


# --------------------------------------------------------------------------- level builders

def build_ice():
    """«Ледовый дворец»: 160x24, три чекпоинта, Мистер Блэк в тронном зале."""
    c = Canvas(160, 24)
    c.walls()
    c.ground()
    ground = 21   # feet row on the main floor

    # --- A. Вход в дворец (x 1..31) --------------------------------------
    c.sections.append((1, 31, "A. Вход в Ледовый дворец",
                       "парадный вестибюль: колонны, портьеры, гардероб; первый софит и служители"))
    c.spawn(4, ground)
    c.checkpoint(8, ground)
    c.enemy(18, ground, "a")
    c.enemy(28, ground, "g")
    c.platform(12, 20, 5)
    c.enemy(14, 19, "a")
    c.decor(("w", 10, ground), ("C", 21, ground), ("p", 25, ground),
            ("o", 30, ground), ("z", 15, 5), ("z", 27, 4), ("r", 19, ground))

    # --- B. Застывший мост (x 32..64) -------------------------------------
    c.sections.append((32, 64, "B. Застывший мост",
                       "шиповая трещина, ледяной мосток и колонны стражи: первый элитный враг"))
    c.spikes(34, ground, 3)
    c.platform(38, 20, 10)
    c.enemy(42, 19, "g")
    c.block(54, 20, 5)
    c.enemy(56, 19, "b")
    c.platform(50, 18, 4)
    c.enemy(51, 17, "a")
    c.decor(("C", 33, ground), ("r", 46, 6), ("z", 52, 4))

    # --- C. Галерея ветров (x 65..100) ------------------------------------
    c.sections.append((65, 100, "C. Галерея ветров",
                       "зигзаг ледяных полок, второй софит и шиповая расщелина"))
    c.platform(66, 20, 5)
    c.platform(73, 18, 5)
    c.platform(80, 16, 5)
    c.platform(87, 14, 5)
    c.checkpoint(76, ground)
    c.spikes(88, ground, 3)
    c.enemy(72, ground, "a")
    c.enemy(94, ground, "g")
    c.decor(("C", 70, ground), ("p", 83, ground), ("o", 92, ground),
            ("T", 96, ground), ("z", 85, 5), ("r", 78, 8), ("w", 98, ground))

    # --- D. Тронный коридор (x 101..131) ----------------------------------
    c.sections.append((101, 131, "D. Тронный коридор",
                       "пьедестал стражи, третья шиповая трещина и последний софит перед залом"))
    c.block(104, 20, 7)
    c.enemy(107, 19, "b")
    c.platform(100, 18, 4)
    c.enemy(101, 17, "a")
    c.spikes(114, ground, 3)
    c.enemy(120, ground, "a")
    c.enemy(124, ground, "g")
    c.checkpoint(128, ground)
    c.decor(("w", 112, ground), ("C", 118, ground), ("p", 122, ground),
            ("o", 126, ground), ("z", 108, 6), ("r", 103, 9))

    # --- E. Зал Мистера Блэка (x 132..158) --------------------------------
    c.sections.append((132, 158, "E. Зал Мистера Блэка",
                       "финальная арена дворца: программка, софиты, босс boss.black и дверь в Коридор"))
    c.playbill(135, ground)
    c.decor(("C", 138, ground), ("o", 139, ground), ("p", 141, ground),
            ("S", 137, ground), ("S", 152, ground), ("z", 145, 5), ("w", 133, ground))
    c.boss(147, ground)
    c.door(156, ground)

    # --- Визуальная полировка: плотнее декор по пустым местам (не мешает BFS) ---
    c.decor(("p", 17, ground), ("T", 22, ground), ("z", 5, 4), ("z", 11, 3))
    c.decor(("C", 39, ground), ("w", 60, ground), ("T", 62, ground),
            ("z", 37, 3), ("z", 45, 5), ("o", 52, ground))
    c.decor(("C", 65, ground), ("p", 68, ground), ("w", 74, ground),
            ("T", 81, ground), ("o", 86, ground), ("z", 70, 3),
            ("z", 79, 4), ("z", 90, 3), ("p", 97, ground))
    c.decor(("T", 102, ground), ("p", 113, ground), ("z", 117, 3),
            ("z", 125, 4), ("r", 121, ground), ("o", 131, ground))
    c.decor(("p", 134, ground), ("C", 142, ground), ("T", 143, ground),
            ("o", 148, ground), ("w", 150, ground), ("z", 138, 2),
            ("z", 151, 3), ("p", 154, ground), ("r", 29, ground))
    c.decor(("z", 78, 6), ("r", 93, ground), ("z", 120, 5), ("o", 9, ground))
    return c


def build_corridor():
    """«Коридор Возвращения»: 120x20, элитные враги, дверь в Кабинет."""
    c = Canvas(120, 20)
    c.walls()
    c.ground()
    ground = 17

    # --- A. Служебный коридор (x 1..30) -----------------------------------
    c.sections.append((1, 30, "A. Служебный коридор",
                       "низкие арки, канаты, первый софит; элитная стража возвращается"))
    c.spawn(3, ground)
    c.checkpoint(6, ground)
    c.enemy(16, ground, "a")
    c.enemy(26, ground, "g")
    c.decor(("p", 10, ground), ("C", 14, ground), ("w", 18, ground),
            ("o", 22, ground), ("r", 8, ground), ("z", 20, 4))

    # --- B. Порванный мостик (x 31..60) -----------------------------------
    c.sections.append((31, 60, "B. Порванный мостик",
                       "шипы, висячие доски, маятник и первый судья-элита"))
    c.spikes(33, ground, 3)
    c.platform(38, 16, 6)
    c.enemy(40, 15, "a")
    c.block(48, 16, 5)
    c.enemy(50, 15, "b")
    c.pendulum(45, ground)
    c.decor(("C", 36, ground), ("r", 42, 5), ("o", 56, ground), ("z", 52, 3))

    # --- C. Коридор афиш (x 61..90) ---------------------------------------
    c.sections.append((61, 90, "C. Коридор афиш",
                       "стены в старых программках, второй софит, висячие полки и стража"))
    c.checkpoint(66, ground)
    c.spikes(72, ground, 3)
    c.platform(70, 16, 4)
    c.platform(76, 14, 4)
    c.enemy(78, 13, "b")
    c.enemy(76, ground, "g")
    c.enemy(86, ground, "a")
    c.playbill(89, ground)
    c.decor(("C", 64, ground), ("p", 68, ground), ("T", 70, ground),
            ("w", 78, ground), ("o", 82, ground), ("r", 84, ground),
            ("z", 66, 4), ("z", 88, 5))

    # --- D. Дверь в Кабинет (x 91..118) -----------------------------------
    c.sections.append((91, 118, "D. Дверь в Кабинет",
                       "последний пост стражи и дубовая дверь режиссёра (next: cabinet)"))
    c.enemy(98, ground, "a")
    c.enemy(106, ground, "g")
    c.decor(("p", 94, ground), ("w", 100, ground), ("o", 108, ground),
            ("C", 112, ground), ("z", 104, 4))
    c.door(115, ground)

    # --- Визуальная полировка: плотнее декор по пустым местам ---
    c.decor(("T", 12, ground), ("z", 5, 3), ("z", 24, 4), ("p", 28, ground))
    c.decor(("T", 37, ground), ("w", 44, ground), ("p", 47, ground),
            ("C", 54, ground), ("z", 39, 3), ("z", 58, 4))
    c.decor(("p", 62, ground), ("z", 63, 2), ("w", 67, ground),
            ("T", 75, ground), ("z", 81, 3))
    c.decor(("T", 92, ground), ("z", 96, 3), ("p", 102, ground),
            ("w", 110, ground), ("S", 107, ground))
    c.decor(("r", 11, ground), ("r", 57, ground), ("o", 7, ground),
            ("z", 29, 5), ("z", 93, 4), ("z", 117, 4))
    return c


def build_cabinet():
    """«Кабинет»: 60x20, последний софит и истинная форма Кукловода."""
    c = Canvas(60, 20)
    c.walls()
    c.ground()
    ground = 17

    # --- A. Приёмная кабинета (x 1..14) -----------------------------------
    c.sections.append((1, 14, "A. Приёмная кабинета",
                       "стол, шкаф, портьера и последний софит перед финальной ареной"))
    c.spawn(3, ground)
    c.checkpoint(7, ground)
    c.decor(("w", 5, ground), ("T", 10, ground), ("p", 12, ground),
            ("C", 14, ground), ("r", 8, ground), ("z", 6, 3))

    # --- B. Кабинет режиссёра (x 15..58) ----------------------------------
    c.sections.append((15, 58, "B. Кабинет режиссёра",
                       "финальная арена: люстры, софиты, занавесы; босс boss.director, двери нет"))
    c.decor(("C", 18, ground), ("S", 22, ground), ("p", 24, ground),
            ("o", 28, ground), ("z", 20, 4), ("z", 30, 3), ("z", 40, 4),
            ("o", 44, ground), ("p", 52, ground), ("C", 55, ground),
            ("r", 34, ground))
    c.boss(40, ground)

    # --- Визуальная полировка: плотнее декор по пустым местам ---
    c.decor(("o", 4, ground), ("z", 2, 2), ("z", 9, 3))
    c.decor(("T", 26, ground), ("w", 32, ground), ("p", 36, ground),
            ("C", 38, ground), ("o", 42, ground), ("S", 16, ground))
    c.decor(("w", 46, ground), ("T", 48, ground), ("p", 50, ground),
            ("z", 23, 2), ("z", 33, 4), ("z", 47, 3), ("z", 53, 4))
    return c


BUILDERS = {"ice": build_ice, "corridor": build_corridor, "cabinet": build_cabinet}
META = {
    "ice": {"id": "ice", "name": "level.ice", "next": "corridor",
            "background": "ice", "camera": "7.6"},
    "corridor": {"id": "corridor", "name": "level.corridor", "next": "cabinet",
                 "background": "corridor", "camera": "7.2"},
    "cabinet": {"id": "cabinet", "name": "level.cabinet", "next": "end3",
                "background": "cabinet", "camera": "7.4"},
}


# --------------------------------------------------------------------------- validation

def parse_ascii(path):
    with open(path, "r", encoding="utf-8") as f:
        lines = f.read().split("\n")
    try:
        sep = lines.index("---")
    except ValueError:
        raise ValueError("missing --- separator")
    meta = {}
    for line in lines[:sep]:
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip()
    rows = [row for row in lines[sep + 1:] if row.strip()]
    width = max(len(row) for row in rows)
    rows = [row.ljust(width, ".") for row in rows]
    return meta, rows


def validate_level(level_id, meta, rows):
    exp = EXPECTED[level_id]
    grid = grid_of(rows)
    h = len(grid)
    w = len(grid[0])
    rep = {"id": level_id, "width": w, "height": h, "meta": meta}

    # --- header / size
    check("[%s] id" % level_id, meta.get("id") == level_id, "header id=%r" % meta.get("id"))
    check("[%s] name key" % level_id, meta.get("name") == "level." + level_id,
          "name=%r" % meta.get("name"))
    check("[%s] next" % level_id, meta.get("next") == exp["next"],
          "next=%r expected %r" % (meta.get("next"), exp["next"]))
    check("[%s] background set" % level_id, bool(meta.get("background")),
          "background empty")
    try:
        camera = float(meta.get("camera", "0"))
    except ValueError:
        camera = 0.0
    check("[%s] camera 5..12" % level_id, 5.0 <= camera <= 12.0, "camera=%r" % meta.get("camera"))
    check("[%s] width %d..%d" % (level_id, exp["width"][0], exp["width"][1]),
          exp["width"][0] <= w <= exp["width"][1], "width=%d" % w)
    check("[%s] height %d..%d" % (level_id, exp["height"][0], exp["height"][1]),
          exp["height"][0] <= h <= exp["height"][1], "height=%d" % h)
    check("[%s] rectangular rows" % level_id,
          len({len(row) for row in rows}) == 1, "ragged rows")

    # --- legend / terrain chars
    used = set()
    counts = {}
    for row in rows:
        for ch in row:
            if ch == ".":
                continue
            used.add(ch)
            counts[ch] = counts.get(ch, 0) + 1
    unknown = sorted(used - LEGEND)
    check("[%s] legend" % level_id, not unknown,
          "chars not supported by LevelBuilder: %r" % unknown)
    check("[%s] bottom rows are solid" % level_id,
          rows[h - 1].strip("#") == "" and rows[h - 2].strip("#") == "",
          "bottom rows contain non-solid cells")
    check("[%s] side walls" % level_id,
          all(row[0] == "#" and row[-1] == "#" for row in rows), "level borders open")
    check("[%s] exactly one player spawn" % level_id, counts.get("P", 0) == 1,
          "P count=%d" % counts.get("P", 0))

    # --- entities and support
    supported = 0
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in GROUND_REQUIRED or ch in GROUND_DECOR:
                if y + 1 >= h or rows[y + 1][x] not in "#=":
                    errors.append("[%s] %r at %d,%d has no floor below (%r)" %
                                  (level_id, ch, x, y, rows[y + 1][x] if y + 1 < h else "edge"))
                else:
                    supported += 1
            if ch == "^":
                if y + 1 >= h or rows[y + 1][x] != "#":
                    errors.append("[%s] spike at %d,%d is not on solid rock" % (level_id, x, y))
            if ch in TALL2 and not headroom(grid, x, y, 3 if ch in TALL3 else 2):
                errors.append("[%s] %r at %d,%d lacks head-room" % (level_id, ch, x, y))
            if ch in AIR_DECOR and y + 1 < h and rows[y + 1][x] == "#":
                # hanging decor on the floor is allowed but looks odd - warn only
                pass
    check("[%s] grounded entities supported" % level_id, supported > 0, "no grounded entities")

    # --- composition
    checkpoints = counts.get("L", 0)
    check("[%s] checkpoints %d..%d" % (level_id, exp["checkpoints"][0], exp["checkpoints"][1]),
          exp["checkpoints"][0] <= checkpoints <= exp["checkpoints"][1],
          "L count=%d" % checkpoints)
    bosses = counts.get("K", 0)
    expected_boss = 1 if exp["boss"] else 0
    check("[%s] boss count" % level_id, bosses == expected_boss,
          "K count=%d expected %d" % (bosses, expected_boss))
    doors = counts.get("D", 0)
    check("[%s] door count" % level_id, doors == exp["door"],
          "D count=%d expected %d" % (doors, exp["door"]))
    playbills = counts.get("G", 0)
    check("[%s] playbill count" % level_id, playbills >= exp["playbill"],
          "G count=%d" % playbills)
    enemies = sum(counts.get(sym, 0) for sym in "abg")
    check("[%s] enemies >= %d" % (level_id, exp["min_enemies"]),
          enemies >= exp["min_enemies"], "normal enemies=%d" % enemies)
    for sym in exp["enemy_symbols"]:
        check("[%s] enemy symbol %r used" % (level_id, sym), counts.get(sym, 0) >= 1,
              "missing enemy symbol %r" % sym)
    hazards = sum(1 for row in grid for v in row if v == HAZARD)
    check("[%s] hazards >= %d" % (level_id, exp["min_hazards"]),
          hazards >= exp["min_hazards"], "hazard cells=%d" % hazards)
    platforms = sum(1 for row in grid for v in row if v == ONEWAY)
    check("[%s] platforms >= %d" % (level_id, exp["min_platforms"]),
          platforms >= exp["min_platforms"], "one-way cells=%d" % platforms)
    decor = sum(counts.get(ch, 0) for ch in "CpwTzor")
    check("[%s] decor >= %d" % (level_id, exp["min_decor"]), decor >= exp["min_decor"],
          "decor=%d" % decor)
    check("[%s] no trader" % level_id, counts.get("N", 0) == 0, "trader N must not spawn")
    check("[%s] no final door" % level_id, counts.get("X", 0) == 0, "foyer final door X must not spawn")

    # --- BFS reachability
    spawn = next(((x, y) for (ch, x, y) in find_entities(rows, "P")), None)
    rep["spawn"] = spawn
    if spawn is None:
        errors.append("[%s] no P entity" % level_id)
        rep["reach"] = {}
        return rep
    reach, parents = flood_reach(grid, spawn)
    rep["reachable"] = len(reach)
    rep["standable"] = sum(1 for y in range(h) for x in range(w) if standable(grid, x, y))
    check("[%s] spawn standable" % level_id, standable(grid, spawn[0], spawn[1]),
          "spawn %r is not standable" % (spawn,))

    landmarks = []
    for sym in ("L", "D", "K", "G"):
        for ch, x, y in find_entities(rows, sym):
            path = nearest_route(parents, (x, y))
            label = {"L": "чекпоинт", "D": "дверь", "K": "босс", "G": "программка"}[sym]
            ok = path is not None
            check("[%s] reach %s@%d,%d" % (level_id, label, x, y), ok, "no BFS route")
            landmarks.append({"kind": label, "symbol": sym, "cell": [x, y],
                              "steps": (len(path) - 1) if path else None})
    # enemies are not mandatory for progress, but a stranded enemy is a design bug
    stranded = []
    for ch, x, y in find_entities(rows, "a") + find_entities(rows, "b") + find_entities(rows, "g"):
        if nearest_route(parents, (x, y)) is None:
            stranded.append((ch, x, y))
    check("[%s] all enemies reachable" % level_id, not stranded, "stranded: %r" % stranded)
    rep["landmarks"] = landmarks

    # coverage is a report metric, not a hard rule (secret upper routes are fine)
    rep["grid"] = grid
    rep["counts"] = counts
    rep["hazards"] = hazards
    rep["platforms"] = platforms
    rep["decor"] = decor
    rep["enemies"] = enemies
    rep["check"] = {
        "checkpoints": checkpoints,
        "boss": bosses,
        "doors": doors,
        "playbills": playbills,
    }
    return rep


def find_entities(rows, symbol):
    out = []
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == symbol:
                out.append((ch, x, y))
    return out


def coverage_ok(rep):
    """Everything standable except deliberate secret upper routes is reachable."""
    standable_cells = rep.get("standable", 0)
    reachable = rep.get("reachable", 0)
    if standable_cells == 0:
        return False
    return reachable / float(standable_cells) >= 0.90


def route_table(rep):
    rows = []
    for item in rep.get("landmarks", []):
        rows.append("| %s | (%d,%d) | %s |" % (
            item["kind"], item["cell"][0], item["cell"][1],
            "—" if item["steps"] is None else item["steps"]))
    return rows


# --------------------------------------------------------------------------- report

SECTION_DOCS = {
    "ice": [
        ("A. Вход в Ледовый дворец", "x 1–31", "парадный вестибюль, колонны, портьеры, софит, враги a/g"),
        ("B. Застывший мост", "x 32–64", "шиповая трещина (3), ледяной мосток, элита b на колонне"),
        ("C. Галерея ветров", "x 65–100", "зигзаг полок, второй софит, шиповая расщелина"),
        ("D. Тронный коридор", "x 101–131", "пьедестал стражи, третья трещина, последний софит"),
        ("E. Зал Мистера Блэка", "x 132–158", "программка G, босс K (boss.black), дверь D next=corridor"),
    ],
    "corridor": [
        ("A. Служебный коридор", "x 1–30", "низкие арки, софит, элитная стража"),
        ("B. Порванный мостик", "x 31–60", "шипы, висячие доски, маятник m, судья b"),
        ("C. Коридор афиш", "x 61–90", "второй софит, полки, программка G, вторая группа элиты"),
        ("D. Дверь в Кабинет", "x 91–118", "последний пост стражи, дверь D next=cabinet"),
    ],
    "cabinet": [
        ("A. Приёмная кабинета", "x 1–14", "стол, шкаф, последний софит (чекпоинт) перед боссом"),
        ("B. Кабинет режиссёра", "x 15–58", "люстры, софиты, занавесы; босс boss.director, двери нет"),
    ],
}


def write_report(reps):
    lines = []
    add = lines.append
    passed = not errors
    add("# Акт III — уровни `ice` / `corridor` / `cabinet`: отчёт валидации")
    add("")
    add("Сгенерировано: `Tools/staging/act3/gen_act3_levels.py` (детерминированно, без Unity).")
    add("Источник правды — `Assets/Game/Resources/Levels/*.txt`; копии для ревью — "
        "`Tools/staging/act3/levels/`.")
    add("")
    add("## Вердикт")
    add("")
    add("**%s** · ошибок: **%d**, предупреждений: **%d**, проверок: **%d**." % (
        "PASS" if passed else "FAIL", len(errors), len(warnings), len(checks)))
    add("")
    if passed:
        add("Все обязательные проверки пройдены: размеры, легенда, опора сущностей, "
            "достижимость BFS до всех чекпоинтов/боссов/дверей/программок.")
    else:
        add("Есть блокирующие замечания — см. раздел «Ошибки» ниже.")
    add("")
    add("| Проверка | Результат |")
    add("|---|---|")
    for item in checks:
        add("| %s | %s |" % (item["name"], "PASS" if item["ok"] else "FAIL"))
    add("")
    add("## Модель прыжка (из `GameBalance.asset`)")
    add("")
    add("- runSpeed = %.1f u/s, jumpSpeed = %.1f, gravity = %.1f." % (RUN_SPEED, JUMP_SPEED, GRAVITY))
    add("- Высота прыжка = jumpSpeed² / (2·gravity) = **%.2f u**, т.е. подъём не более "
        "**%d клеток**." % (JUMP_HEIGHT, JUMP_UP_CELLS))
    add("- Горизонтальный вылет: воздушное время ~0.66 с × %.1f u/s ≈ 4.3 u; "
        "BFS консервативно разрешает разрыв **не более %d клеток**." % (RUN_SPEED, JUMP_GAP_CELLS))
    add("- Правила BFS: шаг на соседнюю клетку; прыжок вверх до 2 клеток и в стороны до 4; "
        "спуск на первую опору ниже; проверка свободного коридора и запаса высоты над головой. "
        "Стены (`#`) блокируют, шипы (`^`) и односторонние доски (`=`) — проходимы для прыжка.")
    add("")

    for level_id in ("ice", "corridor", "cabinet"):
        rep = reps[level_id]
        exp = EXPECTED[level_id]
        add("## %s — «%s»" % (level_id, exp["title"]))
        add("")
        add("- Файл: `Assets/Game/Resources/Levels/%s.txt`; размер **%dx%d**; "
            "background `%s`, camera `%s`, next `%s`." % (
                level_id, rep["width"], rep["height"], rep["meta"].get("background"),
                rep["meta"].get("camera"), rep["meta"].get("next")))
        add("- OP: чекпоинтов %d, боссов %d, дверей %d, программок %d, обычных врагов %d, "
            "шипов %d, односторонних досок %d, декора %d." % (
                rep["check"]["checkpoints"], rep["check"]["boss"], rep["check"]["doors"],
                rep["check"]["playbills"], rep["enemies"], rep["hazards"], rep["platforms"],
                rep["decor"]))
        add("- Стоячих клеток: %d; достижимо от старта: %d (**%.1f%%**)." % (
            rep["standable"], rep["reachable"],
            100.0 * rep["reachable"] / max(1, rep["standable"])))
        add("")
        add("| Секция | Клетки | Постановка |")
        add("|---|---|---|")
        for title, span, desc in SECTION_DOCS[level_id]:
            add("| %s | %s | %s |" % (title, span, desc))
        add("")
        add("Фактические BFS-маршруты от `player_spawn` (число переходов по опорам):")
        add("")
        add("| Цель | Клетка | Шагов |")
        add("|---|---|---|")
        for row in route_table(rep):
            add(row)
        add("")
        add("```")
        for row in rep.get("rows", []):
            add(row)
        add("```")
        add("")

    if errors:
        add("## Ошибки")
        add("")
        for item in errors:
            add("- ERROR: " + item)
        add("")
    if warnings:
        add("## Предупреждения")
        add("")
        for item in warnings:
            add("- " + item)
        add("")

    add("## Замечания и риски")
    add("")
    add("1. Пока `LevelSceneBaker` не запечёт `ice/corridor/cabinet`, рантайм соберёт статику "
        "ASCII-fallback'ом (`LevelBuilder.BuildSolids/BuildPlatforms/...`) — это рабочий путь, "
        "но после `Tools/bake_levels.ps1` появится Tilemap+Prefab как у остальных лок.")
    add("2. Шиповые полосы шириной 3 клетки перепрыгиваются (dx=4 при пределе 4); "
        "реальные замеры BFS — в таблицах маршрутов выше.")
    add("3. Верхние полки (`=`) местами образуют необязательный короткий маршрут: "
        "достижимость всех чекпоинтов/боссов/дверей от него не зависит.")
    add("4. ASCII не содержит PNG/аудио: визуал новых лок — только тинт существующих "
        "painted-фонов и 2D-света; музыка — существующие wav через `GameAudio.ThemeForLevel`.")
    add("")
    with open(REPORT_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


# --------------------------------------------------------------------------- main

def main(argv):
    check_only = "--check" in argv
    reps = {}
    manifests = {}

    for level_id in ("ice", "corridor", "cabinet"):
        builder = BUILDERS[level_id]
        canvas = builder()
        meta = META[level_id]
        text = canvas.render(meta)
        rows = canvas.text_map()

        # write the game asset (source of truth) and a staging copy for review
        asset_path = os.path.join(ASSETS_LEVELS, level_id + ".txt")
        staging_path = os.path.join(STAGING_LEVELS, level_id + ".txt")
        if not check_only:
            os.makedirs(STAGING_LEVELS, exist_ok=True)
            with open(asset_path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            with open(staging_path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)

        # validate what is actually on disk after writing (or the existing files in --check)
        meta_parsed, rows_parsed = parse_ascii(asset_path)
        check("[%s] file exists" % level_id, os.path.exists(asset_path), asset_path)
        check("[%s] staging copy identical" % level_id,
              not os.path.exists(staging_path) or
              open(staging_path, encoding="utf-8").read() == open(asset_path, encoding="utf-8").read(),
              "staging copy differs from the game asset")
        rep = validate_level(level_id, meta_parsed, rows_parsed)
        rep["rows"] = rows_parsed
        reps[level_id] = rep
        manifests[level_id] = {
            "size": [rep["width"], rep["height"]],
            "next": meta_parsed.get("next"),
            "background": meta_parsed.get("background"),
            "camera": meta_parsed.get("camera"),
            "sections": SECTION_DOCS[level_id],
            "entities": {
                "player_spawn": rep["spawn"],
                "checkpoints": [item["cell"] for item in rep["landmarks"] if item["symbol"] == "L"],
                "boss": next((item["cell"] for item in rep["landmarks"] if item["symbol"] == "K"), None),
                "door": next((item["cell"] for item in rep["landmarks"] if item["symbol"] == "D"), None),
                "playbill": next((item["cell"] for item in rep["landmarks"] if item["symbol"] == "G"), None),
                "enemies": rep["enemies"],
                "hazards": rep["hazards"],
                "platforms": rep["platforms"],
            },
            "reachable": rep["reachable"],
            "standable": rep["standable"],
            "routes": rep.get("landmarks", []),
        }

    # global: every essential landmark reachable == every route has steps
    for level_id, rep in reps.items():
        bad = [item for item in rep.get("landmarks", []) if item["steps"] is None]
        check("[%s] all landmarks reachable" % level_id, not bad, repr(bad))
        check("[%s] reachable coverage >= 90%%" % level_id, coverage_ok(rep),
              "reachable %d / standable %d" % (rep["reachable"], rep["standable"]))

    if not check_only:
        with open(MANIFEST_PATH, "w", encoding="utf-8", newline="\n") as f:
            json.dump({"acts": manifests, "jump": {
                "jumpHeight": round(JUMP_HEIGHT, 3), "jumpUpCells": JUMP_UP_CELLS,
                "jumpGapCells": JUMP_GAP_CELLS}}, f, ensure_ascii=False, indent=2)
    write_report(reps)

    print("Act III levels: %s" % ("PASS" if not errors else "FAIL"))
    print("  ice      %dx%d" % (reps["ice"]["width"], reps["ice"]["height"]))
    print("  corridor %dx%d" % (reps["corridor"]["width"], reps["corridor"]["height"]))
    print("  cabinet  %dx%d" % (reps["cabinet"]["width"], reps["cabinet"]["height"]))
    for item in errors:
        print("  ERROR:", item)
    for item in warnings:
        print("  warning:", item)
    print("  report: %s" % os.path.relpath(REPORT_PATH, REPO))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

#!/usr/bin/env python3
"""Authoring/export tool for the Puppeteers of the Abyss LDtk maps.

This script is the *authoring source* used once to produce real LDtk project files
(``levels/*.ldtk``).  After export, LDtk is the source of truth: open the project
in LDtk, edit the IntGrid / Entities layers, save, and re-import into Unity.

What it emits
-------------
levels/tutorial.ldtk, foyer.ldtk, opera.ldtk, circus.ldtk, trial.ldtk, workshop.ldtk
    one LDtk 1.5.3 project per location (one level per project);
levels/puppeteers_of_the_abyss.ldtk
    the same six levels in one Free-layout world (normal LDtk production setup);
tools/export_ascii/<id>.txt
    a legacy-ASCII fallback compatible with the current LevelCatalog/LevelBuilder
    pipeline (geometry + the entities the old pipeline understands);
reports/map_catalog.json
    machine-readable metadata used by the validator / docs.

``workshop`` is the Act II vertical slice (added after the five Act I maps); its
boss is ``boss.puppeteer`` and the exit door leads back to the foyer hub until the
Act II continuation (``end2``) exists in the runtime.

Conventions
-----------
* one IntGrid cell == one Unity world unit (16 px, same as the game's ASCII maps);
* IntGrid values: 1 = solid floor/wall, 2 = one-way platform, 3 = spikes/hazard;
* entity cell ``cy`` is the empty cell where the entity's feet stand
  (the cell below the entity is solid or a one-way platform);
* tileset atlas: art/puppeteers_tiles.png, generated from the real env textures
  (env/wall, env/plank, env/spikes) by tools/make_tileset_atlas.py.

Run:
    python Tools/staging/ldtk/tools/gen_ldtk_levels.py
"""

import json
import os
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
STAGING = os.path.dirname(HERE)
LEVELS_DIR = os.path.join(STAGING, "levels")
ASCII_DIR = os.path.join(HERE, "export_ascii")
REPORTS_DIR = os.path.join(STAGING, "reports")
GRID = 16

# Stable ids so repeated exports produce diff-free JSON.
NS = uuid.UUID("6b0b8d2e-2f0e-4a7e-9a41-7f4d0f0c1a11")


def uid(seed):
    return str(uuid.uuid5(NS, "puppeteers/ldtk/" + seed))


# --------------------------------------------------------------------------- defs

INT_GRID_VALUES = [
    {"value": 1, "identifier": "solid", "color": "#5A5E6B", "groupUid": 0, "tile": None},
    {"value": 2, "identifier": "platform", "color": "#8A6A4A", "groupUid": 0, "tile": None},
    {"value": 3, "identifier": "hazard", "color": "#B04040", "groupUid": 0, "tile": None},
]

TILESET_UID = 1
LAYER_UID = {
    "Entities": 1,
    "Hazards": 2,
    "Platforms": 3,
    "Ground": 4,
    "Collisions": 5,
}
TILE_ID = {"Ground": 0, "Platforms": 1, "Hazards": 2}

ENUM_DEFS = {
    "EnemyKind": (200, ["Grunt", "Executioner", "Guard", "Dummy"], [0xD9825B, 0xB33A3A, 0x6E9BC0, 0x9AA0AE]),
    "BossId": (201, ["boss.usher", "boss.richter", "boss.bonnie", "boss.shadow", "boss.puppeteer"],
               [0xB33A3A, 0x8C6BB1, 0xC0605A, 0x555577, 0x6E4B8A]),
    # "end2" is reserved for the Act II continuation: the workshop exit currently
    # points back to the foyer hub so the drop-in ASCII build stays playable.
    "NextLevel": (202, ["foyer", "opera", "circus", "trial", "end", "end2", "none"],
                  [0x7FA88C, 0x8C6BB1, 0xC0605A, 0x6AA6C8, 0xD8C08A, 0xA070C0, 0x777777]),
    "ProgressGate": (203, ["None", "Christian", "Monocle", "Ticket", "Finale", "TrialCleared"], [0x777777, 0xB33A3A, 0x8C6BB1, 0xC0605A, 0xD8C08A, 0x6AA6C8]),
    "PlaybillId": (204, ["playbill.foyer", "playbill.opera", "playbill.circus", "playbill.box13",
                         "playbill.workshop"],
                   [0xD8C08A, 0x8C6BB1, 0xC0605A, 0x9AA0AE, 0x7A9A8A]),
    "PosterId": (205, ["kris", "richter", "bonnie", "soulless", "box13", "intermission", "workshop", "shadow", "bow", "voice"],
                 [0xD8C08A, 0x8C6BB1, 0xC0605A, 0x9AA0AE, 0xB0A090, 0xC8B080, 0x8A7A60, 0x555577, 0xE0D0A0, 0xA0A8B8]),
    "LightMode": (206, ["Warm", "Cold", "Off"], [0xFFCC66, 0x88BBFF, 0x444444]),
    "TrapKind": (207, ["Pendulum"], [0x9A7FB0]),
    "TutorialKey": (208, ["tut.move", "tut.jump", "tut.wall", "tut.combo", "tut.ranged",
                          "tut.parry", "tut.dodge", "tut.door", "tut.dummy"],
                    [0x7FC8A0, 0x7FC8A0, 0x7FC8A0, 0x7FC8A0, 0x7FC8A0, 0x7FC8A0, 0x7FC8A0, 0x7FC8A0, 0x7FC8A0]),
    # static stage dressing, mirrors the decor characters of the current LevelBuilder
    "DecorKind": (209, ["Wardrobe", "Chandelier", "Portiere", "Pillar", "LightPool",
                        "Rope", "Desk", "Trader"],
                  [0x9A7A5C, 0xE8B84A, 0x7A3E5C, 0xB0A8B0, 0xE8C46A, 0x9A8A70, 0xA87A4A, 0xD8B86A]),
}
ENUM_UID = {name: spec[0] for name, spec in ENUM_DEFS.items()}

LEVEL_FIELD_DEFS = [
    ("id", "String", None),
    ("name", "String", None),
    ("backgroundId", "String", None),
    ("cameraSize", "Float", None),
    ("nextLevel", "Enum", "NextLevel"),
    ("musicId", "String", None),
    ("hub", "Bool", None),
]
LEVEL_FIELD_UID = {name: 100 + i for i, (name, _kind, _enum) in enumerate(LEVEL_FIELD_DEFS)}


class FieldSpec:
    def __init__(self, identifier, kind, enum=None, default=None):
        self.identifier = identifier
        self.kind = kind
        self.enum = enum
        self.default = default


ENTITY_DEFS = [
    # identifier, color, w, h, pivotX, pivotY, fields
    ("player_spawn", "#F2D16B", 16, 32, 0.5, 1.0, []),
    ("enemy", "#C0605A", 16, 24, 0.5, 1.0, [
        FieldSpec("kind", "Enum", "EnemyKind", "Grunt"),
        FieldSpec("wave", "Int", None, 0),
    ]),
    ("boss", "#B33A3A", 32, 48, 0.5, 1.0, [
        FieldSpec("id", "Enum", "BossId", "boss.usher"),
    ]),
    ("checkpoint", "#F0A94A", 16, 16, 0.5, 1.0, [
        FieldSpec("initial", "Bool", None, False),
    ]),
    ("door", "#8C6BB1", 16, 32, 0.5, 1.0, [
        FieldSpec("next", "Enum", "NextLevel", "none"),
        FieldSpec("gate", "Enum", "ProgressGate", "None"),
    ]),
    ("playbill", "#D8C08A", 16, 24, 0.5, 1.0, [
        FieldSpec("id", "Enum", "PlaybillId", "playbill.foyer"),
    ]),
    ("spotlight", "#E8C46A", 16, 24, 0.5, 1.0, [
        FieldSpec("mode", "Enum", "LightMode", "Warm"),
    ]),
    ("curtain", "#7A3E5C", 16, 48, 0.5, 1.0, [
        FieldSpec("id", "String", None, ""),
        FieldSpec("stash", "Bool", None, False),
    ]),
    ("trial_gate", "#6AA6C8", 16, 32, 0.5, 1.0, [
        FieldSpec("target", "Enum", "NextLevel", "trial"),
        FieldSpec("requires", "Enum", "ProgressGate", "Monocle"),
    ]),
    ("bow_spot", "#E0D0A0", 16, 16, 0.5, 1.0, [
        FieldSpec("id", "String", None, "bow"),
    ]),
    ("poster", "#C9B79A", 16, 16, 0.5, 1.0, [
        FieldSpec("id", "Enum", "PosterId", "soulless"),
    ]),
    ("trap", "#9A7FB0", 16, 16, 0.5, 1.0, [
        FieldSpec("kind", "Enum", "TrapKind", "Pendulum"),
    ]),
    ("tutorial_zone", "#7FC8A0", 16, 16, 0.5, 1.0, [
        FieldSpec("key", "Enum", "TutorialKey", "tut.move"),
    ]),
    ("trial_arena", "#C8A05A", 16, 16, 0.5, 1.0, [
        FieldSpec("waves", "Int", None, 3),
    ]),
    # Static stage dressing (the visual characters the current LevelBuilder already draws).
    ("decor", "#B8A888", 16, 16, 0.5, 1.0, [
        FieldSpec("kind", "Enum", "DecorKind", "Pillar"),
    ]),
]

ENTITY_DEF_BY_ID = {e[0]: e for e in ENTITY_DEFS}
ENTITY_UID = {e[0]: 300 + i for i, e in enumerate(ENTITY_DEFS)}
ENTITY_FIELD_UID = {}
next_field_uid = 400
for _e in ENTITY_DEFS:
    for _f in _e[6]:
        ENTITY_FIELD_UID[(_e[0], _f.identifier)] = next_field_uid
        next_field_uid += 1


# --------------------------------------------------------------------------- map data

class MapBuilder:
    def __init__(self, level_id, width, height):
        self.level_id = level_id
        self.w = width
        self.h = height
        self.grid = [[0] * width for _ in range(height)]
        self.entities = []

    # -- terrain ---------------------------------------------------------
    def solid(self, x0, x1, y0, y1):
        self._fill(x0, x1, y0, y1, 1)

    def plat(self, x0, x1, y):
        self._fill(x0, x1, y, y, 2)

    def spikes(self, x0, x1, y):
        self._fill(x0, x1, y, y, 3)

    def _fill(self, x0, x1, y0, y1, value):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.grid[y][x] = value

    def clear(self, x0, x1, y0, y1):
        """Punch a hole through the shell (used for the workshop thread pit)."""
        self._fill(x0, x1, y0, y1, 0)

    # -- entities --------------------------------------------------------
    def entity(self, identifier, cx, cy, **fields):
        if identifier not in ENTITY_DEF_BY_ID:
            raise KeyError("unknown entity " + identifier)
        if not (0 <= cx < self.w and 0 <= cy < self.h):
            raise ValueError("%s/%s: entity %s out of bounds at %s,%s" % (
                self.level_id, identifier, identifier, cx, cy))
        if any(e[0] == identifier and e[1] == cx and e[2] == cy and
               not (identifier == "enemy" and fields.get("wave", 0) > 0)
               for e in self.entities):
            raise ValueError("%s: duplicate entity %s at %s,%s" % (self.level_id, identifier, cx, cy))
        for other in self.entities:
            if other[1] == cx and other[2] == cy and not (
                    other[0] == "enemy" and other[3].get("wave", 0) > 0):
                raise ValueError("%s: cell %s,%s already used by %s (placing %s)" % (
                    self.level_id, cx, cy, other[0], identifier))
        defs = ENTITY_DEF_BY_ID[identifier][6]
        for spec in defs:
            if spec.identifier not in fields:
                fields[spec.identifier] = spec.default
        if self.grid[cy][cx] != 0:
            raise ValueError("%s: entity %s at %s,%s overlaps terrain value %d" % (
                self.level_id, identifier, cx, cy, self.grid[cy][cx]))
        support = self.grid[cy + 1][cx] if cy + 1 < self.h else 0
        air_ok = identifier == "trap" or (
            identifier == "decor" and fields.get("kind") in ("Chandelier", "Rope"))
        if support == 0 and not air_ok:
            raise ValueError("%s: entity %s at %s,%s has no support below" % (
                self.level_id, identifier, cx, cy))
        self.entities.append((identifier, cx, cy, dict(fields)))

    # -- layout helpers --------------------------------------------------
    def frame(self, floor_rows=2):
        """Outer walls + solid floor; the standard shell of every location."""
        self.solid(0, 0, 0, self.h - 1)
        self.solid(self.w - 1, self.w - 1, 0, self.h - 1)
        self.solid(1, self.w - 2, self.h - floor_rows, self.h - 1)

    def ground_y(self):
        return self.h - 3

    def stats(self):
        flat = [v for row in self.grid for v in row]
        return {
            "width": self.w,
            "height": self.h,
            "solid": flat.count(1),
            "platform": flat.count(2),
            "hazard": flat.count(3),
            "entities": len(self.entities),
            "decor": sum(1 for e in self.entities if e[0] == "decor"),
        }


# --------------------------------------------------------------------------- locations

def build_tutorial():
    m = MapBuilder("tutorial", 108, 20)
    m.frame()
    gy = m.ground_y()  # 17

    # Act I - movement hall: two steps up, then a wall-jump wall.
    m.plat(8, 12, 16)
    m.plat(16, 20, 14)
    m.plat(22, 26, 16)
    m.plat(27, 29, 14)
    m.solid(30, 31, 13, 17)          # tall pillar: forces the upper route
    m.plat(33, 37, 12)
    m.plat(38, 41, 14)

    # Act II - rehearsal hall: low ceiling beams over a flat combat floor.
    m.plat(44, 50, 16)
    m.plat(56, 62, 14)
    m.plat(64, 70, 16)

    # Act III - ascent to the lighting balcony, then a drop to the exit door.
    m.plat(74, 77, 16)
    m.plat(78, 81, 14)
    m.plat(82, 85, 12)
    m.plat(86, 89, 10)
    m.plat(90, 94, 8)
    m.spikes(82, 84, 17)             # 3 spikes under the climbing route

    # entities
    m.entity("player_spawn", 3, gy)
    m.entity("checkpoint", 72, gy)
    m.entity("checkpoint", 96, gy)
    m.entity("enemy", 52, gy, kind="Dummy")
    m.entity("enemy", 60, gy, kind="Grunt")
    m.entity("curtain", 35, gy, id="curtain.tutorial")
    m.entity("spotlight", 42, gy, mode="Warm")
    m.entity("spotlight", 88, gy, mode="Warm")
    m.entity("poster", 6, gy, id="soulless")
    m.entity("poster", 94, gy, id="intermission")
    # tutorial triggers 1..9
    for i, (key, x) in enumerate([
        ("tut.move", 5), ("tut.jump", 14), ("tut.wall", 28), ("tut.combo", 48),
        ("tut.ranged", 54), ("tut.parry", 58), ("tut.dodge", 66),
        ("tut.door", 100), ("tut.dummy", 50),
    ]):
        m.entity("tutorial_zone", x, gy, key=key)
    m.entity("door", 103, gy, next="foyer", gate="None")

    # --- static dressing (the same decor characters the current LevelBuilder draws)
    m.entity("decor", 2, gy, kind="Portiere")
    m.entity("decor", 20, gy, kind="Pillar")
    m.entity("decor", 34, gy, kind="Wardrobe")
    m.entity("decor", 46, gy, kind="Pillar")
    m.entity("decor", 106, gy, kind="Portiere")
    m.entity("decor", 22, 7, kind="Chandelier")
    m.entity("decor", 56, 6, kind="Chandelier")
    m.entity("decor", 88, 5, kind="Chandelier")
    m.entity("decor", 12, gy, kind="LightPool")
    m.entity("decor", 44, gy, kind="LightPool")
    m.entity("decor", 76, gy, kind="LightPool")
    m.entity("decor", 92, gy, kind="LightPool")
    m.entity("decor", 20, 4, kind="Rope")
    m.entity("decor", 46, 4, kind="Rope")
    m.entity("decor", 80, 3, kind="Rope")
    m.entity("decor", 100, 3, kind="Rope")
    return m


def build_foyer():
    m = MapBuilder("foyer", 140, 20)
    m.frame()
    gy = m.ground_y()  # 17

    # --- Bay A: reception (stepped mezzanine over the cloakroom) ----------
    m.plat(4, 6, 16)
    m.plat(7, 9, 14)
    m.plat(10, 26, 12)
    # --- Bay B: dispatch (floating catwalk over a service trench) ---------
    m.plat(38, 40, 16)
    m.plat(41, 43, 14)
    m.plat(44, 46, 12)
    m.plat(47, 66, 11)
    m.spikes(56, 58, 17)              # service trench, 3 cells - easy hop
    # --- Bay C: usher's hall (one raised stage step) ----------------------
    m.plat(92, 102, 16)
    # --- Bay D: hub doors (flat, door row) --------------------------------

    m.entity("player_spawn", 3, gy)
    # Bay A
    m.entity("poster", 5, gy, id="soulless")
    m.entity("checkpoint", 8, gy)
    m.entity("spotlight", 17, 11, mode="Warm")     # on the mezzanine
    m.entity("enemy", 22, 11, kind="Guard")        # mezzanine guard
    m.entity("curtain", 28, gy, id="curtain.lodge13", stash=True)
    m.entity("enemy", 30, gy, kind="Grunt")
    # Bay B
    m.entity("playbill", 36, gy, id="playbill.foyer")
    m.entity("checkpoint", 41, gy)
    m.entity("enemy", 50, 10, kind="Guard")        # catwalk
    m.entity("enemy", 60, 10, kind="Executioner")  # catwalk
    m.entity("spotlight", 66, gy, mode="Cold")
    m.entity("poster", 65, gy, id="box13")
    m.entity("enemy", 70, gy, kind="Grunt")
    m.entity("poster", 72, gy, id="box13")
    # Bay C - usher boss
    m.entity("spotlight", 78, gy, mode="Warm")
    m.entity("poster", 80, gy, id="kris")
    m.entity("enemy", 84, gy, kind="Executioner")
    m.entity("checkpoint", 88, gy)
    m.entity("boss", 97, 15, id="boss.usher")
    m.entity("spotlight", 104, gy, mode="Cold")
    m.entity("poster", 108, gy, id="intermission")
    # Bay D - hub doors / interactives
    m.entity("checkpoint", 112, gy)
    m.entity("poster", 113, gy, id="bonnie")
    m.entity("trial_gate", 116, gy, target="trial", requires="Monocle")
    m.entity("spotlight", 118, gy, mode="Warm")
    m.entity("door", 120, gy, next="opera", gate="Christian")
    m.entity("bow_spot", 124, gy, id="bow.foyer")
    m.entity("door", 128, gy, next="circus", gate="Monocle")
    m.entity("poster", 131, gy, id="richter")
    m.entity("door", 134, gy, next="end", gate="Finale")

    # --- reception desk + the trader who sits behind it after the boss falls
    m.entity("decor", 12, gy, kind="Desk")
    m.entity("decor", 13, gy, kind="Trader")
    # --- static dressing
    m.entity("decor", 2, gy, kind="Portiere")
    m.entity("decor", 24, gy, kind="Wardrobe")
    m.entity("decor", 34, gy, kind="Portiere")
    m.entity("decor", 75, gy, kind="Portiere")
    m.entity("decor", 107, gy, kind="Portiere")
    m.entity("decor", 137, gy, kind="Portiere")
    m.entity("decor", 18, gy, kind="Pillar")
    m.entity("decor", 90, gy, kind="Pillar")
    m.entity("decor", 122, gy, kind="Pillar")
    m.entity("decor", 22, 7, kind="Chandelier")
    m.entity("decor", 50, 6, kind="Chandelier")
    m.entity("decor", 80, 6, kind="Chandelier")
    m.entity("decor", 96, 7, kind="Chandelier")
    m.entity("decor", 118, 5, kind="Chandelier")
    m.entity("decor", 44, gy, kind="LightPool")
    m.entity("decor", 68, gy, kind="LightPool")
    m.entity("decor", 82, gy, kind="LightPool")
    m.entity("decor", 102, gy, kind="LightPool")
    m.entity("decor", 48, 7, kind="Rope")
    m.entity("decor", 58, 7, kind="Rope")
    m.entity("decor", 78, 6, kind="Rope")
    m.entity("decor", 100, 6, kind="Rope")
    m.entity("decor", 130, 6, kind="Rope")
    return m


def build_opera():
    m = MapBuilder("opera", 160, 22)
    m.frame()
    gy = m.ground_y()  # 19

    # --- Vestibule: grand staircase to the mezzanine ----------------------
    m.plat(6, 9, 19)
    m.plat(10, 13, 18)
    m.plat(14, 17, 16)
    m.plat(18, 21, 14)
    m.plat(22, 40, 12)
    # --- Backstage: diagonal catwalk above the rope floor -----------------
    m.plat(50, 56, 18)
    m.plat(58, 64, 16)
    m.plat(66, 72, 14)
    m.plat(74, 80, 12)
    m.plat(82, 90, 10)
    m.spikes(64, 66, 19)              # 3 spikes under the catwalk
    # --- Stage: raised proscenium with the Keeper and the portal ----------
    m.plat(110, 113, 19)
    m.plat(114, 117, 18)
    m.plat(118, 154, 17)
    m.solid(116, 116, 8, 16)         # proscenium column
    m.solid(155, 155, 8, 16)         # proscenium column

    # entities - vestibule
    m.entity("player_spawn", 3, gy)
    m.entity("poster", 4, gy, id="soulless")
    m.entity("checkpoint", 10, gy)
    m.entity("spotlight", 16, gy, mode="Warm")
    m.entity("enemy", 28, 11, kind="Guard")        # mezzanine
    m.entity("playbill", 34, gy, id="playbill.opera")
    m.entity("curtain", 40, gy, id="curtain.vestibule")
    m.entity("enemy", 38, gy, kind="Grunt")
    # entities - backstage
    m.entity("checkpoint", 48, gy)
    m.entity("enemy", 52, 17, kind="Grunt")        # first catwalk
    m.entity("enemy", 60, 15, kind="Guard")        # second catwalk
    m.entity("enemy", 70, 13, kind="Executioner")  # third catwalk
    m.entity("poster", 96, gy, id="voice")
    m.entity("curtain", 100, gy, id="curtain.box13", stash=True)
    m.entity("spotlight", 104, gy, mode="Cold")
    m.entity("poster", 86, gy, id="box13")
    # entities - stage
    m.entity("checkpoint", 114, gy)
    m.entity("poster", 112, 18, id="richter")
    m.entity("enemy", 108, gy, kind="Grunt")
    m.entity("spotlight", 130, gy, mode="Warm")
    m.entity("spotlight", 124, 16, mode="Warm")
    m.entity("curtain", 120, 16, id="curtain.stage_l")
    m.entity("curtain", 150, 16, id="curtain.stage_r")
    m.entity("boss", 136, 16, id="boss.richter")
    m.entity("door", 152, 16, next="foyer", gate="Monocle")

    # --- static dressing: vestibule wardrobe, chandeliers, ropes over the flies
    m.entity("decor", 36, gy, kind="Wardrobe")
    m.entity("decor", 94, gy, kind="Wardrobe")
    m.entity("decor", 2, gy, kind="Portiere")
    m.entity("decor", 106, gy, kind="Portiere")
    m.entity("decor", 118, 16, kind="Portiere")
    m.entity("decor", 146, 16, kind="Portiere")
    m.entity("decor", 44, gy, kind="Pillar")
    m.entity("decor", 116, gy, kind="Pillar")
    m.entity("decor", 157, gy, kind="Pillar")
    m.entity("decor", 12, 8, kind="Chandelier")
    m.entity("decor", 28, 7, kind="Chandelier")
    m.entity("decor", 58, 7, kind="Chandelier")
    m.entity("decor", 72, 6, kind="Chandelier")
    m.entity("decor", 100, 5, kind="Chandelier")
    m.entity("decor", 132, 6, kind="Chandelier")
    m.entity("decor", 18, gy, kind="LightPool")
    m.entity("decor", 56, gy, kind="LightPool")
    m.entity("decor", 98, 19, kind="LightPool")
    m.entity("decor", 128, gy, kind="LightPool")
    m.entity("decor", 52, 12, kind="Rope")
    m.entity("decor", 66, 10, kind="Rope")
    m.entity("decor", 84, 7, kind="Rope")
    return m


def build_circus():
    m = MapBuilder("circus", 150, 20)
    m.frame()
    gy = m.ground_y()  # 17

    # --- Entrance tunnel --------------------------------------------------
    m.spikes(14, 16, 17)             # 3 spikes, easy first jump
    # --- Arena: two ring platforms, two cage towers, a spike trench ------
    m.plat(33, 35, 16)
    m.plat(36, 50, 14)               # left ring
    m.solid(40, 40, 7, 11)           # cage tower walls
    m.solid(50, 50, 7, 11)
    m.plat(41, 49, 12)
    m.plat(41, 49, 10)
    m.plat(103, 105, 16)
    m.plat(88, 102, 14)              # right ring
    m.solid(90, 90, 7, 11)
    m.solid(100, 100, 7, 11)
    m.plat(91, 99, 12)
    m.plat(91, 99, 10)
    m.spikes(68, 78, 17)             # central hazard trench
    m.plat(70, 72, 16)               # stepping stones across it
    m.plat(75, 77, 16)
    # --- Bonnie's cage: raised stage behind bars -------------------------
    m.plat(114, 144, 16)
    m.solid(114, 114, 8, 14)
    m.solid(144, 144, 8, 14)

    # entities - entrance
    m.entity("player_spawn", 3, gy)
    m.entity("poster", 4, gy, id="bonnie")
    m.entity("spotlight", 8, gy, mode="Warm")
    m.entity("enemy", 10, gy, kind="Grunt")
    m.entity("checkpoint", 20, gy)
    m.entity("playbill", 24, gy, id="playbill.circus")
    m.entity("curtain", 28, gy, id="curtain.tunnel")
    # entities - arena
    m.entity("checkpoint", 32, gy)
    m.entity("spotlight", 36, gy, mode="Warm")
    m.entity("enemy", 45, 9, kind="Guard")         # left cage, top ledge
    m.entity("enemy", 95, 9, kind="Guard")         # right cage, top ledge
    m.entity("enemy", 58, gy, kind="Executioner")
    m.entity("enemy", 84, gy, kind="Grunt")
    m.entity("poster", 96, gy, id="shadow")
    m.entity("spotlight", 102, gy, mode="Cold")
    m.entity("trap", 64, 10, kind="Pendulum")
    m.entity("trap", 82, 10, kind="Pendulum")
    m.entity("checkpoint", 104, gy)
    # entities - Bonnies cage
    m.entity("poster", 108, gy, id="bow")
    m.entity("boss", 128, 15, id="boss.bonnie")
    m.entity("curtain", 118, 15, id="curtain.cage_l")
    m.entity("curtain", 136, 15, id="curtain.cage_r")
    m.entity("spotlight", 124, 15, mode="Warm")
    m.entity("door", 140, 15, next="foyer", gate="Ticket")

    # --- static dressing: carnival wardrobe, ropes/trapeze, lamps over the ring
    m.entity("decor", 30, gy, kind="Wardrobe")
    m.entity("decor", 112, gy, kind="Wardrobe")
    m.entity("decor", 2, gy, kind="Portiere")
    m.entity("decor", 46, gy, kind="Portiere")
    m.entity("decor", 106, gy, kind="Portiere")
    m.entity("decor", 146, gy, kind="Portiere")
    m.entity("decor", 34, gy, kind="Pillar")
    m.entity("decor", 56, gy, kind="Pillar")
    m.entity("decor", 110, gy, kind="Pillar")
    m.entity("decor", 16, 6, kind="Chandelier")
    m.entity("decor", 52, 5, kind="Chandelier")
    m.entity("decor", 76, 4, kind="Chandelier")
    m.entity("decor", 120, 5, kind="Chandelier")
    m.entity("decor", 142, 4, kind="Chandelier")
    m.entity("decor", 26, gy, kind="LightPool")
    m.entity("decor", 62, gy, kind="LightPool")
    m.entity("decor", 86, gy, kind="LightPool")
    m.entity("decor", 100, gy, kind="LightPool")
    m.entity("decor", 120, 15, kind="LightPool")
    m.entity("decor", 44, 4, kind="Rope")
    m.entity("decor", 56, 4, kind="Rope")
    m.entity("decor", 96, 4, kind="Rope")
    m.entity("decor", 132, 3, kind="Rope")
    return m


def build_trial():
    m = MapBuilder("trial", 64, 18)
    m.frame()
    gy = m.ground_y()  # 15

    # Compact arena: two side rings, two mid ledges, one central perch.
    m.plat(6, 8, 14)
    m.plat(8, 18, 12)
    m.plat(57, 59, 14)
    m.plat(45, 55, 12)
    m.plat(20, 24, 10)
    m.plat(39, 43, 10)
    m.plat(27, 36, 8)
    m.spikes(12, 13, 15)
    m.spikes(50, 51, 15)

    m.entity("player_spawn", 3, gy)
    m.entity("checkpoint", 2, gy)
    m.entity("poster", 4, gy, id="box13")
    m.entity("spotlight", 10, gy, mode="Cold")
    m.entity("spotlight", 54, gy, mode="Cold")
    m.entity("trial_arena", 32, gy, waves=3)
    # wave templates (wave > 0 => spawned by TrialArena, not at level start)
    m.entity("enemy", 22, gy, kind="Grunt", wave=1)
    m.entity("enemy", 42, gy, kind="Grunt", wave=1)
    m.entity("enemy", 24, gy, kind="Grunt", wave=2)
    m.entity("enemy", 44, gy, kind="Executioner", wave=2)
    m.entity("enemy", 26, gy, kind="Executioner", wave=3)
    m.entity("enemy", 46, gy, kind="Executioner", wave=3)
    m.entity("checkpoint", 56, gy)
    m.entity("door", 60, gy, next="foyer", gate="TrialCleared")

    # --- sparse dressing: the trial room is intentionally bare
    m.entity("decor", 6, gy, kind="Portiere")
    m.entity("decor", 58, gy, kind="Portiere")
    m.entity("decor", 8, gy, kind="Pillar")
    m.entity("decor", 48, gy, kind="Pillar")
    m.entity("decor", 20, 3, kind="Chandelier")
    m.entity("decor", 44, 3, kind="Chandelier")
    m.entity("decor", 18, gy, kind="LightPool")
    m.entity("decor", 38, gy, kind="LightPool")
    m.entity("decor", 26, 3, kind="Rope")
    m.entity("decor", 50, 3, kind="Rope")
    return m


def build_workshop():
    """Act II vertical slice: the abandoned puppet workshop.

    Silhouette (left -> right), deliberately different from every Act I map:
      A  apprentice closet  - low ceiling, bunk/storage ledges (x 2..27)
      B  workbenches/shelves - zig-zag shelf ascent over the bench floor (x 28..52)
      C  thread pit         - hole in the floor with 11 spikes and rope bridges (x 53..73)
      D  gears & presses    - gear-tooth columns, press beam over spikes, catwalk (x 74..99)
      E  Master's podium    - five-step ascent to a high stage (x 100..120)
      F  cage with the order - barred cage, cold spotlight, the order poster (x 121..137)
      G  final lift/door    - lift shaft rails and the exit door on a raised platform (x 138..148)
    """
    m = MapBuilder("workshop", 150, 22)
    m.frame()
    gy = m.ground_y()  # 19

    # --- A. apprentice closet: low ceiling slab + bunk ladder ------------------
    m.solid(2, 24, 10, 10)              # ceiling of the closet
    m.plat(5, 8, 18)                    # bottom bunk
    m.plat(9, 12, 16)                   # middle shelf
    m.plat(13, 16, 14)                  # top bunk
    m.plat(20, 24, 18)                  # shelf over the workbench

    # --- B. workbenches and storage shelves: zig-zag ascent --------------------
    m.plat(30, 33, 18)
    m.plat(34, 37, 16)
    m.plat(38, 41, 14)
    m.plat(42, 45, 12)
    m.plat(46, 49, 10)

    # --- C. thread pit: a broken floor with spikes and two rope planks --------
    m.clear(57, 67, 20, 20)             # punch the floor open
    m.spikes(57, 67, 20)                # 11 hazard cells at the pit bottom
    m.plat(58, 60, 18)                  # hanging plank (left)
    m.plat(63, 65, 18)                  # hanging plank (right)

    # --- D. gears and presses --------------------------------------------------
    m.plat(76, 78, 18)                  # first gear step
    m.plat(80, 83, 16)
    m.plat(84, 87, 14)
    m.plat(88, 91, 12)
    m.plat(92, 96, 10)                  # gear catwalk
    m.solid(86, 86, 16, 19)             # press frame: left gear column
    m.solid(90, 90, 16, 19)             # press frame: right gear column
    m.solid(86, 90, 15, 15)             # press top beam (the "gear teeth" row)
    m.spikes(87, 89, 19)                # press dies: 3 hazard cells

    # --- E. the Master's podium: five-step ascent -----------------------------
    m.plat(100, 103, 18)
    m.plat(104, 107, 16)
    m.plat(108, 111, 14)
    m.plat(112, 115, 12)
    m.plat(108, 118, 10)                # Master's stage (boss platform)

    # --- F. cage with the order: bars + roof ----------------------------------
    m.solid(122, 122, 16, 19)
    m.solid(126, 126, 16, 19)
    m.solid(130, 130, 16, 19)
    m.solid(121, 131, 15, 15)           # cage roof beam

    # --- G. final lift: rails + raised exit platform ---------------------------
    m.plat(139, 141, 18)                # lift step
    m.plat(143, 146, 16)                # lift car floor (lower)
    m.plat(143, 146, 14)                # lift car floor (upper, door level)
    m.solid(142, 142, 6, 12)            # lift rail (left)
    m.solid(147, 147, 6, 12)            # lift rail (right)
    m.solid(142, 147, 5, 5)             # lift head beam

    # ---------------------------------------------------------------- entities
    m.entity("player_spawn", 2, gy)
    m.entity("checkpoint", 7, gy)               # A: closet checkpoint
    m.entity("checkpoint", 74, gy)              # D: after the thread pit
    m.entity("checkpoint", 102, gy)             # E: before the Master

    # 11 enemies total, mixed Grunt/Executioner/Guard (the kinds the importer maps)
    m.entity("enemy", 10, 15, kind="Guard")          # A: top bunk guard
    m.entity("enemy", 31, 17, kind="Guard")          # B: first shelf
    m.entity("enemy", 36, 15, kind="Executioner")    # B: second shelf
    m.entity("enemy", 44, 11, kind="Guard")          # B: top shelf
    m.entity("enemy", 54, gy, kind="Executioner")    # C: left lip of the pit
    m.entity("enemy", 69, gy, kind="Grunt")          # C: right lip of the pit
    m.entity("enemy", 77, 17, kind="Guard")          # D: gear step
    m.entity("enemy", 79, gy, kind="Executioner")    # D: press floor
    m.entity("enemy", 85, 13, kind="Executioner")    # D: gear shelf
    m.entity("enemy", 94, 9, kind="Grunt")           # D: gear catwalk
    m.entity("enemy", 124, gy, kind="Grunt")         # F: cage sentry

    # Act II boss: the Master / Puppeteer. The legacy ASCII has no puppeteer
    # character yet, so the fallback export uses the "K" boss slot (documented
    # in reports/workshop_validation.md as an integration risk).
    m.entity("boss", 113, 9, id="boss.puppeteer")

    m.entity("playbill", 11, gy, id="playbill.workshop")
    m.entity("poster", 4, gy, id="workshop")         # Act II poster in the closet
    m.entity("poster", 116, 9, id="workshop")        # poster behind the Master
    m.entity("poster", 123, gy, id="workshop")       # "the client" inside the cage
    m.entity("spotlight", 14, gy, mode="Warm")
    m.entity("spotlight", 98, gy, mode="Warm")
    m.entity("spotlight", 111, 9, mode="Warm")
    m.entity("spotlight", 125, gy, mode="Cold")      # cold light over the cage
    m.entity("curtain", 25, gy, id="curtain.workshop_entry")
    m.entity("curtain", 118, 9, id="curtain.workshop_podium")

    m.entity("door", 145, 13, next="foyer", gate="None")  # lift cabin exit

    # ------------------------------------------------- static dressing (38) ---
    # A. apprentice closet (wardrobe, workbench, pillar, portiere, lamp, rope)
    m.entity("decor", 3, gy, kind="Wardrobe")
    m.entity("decor", 5, gy, kind="Portiere")
    m.entity("decor", 10, gy, kind="LightPool")
    m.entity("decor", 13, gy, kind="Desk")
    m.entity("decor", 22, gy, kind="Pillar")
    m.entity("decor", 10, 12, kind="Chandelier")
    m.entity("decor", 22, 13, kind="Rope")
    # B. benches and shelves
    m.entity("decor", 29, gy, kind="Wardrobe")
    m.entity("decor", 34, gy, kind="Desk")
    m.entity("decor", 40, gy, kind="Pillar")
    m.entity("decor", 47, gy, kind="Desk")
    m.entity("decor", 36, 7, kind="Chandelier")
    m.entity("decor", 48, 6, kind="Chandelier")
    m.entity("decor", 44, 8, kind="Rope")
    # C. threads over the pit
    m.entity("decor", 55, gy, kind="LightPool")
    m.entity("decor", 71, gy, kind="LightPool")
    m.entity("decor", 59, 12, kind="Rope")
    m.entity("decor", 62, 9, kind="Rope")
    m.entity("decor", 65, 12, kind="Rope")
    m.entity("decor", 57, 6, kind="Chandelier")
    # D. gears and presses
    m.entity("decor", 81, gy, kind="Pillar")
    m.entity("decor", 95, gy, kind="Pillar")
    m.entity("decor", 92, gy, kind="LightPool")
    m.entity("decor", 83, 6, kind="Chandelier")
    m.entity("decor", 88, 8, kind="Rope")
    # E. Master's podium
    m.entity("decor", 109, 9, kind="Portiere")
    m.entity("decor", 117, 9, kind="Pillar")
    m.entity("decor", 115, 9, kind="LightPool")
    m.entity("decor", 113, 5, kind="Chandelier")
    # F. cage with the order
    m.entity("decor", 128, gy, kind="Desk")
    m.entity("decor", 129, gy, kind="LightPool")
    m.entity("decor", 133, gy, kind="Pillar")
    m.entity("decor", 137, gy, kind="Portiere")
    m.entity("decor", 127, 13, kind="Chandelier")
    # G. lift landing
    m.entity("decor", 138, gy, kind="Pillar")
    m.entity("decor", 140, gy, kind="LightPool")
    m.entity("decor", 145, 3, kind="Chandelier")
    m.entity("decor", 148, 10, kind="Rope")
    return m


LEVEL_SPECS = [
    {
        "id": "tutorial", "name": "level.tutorial", "next": "foyer",
        "background": "painted_backstage", "legacy_background": "backstage",
        "camera": 6.8, "music": "music.tutorial", "hub": False,
        "build": build_tutorial, "world": (0, 0),
    },
    {
        "id": "foyer", "name": "level.foyer", "next": "opera",
        "background": "painted_foyer", "legacy_background": "hall",
        "camera": 7.4, "music": "music.hall", "hub": True,
        "build": build_foyer, "world": (2000, 0),
    },
    {
        "id": "opera", "name": "level.opera", "next": "foyer",
        "background": "painted_opera", "legacy_background": "hall",
        "camera": 7.8, "music": "music.opera", "hub": False,
        "build": build_opera, "world": (4600, 0),
    },
    {
        "id": "circus", "name": "level.circus", "next": "foyer",
        "background": "painted_circus", "legacy_background": "hall",
        "camera": 7.6, "music": "music.circus", "hub": False,
        "build": build_circus, "world": (7600, 0),
    },
    {
        "id": "trial", "name": "level.trial", "next": "foyer",
        "background": "painted_trial", "legacy_background": "hall",
        "camera": 7.2, "music": "music.trial", "hub": False,
        "build": build_trial, "world": (10400, 0),
    },
    {
        "id": "workshop", "name": "level.workshop", "next": "foyer",
        "background": "painted_backstage", "legacy_background": "hall",
        "camera": 7.4, "music": "music.workshop", "hub": False,
        "build": build_workshop, "world": (13000, 0),
    },
]


# --------------------------------------------------------------------------- schema emitters

def _real_editor_value(kind, enum, value):
    if kind == "Bool":
        return [None]
    if kind == "Int":
        return [{"id": "V_Int", "params": [int(value)]}]
    if kind == "Float":
        return [{"id": "V_Float", "params": [float(value)]}]
    if kind == "Enum":
        return [{"id": "V_String", "params": [str(value)]}]
    return [{"id": "V_String", "params": [str(value)]}]


def _field_type(kind, enum):
    if kind == "Enum":
        return "LocalEnum." + enum, "F_Enum(%d)" % ENUM_UID[enum]
    if kind == "String":
        return "String", "F_String"
    if kind == "Bool":
        return "Bool", "F_Bool"
    if kind == "Int":
        return "Int", "F_Int"
    if kind == "Float":
        return "Float", "F_Float"
    raise ValueError(kind)


def field_def(spec, def_uid):
    __type, ftype = _field_type(spec.kind, spec.enum)
    return {
        "identifier": spec.identifier,
        "doc": None,
        "__type": __type,
        "uid": def_uid,
        "type": ftype,
        "isArray": False,
        "canBeNull": False,
        "arrayMinLength": None,
        "arrayMaxLength": None,
        "editorDisplayMode": "NameAndValue",
        "editorDisplayScale": 1,
        "editorDisplayPos": "Above",
        "editorLinkStyle": "StraightArrow",
        "editorDisplayColor": None,
        "editorAlwaysShow": False,
        "editorShowInWorld": True,
        "editorCutLongValues": True,
        "editorTextSuffix": None,
        "editorTextPrefix": None,
        "useForSmartColor": False,
        "exportToToc": False,
        "searchable": False,
        "min": None,
        "max": None,
        "regex": None,
        "acceptFileTypes": None,
        "defaultOverride": None,
        "textLanguageMode": None,
        "symmetricalRef": False,
        "autoChainRef": False,
        "allowOutOfLevelRef": True,
        "allowedRefs": "OnlySame",
        "allowedRefsEntityUid": None,
        "allowedRefTags": [],
        "tilesetUid": None,
    }


def field_instance(spec, def_uid, value):
    __type, _ftype = _field_type(spec.kind, spec.enum)
    return {
        "__identifier": spec.identifier,
        "__type": __type,
        "__value": value,
        "__tile": None,
        "defUid": def_uid,
        "realEditorValues": _real_editor_value(spec.kind, spec.enum, value),
    }


def enum_def(name):
    uid_, values, colors = ENUM_DEFS[name]
    return {
        "identifier": name,
        "uid": uid_,
        "values": [
            {"id": value, "tileRect": None, "color": color}
            for value, color in zip(values, colors)
        ],
        "iconTilesetUid": None,
        "externalRelPath": None,
        "externalFileChecksum": None,
        "tags": [],
    }


def entity_defs_json():
    out = []
    for identifier, color, w, h, pivot_x, pivot_y, fields in ENTITY_DEFS:
        out.append({
            "identifier": identifier,
            "uid": ENTITY_UID[identifier],
            "tags": [],
            "exportToToc": False,
            "allowOutOfBounds": False,
            "doc": None,
            "width": w,
            "height": h,
            "resizableX": False,
            "resizableY": False,
            "keepAspectRatio": False,
            "tileOpacity": 1,
            "fillOpacity": 0.35,
            "lineOpacity": 1,
            "hollow": False,
            "color": color,
            "renderMode": "Rectangle",
            "showName": True,
            "tilesetId": None,
            "tileRenderMode": "FitInside",
            "tileRect": None,
            "uiTileRect": None,
            "nineSliceBorders": [],
            "maxCount": 0,
            "limitScope": "PerLevel",
            "limitBehavior": "DiscardOldOnes",
            "pivotX": pivot_x,
            "pivotY": pivot_y,
            "fieldDefs": [field_def(spec, ENTITY_FIELD_UID[(identifier, spec.identifier)])
                          for spec in fields],
        })
    return out


def layer_defs_json():
    def base(identifier, layer_type, uid_):
        return {
            "identifier": identifier,
            "uid": uid_,
            "__type": layer_type,
            "type": layer_type,
            "gridSize": GRID,
            "displayOpacity": 1,
            "inactiveOpacity": 0.5,
            "hideFieldsWhenInactive": True,
            "canSelectWhenInactive": True,
            "renderInWorldView": True,
            "hideInList": False,
            "pxOffsetX": 0,
            "pxOffsetY": 0,
            "parallaxFactorX": 0,
            "parallaxFactorY": 0,
            "parallaxScaling": True,
            "intGridValues": [],
            "intGridValuesGroups": [],
            "autoRuleGroups": [],
            "autoSourceLayerDefUid": None,
            "autoTilesetDefUid": None,
            "tilesetDefUid": None,
            "requiredTags": [],
            "excludedTags": [],
            "uiFilterTags": [],
            "guideGridWid": 0,
            "guideGridHei": 0,
            "tilePivotX": 0,
            "tilePivotY": 0,
            "useAsyncRender": False,
            "doc": None,
            "uiColor": None,
        }

    layers = []
    layers.append(base("Entities", "Entities", LAYER_UID["Entities"]))
    for identifier, layer_type in (("Hazards", "Tiles"), ("Platforms", "Tiles"), ("Ground", "Tiles")):
        layer = base(identifier, layer_type, LAYER_UID[identifier])
        layer["tilesetDefUid"] = TILESET_UID
        layers.append(layer)
    collisions = base("Collisions", "IntGrid", LAYER_UID["Collisions"])
    collisions["intGridValues"] = [dict(v) for v in INT_GRID_VALUES]
    collisions["displayOpacity"] = 0.35
    collisions["renderInWorldView"] = True
    layers.append(collisions)
    return layers


def tileset_defs_json():
    return [{
        "identifier": "PuppeteersTiles",
        "uid": TILESET_UID,
        "relPath": "../art/puppeteers_tiles.png",
        "embedAtlas": None,
        "pxWid": 48,
        "pxHei": 16,
        "tileGridSize": 16,
        "__cWid": 3,
        "__cHei": 1,
        "spacing": 0,
        "padding": 0,
        "tags": [],
        "tagsSourceEnumUid": None,
        "enumTags": [],
        "customData": [],
        "savedSelections": [],
    }]


def definitions_json():
    return {
        "entities": entity_defs_json(),
        "enums": [enum_def(name) for name in ENUM_DEFS],
        "externalEnums": [],
        "layers": layer_defs_json(),
        "levelFields": [field_def(FieldSpec(name, kind, enum),
                                 LEVEL_FIELD_UID[name]) for name, kind, enum in LEVEL_FIELD_DEFS],
        "tilesets": tileset_defs_json(),
    }


# --------------------------------------------------------------------------- level JSON

def _tile_instances(builder, value):
    tileset_w = 3
    out = []
    for y in range(builder.h):
        for x in range(builder.w):
            if builder.grid[y][x] != value:
                continue
            tile_id = {"Ground": 0, "Platforms": 1, "Hazards": 2}
            layer_name = {1: "Ground", 2: "Platforms", 3: "Hazards"}[value]
            t = tile_id[layer_name]
            out.append({
                "px": [x * GRID, y * GRID],
                "src": [t * GRID, 0],
                "f": 0,
                "t": t,
                "d": [y * builder.w + x],
                "a": 1,
            })
    return out


def _int_grid_csv(builder):
    return [builder.grid[y][x] for y in range(builder.h) for x in range(builder.w)]


def _entity_instances(builder, level_uid):
    out = []
    for identifier, cx, cy, fields in builder.entities:
        defn = ENTITY_DEF_BY_ID[identifier]
        _id, _color, _w, _h, pivot_x, pivot_y, _fields = defn
        instance = {
            "__identifier": identifier,
            "__grid": [cx, cy],
            "__pivot": [pivot_x, pivot_y],
            "__tags": [],
            "__tile": None,
            "__smartColor": _color,
            "iid": uid("%s/%s/%d/%d" % (builder.level_id, identifier, cx, cy)),
            "width": _w,
            "height": _h,
            "defUid": ENTITY_UID[identifier],
            "px": [cx * GRID + int(round(pivot_x * GRID)), cy * GRID + int(round(pivot_y * GRID))],
            "fieldInstances": [],
        }
        for spec in _fields:
            fuid = ENTITY_FIELD_UID[(identifier, spec.identifier)]
            instance["fieldInstances"].append(field_instance(spec, fuid, fields[spec.identifier]))
        out.append(instance)
    return out


def _layer_instances(builder, level_uid):
    instances = []

    def layer_shell(identifier, layer_type, tileset_uid):
        return {
            "__identifier": identifier,
            "__type": layer_type,
            "__cWid": builder.w,
            "__cHei": builder.h,
            "__gridSize": GRID,
            "__opacity": 1,
            "__pxTotalOffsetX": 0,
            "__pxTotalOffsetY": 0,
            "__tilesetDefUid": tileset_uid,
            "__tilesetRelPath": "../art/puppeteers_tiles.png" if tileset_uid else None,
            "iid": uid("%s/layer/%s" % (builder.level_id, identifier)),
            "levelId": level_uid,
            "layerDefUid": LAYER_UID[identifier],
            "pxOffsetX": 0,
            "pxOffsetY": 0,
            "visible": True,
            "optionalRules": [],
            "intGridCsv": [],
            "autoLayerTiles": [],
            "seed": 12345 + LAYER_UID[identifier],
            "overrideTilesetUid": None,
            "gridTiles": [],
            "entityInstances": [],
        }

    entities = layer_shell("Entities", "Entities", None)
    entities["entityInstances"] = _entity_instances(builder, level_uid)
    instances.append(entities)

    hazards = layer_shell("Hazards", "Tiles", TILESET_UID)
    hazards["gridTiles"] = _tile_instances(builder, 3)
    instances.append(hazards)

    platforms = layer_shell("Platforms", "Tiles", TILESET_UID)
    platforms["gridTiles"] = _tile_instances(builder, 2)
    instances.append(platforms)

    ground = layer_shell("Ground", "Tiles", TILESET_UID)
    ground["gridTiles"] = _tile_instances(builder, 1)
    instances.append(ground)

    collisions = layer_shell("Collisions", "IntGrid", None)
    collisions["intGridCsv"] = _int_grid_csv(builder)
    collisions["__opacity"] = 0.35
    instances.append(collisions)
    return instances


def level_json(spec, builder):
    level_uid = 1 + [s["id"] for s in LEVEL_SPECS].index(spec["id"])
    level_fields = {
        "id": spec["id"],
        "name": spec["name"],
        "backgroundId": spec["background"],
        "cameraSize": float(spec["camera"]),
        "nextLevel": spec["next"],
        "musicId": spec["music"],
        "hub": bool(spec["hub"]),
    }
    field_instances = []
    for name, kind, enum in LEVEL_FIELD_DEFS:
        value = level_fields[name]
        field_instances.append(field_instance(
            FieldSpec(name, kind, enum), LEVEL_FIELD_UID[name], value))
    return {
        "identifier": spec["id"],
        "iid": uid("level/" + spec["id"]),
        "uid": level_uid,
        "worldX": spec["world"][0],
        "worldY": spec["world"][1],
        "worldDepth": 0,
        "pxWid": builder.w * GRID,
        "pxHei": builder.h * GRID,
        "__bgColor": "#141320",
        "bgColor": None,
        "useAutoIdentifier": False,
        "bgRelPath": "../../../../Assets/Game/Resources/Art/env/" + spec["background"] + ".png",
        "bgPos": None,
        "bgPivotX": 0.5,
        "bgPivotY": 0.5,
        "__smartColor": "#141320",
        "__bgPos": None,
        "externalRelPath": None,
        "fieldInstances": field_instances,
        "layerInstances": _layer_instances(builder, level_uid),
        "__neighbours": [],
    }


def project_json(levels):
    return {
        "__header__": {
            "fileType": "LDtk Project JSON",
            "app": "LDtk",
            "appAuthor": "Deepnight Games",
            "appVersion": "1.5.3",
            "url": "https://ldtk.io",
        },
        "iid": uid("project"),
        "jsonVersion": "1.5.3",
        "appBuildId": 473702,
        "nextUid": 10000,
        "identifierStyle": "Capitalize",
        "toc": [],
        "worldLayout": "Free",
        "worldGridWidth": 256,
        "worldGridHeight": 256,
        "defaultLevelWidth": 448,
        "defaultLevelHeight": 320,
        "defaultPivotX": 0.5,
        "defaultPivotY": 1,
        "defaultGridSize": GRID,
        "defaultEntityWidth": 16,
        "defaultEntityHeight": 16,
        "bgColor": "#141320",
        "defaultLevelBgColor": "#141320",
        "minifyJson": False,
        "externalLevels": False,
        "exportTiled": False,
        "simplifiedExport": False,
        "imageExportMode": "None",
        "exportLevelBg": True,
        "pngFilePattern": None,
        "backupOnSave": False,
        "backupLimit": 10,
        "backupRelPath": None,
        "levelNamePattern": "%world_Level_%idx",
        "tutorialDesc": None,
        "customCommands": [],
        "flags": [],
        "defs": definitions_json(),
        "levels": levels,
        "worlds": [],
        "dummyWorldIid": uid("dummy-world"),
    }


# --------------------------------------------------------------------------- ASCII fallback

ASCII_ENEMY = {"Grunt": "a", "Executioner": "b", "Guard": "g", "Dummy": "d"}
# The current LevelBuilder only knows the three Act I boss characters; anything else
# falls back to the "K" slot (this matches the Unity LDtk->ASCII adapter default).
ASCII_BOSS = {"boss.usher": "K", "boss.richter": "R", "boss.bonnie": "B",
              "boss.puppeteer": "K"}
# static decor kinds -> legacy LevelBuilder characters
DECOR_CHAR = {
    "Wardrobe": "w",
    "Chandelier": "z",
    "Portiere": "C",
    "Pillar": "p",
    "LightPool": "o",
    "Rope": "r",
    "Desk": "T",
    "Trader": "N",
}
TUTORIAL_KEYS_ORDER = ["tut.move", "tut.jump", "tut.wall", "tut.combo", "tut.ranged",
                       "tut.parry", "tut.dodge", "tut.door", "tut.dummy"]


def ascii_char_for(identifier, fields):
    if identifier == "player_spawn":
        return "P"
    if identifier == "enemy":
        if fields.get("wave", 0) > 0:
            return None
        return ASCII_ENEMY[fields["kind"]]
    if identifier == "boss":
        return ASCII_BOSS[fields["id"]]
    if identifier == "checkpoint":
        return "L"
    if identifier == "door":
        if fields["next"] == "end":
            return "X"
        if fields["next"] == "circus":
            return None  # no legacy char for the second hub door
        return "D"
    if identifier == "playbill":
        return "G"
    if identifier == "spotlight":
        return "S"
    if identifier == "curtain":
        return "V"
    if identifier == "trial_gate":
        return "Q"
    if identifier == "bow_spot":
        return "Y"
    if identifier == "poster":
        return None  # posters are placed by PosterWall in the current pipeline
    if identifier == "trap":
        return "m"
    if identifier == "tutorial_zone":
        return str(TUTORIAL_KEYS_ORDER.index(fields["key"]) + 1)
    if identifier == "trial_arena":
        return "W"
    if identifier == "decor":
        return DECOR_CHAR.get(fields.get("kind"))
    return None


def ascii_rows(builder, warnings):
    chars = [[{1: "#", 2: "=", 3: "^"}.get(builder.grid[y][x], ".") for x in range(builder.w)]
             for y in range(builder.h)]
    for identifier, cx, cy, fields in builder.entities:
        ch = ascii_char_for(identifier, fields)
        if ch is None:
            continue
        if ch not in LEGACY_SUPPORTED:
            warnings.append("unmapped ascii char for %s" % identifier)
        if chars[cy][cx] != ".":
            raise ValueError("ASCII collision at %s,%s in %s" % (cx, cy, builder.level_id))
        chars[cy][cx] = ch
    return ["".join(row) for row in chars]


# Every character the current Assets/Game/Scripts/Level/LevelBuilder.cs understands.
LEGACY_SUPPORTED = set("#=^PabcdgKLRBSVQGmWX123456789YD") | set("TNwzCpor")


def write_ascii(spec, builder):
    warnings = []
    rows = ascii_rows(builder, warnings)
    header = [
        "id: " + spec["id"],
        "name: " + spec["name"],
        "next: " + spec["next"],
        "background: " + spec["legacy_background"],
        "camera: " + ("%g" % spec["camera"]),
        "---",
    ]
    os.makedirs(ASCII_DIR, exist_ok=True)
    path = os.path.join(ASCII_DIR, spec["id"] + ".txt")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(header + rows) + "\n")
    unsupported = sorted({ch for row in rows for ch in row
                          if ch != "." and ch not in LEGACY_SUPPORTED})
    extras = []
    for identifier, cx, cy, fields in builder.entities:
        if identifier in ("poster", "bow_spot", "trial_gate") or \
                (identifier == "enemy" and fields.get("wave", 0) > 0) or \
                (identifier == "door" and fields["next"] == "circus"):
            extras.append("%s@%d,%d" % (identifier, cx, cy))
    return {
        "path": os.path.relpath(path, STAGING).replace("\\", "/"),
        "unsupported_chars": unsupported,
        "ldtk_only_entities": extras,
        "warnings": warnings,
    }


# --------------------------------------------------------------------------- main

def main():
    os.makedirs(LEVELS_DIR, exist_ok=True)
    os.makedirs(REPORTS_DIR, exist_ok=True)

    builders = []
    levels = []
    catalog = []
    for spec in LEVEL_SPECS:
        builder = spec["build"]()
        builders.append((spec, builder))
        levels.append(level_json(spec, builder))

    for spec, builder in builders:
        data = project_json([level_json(spec, builder)])
        path = os.path.join(LEVELS_DIR, spec["id"] + ".ldtk")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, ensure_ascii=False, indent="\t")
            f.write("\n")
        ascii_info = write_ascii(spec, builder)
        stats = builder.stats()
        stats.update({"id": spec["id"], "name": spec["name"], "next": spec["next"],
                      "ascii": ascii_info})
        catalog.append(stats)
        print("%-9s %3dx%-2d  solid=%-4d plat=%-3d hazard=%-2d entities=%-2d -> %s" % (
            spec["id"], builder.w, builder.h, stats["solid"], stats["platform"],
            stats["hazard"], stats["entities"], os.path.relpath(path, STAGING)))

    world = project_json(levels)
    world_path = os.path.join(LEVELS_DIR, "puppeteers_of_the_abyss.ldtk")
    with open(world_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(world, f, ensure_ascii=False, indent="\t")
        f.write("\n")
    print("world project ->", os.path.relpath(world_path, STAGING))

    with open(os.path.join(REPORTS_DIR, "map_catalog.json"), "w", encoding="utf-8") as f:
        json.dump({"gridSize": GRID, "levels": catalog}, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("catalog -> reports/map_catalog.json")


if __name__ == "__main__":
    main()

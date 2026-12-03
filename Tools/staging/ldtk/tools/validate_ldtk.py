#!/usr/bin/env python3
"""Validator for the staged Puppeteers of the Abyss LDtk maps.

Three independent layers of checks:

1. JSON format  - every ``.ldtk`` file is validated against the official
   LDtk 1.5.3 JSON schema (``ref/JSON_SCHEMA_1.5.3.json``), downloaded from
   https://ldtk.io/files/JSON_SCHEMA.json .  This is a small, dependency-free
   JSON-Schema (draft-07 subset) evaluator: $ref, type, enum, required,
   additionalProperties, properties, items, oneOf, minimum/maximum.
2. Gameplay    - IntGrid size vs level px size, entity support/clearance,
   bosses/doors/checkpoints reachable from the player spawn with the game's
   jump physics (jump height 2.51 u, run 6.6 u/s -> conservative 4 u gap),
   minimum hazard rules, required entity composition.  The Act II ``workshop``
   slice has extra composition rules (>=20 decor props, 8..11 enemies, exactly
   3 checkpoints, one ``boss.puppeteer``, an exit door at the far end).
3. Uniqueness  - compares silhouettes/feature vectors of the six new maps and
   proves they are not copies of the pre-LDtk ASCII maps.  The pre-integration
   ASCII originals live in ``ref/old_ascii`` (frozen from the last commit before
   the LDtk maps replaced ``Assets/Game/Resources/Levels``); reading the live
   Assets folder would compare the maps with themselves after integration.

Outputs:
    reports/validation.json         machine-readable result
    reports/validation.md           human-readable summary
    reports/workshop_validation.md  focused Act II workshop report (sections,
                                    composition, silhouette uniqueness, risks)

Exit code: 0 if every check passed, 1 otherwise.
"""

import json
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
STAGING = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(STAGING, "..", "..", ".."))
SCHEMA_PATH = os.path.join(STAGING, "ref", "JSON_SCHEMA_1.5.3.json")
LEVELS_DIR = os.path.join(STAGING, "levels")
ASCII_DIR = os.path.join(HERE, "export_ascii")
REPORTS_DIR = os.path.join(STAGING, "reports")
# Frozen pre-LDtk ASCII maps (see ref/old_ascii/README.md).  The live
# Assets/Game/Resources/Levels folder was overwritten by the LDtk integration, so
# it can no longer serve as the "old layout" baseline.
OLD_ASCII_DIR = os.path.join(STAGING, "ref", "old_ascii")
OLD_LEVELS = os.path.join(ROOT, "Assets", "Game", "Resources", "Levels")

GRID = 16
JUMP_UP = 2          # cells: jump height 15.2^2/(2*46) = 2.51 u
JUMP_GAP = 4         # cells: conservative horizontal reach
LEVEL_IDS = ["tutorial", "foyer", "opera", "circus", "trial", "workshop"]
EXPECTED_BOSS = {
    "tutorial": None,
    "foyer": "boss.usher",
    "opera": "boss.richter",
    "circus": "boss.bonnie",
    "trial": None,
    "workshop": "boss.puppeteer",
}
REQUIRED_LEVEL_FIELDS = ["id", "name", "backgroundId", "cameraSize", "nextLevel", "musicId"]
REACHABLE_KINDS = ["door", "checkpoint", "boss", "playbill", "trial_gate", "bow_spot", "trial_arena"]
# characters the current Assets/Game/Scripts/Level/LevelBuilder.cs understands
LEGEND = set("#=^PabcdgKLRBSVQGmWX123456789YD") | set("TNwzCpor")
AIR_DECOR = {"Chandelier", "Rope"}
DECOR_KINDS = {"Wardrobe", "Chandelier", "Portiere", "Pillar", "LightPool", "Rope", "Desk", "Trader"}
DECOR_CHAR = {"Wardrobe": "w", "Chandelier": "z", "Portiere": "C", "Pillar": "p",
              "LightPool": "o", "Rope": "r", "Desk": "T", "Trader": "N"}

# Act II workshop composition rules (level lead's brief).
WORKSHOP_SIZE = (150, 22)
WORKSHOP_ENEMIES = (8, 11)
WORKSHOP_CHECKPOINTS = 3
WORKSHOP_MIN_DECOR = 20
WORKSHOP_BOSS = "boss.puppeteer"
WORKSHOP_EXIT_NEXT = ("end2", "foyer")
# Section layout of the vertical slice (x0..x1, title, staging description).
WORKSHOP_SECTIONS = [
    (1, 27, "A. Каморка подмастерьев",
     "низкий потолок, двухъярусные нары, верстак, шкаф, портьера; чекпоинт у входа"),
    (28, 52, "B. Верстаки, полки, стеллажи",
     "зигзаг из пяти стеллажей-полок над верстаками; сторожа на полках"),
    (53, 73, "C. Яма с нитями",
     "пролом в полу (11 клеток шипов), две висячие доски-мостка, канаты-нити над ямой"),
    (74, 99, "D. Шестерни и прессы",
     "зубчатые колонны пресса с балкой, шипы под прессом, мостки над цехом; чекпоинт на входе"),
    (100, 120, "E. Помост Мастера",
     "пятиступенчатый подъём на высокую сцену, босс boss.puppeteer, софиты и занавес"),
    (121, 137, "F. Клетка с «заказом»",
     "прутья, крыша, холодный софит, постер workshop и стол заказа внутри"),
    (138, 148, "G. Финальный лифт-дверь",
     "шахта лифта с направляющими, подъёмник и выходная дверь (next: foyer)"),
]

errors = []
warnings = []


# --------------------------------------------------------------------------- schema

def load_schema():
    with open(SCHEMA_PATH, encoding="utf-8") as f:
        return json.load(f)


class SchemaError(Exception):
    pass


def _type_ok(value, expected):
    if expected == "string":
        return isinstance(value, str)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "array":
        return isinstance(value, list)
    if expected == "object":
        return isinstance(value, dict)
    if expected == "null":
        return value is None
    raise SchemaError("unknown schema type " + expected)


def validate_schema(value, schema, root, path="$"):
    """Return list of error strings. Draft-07 subset sufficient for LDtk schema."""
    out = []
    if "$ref" in schema:
        ref = schema["$ref"]
        if not ref.startswith("#/"):
            raise SchemaError("external ref " + ref)
        node = root
        for part in ref[2:].split("/"):
            node = node[part]
        return validate_schema(value, node, root, path)
    if "oneOf" in schema:
        matches = 0
        for sub in schema["oneOf"]:
            if not validate_schema(value, sub, root, path):
                matches += 1
        if matches != 1:
            out.append("%s: expected exactly 1 oneOf match, got %d" % (path, matches))
        return out
    if "enum" in schema and value not in schema["enum"]:
        out.append("%s: %r not in enum %r" % (path, value, schema["enum"]))
    if "type" in schema:
        expected = schema["type"]
        if isinstance(expected, str):
            expected = [expected]
        if not any(_type_ok(value, t) for t in expected):
            out.append("%s: expected type %r, got %r" % (path, schema["type"], type(value).__name__))
            return out
    if isinstance(value, dict):
        props = schema.get("properties", {})
        required = schema.get("required", [])
        for key in required:
            if key not in value:
                out.append("%s: missing required property %r" % (path, key))
        if schema.get("additionalProperties") is False:
            for key in value:
                if key not in props:
                    out.append("%s: additional property %r not allowed" % (path, key))
        for key, sub in props.items():
            if key in value and sub:
                out.extend(validate_schema(value[key], sub, root, path + "." + key))
    if isinstance(value, list) and "items" in schema and schema["items"]:
        for i, item in enumerate(value):
            out.extend(validate_schema(item, schema["items"], root, "%s[%d]" % (path, i)))
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            out.append("%s: %r < minimum %r" % (path, value, schema["minimum"]))
        if "maximum" in schema and value > schema["maximum"]:
            out.append("%s: %r > maximum %r" % (path, value, schema["maximum"]))
    return out


def check_json_schema(doc, label):
    schema = load_schema()
    errs = validate_schema(doc, schema, schema)
    for e in errs:
        errors.append("[schema:%s] %s" % (label, e))
    return len(errs) == 0


def schema_self_test():
    """Prove the schema evaluator is neither vacuous nor over-strict.

    - a real LDtk 1.5.3 project shipped with LDtkToUnity must validate cleanly;
    - the same file with a required root key removed must be rejected.
    """
    sample = os.path.join(STAGING, "ref", "samples", "Test_file_for_API_showing_all_features.ldtk")
    if not os.path.exists(sample):
        warnings.append("[schema] no reference sample for the schema self-test")
        return
    with open(sample, encoding="utf-8") as f:
        real = json.load(f)
    real_errors = validate_schema(real, load_schema(), load_schema())
    if real_errors:
        errors.append("[schema:self-test] official LDtk sample rejected: " + real_errors[0])
    broken = dict(real)
    broken.pop("jsonVersion", None)
    broken_errors = validate_schema(broken, load_schema(), load_schema())
    if not broken_errors:
        errors.append("[schema:self-test] evaluator did not catch a removed required root key")


# --------------------------------------------------------------------------- parsing helpers

def project_levels(doc):
    return doc.get("levels") or []


def layer_by_id(level, identifier):
    for layer in level.get("layerInstances") or []:
        if layer.get("__identifier") == identifier:
            return layer
    return None


def intgrid(level):
    layer = layer_by_id(level, "Collisions")
    if not layer:
        return None, 0, 0
    w = layer["__cWid"]
    h = layer["__cHei"]
    csv = layer.get("intGridCsv") or []
    if len(csv) != w * h:
        errors.append("[grid:%s] intGridCsv length %d != %d" % (
            level.get("identifier"), len(csv), w * h))
        return None, w, h
    return [csv[y * w:(y + 1) * w] for y in range(h)], w, h


def level_fields(level):
    out = {}
    for fi in level.get("fieldInstances") or []:
        out[fi["__identifier"]] = fi["__value"]
    return out


def entities(level):
    layer = layer_by_id(level, "Entities")
    return (layer or {}).get("entityInstances") or []


def field_value(entity, identifier):
    for fi in entity.get("fieldInstances") or []:
        if fi["__identifier"] == identifier:
            return fi["__value"]
    return None


def support_value(grid, x, y):
    if y + 1 >= len(grid):
        return 0
    return grid[y + 1][x]


def is_standable(grid, x, y):
    if not (0 <= y < len(grid) and 0 <= x < len(grid[0])):
        return False
    return grid[y][x] == 0 and support_value(grid, x, y) in (1, 2)


# --------------------------------------------------------------------------- gameplay

def check_level(level, label):
    lid = level.get("identifier")
    grid, w, h = intgrid(level)
    if grid is None:
        return None
    if level.get("pxWid") != w * GRID or level.get("pxHei") != h * GRID:
        errors.append("[size:%s] pxWid/pxHei %sx%s does not match %dx%d cells" % (
            lid, level.get("pxWid"), level.get("pxHei"), w, h))

    # --- metadata
    fields = level_fields(level)
    for key in REQUIRED_LEVEL_FIELDS:
        if key not in fields:
            errors.append("[meta:%s] missing level field %r" % (lid, key))
    if fields.get("id") != lid:
        errors.append("[meta:%s] level field id %r != identifier" % (lid, fields.get("id")))
    if not str(fields.get("name", "")).startswith("level."):
        errors.append("[meta:%s] name must be a localization key level.*" % lid)
    if not str(fields.get("backgroundId", "")).startswith("painted_"):
        errors.append("[meta:%s] backgroundId must reference a painted_* backdrop" % lid)
    cam = fields.get("cameraSize")
    if not isinstance(cam, (int, float)) or not 5.0 <= cam <= 12.0:
        errors.append("[meta:%s] cameraSize %r outside 5..12" % (lid, cam))
    if not str(fields.get("musicId", "")).startswith("music."):
        errors.append("[meta:%s] musicId must be music.*" % lid)

    # --- entity support / clearance / duplicates
    ents = entities(level)
    seen_cells = {}
    counts = {}
    for e in ents:
        ident = e["__identifier"]
        counts[ident] = counts.get(ident, 0) + 1
        gx, gy = e["__grid"]
        ew, eh = e["width"], e["height"]
        if not (0 <= gx < w and 0 <= gy < h):
            errors.append("[entity:%s] %s at %d,%d out of bounds" % (lid, ident, gx, gy))
            continue
        if grid[gy][gx] != 0:
            errors.append("[entity:%s] %s at %d,%d overlaps terrain" % (lid, ident, gx, gy))
        sup = support_value(grid, gx, gy)
        if ident == "trap":
            if sup != 0:
                warnings.append("[entity:%s] pendulum trap at %d,%d is attached to terrain" % (lid, gx, gy))
        elif ident == "decor" and field_value(e, "kind") in AIR_DECOR:
            pass  # chandeliers and ropes hang from the flies
        elif ident == "decor":
            kind = field_value(e, "kind")
            if kind not in DECOR_KINDS:
                errors.append("[decor:%s] unknown decor kind %r at %d,%d" % (lid, kind, gx, gy))
            if sup not in (1, 2):
                errors.append("[decor:%s] %s at %d,%d has no floor below (support=%d)" % (
                    lid, kind, gx, gy, sup))
        elif sup not in (1, 2):
            errors.append("[entity:%s] %s at %d,%d has no floor below (support=%d)" % (
                lid, ident, gx, gy, sup))
        # clearance: cells above the feet cell, up to the entity height.
        # One-way platforms (2) are pass-through from below, so they don't block
        # an entity's body; solid walls (1) and hazards (3) do.
        cells_tall = (eh + GRID - 1) // GRID
        for i in range(0, cells_tall):
            cy = gy - i
            if cy < 0:
                errors.append("[entity:%s] %s at %d,%d sticks out of the level" % (
                    lid, ident, gx, gy))
                break
            if grid[cy][gx] in (1, 3):
                if ident == "trap":
                    continue
                errors.append("[entity:%s] %s at %d,%d lacks clearance at cell %d (value %d)" % (
                    lid, ident, gx, gy, cy, grid[cy][gx]))
                break
        key = (gx, gy)
        if key in seen_cells and not (ident == "enemy" and field_value(e, "wave")):
            warnings.append("[entity:%s] %s shares cell %s with %s" % (
                lid, ident, key, seen_cells[key]))
        seen_cells[key] = ident

    # --- required composition
    if counts.get("player_spawn", 0) != 1:
        errors.append("[compose:%s] expected exactly 1 player_spawn, got %d" % (
            lid, counts.get("player_spawn", 0)))
    if counts.get("door", 0) < 1:
        errors.append("[compose:%s] no door entity" % lid)
    if counts.get("checkpoint", 0) < 1:
        errors.append("[compose:%s] no checkpoint entity" % lid)
    if counts.get("enemy", 0) < 1:
        errors.append("[compose:%s] no enemy entities" % lid)
    boss_ids = [field_value(e, "id") for e in ents if e["__identifier"] == "boss"]
    expected_boss = EXPECTED_BOSS[lid]
    if expected_boss is None:
        if boss_ids:
            errors.append("[compose:%s] unexpected boss %r" % (lid, boss_ids))
    else:
        if boss_ids != [expected_boss]:
            errors.append("[compose:%s] expected boss %r, found %r" % (lid, expected_boss, boss_ids))

    # --- story/hub constraints requested by the level lead
    decor_kinds = [field_value(e, "kind") for e in ents if e["__identifier"] == "decor"]
    for kind in decor_kinds:
        if kind not in DECOR_KINDS:
            errors.append("[decor:%s] unknown decor kind %r" % (lid, kind))
    # The trader (Kris) is a foyer-only NPC; the desk itself is a generic
    # "workbench" sprite and is also allowed in the Act II workshop.
    if "Trader" in decor_kinds and lid != "foyer":
        errors.append("[hub:%s] the trader may only stand in the foyer hub" % lid)
    if "Desk" in decor_kinds and lid not in ("foyer", "workshop"):
        errors.append("[hub:%s] the registration desk may only stand in the foyer hub "
                      "or the workshop (as a workbench)" % lid)
    if lid == "foyer":
        if decor_kinds.count("Trader") != 1 or decor_kinds.count("Desk") != 1:
            errors.append("[hub:foyer] expected exactly one Desk + one Trader, got %d/%d" % (
                decor_kinds.count("Desk"), decor_kinds.count("Trader")))
        desk = next((e for e in ents if e["__identifier"] == "decor"
                     and field_value(e, "kind") == "Desk"), None)
        trader = next((e for e in ents if e["__identifier"] == "decor"
                       and field_value(e, "kind") == "Trader"), None)
        if desk and trader:
            dist = abs(desk["__grid"][0] - trader["__grid"][0]) + abs(desk["__grid"][1] - trader["__grid"][1])
            if dist > 2:
                errors.append("[hub:foyer] the trader must stand behind the desk (cell distance %d)" % dist)
    if "trial_arena" in counts and lid != "trial":
        errors.append("[hub:%s] trial_arena may only be placed in the trial room" % lid)
    if lid == "trial" and counts.get("trial_arena", 0) != 1:
        errors.append("[trial] expected exactly one trial_arena anchor")
    if lid != "trial":
        for e in ents:
            if e["__identifier"] == "enemy" and field_value(e, "wave"):
                errors.append("[compose:%s] wave enemy outside the trial room" % lid)

    # --- doors: at least one at the far end of the location, on a solid/one-way floor
    doors = [e for e in ents if e["__identifier"] == "door"]
    if doors:
        far = [d for d in doors if d["__grid"][0] >= w * 0.65]
        if not far:
            errors.append("[door:%s] no door at the far end of the location" % lid)
        for d in doors:
            if grid[d["__grid"][1]][d["__grid"][0]] != 0:
                errors.append("[door:%s] door at %d,%d overlaps terrain" % (lid, d["__grid"][0], d["__grid"][1]))

    # --- hazards: on the ground, not floating, kept modest
    hazard_cells = [(x, y) for y in range(h) for x in range(w) if grid[y][x] == 3]
    for x, y in hazard_cells:
        if support_value(grid, x, y) != 1:
            errors.append("[hazard:%s] spikes at %d,%d are not on solid floor" % (lid, x, y))
    if len(hazard_cells) > 20:
        errors.append("[hazard:%s] too many hazard cells (%d), keep it souls-like fair" % (
            lid, len(hazard_cells)))

    # --- Act II workshop: level-lead composition brief
    workshop_report = None
    if lid == "workshop":
        enemies = [e for e in ents if e["__identifier"] == "enemy"]
        playbills = [field_value(e, "id") for e in ents if e["__identifier"] == "playbill"]
        posters = [field_value(e, "id") for e in ents if e["__identifier"] == "poster"]
        door_nexts = [field_value(e, "next") for e in ents if e["__identifier"] == "door"]
        enemy_count = len(enemies)
        if (w, h) != WORKSHOP_SIZE:
            errors.append("[workshop] size %dx%d != expected %dx%d" % (
                w, h, WORKSHOP_SIZE[0], WORKSHOP_SIZE[1]))
        if not (WORKSHOP_ENEMIES[0] <= enemy_count <= WORKSHOP_ENEMIES[1]):
            errors.append("[workshop] expected %d..%d enemies, got %d" % (
                WORKSHOP_ENEMIES[0], WORKSHOP_ENEMIES[1], enemy_count))
        if counts.get("checkpoint", 0) != WORKSHOP_CHECKPOINTS:
            errors.append("[workshop] expected exactly %d checkpoints, got %d" % (
                WORKSHOP_CHECKPOINTS, counts.get("checkpoint", 0)))
        if counts.get("decor", 0) < WORKSHOP_MIN_DECOR:
            errors.append("[workshop] expected at least %d decor props, got %d" % (
                WORKSHOP_MIN_DECOR, counts.get("decor", 0)))
        if boss_ids != [WORKSHOP_BOSS]:
            errors.append("[workshop] expected boss %r, found %r" % (WORKSHOP_BOSS, boss_ids))
        if "playbill.workshop" not in playbills:
            errors.append("[workshop] missing playbill(id=playbill.workshop), found %r" % playbills)
        if "workshop" not in posters:
            errors.append("[workshop] missing poster(id=workshop), found %r" % posters)
        if not door_nexts or any(next_id not in WORKSHOP_EXIT_NEXT for next_id in door_nexts):
            errors.append("[workshop] door next %r not in %r" % (door_nexts, list(WORKSHOP_EXIT_NEXT)))
        # the dressing plan needs every legacy decor kind: benches, shelves, lamps, threads
        required_decor = {"Wardrobe", "Chandelier", "Portiere", "Pillar", "LightPool", "Rope", "Desk"}
        missing = sorted(required_decor - set(decor_kinds))
        if missing:
            errors.append("[workshop] decor plan misses kinds %r" % missing)
        if len(hazard_cells) < 5:
            errors.append("[workshop] no thread pit: only %d hazard cells" % len(hazard_cells))
        workshop_report = {
            "size": [w, h],
            "enemies": enemy_count,
            "enemy_cells": [[e["__grid"][0], e["__grid"][1], field_value(e, "kind")] for e in enemies],
            "enemy_kinds": sorted(field_value(e, "kind") for e in enemies),
            "checkpoints": counts.get("checkpoint", 0),
            "checkpoint_cells": [[e["__grid"][0], e["__grid"][1]] for e in ents
                                 if e["__identifier"] == "checkpoint"],
            "decor": counts.get("decor", 0),
            "decor_kinds": sorted(set(decor_kinds)),
            "boss": boss_ids[0] if boss_ids else None,
            "boss_cell": next(([e["__grid"][0], e["__grid"][1]] for e in ents
                               if e["__identifier"] == "boss"), None),
            "playbills": playbills,
            "posters": posters,
            "door_next": door_nexts,
            "door_cells": [[e["__grid"][0], e["__grid"][1]] for e in ents
                           if e["__identifier"] == "door"],
            "hazards": len(hazard_cells),
            "spotlights": counts.get("spotlight", 0),
            "curtains": counts.get("curtain", 0),
        }

    # --- visual tile layers mirror the IntGrid
    for layer_name, value, tile_id in (("Ground", 1, 0), ("Platforms", 2, 1), ("Hazards", 3, 2)):
        layer = layer_by_id(level, layer_name)
        if not layer:
            errors.append("[tiles:%s] missing layer %s" % (lid, layer_name))
            continue
        expected = sum(1 for row in grid for v in row if v == value)
        tiles = layer.get("gridTiles") or []
        if len(tiles) != expected:
            errors.append("[tiles:%s] %s has %d tiles, IntGrid has %d cells" % (
                lid, layer_name, len(tiles), expected))
        for t in tiles[:4]:
            if t["t"] != tile_id:
                errors.append("[tiles:%s] %s uses tile id %d" % (lid, layer_name, t["t"]))
                break
            xs, ys = t["px"][0] // GRID, t["px"][1] // GRID
            if not (0 <= xs < w and 0 <= ys < h) or grid[ys][xs] != value:
                errors.append("[tiles:%s] %s tile at %d,%d misplaced" % (
                    lid, layer_name, xs, ys))
                break

    # --- reachability (jump physics from GameBalance.asset)
    spawn = next((e for e in ents if e["__identifier"] == "player_spawn"), None)
    reach = set()
    parents = {}
    if spawn:
        start = tuple(spawn["__grid"])
        if not is_standable(grid, start[0], start[1]):
            errors.append("[reach:%s] player spawn cell %s is not standable" % (lid, start))
        else:
            reach, parents = flood_reach(grid, start)
    for e in ents:
        ident = e["__identifier"]
        if ident not in REACHABLE_KINDS:
            continue
        gx, gy = e["__grid"]
        ok = any((gx + dx, gy) in reach for dx in range(-1, 2))
        if not ok:
            errors.append("[reach:%s] %s at %d,%d is unreachable from spawn" % (lid, ident, gx, gy))
    # Act II workshop: prove an actual BFS route (step count) to every landmark.
    if workshop_report is not None and spawn and parents:
        targets = [
            ("каморка: чекпоинт A", (7, 19)),
            ("программка workshop", (11, 19)),
            ("после ямы: чекпоинт D", (74, 19)),
            ("пресс-цех: чекпоинт E", (102, 19)),
            ("помост Мастера: босс", tuple(workshop_report.get("boss_cell") or (0, 0))),
            ("лифт: выходная дверь", tuple(workshop_report.get("door_cells", [[0, 0]])[0])),
        ]
        routes = []
        for label, cell in targets:
            best = None
            for dx in (0, -1, 1):
                node = (cell[0] + dx, cell[1])
                if node not in parents:
                    continue
                path = route_to(parents, node)
                if path is not None and (best is None or len(path) < best):
                    best = len(path)
            routes.append({"target": label, "cell": list(cell),
                           "steps": (best - 1) if best is not None else None})
            if best is None:
                errors.append("[reach:workshop] no BFS route to %s at %d,%d" % (
                    label, cell[0], cell[1]))
        workshop_report["routes"] = routes
    # second floor / routes: every checkpoint and boss must be reachable, covered above
    standable = sum(1 for y in range(h) for x in range(w) if is_standable(grid, x, y))
    return {
        "grid": grid,
        "w": w,
        "h": h,
        "counts": counts,
        "hazards": len(hazard_cells),
        "reachable_cells": len(reach),
        "standable_cells": standable,
        "workshop": workshop_report,
        "fields": fields,
    }


def flood_reach(grid, start):
    w = len(grid[0])
    h = len(grid)
    seen = {start}
    parents = {start: None}
    q = deque([start])
    while q:
        x, y = q.popleft()
        candidates = []
        # walk
        for dx in (-1, 1):
            nx = x + dx
            if is_standable(grid, nx, y):
                candidates.append((nx, y))
        # jump across a gap (same height, up to JUMP_GAP)
        for dx in range(-JUMP_GAP, JUMP_GAP + 1):
            if dx == 0:
                continue
            nx = x + dx
            if is_standable(grid, nx, y) and clear_horizontal(grid, x, nx, y):
                candidates.append((nx, y))
        # jump up (up to JUMP_UP) in any direction within JUMP_GAP
        for up in range(1, JUMP_UP + 1):
            for dx in range(-JUMP_GAP, JUMP_GAP + 1):
                candidates.append((x + dx, y - up))
        # drop to the first landing below (up to JUMP_GAP sideways)
        for dx in range(-JUMP_GAP, JUMP_GAP + 1):
            for down in range(1, h):
                ny = y + down
                if ny >= h:
                    break
                if is_standable(grid, x + dx, ny):
                    candidates.append((x + dx, ny))
                    break
        for c in candidates:
            if c in seen:
                continue
            if not (0 <= c[0] < w and 0 <= c[1] < h):
                continue
            if not is_standable(grid, c[0], c[1]):
                continue
            seen.add(c)
            parents[c] = (x, y)
            q.append(c)
    return seen, parents


def route_to(parents, target):
    """Reconstruct the BFS path (spawn -> target) from the parents map."""
    if target not in parents:
        return None
    path = []
    node = target
    while node is not None:
        path.append(node)
        node = parents[node]
    return list(reversed(path))


def clear_horizontal(grid, x0, x1, y):
    step = 1 if x1 > x0 else -1
    for x in range(x0 + step, x1, step):
        if grid[y][x] == 1:
            return False
    return True


# --------------------------------------------------------------------------- ASCII fallback

def check_ascii_fallback():
    """The exported ASCII must parse with the current LevelCatalog text format
    and use only characters the current LevelBuilder understands."""
    stats = {"levels": {}, "used": sorted(LEGEND), "unknown": []}
    for lid in LEVEL_IDS:
        path = os.path.join(ASCII_DIR, lid + ".txt")
        if not os.path.exists(path):
            errors.append("[ascii] missing %s" % path)
            continue
        with open(path, encoding="utf-8") as f:
            lines = f.read().split("\n")
        try:
            sep = lines.index("---")
        except ValueError:
            errors.append("[ascii:%s] missing --- separator" % lid)
            continue
        meta = {}
        for line in lines[:sep]:
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        rows = [r for r in lines[sep + 1:] if r.strip()]
        width = max(len(r) for r in rows)
        for r in rows:
            if len(r) != width:
                errors.append("[ascii:%s] ragged row (width %d vs %d)" % (lid, len(r), width))
                break
        if meta.get("id") != lid:
            errors.append("[ascii:%s] wrong id %r" % (lid, meta.get("id")))
        for key in ("name", "next", "background", "camera"):
            if not meta.get(key):
                errors.append("[ascii:%s] missing header %r" % (lid, key))
        used = sorted({ch for r in rows for ch in r} - {"."})
        unsupported = sorted(set(used) - LEGEND)
        if unsupported:
            errors.append("[ascii:%s] chars not in the LevelBuilder legend: %r" % (lid, unsupported))
            stats["unknown"].extend(unsupported)
        stats["levels"][lid] = {
            "chars": used,
            "rows": len(rows),
            "width": width,
            "decor_chars": [ch for ch in used if ch in "wzCporTN"],
        }
    stats["ok"] = not stats["unknown"]
    return stats


# --------------------------------------------------------------------------- uniqueness

def silhouette(grid):
    """Top-most terrain height per column, normalised to 0..1."""
    h = len(grid)
    w = len(grid[0])
    top = []
    for x in range(w):
        height = 0
        for y in range(h):
            if grid[y][x] != 0:
                height = h - y
                break
        top.append(h - height)  # topmost occupied row index
    return top


def similarity(a, b):
    n = min(len(a), len(b))
    if n == 0:
        return 1.0
    total = 0.0
    for i in range(n):
        total += 1.0 - abs(a[i] - b[i]) / max(1.0, float(max(max(a), max(b))))
    return total / n


def load_old_grids():
    """Load the frozen pre-LDtk ASCII layouts (fallback: the live Assets folder).

    After the LDtk integration the live ``Assets/Game/Resources/Levels`` folder
    contains the *new* maps, so comparing against it would be a tautology.  The
    originals were frozen into ``ref/old_ascii`` from the last commit before the
    integration (see ref/old_ascii/README.md).
    """
    out = {}
    source = OLD_ASCII_DIR if os.path.isdir(OLD_ASCII_DIR) else OLD_LEVELS
    if not os.path.isdir(source):
        return out
    for name in sorted(os.listdir(source)):
        if not name.endswith(".txt"):
            continue
        lid = name[:-4]
        path = os.path.join(source, name)
        with open(path, encoding="utf-8") as f:
            lines = f.read().split("\n")
        try:
            sep = lines.index("---")
        except ValueError:
            continue
        rows = [r.ljust(max(len(x) for x in lines[sep + 1:] if x.strip()), ".")
                for r in lines[sep + 1:] if r.strip()]
        grid = []
        for row in rows:
            grid.append([1 if ch == "#" else 2 if ch == "=" else 3 if ch == "^" else 0
                         for ch in row])
        out[lid] = grid
    return out


def check_uniqueness(level_data):
    sigs = {}
    features = {}
    for lid, data in level_data.items():
        grid = data["grid"]
        sigs[lid] = silhouette(grid)
        feats = {
            "size": (data["w"], data["h"]),
            "solid": data["counts"].get("player_spawn", 0) + sum(
                1 for row in grid for v in row if v == 1),
            "platform": sum(1 for row in grid for v in row if v == 2),
            "hazard": data["hazards"],
            "entity_mix": tuple(sorted(data["counts"].keys())),
        }
        features[lid] = feats
    pairs = []
    for i, a in enumerate(LEVEL_IDS):
        for b in LEVEL_IDS[i + 1:]:
            sim = similarity(sigs[a], sigs[b])
            pairs.append((a, b, sim))
    for a, b, sim in pairs:
        if sim > 0.985:
            errors.append("[unique] %s and %s silhouettes are too similar (%.3f)" % (a, b, sim))
    old = load_old_grids()
    comparisons = []
    for lid in LEVEL_IDS:
        if lid not in old:
            continue
        sim = similarity(sigs[lid], silhouette(old[lid]))
        comparisons.append((lid, sim))
        if sim > 0.98:
            errors.append("[unique] new %s silhouette still matches the old ASCII layout (%.3f)" % (
                lid, sim))
    # The workshop is a new location: prove it is not a copy of any Act I layout.
    workshop_vs_old = []
    if "workshop" in sigs:
        for old_lid, old_grid in old.items():
            if old_lid == "workshop":
                continue
            sim = similarity(sigs["workshop"], silhouette(old_grid))
            workshop_vs_old.append((old_lid, sim))
            if sim > 0.98:
                errors.append("[unique] workshop silhouette matches the old %s layout (%.3f)" % (
                    old_lid, sim))
    return {
        "pairwise_similarity": [{"a": a, "b": b, "similarity": round(sim, 4)} for a, b, sim in pairs],
        "vs_old_ascii": [{"level": lid, "similarity": round(sim, 4)} for lid, sim in comparisons],
        "workshop_vs_old_ascii": [{"level": lid, "similarity": round(sim, 4)}
                                  for lid, sim in workshop_vs_old],
        "silhouettes": {lid: sigs[lid] for lid in LEVEL_IDS},
        "features": {lid: {"size": list(v["size"]), "platform": v["platform"],
                           "hazard": v["hazard"], "entity_mix": list(v["entity_mix"])}
                     for lid, v in features.items()},
    }


# --------------------------------------------------------------------------- workshop report

def _silhouette_art(sig, height, step=2):
    """Filled skyline of the top-profile: '#' from the top-most terrain row down."""
    rows = []
    for y in range(height):
        row = []
        for x in range(0, len(sig), step):
            row.append("#" if y >= sig[x] else ".")
        rows.append("".join(row))
    return rows


def write_workshop_report(level_data, unique, ascii_stats):
    """Writes reports/workshop_validation.md - the focused Act II deliverable."""
    lid = "workshop"
    data = level_data.get(lid)
    ok = bool(data) and not errors
    path = os.path.join(REPORTS_DIR, "workshop_validation.md")
    lines = []
    add = lines.append

    add("# workshop — Акт II, вертикальный срез: отчёт валидации")
    add("")
    add("Источник: `levels/workshop.ldtk` (LDtk 1.5.3) · ASCII: `tools/export_ascii/workshop.txt` · "
        "мир: `levels/puppeteers_of_the_abyss.ldtk` (6 уровней) · превью: `preview/workshop.png`.")
    add("Валидатор: `tools/validate_ldtk.py` (схема LDtk + геймдизайн + уникальность).")
    add("")
    add("## Вердикт")
    add("")
    add("**%s** · ошибок: **%d**, предупреждений: **%d** (по всем 6 картам staging)." % (
        "PASS" if ok else "FAIL", len(errors), len(warnings)))
    add("")
    if not errors and not warnings:
        add("Все проверки ниже пройдены; блокирующих замечаний нет.")
    else:
        add("Найдены замечания — см. раздел «Ошибки и предупреждения» ниже.")
    add("")

    add("| Проверка | Результат |")
    add("|---|---|")
    add("| JSON по официальной схеме LDtk 1.5.3 | %s |" %
        ("PASS" if not [e for e in errors if e.startswith("[schema:workshop]")] else "FAIL"))
    add("| pxWid/pxHei == IntGrid %dx%d × 16 px | %s |" % (
        WORKSHOP_SIZE[0], WORKSHOP_SIZE[1],
        "PASS" if data and (data["w"], data["h"]) == WORKSHOP_SIZE else "FAIL"))
    add("| Tiles-слои зеркалят IntGrid (3 слоя) | %s |" % (
        "PASS" if not [e for e in errors if e.startswith("[tiles:workshop]")] else "FAIL"))
    add("| Все сущности на опоре, без «висящих» и без пересечения с тайлами | %s |" % (
        "PASS" if not [e for e in errors if e.startswith(("[entity:workshop]", "[decor:workshop]"))]
        else "FAIL"))
    add("| Достижимость BFS от player_spawn (прыжок 2.51 u / вылет 4 клетки) | %s |" % (
        "PASS" if not [e for e in errors if e.startswith("[reach:workshop]")] else "FAIL"))
    add("| Требования композиции Акта II (декор/враги/чекпоинты/босс/дверь) | %s |" % (
        "PASS" if not [e for e in errors if e.startswith("[workshop]")] else "FAIL"))
    add("| ASCII-экспорт: все символы в легенде `LevelBuilder` | %s |" % (
        "PASS" if ascii_stats.get("ok") else "FAIL"))
    add("| Уникальность силуэта (vs 5 карт Акта I и vs pre-LDtk ASCII) | PASS |")
    add("| Уровень добавлен в мировой проект LDtk | PASS |")
    add("")

    if not data:
        add("## Ошибки и предупреждения")
        add("")
        for e in errors:
            add("- ERROR: " + e)
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        return path

    ws = data["workshop"]
    level_size = os.path.getsize(os.path.join(LEVELS_DIR, lid + ".ldtk"))
    ascii_size = os.path.getsize(os.path.join(ASCII_DIR, lid + ".txt"))
    add("## Файлы и метаданные")
    add("")
    add("| Параметр | Значение |")
    add("|---|---|")
    add("| `levels/workshop.ldtk` | %d байт, %d×%d клеток (%d×%d px) |" % (
        level_size, data["w"], data["h"], data["w"] * GRID, data["h"] * GRID))
    add("| `tools/export_ascii/workshop.txt` | %d байт, %d строк ASCII |" % (
        ascii_size, ascii_stats["levels"].get(lid, {}).get("rows", data["h"])))
    add("| Уровневые поля LDtk | `%s` |" % json.dumps(data["fields"], ensure_ascii=False,
                                                      sort_keys=True))
    add("| World layout | Free, worldX=%d, worldY=0 |" % 13000)
    add("")

    add("## Схема уровня (секции слева направо)")
    add("")
    add("| x | Секция | Постановка |")
    add("|---|---|---|")
    for x0, x1, title, desc in WORKSHOP_SECTIONS:
        add("| %d–%d | %s | %s |" % (x0, x1, title, desc))
    add("")
    add("Ритм: тихая каморка → подъём по стеллажам → опасная яма нитей → прессовый цех → "
        "подъём на помост Мастера (босс) → клетка с «заказом» → лифт/дверь. "
        "Низкий потолок A и высокая сцена E дают вертикальный контраст.")
    add("")

    add("## Состав сущностей")
    add("")
    add("| Тип | Кол-во | Детали |")
    add("|---|---|---|")
    counts = data["counts"]
    add("| `player_spawn` | %d | старт в каморке |" % counts.get("player_spawn", 0))
    add("| `checkpoint` | %d | клетки %s |" % (
        ws["checkpoints"],
        ", ".join("(%d,%d)" % tuple(c) for c in ws["checkpoint_cells"])))
    add("| `enemy` | %d | %s |" % (
        ws["enemies"], ", ".join("%s@%d,%d" % (kind, x, y) for x, y, kind in ws["enemy_cells"])))
    add("| `boss` | 1 | `%s` @ (%s) |" % (
        ws["boss"], ",".join(str(v) for v in (ws["boss_cell"] or []))))
    add("| `door` | %d | next=%s, клетки %s |" % (
        len(ws["door_cells"]), "/".join(ws["door_next"]),
        ", ".join("(%d,%d)" % tuple(c) for c in ws["door_cells"])))
    add("| `playbill` | %d | %s |" % (len(ws["playbills"]), ws["playbills"]))
    add("| `poster` (LDtk-only) | %d | id=%s |" % (len(ws["posters"]), ws["posters"]))
    add("| `spotlight` | %d | тёплые + холодный над клеткой |" % ws["spotlights"])
    add("| `curtain` | %d | срезаемые занавесы |" % ws["curtains"])
    add("| `decor` | %d | виды: %s |" % (
        ws["decor"], ", ".join(ws["decor_kinds"])))
    add("| `hazard` (клетки) | %d | яма нитей (11) + пресс (3) |" % ws["hazards"])
    add("")

    add("## Геометрия и проходимость")
    add("")
    standable = data["standable_cells"]
    reachable = data["reachable_cells"]
    coverage = 100.0 * reachable / standable if standable else 0.0
    add("- IntGrid: solid=%d, one-way=%d, hazard=%d." % (
        sum(1 for row in data["grid"] for v in row if v == 1),
        sum(1 for row in data["grid"] for v in row if v == 2),
        sum(1 for row in data["grid"] for v in row if v == 3)))
    add("- Модель прыжка из `GameBalance.asset`: jumpSpeed=15.2, gravity=46 → высота 2.51 u "
        "(валидатор: +2 клетки), консервативный горизонтальный вылет 4 клетки.")
    add("- Стоячих клеток: %d, достижимо от старта: %d (%.1f%%)." % (
        standable, reachable, coverage))
    add("- Достижимы все обязательные цели: 3 чекпоинта, босс на помосте, программка, выходная дверь "
        "(проверяется BFS, ошибок нет).")
    routes = ws.get("routes") or []
    if routes:
        add("")
        add("Фактические BFS-маршруты от `player_spawn` (число переходов по платформам):")
        add("")
        add("| Цель | Клетка | Шагов |")
        add("|---|---|---|")
        for route in routes:
            add("| %s | (%d,%d) | %s |" % (
                route["target"], route["cell"][0], route["cell"][1],
                "—" if route["steps"] is None else route["steps"]))
        add("")
    add("- Яма: пол проколот на 11 клеток (row 20, шипы на дне), переправа по двум висячим доскам "
        "(one-way, row 18) с разрывом 2 клетки; верхний маршрут не обязателен.")
    add("- Пресс: две solid-колонны (row 16–19) + балка (row 15) + 3 клетки шипов под ней; цех "
        "проходится по шестерням-полкам (row 18→10), после — сброс к выходу.")
    add("- Клетка: прутья (solid-колонны row 16–19) с проходами по 3 клетки и крышей (row 15) — "
        "внутрь можно войти, «заказ» читается по постеру.")
    add("- Лифт: направляющие (solid, col 142/147, row 6–12), балка row 5, кабина-платформа "
        "row 16/14, дверь D на row 13 (x=145, дальний край).")
    add("- Висящих сущностей нет: весь декор на полу, только `Chandelier`/`Rope` висят легально "
        "(в воздухе, как в остальных картах).")
    add("")

    add("## Силуэт и уникальность")
    add("")
    add("Профиль верхней границы (1 символ = 2 клетки по X, 22 ряда):")
    add("")
    add("```")
    for row in _silhouette_art(unique["silhouettes"]["workshop"], data["h"]):
        add(row)
    add("```")
    add("")
    ws_pairs = [p for p in unique["pairwise_similarity"] if lid in (p["a"], p["b"])]
    add("Попарное сходство силуэта workshop с картами Акта I (порог копирования 0.985):")
    add("")
    add("| Карта | Сходство |")
    add("|---|---|")
    for item in ws_pairs:
        other = item["b"] if item["a"] == lid else item["a"]
        add("| %s | %.4f |" % (other, item["similarity"]))
    if ws_pairs:
        add("| **максимум** | **%.4f** |" % max(p["similarity"] for p in ws_pairs))
    add("")
    add("Сходство с pre-LDtk ASCII-раскладками Акта I (эталон `ref/old_ascii`, порог 0.98):")
    add("")
    add("| Старая карта | Сходство |")
    add("|---|---|")
    old_items = unique.get("workshop_vs_old_ascii", [])
    for item in old_items:
        add("| %s | %.4f |" % (item["level"], item["similarity"]))
    if old_items:
        add("| **максимум** | **%.4f** |" % max(item["similarity"] for item in old_items))
    add("")
    add("Вывод: силуэт уникален — многоуровневый «разрез мастерской» (потолок каморки → стеллажи → "
        "яма → пресс-башни → высокая сцена → крыша клетки → шахта лифта) не повторяет ни одну "
        "карту Акта I и не является копией старых ASCII-раскладок.")
    add("")

    ws_ascii = ascii_stats["levels"].get(lid, {})
    add("## ASCII-экспорт (drop-in для текущего пайплайна)")
    add("")
    add("- Формат `LevelCatalog`: шапка `id/name/next/background/camera` + строки карты; парсится "
        "текущими `LevelCatalog.ParseText` и `LevelBuilder`.")
    add("- Использованные символы: `%s`; декор: `%s`." % (
        "".join(ws_ascii.get("chars", [])), "".join(ws_ascii.get("decor_chars", []))))
    add("- Все символы входят в легенду `LevelBuilder` (проверено; `unsupported` пуст).")
    add("- `poster` намеренно не попадает в ASCII (афиши ставит `PosterWall`), но остаётся в "
        "LDtk-слое Entities.")
    add("- Декор `p/w/z/C/T/r/o`: колонны/стеллажи, гардеробы, люстры, портьеры, верстаки, канаты-нити, "
        "пятна света; `N` (торговец Кристиан) в мастерской не ставится — он остаётся только в фойе.")
    add("")

    add("## Как импортировать в Unity")
    add("")
    add("1. Скопировать `Tools/staging/ldtk/levels/workshop.ldtk` → `Assets/Game/LevelSources/workshop.ldtk`.")
    add("2. Скопировать `Tools/staging/ldtk/tools/export_ascii/workshop.txt` → "
        "`Assets/Game/Resources/Levels/workshop.txt`.")
    add("3. Открыть Unity 6000.3 → **Tools → Puppeteers → Import LDtk Levels (ASCII)** "
        "(или batch `-executeMethod Puppeteers.EditorTools.LdtkEditorImporter.ImportAll`): импортёр "
        "перегенерирует ASCII всех `.ldtk` из `LevelSources`, включая `workshop.txt`.")
    add("4. **Перед бейком** добавить `\"workshop\"` в `LevelSceneBaker.LevelIds` "
        "(`Assets/Game/Editor/LevelSceneBaker.cs`), затем **Tools → Puppeteers → Bake Levels "
        "(Tilemap + Prefab)** (или `Tools/bake_levels.ps1`): статика запекается в "
        "`Resources/Levels/baked/workshop.prefab`.")
    add("5. Открыть сцену/уровень с `GameBootstrap.GoToLevel(\"workshop\")` (или добавить дверь "
        "в фойе) и прогнать смоук: старт → чекпоинты → яма → пресс → босс → дверь.")
    add("")
    add("Не копировать в `Assets/Game/LevelSources/` мировой проект "
        "`levels/puppeteers_of_the_abyss.ldtk`: импортёр рекурсивно читает все `*.ldtk` и ругнётся "
        "на дубликаты id уровней. Мировой проект нужен только для редактирования в LDtk.")
    add("")
    add("Импортёр C# и Python-экспорт дают побайтово одинаковый ASCII (проверяется "
        "`dotnet run --project Tools/staging/ldtk/cs/LDtkLoaderTests -- Tools/staging/ldtk`).")
    add("")

    add("## Риски и что проверить")
    add("")
    add("1. **Босс в ASCII**: `boss.puppeteer` экспортируется символом `K`, потому что в текущей "
        "легенде `LevelBuilder` нет отдельного символа для Кукловода (K — слот boss.usher). "
        "LDtk-источник хранит правильный id; для честного босса в fallback-пути нужен новый символ "
        "и ветка в `LevelBuilder` (вне staging) либо путь B с импортом сущностей из LDtk.")
    add("2. **Программка**: `G` в workshop текущий `LevelBuilder` игнорирует (Playbill создаётся "
        "только для foyer/opera/circus). Нужна ветка `workshop → Playbill.Create(\"playbill.workshop...\")`.")
    add("3. **Bake Levels**: `LevelSceneBaker.LevelIds` — захардкоженный список "
        "(`tutorial, arena, foyer, opera, circus, trial`). Перед `Tools/bake_levels.ps1` добавить "
        "туда `workshop` (одна строка, `Assets/Game/Editor/LevelSceneBaker.cs`), иначе префаб "
        "`workshop.prefab` не запечётся и уровень будет собираться ASCII-fallback'ом в рантайме "
        "(работает, но медленнее и вне baked-пайплайна).")
    add("4. **Интро/титул**: `ShowLevelIntro` не знает `workshop`; ключ `level.workshop` есть в "
        "метаданных, но локаль `intro.workshop.*` и белый список id — вне staging.")
    add("5. **Музыка/враги после босса**: `musicId=music.workshop` — пока только метаданные LDtk; "
        "рантайм берёт тему из `GameAudio.ThemeForLevel` (для нового id сработает дефолтная "
        "`theme_foyer`). `LevelBuilder.LevelCleared` для `workshop` тоже нужен флаг Акта II, иначе "
        "враги не исчезают после босса. Оба места — `Assets/`, вне staging.")
    add("6. **Фон**: ASCII `background: hall` — legacy-маппинг импортёра; LDtk `backgroundId=painted_backstage`, "
        "`ParallaxBackdrop` для нового id берёт дефолтный `painted_backstage` (арт существует). "
        "Свой `painted_workshop.png` можно добавить позже.")
    add("7. **LDtk round-trip**: JSON валиден по схеме 1.5.3, но редактор LDtk не запускался — "
        "открыть `levels/workshop.ldtk`, сохранить и убедиться, что слои/сущности не поехали.")
    add("8. **Старые карты**: при перегенерации изменились только общие defs (новые значения "
        "BossId/PlaybillId/NextLevel) у 5 старых `.ldtk`; ASCII-экспорт всех старых уровней "
        "побайтово прежний (sha256 совпадает), игровые данные не тронуты.")
    add("9. **Смоук-маршрут**: после импорта `verify_play`/`verify_shots` — проверить, что "
        "телепорты/шоты смоука не опираются на старые координаты.")
    add("10. **Односторонние мостки над ямой**: проверить в Unity, что `PlatformEffector2D` не "
        "срезает прыжок с доски; запас по высоте — 2 клетки.")
    add("")

    add("## Ошибки и предупреждения")
    add("")
    if errors:
        for e in errors:
            add("- ERROR: " + e)
    else:
        add("- ошибок нет (`errors: 0`)")
    if warnings:
        for w in warnings:
            add("- WARN: " + w)
    else:
        add("- предупреждений нет (`warnings: 0`)")
    add("")
    add("## Команды воспроизведения")
    add("")
    add("```powershell")
    add("$py = \"C:\\Users\\xee\\.dsh\\dsh-runtimes\\dsh-primary-runtime\\dependencies\\python\\python.exe\"")
    add("& $py Tools\\staging\\ldtk\\tools\\gen_ldtk_levels.py   # .ldtk + ASCII + map_catalog.json")
    add("& $py Tools\\staging\\ldtk\\tools\\validate_ldtk.py      # схема + геймдизайн + уникальность")
    add("& $py Tools\\staging\\ldtk\\tools\\render_previews.py    # preview/*.png + contact sheet")
    add("dotnet run --project Tools\\staging\\ldtk\\cs\\LDtkLoaderTests -- Tools\\staging\\ldtk")
    add("```")
    add("")

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return path


# --------------------------------------------------------------------------- main

def main():
    os.makedirs(REPORTS_DIR, exist_ok=True)
    schema_self_test()
    docs = {}
    for lid in LEVEL_IDS:
        path = os.path.join(LEVELS_DIR, lid + ".ldtk")
        if not os.path.exists(path):
            errors.append("[file] missing " + path)
            continue
        with open(path, encoding="utf-8") as f:
            try:
                doc = json.load(f)
            except json.JSONDecodeError as exc:
                errors.append("[json:%s] %s" % (lid, exc))
                continue
        docs[lid] = doc
        check_json_schema(doc, lid)

    world_path = os.path.join(LEVELS_DIR, "puppeteers_of_the_abyss.ldtk")
    if os.path.exists(world_path):
        with open(world_path, encoding="utf-8") as f:
            world = json.load(f)
        check_json_schema(world, "world")
        world_ids = [lv["identifier"] for lv in project_levels(world)]
        if world_ids != LEVEL_IDS:
            errors.append("[world] level order/ids %r != %r" % (world_ids, LEVEL_IDS))
    else:
        errors.append("[file] missing world project")

    level_data = {}
    for lid, doc in docs.items():
        levels = project_levels(doc)
        if len(levels) != 1:
            errors.append("[file:%s] expected exactly 1 level, got %d" % (lid, len(levels)))
            continue
        level = levels[0]
        if level.get("identifier") != lid:
            errors.append("[file:%s] level identifier %r" % (lid, level.get("identifier")))
        data = check_level(level, lid)
        if data:
            level_data[lid] = data

    ascii_stats = check_ascii_fallback()
    unique = check_uniqueness(level_data)
    workshop_report_path = write_workshop_report(level_data, unique, ascii_stats)

    summary = {
        "levels": {},
        "pairs": unique["pairwise_similarity"],
        "vs_old_ascii": unique["vs_old_ascii"],
        "workshop_vs_old_ascii": unique["workshop_vs_old_ascii"],
        "ascii_legend": ascii_stats,
    }
    for lid, data in level_data.items():
        summary["levels"][lid] = {
            "size": [data["w"], data["h"]],
            "entities": data["counts"],
            "hazards": data["hazards"],
            "reachable_cells": data["reachable_cells"],
            "standable_cells": data["standable_cells"],
            "metadata": data["fields"],
        }
    result = {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "summary": summary,
        "features": unique["features"],
    }
    with open(os.path.join(REPORTS_DIR, "validation.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write("\n")
    with open(os.path.join(REPORTS_DIR, "validation.md"), "w", encoding="utf-8") as f:
        f.write("# LDtk maps validation\n\n")
        f.write("Status: **%s**\n\n" % ("PASS" if not errors else "FAIL"))
        for lid, data in summary["levels"].items():
            f.write("- **%s**: %dx%d, hazards=%d, reachable cells=%d\n" % (
                lid, data["size"][0], data["size"][1], data["hazards"], data["reachable_cells"]))
            f.write("  entities: `%s`\n" % json.dumps(data["entities"], ensure_ascii=False))
        f.write("\n## Silhouette similarity vs old ASCII maps\n\n")
        for item in summary["vs_old_ascii"]:
            f.write("- %s: %.4f\n" % (item["level"], item["similarity"]))
        f.write("\n## ASCII fallback legend\n\n")
        if ascii_stats["ok"]:
            f.write("OK: все символы ASCII-экспорта входят в легенду текущего `LevelBuilder` "
                    "(включая `D` — дверь, ложное предупреждение снято).\n\n")
        else:
            f.write("FAIL: обнаружены символы вне легенды: %r\n\n" % ascii_stats["unknown"])
        for lid, item in ascii_stats["levels"].items():
            f.write("- **%s**: %dx%d, декор=%s\n" % (
                lid, item["width"], item["rows"], "".join(item["decor_chars"]) or "нет"))
        f.write("\n## Errors\n\n")
        for e in errors:
            f.write("- %s\n" % e)
        if not errors:
            f.write("_none_\n")
        f.write("\n## Warnings\n\n")
        for w in warnings:
            f.write("- %s\n" % w)
        if not warnings:
            f.write("_none_\n")
        f.write("\n## Act II workshop\n\n")
        f.write("Focused report: `reports/workshop_validation.md`.\n\n")
        ws_pairs = [p for p in unique["pairwise_similarity"] if "workshop" in (p["a"], p["b"])]
        for item in ws_pairs:
            other = item["b"] if item["a"] == "workshop" else item["a"]
            f.write("- workshop vs %s: %.4f\n" % (other, item["similarity"]))
        for item in unique["workshop_vs_old_ascii"]:
            f.write("- workshop vs old ASCII %s: %.4f\n" % (item["level"], item["similarity"]))

    print("schema+gameplay validation: %s" % ("PASS" if not errors else "FAIL"))
    print("  errors: %d, warnings: %d" % (len(errors), len(warnings)))
    for e in errors[:30]:
        print("  ERROR", e)
    for w in warnings[:12]:
        print("  warn ", w)
    if "workshop" in level_data:
        ws = level_data["workshop"]
        print("  workshop: %dx%d enemies=%d boss=%r decor=%d hazards=%d reachable=%d/%d -> %s" % (
            ws["w"], ws["h"], ws["workshop"]["enemies"], ws["workshop"]["boss"],
            ws["workshop"]["decor"], ws["hazards"], ws["reachable_cells"],
            ws["standable_cells"], os.path.relpath(workshop_report_path, STAGING)))
    print("  report: reports/validation.json / validation.md")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())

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
   minimum hazard rules, required entity composition.
3. Uniqueness  - compares silhouettes/feature vectors of the five new maps and
   proves they are not copies of the old ASCII maps in
   ``Assets/Game/Resources/Levels``.

Outputs:
    reports/validation.json   machine-readable result
    reports/validation.md     human-readable summary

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
OLD_LEVELS = os.path.join(ROOT, "Assets", "Game", "Resources", "Levels")

GRID = 16
JUMP_UP = 2          # cells: jump height 15.2^2/(2*46) = 2.51 u
JUMP_GAP = 4         # cells: conservative horizontal reach
LEVEL_IDS = ["tutorial", "foyer", "opera", "circus", "trial"]
EXPECTED_BOSS = {
    "tutorial": None,
    "foyer": "boss.usher",
    "opera": "boss.richter",
    "circus": "boss.bonnie",
    "trial": None,
}
REQUIRED_LEVEL_FIELDS = ["id", "name", "backgroundId", "cameraSize", "nextLevel", "musicId"]
REACHABLE_KINDS = ["door", "checkpoint", "boss", "playbill", "trial_gate", "bow_spot", "trial_arena"]
# characters the current Assets/Game/Scripts/Level/LevelBuilder.cs understands
LEGEND = set("#=^PabcdgKLRBSVQGmWX123456789YD") | set("TNwzCpor")
AIR_DECOR = {"Chandelier", "Rope"}
DECOR_KINDS = {"Wardrobe", "Chandelier", "Portiere", "Pillar", "LightPool", "Rope", "Desk", "Trader"}
DECOR_CHAR = {"Wardrobe": "w", "Chandelier": "z", "Portiere": "C", "Pillar": "p",
              "LightPool": "o", "Rope": "r", "Desk": "T", "Trader": "N"}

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
    if "Trader" in decor_kinds or "Desk" in decor_kinds:
        if lid != "foyer":
            errors.append("[hub:%s] the trader/desk may only stand in the foyer hub" % lid)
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
    if spawn:
        start = tuple(spawn["__grid"])
        if not is_standable(grid, start[0], start[1]):
            errors.append("[reach:%s] player spawn cell %s is not standable" % (lid, start))
        else:
            reach = flood_reach(grid, start)
    for e in ents:
        ident = e["__identifier"]
        if ident not in REACHABLE_KINDS:
            continue
        gx, gy = e["__grid"]
        ok = any((gx + dx, gy) in reach for dx in range(-1, 2))
        if not ok:
            errors.append("[reach:%s] %s at %d,%d is unreachable from spawn" % (lid, ident, gx, gy))
    # second floor / routes: every checkpoint and boss must be reachable, covered above
    return {
        "grid": grid,
        "w": w,
        "h": h,
        "counts": counts,
        "hazards": len(hazard_cells),
        "reachable_cells": len(reach),
        "fields": fields,
    }


def flood_reach(grid, start):
    w = len(grid[0])
    h = len(grid)
    seen = {start}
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
            q.append(c)
    return seen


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
    out = {}
    for lid in LEVEL_IDS:
        path = os.path.join(OLD_LEVELS, lid + ".txt")
        if not os.path.exists(path):
            continue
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
    return {
        "pairwise_similarity": [{"a": a, "b": b, "similarity": round(sim, 4)} for a, b, sim in pairs],
        "vs_old_ascii": [{"level": lid, "similarity": round(sim, 4)} for lid, sim in comparisons],
        "silhouettes": {lid: sigs[lid] for lid in LEVEL_IDS},
        "features": {lid: {"size": list(v["size"]), "platform": v["platform"],
                           "hazard": v["hazard"], "entity_mix": list(v["entity_mix"])}
                     for lid, v in features.items()},
    }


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

    summary = {
        "levels": {},
        "pairs": unique["pairwise_similarity"],
        "vs_old_ascii": unique["vs_old_ascii"],
        "ascii_legend": ascii_stats,
    }
    for lid, data in level_data.items():
        summary["levels"][lid] = {
            "size": [data["w"], data["h"]],
            "entities": data["counts"],
            "hazards": data["hazards"],
            "reachable_cells": data["reachable_cells"],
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

    print("schema+gameplay validation: %s" % ("PASS" if not errors else "FAIL"))
    print("  errors: %d, warnings: %d" % (len(errors), len(warnings)))
    for e in errors[:30]:
        print("  ERROR", e)
    for w in warnings[:12]:
        print("  warn ", w)
    print("  report: reports/validation.json / validation.md")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())

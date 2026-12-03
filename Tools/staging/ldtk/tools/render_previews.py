#!/usr/bin/env python3
"""Render PNG previews of the staged LDtk maps.

This intentionally reads the exported ``levels/*.ldtk`` files (not the Python map
builders): it exercises the same data path the Unity loader will use - IntGrid
layer + Entities layer + level fieldInstances.

Outputs:
    preview/<id>.png          one readable map render per location
    preview/contact_sheet.png all six maps stacked

Run with a Python that has Pillow (the bundled DSH runtime does):
    python Tools/staging/ldtk/tools/render_previews.py
"""

import json
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
STAGING = os.path.dirname(HERE)
LEVELS_DIR = os.path.join(STAGING, "levels")
OUT_DIR = os.path.join(STAGING, "preview")
ATLAS = os.path.join(STAGING, "art", "puppeteers_tiles.png")
ROOT = os.path.abspath(os.path.join(STAGING, "..", "..", ".."))
BACKGROUNDS = {
    "tutorial": "painted_backstage.png",
    "foyer": "painted_foyer.png",
    "opera": "painted_opera.png",
    "circus": "painted_circus.png",
    "trial": "painted_trial.png",
    "workshop": "painted_backstage.png",
}
ENV = os.path.join(ROOT, "Assets", "Game", "Resources", "Art", "env")

PX = 12
ENTITY_COLORS = {
    "player_spawn": (242, 209, 107),
    "enemy": (198, 96, 90),
    "boss": (179, 58, 58),
    "checkpoint": (240, 169, 74),
    "door": (140, 107, 177),
    "playbill": (216, 192, 138),
    "spotlight": (232, 196, 106),
    "curtain": (122, 62, 92),
    "trial_gate": (106, 166, 200),
    "bow_spot": (224, 208, 160),
    "poster": (201, 183, 154),
    "trap": (154, 127, 176),
    "tutorial_zone": (127, 200, 160),
    "trial_arena": (200, 160, 90),
    "decor": (184, 168, 136),
}
DECOR_STYLE = {
    "Wardrobe": ("w", (154, 122, 92)),
    "Chandelier": ("z", (232, 184, 74)),
    "Portiere": ("C", (122, 62, 92)),
    "Pillar": ("p", (176, 168, 176)),
    "LightPool": ("o", (232, 196, 106)),
    "Rope": ("r", (154, 138, 112)),
    "Desk": ("T", (168, 122, 74)),
    "Trader": ("N", (216, 184, 106)),
}
LABELS = {
    "player_spawn": "P", "enemy": "E", "boss": "BOSS", "checkpoint": "CP",
    "door": "DOOR", "playbill": "PB", "spotlight": "SPOT", "curtain": "CURT",
    "trial_gate": "GATE", "bow_spot": "BOW", "poster": "POSTER", "trap": "TRAP",
    "tutorial_zone": "Z", "trial_arena": "ARENA",
}


def load_font(size):
    for name in ("consola.ttf", "arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def level_layers(level):
    return {layer["__identifier"]: layer for layer in level.get("layerInstances") or []}


def field(entity, name, default=None):
    for fi in entity.get("fieldInstances") or []:
        if fi["__identifier"] == name:
            return fi["__value"]
    return default


def render_level(path):
    with open(path, encoding="utf-8") as f:
        project = json.load(f)
    level = project["levels"][0]
    lid = level["identifier"]
    layers = level_layers(level)
    cols = layers["Collisions"]["__cWid"]
    rows = layers["Collisions"]["__cHei"]
    csv = layers["Collisions"]["intGridCsv"]
    w, h = cols * PX, rows * PX + 34
    img = Image.new("RGB", (w, h), (18, 16, 26))

    # painted backdrop, dimmed, as the atmosphere layer
    bg_file = os.path.join(ENV, BACKGROUNDS.get(lid, ""))
    if os.path.exists(bg_file):
        bg = Image.open(bg_file).convert("RGB").resize((w, h), Image.LANCZOS)
        img = Image.blend(img, bg, 0.32)

    atlas = Image.open(ATLAS).convert("RGBA")
    tiles = []
    for i in range(3):
        tile = atlas.crop((i * 16, 0, (i + 1) * 16, 16)).resize((PX, PX), Image.NEAREST)
        tiles.append(tile)
    tile_for_value = {1: tiles[0], 2: tiles[1], 3: tiles[2]}
    for y in range(rows):
        for x in range(cols):
            value = csv[y * cols + x]
            if value in tile_for_value:
                img.paste(tile_for_value[value], (x * PX, y * PX))

    draw = ImageDraw.Draw(img, "RGBA")
    font = load_font(9)
    for entity in layers["Entities"]["entityInstances"]:
        ident = entity["__identifier"]
        gx, gy = entity["__grid"]
        color = ENTITY_COLORS.get(ident, (255, 255, 255))
        x0, y0 = gx * PX, gy * PX
        if ident == "decor":
            kind = field(entity, "kind", "")
            label, color = DECOR_STYLE.get(kind, ("?", (184, 168, 136)))
            draw.text((x0 + PX // 2, y0 + PX // 2), label, fill=color + (255,), font=font, anchor="mm")
            continue
        ew = max(PX, entity["width"] // 16 * PX)
        eh = max(PX, entity["height"] // 16 * PX)
        draw.rectangle([x0 - ew // 2 + PX // 2, y0 - eh + PX, x0 + ew // 2 + PX // 2, y0 + PX - 1],
                       outline=color, width=2)
        if ident == "boss":
            label = "BOSS:" + str(field(entity, "id", "")).split(".")[-1].upper()
        elif ident == "enemy":
            label = "E:" + str(field(entity, "kind", ""))[:4]
        else:
            label = LABELS.get(ident, ident[:4])
        draw.text((x0 + PX // 2, y0 - eh + PX), label, fill=color + (255,), font=font, anchor="mm")

    # header strip + legend
    draw.rectangle([0, 0, w, 26], fill=(12, 10, 18, 220))
    title_font = load_font(14)
    fields = {fi["__identifier"]: fi["__value"] for fi in level.get("fieldInstances") or []}
    draw.text((8, 5), "%s  %dx%d  cam %.1f  next:%s  music:%s" % (
        lid.upper(), cols, rows, fields.get("cameraSize", 0), fields.get("nextLevel", ""),
        fields.get("musicId", "")), fill=(235, 228, 210), font=title_font)
    counts = {}
    for entity in layers["Entities"]["entityInstances"]:
        counts[entity["__identifier"]] = counts.get(entity["__identifier"], 0) + 1
    counts_text = "  ".join("%s=%d" % (k, v) for k, v in sorted(counts.items()))
    draw.text((8, h - 13), counts_text, fill=(170, 165, 180), font=font)
    return img, lid


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    shots = []
    for lid in ["tutorial", "foyer", "opera", "circus", "trial", "workshop"]:
        path = os.path.join(LEVELS_DIR, lid + ".ldtk")
        img, _ = render_level(path)
        out = os.path.join(OUT_DIR, lid + ".png")
        img.save(out)
        shots.append((lid, img))
        print("preview:", os.path.relpath(out, STAGING), img.size)

    width = max(img.width for _lid, img in shots)
    height = sum(img.height + 8 for _lid, img in shots)
    sheet = Image.new("RGB", (width, height), (10, 9, 14))
    y = 0
    for _lid, img in shots:
        sheet.paste(img, (0, y))
        y += img.height + 8
    sheet.save(os.path.join(OUT_DIR, "contact_sheet.png"))
    print("contact sheet:", os.path.relpath(os.path.join(OUT_DIR, "contact_sheet.png"), STAGING),
          sheet.size)


if __name__ == "__main__":
    main()

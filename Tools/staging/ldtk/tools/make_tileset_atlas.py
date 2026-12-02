"""Builds the staging LDtk tileset atlas from the game's real env textures.

The atlas is only a map-editor preview artifact: LDtk needs square tiles to draw a
Tiles layer. Each tile is a 16x16 downscale of an existing game texture, so the
LDtk map preview uses the same visual language as the runtime:

    0 = env/wall    (solid floor / wall)
    1 = env/plank   (one-way platform)
    2 = env/spikes  (hazard)

Run with a Python that has Pillow (the bundled DSH runtime does):
    python Tools/staging/ldtk/tools/make_tileset_atlas.py
"""

import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
STAGING = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(STAGING, "..", "..", ".."))
ART = os.path.join(ROOT, "Assets", "Game", "Resources", "Art", "env")

TILE = 16
SOURCES = [
    ("env/wall", "wall.png", "#5A5E6B"),
    ("env/plank", "plank.png", "#8A6A4A"),
    ("env/spikes", "spikes.png", "#9AA0AE"),
]


def split_into_columns(img, count, tile):
    """Crop the image into `count` tiles of `tile` px width, keeping full height."""
    w, h = img.size
    columns = []
    for i in range(count):
        x0 = int(i * w / count)
        x1 = int((i + 1) * w / count)
        columns.append(img.crop((x0, 0, x1, h)))
    return columns


def main():
    out_dir = os.path.join(STAGING, "art")
    os.makedirs(out_dir, exist_ok=True)
    atlas = Image.new("RGBA", (TILE * len(SOURCES), TILE), (28, 26, 36, 255))
    for i, (_name, filename, fallback) in enumerate(SOURCES):
        path = os.path.join(ART, filename)
        if os.path.exists(path):
            img = Image.open(path).convert("RGBA")
            # take the middle column chunk so the tile keeps the texture motif
            parts = split_into_columns(img, 4, TILE)
            tile = parts[1] if len(parts) > 1 else parts[0]
            tile = tile.resize((TILE, TILE), Image.LANCZOS)
        else:
            tile = Image.new("RGBA", (TILE, TILE), fallback)
        atlas.paste(tile, (i * TILE, 0))

    out = os.path.join(out_dir, "puppeteers_tiles.png")
    atlas.save(out)
    print("tileset atlas:", out, atlas.size)


if __name__ == "__main__":
    main()

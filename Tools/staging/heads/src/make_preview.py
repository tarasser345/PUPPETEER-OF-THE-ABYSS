#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build validation + preview sheets for the staged heads.

Never writes outside Tools/staging/heads/.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
PREVIEW = OUT / "preview"
ROOT = OUT.parents[2]
TORSO = ROOT / "Assets" / "Game" / "Resources" / "Art" / "player" / "torso.png"

sys.path.insert(0, str(HERE))

BG = (18, 22, 31, 255)          # Palette.deep blended toward ink
BG2 = (12, 14, 20, 255)
INK = (10, 12, 16, 255)
BONE = (217, 205, 184, 255)
AMBER = (224, 164, 92, 255)
GOLD = (176, 138, 62, 255)
WINE = (110, 36, 48, 255)

ORDER = [
    "usher", "porter", "conductor", "violinist", "chandelier", "juggler",
    "clown", "warden", "judge", "trainee", "boss", "player_final",
]

# Head-to-torso mounting: head pivot = bottom-centre; in PuppetRig the head sits
# at torso-local y = NeckY = 0.74 while the torso sprite is 208 px = 0.8125 u tall.
HEAD_BOTTOM_OVER_TORSO = (0.8125 - 0.74) * 256.0      # = 18.56 px overlap


def label_font(size=11):
    # Use a system font for Cyrillic labels (the staging pass ships no fonts).
    for p in (r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf",
              r"C:\Windows\Fonts\tahoma.ttf", r"C:\Windows\Fonts\DejaVuSans.ttf"):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def load_head(name):
    p = OUT / ("head_" + name + ".png")
    return Image.open(p).convert("RGBA") if p.exists() else None


def head_meta():
    meta_path = OUT / "manifest.json"
    if meta_path.exists():
        return json.loads(meta_path.read_text(encoding="utf-8"))
    return {"heads": []}


def _dark_bg(w, h, top=BG, bottom=BG2):
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    top_a = np.asarray(top, dtype=np.float32)
    bot_a = np.asarray(bottom, dtype=np.float32)
    col = (top_a * (1 - t) + bot_a * t)                      # (h, 1, 4)
    arr = np.broadcast_to(col, (h, w, 4)).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def sheet_heads_row():
    """All heads in one row with labels (the requested contact sheet)."""
    cell_w, pad = 176, 8
    w = cell_w * len(ORDER) + 2 * pad
    h = 236
    sheet = _dark_bg(w, h)
    d = ImageDraw.Draw(sheet)
    d.rectangle([pad - 2, 6, w - pad + 1, h - 8], outline=(40, 48, 62, 255), width=1)
    d.text((pad + 2, 10), "PUPPETEERS OF THE ABYSS - heads pass / Tools/staging/heads",
           font=label_font(13), fill=BONE)
    for i, name in enumerate(ORDER):
        img = load_head(name)
        x = pad + i * cell_w + (cell_w - 160) // 2
        y = 34
        if img is not None:
            # 1px checkered floor shadow, then the head
            sheet.alpha_composite(img, (x, y))
        d.text((pad + i * cell_w + 8, 202), "head_" + name, font=label_font(11),
               fill=AMBER if img is not None else (150, 90, 80, 255))
        meta = {m["id"]: m for m in head_meta().get("heads", [])}
        ru = meta.get("head_" + name, {}).get("whoRu", "")
        d.text((pad + i * cell_w + 8, 216), ru[:22], font=label_font(10), fill=(150, 142, 126, 255))
    sheet.save(PREVIEW / "contact_sheet.png")
    print("wrote preview/contact_sheet.png", sheet.size)
    return sheet


def sheet_readability():
    """Heads at 1x, 0.6x, 0.4x, 0.25x (in-game silhouette test) on dark bg."""
    scales = (1.0, 0.6, 0.4, 0.25)
    cell_w, pad = 140, 10
    row_h = 58 + 34
    w = cell_w * len(ORDER) + 2 * pad
    h = 30 + row_h * len(scales) + 18
    sheet = _dark_bg(w, h)
    d = ImageDraw.Draw(sheet)
    d.text((pad + 2, 7), "SILHOUETTE / READABILITY (1x  0.6x  0.4x  0.25x of 160px)",
           font=label_font(13), fill=BONE)
    for r, sc in enumerate(scales):
        size = max(8, int(round(160 * sc)))
        y = 30 + r * row_h + (52 - size) // 2 + 4
        # a warm spotlight patch behind each head like the game's stage light
        for i, name in enumerate(ORDER):
            cx = pad + i * cell_w + cell_w // 2
            sw = int(size * 0.88) + 12
            spot = Image.new("RGBA", (sw, sw), (0, 0, 0, 0))
            sd = ImageDraw.Draw(spot)
            sd.ellipse([0, 0, spot.width - 1, spot.height - 1], fill=(72, 46, 26, 48))
            sheet.alpha_composite(spot, (cx - spot.width // 2,
                                         30 + r * row_h + 6 + (52 - size) // 2))
        for i, name in enumerate(ORDER):
            img = load_head(name)
            if img is None:
                continue
            im = img.resize((size, size), Image.Resampling.LANCZOS)
            x = pad + i * cell_w + (cell_w - size) // 2
            sheet.alpha_composite(im, (x, y))
        d.text((w - 52, 30 + r * row_h + row_h - 16), f"{int(sc*160)} px",
               font=label_font(10), fill=(140, 130, 116, 255))
    for i, name in enumerate(ORDER):
        x = pad + i * cell_w + 4
        d.text((x, h - 14), name[:14], font=label_font(9), fill=(150, 142, 126, 255))
    sheet.save(PREVIEW / "contact_sheet_ingame.png")
    print("wrote preview/contact_sheet_ingame.png", sheet.size)
    return sheet


TORSO_PASTE_Y = 196          # row where the torso's top edge sits in the preview cell
PREVIEW_CELL = (160, 404)    # torso 208 + head room above


def over_torso(head: Image.Image, torso: Image.Image, head_scale: float,
               canvas=PREVIEW_CELL, torso_y=TORSO_PASTE_Y):
    """Return a preview cell with the head mounted exactly as in PuppetRig.

    Head bottom (pivot) sits HEAD_BOTTOM_OVER_TORSO px below the torso's top
    edge; headScale only grows the head upward/outward around that pivot.
    """
    cell = Image.new("RGBA", canvas, (0, 0, 0, 0))
    cell.alpha_composite(torso, (0, torso_y))
    w, h = head.size
    size = (int(round(w * head_scale)), int(round(h * head_scale)))
    hs = head.resize(size, Image.Resampling.LANCZOS)
    x = (canvas[0] - hs.width) // 2
    y = int(round(torso_y + HEAD_BOTTOM_OVER_TORSO - hs.height))
    if y < 0:
        y = 0
    cell.alpha_composite(hs, (x, y))
    return cell


def load_torso(costume_id):
    """Costume torso if staged, else the base player torso (same 160x208 canvas)."""
    if costume_id:
        p = ROOT / "Assets" / "Game" / "Resources" / "Art" / "costumes" / costume_id / "torso.png"
        if p.exists():
            return Image.open(p).convert("RGBA")
    return Image.open(TORSO).convert("RGBA")


def sheet_torso_join(manifest):
    """Heads on their costume torsos, using the recommended headScale -> neck QA."""
    metas = {m["id"]: m for m in manifest.get("heads", [])}
    cols, cell_w, cell_h = 6, 118, 292
    rows = 2
    pad = 12
    w = pad * 2 + cols * cell_w
    h = 54 + rows * cell_h
    sheet = _dark_bg(w, h)
    d = ImageDraw.Draw(sheet)
    d.text((pad, 10), "TORSO JOIN - head mounted over its costume torso at recommended headScale",
           font=label_font(12), fill=BONE)
    d.text((pad, 26), "neck stem overlaps the torso collar by 18.6 px (same pivot as player/head.png)",
           font=label_font(9), fill=(150, 142, 126, 255))
    for i, name in enumerate(ORDER):
        head = load_head(name)
        if head is None:
            continue
        meta = metas.get("head_" + name, {})
        hs = float(meta.get("headScaleRecommendation", 1.0))
        torso = load_torso(meta.get("costumeId"))
        cell = over_torso(head, torso, hs)
        view = cell.resize((99, 250), Image.Resampling.LANCZOS)
        col, row = i % cols, i // cols
        x = pad + col * cell_w + (cell_w - 99) // 2
        y = 46 + row * cell_h
        # warm floor shadow
        sh = Image.new("RGBA", (99, 18), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.ellipse([8, 2, 91, 15], fill=(0, 0, 0, 95))
        sheet.alpha_composite(sh, (x, y + 236))
        sheet.alpha_composite(view, (x, y))
        d.text((x - 2, y + 252), "head_" + name, font=label_font(9), fill=AMBER)
        d.text((x - 2, y + 263), f"x{hs:.2f}  {meta.get('costumeId', '')}",
               font=label_font(8), fill=(150, 142, 126, 255))
    sheet.save(PREVIEW / "torso_join_lineup.png")
    print("wrote preview/torso_join_lineup.png", sheet.size)
    return sheet


def sheet_neck_closeup(manifest):
    """4x zoom on the neck/collar junction of every head -> no gap, no seam."""
    metas = {m["id"]: m for m in manifest.get("heads", [])}
    cols, cell_w, cell_h = 6, 258, 250
    rows = 2
    pad = 12
    w = pad * 2 + cols * cell_w
    h = 50 + rows * cell_h
    sheet = _dark_bg(w, h)
    d = ImageDraw.Draw(sheet)
    d.text((pad, 10), "NECK JOIN (2.2x zoom) - head bottom + costume collar",
           font=label_font(12), fill=BONE)
    d.text((pad, 26), "check: dark neck runs behind the collar, no transparent seam, no shift",
           font=label_font(9), fill=(150, 142, 126, 255))
    for i, name in enumerate(ORDER):
        head = load_head(name)
        if head is None:
            continue
        meta = metas.get("head_" + name, {})
        hs = float(meta.get("headScaleRecommendation", 1.0))
        torso = load_torso(meta.get("costumeId"))
        cell = over_torso(head, torso, hs)
        crop = cell.crop((22, TORSO_PASTE_Y - 26, 138, TORSO_PASTE_Y + 78))
        crop = crop.resize((int(crop.width * 2.2), int(crop.height * 2.2)),
                           Image.Resampling.LANCZOS)
        col, row = i % cols, i // cols
        x = pad + col * cell_w + (cell_w - crop.width) // 2
        y = 46 + row * cell_h
        sheet.alpha_composite(crop, (x, y))
        d.text((x, y + crop.height + 4), "head_" + name, font=label_font(9), fill=AMBER)
        d.text((x, y + crop.height + 15), f"x{hs:.2f} on {meta.get('costumeId', '')}",
               font=label_font(8), fill=(150, 142, 126, 255))
    sheet.save(PREVIEW / "neck_closeup.png")
    print("wrote preview/neck_closeup.png", sheet.size)
    return sheet


def build_all():
    PREVIEW.mkdir(parents=True, exist_ok=True)
    manifest = head_meta()
    sheet_heads_row()
    sheet_readability()
    sheet_torso_join(manifest)
    sheet_neck_closeup(manifest)


if __name__ == "__main__":
    build_all()

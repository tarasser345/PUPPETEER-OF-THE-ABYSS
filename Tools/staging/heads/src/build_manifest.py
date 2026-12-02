#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate the staged heads and write manifest.json.

Checks (PIL / numpy):
  * 160x160, RGBA
  * alpha channel present; opaque share (alpha > 200) inside 25..75 %
  * bottom-centre neck is a solid, centred, flat plug (P.Head = 0.5, 0):
    - alpha at (80, 159) == 255
    - the opaque run in the last row is >= 26 px and centred within +-2 px of x=80
    - the bottom 10 rows are opaque at x=80
  * transparent corners, sprite touches the bottom edge, no content outside canvas
  * palette proximity: share of opaque pixels within 40 RGB-distance of a
    Palette.cs colour (the watercolour pass blends colours, so this is a
    sanity check, not a hard gate).

Only writes inside Tools/staging/heads/.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
ROOT = OUT.parents[2]
PLAYER = ROOT / "Assets" / "Game" / "Resources" / "Art" / "player"

sys.path.insert(0, str(HERE))

import gen_heads as G  # noqa: E402
import heads_lib as HL  # noqa: E402

ORDER = list(G.HEADS)
PALETTE_HEX = {name: "#%02X%02X%02X" % rgb for name, rgb in HL.PALETTE.items()}
PALETTE_ARR = np.array([HL.PALETTE[k] for k in HL.PALETTE], dtype=np.int32)
BASE_HEADS = ["head.png", "head_staff.png", "head_brute.png", "head_boss.png",
              "head_richter.png", "head_bonnie.png"]


def measure_base() -> dict:
    out = {}
    for name in BASE_HEADS:
        path = PLAYER / name
        if not path.exists():
            continue
        img = Image.open(path).convert("RGBA")
        a = np.array(img.getchannel("A"))
        last = np.where(a[159] > 16)[0]
        neck_w = int(last.max() - last.min() + 1) if len(last) else 0
        neck_center = float(last.mean()) if len(last) else 0.0
        out[name] = {
            "size": list(img.size),
            "mode": img.mode,
            "opaque>200": round(float((a > 200).mean()), 4),
            "alphaCoverage": round(float((a > 0).mean()), 4),
            "bbox": list(img.getchannel("A").getbbox()),
            "neckBottomWidthPx": neck_w,
            "neckBottomCenterX": round(neck_center, 2),
        }
    return out


def palette_proximity(rgba: np.ndarray) -> float:
    m = rgba[..., 3] > 200
    if not np.any(m):
        return 0.0
    px = rgba[m][:, :3].astype(np.int32)
    d = np.abs(px[:, None, :] - PALETTE_ARR[None, :, :]).max(axis=2)
    best = d.min(axis=1)
    return round(float((best <= 40).mean()), 4)


def validate(path: Path) -> dict:
    img = Image.open(path)
    problems = []
    if img.size != (160, 160):
        problems.append("size")
    if img.mode != "RGBA":
        problems.append("mode")
    img = img.convert("RGBA")
    a = np.array(img.getchannel("A"))
    rgba = np.array(img)
    mean_rgb = rgba[..., :3][rgba[..., 3] > 200].mean(axis=0) if np.any(rgba[..., 3] > 200) else np.zeros(3)

    last = np.where(a[159] > 200)[0]
    if len(last):
        run_min, run_max = int(last.min()), int(last.max())
        run_w = run_max - run_min + 1
        center = 0.5 * (run_min + run_max)
    else:
        run_min = run_max = center = 0
        run_w = 0
    bottom_center_ok = bool(a[159, 80] == 255)
    neck_ok = bool(run_w >= 26 and abs(center - 79.5) <= 2.5 and bottom_center_ok)
    bottom10_ok = bool(np.all(a[150:160, 80] == 255))
    corners = [int(a[0, 0]), int(a[0, 159]), int(a[159, 0]), int(a[159, 159])]
    bbox = img.getchannel("A").getbbox()
    opaque = float((a > 200).mean())
    coverage = float((a > 0).mean())

    if not (0.25 <= opaque <= 0.75):
        problems.append("opaque-share")
    if not neck_ok:
        problems.append("neck")
    if not bottom10_ok:
        problems.append("neck-column")
    if any(c > 16 for c in corners):
        problems.append("corners")
    if bbox is None or bbox[3] != 160:
        problems.append("bottom-bbox")

    return {
        "file": path.name,
        "size": list(img.size),
        "mode": img.mode,
        "opaque>200": round(opaque, 4),
        "alphaCoverage": round(coverage, 4),
        "bbox": list(bbox) if bbox else None,
        "meanOpaqueRgb": [int(round(v)) for v in mean_rgb],
        "neckBottomWidthPx": run_w,
        "neckBottomRun": [run_min, run_max],
        "neckBottomCenterX": round(center, 2),
        "neckBottomCenterOpaque": bottom_center_ok,
        "bottom10RowsOpaque": bottom10_ok,
        "cornersAlpha": corners,
        "paletteProximityPct": palette_proximity(rgba),
        "ok": not problems,
        "problems": problems,
    }


def main() -> None:
    manifest_heads = []
    all_ok = True
    for key in ORDER:
        id_ = "head_" + key
        path = OUT / (id_ + ".png")
        if not path.exists():
            print("MISSING", path.name)
            all_ok = False
            continue
        meta = dict(G.HEAD_META[id_])
        val = validate(path)
        all_ok = all_ok and val["ok"]
        palette = meta.get("palette", [])
        manifest_heads.append({
            "id": id_,
            "file": path.name,
            "whoRu": meta["whoRu"],
            "whoEn": meta["whoEn"],
            "owner": meta["owner"],
            "enemyKind": meta.get("enemyKind"),
            "bossId": meta.get("bossId"),
            "costumeId": meta.get("costumeId"),
            "location": meta["location"],
            "palette": palette,
            "paletteHex": [PALETTE_HEX[p] for p in palette],
            "descriptionRu": meta["silhouetteRu"],
            "notesRu": meta["notesRu"],
            "headScaleRecommendation": meta["headScaleRecommendation"],
            "suggestedAssetPath": "Art/heads/" + id_,
            "suggestedHeadSprite": "heads/" + id_,
            "engine": {
                "canvas": [160, 160],
                "mode": "RGBA",
                "ppu": 256,
                "pivot": [0.5, 0.0],
                "pivotName": "P.Head",
            },
            "validation": val,
        })
        print(f"{id_:20s} ok={val['ok']} opaque={val['opaque>200']:.3f} "
              f"neck={val['neckBottomWidthPx']}px c={val['neckBottomCenterX']} "
              f"bbox={val['bbox']} palette~{val['paletteProximityPct']:.2f}")

    manifest = {
        "schema": "puppeteers-heads-staging-v1",
        "generator": "Tools/staging/heads/src/gen_heads.py",
        "renderer": "PIL/numpy supersampled painter (SS=4) + ink contour + watercolour grain",
        "engineContract": {
            "canvas": [160, 160],
            "mode": "RGBA",
            "ppu": 256,
            "pivot": [0.5, 0.0],
            "pivotName": "P.Head",
            "headAttachment": "PuppetRig: head at torso-local (0, NeckY=0.74); "
                              "head bottom edge = pivot, overlaps the torso top by "
                              "0.0725 u = 18.56 px",
            "neckContract": "dark flat-sided stem; bottom row fully opaque, "
                            "centred on x=80, width 26..52 px (matches shipped heads 26..52)",
        },
        "baselineShippedHeads": measure_base(),
        "heads": manifest_heads,
        "checks": {
            "allOk": all_ok,
            "required": ["160x160", "RGBA", "alpha", "opaque 25..75%",
                         "bottom-centre opaque neck >= 26 px, centred",
                         "transparent corners", "touches bottom edge"],
        },
        "integration": {
            "recommended": "Assets/Game/Resources/Art/heads/<id>.png + "
                           "EnemyBalance/BossBalance.headSprite = \"heads/<id>\"",
            "zeroCodeWorkaround": "Assets/Game/Resources/Art/costumes/<costumeId>/head.png "
                                  "(PuppetRig.ResolvePart already probes this path for "
                                  "costumed characters)",
            "reason": "Current PuppetRig.ResolvePart prefixes bare part names with "
                      "'player/'; headSprite/weaponSprite are already absolute "
                      "'player/...' paths, so they resolve as "
                      "'player/player/head_*' and fall back to the white Missing "
                      "sprite. Any head integration must fix that path first.",
        },
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nwrote manifest.json; allOk =", all_ok)
    if not all_ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

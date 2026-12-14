#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Batch 3 post-processing for PUPPETEERS OF THE ABYSS (task-9).

Three generic operations, all non-destructive by default:

  poses  : Gemini 8-pose sheet (2x4, #00FF00) -> characters/<id>/poses/{idle,run1,run2,jump,
           attack_windup,attack_strike,hit,death}.png (+ body.png = idle).
  fg     : Gemini painted foreground on #00FF00 -> env/fg_<id>.png (2048x1152 RGBA).
  anim   : Hero animation sheets (idle/run/jump/fall/dash/attack/hit/death) ->
           characters/player/anim/<clip>_<NN>.png per task-10 contract.

Defaults: dry-run OFF, but outputs go to STAGING (Tools/art_redesign/batch3_staging/),
Assets is NOT touched.  Use --apply to copy a prepared set into Assets; existing files
are backed up first under Tools/art_redesign/batch3_backup/apply_<timestamp>/.
Use --dry-run to compute + print the plan without writing anything.

Examples (see Tools/art_redesign/BATCH3_INTEGRATION_PLAN.md):
  python Tools/art_redesign/prepare_batch3.py poses --sheet Tools/art_redesign/source/batch3/boss_richter_poses8_neon.jpg --id boss_richter --dry-run
  python Tools/art_redesign/prepare_batch3.py poses --sheet Tools/art_redesign/source/batch3/enemy_usher_poses8_neon.jpg --id usher
  python Tools/art_redesign/prepare_batch3.py fg --src Tools/art_redesign/source/batch3/fg_ice_neon.jpg --id ice
  python Tools/art_redesign/prepare_batch3.py anim                 # scans source/batch3/hero_anim_*_neon.jpg
  python Tools/art_redesign/prepare_batch3.py anim --dry-run

Smoke tests used while preparing this script (no Assets changes):
  python Tools/art_redesign/prepare_batch3.py poses --sheet Tools/art_redesign/source/hero_poses_8_neon.jpg --id player --out <temp> 
  python Tools/art_redesign/prepare_batch3.py fg --src Assets/Game/Resources/Art/env/bg_ice.png --id ice --dry-run
"""
import argparse
import os
import re
import shutil
import sys
import time

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
from collections import deque
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "Assets" / "Game" / "Resources" / "Art"
CHARACTERS = ART / "characters"
ENV = ART / "env"
POSTERS = ART / "posters"
TOOLS = ROOT / "Tools" / "art_redesign"
RAW_BATCH3 = TOOLS / "source" / "batch3"
STAGING = TOOLS / "batch3_staging"
BACKUPS = TOOLS / "batch3_backup"

# 8 poses loaded by PuppetRig.TryBuildBody -> LoadBodyPoses (see PuppetRig.cs:250-263).
POSE_NAMES = ["idle", "run1", "run2", "jump", "attack_windup", "attack_strike", "hit", "death"]
POSE_ORDER_TEXT = "idle, run1, run2, jump, attack_windup, attack_strike, hit, death (row-major in the 2x4 sheet)"

# 9 painted foregrounds (same ids as backgrounds; arena keeps its fg_tutorial fallback).
FG_IDS = ["tutorial", "foyer", "opera", "circus", "trial", "workshop", "ice", "corridor", "cabinet"]

# Batch 3 character ids (from docs/27).
BOSS_IDS = ["boss_usher", "boss_richter", "boss_bonnie", "boss_puppeteer", "boss_black", "boss_director"]
ENEMY_IDS = ["usher", "porter", "guard", "executioner", "conductor", "violinist", "chandelier",
             "juggler", "strongman", "clown", "warden", "judge", "trainee",
             "workshop_apprentice", "workshop_doll"]

# task-10 contract (body-rig-engineer, ANIMATION_FRAME_SPEC.md):
# clip names are exactly these seven; frames <clip>_<NN>.png, NN two digits from 00, no gaps.
HERO_CLIPS = ["idle", "run", "jump", "dash", "attack", "hit", "death"]
HERO_COUNTS = {"idle": 4, "run": 6, "jump": 4, "dash": 3, "attack": 5, "hit": 2, "death": 5}
# Raw Batch 3 sheets (art-inventory): 2720x1530 green sheets.
# jumpfall: 2x2 = two jump frames then two fall frames -> packed into jump_00..03 (clip "jump").
HERO_RAW = {
    "idle": "hero_anim_idle4_neon.jpg",
    "run": "hero_anim_run6_neon.jpg",
    "jump": "hero_anim_jump4_neon.jpg",
    "dash": "hero_anim_dash3_neon.jpg",
    "attack": "hero_anim_attack5_neon.jpg",
    "hit": "hero_anim_hit2_neon.jpg",
    "death": "hero_anim_death5_neon.jpg",
}
# Number of sheet rows per clip (needed because layouts are 2x2 / 3x2 / 3x1 / 3+2 / 2x1).
HERO_ROWS = {"idle": 2, "run": 2, "jump": 2, "dash": 1, "attack": 2, "hit": 1, "death": 2}
# Timings are documented in BATCH3_INTEGRATION_PLAN.md and owned by task-10's ANIMATION_FRAME_SPEC.md.
# This table is informational (verify_batch3 prints it); not used for slicing.
HERO_TIMINGS = {
    "idle": "loop @12 fps",
    "run": "loop @12 fps",
    "jump": "one-shot, hold last @12 fps; 00-01 rise/apex, 02-03 fall",
    "dash": "one-shot, hold last @15 fps",
    "attack": "by ActionPhase (no own fps): 00-01 windup, 02 strike, 03 follow, 04 recover; "
              "Light 02@.21-.47, 03@.47-.68, 04>=.68; Ranged 02@.42-.68; Parry 02@.20-.50",
    "hit": "one-shot, hold last @12 fps",
    "death": "one-shot, hold last @12 fps",
}

FG_SIZE = (2048, 1152)


# ============================================================================
# Colour key + geometry helpers (shared with verify_batch3.py)
# ============================================================================

def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a + 1e-9), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def key_green(im, lo=16.0, hi=96.0):
    """Chroma-key #00FF00 -> RGBA (same algorithm as prepare_characters.key_green).
    All green-dominant pixels become transparent (including enclosed gaps); mild despill.
    Works for RGB or RGBA sources; RGB is converted first.
    """
    arr = np.asarray(im.convert("RGB")).astype(np.float32)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    dom = g - np.maximum(r, b)
    alpha = 1.0 - smoothstep(lo, hi, dom)
    alpha[dom <= lo] = 1.0
    lim = np.maximum(r, b) + 12.0
    arr[..., 1] = np.minimum(g, lim)
    alpha = np.clip((alpha - 0.06) / 0.94, 0.0, 1.0)
    rgba = np.dstack([arr, alpha * 255.0]).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def green_stats(im):
    """Green-screen statistics on an RGB image (for source checks)."""
    arr = np.asarray(im.convert("RGB")).astype(np.float32)
    dom = arr[..., 1] - np.maximum(arr[..., 0], arr[..., 2])
    h, w = dom.shape
    band = max(2, min(h, w) // 50)
    border = np.concatenate([
        dom[:band].ravel(), dom[-band:].ravel(),
        dom[:, :band].ravel(), dom[:, -band:].ravel(),
    ])
    c = max(4, min(32, min(h, w) // 10))
    corners = np.concatenate([
        dom[:c, :c].ravel(), dom[:c, -c:].ravel(),
        dom[-c:, :c].ravel(), dom[-c:, -c:].ravel(),
    ])
    green = dom > 96.0
    return {
        "size": (int(w), int(h)),
        "green_frac": float(green.mean()),
        "border_green_frac": float((border > 96.0).mean()),
        "corner_green_frac": float((corners > 96.0).mean()),
        "mean_dominance": float(dom.mean()),
    }


def has_useful_alpha(im):
    if "A" not in im.getbands():
        return False
    a = np.asarray(im.getchannel("A"))
    return bool(a.min() < 240 and (a < 128).mean() > 0.005)


def label_components(alpha, thr=30, eight_connected=True):
    """Connected components of alpha > thr. Returns (labels int32, list of dict bbox/area/cx/cy)."""
    a = alpha > thr
    h, w = a.shape
    lab = np.zeros((h, w), np.int32)
    comps = []
    if eight_connected:
        nb = ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))
    else:
        nb = ((-1, 0), (1, 0), (0, -1), (0, 1))
    for y0 in range(h):
        xs = np.nonzero(a[y0] & (lab[y0] == 0))[0]
        for x0 in xs:
            x0 = int(x0)
            if lab[y0, x0] != 0:
                continue
            cid = len(comps) + 1
            q = deque([(y0, x0)])
            lab[y0, x0] = cid
            area = 0
            xmin = xmax = x0
            ymin = ymax = y0
            while q:
                y, x = q.popleft()
                area += 1
                if x < xmin: xmin = x
                if x > xmax: xmax = x
                if y < ymin: ymin = y
                if y > ymax: ymax = y
                for dy, dx in nb:
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < h and 0 <= xx < w and a[yy, xx] and lab[yy, xx] == 0:
                        lab[yy, xx] = cid
                        q.append((yy, xx))
            comps.append({"cid": cid, "area": area, "x0": xmin, "x1": xmax, "y0": ymin, "y1": ymax,
                          "cx": (xmin + xmax) * 0.5, "cy": (ymin + ymax) * 0.5})
    return lab, comps


def group_rows(comps, rows):
    """Group components into visual rows (largest y-gaps), then sort each row left->right."""
    if not comps:
        return []
    arr = sorted(comps, key=lambda c: c["cy"])
    if rows <= 1 or len(arr) <= 1:
        return [sorted(arr, key=lambda c: c["cx"])]
    gaps = sorted(((arr[i + 1]["cy"] - arr[i]["cy"], i) for i in range(len(arr) - 1)),
                  reverse=True)[:rows - 1]
    cuts = sorted(i for _, i in gaps)
    out, start = [], 0
    for i in cuts:
        out.append(sorted(arr[start:i + 1], key=lambda c: c["cx"]))
        start = i + 1
    out.append(sorted(arr[start:], key=lambda c: c["cx"]))
    return out


def center_foot(cell_arr, pad=4):
    """Same anchor rule as prepare_hero_poses.centered(): bottom-band alpha centroid -> canvas center,
    2 px transparent top/bottom.  Returns (PIL RGBA, new centroid x, new width)."""
    h, w = cell_arr.shape[:2]
    band = max(2, int(h * 0.07))
    aa = cell_arr[h - band:, :, 3].astype(np.float32)
    xx = np.arange(w, dtype=np.float32)[None, :]
    denom = float(aa.sum())
    c = float((aa * xx).sum() / denom) if denom > 0 else w * 0.5
    half = max(c, w - c) + pad
    nw = int(np.ceil(half * 2))
    canvas = np.zeros((h, nw, 4), np.uint8)
    off = int(round(half - c))
    s0 = max(0, -off)
    d0 = max(0, off)
    ln = min(w - s0, nw - d0)
    canvas[:, d0:d0 + ln] = cell_arr[:, s0:s0 + ln]
    out = np.zeros((h + 4, nw, 4), np.uint8)
    out[2:2 + h] = canvas
    return Image.fromarray(out, "RGBA"), float(c + off), int(nw)


def foot_centroid_x(img, band_frac=0.07):
    """Alpha-weighted x centroid of the bottom band (verify helper)."""
    a = np.asarray(img)[..., 3].astype(np.float32)
    h, w = a.shape
    band = max(2, int(h * band_frac))
    aa = a[h - band:, :]
    denom = float(aa.sum())
    if denom <= 0:
        return w * 0.5
    xx = np.arange(w, dtype=np.float32)[None, :]
    return float((aa * xx).sum() / denom)


def border_alpha_max(img):
    a = np.asarray(img)[..., 3]
    return int(max(a[0, :].max(), a[-1, :].max(), a[:, 0].max(), a[:, -1].max()))


def fit_16x9(im, size=FG_SIZE):
    """Center-crop to target aspect, then LANCZOS resize to size."""
    tw, th = size
    want = tw / th
    w, h = im.size
    if abs(w / h - want) > 0.004:
        if w / h > want:
            nw = int(round(h * want))
            x = (w - nw) // 2
            im = im.crop((x, 0, x + nw, h))
        else:
            nh = int(round(w / want))
            y = (h - nh) // 2
            im = im.crop((0, y, w, y + nh))
    if im.size != (tw, th):
        im = im.resize((tw, th), Image.Resampling.LANCZOS)
    return im


def fmt_size(size):
    return "%dx%d" % (int(size[0]), int(size[1]))


# ============================================================================
# Staging / apply helpers
# ============================================================================

def new_backup_dir():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    d = BACKUPS / ("apply_" + ts)
    i = 1
    while d.exists():
        d = BACKUPS / ("apply_%s_%02d" % (ts, i))
        i += 1
    d.mkdir(parents=True, exist_ok=True)
    return d


def backup_copy(src, backup_root, rel):
    src = Path(src)
    if not src.exists():
        return
    dst = backup_root / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def backup_tree(src_dir, backup_root, rel_dir):
    """Copy every file of an existing dir into the backup (for full-dir rollback)."""
    src_dir = Path(src_dir)
    if not src_dir.is_dir():
        return 0
    n = 0
    for p in sorted(src_dir.iterdir()):
        if p.is_file():
            backup_copy(p, backup_root, str(Path(rel_dir) / p.name))
            n += 1
    return n


def prune_contract_pngs(target_dir, keep_names):
    """Remove stale PNGs in a poses/anim dir after a successful apply (already backed up)."""
    target_dir = Path(target_dir)
    removed = []
    if not target_dir.is_dir():
        return removed
    keep = set(keep_names)
    for p in sorted(target_dir.glob("*.png")):
        if p.name not in keep:
            p.unlink()
            removed.append(p.name)
    return removed


def save_png(img, path):
    path = Path(path)
    if path.parent and not path.parent.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, "PNG", optimize=True)


def copy_into_assets(stage_files, backup_root, rel_assets_root):
    """stage_files: list of (stage_path, rel_from_assets_root). Backups existing targets first."""
    for src, rel in stage_files:
        dst = rel_assets_root / rel
        src = Path(src)
        if not src.exists():
            raise FileNotFoundError(src)
        if dst.exists():
            backup_copy(dst, backup_root, rel)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


# ============================================================================
# 8-pose sheet slicing
# ============================================================================

def _cell_from_sheet(arr, lab, cids, bbox):
    x0, y0, x1, y1 = bbox
    sub = arr[y0:y1 + 1, x0:x1 + 1].copy()
    mask = np.isin(lab[y0:y1 + 1, x0:x1 + 1], list(cids))
    sub[~mask] = 0
    return sub


def slice_pose_sheet(sheet_path, ids, names, rows, min_area, absorb_radius=0):
    """Core generic slicer. Returns dict with cells + diagnostics. Does not write files."""
    im = Image.open(sheet_path)
    keyed = key_green(im)
    arr = np.asarray(keyed).copy()
    alpha = arr[..., 3]
    lab, comps = label_components(alpha, thr=30)
    main = [c for c in comps if c["area"] >= min_area]
    small = [c for c in comps if c["area"] < min_area]
    expected = len(ids)

    # Optionally absorb nearby small detached pieces (sparks, ripped cloth) into the nearest main comp.
    assigned = {c["cid"]: {c["cid"]} for c in main}
    if absorb_radius > 0 and small:
        for s in small:
            if s["area"] < 24:
                continue
            best = None
            for m in main:
                dx = max(m["x0"] - s["x1"], s["x0"] - m["x1"], 0)
                dy = max(m["y0"] - s["y1"], s["y0"] - m["y1"], 0)
                d = (dx * dx + dy * dy) ** 0.5
                if d <= absorb_radius and (best is None or d < best[0]):
                    best = (d, m["cid"])
            if best is not None:
                assigned[best[1]].add(s["cid"])

    diag = {
        "source": str(sheet_path),
        "source_size": im.size,
        "green": green_stats(im),
        "n_main": len(main),
        "n_small": len(small),
        "small_areas": sorted([c["area"] for c in small], reverse=True)[:12],
        "expected": expected,
        "main_bboxes": [],
    }
    if len(main) != expected:
        raise ValueError(
            "expected %d main components (area >= %d), got %d; small (< min_area) = %d. "
            "Check the sheet layout / lower --min-area, or use --absorb-radius." %
            (expected, min_area, len(main), len(small)))

    # Row-major order: split rows by largest vertical gaps between component centres.
    groups = group_rows(main, rows)
    ordered = [c for row in groups for c in row]
    if len(ordered) != expected:
        raise ValueError("row grouping failed: %d != %d" % (len(ordered), expected))

    cells = []
    for i, (cid_name, c) in enumerate(zip(ids, ordered)):
        cids = assigned[c["cid"]]
        bbox = (c["x0"], c["y0"], c["x1"], c["y1"])
        cell = _cell_from_sheet(arr, lab, cids, bbox)
        cells.append({"name": cid_name, "comp": c, "bbox": bbox, "cell": cell, "n_cids": len(cids)})
        diag["main_bboxes"].append({"name": cid_name, "bbox": [int(v) for v in bbox], "area": int(c["area"]),
                                    "cx": round(c["cx"], 1), "cy": round(c["cy"], 1)})
    return cells, diag


def prepare_poses(args):
    args_id = args.id
    if not re.match(r"^[A-Za-z0-9_]+$", args_id):
        raise SystemExit("invalid --id: %r" % args_id)
    names = [n.strip() for n in args.names.split(",") if n.strip()]
    expected = args.rows * args.cols
    if len(names) != expected:
        raise SystemExit("--names has %d entries, but --rows*--cols=%d" % (len(names), expected))
    if "idle" not in names:
        raise SystemExit("--names must include 'idle' (it also becomes body.png)")

    sheet = Path(args.sheet)
    if not sheet.exists():
        raise SystemExit("sheet not found: %s" % sheet)

    cells, diag = slice_pose_sheet(sheet, names, names, args.rows, args.min_area, args.absorb_radius)

    # Target idle height: preserve the current body.png height so bodyNorm in PuppetRig
    # (BodyHeightFor(id) / body.bounds.size.y) does not change.  Fallback: 900 px.
    old_body = CHARACTERS / args_id / "body.png"
    target_idle_h = args.target_idle_h
    target_source = "explicit --target-idle-h"
    if target_idle_h is None:
        if old_body.exists():
            target_idle_h = Image.open(old_body).size[1]
            target_source = "current %s" % old_body.relative_to(ROOT)
        else:
            target_idle_h = 900
            target_source = "default 900"

    idle_idx = names.index("idle")
    idle_h = cells[idle_idx]["cell"].shape[0]
    content_target = max(1, int(target_idle_h) - 4)  # center_foot adds 4 px total
    scale = content_target / float(idle_h)

    prepared = []
    for cell in cells:
        sub = cell["cell"]
        h, w = sub.shape[:2]
        nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
        if abs(scale - 1.0) > 1e-4:
            sub_img = Image.fromarray(sub, "RGBA").resize((nw, nh), Image.Resampling.LANCZOS)
            sub2 = np.asarray(sub_img).copy()
        else:
            sub2 = sub
        final_img, ftx, fw = center_foot(sub2, pad=4)
        prepared.append({"name": cell["name"], "img": final_img, "src_bbox": cell["bbox"],
                         "src_size": (w, h), "out_size": final_img.size,
                         "foot_cx": round(ftx, 1), "foot_err": round(foot_centroid_x(final_img) - final_img.width * 0.5, 2)})

    print("=" * 78)
    print("POSES %s  <-  %s" % (args_id, sheet))
    print("sheet: %s | green_frac %.3f border %.3f corners %.3f" % (
        fmt_size(diag["source_size"]), diag["green"]["green_frac"], diag["green"]["border_green_frac"],
        diag["green"]["corner_green_frac"]))
    print("components: main=%d expected=%d small(<%d)=%d" % (
        diag["n_main"], diag["expected"], args.min_area, diag["n_small"]))
    print("target idle height: %d px (%s); content scale = %.4f" % (int(target_idle_h), target_source, scale))
    print("%-15s %-22s %-12s %-12s %s" % ("pose", "source bbox (x0,y0,x1,y1)", "source", "output", "foot err px"))
    for p in prepared:
        print("%-15s %-22s %-12s %-12s %+.2f" % (
            p["name"], str(tuple(map(int, p["src_bbox"]))), fmt_size(p["src_size"]), fmt_size(p["out_size"]), p["foot_err"]))

    out_root = Path(args.out) if args.out else STAGING
    rel_poses = Path("characters") / args_id / "poses"
    stage_poses = out_root / rel_poses

    if args.dry_run:
        print("DRY-RUN: no files written. Would write %d poses + body.png under %s" % (len(prepared), stage_poses))
        return 0

    for p in prepared:
        save_png(p["img"], stage_poses / (p["name"] + ".png"))
    idle_img = prepared[idle_idx]["img"]
    save_png(idle_img, out_root / "characters" / args_id / "body.png")
    print("STAGED: %s (%d poses + body.png)" % (stage_poses, len(prepared)))

    if args.apply:
        backup_root = new_backup_dir()
        target_dir = ART / "characters" / args_id / "poses"
        backup_tree(target_dir, backup_root, "characters/%s/poses" % args_id)
        backup_copy(ART / "characters" / args_id / "body.png", backup_root,
                    "characters/%s/body.png" % args_id)

        rels = [("characters/%s/poses/%s.png" % (args_id, p["name"]), "characters/%s/poses/%s.png" % (args_id, p["name"]))
                for p in prepared]
        rels.append(("characters/%s/body.png" % args_id, "characters/%s/body.png" % args_id))
        files = []
        for rel_stage, rel_asset in rels:
            files.append((out_root / rel_stage, rel_asset))
        copy_into_assets(files, backup_root, ART)
        removed = prune_contract_pngs(target_dir, [p["name"] + ".png" for p in prepared])
        print("APPLIED to %s" % (ART / "characters" / args_id))
        print("BACKUP (rollback = copy back): %s" % backup_root)
        if removed:
            print("Removed stale PNGs (backed up): %s" % ", ".join(removed))
        print("ROLLBACK: copy %s/characters/%s/* back to %s, then restore body.png." % (
            backup_root, args_id, ART / "characters" / args_id))
    return 0


# ============================================================================
# Foreground key + fit
# ============================================================================

def prepare_fg(args):
    src = Path(args.src)
    if not src.exists():
        raise SystemExit("source not found: %s" % src)
    if not re.match(r"^[A-Za-z0-9_]+$", args.id):
        raise SystemExit("invalid --id: %r" % args.id)

    im0 = Image.open(src)
    gs = green_stats(im0)
    alpha_src = has_useful_alpha(im0)

    key_mode = args.key
    if key_mode == "auto":
        if gs["green_frac"] >= 0.02 or gs["corner_green_frac"] >= 0.30 or gs["border_green_frac"] >= 0.30:
            key_mode = "green"
        elif alpha_src:
            key_mode = "alpha"
        else:
            key_mode = "none"

    if key_mode == "green":
        keyed = key_green(im0)
    elif key_mode == "alpha":
        keyed = im0.convert("RGBA")
    else:
        keyed = im0.convert("RGBA")

    # fit to 16:9 + 2048x1152 (center crop, LANCZOS, preserves alpha)
    out = fit_16x9(keyed, (args.width, args.height))
    arr = np.asarray(out)
    alpha = arr[..., 3].astype(np.float32) / 255.0
    rgb = arr[..., :3].astype(np.float32)
    dom = rgb[..., 1] - np.maximum(rgb[..., 0], rgb[..., 2])
    opaque = alpha > 0.1
    spill = float(((dom > 60) & opaque).mean()) if opaque.any() else 0.0
    # alpha by rough regions: centre 50%, top band 15%, side bands 10% each
    h, w = alpha.shape
    center = alpha[h // 4:h - h // 4, w // 4:w - w // 4].mean()
    edge_mean = float(np.concatenate([
        alpha[:max(1, h // 6)].ravel(), alpha[:, :max(1, w // 12)].ravel(),
        alpha[:, -max(1, w // 12):].ravel(), alpha[h - max(1, h // 12):].ravel()]).mean())

    print("=" * 78)
    print("FG %s  <-  %s" % (args.id, src))
    print("source: %s | green_frac %.3f border %.3f corners %.3f | useful alpha: %s" % (
        fmt_size(im0.size), gs["green_frac"], gs["border_green_frac"], gs["corner_green_frac"], alpha_src))
    print("key: %s | output: %s %s | alpha mean %.3f (coverage %.1f%%) | centre mean %.3f edge mean %.3f | green spill %.4f" % (
        key_mode, fmt_size(out.size), out.mode, float(alpha.mean()), float((alpha > 0.1).mean() * 100.0),
        float(center), edge_mean, spill))

    out_root = Path(args.out) if args.out else STAGING
    rel_env = Path("env") / ("fg_%s.png" % args.id)
    stage_path = out_root / rel_env
    target_path = ENV / ("fg_%s.png" % args.id)

    if args.dry_run:
        print("DRY-RUN: no files written. Would write %s" % stage_path)
        if target_path.exists():
            print("NOTE: %s currently exists (procedural/painted); --apply would back it up first." % target_path)
        return 0

    save_png(out, stage_path)
    print("STAGED: %s" % stage_path)

    if args.apply:
        backup_root = new_backup_dir()
        files = [(stage_path, str(rel_env))]
        copy_into_assets(files, backup_root, ART)
        print("APPLIED to %s" % target_path)
        print("BACKUP (rollback = copy back): %s\\%s" % (backup_root, rel_env))
        print("NOTE: do NOT run make_foregrounds.py after acceptance (it would overwrite env/fg_<id>.png).")
    return 0


# ============================================================================
# Hero animation sheets
# ============================================================================

def _resolve_anim_maps(args):
    maps = {}
    if args.clip:
        for item in args.clip:
            if "=" not in item:
                raise SystemExit("--clip expects clip=path, got %r" % item)
            clip, p = item.split("=", 1)
            clip = clip.strip().lower()
            maps[clip] = Path(p)
    if not maps:
        src_dir = Path(args.src_dir) if args.src_dir else RAW_BATCH3
        for clip in HERO_CLIPS:
            raw = src_dir / HERO_RAW[clip]
            if raw.exists():
                maps[clip] = raw
            elif src_dir.exists():
                # heuristic fallback: hero_anim_<clip>* / hero_<clip>* in src_dir
                hits = sorted([p for p in src_dir.iterdir()
                               if p.is_file() and clip in p.stem.lower() and p.suffix.lower() in (".jpg", ".jpeg", ".png")])
                if len(hits) == 1:
                    maps[clip] = hits[0]
    return maps


def prepare_anim(args):
    maps = _resolve_anim_maps(args)
    if not maps:
        raise SystemExit("No hero animation sheets found. Put raw sheets into %s or pass --clip clip=path." % RAW_BATCH3)
    unknown = [c for c in maps if c not in HERO_COUNTS]
    if unknown:
        raise SystemExit("unknown clip name(s): %s (allowed: %s)" % (", ".join(unknown), ", ".join(HERO_CLIPS)))
    names_id = args.id

    # 1) Slice each clip sheet (components; expected count = HERO_COUNTS[clip]; rows from HERO_ROWS).
    clips = {}
    for clip in HERO_CLIPS:
        if clip not in maps:
            print("WARN: clip %s: sheet not found (skipped; runtime fallback to poses/body)." % clip)
            continue
        src = maps[clip]
        if not src.exists():
            print("WARN: clip %s: sheet missing %s (skipped)." % (clip, src))
            continue
        expected = HERO_COUNTS[clip]
        rows = HERO_ROWS[clip]
        ids = ["%s_%02d" % (clip, i) for i in range(expected)]
        cells, diag = slice_pose_sheet(src, ids, ids, rows, args.min_area, args.absorb_radius)
        clips[clip] = {"cells": cells, "diag": diag}

    if not clips:
        raise SystemExit("nothing to slice")

    # 2) Common scale: from idle clip median content height -> content_target = target_idle_h - 4.
    #    All clips are scaled by the SAME factor; no per-frame / per-clip normalization (task-10).
    old_body = CHARACTERS / names_id / "body.png"
    if args.target_idle_h is not None:
        target_h = int(args.target_idle_h)
        target_src = "explicit --target-idle-h"
    elif args.scale is not None:
        target_h = None
        target_src = "explicit --scale %.5f" % args.scale
    elif old_body.exists():
        target_h = Image.open(old_body).size[1]
        target_src = "current %s" % old_body.relative_to(ROOT)
    else:
        target_h = 900
        target_src = "default 900"

    if args.scale is not None:
        scale = float(args.scale)
    else:
        if "idle" in clips:
            # idle_00 is the canonical standing frame (ANIMATION_FRAME_SPEC §2/§9:
            # "высота idle_00 ~ 900 px").  One common scale for ALL clips/frames.
            base_h = float(clips["idle"]["cells"][0]["cell"].shape[0])
            scale = max(1, int(target_h) - 4) / base_h
        else:
            raise SystemExit("idle clip is required to compute common scale; pass --scale explicitly.")

    prepared = {}
    print("=" * 78)
    print("ANIM %s | source dir: %s | target idle height: %s (%s) | common scale: %.4f" % (
        names_id, args.src_dir or "(explicit --clip)", target_h if target_h is not None else "-", target_src, scale))
    for clip in HERO_CLIPS:
        if clip not in clips:
            continue
        out_frames = []
        for cell in clips[clip]["cells"]:
            sub = cell["cell"]
            h, w = sub.shape[:2]
            nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
            if abs(scale - 1.0) > 1e-4:
                sub2 = np.asarray(Image.fromarray(sub, "RGBA").resize((nw, nh), Image.Resampling.LANCZOS)).copy()
            else:
                sub2 = sub
            final_img, ftx, fw = center_foot(sub2, pad=4)
            out_frames.append({"name": cell["name"], "img": final_img, "src_bbox": cell["bbox"],
                               "out_size": final_img.size,
                               "foot_err": round(foot_centroid_x(final_img) - final_img.width * 0.5, 2)})
        prepared[clip] = out_frames
        d = clips[clip]["diag"]
        print("  %-6s frames=%d (expected %d) green_edges corner=%.2f border=%.2f | sizes: %s" % (
            clip, len(out_frames), HERO_COUNTS[clip], d["green"]["corner_green_frac"], d["green"]["border_green_frac"],
            ", ".join(fmt_size(f["out_size"]) for f in out_frames)))
        print("         timing: %s" % HERO_TIMINGS[clip])

    out_root = Path(args.out) if args.out else STAGING
    rel_anim = Path("characters") / names_id / "anim"
    stage_dir = out_root / rel_anim

    if args.dry_run:
        print("DRY-RUN: no files written. Would write %d frames under %s" % (
            sum(len(v) for v in prepared.values()), stage_dir))
        return 0

    for clip, frames in prepared.items():
        for f in frames:
            save_png(f["img"], stage_dir / (f["name"] + ".png"))
    print("STAGED: %s (%d frames / %d clips)" % (stage_dir, sum(len(v) for v in prepared.values()), len(prepared)))
    print("NOTE: only clips present in source were written; missing clips stay on pose/body fallback.")

    if args.apply:
        backup_root = new_backup_dir()
        target_dir = ART / "characters" / names_id / "anim"
        backup_tree(target_dir, backup_root, "characters/%s/anim" % names_id)
        files = []
        for clip, frames in prepared.items():
            for f in frames:
                rel = "characters/%s/anim/%s.png" % (names_id, f["name"])
                files.append((stage_dir / (f["name"] + ".png"), rel))
        copy_into_assets(files, backup_root, ART)
        # Only replace frames of the clips in this run; leave other clips (partial delivery) alone.
        keep = [f["name"] + ".png" for fr in prepared.values() for f in fr]
        if target_dir.is_dir():
            for p in target_dir.glob("*.png"):
                clip_name = p.stem.rsplit("_", 1)[0]
                if clip_name not in prepared:
                    keep.append(p.name)
        removed = prune_contract_pngs(target_dir, keep)
        print("APPLIED to %s" % (ART / "characters" / names_id / "anim"))
        print("BACKUP: %s" % backup_root)
        if removed:
            print("Removed stale PNGs (backed up): %s" % ", ".join(removed))
    return 0



# ============================================================================
# Generic single-image plates: bg_director_arena, door_portal, playbill_*, v2_*
# ============================================================================

PLATE_DEFAULTS = {
    "env/bg_director_arena.png": (2048, 1152, "cover"),
    "env/door_portal.png": (256, 384, "contain"),
}


def _plate_geometry(rel, width, height, fit):
    rel = rel.replace("\\", "/")
    if rel in PLATE_DEFAULTS:
        dw, dh, dfit = PLATE_DEFAULTS[rel]
    elif rel.startswith("posters/"):
        dw, dh, dfit = 768, 1024, "cover"
    elif rel.startswith("env/bg_"):
        dw, dh, dfit = 2048, 1152, "cover"
    else:
        dw = dh = None
        dfit = "cover"
    w = width if width else dw
    h = height if height else dh
    f = fit if fit else dfit
    if not w or not h:
        raise SystemExit("unknown plate size for %s: pass --width/--height" % rel)
    return int(w), int(h), f


def prepare_plate(args):
    rel = args.target.replace("\\", "/")
    if rel.startswith("/") or ".." in Path(rel).parts or ":" in rel:
        raise SystemExit("--target must be a relative path inside Resources/Art (e.g. env/bg_director_arena.png)")
    allowed = (rel == "env/bg_director_arena.png" or rel == "env/door_portal.png"
               or rel in ("posters/playbill_ice.png", "posters/playbill_corridor.png", "posters/playbill_cabinet.png")
               or re.match(r"^posters/v2_[a-z0-9_]+\.png$", rel))
    if not allowed:
        print("WARN: %s is not in the Batch 3 world/props naming list (allowed: env/bg_director_arena.png, "
              "env/door_portal.png, posters/playbill_{ice,corridor,cabinet}.png, posters/v2_<id>.png)" % rel)

    src = Path(args.src)
    if not src.exists():
        raise SystemExit("source not found: %s" % src)
    W, H, fit = _plate_geometry(rel, args.width, args.height, args.fit)
    im0 = Image.open(src)
    gs = green_stats(im0)
    key_mode = args.key
    if key_mode == "auto":
        if gs["green_frac"] >= 0.02 or gs["corner_green_frac"] >= 0.30:
            key_mode = "green"
        elif has_useful_alpha(im0):
            key_mode = "alpha"
        else:
            key_mode = "none"
    keyed = key_green(im0) if key_mode == "green" else im0.convert("RGBA")
    keyed = keyed.convert("RGBA")

    # Green-screen / RGBA posters & playbills: trim the paper sheet and fit it inside 3:4
    # (centred) instead of cropping its ragged edges like an opaque full-bleed plate.
    if fit == "cover" and rel.startswith("posters/") and (key_mode in ("green", "alpha") or has_useful_alpha(im0)):
        fit = "trim"

    if fit in ("contain", "trim"):
        # trim to alpha bbox, fit inside target; contain -> bottom-centre (P.Base), trim -> centre.
        a = np.asarray(keyed)[..., 3]
        ys, xs = np.where(a > 24)
        if len(xs) == 0:
            raise SystemExit("source has empty alpha after key; cannot %s-fit" % fit)
        sub = keyed.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
        sc = min(W / float(sub.width), H / float(sub.height))
        nw, nh = max(1, int(round(sub.width * sc))), max(1, int(round(sub.height * sc)))
        sub2 = sub.resize((nw, nh), Image.Resampling.LANCZOS)
        out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        px = (W - nw) // 2
        py = (H - nh) if fit == "contain" else (H - nh) // 2 if fit == "trim" else (H - nh) // 2
        out.paste(sub2, (px, py))
    else:
        out = fit_16x9(keyed, (W, H))

    arr = np.asarray(out)
    a = arr[..., 3].astype(np.float32) / 255.0
    print("=" * 78)
    print("PLATE %s  <-  %s" % (rel, src))
    print("source: %s green_frac %.3f corners %.3f | key: %s | fit: %s | output: %s %s | alpha coverage %.1f%%" % (
        fmt_size(im0.size), gs["green_frac"], gs["corner_green_frac"], key_mode, fit,
        fmt_size(out.size), out.mode, float((a > 0.1).mean() * 100.0)))

    out_root = Path(args.out) if args.out else STAGING
    stage_path = out_root / rel
    target_path = ART / rel

    if args.dry_run:
        print("DRY-RUN: no files written. Would write %s" % stage_path)
        return 0
    save_png(out, stage_path)
    print("STAGED: %s" % stage_path)
    if args.apply:
        backup_root = new_backup_dir()
        copy_into_assets([(stage_path, rel)], backup_root, ART)
        print("APPLIED to %s" % target_path)
        print("BACKUP (rollback = copy back): %s\\%s" % (backup_root, rel))
    return 0


# ============================================================================
# CLI
# ============================================================================

def build_parser():
    p = argparse.ArgumentParser(
        description="Batch 3 post-processing: 8-pose sheets, painted foregrounds, hero anim sheets. "
                    "Writes to staging by default; --apply copies into Assets with backup.")
    sub = p.add_subparsers(dest="cmd", required=True)

    # --- poses ---
    sp = sub.add_parser("poses", help="slice an 8-pose green sheet -> characters/<id>/poses/*.png + body.png")
    sp.add_argument("--sheet", required=True, help="2720x1530 green 2x4 sheet (jpg/png)")
    sp.add_argument("--id", required=True, help="character id: boss_richter / usher / player / ...")
    sp.add_argument("--names", default=",".join(POSE_NAMES),
                    help="comma list in row-major order (default: %s)" % POSE_ORDER_TEXT)
    sp.add_argument("--rows", type=int, default=2)
    sp.add_argument("--cols", type=int, default=4)
    sp.add_argument("--target-idle-h", type=int, default=None,
                    help="final pixel height of idle (default: current body.png height; else 900). "
                         "Keeps PuppetRig bodyNorm unchanged.")
    sp.add_argument("--min-area", type=int, default=1200, help="min component area to count as a pose")
    sp.add_argument("--absorb-radius", type=int, default=0,
                    help="absorb detached small pieces within N px of a main pose (0 = off)")
    sp.add_argument("--out", default=None, help="staging root (default: Tools/art_redesign/batch3_staging)")
    sp.add_argument("--apply", action="store_true", help="copy result into Assets (backs up old files first)")
    sp.add_argument("--dry-run", action="store_true", help="compute + report only, write nothing")
    sp.set_defaults(func=prepare_poses)

    # --- fg ---
    sf = sub.add_parser("fg", help="key green + fit painted foreground -> env/fg_<id>.png")
    sf.add_argument("--src", required=True, help="green-screen foreground source (jpg/png)")
    sf.add_argument("--id", required=True, help="foreground id: tutorial/foyer/opera/circus/trial/workshop/ice/corridor/cabinet")
    sf.add_argument("--key", choices=["auto", "green", "alpha", "none"], default="auto")
    sf.add_argument("--width", type=int, default=FG_SIZE[0])
    sf.add_argument("--height", type=int, default=FG_SIZE[1])
    sf.add_argument("--out", default=None)
    sf.add_argument("--apply", action="store_true")
    sf.add_argument("--dry-run", action="store_true")
    sf.set_defaults(func=prepare_fg)

    # --- anim ---
    sa = sub.add_parser("anim", help="slice hero animation sheets -> characters/player/anim/<clip>_<NN>.png")
    sa.add_argument("--clip", action="append", default=None,
                    help="clip=path (repeatable); if omitted, scans --src-dir for %s" % ", ".join(HERO_RAW.values()))
    sa.add_argument("--src-dir", default=None, help="directory with hero_anim_*_neon.jpg (default: source/batch3)")
    sa.add_argument("--id", default="player", help="character id (default: player; only player has anim contract)")
    sa.add_argument("--target-idle-h", type=int, default=None,
                    help="final pixel height of idle (default: current body.png height; else 900)")
    sa.add_argument("--scale", type=float, default=None, help="explicit common scale (overrides idle-based scale)")
    sa.add_argument("--min-area", type=int, default=1200)
    sa.add_argument("--absorb-radius", type=int, default=0)
    sa.add_argument("--out", default=None)
    sa.add_argument("--apply", action="store_true")
    sa.add_argument("--dry-run", action="store_true")
    sa.set_defaults(func=prepare_anim)

    # --- plate: bg_director_arena / door_portal / playbill_* / v2_* ---
    sl = sub.add_parser("plate", help="fit a single painted image into a Batch 3 target (bg/door/playbill/poster)")
    sl.add_argument("--src", required=True)
    sl.add_argument("--target", required=True,
                    help="relative to Resources/Art: env/bg_director_arena.png | env/door_portal.png | "
                         "posters/playbill_<ice|corridor|cabinet>.png | posters/v2_<id>.png")
    sl.add_argument("--width", type=int, default=None)
    sl.add_argument("--height", type=int, default=None)
    sl.add_argument("--fit", choices=["cover", "contain", "trim"], default=None,
                    help="cover=center-crop (opaque bg); contain=trim alpha, fit inside, bottom-center (door); "
                         "trim=trim alpha, fit inside, centre (green-screen posters/playbills; auto for posters)")
    sl.add_argument("--key", choices=["auto", "green", "alpha", "none"], default="auto")
    sl.add_argument("--out", default=None)
    sl.add_argument("--apply", action="store_true")
    sl.add_argument("--dry-run", action="store_true")
    sl.set_defaults(func=prepare_plate)

    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.dry_run and getattr(args, "apply", False):
        raise SystemExit("--dry-run and --apply are mutually exclusive")
    t0 = time.time()
    rc = args.func(args)
    print("OK (%.1fs)" % (time.time() - t0))
    return rc


if __name__ == "__main__":
    sys.exit(main())

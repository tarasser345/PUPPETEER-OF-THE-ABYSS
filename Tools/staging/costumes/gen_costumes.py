# -*- coding: utf-8 -*-
"""
gen_costumes.py — build, validate and document the PuppetRig costume kits.

    python gen_costumes.py                # build everything
    python gen_costumes.py boss_usher     # rebuild one set (fast iteration)
    python gen_costumes.py --validate     # validate + manifest only (no rebuild)

Outputs (all inside Tools/staging/costumes/):
    <costumeId>/torso.png ...  (+ optional scarf.png)
    preview/<costumeId>_preview.png
    preview/contact_sheet.png
    preview/contact_sheet_parts.png
    manifest.json
    validation.md
"""

from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import costume_lib as L
import costume_defs as D

ROOT = r"E:\PUPPETEERS OF THE ABYSS"
BASE_DIR = os.path.join(ROOT, "Assets", "Game", "Resources", "Art", "player")
HEAD_DIR = BASE_DIR
PREVIEW_DIR = os.path.join(HERE, "preview")
PPU = 256.0

BG_TOP = (44, 47, 56)
BG_BOT = (24, 26, 32)

# acceptance priority: bosses -> shadow -> foyer -> opera -> circus -> player
PRIORITY = [
    "boss_usher", "boss_richter", "boss_bonnie", "shadow",
    "foyer_usher", "foyer_porter", "foyer_guard", "foyer_mirror",
    "opera_conductor", "opera_violinist", "opera_chandelier",
    "circus_juggler", "circus_strongman", "circus_clown",
    "player",
]


def priority_key(spec):
    try:
        return PRIORITY.index(spec["id"])
    except ValueError:
        return len(PRIORITY)


# ----------------------------------------------------------------------------
# palette + build
# ----------------------------------------------------------------------------


def resolve_palette(spec):
    pal = {k: L.resolve_color(v) for k, v in D.DEFAULT_PAL.items()}
    for k, v in spec.get("pal", {}).items():
        pal[k] = L.resolve_color(v)
    mapping = {}
    for name in L.BASE_PALETTE_NAMES:
        mapping[name] = _resolve_entry(spec.get("mapping", {}).get(name), pal, name)
    return pal, mapping


def _resolve_entry(v, pal, base_name):
    if v is None:
        return L.PAL[base_name]
    if isinstance(v, str):
        if v.startswith("#"):
            return L.resolve_color(v)
        if v in pal:
            return pal[v]
        return L.resolve_color(v)
    return tuple(v[:3])


def part_mapping(spec, base_mapping, pal, part):
    over = spec.get("part_mapping", {}).get(part)
    if not over:
        return base_mapping
    mp = dict(base_mapping)
    for name in L.BASE_PALETTE_NAMES:
        if name in over:
            mp[name] = _resolve_entry(over[name], pal, name)
    return mp


def build_parts(spec):
    pal, mapping = resolve_palette(spec)
    parts = {}
    tones = spec.get("tone", {})
    part_tones = spec.get("part_tone", {})
    for part in L.CORE_PARTS:
        base = Image.open(os.path.join(BASE_DIR, part + ".png")).convert("RGBA")
        mp = part_mapping(spec, mapping, pal, part)
        tone = dict(tones)
        tone.update(part_tones.get(part, {}))
        img = L.recolor(base, mp, **tone)
        if part in spec.get("warp", {}):
            piv = L.PART_SPECS[part][1][0] * base.width
            img = L.warp_rows(img, piv, spec["warp"][part])
        fn = spec.get("post", {}).get(part)
        if fn is not None:
            img = fn(img, pal)
        parts[part] = img
    if spec.get("scarf") is not None:
        parts["scarf"] = spec["scarf"](pal)
    return parts


def part_pivot(part):
    return L.PART_SPECS[part][1]


# ----------------------------------------------------------------------------
# preview: assemble the puppet exactly like PuppetRig.cs does
# ----------------------------------------------------------------------------


def blit_unit(canvas, part, unit_x, unit_y, pivot, ground_y):
    px_x = unit_x * PPU
    px_y = unit_y * PPU
    left = px_x - pivot[0] * part.width
    bottom = px_y - pivot[1] * part.height
    pil_top = ground_y - bottom - part.height
    canvas.alpha_composite(part, (int(round(left)), int(round(pil_top))))


def sprites_on_ground(top, bottom, w, h):
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    t = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None, None]
    top_a = np.array(top, dtype=np.float32)
    bot_a = np.array(bottom, dtype=np.float32)
    rgb = top_a[None, None, :] * (1 - t) + bot_a[None, None, :] * t
    arr[..., :3] = np.repeat(rgb, w, axis=1).astype(np.uint8)
    arr[..., 3] = 255
    return Image.fromarray(arr, "RGBA")


def assemble(parts, head_path, with_scarf=True, W=460, H=700):
    """Neutral studio assembly of the rig (T-pose-ish idle, facing right)."""
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ox = W // 2
    ground = H - 60
    base_x = ox / PPU  # add to unit_x so world x=0 lands at ox

    # soft shadow under the feet
    a = np.zeros((H, W, 4), dtype=np.uint8)
    cx, cy = ox, ground + 12
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - cx) / 120.0) ** 2 + ((yy - cy) / 17.0) ** 2)
    alpha = np.clip(1.0 - d, 0, 1) ** 1.6 * 110
    a[..., 3] = alpha.astype(np.uint8)
    a[..., :3] = 6
    canvas = Image.alpha_composite(canvas, Image.fromarray(a, "RGBA"))

    leg_u, leg_l, foot = parts["leg_upper"], parts["leg_lower"], parts["foot"]
    torso = parts["torso"]
    arm_u, arm_l = parts["arm_upper"], parts["arm_lower"]

    def add(img, ux, uy, piv):
        blit_unit(canvas, img, ux + base_x, uy, piv, ground)

    # legs behind
    for sgn in (-1, 1):
        hx = sgn * 0.12
        add(leg_u, hx, 0.98, (0.5, 1.0))
        add(leg_l, hx, 0.98 - 0.52, (0.5, 1.0))
        add(foot, hx, 0.98 - 0.52 - 0.46, (0.35, 0.70))
    # torso on top of the legs
    add(torso, 0.0, 0.98, (0.5, 0.0))
    if with_scarf and "scarf" in parts:
        add(parts["scarf"], 0.02, 0.98 + 0.62, (0.06, 0.55))
    # head
    if head_path and os.path.exists(head_path):
        head = Image.open(head_path).convert("RGBA")
        add(head, 0.0, 0.98 + 0.74, (0.5, 0.0))
    # arms (left behind, right in front — same sorting order as the game)
    for sgn in (-1, 1):
        sx = sgn * 0.24
        add(arm_u, sx, 0.98 + 0.64, (0.5, 1.0))
        add(arm_l, sx, 0.98 + 0.64 - 0.46, (0.5, 1.0))
    bbox = canvas.getbbox()
    return canvas.crop(bbox) if bbox else canvas


def render_preview(spec, parts, out_path, scale=1.0):
    head_rel = spec.get("head", "head.png")
    head_path = os.path.join(HEAD_DIR, head_rel)
    puppet = assemble(parts, head_path, with_scarf=spec.get("with_scarf", True))
    if scale != 1.0:
        puppet = puppet.resize((int(puppet.width * scale), int(puppet.height * scale)),
                               Image.LANCZOS)
    pad = 18
    W = puppet.width + pad * 2
    H = puppet.height + pad * 2
    bg = sprites_on_ground(BG_TOP, BG_BOT, W, H)
    # floor line + vignette
    d = ImageDraw.Draw(bg)
    d.line([(0, H - 26), (W, H - 26)], fill=(58, 62, 72, 255), width=1)
    bg.alpha_composite(puppet, (pad, pad))
    bg.save(out_path)
    return bg


# ----------------------------------------------------------------------------
# validation
# ----------------------------------------------------------------------------


def corner_clear(img):
    a = np.asarray(img.getchannel("A"))
    corners = [a[0, 0], a[0, -1], a[-1, 0], a[-1, -1]]
    return all(int(v) <= 4 for v in corners)


def anchor_ok(part, img):
    a = np.asarray(img.getchannel("A"))
    H, W = a.shape
    if part == "torso":
        return int(a[H - 3, W // 2]) > 40  # hips on the bottom centre
    if part in ("arm_upper", "arm_lower", "leg_upper", "leg_lower"):
        return int(a[2, W // 2]) > 40  # joint on the top centre
    if part == "foot":
        # ankle area around the pivot must be opaque
        px = int(0.35 * W)
        py = int((1 - 0.70) * H)
        return int(a[max(0, py - 2):py + 3, max(0, px - 2):px + 3].max()) > 40
    return True


def foot_points_right(img):
    a = np.asarray(img.getchannel("A")) > 8
    xs = np.where(a.any(axis=0))[0]
    if len(xs) == 0:
        return False
    px = 0.35 * img.width
    return bool((xs.max() - px) > (px - xs.min()))


def validate_set(spec, parts):
    rows = []
    ok = True
    for part, img in parts.items():
        size_expected = L.PART_SPECS[part][0]
        rec = {
            "part": part,
            "file": "%s/%s.png" % (spec["id"], part),
            "size": list(img.size),
            "sizeOk": img.size == size_expected,
            "mode": img.mode,
            "modeOk": img.mode == "RGBA",
            "cornerClear": corner_clear(img),
            "opaque": round(L.opaque_fraction(img), 4),
            "anchorOk": anchor_ok(part, img),
        }
        rec["opaqueOk"] = 0.10 <= rec["opaque"] <= 0.80
        if part == "foot":
            rec["toeRight"] = foot_points_right(img)
        if part in L.CORE_PARTS:
            base = Image.open(os.path.join(BASE_DIR, part + ".png")).convert("RGBA")
            rec["silhouetteDelta"] = round(L.silhouette_delta(base, img), 4)
        good = (rec["sizeOk"] and rec["modeOk"] and rec["cornerClear"] and
                rec["opaqueOk"] and rec["anchorOk"] and rec.get("toeRight", True))
        rec["ok"] = good
        ok = ok and good
        rows.append(rec)
    return ok, rows


# ----------------------------------------------------------------------------
# contact sheets
# ----------------------------------------------------------------------------


def _font(size=14):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def build_contact_sheet(specs, previews, out_path, scale=0.46):
    cols = 5
    cell_w = 132
    cell_h = 360
    pad = 8
    rows = (len(specs) + cols - 1) // cols
    W = cols * (cell_w + pad) + pad
    H = rows * (cell_h + pad) + pad + 26
    sheet = sprites_on_ground(BG_TOP, BG_BOT, W, H)
    d = ImageDraw.Draw(sheet)
    font = _font(12)
    for i, spec in enumerate(specs):
        img = previews[spec["id"]]
        sc = min((cell_w - 8) / img.width, (cell_h - 26) / img.height)
        im = img.resize((max(1, int(img.width * sc)), max(1, int(img.height * sc))), Image.LANCZOS)
        cx = pad + (i % cols) * (cell_w + pad) + (cell_w - im.width) // 2
        cy = pad + (i // cols) * (cell_h + pad) + (cell_h - 22 - im.height) // 2
        sheet.alpha_composite(im, (cx, cy))
        label = spec["id"]
        tw = d.textlength(label, font=font)
        d.text((pad + (i % cols) * (cell_w + pad) + (cell_w - tw) / 2,
                pad + (i // cols) * (cell_h + pad) + cell_h - 18), label,
               fill=(214, 200, 168, 255), font=font)
    d.text((W - 226, H - 20), "PUPPETEERS OF THE ABYSS - costumes", fill=(150, 140, 120, 255),
           font=font)
    sheet.convert("RGB").save(out_path)
    return sheet


def build_parts_sheet(specs, all_parts, out_path):
    """Grid: one row per costume, columns = parts."""
    cell = 96
    pad = 6
    cols = len(L.CORE_PARTS) + 1
    rows = len(specs)
    W = cols * (cell + pad) + pad
    H = rows * (cell + pad) + pad
    sheet = sprites_on_ground((38, 40, 48), (26, 28, 34), W, H)
    d = ImageDraw.Draw(sheet)
    font = _font(11)
    for r, spec in enumerate(specs):
        parts = all_parts[spec["id"]]
        for c, part in enumerate(L.CORE_PARTS):
            img = parts[part]
            sc = min((cell - 6) / img.width, (cell - 6) / img.height)
            im = img.resize((max(1, int(img.width * sc)), max(1, int(img.height * sc))), Image.LANCZOS)
            x = pad + c * (cell + pad) + (cell - im.width) // 2
            y = pad + r * (cell + pad) + (cell - im.height) // 2
            sheet.alpha_composite(im, (x, y))
        d.text((pad + len(L.CORE_PARTS) * (cell + pad) + 2, pad + r * (cell + pad) + cell // 2 - 4),
               spec["id"], fill=(210, 196, 164, 255), font=font)
    sheet.convert("RGB").save(out_path)


# ----------------------------------------------------------------------------
# manifest
# ----------------------------------------------------------------------------


def part_records(spec, parts):
    out = {}
    for part, img in parts.items():
        size, piv = L.PART_SPECS[part]
        out[part] = {
            "path": "costumes/%s/%s.png" % (spec["id"], part),
            "size": [img.width, img.height],
            "pivot": [piv[0], piv[1]],
            "ppu": 256,
        }
    return out


def build_manifest(specs, all_parts, validation, preview_paths):
    sets = []
    for spec in specs:
        parts = all_parts[spec["id"]]
        ok, rows = validation[spec["id"]]
        pal = spec.get("pal", {})
        materials = []
        seen = set()
        for v in pal.values():
            if isinstance(v, str) and v.startswith("#") and v.upper() not in seen:
                seen.add(v.upper())
                materials.append(v.upper())
        sets.append({
            "id": spec["id"],
            "nameRu": spec["name_ru"],
            "nameEn": spec["name_en"],
            "owner": spec["owner"],
            "location": spec.get("location", ""),
            "costumeId": spec["id"],
            "palette": materials,
            "materials": dict(pal),
            "parts": part_records(spec, parts),
            "hasScarf": "scarf" in parts,
            "withScarfRecommended": spec.get("with_scarf", True),
            "preview": "preview/%s_preview.png" % spec["id"],
            "previewHead": "Art/player/" + spec.get("head", "head.png"),
            "silhouette": spec.get("silhouette", ""),
            "suggestedBalance": {
                "field": "costumeId",
                "value": spec["id"],
                "withScarf": bool("scarf" in parts),
                "tint": "#FFFFFF (costumes are pre-coloured; keep tint neutral)",
                "headSprite": "unchanged (see previewHead)",
            },
            "validation": {
                "ok": ok,
                "parts": rows,
            },
        })
    manifest = {
        "schema": "puppeteers.costumes/1",
        "generator": "Tools/staging/costumes/gen_costumes.py",
        "engineContract": {
            "ppu": 256,
            "spriteRoot": "Assets/Game/Resources/Art/costumes/<costumeId>/<part>.png",
            "partNames": ["torso", "arm_upper", "arm_lower", "leg_upper", "leg_lower", "foot"],
            "optionalPart": "scarf",
            "pivots": {k: list(v[1]) for k, v in L.PART_SPECS.items()},
            "sizes": {k: list(v[0]) for k, v in L.PART_SPECS.items()},
            "fallback": "player/<part>",
        },
        "enemyCostumeMap": {
            "foyer": {"foyer_usher": "foyer_usher", "foyer_porter": "foyer_porter",
                      "foyer_guard": "foyer_guard", "foyer_mirror": "foyer_mirror"},
            "opera": {"opera_conductor": "opera_conductor", "opera_violinist": "opera_violinist",
                      "opera_chandelier": "opera_chandelier"},
            "circus": {"circus_juggler": "circus_juggler", "circus_strongman": "circus_strongman",
                       "circus_clown": "circus_clown"},
            "bosses": {"boss.usher": "boss_usher", "boss.richter": "boss_richter",
                       "boss.bonnie": "boss_bonnie", "boss.shadow": "shadow"},
            "player": "player",
        },
        "tintPolicy": {
            "rule": "costume PNGs already carry their final colours, so EnemyBalance.tint / "
                    "BossBalance.tint should be neutral (near #FFFFFF) when a costumeId is set; "
                    "the tint channel remains useful for hit flashes and location mood.",
            "neutral": "#FFFFFF",
            "legacyTintsKeepWorking": True,
        },
        "suggestedIntegration": {
            "rig": "PuppetRig.Create(..., string costumeId = null): all six paths become "
                   "costumes/<costumeId>/<part> when the folder exists, else player/<part>.",
            "art": "Art.GetCostume(costumeId, part, pivot) == Art.Get on "
                   "'costumes/<id>/<part>' with fallback to 'player/<part>' (cache stays keyed "
                   "by path|pivot|ppu, so nothing else changes).",
            "enemyBalance": "add: public string costumeId = \"\"; public bool scarf;",
            "bossBalance": "add: public string costumeId = \"\";",
            "enemyFactory": "EnemyFactory.Spawn(kind, parent, feet, level) -> costumeId from "
                            "level.id via enemyCostumeMap (fallback: player/... base look).",
            "withScarf": "PuppetEnemy/BossPuppet currently pass withScarf=false; pass the flag "
                         "from balance (true only for sets flagged hasScarf).",
        },
        "sets": sets,
    }
    return manifest


# ----------------------------------------------------------------------------
# main
# ----------------------------------------------------------------------------


def _load_from_disk(cid):
    parts = {}
    for part in L.CORE_PARTS:
        p = os.path.join(HERE, cid, part + ".png")
        if not os.path.exists(p):
            return None
        parts[part] = Image.open(p).convert("RGBA")
    sp = os.path.join(HERE, cid, "scarf.png")
    if os.path.exists(sp):
        parts["scarf"] = Image.open(sp).convert("RGBA")
    return parts


def main(argv):
    only = [a for a in argv if not a.startswith("--")]
    if only:
        specs = [s for s in D.COSTUMES if s["id"] in only]
        if not specs:
            print("unknown costume id(s): %s" % ", ".join(only))
            print("known ids:", ", ".join(s["id"] for s in D.COSTUMES))
            return 1
    else:
        specs = list(D.COSTUMES)
    specs = sorted(specs, key=priority_key)
    os.makedirs(PREVIEW_DIR, exist_ok=True)

    all_parts = {}
    validation = {}
    previews = {}
    report_lines = ["# Costume validation (auto-generated)", ""]

    for spec in specs:
        cid = spec["id"]
        print("[costume] building", cid)
        parts = build_parts(spec)
        out_dir = os.path.join(HERE, cid)
        os.makedirs(out_dir, exist_ok=True)
        for part, img in parts.items():
            img.save(os.path.join(out_dir, part + ".png"), optimize=True)
        # drop stale files (e.g. a scarf that the set no longer uses)
        for f in os.listdir(out_dir):
            if f.endswith(".png") and f[:-4] not in parts:
                os.remove(os.path.join(out_dir, f))
        preview = render_preview(spec, parts, os.path.join(PREVIEW_DIR, "%s_preview.png" % cid))
        previews[cid] = preview
        ok, rows = validate_set(spec, parts)
        validation[cid] = (ok, rows)
        all_parts[cid] = parts
        print("   validation:", "OK" if ok else "ISSUES")
        for rec in rows:
            flag = "ok" if rec["ok"] else "FAIL"
            delta = rec.get("silhouetteDelta")
            delta_txt = "%.3f" % delta if delta is not None and delta >= 0 else "n/a"
            report_lines.append("- `%s/%s` — %dx%d, opaque %.1f%%, alpha-delta %s — %s"
                                % (cid, rec["part"], rec["size"][0], rec["size"][1],
                                   rec["opaque"] * 100.0, delta_txt, flag))

    # when only some sets were rebuilt, pull the rest from disk for the sheets/manifest
    for spec in D.COSTUMES:
        cid = spec["id"]
        if cid in all_parts:
            continue
        parts = _load_from_disk(cid)
        if parts is None:
            continue
        all_parts[cid] = parts
        validation[cid] = validate_set(spec, parts)
        pv = os.path.join(PREVIEW_DIR, "%s_preview.png" % cid)
        previews[cid] = Image.open(pv).convert("RGBA") if os.path.exists(pv) else render_preview(spec, parts, pv)

    ordered = sorted([s for s in D.COSTUMES if s["id"] in all_parts], key=priority_key)
    complete = len(ordered) == len(D.COSTUMES)
    if complete:
        build_contact_sheet(ordered, previews, os.path.join(PREVIEW_DIR, "contact_sheet.png"))
        build_parts_sheet(ordered, all_parts, os.path.join(PREVIEW_DIR, "contact_sheet_parts.png"))

    total_parts = sum(len(v) for v in all_parts.values())
    all_ok = all(ok for ok, _ in validation.values())
    max_delta = 0.0
    min_delta = 9.0
    for _, rows in validation.values():
        for rec in rows:
            d = rec.get("silhouetteDelta")
            if d is not None:
                max_delta = max(max_delta, d)
                min_delta = min(min_delta, d)
    header = [
        "# Costume validation (auto-generated by gen_costumes.py)",
        "",
        "- costumes: **%d** (%d PNG parts + previews)" % (len(ordered), total_parts),
        "- all checks passed: **%s**" % ("yes" if all_ok else "NO"),
        "- checks per part: RGBA, exact canvas size, transparent background corners, "
        "opaque fraction 10-80%, joint anchor (pivot) present, toe points right",
        "- silhouette delta vs base player part (1 - IoU, higher = more distinct): "
        "min %.3f / max %.3f" % (min_delta, max_delta),
        "",
        "## Parts",
        "",
    ]
    report_lines = header + report_lines[1:]

    manifest = build_manifest(ordered, all_parts, validation, previews)
    with open(os.path.join(HERE, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    with open(os.path.join(HERE, "validation.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines) + "\n")
    print("[costume] manifest.json + validation.md written (%d/%d sets)"
          % (len(ordered), len(D.COSTUMES)))
    fails = [cid for cid, (ok, _) in validation.items() if not ok]
    if fails:
        print("FAILED sets:", ", ".join(fails))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

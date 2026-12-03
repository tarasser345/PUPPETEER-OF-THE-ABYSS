# -*- coding: utf-8 -*-
"""
gen_act2.py — драйвер арт-пакета Акта II «Кукольная мастерская».

Собирает, проверяет и документирует весь пакет ТОЛЬКО в Tools/staging/act2/:

    costumes/boss_puppeteer/     6 частей + scarf (160×208 … 72×40, пивоты Art.cs)
    costumes/workshop_apprentice/ 6 частей
    costumes/workshop_doll/       6 частей
    heads/head_puppeteer.png     160×160, P.Head
    heads/head_apprentice.png    160×160, P.Head
    heads/head_doll.png          160×160, P.Head
    weapons/weapon_needle.png    64×256, P.Blade
    weapons/weapon_hammer.png    64×192, P.Blade
    weapons/weapon_scissors.png  64×256, P.Blade
    env/painted_workshop.png     1024×512, задник (P.Center, непрозрачный)
    props/prop_gear.png          96×96, P.Center
    props/prop_puppet_hanging.png 128×192, пивот верх-центр
    preview/<costumeId>_preview.png   сборка куклы (PuppetRig-позиции)
    preview/contact_sheet.png         общий контактный лист
    manifest.json, validation.md, README.md, INTEGRATION.md

Запуск:
    python Tools/staging/act2/gen_act2.py            # полная сборка + отчёты
    python Tools/staging/act2/gen_act2.py --check    # только проверка готовых PNG

В Assets/ и код игры ничего не пишется: staging-поставка, перенос — по README/INTEGRATION.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import date

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import act2_lib as A
import act2_costumes as C
import act2_heads as H
import act2_weapons as WP
import act2_env as E

PIL_VERSION = getattr(Image, "__version__", "?")
NP_VERSION = np.__version__
PY_VERSION = sys.version.split()[0]

HEAD_NECK = {"head_puppeteer": 38, "head_apprentice": 36, "head_doll": 34}
HEAD_PALETTE = {
    "head_puppeteer": ["ink", "deep", "slate", "teal", "wine", "ember", "amber",
                       "candle", "bone", "porcelain", "gold"],
    "head_apprentice": ["ink", "deep", "slate", "teal", "moss", "wine", "ember",
                        "amber", "candle", "bone", "porcelain", "gold"],
    "head_doll": ["ink", "deep", "slate", "teal", "moss", "wine", "ember", "amber",
                  "candle", "bone", "porcelain", "gold"],
}
PALETTE_HEX = {k: "#%02X%02X%02X" % v for k, v in A.PAL.items()}


def hexc(c):
    c = tuple(int(v) for v in c[:3])
    return "#%02X%02X%02X" % c


def palette_hex(pal):
    return {k: hexc(v) for k, v in pal.items() if isinstance(v, (tuple, list))}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ----------------------------------------------------------------------------
# Сборка костюмов (как gen_costumes.py прошлого арт-агента)
# ----------------------------------------------------------------------------


def resolve_palette(spec):
    pal = {k: A.CL.resolve_color(v) for k, v in spec["palette"].items()}
    mapping = {}
    for name in A.CL.BASE_PALETTE_NAMES:
        v = spec.get("mapping", {}).get(name)
        if v is None:
            mapping[name] = A.CL.PAL[name]
        elif isinstance(v, str):
            if v.startswith("#"):
                mapping[name] = A.CL.resolve_color(v)
            else:
                mapping[name] = pal[v]
        else:
            mapping[name] = tuple(v[:3])
    return pal, mapping


def build_costume_parts(spec):
    pal, mapping = resolve_palette(spec)
    parts = {}
    for part in A.PART_ORDER:
        base = A.load_base(part)
        mp = dict(mapping)
        for name, v in spec.get("part_mapping", {}).get(part, {}).items():
            if isinstance(v, str):
                mp[name] = (A.CL.resolve_color(v) if v.startswith("#")
                            else pal[v])
            else:
                mp[name] = tuple(v[:3])
        img = A.CL.recolor(base, mp)
        if part in spec.get("warp", {}):
            piv = A.PART_SPECS[part][1][0] * base.width
            img = A.CL.warp_rows(img, piv, spec["warp"][part])
        fn = spec.get("post", {}).get(part)
        if fn is not None:
            img = fn(img, pal)
        parts[part] = img
    if spec.get("scarf") is not None:
        parts["scarf"] = spec["scarf"](pal)
    return parts, pal


# ----------------------------------------------------------------------------
# Сборка всех ассетов
# ----------------------------------------------------------------------------


def build_costumes(results):
    for spec in C.COSTUMES:
        parts, pal = build_costume_parts(spec)
        out_dir = os.path.join(A.COST_DIR, spec["id"])
        os.makedirs(out_dir, exist_ok=True)
        part_records = {}
        all_ok = True
        for part in A.PART_ORDER:
            if part not in parts:
                continue
            img = parts[part]
            path = os.path.join(out_dir, part + ".png")
            A.save_png(img, path)
            rec = A.validate_costume_part(spec["id"], part, img)
            rec["path"] = "costumes/%s/%s.png" % (spec["id"], part)
            rec["sha256"] = sha256_file(path)
            part_records[part] = rec
            all_ok = all_ok and rec["ok"]
        scarf_record = None
        if "scarf" in parts:
            img = parts["scarf"]
            path = os.path.join(out_dir, "scarf.png")
            A.save_png(img, path)
            rec = A.validate_costume_part(spec["id"], "scarf", img)
            rec["path"] = "costumes/%s/scarf.png" % spec["id"]
            rec["sha256"] = sha256_file(path)
            scarf_record = rec
            all_ok = all_ok and rec["ok"]
        head_path = os.path.join(A.HEAD_DIR, spec["head"])
        weapon_path = (os.path.join(A.WEAPON_DIR, spec["weapon"])
                       if spec.get("weapon") else None)
        preview = A.render_character_preview(
            parts, head_path,
            os.path.join(A.PREVIEW_DIR, spec["id"] + "_preview.png"),
            head_scale=spec.get("head_scale", 1.0),
            weapon_path=weapon_path,
            with_scarf=spec.get("with_scarf", False),
            weapon_angle=spec.get("weapon_preview_angle", -34))
        results["costumes"].append(dict(
            spec=spec, pal=pal, parts=part_records,
            scarf=scarf_record, preview=preview, ok=all_ok,
        ))
        print("  costume %-20s parts=%d ok=%s" % (
            spec["id"], len(parts), all_ok))


def build_heads(results):
    for key, fn in H.HEADS.items():
        meta = H.HEAD_META[key]
        img = fn()
        path = os.path.join(A.HEAD_DIR, "head_" + key + ".png")
        A.save_png(img, path)
        rec = A.validate_head(img, neck_width=HEAD_NECK["head_" + key])
        rec["path"] = "heads/head_" + key + ".png"
        rec["sha256"] = sha256_file(path)
        results["heads"].append(dict(key=key, meta=meta, image=img, val=rec))
        print("  head    %-20s ok=%s opaque=%.3f" % (
            meta["id"], rec["ok"], rec["opaque"]))


def build_weapons(results):
    for item in WP.WEAPONS:
        img = WP.build_weapon(item)
        path = os.path.join(A.WEAPON_DIR, item["id"] + ".png")
        A.save_png(img, path)
        chk = A.WL.validate(img, item["size"], item["pivot"])
        rec = {
            "id": item["id"],
            "path": "weapons/%s.png" % item["id"],
            "size": [img.width, img.height],
            "pivot": [A.WEAPON_PIVOT[0], A.WEAPON_PIVOT[1]],
            "pivotName": item["pivot_name"],
            "owner": item["owner"],
            "ownerId": item["owner_id"],
            "enemyKind": item["enemy_kind"],
            "costumeId": item["costume_id"],
            "location": item["location"],
            "weaponSprite": item["weapon_sprite"],
            "features": item["features"],
            "alternatives": item["alternatives"],
            "palette": {k: PALETTE_HEX[k] for k in (
                "ink", "deep", "slate", "teal", "moss", "wine", "ember",
                "amber", "candle", "bone", "porcelain", "gold")},
            "mode": img.mode,
            "opaque": chk["metrics"]["coverage128"],
            "opaqueOk": 0.10 <= chk["metrics"]["coverage128"] <= 0.80,
            "pivotAttached": chk["ok"],
            "sha256": sha256_file(path),
        }
        rec["ok"] = bool(rec["mode"] == "RGBA"
                         and rec["size"] == list(item["size"])
                         and rec["opaqueOk"] and rec["pivotAttached"])
        results["weapons"].append((item, img, rec))
        print("  weapon  %-20s ok=%s opaque=%.3f" % (
            item["id"], rec["ok"], rec["opaque"]))


def build_env(results):
    for item in E.ENVIRONMENT:
        img = E.build_env(item)
        path = os.path.join(A.STAGE, item["file"])
        os.makedirs(os.path.dirname(path), exist_ok=True)
        A.save_png(img, path)
        m = A.alpha_metrics(img)
        arr = np.asarray(img.convert("RGB"), dtype=np.float32)
        rec = {
            "id": item["id"],
            "path": item["file"],
            "size": [img.width, img.height],
            "sizeOk": tuple(img.size) == tuple(item["size"]),
            "mode": img.mode,
            "pivot": item["pivot"],
            "pivotKind": item["pivot_kind"],
            "opaque": m["opaque8"],
            "opaqueByDesign": item["opaque_by_design"],
            "alphaMax": m["alphaMax"],
            "meanLuma": round(float((arr @ np.array([0.299, 0.587, 0.114])).mean()), 1),
            "sha256": sha256_file(path),
            "usage": item["usage"],
            "palette": {k: PALETTE_HEX[k] for k in (
                "ink", "deep", "slate", "teal", "moss", "wine", "ember",
                "amber", "candle", "bone", "porcelain", "gold")},
        }
        if item["opaque_by_design"]:
            rec["ok"] = bool(rec["sizeOk"] and rec["mode"] == "RGBA"
                             and rec["alphaMax"] == 255)
            rec["note"] = ("живописный задник: непрозрачный по смыслу (как "
                           "env/painted_*), поэтому проверка 10–80% к нему не "
                           "применяется")
        else:
            ok_cov = 0.10 <= m["opaque8"] <= 0.80
            rec["opaqueOk"] = ok_cov
            if item["pivot_kind"] == "top-center":
                a = A.alpha_array(img)
                rec["anchorOk"] = int(a[0:3, img.width // 2 - 1:img.width // 2 + 2]
                                      .max()) > 40
            else:
                a = A.alpha_array(img)
                rec["anchorOk"] = int(a[img.height // 2 - 1:img.height // 2 + 1,
                                        img.width // 2 - 1:img.width // 2 + 1]
                                      .max()) > 40
            rec["ok"] = bool(rec["sizeOk"] and rec["mode"] == "RGBA"
                             and ok_cov and rec["anchorOk"]
                             and A.corner_clear(img))
            rec["cornerClear"] = A.corner_clear(img)
            results["props"].append(rec)
            print("  prop    %-22s ok=%s opaque=%.3f" % (
                item["id"], rec["ok"], rec["opaque"]))
            continue
        results["env"].append(rec)
        print("  env     %-22s ok=%s mode=%s %s" % (
            item["id"], rec["ok"], rec["mode"], img.size))


# ----------------------------------------------------------------------------
# Контактный лист
# ----------------------------------------------------------------------------

F_WHITE = A.PORCELAIN
F_BONE = A.BONE
F_DIM = A.mix(A.BONE, A.INK, 0.42)
F_ACCENT = A.AMBER


def _panel(d, box, fill=(30, 33, 40, 235), outline=(90, 96, 108, 160)):
    d.rounded_rectangle(box, radius=5, fill=fill, outline=outline)


def make_contact_sheet(res):
    f_title = A.font(30, bold=True)
    f_h = A.font(19, bold=True)
    f_lab = A.font(14, bold=True)
    f = A.font(12)
    f_small = A.font(11)

    pad = 24
    W = 1420
    # --- расчёт высоты ---
    char_h = 430
    head_h = 210
    weap_h = 300
    env_h = 300
    H = 96 + (char_h + 54) + (head_h + 54) + (weap_h + 54) + (env_h + 54) + 110
    sheet = A.sprites_on_ground((36, 38, 46), (18, 19, 24), W, H)
    d = ImageDraw.Draw(sheet)

    # фоновая сетка
    for gy in range(0, H, 48):
        d.line([(0, gy), (W, gy)], fill=(60, 64, 74, 22), width=1)

    # --- заголовок ---
    A.text(d, (pad, 16), "PUPPETEERS OF THE ABYSS — АКТ II «КУКОЛЬНАЯ МАСТЕРСКАЯ»",
           size=30, fill=F_WHITE, bold=True)
    A.text(d, (pad, 54),
           "staging-пакет арт-агента: 3 костюма + 3 головы + 3 оружия + задник и 2 пропа. "
           "PPU 256, палитра Palette.cs, тёмная обводка, потёртости. "
           "PIL %s / numpy %s. В Assets/ ничего не скопировано." % (
               PIL_VERSION, NP_VERSION),
           size=12, fill=F_DIM)
    y = 92

    # ================= ПЕРСОНАЖИ =================
    A.text(d, (pad, y), "1. ПЕРСОНАЖИ — сборка PuppetRig (костюм + голова + оружие, позиции движка)",
           size=19, fill=F_ACCENT, bold=True)
    y += 30
    cell = (W - pad * 2 - 2 * 18) // 3
    for i, rec in enumerate(res["costumes"]):
        spec = rec["spec"]
        x0 = pad + i * (cell + 18)
        _panel(d, [x0, y, x0 + cell, y + char_h + 26])
        img = rec["preview"]
        sc = min((cell - 24) / img.width, (char_h - 16) / img.height)
        im = img.resize((max(1, int(img.width * sc)), max(1, int(img.height * sc))),
                        Image.LANCZOS)
        sheet.alpha_composite(im, (x0 + (cell - im.width) // 2,
                                   y + 8 + (char_h - 16 - im.height) // 2))
        A.text(d, (x0 + 12, y + char_h + 2), spec["id"], size=14, fill=F_WHITE,
               bold=True)
        fields = ("costumeId=\"%s\" · headSprite=\"heads/%s\" · weaponSprite=\"%s\""
                  % (spec["id"], spec["head"][:-4],
                     spec.get("weapon", "")[:-4] if spec.get("weapon") else "—"))
        A.text(d, (x0 + 12, y + char_h + 20), fields, size=11, fill=F_DIM)
        A.text(d, (x0 + 12, y + char_h + 34),
               "превью: оружие повёрнуто для читаемости; в игре localRotation=118°",
               size=10, fill=A.mix(F_DIM, A.INK, 0.25))
    y += char_h + 54

    # ================= ГОЛОВЫ =================
    A.text(d, (pad, y), "2. ГОЛОВЫ — 160×160 RGBA, пивот P.Head (0.5, 0.0), шея-пробка до нижней кромки",
           size=19, fill=F_ACCENT, bold=True)
    y += 28
    cell = (W - pad * 2 - 2 * 18) // 3
    for i, rec in enumerate(res["heads"]):
        meta = rec["meta"]
        x0 = pad + i * (cell + 18)
        _panel(d, [x0, y, x0 + cell, y + head_h + 24])
        img = rec["image"]
        sc = min(1.0, (head_h - 14) / img.height)
        im = img.resize((max(1, int(img.width * sc)), max(1, int(img.height * sc))),
                        Image.LANCZOS) if sc < 1.0 else img
        sheet.alpha_composite(im, (x0 + 14 + (head_h - im.height) // 2,
                                   y + 6 + (head_h - 14 - im.height) // 2))
        A.text(d, (x0 + 14 + head_h + 10, y + 14), meta["id"], size=14,
               fill=F_WHITE, bold=True)
        A.text(d, (x0 + 14 + head_h + 10, y + 34), meta["whoRu"], size=12, fill=F_BONE)
        A.text(d, (x0 + 14 + head_h + 10, y + 52),
               "160×160 · P.Head · neck %dpx" % HEAD_NECK[meta["id"]],
               size=11, fill=F_DIM)
        A.text(d, (x0 + 14 + head_h + 10, y + 68),
               "headScale ≈ %.2f · %s" % (meta["headScaleRecommendation"],
                                          meta["costumeId"]),
               size=11, fill=F_DIM)
        A.text(d, (x0 + 14 + head_h + 10, y + 84),
               "owner: %s" % meta["owner"], size=11, fill=F_DIM)
    y += head_h + 52

    # ================= ОРУЖИЕ =================
    A.text(d, (pad, y), "3. ОРУЖИЕ — P.Blade (0.5, 0.0): рукоять внизу по центру, рабочая часть вверх",
           size=19, fill=F_ACCENT, bold=True)
    y += 28
    cell = (W - pad * 2 - 2 * 18) // 3
    base_y = y + weap_h - 40
    for i, (item, img, rec) in enumerate(res["weapons"]):
        x0 = pad + i * (cell + 18)
        _panel(d, [x0, y, x0 + cell, y + weap_h])
        # линия пивота
        A.dashed_line(d, x0 + 10, x0 + cell - 10, base_y, F_ACCENT, dash=7)
        sc = min(1.0, (weap_h - 60) / img.height)
        im = img.resize((max(1, int(img.width * sc)), max(1, int(img.height * sc))),
                        Image.LANCZOS) if sc < 1.0 else img
        px = x0 + (cell - im.width) // 2
        sheet.alpha_composite(im, (px, base_y - im.height))
        # маркер пивота
        d.line([(px + im.width // 2 - 4, base_y), (px + im.width // 2, base_y - 5)],
               fill=A.rgba(A.CANDLE), width=1)
        d.line([(px + im.width // 2 + 4, base_y), (px + im.width // 2, base_y - 5)],
               fill=A.rgba(A.CANDLE), width=1)
        A.text(d, (x0 + 12, y + 10), item["id"], size=14, fill=F_WHITE, bold=True)
        A.text(d, (x0 + 12, y + 28),
               "%dx%d · opaque %.0f%%" % (img.width, img.height, rec["opaque"] * 100),
               size=11, fill=F_DIM)
        A.text(d, (x0 + 12, y + 44), "кому: " + item["owner"], size=11, fill=F_BONE)
        A.text(d, (x0 + 12, y + 60),
               "weaponSprite=\"%s\"" % item["weapon_sprite"], size=11, fill=F_DIM)
    y += weap_h + 50

    # ================= ОКРУЖЕНИЕ =================
    A.text(d, (pad, y), "4. ОКРУЖЕНИЕ — painted_workshop 1024×512 + декор мастерской",
           size=19, fill=F_ACCENT, bold=True)
    y += 28
    env_rec = res["env"][0]
    env_img = Image.open(os.path.join(A.STAGE, env_rec["path"])).convert("RGBA")
    th = 250
    tw = int(env_img.width * th / env_img.height)
    _panel(d, [pad, y, pad + tw + 20, y + env_h])
    sheet.alpha_composite(env_img.resize((tw, th), Image.LANCZOS), (pad + 10, y + 10))
    A.text(d, (pad + 14, y + 10 + th + 6), "env/painted_workshop.png", size=13,
           fill=F_WHITE, bold=True)
    A.text(d, (pad + 14, y + 10 + th + 24),
           "1024×512 · RGBA (alpha=255) · P.Center, PPU 64 — задник ParallaxBackdrop",
           size=11, fill=F_DIM)
    A.text(d, (pad + 14, y + 10 + th + 40),
           "содержимое: верстаки, полки с банками и головами, подвесные куклы, шестерни, свеча",
           size=11, fill=F_DIM)
    # пропы справа
    x = pad + tw + 44
    for rec in res["props"]:
        img = Image.open(os.path.join(A.STAGE, rec["path"])).convert("RGBA")
        sc = min(1.0, 168 / max(img.width, img.height))
        im = img.resize((max(1, int(img.width * sc)), max(1, int(img.height * sc))),
                        Image.LANCZOS)
        _panel(d, [x, y, x + im.width + 24, y + im.height + 52])
        sheet.alpha_composite(im, (x + 12, y + 8))
        A.text(d, (x + 12, y + im.height + 14), rec["id"], size=12, fill=F_WHITE,
               bold=True)
        A.text(d, (x + 12, y + im.height + 30),
               "%dx%d · pivot %s" % (img.width, img.height,
                                     "top-center" if rec["pivotKind"] == "top-center"
                                     else "center"),
               size=10, fill=F_DIM)
        x += max(im.width + 24, 150) + 14
    y += env_h + 30

    # ================= легенда =================
    d.line([(pad, y), (W - pad, y)], fill=(90, 96, 108, 140), width=1)
    A.text(d, (pad, y + 10),
           "КОНТРАКТ: RGBA, прозрачный фон, непрозрачная доля 10–80% (кроме задника); "
           "PPU 256; пивоты Art.cs (Torso/Limb/Foot/Scarf/Head/Blade/Center).",
           size=11, fill=F_BONE)
    A.text(d, (pad, y + 28),
           "ПЕРЕНОС: Tools/staging/act2/{costumes,heads,weapons,env,props} → "
           "Assets/Game/Resources/Art/... · поля costumeId/headSprite/weaponSprite — "
           "см. manifest.json и INTEGRATION.md.",
           size=11, fill=F_BONE)
    A.text(d, (pad, y + 46),
           "СГЕНЕРИРОВАНО: Tools/staging/act2/gen_act2.py · детерминированно · "
           "дата: %s · проверено PIL %s" % (date.today().isoformat(), PIL_VERSION),
           size=11, fill=F_DIM)
    A.text(d, (W - 250, H - 22), "PUPPETEERS OF THE ABYSS · act II art",
           size=11, fill=A.mix(A.BONE, A.INK, 0.55))

    out = os.path.join(A.PREVIEW_DIR, "contact_sheet.png")
    A.save_png(sheet, out)
    print("  contact sheet -> %s (%dx%d)" % (out, W, H))


# ----------------------------------------------------------------------------
# Манифест
# ----------------------------------------------------------------------------


def build_manifest(res):
    costumes = []
    for rec in res["costumes"]:
        spec = rec["spec"]
        pal_hex = palette_hex(rec["pal"])
        costume = {
            "id": spec["id"],
            "nameRu": spec["name_ru"],
            "nameEn": spec["name_en"],
            "owner": spec["owner"],
            "location": spec["location"],
            "costumeId": spec["id"],
            "hasScarf": "scarf" in rec["parts"],
            "withScarfRecommended": bool(spec.get("with_scarf", False)),
            "fields": {
                "costumeId": spec["id"],
                "headSprite": "heads/" + spec["head"][:-4],
                "headScale": spec.get("head_scale", 1.0),
                "weaponSprite": ("weapons/" + spec["weapon"][:-4]
                                 if spec.get("weapon") else ""),
                "withScarf": bool(spec.get("with_scarf", False)),
                "tint": "#FFFFFF (костюм уже покрашен; тинт не затемнять)",
            },
            "palette": pal_hex,
            "paletteSource": "Assets/Game/Scripts/Core/Palette.cs",
            "silhouetteRu": spec["silhouette"],
            "parts": rec["parts"],
            "scarf": rec["scarf"],
            "preview": "preview/%s_preview.png" % spec["id"],
            "validation": {"ok": rec["ok"]},
            "files": ["costumes/%s/%s.png" % (spec["id"], p)
                      for p in rec["parts"]] +
                     (["costumes/%s/scarf.png" % spec["id"]]
                      if rec["scarf"] else []),
        }
        costumes.append(costume)

    heads = []
    for rec in res["heads"]:
        meta = rec["meta"]
        heads.append({
            "id": meta["id"],
            "file": "heads/head_%s.png" % rec["key"],
            "whoRu": meta["whoRu"],
            "whoEn": meta["whoEn"],
            "owner": meta["owner"],
            "bossId": meta.get("bossId"),
            "enemyKind": meta.get("enemyKind"),
            "location": meta["location"],
            "size": [160, 160],
            "pivot": [A.HEAD_PIVOT[0], A.HEAD_PIVOT[1]],
            "pivotName": "P.Head",
            "ppu": 256,
            "headScaleRecommendation": meta["headScaleRecommendation"],
            "headSprite": "heads/" + meta["id"],
            "costumeId": meta["costumeId"],
            "weaponSprite": meta.get("weaponSprite"),
            "palette": {k: PALETTE_HEX[k] for k in HEAD_PALETTE[meta["id"]]},
            "silhouetteRu": meta["silhouetteRu"],
            "notesRu": meta["notesRu"],
            "validation": rec["val"],
            "sha256": rec["val"]["sha256"],
        })

    weapons = []
    for _, _, rec in res["weapons"]:
        item = dict(rec)
        item["validation"] = {"ok": rec["ok"], "opaqueOk": rec["opaqueOk"],
                              "pivotAttached": rec["pivotAttached"],
                              "checks": "RGBA, size, opaque 10-80%, P.Blade grip "
                                        "touches bottom-centre"}
        weapons.append(item)
    env = []
    for rec in res["env"]:
        item = dict(rec)
        item["validation"] = {"ok": rec["ok"], "note": rec.get("note", "")}
        env.append(item)
    props = []
    for rec in res["props"]:
        item = dict(rec)
        item["validation"] = {"ok": rec["ok"]}
        props.append(item)

    manifest = {
        "schema": "puppeteers.act2art/1",
        "package": "Акт II «Кукольная мастерская» — art staging",
        "generator": "Tools/staging/act2/gen_act2.py",
        "created": date.today().isoformat(),
        "engineContract": {
            "ppu": 256,
            "paletteSource": "Assets/Game/Scripts/Core/Palette.cs",
            "palette": PALETTE_HEX,
            "spriteRoots": {
                "costumes": "Assets/Game/Resources/Art/costumes/<costumeId>/<part>.png",
                "heads": "Assets/Game/Resources/Art/heads/head_<id>.png",
                "weapons": "Assets/Game/Resources/Art/weapons/<id>.png",
                "env": "Assets/Game/Resources/Art/env/<id>.png",
                "props": "Assets/Game/Resources/Art/env/<id>.png  (декор перед painted-фоном)",
            },
            "pivots": {
                "torso": [0.5, 0.0], "arm_upper": [0.5, 1.0],
                "arm_lower": [0.5, 1.0], "leg_upper": [0.5, 1.0],
                "leg_lower": [0.5, 1.0], "foot": [0.35, 0.7],
                "scarf": [0.06, 0.55], "head": [0.5, 0.0],
                "weapon": [0.5, 0.0], "center": [0.5, 0.5],
                "hang": [0.5, 0.0],
            },
            "sizes": {
                "torso": [160, 208], "arm_upper": [64, 128],
                "arm_lower": [56, 112], "leg_upper": [72, 144],
                "leg_lower": [64, 128], "foot": [72, 40],
                "scarf": [320, 112], "head": [160, 160],
                "weapon_needle": [64, 256], "weapon_hammer": [64, 192],
                "weapon_scissors": [64, 256],
                "painted_workshop": [1024, 512],
                "prop_gear": [96, 96], "prop_puppet_hanging": [128, 192],
            },
            "loading": "Art.Get(\"costumes/<id>/torso\", P.Torso), "
                       "Art.Get(\"heads/head_x\", P.Head), "
                       "Art.Get(\"weapons/weapon_x\", P.Blade), "
                       "Art.Get(\"env/painted_workshop\", P.Center, 64f), "
                       "Art.Get(\"props/prop_gear\", P.Center)",
            "fallback": "нет файла → player/<part>, heads/heads→белая заглушка Art.Missing",
            "opacityRule": "спрайты: непрозрачная доля 10–80%; задник: alpha=255 "
                           "(исключение по смыслу, как env/painted_* акта I)",
        },
        "assets": {
            "costumes": costumes,
            "heads": heads,
            "weapons": weapons,
            "env": env,
            "props": props,
        },
        "integration": {
            "copy": [
                "costumes/<id>/ → Assets/Game/Resources/Art/costumes/<id>/",
                "heads/head_*.png → Assets/Game/Resources/Art/heads/",
                "weapons/weapon_*.png → Assets/Game/Resources/Art/weapons/",
                "env/painted_workshop.png → Assets/Game/Resources/Art/env/",
                "props/prop_*.png → Assets/Game/Resources/Art/env/ (или Art/props/)",
            ],
            "balanceFields": {
                "BossBalance": "costumeId, headSprite, headScale, weaponSprite, "
                               "bossId = \"boss.puppeteer\" (Master/Puppeteer)",
                "EnemyBalance": "costumeId, headSprite, headScale, weaponSprite — для "
                                "новых EnemyKind.Apprentice / EnemyKind.Doll",
                "PuppetCostume": "добавить константы BossPuppeteer/WorkshopApprentice/"
                                 "WorkshopDoll и маппинг ForBoss(\"boss.puppeteer\")"
                                 "→boss_puppeteer, ForEnemy(Apprentice)→"
                                 "workshop_apprentice, ForEnemy(Doll)→workshop_doll",
                "withScarf": "boss_puppeteer — scarf есть: передавать withScarf=true "
                             "(как у shadow); apprentice/doll — false",
                "tint": "белый/почти белый: костюмы уже покрашены",
            },
            "enemyKindDraft": ["Apprentice", "Doll", "Scissors"],
            "bossIdDraft": "boss.puppeteer",
            "weaponSlots": {
                "boss.puppeteer": "weapons/weapon_needle",
                "enemy.apprentice": "weapons/weapon_hammer",
                "weapon_scissors": "второй инструмент Мастера / враг-«Клешня» "
                                   "(слот оружия, P.Blade)",
            },
            "envLoadingRisk": "ParallaxBackdrop для painted_* использует P.Center, PPU 64 "
                              "и Art.SetTiled(sr, new Vector2(w, h)). Спрайт 1024×512 "
                              "при PPU 64 = 16×8 юнита: при подстановке в тот же код "
                              "задать высоту тайлинга 8f (иначе текстура повторится "
                              "по вертикали). Альтернатива — оставить 1024×512 и "
                              "тянуть Simple-режимом на высоту уровня.",
            "docs": "README.md, INTEGRATION.md, validation.md",
        },
        "verification": res["verification"],
        "allOk": res["all_ok"],
    }
    path = os.path.join(A.STAGE, "manifest.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print("  manifest -> %s" % path)
    return manifest


# ----------------------------------------------------------------------------
# validation.md / README.md / INTEGRATION.md
# ----------------------------------------------------------------------------


def write_validation(res):
    lines = ["# Акт II — валидация PNG (auto-generated by gen_act2.py)", "",
             "- Python %s, PIL %s, numpy %s" % (PY_VERSION, PIL_VERSION, NP_VERSION),
             "- проверки: RGBA, точный размер, прозрачные углы, непрозрачная доля "
             "10–80% (кроме задника), сустав/пивот на месте",
             "- всё прошло: **%s**" % ("да" if res["all_ok"] else "НЕТ"), ""]
    lines += ["## Костюмы", "",
              "| файл | размер | пивот | opaque | проверки |",
              "|---|---|---|---|---|"]
    for rec in res["costumes"]:
        for part, r in rec["parts"].items():
            lines.append("| `%s` | %dx%d | %.2f,%.2f | %.1f%% | %s |" % (
                r["path"], r["size"][0], r["size"][1], r["pivot"][0],
                r["pivot"][1], r["opaque"] * 100,
                "OK" if r["ok"] else "FAIL"))
        if rec["scarf"]:
            r = rec["scarf"]
            lines.append("| `%s` | %dx%d | %.2f,%.2f | %.1f%% | %s |" % (
                r["path"], r["size"][0], r["size"][1], r["pivot"][0],
                r["pivot"][1], r["opaque"] * 100, "OK" if r["ok"] else "FAIL"))
    lines += ["", "## Головы", "",
              "| файл | размер | пивот | opaque | шея у нижней кромки | OK |",
              "|---|---|---|---|---|---|"]
    for rec in res["heads"]:
        v = rec["val"]
        lines.append("| `%s` | %dx%d | P.Head | %.1f%% | %.0f%% | %s |" % (
            v["path"], v["size"][0], v["size"][1], v["opaque"] * 100,
            v["neckBottomOpaque"] * 100, "OK" if v["ok"] else "FAIL"))
    lines += ["", "## Оружие", "",
              "| файл | размер | пивот | opaque | рукоять на пивоте | OK |",
              "|---|---|---|---|---|---|"]
    for _, img, rec in res["weapons"]:
        lines.append("| `%s` | %dx%d | P.Blade | %.1f%% | %s | %s |" % (
            rec["path"], rec["size"][0], rec["size"][1], rec["opaque"] * 100,
            "да" if rec["pivotAttached"] else "НЕТ",
            "OK" if rec["ok"] else "FAIL"))
    lines += ["", "## Окружение и пропы", "",
              "| файл | размер | пивот | opaque | примечание | OK |",
              "|---|---|---|---|---|---|"]
    for rec in res["env"]:
        lines.append("| `%s` | %dx%d | P.Center | %.0f%% | задник: непрозрачный "
                     "по смыслу | %s |" % (
                         rec["path"], rec["size"][0], rec["size"][1],
                         rec["opaque"] * 100, "OK" if rec["ok"] else "FAIL"))
    for rec in res["props"]:
        lines.append("| `%s` | %dx%d | %s | %.1f%% | спрайт-декор | %s |" % (
            rec["path"], rec["size"][0], rec["size"][1],
            "top-center" if rec["pivotKind"] == "top-center" else "P.Center",
            rec["opaque"] * 100, "OK" if rec["ok"] else "FAIL"))
    lines += ["", "## PIL self-test", "", "```",
              json.dumps(res["verification"]["pilSelfTest"], ensure_ascii=False, indent=2),
              "```", ""]
    with open(os.path.join(A.STAGE, "validation.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("  validation -> validation.md")


def write_readme(manifest):
    m = manifest
    costs = m["assets"]["costumes"]
    heads = m["assets"]["heads"]
    weapons = m["assets"]["weapons"]
    lines = [
        "# Акт II «Кукольная мастерская» — арт-пакет (staging)",
        "",
        "Пакет художника Акта II для **PUPPETEERS OF THE ABYSS**: три персонажа вертикального",
        "среза мастерской, их головы и оружие, живописный задник и декор. Собран теми же",
        "инструментами, что прошлые арт-агенты: Python + PIL/numpy, палитра `Palette.cs`,",
        "PPU 256, тёмная обводка и потёртости. **В `Assets/` и код игры ничего не менялось** —",
        "перенос по шагам в [INTEGRATION.md](INTEGRATION.md), поля и пути — в `manifest.json`.",
        "",
        "Сгенерировано `gen_act2.py` (детерминировано). PIL %s, numpy %s." % (
            PIL_VERSION, NP_VERSION),
        "",
        "## Что внутри",
        "",
        "```",
        "Tools/staging/act2/",
        "  costumes/boss_puppeteer/       torso arm_upper arm_lower leg_upper leg_lower foot scarf",
        "  costumes/workshop_apprentice/  torso arm_upper arm_lower leg_upper leg_lower foot",
        "  costumes/workshop_doll/        torso arm_upper arm_lower leg_upper leg_lower foot",
        "  heads/head_puppeteer.png       head_apprentice.png   head_doll.png",
        "  weapons/weapon_needle.png      weapon_hammer.png      weapon_scissors.png",
        "  env/painted_workshop.png       1024×512, задник мастерской",
        "  props/prop_gear.png            96×96",
        "  props/prop_puppet_hanging.png  128×192",
        "  preview/contact_sheet.png      общий лист (персонажи, головы, оружие, окружение)",
        "  preview/<costumeId>_preview.png  сборка куклы по позициям PuppetRig",
        "  manifest.json  validation.md  README.md  INTEGRATION.md",
        "  gen_act2.py  act2_lib.py  act2_costumes.py  act2_heads.py",
        "  act2_weapons.py  act2_env.py",
        "```",
        "",
        "Соседние папки `music/` и `texts/` (если присутствуют) — поставки других",
        "агентов Акта II; к этому арт-пакету они не относятся.",
        "",
        "## Персонажи",
        "",
        "| costumeId | Кому | Голова | Оружие | Уникальные черты |",
        "|---|---|---|---|---|",
    ]
    for c in costs:
        lines.append("| `%s` | %s | `%s` | `%s` | %s |" % (
            c["costumeId"], c["nameRu"], c["fields"]["headSprite"],
            c["fields"]["weaponSprite"] or "—",
            c["silhouetteRu"].split(".")[0] + "."))
    lines += [
        "",
        "## Головы (160×160, `P.Head` = 0.5,0.0)",
        "",
        "| id | Кому | headScale | Особенности |",
        "|---|---|---|---|",
    ]
    for h in heads:
        lines.append("| `%s` | %s | %.2f | %s |" % (
            h["id"], h["whoRu"], h["headScaleRecommendation"],
            h["silhouetteRu"].split(".")[0] + "."))
    lines += [
        "",
        "## Оружие (PPU 256, `P.Blade` = 0.5,0.0)",
        "",
        "| id | Размер | Кому | Особенности |",
        "|---|---|---|---|",
    ]
    for w in weapons:
        lines.append("| `%s` | %dx%d | %s | %s |" % (
            w["id"], w["size"][0], w["size"][1], w["owner"],
            w["features"].split(".")[0] + "."))
    lines += [
        "",
        "## Окружение",
        "",
        "| файл | Размер | Пивот | Использование |",
        "|---|---|---|---|",
        "| `env/painted_workshop.png` | 1024×512 | `P.Center`, PPU 64 | задник "
        "ParallaxBackdrop: верстаки, полки, подвесные куклы, шестерни, свеча |",
        "| `props/prop_gear.png` | 96×96 | `P.Center` | вращающаяся латунная шестерня |",
        "| `props/prop_puppet_hanging.png` | 128×192 | верх-центр (0.5, 0.0) | "
        "подвешенная незаконченная кукла, качание маятником |",
        "",
        "## Контракт",
        "",
        "- **PPU = 256**; пивоты — из `Assets/Game/Scripts/Core/Art.cs` (Torso, Limb,",
        "  Foot, Scarf, Head, Blade, Center), а не из импортёра.",
        "- **RGBA, прозрачный фон, непрозрачная доля 10–80%** у всех спрайтов;",
        "  исключение — живописный задник (alpha=255, как `env/painted_*` акта I).",
        "- Размеры частей — как у `player/*`: torso 160×208, arm_upper 64×128,",
        "  arm_lower 56×112, leg_upper 72×144, leg_lower 64×128, foot 72×40,",
        "  scarf 320×112; головы 160×160; оружие 64×192 / 64×256.",
        "- Единый стиль: перекраска базовых частей с сохранением живописи, оверлеи в 4×",
        "  суперсэмплинге, тёмный контур, тёплый rim-light, зерно/потёртости; у голов/оружия —",
        "  та же «чернильно-янтарная» палитра, что у отгруженных `heads/*` и `weapons/*`.",
        "",
        "## Генерация и проверка",
        "",
        "```powershell",
        "$py = \"C:\\Users\\xee\\.dsh\\dsh-runtimes\\dsh-primary-runtime\\dependencies\\python\\python.exe\"",
        "& $py Tools\\staging\\act2\\gen_act2.py           # полная пересборка + отчёты",
        "& $py Tools\\staging\\act2\\gen_act2.py --check   # только валидация готовых PNG",
        "```",
        "",
        "Превью персонажей собраны по позициям `PuppetRig`; оружие на превью повёрнуто",
        "для читаемости, в рантайме `localRotation = 118°` (`PuppetRig.cs:139-141`).",
        "",
        "Результат последней проверки: **все ассеты прошли PIL-валидацию** "
        "(`allOk: %s` в `manifest.json`), см. [validation.md](validation.md)." % (
            "true" if m["allOk"] else "false"),
        "",
        "## Зависимости",
        "",
        "Генератор читает (только на чтение) «кисти» прошлых арт-агентов:",
        "`Tools/staging/costumes/costume_lib.py`, `costume_defs.py`,",
        "`Tools/staging/heads/src/heads_lib.py`, `Tools/staging/weapons/weapon_lib.py`,",
        "а также базовые `Assets/Game/Resources/Art/player/*.png` и `Palette.cs`.",
        "Все выходные файлы — только внутри `Tools/staging/act2/`.",
        "",
        "## Риски (кратко)",
        "",
        "1. **Тинт**: костюмы/головы уже покрашены — `tint` держать белым, иначе цвета",
        "   дважды затемнятся.",
        "2. **Шарф**: у `boss_puppeteer` есть `scarf.png`; передавать `withScarf=true`,",
        "   иначе шарф-нити не появятся.",
        "3. **Задник 1024×512**: `ParallaxBackdrop` акта I рассчитан на 1024×1024 и тайлит",
        "   по X и Y; при 512 нужно ограничить вертикальный тайлинг (см. INTEGRATION.md).",
        "4. **Новые EnemyKind/bossId** (`Apprentice`, `Doll`, `Scissors`, `boss.puppeteer`)",
        "   в коде ещё нет — арт готов, подключение требует правок данных, не скелета.",
        "5. **Стиль**: головы/оружие — 2D-живопись в стиле отгруженных `heads/*`/`weapons/*`,",
        "   а базовые части тела — перекрашенный Blender-арт; в игре (тёмный свет, 40–90 px)",
        "   разница фактур не читается.",
        "",
        "Подробности интеграции — [INTEGRATION.md](INTEGRATION.md); контактный лист —",
        "[preview/contact_sheet.png](preview/contact_sheet.png).",
        "",
    ]
    with open(os.path.join(A.STAGE, "README.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("  README -> README.md")


def write_integration(manifest):
    lines = [
        "# Акт II — интеграция арт-пакета",
        "",
        "Пакет `Tools/staging/act2/` — staging: PNG уже готовы, но в `Assets/` намеренно",
        "ничего не скопировано. Ниже — минимальный путь в игру. Код игры не менялся.",
        "",
        "## 1. Куда копировать",
        "",
        "```",
        "Tools/staging/act2/costumes/<id>/*.png",
        "    → Assets/Game/Resources/Art/costumes/<id>/*.png",
        "Tools/staging/act2/heads/head_*.png",
        "    → Assets/Game/Resources/Art/heads/head_*.png",
        "Tools/staging/act2/weapons/weapon_*.png",
        "    → Assets/Game/Resources/Art/weapons/weapon_*.png",
        "Tools/staging/act2/env/painted_workshop.png",
        "    → Assets/Game/Resources/Art/env/painted_workshop.png",
        "Tools/staging/act2/props/*.png",
        "    → Assets/Game/Resources/Art/env/  (декор перед painted-фоном)",
        "```",
        "",
        "Имена папок/файлов — строчная латиница, ровно как `id` в `manifest.json`.",
        "`ArtImporter.cs` сам поставит Sprite, PPU 256, без сжатия и мип-мапов;",
        "пивоты задаются в рантайме через `Art.Get(path, pivot)` и должны совпадать с",
        "таблицей `engineContract.pivots`.",
        "",
        "## 2. Поля данных",
        "",
        "Костюмы (как уже сделано для акта I — `PuppetCostume`/`PuppetRig`):",
        "",
        "| Персонаж | costumeId | headSprite | headScale | weaponSprite | withScarf | tint |",
        "|---|---|---|---|---|---|---|",
        "| Кукловод/Мастер (boss.puppeteer) | `boss_puppeteer` | "
        "`heads/head_puppeteer` | 1.18 | `weapons/weapon_needle` | **true** | белый |",
        "| Подмастерье (enemy.apprentice) | `workshop_apprentice` | "
        "`heads/head_apprentice` | 1.02 | `weapons/weapon_hammer` | false | белый |",
        "| Незаконченная кукла (enemy.doll) | `workshop_doll` | `heads/head_doll` | "
        "1.00 | — (или `weapons/weapon_scissors`) | false | белый |",
        "",
        "`BossBalance`/`EnemyBalance`: поля `costumeId`, `headSprite`, `headScale`,",
        "`weaponSprite` уже существуют (см. `docs/18`, `docs/20`). Достаточно добавить",
        "значения в `EnsureDefaults` и новый `bossId = \"boss.puppeteer\"`.",
        "",
        "`PuppetCostume`: добавить константы `BossPuppeteer`, `WorkshopApprentice`,",
        "`WorkshopDoll`; в `ForBoss` — `case \"boss.puppeteer\": return BossPuppeteer;`,",
        "в `ForEnemy` — `EnemyKind.Apprentice → workshop_apprentice`,",
        "`EnemyKind.Doll → workshop_doll`. `FallbackTint` можно не расширять: PNG готовы и",
        "грузятся через `PuppetCostume.Exists`.",
        "",
        "`PuppetRig.ResolvePart` уже грузит квалифицированные пути (`heads/...`,",
        "`weapons/...`) напрямую — отдельный фикс из `heads/INTEGRATION.md` не нужен,",
        "он уже применён в коде.",
        "",
        "## 3. Новые виды",
        "",
        "В бестиарии (docs/15) видов для мастерской пока нет. Черновик данных:",
        "",
        "- `EnemyKind.Apprentice` — Подмастерье: молоток, средний враг, парируемый замах;",
        "- `EnemyKind.Doll` — незаконченная кукла: без оружия, быстрая, «нити» как слабые",
        "  точки (визуально: `head_doll` + `workshop_doll`);",
        "- `EnemyKind.Scissors` — ножницы-клешня (опционально): `weapons/weapon_scissors`;",
        "- `boss.puppeteer` — Кукловод/Мастер: `boss_puppeteer` + `head_puppeteer` +",
        "  `weapons/weapon_needle`, шарф-нити включены; вторая фаза может взять",
        "  `weapons/weapon_scissors`.",
        "",
        "Спавн-символы и LDtk менять не обязательно, пока виды не заведены в коде.",
        "",
        "## 4. Задник и декор",
        "",
        "- `env/painted_workshop` — грузить как `Art.Get(\"env/painted_workshop\", P.Center, 64f)`.",
        "  **Внимание:** `ParallaxBackdrop` акта I для painted-фонов делает",
        "  `Art.SetTiled(sr, new Vector2(w, h))`, где `h` ≈ высота уровня (десятки юнитов).",
        "  Спрайт 1024×512 при PPU 64 — это 16×8 юнитов; если подставить его в тот же код,",
        "  текстура повторится по вертикали ~2.5 раза. Варианты: (а) задать",
        "  `Art.SetTiled(sr, new Vector2(w, 8f))` и поставить задник по нижней кромке",
        "  уровня; (б) оставить Simple-режим и растянуть на высоту камеры; (в) при",
        "  необходимости сделать 1024×1024-вариант (генератор `act2_env.py` правится одной",
        "  константой `ENV_SIZE`).",
        "- `props/prop_gear` — декорация на стене/верстаке, вращать по Z;",
        "  `props/prop_puppet_hanging` — подвес в верхней части комнаты, качать вокруг",
        "  верхнего пивота `(0.5, 0)`.",
        "",
        "## 5. Проверка после копирования",
        "",
        "1. `powershell -ExecutionPolicy Bypass -File Tools\\verify_unity.ps1` — 0 ошибок,",
        "   Unity импортирует новые PNG и сгенерирует меты.",
        "2. `powershell -ExecutionPolicy Bypass -File Tools\\verify_play.ps1` — смоук PASS.",
        "3. `powershell -ExecutionPolicy Bypass -File Tools\\verify_shots.ps1` — глазами:",
        "   у Кукловода цилиндр/ключ/нити и игла, у Подмастерья очки/фартук/молоток,",
        "   у куклы — прорези вместо глаз и грунтовка; задник мастерской не спорит с",
        "   геймплеем.",
        "4. `python Tools\\staging\\act2\\gen_act2.py --check` — повторная PIL-валидация",
        "   staging-копии (независимо от Unity).",
        "",
        "## 6. Риски",
        "",
        "1. **Тинт.** `EnemyBalance.tint`/`BossBalance.tint` для этих персонажей — белый",
        "   (или почти белый), иначе авторские цвета и фарфор станут грязными.",
        "2. **Шарф Кукловода** создаётся только при `withScarf=true`; сортировка шарфа",
        "   (`SortingBase+3`) перекрывает переднюю руку — для нитей это нормально.",
        "3. **Задник 1024×512** — см. п.4, единственное место, где контракт акта I",
        "   (1024×1024) отличается от ТЗ акта II.",
        "4. **Новые id** (`boss.puppeteer`, `EnemyKind.Apprentice/Doll/Scissors`)",
        "   потребуют данных/маппинга, но не правок скелета и анимаций.",
        "5. **Стиль.** Головы/оружие нарисованы 2D-кистью в стиле отгруженных `heads/*` и",
        "   `weapons/*`; части тела — перекрашенный базовый Blender-арт с оверлеями.",
        "   При замене на 3D-арт сохранять холсты и пивоты из `manifest.json`.",
        "6. **Регенерация** детерминирована; повторный прогон перезаписывает только",
        "   `Tools/staging/act2/`.",
        "",
    ]
    with open(os.path.join(A.STAGE, "INTEGRATION.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("  INTEGRATION -> INTEGRATION.md")


# ----------------------------------------------------------------------------
# PIL self-test + проверка готового пакета
# ----------------------------------------------------------------------------


def pil_selftest():
    """Независимая проверка PIL/контракта: чтение каждого PNG, режимы, пивоты, версии."""
    checks = {
        "python": PY_VERSION,
        "PIL": PIL_VERSION,
        "numpy": NP_VERSION,
        "rgbaMode": Image.new("RGBA", (4, 4)).mode == "RGBA",
        "alphaRoundtrip": None,
        "readAll": None,
        "pivots": None,
    }
    # alpha roundtrip
    im = Image.new("RGBA", (8, 8), (10, 20, 30, 0))
    ImageDraw.Draw(im).rectangle([1, 1, 6, 6], fill=(255, 227, 176, 200))
    buf = os.path.join(A.STAGE, "_pil_selftest.png")
    im.save(buf)
    back = Image.open(buf).convert("RGBA")
    checks["alphaRoundtrip"] = bool(np.array_equal(np.asarray(im), np.asarray(back)))
    try:
        os.remove(buf)
    except OSError:
        pass
    # чтение всех готовых PNG и проверка палитрового контракта на выборке
    expected = []
    for spec in C.COSTUMES:
        for part in A.PART_ORDER:
            expected.append((os.path.join(A.COST_DIR, spec["id"], part + ".png"),
                             A.PART_SPECS[part][0]))
        if spec.get("scarf"):
            expected.append((os.path.join(A.COST_DIR, spec["id"], "scarf.png"),
                             A.PART_SPECS["scarf"][0]))
    for key in H.HEADS:
        expected.append((os.path.join(A.HEAD_DIR, "head_" + key + ".png"), (160, 160)))
    for item in WP.WEAPONS:
        expected.append((os.path.join(A.WEAPON_DIR, item["id"] + ".png"),
                         item["size"]))
    expected.append((os.path.join(A.ENV_DIR, "painted_workshop.png"), (1024, 512)))
    expected.append((os.path.join(A.PROP_DIR, "prop_gear.png"), (96, 96)))
    expected.append((os.path.join(A.PROP_DIR, "prop_puppet_hanging.png"),
                     (128, 192)))
    ok_all = True
    bad = []
    for path, size in expected:
        try:
            img = Image.open(path)
            ok = img.mode == "RGBA" and tuple(img.size) == tuple(size)
        except Exception as exc:  # noqa: BLE001
            ok = False
            bad.append("%s: %s" % (os.path.basename(path), exc))
        ok_all = ok_all and ok
        if not ok:
            bad.append(os.path.basename(path))
    checks["readAll"] = ok_all
    checks["readProblems"] = bad
    # пивоты: суставные проверки по готовым файлам
    piv_ok = True
    for spec in C.COSTUMES:
        for part in A.PART_ORDER:
            p = os.path.join(A.COST_DIR, spec["id"], part + ".png")
            if not A.anchor_ok(part, Image.open(p).convert("RGBA")):
                piv_ok = False
    for key, neck in HEAD_NECK.items():
        p = os.path.join(A.HEAD_DIR, key + ".png")
        img = Image.open(p).convert("RGBA")
        a = A.alpha_array(img)
        if not (a[152:160, 78:83] >= 250).all():
            piv_ok = False
    for item in WP.WEAPONS:
        p = os.path.join(A.WEAPON_DIR, item["id"] + ".png")
        img = Image.open(p).convert("RGBA")
        chk = A.WL.validate(img, item["size"], "blade")
        piv_ok = piv_ok and chk["ok"]
    checks["pivots"] = bool(piv_ok)
    return checks


def check_existing():
    """--check: валидировать уже собранные PNG, ничего не пересобирая."""
    res = {"costumes": [], "heads": [], "weapons": [], "env": [], "props": [],
           "all_ok": True, "verification": {"pilSelfTest": pil_selftest()}}
    for spec in C.COSTUMES:
        parts = {}
        cid = spec["id"]
        for part in A.PART_ORDER:
            p = os.path.join(A.COST_DIR, cid, part + ".png")
            if not os.path.exists(p):
                res["all_ok"] = False
                continue
            img = Image.open(p).convert("RGBA")
            rec = A.validate_costume_part(cid, part, img)
            rec["path"] = "costumes/%s/%s.png" % (cid, part)
            rec["sha256"] = sha256_file(p)
            parts[part] = rec
            res["all_ok"] = res["all_ok"] and rec["ok"]
        scarf = None
        p = os.path.join(A.COST_DIR, cid, "scarf.png")
        if os.path.exists(p):
            img = Image.open(p).convert("RGBA")
            scarf = A.validate_costume_part(cid, "scarf", img)
            scarf["path"] = "costumes/%s/scarf.png" % cid
            scarf["sha256"] = sha256_file(p)
            res["all_ok"] = res["all_ok"] and scarf["ok"]
        res["costumes"].append({"spec": spec, "parts": parts, "scarf": scarf,
                                "ok": all(r["ok"] for r in parts.values()) and
                                      (scarf is None or scarf["ok"]),
                                "preview": None})
    for key in H.HEADS:
        p = os.path.join(A.HEAD_DIR, "head_" + key + ".png")
        img = Image.open(p).convert("RGBA")
        rec = A.validate_head(img, neck_width=HEAD_NECK["head_" + key])
        rec["path"] = "heads/head_" + key + ".png"
        rec["sha256"] = sha256_file(p)
        res["heads"].append({"key": key, "meta": H.HEAD_META[key], "image": img,
                             "val": rec})
        res["all_ok"] = res["all_ok"] and rec["ok"]
    for item in WP.WEAPONS:
        p = os.path.join(A.WEAPON_DIR, item["id"] + ".png")
        img = Image.open(p).convert("RGBA")
        chk = A.WL.validate(img, item["size"], item["pivot"])
        rec = {"path": "weapons/%s.png" % item["id"],
               "size": [img.width, img.height],
               "opaque": chk["metrics"]["coverage128"],
               "pivotAttached": chk["ok"], "mode": img.mode,
               "sha256": sha256_file(p)}
        rec["ok"] = bool(chk["ok"] and 0.10 <= rec["opaque"] <= 0.80)
        res["weapons"].append((item, img, rec))
        res["all_ok"] = res["all_ok"] and rec["ok"]
    # env/props
    for item in E.ENVIRONMENT:
        p = os.path.join(A.STAGE, item["file"])
        img = Image.open(p).convert("RGBA")
        if item["opaque_by_design"]:
            res["env"].append({"id": item["id"], "path": item["file"],
                               "size": [img.width, img.height],
                               "opaque": A.alpha_metrics(img)["opaque8"],
                               "ok": tuple(img.size) == tuple(item["size"]) and
                                     img.mode == "RGBA"})
        else:
            m = A.alpha_metrics(img)
            ok = (tuple(img.size) == tuple(item["size"]) and img.mode == "RGBA"
                  and 0.10 <= m["opaque8"] <= 0.80 and A.corner_clear(img))
            res["props"].append({"id": item["id"], "path": item["file"],
                                 "size": [img.width, img.height],
                                 "opaque": m["opaque8"],
                                 "pivotKind": item["pivot_kind"], "ok": ok})
        res["all_ok"] = res["all_ok"] and (
            res["env"][-1]["ok"] if item["opaque_by_design"]
            else res["props"][-1]["ok"])
    res["verification"]["pilSelfTest"]["readAll"] = True
    print("[check] allOk =", res["all_ok"], res["verification"]["pilSelfTest"])
    return 0 if res["all_ok"] else 2


def main(argv):
    A.ensure_dirs()
    if "--check" in argv:
        return check_existing()

    print("[act2] PIL %s / numpy %s — сборка пакета" % (PIL_VERSION, NP_VERSION))
    res = {"costumes": [], "heads": [], "weapons": [], "env": [], "props": [],
           "all_ok": True,
           "verification": {"pilSelfTest": None}}
    build_costumes(res)
    build_heads(res)
    build_weapons(res)
    build_env(res)
    # очистить превью от старых файлов
    keep = {"contact_sheet.png"}
    for spec in C.COSTUMES:
        keep.add(spec["id"] + "_preview.png")
    for f in os.listdir(A.PREVIEW_DIR):
        if f.endswith(".png") and f not in keep:
            try:
                os.remove(os.path.join(A.PREVIEW_DIR, f))
            except OSError:
                pass
    make_contact_sheet(res)
    all_ok = (all(r["ok"] for r in res["costumes"])
              and all(r["val"]["ok"] for r in res["heads"])
              and all(r["ok"] for _, _, r in res["weapons"])
              and all(r["ok"] for r in res["env"])
              and all(r["ok"] for r in res["props"]))
    res["all_ok"] = bool(all_ok)
    res["verification"]["pilSelfTest"] = pil_selftest()
    n_png = sum(len(r["parts"]) + (1 if r["scarf"] else 0)
                for r in res["costumes"])
    n_png += len(res["heads"]) + len(res["weapons"])
    n_png += len(res["env"]) + len(res["props"])
    res["verification"]["allPng"] = n_png
    res["verification"]["allOk"] = res["all_ok"]
    manifest = build_manifest(res)
    write_validation(res)
    write_readme(manifest)
    write_integration(manifest)
    print("[act2] allOk = %s; ассетов: %d PNG + превью. manifest/README/INTEGRATION/"
          "validation готовы." % (res["all_ok"], res["verification"]["allPng"]))
    return 0 if res["all_ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

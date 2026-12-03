#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verify_trophies.py — независимая проверка staging-арта трофеев (PIL/numpy).

Проверяет по контракту из ТЗ:
  * PNG существует и читается PIL, mode = RGBA;
  * точный размер холста (192×160, 192×128, 96×160, 256×320, 128×128,
    160×160, 256×96);
  * прозрачный внешний фон: alpha_min = 0, все четыре угла (12×12 px) пусты;
  * alpha_max >= 250 (есть плотные пиксели), край — полупрозрачный (есть AA);
  * непрозрачная доля (alpha >= 128) в диапазоне 15–70%;
  * пивот P.Center: центральный пиксель непрозрачен;
  * силуэт не касается кромки холста (поля >= 1 px; warning при < 3 px);
  * contact_sheet.png существует и содержит все предметы (id-подписи
    проверяются косвенно: лист должен быть шире 900 и выше 1000);
  * manifest.json (если есть) совпадает по id/файлам/размерам.

Пишет verification.json рядом и печатает таблицу. Exit code 0 = всё ок.

Запуск:
    python Tools/staging/trophies/verify_trophies.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
PANEL = HERE / "preview" / "contact_sheet.png"
MANIFEST = HERE / "manifest.json"

EXPECTED = [
    dict(id="trophy_score", file="trophy_score.png", size=(192, 160),
         pivot="center"),
    dict(id="trophy_ticket", file="trophy_ticket.png", size=(192, 128),
         pivot="center"),
    dict(id="trophy_candle", file="trophy_candle.png", size=(96, 160),
         pivot="center"),
    dict(id="book_cover", file="book_cover.png", size=(256, 320),
         pivot="center"),
    dict(id="trophy_box13", file="trophy_box13.png", size=(128, 128),
         pivot="center"),
    dict(id="stamp_occupied", file="stamp_occupied.png", size=(160, 160),
         pivot="center"),
    dict(id="stamp_director", file="stamp_director.png", size=(256, 96),
         pivot="center"),
]

MIN_COV = 0.15
MAX_COV = 0.70
CORNER = 12
CORNER_MAX_ALPHA = 8


def check_image(item: dict) -> tuple[list[str], list[str], dict]:
    errs: list[str] = []
    warns: list[str] = []
    path = HERE / item["file"]
    if not path.is_file():
        return [f"{item['id']}: нет файла {item['file']}"], warns, {}
    img = Image.open(path)
    img.load()
    if img.mode != "RGBA":
        errs.append(f"{item['id']}: mode={img.mode}, ожидается RGBA")
    want = tuple(item["size"])
    if img.size != want:
        errs.append(f"{item['id']}: размер {img.size}, ожидается {want}")

    a = np.asarray(img.convert("RGBA"))[..., 3]
    h, w = a.shape
    cov16 = float((a > 16).mean())
    cov128 = float((a >= 128).mean())
    if not (MIN_COV <= cov128 <= MAX_COV):
        errs.append(f"{item['id']}: непрозрачная доля {cov128:.3f} вне "
                    f"{MIN_COV:.2f}–{MAX_COV:.2f}")
    if int(a.min()) != 0:
        errs.append(f"{item['id']}: alpha_min={int(a.min())}, ожидается 0 "
                    f"(прозрачный фон)")
    if int(a.max()) < 250:
        errs.append(f"{item['id']}: alpha_max={int(a.max())}, нет плотных пикселей")
    if not ((a > 0) & (a < 250)).any():
        warns.append(f"{item['id']}: нет полупрозрачных краёв (AA)")

    # углы
    m = CORNER
    corners = {
        "tl": a[0:m, 0:m],
        "tr": a[0:m, w - m:w],
        "bl": a[h - m:h, 0:m],
        "br": a[h - m:h, w - m:w],
    }
    corner_max = {k: int(v.max()) for k, v in corners.items()}
    for k, v in corner_max.items():
        if v > CORNER_MAX_ALPHA:
            errs.append(f"{item['id']}: угол {k} не прозрачен (alpha {v})")

    # пивот P.Center
    cy, cx = h // 2, w // 2
    pivot_alpha = int(a[cy, cx])
    if item["pivot"] == "center" and pivot_alpha < 64:
        errs.append(f"{item['id']}: P.Center не привязан — центральный пиксель "
                    f"прозрачен (alpha {pivot_alpha})")

    # поля / силуэт
    ys, xs = np.where(a > 16)
    bbox = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    margins = [bbox[0], bbox[1], w - 1 - bbox[2], h - 1 - bbox[3]]
    if min(margins) < 1:
        errs.append(f"{item['id']}: силуэт касается кромки холста (поля {margins})")
    elif min(margins) < 3:
        warns.append(f"{item['id']}: маленькие поля до кромки: {margins} px")

    semi_share = float(((a > 0) & (a < 250)).mean())
    metrics = {
        "size": [int(w), int(h)],
        "mode": img.mode,
        "bbox": bbox,
        "coverage16": round(cov16, 4),
        "coverage128": round(cov128, 4),
        "alpha_min": int(a.min()),
        "alpha_max": int(a.max()),
        "alpha_semi_share": round(semi_share, 4),
        "corner_max_alpha": corner_max,
        "pivot_alpha": pivot_alpha,
        "edge_margins": margins,
        "bytes": path.stat().st_size,
    }
    return errs, warns, metrics


def check_manifest(results: dict) -> list[str]:
    errs = []
    if not MANIFEST.is_file():
        return ["manifest.json отсутствует"]
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return [f"manifest.json не парсится: {exc}"]
    items = data.get("items") or []
    ids = [it.get("id") for it in items]
    if len(ids) != len(set(ids)):
        errs.append("manifest.json: повторяющиеся id")
    for exp in EXPECTED:
        hit = next((it for it in items if it.get("id") == exp["id"]), None)
        if hit is None:
            errs.append(f"manifest.json: нет item {exp['id']}")
            continue
        if hit.get("file") != exp["file"]:
            errs.append(f"manifest.json: {exp['id']} file={hit.get('file')}")
        if list(hit.get("size", [])) != list(exp["size"]):
            errs.append(f"manifest.json: {exp['id']} size={hit.get('size')}")
        if not hit.get("suggestedPath"):
            errs.append(f"manifest.json: {exp['id']} без suggestedPath")
        if not hit.get("purpose"):
            errs.append(f"manifest.json: {exp['id']} без purpose")
        if not hit.get("comments"):
            errs.append(f"manifest.json: {exp['id']} без comments")
    expect_ids = data.get("expectedIds")
    if expect_ids:
        miss = [i for i in expect_ids if i not in ids]
        if miss:
            errs.append(f"manifest.json: нет expectedIds {miss}")
    if results:
        for exp in EXPECTED:
            if exp["id"] in results:
                avg = results[exp["id"]]["coverage128"]
                hit = next((it for it in items if it.get("id") == exp["id"]), None)
                if hit and "validation" in hit:
                    mv = hit["validation"].get("metrics", {}).get("coverage128")
                    if mv is not None and abs(float(mv) - avg) > 0.01:
                        errs.append(f"manifest.json: {exp['id']} coverage "
                                    f"{mv} != измерено {avg}")
    return errs


def main() -> int:
    print("PUPPETEERS OF THE ABYSS — verify trophy staging art")
    print("-" * 76)
    print(f"{'id':<17}{'size':>10}  {'pivot':<7}{'opaque%':>8}  "
          f"{'corners':>8}  status")
    print("-" * 76)
    results = {}
    all_errs: list[str] = []
    all_warns: list[str] = []
    for item in EXPECTED:
        errs, warns, metrics = check_image(item)
        if metrics:
            results[item["id"]] = metrics
        cov = metrics.get("coverage128", 0.0)
        cmax = max(metrics.get("corner_max_alpha", {}).values()) if metrics else 999
        print(f"{item['id']:<17}{item['size'][0]:>4}x{item['size'][1]:<5}"
              f"{item['pivot']:<7}{cov * 100:>7.1f}%  {cmax:>8}  "
              f"{'OK' if not errs else 'FAIL'}")
        for e in errs:
            print("   ERROR:", e)
        for w_ in warns:
            print("   WARN :", w_)
        all_errs.extend(errs)
        all_warns.extend(warns)

    manifest_errs = check_manifest(results)
    all_errs.extend(manifest_errs)

    panel = {}
    if PANEL.is_file():
        pimg = Image.open(PANEL)
        panel = {"file": "preview/contact_sheet.png",
                 "size": [pimg.width, pimg.height],
                 "mode": pimg.mode,
                 "bytes": PANEL.stat().st_size}
        if pimg.width < 900 or pimg.height < 1000:
            all_errs.append(f"contact_sheet.png слишком мал: {pimg.size}")
    else:
        all_errs.append("нет preview/contact_sheet.png")

    print("-" * 76)
    print(f"items: {len(results)}/{len(EXPECTED)}; errors: {len(all_errs)}; "
          f"warnings: {len(all_warns)}")
    for e in all_errs:
        print("  ERROR:", e)
    for w_ in all_warns:
        print("  WARN :", w_)
    report = {
        "schema": "puppeteers.trophies.verification/1",
        "verifier": "Tools/staging/trophies/verify_trophies.py",
        "checks": [
            "PIL: mode RGBA, точный размер холста",
            "alpha: min=0 (прозрачный фон), max>=250 (плотные пиксели)",
            "непрозрачная доля (alpha>=128) 15–70%",
            "полупрозрачные края (AA) присутствуют",
            "четыре угла (12x12) прозрачны",
            "P.Center: центральный пиксель непрозрачен",
            "силуэт не касается кромки (поля >= 1 px)",
            "manifest.json: id/файлы/размеры/suggestedPath/purpose/comments",
            "preview/contact_sheet.png существует",
        ],
        "allOk": not all_errs,
        "errors": all_errs,
        "warnings": all_warns,
        "items": results,
        "contactSheet": panel,
    }
    out = HERE / "verification.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(f"  report -> {out}")
    if all_errs:
        return 1
    print("ALL OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())

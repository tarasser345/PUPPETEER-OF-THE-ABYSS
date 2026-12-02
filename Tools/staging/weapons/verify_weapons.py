# -*- coding: utf-8 -*-
"""
verify_weapons.py — independent check of the weapon staging art against manifest.json.

For every manifest item:
  * PNG exists, mode = RGBA, size matches;
  * alpha_min = 0 (transparent background), alpha_max >= 250;
  * opaque share (alpha >= 128) within 5–70%;
  * soft (semi-transparent) edge pixels exist (antialiasing);
  * pivot: P.Blade grip touches the bottom edge at the horizontal centre,
    P.Center centre pixel is opaque;
  * silhouette does not touch the left/right/top canvas border (bottom is the pivot);
  * manifest has owner, weaponSprite, headAlternative=false.

Exit code 0 = all ok, 1 = errors.

Run: python Tools/staging/weapons/verify_weapons.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "manifest.json"


def check_item(item: dict) -> tuple[list[str], list[str]]:
    errs: list[str] = []
    warns: list[str] = []
    path = HERE / item["file"]
    if not path.is_file():
        return [f"{item['id']}: missing file {item['file']}"], warns
    img = Image.open(path)
    img.load()
    if img.mode != "RGBA":
        errs.append(f"{item['id']}: mode={img.mode}, expected RGBA")
    want = tuple(item["size"])
    if img.size != want:
        errs.append(f"{item['id']}: size {img.size}, expected {want}")

    a = np.asarray(img.convert("RGBA"))[..., 3]
    h, w = a.shape
    cov = float((a >= 128).mean())
    if not (0.05 <= cov <= 0.70):
        errs.append(f"{item['id']}: opaque share {cov:.3f} outside 5-70%")
    if int(a.min()) != 0:
        errs.append(f"{item['id']}: alpha_min={int(a.min())}, expected 0 (transparent background)")
    if int(a.max()) < 250:
        errs.append(f"{item['id']}: alpha_max={int(a.max())}, no solid pixels")
    if not ((a > 0) & (a < 250)).any():
        errs.append(f"{item['id']}: no antialiased edge pixels")

    if item["pivot"] == "blade":
        cx = w // 2
        window = a[max(0, h - 3):h, max(0, cx - 3):min(w, cx + 4)]
        if int(window.max()) < 64:
            errs.append(f"{item['id']}: P.Blade not attached - bottom-centre is transparent")
    elif item["pivot"] == "center":
        if int(a[h // 2, w // 2]) < 64:
            errs.append(f"{item['id']}: P.Center not attached - centre pixel is transparent")
    else:
        errs.append(f"{item['id']}: unknown pivot {item['pivot']}")

    ys, xs = np.where(a > 16)
    if len(xs):
        if xs.min() == 0:
            warns.append(f"{item['id']}: silhouette touches left canvas edge")
        if xs.max() == w - 1:
            warns.append(f"{item['id']}: silhouette touches right canvas edge")
        if ys.min() == 0:
            warns.append(f"{item['id']}: silhouette touches top canvas edge")

    for key in ("owner", "weaponSprite"):
        if not item.get(key):
            errs.append(f"{item['id']}: manifest field '{key}' is empty")
    if item.get("headAlternative") is not False:
        errs.append(f"{item['id']}: headAlternative must be false (weapon only)")
    return errs, warns


def main() -> int:
    if not MANIFEST.is_file():
        print("manifest.json not found - run gen_weapons.py first")
        return 1
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    items = data.get("items") or []
    all_errs: list[str] = []
    all_warns: list[str] = []
    print(f"verify: {MANIFEST}")
    print(f"{'id':<20}{'size':>10}  {'pivot':<8}{'opaque%':>8}  status")
    print("-" * 70)
    ids = set()
    for item in items:
        if item["id"] in ids:
            all_errs.append(f"duplicate id {item['id']}")
        ids.add(item["id"])
        errs, warns = check_item(item)
        arr = np.asarray(Image.open(HERE / item["file"]).convert("RGBA"))
        cov = float((arr[..., 3] >= 128).mean())
        print(f"{item['id']:<20}{item['size'][0]:>4}x{item['size'][1]:<5}"
              f"{item['pivot']:<8}{cov * 100:>7.1f}%  {'OK' if not errs else 'FAIL'}")
        all_errs.extend(errs)
        all_warns.extend(warns)
    expect = data.get("expectedIds") or []
    missing = [i for i in expect if i not in ids]
    if missing:
        all_errs.append(f"missing items: {missing}")
    print("-" * 70)
    print(f"items: {len(items)}; expected: {len(expect)}; "
          f"errors: {len(all_errs)}; warnings: {len(all_warns)}")
    for e in all_errs:
        print("  ERROR:", e)
    for w in all_warns:
        print("  WARN :", w)
    if all_errs:
        return 1
    print("ALL OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())

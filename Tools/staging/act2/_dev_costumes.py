# -*- coding: utf-8 -*-
"""Быстрая сборка костюмов Акта II без превью/манифеста (dev)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import act2_lib as A
import act2_costumes as C


def resolve_palette(spec):
    pal = {k: A.CL.resolve_color(v) for k, v in spec["palette"].items()}
    mapping = {}
    for name in A.CL.BASE_PALETTE_NAMES:
        v = spec.get("mapping", {}).get(name)
        if v is None:
            mapping[name] = A.CL.PAL[name]
        elif isinstance(v, str) and v.startswith("#"):
            mapping[name] = A.CL.resolve_color(v)
        elif isinstance(v, str):
            mapping[name] = pal[v]
        else:
            mapping[name] = tuple(v[:3])
    return pal, mapping


def build_parts(spec):
    pal, mapping = resolve_palette(spec)
    parts = {}
    for part in A.PART_ORDER:
        base = A.load_base(part)
        mp = dict(mapping)
        for name, v in spec.get("part_mapping", {}).get(part, {}).items():
            if isinstance(v, str):
                mp[name] = A.CL.resolve_color(v) if v.startswith("#") else pal[v]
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
    return parts


if __name__ == "__main__":
    A.ensure_dirs()
    for spec in C.COSTUMES:
        print("building", spec["id"])
        parts = build_parts(spec)
        out = os.path.join(A.COST_DIR, spec["id"])
        os.makedirs(out, exist_ok=True)
        for part, img in parts.items():
            A.save_png(img, os.path.join(out, part + ".png"))
            rec = A.validate_costume_part(spec["id"], part, img)
            print("  %-10s %s opaque=%.3f %s" % (part, rec["size"], rec["opaque"],
                                                 "OK" if rec["ok"] else "FAIL"))
        A.render_character_preview(
            parts, os.path.join(A.STAGE, "heads", spec["head"]), 
            os.path.join(A.PREVIEW_DIR, spec["id"] + "_preview.png"),
            head_scale=spec.get("head_scale", 1.0),
            weapon_path=(os.path.join(A.WEAPON_DIR, spec["weapon"])
                         if spec.get("weapon") else None),
            with_scarf=spec.get("with_scarf", False))
        print("  preview written")

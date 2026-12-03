# -*- coding: utf-8 -*-
"""Быстрая сборка голов Акта II (dev)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import act2_lib as A
import act2_heads as H

if __name__ == "__main__":
    A.ensure_dirs()
    for key, fn in H.HEADS.items():
        img = fn()
        out = os.path.join(A.HEAD_DIR, "head_" + key + ".png")
        A.save_png(img, out)
        rec = A.validate_head(img, neck_width=36 if key != "doll" else 34)
        print("%-12s %s opaque=%.3f neck=%.3f %s" % (
            key, rec["size"], rec["opaque"], rec["neckBottomOpaque"],
            "OK" if rec["ok"] else "FAIL " + str(rec)))

"""Dev helper: print entity instance geometry / layer keys / level fields from a sample.

Usage: python tools/probe_sample.py <path> [entities|layers|levelfields|fielddefs]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(HERE, "..", "ref", "samples")


def main():
    name = sys.argv[1]
    what = sys.argv[2] if len(sys.argv) > 2 else "entities"
    path = name if os.path.isabs(name) else os.path.join(SAMPLES, name)
    with open(path, encoding="utf-8") as f:
        p = json.load(f)
    defs = p["defs"]
    by_uid = {e["uid"]: e for e in defs["entities"]}
    if what == "entities":
        for li in p["levels"][0].get("layerInstances") or []:
            if li["__type"] == "Entities":
                print("layer entities:", li["__identifier"], "cWid", li["__cWid"])
                for ei in li["entityInstances"][:8]:
                    ed = by_uid[ei["defUid"]]
                    print("%-24s grid=%-10s pivot=%-8s size=%dx%d px=%-12s defpivot=(%s,%s) fields=%s" % (
                        ei["__identifier"], ei["__grid"], ei["__pivot"], ei["width"], ei["height"],
                        ei["px"], ed["pivotX"], ed["pivotY"],
                        [(f["__identifier"], f["__type"], f["__value"]) for f in ei["fieldInstances"][:3]]))
    elif what == "layers":
        for li in p["levels"][0].get("layerInstances") or []:
            print("\nlayer", li["__identifier"], "type", li["__type"])
            print("keys:", list(li.keys()))
            print("offsets: pxOffset=(%s,%s) total=(%s,%s) opacity=%s seed=%s optionalRules=%s" % (
                li.get("pxOffsetX"), li.get("pxOffsetY"), li.get("__pxTotalOffsetX"),
                li.get("__pxTotalOffsetY"), li.get("__opacity"), li.get("seed"), li.get("optionalRules")))
    elif what == "levelfields":
        print("defs.levelFields:", json.dumps(defs.get("levelFields"), ensure_ascii=False, indent=1)[:3000])
        for lv in p["levels"][:2]:
            print("\nlevel", lv["identifier"], "keys:", list(lv.keys()))
            print("fieldInstances:", json.dumps(lv.get("fieldInstances"), ensure_ascii=False, indent=1)[:2000])
    elif what == "fielddefs":
        for e in defs["entities"]:
            if e.get("fieldDefs"):
                for fd in e["fieldDefs"]:
                    print("entity %s field %-20s __type=%-24s type=%s isArray=%s canBeNull=%s default=%s" % (
                        e["identifier"], fd["identifier"], fd["__type"], fd["type"],
                        fd["isArray"], fd["canBeNull"], fd.get("defaultOverride")))
        for fd in defs.get("levelFields") or []:
            print("levelfield %-20s __type=%-24s type=%s" % (fd["identifier"], fd["__type"], fd["type"]))


if __name__ == "__main__":
    main()

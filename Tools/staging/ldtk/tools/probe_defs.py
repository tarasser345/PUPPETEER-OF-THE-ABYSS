"""Dev helper: print compact defs.layers / defs.tilesets from a sample project.

Usage: python tools/probe_defs.py <path>
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(HERE, "..", "ref", "samples")


def main():
    name = sys.argv[1]
    path = name if os.path.isabs(name) else os.path.join(SAMPLES, name)
    with open(path, encoding="utf-8") as f:
        p = json.load(f)
    print("defs.layers:")
    for ld in p["defs"]["layers"]:
        print("  identifier=%-22s __type=%-9s type=%-9s uid=%s grid=%s tileset=%s autoSource=%s intGridValues=%s" % (
            ld.get("identifier"), ld.get("__type"), ld.get("type"), ld.get("uid"), ld.get("gridSize"),
            ld.get("tilesetDefUid"), ld.get("autoSourceLayerDefUid"),
            [(v.get("value"), v.get("identifier"), v.get("color"), v.get("groupUid"), v.get("tile")) for v in ld.get("intGridValues") or []]))
        if ld.get("autoRuleGroups"):
            g = ld["autoRuleGroups"][0]
            print("    ruleGroup keys:", list(g.keys()))
            r = (g.get("rules") or [None])[0]
            print("    rule:", json.dumps(r, ensure_ascii=False)[:1500] if r else None)
    print("\ndefs.tilesets:")
    for t in p["defs"]["tilesets"]:
        print("  identifier=%s uid=%s relPath=%s embedAtlas=%s px=%dx%d grid=%s cWid=%s cHei=%s spacing=%s padding=%s" % (
            t.get("identifier"), t.get("uid"), t.get("relPath"), t.get("embedAtlas"),
            t.get("pxWid"), t.get("pxHei"), t.get("tileGridSize"), t.get("__cWid"), t.get("__cHei"),
            t.get("spacing"), t.get("padding")))


if __name__ == "__main__":
    main()

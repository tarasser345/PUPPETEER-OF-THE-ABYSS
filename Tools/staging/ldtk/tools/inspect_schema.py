"""Dev helper: print required-field details of the LDtk 1.5.3 JSON schema types we emit.

Usage: python tools/inspect_schema.py [Type ...]
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA = os.path.join(HERE, "..", "ref", "JSON_SCHEMA_1.5.3.json")


def describe(prop):
    parts = []
    if "$ref" in prop:
        parts.append("ref=" + prop["$ref"])
    if "type" in prop:
        parts.append("type=" + str(prop["type"]))
    if "enum" in prop:
        parts.append("enum=" + str(prop["enum"]))
    if "oneOf" in prop:
        parts.append("oneOf=" + str([x.get("$ref", x.get("type")) for x in prop["oneOf"]]))
    if "items" in prop:
        parts.append("items=" + describe(prop["items"]))
    if "minimum" in prop:
        parts.append("min=" + str(prop["minimum"]))
    if "maximum" in prop:
        parts.append("max=" + str(prop["maximum"]))
    if "additionalProperties" in prop:
        parts.append("addProps=" + str(prop["additionalProperties"]))
    return " ".join(parts)


def main():
    with open(SCHEMA, encoding="utf-8") as f:
        s = json.load(f)
    wanted = sys.argv[1:]
    ot = s["otherTypes"]
    if not wanted:
        wanted = [
            "Definitions", "TilesetDef", "LayerDef", "EntityDef", "FieldDef",
            "AutoLayerRuleGroup", "AutoRuleDef", "IntGridValueDef", "Level",
            "LayerInstance", "EntityInstance", "FieldInstance", "EnumDef",
            "EnumDefValues", "Tile", "World", "NeighbourLevel", "TilesetRect",
        ]
    for name in wanted:
        if name == "root":
            t = s["LdtkJsonRoot"]
            props = t.get("properties", {})
            print("## root")
            for key in t["required"]:
                print("  %-28s %s" % (key, describe(props.get(key, {}))))
            print()
            continue
        t = ot[name]
        props = t.get("properties", {})
        print("##", name, "additionalProperties=", t.get("additionalProperties", True))
        for key in t["required"]:
            print("  %-28s %s" % (key, describe(props.get(key, {}))))
        print()


if __name__ == "__main__":
    main()

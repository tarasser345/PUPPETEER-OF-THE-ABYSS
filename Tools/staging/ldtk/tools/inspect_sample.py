"""Dev helper: inspect a real LDtk sample project's JSON structure.

Usage: python tools/inspect_sample.py <path-to-ldtk> [section]
Sections: root, defs, level, entity, layer, rules, fields
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(HERE, "..", "ref", "samples")


def sample(obj, limit=1600):
    text = json.dumps(obj, ensure_ascii=False, indent=1)
    return text if len(text) <= limit else text[:limit] + "\n... (%d chars total)" % len(text)


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "Test_file_for_API_showing_all_features.ldtk"
    section = sys.argv[2] if len(sys.argv) > 2 else "summary"
    path = name if os.path.isabs(name) else os.path.join(SAMPLES, name)
    with open(path, encoding="utf-8") as f:
        p = json.load(f)
    print("jsonVersion:", p.get("jsonVersion"))
    print("root keys:", list(p.keys()))
    print("worldLayout:", p.get("worldLayout"), "worlds:", p.get("worlds"))
    if section in ("summary", "root"):
        print("root required-values sample:")
        for k in ("appBuildId", "backupLimit", "backupOnSave", "bgColor", "defaultEntityHeight",
                  "defaultEntityWidth", "defaultGridSize", "defaultLevelBgColor", "defaultPivotX",
                  "defaultPivotY", "dummyWorldIid", "exportLevelBg", "exportTiled", "flags",
                  "identifierStyle", "imageExportMode", "levelNamePattern", "minifyJson", "nextUid",
                  "simplifiedExport", "worldGridWidth", "worldGridHeight", "toc", "customCommands"):
            print(" ", k, "=", sample(p.get(k), 200))
    defs = p.get("defs", {})
    print("\ndefs keys:", {k: len(v) if isinstance(v, list) else v for k, v in defs.items()})
    if section in ("summary", "defs"):
        for i, t in enumerate(defs.get("tilesets", [])[:2]):
            print("tileset[%d]:" % i, sample(t, 900))
        for i, e in enumerate(defs.get("entities", [])[:2]):
            print("entityDef[%d]:" % i, sample(e, 2500))
        for i, lf in enumerate(defs.get("levelFields", [])[:2]):
            print("levelField[%d]:" % i, sample(lf, 1800))
        for i, en in enumerate(defs.get("enums", [])[:2]):
            print("enum[%d]:" % i, sample(en, 700))
    for i, layer in enumerate(p.get("levels", [{}])[0].get("layerInstances") or []):
        print("\nlayer[%d] %s type=%s cWid=%s cHei=%s grid=%s tileset=%s" % (
            i, layer.get("__identifier"), layer.get("__type"), layer.get("__cWid"),
            layer.get("__cHei"), layer.get("__gridSize"), layer.get("__tilesetDefUid")))
        if layer.get("intGridCsv"):
            print(" intGridCsv[:24] =", layer["intGridCsv"][:24])
        if layer.get("gridTiles"):
            print(" gridTiles[0:2] =", sample(layer["gridTiles"][:2], 600))
        if layer.get("autoLayerTiles"):
            print(" autoLayerTiles[0:2] =", sample(layer["autoLayerTiles"][:2], 600))
        if layer.get("entityInstances"):
            print(" entityInstances[0:2] =", sample(layer["entityInstances"][:2], 3000))
    if section == "rules":
        for ld in defs.get("layers", []):
            if ld.get("__type") == "AutoLayer":
                print("\nAUTOLAYER DEF:", sample(ld, 6000))
                break
    if section == "fields":
        for ld in defs.get("layers", []):
            if ld.get("__type") == "Entities":
                print("\nENTITIES LAYER DEF:", sample(ld, 2500))
                break
        for e in defs.get("entities", []):
            if e.get("fieldDefs"):
                print("\nENTITY WITH FIELDS:", e["identifier"], sample(e.get("fieldDefs"), 5000))
                break


if __name__ == "__main__":
    main()

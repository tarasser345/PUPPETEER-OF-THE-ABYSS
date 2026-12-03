#!/usr/bin/env python3
"""Validate Tools/staging/act3/localization_patch.md for the Act III + finale pass.

Checks (no Unity, no network):
  * the markdown table parses as `| key | RU | EN |` and has no duplicate/empty keys;
  * exactly the 62 requested keys are present, nothing undocumented;
  * the RU/EN C# blocks are in sync with the table (same keys, same unescaped values);
  * no key collides with Assets/Game/Scripts/Core/LocalizationTable.cs
    (it is edited by the root agent, not by this pass);
  * no key collides with the other staged localization patches (bestiary / map / etc.);
  * every new key referenced by the Act III code is declared here;
  * values stay single-line, braces are only the documented string.Format slots,
    cutscene subtitles are short enough for the HUD;
  * C# strings are legal (balanced quotes, known escapes).

Usage:  python Tools/staging/act3/validate_texts.py
Writes  Tools/staging/act3/texts_validation_report.json; exit 0 = pass.
"""

from __future__ import annotations

import glob
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DOC = os.path.join(HERE, "localization_patch.md")
LOC_TABLE = os.path.join(REPO, "Assets", "Game", "Scripts", "Core", "LocalizationTable.cs")
SCRIPTS = os.path.join(REPO, "Assets", "Game", "Scripts")
REPORT = os.path.join(HERE, "texts_validation_report.json")

REQUESTED = [
    # уровни и интро
    "level.ice", "level.corridor", "level.cabinet", "level.ice_cleared",
    "intro.ice.card", "intro.ice.line",
    "intro.corridor.card", "intro.corridor.line",
    "intro.cabinet.card", "intro.cabinet.line",
    # боссы
    "boss.black", "boss.black.title", "boss.director", "boss.director.title",
    # реплики Мистера Блэка
    "cutscene.black.stage", "cutscene.black.player", "cutscene.black.line1",
    "cutscene.black.line2", "cutscene.black.victory1", "cutscene.black.victory2",
    "cutscene.black.intermission", "cutscene.black.parry1", "cutscene.black.parry2",
    "cutscene.black.lowhp", "cutscene.black.player_death",
    # реплики истинной формы Кукловода
    "cutscene.director.stage", "cutscene.director.player", "cutscene.director.line1",
    "cutscene.director.line2", "cutscene.director.victory1", "cutscene.director.victory2",
    "cutscene.director.intermission", "cutscene.director.parry1",
    "cutscene.director.parry2", "cutscene.director.lowhp",
    "cutscene.director.player_death",
    # программки
    "playbill.ice.title", "playbill.ice.body",
    "playbill.corridor.title", "playbill.corridor.body",
    # финал
    "end3.title", "end3.body", "end3.stats", "end3.line_bosses", "end3.line_shadow",
    "end3.epilogue.title", "end3.epilogue.body",
    "end3.true.title", "end3.true.body",
    "credits2.title", "credits2.line1", "credits2.line2", "credits2.line3",
    "credits2.line4", "credits2.line5", "credits2.line6", "credits2.line7",
    # голос зала, подсказки, попапы
    "voice.enter_ice", "voice.enter_corridor", "voice.enter_cabinet",
    "popup.relic_glasses", "hint.glasses_door",
]

# Key prefixes that the Act III code actually reads.
CODE_PREFIXES = (
    "level.ice", "level.corridor", "level.cabinet",
    "intro.ice.", "intro.corridor.", "intro.cabinet.",
    "boss.black", "boss.director",
    "cutscene.black.", "cutscene.director.",
    "playbill.ice.", "playbill.corridor.",
    "end3.", "credits2.",
    "voice.enter_ice", "voice.enter_corridor", "voice.enter_cabinet",
    "popup.relic_glasses", "hint.glasses_door",
)
FORMAT_KEYS = {"end3.stats"}
# Ключи для паритета/будущего UI: код их пока не читает напрямую (как boss.puppeteer.title в Акте II).
PARITY_UNUSED = {"boss.black.title", "boss.director.title"}
# Ключи, собираемые в коде конкатенацией ("cutscene." + prefix + ".line1" и т.п.):
# достаточно, чтобы префикс-корень встречался литералом.
DYNAMIC_ROOTS = ("cutscene.", "intro.", "voice.enter_")

FORMAT_RE = re.compile(r"^[^{}]*(\{\d+\}[^{}]*)*$")
LEGAL_ESCAPES = set('ntr"\\')

ROW_RE = re.compile(r"^\s*\|\s*`?([A-Za-z0-9_.]+)`?\s*\|\s*(.*?)\s*\|\s*(.*?)\s*\|\s*$")
ENTRY_RE = re.compile(r'^\s*\{ "((?:[^"\\]|\\.)*)", "((?:[^"\\]|\\.)*)" \},\s*$')


def unescape_csharp(value):
    errors = []
    out = []
    i = 0
    while i < len(value):
        ch = value[i]
        if ch == "\\":
            if i + 1 >= len(value):
                errors.append("dangling backslash")
                break
            nxt = value[i + 1]
            if nxt not in LEGAL_ESCAPES:
                errors.append("unknown escape \\%s" % nxt)
            if nxt == "n":
                out.append("\n")
            elif nxt == "t":
                out.append("\t")
            elif nxt == "r":
                out.append("\r")
            elif nxt == '"':
                out.append('"')
            elif nxt == "\\":
                out.append("\\")
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out), errors


def parse_doc():
    with io.open(DOC, encoding="utf-8") as f:
        md = f.read()

    table = {}
    order = []
    dupes = []
    for line in md.splitlines():
        m = ROW_RE.match(line)
        if not m:
            continue
        key, ru, en = m.group(1), m.group(2), m.group(3)
        if key.lower() in ("key", "ключ"):
            continue
        if key in table:
            dupes.append(key)
            continue
        table[key] = (ru, en)
        order.append(key)

    blocks = re.findall(r"```csharp\n(.*?)```", md, re.S)
    parsed_blocks = []
    block_errors = []
    for idx, block in enumerate(blocks):
        entries = []
        for lineno, line in enumerate(block.splitlines(), start=1):
            if not line.strip() or line.strip().startswith("//"):
                continue
            m = ENTRY_RE.match(line)
            if not m:
                block_errors.append("block %d line %d does not parse" % (idx, lineno))
                continue
            key, raw = m.group(1), m.group(2)
            text, errors = unescape_csharp(raw)
            for err in errors:
                block_errors.append("block %d line %d (%s): %s" % (idx, lineno, key, err))
            entries.append((key, text))
        parsed_blocks.append(entries)

    return table, order, dupes, parsed_blocks, block_errors


def existing_table_keys():
    if not os.path.exists(LOC_TABLE):
        return set()
    with io.open(LOC_TABLE, encoding="utf-8") as f:
        return set(re.findall(r'\{\s*"([^"]+)"\s*,', f.read()))


def parse_table_values():
    """Parse the live LocalizationTable.cs into {key: (ru, en)} when it is parseable."""
    if not os.path.exists(LOC_TABLE):
        return {}
    with io.open(LOC_TABLE, encoding="utf-8") as f:
        src = f.read()
    ru_start = src.find("Dictionary<string, string> Ru")
    en_start = src.find("Dictionary<string, string> En")
    if ru_start < 0 or en_start < 0:
        return {}
    entry = re.compile(r'\{\s*"((?:[^"\\]|\\.)*)"\s*,\s*"((?:[^"\\]|\\.)*)"\s*\}')

    def collect(block):
        out = {}
        for m in entry.finditer(block):
            key, raw = m.group(1), m.group(2)
            text, errors = unescape_csharp(raw)
            if not errors:
                out[key] = text
        return out

    ru = collect(src[ru_start:en_start])
    en = collect(src[en_start:])
    keys = set(ru) & set(en)
    return {k: (ru[k], en[k]) for k in keys}


def other_patch_keys():
    out = {}
    for path in glob.glob(os.path.join(REPO, "Tools", "staging", "*", "localization_patch.md")):
        if os.path.abspath(path) == os.path.abspath(DOC):
            continue
        with io.open(path, encoding="utf-8") as f:
            for line in f:
                m = ROW_RE.match(line.rstrip("\n"))
                if not m:
                    continue
                key = m.group(1)
                if key.lower() in ("key", "ключ"):
                    continue
                out.setdefault(key, os.path.relpath(path, REPO))
    return out


def code_keys():
    """String literals in Assets/Game/Scripts that start with an Act III key prefix,
    plus level name keys from Resources/Levels/*.txt and dynamic-composition roots."""
    found = set()
    roots = set()
    literal = re.compile(r'"([A-Za-z0-9_.]+)"')
    for root, _dirs, files in os.walk(SCRIPTS):
        for name in files:
            if not name.endswith(".cs"):
                continue
            with io.open(os.path.join(root, name), encoding="utf-8", errors="replace") as f:
                for m in literal.finditer(f.read()):
                    value = m.group(1)
                    if value.startswith(CODE_PREFIXES):
                        found.add(value)
                    for dyn in DYNAMIC_ROOTS:
                        if value.startswith(dyn):
                            roots.add(dyn)
    levels_dir = os.path.join(REPO, "Assets", "Game", "Resources", "Levels")
    if os.path.isdir(levels_dir):
        for name in os.listdir(levels_dir):
            if not name.endswith(".txt"):
                continue
            with io.open(os.path.join(levels_dir, name), encoding="utf-8") as f:
                for line in f:
                    if line.startswith("name:"):
                        value = line.split(":", 1)[1].strip()
                        if value in ("level.ice", "level.corridor", "level.cabinet"):
                            found.add(value)
    return found, roots


def main():
    report = {"passed": False, "checks": [], "errors": [], "warnings": [], "stats": {}}

    def check(name, ok, detail=""):
        report["checks"].append({"name": name, "ok": bool(ok), "detail": detail})
        if not ok:
            report["errors"].append("%s: %s" % (name, detail))

    table, order, dupes, blocks, block_errors = parse_doc()
    check("table parses", bool(table), "no rows found")
    check("no duplicate table keys", not dupes, str(dupes))
    check("expected key count (%d)" % len(REQUESTED), len(table) == len(REQUESTED),
          "got %d" % len(table))

    missing = [k for k in REQUESTED if k not in table]
    check("all requested keys present", not missing, str(missing))
    unexpected = sorted(set(table) - set(REQUESTED))
    check("no undocumented keys", not unexpected, str(unexpected))

    check("RU/EN C# blocks parse", not block_errors, "; ".join(block_errors[:6]))
    check("two C# blocks (RU + EN)", len(blocks) == 2, "found %d" % len(blocks))
    if len(blocks) == 2:
        ru = dict(blocks[0])
        en = dict(blocks[1])
        check("RU block keys == table keys", set(ru) == set(table),
              "symmetric diff %s" % sorted(set(ru) ^ set(table))[:8])
        check("EN block keys == table keys", set(en) == set(table),
              "symmetric diff %s" % sorted(set(en) ^ set(table))[:8])
        table_mismatch = [k for k in table if k in ru and ru[k] != table[k][0]]
        table_mismatch += [k for k in table if k in en and en[k] != table[k][1]]
        check("C# blocks match the table", not table_mismatch, str(table_mismatch[:8]))

    existing = existing_table_keys()
    table_values = parse_table_values()
    collisions = sorted(set(table) & existing)
    # После того как корневой агент влил патч, ключи уже в LocalizationTable:
    # это нормально, если значения совпадают с патчем. Если патч ещё не влит — тоже нормально.
    if not collisions:
        check("LocalizationTable integration (not merged yet)", True, "")
    else:
        mismatch = []
        for key in collisions:
            if key not in table_values:
                mismatch.append(key + ":unparsed")
                continue

            ru_value, en_value = table_values[key]
            if ru_value != table[key][0] or en_value != table[key][1]:
                mismatch.append(key)
        check("LocalizationTable integration (merged values match patch)", not mismatch,
              "mismatched keys: %s" % mismatch[:10])
        report["stats"]["mergedKeys"] = len(collisions)
        if len(collisions) == len(table):
            report["warnings"].append(
                "patch is already merged into LocalizationTable.cs (%d keys)" % len(collisions))
        else:
            report["warnings"].append(
                "partially merged: %d/%d keys present in LocalizationTable" % (
                    len(collisions), len(table)))

    others = other_patch_keys()
    cross = sorted(set(table) & set(others))
    check("no collision with other patches", not cross,
          "; ".join("%s (%s)" % (k, others[k]) for k in cross[:8]))
    # the same key may be mentioned by a parallel patch on purpose - surface as warning
    for key in cross:
        report["warnings"].append("key %s also declared in %s" % (key, others[key]))

    used, dynamic_roots = code_keys()

    def referenced(key):
        if key in used or key in PARITY_UNUSED:
            return True
        for root in dynamic_roots:
            if key.startswith(root):
                return True
        return False

    not_declared = sorted(k for k in used if k not in table)
    check("all code-referenced Act III keys are declared", not not_declared,
          str(not_declared))
    not_used = sorted(k for k in table if k in REQUESTED and not referenced(k))
    check("every declared key is referenced by code (or documented parity)", not not_used,
          str(not_used[:10]))

    # value hygiene
    for key, (ru, en) in table.items():
        if not ru.strip() or not en.strip():
            check("value %s is non-empty" % key, False, "empty RU/EN")
        if "\n" in ru or "\n" in en:
            check("value %s is single-line" % key, False, "raw newline in table value")
        for text, lang in ((ru, "RU"), (en, "EN")):
            braces = text.count("{") + text.count("}")
            if key in FORMAT_KEYS:
                if not FORMAT_RE.match(text):
                    check("format slots %s %s" % (key, lang), False, repr(text))
            elif braces:
                check("no braces %s %s" % (key, lang), False, repr(text))
    check("format keys documented", FORMAT_KEYS <= set(table), str(sorted(FORMAT_KEYS)))

    duplicates_ru = [t for t in table.values() if not t[0].strip()]
    check("RU values filled", not duplicates_ru, "")

    for key, (ru, en) in sorted(table.items()):
        if key.startswith("cutscene.") and len(ru) > 130:
            report["warnings"].append("%s RU subtitle is %d chars" % (key, len(ru)))
        if key.startswith("cutscene.") and len(en) > 150:
            report["warnings"].append("%s EN subtitle is %d chars" % (key, len(en)))

    report["stats"] = {
        "keys": len(table),
        "requested": len(REQUESTED),
        "ruChars": sum(len(t[0]) for t in table.values()),
        "enChars": sum(len(t[1]) for t in table.values()),
        "existingTableKeys": len(existing),
        "codeReferencedAct3Keys": len(used),
    }

    report["passed"] = not report["errors"]
    with io.open(REPORT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    for item in report["checks"]:
        print("%-52s %s%s" % (item["name"], "ok" if item["ok"] else "FAIL",
                              "" if item["ok"] else "  -> " + item["detail"]))
    for warning in report["warnings"]:
        print("  warning: " + warning)
    print("\n%d checks, %d failure(s), %d warning(s) -> %s" % (
        len(report["checks"]), len(report["errors"]), len(report["warnings"]),
        os.path.relpath(REPORT, REPO)))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())

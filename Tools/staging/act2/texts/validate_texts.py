"""Validate Tools/staging/act2/texts/act2_texts.md.

Checks, without Unity:
  * the RU and EN C# blocks parse as dictionary entries (balanced strings, legal escapes);
  * RU keys == EN keys == the key column of the markdown table (no typos / no duplicates);
  * every requested Act II key is present and no extra key is undocumented;
  * none of the keys collides with an existing key in Assets/.../LocalizationTable.cs;
  * values contain no raw newline, no bare braces (L.T(key, args) uses string.Format);
  * subtitle lines (cutscene.*) are short enough for a 2-line HUD subtitle.

Usage:  python validate_texts.py
Writes  validation_report.json  next to this file.  Exit code 0 = pass.
"""

from __future__ import annotations

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DOC = os.path.join(HERE, "act2_texts.md")
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
LOC_TABLE = os.path.join(REPO, "Assets", "Game", "Scripts", "Core",
                         "LocalizationTable.cs")

REQUESTED = [
    "intro.workshop.card", "intro.workshop.line", "level.workshop",
    "workshop.note1", "workshop.note2", "workshop.note3",
    "workshop.poster.lore", "workshop.playbill.body",
    "boss.puppeteer", "boss.puppeteer.title",
    "cutscene.puppeteer.stage", "cutscene.puppeteer.line1",
    "cutscene.puppeteer.line2", "cutscene.puppeteer.victory1",
    "cutscene.puppeteer.victory2", "cutscene.puppeteer.intermission",
    "cutscene.puppeteer.parry1", "cutscene.puppeteer.lowhp",
    "cutscene.puppeteer.player_death",
    "end2.title", "end2.body", "credits.title",
    "credits.line1", "credits.line2", "credits.line3", "credits.line4",
    "credits.line5", "outro.act3.teaser",
]
ADDED = [
    "workshop.poster.title", "workshop.playbill.title",
    "cutscene.puppeteer.player", "voice.enter_workshop",
]

ENTRY_RE = re.compile(r'^\s*\{ "((?:[^"\\]|\\.)*)", "((?:[^"\\]|\\.)*)" \},\s*$')
TABLE_RE = re.compile(r"^\| \d+ \| `([^`]+)`(?: `\*`)? \|")
LEGAL_ESCAPES = set('ntr"\\')


def unescape_csharp(value):
    """Return (decoded_text, errors)."""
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


def parse_block(block, name):
    entries = []
    errors = []
    for lineno, line in enumerate(block.splitlines(), start=1):
        if not line.strip() or line.strip().startswith("//"):
            continue
        match = ENTRY_RE.match(line)
        if not match:
            errors.append("%s line %d does not parse: %s" % (name, lineno, line.strip()))
            continue
        key, raw = match.group(1), match.group(2)
        if "\\" in key:
            errors.append("%s line %d: escaped characters in key" % (name, lineno))
        text, decode_errors = unescape_csharp(raw)
        for err in decode_errors:
            errors.append("%s line %d (%s): %s" % (name, lineno, key, err))
        if "\n" in text:
            pass  # legal: \n escape decoded, no raw newline in source value
        if "{" in text or "}" in text:
            errors.append("%s line %d (%s): bare brace in value (string.Format)" % (name, lineno, key))
        entries.append((key, text))
    return entries, errors


def main():
    report = {"passed": False, "checks": [], "errors": [], "warnings": []}

    def check(name, ok, detail=""):
        report["checks"].append({"name": name, "ok": bool(ok), "detail": detail})
        if not ok:
            report["errors"].append("%s: %s" % (name, detail))

    with open(DOC, "r", encoding="utf-8") as f:
        md = f.read()

    blocks = re.findall(r"```csharp\n(.*?)```", md, re.S)
    check("two C# blocks present", len(blocks) == 2, "found %d" % len(blocks))
    if len(blocks) != 2:
        return finish(report)

    ru_entries, ru_errors = parse_block(blocks[0], "RU")
    en_entries, en_errors = parse_block(blocks[1], "EN")
    check("C# blocks parse", not ru_errors and not en_errors,
          "; ".join(ru_errors + en_errors[:5]))
    ru = dict(ru_entries)
    en = dict(en_entries)

    check("RU block has exactly 32 entries", len(ru_entries) == 32, "got %d" % len(ru_entries))
    check("EN block has exactly 32 entries", len(en_entries) == 32, "got %d" % len(en_entries))
    check("no duplicate RU keys", len(ru) == len(ru_entries), "")
    check("no duplicate EN keys", len(en) == len(en_entries), "")
    check("RU and EN key sets match", set(ru) == set(en),
          "RU-only %s / EN-only %s" % (sorted(set(ru) - set(en)), sorted(set(en) - set(ru))))

    table_keys = []
    for line in md.splitlines():
        match = TABLE_RE.match(line)
        if match:
            table_keys.append(match.group(1))
    check("markdown table lists 32 keys", len(table_keys) == 32, "got %d" % len(table_keys))
    check("table keys == C# keys", set(table_keys) == set(ru),
          "table-only %s / C#-only %s" % (sorted(set(table_keys) - set(ru)),
                                          sorted(set(ru) - set(table_keys))))
    check("no duplicate table keys", len(table_keys) == len(set(table_keys)), "")

    missing_requested = [k for k in REQUESTED if k not in ru]
    check("all requested keys present", not missing_requested, str(missing_requested))
    unexpected = sorted(set(ru) - set(REQUESTED) - set(ADDED))
    check("only documented extra keys", not unexpected, str(unexpected))

    # collisions with the existing LocalizationTable
    existing = set()
    if os.path.exists(LOC_TABLE):
        with open(LOC_TABLE, "r", encoding="utf-8") as f:
            for match in re.finditer(r'\{ "([^"]+)",', f.read()):
                existing.add(match.group(1))
    collisions = sorted(set(ru) & existing)
    check("no collision with existing LocalizationTable keys", not collisions, str(collisions))

    # subtitle length sanity: HUD shows ~2 lines of ~48 chars at 1080p
    for key, text in sorted(ru.items()):
        if key.startswith("cutscene."):
            if len(text) > 130:
                report["warnings"].append("%s RU subtitle is %d chars" % (key, len(text)))
        if key in ("intro.workshop.line",):
            if len(text) > 150:
                report["warnings"].append("%s RU intro line is %d chars" % (key, len(text)))

    # encoding round-trip: all values already str; spot-check required glyphs
    joined = "".join(ru.values()) + "".join(en.values())
    for glyph in ("«", "»", "—", "…", "№", "ъ"):
        check("RU glyph present: %s" % glyph, glyph in joined, "")

    report["stats"] = {
        "keys": len(ru),
        "requested": len(REQUESTED),
        "addedForParity": len(ADDED),
        "ruChars": sum(len(t) for t in ru.values()),
        "enChars": sum(len(t) for t in en.values()),
        "existingTableKeys": len(existing),
    }
    return finish(report)


def finish(report):
    passed = not report["errors"]
    report["passed"] = passed
    out = os.path.join(HERE, "validation_report.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    for item in report["checks"]:
        print("%-52s %s%s" % (item["name"], "ok" if item["ok"] else "FAIL",
                              "" if item["ok"] else "  -> " + item["detail"]))
    for warning in report["warnings"]:
        print("  warning: " + warning)
    print("\n%d checks, %d failure(s), %d warning(s) -> %s" % (
        len(report["checks"]), len(report["errors"]), len(report["warnings"]),
        os.path.relpath(out, HERE)))
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()

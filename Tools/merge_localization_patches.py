"""Merge localization patch files into LocalizationTable.cs.

Patch format (markdown table, one row per key):
    | key | RU text | EN text |

Usage:
    python Tools/merge_localization_patches.py [--apply]
"""
import argparse
import glob
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLE = os.path.join(ROOT, "Assets", "Game", "Scripts", "Core", "LocalizationTable.cs")
PATCH_GLOB = os.path.join(ROOT, "Tools", "staging", "*", "localization_patch.md")

ROW_RE = re.compile(r"^\s*\|\s*`?([A-Za-z0-9_.]+)`?\s*\|\s*(.*?)\s*\|\s*(.*?)\s*\|\s*$")


def parse_patches():
    rows = {}
    conflicts = []
    for path in sorted(glob.glob(PATCH_GLOB)):
        with io.open(path, encoding="utf-8") as f:
            for line in f:
                line = line.rstrip("\n")
                if not line.strip() or line.strip().startswith("| ---"):
                    continue
                m = ROW_RE.match(line)
                if not m:
                    continue
                key, ru, en = m.group(1), m.group(2), m.group(3)
                if key.lower() in ("key", "ключ", "keys"):
                    continue
                if key in rows:
                    if rows[key] != (ru, en):
                        conflicts.append((key, path, rows[key], (ru, en)))
                    continue
                rows[key] = (ru, en)
    return rows, conflicts


def csharp_escape(text):
    text = text.replace("\\", "\\\\").replace('"', '\\"')
    text = text.replace("\r", "").replace("\n", "\\n")
    return text


def existing_keys(text):
    return set(re.findall(r'\{\s*"([^"]+)"\s*,', text))


def insert_block(text, marker_next, entries):
    """Insert C# lines before the closing `};` of the dictionary that precedes marker_next."""
    idx = text.find(marker_next)
    if idx < 0:
        raise RuntimeError("marker not found: " + marker_next)
    close = text.rfind("\n        };", 0, idx)
    if close < 0:
        raise RuntimeError("dictionary close not found before " + marker_next)
    block = "\n\n" + "\n".join(entries)
    return text[:close] + block + text[close:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    rows, conflicts = parse_patches()
    if conflicts:
        print("CONFLICTS:")
        for key, path, old, new in conflicts:
            print(" ", key, path)
        return 2

    src = io.open(TABLE, encoding="utf-8").read()
    have = existing_keys(src)
    ru_entries = []
    en_entries = []
    for key, (ru, en) in rows.items():
        if key in have:
            continue
        ru_entries.append('            { "%s", "%s" },' % (key, csharp_escape(ru)))
        en_entries.append('            { "%s", "%s" },' % (key, csharp_escape(en)))

    print("patch keys: %d, new: %d RU / %d EN" % (len(rows), len(ru_entries), len(en_entries)))
    if not ru_entries:
        print("nothing to add")
        return 0

    if ru_entries and en_entries:
        src = insert_block(src, "public static readonly Dictionary<string, string> En", ru_entries)
        src = insert_block(src, "public static string T(", en_entries) if False else src
        # EN dictionary is the last one: insert before the final closing brace of the class.
        # Find the EN dictionary start, then the final '};' after it.
        en_start = src.find("Dictionary<string, string> En")
        close = src.rfind("\n        };", en_start)
        if close < 0:
            raise RuntimeError("EN dictionary close not found")
        src = src[:close] + "\n\n" + "\n".join(en_entries) + src[close:]

    if args.apply:
        io.open(TABLE, "w", encoding="utf-8", newline="").write(src)
        print("applied to", TABLE)
    else:
        print("dry-run; use --apply to write")
    return 0


if __name__ == "__main__":
    sys.exit(main())

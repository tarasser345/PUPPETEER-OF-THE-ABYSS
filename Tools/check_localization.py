"""Check RU/EN localization parity in LocalizationTable.cs.

Usage: python Tools/check_localization.py [--strict]
"""
import argparse
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLE = os.path.join(ROOT, "Assets", "Game", "Scripts", "Core", "LocalizationTable.cs")


def section(text, start, end):
    i = text.find(start)
    j = text.find(end, i) if end else len(text)
    return text[i:j]


def keys(block):
    return re.findall(r'\{\s*"([^"]+)"\s*,', block)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()

    src = io.open(TABLE, encoding="utf-8").read()
    ru = section(src, "Dictionary<string, string> Ru", "Dictionary<string, string> En")
    en = section(src, "Dictionary<string, string> En", "public static string T(")
    if not en:
        en = src[src.find("Dictionary<string, string> En"):]

    rk = keys(ru)
    ek = keys(en)
    missing_en = sorted(set(rk) - set(ek))
    missing_ru = sorted(set(ek) - set(rk))
    dup_ru = sorted({k for k in rk if rk.count(k) > 1})
    dup_en = sorted({k for k in ek if ek.count(k) > 1})

    print("RU keys:", len(rk), "EN keys:", len(ek))
    if missing_en:
        print("missing EN (%d):" % len(missing_en))
        for k in missing_en[:50]:
            print("  ", k)
    if missing_ru:
        print("missing RU (%d):" % len(missing_ru))
        for k in missing_ru[:50]:
            print("  ", k)
    if dup_ru:
        print("duplicates RU:", dup_ru)
    if dup_en:
        print("duplicates EN:", dup_en)

    bad = bool(missing_en or missing_ru or dup_ru or dup_en)
    print("VERDICT:", "FAIL" if bad else "OK")
    return 1 if (bad and args.strict) else 0


if __name__ == "__main__":
    sys.exit(main())

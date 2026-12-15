#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Apply Phase 6 dialogue/poster strings to LocalizationTable (RU first dict, EN second dict)."""
from pathlib import Path
import json, re, sys

ROOT = Path(__file__).resolve().parents[3]
TBL = ROOT / 'Assets' / 'Game' / 'Scripts' / 'Core' / 'LocalizationTable.cs'
HERE = Path(__file__).resolve().parent

LINE_RE = re.compile(r'^(\s*)\{ "((?:\\.|[^"\\])*)", "((?:\\.|[^"\\])*)" \},?\s*$')

def load(name):
    return json.loads((HERE / name).read_text(encoding='utf-8'))

def main():
    ru = load('strings_ru_phase6.json')
    en = load('strings_en_phase6.json')
    text = TBL.read_text(encoding='utf-8')
    lines = text.splitlines(keepends=True)
    en_start = None
    for i, line in enumerate(lines):
        if 'Dictionary<string, string> En' in line:
            en_start = i
            break
    if en_start is None:
        raise SystemExit('EN dictionary line not found')
    seen_ru, seen_en, replaced_ru, replaced_en = set(), set(), 0, 0
    out = []
    for i, line in enumerate(lines):
        raw = line.rstrip('\r\n')
        nl = line[len(raw):] or '\n'
        m = LINE_RE.match(raw)
        if not m:
            out.append(line)
            continue
        indent, ke, ve = m.group(1), m.group(2), m.group(3)
        # JSON-decode the escaped C# literals (same escape syntax for our cases).
        key = json.loads('"' + ke + '"')
        lang = 'ru' if i < en_start else 'en'
        mp = ru if lang == 'ru' else en
        seen = seen_ru if lang == 'ru' else seen_en
        seen.add(key)
        if key not in mp:
            out.append(line)
            continue
        new_esc = json.dumps(mp[key], ensure_ascii=False)[1:-1]
        out.append(f'{indent}{{ "{ke}", "{new_esc}" }},' + nl)
        if lang == 'ru': replaced_ru += 1
        else: replaced_en += 1
    missing_ru = sorted(set(ru) - seen_ru)
    missing_en = sorted(set(en) - seen_en)
    print('replaced RU', replaced_ru, '/', len(ru), ' EN', replaced_en, '/', len(en))
    print('missing in table RU:', missing_ru[:20], len(missing_ru))
    print('missing in table EN:', missing_en[:20], len(missing_en))
    def find_close(lines, start):
        for j in range(start, len(lines)):
            if lines[j].strip() == '};':
                return j
        raise SystemExit('dictionary close not found')

    # Append genuinely new keys (poster.*.after, poster.after.heading, and two missing EN kris.greet keys)
    # just before the closing '};' of their dictionary.
    out2 = list(out)
    en_close = find_close(out2, en_start)
    ru_close = find_close(out2, 0)
    add_ru = [k for k in ru if k not in seen_ru]
    add_en = [k for k in en if k not in seen_en]
    for key in add_ru:
        esc = json.dumps(ru[key], ensure_ascii=False)[1:-1]
        out2.insert(ru_close, '            { "' + key + '", "' + esc + '" },\n')
        ru_close += 1; en_close += 1
    for key in add_en:
        esc = json.dumps(en[key], ensure_ascii=False)[1:-1]
        out2.insert(en_close, '            { "' + key + '", "' + esc + '" },\n')
        en_close += 1
    if replaced_ru + len(add_ru) != len(ru) or replaced_en + len(add_en) != len(en):
        raise SystemExit('count mismatch after appending')
    TBL.write_text(''.join(out2), encoding='utf-8')
    print('appended RU', len(add_ru), 'EN', len(add_en), '->', [k for k in add_ru])
    print('written', TBL)

if __name__ == '__main__':
    main()
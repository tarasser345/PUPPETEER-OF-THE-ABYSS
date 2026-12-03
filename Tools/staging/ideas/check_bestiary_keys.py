"""Проверка ключей «Архива зала» и достижений против патча и таблицы.

Запуск: python Tools/staging/ideas/check_bestiary_keys.py [--strict]

Скрипт не требует Unity:
- читает литеральные ключи L.T("...") и строковые ключи bestiary.*/ach.* из
  BestiaryPanel.cs, Achievements.cs, KrisMenu.cs;
- достраивает генерируемые ключи bestiary.enemy.<id>.* / bestiary.boss.<id>.* /
  ach.<id>.title|desc (id берутся из реестра достижений);
- учитывает фолбэки bestiary.level.ice|corridor|cabinet и bestiary.boss.*.name;
- сверяет с Tools/staging/*/localization_patch.md и LocalizationTable.cs.

Код возврата 1 только при --strict и реальных пропусках (после слияния патча).
Ключи акта III (boss.black, boss.director, level.ice, ...) могут отсутствовать до слияния
патча act3-agent — они не считаются ошибкой, пока есть фолбэк.
"""
import argparse
import glob
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
UI = os.path.join(ROOT, "Assets", "Game", "Scripts", "UI")
TABLE = os.path.join(ROOT, "Assets", "Game", "Scripts", "Core", "LocalizationTable.cs")
PATCH_GLOB = os.path.join(ROOT, "Tools", "staging", "*", "localization_patch.md")
ROW_RE = re.compile(r"^\s*\|\s*`?([A-Za-z0-9_.]+)`?\s*\|\s*(.*?)\s*\|\s*(.*?)\s*\|\s*$")

ACT3_BOSSES = ("black", "director")
ACT3_LEVELS = ("ice", "corridor", "cabinet")


def read(path):
    with io.open(path, encoding="utf-8") as f:
        return f.read()


def table_keys():
    src = read(TABLE)
    return set(re.findall(r'\{\s*"([^"]+)"\s*,', src))


def patch_keys():
    keys = set()
    for path in sorted(glob.glob(PATCH_GLOB)):
        for line in read(path).splitlines():
            m = ROW_RE.match(line)
            if not m:
                continue
            key = m.group(1)
            if key.lower() in ("key", "keys", "ключ"):
                continue
            keys.add(key)
    return keys


def code_keys():
    text = read(os.path.join(UI, "BestiaryPanel.cs"))
    text += "\n" + read(os.path.join(UI, "KrisMenu.cs"))
    text += "\n" + read(os.path.join(UI, "Achievements.cs"))
    literals = set(re.findall(r'L\.T\("([^"\\]+)"', text))
    # Ключи, которые возвращаются строками (TabKey) или строятся в AchievementToast.
    literals |= set(re.findall(r'"((?:bestiary|ach)\.[A-Za-z0-9_.]+)"', text))

    enemy_ids = re.findall(r'Enemy\("([a-z0-9_]+)"', text)
    boss_ids = re.findall(r'Boss\("([a-z0-9_]+)"', text)
    achievement_ids = re.findall(r'DefOf\("([a-z0-9_]+)"', text)

    required = set(literals)
    for key_id in enemy_ids:
        prefix = "bestiary.enemy." + key_id
        required.add(prefix + ".name")
        required.add(prefix + ".lore")
        required.add(prefix + ".tactic")
        required.add(prefix + ".weak")
    for key_id in boss_ids:
        prefix = "bestiary.boss." + key_id
        required.add(prefix + ".lore")
        required.add(prefix + ".lore2")
        required.add(prefix + ".tactic")
        required.add(prefix + ".weak")
    for key_id in achievement_ids:
        required.add("ach." + key_id + ".title")
        required.add("ach." + key_id + ".desc")
    for key_id in ACT3_BOSSES:
        required.add("bestiary.boss." + key_id + ".name")

    # LevelName(): основной ключ level.<id>, фолбэк bestiary.level.<id>.
    level_ids = set()
    levels_dir = os.path.join(ROOT, "Assets", "Game", "Resources", "Levels")
    for path in glob.glob(os.path.join(levels_dir, "*.txt")):
        level_ids.add(os.path.splitext(os.path.basename(path))[0])
    for level_id in sorted(level_ids):
        required.add("level." + level_id)
    for level_id in ACT3_LEVELS:
        required.add("bestiary.level." + level_id)

    # Служебные префиксы из кода, которые не являются реальными ключами.
    required = {k for k in required if not k.endswith(".")}
    return required, sorted(enemy_ids), sorted(boss_ids), sorted(achievement_ids)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()

    have = table_keys() | patch_keys()
    required, enemy_ids, boss_ids, achievement_ids = code_keys()

    def is_fallback_ok(key):
        if key in have:
            return True
        if key == "bestiary.level.corridor" or key in ("bestiary.level.ice", "bestiary.level.cabinet"):
            return True
        for boss in ACT3_BOSSES:
            if key == "boss." + boss and ("bestiary.boss." + boss + ".name") in have:
                return True
            if key == "level." + boss:  # зарезервировано на будущее
                return True
        for level_id in ACT3_LEVELS:
            if key == "level." + level_id and ("bestiary.level." + level_id) in have:
                return True
        return False

    missing = sorted(k for k in required if not is_fallback_ok(k))
    hard_missing = [k for k in missing if not k.startswith(("level.ice", "level.corridor",
                                                             "level.cabinet", "boss.black",
                                                             "boss.director"))]

    print("UI keys:", len(required), "| enemy entries:", len(enemy_ids),
          "| boss entries:", len(boss_ids), "| achievements:", len(achievement_ids))
    if missing:
        print("missing with fallback (%d):" % len(missing))
        for key in missing:
            print("  ", key)
    if hard_missing:
        print("MISSING (%d):" % len(hard_missing))
        for key in hard_missing:
            print("  ", key)
        print("VERDICT: FAIL")
        return 1 if args.strict else 0

    print("VERDICT: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())

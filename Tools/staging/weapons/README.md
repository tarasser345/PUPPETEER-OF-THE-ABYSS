# Оружие бестиария — staging

Сгенерировано `gen_weapons.py` (детерминированно, seed=20261203).
Стиль: палитра `Palette.cs`, тёмная чернильная обводка, тёплый контровой свет
справа, царапины/потёртости и бумажное зерно — как у `player/blade.png` / `player/baton.png`.

## Контракт

- PPU = 256 (`Art.Ppu`). 64 px = 0.25 юнита, 256 px = 1.0 юнита.
- Оружие: пивот `P.Blade = (0.5, 0.0)`. Низ PNG = кисть руки, рукоять по центру
  касается нижней кромки, рабочая часть растёт вверх. Угол крепления в риге — 118°
  (`PuppetRig.cs:139-140`), поэтому наклон/асимметрию деталей не закладываем.
- Щит `warden_towershield`: пивот `P.Center = (0.5, 0.5)` (отдельный слот).
- Файлы: `weapons/<id>.png` -> `Assets/Game/Resources/Art/weapons/<id>.png`.
  В Assets/ этот staging ничего не копирует.

## Предметы

| id | размер | пивот | кому |
|---|---|---|---|
| `usher_keycane` | 64x256 | `P.Blade` | Швейцар-ключник |
| `porter_suitcase` | 96x160 | `P.Blade` | Носильщик с тележкой |
| `conductor_baton` | 32x192 | `P.Blade` | Дирижёр «Мэтр Такт» |
| `violinist_bow` | 32x320 | `P.Blade` | Скрипач «Первая скрипка» |
| `chandelier_chain` | 64x320 | `P.Blade` | Люстра-обманка «Погасшая» (P1, EnemyKind.Chandelier ещё нет) |
| `juggler_pin` | 64x192 | `P.Blade` | Жонглёр «Трибль» |
| `strongman_barbell` | 128x256 | `P.Blade` | Силач «Штанга» |
| `clown_popper` | 64x192 | `P.Blade` | Клоун-хлопушка «Пистон» |
| `warden_mace` | 64x256 | `P.Blade` | Смотритель арены |
| `warden_towershield` | 192x256 | `P.Center` | Смотритель арены (отдельный слот щита) |
| `judge_gavel` | 96x192 | `P.Blade` | Слепой судья |
| `boss_usher_bell` | 64x192 | `P.Blade` | Кристиан, Швейцар-ключник (босс) |
| `boss_richter_baton` | 32x256 | `P.Blade` | Рихтер, Хранитель театра (босс) |
| `boss_bonnie_popper` | 96x256 | `P.Blade` | Омерзительный Бонни (босс) |
| `player_blade_v2` | 64x256 | `P.Blade` | Бездушный (игрок) — опционально |

## Интеграция (короткая версия)

1. Скопировать PNG в `Assets/Game/Resources/Art/weapons/`.
2. Починить `PuppetRig.ResolvePart`: путь с `/` грузить напрямую (сейчас он всегда
   добавляет `player/`, из-за чего `player/baton` превращается в `player/player/baton`
   и возвращается белый `Art.Missing` — это и есть «белые круги»).
3. Проставить `weaponSprite` в `GameBalance.EnsureDefaults` (+ миграция сохранённого
   `GameBalance.asset`, где уже лежит legacy `player/baton`).
4. Добавить `BossBalance.weaponSprite` и передавать его в `BossPuppet` (сейчас там
   жёстко `player/blade`).
5. Щит: поле `EnemyBalance.shieldSprite` + замена `Art.Solid` в `PuppetEnemy.BuildVisuals`.

Подробности и риски — в `manifest.json` (suggestedPatches) и отчёте агента.

- `INTEGRATION.md` — пошаговая схема правок кода (ResolvePart, GameBalance, BossBalance, shieldSprite).
- `verify_weapons.py` — независимая проверка PNG/пивотов/альфы по `manifest.json`.
- `preview/contact_sheet.png` — все предметы в ряд с подписями и линией пивота.

Проверка: `python Tools/staging/weapons/gen_weapons.py` (валидация встроена),
затем `python Tools/staging/weapons/verify_weapons.py`.

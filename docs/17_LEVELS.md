# 17. ЛОКАЦИИ ИЗ КАРТ: LDtk вместо ASCII

Создано агентом-левел-архитектором. Итог исследования и готовые карты — в `Tools/staging/ldtk/`;
интеграция в Unity идёт по плану «A» (Editor-импорт LDtk → ASCII → текущий bake-пайплайн).

## Почему LDtk

Сравнение (2025–2026) — [полный разбор](../../Tools/staging/ldtk/docs/01_TOOLING_RESEARCH.md):

| Критерий | LDtk 1.5.3 | Tiled 1.12.2 | Unity Tilemap+Prefab |
|---|---|---|---|
| Автотайлинг | Auto-Layer rules (паттерны/modulo/random/perlin) | Terrains/Wang + automapping | RuleTile, ручнее |
| Смысловые коллизии | **IntGrid** (1:1 к нашим `#/=/^`) | тайлы/свойства | сразу тайлы/коллайдеры |
| Entity-слой | типизированные поля, enum, EntityRef | объекты + строки свойств | префабы/компоненты |
| Unity-импорт | **LDtkToUnity** 6.12.5 (MIT, ScriptedImporter) | **SuperTiled2Unity** 2.4.0 (MIT) | родной, но карт нет |
| Лицензии | LDtk MIT | GPL-редактор | Unity |
| Риски | моложе, версии формата | GPL-редактор, слабее типизация | нет файла-локации, плохой дифф |

Выбран **LDtk**: IntGrid-абстракция совпадает с текущей моделью коллизий, entity-поля
(`enemy(kind)`, `boss(id)`, `door(next, gate)`) уже готовы под геймплей, официальная JSON-схема
позволяет валидировать карты. Unity Tilemap остаётся рантайм-форматом: `LevelSceneBaker` запекает
статику в Tilemap+Prefab без переделки.

Ссылки: [ldtk.io](https://ldtk.io/) · [LDtkToUnity](https://github.com/Cammin/LDtkToUnity) ·
[SuperTiled2Unity](https://github.com/Seanba/SuperTiled2Unity) ·
[Unity Tilemap](https://docs.unity3d.com/Manual/class-Tilemap.html).

## Готовые карты (5 уникальных локаций)

Реальные LDtk-проекты (JSON 1.5.3) в `Tools/staging/ldtk/levels/`: `tutorial.ldtk`, `foyer.ldtk`,
`opera.ldtk`, `circus.ldtk`, `trial.ldtk` + мир `puppeteers_of_the_abyss.ldtk` (Free layout).

| Локация | Размер | Уникальный силуэт | Враги/босс | Чекпоинты/шипы/декор |
|---|---|---|---|---|
| tutorial | 108×20 | три акта + подъём по ступеням на балкон-галерею | 2 (d+a), без босса | 2 / 3 / 16 |
| foyer (хаб) | 140×20 | 4 отсека: ресепшн-мезонин → подвесной мостик → зал Кристиана со сценой → прихожая с 3 дверями | 6 + `boss.usher` | 4 / 3 / 25 |
| opera | 160×22 | вестибюль с парадной лестницей → диагональные колосники → сцена-просцениум с порталом | 6 + `boss.richter` | 3 / 3 / 22 |
| circus | 150×20 | тоннель → арена с двумя клетками-башнями и шиповой траншеей → клетка Бонни | 5 + `boss.bonnie` | 3 / 14 / 23 |
| trial | 64×18 | компактная симметричная арена с центральным насестом | волны из `enemy.wave` | 2 / 4 / 10 |

Слой IntGrid: `1` — твёрдый пол/стена, `2` — односторонняя платформа, `3` — шипы/хазард.
Entity-слой: `player_spawn`, `enemy(kind, wave)`, `boss(id)`, `checkpoint`, `door(next, gate)`,
`playbill(id)`, `spotlight`, `curtain`, `trial_gate`, `trial_arena(waves)`, `bow_spot`,
`poster(id)`, `decor(kind)`, `tutorial_zone(key)`. Метаданные уровня — `id/name/backgroundId/
cameraSize/nextLevel/musicId/hub` в `fieldInstances`.

Валидатор: **0 ошибок, 0 предупреждений** — схема LDtk, проходимость BFS по реальным числам прыжка,
достижимость боссов/дверей/чекпоинтов, отсутствие висящих сущностей, уникальность силуэтов.
Отчёты: `Tools/staging/ldtk/reports/validation.md`, `map_catalog.json`; превью —
`Tools/staging/ldtk/preview/contact_sheet.png`.

## Импорт в Unity

**Путь A (быстрый, рантайм не меняется):**
1. `.ldtk` → `Assets/Game/LevelSources/`.
2. C# из `Tools/staging/ldtk/cs/src/` (`LDtkJson`, `LdtkModel`, `LdtkAsciiAdapter`) и
   `cs/EditorBridge/LdtkEditorImporter.cs` → `Assets/Game/Editor/`.
3. Меню **Tools → Puppeteers → Import LDtk Levels (ASCII)** или batch
   `-executeMethod Puppeteers.EditorTools.LdtkEditorImporter.ImportAll`.
4. `Tools/bake_levels.ps1` → `verify_unity` / `verify_play` / `verify_shots`.

**Путь B (полный runtime-импорт сущностей):** гейты дверей, афиши и волны читаются из карты;
патчи `LevelCatalog/LevelBuilder/Door/TrialArena` — эскизы в
`Tools/staging/ldtk/docs/03_UNITY_INTEGRATION.md`. Путь A даёт карты как источник правды уже
сейчас, путь B убирает дублирование ASCII-легенды.

Импортёр C# без внешних пакетов (System + UnityEditor) даёт **побайтово равный** Python-экспорту
ASCII; тесты загрузчика: `dotnet run --project Tools/staging/ldtk/cs/LDtkLoaderTests -- Tools/staging/ldtk`
(PASS, 3147 проверок).

## Команды

```powershell
$py = "C:\Users\xee\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py Tools\staging\ldtk\tools\gen_ldtk_levels.py   # .ldtk + ASCII-экспорт + каталог
& $py Tools\staging\ldtk\tools\validate_ldtk.py     # схема + геймдизайн + уникальность
& $py Tools\staging\ldtk\tools\render_previews.py   # preview/*.png
```

## Риски и следующий шаг

- `.ldtk` ещё не открывался в реальном редакторе LDtk: JSON валиден по официальной схеме,
  но round-trip в редакторе — первый шаг приёмки.
- Текущий ASCII-экспорт уже содержит декор (`C N T o p r w z`) и обязательных NPC (`N/T` в Фойе,
  `K/R/B`, `W`); смоук-маршрут может опираться на старые координаты — после импорта карт нужно
  прогнать `verify_play` и поправить телепорты смоука/шотов.
- Следующая итерация: скопировать карты и импортёр в `Assets/`, сгенерировать ASCII, запечь
  prefab'ы, поймать регрессии смоука, затем перевести сущности на путь B.

## Статус интеграции (выполнено)

- Карты лежат в `Assets/Game/LevelSources/*.ldtk`; импортёр — `Assets/Game/Editor/LDtkImport/`
  (меню **Tools/Puppeteers/Import LDtk Levels (ASCII)** или batch
  `-executeMethod Puppeteers.EditorTools.LdtkEditorImporter.ImportAll`).
- Импорт выполнен: `Assets/Game/Resources/Levels/{tutorial,foyer,opera,circus,trial}.txt`
  перегенерированы из LDtk (с декором и NPC), статика перезапечена в
  `Assets/Game/Resources/Levels/baked/*.prefab`.
- Проверки: `verify_play` — **PASS 80.4 с** (новые раскладки, tutorial 108×20, foyer 7 врагов,
  весь маршрут трёх боссов и испытание); `verify_shots` — 21 кадр на новых картах.
- Скриншоты новых раскладок: `Presentation/shots/v0.14_ldtk_*.png`.
- Дальше: путь B — читать гейты дверей/волны/афиши прямо из LDtk-сущностей, чтобы не дублировать
  их в ASCII; и прогон `bake_levels.ps1` в общем пайплайне уже включён в `verify_play/shots`.

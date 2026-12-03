# LDtk staging: карты локаций Puppeteers of the Abyss (Акт I + срез Акта II)

Рабочая папка левел-дизайнера/техлида уровней. **Всё содержимое находится только в
`Tools/staging/ldtk/`; `Assets/` и игровой код не изменялись.** Это staging-артефакты,
готовые к интеграции главным агентом.

Дата работы: 2026-12-02 · Unity 6000.3 LTS, URP 2D · целевой редактор уровней: **LDtk 1.5.3** (stable)

> **Акт II (2026-12-03):** добавлен вертикальный срез `workshop` — заброшенная кукольная
> мастерская (150×22, босс `boss.puppeteer`, яма с нитями, прессы, помост Мастера, клетка с
> «заказом», финальный лифт). Файлы: [`levels/workshop.ldtk`](levels/workshop.ldtk),
> [`tools/export_ascii/workshop.txt`](tools/export_ascii/workshop.txt),
> превью [`preview/workshop.png`](preview/workshop.png). Фокусный отчёт с проверками и
> списком рисков: [`reports/workshop_validation.md`](reports/workshop_validation.md).

---

## Что сделано

| Артефакт | Где | Статус |
|---|---|---|
| 6 карт-проектов LDtk (`tutorial`, `foyer`, `opera`, `circus`, `trial`, `workshop`) | [`levels/*.ldtk`](levels) | JSON валиден по официальной схеме LDtk 1.5.3 |
| Мировой проект тех же 6 уровней (`Free` layout) | [`levels/puppeteers_of_the_abyss.ldtk`](levels/puppeteers_of_the_abyss.ldtk) | 6 уровней, worldX/Y |
| ASCII-экспорт для текущего пайплайна (с декором и NPC) | [`tools/export_ascii/*.txt`](tools/export_ascii) | парсится `LevelCatalog`; все символы в легенде `LevelBuilder` |
| C#-прототип загрузчика `.ldtk` + Unity-мост | [`cs/src/`](cs/src), [`cs/GameBridge/`](cs/GameBridge), [`cs/EditorBridge/`](cs/EditorBridge) | собрано и прогнано: **4048 проверок PASS** (6 уровней) |
| Editor-импортёр `.ldtk → ASCII` для Unity | [`cs/EditorBridge/LdtkEditorImporter.cs`](cs/EditorBridge/LdtkEditorImporter.cs) | вывод побайтово равен Python-экспорту (проверено тестом) |
| Валидатор (схема + геймдизайн + уникальность) | [`tools/validate_ldtk.py`](tools/validate_ldtk.py) | **PASS, 0 ошибок, 0 предупреждений** |
| Генератор-исходник карт | [`tools/gen_ldtk_levels.py`](tools/gen_ldtk_levels.py) | bootstrap-инструмент, один прогон |
| Превью карт | [`preview/*.png`](preview) | 6 локаций + контактный лист |
| Тайлсет-атлас для редактора | [`art/puppeteers_tiles.png`](art/puppeteers_tiles.png) | 3 тайла из `env/wall`, `env/plank`, `env/spikes` |
| Официальная JSON-схема LDtk 1.5.3 + образцы | [`ref/`](ref) | скачана с ldtk.io; образцы — референс формата |

## Быстрый старт проверок

```powershell
$py = "C:\Users\xee\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"

& $py Tools\staging\ldtk\tools\validate_ldtk.py        # JSON schema + геймдизайн + уникальность
& $py Tools\staging\ldtk\tools\render_previews.py      # preview/*.png
dotnet run --project Tools\staging\ldtk\cs\LDtkLoaderTests -- Tools\staging\ldtk
```

**Импорт в Unity (кратко):** положить `.ldtk` в `Assets/Game/LevelSources/`, скопировать 4 C#-файла
из `cs/src/` + `cs/EditorBridge/LdtkEditorImporter.cs` в `Assets/Game/Editor/`, вызвать
**Tools → Puppeteers → Import LDtk Levels (ASCII)** (или
`-executeMethod Puppeteers.EditorTools.LdtkEditorImporter.ImportAll`), затем
`Tools/bake_levels.ps1`. Это перегенерирует `Resources/Levels/*.txt` (с декором и `N/T`)
и бейкинг Tilemap+Prefab — рантайм-код менять не нужно. Полный путь (гейты дверей, волны,
афиши) — в [`docs/03_UNITY_INTEGRATION.md`](docs/03_UNITY_INTEGRATION.md).

(Валидатор и генератор — только stdlib Python; для превью/атласа нужен Pillow — он есть
во встроенном Python DSH. `dotnet run` использует установленный .NET SDK.)

## Главные документы

1. [Исследование инструментов и выбор](docs/01_TOOLING_RESEARCH.md) — LDtk vs Tiled vs Unity Tilemap,
   импортёры, лицензии, ссылки, обоснование выбора.
2. [Карты: схема, сущности, описание каждой локации](docs/02_MAPS.md) — IntGrid, entity-схема, ритм,
   уникальность, ASCII fallback.
3. [План интеграции в Unity](docs/03_UNITY_INTEGRATION.md) — три пути (drop-in ASCII, свой загрузчик,
   LDtkToUnity), патчи `LevelCatalog` / `LevelBuilder` / `Door` / `TrialArena`, порядок работ.
4. [Проверки и воспроизводимость](docs/04_VERIFICATION.md) — что и как проверено, что осталось
   прогнать в Unity (`verify_unity` / `verify_play` / `verify_shots`).
5. [Риски и ограничения](docs/05_RISKS.md).
6. [Источники](ref/SOURCES.md) — все URL с датой обращения.
7. [Акт II · workshop: отчёт валидации](reports/workshop_validation.md) — схема секций, состав, BFS,
   силуэт/уникальность, импорт, риски (0 ошибок).

## TL;DR решения

- **LDtk 1.5.3** как редактор карт: IntGrid-коллизии 1:1 с текущей моделью `#/=/^`, типизированные
  entity-поля, бесплатно/MIT, официальная JSON-схема, живой community-импортёр **LDtkToUnity** (MIT).
- **Tiled 1.12.2** — сильная альтернатива (TMX, terrains/Wang, SuperTiled2Unity MIT), но IntGrid и
  typed entities в LDtk ложатся на наш геймплей точнее, а карта остаётся человекочитаемым JSON с
  версионируемой схемой.
- **Unity Tilemap остаётся рантайм-представлением**: карта авторится в LDtk, а запекание статики
  в `Tilemap + Prefab` делает существующий `LevelSceneBaker` — ему безразлично, откуда пришла
  ASCII-геометрия (из `.txt` или из IntGrid через адаптер).
- Итог: **гибрид «LDtk (authoring) → IntGrid/entities → существующий Unity Tilemap-бейкинг»**.
  Это минимальная правка кода и максимум выигрыша в скорости итераций.
- **Декор и обязательные NPC — в данных карты:** `T`+`N` только в foyer (торговец за стойкой),
  `w/z/C/p/o/r` по всем локациям, `K` только foyer, `R` только opera, `B` только circus,
  `W` только trial; ASCII-экспорт содержит весь этот декор (проверяется валидатором и C#-тестами).
  В Акт II `workshop` стол `T` работает как верстак (правило расширено: Desk разрешён в foyer и
  workshop), `N` не ставится (Кристиан остаётся в фойе), `boss.puppeteer` в legacy-ASCII идёт
  символом `K` — до появления отдельного символа Кукловода в `LevelBuilder` (см. риски отчёта).

## Что НЕ трогалось

- `Assets/`, `.cs`-код игры, `ProjectSettings/`, сцены — без изменений.
- Unity не запускался (интеграция не применена; см. план в `docs/03…`).
- LDtk-редактор не запускался и не установлен: JSON соответствует официальной схеме 1.5.3, но
  round-trip в редакторе — первый шаг приёмки (см. риски).

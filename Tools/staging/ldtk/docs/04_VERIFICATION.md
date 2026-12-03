# Проверки и воспроизводимость

Всё, что ниже, прогнано **в staging** и не требует запуска Unity. Unity-проверки
(`verify_unity` / `verify_play` / `verify_shots`) не запускались, потому что в `Assets/`
не вносилось изменений, а интеграция описана, но не применена (см. `03_UNITY_INTEGRATION.md`).

## 1. Окружение

| Компонент | Значение |
|---|---|
| ОС / оболочка | Windows, PowerShell; репозиторий `E:\PUPPETEERS OF THE ABYSS` |
| Unity проекта | 6000.3.26f1 LTS (URP 2D), по `ProjectSettings/ProjectVersion.txt` |
| Python для валидатора/генератора | 3.12 (stdlib; Pillow нужен только для атласа/превью — есть во встроенном Python DSH) |
| .NET для тестов загрузчика | SDK 10.0.401, target `net10.0`, исходники совместимы с C# 9 (Unity) |
| LDtk | формат 1.5.3 (stable на 2026-12-02); редактор не устанавливался |

## 2. Что прогнано

| Проверка | Команда | Результат |
|---|---|---|
| JSON-схема LDtk 1.5.3 + геймдизайн + уникальность | `python tools/validate_ldtk.py` | **PASS**, 0 ошибок, 0 предупреждений |
| Self-test валидатора схемы | внутри `validate_ldtk.py` | официальный пример LDtk принимается; удаление `jsonVersion` — ловится |
| C#-загрузчик `.ldtk` + адаптер + мост LevelDef | `dotnet run --project cs/LDtkLoaderTests -- .` | **PASS**, **4048 проверок** |
| Editor-импортёр `.ldtk → ASCII` | те же тесты | вывод **побайтово совпадает** с Python-экспортом для 6 локаций |
| Кросс-проверка ASCII ↔ IntGrid | те же тесты | каждая строка ASCII совпадает с геометрией/сущностями LDtk |
| Превью | `python tools/render_previews.py` | `preview/*.png`, `preview/contact_sheet.png` |
| Отчёты | `reports/validation.md`, `reports/validation.json`, `reports/workshop_validation.md`, `reports/loader_test.log` | сохранены |

### Команды воспроизведения

```powershell
$py = "C:\Users\xee\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$root = "E:\PUPPETEERS OF THE ABYSS\Tools\staging\ldtk"

& $py "$root\tools\validate_ldtk.py"        # -> reports/validation.{md,json}
& $py "$root\tools\render_previews.py"      # -> preview/*.png
dotnet run --project "$root\cs\LDtkLoaderTests" -- $root   # -> PASS (4048 checks)
```

(Если хочется перегенерировать карты из bootstrap-генератора: `& $py tools\gen_ldtk_levels.py`.
Внимание: это перезапишет `.ldtk` и ASCII-экспорт — после начала ручного редактирования
в LDtk генератор запускать не нужно.)

## 3. Что проверяет валидатор

### 3.1 JSON + официальная схема

- каждый `levels/*.ldtk` и `levels/puppeteers_of_the_abyss.ldtk` валидируется рекурсивным
  JSON-Schema-валидатором по официальной схеме `ref/JSON_SCHEMA_1.5.3.json`
  (`$ref`, `type`, `enum`, `required`, `additionalProperties`, `properties`, `items`, `oneOf`,
  `minimum/maximum`);
- self-test: официальный тестовый проект LDtk проходит, а испорченный (без `jsonVersion`) — нет;
- мир: ровно 6 уровней с id `tutorial/foyer/opera/circus/trial/workshop`
  (`workshop` — вертикальный срез Акта II, добавлен 2026-12-03; см. `reports/workshop_validation.md`).

### 3.2 Геймдизайн

- размеры: `pxWid/pxHei == cells*16`, `intGridCsv` нужной длины;
- метаданные: `id`, `name` (ключ `level.*`), `backgroundId` (`painted_*`), `cameraSize` 5..12,
  `nextLevel`, `musicId`;
- сущности: в границах, не пересекают рельеф, у них есть опора под ногами (кроме легально
  висящих `trap`, `decor(Chandelier/Rope)`), есть запас по высоте (без пересечения со стенами);
- обязательный состав: 1 `player_spawn`, ≥1 дверь, ≥1 чекпоинт, ≥1 враг, правильный босс
  на локацию (foyer `boss.usher`, opera `boss.richter`, circus `boss.bonnie`,
  workshop `boss.puppeteer`; в tutorial/trial босса нет); у `workshop` дополнительно:
  ровно 3 чекпоинта, 8–11 врагов, ≥20 объектов декора, дверь `next ∈ {end2, foyer}`,
  `playbill.workshop` и `poster(workshop)`;
- NG-инварианты лида: `N` только foyer (ровно один, рядом с `T`), `T` (Desk) — foyer и workshop
  (в мастерской стол работает как верстак), `K` только foyer, `R` только opera, `B` только circus,
  `W`/волны — только trial, дверь в дальней части уровня;
- шипы: только на твёрдом полу, суммарно ≤ 20 клеток (souls-like «по минимуму»);
- достижимость: BFS по сетке с реальными числами (`jumpSpeed=15.2`, `gravity=46` → высота 2.51
  юнита, консервативный вылет 4 клетки) от `player_spawn` до каждой двери, каждого чекпоинта,
  босса, программки, гейта испытания, поклона, арены;
- уникальность: попарное сходство силуэтов шести карт (порог копирования 0.985) и сходство с
  pre-LDtk ASCII-раскладками из `ref/old_ascii` (порог 0.98). Эталон заморожен из коммита до
  LDtk-интеграции: живая папка `Assets/Game/Resources/Levels` после интеграции содержит уже
  новые LDtk-карты, и сравнение с ней было бы тавтологией (см. `ref/old_ascii/README.md`).
  Фактические значения: карты Акта I — 0.79–0.87, workshop — 0.72–0.82: раскладки новые, не копии.

### 3.3 ASCII-совместимость (требование лида)

- экспорт `tools/export_ascii/*.txt` парсится форматом `LevelCatalog` (шапка `key: value`,
  `---`, строки карты) — в C#-тестах строки сравниваются с геометрией LDtk;
- **все символы экспорта входят в легенду текущего `LevelBuilder`**, включая `D` (дверь);
  предупреждения про `D` больше нет — в `reports/validation.md` явно записано:
  «OK: все символы ASCII-экспорта входят в легенду текущего LevelBuilder (включая D)»;
- декор и NPC присутствуют в экспорте: `T`+`N` (foyer), `w`, `z`, `C`, `p`, `o`, `r`, а также
  `V`, `S`, `G`, `Q`, `Y`, `X`, `W`, `m`, `K/R/B`, `a/b/d/g`, `L`, `P`, `1..9`;
- `N` только в foyer, `T` только в foyer рядом с `N`, `K` только foyer, `R` только opera,
  `B` только circus, `W` только trial — проверяется по данным LDtk;
- намеренно не экспортируются: `poster` (афиши ставит `PosterWall`), шаблоны волн `wave>0`,
  вторая дверь хаба `next=circus` (старый `LevelBuilder` умеет только одну дверь).

## 4. C#-прототип: что проверено

`cs/LDtkLoaderTests` (4048 проверок):

- парсинг всех 6 `.ldtk` + мирового проекта; `jsonVersion=1.5.3`; размеры IntGrid;
- `LdtkAsciiAdapter` строит ASCII, **побайтово равную** Python-экспорту (6/6);
- `LdtkLevelDefBridge` заполняет `LevelDef` (стаб с реальными полями) — контракт с игрой сохранён;
- у каждой сущности пустая клетка + опора (кроме trap/воздушного декора), координаты ног
  совпадают с `CellFloor`;
- состав: 1 спавн, чекпоинты/двери/враги, правильные боссы (включая `boss.puppeteer` в workshop),
  `N` только foyer, `T` — foyer/workshop, `W` только trial;
- все символы ASCII входят в легенду `LevelBuilder`;
- `LdtkEditorImporter.ImportAll(source, output)` генерирует ASCII, идентичный Python-экспорту;
- world-проект: 6 уровней, `FindLevel` работает; битый JSON падает с `FormatException`.

## 5. Что ОСТАЛОСЬ прогнать в Unity (план приёмки)

Предпосылки: применён путь A (см. `03_UNITY_INTEGRATION.md`): `.ldtk` → `Assets/Game/LevelSources/`,
4 файла → `Assets/Game/Editor/`, импорт, бейкинг.

| Шаг | Команда | Ожидаемый результат |
|---|---|---|
| Компиляция | `powershell -ExecutionPolicy Bypass -File Tools\verify_unity.ps1` | 0 ошибок компиляции; URP 2D/Input System ок |
| Импорт карт | меню **Tools/Puppeteers/Import LDtk Levels (ASCII)** или `-executeMethod Puppeteers.EditorTools.LdtkEditorImporter.ImportAll` | 6 `.txt` перезаписаны, лог без ошибок |
| Бейкинг | `powershell -ExecutionPolicy Bypass -File Tools\bake_levels.ps1` | 6 prefab-ов в `Resources/Levels/baked` (для workshop сначала добавить `workshop` в `LevelSceneBaker.LevelIds`) |
| Play mode | `powershell -ExecutionPolicy Bypass -File Tools\verify_play.ps1` | уровни грузятся; игрок на полу; босс на сцене; двери/чекпоинты на полу; хаб: `N` за стойкой `T` |
| Скриншоты | `powershell -ExecutionPolicy Bypass -File Tools\verify_shots.ps1` | новые скриншоты; визуально: декор/софиты/боссы на местах |
| Геймплей | вручную/смоук | путь до босса, дверь в конце, возврат в хаб после босса, испытание по моноклю |

Критерии приёмки:

- [ ] все 6 локаций (5 Акта I + `workshop`) проходятся от спавна до выходной двери без застреваний;
- [ ] босс достижим и арена читаема; чекпоинт перед боссом;
- [ ] декор не «висит в пустоте» и не перекрывает бой (кроме легальных люстр/канатов);
- [ ] в foyer есть `N` за стойкой `T` (после победы над Кристианом), финальная `X` — после всех боссов;
- [ ] в испытании 3 волны соответствуют карте (путь B) или штатному `TrialArena` (путь A);
- [ ] `validate_ldtk.py` и C#-тесты остаются зелёными после любых правок карт;
- [ ] после сохранения карты в LDtk повторный импорт + бейкинг даёт обновлённый уровень.

## 6. Не запускалось и почему

| Не запускалось | Причина |
|---|---|
| Unity в любом режиме (`verify_*`, bake) | по условию задачи `Assets/` не изменяем, интеграция не применена; запуск бейкера перезаписал бы ресурсы |
| Редактор LDtk (открытие/сохранение) | не установлен в окружении; JSON валидирован по официальной схеме, round-trip — первый шаг приёмки (риск R1) |
| LDtkToUnity (OpenUPM) | альтернативный путь, не требуется для выбранного решения; не устанавливался |
| Скриншоты из Unity | следствие: Unity не запускался; вместо них staging-превью карт |

## 7. Артефакты отчётов

- `reports/validation.md` — человекочитаемый отчёт (включая ASCII-легенду и статус);
- `reports/validation.json` — машинный отчёт (ошибки/предупреждения, статистика, similarity);
- `reports/workshop_validation.md` — фокусный отчёт Акта II `workshop` (секции, состав, BFS-маршруты,
  уникальность силуэта, импорт, риски);
- `reports/validation_run.log` — вывод последнего запуска валидатора;
- `reports/loader_test.log` — вывод C#-тестов;
- `reports/map_catalog.json` — каталог карт (размеры, счётчики, ASCII-экспорт, ldtk-only сущности);
- `preview/contact_sheet.png` — контактный лист шести карт.

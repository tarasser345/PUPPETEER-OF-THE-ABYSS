# Tools/staging/act3 — Акт III «Ледовый дворец» и финал

Staging-папка агента «Акт III + финал». Здесь лежит всё, что нужно для ревью и валидации
без запуска Unity. Готовый код уже лежит в `Assets/Game/Scripts` (см. `docs/23_ACT3_FINALE.md`).

| Файл | Что это |
|---|---|
| `gen_act3_levels.py` | Детерминированный генератор `ice`/`corridor`/`cabinet` + BFS-валидация; пишет уровни в `Assets/Game/Resources/Levels/`, копии в `levels/`, отчёт `validation.md`, манифест `levels_manifest.json` |
| `validate_texts.py` | Валидатор `localization_patch.md`: 62 ключа RU/EN, паритет, коллизии с `LocalizationTable.cs` и другими патчами, ссылки из кода; пишет `texts_validation_report.json` |
| `compile_check.ps1` | Быстрая компиляция runtime+editor сборок через dotnet/csc (без Unity): glob-версии сгенерированных csproj, чтобы новые файлы параллельных агентов не мешали |
| `localization_patch.md` | Все новые ключи `ключ | RU | EN` + готовые C#-блоки (в `LocalizationTable.cs` не влито) |
| `validation.md` | Отчёт BFS/композиции/легенды по трём уровням |
| `smoke_scenario.md` | Готовый фрагмент `RuntimeSmokeTest` для фаз 20–25 (Акт III + финал) для корневого агента |
| `levels/` | Копии ASCII-уровней для ревью (источник правды — `Assets/Game/Resources/Levels/`) |

## Команды

```powershell
$py = "C:\Users\xee\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"   # любой python 3.10+
& $py Tools\staging\act3\gen_act3_levels.py            # перегенерировать уровни + validation.md
& $py Tools\staging\act3\gen_act3_levels.py --check    # только проверить уже лежащие уровни
& $py Tools\staging\act3\validate_texts.py             # проверить патч локализации
powershell -ExecutionPolicy Bypass -File Tools\staging\act3\compile_check.ps1
```

## Что осталось корневому агенту

1. Влить `localization_patch.md` в `LocalizationTable.cs` (`python Tools/merge_localization_patches.py --apply`).
2. Открыть Unity (создаст `.meta` для новых `.txt`, если их ещё нет) и запечь префабы:
   `Tools/bake_levels.ps1` (в `LevelSceneBaker.LevelIds` уже добавлены `ice/corridor/cabinet`).
3. Обновить `RuntimeSmokeTest`/`ShotRunner` под новый флоу (Акт II теперь ведёт в `ice`,
   а не сбрасывает демо): API и ожидаемые флаги — в `docs/23_ACT3_FINALE.md` §8.
4. Прогнать `verify_unity` / `verify_play` / `verify_shots`.

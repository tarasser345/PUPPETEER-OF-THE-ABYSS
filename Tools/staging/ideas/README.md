# Идеи, раунды 2–3 — «Архив зала» и достижения (staging)

Здесь лежат артефакты идеи-агента, которые корневой агент вливает в игру.

## Файлы

| Файл | Что это |
|---|---|
| `Assets/Game/Scripts/UI/BestiaryPanel.cs` | Экран «Архив зала»: вкладки «Враги» / «Боссы» / «Забег» / «Награды», прокрутка, карточки, статусы, мышь + клавиатура, хоткей `B`. |
| `Assets/Game/Scripts/UI/Achievements.cs` | Достижения «Аплодисменты»: реестр 15 наград, PlayerPrefs-персистентность, watcher, очередь тостов в правом верхнем углу (uGUI/TMP), API для смоука. |
| `Assets/Game/Scripts/UI/RunStats.cs` | Статистика забега (время, падения по локациям, счётчики) + безопасный доступ к флагам Акта III через рефлексию. |
| `Assets/Game/Scripts/UI/KrisMenu.cs` | Пункт «Архив зала» в меню Кристиана, строка прогресса архива в «Книге зала», флаг `BookRead` (для истинной концовки Акта III). |
| `Tools/staging/ideas/localization_patch.md` | Все новые ключи RU/EN (176 строк: 141 архив/бестиарий + 35 достижения/вкладка/тост). `LocalizationTable.cs` не редактировался. |
| `Tools/staging/ideas/check_bestiary_keys.py` | Проверка, что все ключи из кода есть в патче/таблице (fallback для Акта III учтён). |
| `Tools/staging/ideas/verify_compile.ps1` | Статическая компиляция `Assembly-CSharp` через dotnet без запуска Unity (добавляет новые .cs агентов в Unity-csproj, собирает, удаляет временный проект). |
| `docs/24_IDEAS_ROUND2.md` | 12 идей следующего слоя с оценками пользы/сложности/риска и планом; статус реализованного. |

## Порядок интеграции

```powershell
# 1. Влить патчи локализации всех агентов (act3, map, ideas) в таблицу.
#    Раунд 3 добавляет 35 новых ключей достижений — merge безопасен повторно.
python Tools/merge_localization_patches.py --apply
python Tools/check_localization.py

# 2. Проверить, что ключи архива и достижений на месте.
python Tools/staging/ideas/check_bestiary_keys.py

# 2б. Статическая компиляция без Unity (параллельно-безопасно; ловит ошибки до verify_unity).
powershell -NoProfile -ExecutionPolicy Bypass -File Tools/staging/ideas/verify_compile.ps1

# 3. Полная проверка (Unity запускается только корневым агентом, не параллельно).
powershell -ExecutionPolicy Bypass -File Tools\verify_unity.ps1
powershell -ExecutionPolicy Bypass -File Tools\verify_play.ps1
powershell -ExecutionPolicy Bypass -File Tools\verify_shots.ps1
```

## Хуки, которые стоит добавить корню (2–5 строк)

1. **Счётчик убийств на запись архива** — в `PuppetEnemy` при смерти:
   `BestiaryPanel.NotifyEnemyKilled(Kind);`
   Без хука архив показывает статусы «встречался/побеждён» и попытки боссов (по падениям), но не kills.
2. **Смоук-проверки** архива и достижений (примеры в `docs/24_IDEAS_ROUND2.md`, раздел 4).
   API: `BestiaryPanel.Instance.OpenForTest()`, `SetTabForTest`, `SelectForTest`, `CurrentTab`,
   `SelectedEntryId`, `EntryCount`, `ShowAchievementsForTest`, `RewardCount`,
   `Achievements.Total/UnlockedCount/IsUnlocked/GrantForTest/ShowToastForTest/ResetForTest`,
   `RunStats.ResetClockForTest`.
3. **Скриншоты**: `24_archive.png` (`OpenForTest(Tab.Bosses)`), `25_rewards.png`
   (`ShowAchievementsForTest()`), `26_ach_toast.png` (`Achievements.ShowToastForTest("first_fall")`
   + подождать 1–2 кадра).
4. **Опционально**: в `PauseMenu.Update` учесть `BestiaryPanel.IsOpen` в `canToggle`, чтобы Esc из
   архива не открывал паузу.
   `PauseMenu.cs` — зона map-agent, поэтому оставлено на корень.

## Достижения и PlayerPrefs

- Ключи: `potb.ach.v1.<id>` (`Achievements.PrefPrefix`), статус переживает забег и перезапуск.
- В batchmode PlayerPrefs общие между прогонами: смоук должен начинать с
  `Achievements.ResetForTest()` (иначе старые награды останутся открытыми).
- Watcher делает тихую синхронизацию уже выполненных условий при старте забега — без шквала
  тостов; тосты появляются только на новых событиях.
- Проверка условий — раз в 0.6 с, вне кат-сцен/смерти/меню; тост не перехватывает ввод.
  Для детерминированных скриншотов можно выключить авто-проверку: `Achievements.AutoEvaluate = false`
  (ручные тосты через `ShowToastForTest` продолжают работать).

## Флаги Акта III

`RunStats.Flag("BlackDefeated")`, `Flag("DirectorDefeated")`, `Flag("Act3Started")`,
`Flag("FinaleSeen")`, `Flag("TrueEnding")` читаются рефлексией: панель и достижения компилируются
и до, и после слияния act3. Имена совпадают с уже появившимися в `GameSession` полями act3-agent.

## Ограничения

- Никаких PNG/новых ассетов: весь UI процедурный (uGUI + TMP). Для иконок/печатей
  используются символы и рамки, как в существующих панелях.
- Сейвы не менялись: новые поля не добавлялись, время/счётчики живут в памяти забега,
  достижения — в PlayerPrefs.
- `LocalizationTable.cs`, `GameSession.cs`, `SaveManager.cs` и боевой код не редактировались.

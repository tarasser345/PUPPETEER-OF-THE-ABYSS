# 23. АКТ III «ЛЕДОВЫЙ ДВОРЕЦ» И ФИНАЛ

Создано агентом сегмента «Акт III + финал». Демо-цикл теперь полный:
**Акт I → Акт II → Акт III → финал → сброс и возврат в демо**, без обрыва после карточки Акта II.
Никаких новых PNG/аудио нет: всё собрано из существующих ассетов, тинтов, света и UI.

## 1. Маршрут

```
tutorial → foyer → opera → circus → trial* → end (карточка «Антракт»)
        → workshop (boss.puppeteer) → end2 (карточка «Занавес»)
        → ice (boss.black → Очки) → corridor → cabinet (boss.director) → финал → tutorial
```

`trial` — необязательная комната испытаний; её прохождение входит в условие истинной концовки.
Переходы Акта III — только дверями (`D`): `ice → corridor → cabinet`. В `cabinet` двери нет:
после победы над `boss.director` автоматически играет финальная сцена и забег сбрасывается.

## 2. Локации (ASCII, генерируются Python-скриптом)

| Локация | Размер | Секции | Состав |
|---|---|---|---|
| `ice` «Ледовый дворец» | 160×24 | A вход · B застывший мост · C галерея ветров · D тронный коридор · E зал Блэка | 3 чекпоинта `L`, 12 врагов (`a`/`b`/`g`), 9 шипов `^`, 43 клетки платформ `=`, программка `G`, босс `K` (boss.black), дверь `D next=corridor` |
| `corridor` «Коридор Возвращения» | 120×20 | A служебный коридор · B порванный мостик · C коридор афиш · D дверь режиссёра | 2 чекпоинта, 9 элитных врагов (`b`→Judge, `g`→Warden, `a`→Executioner), шипы, маятники `m`, программка `G`, дверь `D next=cabinet` |
| `cabinet` «Кабинет» | 60×20 | A приёмная · B кабинет режиссёра | 1 чекпоинт перед боссом, босс `K` (boss.director), 0 обычных врагов и 0 шипов, двери нет |

Файлы: `Assets/Game/Resources/Levels/{ice,corridor,cabinet}.txt`; копии для ревью —
`Tools/staging/act3/levels/`. Генератор детерминированный, с BFS-валидацией:
`Tools/staging/act3/gen_act3_levels.py` (пишет `validation.md` + `levels_manifest.json`).

**Модель прыжка** (`GameBalance.asset`): jumpSpeed 15.2, gravity 46 → высота 2.51 u (2 клетки),
runSpeed 6.6 → консервативный горизонтальный вылет 4 клетки. BFS проверяет шаг, прыжок вверх
до 2 клеток, спуск на первую опору, свободный коридор и запас высоты над головой. Итог:
`ice` 192/192 достижимых стоячих клеток, `corridor` 126/126, `cabinet` 58/58; BFS-маршруты до
всех чекпоинтов/боссов/дверей/программок есть (см. `validation.md`, шагов:
ice: L 1/20/34, босс 39, дверь 41, программка 36; corridor: L 1/17, дверь 29, программка 22;
cabinet: L 1, босс 9).

Шиповые полосы — по 3 клетки, перепрыгиваются с запасом (dx=4 при пределе 4). Подъёмы —
не более 2 клеток на прыжок (ступени/полки). Верхние полки — необязательный короткий маршрут.

## 3. Боссы

| Босс | Уровень | HP | Стиль | Внешность (переиспользование) | Оружие | Тема | Реликвия |
|---|---|---|---|---|---|---|---|
| `boss.black` «Мистер Блэк» | `ice` | 70 | 2 (агрессия, комбо, рывок) | костюм `boss_richter` (фрак) + голова `heads/head_usher` (цилиндр + круглое стекло) + холодный тинт (0.55, 0.64, 0.84) | `weapons/usher_keycane` | `boss_richter` | `RelicGlasses` (Очки) |
| `boss.director` «Кукловод · Истинная форма» | `cabinet` | 120 | 2 (финальная агрессия) | костюм `boss_puppeteer` + голова `heads/head_puppeteer` + золотой тинт (1.0, 0.88, 0.62) | `weapons/weapon_scissors` | `boss_puppeteer` | — |

Числа — в `GameBalance.EnsureDefaults()` (`BossBalance`), тинт для костюмных боссов
применяется в `BossPuppet.BuildVisuals` (`rig.SetTint`). Реплики:
`cutscene.black.*` и `cutscene.director.*` (`stage/player/line1/line2/victory1/victory2/
intermission/parry1/parry2/lowhp/player_death`), ключи — в патче локализации.
`BossHeadSprite`/`BossWeaponSprite`/`BossPrefix` в `BossPuppet`, `BossKey` в
`CutsceneDirector` и `HallVoice.BossPrefix` знают оба id.
Победа над Блэком ставит `BlackDefeated + RelicGlasses`, уровень не перезагружается —
игрок сам идёт в дверь `D` (дверь `corridor` заперта без Очков).
Победа над Истинной формой ставит `DirectorDefeated` и запускает финал.

## 4. Финал: карточки, концовки, флаги

`CutsceneDirector.PlayFinale(bool trueEnding)` — 3 карточки (та же end-card панель, что у
«Антракта»/«Занавеса»), поверх затемнения, музыка `theme_act2_finale`:

1. `end3.title` + `end3.body` + статистика `end3.stats` (+ строки `end3.line_bosses`,
   `end3.line_shadow` при выполнении условий).
2. Эпилог: обычный (`end3.epilogue.title/body`, появляется всегда) или истинный
   (`end3.true.title/body`).
3. Титры: `credits2.title` + `credits2.line1..line7` (+ тизер «Том II · Коридор Возвращения»).

Постер на карточках — существующий `posters/voice` («Голос из зала»), после финала
возвращается `posters/workshop` для следующего прохода демо.

**Условие истинной концовки** (`GameSession.IsTrueEndingEligible()`), проверяется ДО сброса:

- все боссы: `BossDefeated`, `RichterDefeated`, `BonnieDefeated`, `PuppeteerDefeated`,
  `BlackDefeated`;
- испытание: `TrialCleared`;
- Тень: `ShadowDefeated`;
- секреты: `Box13Found`, `OperaSecretFound`, `CircusSecretFound`;
- «Книга зала» прочитана: `BookRead` (новый флаг, ставится в `KrisMenu.OpenBook`);
- твист раскрыт: `PuppeteerRevealed`.

После титров: `FinaleSeen = true`, `SaveManager.Save()`, `GameSession.ResetRun()` (полный
сброс забега), восстановление `FinaleSeen/TrueEnding` в памяти сессии, загрузка `tutorial` и
фейд — корректный демо-цикл. Из финала есть отладочная точка входа `GameBootstrap.GoToLevel("end3")`
(играет финальную сцену напрямую, для смоука/шотов).

## 5. Сейвы

`SaveData` расширен аддитивно (версия 2, старые сейвы грузятся: отсутствующие поля = false):

| Поле | Смысл |
|---|---|
| `act3Started` | Акт III начат (загрузка `ice` после карточки Акта II) |
| `blackDefeated` | Мистер Блэк побеждён |
| `relicGlasses` | Очки получены (ключ к Коридору) |
| `directorDefeated` | Истинная форма Кукловода побеждена |
| `finaleSeen` | Финальная сцена просмотрена |
| `trueEnding` | Достигнута истинная концовка |
| `bookRead` | «Книга зала» прочитана хотя бы раз |

`GameSession.ResetRun()` сбрасывает все семь флагов. `SaveManager.SelfTest()` проверяет
их round-trip. Сейв после финала не содержит чекпоинта — при следующем запуске игра стартует
чистое демо с `tutorial`, файл перезапишется на первом софите.

## 6. Визуал и аудио без новых ассетов

| Слой | `ice` | `corridor` | `cabinet` |
|---|---|---|---|
| Painted-фон (`ParallaxBackdrop.PaintedKey`) | `env/painted_trial` (холодный зал) | `env/painted_backstage` | `env/painted_foyer` |
| Тинт фона | холодный (0.62, 0.80, 1.0) | тёплый сумрак (0.76, 0.64, 0.54) | золото (1.0, 0.80, 0.50) |
| Доп. слой глубины (`ParallaxBackdrop`) | синие арки-колоннада `env/backdrop` (α 0.20, высота 9) | портьера-юбка `env/curtain` (α 0.35) | портьера-юбка `env/curtain` (α 0.32) |
| Градиент/верхний свет | синий | тёплый | золотой |
| Глобальный 2D-свет (`LightingRig.ApplyLevelMood`) | 0.66/0.78/1.0 · 0.82 | 1.0/0.90/0.80 · 0.72 | 1.0/0.90/0.74 · 0.95 |
| Тайлы статики (`LevelBuilder.StaticTint`) | лёд (0.62, 0.80, 1.0) | сумрак (0.54, 0.47, 0.42) | золото (0.70, 0.56, 0.38) |
| Декор: тинты/свет (`LevelBuilder.DecorTint/DecorLightColor`) | синий лёд, холодные люстры | тёплая бронза | золото, свечи |

### LevelAmbience — «погода» Акта III (без новых PNG/аудио)

Новый [`LevelAmbience.cs`](../Assets/Game/Scripts/Level/LevelAmbience.cs), создаётся один раз из
`LevelBuilder.Build` под корнем уровня. Эффекты сделаны **camera-space спрайтами, а не Overlay-канвасом**:
`ShotRunner.Capture` рендерит камеру в RenderTexture, и Overlay-канвасы в такие кадры не попадают —
поэтому тинт/снег/виньетка видны и в игре, и на скриншотах.

- цветовой аддитивный тинт (`Art.Solid` + `Art.AdditiveMaterial`) и процедурная виньетка
  (генерируется кодом, файла нет): холод у дворца, тёплый сумрак у коридора, золото у кабинета;
- частицы из существующего `fx/glow`: снег/иней (ice, 108 точек, два слоя), пыль (corridor, 58),
  угли/искры (cabinet, 66) — двигаются и мерцают;
- мир-пространственные `Light2D` + glow-пятна (`fx/glow`) с медленным/свечным мерцанием;
- декор из существующих спрайтов: ледяные кристаллы и сталактиты (`env/spikes` в холодном тинте,
  PPU 64), замёрзшие/висящие куклы (`props/prop_puppet_hanging`), шестерни (`props/prop_gear`),
  канделябры (`env/chandelier`), красная дорожка и рампа (`env/curtain`/`env/plank`);
- арены боссов: у Блэка — ледяная арка, кристаллы у трона, холодная «рампа» и колонны;
  у Режиссёра — ковровая дорожка, канделябры, шестерни на стене, куклы над ареной;
- куклы/шестерни/канделябры плавно качаются/покачиваются (`sway`), источники света мерцают.

Афиши на стенах — существующие листы (`PosterWall`: `workshop`, `shadow`, `voice` в `ice`;
`workshop`, `voice` в `cabinet`). Декор уровней уплотнён в генераторе: **66** объектов в `ice`,
**48** в `corridor`, **31** в `cabinet` (было 28/23/16) — ASСII-легенда та же.

### Исправленный артефакт «белый прямоугольник с коричневой дверцей»

Это была **программка** (`Playbill`): лист рисовался белым `Art.Solid`, а стойка — коричневым
`Art.Solid`, причём из-за сортировки стойка (`Sorting.LevelBack+3`) рисовалась ПОВЕРХ листа
(`DecorBack+4`) — получался «белый лист с коричневой дверцей» (заметно на `25_black`, а также
на всех остальных программках). Теперь `Playbill` собирает лист из **существующей афиши** локации
(`posters/intermission` для дворца, `posters/voice` для коридора и т.п.) в тёмной рамке на
пюпитре; сортировка исправлена (лист поверх стойки). Fallback без афиши — осознанная
стилизованная программка (рамка + пергамент), а не белый прямоугольник.

Музыка — только существующие wav: `theme_opera` (ice), `theme_workshop` (corridor),
`theme_act2_finale` (cabinet), `boss_richter` (boss.black), `boss_puppeteer` (boss.director),
`theme_act2_finale` (финальные карточки). Новых аудиофайлов нет.

## 7. Локализация

Новые ключи (62) — **не** в `LocalizationTable.cs`, а в
`Tools/staging/act3/localization_patch.md` (таблица `ключ | RU | EN` + готовые C#-блоки).
Состав: `level.*` (4), `intro.*` (6), `boss.black/director(+title)` (4),
`cutscene.black.*` (11), `cutscene.director.*` (11), `playbill.ice/corridor.*` (4),
`end3.*` (9), `credits2.*` (8), `voice.enter_ice/corridor/cabinet` (3),
`popup.relic_glasses`, `hint.glasses_door` (2).

Вливание: `python Tools/merge_localization_patches.py` (dry-run) → `--apply`, затем
`python Tools/check_localization.py --strict`. Все значения — однострочные (переносы абзацев
добавляет код), поэтому авто-мердж не задваивает экранирование. Проверка:
`python Tools/staging/act3/validate_texts.py` (паритет RU/EN, коллизии, ссылки из кода).

## 8. Публичный API для смоук-теста / отладки

| API | Назначение |
|---|---|
| `GameBootstrap.GoToLevel("ice" / "corridor" / "cabinet")` | загрузка локации Акта III |
| `GameBootstrap.GoToLevel("end3")` | отладочный запуск финальной сцены без боя |
| `GameBootstrap.OnBlackDefeated()` | имитация победы над Блэком (реликвия/дверь/флаги) |
| `GameBootstrap.OnDirectorDefeated()` | имитация победы над Истинной формой (запуск финала) |
| `BossPuppet.Active.BossId` | `"boss.black"` на `ice`, `"boss.director"` на `cabinet` |
| `BossPuppet.TryTakeHit(HitInfo.Make(9999, …))` | убить босса для проверки флоу |
| `GameSession.{Act3Started,BlackDefeated,RelicGlasses,DirectorDefeated,FinaleSeen,TrueEnding,BookRead}` | флаги прогресса |
| `GameSession.IsTrueEndingEligible()` / `TrueEndingReport()` | условие/отчёт истинной концовки |
| `GameSession.AllBossesDefeated` / `SecretCount` | агрегаты для карточек/финала |
| `Door.CanInteract(player)` | проверка замка `corridor` (нужны Очки); дверь `cabinet` не заперта — её «замок» сам босс |
| `LevelBuilder.StaticTint(levelId, plank)` | общий тинт статики (fallback и bake) |

Рекомендуемый смоук-маршрут (после обновления `RuntimeSmokeTest`/`ShotRunner` корневым агентом):

```
End of Act II → wait → ctx.Level.Def.Id == "ice" && GameSession.Act3Started
→ BossPuppet.Active.BossId == "boss.black" → TryTakeHit(9999)
→ wait → GameSession.BlackDefeated && RelicGlasses
→ GoToLevel("corridor") → wait → Def.Id == "corridor"
→ GoToLevel("cabinet") → wait → BossPuppet.Active.BossId == "boss.director"
→ TryTakeHit(9999) → wait карточки/титры (≈20–25 c в batch, WaitEndKey имеет batch-таймаут)
→ ctx.Level.Def.Id == "tutorial" && GameSession.FinaleSeen && !GameSession.PuppeteerDefeated
```

## 9. Изменённые файлы (код)

| Файл | Что |
|---|---|
| `Core/GameSession.cs` | флаги Акта III/финала, ResetRun, `IsTrueEndingEligible`, `AllBossesDefeated`, `SecretCount`, `TrueEndingReport` |
| `Core/SaveManager.cs` | 7 аддитивных полей SaveData (v2), Capture/Apply, SelfTest |
| `Core/GameBootstrap.cs` | `Act2EndRoutine→ice`, `OnBlackDefeated`, `OnDirectorDefeated/FinaleEndRoutine`, `end3`, чекпоинт старта Акта III, `LightingRig.ApplyLevelMood` |
| `Core/CutsceneDirector.cs` | ключи реплик black/director, `PlayFinale` (3 карточки + титры), `FinaleCard`, диспетчеризация побед |
| `Enemies/BossPuppet.cs` | внешность/тинт/weapon/head/prefix новых боссов, флаги в `Die()` |
| `Data/GameBalance.cs` | `BossBalance` boss.black (70 HP) и boss.director (120 HP) |
| `Player/PuppetCostume.cs` | `ForBoss` black/director (переиспользование костюмов) |
| `Level/LevelBuilder.cs` | `case 'K'` по локациям, intro/LevelCleared/EnemyFor, `G` для ice/corridor, `StaticTint`/`DecorTint`/`DecorLightColor`, вызов `LevelAmbience` |
| `Level/LevelAmbience.cs` *(новый)* | camera-space тинт/виньетка/снег/пыль/угли, мир-свет, кристаллы, куклы, шестерни, арены боссов |
| `Level/Playbill.cs` | исправлен артефакт: лист программки из существующей афиши + рамка/пюпитр, корректная сортировка |
| `Level/Door.cs` | замки `corridor` (Очки), `cabinet`, `end2` (Кукловод) |
| `Level/ParallaxBackdrop.cs` | painted-фон (ice — `painted_trial`), холодный/тёплый/золотой тинт, доп. слой глубины |
| `Level/PosterWall.cs` | существующие афиши в `ice`/`cabinet` |
| `Core/LightingRig.cs` | `ApplyLevelMood` |
| `Audio/GameAudio.cs` | `ThemeForLevel`/`ThemeForBoss` на существующие wav |
| `Fx/HallVoice.cs` | prefix black/director, финальный босс не перебивается «голосом зала» |
| `UI/KrisMenu.cs` | `BookRead`, новые боссы в «Книге зала» |
| `Editor/LevelSceneBaker.cs` | `LevelIds += ice,corridor,cabinet`, тинт декора/статики из общих хелперов `LevelBuilder` |

Документация/инструменты: `Tools/staging/act3/` (генератор, валидаторы, патч локализации,
`compile_check.ps1`), этот файл. `Tools/bake_levels.ps1` менять не нужно — он вызывает
`LevelSceneBaker.BakeAll`.

## 10. Что осталось корневому агенту

1. **Локализация уже влита** (корневой агент): 62 ключа присутствуют в `LocalizationTable.cs`
   и совпадают с патчем — проверено `validate_texts.py` (merge-aware). При повторной правке
   патча: `python Tools/merge_localization_patches.py --apply` → `python Tools/check_localization.py --strict`.
2. **Unity**: импорт новых `.txt` (Unity создаст `ice/corridor/cabinet.txt.meta`),
   затем `Tools → Puppeteers → Bake Levels` (`Tools/bake_levels.ps1`) — появятся
   `Resources/Levels/baked/{ice,corridor,cabinet}.prefab` **с новыми тинтами декора**.
   До бейка уровни собираются ASCII-fallback'ом и уже играбельны; `LevelAmbience` от бейка
   не зависит (всегда runtime).
3. **Смоук/шоты**: `RuntimeSmokeTest` фаза 20 уже обновлена корнем и проходит
   (`verify_play` PASS 182.9 c — до визуальной полировки). После полировки нужен
   повторный `bake_levels` + `verify_shots`: кадры `24_ice/25_black/26_corridor/27_cabinet/28_director`
   должны стать заметно плотнее/холоднее, а белый артефакт программки — исчезнуть.
4. Финальный отчёт `verify_unity/verify_play/verify_shots` — после Unity-компиляции.

## 11. Проверено без Unity

- `python Tools/staging/act3/gen_act3_levels.py` → **PASS**, 104 проверки, 0 ошибок;
  BFS до всех чекпоинтов/боссов/дверей/программок, покрытие стоячих клеток 100%.
  `python Tools/staging/act3/gen_act3_levels.py --check` — повторная проверка уже лежащих файлов: PASS.
- `python Tools/staging/act3/validate_texts.py` → **PASS**, 16 проверок (62 ключа RU/EN,
  паритет, коллизии с `LocalizationTable` и другими патчами, ссылки из кода). Патч уже влит
  корнем: значения в `LocalizationTable.cs` совпадают с патчем (merge-aware проверка).
- `python Tools/merge_localization_patches.py` (dry-run, все патчи агентов) → 282 новых ключа,
  0 конфликтов; симуляция мерджа в `LocalizationTable.cs`: RU/EN 607/607, 0 дублей,
  сборка с мерджнутой таблицей — **0 ошибок**.
- `powershell Tools/staging/act3/compile_check.ps1` → **PASS** (0 ошибок; сборка
  `Assembly-CSharp` + `Assembly-CSharp-Editor` через dotnet/csc с Unity-ссылками, без запуска Unity;
  свежие файлы параллельных агентов подхватываются glob-версией csproj).
- `python Tools/check_levels.py` → 0 проблем по всем 10 уровням (включая три новых).
- Unity не запускался (параллельные агенты); компиляция/бейк/смоук — за корневым агентом.
  Смоук-раскадровка для Акта III — `Tools/staging/act3/smoke_scenario.md`.
- **Визуальная полировка** проверена статически: компиляция `LevelAmbience`/`Playbill`/`LevelBuilder`/
  `ParallaxBackdrop`/`LevelSceneBaker` — 0 ошибок; генератор уровней после уплотнения декора — PASS
  (BFS 100%, decor 66/48/31); артефакт программки устранён по коду и сортировке. Скриншоты
  переснимет корневой агент (`verify_shots`), т.к. Unity не запускался.

## 12. Риски

1. **Совместимость смоука**: старый `RuntimeSmokeTest` фазы 19–20 (ожидание `tutorial` после
   Кукловода) упадёт — это запланированное изменение флоу, требуется правка теста (корневой агент).
2. **Bake**: до прогона `bake_levels` новые локации строятся ASCII-путём; визуально это
   те же тайлы с тинтом, но без baked-prefab (медленнее старт). После бейка изменения ASCII
   требуют повторного бейка.
3. **Boss.director сложность**: 120 HP, style 2, маленькие окна (windup 0.42, cooldown 0.5) —
   в финале может оказаться жёстко; числа в `GameBalance.EnsureDefaults` правятся без Unity.
4. **Тинт костюмов**: `PuppetRig` красит авторские костюмы в белый; для black/director тинт
   выставлен явно (`rig.SetTint`), у остальных боссов поведение не менялось.
5. **Локализация**: значения патча однострочные из-за особенностей
   `merge_localization_patches.py::csharp_escape` (см. предупреждение в патче); если
   понадобятся абзацы — сначала поправить мерджер.
6. **BookRead** — новое условие истинной концовки: игрок обязан прочитать «Книгу зала» у
   Кристиана; для тестов `KrisMenu.OpenBookForTest()` ставит флаг.
7. **Camera-space ambience**: тинт/снег/виньетка — мировые спрайты с `sortingOrder` 31 000+
   на слое `CameraLayer`, который каждый `LateUpdate` следует за камерой. Это специально, чтобы
   попадать в `ShotRunner.Capture` (Overlay-канвасы в RenderTexture камеры не рендерятся).
   При смене пайплайна/камеры проверить сортировку; HUD/меню (канвасы 100+) не затрагиваются.
8. **Bake после полировки**: чтобы тинты декора из `LevelSceneBaker` попали в prefab'ы, нужен
   повторный `bake_levels.ps1`. До бейка новые локации работают ASCII-fallback'ом, и ambience
   (он всегда runtime) от бейка не зависит.
9. **Плотность декора**: 66/48/31 объектов — визуальные, без коллайдеров; двери/чекпоинты/босс
   и BFS не затронуты (генератор и валидатор это проверяют).

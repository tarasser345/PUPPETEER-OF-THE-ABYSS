# Phase 6 — «Сезон, который не закрылся»: новая серия афиш, переписанные диалоги и «Овация из темноты»

16.12.2026. Запрос: «полностью переделать афиши и диалоги, а также ещё что-то сделать». Концепт —
Gemini 4 Neon (сырой ответ: `Tools/art_redesign/phase6/GEMINI_CONCEPT_01.md`).
Реализация — lead + команда (арт афиш, EN-переводы, ревью).

## 1. Сквозная идея: «Сезон, который не закрылся»

- Серия из 10 афиш — хроника захвата театра. **Лицевая сторона** — официальная ложь администрации
  (реклама «идеального шоу»), **оторванный край/оборот** — заметки техников, Кристиана и пропавших
  зрителей. Вместе 10 листов складываются в расследование: как театр перестал выпускать публику.
- Визуальная деградация по ходу серии: ранние листы строгие и нарядные; дальше — правки красным
  карандашом Режиссёра, иглы, нитки-стёжки, цензурные полосы, ожоги и всё более рваные края.
- Один акцентный цвет на акт: сургучно-красный (Акт I), ржавое золото (Акт II), ледяная лазурь (Акт III).
- ID афиш сохранены (`kris` … `voice`) — `PosterWall`, `PosterReader` и все флаги работают без переделки.

## 2. Афиши: новые арт-листы и новые тексты

| id | сезон | заголовок |
|---|---|---|
| kris | 1893/94 | ОТКРЫТИЕ СЕЗОНА · МАЭСТРО КРИСТИАН |
| workshop | 1895/96 | МАСТЕРСКАЯ · БЕЗ ШВОВ И БОЛИ |
| richter | 1898/99 | ПАРТИТУРА ТИШИНЫ · РИХТЕР-ХРАНИТЕЛЬ |
| bonnie | 1901/02 | БЕССМЕРТНЫЙ БАЛАГАН · ОМЕРЗИТЕЛЬНЫЙ БОННИ |
| intermission | 1903/04 | АНТРАКТ ПРОДЛЁН · ПРОСИМ ОСТАВАТЬСЯ НА МЕСТАХ |
| box13 | 1904/05 | ЛОЖА №13 · ТОЛЬКО ДЛЯ ПОЧЁТНЫХ ГОСТЕЙ |
| soulless | 1905/06 | БЕЗДУШНЫЙ БАЛЕТ · ИДЕАЛЬНЫЙ АНСАМБЛЬ |
| shadow | 1905/06 | ТЕНЬ ЗА СОФИТАМИ · СВЕТ ВСЕГДА ПРАВ |
| voice | 1906/07 | ГОЛОС ИЗ ЗАЛА · МНЕНИЕ ЗРИТЕЛЯ |
| bow | 1906/07 | ПОСЛЕДНИЙ ПОКЛОН · ЗАНАВЕС НЕ ОПУСТИТСЯ |

- Арт: 12 PNG 768×1024 RGBA с прозрачными рваными краями — 10 новых листов + `kris_torn.png`,
  `bonnie_torn.png` (их берёт `PosterWall` для этих двух мест). Генератор —
  `Tools/art_redesign/phase6/make_phase6_posters.py`; старые PNG лежат в
  `Tools/art_redesign/phase6_backup/posters/` (gitignored).
- Серия построена заново: пергамент, двойная рамка, новая типографика, архивные камеи-гравюры
  (Кристиан, Рихтер, Бонни, Кукловод, Тень, Режиссёр), рисованные эмблемы (двери, кресло, куклы, рупор).
- Тексты: `poster.<id>.title` / `poster.<id>.lore` переписаны на RU и EN, сезоны сведены к 1893/94–1906/07.
  Шапка, «лицевая» строка, дисклеймер и «Из-под оторванного края» — в одном стиле на всех 10 листах.
  Лор читается в `LorePanel` (E у афиши).
- Новый заголовок и длинные lore-строки: `LorePanel` получил TMP autosize для title (24–38) и body (18–25),
  чтобы новые тексты и программки не вылезали за лист.

## 3. «Режиссёрские правки» (доп. фича № 1)

После события на афише появляется красный штамп **«СНЯТО С РЕПЕРТУАРА»** (`trophies/stamp_removed.png`,
512×180, 70 КБ; генератор `Tools/art_redesign/phase6/make_stamp_removed.py`), а `LorePanel` дописывает
скрытую строку на обороте (`poster.<id>.after`). Код: `PosterWall.PlaceStamps` (стена), `TraderKris.AddReceptionStamp`
(три афиши на ресепшне, включая `kris_torn` — он есть только там), `PosterReader.HasAfter`/`Interact`.

| афиша | условие | штамп | строка на обороте |
|---|---|---|---|
| kris | `GameSession.BossDefeated` | да (ресепшн) | да |
| richter | `GameSession.RichterDefeated` | да | да |
| bonnie | `GameSession.BonnieDefeated` | да | да |
| shadow | `GameSession.ShadowDefeated` | да | да |
| workshop | `GameSession.PuppeteerRevealed` | старый `stamp_director` | да |
| box13 | `GameSession.Box13Found` | старый `stamp_occupied` | да |
| voice | `GameSession.TrialCleared` | — | да |

Тексты семи `poster.<id>.after` — RU/EN; общий заголовок `poster.after.heading` («ОБОРОТ» / «REVERSE»).
Остальные афиши показывают базовый лор и после события не меняются.

## 4. Диалоги: полный пасс в тоне «театральный нуар + сухой юмор»

Переписаны **198 ключей** (RU и EN) — все сюжетные диалоги, кроме служебных/интерфейсных и `kris.sign`:

| группа | ключей | что изменено |
|---|---:|---|
| `cutscene.*` | 77 | боссы в три такта: выход → смена фазы → предсмертная реплика; без пафоса; канон имён сохранён |
| `kris.*` | 50 | дуга Кристиана: вышколенный консьерж → циничный друг-соучастник; шутки, реакции на боссов |
| `voice.*` | 26 | «Голос из зала» — едкие критики-призраки, комментируют стиль боя |
| `tut.*` | 11 | голос невидимого помрежа; все клавиши/цифры/механики сохранены |
| `intro.*`/`outro.*` | 22 | третий звонок → выход на свет → занавес; кольцо с финалом |
| `playbill.*` | 12 | программки — инсайдерские заметки к новой серии афиш; подсказки и цены сохранены |

Плюс 40 значений афиш (`title`/`lore`), 7 `after`, `poster.after.heading` = всего 226 новых/обновлённых строк
на язык (452 значения). `LocalizationTable`: **RU 652 / EN 652**, `Tools/check_localization.py` — **OK**.
`kris.sign` («РЕГИСТРАЦИЯ / КАССА») сознательно не трогали: это физическая вывеска стойки.

Примеры тона:
- `cutscene.usher.victory1`: «…Блестяще. Ты выбил мне челюсть и уволил из штата. Руки снова мои.»
- `voice.death2`: «ГОЛОС ИЗ ЗАЛА: Фальшиво. В первом акте падают изящнее.»
- `cutscene.director.player_death`: «Занавес. Куклу склеят. Роль перепишут. Сезон продолжится.»
- `tut.parry`: «L — парирование. За миг до удара — и чужая сталь отскочит».

Машинные файлы для воспроизведения/перевода: `phase6/{cutscene,kris_voice_tut,intro_outro_playbill}_{ru,en}.json`,
`phase6/dialogue_ru.json`, `phase6/strings_{ru,en}_phase6.json`, применятор — `phase6/apply_phase6_text.py`.
EN-переводы сделаны отдельными агентами по новому RU; плейсхолдеры `{0..}` сверены — 0 расхождений.
Попутно исправлена старая склейка двух EN-ключей `kris.greet.after_usher`/`after_richter` в одной строке.

## 5. «Овация из темноты» (доп. фича № 2)

Серия из **3 парирований подряд** (пауза между ними ≤ 3 с) → 12 с ускоренной перезарядки дальнего выстрела:
- один удар ближнего боя возвращает патрон (обычно 3);
- накопление `rangedTimer` идёт ×1.25 → каст 0.35 → ≈0.28 с;
- popup «ОВАЦИЯ ИЗ ТЕМНОТЫ · ЗАРЯД УСКОРЕН» / «OVATION FROM THE DARK · RECHARGE QUICKENED».

Код: `HallVoice.OnParry` (существующая серия) → `PlayerController.GrantOvation(12f)`; поля
`ovationTimer`/`OvationActive`/`OvationTimeLeft`, учёт в `RangedMove` и `RegisterMeleeHit`.
Проверка: `RuntimeSmokeTest.ValidateOvation` (3×`HallVoice.OnParry` → бафф ≥11 с).

Из концепта Gemini взята основная ветка «3 парирования подряд»; вторая ветка «зачистка комнаты без урона»
в этот срез не входила. Новых звуковых файлов нет — овация использует существующий popup/голос зала.

## 6. Изменённые файлы

- `Assets/Game/Resources/Art/posters/*.png` — 12 новых листов (10 + 2 torn); бэкап вне git.
- `Assets/Game/Resources/Art/trophies/stamp_removed.png` — красный штамп.
- `Assets/Game/Scripts/Core/LocalizationTable.cs` — 226×2 переписанных/новых значений; 652/652 ключей.
- `Assets/Game/Scripts/Level/PosterReader.cs`, `PosterWall.cs`, `TraderKris.cs` — оборот афиши и штампы после событий.
- `Assets/Game/Editor/ShotRunner.cs` — новый кадр `09b_poster_lore`: афиша kris с оборотом через LorePanel.
- `Assets/Game/Scripts/Player/PlayerController.cs`, `Fx/HallVoice.cs` — «Овация из темноты».
- `Assets/Game/Editor/RuntimeSmokeTest.cs` — `ValidateOvation`.
- `Assets/Game/Scripts/UI/LorePanel.cs` — TMP autosize для длинных заголовков и текстов.
- `README.md`, `docs/02_MECHANICS.md`, `docs/13_POSTERS.md`, `docs/16_DIALOGUES.md`, этот файл.
- `Tools/art_redesign/phase6/` — бриф, RU/EN-пакеты, генератор афиш и штампа, применятор, QA; 
  `Tools/art_redesign/preview/phase6_posters_preview.jpg` — contact sheet афиш;
  `phase6_shots_sheet.jpg` — витрина игровых кадров (генератор `phase6/make_shots_sheet.py`).

## 7. Проверки

| Проверка | Результат |
|---|---|
| `Tools/staging/act3/compile_check.ps1` | **PASS**, 0 ошибок (2 старых warning) |
| `Tools/check_localization.py` | **OK**: RU 652 / EN 652, дублей нет |
| `Tools/verify_play.ps1` | **PASS** 196 с; smoke PASS 182.9 с; `trueEnding=False` (как и в Phase 5); в логе `ovation ok (3 parries -> quick reload 12,0s)`; все секции: foyer boss, hub+trader+shop, opera/Richter, circus/Bonnie, trial, reveal, act2, act3 ice/black, corridor/cabinet/director, finale/reset, map+archive |
| `Tools/verify_shots.ps1` | **PASS**, 34 кадра (`Tools/shots/`); новый `09b_poster_lore.png` — LorePanel с лицевой и «ОБОРОТ»; на `09_curtain` — новая серия на стене |
| `Tools/verify_unity.ps1` | **PASS**, 0 ошибок/исключений, сцены на месте |
| `Tools/build_windows.ps1` | **PASS** 32 с; `Builds/Windows/PuppeteersOfTheAbyss.exe`; zip **485.1 МБ**, 210 записей, Burst-debug исключён; `%LOCALAPPDATA%\PuppeteersOfTheAbyss` обновлён |

Визуальные превью: `Tools/art_redesign/preview/phase6_posters_preview.jpg` (вся серия),
`Tools/art_redesign/preview/phase6_shots_sheet.jpg` (9 кадров: стена, LorePanel с оборотом, новые реплики,
Рихтер/Бонни, меню Кристиана). Zip: `Builds/PuppeteersOfTheAbyss_Windows.zip` (485.1 МБ). `09b_poster_lore` добавлен в `ShotRunner` после `09_curtain`;
`09_curtain`/`10_spotlight` теперь показывают новые афиши. Все прежние 33 кадра сохранены (итого 34).

Перед коммитом `Assets/Game/Resources/Levels/baked` восстановлены из HEAD (артефакт перепекания уровней),
чтобы в diff не попал сгенерированный шум.

## 8. Что не сломано / границы

- Все ID ключей и афиш сохранены; гейты (`BossDefeated`, `RichterDefeated`, `BonnieDefeated`, `PuppeteerRevealed`,
  `Box13Found`, `TrialCleared`, `ShadowDefeated`) не менялись. `check_localization.py` OK (652/652).
- В автоаудите 226 замен: 0 потерянных плейсхолдеров, 0 `<br>`-остатков, 0 U+FFFC, нет строк >×2.2 от прежней длины.
- Старые `poster.*.lore` больше не используются; `docs/13` и `docs/16` помечены как исторические — актуальный
  текст в `LocalizationTable` и этом файле.
- «Овация» не лечит, не даёт i-frames и не меняет урон — только темп перезарядки; балансные числа остались.
- Clean-room ветка овации и отдельный аудио-эффект — не реализованы (см. §5).

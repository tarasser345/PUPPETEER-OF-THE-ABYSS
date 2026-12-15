# Batch 3 — Gemini 4 Neon: 8-позовые листы, hero-анимации, foregrounds и финал

15.12.2026. Продолжение [фазы 2](26_PHASE2_ANIMATION_AND_SCENES.md): очередь [docs/27_GEMINI_PROMPT_PACK.md](27_GEMINI_PROMPT_PACK.md)
отправлена в Gemini 4 Neon и принята в игру. Промпты, порядок, чаты и постобработка — в `Tools/art_redesign/gemini_queue.json`;
скрипты приёмки — `Tools/art_redesign/prepare_batch3.py` / `verify_batch3.py`.

## 1. Что вошло в игру

| Пакет | Принято | Куда |
|---|---|---|
| Боссы, 8 поз | 6/6: `boss_usher`, `boss_richter`, `boss_bonnie`, `boss_puppeteer`, `boss_black`, `boss_director` | `Assets/Game/Resources/Art/characters/<id>/poses/` + `body.png=idle` |
| Враги, 8 поз | 15/15: `usher`, `porter`, `guard`, `executioner`, `conductor`, `violinist`, `chandelier`, `juggler`, `strongman`, `clown`, `warden`, `judge`, `trainee`, `workshop_apprentice`, `workshop_doll` | `characters/<id>/poses/` |
| Hero-анимации | 7/7 клипов, 29 кадров: idle4, run6, jump4, dash3, attack5, hit2, death5 | `characters/player/anim/` |
| Painted foregrounds | 9/9: tutorial, foyer, opera, circus, trial, workshop, ice, corridor, cabinet | `env/fg_<id>.png` |
| Финал / W5 | `env/bg_director_arena.png`, `env/door_portal.png`, `posters/playbill_{ice,corridor,cabinet}.png` | `env/`, `posters/` |
| Опциональные v2-афиши | не сгенерированы (лимит; P6) | — |

Исходники принятых листов/плейтов — `Tools/art_redesign/source/batch3/` (42 JPEG).

## 2. Как принято (постобработка)

- `poses`: green-key → 8 компонент → нормализация высоты idle к текущему `body.png` (900 px) → `P.BodyFoot`-якорь, проверка границ/масштаба/центра ног → `--apply` с бэкапом в `batch3_backup/`.
- Для листов с отдельными деталями (листы с бумагами/воздушными шарами/свитком/цепями/полами/весами/шляпами/скрипкой/нимбом) применялись `--min-area` + `--absorb-radius`, чтобы деталь вошла в свою позу, а не считалась 9-й позой:
  `boss_usher` 20000/80, `boss_richter` 20000/120, `boss_bonnie` 30000/200, `boss_black` 20000/80, `usher` 20000/80, `executioner` 20000/80, `violinist` 20000/80, `chandelier` 25000/80, `judge` 5000/80, `trainee` 20000/80. Остальные листы прошли на дефолтах.
- `anim`: все 7 листов обработаны с `--min-area 20000 --absorb-radius 80` (в `death5` две оторванные детали плаща); `verify_batch3.py anim --min-area 20000` → **PASS 163 ok / 29 frames**.
- `fg`: green-key 2048×1152 RGBA; `verify_batch3.py fg` — PASS по всем 9.
- `plate`: arena 2048×1152 opaque; door 256×384 alpha (bottom-center P.Base); playbills 768×1024 RGBA; `verify_batch3.py plate` — PASS.

### Повторные генерации
- `W1-06 boss_director`: первый лист обрезал нимб `idle` по верхнему краю (`border transparent` FAIL) → R-CROP → PASS.
- `W4-07 chandelier`: первый лист обрезал верхние цепи 4 поз → R-CROP; уменьшенный лист распался на 10 компонент (две оторванные детали) → `min-area 25000/absorb 80` → PASS.
- `W4-01 usher`: первый ответ сообщил о недоступности генератора → повтор → PASS. `W4-08 juggler` и `W4-15 workshop_doll`: временная ошибка/текстовый сбой → «Повторить» → PASS.
- `W1-06` R-CROP-лист сохранён поверх отклонённого; `W4-07` — поверх отклонённого (исходники повторных попыток не храним отдельно).

## 3. Код и интеграция

- `ParallaxBackdrop`: для `cabinet` поднимается `env/bg_director_arena.png` (второй SpriteRenderer, Sorting.BackdropFar+1); кроссфейд по `LevelAmbience.Active.DirectorWeight`, после смерти вес→0 снова `bg_cabinet`. Без арены — старое поведение. QA: `HasDirectorArena`, `DirectorArenaWeight`.
- `LevelAmbience`: при наличии арены `DirectorShadeAlphaWithArena=.26` вместо .74; после визуальной приёмки также ослаблены дымка (.10), синий `directorBlueLight` (0.9 вместо 2.4), `DirectorTint` (.04) и поднят ambient свечей (.55) — чтобы золотая арена читалась; `Active` (для backdrop).
- `Door.cs` / `TrialGate.cs`: `env/door_portal.png` (P.Base) при наличии, иначе `env/door.png`; масштаб сохраняет прежний мировой габарит (Door 1.35; TrialGate 1.1×1.3).
- `Playbill.cs`: `posters/playbill_<ice|corridor|cabinet>.png` при наличии, иначе прежний `PosterFor`; `G` в cabinet не добавлялся (cabinet-программка — резерв).
- `RuntimeSmokeTest`: после загрузки Кабинета проверяется `ParallaxBackdrop.Active.HasDirectorArena` и `DirectorArenaWeight >= 0.98`.
- `ShotRunner`: кадр `28_director` теперь ждёт `DirectorWeight >= 0.99` (до 112 с), чтобы показывать арену, а не старый кабинет.
- `.gitignore`: `Tools/art_redesign/batch3_backup/`, `Tools/art_redesign/batch3_staging/` (оперативные бэкапы/стейджинг не в git).

## 4. Проверки

- `verify_unity.ps1` — **PASS** (compile errors 0, exceptions 0, сцены созданы).
- `verify_shots.ps1` — **PASS, 33 кадра** после всех ассетов (включая 27/28 после W2-09 и ослабления сини; см. §5).
- `verify_play.ps1` — **PASS in 182,9 s**; в логе `[PUPPETEERS-SMOKE] director arena backdrop active, weight=1,00`, маршрут полностью, включая новый smoke-ассерт арены.
- `verify_batch3.py`: poses — PASS по каждому принятому листу; anim — PASS 163 ok; fg — PASS ×9; plate — PASS ×5.
- Roslyn `Tools/staging/act3/compile_check.ps1` — PASS 0 errors (runtime + editor).

## 5. Визуальная приёмка (tile-artist, 17:00 + финальный пересъём ~18:00)

**ОК:** новые foregrounds держат центр (alpha >40 в x400–1200/y180–720: 0.0–0.3%); HUD поверх fg; новые позы не обрезаны; ступни на платформе.
**Исправлено после приёмки:** W2-09 заменил старый fg_cabinet-кадр; синий тинт арены ослаблен; финальные `27_cabinet`/`28_director` показывают золотую арену и нового Истинного Кукловода.
**Замечания (не блокеры, не исправлены в этом заходе):**
- `02_foyer`, `01_tutorial`, `24_ice`, `20_workshop`: левые тайловые столбы wall/стеклянный столбец — от камеры и level-геометрии, не от нового арта.
- `14_circus`: интерактивный столбец перекрывает часть постера «ПОКЛОН» (геометрия уровня, не fg).
- `25_black`: `playbill_ice` ~52×70 px — заголовок в игре нечитаем (PNG чистый); можно поднять targetHeight/добавить mipmap.
- старый `env/lantern` — белый пересвеченный квадрат (pre-existing).
- `18_heal`: поза героя после ranged-выстрела (порядок кадров ShotRunner, не новый арт). `11_cutscene`: HUD поверх леттербокса (pre-existing).

## 6. Известные ограничения / что осталось

- **W4-15 `workshop_doll`** принят после повтора (см. §2); все 15 врагов и 6 боссов — новые листы.
- **W5-06..09 optional poster v2** не генерировались (лимит Gemini); штатные афиши не изменены.
- Лимит Gemini закончился 15.12 ~16:24; сброс 17:01. Второй заход 17:01–17:5x израсходовал 91%+ (следующий сброс 22:01) — поэтому optional-пункты `w5-06..09` остались за рамками, а W4-15 пришлось повторять после текстового сбоя.
- Мелкий текст программок (и др. замечания §5) — кандидаты на следующую итерацию.

## 7. Файлы
- Очередь/промпты: `docs/27_GEMINI_PROMPT_PACK.md`, `Tools/art_redesign/gemini_queue.json`.
- Исходники: `Tools/art_redesign/source/batch3/`; принятые ассеты: `Assets/Game/Resources/Art/{characters,env,posters}/`.
- Скрипты: `Tools/art_redesign/prepare_batch3.py`, `verify_batch3.py`; план — `BATCH3_INTEGRATION_PLAN.md`; контракт анимаций — `ANIMATION_FRAME_SPEC.md`.
- Проверки: `Tools/verify_unity.ps1`, `verify_shots.ps1` (33 кадра → `Tools/shots/`), `verify_play.ps1`; логи `Tools/unity_*.log`.
- Сводная доска: `Tools/art_redesign/preview/final_board_phase3.jpg` (`make_final_board_phase3.py`).
- Бэкапы до `--apply`: `Tools/art_redesign/batch3_backup/apply_*` (не в git).
- P0-ретро-приёмка (полный ответ Gemini): `Tools/art_redesign/FINAL_REVIEW_PHASE2_RETRO.md`.
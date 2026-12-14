# BATCH 3 — INTEGRATION PLAN (готовность к приёму ассетов Gemini)

Дата: 2026-12-14, 23:25–23:40 · Автор: integration-planner (task-9) · Статус: **план + скрипты; runtime-код и Assets не изменялись** (docs/27 + queue синхронизированы 23:37).
Файлы задачи: этот файл, `Tools/art_redesign/prepare_batch3.py`, `Tools/art_redesign/verify_batch3.py`.

Источники (сверено):
- `docs/26_PHASE2_ANIMATION_AND_SCENES.md`, `docs/25_ART_REDESIGN_NEON.md`, `Tools/art_redesign/ANIMATION_FRAME_SPEC.md` (task-10, §1–§6, §5a, §8–§9).
- **`docs/27_GEMINI_PROMPT_PACK.md` + `Tools/art_redesign/gemini_queue.json`** (art-inventory, готово 23:25: 48 items = CTX + P0 + 46 генерационных; 7 волн; 15 retry; `sendNow:false`). Сверка — §9; оба найденных расхождения (v2-коллизия; 3:4 vs 88%×63%) исправлены art-inventory 23:37; docs/27 + queue перевалидированы.
- Код: `ParallaxBackdrop.cs`, `LevelAmbience.cs`, `PosterWall.cs`, `Playbill.cs`, `Door.cs`, `TrialGate.cs`, `PuppetRig.cs`, `PosterReader.cs`, `CutsceneDirector.cs`, `TraderKris.cs`, `make_batch3_refs.py`, `prepare_hero_poses.py`, `prepare_characters.py`, `make_foregrounds.py`.

---

## 0. TL;DR

- В Batch 3 идут **5 волн**: P0 — приёмка без генерации; **W1** — 6 boss 8-pose листов; **W2** — 9 painted foregrounds; **W3** — 7 hero-anim листов (29 кадров); **W4** — 15 enemy 8-pose листов; **W5** — `bg_director_arena`, `door_portal`, 3 `playbill_*`, опц. `v2`-афиши.
- Все raw-ассеты кладутся в `Tools/art_redesign/source/batch3/` (не в Assets). Обработка — в staging `Tools/art_redesign/batch3_staging/`; в Assets — только явным `--apply`, с бэкапом в `Tools/art_redesign/batch3_backup/apply_<timestamp>/`.
- **W1/W4** (poses): `prepare_batch3.py poses --sheet ... --id ...` → 8 poses + `body.png` в `characters/<id>/poses/`; fallback — старые Blender-poses (сохраняются в бэкапе; до `--apply` не тронуты).
- **W2** (fg): `prepare_batch3.py fg --src ... --id ...` → `env/fg_<id>.png` 2048×1152 RGBA; `ParallaxBackdrop` уже ест этот путь, **код не меняется**; текущие procedural fg — бэкап/rollback; не запускать `make_foregrounds.py` после приёмки.
- **W3** (anim): `prepare_batch3.py anim` → `characters/player/anim/<clip>_<NN>.png` (7 клипов, 29 кадров, 00..NN, NN=2 цифры). Контракт task-10 окончателен (ANIMATION_FRAME_SPEC §5a): idle/run 12 FPS loop, jump 12 hold, dash 15 hold, hit 12 hold, death 12 hold, attack — по `ActionPhase`; `jump_00..03` (верхний ряд jump, нижний fall); common scale от `idle_00`; **без покадровой нормализации**; `P.BodyFoot=(0.5,0)`.
- **W5** (world/props): `bg_director_arena` и `door_portal` и `playbill_*` требуют **точечных runtime-селекторов «файл есть → новый, нет → старый»** (ниже даны точные файлы/строки/условия). `poster_v2_*` по умолчанию не используются.
- Проверка: `verify_batch3.py poses/fg/anim/plate`; exit 0 = PASS. Всё проверено на месте: hero-sheet dry-run + temp-регенерация (8/8 компонент, размеры совпали с эталонными hero poses), fg dry-run на `bg_ice.png`, синтетические green-fg и 7 anim-листов (29 кадров) — PASS.
- **Приоритет**: P0 → W1 → W2 → W3 → W4 → W5. При исчерпании лимита / плохом качестве: остановиться на достигнутой волне; любой шаг откатывается без правки кода (см. §7).

---

## 1. Карта Batch 3: raw → target → потребитель

Все raw-пути — относительно `Tools/art_redesign/source/batch3/`. Все target-пути — относительно `Assets/Game/Resources/Art/`.

| Волна | Raw (Gemini) | Target | Кол-во | Кто читает в runtime | Селектор / fallback |
|---|---|---|---|---|---|
| P0 | — (ревью `preview/final_board_phase2.jpg`, `hero_poses_sheet.jpg`) | — | — | — | без генерации; пишем `FINAL_REVIEW_PHASE2_RETRO.md` (предложение art-inventory) |
| W1 | `boss_<id>_poses8_neon.jpg` ×6 | `characters/boss_<id>/poses/{idle,run1,run2,jump,attack_windup,attack_strike,hit,death}.png` + `characters/boss_<id>/body.png` | 6×(8+1) | `PuppetRig.LoadBodyPoses` (`PuppetRig.cs:250-263`), `PoseFor` | `poses` есть → новые; иначе `body.png` + процедурный body-режим; до apply — Blender poses/body |
| W2 | `fg_<id>_neon.jpg` ×9 | `env/fg_<id>.png` 2048×1152 RGBA | 9 | `ParallaxBackdrop.BuildForeground` (`ParallaxBackdrop.cs:191-226`) | файл есть → рисуется (sort 90); нет → без fg; текущие procedural — в бэкапе |
| W3 | `hero_anim_{idle4,run6,jump4,dash3,attack5,hit2,death5}_neon.jpg` | `characters/player/anim/<clip>_<NN>.png` | 29 | `PuppetRig` anim-загрузчик task-10 (`LoadBodyAnimations` и др.) | per-clip: anim → poses → body+proc (`ANIMATION_FRAME_SPEC` §3) |
| W4 | `enemy_<id>_poses8_neon.jpg` ×15 | `characters/<id>/poses/{8 names}.png` + `characters/<id>/body.png` | 15×(8+1) | те же `LoadBodyPoses`/`PoseFor` | как W1 |
| W5 | `bg_director_arena_neon.jpg` | `env/bg_director_arena.png` 2048×1152 | 1 | `ParallaxBackdrop` (селектор добавить) | `bg_cabinet` + текущее затемнение, пока файла нет / вне боя |
| W5 | `door_portal_neon.jpg` | `env/door_portal.png` 256×384 P.Base PPU256 | 1 | `Door.cs:79`, `TrialGate.cs:46` (селектор добавить) | fallback `env/door` |
| W5 | `playbill_<ice\|corridor\|cabinet>_neon.jpg` ×3 | `posters/playbill_<id>.png` 768×1024 | 3 | `Playbill.PosterFor` (`Playbill.cs:98-131`; селектор добавить) | fallback старые posters (ice→intermission, corridor/cabinet→voice) |
| W5 опц. | `poster_v2_<kris\|richter\|bonnie\|soulless>_neon.jpg` ×4 | `posters/v2_{kris,richter,bonnie,soulless}.png` 768×1024 | 4 | **никто по умолчанию** | подключать только явным opt-in (см. §5.4); можно не принимать |

Итого по `gemini_queue.json`: 48 items (CTX 1 + P0 1 + генерация 46), волны W1 6 / W2 9 / W3 7 / W4 15 / W5 9 (5 P5 + 4 опц. P6); 15 retry; `sendNow:false`; `source/batch3/` ещё нужно создать. Команды postprocess в queue совпадают с CLI `prepare_batch3.py`/`verify_batch3.py` (§6).

Списки id:
- bosses (6): `boss_usher`, `boss_richter`, `boss_bonnie`, `boss_puppeteer`, `boss_black`, `boss_director`.
- enemies (15): `usher`, `porter`, `guard`, `executioner`, `conductor`, `violinist`, `chandelier`, `juggler`, `strongman`, `clown`, `warden`, `judge`, `trainee`, `workshop_apprentice`, `workshop_doll`.
- fg (9): `tutorial`, `foyer`, `opera`, `circus`, `trial`, `workshop`, `ice`, `corridor`, `cabinet`. `arena` отдельного fg не имеет — `ParallaxBackdrop` уже падает на `fg_tutorial` (строки 205–211).
- hero anim (7): `idle`, `run`, `jump`, `dash`, `attack`, `hit`, `death`.

---

## 2. (a) 6 boss + 15 enemy 8-pose sheets → `poses/<name>.png`

### 2.1 Контракт

- Raw: `source/batch3/boss_<id>_poses8_neon.jpg` / `enemy_<id>_poses8_neon.jpg`, **2720×1530**, фон ровный `#00FF00`, сетка **2 ряда × 4 колонки** (8 поз), персонаж смотрит вправо, один персонаж на позу, без текста/рамок/сетки.
- Порядок row-major: **idle, run1, run2, jump, attack_windup, attack_strike, hit, death** — ровно эти имена грузит `PuppetRig.LoadBodyPoses` (`PuppetRig.cs:250-263`). Не менять имена/порядок.
- Output: `characters/<characterId>/poses/<name>.png` (8 шт.) + `characters/<characterId>/body.png` (= idle). Для боссов `characterId = boss_<id>`; для врагов `characterId = <id>` (как в `make_batch3_refs.py`: `boss_richter`, `usher`, …).
- Холст = bbox альфы (trim), переменный размер, фон полностью прозрачный. Anchor — `P.BodyFoot = (0.5, 0)` (низ по центру), как у hero-poses. Горизонталь — по центру масс нижней 7%-полосы (тот же `centered()`, что в `prepare_hero_poses.py`). Поля: 2 px сверху/снизу, ≥4 px по бокам (даёт `center_foot`).
- **Масштаб**: единый на лист; idle нормализуется к **текущей высоте `body.png`** (у Blender-боссов 900 px, у hero 904 px) — тогда `bodyNorm = BodyHeightFor(id) / body.bounds.size.y` не меняется. `body.png` заменяется новым idle (атомарно с poses). Если у персонажа нет `body.png` — default 900 px. `--target-idle-h` — только ручной override.
  - Важно: высоты остальных poses НЕ нормализуются к 900 — death/run ниже/выше, attack_strike шире (та же логика, что у текущих poses: `death` 527–662 px, `attack_strike` 886–1850 px).
- Старые Blender-poses: до `--apply` не трогаются; `--apply` кладёт их копию в `batch3_backup/apply_<ts>/characters/<id>/poses/` и `body.png`. Rollback — скопировать назад (см. §7).

### 2.2 Скрипт: `prepare_batch3.py poses`

```powershell
# 1) dry-run: посчитать компоненты/размеры, ничего не писать
python Tools/art_redesign/prepare_batch3.py poses --sheet Tools/art_redesign/source/batch3/boss_richter_poses8_neon.jpg --id boss_richter --dry-run
# 2) staging (Tools/art_redesign/batch3_staging/characters/boss_richter/{poses/*.png,body.png})
python Tools/art_redesign/prepare_batch3.py poses --sheet Tools/art_redesign/source/batch3/boss_richter_poses8_neon.jpg --id boss_richter
# 3) принять (бэкап старых poses/body + копия в Assets)
python Tools/art_redesign/prepare_batch3.py poses --sheet Tools/art_redesign/source/batch3/boss_richter_poses8_neon.jpg --id boss_richter --apply
# 4) верификация (source + target)
python Tools/art_redesign/verify_batch3.py poses --id boss_richter --source Tools/art_redesign/source/batch3/boss_richter_poses8_neon.jpg --target Assets/Game/Resources/Art/characters/boss_richter/poses
```

Алгоритм внутри:
1. `key_green` (тот же, что в `prepare_characters.key_green`: доминирование G, мягкий despill; зелёные разрывы внутри силуэта тоже прозрачны).
2. Связные компоненты по alpha>30 (8-связность). `main` = area ≥ `--min-area` (default 1200); `small` — искры/пыль, игнорируются (в hero-листе: 8 main, 32 small). Если main ≠ 8 → **ошибка с диагностикой**; варианты: `--min-area`, `--absorb-radius N` (поглотить оторванные мелкие детали рядом с позой; для оторванной дуги/шарфа).
3. Группировка по рядам: `group_rows(rows=2)` — по самым большим вертикальным разрывам центров компонент; внутри ряда сортировка по X. Это устойчивее, чем жёсткая сетка (широкий `attack_strike`/дуга не режется).
4. TARGET: `scale = (target_idle_h − 4) / idle_cell_height`; все 8 ячеек масштабируются одним LANCZOS-коэффициентом; затем `center_foot` (центр нижней полосы → центр холста, +4 px по высоте: 2 сверху, 2 снизу).
5. `idle` сохраняется также как `body.png`.
6. `--dry-run` — печатает таблицу (source bbox, source/output size, foot err) и ничего не пишет. `--apply` требует не-dry-run, копирует staging→Assets, предварительно бэкапя старые файлы.

### 2.3 Критерии приёмки (что проверяет `verify_batch3.py poses`)

- source: 2720×1530; `green_frac ≥ 0.30`, `corner_green ≥ 0.75`, `border_green ≥ 0.80`; ровно **8 main components** (ожидаемых `rows*cols`), ни один не касается края листа (x0/y0>2, x1<W−3, y1<H−3); печатает перечисление 1..8 с bbox/area.
- target: путь оканчивается на `characters/<id>/poses`; ровно 8 имён + `body.png`; лишние PNG — WARN.
- каждый файл: RGBA, alpha-пикселей >100; прозрачная рамка (border alpha max ≤ 8); `bottom gap` 0–4 px (P.BodyFoot); foot-centre err ≤ `max(12 px, 2.5% ширины)` (у эталонных hero-poses фактические −14.2…+11.6 px — это следствие эвристики `centered()`, допуск откалиброван по ним); размеры 16…4096 px.
- `idle.png` == `body.png` по размеру и пикселям; `--expect-idle-h` — опционально.
- Итог: PASS (50 OK / 0 fail с `--source`; 46 OK / 1 warn без source) на эталонном hero-листе (см. §8).

### 2.4 Если лист не прошёл

- main ≠ 8: НЕ применять; сообщить в Gemini с точным числом компонент/bbox; возможно, две позы слились (тогда `--absorb-radius` не поможет — нужен новый лист) или мелкий оторванный элемент (попробовать `--absorb-radius 24`).
- Порядок/имена перепутаны: проверить row-major визуально по превью; при нестандартной раскладке — не принимать; перегенерировать.
- Масштаб/рост неверный: сравнить `idle` с текущим `body.png` (target=старый body height); `--target-idle-h` менять только осознанно (иначе bodyNorm разъедется с poses).
- Fallback: пока `--apply` не сделан — в игре всё ещё старые Blender poses/body. После apply при провале — restore из `batch3_backup/apply_<ts>/`.

---

## 3. (b) 9 painted foregrounds → `env/fg_<id>.png`

### 3.1 Контракт

- Raw: `source/batch3/fg_<id>_neon.jpg` ×9 (id: tutorial, foyer, opera, circus, trial, workshop, ice, corridor, cabinet), 2720×1530, фон `#00FF00`, центр 70–75% пустой (прозрачный после key), тёмные живописные силуэты/рамы по краям и сверху; никаких персонажей/текста/UI.
- Output: `env/fg_<id>.png`, **2048×1152 RGBA**, 16:9. Имя = drop-in для `ParallaxBackdrop.BuildForeground` (`ParallaxBackdrop.cs:191-226`): `Art.Get("env/fg_<id>", P.Center)`; fallback-поиск: `fg_<Id>` → `fg_<Background>` → для `arena` `fg_tutorial`. **Runtime-код менять не нужно**.
- Как рисуется: `ForegroundOrder = Sorting.Hud − 10 = 90` (поверх персонажей/VFX/Light2D, под камерной виньеткой 99 и HUD-overlay); `ForegroundOverscan = 1.10`; `ForegroundDriftMul = 1.20` (сильнее фона; clamp 85% запаса). Материал unlit (Sprites/Default).
- Alpha-семантика: transparent = видно сцену; opaque = тёмный передний план. Центр должен быть прозрачен; края/верх — плотные, но не 100% чёрный прямоугольник (дышащая рама).
- **Safe-area под overscan/drift**: `1.10` обрезает 4.5% с каждой стороны; drift ±1.02 юнита (≈3.9% ширины) на длинных уровнях. Т.е. внешние ~4.5–8% кадра могут уходить за экран/срезаться: не класть туда единственные важные детали; рамка должна быть толще ~8–10% (или принять, что на одной стороне при максимальном сдвиге она сузится). Проверено: `min margin left = 0.19 юнита` (tutorial/fg) — края не оголяются при 16:9.
- Fallback: текущие procedural `env/fg_<id>.png` (из `make_foregrounds.py`) — бэкап в `batch3_backup/apply_<ts>/env/`; при откате скопировать назад. **После приёмки НЕ запускать `make_foregrounds.py`** — он перезапишет painted fg (либо добавить в него флаг/переименовать; вне этой задачи).
  - Опционально (если нужен автоматический fallback procedural→painted при отсутствии нового): 2-строчная правка `BuildForeground`: если `env/fg_<id>` нет — пробовать `env/fg_<id>_proc.png`; для этого переименовать procedural в `_proc`. В v1 не требуется: при отсутствии `fg_<id>` слой просто не рисуется (см. `Art.Missing` → return).

### 3.2 Скрипт: `prepare_batch3.py fg`

```powershell
python Tools/art_redesign/prepare_batch3.py fg --src Tools/art_redesign/source/batch3/fg_ice_neon.jpg --id ice --dry-run
python Tools/art_redesign/prepare_batch3.py fg --src Tools/art_redesign/source/batch3/fg_ice_neon.jpg --id ice
python Tools/art_redesign/prepare_batch3.py fg --src Tools/art_redesign/source/batch3/fg_ice_neon.jpg --id ice --apply
python Tools/art_redesign/verify_batch3.py fg --id ice --source Tools/art_redesign/source/batch3/fg_ice_neon.jpg --target Assets/Game/Resources/Art/env/fg_ice.png
```

- `--key auto`: если `green_frac ≥ 0.02` или `corner/border green ≥ 0.30` → `key_green`; иначе если есть полезная альфа → как есть; иначе none (для mock-теста типа `bg_ice.png`; не для реального fg).
- Fit: center-crop до 16:9 → LANCZOS 2048×1152; альфа сохраняется. `--apply` бэкапит старый `env/fg_<id>.png` и кладёт новый (тот же путь → .meta и importer-настройки сохраняются: PPU 256, maxTextureSize 2048, alphaIsTransparency).
- Dry-run `bg_ice.png` (это НЕ fg, а тест пайплайна): `green_frac 0.000`, `key: none`, output 2048×1152 RGBA, coverage 100%, spill 0.0000; PASS dry-run.

### 3.3 Критерии `verify_batch3.py fg`

- source: green_frac ≥ 0.10 (иначе FAIL; `--allow-opaque` только для mock); предупреждение, если green в центральном 60%-боксе < 0.30 (не aperture); печатает green/border/corner.
- target: путь `.../env/fg_<id>.png`; 2048×1152; RGBA; alpha min<0.5 и max>0.5; coverage 5–97%; green spill ≤ 2%; центр прозрачнее краёв (если нет — WARN: допустимо для silhouette-fg).
- overscan/dim: `verify_batch3.py fg` читает константы из `ParallaxBackdrop.cs` (Overscan 1.10, ForegroundOverscan 1.10, ForegroundDriftMul 1.20, MaxDriftX .85, MaxDriftY .30, ArtBrightness .80, HazeAlpha .07), проверяет запас по всем 10 уровням и dim=25.6%. При изменении констант — проверка подстроится.
- Эталонный synthetic-тест: key green → coverage 22.1%, centre 0.000 vs edge 0.600, spill 0, verify PASS (10 OK).

---

## 4. (c) Hero frame sequences → `characters/player/anim/<clip>_<NN>.png`

### 4.1 Финальный контракт (task-10, `ANIMATION_FRAME_SPEC.md` §1–§6, §5a, §9; сверено с art-inventory)

- **Путь**: `Assets/Game/Resources/Art/characters/player/anim/<clip>_<NN>.png`; `NN` — ровно 2 цифры, с `00`, подряд без пропусков (сканер останавливается на первом отсутствующем; поддержка до 24 кадров).
- **7 клипов, 29 кадров**: idle 4, run 6, jump 4, dash 3, attack 5, hit 2, death 5. Никаких `attack_light/heavy`, `fall` — отдельного клипа нет.

| clip | raw (`source/batch3/`) | layout | кадры | output | режим / FPS | семантика |
|---|---|---|---|---|---|---|
| idle | `hero_anim_idle4_neon.jpg` | 2×2 | 4 | `idle_00..03.png` | loop @12 FPS | стойка/дыхание; 00 — эталон высоты (~900 px) |
| run | `hero_anim_run6_neon.jpg` | 3×2 | 6 | `run_00..05.png` | loop @12 FPS | 00 контакт, 01–05 перенос/проход |
| jump | `hero_anim_jump4_neon.jpg` | 2×2 | 4 | `jump_00..03.png` | one-shot hold @12 FPS | 00–01 jump (отрыв/апекс), **02–03 = fall** (нижний ряд); 03 удерживается |
| dash | `hero_anim_dash3_neon.jpg` | 3×1 | 3 | `dash_00..02.png` | one-shot hold @15 FPS | рывок/уклонение; 02 держится до конца Dodge (0.36 c) |
| attack | `hero_anim_attack5_neon.jpg` | 3+2 | 5 | `attack_00..04.png` | **по ActionPhase**, без своего FPS | 00–01 замах; **02 удар/активный кадр**; 03 проводка; 04 возврат |
| hit | `hero_anim_hit2_neon.jpg` | 2×1 | 2 | `hit_00..01.png` | one-shot hold @12 FPS | удар → откидывание |
| death | `hero_anim_death5_neon.jpg` | 3+2 | 5 | `death_00..04.png` | one-shot hold @12 FPS | удар → финальная поза; 04 удерживается |

- **Сетки не равномерные** (3+2, 2×2, 3×2, 3×1, 2×1) — режем по **компонентам**, а не по жёсткой сетке; порядок row-major (верхний ряд слева направо, затем нижний). `HERO_ROWS` в скрипте: idle/run/jump/attack/death = 2 ряда, dash/hit = 1 ряд.
- **Геометрия кадра** (как poses): trimmed alpha bbox, переменный холст, фон прозрачный; Anchor `P.BodyFoot=(0.5,0)`; низ ступней — на нижней кромке (прозрачный зазор ≤ 2–3 px; у нас 2 px); горизонталь — по центру масс нижней 7%-полосы (`centered()`); лицом вправо; дуга/плащ/оружие не обрезаны; **ноль покадровой нормализации**: одна шкала на все кадры (idle_00 ≈ 900 px = 2.4 мира), `bodyNorm` один раз от `body.png`.
- **Приоритет/fallback** (для каждого состояния): anim-клип → poses (`SelectBodyPose/PoseFor`) → `body.png` + процедурка. Нет anim-папки → ровно прежнее поведение. Смешанный случай: например, нет `attack` → attack идёт poses, остальные клипы — кадрами. `CurrentClip == "" / CurrentFrame == -1 / CurrentPose — pose-ключ` при отсутствии anim.
- **Attack-пороги (runtime канон, §6)**: Light — 00/01 до p=.21, 02 при .21–.47, 03 при .47–.68, 04 ≥ .68; Ranged — 02 при .42–.68 (выстрел на .55); Parry — 02 при .20–.50; Charge — только 00–01; Heavy — босс windup 00–01, strike(p=1)/враг strike(.15)/DownAttack(.5) → 02, враг recover(.75) → 04. (Бакеты prompt-pack 0–20/20–45/45–70/70–85/85–100 — ориентир для промпта, не runtime-пороги.)
- **Исключения**: Dead — death-анимация отменяет старый завал 78°; Dodge — если есть dash-клип, процедурный 360°-roll отключён (кадры сами показывают рывок), иначе roll остаётся. Остальные процедурные tilt/lunge/bob/squash остаются поверх кадров.
- **QA API** (PuppetRig): `HasBodyAnim`, `CurrentClip`, `CurrentFrame`, `CurrentPose`, `HasBodyPoses` (для не-героя anim нет → `HasBodyAnim=false`, `CurrentClip=""`, `CurrentFrame=-1`).
- Итог сверки (ANIMATION_FRAME_SPEC §5a): FPS-канон — 12 для idle/run/jump/hit/death, 15 для dash, attack по ActionPhase; `jump/fall` упакованы в `jump_00..03`; `fall`-клипа нет.

### 4.2 Скрипт: `prepare_batch3.py anim`

```powershell
# автоскан source/batch3/hero_anim_*_neon.jpg (имена см. HERO_RAW)
python Tools/art_redesign/prepare_batch3.py anim --dry-run
python Tools/art_redesign/prepare_batch3.py anim
python Tools/art_redesign/prepare_batch3.py anim --apply
# точечно / partial:
python Tools/art_redesign/prepare_batch3.py anim --clip idle=Tools/art_redesign/source/batch3/hero_anim_idle4_neon.jpg --clip run=... 
# verify:
python Tools/art_redesign/verify_batch3.py anim --id player --source-dir Tools/art_redesign/source/batch3 --target Assets/Game/Resources/Art/characters/player/anim
```

- Слайсинг: по компонентам, expected count = HERO_COUNTS[clip]; порядок row-major; `--min-area 1200`, опц. `--absorb-radius`.
- **Шкала**: common scale = `(target_idle_h − 4) / idle_00_content_height`; `target_idle_h` по умолчанию = высота текущего `characters/player/body.png` (904) → `idle_00` выходит 904 px (≈900, как в спеке), остальные кадры — в той же шкале. `--scale` — ручной override; `--target-idle-h` — другой якорь.
- НЕ перезаписывает `poses/` и `body.png`; только `anim/`. Отсутствующие клипы пропускаются (WARN); частичная поставка допустима, runtime fallback на poses/body.
- `--apply` копирует кадры в `Assets/.../characters/<id>/anim/`; старую anim-папку (если была) бэкапит.
- **Перед запуском сверить `HERO_RAW` с docs/27**: финальные имена — `hero_anim_{idle4,run6,jump4,dash3,attack5,hit2,death5}_neon.jpg` (art-inventory сообщил 23:22; в первой версии плана было `jumpfall4` — исправлено).

### 4.3 Критерии `verify_batch3.py anim`

- путь `.../characters/player/anim`; `--id` default player.
- файлы соответствуют `^([a-z0-9]+)_(\d{2})\.png$`; unknown clip → FAIL; прочие имена → WARN.
- для каждого из 7 клипов: ровно expected count; номера `00..N−1` без пропусков; missing clip → FAIL (или WARN с `--allow-missing-clips` для частичной поставки).
- каждый кадр: RGBA, alpha pixels >100, border alpha ≤8, bottom gap 0–4 px, foot-centre ≤ max(12,2.5%w), размеры 16…4096.
- `idle_00` высота 880–920 px; sibling `body.png` желателен (WARN если нет).
- `--source-dir`: для каждого raw-листа — green corner ≥ .75/border ≥ .80, ровно HERO_COUNTS компонент, ни один кадр не касается края листа.
- reference table выводится из `HERO_TIMINGS` в скрипте.
- Проверено на синтетических 7 листах: 29 кадров, 162 OK / 0 fail / 1 warn (body.png отсутствовал в staging-дереве).

---

## 5. (d) Мир и пропсы: `bg_director_arena`, `door_portal`, `playbill_*`, опц. `v2`-афиши

### 5.1 `env/bg_director_arena.png` — фон арены Истинного Кукловода

**Ассет**: raw `source/batch3/bg_director_arena_neon.jpg` (16:9, 2720×1530) → `env/bg_director_arena.png`, 2048×1152, opaque RGB(A), 16:9. Референсы: `bg_cabinet.png` + `characters/boss_director/body.png`. Сцена: тёмная «бездна-арена» вокруг Кукловода (синее пламя/золото, тёмный низ под пол, без читаемых надписей/UI/персонажей).
Подготовка: `python Tools/art_redesign/prepare_batch3.py plate --src .../bg_director_arena_neon.jpg --target env/bg_director_arena.png [--dry-run|--apply]`; verify: `verify_batch3.py plate --target env/bg_director_arena.png --source ...` (2048×1152, opaque, spill 0; `--art-root` для staging).

**Сейчас в коде**: `ParallaxBackdrop.Build` (`ParallaxBackdrop.cs:82`) берёт только `env/bg_<rt.Def.Id>` (`bg_cabinet`), `arena`→`bg_tutorial`. Селектора `bg_director_arena` НЕТ. `LevelAmbience` при `DirectorFightActive` (`BossPuppet.Active != null && BossId == "boss.director"`, строки 118–121, 748–760) уже: вуаль `DirectorShadeAlpha=.74` на sorting `Sorting.Level−25`, mist .20, синие пламена/золото у босса, приглушение свечей 28%, виньетка .60. `DirectorWeight` (0→1 за 1.2 s, обратно 1.8 s) уже public.

**Что добавить (следующий проход; НЕ в task-9)**:
1. `ParallaxBackdrop`: сохранить `LevelRuntime`/`levelId`; `public static ParallaxBackdrop Active` (устанавливать в Build/OnDestroy) и метод/поле для арены. Загрузить `Sprite arena = Art.Get("env/bg_director_arena", P.Center)` (lazy) только если `id == "cabinet"` и файл есть. Второй `SpriteRenderer` `arenaArt` (sorting `BackdropFar + 1`), те же `ApplyNeonLayout` (scale/position), но alpha = `arenaWeight`; базовый `neonArt` alpha = `1 − arenaWeight`. `arenaWeight` — `LevelAmbience.DirectorWeight` (см. п.2).
2. `LevelAmbience.UpdateDirectorState`/`ApplyDirectorAtmosphere`: после расчёта `directorWeight` дергать `ParallaxBackdrop.Active?.SetDirectorArenaWeight(directorWeight)` (или ParallaxBackdrop сам читает `BossPuppet.Active` в LateUpdate — меньше связей; тогда `weight` сглаживать внутри). Условие то же: `levelId=="cabinet" && BossPuppet.Active?.BossId=="boss.director"`; после `Die()` `Active=null` → вес 0 → возвращается `bg_cabinet` (как и затемнение).
3. **Затемнение при наличии арены**: текущая вуаль .74 + mist .20 + `ArtBrightness .80`/haze — для отдельной тёмной арены это, вероятно, перебор. Гейт: `bool hasArena = Art.Get("env/bg_director_arena", P.Center) != Art.Missing;` → `float shadeAlpha = hasArena ? 0.30f : 0.74f;` (число подобрать по 28_director; можно 0.25–0.40), mist оставить 0.10–0.20; синее/золотое свечение и синие угли — оставить. Если арена сама по себе светлее/темнее — тюнинг `DirectorShadeAlpha`/`DirectorMistAlpha`.
4. **fg**: `fg_cabinet.png` останется поверх (sorting 90). Если хотите отдельную рамку для арены — `fg_director_arena.png` (не входит в 9 fg); `BuildForeground` можно научить искать `env/fg_director_arena` при `id=="cabinet"`, иначе оставить `fg_cabinet`. В v1 — fg_cabinet.
5. **Не трогать**: тайлы/пол/коллайдеры/позиции босса и героя/камеру (arena — только живопись + свет); `ParallaxBackdrop` `ApplyNeonLayout` уже масштабирует по `cam.aspect`, так что 16:9-плитка закроет экран. Вход в бой/смерть/возврат — те же `Active`-переходы, что уже работают.
6. **Fallback**: файла нет → `arenaArt=null`, ветка = сегодняшняя (`bg_cabinet` + вуаль .74). Удаление файла = откат без правок кода. Проверка: 28_director — новая арена + синее/золотое; 27_cabinet (вне боя/после победы) — `bg_cabinet`; `verify_play`/смоук без изменений; `ShotRunner` кадры 27/28.

### 5.2 `env/door_portal.png` — новая живописная дверь/портал

**Ассет**: raw `source/batch3/door_portal_neon.jpg` → `env/door_portal.png`, **256×384**, `P.Base=(0.5,0)`, PPU 256 (1×1.5 мира; как `env/door`). Green-screen: key → trim alpha → fit inside 256×384, anchor bottom-center. Команда: `prepare_batch3.py plate --src .../door_portal_neon.jpg --target env/door_portal.png --fit contain` (авто: 256×384, contain); verify: `verify_batch3.py plate --target env/door_portal.png --source ...` (size, bottom gap ≤3, alpha bbox centered, coverage 5–95%, spill).
**Сейчас**: `Door.Build` (`Door.cs:79`) `Art.Get("env/door", P.Base)`, localScale 1.35; `TrialGate.Build` (`TrialGate.cs:46`) тот же `env/door`, scale (1.1,1.3). Других потребителей `env/door` нет.
**Что добавить**: общий helper (например, `static Sprite DoorSprite()` в `Door` или новый маленький `DoorArt`), использовать в обоих местах:
```csharp
static Sprite DoorSprite()
{
    Sprite portal = Art.Get("env/door_portal", P.Base);
    return portal != Art.Missing ? portal : Art.Get("env/door", P.Base);
}
```
`Door.cs:79` и `TrialGate.cs:46` → `DoorSprite()`. Условие простое: файл есть → новый; нет → старый `env/door`. **Не заменять `env/door.png`** (это откат и общий fallback). Масштабы/коллайдеры/портал-свечение оставить; после 28/02 проверить, что новая дверь не перекрывает подсказку и вписывается в проём (если арт шире/выше — править только `localScale` (1.35 → N) в `Door.Build`, `TrialGate` 1.1/1.3). Если нужны разные двери по биомам — позже: путь `env/door_portal_<biome>` через `BiomeTheme.BiomeFor(GameSession.CurrentLevel)` с fallback на `door_portal`; в Batch 3 — одна дверь.
**Fallback**: нет `door_portal.png` → старый `env/door`; удаление файла = откат. `TrialGate` использует ту же дверь (испытание); проверить 16_trial / 17_trial_gate / 09 (если шоты есть).

### 5.3 `posters/playbill_<ice|corridor|cabinet>.png` — новые программки

**Ассет**: raw `source/batch3/playbill_<id>_neon.jpg` → `posters/playbill_<id>.png`, **768×1024** (3:4). Референсы: `bg_<id>.png` + `posters/intermission.png` (ice) / `posters/voice.png` (corridor, cabinet). `prepare_batch3.py plate --src ... --target posters/playbill_ice.png` (авто 768×1024, `--fit trim` для green-screen; `--fit cover` для green-screen постера автоматически трактуется как trim); verify `plate`.
**Формат промпта (исправлено)**: в первой редакции docs/27 было «лист 3:4, высота ≈88%, ширина ≈63%» — при 2720×1530 это 1714×1346 = 4:3, а не 3:4. Art-inventory исправил 23:37 во всех 7 промптах (playbill_ice/corridor/cabinet + poster_v2_*): «высота ≈88% (≈1346 px), ширина ≈37–40% кадра (≈1010–1090 px; 3:4, вписана в центр 16:9)». Проверка: `plate` для green-screen постера делает key → trim alpha → вписать в 768×1024 по центру (cover-кроп не применяется); при корректном 3:4 coverage ≈99.9% и `verify_batch3.py plate` проходит; при 4:3 coverage упал бы до ~56% и verify бы FAIL.
**Сейчас**: `Playbill.Build` (`Playbill.cs:57`) берёт `Art.Get(PosterFor(titleKey), P.Center)`; `PosterFor` (98–131): foyer→kris, opera→richter, circus→bonnie, workshop→workshop, ice→intermission, иначе voice (corridor и cabinet → voice). `G` (Playbill) есть только на: foyer, opera, circus, workshop, ice, corridor (по 1). **В `cabinet.txt` символа `G` НЕТ (0)** → `playbill_cabinet.png` сам по себе в игре не появится; либо принять «на будущее», либо отдельно добавить `G` в cabinet (данные, вне этой задачи; учитывать смоук/коллинзы). `corridor` и `ice` — реально используются.
**Что добавить**: приоритет новых путей по `titleKey` с fallback на старую логику:
```csharp
static string PaintedPlaybillFor(string key)   // "" если нет
{
    if (key.Contains("ice")) return "posters/playbill_ice";
    if (key.Contains("corridor")) return "posters/playbill_corridor";
    if (key.Contains("cabinet")) return "posters/playbill_cabinet";
    return "";
}
// в Build():
Sprite poster = Art.Missing;
string painted = PaintedPlaybillFor(titleKey);
if (!string.IsNullOrEmpty(painted)) poster = Art.Get(painted, P.Center);
if (poster == Art.Missing) poster = Art.Get(PosterFor(titleKey), P.Center);
```
`PosterFor` можно оставить как fallback. Порядок проверок: ice/corridor/cabinet — до остальных (в текущем `PosterFor` ice проверяется после workshop; в новом helper — отдельно, конфликтов нет). `workshop` имеет titleKey `workshop.playbill.title`, `cabinet` — `playbill.cabinet.title` (если добавлять Playbill в cabinet). Размер листа: `targetHeight=1.12f` — от `poster.bounds.size.y`; 768×1024@256 → 3×4 мира → scale 0.28, ширина ~0.84; как раньше. Цвет листа `(0.90,0.86,0.80)`, frame `(0.32,0.22,0.15)`.
**Fallback**: нет `playbill_<id>.png` → старые `posters/intermission` / `posters/voice`. Удаление файла = откат. Проверка: 24_ice/25_black (playbill ice), 26_corridor, 27_cabinet; `verify_play` (смоук проверяет `Playbill` в foyer; логика foyer не меняется).
**Важно**: `Playbill` — не `PosterWall`; старые афиши на стенах ice/cabinet уже убраны в task-7. Новый `playbill_*` читается только из `Playbill.PosterFor`; на стены не попадёт.

### 5.4 Опционально: `posters/v2_<posterId>.png` (`v2_kris | v2_richter | v2_bonnie | v2_soulless`)

- Raw `source/batch3/poster_v2_<posterId>_neon.jpg` → `posters/v2_<posterId>.png` (`v2_kris`, `v2_richter`, `v2_bonnie`, `v2_soulless`), 768×1024, 3:4; арт, не заменяющий старые `posters/<id>.png`. В исходном коде **не используются**; принимать только если останется лимит.
- **История правки:** в первой редакции docs/27/queue (W5-06…09) цели были по локациям (`v2_foyer` для kris и soulless одновременно) — коллизия; art-inventory исправил 23:37: теперь цели по имени старой афиши, в queue добавлен `poster_id`. Наш `plate`/`verify plate` принимают `posters/v2_<любой id>.png`; актуальные имена — `v2_kris`, `v2_richter`, `v2_bonnie`, `v2_soulless`.
- Если решите включить — **opt-in** (не автоматически по наличию файла; иначе случайно активируются при копировании). Точки:
  - `PosterWall.PlacePoster` (`PosterWall.cs:151-158`): `basePath = "posters/" + spot.Id` → при `PosterV2` для `kris/richter/bonnie/soulless` (внимание: у `kris`/`bonnie` есть `_torn`; v2 задан только для `bonnie`, `kris` — отдельно решить, нужен ли `v2_kris_torn`; в очереди v2_kris без torn); использовать `posters/v2_<id>` с fallback на `posters/<id>`.
  - `TraderKris` (`:189-191`): reception: `posters/kris_torn`, `posters/richter`, `posters/bonnie` → v2 при include.
  - `Playbill.PosterFor`: foyer→kris, opera→richter, circus→bonnie, (workshop→workshop, ice→intermission...) → v2 при include.
  - `CutsceneDirector.endPoster` (`:108, 389`): `posters/workshop` — v2 workshopposter не входит в список (optional field absent).
  - `PosterReader` не зависит от картинки (только id/координаты).
- Рекомендация: **не включать** в этот цикл; после приёмки — отдельный маленький PR с флагом `const bool UsePosterV2 = true` (чтобы откат был одним значением) + verify_shots (02–05, 12–15, 24–25, 27–28, 29–30). Если флага нет — новые файлы просто лежат и ничего не ломают.
- `TraderKris` ресепшн использует `posters/kris_torn`; `v2_kris` без `_torn` не должен подменять torn-слот без новой torn-версии.

### 5.5 Сводка селекторов (что и где менять в следующем проходе)

| Ассет | Файл/строки | Условие | Fallback |
|---|---|---|---|
| `bg_director_arena` | `ParallaxBackdrop.cs` (`Build` 82, `ApplyNeonLayout` 143, `LateUpdate` ~290), `LevelAmbience.cs` (118–121, 748–807) | `id=="cabinet"` && `BossPuppet.Active?.BossId=="boss.director"` && `Art.Get("env/bg_director_arena") != Missing`; вес = `DirectorWeight` | `bg_cabinet` + вуаль .74 |
| `door_portal` | `Door.cs:79`, `TrialGate.cs:46` | `Art.Get("env/door_portal", P.Base) != Missing` | `env/door` |
| `playbill_ice/corridor/cabinet` | `Playbill.cs:57`, `PosterFor` 98–131 | `titleKey` содержит ice/corridor/cabinet && файл есть | старые posters (intermission/voice) |
| `v2_*` | `PosterWall.cs:151`, `TraderKris.cs:189`, `Playbill.cs:98`, `CutsceneDirector.cs:108,389` | opt-in флаг, НЕ по факту файла | старые posters |
| W1/W4 poses | — (код не меняется) | файлы в `poses/` + `body.png` (LoadBodyPoses) | Blender poses/body/proc |
| W3 anim | `PuppetRig.cs` (task-10, уже реализовано/в работе) | файлы в `anim/<clip>_NN.png` | poses → body |
| W2 fg | `ParallaxBackdrop.cs:191` (уже) | `env/fg_<id>.png` | нет fg; старые procedural — бэкап |

---

## 6. Скрипты: CLI, staging, backup

### 6.1 `prepare_batch3.py` (generic, dry-run, staging)

```text
poses  --sheet SRC --id ID [--names ...] [--rows 2 --cols 4] [--target-idle-h N] [--min-area 1200]
       [--absorb-radius N] [--out DIR] [--apply] [--dry-run]
fg     --src SRC --id ID [--key auto|green|alpha|none] [--width 2048 --height 1152] [--out DIR] [--apply] [--dry-run]
anim   [--src-dir DIR] [--clip clip=path ...] [--id player] [--target-idle-h N] [--scale F]
       [--min-area 1200] [--out DIR] [--apply] [--dry-run]
plate  --src SRC --target REL [--width W --height H] [--fit cover|contain|trim] [--key ...] [--out DIR] [--apply] [--dry-run]
```

- Default `--out` = `Tools/art_redesign/batch3_staging/`; staging повторяет структуру `characters/...`, `env/...`, `posters/...`.
- `--dry-run`: только расчёт/таблица; ни один файл/каталог не создаётся.
- `--apply`: сначала staging (если не dry-run), затем копия в `Assets/Game/Resources/Art/...` с бэкапом существующих файлов в `Tools/art_redesign/batch3_backup/apply_YYYYMMDD_HHMMSS/<relative>`. Печатает путь бэкапа.
- `anim`/hero: raw-имена по умолчанию — `HERO_RAW`; при иных именах — `--clip clip=path`. `--src-dir` сканирует дефолтный `source/batch3`.
- `plate`: авто-размеры: `env/bg_director_arena.png` 2048×1152 cover; `env/door_portal.png` 256×384 contain; `posters/*` 768×1024 (green-screen/RGBA → auto `trim`: key → trim alpha → fit inside по центру; непрозрачный full-bleed → cover). `contain` = trim alpha → fit inside → bottom-center (P.Base). `trim` — центр. Для background `cover` остаётся center-crop. `v2_<любой id>.png` допустим.
- `--absorb-radius`: только если в листе есть оторванные мелкие детали; по умолчанию 0 (как hero).
- `--min-area 1200`: компоненты меньше — искры/пыль; если персонаж мелкий, можно 800; если босс огромный — 1500–2500.

### 6.2 `verify_batch3.py` (read-only; exit 0 PASS / 1 FAIL)

```text
poses --id ID [--source SRC] [--target DIR] [--expect-idle-h N] [--names ...] [--rows 2 --cols 4] [--min-area 1200]
fg    --id ID [--source SRC] [--target FILE] [--allow-opaque]
anim  [--id player] [--target DIR] [--source-dir DIR] [--allow-missing-clips] [--min-area 1200]
plate --target REL [--source SRC] [--art-root DIR]
```

- `poses`: source (8 comps, green edges, no clipped components, enumeration) + target (names, body, RGBA, border, bottom gap, foot-centre, sizes, idle==body). На hero-эталоне: PASS 50 OK с `--source` / 46 OK без source.
- `fg`: source green + target 2048×1152 RGBA + alpha/spill/aperture + overscan & dim из `ParallaxBackdrop.cs`.
- `anim`: 7 клипов/counts/нумерация/размеры/alpha/центровка + опц. raw-листы (`--source-dir`). `--allow-missing-clips` — для поэтапной приёмки.
- `plate`: target в списке Batch 3, размер, alpha/opaque, для door — P.Base-якорь (bottom gap ≤3, центр), опц. source.
- `--art-root` (plate) — проверка staging-корня без Assets.

### 6.3 Правила `--apply` / бэкапа

- Никаких изменений `Assets` без `--apply`; staging можно смело генерировать и смотреть.
- Для poses: в бэкап уходят старые `poses/*.png` и `body.png` (папка может содержать старые Blender-файлы); новый `body.png` = новый idle.
- Для fg: старый `env/fg_<id>.png` (procedural) → бэкап; новый файл перезаписывает путь (meta сохраняется).
- Для anim: старые `anim/*` (если были) → бэкап.
- Для plate: старый target (например, если `door_portal` уже есть) → бэкап; `bg_director_arena`, `playbill_*` — новые файлы, бэкап не нужен.
- После `--apply`: дать Unity переимпортировать (или `verify_unity`/перезапуск), `verify_batch3`, `verify_play`, `verify_shots`.

---

## 7. Порядок работ, приоритеты, откат

### 7.1 Очередь волн

| # | Волна | Что | Когда | Stop/go |
|---|---|---|---|---|
| 0 | P0 | Приёмка текущего `final_board_phase2.jpg` / `hero_poses_sheet.jpg` → `FINAL_REVIEW_PHASE2_RETRO.md` (без Gemini) | до лимита | — |
| 1 | W1 | 6 boss 8-pose → `poses` | первым (главный приоритет, боссы) | verify poses PASS + визуальный 28/13/15/21/25/03; иначе не apply |
| 2 | W2 | 9 fg → `env/fg_<id>.png` | сразу за W1 (дёшево, 1 файл/локацию) | verify fg PASS + 16 кадров `verify_shots`; откат = restore procedural |
| 3 | W3 | 7 hero anim → `characters/player/anim` | после W2 | verify anim PASS + смоук; task-10 уже умеет fallback |
| 4 | W4 | 15 enemy 8-pose → `poses` | если остался лимит | как W1; можно частично (по ids) — независимы |
| 5 | W5 | arena bg, door, 3 playbills; опц. v2 | последним | требует мини-правок кода (селекторы §5); до правок — только staging/verify |

Почему так: W1/W4 дают максимальный визуальный эффект (боссы/враги — 100% экранного времени в бою), W2 — самый дешёвый прирост «сценности» и уже поддержан кодом, W3 — продолжение task-10 (29 кадров, герой), W4 — много ассетов (15 листов) при меньшем выигрыше, W5 — новые селекторы/данные (cabinet G) и не блокирует остальное. **Если лимит кончится после W2 — игра уже получает 6 новых боссов + 9 fg без единой правки runtime-кода.**

### 7.2 Rollback-матрица

| Что принято | Как откатить |
|---|---|
| poses (W1/W4) | скопировать `batch3_backup/apply_<ts>/characters/<id>/{poses/*.png,body.png}` обратно; **или** удалить новые poses (тогда `HasBodyPoses=false` → body.png + процедурный, старые Blender-poses — только если восстановить из бэкапа — они были заменены) |
| fg (W2) | скопировать `batch3_backup/apply_<ts>/env/fg_<id>.png` (procedural) обратно; либо удалить `env/fg_<id>.png` → слой просто пропадёт (ParallaxBackdrop: `Art.Missing → return`) |
| anim (W3) | удалить/переименовать `characters/player/anim` → task-10 fallback на poses/body (или restore бэкап, если был) |
| bg_director_arena (W5) | удалить `env/bg_director_arena.png` → селектор (по наличию) возвращает `bg_cabinet` + вуаль .74; `LevelAmbience` не менялся |
| door_portal (W5) | удалить `env/door_portal.png` → `DoorSprite()` возвращает `env/door` |
| playbill_* (W5) | удалить `posters/playbill_<id>.png` → `PosterFor` старый; старые posters не тронуты |
| v2-афиши | не подключены по умолчанию → просто удалить `posters/v2_*` (или выключить флаг) |
| селекторы кода (W5) | по одному флагу/условию на файл; не трогают данные/баланс; если не приняты — код можно не коммитить |

- `env/door.png`, старые `posters/*`, `env/bg_cabinet.png`, `env/fg_<id>_proc` — **никогда не перезаписываются** (кроме fg: новый fg кладётся на тот же путь после бэкапа; оригинал сохраняется в backup).
- Перед каждым `--apply` фиксировать `apply_<ts>`; в отчёте писать путь бэкапа.

### 7.3 Приёмочный чек-лист (после каждой волны)

1. `prepare_batch3.py ... --dry-run` → просмотр таблицы/stat; затем staging; `verify_batch3.py ...` (PASS); затем `--apply`; снова verify на target (Assets).
2. `verify_unity.ps1` (если менялись .cs — только W5), `verify_play.ps1` (смоук ~183 c; инварианты: WorldMap 9, bestiary ≥13/≥7, achievements ≥15), `verify_shots.ps1` (33 кадра).
3. Визуальный чек-лист:
   - W1: 28_director, 13_richter, 15_bonnie, 21_puppeteer, 25_black, 03_foyer_boss — новые позы, нет обрезанных дуг/ног, тень/размер как раньше.
   - W2: 01_tutorial, 02/03/04 foyer, 12/13 opera, 14/15 circus, 16_trial, 20 workshop, 24/25 ice, 26 corridor, 27/28 cabinet — fg-рама не перекрывает героя/босса/подсказки, центр прозрачный, края не «толстая чёрная рамка»; при перегибе — откат одного fg.
   - W3: idle loop, run loop, прыжок (jump→fall), dash, attack (02 в активном окне!), hit, death; стрельба/парирование/Heavy; убедиться, что выпад attack не уезжает под пол и не обрезан.
   - W5: 28_director (arena + без двойного затемнения; синее/золотое), 27_cabinet (вне боя), 16_trial + двери (door_portal), 24_ice (playbill ice), 26_corridor (playbill corridor), 27_cabinet (cabinet playbill — только если добавили G).
4. Записать результат в отчёт: что apply, путь бэкапа, PASS/FAIL, скриншоты.

---

## 8. Что уже проверено скриптами (без изменения Assets)

Все тесты — во временных каталогах/на чтение; репозиторий не менялся.

1. `python -m py_compile prepare_batch3.py verify_batch3.py` → OK.
2. `prepare_batch3.py poses --sheet Tools/art_redesign/source/hero_poses_8_neon.jpg --id player --dry-run`:
   - `sheet 2720x1530 | green_frac 0.756 | border 1.000 | corners 1.000`
   - `components: main=8 expected=8 small(<1200)=32`
   - `target idle height: 904 px (current Assets/.../player/body.png); content scale = 1.3333`
   - output sizes **совпали** с эталонными hero poses: idle 904×904, run1 1248×796, run2 994×781, jump 739×831, attack_windup 967×828, attack_strike 1820×764, hit 1038×863, death 1121×596. Dry-run ничего не записал.
3. Та же команда без `--dry-run` → temp staging: 8 poses + body.png; `verify_batch3.py poses --id player --source hero_poses_8_neon.jpg --target <temp>/characters/player/poses` → **PASS (50 OK, 0 fail, 0 warn)**; без `--source` — PASS (46 OK, 1 warn). Размеры файлов отличаются от эталонных на сотни байт (та же геометрия; 8-связность/сортировка), размерности идентичны.
4. `prepare_batch3.py fg --src Assets/.../env/bg_ice.png --id ice --dry-run`: `green_frac 0.000 ... key: none | output 2048x1152 RGBA | coverage 100% | spill 0` — проверка «пайплайн работает даже на не-green источнике»; это **не** настоящий fg, а smoke.
5. Синтетический green-screen fg (2720×1530, зелёный центр): `fg` → key green, 2048×1152, coverage 22.1%, centre 0.000 vs edge 0.600, spill 0; `verify_batch3.py fg` → **PASS (10 OK)**; overscan: min margin left 0.19 юнита; dim 25.6%.
6. Синтетические 7 hero-anim листов (2×2 / 3×2 / 2×2 / 3×1 / 3+2 / 2×1 / 3+2): `anim --src-dir <tmp>` → 29 кадров / 7 клипов; `verify_batch3.py anim --source-dir <tmp> --target <temp>/characters/player/anim` → **PASS (162 OK, 0 fail, 1 warn — нет body.png в staging)**. Проверены counts, NN, gaps, компоненты raw, border/foot/idle_00~900.
7. `prepare_batch3.py plate --src .../bg_ice.png --target env/bg_director_arena.png --dry-run` → 2048×1152 cover, key none; staging+verify `plate --art-root <tmp>` → PASS (6 OK).
8. `verify_batch3.py` читает константы `ParallaxBackdrop.cs`: Overscan 1.10, ForegroundOverscan 1.10, ForegroundDriftMul 1.20, MaxDriftX .85, MaxDriftY .30, ArtBrightness .80, HazeAlpha .07; dim 25.6%; overscan safe.
9. Синтетический green-screen постер (2720×1530, лист 3:4 в центре): `plate --target posters/playbill_ice.png --fit cover` → авто-переключение на `trim`, key green, 768×1024 RGBA, coverage 99.9%, spill 0; `verify_batch3.py plate --art-root <tmp> --source ...` → **PASS (7 OK)**. При неверном 4:3-листе coverage упал бы <80% → verify FAIL (защита от бага промпта).
10. `prepare_batch3.py`/`verify_batch3.py` после правок 23:30–23:40: `py_compile` OK; dry-run poses/fg/plate — OK.

---

## 9. Сверка с финальными `docs/27_GEMINI_PROMPT_PACK.md` + `gemini_queue.json` (23:25; правки 23:37)

**Статус: сверено.** docs/27 (293 КБ) и queue (330 КБ; 48 items = CTX 1 + P0 1 + 46 генерационных, 15 retry, `sendNow:false`) прочитаны; имена raw, target-пути, раскладки, счётчики и postprocess-команды совпадают с этим планом и скриптами. Артефакты: `sendNow:false` — ничего не отправлялось; `source/batch3/` ещё не создан (preflight: все 42 вложения существуют, отсутствует только эта папка — создать перед сохранением).

| Проверка | Результат |
|---|---|
| W1/W4 raw: `boss_<id>_poses8_neon.jpg`, `enemy_<id>_poses8_neon.jpg`; `--id boss_usher` / `--id usher` | ✅ совпадает; item-level команды = наш CLI |
| W1/W4 target: `characters/boss_usher/poses/…`, `characters/usher/poses/…` + `body.png` | ✅ совпадает (8 имён + body) |
| W2: `fg_<id>_neon.jpg` ×9 → `env/fg_<id>.png` 2048×1152 | ✅ совпадает; `--id tutorial` и т.д. |
| W3 raw: `hero_anim_{idle4,run6,jump4,dash3,attack5,hit2,death5}_neon.jpg` | ✅ совпадает с `HERO_RAW`; `jump` = 4 кадра 2×2 (00–01 взлёт/апекс, 02–03 падение), отдельного fall нет |
| W3 target: `characters/player/anim/<clip>_<NN>.png`; 4/6/4/3/5/2/5; FPS 12/12/12/15/–/12/12; attack по ActionPhase | ✅ совпадает с `ANIMATION_FRAME_SPEC.md` §5a и `HERO_COUNTS/HERO_TIMINGS` |
| W5-01 `bg_director_arena_neon.jpg` → `env/bg_director_arena.png` 2048×1152 | ✅ совпадает; `plate --fit cover`; ключ только на бой `boss.director`, `bg_cabinet` не трогать |
| W5-02 `door_portal_neon.jpg` → `env/door_portal.png` 256×384 P.Base PPU256; `Door.cs:79`, `TrialGate.cs:46` | ✅ совпадает; `plate --fit contain`; `env/door` fallback |
| W5-03…05 `playbill_<ice\|corridor\|cabinet>_neon.jpg` → `posters/playbill_<id>.png` 768×1024 | ✅ совпадает; `plate` auto-trim для green-screen |
| W5-06…09 `poster_v2_<id>_neon.jpg` → `posters/v2_{kris,richter,bonnie,soulless}.png`; `poster_id` в queue | ✅ **исправлено** (была коллизия v2_foyer; теперь по имени старой афиши); opt-in, по умолчанию не используются |
| `plate` для playbill/v2: в docs/27 команда `--fit cover` | ✅ наш `plate` для green/RGBA-постеров сам переключает `fit` на `trim` (key→trim alpha→fit 768×1024 по центру); для `bg_director_arena` cover остаётся center-crop; `door` — contain |
| 3:4-промпты W5-03…09: было «88%×63%» (4:3) | ✅ **исправлено** на «высота ≈88% (≈1346 px), ширина ≈37–40% (≈1010–1090 px)»; упоминаний 63% нет |
| `playbill_cabinet`: в `cabinet.txt` нет `G` | ⚠️ зафиксировано в docs/27/queue: `reserved:true`, `integration_note`, warnings. `playbill_ice`/`playbill_corridor` используются (G=1); для кабинета — принять «на будущее» или отдельно добавить `G` (данные; решить с lead) |
| P0: `final_board_phase2.jpg` + `hero_poses_sheet.jpg` → `FINAL_REVIEW_PHASE2_RETRO.md` | ✅ без генерации; сделать до лимита |
| v2 `_torn`: `v2_kris` без torn, `bonnie` torn-логика отдельно | ⚠️ остаётся решить только если включать v2 в игру; по умолчанию не подключено |
| `source/batch3/` | ⚠️ создать перед сохранением raw (в preflight отмечено) |

**Остаются открытыми (решения lead / следующего прохода, не блокируют W1–W4):**
- [ ] `bg_director_arena`: при наличии файла `LevelAmbience` снижает вуаль 0.74→~0.30–0.40; арена только на время боя (`BossPuppet.Active` / `DirectorWeight`), после смерти — `bg_cabinet`; см. §5.1.
- [ ] `door_portal`: подтвердить, что `env/door` остаётся fallback и `TrialGate` тоже использует `door_portal` (§5.2).
- [ ] `playbill_cabinet`: включать ли `G` в `cabinet.txt` (потребует проверки смоука/коллинзов); пока — `reserved` (§5.3).
- [ ] `v2`-афиши: не подключать по умолчанию; если включать — `PosterV2` флаг, `v2_kris_torn` отсутствует, `v2` маппинг на `PosterWall/TraderKris/Playbill` (§5.4).
- [ ] Остановка по лимиту: P0→W1→W2→W3→W4→W5; зафиксировать, на какой волне стоп.
- [ ] Если `fg_*` придёт уже 2048×1152 или готовой альфой — `fg`/key auto обработает (resize пропускается, alpha принимается).
- [ ] Если Gemini нарушит сетку/счётчики — `prepare/verify` покажет точное число компонент; лист не применять, а перегенерировать по retry-промпту из queue.

## 10. Риски и митигация

| Риск | Где ловится | Митигация |
|---|---|---|
| Лист не делится на 8 компонент (поза слилась/мелкие детали) | `prepare poses` падает с count; `verify poses` FAIL | НЕ принимать; `--min-area`/просить перегенерацию; `--absorb-radius` только для мелких оторванных деталей |
| Перепутаны позы/порядок | `verify` печатает 1..8 bbox; визуальный чек | сверить имена с `POSE_NAMES`; не apply при сомнении |
| Поехал масштаб/idle высота | `verify`: idle==body, `--expect-idle-h`; сравнение с эталоном | target = текущий body height; не менять `bodyNorm`; принять только после просмотра |
| Широкий attack_strike/дуга обрезана | `verify`: border alpha max, foot err, размер | `--min-area` не режет; проверить bbox края; попросить больше полей |
| Зелёная кайма/дырки | `verify fg`: spill ≤2%; poses: border/alpha | `key_green` despill; перегенерировать, если spill высокий |
| fg-рамка слишком тонкая/срезана overscan | `verify fg` overscan; визуал 02/14/24 | не принимать fg с тонкими краями; расширить рамку в промпте; не менять `ForegroundOverscan` без пересчёта |
| `make_foregrounds.py` перезапишет painted fg | запуск после W2 | не запускать; зафиксировать в чек-листе; бэкап procedural |
| Фоны/свет: новая арена + старая вуаль = перетемнение | 28_director | гейт `hasArena` → shade 0.30–0.40; тюнинг по скрину; fallback без файла = текущий вид |
| `playbill_cabinet` невидим | `G` в cabinet = 0 | принять «на будущее» или отдельно добавить Playbill; не ломать смоук |
| `door_portal` не вписывается в проём | 02/16/двери | `plate contain` (P.Base) + при необходимости localScale; `env/door` не трогать |
| Порча старых ассетов | apply-бэкап | всегда `--apply` (не ручной copy); проверить `apply_<ts>`; rollback-матрица §7.2 |
| Task-10 не успел/anim не готов | anim-файлы без loader | task-10 уже реализован/в работе; fallback на poses/body; проверять `HasBodyAnim`/`CurrentClip` в смоуке; при отсутствии — не класть anim или оставить как есть (не вредит) |
| Ошибка в именах/счётчиках (jumpfall, fall, attack_light) | `verify anim` FAIL | канон: idle/run/jump/dash/attack/hit/death; 4/6/4/3/5/2/5; NN=2 цифры, с 00; `jump_02/03` = fall |
| 4:3 вместо 3:4 в постерах; коллизия v2-целей | `verify plate` coverage 80–100%; queue preflight/ревью | уже исправлено art-inventory 23:37: ширина 37–40%, `v2_<posterId>`; `plate` авто-trim и проверка coverage ловят ошибку; при повторе — не применять |

---

## 11. Что НЕ делается в task-9

- Не меняется runtime-код (`PuppetRig`, `ParallaxBackdrop`, `LevelAmbience`, `Door`, `TrialGate`, `Playbill`, `PosterWall`, `CutsceneDirector`, `TraderKris`, `LevelBuilder`, `LevelSceneBaker`, `BiomeTheme`) и **Assets**.
- Не запускается Unity/Gemini/CUA; не отправляются промпты; `gemini_queue.json` не правится.
- Не принимаются ассеты сейчас; `batch3_refs/` (task-11) — только референсы, не runtime.
- W5-селекторы — это план следующего прохода; их правки описаны точными файлами/строками/условиями, но не внесены.

---

## 12. Быстрый справочник (что запускать)

```powershell
# W1 (6 boss) - повторить для boss_usher, boss_richter, boss_bonnie, boss_puppeteer, boss_black, boss_director
python Tools/art_redesign/prepare_batch3.py poses --sheet Tools/art_redesign/source/batch3/boss_richter_poses8_neon.jpg --id boss_richter --dry-run
python Tools/art_redesign/prepare_batch3.py poses --sheet Tools/art_redesign/source/batch3/boss_richter_poses8_neon.jpg --id boss_richter
python Tools/art_redesign/verify_batch3.py poses --id boss_richter --source Tools/art_redesign/source/batch3/boss_richter_poses8_neon.jpg --target Tools/art_redesign/batch3_staging/characters/boss_richter/poses
python Tools/art_redesign/prepare_batch3.py poses --sheet Tools/art_redesign/source/batch3/boss_richter_poses8_neon.jpg --id boss_richter --apply
# W2 (9 fg)
python Tools/art_redesign/prepare_batch3.py fg --src Tools/art_redesign/source/batch3/fg_ice_neon.jpg --id ice --dry-run
python Tools/art_redesign/prepare_batch3.py fg --src Tools/art_redesign/source/batch3/fg_ice_neon.jpg --id ice
python Tools/art_redesign/verify_batch3.py fg --id ice --source Tools/art_redesign/source/batch3/fg_ice_neon.jpg --target Tools/art_redesign/batch3_staging/env/fg_ice.png
python Tools/art_redesign/prepare_batch3.py fg --src Tools/art_redesign/source/batch3/fg_ice_neon.jpg --id ice --apply
# W3 (hero anim)
python Tools/art_redesign/prepare_batch3.py anim --dry-run
python Tools/art_redesign/prepare_batch3.py anim
python Tools/art_redesign/verify_batch3.py anim --id player --source-dir Tools/art_redesign/source/batch3 --target Tools/art_redesign/batch3_staging/characters/player/anim
python Tools/art_redesign/prepare_batch3.py anim --apply
# W4 (15 enemy) - как W1, --sheet enemy_<id>_poses8_neon.jpg --id <id>
# W5 (мир/пропсы; сначала staging/verify, потом apply; runtime-селекторы - отдельный мини-проход)
python Tools/art_redesign/prepare_batch3.py plate --src Tools/art_redesign/source/batch3/bg_director_arena_neon.jpg --target env/bg_director_arena.png --dry-run
python Tools/art_redesign/prepare_batch3.py plate --src Tools/art_redesign/source/batch3/door_portal_neon.jpg --target env/door_portal.png --fit contain
python Tools/art_redesign/verify_batch3.py plate --target env/bg_director_arena.png --source Tools/art_redesign/source/batch3/bg_director_arena_neon.jpg --art-root Tools/art_redesign/batch3_staging
python Tools/art_redesign/prepare_batch3.py plate --src Tools/art_redesign/source/batch3/playbill_ice_neon.jpg --target posters/playbill_ice.png
# финальная приёмка после всех apply
powershell -ExecutionPolicy Bypass -File Tools\verify_play.ps1
powershell -ExecutionPolicy Bypass -File Tools\verify_shots.ps1
```

**Главное правило:** staging → verify → `--apply` (с бэкапом) → verify на target → `verify_play`/`verify_shots` → отчёт с путём бэкапа. Никаких прямых копирований в Assets и никаких изменений `env/door.png` / старых `posters/*` / `bg_cabinet.png` / `fg_*_proc`.

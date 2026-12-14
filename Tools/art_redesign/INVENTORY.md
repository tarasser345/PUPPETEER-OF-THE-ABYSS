# PUPPETEERS OF THE ABYSS — арт-инвентаризация

**Задача:** shared task-1 (art-inventory). **Снимок:** 2026-12-14, 21:07–21:19 (Asia/Yekaterinburg), HEAD `f7673d8`.
**Область:** только чтение кода/доков/ассетов; записаны только `Tools/art_redesign/INVENTORY.md` и `Tools/art_redesign/notes/*`. Ассеты не менялись.
**Пути:** ниже — относительно корня `E:\PUPPETEERS OF THE ABYSS`. Префикс `Assets/Game/Resources/Art/` у спрайтов сокращён до `Art/` (например `Art/heads/head_usher.png` = `Assets/Game/Resources/Art/heads/head_usher.png`). Полный индекс 213 PNG — `Tools/art_redesign/notes/ASSET_INDEX.tsv`.

> ⚠ **Рабочее дерево меняется параллельно.** На 21:15–21:17, уже после HEAD, в `Assets/Game/Resources/Art/env/` появились `bg_foyer.png`, `bg_opera.png`, `bg_circus.png`, `bg_trial.png` (все 2048×1152), а `Assets/Game/Scripts/Level/ParallaxBackdrop.cs` изменён: новый режим «циклорама» берёт `env/bg_<id>` и закрывает кадр 16:9 (старый тайловый painted — fallback). Это **не входит в HEAD**; ниже основной срез — HEAD, а Δ рабочего дерева отмечена отдельно в §2.5. Список `bg_*` может продолжить расти.

## 0. TL;DR

1. **10 локаций** = `tutorial`, `arena`, `foyer`, `opera`, `circus`, `trial` (Акт I + сервисная `arena`) + `workshop` (Акт II) + `ice`, `corridor`, `cabinet` (Акт III). 10 ASCII-карт, 10 baked-prefab’ов, но LDtk-исходников только 6 (`tutorial, foyer, opera, circus, trial, workshop`); `arena, ice, corridor, cabinet` — без LDtk.
2. **7 боссов** (`boss.usher`, `boss.richter`, `boss.bonnie`, `boss.shadow`, `boss.puppeteer`, `boss.black`, `boss.director`). Собственные костюм+голова+оружие — у `boss.usher`, `boss.richter`, `boss.bonnie`, `boss.puppeteer` (у Рихтера и Бонни головы — старые `player/head_*`). `boss.black` = костюм `boss_richter` + голова `head_usher` + `usher_keycane`; `boss.director` = `boss_puppeteer` + `head_puppeteer` + `weapon_scissors`; `boss.shadow` = `shadow` + `head_player_final` + `player/blade`.
3. **13 записей бестиария**, но `EnemyKind` — 16. В бестиарий **не входят** три реально используемых вида: `Grunt`, `Executioner`, `Guard` (у них нет имён/локализации). `Dummy` в бестиарии есть, но `TrainingDummy.Create` не вызывается нигде — манекен в игре не спавнится.
4. **17 костюмных папок + базовый `player`** (104 PNG). Переиспользование: `Warden → foyer_guard`, `Judge → shadow`, `Executioner → foyer_porter`, `Guard → foyer_guard`, `Grunt → чужие костюмы по локации`; `boss.black → boss_richter`, `boss.director → boss_puppeteer`. В мастерской новых видов нет: `Grunt/Executioner/Guard` получают `workshop_apprentice/workshop_doll`.
5. **Не подключено:** `Art/heads/head_apprentice.png`, `Art/heads/head_doll.png`, `Art/weapons/weapon_hammer.png`, `Art/weapons/player_blade_v2.png`, `Art/env/seats.png`; `Art/env/painted_reception.png` — только fallback (сейчас `reception_back` есть); `Art/player/head_boss.png` — только fallback/легаси-ветка. **Активно используются легаси-головы** `player/head`, `player/head_staff`, `player/head_brute`, `player/head_richter`, `player/head_bonnie` и легаси-оружие `player/baton`, `player/blade`.
6. **`GameBalance.asset` не мигрирован под новые спрайты.** У 13 врагов в YAML старые `headSprite: player/head_staff|head_brute|head_boss` и `weaponSprite: player/baton`; `EnsureDefaults()` не перезаписывает непустые поля. Спасают `PuppetEnemy.UniqueHead()/UniqueWeapon()` (ставят новые головы/оружие 10 видам), но **Executioner фактически = `player/head_staff` + `player/baton`** (в коде-дефолте задуманы `player/head_brute` + `weapons/strongman_barbell` — не применяются). У `Strongman` голова — легаси `player/head_brute` (своей нет). **Guard** имеет `shield=true`, но `shieldSprite` пуст, а авто-подстановка `warden_towershield` есть только у `Warden` → у Guard рисуется серый fallback `Art.Solid`.
7. **Покрытие фонов:** 6 painted-файлов на 10 локаций: `painted_backstage` (tutorial, arena, corridor), `painted_foyer` (foyer, cabinet), `painted_trial` (trial, ice), `painted_opera`, `painted_circus`, `painted_workshop`. Акт III новых PNG не имеет — тинт + `LevelAmbience`. В рабочем дереве WIP-циклорамы уже добавлены для foyer/opera/circus/trial.
8. **Афиши:** 12 PNG (10 листов + `kris_torn`, `bonnie_torn`). `PosterWall` — 9 мест в Фойе, 3 в Опере, 3 в Цирке, 3 в `ice`, 2 в `cabinet`; в `corridor` PosterWall **не создаётся** (в docs/23 секция C названа «коридор афиш» — расхождение). `kris` в PosterWall не висит (ушёл в программку Фойе и раму ресепшена); `workshop` — после Бонни, `voice` — после испытания.
9. **UI — почти полностью процедурный uGUI + TMP** (без PNG): HUD/пауза/магазин/меню Кристиана/архив/карта/лор/достижения. Из картинок только `Art/ui/frame.png`, `Art/ui/heart_0..4.png`, `Art/fx/vignette.png`, `Art/env/curtain.png` (занавес смерти). Титульного экрана/портретов/иконок архива и реликвий нет.
10. **Попутные расхождения (не арт):** после Рихтера дверь Фойе по-прежнему `next: opera` (двери с `next: circus` в ASCII нет; `GoToLevel("circus")` есть только в смоуке) — маршрут Фойе→Цирк дверьми статически не подтверждается; `arena` — легаси-сцена (`02_Arena.unity`, `next: end`), не на карте, вне маршрута. См. §11.

### Счётчики (HEAD)

| Что | Кол-во |
|---|---:|
| Локации / ASCII-карты / baked-prefab / LDtk | 10 / 10 / 10 / 6 |
| Боссы (`BossBalance`) | 7 |
| `EnemyKind` / записей бестиария | 16 / 13 |
| Костюмные папки (+player) / PNG костюмов | 17 (+player) / 104 |
| Головы: новые `Art/heads` / легаси `Art/player/head*` | 15 / 6 |
| Оружие: `Art/weapons` / легаси `player/blade`, `player/baton` | 18 / 2 |
| Афиши (10 + 2 torn) / трофеи / UI / FX / props / env(HEAD) / npc / player | 12 / 7 / 6 / 6 / 2 / 22 / 1 / 16 |
| **Всего PNG в HEAD** (в рабочем дереве на 21:19 — 213: +4 `bg_*`) | **209** |

## 1. Методика и «слои правды» (важно для чтения таблиц)

Прочитаны: `docs/12_STORY.md`, `13_POSTERS.md`, `15_ENEMIES.md`, `17_LEVELS.md`, `18_COSTUMES.md`, `20_HEADS_WEAPONS.md`, `21_ACT2.md`, `22_RECEPTION_REDESIGN.md`, `23_ACT3_FINALE.md`, `24_IDEAS_ROUND2.md`, `03_ART_PIPELINE.md`, `09_ART_BLENDER.md`, `README.md`; код `PuppetCostume/PuppetRig/PlayerController`, `EnemyBalance/BossBalance/GameBalance(.cs+.asset)`, `PuppetEnemy`, `BossPuppet`, `ChandelierMimic`, `TrainingDummy`, `LevelCatalog/LevelBuilder/ParallaxBackdrop/PosterWall/Playbill/TraderKris/LevelAmbience/CurtainProp/ShadowSecret/TrialArena/Door`, `GameBootstrap/CutsceneDirector/LightingRig/Art/Palette`, `Hud/BestiaryPanel/WorldMap/KrisMenu`, `LevelSceneBaker/BuildGame/ShotRunner`; ассеты и ASCII-карты просчитаны скриптом; staging-манифесты (`Tools/staging/*`).

Порядок применения данных на рантайме (отсюда «факт» в таблицах):
1. `Balance.Current` грузит `Assets/Game/Resources/Data/GameBalance.asset`, затем `EnsureDefaults()` **добавляет только отсутствующие** виды/боссов (существующие записи не перезаписывает).
2. `PuppetEnemy.Setup` берёт `headSprite/weaponSprite/tint/scale/shield/...` из ассета; затем **переопределяет** голову/оружие через `UniqueHead(kind)` / `UniqueWeapon(kind)` (`PuppetEnemy.cs:151–194`, 253–289); `Warden` получает `weapons/warden_towershield`, если `shieldSprite` пуст.
3. Костюм: `EnemyBalance.costumeId` пуст у всех → `PuppetCostume.ForEnemy(kind, levelId)`; у боссов — `ForBoss(bossId)` (у `boss.director` в ассете явно `boss_puppeteer`).
4. `PuppetRig.Create`: если папка костюма существует (`torso.png`), тинт сбрасывается в **белый** (`PuppetRig.cs:73–102`); исключение — `boss.black`/`boss.director`: им после создания вызывается `rig.SetTint(tint)` (`BossPuppet.cs:258–261`). Поэтому `tint` из `EnemyBalance`/`BossBalance` у костюмированных персонажей **не виден** (в таблицах отмечено). `Trainee` (костюм `player`) и fallback-случаи тинт получают.
5. Части тела: `PuppetRig.ResolvePart` — полный путь (`heads/...`, `weapons/...`) грузится напрямую; короткие (`torso`, `arm_*`, `leg_*`, `foot`, `scarf`) — из `Art/costumes/<costumeId>/`, иначе из `Art/player/`. `withScarf=false` у всех, кроме `boss.shadow`, `boss.puppeteer`, `boss.director`; `foyer_mirror` и `shop` не имеют своего `scarf.png` (и у mirror шарф отключён `NoScarf`).
6. `BossPuppet`: `BossHeadSprite`/`BossWeaponSprite` (`BossPuppet.cs:189–241`), `headScale=1.15`, масштаб — из `BossBalance.scale`; `withScarf = costumeId==Shadow || costumeId==BossPuppeteer`.
7. PPU: `Art.Ppu = 256` по умолчанию; painted-фон в HEAD — `Art.Get(..., P.Center, 64f)` (1024² = 16×16 юнитов, тайлится `SetTiled(w=Width+12, h=Height+8)`); `env/spikes` — PPU 64; `reception_back/desk` — PPU 170.6667 (12×6 юнитов); `painted_reception` (fallback) — PPU 128. Новые `bg_*` (WIP) — 2048×1152, рисуются `Simple` под камеру 16:9.

## 2. Локации — 10

### 2.1 Идентичность, роль, фон

| id | Название RU / EN (level.*; карта) | Роль в сюжете | W×H · camera | Painted-фон (HEAD → fallback) | Доминанта |
|---|---|---|---|---|---|
| `tutorial` | ЗА КУЛИСАМИ / BEHIND THE CURTAIN; титул «ЗАКУЛИСАМИ · ПЕРВЫЙ ВЫХОД»; карта: СКЛАД / THE STOCKROOM | Пролог Акта I; обучение, 9 зон; старт новой игры; D→foyer | 108×20 · 6.8 | `painted_backstage` (1024², 64 PPU), tint по умолчанию | тёмный серо-бирюзовый, золотые искры |
| `arena` | ПУСТАЯ СЦЕНА / THE EMPTY STAGE (только `level.arena`; на карте отсутствует) | Вне сюжета: легаси-сцена (`02_Arena.unity`), тренировка/съёмка; D→end | 84×22 · 7.4 | `painted_backstage` | как tutorial |
| `foyer` | ФОЙЕ / THE FOYER; титул «ФОЙЕ · КАССА И ЛОЖИ»; варианты `level.foyer_restored/_relic/_finale/_trial` | Хаб Акта I; босс Кристиан; после победы — Кристиан-торговец, меню/магазин/книга/архив/трофеи/поклон; Q→trial, X→end (после Бонни) | 140×20 · 7.4 | `painted_foyer` (1024²; WIP: `bg_foyer` 2048×1152) | графит + бордо + латунь; тёплые арки, красные портьеры |
| `opera` | ОПЕРНЫЙ ТЕАТР / THE OPERA THEATRE (карта: ОПЕРА / THE OPERA) | Босс Рихтер; реликвия Монокль; секрет «Ложа для глухих» (V×4); 2 люстры-обманки; D→foyer | 160×22 · 7.8 | `painted_opera` (WIP: `bg_opera`) | бордо/вино, тёмный красный бархат, слоновая кость |
| `circus` | ЦИРК / THE CIRCUS; титул «ЦИРК · БИЛЕТ В НИКУДА» | Босс Бонни — финал Акта I; реликвия Билет; секрет «Клетка без номера» (V×3); D→foyer | 150×20 · 7.6 | `painted_circus` (WIP: `bg_circus`) | винно-пурпурный купол, бордо, тёплые прожекторы |
| `trial` | КОМНАТА ИСПЫТАНИЙ / THE TRIAL ROOM (карта: ИСПЫТАНИЕ / THE TRIAL) | Необязательное испытание (3 волны, 150 душ), доступ по моноклю (Q в Фойе); нужно для истинной концовки | 64×18 · 7.2 | `painted_trial` (WIP: `bg_trial`) | холодный тёмно-синий/серый камень, тусклое золото |
| `workshop` | КУКОЛЬНАЯ МАСТЕРСКАЯ / THE PUPPET WORKSHOP (карта: МАСТЕРСКАЯ / THE WORKSHOP) | Акт II; 7 секций, 11 врагов, босс Кукловод; D→end2 | 150×22 · 7.4 | `painted_workshop` (1024×512, 64 PPU) | тёплая сепия/оливково-коричневый, латунь, воск |
| `ice` | ЛЕДОВЫЙ ДВОРЕЦ / THE ICE PALACE | Акт III; босс Мистер Блэк, реликвия Очки; 3 чекпоинта, 12 врагов, 9 шипов; D→corridor | 160×24 · 7.6 | `painted_trial` + `PaintedTint` (0.62,0.80,1.00) → холодный синий; доп. слой `env/backdrop` (h 9, α .20) | индиго/холодный синий, бело-голубой лёд, снег |
| `corridor` | КОРИДОР ВОЗВРАЩЕНИЯ / THE CORRIDOR OF RETURN | Акт III; элитная стража (9), без босса; D→cabinet | 120×20 · 7.2 | `painted_backstage` + tint (0.76,0.64,0.54); слой `env/curtain` (2.4, α .35) | тёплый коричневый сумрак, бронза |
| `cabinet` | КАБИНЕТ / THE CABINET; титул «КАБИНЕТ · ФИНАЛ» | Акт III, финал; 0 обычных врагов и 0 шипов; босс `boss.director`; после победы — финальная сцена → tutorial | 60×20 · 7.4 | `painted_foyer` + tint (1.00,0.80,0.50); слой `env/curtain` (2.4, α .32) | золото/янтарь, бордо-дорожка, свечи |

### 2.2 Население, декор и объекты

Счётчики — из ASCII-карт (HEAD): `C` портьера, `p` колонна, `w` гардероб, `T` стол/стойка, `z` люстра, `r` канат, `o` световое пятно. `S` — интерактивный софит, `V` — срезаемый занавес (CurtainProp), `L` — чекпоинт-софит, `^` — шипы, `m` — маятник, `W` — TrialArena, `Q` — TrialGate, `Y` — BowSpot, `N` — TraderKris, `G` — Playbill, `K/R/B` — боссы, `D` — дверь, `X` — финальная дверь Акта I, `1–9` — зоны обучения.

| id | Враги (ASCII + засады/волны) | Босс | Декор (C/p/w/T/z/r/o) | Объекты (L, S, V, ^, прочее); дверь | PosterWall |
|---|---|---|---|---|---|
| `tutorial` | Grunt×1 (`a`), Trainee×1 (`d`) | — | C2 p2 w1 z3 r4 o4 | L2, S2, V1, ^3; зоны 1–9; D→foyer | — |
| `arena` | Grunt×2 (`a`), Executioner×1 (`b`) | — | C4 o4 | L1; D→end | — |
| `foyer` | Usher×2 (`a`), Porter×2 (`b`), Guard×2 (`g`) + **Mirror×1** (засада, кол. 90) | `boss.usher` (K) | C5 p3 w1 T1 z5 r5 o4 | L4, S5, V1, ^3; Q, Y, X, G, N; D→opera | **9 мест**: 7 базово; `workshop` (после Бонни), `voice` (после испытания) |
| `opera` | Violinist×3 (`a`), Conductor×1 (`b`), Guard×2 (`g`) + **Chandelier×2** (засады, кол. 54 и 118) | `boss.richter` (R) | C4 p3 w2 z6 r3 o4 | L3, S4, V4, ^3; G; D→foyer | 3: richter, box13, workshop* |
| `circus` | Juggler×2 (`a`), Strongman×1 (`b`), Clown×2 (`g`); m×2 | `boss.bonnie` (B) | C4 p3 w2 z5 r4 o5 | L3, S4, V3, ^14, m2; G; D→foyer | 3: bonnie_torn, shadow, bow |
| `trial` | Волны: **[Grunt×2] → [Warden + Usher] → [Judge + Violinist]** (статичных нет) | — | C2 p2 z2 r2 o2 | W (TrialArena), L2, S2, ^4; D→foyer | — |
| `workshop` | Grunt×3 (`a`), Executioner×4 (`b`), Guard×4 (`g`) | `boss.puppeteer` (K) | C3 p7 w2 T4 z8 r7 o7 | L3, S4, V2, ^14; G; D→end2 | — |
| `ice` | Grunt×6 (`a`), Executioner×2 (`b`), Guard×4 (`g`) | `boss.black` (K) | C8 p10 w7 T6 z19 r7 o9 | L3, S2, ^9; G; D→corridor | 3: workshop*, shadow, voice* |
| `corridor` | Executioner×4 (`a`), Judge×2 (`b`), Warden×3 (`g`); m×1 | — | C5 p7 w6 T5 z15 r5 o5 | L2, S1, ^6, m1; G; D→cabinet | — (см. §11) |
| `cabinet` | — | `boss.director` (K) | C4 p5 w3 T3 z10 r2 o4 | L1, S2; **двери нет** (`next: end3` в заголовке не используется) | 2: workshop*, voice* |

`*` — условные места: `workshop` появляется после `BonnieDefeated`, `voice` — после `TrialCleared`. `PosterWall.Create` вообще не обрабатывает `tutorial`, `arena`, `trial`, `workshop`, `corridor` (return).

### 2.3 Акт III: окружение без новых ассетов (HEAD)

`LevelAmbience` существует только для `ice`, `corridor`, `cabinet` (`LevelAmbience.cs:83–101`): camera-space tint + **процедурная** виньетка (PNG-файла нет), частицы из `fx/glow`, мир-свет `Light2D`, декор из существующих спрайтов.

| | `ice` | `corridor` | `cabinet` |
|---|---|---|---|
| Тинт/виньетка | tint (0.24,0.40,0.85, .085); виньетка (0.02,0.05,0.12,.55) | tint (0.60,0.40,0.20,.055); виньетка (0.03,0.02,0.01,.66) | tint (0.85,0.52,0.18,.070); виньетка (0.07,0.04,0.02,.52) |
| Частицы (fx/glow) | 108 (22 крупных + 86 мелких, снег/иней) | 58 (пыль, тёплые) | 66 (угли/искры) |
| Свет / glow | 7 северных сияний, 7 холодных точек, арка, свечение арены | 5 тёплых точек + 3 косых луча | 5 тёплых точек, 3 канделябра, рампа |
| Декор из имеющегося | 16 кластеров кристаллов (`env/spikes`), 14 сталактитов, 5 висящих кукол, ледяная арка (2 `env/pillar` + `env/curtain`) | 5 кукол, 4 шестерни | 4 портьеры, 3 канделябра, 4 шестерни, 2 куклы, красная дорожка (`env/curtain`+`env/plank`), рампа |
| Доп. слой фона | `env/backdrop` (h 9, α .20) | `env/curtain` (h 2.4, α .35) | `env/curtain` (h 2.4, α .32) |

### 2.4 Δ рабочего дерева на 21:19 (НЕ HEAD)

- Добавлены `Art/env/bg_foyer.png`, `bg_opera.png`, `bg_circus.png` (21:15) и `bg_trial.png` (21:17) — 2048×1152 (16:9), ~3.8–4.0 МБ, с `.meta`; все **untracked**.
- `Assets/Game/Scripts/Level/ParallaxBackdrop.cs` изменён (mod): для локации ищется `Art/env/bg_<id>`; если найден — рисуется один `Simple`-спрайт под камерой (`PaintedBackdropNeon`, overscan 1.10, мягкий ограниченный параллакс ±0.85/±0.30), без тинта и без старого слоя; `arena` берёт `bg_tutorial` (файла пока нет → откат на legacy). Иначе — прежний `BuildLegacy` (`painted_*` + tint + слой).
- Следствие: в текущем рабочем дереве `painted_foyer/painted_opera/painted_circus/painted_trial` для этих 4 локаций уже **fallback**; `ice` и `cabinet` по-прежнему на `painted_trial`/`painted_foyer` с тинтом (своих `bg_*` пока нет). `env/backdrop/curtain` доп. слои для 4 локаций отключаются, пока есть `bg_*`.
- На 21:19 в рабочем дереве изменены также все 10 `Assets/Game/Resources/Levels/baked/*.prefab` (перепечены под новые фоны; в HEAD — прежние). `Tools/art_redesign/{source,processed,preview,prepare_backgrounds.py,...}` — рабочая зона фонового агента/лида, не моя; я её не трогал. Файл `processed/env/bg_opera.png` в момент проверки был 0 байт (копирование в процессе), при этом `Assets/.../env/bg_opera.png` — валидный 2048×1152.

## 3. Боссы (7)

| id | Имя RU / EN | Локация (спавн) | Костюм | Голова | Оружие | scale; тинт | Уникальность силуэта | Канон (что обещано) |
|---|---|---|---|---|---|---|---|---|
| `boss.usher` | АДМИНИСТРАТОР КРИСТИАН / ADMINISTRATOR CHRISTIAN | `foyer` (K), 60 HP / 20 душ, style 0 | `boss_usher` (свой) | `heads/head_boss` | `weapons/boss_usher_bell` | 1.12; tint не применяется (костюм→белый) | **да**: свой костюм+голова+оружие | швейцар-администратор, зеркало героя; после нитей — друг/торговец с голубыми глазами (12_STORY §2; 13) |
| `boss.richter` | РИХТЕР, ХРАНИТЕЛЬ ТЕАТРА / RICHTER, KEEPER OF THE THEATRE | `opera` (R), 70 HP / 30, style 1 | `boss_richter` (свой) | `player/head_richter` (легаси Blender) | `weapons/boss_richter_baton` | 1.06; tint не применяется | **да** (свой костюм+оружие; голова легаси) — но **не гигант**: 1.06 | гигант во фраке, цилиндр, монокль, красные глаза; хранитель партитуры; реликвия «Разбитый монокль» (12_STORY §2) |
| `boss.bonnie` | ОМЕРЗИТЕЛЬНЫЙ БОННИ / THE VILE BONNIE | `circus` (B), 80 HP / 40, style 2 | `boss_bonnie` (свой) | `player/head_bonnie` (легаси) | `weapons/boss_bonnie_popper` | 0.95; tint не применяется | **да** (костюм+оружие; голова легаси); **меньше героя** (0.95) | гигантский клоун, красный нос, шарики-звери; реликвия «Билет в никуда», нос — символ (12_STORY §2) |
| `boss.shadow` | ТЕНЬ ЗА СОФИТАМИ / THE SHADOW BEHIND THE SPOTLIGHTS | секрет: после выключения **всех** софитов (`ShadowSecret.Check`), не в карте; 45 HP / 25, style 2 | `shadow` (общий с Judge) | `heads/head_player_final` (свой; названа «маска героя») | `player/blade` (default `BossWeaponSprite`) | 1.08; tint (0.32,0.30,0.42) **не применяется**; шарф вкл. | **частично**: свой костюм+голова, оружие чужое | «Она выходит, когда гаснет последний софит…» (12_STORY §5 И7; 24 §8: только текст, без новых моделей). Bestiary: display-локация foyer |
| `boss.puppeteer` | КУКЛОВОД / THE PUPPETEER (титул: РЕЖИССЁР · ЗАКАЗЧИК / THE DIRECTOR · THE CLIENT) | `workshop` (K), 90 HP / 60, style 1 | `boss_puppeteer` (свой, +scarf) | `heads/head_puppeteer` (свой) | `weapons/weapon_needle` | 1.12; tint не применяется | **да**: свой костюм+голова+игла, шарф-нити | Кукловод/Мастер: чёрный викторианский плащ, цилиндр, жёлтые глаза, улыбка; заказчик; финал Акта II (12_STORY §1; 21_ACT2; 23) |
| `boss.black` | МИСТЕР БЛЭК / MR. BLACK (титул: ХОЗЯИН ДВОРЦА / THE HOST OF THE PALACE) | `ice` (K), 70 HP / 45, style 2 | **`boss_richter`** | **`heads/head_usher`** | **`weapons/usher_keycane`** | 1.10; **тинт применён**: (0.55,0.64,0.84) холодный | **нет**: костюм Рихтера, голова и трость Швейцара; только тинт/масштаб | «Хозяин дворца», ледяной дуэлянт, хранит Очки; «в ледяных кулисах распоряжается чужим отражением» (23 §3; bestiary) |
| `boss.director` | КУКЛОВОД · ИСТИННАЯ ФОРМА / THE PUPPETEER · TRUE FORM (титул: РЕЖИССЁР БЕЗ МАСКИ / THE DIRECTOR UNMASKED) | `cabinet` (K), 120 HP / 100, style 2 | **`boss_puppeteer`** (явно в ассете) | **`heads/head_puppeteer`** | **`weapons/weapon_scissors`** | 1.18; **тинт применён**: (1.00,0.88,0.62) золотой | **частично**: костюм и голова Кукловода, свои ножницы + тинт/масштаб | «Истинная форма», режиссёр без маски; финальная агрессия; «сцена, которая играет себя» (23 §3; bestiary) |

Дополнительно: `Judge` (`EnemyKind.Judge`, 48 HP) в бестиарии помечен как **мини-босс** (3-я волна `trial`, `corridor`), но это `PuppetEnemy`, не `BossPuppet`. `ChandelierMimic` — элитный враг-засада. `BossPuppet.Spawn` вызывается только для 7 id выше. Все боссы — один `PuppetRig` (общий скелет/пропорции, `headScale=1.15`); «уникальность» = текстуры костюма/головы/оружия + масштаб/тинт. Ни одной отдельной боссовой модели/анимации/арены-арта нет.

## 4. Враги

### 4.1 Все 16 `EnemyKind` — фактический вид в игре

«Имя» — из бестиария (`bestiary.enemy.*`), для Grunt/Executioner/Guard/имени в бестиарии нет — рабочее из docs (02/10); «бест.» — есть ли запись в `BestiaryPanel` (13 записей).

| `EnemyKind` (kind) | Имя RU / EN | бест. | Костюм (факт) | Голова (факт) | Оружие (факт) | Где встречается (× — из ASCII/волн/засад) | HP / души |
|---|---|:--:|---|---|---|---|---|
| `Grunt` (0) | «громила» / Grunt *(рабочее)* | — | `foyer_usher`; в opera `opera_violinist`, в circus `circus_juggler`, в workshop `workshop_apprentice` | `player/head_staff` | `player/baton` | tutorial 1; arena 2; foyer 2; opera 3; circus 2; workshop 3; ice 6; trial волна 1 (2) | 16 / 1 |
| `Executioner` (1) | «экзекутор» / Executioner *(рабочее)* | — | `foyer_porter`; в workshop `workshop_doll` | `player/head_staff` (легаси!) | `player/baton` (легаси!) | arena 1; workshop 4; ice 2; corridor 4 | 32 / 3 |
| `Dummy` (2) | МАНЕКЕН «СТОЙКА» / THE TRAINING DUMMY | ✓ | — | — | — | **нигде**: `TrainingDummy.Create` не вызывается; `d` в tutorial → Trainee; `arena.rack_dummy` — только запись | — |
| `Guard` (3) | «Бутафор-щитоносец» / Guard *(рабочее)* | — | `foyer_guard`; в workshop `workshop_doll` | `player/head_staff` | `player/baton`; щит — **серый `Art.Solid`** (shieldSprite пуст) | foyer 2; opera 2; circus 2; workshop 4; ice 4 | 26 / 4 |
| `Usher` (4) | КЛЮЧНИК-ШВЕЙЦАР / THE KEY USHER | ✓ | `foyer_usher` | `heads/head_usher` | `weapons/usher_keycane` | foyer 2; trial волна 2 (1) | 20 / 2 |
| `Porter` (5) | НОСИЛЬЩИК С ТЕЛЕЖКОЙ / THE LUGGAGE PORTER | ✓ | `foyer_porter` | `heads/head_porter` | `weapons/porter_suitcase` | foyer 2 | 24 / 2 |
| `Conductor` (6) | ДИРИЖЁР «МЭТР ТАКТ» / THE CONDUCTOR · MASTER BEAT | ✓ | `opera_conductor` | `heads/head_conductor` | `weapons/conductor_baton` | opera 1 | 22 / 4 |
| `Violinist` (7) | СКРИПАЧ «ПЕРВАЯ СКРИПКА» / THE VIOLINIST · FIRST CHAIR | ✓ | `opera_violinist` | `heads/head_violinist` | `weapons/violinist_bow` | opera 3; trial волна 3 (1) | 18 / 2 |
| `Juggler` (8) | ЖОНГЛЁР «ТРИБЛЬ» / THE JUGGLER · TRIPLE | ✓ | `circus_juggler` | `heads/head_juggler` | `weapons/juggler_pin` | circus 2 | 18 / 2 |
| `Strongman` (9) | СИЛАЧ «ШТАНГА» / THE STRONGMAN · BARBELL | ✓ | `circus_strongman` | `player/head_brute` (легаси; своей нет) | `weapons/strongman_barbell` | circus 1 | 34 / 4 |
| `Clown` (10) | КЛОУН-ХЛОПУШКА «ПИСТОН» / THE CLOWN · PISTON | ✓ | `circus_clown` | `heads/head_clown` | `weapons/clown_popper` | circus 2 | 16 / 2 |
| `Warden` (11) | СМОТРИТЕЛЬ АРЕНЫ / THE ARENA WARDEN | ✓ | **`foyer_guard`** (чужой) | `heads/head_warden` | `weapons/warden_mace` + `weapons/warden_towershield` (auto) | corridor 3; trial волна 2 (1) | 38 / 8 |
| `Judge` (12) | СЛЕПОЙ СУДЬЯ / THE BLIND JUDGE | ✓ | **`shadow`** (чужой) | `heads/head_judge` | `weapons/judge_gavel` | corridor 2; trial волна 3 (1) | 48 / 12 |
| `Trainee` (13) | СПОТЫКАЮЩИЙСЯ СЛУЖКА / THE STUMBLING SERVANT | ✓ | `player` | `heads/head_trainee` | `player/baton` | tutorial 1 | 12 / 1 |
| `Mirror` (14) | ЗЕРКАЛЬНЫЙ ДВОЙНИК / THE MIRROR DOUBLE | ✓ | `foyer_mirror` (без шарфа) | `player/head` | `player/blade` | foyer: засада ×1 (кол. 90, пока `!BossDefeated`) | 28 / 3 |
| `Chandelier` (15) | ЛЮСТРА-ОБМАНКА «ПОГАСШАЯ» / THE CHANDELIER TRAP · EXTINGUISHED | ✓ | `opera_chandelier` | `heads/head_chandelier` | `weapons/chandelier_chain` | opera: 2 `ChandelierMimic` (кол. 54, 118) → после падения `PuppetEnemy` Chandelier | 30 / 4 |

### 4.2 Что важно знать про врагов

- **Бестиарий (13)** = Usher, Porter, Mirror, Conductor, Violinist, Chandelier, Juggler, Strongman, Clown, Warden, Judge, Trainee, Dummy. Реально используются 15 видов; бестиарий не содержит Grunt, Executioner, Guard → их убийства не попадают в счётчики (`BestiaryPanel.EnemyIdFor` → пустая строка). `Dummy` — наоборот, есть в бестиарии, но не спавнится.
- **Числа ассета** (HP/души) — см. таблицу; `scale`: Grunt 1.0, Executioner 1.22, Guard 1.1, Usher 1.0, Porter 1.15, Conductor 1.12, Violinist 0.98, Juggler 1.0, Strongman 1.3, Clown 0.88, Warden 1.2, Judge 1.25, Trainee 0.95, Mirror 1.0, Chandelier 1.1. `headScale` у всех 1.0 (дефолтное 1.05 у Strongman в `GameBalance.cs` в ассет не попало).
- **Ассет vs код:** в `Assets/Game/Resources/Data/GameBalance.asset` у врагов: Grunt `player/head_staff`+`player/baton`; Executioner `player/head_staff`+`player/baton`; Guard `player/head_staff`+`player/baton`, `shield:1`; Usher `player/head_staff`+`player/baton`; Porter `player/head_brute`+`player/baton`; Conductor `player/head_boss`+`player/baton`; Violinist `player/head_staff`+`player/baton`; Juggler `player/head_staff`+`player/baton`; Strongman `player/head_brute`+`player/baton`; Clown `player/head_staff`+`player/baton`; Warden `player/head_staff`+`player/baton`, `shield:1`; Judge `player/head_boss`+`player/baton`; Trainee `player/head_staff`+`player/baton`; Mirror `player/head`+`player/blade`; Chandelier `heads/head_chandelier`+`weapons/chandelier_chain`. Всё, что не совпадает с таблицей выше, перекрыто `UniqueHead/UniqueWeapon`; **исключения: Executioner (остаётся staff+baton), Strongman (голова head_brute), Guard-щит (серая заглушка)**.
- **Код-дефолты `GameBalance.cs`** (не записаны в ассет): для Executioner — `player/head_brute` + `weapons/strongman_barbell`; для Porter — `head_porter`; Conductor — `head_conductor`; Warden — `head_warden`+`warden_mace`; Judge — `head_judge`; etc. Если ассет когда-то очистят, Executioner «позеленеет» до задуманного вида — это надо учесть при миграции.
- **Новые головы/оружие «в игре»** фактически работают только через `UniqueHead/UniqueWeapon` (не через ассет). Поэтому в инспекторе `GameBalance.asset` арт-поля выглядят «старыми» — это не ошибка чтения, а несделанная миграция.
- **Тинт** `EnemyBalance.tint` у всех костюмированных врагов не применяется (белый). Визуально уникальность держится на костюме/голове/оружии; тинт реально виден только у `Trainee` (костюм `player`).
- **ChandelierMimic** до падения — `env/chandelier` + `Art.Solid`-цепь; после `Land()` спавнит `PuppetEnemy(EnemyKind.Chandelier)` с `LocationId="opera"`; `TrainingDummy.Create` — мёртвый код (`PuppetRig` + `env/pillar` + `ui/frame`).
- **Волны `trial`** (`TrialArena.StartWave`): 1) Grunt ×2; 2) Warden + Usher; 3) Judge + Violinist. После 3-й — `TrialCleared`, +150 душ, возврат в Фойе (`OnTrialCleared`).

## 5. Герой, Кристиан, Тень

### 5.1 Герой — «Девятый Бездушный» / The Ninth Soulless

- **Сборка:** `PlayerController.Awake` → `PuppetRig.Create(..., tint=white, scale=1f, withWeapon=true, Sorting.Player, head="player/head", headScale=1.28, withScarf=true, weapon="player/blade")`; `costumeId` не передан → `player` (базовые `Art/player/*`, папки `costumes/player` нет).
- **Части:** `Art/player/{torso, arm_upper, arm_lower, leg_upper, leg_lower, foot, scarf}.png` (эталон размеров из docs/03: torso 160×208, руки 64×128 / 56×112, ноги 72×144 / 64×128, ступня 72×40, шарф 320×112); голова `Art/player/head.png` (160×160, `headScale` 1.28); оружие `Art/player/blade.png` (64×256); `Art/player/silhouette.png` (256×320) — силуэт для `Vfx` (рывок/уклонение).
- **Канон (12_STORY §1):** кукла в фарфоровой маске (жёлтые глаза, трещина), плащ, под ним огнестрел, в руке рапира; не говорит. «Девятый» — счёт, не имя. Визуально: белая маска, тёмный камзол с красными вставками, шарф-плащ, рапира.
- **Пробелы:** своя «финальная» маска `heads/head_player_final` герою **не** выдаётся (она у `boss.shadow`); `weapons/player_blade_v2` не подключён; альтернативных костюмов/портретов/фаз героя нет; `player/head_boss`, `head_brute`, `head_staff`, `head_richter`, `head_bonnie` — легаси-рендеры, часть которых ещё в ходу (см. §4.2).

### 5.2 Кристиан — Администратор (босс) и торговец

- **Босс `boss.usher`:** `boss_usher` + `heads/head_boss` + `weapons/boss_usher_bell`, scale 1.12, спавн `foyer` (K), 60 HP; канон — «швейцар-кукла с пустыми глазами; после обрезания нитей — друг и торговец». См. §3.
- **Торговец после победы:** `TraderKris.Create` на символе `N` (только при `BossDefeated`): `Art/npc/christian_sitting.png` (256×320, `P.Base`, scale 1.8, tint (0.98,0.95,0.92), `Sorting.Enemy`, локально (0, 0.05)); **новый ресепшн** (22_RECEPTION_REDESIGN): `Art/env/reception_back.png` (2048×1024, 12×6 юн., PPU 170.6667, лок. (-0.1, 0.5), `Sorting.DecorBack`) + `Art/env/reception_desk.png` (2048×1024, лок. (-0.1, 0), `Sorting.Enemy+1` — перекрывает низ Кристиана).
- **Декор ресепшена (v2):** 3 рамы с афишами `posters/kris_torn` (при `BossDefeated`), `posters/richter` (`RichterDefeated`), `posters/bonnie` (`BonnieDefeated`) — x = -0.99 / 0.54 / 1.92, y = 3.55, scale 0.37; подписи `ИМЯ · ПАЛ` на y=2.3; вывеска TMP `kris.sign` («РЕГИСТРАЦИЯ / КАССА») в (0.28, 5.33); полка трофеев V2 по бокам (x ≈ -3.85/-3.15 и 3.15/3.85, y ≈ 2.1–2.2) + `trophies/book_cover` на левой консоли (-3.5, 2.4; при `PuppeteerRevealed || BonnieDefeated`).
- **Старый fallback (выключен, пока `reception_back` существует):** `env/painted_reception` (1024×768), 2 маски (`player/head_boss`, `player/head_staff`), граммофон (`fx/ring`), книги, чайник (`env/lantern`), кот из `Art.Solid` — `TraderKris.BuildReceptionPrimitives`.
- **Канон:** 12_STORY §2 (твист: первая кукла Кукловода; после победы — голубые глаза), docs/22 (живописный ресепшн), афиша `kris`; `kris.name.*` = КРИСТИАН / РИХТЕР / БОННИ.
- **Пробелы:** `npc/christian_sitting` — старый флэт-портрет (маска-«призрак» с пустыми глазами), стилистически выпадает из нового ресепшена и новых голов; нет сидящего/говорящего спрайта с голубыми глазами (канон), нет анимаций; `player/head_boss` (легаси) в активной ветке не используется.

### 5.3 Тень — `boss.shadow`

- **Появление:** `ShadowSecret` — если погашены **все** `SpotlightProp` уровня (есть `S`), после чего `BossPuppet.Spawn(..., "boss.shadow")` в `player.position + Facing*5`; любой уровень с софитами (в карте `foyer` — display-локация бестиария; не отдельная комната). `ShadowDefeated`; в условие истинной концовки входит.
- **Вид:** `shadow` (свой костюм, 7 файлов, + `scarf.png`, шарф включён) + `heads/head_player_final` (новый; по docs/20 — «финальная маска героя», фактически только она) + `player/blade` (default) ; scale 1.08; tint (0.32,0.30,0.42) не применяется. 45 HP, 7 урона, 25 душ, style 2.
- **Канон:** 12_STORY §5 И7 («Тень за софитами»), bestiary: «Она выходит, когда гаснет последний софит…»; 24 §8: «Тень, Мистер Блэк, Истинная форма — только текст, без новых моделей» → новых моделей нет.
- **Пробелы:** нет своего оружия (чужой `player/blade`), нет отдельной арены/света; делит костюм `shadow` с `Judge`; `head_player_final` не используется героем.

## 6. Афиши (12 PNG)

Путь: `Art/posters/`. Все 768×1024 RGBA; 10 базовых листов + `kris_torn`, `bonnie_torn`. Канон/образы — `docs/13_POSTERS.md`; локализация — `poster.<id>.title/lore` (RU/EN).

| id | Заголовок RU · EN | Образ (канон 13) | Где в игре (условия) |
|---|---|---|---|
| `kris` | АДМИНИСТРАТОР КРИСТИАН · СЕЗОН 1897/98 / ADMINISTRATOR CHRISTIAN | весы с билетами и душами, колокольчик | **не в PosterWall**; подложка `Playbill` Фойе; база для `kris_torn`. Вариант `kris_torn` → рама ресепшена при `BossDefeated` |
| `richter` | РИХТЕР, ХРАНИТЕЛЬ ТЕАТРА · СЕЗОН 1896/97 | монокль-линза, пустая сцена и нити | PosterWall: Фойе (x23), Опера (x36); рама ресепшена (`RichterDefeated`); Playbill Оперы |
| `bonnie` | ОМЕРЗИТЕЛЬНЫЙ БОННИ · СЕЗОН 1899/1900 | колпак с бубенцом, пустой манеж, билет без корешка | база для `bonnie_torn`; Playbill Цирка (`posters/bonnie`). В PosterWall спот `bonnie` берёт `bonnie_torn` |
| `bonnie_torn` | — (сильно оборванный вариант) | тот же образ | PosterWall: Цирк (x30) + Фойе (x33) |
| `soulless` | ДЕВЯТЫЙ БЕЗДУШНЫЙ · СЕЗОН 1905/06 | фарфоровая маска с трещиной, зашитая крест-накрест | PosterWall: Фойе (x43) |
| `box13` | ЛОЖА №13 · СЕЗОН 1893/94 | бархатная ложа на двоих, на втором кресле тень | PosterWall: Фойе (x53), Опера (x72); при `Box13Found` — штамп `stamp_occupied` |
| `intermission` | АНТРАКТ · СЕЗОН 1905/06 | песочные часы, верхняя колба — занавес | PosterWall: Фойе (x63); подложка Playbill `ice` |
| `workshop` | КУКОЛЬНАЯ МАСТЕРСКАЯ · АКТ II | чертёж куклы без головы, игла и шарниры | PosterWall: Фойе (x73), Опера (x108), ice (x30), cabinet (x20) — все после `BonnieDefeated`; при `PuppeteerRevealed` штамп `stamp_director`; Playbill workshop; постер на карточках `end` и `end2` |
| `shadow` | ТЕНЬ ЗА СОФИТАМИ · СЕЗОН 1900/01 | тень в конусе света | PosterWall: Фойе (x83), Цирк (x72), ice (x63) |
| `bow` | ПОКЛОН · СЕЗОН 1905/06 | поклон силуэта пустому залу, руки из темноты | PosterWall: Фойе (x93), Цирк (x114) |
| `voice` | ГОЛОС ИЗ ЗАЛА · СЕЗОН 1904/05 | пустая сцена, рупор к пустым креслам | PosterWall: Фойе (x103), ice (x121), cabinet (x45) — только после `TrialCleared`; Playbill corridor (fallback); в `docs/13` в таблице отсутствует |

**Правила/детали:** `PosterWall.PlacePoster` для спота `kris`/`bonnie` берёт `_torn`, fallback → база; цвет листа (0.86,0.82,0.75,0.92); сортировка `BackdropMid+6`; к каждому видимому споту — `PosterReader` (E → `LorePanel`). Штампы: `box13`→`trophies/stamp_occupied` при `Box13Found`; `workshop`→`trophies/stamp_director` при `PuppeteerRevealed` (в пределах `PosterWall`, т.е. в т.ч. на Опере/ice/cabinet).
**Расхождения:** docs/13 говорит «Фойе — 10 листов» — в коде **9** спотов (`kris` убран из PosterWall после редизайна ресепшена, 22); `voice` не описан в таблице docs/13 (есть в 12/24); `docs/23` §4 обещает `posters/voice` на финальных карточках — в коде `CutsceneDirector.PlayFinale` прячет постер (`endPoster.color = Color.clear`, 340–344), а `endPoster.sprite` = `posters/workshop` (108, 389).

## 7. Трофеи (7 PNG)

Путь: `Art/trophies/`. Все — в `TraderKris` (полка/консоль) и `PosterWall` (штампы); заглушек-иконок в UI нет.

| Файл | Размер | Что | Где / условие |
|---|---:|---|---|
| `book_cover.png` | 256×320 | «Книга зала» (обложка) | `TraderKris` (-3.5, 2.4) scale .4 при `PuppeteerRevealed || BonnieDefeated`; подпись `book.title` = КНИГА ЗАЛА · ЗАПИСИ АДМИНИСТРАТОРА |
| `trophy_box13.png` | 128×128 | Ложа №13 | полка при `Box13Found`; подпись `playbill.box13.title` = ЛОЖА №13 · ЗАПИСКА |
| `trophy_score.png` | 192×160 | Партитура без нот | при `OperaSecretFound`; `trophy.score.title` = ПАРТИТУРА БЕЗ НОТ |
| `trophy_ticket.png` | 192×128 | Полбилета № 000013 | при `CircusSecretFound`; `trophy.ticket.title` = ПОЛБИЛЕТА № 000013 |
| `trophy_candle.png` | 96×160 | свеча Тени | при `ShadowDefeated`; подпись `boss.shadow` = ТЕНЬ ЗА СОФИТАМИ |
| `stamp_occupied.png` | 160×160 | штамп «ЗАНЯТО» | на афише `box13` (PosterWall), `Box13Found` |
| `stamp_director.png` | 256×96 | штамп «РЕЖИССЁРСКИЙ ЭКЗЕМПЛЯР» | на афише `workshop` (PosterWall), `PuppeteerRevealed` |

Полка V2: x≈-3.85/-3.15 и 3.15/3.85, y≈2.15–2.2, scale .38–.44, `Sorting.DecorBack+3`; подписи TMP `fontSize .9` на y≈-0.42 от предмета. В легаси-ветке (без `reception_back`) координаты другие — она выключена.

## 8. UI

**PNG в UI — 6:** `Art/ui/heart_0.png` … `heart_4.png` (128×128; заполнение сердца 0–4 стежка, HUD `UpdateHearts`: `heart.sprite = Art.Get("ui/heart_"+pips)`; `heart_4` также иконки лечений) и `Art/ui/frame.png` (512×160; sliced-плашка `Hud.BuildPrompt`). `Art/fx/vignette.png` (512×512) — `CameraRig`; `Art/env/curtain.png` — занавес экрана смерти (`Hud.BuildDeath`, 2 половины, `Image.Type.Tiled`).

**Экраны (всё процедурно, uGUI + TMP, без PNG):**

| Экран / файл | Содержимое / арт |
|---|---|
| HUD `UI/Hud.cs` | сердца (`ui/heart_0..4`), запас лечений (array 6, `heart_4`), боезапас, выносливость, души, шкала босса + полоса равновесия (процедурная, 920×9, цвет Candle), подсказки/заголовки/попапы, prompt (`ui/frame`), экран смерти (`env/curtain` + текст) |
| `PauseMenu.cs` | пауза/настройки: громкость, окно, язык, выход — текст/прямоугольники |
| `ShopUI.cs` | 6 улучшений за души — текст/строки |
| `KrisMenu.cs` | темы разговора, реликвии (текстом), книга зала, архив — текст |
| `BestiaryPanel.cs` | «Архив зала»: вкладки Враги (13), Боссы (7), Забег, Награды (15) — таблицы/строки; без портретов |
| `WorldMap.cs` | «Карта зала» (M): 9 комнат (без arena), ромбы/печати/легенда — процедурные спрайты (disc/ring) |
| `LorePanel.cs`, `Achievements.cs` | чтение лора; тосты `АПЛОДИСМЕНТЫ n/15` — текст |
| `CutsceneDirector.cs` | реплики/карточки (`end`, `end2`, финальные 3 карточки) — uGUI; постер только `posters/workshop` на `end`/`end2`, на финале скрыт |
| `ScreenFade.cs` | чёрный overlay |

**Титульного экрана/главного меню нет:** `GameBootstrap.Awake` сразу грузит `tutorial` (или сохранённый чекпоинт); ключи `ui.title`, `ui.subtitle`, `ui.play` в `LocalizationTable` не используются кодом; `Presentation/art/title_bg.png` — не рантайм-ассет. **Иконок достижений/реликвий/портретов боссов** нет (24 §1.4 упоминает «тост с иконкой-символом» как идею). Шрифт — `Assets/Game/UI/Fonts/UiFontSDF.asset` (TMP).

## 9. Окружение, props, FX, player — справочник

### 9.1 `Art/env` (22 в HEAD; +4 `bg_*` WIP)

| Файл | Размер | Где используется / статус |
|---|---:|---|
| `painted_backstage.png` | 1024×1024 | painted-фон tutorial, arena, corridor; fallback |
| `painted_foyer.png` | 1024×1024 | painted-фон foyer, cabinet; fallback (WIP `bg_foyer` есть) |
| `painted_opera.png` | 1024×1024 | painted-фон opera; fallback (WIP `bg_opera` есть) |
| `painted_circus.png` | 1024×1024 | painted-фон circus; fallback (WIP `bg_circus` есть) |
| `painted_trial.png` | 1024×1024 | painted-фон trial, ice; fallback (WIP `bg_trial` есть — для trial; `ice` пока без `bg_ice`) |
| `painted_workshop.png` | 1024×512 | painted-фон workshop (PPU 64) |
| `painted_reception.png` | 1024×768 | легаси fallback TraderKris (не работает, пока есть `reception_back`) |
| `reception_back.png` | 2048×1024 | фон ресепшена (12×6, PPU 170.6667) |
| `reception_desk.png` | 2048×1024 | передняя стойка (окклюзия Кристиана) |
| `bg_foyer.png`, `bg_opera.png`, `bg_circus.png`, `bg_trial.png` | 2048×1152 | **WIP, не HEAD** (21:15–21:17): циклорамы для нового `ParallaxBackdrop`; `.meta` есть |
| `backdrop.png` | 1024×1024 | fallback-фон; слой глубины ice; `TilingPaths` |
| `curtain.png` | 512×1024 | декор `C`; слой-юбка; ковёр/рампа; `CurtainProp`; занавес смерти; fallback-слой |
| `chandelier.png` | 256×384 | декор `z`; `ChandelierMimic`; канделябр cabinet |
| `door.png` | 256×384 | `Door` frame; `TrialGate` frame |
| `lantern.png` | 128×192 | `Checkpoint`; `SpotlightProp`; чайник легаси-ресепшена |
| `pillar.png` | 256×1024 | декор `p`; арка ice; `BowSpot`; пост `TrainingDummy` (мёртвый) |
| `plank.png` | 256×64 | верх стен, платформы, рампа/дорожка; `TilingPaths` |
| `rope.png` | 24×512 | декор `r`; `PendulumTrap` |
| `spikes.png` | 64×48 | шипы `^`; кристаллы/сталактиты ice (PPU 64, поворот 180°) |
| `wall.png` | 256×256 | стены всех уровней (тинт `StaticTint`) |
| `wardrobe.png` | 192×320 | декор `w` |
| `desk.png` | 320×160 | декор `T` |
| `seats.png` | 1024×256 | **не используется** (только в `Art.TilingPaths`) |

### 9.2 `props/` (2) и `fx/` (6)

| Файл | Размер | Где |
|---|---:|---|
| `props/prop_gear.png` | 96×96 | `LevelAmbience`: corridor ×4, cabinet ×4 (шестерни; качаются) |
| `props/prop_puppet_hanging.png` | 128×192 | `LevelAmbience`: ice ×5, corridor ×5, cabinet ×2 (висящие куклы; sway) |
| `fx/dust.png` | 96×96 | `Vfx.Dust` |
| `fx/glow.png` | 256×256 | `Vfx.Glow`, `Art.Glow`, световые пятна, порталы; частицы `LevelAmbience` |
| `fx/ring.png` | 256×256 | `Vfx.Ring`; индикатор `SpotlightProp`; граммофон (легаси) |
| `fx/slash.png` | 256×256 | `Vfx.Slash` |
| `fx/spark.png` | 128×128 | `Vfx.Sparks` |
| `fx/vignette.png` | 512×512 | `CameraRig` (виньетка камеры) |

### 9.3 `Art/player` (16) — не путать с `player`-костюмом

`torso`, `arm_upper`, `arm_lower`, `leg_upper`, `leg_lower`, `foot`, `scarf`, `head` (160×160), `head_boss` (легаси), `head_richter`, `head_bonnie`, `head_brute`, `head_staff`, `blade` (64×256), `baton` (64×192), `silhouette` (256×320). Фактическое использование — см. §4.1/5.1; `head_boss` в активных путях не используется; `baton` — Grunt/Executioner/Guard/Trainee; `blade` — герой/Mirror/boss.shadow/PendulumTrap.

### 9.4 `Art/heads` (15), `Art/weapons` (18)

Полный перечень — в `notes/ASSET_INDEX.tsv`. Кратко:
- **Головы (15):** `head_usher` (Usher, boss.black), `head_porter`, `head_conductor`, `head_violinist`, `head_chandelier`, `head_juggler`, `head_clown`, `head_warden`, `head_judge`, `head_trainee`, `head_boss` (boss.usher), `head_player_final` (boss.shadow), `head_puppeteer` (boss.puppeteer + boss.director), **`head_apprentice` (unused)**, **`head_doll` (unused)**. Все 160×160.
- **Оружие (18):** `usher_keycane` (Usher, boss.black), `porter_suitcase`, `conductor_baton`, `violinist_bow`, `juggler_pin`, `strongman_barbell`, `clown_popper`, `warden_mace`, `warden_towershield` (Warden), `judge_gavel`, `chandelier_chain`, `boss_usher_bell`, `boss_richter_baton`, `boss_bonnie_popper`, `weapon_needle` (puppeteer), `weapon_scissors` (director), **`weapon_hammer` (unused)**, **`player_blade_v2` (unused)**.

## 10. Дубли и переиспользование (явно)

| Что переиспользовано | Кем | Комментарий |
|---|---|---|
| `boss_richter` | `boss.richter`, **`boss.black`** | `boss.black` = Рихтер + холодный тинт, 1.10 |
| `boss_puppeteer` | `boss.puppeteer`, **`boss.director`** | `boss.director` = тот же костюм/голова + `weapon_scissors` + зол. тинт, 1.18 |
| `heads/head_usher` + `weapons/usher_keycane` | Usher, **`boss.black`** | `boss.black` не имеет своих ассетов вообще |
| `heads/head_puppeteer` | `boss.puppeteer`, **`boss.director`** | — |
| `shadow` | `boss.shadow`, **`Judge`** | Judge носит костюм Тени; `boss.shadow` берёт `player/blade` |
| `foyer_guard` | Guard, **`Warden`** | У Warden нет своего костюма |
| `foyer_porter` | Porter, **Executioner** | Executioner в мастерской → `workshop_doll` |
| `foyer_usher` | Usher, **Grunt** (tutorial/arena/foyer/ice/default) | Grunt «мимикрирует» под локацию |
| `opera_violinist` / `circus_juggler` / `workshop_apprentice` | Grunt (opera / circus / workshop) | Один `EnemyKind` — 4 костюма по levelId |
| `workshop_doll` | Executioner, Guard (в workshop) | 11 врагов мастерской = 3 старых вида, 2 костюма |
| `player` | герой, **Trainee** | Trainee — базовые части героя + `head_trainee` + `baton` |
| `player/head` | герой, **Mirror** | Mirror = `foyer_mirror` + `player/head` + `player/blade` |
| `player/head_staff` | **Grunt, Executioner, Guard** | легаси; фактически рисуется из-за ассета (см. §4.2) |
| `player/head_brute` | **Strongman** | других голов у силача нет |
| `player/head_richter` / `player/head_bonnie` | boss.richter / boss.bonnie | легаси Blender-головы вместо новых |
| `player/baton` | Grunt, Executioner, Guard, Trainee | легаси-дубинка |
| `player/blade` | герой, Mirror, **boss.shadow**, **PendulumTrap** | — |
| `player/head_boss` | fallback + легаси-ресепшн | в активных путях не используется (boss.usher → `heads/head_boss`) |
| `env/chandelier` | декор `z` (все уровни), `ChandelierMimic`, канделябры cabinet | — |
| `env/curtain` | декор `C`, слой-юбка, ковёр/рампа, `CurtainProp`, занавес смерти | — |
| `env/spikes` | шипы `^`; кристаллы/сталактиты ice | — |
| `env/pillar` | декор `p`, арка ice, `BowSpot`, пост `TrainingDummy` | — |
| `env/plank` | верх стен, платформы, рампа/дорожка | — |
| `env/backdrop` | fallback, слой глубины ice | — |
| `env/lantern` | чекпоинт, софит, театральный чайник (легаси) | — |
| `env/door` | `Door`, `TrialGate` | — |
| `env/rope` | декор `r`, `PendulumTrap` | — |
| `posters` | PosterWall, Playbill, рамы ресепшена, карточки end/end2 | `kris` — только программка/рама; `bonnie` — программка + `_torn` в стене |
| `fx/glow` | `Art.Glow`, Vfx, свет, порталы, частицы | — |
| `fx/ring` | Vfx, индикатор софита, граммофон | — |
| `ui/heart_4` | сердца HUD, иконки лечений | — |
| `ui/frame` | prompt-плашка; `TrainingDummy` (мёртвый) | — |

## 11. Пробелы, риски и расхождения

### Арт/контент
1. **Боссы без своих ассетов:** `boss.black` (висит на Рихтере/Швейцаре) и `boss.director` (на Кукловоде); `boss.shadow` без своего оружия; `boss.puppeteer`/`boss.director` делят голову и костюм. Уникальных боссовых силуэтов/анимаций/арен нет — общий `PuppetRig`; «гиганты» Рихтер (1.06) и Бонни (0.95) меньше/почти равны герою (1.0).
2. **Легаси-головы в активной игре:** `player/head_richter` (Рихтер), `player/head_bonnie` (Бонни), `player/head_brute` (Strongman), `player/head_staff` (Grunt, Executioner, Guard), `player/head` (герой, Mirror). Новые `heads/*` для Рихтера/Бонни/силача не нарисованы. `heads/head_apprentice`, `head_doll`, `weapons/weapon_hammer`, `weapons/player_blade_v2`, `env/seats` — мёртвый груз; `player/head_boss` — только fallback.
3. **Ассет не мигрирован:** `GameBalance.asset` держит старые `headSprite`/`weaponSprite`; всё держится на `UniqueHead/UniqueWeapon`. Executioner — фактически `head_staff`+`baton`, а не задуманные `head_brute`+`strongman_barbell`; Guard-щит — серый прямоугольник (`shieldSprite` пуст, авто-подстановка только Warden); `headScale` 1.05 у Strongman не применён. Редактор ассета вводит в заблуждение.
4. **Мастерская:** нет `EnemyKind.Apprentice/Doll`; 11 врагов — старые Grunt/Executioner/Guard в 2 костюмах; `head_apprentice`, `head_doll`, `weapon_hammer` не подключены. `docs/21` это признаёт («осталось»).
5. **Бестиарий:** 13 записей не покрывают Grunt/Executioner/Guard; `Dummy`/`TrainingDummy` — мёртвая запись (Create не вызван, в `arena` нет `d`); `BestiaryPanel.EnemyIdFor` для трёх видов возвращает пустоту. `trial`/`arena` не имеют отдельных «боссовых» иллюстраций.
6. **Локации/фоны:** 6 painted на 10 локаций; Акт III — только тинт + повтор `painted_trial/backstage/foyer`; уникальных артов `ice`/`corridor`/`cabinet` нет. `arena` — легаси (не на карте, вне маршрута, `next: end`); `corridor` без PosterWall, хотя в docs/23 назван «коридор афиш»; в `docs/17` 5 локаций, `arena` не описана. `painted_reception` — выключенный fallback.
7. **Афиши:** `docs/13` (10 листов в Фойе, нет `voice`) и код (9 спотов, `voice` есть, `kris` не на стене) разошлись; `docs/23` про `posters/voice` на финале не соответствует коду (постер скрыт). `workshop`/`voice` — условные, на старте скрыты; `stamp_occupied`/`stamp_director` видны только при флагах.
8. **UI:** нет титульного экрана и меню; `ui.title/ui.subtitle/ui.play` не используются; нет портретов/иконок для архива, реликвий, достижений, боссов; тосты/карта/босс-полоса — процедурные. В `Presentation/art` есть `title_bg.png`, `boss_*.png`, `hero_concept.png`, `loc_*.png` и др. — это **не рантайм** (не в `Resources`, код не ссылается).
9. **Канон vs факт:** Кристиан после победы — «голубые глаза» (12_STORY §2) — на спрайте не отражено; `head_player_final` — «финальная маска героя» — у Тени; «гигант» Рихтер/Бонни — нет; `painted_reception`/старые примитивы ресепшена выключены (22).
10. **Пайплайн/договорённости:** в `docs/20` «осталось»: `chandelier_chain`/`player_blade_v2` не подключены (первый уже подключён к EnemyKind.Chandelier; второй — нет), отдельные головы Тени/финала, вторая голова Бонни для антракта, иконки оружия в меню реликвий. `Tools/staging/*` в основном совпадает с `Assets` (weapons/heads/posters/trophies — хеши совпали; act2-ассеты совпали).

### Попутные (не арт) расхождения, найденные при сверке
- **Маршрут Фойе→Цирк:** `foyer.txt` `next: opera`; `case 'D'` → `Door.Create(..., rt.Def.NextLevel)`; двери с `next: circus` в ASCII нет; `GoToLevel("circus")` — только в `RuntimeSmokeTest.cs:483`. После Рихтера `AfterRichterRoutine` возвращает в Фойе, дверь снова ведёт в `opera` (уже открыта). Похоже на регрессию маршрута — проверить в игре.
- **`arena`:** `Assets/Game/Scenes/02_Arena.unity` есть в BuildGame, но не открывается из UI; `next: end`; не на `WorldMap`; `AutoShots` (легаси `-shots`) вызывает `GoToLevel("arena")`, нынешний `ShotRunner` — нет.
- **`cabinet`:** в docs/23 «двери нет» — так и есть (D нет), хотя в заголовке `next: end3`; финал запускается по смерти `boss.director` (`OnDirectorDefeated`), а `GoToLevel("end3")` — отладочная точка.
- **`trial`:** после 3-й волны `FinishTrial()` сразу вызывает `OnTrialCleared()` → Фойе, так что `D` (next foyer) и `TrialCleared`-гейт остаются невостребованными; не критично.
- **`WorldMap`:** 9 комнат (`BossTotal=6`, `SecretTotal=4`, `RelicTotal=3`); `arena` и `boss.shadow` не показаны; `WorldMap` не телепортирует (только читает).

## 12. Приложение: воспроизводимость и файлы

- `Tools/art_redesign/notes/ASSET_INDEX.tsv` — все 213 PNG (на 21:19): путь, категория, размер, байты, статус (`active`/`unused`/`wip-new`/…), назначение; `env/bg_*` помечены `wip-new`.
- `Tools/art_redesign/notes/SOURCES.md` — ключевые файлы/строки, по которым сверялись факты.
- `Tools/art_redesign/notes/_sample_colors.py` — вспомогательный замер средних цветов (Pillow), ничего не меняет в проекте.
- Подсчёты ASCII сделаны по 10 файлам `Assets/Game/Resources/Levels/*.txt` (размер = ширина строки × число строк; `#`/`=`/`^` считаны; `arena` — 84×22).
- `Tools/staging/*` (манифесты/генераторы/превью) — вне рантайма; актуальные PNG в `Assets/Game/Resources/Art` уже совпадают с staging по hash (weapons/heads/posters/trophies), кроме новых act2-ассетов (puppeteer/apprentice/doll/needle/scissors/hammer — в Assets есть).
- `Presentation/` (shots, art, screens, work) и `Tools/qa/` — презентационные/QA-материалы, не рантайм; в инвентаризацию не входят (кроме упоминания).

_Конец файла._

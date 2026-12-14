# PUPPETEERS OF THE ABYSS — INTEGRATION_PLAN (арт-редизайн)

Дата: 2026-12-14 · Автор: integration-planner (task-2) · Статус: **план, код и ассеты не менялись**
Зона записи: этот файл + `Tools/art_redesign/notes/`.

Согласовано с lead (14.12.2026, сообщения в чате):
1. **Фоны**: основной режим — **camera-anchored fullscreen 16:9** без повторов и швов, очень мягкий ограниченный параллакс, overscan ~1.10. X-wrap не нужен.
2. **Персонажи**: новые арт-листы — **цельные full-body иллюстрации (body-спрайт)**. Гибрид: если для персонажа есть full-body спрайт — `PuppetRig` не создаёт старые part-рендереры, а показывает цельное тело с процедурными tilt/bob/lunge/squash-анимациями по `RigAction`; иначе fallback на старые части.
3. **Тайлы**: уникальные тайлы/палитры биомов через `LevelSceneBaker` / `LevelBuilder.StaticTint`.

---

## 0. TL;DR — рекомендуемый путь

| Блок | Рекомендация | Ключевые файлы |
|---|---|---|
| (a) Фоны | Новые `env/bg_<id>.png` (2048×1152, 16:9) рисуются **camera-anchored** (SpriteRenderer Simple, не Tiled): cover-fit `scale = max(viewW/sw, viewH/sh) * 1.10`, сдвиг относительно камеры = `(ux-0.5)*2*dxMax` по X и `(0.5-uy)*2*dyMax` по Y, где `dxMax=min(0.80, 0.60*mx)`, `dyMax=min(0.50, 0.55*my)`. Вертикальных/горизонтальных повторов нет вообще. Legacy `painted_*` остаётся fallback'ом. | `ParallaxBackdrop.cs`, `Art.cs`, `ArtImporter.cs` |
| (b) Тайлы | 8 наборов `env/tiles/<biome>/{wall,top,platform[,spikes]}.png` + единая таблица `BiomeTheme` (палитра, тинты, свет). Бейкер перестаёт использовать один `WallTile`/один `wall`/один `plank` для всех; **обязательно** чинится `LockColor` у Tile-ассетов (иначе `SetColor` молча игнорируется — доказано ниже). | `BiomeTheme.cs` (новый), `LevelBuilder.cs`, `LevelSceneBaker.cs`, `LightingRig.cs`, `Art.cs`, `ArtImporter.cs` |
| (c) Персонажи | **Гибрид C**: `PuppetRig` получает body-режим (один `SpriteRenderer`, pivot `P.BodyFoot=(0.5,0)`, нормализация высоты к 2.4 мира при `scale=1`, pivot анимаций на бёдрах 0.95); старый 11-частный риг — автоматический fallback. Портированные body-спрайты: `Resources/Art/characters/<characterId>/body.png`. | `PuppetRig.cs`, `PuppetCostume.cs`, `PuppetEnemy.cs`, `BossPuppet.cs`, `PlayerController.cs`, `Art.cs` |
| (d) UI | Афиши/трофеи — замена файлов **с сохранением имён, размеров и пивотов** (0 строк кода). Бестиарий — аддитивный слот портрета в карточке (данные `Entry.Portrait`, 20 записей). UI-сердце/рамка — замена in-place; для реального 9-slice рамки добавить border в `Art.Get`. | `BestiaryPanel.cs`, `Hud.cs`, `Art.cs`, `PosterWall.cs`, `TraderKris.cs`, `Playbill.cs`, `CutsceneDirector.cs` |

**Порядок внедрения (короткий):** 1) `BiomeTheme` + фикс `Tile.flags` + новые тайлы → `bake_levels.ps1`. 2) `ParallaxBackdrop` v2 + `Art.cs`/импортёр → `verify_shots.ps1` (сначала 4 готовых фона, потом все 10). 3) `PuppetRig` body-mode + `PuppetCostume/PuppetEnemy/BossPuppet` → `verify_play.ps1`. 4) Афиши/трофеи/портреты/UI. После каждого шага — `verify_play` и `verify_shots`; смоук-инварианты не менять (см. §6).

---

## 1. Что есть сейчас: факты, цифры, найденные дефекты

### 1.1 Карта 10 уровней и текущих фонов

Размеры взяты из `Assets/Game/Resources/Levels/*.txt` (10 файлов), `camera` — из шапок (`LevelDef.CameraSize`). `viewW = 2*S*(16/9)`, `viewH = 2*S`. Старый фон: `ParallaxBackdrop.cs:39` грузит painted с **PPU 64** (квадрат 1024 px = 16×16 мировых юнитов; workshop 1024×512 = 16×8), затем `Art.SetTiled(sr, (W+12, H+8)) ` (`ParallaxBackdrop.cs:27-28,46`) тайлит **по обеим осям**.

| id | файл W×H | CamSize | viewW×viewH | старый painted | повторов X (W+12)/16 | повторов Y (H+8)/период | новый ассет |
|---|---|---|---|---|---|---|---|
| tutorial | 108×20 | 6.8 | 24.18×13.60 | painted_backstage (default) | 7.50 | 1.75 | `env/bg_tutorial` |
| arena | 84×22 | 7.4 | 26.31×14.80 | painted_backstage (default) | 6.00 | 1.88 | `env/bg_arena` ⚠️ |
| foyer | 140×20 | 7.4 | 26.31×14.80 | painted_foyer | 9.50 | 1.75 | `env/bg_foyer` — готов |
| opera | 160×22 | 7.8 | 27.73×15.60 | painted_opera | 10.75 | 1.88 | `env/bg_opera` — готов |
| circus | 150×20 | 7.6 | 27.02×15.20 | painted_circus | 10.12 | 1.75 | `env/bg_circus` — готов |
| trial | 64×18 | 7.2 | 25.60×14.40 | painted_trial | 4.75 | 1.62 | `env/bg_trial` — готов |
| workshop | 150×22 | 7.4 | 26.31×14.80 | painted_workshop (1024×512 = 16×8) | 10.12 | **3.75** | `env/bg_workshop` |
| ice | 160×24 | 7.6 | 27.02×15.20 | painted_trial + синий тинт | 10.75 | 2.00 | `env/bg_ice` |
| corridor | 120×20 | 7.2 | 25.60×14.40 | painted_backstage + тёплый тинт | 8.25 | 1.75 | `env/bg_corridor` |
| cabinet | 60×20 | 7.4 | 26.31×14.80 | painted_foyer + золотой тинт | 4.50 | 1.75 | `env/bg_cabinet` |

⚠️ **arena**: в `Tools/art_redesign/prepare_backgrounds.py` (SOURCES/ORDER, строки 13–24) есть только 9 id — `arena` отсутствует. Это полноценный уровень (`arena.txt`, 84×22, сцена `02_Arena`, используется смоуком и `AutoShots`). Либо добавить `arena_neon.jpg` → `env/bg_arena.png`, либо явно замапить `arena` на `bg_tutorial`/`bg_foyer`; иначе для arena сработает legacy-fallback. На 21:17 в `Assets/Game/Resources/Art/env/` уже лежат `bg_foyer.png`, `bg_opera.png`, `bg_circus.png`, `bg_trial.png` (2048×1152, 16:9) — путь `env/bg_<id>` подтверждён.

Почему старое выглядит повторяющимся (замеры по PNG):
- `painted_*` 1024×1024/1024×512 были бесшовны **только по горизонтали**: средняя |разница| крайних столбцов 4.5–7.3/255, крайних строк — 8.7–17.2/255 (foyer 7.3 vs 14.8; circus 4.5 vs 17.2; opera 5.3 vs 10.5). `SetTiled` тайлит и по Y → горизонтальные швы/повторы.
- При PPU 64 период = 16 юнитов, а экран по ширине 25.6–27.7 юнита: **1.6–1.7 периода на экран**, по высоте 13.6–15.6 юнита — почти полный период (низ плитки вверху экрана). Отсюда «полосатая» стена и повтор лестницы/арок на каждом экране (см. `Tools/shots/24_ice.png`, `27_cabinet.png`, `05_foyer_hub.png`).
- Дополнительный слой (`ParallaxBackdrop.cs:55-79`): для ice `Art.Tiled("env/backdrop", (w, 9f))` — `env/backdrop` 1024×1024 при PPU 256 = 4×4 юнита → 9/4 = **2.25 ряда** по вертикали; для остальных `Art.Tiled("env/curtain", (w, 2.4f))` — 512×1024 при 256 = 2×4 юнита → повтор по X. В новом режиме этот слой не используется (см. §2.4).

### 1.2 Найденные дефекты/ловушки, которые надо учесть

1. **LockColor ломает StaticTint для стен в baked-префабах.** `LevelSceneBaker.TileAsset` (`LevelSceneBaker.cs:408-428`) создаёт `Tile` с дефолтным `flags = LockColor` → в ассетах `m_Flags: 1`. `BuildSolidTilemap` вызывает `tilemap.SetColor(cell, StaticTint(...))` (`:122`), но при `TileFlags.LockColor` `Tilemap.SetColor` игнорируется (Unity Manual: «If this is set, you cannot change the Tile's color through scripts»). Доказательство: во **всех 10** префабах `m_TileColorArray` содержит одну запись `{r:1,g:1,b:1,a:1}`, `m_TileColorIndex: 0` у всех тайлов (ice: 388/388; arena 336; cabinet 156; circus 370; corridor 286; foyer 316; opera 378; trial 160; tutorial 262; workshop 408). Т.е. тинт стен Акта III в baked-пути **сейчас не работает** (лёд/золото идут только от глобального света, ambience и фона). Топы/платформы — SpriteRenderer'ы, их тинт работает (в ice.prefab есть цвета 0.82,0.90,1 и 0.66,0.82,1).
   **Фикс:** в `TileAsset` добавить `tile.flags = TileFlags.None;` (и `using UnityEngine.Tilemaps;` уже есть). После перезапекания проверить, что `m_TileColorArray` имеет >1 записи.
2. **Orphan-ассеты:** `Assets/Game/Tiles/IceWallTile.asset` и `IceWallSprite.asset` (и их .meta) не ссылаются ни из одного prefab (GUID 581354…/137792… не встречаются). `WallTile.asset` (guid 9b03b0…) сейчас используется всеми 10 prefab'ами — после перехода на per-biome тайлы его можно оставить только как legacy. Ничего не удалять до бэкапа.
3. **`Art.Get` (`Art.cs:76-81`)** ставит `filterMode=Bilinear` и `wrapMode=Repeat` для `painted_*`/`TilingPaths` (сравнение точное, по полному пути). Новые `env/bg_*` не должны получить Repeat — иначе на краях возможен wrap-bleed; нужен Clamp + НЕ добавлять `bg_*` в `TilingPaths`. Новые тайлы `env/tiles/*` наоборот обязаны получить Repeat (добавить префикс в условие).
4. **`ArtImporter.cs`**: `maxTextureSize = 2048` (строка 37), `textureCompression = Uncompressed`, `mipmapEnabled = false`, `alphaIsTransparency = true`, `textureType = Sprite`, PPU 256. Обработанные `bg_*.png` уже 2048×1152 → 2048 — ровно лимит по длинной стороне, не ужимается. Если позже класть исходники 2720×1530 — Unity молча сожмёт до 2048×1152 (16:9 сохранится), либо поднять max до 4096 для `bg_*`.
5. **`prepare_backgrounds.py`**: `SOURCES`/ORDER = 9 id (без `arena`); выход `processed/env/bg_<id>.png` → копируется в `Assets/Game/Resources/Art/env/`. Гамма 1.06 / contrast 1.03 / saturation 1.06 уже вшиты; в рантайме доп. тинт для новых фонов не нужен (`Color.white`).
6. **Два источника правды по видам персонажей**: `Resources/Data/GameBalance.asset` (существующие 16 врагов и 7 боссов с легаси `headSprite/weaponSprite/costumeId`) и код-оверрайды: `PuppetEnemy.UniqueHead/UniqueWeapon` (`PuppetEnemy.cs:253-289`), `BossPuppet.BossHeadSprite/BossWeaponSprite` (`BossPuppet.cs:189-241`), `GameBalance.cs:127-242, 279-482` (defaults добавляются только если записи нет) и `PuppetCostume.ForEnemy/ForBoss`. Правка только .asset не изменит тех, кого перекрывает код; правка только .cs не изменит существующие записи .asset. В body-режиме (`characterId`) эти поля перестают быть источником правды — это ещё один плюс рекомендуемого гибрида.
7. **`WorldMap` = 9 комнат** (`WorldMap.cs:190-...`; `NodeCount`), тогда как уровней 10 (`arena` в карту не входит). Смоук проверяет `WorldMap.NodeCount == 9` (`RuntimeSmokeTest.cs:826-831`), `EntryCount >= 13` врагов и `>= 7` боссов (`:857-871`), достижения `>= 15` (`:883`). Эти числа не менять.
8. **`ShotRunner`** (`ShotRunner.cs:20-21`) рендерит 1600×900 (16:9) в RenderTexture; `Camera.aspect` при `targetTexture` = 16:9. Это идеально для проверки формул cover-fit; реальное окно 1920×1080 (ProjectSetup).
9. **`PuppetRig`** (`PuppetRig.cs`) — 11-частный риг, PPU 256; константы `HipsHeight=0.98, KneeDrop=.52, AnkleDrop=.46, ElbowDrop=.46, HandDrop=.40, ShoulderY=.64, ShoulderX=.24, NeckY=.74` (строки 27–34). Пивоты `P` в `Art.cs:7-18`. Внешние потребители используют только `Rig.Action/ActionPhase/Speed01/Grounded/VerticalSpeed/WallSlide/WallDir/Facing/Dead/Rig.Squash/Flash/SetTint`; `HeadTransform` и `Pivot` снаружи не используются (grep) — внутренности можно менять безопасно.
10. **`PuppetCostume.Exists`** (`PuppetCostume.cs:49-57`) проверяет только `costumes/<id>/torso`. Для body-режима нужен отдельный `Art.Get("characters/<id>/body") != Art.Missing`; в `PuppetRig.Create` (`:86-99`) условие «белый тинт для костюма» надо распространить и на body-режим, иначе `tint` из баланса/босса затемнит новую живопись.
11. **Камера**: `CameraRig` Cinemachine, `FollowOffset y=+1.05`, `Confiner2D` по `rt.Bounds`; `GameBootstrap.LoadLevelInternal` (`:154-182`) делает `SetSize(def.CameraSize)` → `LevelBuilder.Build` (внутри создаётся backdrop) → `SetBounds` → `SnapToTarget`. Т.е. **на момент `ParallaxBackdrop.Build` камера ещё может иметь размер/позицию прошлого уровня** → fit и позицию фона считать в `LateUpdate`, а в Build лишь первичная инициализация. В кат-сценах `FocusOn` уменьшает orthoSize (5.0–6.4) — фон должен пересчитываться и оставаться покрытым (он покрыт с запасом, т.к. overscan и cover по текущему view).
12. **Свет**: `Util.NewRenderer` (`Util.cs:76-89`) ставит URP `Sprite-Lit-Default`; `LightingRig.ApplyLevelMood` (`:63-89`) меняет global Light2D (ice — синий 0.82, corridor — 0.72, cabinet — 0.95; остальные тёплый 0.9). Точки света декора/ambience тоже влияют на lit-спрайты. Новые `bg_*` по умолчанию **оставить lit**, как сейчас: палитра уже тёмная (средняя яркость foyer 45, opera 49 при старой ~38), глобальный 0.9 слегка ужмёт. Если на скриншотах живопись покажется слишком тёмной/жёлтой — переключить только far-слой на unlit (`Art.UnlitMaterial()` = `new Material(Shader.Find("Sprites/Default"))`, кэшировать) и при необходимости подкрутить `BackdropSpec.Tint`. Это один флаг в спеке, не переписывание.
13. **`LevelAmbience`** (только ice/corridor/cabinet) рисует world-space additive glow'ы на `Sorting.BackdropMid +2..+5` (-298…-295) — они остаются **поверх** нового фона, плюс tint-полоса и частицы на камере. После нового арта tint и верхние glow'ы могут быть избыточны: оставить частицы/виньетку, но уменьшить `tintColor` (строки 111–125) или отключить `BuildWorldGlow` для новых фонов; проверить на 24_ice/26_corridor/27_cabinet. `LevelAmbience` не трогает геометрию/коллайдеры.
14. **Постеры — world-space, новый фон — camera-anchored.** `PosterWall` ставит постеры в фиксированные мировые координаты (`X=23..103, Y≈9`, `PosterWall.cs:21-62`), а фон теперь почти не движется относительно экрана. Постеры будут «плыть» по стене при ходьбе (раньше фон тоже был world-tiled, поэтому совпадало лучше). Это допустимо (они висят поверх), но: (а) **не запекать в новые `bg_*` читаемые афиши/рамы/трофеи**, которые дублируют динамические; (б) проверить скриншоты 02/03/04, 12/13, 14/15; (в) при желании — Phase 2 «якоря афиш в screen-space» (см. §5.1).

---

## 2. (a) Полноэкранные 16:9 фоны: точные правки

### 2.1 Контракт ассетов

- Файлы: `Assets/Game/Resources/Art/env/bg_<levelId>.png`, id ∈ {tutorial, arena, foyer, opera, circus, trial, workshop, ice, corridor, cabinet}.
- 2048×1152 PNG RGB (16:9), непрозрачный, без текста/UI/водяных знаков/логотипов; персонажей и читаемых афиш не рисовать.
- Пивот в коде `P.Center`; PPU для `Art.Get` — 256 (значение не важно, т.к. масштаб считается от `sprite.bounds.size`; 2048×1152/256 = 8×4.5 мира).
- Безопасная зона композиции: при `overscan=1.10` и `dxMax=0.80` экран всегда остаётся внутри изображения с запасом ≥0.53 юнита по X (≈2% ширины) и ≥0.30 юнита по Y (≈2% высоты). Практически: важные детали — в центральных 92% кадра; крайние 4% слева/справа и сверху/снизу — тёмная архитектура/туман; нижние ~30% — спокойные и тёмные (там пол, герой, враги); доминанта — в верхних 2/3 по центру. Новые 16:9 уже соответствуют брифу из `gemini_transcript.md`.
- Никаких горизонтальных продолжений/повторов не требуется; X-wrap не используется.

### 2.2 Спека (поля) — `BackdropSpec` в `ParallaxBackdrop.cs`

Добавить вложенный класс/таблицу:

| поле | значение | смысл |
|---|---|---|
| `Art` | `env/bg_<id>` (строится из `def.Id`) | путь к 16:9 |
| `Overscan` | `1.10f` | во сколько раз фон больше view (cover) |
| `ShiftFracX` | `0.60f` | доля горизонтального запаса, которую можно «израсходовать» сдвигом |
| `ShiftFracY` | `0.55f` | то же по вертикали |
| `MaxShiftX` | `0.80f` юнита | жёсткий кап сдвига X |
| `MaxShiftY` | `0.50f` юнита | жёсткий кап сдвига Y |
| `Tint` | `Color.white` | доп. тинт (для новых фонов не нужен) |
| `Unlit` | `false` (v1) | переключение материала far-слоя на `Sprites/Default` при необходимости |
| `MidArt`, `NearArt` | `null` (опция) | будущие слои глубины `env/bg_<id>_mid/_near`, 16:9 RGBA (см. §2.7) |

Значения по умолчанию едины для всех 10 уровней — таблица нужна только чтобы не хардкодить магические числа в `LateUpdate` и дать точки тюнинга. Для 16:9 и S∈[6.8,7.8] формула даёт:
`mx = 0.05*viewW ∈ [1.21, 1.39]`, `my = 0.05*viewH ∈ [0.68, 0.78]` → фактический сдвиг **±0.73…0.80 юнита по X** и **±0.37…0.43 по Y** (ровно «±0.4–0.8» из согласования). Полная таблица — в `notes/BACKDROP_AND_BIOME_CALCULATIONS.md`.

### 2.3 Формулы (полностью)

Вход: `viewH = 2*cam.orthographicSize`, `viewW = viewH*cam.aspect`; `sw,sh = sprite.bounds.size` (мировые, из PPU); `W,H = rt.Width, rt.Height` (границы уровня, `rt.Bounds`); `camX,camY = cam.transform.position`.

```csharp
// 1) cover-fit с overscan; для 16:9-экрана и 16:9-плитки сокращается до bandH = viewH*Overscan
float cover = Mathf.Max(viewW / sw, viewH / sh) * spec.Overscan;
float bgW = sw * cover, bgH = sh * cover;
far.localScale = new Vector3(cover, cover, 1f);

// 2) запас по краям (гарантированно >= 0 на любом aspect)
float mx = Mathf.Max(0f, (bgW - viewW) * 0.5f);
float my = Mathf.Max(0f, (bgH - viewH) * 0.5f);
float dxMax = Mathf.Min(spec.MaxShiftX, mx * spec.ShiftFracX); // 0.73..0.80
float dyMax = Mathf.Min(spec.MaxShiftY, my * spec.ShiftFracY); // 0.37..0.43

// 3) нормированный прогресс камеры по уровню (0 — левый/нижний край, 1 — правый/верхний)
float ux = (W - viewW) > 0.01f ? Mathf.Clamp01((camX - viewW * 0.5f) / (W - viewW)) : 0.5f;
float uy = (H - viewH) > 0.01f ? Mathf.Clamp01((camY - viewH * 0.5f) / (H - viewH)) : 0.5f;

// 4) ограниченный «противоход»: камера идёт вправо/вверх, фон отстаёт и смещается влево/вниз
float dx = (ux - 0.5f) * 2f * dxMax;   // 0 в центре уровня
float dy = (0.5f - uy) * 2f * dyMax;   // 0 в центре; снизу уровень -> фон поднят (виден низ), сверху -> опущен (виден верх)

// 5) фон привязан к камере (а не к миру) + сдвиг
far.position = new Vector3(camX - dx, camY + dy, 0f);
```

**Доказательство отсутствия швов.** По X: `|dx| ≤ dxMax ≤ 0.60*mx < mx`; левая/правая кромки изображения всегда за пределами view (запас ≥ 0.4*mx ≈ 0.53 юнита). По Y: `|dy| ≤ dyMax ≤ 0.55*my < my`; запас ≥ 0.45*my ≈ 0.30–0.35 юнита. При этом изображение **не тайлится вообще** (drawMode Simple, один спрайт) — повторов нет ни при какой длине уровня. На крайних камерах (упор в границу) смещение максимально и всё равно не достигает края. `uy`/высота: при камере у низа фон поднят на dyMax (видна нижняя часть живописи), при подъёме камеры фон опускается на −dyMax (видна верхняя часть) — вертикальный параллакс есть, края не оголяются. При уменьшении orthoSize в кат-сценах cover пересчитывается от текущего view — фон остаётся заполненным; при 16:9/4:3/21:9 формула cover-fit + запас работает на любом aspect (на 21:9 mx может стать 0 → dxMax=0, зато my растёт; на 4:3 mx растёт). При изменении размера окна — пересчёт каждый кадр (дёшево, 10 операций).

### 2.4 Правки `ParallaxBackdrop.cs` (по строкам)

Файл: `Assets/Game/Scripts/Level/ParallaxBackdrop.cs` (224 строки).

1. **Поля (строки 8–13)**: убрать/оставить `farBase/midBase`, добавить:
   `public static ParallaxBackdrop Active { get; private set; }`, `public bool UsesNewArt { get; private set; }`, `public string BackdropKey { get; private set; }`, `Bounds bounds; float width, height; float cover;`, `Vector2 bgSize;`.
   `center` и `cam` оставить (нужны legacy).
2. **`Build` (24–109)**: после градиента (30–37) и до старого `Art.Get(PaintedKey...)` (39):
   ```csharp
   string key = "env/bg_" + (rt.Def != null ? rt.Def.Id : "tutorial");
   Sprite full = Art.Get(key, P.Center);
   if (full != Art.Missing)
   {
       var sr = Util.NewRenderer("FullscreenBackdrop", transform, Sorting.BackdropFar);
       sr.sprite = full;
       sr.drawMode = SpriteDrawMode.Simple;      // НЕ SetTiled!
       sr.color = Color.white;
       far = sr.transform;
       bgSize = full.bounds.size;
       bounds = rt.Bounds; width = rt.Width; height = rt.Height;
       UsesNewArt = true; BackdropKey = key; Active = this;
       ApplyFit(2f * rt.Def.CameraSize, 16f / 9f); // стартовый fit до первого LateUpdate
       return;                                    // legacy painted/слои/TopLight не создаём
   }
   // ... старый код 39–108 без изменений — fallback ...
   ```
   `return` до `TopLight` (98–108) отключает 5 world-space софитов для новых фонов (в живописи уже есть свет; при желании позже — 2 экранных additive-пятна в `LateUpdate`). Если новый ассет отсутствует — выполняется старый код целиком (безопасный поэтапный rollout). Legacy-ветку вынести в `BuildLegacy(rt)` (механическая правка, строки 39–108).
3. **`PaintedKey` (112–139), `PaintedTint` (142–156)**: не трогать — только legacy. `BackdropTint` для новых фонов = `Color.white` (палитра уже в PNG; `prepare_backgrounds.py` применил gamma/contrast/sat). Если понадобится холодный/золотой грейд — задавать в `BackdropSpec`, не через `PaintedTint`.
4. **`LateUpdate` (219–241)**: 
   ```csharp
   if (far == null) return;
   if (cam == null) { cam = Camera.main; if (cam == null) return; }
   if (!UsesNewArt) { Vector3 d = cam.transform.position - center; far.position = farBase + new Vector3(d.x*0.06f, d.y*0.03f, 0f); if (mid != null) mid.position = midBase + new Vector3(d.x*0.12f, d.y*0.05f, 0f); return; }
   float viewH = 2f * cam.orthographicSize, viewW = viewH * cam.aspect;
   cover = Mathf.Max(viewW / bgSize.x, viewH / bgSize.y) * Overscan;
   far.localScale = new Vector3(cover, cover, 1f);
   float bgW = bgSize.x * cover, bgH = bgSize.y * cover;
   float mx = Mathf.Max(0f, (bgW - viewW) * 0.5f), my = Mathf.Max(0f, (bgH - viewH) * 0.5f);
   float dxMax = Mathf.Min(0.80f, mx * 0.60f), dyMax = Mathf.Min(0.50f, my * 0.55f);
   float ux = (width - viewW) > 0.01f ? Mathf.Clamp01((cam.transform.position.x - viewW*0.5f) / (width - viewW)) : 0.5f;
   float uy = (height - viewH) > 0.01f ? Mathf.Clamp01((cam.transform.position.y - viewH*0.5f) / (height - viewH)) : 0.5f;
   far.position = new Vector3(cam.transform.position.x - (ux - 0.5f) * 2f * dxMax,
                              cam.transform.position.y + (0.5f - uy) * 2f * dyMax, 0f);
   ```
   `ApplyFit(float viewH, float aspect)` — тот же `cover`, для начального кадра в `Build`. Z-позиция: `Util.NewRenderer` создаёт объект с z=0 (sorting order решает); можно оставить 0, как у старого far.
5. **Не менять**: `Sorting.BackdropFar = -400` (Additive glows остаются выше: `BackdropMid+2`=-298), `Create` (15–22), `MakeGradient` (198–217), `GradientTop/Bottom` (158–182).
6. **Тюнинг после скриншотов**: если сдвиг кажется заметным — уменьшить `ShiftFracX` до 0.45 (факт. ±0.59–0.62), `ShiftFracY` до 0.40 (±0.27–0.31); если хочется «глубже» — overscan 1.12 и ShiftFracX 0.65 (но не более 0.70: `|dx|≤0.7*mx` даёт запас 0.3mx). Не увеличивать overscan выше 1.12 без пересмотра safe-area: 1.10 уже обрезает 4.5% с каждой стороны (9% суммарно по каждой оси). 

### 2.5 Правки `Art.cs`

Файл: `Assets/Game/Scripts/Core/Art.cs`.

1. **`P` (7–18)**: добавить `public static readonly Vector2 BodyFoot = new Vector2(0.5f, 0f);` (для body-спрайтов, §4.4).
2. **`Get` (40–93), wrap (76–81)** — заменить блок:
   ```csharp
   tex.filterMode = FilterMode.Bilinear;
   if (path.StartsWith("env/bg_"))
   {
       if (tex.wrapMode != TextureWrapMode.Clamp) tex.wrapMode = TextureWrapMode.Clamp; // fullscreen, не тайлим
   }
   else if ((TilingPaths.Contains(path) || path.StartsWith("env/painted_") || path.StartsWith("env/tiles/"))
            && tex.wrapMode != TextureWrapMode.Repeat)
   {
       tex.wrapMode = TextureWrapMode.Repeat;
   }
   ```
   `TilingPaths` (29–32) оставить как есть (туда не добавлять `bg_*`); префикс `env/tiles/` покрывает все тайлы. `env/painted_` остаётся для legacy. Новые `bg_*` получают Clamp.
3. **Не использовать `Art.SetTiled` / `Art.Tiled` (197–218)** для фонов. `Art.Tiled`/TilingPaths остаются для тайлов/декора. `Art.Missing`-fallback: при `bg` == `Art.Missing` → legacy (уже в §2.4).
4. **(опционально) `Art.UnlitMaterial()`** рядом с `LitMaterial()` (234–250): `new Material(Shader.Find("Sprites/Default"))`, кэш; использовать только если `BackdropSpec.Unlit=true` или `LevelAmbience`-глоу пересветит. Новый фон сейчас идёт через `Util.NewRenderer` → `Sprite-Lit-Default` (как старый painted).
5. Caching: `Art.Get(key, P.Center)` c PPU 256 → ключ `key|0.500|0.500|256.0`; один спрайт на уровень; 2048×1152@256 = 8×4.5 (bounds.size). Менять PPU не нужно; `bounds.size` берётся из спрайта.

### 2.6 Правки `ArtImporter.cs` (импорт 16:9)

Строки 10–56. Для `bg_*` (подпапка Resources/Art):
- `importer.wrapMode = TextureWrapMode.Clamp;` (в `OnPreprocessTexture`, до/после существующих настроек; в рантайме `Art.Get` тоже выставит Clamp — двойная страховка).
- `importer.maxTextureSize = 2048` уже подходит для 2048×1152; НЕ трогать. Если решите класть `source/*_neon.jpg` (2720×1530) напрямую — поднять для `bg_*` до 4096 и включить `mipmapEnabled` (иначе 2720→1080/900 даёт алиасинг); но рецепт `prepare_backgrounds.py` уже даёт 2048×1152 — лучше использовать его.
- `textureCompression = Uncompressed` (10×2048×1152×4B ≈ 94 MB VRAM) — терпимо; при желании для `bg_*` `CompressedHQ` (BC7) + `alphaIsTransparency=false` (RGB). `alphaIsTransparency=true` на RGB без альфы безвредно.
- Не ставить `bg_*` в `TilingNames` (там только `plank/wall/...`).
- После изменений — `verify_unity.ps1` (компиляция) или просто переоткрыть редактор: Unity переимпортирует по `.meta`; убедиться, что в `bg_*.png.meta` `wrapU/wrapV = 1` (Clamp) или как минимум не Repeat.

### 2.7 Опции и длинные уровни

- **Один фон на локацию** — базовый и рекомендуемый вариант: 10 fullscreen-плиток; на длинном уровне (140–160) камера проходит весь уровень, фон «дышит» на ±0.73–0.80 по X, без повторов. Это соответствует «1 локация = 1 цветовой ключ + 1 архитектурная доминанта».
- **Если нужна смена сцены на длинном уровне (опция, не для v1):** класть `env/bg_<id>_2.png` и кроссфейдить по прогрессу: два SpriteRenderer'а с одинаковым cover/drift; `a = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.42f, 0.58f, ux))`; `second.color = new Color(1,1,1,a)`, `first.color = new Color(1,1,1,1-a)`. Заранее задать список `<id>` с второй плиткой (например, foyer, opera, circus, workshop, ice). Альтернатива без новых ассетов — оставить один фон.
- **Три слоя глубины (опция под бриф):** `env/bg_<id>_mid.png` / `_near.png` (16:9 RGBA, 2048×1152), те же формулы, свои overscan (например 1.14/1.18) и множители `dxMax/dyMax` (1.3×/1.7×), sorting `BackdropFar + 16`, `+32` (оба < `BackdropMid=-300`); при отсутствии файла — не создавать. `Build` создаёт массив слоёв; `LateUpdate` считает cover/сдвиг для каждого. v1 можно запустить только с far.
- **Fallback:** если `env/bg_<id>` нет → старый painted-путь без изменений. Проверить: временно переименовать один `bg_*.png` → `verify_shots` должен дать старую картинку; потом вернуть.

### 2.8 Проверка фонов (критерии приёмки)

1. `Tools/art_redesign/notes/verify_backdrop_math.py` (приложен) — проверяет для каждого id: файл есть, 16:9 (2048×1152), `dxMax<=mx`, `dyMax<=my`; печатает таблицу. Запуск: см. notes.
2. `verify_shots.ps1`: 1600×900; сравнить `02_foyer` / `03_foyer_boss` (x=100) / `04_foyer_door` (x=124), `12_opera`/`13_richter`, `14_circus`/`15_bonnie`, `24_ice`/`25_black`, `26_corridor`, `27_cabinet`/`28_director`, `01_tutorial`, `16_trial`, `20_workshop`, arena — новый фон, без вертикальных полос/швов/повторов; персонаж и платформы читаемы на фоне; верх/низ не обрезают доминанту.
3. Визуальный «стресс-тест»: временно `overscan=1.10`, пройтись камерой в 4 угла уровня (низ-лево, низ-право, верх-лево, верх-право) — края не оголяются; при 21:9/4:3 (если есть возможность) — тоже.
4. В `RuntimeSmokeTest` добавить (по образцу `ValidateFoyer`): после загрузки каждого уровня проверять `ParallaxBackdrop.Active != null && Active.UsesNewArt && Active.CoversView(cam)` (метод `CoversView` возвращает `|far.x-cam.x| ≤ mx` и `|far.y-cam.y| ≤ my` и `bgW≥viewW, bgH≥viewH`); при отсутствии `bg_*` — считать предупреждением, не Fail (поэтапный rollout). Достаточно 5–10 строк логики; тайминги смоука не меняются (проверка в уже существующих точках).
5. `check_art_refs.py` не видит динамический `("env/bg_" + id)` — расширить его или добавить проверку в `verify_backdrop_math.py` (10 файлов).

---

## 3. (b) Уникальные тайлы и палитры биомов

### 3.1 Биомы и соответствие уровней (8 биомов × 10 уровней)

| biome key | уровни | цветовой ключ (стартовый, уточнять по bg) | wall | top | platform | spikes |
|---|---|---|---|---|---|---|
| `theatre` | `tutorial`, `arena`, `foyer` | изумруд/тёмный камень #182017–#3d3c2b, золото #B08A3E, свеча #FFE3B0 | `env/tiles/theatre/wall` | `.../top` | `.../platform` (опц.) | `.../spikes` (опц.) |
| `opera` | `opera` | вино/тёмный камень #1B1512–#524B41, золото #C79A4A, холодный свет #747977 | `env/tiles/opera/wall` | top | platform | spikes |
| `circus` | `circus` | шатёр/дерево #1E150F–#6A543E, амбра #E0A45C, крем #D9CDB8 | `env/tiles/circus/wall` | top | platform | spikes |
| `trial` | `trial` | камень #171611–#74624F, кость #D9CDB8, эмбер #C4552E | `env/tiles/trial/wall` | top | platform | spikes |
| `workshop` | `workshop` | мох/сланцы #24343A, латунь #B08A3E, дерево #5B4332 | `env/tiles/workshop/wall` | top | platform | spikes |
| `ice` | `ice` | #0D1A2E–#7FB6E6, иней #EAF4FF, лёд | `env/tiles/ice/wall` | top | platform | spikes |
| `corridor` | `corridor` | умбра #2B1D18, ржавчина #7A4A32, пыль #C79A6A | `env/tiles/corridor/wall` | top | platform | spikes |
| `cabinet` | `cabinet` | оксблад #2A1118, махагон #3A2018, золото #D2A255 | `env/tiles/cabinet/wall` | top | platform | spikes |

Палитры — стартовые ключи; фактические средние цвета 4 готовых `bg_*`: foyer #0c130e/#182017/#3d3c2b/#766d52; opera #1b1512/#35221d/#524b41/#747977; circus #1e150f/#503d2d/#6a543e/#8c775a; trial #171611/#403429/#74624f. **Тайлы должны быть темнее/приглушённее фона** (стены — задний план, топ — акцент), иначе платформы/герой теряются. Для трёх локаций Акта III значения тинтов из текущего `StaticTint` и `DecorTint` можно оставить как «fallback tint», но при наличии своих тайлов — `Color.white` (цвет уже в текстуре).

### 3.2 Контракт тайловых ассетов

Все — в `Assets/Game/Resources/Art/env/tiles/<biome>/` (RGBA PNG; оригинальные `env/wall`, `env/plank`, `env/spikes`, `env/curtain` и т.д. **не трогать** — fallback и мир).
- `wall.png` — **256×256**, opaque (alpha 255), бесшовный по X и Y; тёмный камень/обои/мрамор; Tile-ассет создаётся с `P.Center`; 1 тайл = 1 клетка. Без крупных деталей, повторяющихся на каждом тайле (тайл повторяется на каждой клетке стены! — рисунок должен быть ненавязчивым, пятно/шум, без «лиц»/крупных объектов).
- `top.png` — **256×64**, opaque, бесшовный по X; верхняя кромка пола (карниз/доска/лёд); `P.Center`; натягивается на `(run, 0.34)` и `(run, 0.26)`; допускается лёгкий выступ/тень вниз.
- `platform.png` — опционально, **256×64**, opaque, бесшовный по X; если нет — используется `top.png`. В `MakeTiled` размеры те же (0.26).
- `spikes.png` — опционально, **64×48**, RGBA, `P.Base`, PPU **64** (как `env/spikes`: `Art.Get("env/spikes", P.Base, 64f)` → клетка 1 юнит); если нет — `env/spikes`, тинт `HazardTint`.
- (Phase 2, опционально) `curtain.png` 512×1024, `pillar.png` 256×1024 (P.Base) и т.д. — по тем же именам/размерам; в v1 декор можно оставить общим + палитра через `DecorTint`.

Требования к бесшовности: `wall` — левая колонка ≈ правая + верхняя строка ≈ нижняя; `top/platform` — только левая ≈ правая. Порог: `mean|col0-colW-1| ≤ ~6/255` (для 256 px; текущий `env/wall` — 1.05/1.13, `plank` — 1.78/5.6). Если ширина < 256 — `Art.Get` всё равно растянет? Нет: `Art.Tiled` использует нативный размер `bounds.size` (px/PPU=px/256). **Не менять размеры холста** — иначе период тайлинга изменится и появятся нецелые клетки. (Для `makeTiled` SpriteRenderer, `bounds.size` нативного спрайта = 1×0.25; при 256×64 всё совпадает с текущим `env/plank`.)

### 3.3 Новая таблица `BiomeTheme` (runtime, новый файл `Assets/Game/Scripts/Level/BiomeTheme.cs`)

```csharp
namespace Puppeteers {
  public static class BiomeTheme {
    // 8 биомов; tutorial/arena/foyer -> "theatre"
    public static string BiomeFor(string levelId) { ... }
    // Возвращает biome-путь, если PNG существует в Resources, иначе legacy-путь (env/wall, env/plank, env/spikes)
    public static string WallSprite(string levelId);      // "env/tiles/<b>/wall" | "env/wall"
    public static string TopSprite(string levelId);       // "env/tiles/<b>/top"  | "env/plank"
    public static string PlatformSprite(string levelId);  // "env/tiles/<b>/platform" | TopSprite
    public static string HazardSprite(string levelId);    // "env/tiles/<b>/spikes" | "env/spikes"
    public static bool HasTileSet(string levelId);
    public static Color WallTint(string levelId);         // белый, если есть свой wall; иначе legacy StaticTint
    public static Color TopTint(string levelId);          // белый, если есть top; иначе legacy
    public static Color PlatformTint(string levelId);
    public static Color HazardTint(string levelId);       // белый | напр. лёд — голубоватый
    public static Color DecorTint(string levelId, char symbol, Color fallback);
    public static Color DecorLightColor(string levelId, char symbol);
    public static float DecorLightIntensity(string levelId, char symbol);
    public static Color GlobalLight(string levelId); public static float GlobalIntensity(string levelId);
  }
}
```
Реализация `HasSprite(path)`: `Resources.Load<Texture2D>("Art/" + path) != null` (работает и в Editor-бейкере; на 10 уровней — единичные вызовы). Кэшировать не обязательно; при желании — `Dictionary<string,bool>` со сбросом в `[RuntimeInitializeOnLoadMethod]`. 
- `BiomeFor`: `opera→opera; circus→circus; trial→trial; workshop→workshop; ice→ice; corridor→corridor; cabinet→cabinet; tutorial/arena/foyer→theatre; default→theatre`.
- Старые значения `StaticTint`/`DecorTint`/`DecorLightColor`/`DecorLightIntensity` для ice/corridor/cabinet перенести в `BiomeTheme` (чтобы ASCII-fallback и бейкер не разошлись); для новых 5 биомов задать свои (стартовые — палитра выше); `LightingRig.ApplyLevelMood` (63–89) заменить на `global.color=BiomeTheme.GlobalLight(id); global.intensity=...`; для новых фонов можно ослабить цветной сдвиг (в `bg_*` уже цвет) — например intensity 0.9 (theatre), 0.92 (opera), 0.9 (circus), 0.88 (trial), 0.9 (workshop), 0.85 (ice), 0.78 (corridor), 0.95 (cabinet). Подбирать по скриншотам.

### 3.4 Правки `LevelSceneBaker.cs` (точные)

Файл `Assets/Game/Editor/LevelSceneBaker.cs`.

| строка | было | стало |
|---|---|---|
| 41–43 | один `wallTile = WallTileAsset()` на все | убрать; per-level `BiomeTiles` |
| 55–59 | `BakeLevel(id, wallTile, ...)` | `BakeLevel(id, ...)`, внутри — `BiomeTiles bt = LoadBiomeTiles(id)` |
| 67–90 | параметры общие | + `BiomeTiles` / per-level `wallTile, top, platform, spikes` |
| 80 | `BuildSolidTilemap(rt, wallTile, lit)` | `BuildSolidTilemap(rt, bt.Wall, lit)` |
| 81–82 | `BuildTops(rt, plank, lit)` / `BuildPlatforms(rt, plank, lit)` | `BuildTops(rt, bt.Top, lit)` / `BuildPlatforms(rt, bt.Platform, lit)` |
| 83 | `BuildHazards(rt, spikes, lit)` | `BuildHazards(rt, bt.Spikes, lit)` (+ цвет) |
| 122 | `tilemap.SetColor(cell, LevelBuilder.StaticTint(rt.Def.Id, false))` | `tilemap.SetColor(cell, BiomeTheme.WallTint(rt.Def.Id))` (после фикса flags) |
| 139–171 | плашка одна | `MakeTiled(..., BiomeTheme.TopTint(rt.Def.Id))` |
| 212–214 | tint `StaticTint(id,true)` | `BiomeTheme.PlatformTint(id)` |
| 244–247 | `sr.color = Color.white` | `sr.color = BiomeTheme.HazardTint(rt.Def.Id)` |
| 275–343 | `LevelBuilder.DecorTint/LightColor/LightIntensity` | `BiomeTheme.*` (делегаты или прямые вызовы) |
| 379–400 `SpriteAsset` | имя ассета = `name` | новые имена: `<Biome>WallSprite`, `<Biome>TopSprite`, ...; путь `Art/env/tiles/<biome>/wall` |
| 402–405 `WallTileAsset()` | `TileAsset("WallTile", SpriteAsset("Art/env/wall", "WallSprite", P.Center))` | `WallTileAsset(string levelId)` → `TileAsset(Biome+ "WallTile", SpriteAsset(path, Biome+"WallSprite", P.Center))`; если нет своих — legacy `WallTile` |
| 408–428 `TileAsset` | `tile.sprite=...; tile.colliderType=Grid; tile.color=white` | **добавить `tile.flags = TileFlags.None;`** (снять LockColor!) |
| 430–478 материалы | ок | не трогать |

**Кэш/инвалидация.** `SpriteAsset` (379–400) и `TileAsset` (408–428) возвращают существующий ассет по пути и не обновляют его, если PNG/размер изменились. Поэтому:
- новые имена ассетов (`TheatreWallSprite`, `TheatreWallTile`, …) создаются один раз; при замене картинки с тем же размером — текстура переимпортируется, спрайт-ассет ссылается на неё; ок.
- если меняются размеры/пивоты или перегенерируется ассет — удалить `Assets/Game/Tiles/<Name>.asset(.meta)` (и `*Sprite.asset`), затем `BakeAll` (он пересоздаст и пере-сохранит все 10 prefab'ов, ссылки обновятся). Не удалять `TileLit.mat/TileAdditive.mat`.
- После `BakeAll` обязательно проверить, что prefab ссылается на новые tile GUID: grep `<biome>.prefab` на GUID `*WallTile.asset.meta`.
- Старые `WallSprite.asset / WallTile.asset` оставить для legacy-уровней без тайлсета / fallback; `IceWall*.asset` — orphan, можно удалить отдельным коммитом.

### 3.5 Правки `LevelBuilder.cs` (ASCII fallback + общие методы)

- `WallSpritePath` (140–143): `return BiomeTheme.WallSprite(levelId);`.
- `StaticTint` (261–275): `return plank ? BiomeTheme.TopTint(levelId) : BiomeTheme.WallTint(levelId);` (сохранить имя — его зовут и бейкер, и легаси; или заменить вызовы; см. таблицу выше).
- `DecorTint` (278–339), `DecorLightColor` (342–355), `DecorLightIntensity` (358–371): делегировать в `BiomeTheme` (значения ice/corridor/cabinet сохранить 1:1).
- `BuildSolids` (218–220): `Art.Tiled(BiomeTheme.WallSprite(id), ..., BiomeTheme.WallTint(id))` — уже вызывает `WallSpritePath/StaticTint`, так что после делегирования достаточно. 
- `BuildTops` (247–248): заменить строку `"env/plank"` на `BiomeTheme.TopSprite(rt.Def.Id)`, тинт — `BiomeTheme.TopTint`.
- `BuildPlatforms` (415–416): `BiomeTheme.PlatformSprite(id)` + `BiomeTheme.PlatformTint`.
- `BuildHazards` (447–451): `string hp = BiomeTheme.HazardSprite(id); ... Art.Get(hp, P.Base, 64f); sr.color = BiomeTheme.HazardTint(id);` (учесть, что путь может быть `env/spikes` без /spikes-подпапки).
- `BuildDecor` (470–553): оставить `env/curtain/pillar/...` (общий декор) в v1, но тинты/свет — через `BiomeTheme`; (опция) для биома с готовыми `env/tiles/<biome>/<decor>.png` подставлять их — добавить `BiomeTheme.DecorSprite(levelId, "pillar")`.
- Убедиться, что ASCII-fallback и bakes используют **одну** `BiomeTheme` (иначе тинты разойдутся).

### 3.6 Проверка биомов

1. `bake_levels.ps1` → лог `LEVEL-BAKE OK: 10 prefabs`; `verify_unity.ps1` → 0 ошибок.
2. Проверка цветов: `Select-String bake/*.prefab 'm_TileColorArray' -Context 0,2`: после фикса `flags` у тайлов с ненулевым тинтом массив содержит 2+ цвета. Если у всех тайлсетов альбедо своё и тинт белый — допустимо 1 запись, но тогда `tile.flags` всё равно должен быть 0 (и проверить `StaticTint` на одном тестовом уровне, например временно вернуть старый тинт).
3. `verify_play.ps1` — смоук (2–4 мин); `verify_shots.ps1` — визуально: Ice/Cabinet/Corridor больше не выглядят как перекрашенные Trial/Foyer; стены/топы читаются, не сливаются с фоном; в 16_trial/20_workshop/12_opera — свои тайлы.
4. `Tools/check_levels.py` и `check_art_refs.py` — без новых MISSING; плюс `verify_backdrop_math.py`.
5. Если тайлы ещё не готовы для биома — его пути автоматически падают на legacy (`env/wall/plank` + старые тинты): можно катить биомы по одному.

---

## 4. (c) Новые персонажи: 3 варианта, рекомендация, точная интеграция body-режима

### 4.1 Три варианта

| | A. Sliced parts (11-частный риг) | B. Portrait/full-body rig (body-спрайт) | C. Гибрид (рекомендован) |
|---|---|---|---|
| Суть | Резать новый лист на `torso/arm_*/leg_*/foot/scarf` + head + weapon; `PuppetRig` без изменений | 1 цельный `body.png` на персонажа; `PuppetRig` получает body-режим; анимации процедурные (tilt/bob/lunge/squash/roll) | Body-режим как общий путь для всех, у кого есть body; старый parts-риг — fallback; позже можно добавить part-паки для героя/боссов |
| Арт-труд | ~20 персонажей × 8–10 частей = 160+ файлов с жёсткими пивотами/ориентацией; ИИ-лист трудно чисто разрезать; 5–12 раб. дней | ~20 иллюстраций + 20 портретов; 1–3 дня на арт-подготовку + 1–2 дня кода | Сначала 20 body; при желании 2–4 «героя» (player, ключевые боссы) — parts-паки вторым проходом |
| Код | 0–0.5 дня (если пивоты совпадут) | ~1–2 дня: новый режим в `PuppetRig` (≈150–200 строк), `PuppetCostume`, `PuppetEnemy`, `BossPuppet` | ~2–3 дня (body-режим + все интеграции + fallback) |
| Риск | Высокий арт-риск (резы, швы, пивоты, «попрыгунчики»); инженерный низкий | Низкий/средний: теряется оригинальная лимб-анимация; но hitbox/бой не зависят от рига; хорошо масштабируется на 20 персонажей | Средний: два пути, но fallback гарантирует работоспособность; основной риск — визуальная читаемость атак (лечится lunge/VFX) |
| Качество | Максимум при идеальных частях | Цельные иллюстрации выглядят цельнее; атаки читаются через lunge + существующие `Vfx.Slash`/вспышки/тилт | Практически как B, с возможностью апгрейда ключевых персонажей |

**Рекомендация — вариант C, ровно как согласовано с lead:** `PuppetRig` сначала пытается собрать цельное тело `characters/<characterId>/body`; если его нет — старый `Build` из частей. Внешние вызовы `PuppetRig.Create` и поля/API не меняются (кроме нового опционального параметра `characterId` в конце сигнатуры) → `PlayerController`, `PuppetEnemy`, `BossPuppet`, `TrainingDummy` правятся точечно. Это даёт полный редизайн 20 бестиарийных персонажей + героя без 160 файлов и без риска сломать бой.

### 4.2 Контракт full-body спрайтов

- Путь: `Assets/Game/Resources/Art/characters/<characterId>/body.png`, грузится как `Art.Get("characters/" + id + "/body", P.BodyFoot)`.
- Холст: рекомендуется **512×768 RGBA** (2:3), полностью прозрачный фон; персонаж в полный рост, **лицом вправо** (+X), оружие/шарф/плащ нарисованы в иллюстрации; ступни/низ обуви — на нижней кромке (прозрачный зазор ≤ 3–4 px), центр массы по X ≈ 256 px. Не обрезать верх/кончики оружия. Допустимы и другие размеры холста — код нормализует по `sprite.bounds.size.y`; важно лишь, чтобы прозрачных полей сверху/снизу было минимум (иначе персонаж «сядет»).
- Pivot: **`P.BodyFoot = (0.5, 0)`** (добавить в `Art.P`). Низ по центру = точка ног; никаких ручных пивотов в импортёре.
- Масштаб: `BodyWorldHeight = 2.4f` юнита при `scale=1` (текущий риг ~2.3–2.5); нормализация: `float norm = 2.4f / bodySprite.bounds.size.y;`. Итоговая высота = `2.4 * scale` из `EnemyBalance.scale` / `BossBalance.scale` (`PuppetEnemy.cs:148`, `BossPuppet.cs:166`): обычные 2.1–3.1; боссы 2.3–2.8; герой 2.4. Если конкретный персонаж должен быть выше/ниже — менять `scale` в данных, не холст. (Опция: `CharacterVisual.BodyHeight` для точечного override, по умолчанию 2.4.)
- PPU при `Art.Get`: 256 (как везде); `bounds.size` для 512×768 = 2×3 мира; `norm=0.8`. Для 1024×1536 — тот же результат (нормализация). **Не полагаться на пиксельную высоту** — нормализация обязательна.
- Тени/эффекты: существующие `Shadow` (в `PuppetEnemy.BuildVisuals` 312–317, `BossPuppet.BuildVisuals` 265–269) и `Vfx` остаются; их масштаб от `Scale` уже совпадает.
- `characterId` (уникальные, без коллизий enemy/boss):
  `player`, `dummy`; враги: `grunt`, `executioner`, `guard`, `usher`, `porter`, `conductor`, `violinist`, `juggler`, `strongman`, `clown`, `warden`, `judge`, `trainee`, `mirror`, `chandelier`; боссы: `boss_usher`, `boss_richter`, `boss_bonnie`, `boss_shadow`, `boss_puppeteer`, `boss_black`, `boss_director`.
  (Ключевой момент: `boss.black` сейчас носит костюм `boss_richter`, `boss.director` — `boss_puppeteer`, `boss.shadow` — `shadow`; для body-режима нужны **свои** characterId, иначе боссы снова получат чужое тело.)
- NPC Кристиан: отдельный путь `npc/christian_sitting.png`, 256×320, `P.Base`; при замене — либо те же 256×320 (масштаб 1.8 в V2 остаётся), либо пересчитать `TraderKris.cs:51` scale (если холст ×2 → 0.9 и т.п.). Портрет — отдельный файл `portraits/christian.png`.

### 4.3 Правки `PuppetRig.cs` (body-режим; ядро)

Файл `Assets/Game/Scripts/Player/PuppetRig.cs`.

**Новые поля/константы:**
```csharp
const float BodyHipHeight = 0.95f;     // ось вращения тела (примерно бёдра)
const float BodyWorldHeight = 2.4f;    // высота при scale=1
public bool BodyMode { get; private set; }
public string CharacterId { get; private set; }
SpriteRenderer bodyRenderer;
Transform bodyPivot;                    // = Pivot (переиспользуем)
float bodyNorm = 1f;
float curTilt, curLunge, curBob;
```

**`Create` (73–102):** добавить последний опциональный параметр `string characterId = null`.
```csharp
rig.CharacterId = characterId;
rig.Build(withWeapon, headSprite, headScale, withScarf, weaponSprite); // внутри: TryBuildBody ? ... : части
bool costumed = PuppetCostume.Exists(rig.CostumeId);
if (rig.BodyMode || costumed) rig.SetTint(Color.white);       // новая живопись не тонируется
else if (rig.CostumeId != PuppetCostume.Player) { ... }        // старый fallback-тинт как был
else rig.SetTint(tint);
```
(важно: `Create` теперь проверяет `rig.BodyMode`; `SetTint` вызывается после `Build`, `CacheRenderers` уже внутри `Build`.)

**`Build` (104–144):** в начале `if (TryBuildBody()) return; else { старый код } `.
```csharp
bool TryBuildBody()
{
    if (string.IsNullOrEmpty(CharacterId)) return false;
    Sprite s = Art.Get("characters/" + CharacterId + "/body", P.BodyFoot);
    if (s == Art.Missing) return false;
    BodyMode = true;
    Pivot = Util.NewChild("Pivot", transform, new Vector3(0f, BodyHipHeight, 0f)).transform;
    bodyRenderer = Util.NewRenderer("Body", Pivot, SortingBase);
    bodyRenderer.sprite = s;
    bodyRenderer.sortingOrder = SortingBase;
    bodyRenderer.transform.localPosition = new Vector3(0f, -BodyHipHeight, 0f); // ступни в (0,0) корня
    bodyNorm = BodyWorldHeight / Mathf.Max(0.01f, s.bounds.size.y);
    bodyRenderer.transform.localScale = new Vector3(bodyNorm, bodyNorm, 1f);
    HeadTransform = Util.NewChild("HeadAnchor", Pivot, new Vector3(0f, 1.2f, 0f)).transform; // для совместимости
    CacheRenderers();
    return true;
}
```
Иерархия: root (ступни, localScale = scale×Facing — как раньше, строки 535–538) → `Pivot` (бёдра 0.95, tilt/roll/bob) → `Body` (локально y=−0.95, pivot `P.BodyFoot`, scale `bodyNorm`). При `Facing=−1` существующий флип `transform.localScale.x` (535–538) отражает всё тело. При `Dead`/падении не выходить ниже пола: `bob` ограничивать (см. ниже).

**Анимации `AnimateBody(dt)`** — вызывать из `LateUpdate` вместо `Animate(dt)`, если `BodyMode` (`LateUpdate` 238: `if (BodyMode) AnimateBody(dt); else Animate(dt);`). Общий подход: считать целевые `tilt` (градусы вокруг Z, + — наклон вперёд по ходу), `lunge` (локальный X, + вперёд; на Y не влияет), `bob` (Y вверх), `squash` (уже есть; применить к `Body` scale: `bodyNorm*(1+squash*0.35)` по X, `bodyNorm*(1-squash*0.35)` по Y); сглаживать `Mathf.Lerp(..., 1-exp(-k*dt))`; `Pivot.localPosition = (curLunge, BodyHipHeight+curBob, 0)`; `Pivot.localRotation = Euler(0,0,curTilt)`. Значения `Action/Phase/Speed01/Grounded/VerticalSpeed/WallSlide/WallDir/Facing/Dead` — те же, что сейчас заполняют `PlayerController` (поиск/строки 1519–1584) и враги.

| Состояние | tilt (°) | lunge X | bob / прочее |
|---|---|---|---|
| Idle (None) | `sin(idlePhase*1.25)*1.6` | 0 | bob `sin(idlePhase*1.25)*0.012`; лёгкое squashY 1±0.01 |
| Run (`Speed01>0.06`) | `-(4+5*Speed01) + sin(runPhase)*2` | `sin(runPhase)*0.03*Speed01` | `runPhase += dt*(7+9*Speed01)`; bob `|sin(runPhase)|*0.05*Speed01`; (2-й кадр не нужен; при желании — опц. `body.png` flip-вариант) |
| Air / jump (`!Grounded`) | `-5 + clamp(VerticalSpeed*0.05,-1,1)*6` | 0 | bob 0.0 |
| WallSlide | `-WallDir*8` | `-WallDir*0.04` | |
| Dodge | `-360*ActionPhase` вокруг `Pivot` (кувырок) | 0 | `Pivot.y = BodyHipHeight + 0.04*sin(pi*phase)`; по окончании вернуть 0 (не накапливать) |
| Light | windup=`clamp01(p/0.35)`, swing=`clamp01((p-0.3)/0.25)`: `-8*windup → +14*swing → -2` | `0 → +0.14*swing → 0` | `k=26` для сглаживания; в момент swing — `Rig.Flash`/Vfx уже делает PlayerController; можно `Squash(0.15)` при попадании |
| Heavy | `-14 → +20 → -2` | `0 → +0.20 → 0.04` | k=26 |
| Parry | `-5 → +10 → 0` | `0 → +0.07 → 0` | k=26 |
| Ranged | `-8*raise` (raise=clamp01(p*3.6)) | `-0.06*raise` | лёгкий откат; `targetScarf` не нужен |
| Hurt | `-20*(1-p) - 4` | `-0.10*(1-p)` | |
| Stagger | `8 + sin(ActionPhase*18)*7` | 0 | |
| Dead | `min(85, 85*smooth01(p))`; | `-0.05` | опустить `Pivot.y` до `BodyHipHeight - 0.10` (не ниже пола); либо `tilt=80` и `bob=-0.08`; по завершении не дёргать |
| Charge (враг) | `-14*charge` → +... | `-0.10*charge` | как в старом риге: замах назад → бросок вперёд; при `Strike` враг и так двигается физически |

Важно: для `Light/Heavy/Parry` врагов и героя `ActionPhase` уже идёт 0→1; `Vfx.Slash`/хитбоксы не зависят от рига. Для `Dead` существующее `Animate` ставит `targetTorsoLean=-58`, оружие и т.п.; body-режим просто заваливает корпус назад/вперёд.
Дополнительно в `AnimateBody`: сохранить `squash = Mathf.MoveTowards(squash, 0f, dt*4f)` и применять к `bodyRenderer.transform.localScale`; `Pivot.localScale = Vector3.one` (не дублировать squash). `ApplyColors`/флеш работают автоматически, т.к. `renderers` кэшируются в `Build` (включая `bodyRenderer`). `Flash`/SetTint — как раньше.
**Fallback:** если body-файла нет — `TryBuildBody` возвращает false, создаются все старые части (строки 106–143); ничего не ломается.

### 4.4 `PuppetCostume.cs` — маппинг characterId

Добавить (рядом с `ForEnemy/ForBoss`, строки 60–129):
```csharp
public static string CharacterForBoss(string bossId) {
  switch (bossId) { case "boss.usher": return "boss_usher"; case "boss.richter": return "boss_richter";
    case "boss.bonnie": return "boss_bonnie"; case "boss.shadow": return "boss_shadow";
    case "boss.puppeteer": return "boss_puppeteer"; case "boss.black": return "boss_black";
    case "boss.director": return "boss_director"; default: return "boss_usher"; } }
public static string CharacterForEnemy(EnemyKind kind, string levelId) {
  switch (kind) { case EnemyKind.Grunt: return "grunt"; case EnemyKind.Executioner: return "executioner";
    case EnemyKind.Guard: return "guard"; case EnemyKind.Usher: return "usher"; case EnemyKind.Porter: return "porter";
    case EnemyKind.Conductor: return "conductor"; case EnemyKind.Violinist: return "violinist";
    case EnemyKind.Juggler: return "juggler"; case EnemyKind.Strongman: return "strongman";
    case EnemyKind.Clown: return "clown"; case EnemyKind.Warden: return "warden"; case EnemyKind.Judge: return "judge";
    case EnemyKind.Trainee: return "trainee"; case EnemyKind.Mirror: return "mirror";
    case EnemyKind.Chandelier: return "chandelier"; default: return "dummy"; } }
public static string BodyPath(string characterId) => "characters/" + characterId + "/body";
```
`ForEnemy/ForBoss/Exists/PartPath/FallbackTint` оставить без изменений — они обслуживают parts-fallback. `CharacterForEnemy` **не зависит от levelId** (иначе один и тот же Grunt в разных актах получал бы разные body; если захотите разные — можно потом). Внимание: `ChandelierMimic` (`ChandelierMimic.cs:95-96`) спавнит `EnemyKind.Chandelier` с `level=null`, затем ставит `LocationId="opera"`; на characterId это не влияет.

### 4.5 `PuppetEnemy.cs` — точечные правки

- Поля (66–72): добавить `public string CharacterId = "";`.
- `Setup` (после 169–171): `CharacterId = PuppetCostume.CharacterForEnemy(kind, LocationId);`.
- `BuildVisuals` (308–309): добавить последний аргумент `CharacterId`:
  `rig = PuppetRig.Create(transform, Vector3.zero, Tint, Scale, true, Sorting.Enemy, HeadSprite, HeadScale, false, WeaponSprite, CostumeId, CharacterId);`
- Тинт: `PuppetRig.Create` уже ставит `Color.white` при `BodyMode` (см. §4.3); в `PuppetEnemy` доп. действий не нужно. (`Tint` остаётся для parts-fallback.)
- `UniqueHead/UniqueWeapon` (253–289) и `HeadSprite/WeaponSprite` — не трогать; они используются только в parts-fallback. 
- Щит (`ShieldRenderer`, 319–340): координаты заданы под старый риг (`localPosition (0.34, 1.05)`, scale `0.55×0.82`, sorting `Enemy+2`). Для body-режима проверить визуально Warden/Guard; при необходимости ввести `characterId`-исключение (например, для `warden` сдвинуть к `(0.38, 1.10)`). Щит — отдельный рендерер, не входит в `renderers` рига → не тонируется/флешится (как и сейчас).
- Коллайдер/хитбокс (`BuildVisuals` 300–301) и `Scale` — **не менять**; бой/баланс не затрагиваются.
- Тень (312–317) остаётся.
- `TrainingDummy.cs:54`: при желании добавить characterId `"dummy"` (последний аргумент); иначе fallback на части.

### 4.6 `BossPuppet.cs` — точечные правки

- Поле рядом с `costumeId` (56–59): `string characterId = "";`.
- `Configure` (141–186): после строки 172 (`costumeId = ...`) добавить `characterId = PuppetCostume.CharacterForBoss(BossId);`.
- `BuildVisuals` (254–255): добавить `characterId` последним аргументом `PuppetRig.Create(..., weaponSprite, costumeId, characterId);`.
- **Тинт** (256–261): строки `if (BossId == "boss.black" || BossId == "boss.director") rig.SetTint(tint);` — обернуть: `if (!rig.BodyMode && (BossId == "boss.black" || BossId == "boss.director")) rig.SetTint(tint);`. Иначе новая живопись Блэка/Режиссёра получит холодный/золотой тинт и потеряет авторские цвета. Для parts-fallback поведение сохраняется.
- `BossHeadSprite` (189–219) / `BossWeaponSprite` (222–241): остаются для parts-fallback. После появления body-арта у `boss.black`/`boss.director` старые reuse-цепочки (`boss.black → BossRichter + head_usher + usher_keycane`, `boss.director → BossPuppeteer`) больше не влияют на внешний вид; при желании можно обновить fallback позже.
- Коллайдер (250–251), scale, `withScarf` (253) — не менять; `withScarf` в body-режиме игнорируется (шарф нарисован в теле).
- Кат-сцены (`CutsceneDirector` `FocusOn` 5.0–6.4) работают как раньше; `HeadTransform` (если используется кат-сценами?) — grep показал, что нет; но `TryBuildBody` всё равно выставляет `HeadTransform` для совместимости.

### 4.7 Прочие точки

- `PlayerController.cs:269-270`: добавить characterId `"player"` последним аргументом: `PuppetRig.Create(transform, Vector3.zero, Color.white, 1f, true, Sorting.Player, "player/head", 1.28f, true, "player/blade", null, "player")`. Старые `player/head`, `player/blade` остаются для fallback. 
- `TrainingDummy.cs:54`: `PuppetRig.Create(transform, Vector3.zero, ..., 1f, true, Sorting.Enemy, "player/head", 1f, true, "player/blade", null, "dummy")` (если делаем body для манекена; иначе не трогать).
- `GameBootstrap`/кат-сцены: не трогать.
- `GameBalance.asset`: для body-режима **не требуется**; после редизайна можно почистить/обновить fallback-поля, но только через `BalanceSetup.EnsureAsset`/инспектор, не руками в YAML. Помнить: `EnsureDefaults()` не перезаписывает существующие записи.
- Портреты для бестиария/диалогов — §5.3.

### 4.8 Проверка персонажей

1. `verify_unity.ps1`: 0 ошибок компиляции (сигнатура `Create` с новым опциональным параметром обратно совместима; все вызовы — именованные/позиционные с 11 аргументами; добавить 12-й только в 4 местах).
2. `verify_play.ps1`: смоук проходит весь маршрут; враги/боссы бьют, получают урон, умирают; hitbox'ы не менялись. Обратить внимание на время фаз (анимации не блокируют логику — `AnimateBody` только визуал).
3. `verify_shots.ps1`: кадры 03, 13, 15, 21, 25, 28 (боссы) и 12/14/16/20/24/26/27 (враги) — новые цельные тела, не «мигают» старые части; no missing body; `Flash`/тинт/тень; оружие в руке нарисовано; атаки читаются (lunge/tilt + VFX); в прыжке/уклонении/смерти не уезжает под пол.
4. Проверить fallback: временно переименовать `characters/player/body.png` → должен включиться старый риг без ошибок; вернуть.
5. При желании — `ShotRunner` добавить кадр ближнего боя/уклонения для body-режима (не обязательно; тайминги смоука не менять).

---

## 5. (d) UI, афиши, бестиарий, трофеи

### 5.1 Афиши (замена файлов in-place — 0 строк кода)

Текущие файлы `Assets/Game/Resources/Art/posters/` — 768×1024 RGBA (3:4). Использование:
- `PosterWall.cs:21-62` — 20 расстановок в 5 локациях: Foyer (richter, bonnie, soulless, box13, intermission, workshop, shadow, bow, voice), Opera (richter, box13, workshop), Circus (bonnie, shadow, bow), Ice (workshop, shadow, voice), Cabinet (workshop, voice). `PlacePoster` (159–185): `Art.Get("posters/"+id)`; для `kris` и `bonnie` берёт `_torn` (строка 163); масштаб `spot.Scale 0.56–0.66` задан как локальный scale (при 768×1024 и PPU 256 мир = 3×4 → 1.68–1.98 × 2.24–2.64). Поворот ±1.1–2.6°; цвет `(0.86,0.82,0.75,0.92)`; сорт `BackdropMid+6`.
- `Playbill.cs:98-131` — «программки» используют те же афиши: foyer→kris, opera→richter, circus→bonnie, workshop→workshop, ice→intermission, corridor/cabinet→voice. Масштаб считается от `poster.bounds.size.y` (60–75) → безопасен к смене пикселей; но новый постер не должен быть «афишей с крупным названием», если используется как программка (иначе дубль текста); лучше отдельные `playbills/*` в Phase 2 (правка `PosterFor`, 1 функция).
- `TraderKris.cs:170-195` — `kris_torn`, `richter`, `bonnie` в рамах ресепшна: `scale=0.37`; `AddPosterLabel` y=2.3. `PosterWall` для kris не используется (убрана из Foyer).
- `CutsceneDirector.cs:98-110, 386-391` — `endPoster` = `posters/workshop` в карточке конца акта I (Image 330×440, позиция (0,200)), и в финале возвращается тот же. `endPoster.color=clear` если Missing.
**Контракт замены:** сохранять имена (включая `bonnie_torn`, `kris_torn`), 768×1024, 3:4, pivot Center. Если формат другой — пересчитать: `scale = желаемая_ширина_мира / poster.bounds.size.x`; проще не менять. `PosterWall` не читает PNG-размеры — берёт `scale` как есть; `Playbill` — читает `bounds.y`; `CutsceneDirector` — фикс. слот 330×440 → нужен 3:4.
**Новые афиши для остальных локаций** (tutorial/arena/trial/workshop) — опционально: добавить массивы в `PosterWall.Create` (switch 64–86) и точки `PosterReader`; без этого они не нужны. `PosterReader` (44 строки) — невидимый интерактив по `spot.X`; при смене координат афиш менять `Spot` вместе с ним.
**Печать/штампы:** `stamp_occupied` (box13, при `Box13Found`), `stamp_director` (workshop, при `PuppeteerRevealed`) — `PosterWall.PlaceStamps` (130–157); сохранить размеры/смысл.
**Не запекать в новые `bg_*` читаемые афиши**: `PosterWall` остаётся world-space поверх camera-anchored фона; проверять скриншоты 02/03/04, 12/13, 14/15, 24/25, 27/28. При массовом несоответствии — Phase 2 «screen-space якоря»: список нормализованных `(ux, uy)` в `BackdropSpec`, преобразование в мировые координаты под текущую камеру; но это ломает `PosterReader` в мире → лучше не в v1.

### 5.2 Трофеи (замена in-place)

`Assets/Game/Resources/Art/trophies/` (7 файлов; текущие размеры = мир при PPU 256):
- `book_cover.png` 256×320 → `TraderKris.cs:158` (scale 0.4, V2) / `:163` (0.55, legacy), сорт `DecorBack+4`.
- `trophy_box13.png` 128×128 → `TraderKris.cs:281` (0.38, V2), `:252` (0.5, legacy).
- `trophy_score.png` 192×160 → `:287` (0.44), `:258` (0.6).
- `trophy_ticket.png` 192×128 → `:293` (0.42), `:264` (0.58).
- `trophy_candle.png` 96×160 → `:299` (0.4), `:270` (0.55).
- `stamp_occupied.png` 160×160 → `PosterWall.cs:134` (scale 0.52, offset (-0.42, 0.08), rotation +12°).
- `stamp_director.png` 256×96 → `PosterWall.cs:139` (scale 0.58, offset (0.1,-0.22), rotation -7°).
**Контракт:** те же имена + те же пиксельные размеры → 0 правок кода. Если новые больше (например, 512×640) — `Art.Get` вернёт спрайт в 2× большем мире → все scale надо уменьшить вдвое в перечисленных строках; проще сгенерировать в тех же размерах. Трофеи на полках V2 располагаются в мировых координатах относительно Кристиана (x≈±3.15–3.85, y≈2.1–2.2) — новые спрайты не должны вылезать за слот (например, book_cover 0.4×2.56×? фактически 0.4*1.25=0.5×0.5 world...). Проверить 05_foyer_hub и меню Кристиана. `Achievements.cs` картинок не использует (тост — цветные Image) — если захотите иконки достижений, это отдельная задача (сейчас 15 достижений только текстом).
`PosterWall` штампы — только поверх `posters/box13` и `posters/workshop`; менять их смысл/слова нельзя.

### 5.3 Бестиарий: портреты без поломки (аддитивно)

Сейчас `BestiaryPanel` — полностью процедурный (uGUI + TMP, «без картинок»; комментарий строк 10–23). 3 вкладки: Enemies (13 записей, `EnsureData` 1081–1096), Bosses (7, 1098–1108), Run, Achievements. Данные `Entry` — строки 37–55. `RefreshDetail` — 966–1031; `Init` строит `BuildDetail` (295–363). `EntryCount`/`RewardCount`/`IsAchievementsTab` — API для смоука (не менять).

**Что добавить:**
1. `Entry.Portrait` (string, напр. `portraits/enemy_usher`, `portraits/boss_bonnie`; 20 файлов). В `Enemy(...)/Boss(...)` — необязательный параметр или вычисление: `Portrait = "portraits/" + (isBoss ? "boss_" : "enemy_") + keyId`. Учесть дубль ключа `usher` у врага и босса → разные имена. `dummy` → `portraits/enemy_dummy` (или скрыть, если нет). `portraits/christian.png` — для NPC/диалогов (опционально).
2. Контракт портрета: **384×512 RGBA (3:4)** (или 512×640), персонаж по грудь/пояс, лицом вправо-вперёд; прозрачный или тёмный фон; вписывается в слот `preserveAspect=true`; если файла нет — не показывать рамку (fallback).
3. **Разметка карточки** (точные координаты, `detailRoot` = (310,−62), 1000×660, локальный центр):
   - В `BuildDetail` после `accent` (304–306) добавить `detailPortraitFrame` (Image, фон `Palette.Deep.WithAlpha(0.65f)`, рамка `Palette.Gold.WithAlpha(0.35f)`) в `(-378f, 180f)`, размер `200×250` (левая колонка: x от −478 до −278, y от 55 до 305); внутри `detailPortrait` (Image, `preserveAspect=true`, raycastTarget=false) с отступами 10 px; `detailPortrait.gameObject.SetActive(false)` по умолчанию.
   - Текстовый блок справа: левый край `L=-258`, ширина `W=736`. Заменить центры/ширины: `detailName` → `(cx=+100, w=580)` (оставить правый статус `x=+380, w=180`), `detailMeta` → `(+100, 736)`, `DetailLine` → `(+100, 736)`, `detailLoreLabel` → `(+100, 736)`, `detailLore` → `(+100, 736)`, `detailTacticLabel/Tactic/WeakLabel/Weak` → `(+100, 736)`, `DetailLine2` → `(+100, 736)`; `detailFootLeft` → `(-80, 360)`, `detailFootRight` → `(+320, 320)`, `detailNote` → `(+100, 736)`. (Все `Place(...)` в 308–358.)
   - Это уменьшает ширину текста с 960 до ~736 (−23%): проверить переносы всех 20 записей по скриншотам `23_archive`; при переполнении — `detailLore.fontSize=18f`, высоту `detailLore` 152→160 и сдвинуть нижние блоки на −8f; TMP auto-size включать только для lore, не для имени.
   - Альтернатива, если не хочется трогать текст: портрет-медальон 112×140 в правом верхнем углу рядом со статусом (сдвинуть статус вниз/влево) — меньше места под текст, но проще. Рекомендую левую колонку.
4. `RefreshDetail` (966–1031): перед `detailName.text` выставить портрет:
   ```csharp
   Sprite ps = recorded ? Art.Get(entry.Portrait, P.Center) : Art.Missing;
   bool hasPortrait = ps != Art.Missing;
   detailPortraitFrame.gameObject.SetActive(hasPortrait);
   if (hasPortrait) { detailPortrait.sprite = ps; detailPortrait.color = recorded ? Color.white : new Color(1,1,1,0.35f); }
   ```
   Для незаписанных `Entry` — либо скрыть портрет, либо силуэт-заглушку `portraits/unknown` (единый файл) — решить; не показывать спойлер. (Сейчас у незаписанных тексты уже скрыты/заменены — см. `LoreText`/строки 1267+; проверить.)
   При `entry == null` (пустой список) — скрывать рамку в ветке 968–980.
   Картинка не должна перекрывать hover-строки списка: портрет только в DetailCard (правая часть), список — слева (`listRoot` −565).
5. Смоук: `archive.OpenForTest(Enemies)` → `EntryCount>=13`; `SetTabForTest(Bosses)` → `>=7`; `RewardCount>=15`; `IsAchievementsTab`. Ничего из этого не менять. Проверить `verify_shots` кадры `23_archive`, `23b_rewards` (портрет в кадре босса; 1600×900 canvas scale). `BestiaryPanel` сейчас `using UnityEngine.UI;` — Image уже доступен; `NewImage` helper (1750) добавить спрайт-параметр.
6. Опционально (Phase 2): портреты в `KrisMenu`/диалогах (`LorePanel`), мини-портреты в строках списка (34×44) — но это уже перекомпоновка; не в v1.

### 5.4 UI-элементы (HUD, рамки, карта)

- `Hud.BuildHearts` (130–146): 52×52, позиции x=24+i*58, y=−26; `UpdateHearts` (874–913) грузит `ui/heart_<pips>` (`heart_0..4`, 128×128) — просто заменить 5 PNG (та же размерность/центр; `preserveAspect` уже true). `BuildHeals` (174–200) использует `ui/heart_4` как иконку хилки 18×18 — новая `heart_4` должна читаться и в 18 px (не слишком детальная).
- `Hud.BuildPrompt` (237–264): `plate` — `ui/frame` 512×160; код ставит `Image.Type.Sliced` (253), но `Art.Get` создаёт `Sprite.Create(..., border: 0)` → **9-slice сейчас не работает** (нулевые границы = растяжение). Если новая рамка орнаментальная: добавить в `Art.cs` перегрузку `Get(..., Vector4 border)` (или `GetSliced(path, border)`) и `Sprite.Create(tex, rect, pivot, ppu, 0, FullRect, border)`; в `Hud` `Art.GetSliced("ui/frame", new Vector4(48,48,48,48))` (border укажет художник; для 512×160 обычно 32–64 px). Иначе — рисовать рамку без 9-slice (простой растягиваемый бордюр) и оставить как есть. `ui/frame` также используется в `TrainingDummy` (строка 65) — там `Art.Get` Simple, так что не сломать.
- Остальной HUD (полоса босса, стамина, души, подсказки, curtains) — цветные Image'ы, не трогать; новые цвета — через Palette/новый `UiTheme` при желании (но `Palette` влияет и на мир — не менять глобально без проверки контраста).
- `WorldMap` (1821 строк): процедурный «план театра», 9 комнат, `NodeCount==9`. В v1 **не менять** (иначе рискуем смоуком). Опционально: в `BuildInfoPanel` (1842–1898) подложить `Image` с новым `bg_<id>` (alpha ~0.10–0.16) или мини-виньетку 360×203 в свободную нижнюю зону; но панель плотная (текст до y=−356) — лучше не в v1. Если делать — картинка только за текстом, с `color.a ≤ 0.18`, и `RefreshInfo` по выбранной комнате (1444–1512) должен менять спрайт; `NodeCount`, `SelectForTest`, `OpenForTest` не менять.
- `PauseMenu`, `ShopUI`, `KrisMenu`, `LorePanel`, `Achievements` — полностью процедурные (цвет/текст); в v1 не трогать. Если нужен общий редизайн — отдельный этап через `UiTheme` (цвета/шрифты) после арт-приёмки; смоук проверяет их API (`KrisMenu.Choose`, `ShopUI`, `PauseMenu`, `Achievements`), не пиксели.
- `ScreenFade`, letterbox `CutsceneDirector` — не трогать.
- `fx/vignette` (`CameraRig.cs:113`) — можно заменить на новую виньетку 512×512, центр; она растягивается по view; новые фоны тёмные по краям, виньетка 0.75 alpha может перетемнить — проверить 01/02; при необходимости уменьшить `vignette.color.a` (строка 115) до 0.55–0.65.

### 5.5 Проверка UI/афиш/бестиария

- `verify_shots.ps1` → визуально: 02–05 (афиши/трофеи в фойе), 12–15, 24–25, 27–28; `22_map`, `23_archive`, `23b_rewards`, `29_finale`, `30_epilogue` (poster workshop в end-card).
- `verify_play.ps1` → смоук проверяет `KrisMenu`, `ShopUI`, `WorldMap`, `BestiaryPanel`, `Achievements`, `LorePanel`; после правок — обязательно PASS.
- `check_art_refs.py` → 0 MISSING (статические пути; новые портреты/бэкграунды — см. `verify_backdrop_math.py` + расширить чекер).
- `check_localization.py` — не трогать локализацию; новые подписи (если появятся) — в обе локали, но в плане v1 новые тексты не нужны.

---

## 6. Порядок работ, оценка, риски, приёмка

### 6.1 Этапы (оценка при готовых ассетах)

| # | Работа | Файлы | Время | Риск/примечание |
|---|---|---|---|---|
| 0 | Зафиксировать базовую линию: `verify_unity/play/shots`, скриншоты до | — | 10 мин | `verify_shots` ~4–5 мин, сотрёт Tools/shots |
| 1 | `BiomeTheme.cs` + `Tile.flags` + per-biome тайлы + правки `LevelBuilder`/`LevelSceneBaker`/`LightingRig` | новые + 4 | 0.5–1 день (код) + арт | без тайлов для биома — legacy fallback; `BakeAll` пересоздаёт prefab'ы |
| 2 | `ParallaxBackdrop` v2 + `Art.cs` (Clamp, BodyFoot) + `ArtImporter` + чекер | 3–4 | 0.5–1 день | проверять на 4 готовых фонах; arena/остальные — legacy до появления |
| 3 | `PuppetRig` body-mode + `PuppetCostume/Enemy/BossPuppet/Player` + пилот на 2–3 персонажах | 5 | 1–2 дня | fallback обязателен; см. анимации |
| 4 | Новые фоны all 10 (включая arena) + прогон скриншотов; тюнинг overscan/drift/ambience | ассеты | 0.5 дня | ревью каждого экрана |
| 5 | Афиши/трофеи in-place (12+7 файлов) | ассеты | 1–2 ч | те же размеры |
| 6 | Бестиарий-портреты + UI heart/frame | `BestiaryPanel`, `Hud`, `Art` | 0.5–1 день | 20 портретов, вёрстка; смоук-инварианты |
| 7 | Финальный прогон: `bake`, `verify_unity`, `verify_play`, `verify_shots`, `check_art_refs`, `check_levels`, `check_localization`; коммит | — | 20–30 мин | — |

### 6.2 Команды приёмки (Windows PowerShell)

```powershell
powershell -ExecutionPolicy Bypass -File Tools\bake_levels.ps1
powershell -ExecutionPolicy Bypass -File Tools\verify_unity.ps1
powershell -ExecutionPolicy Bypass -File Tools\verify_play.ps1
powershell -ExecutionPolicy Bypass -File Tools\verify_shots.ps1
& $py Tools\check_art_refs.py ; & $py Tools\check_levels.py
& $py Tools\art_redesign\notes\verify_backdrop_math.py
```
(`$py` — Python из `load_workspace_dependencies`; `verify_play` сам запускает `bake_levels.ps1`; `verify_shots` тоже; после правок тайлов/бэкграундов бейк обязателен.)

Критерии PASS:
- `verify_unity`: 0 `error CS`, сцены на месте.
- `verify_play`: `[PUPPETEERS-SMOKE] PASS ...` (ориентир 183 с до изменений; не должен упасть по таймауту 360 с); все прежние секции `| ... ok |`.
- `verify_shots`: `[SHOT-RUNNER] PASS`; 33 PNG (или больше, если добавите контрольные кадры); ключевые кадры без швов/повторов и с новыми персонажами.
- `check_art_refs`: 0 MISSING; `check_levels`: 0 проблем; `check_localization`: OK (не трогали).
- Новые проверки: `verify_backdrop_math.py` — OK; в смоуке — `UsesNewArt` для всех 10 (после появления фонов) / предупреждение для отсутствующих.

### 6.3 Риски и как их гасить

| Риск | Вероятность | Митигация |
|---|---|---|
| Фон темнит/желтит/пересвечивает из-за Light2D | средняя | v1 lit; флаг `Unlit` в спеке + тинт; чек 01–28 |
| Освещение / `LevelAmbience` даёт двойные блики на новых фонах | средняя | ослабить `LevelAmbience.tintColor`/убрать `BuildWorldGlow` для новых; частицы/виньетку оставить |
| Края фона видны на 21:9/при зуме | низкая | формулы cover+margin доказаны; `CoversView` тест; пересчёт по `cam.aspect`/`orthographicSize` каждый `LateUpdate` |
| `arena` без нового фона | высокая (уже) | добавить `arena_neon` или маппинг на bg_tutorial; до этого — legacy fallback (не падает) |
| `Tile.flags` не снят → тинт стен снова «молчит» | средняя | `tile.flags = TileFlags.None`; проверка `m_TileColorArray` в prefab; тест `GetColor` |
| Тайлы с швом / не тот размер → период ломается | средняя | контракт 256×256 / 256×64; seam-чек; скриншоты |
| `SpriteAsset/TileAsset` кэш не обновляется | средняя | удалять старые сгенерированные `.asset` перед перегенерацией; новые имена ассетов; сверять GUID |
| Body-спрайт «плывёт»/не на полу/не того роста | средняя | `P.BodyFoot=(0.5,0)`, нормализация 2.4, feet at root; проверка на 3–4 персонажах; `scale` из баланса |
| Body-режим ломает старых врагов, у которых нет body | низкая | `TryBuildBody` возвращает false → старый `Build`; смоук-маршрут покрывает всех |
| Тинт боссов Блэк/Директор портит новую живопись | средняя | `if (!rig.BodyMode && ...) rig.SetTint(tint)` + белый тинт при BodyMode |
| Двойной источник правды (asset vs code) | средняя | body-режим обходит его; при правках fallback — править оба; не редактировать YAML вручную |
| Постеры «плывут» на camera-anchored фоне | средняя | принять как оверлей; не запекать афиши в bg; проверить скриншоты; Phase 2 — якоря |
| Портрет ломает вёрстку бестиария | средняя | точные координаты + проверка 20 записей; при переполнении — уменьшить lore font/высоту |
| `Art.Get` wrap Clamp/Repeat на общем Texture | низкая | `bg_*` только Clamp; `env/tiles/*` только Repeat; `painted_*` legacy Repeat; не смешивать |
| Забытые orphan/`IceWall` ассеты путают | низкая | пометить/удалить отдельным коммитом; не ссылаться |
| Смоук-инварианты (`NodeCount 9`, `>=13/7/15`) | низкая | не менять списки/числа; добавлять только аддитивно |

### 6.4 Что НЕ делать

- Не менять `Sorting.BackdropFar/BackdropMid` и порядок слоёв; не переносить фон выше `DecorBack`.
- Не трогать `Tools/staging/*`, `Tools/shots/` (перезапишет `verify_shots`), существующие `painted_*`, `env/wall`, `env/plank`, `env/curtain` (fallback/декор), `preview`/`source` лйда.
- Не менять баланс/хитбоксы/скорости ради арта (в body-режиме это не нужно).
- Не переписывать `WorldMap/BestiaryPanel/KrisMenu/ShopUI` целиком; не менять локализацию и смоук-числа.
- Не запускать Unity/Gemini/CUA из этого плана — только после согласования и в рамках задачи интеграции.

---

## 7. Открытые вопросы к lead (коротко)

1. `arena`: делать `bg_arena.png` или явно замапить на `bg_tutorial` / `bg_foyer`? (сейчас в `prepare_backgrounds.py` SOURCES 9 id без arena).
2. Новые 10 фонов: подтвердить единый `overscan=1.10`, `dxMax=0.80`, `dyMax=0.45`; при желании — сразу `ShiftFracX=0.60/ShiftFracY=0.55` (фактические 0.73–0.80 / 0.37–0.43).
3. Приоритет: делать ли body-режим сразу для всех 20 бестиарийных + героя, или пилот на 2–3 (например, Usher, Richter, player), затем массово.
4. Нужны ли в v1 новые `ui/*` рамки/панели (кроме heart/frame), карта-виньетки и иконки достижений — или это Phase 2.
5. Оставить ли `LevelAmbience` tint/world-glow для ice/corridor/cabinet после новых фонов (рекомендую ослабить и проверить).

---

## 8. Приложения (в notes/)

- `Tools/art_redesign/notes/BACKDROP_AND_BIOME_CALCULATIONS.md` — таблицы: view, margins, dx/dy, old repeats, seam-метрики, палитры, рост body-спрайтов, список characterId.
- `Tools/art_redesign/notes/verify_backdrop_math.py` — машинная проверка 10 фонов (наличие/16:9/2048×1152/запас/сдвиг).
- `Tools/art_redesign/notes/ASSET_INDEX.tsv` — индекс ассетов (от art-inventory), использовать как справочник имён.
- Этот файл: `Tools/art_redesign/INTEGRATION_PLAN.md`.


---

## 9. Синхронизация с фактической реализацией (снимок 21:20)

Во время работы lead уже начал правки (не мои): `git status` показывает изменённый `Assets/Game/Scripts/Level/ParallaxBackdrop.cs` (+103/−16), новые `bg_*.png.meta`, перебейканные prefab'ы и `bg_workshop.png`. Сверка плана с фактическим кодом:
- В `ParallaxBackdrop.cs` уже есть: `[DefaultExecutionOrder(11000)]`, `TargetAspect=16/9`, `Overscan=1.10`, `MaxDriftX=0.85`, `MaxDriftY=0.30`; `dx=clamp((cam.x-anchorX)*0.025, ±0.85)`, `dy=clamp((cam.y-anchorY)*0.020, ±0.30)`; anchor = `rt.Bounds.center`; `FitNeonToCamera()` в каждом `LateUpdate` считает cover от `cam.aspect`/`orthographicSize`; ранний `return` до legacy (TopLight/слои не создаются); для `arena` при отсутствии `bg_arena` берётся `bg_tutorial`; `BuildLegacy` сохранён.
- Инвариант `|dx| ≤ mx`, `|dy| ≤ my` для 16:9 всех 10 уровней: mx 1.21–1.39 > 0.85; my 0.68–0.78 > 0.30 ✓. Для широких aspect (21:9, 32:9) cover идёт по ширине, mx≈0.05*viewW (≥1.95) → 0.85 внутри ✓. Рекомендация: добавить `public static ParallaxBackdrop Active`, `public bool UsesNewArt` и `CoversView(Camera)` для смоука (§2.8). Коэффициенты 0.025/0.020 дают на коротких уровнях меньший сдвиг (trial ±0.48, cabinet ±0.42, arena ±0.63), на длинных — насыщение ±0.85/±0.30; это укладывается в согласованные «±0.4–0.8».
- `Art.cs` на 21:20 не изменён. У `bg_*.png.meta` уже `wrapU:1, wrapV:1` (Clamp), `maxTextureSize:2048`, `filterMode:1` — Clamp для `bg_*` фактически уже работает (`Art.Get` не ставит Repeat: путь не в `TilingPaths` и не `painted_`). Ветка §2.5 — страховка; импортёр менять не обязательно. `Art.cs` всё ещё нужно дополнить `P.BodyFoot` и префиксом `env/tiles/` для Repeat, когда появятся тайлы.
- Правки `BiomeTheme`/`PuppetRig` body-mode на момент снимка ещё не начаты (git status: из .cs изменён только `ParallaxBackdrop.cs`) — план для них актуален без изменений.


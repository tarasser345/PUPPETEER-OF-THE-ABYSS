# BACKDROP & BIOME CALCULATIONS (task-2, integration-planner)

Дата: 2026-12-14. Все числа — из чтения кода/ассетов на 21:17–21:20; не изменяют проект.

## 1. Backdrop: 16:9 view, overscan 1.10, bounded parallax

Формулы (итог):
- viewH = 2*S; viewW = viewH*(16/9)
- cover = max(viewW/sw, viewH/sh) * 1.10 (sw,sh = sprite.bounds.size; для 2048×1152@256 → 8×4.5)
- bgW = sw*cover; bgH = sh*cover; mx=(bgW-viewW)/2 = 0.05*viewW; my=0.05*viewH (на 16:9)
- dxMax = min(0.80, 0.60*mx); dyMax = min(0.50, 0.55*my)
- ux = clamp01((camX - viewW/2)/(W - viewW)); uy = clamp01((camY - viewH/2)/(H - viewH))
- dx = (ux - 0.5)*2*dxMax; dy = (0.5 - uy)*2*dyMax
- far.position = (camX - dx, camY + dy, 0); far.localScale = (cover, cover, 1)

Coverage: |dx| ≤ 0.6*mx, |dy| ≤ 0.55*my → остаток ≥ 0.4*mx (≥0.48 юн) и ≥0.45*my (≥0.31 юн).

| id | W | H | S | viewW | viewH | mx | my | dxMax | dyMax |
|---|---|---|---|---|---|---|---|---|---|
| tutorial | 108 | 20 | 6.8 | 24.18 | 13.60 | 1.21 | 0.68 | 0.73 | 0.37 |
| arena | 84 | 22 | 7.4 | 26.31 | 14.80 | 1.32 | 0.74 | 0.79 | 0.41 |
| foyer | 140 | 20 | 7.4 | 26.31 | 14.80 | 1.32 | 0.74 | 0.79 | 0.41 |
| opera | 160 | 22 | 7.8 | 27.73 | 15.60 | 1.39 | 0.78 | 0.80 | 0.43 |
| circus | 150 | 20 | 7.6 | 27.02 | 15.20 | 1.35 | 0.76 | 0.80 | 0.42 |
| trial | 64 | 18 | 7.2 | 25.60 | 14.40 | 1.28 | 0.72 | 0.77 | 0.40 |
| workshop | 150 | 22 | 7.4 | 26.31 | 14.80 | 1.32 | 0.74 | 0.79 | 0.41 |
| ice | 160 | 24 | 7.6 | 27.02 | 15.20 | 1.35 | 0.76 | 0.80 | 0.42 |
| corridor | 120 | 20 | 7.2 | 25.60 | 14.40 | 1.28 | 0.72 | 0.77 | 0.40 |
| cabinet | 60 | 20 | 7.4 | 26.31 | 14.80 | 1.32 | 0.74 | 0.79 | 0.41 |

## 2. Старый painted-фон: почему повторялся

- `ParallaxBackdrop.cs:39`: PPU 64 → 1024 px = 16 юнитов (workshop 1024×512 = 16×8).
- `ParallaxBackdrop.cs:27-28,46`: SetTiled на (W+12, H+8) → тайлит обе оси.
- Сетка повторов: |id| repeats X | repeats Y | ... (см. таблицу в INTEGRATION_PLAN §1.1): foyer 9.5×1.75; opera 10.75×1.88; circus 10.12×1.75; workshop 10.12×3.75; ice 10.75×2.00; corridor 8.25×1.75; cabinet 4.50×1.75; tutorial 7.5×1.75; arena 6.00×1.88; trial 4.75×1.62.
- На экран: 16-юнит период при viewW 24.2–27.7 → 1.55–1.71 периода по X; viewH 13.6–15.6 → почти полный период по Y.
- Швы (mean abs, 0..255): painted_foyer L-R 7.3 / T-B 14.8; opera 5.3/10.5; circus 4.5/17.2; trial 5.2/11.8; workshop 5.7/5.3; backstage 5.2/8.7 → по вертикали не бесшовны.
- Mid-слой: ice `env/backdrop` 1024×1024@256=4×4, height 9 → 2.25 ряда; прочие `env/curtain` 512×1024@256=2×4, height 2.4 → тайл по X каждые 2 юнита.

## 3. Новые обработанные фоны (на 21:17)

| файл | размер | доминирующие цвета (quantize) |
|---|---|---|
| bg_foyer.png | 2048×1152 | #0c130e 22%, #3d3c2b 19%, #56523c 18%, #182017 16%, #28281c 15%, #766d52 10% |
| bg_opera.png | 2048×1152 | #1b1512 20%, #3e352d 20%, #281e19 19%, #524b41 18%, #35221d 14%, #747977 9% |
| bg_circus.png | 2048×1152 | #1e150f 22%, #503d2d 20%, #3e2d22 17%, #6a543e 17%, #352219 14%, #8c775a 11% |
| bg_trial.png | 2048×1152 | #403429 20%, #171611 20%, #23211c 18%, #574637 17%, #2f261e 15%, #74624f 11% |

Края новых исходников (2720×1530): foyer L-R mean abs 4.1 (adjacent col 1.8), T-B 16.3; opera L-R 6.6 (adjacent 2.3), T-B 10.1. Для camera-anchored это не важно: края не показываются (запас ≥0.48 юн по X и ≥0.31 по Y). X-wrap не нужен.

## 4. Tile LockColor bug — доказательство

- `LevelSceneBaker.cs:408-428` создаёт Tile; в `Assets/Game/Tiles/WallTile.asset` → `m_Flags: 1` (LockColor).
- `LevelSceneBaker.cs:122` `tilemap.SetColor(cell, StaticTint(...))` игнорируется (Unity Manual: LockColor → Tile controls the color, cannot change through scripts).
- Во всех 10 `Resources/Levels/baked/*.prefab`: `m_TileColorArray` = одна запись `{r:1,g:1,b:1,a:1}`; `m_TileColorIndex: 0` у всех тайлов (ice 388/388, arena 336, cabinet 156, circus 370, corridor 286, foyer 316, opera 378, trial 160, tutorial 262, workshop 408).
- Фикс: `tile.flags = TileFlags.None;` в `TileAsset` + перезапек.
- Orphan: `IceWallTile.asset` / `IceWallSprite.asset` (guid 581354… / 137792…) не встречаются ни в одном prefab; `WallTile` (9b03b0…) используется всеми 10.

## 5. Body-sprite: рост, пивот, нормализация

- Pivot: `P.BodyFoot = (0.5, 0)`; root в ногах; `Pivot` = бёдра 0.95; `Body` child local (0, −0.95).
- `BodyWorldHeight = 2.4` при scale=1; `norm = 2.4 / sprite.bounds.size.y`; итог = 2.4 × balance.scale:
  - Grunt 1.0 → 2.40; Guard 1.1 → 2.64; Executioner 1.22 → 2.93; Strongman 1.3 → 3.12; Clown 0.88 → 2.11;
  - Usher 1.0 → 2.40; Porter 1.15 → 2.76; Conductor 1.12 → 2.69; Violinist 0.98 → 2.35; Juggler 1.0 → 2.40;
  - Warden 1.2 → 2.88; Judge 1.25 → 3.0; Trainee 0.95 → 2.28; Mirror 1.0 → 2.40; Chandelier 1.1 → 2.64;
  - Boss usher 1.12 → 2.69; richter 1.06 → 2.54; bonnie 0.95 → 2.28; shadow 1.08 → 2.59; puppeteer 1.12 → 2.69; black 1.1 → 2.64; director 1.18 → 2.83;
  - player 1.0 → 2.40.
- Холст 512×768@256 = 2×3 мира; norm = 0.8 → 2.4. Другой холст — та же нормализация (важно: прозрачные поля сверху/снизу уменьшают фактический рост → обрезать).
- Совместимость коллайдеров (не менять): enemy 0.62×1.75 (offset y 0.88*scale); boss 0.72×1.9 (offset 0.95*scale); player 0.55×1.8 (offset 0.9).
- `characterId`: player, dummy; grunt, executioner, guard, usher, porter, conductor, violinist, juggler, strongman, clown, warden, judge, trainee, mirror, chandelier; boss_usher, boss_richter, boss_bonnie, boss_shadow, boss_puppeteer, boss_black, boss_director.

## 6. Биомы: стартовые палитры

| biome | levels | base | mid | trim/light |
|---|---|---|---|---|
| theatre | tutorial, arena, foyer | #0c130e / #182017 | #3d3c2b / #56523c | gold #B08A3E, candle #FFE3B0, wine #6E2430 |
| opera | opera | #1b1512 / #281e19 | #3e352d / #524b41 | gold #C79A4A, cold #747977, candle #FFE3B0 |
| circus | circus | #1e150f / #352219 | #503d2d / #6a543e | amber #E0A45C, cream #D9CDB8, teal #2C4A52 |
| trial | trial | #171611 / #23211c | #403429 / #574637 | bone #D9CDB8, ember #C4552E |
| workshop | workshop | #23343A / #2C4A52 | #3B4B43 / #5B4332 | brass #B08A3E, moss #3F5B4E |
| ice | ice | #0D1A2E / #1C2431 | #3D5A78 / #7FB6E6 | frost #EAF4FF, candle #FFE3B0 |
| corridor | corridor | #1F1713 / #2B1D18 | #5A3A2A / #7A4A32 | dust #C79A6A, amber #E0A45C |
| cabinet | cabinet | #2A1118 / #3A2018 | #5A3022 / #6A4A2A | gold #D2A255, candle #FFE3B0 |

Сохранить текущие значения `StaticTint`/декора/света для ice/corridor/cabinet 1:1 как fallback, новые биомы — по палитре; при наличии своих тайлов тинт = white (альбедо в PNG).

## 7. Инварианты смоука (не менять)

WorldMap.NodeCount == 9; Bestiary enemies >= 13, bosses >= 7; Achievements >= 15; RewardCount >= 15; RunStats.FormatTime(3725) == "1:02:05"; Checkpoints/сцены/локализация — без изменений.

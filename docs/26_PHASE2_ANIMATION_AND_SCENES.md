# 26. ФАЗА 2 — АНИМАЦИИ ПЕРСОНАЖЕЙ И ПОЛНОЦЕННЫЕ ЛОКАЦИИ

**Статус:** реализовано 14.12.2026. Коммит фазы 2: см. `git log`. Предыдущая фаза — [25_ART_REDESIGN_NEON.md](25_ART_REDESIGN_NEON.md).

## 0. Запрос пользователя

После первого редизайна пользователь прислал три скрина и попросил:
1. **Настоящие анимации** всем персонажам: несколько поз, рендер в Blender, анимации (один статичный спрайт — мало).
2. **Полноценные локации**, а не «всегда задний фон»: передний/средний план, читаемые пол/шипы/платформы.
3. Выполнить топ-5 правок Gemini из финальной приёмки: отделить персонажей от фона, починить обрыв фона во Льду, развести финального босса и Кабинет, вычистить старые пропсы, сгладить стыки/повторы; плюс раздел 3: кромка платформ, яркие пятна, шрифт Архива.
4. Всё делать **вместе с Gemini 4 Neon** — «вы как два напарника, у него лучше глаза».

Скрины пользователя: `Tools/art_redesign/user_feedback/user_1..3.png`, коллаж `user_feedback_board.jpg`.
Ответ Gemini на них — `Tools/art_redesign/PHASE2_ADVICE.md`.

## 1. Что сказал Gemini 4 Neon (фаза 2)

- Пайплайн анимации: **2D cutout-риг в Blender** + сменные ключевые позы (Hollow Knight / Ender Lilies).
  Герой — приоритет: Idle, Run-контакт, Run-проход, Jump/Fall, Attack-замах, Attack-выпад, Hit, Death (8 нарисованных поз).
  Боссы — Idle/Move/Attack/Hit/Death; враги — быстро оживить ригом из готовых спрайтов.
- Полноценная сцена: тёмный **foreground parallax**, яркая кромка платформ и шипов, световое разделение планов (приглушить фон на 20–30%), контактные тени и частицы, диегетические границы, убрать чужие старые афиши (стена вместо афиши).
- Приоритет: сначала починить IceWall, обрывы и чужие афиши, усилить кромки и приглушить фоны, затем полная анимация героя; затем боссы; foreground; враги — ригом.

## 2. Анимация героя: 8 нарисованных Gemini поз

Gemini 4 Neon нарисовал лист **`Tools/art_redesign/source/hero_poses_8_neon.jpg`** (2720×1530, 2×4, хромакей #00FF00, все позы вправо).
`Tools/art_redesign/prepare_hero_poses.py` режет лист по связным компонентам (не по сетке — дуга выпада не режется),
кейит хромакей, центрирует по ступням, сохраняет общий масштаб (idle = 900 px) и кладёт в
`Assets/Game/Resources/Art/characters/player/poses/`:

| файл | поза | размер |
|---|---|---|
| `idle.png` / `body.png` | боевая стойка | 904×904 |
| `run1.png` | бег, контакт | 1248×796 |
| `run2.png` | бег, перенос ноги | 994×781 |
| `jump.png` | прыжок/поджатые ноги | 739×831 |
| `attack_windup.png` | замах рапирой | 967×828 |
| `attack_strike.png` | выпад с дугой-смуром | 1820×764 |
| `hit.png` | откидывание от удара | 1038×863 |
| `death.png` | падение на колени | 1121×596 |

Превью: `Tools/art_redesign/preview/hero_poses_sheet.jpg`.

`mirror` и `boss_shadow` получили те же 8 поз реколором (`recolor_hero_poses.py`).

### State-machine в `PuppetRig.cs` (body-mode)

`LoadBodyPoses()` (в `TryBuildBody`) ищет `characters/<id>/poses/<name>` для `idle, run1, run2, jump, attack_windup, attack_strike, hit, death`.
`bodyNorm` считается один раз от `body.png` и НЕ пересчитывается под позу — смерть/приседания ниже, выпад шире.
При отсутствии поз — прежний `body.png` + процедурная анимация (fallback).

| состояние | поза |
|---|---|
| Idle | idle |
| Run | run1/run2 по `runPhase` (sin) |
| Air / WallSlide | jump |
| Light | windup p<0.21 → strike p<0.49 → idle |
| Heavy / Charge | windup (фаза) → strike → idle; DownAttack — strike |
| Ranged | windup p<0.45 → strike p<0.82 → idle |
| Parry | windup p<0.30 → strike p<0.70 → idle |
| Hurt / Stagger | hit |
| Dead | death (если есть — старый наклон 78° отключён; если нет — старый fallback) |
| Dodge | idle + старый процедурный кувырок; добавлен `dodgeLift` — голова не уходит под пол |

Публичные `HasBodyPoses`, `CurrentPose` — для отладки. Смена спрайта синхронная, state-тайминги не менялись.

## 3. Blender-риг для остальных 21 персонажа

После листа героя дневной лимит генерации Gemini 4 Neon закончился (см. §7), поэтому остальные позы сделаны **в Blender 5.3**.

- `Tools/art_redesign/blender_pose_rig.py` — headless 2D cutout/puppet rig:
  - PNG-body → студийная сцена Eevee, orthographic camera, transparent film;
  - сетка 20×40 с UV; арматура `root → spine → chest → head` + `leg_l`/`leg_r`; веса по высоте/стороне (плавная деформация, без жёстких швов);
  - 7 поз: `run1`, `run2`, `jump`, `attack_windup`, `attack_strike`, `hit`, `death`;
  - поворот всего тела вокруг ступней — через **root bone** (объектный transform Armature-модификатор не читает), lunge — `root.location.x`;
  - безопасный кадр 2200×2200, нижний запас 800 px: после 1-й итерации death/leg-render обрезались — проверка `_border_check.py` теперь 0 касаний границ;
  - рендер 147 кадров (21 × 7) ~3–4 мин, все 1:1 по пикселям к body.png.
- `Tools/art_redesign/blender_postpose.py` — тримминг: центр по `x=0` (пивот персонажа), низ по alpha-bbox, симметричное поле 4 px, сохранение в `<id>/poses/`, контактные листы.
- `Tools/art_redesign/recolor_hero_poses.py` — `mirror` и `boss_shadow` из поз героя.
- Контактные листы: `preview/poses_bosses_sheet.jpg`, `poses_enemies_1..3_sheet.jpg`, `hero_poses_sheet.jpg`.

**Честно о границах:** это не отдельные слои-конечности и не 60 рисованных кадров. Для 21 персонажа это
мягкая деформация цельного спрайта на 2D-арматуре (7 ключевых поз), отрендеренная в Blender; для героя — 8
полноценно нарисованных Gemini поз. В Unity позы переключаются state-machine; у врагов/боссов силуэт
заметно меняется в беге, замахе, ударе, получении урона и смерти. Дальнейший шаг — рисованные листы поз
для боссов (см. §7).

### Ошибки/исправления по ходу

- 1-я версия: `arm.rotation_euler` не влиял (mesh не был parent'ом Armature) → death стоял; перенесли на root bone.
- 2-я версия: маленький кадр (1800², запас 34 px) → 64 поз касались низа (death до 556 px ниже ступней). Увеличили кадр; 0 касаний.

## 4. Полноценные локации и топ-5 Gemini

### 4.1. Починен IceWallTile (настоящий баг)

Старые `Assets/Game/Tiles/IceWallSprite.asset` / `IceWallTile.asset` (от 04.12, ссылались на `env/backdrop.png`) имели
имена с заглавной `I`; новые файлы `iceWallSprite.asset` совпадали по пути на Windows (case-insensitive), `SpriteAsset`
возвращал старый ассет. → пол Льда оставался старым, ассет 1024×1024. Удалены 4 старых файла, `BakeAll` создал
новые `iceWallSprite.asset`/`iceWallTile.asset` 256×256 из `env/tiles/ice/wall.png`. Теперь пол/стены — лёд.

### 4.2. Свет планов

- `ParallaxBackdrop`: фон `×(0.80,0.80,0.832)` + холодная дымка `Art.Solid` 0.07 → ≈ −25% яркости;
  foreground `env/fg_<id>.png` (9 файлов, `make_foregrounds.py`): увеличенные размытые/затемнённые копии фона с
  рваным театральным порталом, overscan 1.10, drift ×1.20, sorting `Hud−10=90` (поверх персонажей/VFX, под виньеткой/HUD).
  На 16:9/21:9/4:3 края не оголяются. Превью `preview/foregrounds_sheet.jpg`.
- `LevelAmbience`: финальный бой — при `BossPuppet.Active.BossId == "boss.director"` (levelId cabinet) вес 0→1:
  тёмно-синяя вуаль 0.74, холодная дымка, 2 синих пламени + Light2D, золотой ореол/свет у босса, свечи 28%,
  угли синие, виньетка 0.60; после смерти всё плавно возвращается. `DirectorWeight`/`DirectorFightActive`.
- `LevelAmbience`: ледяные кристаллы (`AddCrystalCluster`, `AddFrozenArch`) переведены с `env/spikes` на `BiomeTheme.HazardSprite` (яркие биомные).

### 4.3. Читаемость пола, платформ и шипов

- `make_tiles.py`: `top.png` — RGBA, яркий контровой блик 0–6.6 px (лёд — бело-циан, фойе — золото), alpha-затухание 26→60 px;
  новые `hazard.png` 64×48 на 8 биомов — 5 крупных светлых клинков с glow и тёмной базой; `shadow.png` 256×64;
  `tiles_sheet.jpg` перегенерирован. `BiomeTheme`: `HazardSprite/Tint`, `ShadowSprite/Tint`; fallback на `env/spikes`.
- `LevelSceneBaker`: per-biome `*HazardSprite` (PPU 64, P.Base), `EdgeShadow` под top (sorting Level−12) и platform (−7),
  `*PlatformSprite` hook; `LevelBuilder` — те же вызовы в fallback; `AddEdgeShadow`.
- `LevelBuilder.BuildDecor`: полностью отключены старые плоские `C, p, w, T, z, r` (портьеры, колонны, шкафы, красные столы,
  люстры, канаты) — они дублировали живопись и давали «оранжевые коробки». Остались `o` (свет), `V` (интерактивный занавес),
  `L` (фонарь), `D` (дверь), `S`, враги, боссы. `CurtainProp` получил биомный тинт + центр-тень (интерактив/лор не тронуты).
- `PosterWall.Create` не создаёт старые афиши в `ice` и `cabinet` (чужие «Кукольная мастерская» и т.п. убраны).
  В Фойе/Опере/Цирке остались. Программки `Playbill` (G) не тронуты — это интерактивный лор.
- Интерактивные занавесы (`CurtainProp`, `V`): вместо плоского `env/curtain` — живописный `env/curtain_velvet.png`
  (512×1024, вырезан из `bg_opera` по красной маске, `make_curtain_velvet.py`; превью `preview/curtain_velvet_preview.jpg`),
  две зеркальные половины; fallback — старый спрайт. `Door` (`env/door`) и `Playbill` остались старыми.
- `BestiaryPanel` (Архив зала): описания 19→22 pt, alpha 0.92, auto-size 19–22; перекомпоновка без наложений.

## 5. Проверки (финальный прогон 14.12.2026 ~23:10)

- `verify_unity.ps1` — **PASS**: compile errors 0, exceptions 0, сцены созданы, BATCH OK.
- `verify_shots.ps1` — **PASS**: bake OK, **33 кадра** (финальный прогон после нового занавеса и чистки prefab-декора).
  Кадры: `Tools/shots/`; сводная доска: `preview/final_board_phase2.jpg`.
- `verify_play.ps1` — **PASS in 182.9 s** (196 s процесс, exit 0): весь маршрут — обучение → арена → Фойе/Кристиан →
  Опера/Рихтер → Цирк/Бонни → Испытание → Мастерская/Кукловод → Лёд/Блэк → Коридор → Кабинет/Истинный Кукловод →
  финальные карточки → карта/архив/достижения/демо-цикл. `trueEnding=False` (как и раньше, ожидаемо для маршрута смоука).
- Windows build — **Succeeded, errors=0**, `size=1058 MB` (23.1 s). `Builds/Windows` 1058.6 MB; zip 406.7 MB;
  `%LOCALAPPDATA%\PuppeteersOfTheAbyss` обновлена (1058.6 MB).
- Gemini-приёмка фазы 2: `PHASE2_ADVICE.md` (коллаж `user_feedback_board.jpg`) + финальные кадры `preview/final_board_phase2.jpg`.
  Бюджет генераций Neon закончился после листа героя (см. §7) — финальную приёмку новых кадров модель уже не могла сделать.

### 5.1. Журналы

`Tools/unity_play.log`, `Tools/unity_shots.log`, `Tools/unity_build.log`. Check-суммарно изменений: ~180 файлов.

## 6. Воспроизведение

```powershell
python Tools\art_redesign\prepare_hero_poses.py
python Tools\art_redesign\recolor_hero_poses.py
python Tools\art_redesign\make_foregrounds.py
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b -P Tools\art_redesign\blender_pose_rig.py -- <ids...>
python Tools\art_redesign\blender_postpose.py
python Tools\art_redesign\make_tiles.py
powershell -ExecutionPolicy Bypass -File Tools\verify_shots.ps1
powershell -ExecutionPolicy Bypass -File Tools\verify_play.ps1
```

## 7. Ограничения и что дальше

- **Лимит Gemini 4 Neon.** После листа героя приложение показало «Достигнут лимит · Сбросится 15 дек».
  Для продолжения предложен тариф «4 Carbon» за 99,99 €/мес — подписку не оформляли (нужно решение пользователя).
  Поэтому нарисованный лист поз есть у героя; боссы/враги — Blender-риг; `mirror`/`boss_shadow` — реколор героя.
  Если пользователь подтвердит апгрейд — можно заказать рисованные листы для 6 боссов (ТЗ ЛС уже описано Gemini).
- Позы Blender — ключевые (7), не полноценные 6–10-кадровые циклы; переходы синхронные, без интерполяции (кроме
  непрерывных процедурных наклонов/покачиваний).
- Остались интерактивные старые объекты: `Door` (`env/door`), `CurtainProp` (тонирован), `Playbill`; их арт не перерисован.
- Foreground — процедурные рамки портала из живописи, не отдельные рисованные силуэты; на тёмных кадрах рамка заметна.
- Старые `env/pillar`, `env/wardrobe`, `env/desk`, `env/chandelier`, `env/rope`, `env/curtain` остались в проекте как fallback/для CurtainProp.

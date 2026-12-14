> Продолжение работы (анимации, foreground, шипы, финальная арена) — [26_PHASE2_ANIMATION_AND_SCENES.md](26_PHASE2_ANIMATION_AND_SCENES.md).

# 25. ПОЛНЫЙ АРТ-РЕДИЗАЙН С GEMINI 4 NEON

**Статус:** реализовано в рабочем дереве (14.12.2026). **Арт-директор/художник:** Gemini 4 Neon
(приложение Gemini, режим Neon; изображения — Nano Banana 3).
**Исходная точка:** HEAD `f7673d8` (полный сюжетный цикл, 33 скриншота, старый процедурный арт).

## 0. Коротко

- Gemini 4 Neon посмотрел все 12 ключевых игровых кадров, дал честную критику и предложил
  направление **«Фарфоровая готика и барочный нуар»**: 1 локация = 1 цветовой ключ + 1 архитектурная
  доминанта, три слоя глубины, фарфор/латунь/бархат/дерево.
- Сгенерированы и установлены **9 уникальных живописных фонов 2048×1152** (все сюжетные локации;
  `arena` показывает `bg_tutorial`); **8 биомных тайлсетов** (`wall` + `top`); **24 цельных спрайта
  персонажей** (герой, 7 боссов, 15 врагов, зеркальный двойник; Тень — вариант героя).
- Дополнительно сгенерирован цельный **уголок регистрации Кристиана 2:1** (2048×1024):
  Кристиан за стойкой, три пустые рамы, полки, граммофон, свечи — в том же стиле.
- Переписаны фон/тайлы/риг так, чтобы живопись не повторялась и не перекрывалась старым декором.
  Боевая логика, хитбоксы, баланс, сюжет и локализация не менялись.

## 1. Что сказал Gemini 4 Neon (до начала работы)

1. Копипаста ассетов убивает географию: ледяной дворец неотличим от обучения, кабинет — от коридора.
2. Нет светотеневой иерархии: платформы, стены, декор сливаются в тёмную массу.
3. Афиши/записки — самые яркие пятна, громче героя и врагов.
4. Слабый силуэт и масштаб героя, он теряется на фоне.
5. Нет сценической глубины/переднего плана.

Предложено: фарфоровая готика + барочный нуар; 3 слоя (тёмный передний план, чёткий игровой слой,
приглушённый живописный фон); 10 цветовых ключей и архитектурных доминант; уникальные силуэты боссов;
4 семейства врагов; диегетический UI. Полный текст первого ответа и промпты — в `Tools/art_redesign/gemini_dialogue_full.txt`;
инвентаризация — `Tools/art_redesign/INVENTORY.md`.

## 2. Фоны локаций

`Assets/Game/Resources/Art/env/bg_<id>.png` — 2048×1152, 16:9, RGB, 3.7–4.1 МБ.
Исходники 2720×1530 (JPEG) — `Tools/art_redesign/source/*_neon.jpg`; предобработка —
`Tools/art_redesign/prepare_backgrounds.py` (центр-кроп 16:9, 2048×1152, gamma 1.06, contrast 1.03, saturation 1.06).

| id | Файл | Цветовой ключ / доминанта |
|---|---|---|
| `tutorial` (и `arena`) | `bg_tutorial.png` | холодный серо-синий + янтарь: закулисье, лес канатов, задники |
| `foyer` | `bg_foyer.png` | изумруд + состаренное золото: разбитая люстра, лестница, зеркала |
| `opera` | `bg_opera.png` | вишнёвый бархат + холодный свет: ложи, орган, витражи |
| `circus` | `bg_circus.png` | выцветшая охра + ржаво-красный: купол шапито, гирлянды, клетки |
| `trial` | `bg_trial.png` | графит + латунно-оранжевый: шестерни, маятники, паровые трубы |
| `workshop` | `bg_workshop.png` | тёплая сепия + мертвенно-белые лампы: полки голов, верстаки, куклы |
| `ice` | `bg_ice.png` | ледяной циан + жемчужный + чёрный: дворец, вмёрзший в лёд, витражи |
| `corridor` | `bg_corridor.png` | индиго + багровый: анфилада дверей, красные нити, зеркала |
| `cabinet` | `bg_cabinet.png` | орех + янтарь: стол с макетом, шкафы, камин с синим пламенем |

**Рендер:** `ParallaxBackdrop.cs` — «циклорама»: один 16:9-спрайт, привязанный к камере;
`cover = max(viewW·1.10 / imgW, viewH·1.10 / imgH)`, bounded-параллакс ±0.85 / ±0.30 юнита.
Никаких вертикальных/горизонтальных повторов и швов. `arena` использует `env/bg_tutorial`.
Старый `painted_*` тайловый фон и `LevelAmbience`-слои остались только как fallback.

**Регистрация:** `env/reception_full.png` — 2048×1024 (2:1), исходник `source/reception_neon.jpg`,
обработка `prepare_reception.py`. `TraderKris` при наличии файла рисует только эту цельную сцену
(Кристиан с голубыми глазами за столом, три пустые рамы, полки, граммофон); старые портрет/стойка/рамы не создаются.

## 3. Биомные тайлсеты

`Tools/art_redesign/make_tiles.py` (numpy + Pillow, детерминированно) →
`Assets/Game/Resources/Art/env/tiles/<biome>/wall.png` (256×256, opaque, бесшовный) и
`top.png` (256×64, бесшовный по X; верхняя кромка с фризом-ромбами).
Биомы: `theatre` (tutorial, arena, foyer), `opera`, `circus`, `trial`, `workshop`, `ice`, `corridor`, `cabinet`.
Превью: `Tools/art_redesign/preview/tiles_sheet.jpg`.

`BiomeTheme.cs` выбирает биом и пути (`env/tiles/<biome>/wall|top`, fallback `env/wall|plank`).
`LevelSceneBaker` создаёт отдельные `Tile`/`Sprite`-ассеты на биом, снимает `TileFlags.LockColor`
(раньше `Tilemap.SetColor` игнорировался) и перепекает все 10 prefab’ов.
`LevelBuilder` (ASCII fallback) использует ту же тему. Старые `C` (портьеры) и `p` (колонны),
а также `env/curtain`-полотна в кабинете и ледяная портьера у трона отключены: живопись уже содержит
собственные портьеры/арки. Виньетки Акта III ослаблены (0.55→0.30, 0.66→0.34, 0.52→0.28).

## 4. Персонажи

**Body-режим `PuppetRig`** (гибрид): если есть `characters/<id>/body.png`, старый 11-частный риг
не строится — рисуется цельный спрайт (пивот `P.BodyFoot=(0.5,0)` внизу по центру).
Высота нормализуется по bounding box: герой 2.4 юнита, боссы 2.85–4.30 (× масштаб баланса),
тяжёлые враги 2.45–2.65. Старые part-рендереры/оружие/щит не создаются.
`AnimateBody(dt)` даёт наклон/выпад/покачивание/кувырок/падение по `RigAction` (idle, run, air,
wall-slide, dodge, light, heavy, parry, ranged, hurt, stagger, charge, dead). Hitbox’ы, тайминги,
баланс и VFX не изменены. Fallback на старый риг работает для любого персонажа без body-файла.

| characterId | Кто | Источник |
|---|---|---|
| `player` | Бездушный | `hero_neon.jpg` |
| `boss_usher` | Администратор Кристиан | `boss_usher_neon.jpg` |
| `boss_richter` | Рихтер | `boss_richter_neon.jpg` |
| `boss_bonnie` | Омерзительный Бонни | `boss_bonnie_neon.jpg` |
| `boss_puppeteer` | Кукловод / Мастер | `boss_puppeteer_neon.jpg` |
| `boss_black` | Мистер Блэк | `boss_black_neon.jpg` (свой силуэт, не костюм Рихтера) |
| `boss_director` | Кукловод · Истинная форма | `boss_director_neon.jpg` (свой силуэт) |
| `boss_shadow` | Тень за софитами | реколор героя (`prepare_characters.recolor`) |
| `mirror` | Зеркальный двойник | реколор героя (холодный синий) |
| `usher`, `porter`, `guard`, `executioner` | враги Фойе | `enemies_foyer_neon.jpg` |
| `conductor`, `violinist`, `chandelier` | враги Оперы | `enemies_opera_neon.jpg` |
| `juggler`, `strongman`, `clown` | враги Цирка | `enemies_circus_neon.jpg` |
| `warden`, `judge`, `trainee` | враги Испытания | `enemies_trial_neon.jpg` |
| `workshop_apprentice`, `workshop_doll` | враги Мастерской | `enemies_workshop_neon.jpg` |

`PuppetCostume.CharacterForEnemy/CharacterForBoss` — маппинг `characterId`; в Мастерской
`Executioner/Guard → workshop_doll`, остальные → `workshop_apprentice`; `Grunt` использует тело `usher`.
`PuppetEnemy` получает `characterId`, скрывает отдельный `shieldRenderer` в body-режиме
(щит нарисован в иллюстрации), `BossPuppet` — свой `characterId` для Блэка и Истинного Кукловода;
тинт-оверрайд для них в body-режиме отключён. `PlayerController` передаёт `player`.

Исходники листов 2720×1530 + прозрачные `body.png` 900 px по высоте — `Tools/art_redesign/characters/`
и `Assets/Game/Resources/Art/characters/<id>/body.png`. Ключ — хромакей #00FF00 (`prepare_characters.py`),
авто-обрезка по альфе, центрирование по ступням, фильтр мелких компонент; групповые листы режутся
по связным компонентам (`process_group_components`). Превью — `Tools/art_redesign/preview/_*_check.jpg`.

## 5. Изменённые файлы

- `Scripts/Core/Art.cs` — `P.BodyFoot`, Repeat для `env/tiles/*`.
- `Scripts/Level/ParallaxBackdrop.cs` — циклорама 16:9 + bounded-параллакс + legacy fallback.
- `Scripts/Level/BiomeTheme.cs` (новый) — биомы и fallback-тинты.
- `Scripts/Level/LevelBuilder.cs` — биомные пути/тинты, отключение старых `C`/`p`.
- `Editor/LevelSceneBaker.cs` — per-biome Tile/Sprite, `TileFlags.None`, чистые префабы.
- `Scripts/Level/LevelAmbience.cs` — убраны старые полотна кабинета/ледяная портьера, ослаблены виньетки.
- `Scripts/Player/PuppetRig.cs` — body-режим, `AnimateBody`, высоты по персонажу.
- `Scripts/Player/PuppetCostume.cs` — `CharacterForEnemy/CharacterForBoss`.
- `Scripts/Enemies/PuppetEnemy.cs`, `BossPuppet.cs`, `Scripts/Player/PlayerController.cs` — передача `characterId`/скрытие щита/тинт.
- `Scripts/Level/TraderKris.cs` — ветка `reception_full`.
- `Editor/ShotRunner.cs` — очистка сейва перед съёмкой (детерминированный прогон), кадры боссов Оперы/Цирка ставят героя рядом с боссом.

## 6. Воспроизводимость

```powershell
python Tools\art_redesign\make_tiles.py
python Tools\art_redesign\prepare_backgrounds.py
python Tools\art_redesign\prepare_reception.py
# персонажи: см. process_single / process_group_components / recolor в prepare_characters.py
powershell -ExecutionPolicy Bypass -File Tools\verify_unity.ps1
powershell -ExecutionPolicy Bypass -File Tools\verify_shots.ps1
powershell -ExecutionPolicy Bypass -File Tools\verify_play.ps1
```

`prepare_backgrounds.py` не перезаписывает исходники; `make_tiles.py` детерминирован. Исходные PNG
старого арта не удалены — legacy fallback и старые костюмы сохранены.

## 7. Проверки

- `verify_unity.ps1`: 0 ошибок компиляции, 0 исключений, сцены созданы, BATCH OK.
- `verify_play.ps1`: **PASS in 182.9 s** (196 s процесс) — весь маршрут: обучение → арена → Фойе/Кристиан → Опера/Рихтер → Цирк/Бонни → Испытание → Мастерская/Кукловод → Лёд/Блэк → Коридор → Кабинет/Истинный Кукловод → финал, карта, архив, достижения, демо-цикл. `exit code 0`.
- `verify_shots.ps1`: **PASS, 33 кадра**, 0 ошибок компиляции (финальный прогон после интеграции `reception_full` и feathered-краёв).
- `Tools/art_redesign/preview/verify_backdrop_math.py` (integration-planner): cover-математика 16:9/21:9/32:9 — края не оголяются.
- Скриншоты: `Tools/shots/`; сводные листы: `preview/backgrounds_sheet.jpg`, `tiles_sheet.jpg`, `characters_sheet.jpg`, `before_board.jpg` / `final_board.jpg`.
- `Tools/unity_play.log`, `Tools/unity_shots.log`, `Tools/unity_build.log` — журналы финальных прогонов.

## 8. Что осталось / ограничения

- NPC-Кристиан в хабе теперь часть живописной сцены `reception_full.png` (отдельного анимированного
  спрайта/портрета нет); старые афиши/трофеи в 3D-хабе больше не вывешиваются отдельными объектами.
- Афиши, трофеи и UI-иконки (сердца, рамка) остались прежними — их редизайн не входил в фокус этого прохода.
- Тень и Зеркальный двойник — реколоры героя (без отдельной генерации); `TrainingDummy` — без body-арта.
- `Grunt` использует тело `usher`; в Мастерской — `workshop_apprentice`/`workshop_doll`.
- Старые `painted_*` и костюмы/головы/оружие сохранены как fallback; в main-сценах они не рисуются, пока есть body/bg.

## 9. Финальная приёмка Gemini 4 Neon

16 финальных кадров отправлены Gemini на приёмку (`preview/final_board.jpg`). Полный текст —
`Tools/art_redesign/FINAL_REVIEW.md`. Вердикт:

> «Это огромный скачок: игра перестала выглядеть как прототип и теперь читается как цельный,
> дорогой инди-проект».

Отмечено: узнаваемая география всех 9 локаций, единый стиль, исчезла копипаста пола, боссы и хаб
прибавили в масштабе и характере. Критика/рекомендации на следующий проход:
1. Фоны местами слишком яркие в игровой зоне — добавить дымку/снизить контраст на 20–30%, усилить
   контровой свет персонажей.
2. «Ледовый дворец»: Gemini принял тёмные колонны у левого края за стык фона. Корреляционная
   проверка с исходником показала, что фон занимает весь кадр (лучшее совпадение при scale=1.0) — это
   часть живописи. Тем не менее `cover` теперь считается от `max(camera.orthographicSize, def.CameraSize)`:
   кат-сценовый зум камеры больше не может обнажить край фона.
3. Финальный босс стоит в том же светлом Кабинете — для драматизма стоит затемнить кабинет в бою.
4. Остались старые плоские красные занавески (`CurtainProp`/`V`) и оранжевые объекты в Цирке/Мастерской.
5. Слегка усилить светлую кромку платформ и добавить падающую тень; в «Архиве» мелковат текст.

Принятые в этом проходе пункты: №2 проверен и подстрахован; остальные зафиксированы как следующий шаг.

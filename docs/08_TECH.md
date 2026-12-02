# 08. Техстек и миграция на ТЗ

**Статус:** план миграции, v0.1 от 02.12.2026. Источник требований — `docs/design/AI_Brief_and_Plan.docx`
(раздел 6). Прототип v0.1 собран на Built-in Renderer, старом `Input`, IMGUI-HUD и собственном
`CameraRig`; ТЗ требует URP 2D + 2D-свет, Input System, Cinemachine, TMP, Timeline, Git LFS.

## Статус миграции (02.12.2026)

| Шаг | Статус |
|---|---|
| Пакеты: URP 17.3.0, Input System 1.20.0, Cinemachine 2.10.7, 2D Animation 13.0.6 | готово |
| URP 2D пайплайн (`Assets/Game/Settings/URP`), Linear color space | готово |
| Input System: Action Map в `GameInput`, Active Input Handling = New, автотесты Play mode | готово |
| TMP: Essential Resources (`Tools/extract_unitypackage.py`), `UiFontSDF` с кириллицей, HUD на uGUI | готово |
| `Tools/CompileCheck` (компиляция на стабах вне Unity) | выведен из проекта: Unity-проверки заменяют его |
| Cinemachine: камера с границами комнат вместо `CameraRig` | готово: `CameraRig` переведён на `CinemachineVirtualCamera` + Transposer + `CinemachineConfiner2D`, тряска поверх Brain; API сохранён |
| 2D-свет: Light2D + `Sprite-Lit-Default` на локациях | готово базово: глобальный свет + точечные у софитов/ламп (`LightingRig`), материалы спрайтов переведены; дальше — тонкая настройка вместе с финальным артом |
| Проверка вида без редактора | готово: `Tools/verify_shots.ps1` + `ShotRunner` рендерят сцены в PNG |
| ScriptableObject-баланс | готово (GameBalance.asset: игрок, враги, босс) |
| Адресные сцены / вертикальный срез «Склад → Фойе → Кристиан» | в работе: уровень Фойе, босс с равновесием, кат-сцена входа и финал акта готовы |
| Addressables | по необходимости, когда контента станет много |
| Сохранение прогресса JSON (`SaveManager`) | готово: софит-чекпоинт, души, сердца, смерти, флаг босса; загрузка при старте |
| UI: HUD/меню/магазин на uGUI + TMP | готово; пауза с настройками (громкость, режим окна, язык) |

Проверки: `powershell -ExecutionPolicy Bypass -File Tools\verify_unity.ps1` и `Tools\verify_play.ps1`
(скрипты сами выбирают версию Unity из `ProjectSettings/ProjectVersion.txt`).

## Целевые версии (проверено по manifest.json редактора 6000.3.26f1)

| Пакет | Версия | Зачем |
|---|---|---|
| `com.unity.render-pipelines.universal` | **17.3.0** | URP 2D Renderer, 2D-свет (Light2D), пост-обработка |
| `com.unity.cinemachine` | **2.10.7** | камера с границами комнат (CM 2.x — версия, рекомендованная этим редактором; CM 3.x можно добавить позже отдельным решением) |
| `com.unity.inputsystem` | **1.20.0** | Action Map вместо `Input.GetKey`, геймпад и ремап позже |
| `com.unity.2d.animation` | **13.0.6** | скелетная/cut-out анимация рисованных персонажей |
| `com.unity.ugui` | **2.0.0** (уже есть) | uGUI; **TMP теперь входит в ugui**, отдельный пакет `textmeshpro` устарел |
| `com.unity.timeline` | **1.8.13** (уже есть) | кат-сцены |
| `com.unity.addressables` | 2.10.3 (при необходимости) | загрузка локаций, когда контента станет много |

## Ветки и порядок миграции

Работа идёт в `tech/urp-input-tmp` от `main`, вливается только после зелёных проверок.

1. **Пакеты**: добавить URP 17.3.0, Input System 1.20.0, Cinemachine 2.10.7, 2D Animation 13.0.6
   в `Packages/manifest.json`, дать Unity импортировать (batchmode), проверить лог на ошибки.
2. **URP-ассеты и настройки**: создать `Assets/Game/Settings/URP/` — `UniversalRenderPipelineAsset`
   с `Renderer2D`; назначить в Graphics/Quality settings; добавить `Global Light 2D` на сцены;
   текстурные материалы спрайтов перевести на `Sprite-Lit-Default` (где нужен свет).
3. **Input System**: Action Map `GameInputActions` (Move, Jump, Dodge, Light, Heavy, Ranged,
   Parry, Interact, Pause, Debug, Language); `GameInput.cs` переписать как обёртку над
   `InputActionAsset`; `PlayerSettings.activeInputHandler = InputSystem`; старый `Input.*` не остаётся.
4. **Cinemachine**: заменить ручной `CameraRig` на `CinemachineCamera` + `CinemachineConfiner2D`
   с полигоном границ комнаты; оставить хук для кат-сцен.
5. **TMP + uGUI HUD**: импортировать TMP Essential Resources; переписать `Hud` с IMGUI на Canvas +
   TMP (сердца-маски, патроны, выносливость, души, шкала босса); `PauseMenu`, заставки, экран
   смерти — тоже на uGUI. Шрифты с кириллицей и засечками.
6. **ScriptableObject-данные**: вынести баланс из констант в `Assets/Game/Data/` (см. ниже).
7. **Проверки и коммит**: `Tools/verify_unity.ps1` (компиляция + сцены) и
   `Tools/verify_play.ps1` (Play mode) должны пройти; скриншоты — глазами; только потом merge в `main`.

Любой шаг, ломающий прототип, откатывается до зелёного состояния. `main` всегда играбелен.

## Данные в ScriptableObject (после миграции)

`Assets/Game/Data/`:

| Ассет | Содержимое |
|---|---|
| `PlayerStats` | скорость, прыжок, гравитация, выносливость, здоровье, i-frames, урон/тайминги атак |
| `EnemyDefinition` | класс (обычный/сильный/босс), HP, урон, скорость, дистанции, замах, награда душами |
| `BossDefinition` | фазы, мувсет, равновесие, арена, кат-сцена, тема музыки |
| `UpgradeDefinition` | название, цена, уровни, эффект |
| `RelicDefinition` | босс, дверь, бонус |
| `LoreItem` | текст RU/EN, тип (билет/афиша/записка/газета) |
| `TrialRoomDefinition` | тип испытания, награда |

Правило: никаких «магических чисел» в геймплейном коде — только ссылки на SO и константы
временных окон, которые тоже выносятся в SO.

## Структура и соглашения

```
Assets/Game/
  Art/            финальные спрайты/атласы (по локациям и персонажам)
  Audio/          музыка, SFX
  Data/           ScriptableObject-ассеты
  Prefabs/        игрок, враги, боссы, интерактивные объекты, UI
  Resources/      только то, что грузится через Resources (легаси прототипа, постепенно убираем)
  Scenes/         локации и служебные сцены
  Scripts/        Core / Player / Combat / Enemies / Bosses / Level / UI / Fx / Audio / Data
  Settings/       URP-ассеты, Input Actions, AudioMixer
  UI/             шрифты, спрайты интерфейса
Tools/            генераторы арта/уровней, проверки, Blender-скрипты
docs/             документация
```

Имена: `PascalCase` для типов, `camelCase` для полей, `SCREAMING_SNAKE` для констант;
ассеты — по-английски (`Boss_Richter.prefab`). Один скрипт — одна ответственность; `PlayerController`
постепенно разносится на Motor / Combat / Defense / Health (техдолг из роадмапа закрывается по ходу).

## Проверка и сборка

- `Tools/verify_unity.ps1` — компиляция + автоподготовка сцен в batchmode.
- `Tools/verify_play.ps1` — запуск Play mode и проверка рантайма.
- `Tools/build_windows.ps1` / `Puppeteers.EditorTools.BuildGame.BuildWindows` — сборка .exe.
- Не запускать сборку из папок, запрещённых AppLocker на этой машине (использовать `Tools/` внутри проекта).
- После миграции проверки обновляются: URP-камера, Input System, TMP HUD.

## Git и GitHub

- Репозиторий: `github.com/tarasser345/PUPPETEER-OF-THE-ABYSS`, доступ по deploy-ключу (write).
- Git LFS для бинарных ассетов (`.gitattributes`), текстовые ассеты Unity — в text-режиме.
- Ветки: `main` (играбельное состояние), `tech/*` (инфраструктура), `feat/*` (механики),
  `art/*` (арт). Коммит — после каждого рабочего шага; сообщение — что и зачем.
- Клонирование у напарника: нужен git + git-lfs (`git lfs install`).

## Риски миграции

| Риск | Снижение |
|---|---|
| URP ломает вид плейсхолдеров (материалы/свет) | сначала серый плейсхолдер-тест, потом перенос света |
| Input System меняет поведение ввода | Action Map один в один по старым действиям, Play mode тесты |
| TMP требует импорт ресурсов и кириллические шрифты | отдельный шаг, отдельный коммит |
| Cinemachine 2.x vs 3.x | остановиться на 2.10.7 (рекомендована редактором), CM 3 — только по необходимости |
| Долгий импорт пакетов/переиндексация Library | миграция отдельной веткой, никаких параллельных правок Assets во время импорта |

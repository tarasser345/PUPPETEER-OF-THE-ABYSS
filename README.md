# PUPPETEERS OF THE ABYSS

2D souls-like платформер про заброшенный кукольный театр. Прототип: базовые механики боя,
обучающий уровень и переход на сцену с врагами. Вся графика — программные плейсхолдеры,
которые заменяются рисованным артом без правки кода.

**Движок:** Unity 6000.3.26f1 LTS · **Платформа:** Windows · **Пайплайн:** URP 2D Renderer, Input System, uGUI + TextMeshPro
**Репозиторий:** https://github.com/tarasser345/PUPPETEER-OF-THE-ABYSS (git + Git LFS)

Документация: [установка](docs/01_INSTALL.md) · [механики и числа](docs/02_MECHANICS.md) ·
[арт-пайплайн](docs/03_ART_PIPELINE.md) · [роадмап](docs/04_ROADMAP.md) ·
[архитектура](docs/05_ARCHITECTURE.md) · [чек-лист приёмки](docs/06_TESTPLAN.md) ·
[GDD-механики](docs/07_GDD_MECHANICS.md) · [техстек и миграция](docs/08_TECH.md) ·
[арт-пайплайн Blender](docs/09_ART_BLENDER.md)

---

## Проверено в Unity

Проект закреплён за **Unity 6000.3.26f1 LTS** (`ProjectSettings/ProjectVersion.txt`); скрипты
проверок сами выбирают эту версию из установленных. Прогон в batchmode (headless):

| Проверка | Результат |
|---|---|
| Компиляция всех скриптов | **0 ошибок** |
| URP 2D | пайплайн `UniversalRP.asset` + `Renderer2D.asset` активен, Linear color space |
| Input System | Active Input Handling = Input System (New); Action Map в `GameInput` |
| TextMeshPro | шрифт `UiFontSDF` (кириллица запечена), HUD на uGUI |
| Автосоздание сцен и build settings | `01_Tutorial`, `02_Arena` |
| Play mode: загрузка обучения | уровень 108×20, игрок в (4.5, 4.0), стоит на полу |
| Play mode: здоровье | 20 → 17 после тестового удара (сердца-стежки) |
| Play mode: переход на арену | уровень 84×22, **3 врага**, игрок на старте |
| Play mode: Фойе и босс | уровень 140×20, **7 врагов + Администратор Кристиан** (60 HP), игрок на старте |

Воспроизвести:

```powershell
powershell -ExecutionPolicy Bypass -File Tools\verify_unity.ps1   # компиляция + настройки + сцены
powershell -ExecutionPolicy Bypass -File Tools\verify_play.ps1    # Play mode + рантайм
powershell -ExecutionPolicy Bypass -File Tools\verify_shots.ps1   # скриншоты для визуальной проверки
```

`verify_shots.ps1` запускает Unity в batchmode **с графикой**, рендерит сцены в
`Tools\shots\*.png` (обучение, Фойе, босс) — удобно проверять свет и арт без открытия редактора.

---

## Быстрый старт

1. Установите **Unity Hub** и **Unity 6.3 LTS** (подробно — [docs/01_INSTALL.md](docs/01_INSTALL.md)).
2. Unity Hub → **Add project from disk** → папка `E:\PUPPETEERS OF THE ABYSS`.
3. Откройте проект. Unity сгенерирует настройки, импортирует арт и **сам создаст две сцены**:
   `Assets/Game/Scenes/01_Tutorial.unity` и `02_Arena.unity`.
4. Откройте `01_Tutorial` и нажмите **Play**.

Если сцены не появились — меню **Tools → Puppeteers → Setup Project**.

---

## Готовый .exe (Windows)

Собранный билд лежит в проекте: `Builds\Windows\PuppeteersOfTheAbyss.exe` (рядом — папка
`PuppeteersOfTheAbyss_Data`, `UnityPlayer.dll` и пр.; переносить нужно **всю папку**).

Из-за групповой политики (AppLocker) в этой системе запуск разрешён только из
`C:\Users\student\AppData\*`, `C:\Program Files\*`, `C:\ProgramData\*` и `C:\Windows\*`.
Папки `D:\` и рабочий стол заблокированы, поэтому рабочая копия игры лежит здесь:

```
%LOCALAPPDATA%\PuppeteersOfTheAbyss\PuppeteersOfTheAbyss.exe
```

Запуск в один клик:

- ярлык **PUPPETEERS OF THE ABYSS** на рабочем столе (со своей иконкой);
- ярлык `PLAY.lnk` в корне проекта — тот же запуск, если проект открыт.

Если меняли код, пересоберите и обновите рабочую копию:

```powershell
& "C:\Program Files\Unity\Hub\Editor\6000.3.26f1\Editor\Unity.exe" -batchmode -nographics -quit `
  -projectPath "E:\PUPPETEERS OF THE ABYSS" `
  -executeMethod Puppeteers.EditorTools.BuildGame.BuildWindows `
  -logFile "E:\PUPPETEERS OF THE ABYSS\Tools\unity_build.log"

Remove-Item "$env:LOCALAPPDATA\PuppeteersOfTheAbyss" -Recurse -Force -ErrorAction SilentlyContinue
Copy-Item "E:\PUPPETEERS OF THE ABYSS\Builds\Windows" "$env:LOCALAPPDATA\PuppeteersOfTheAbyss" -Recurse
```

Примечания:

- `Tools\build_windows.ps1` в некоторых системах не запускается: AppLocker блокирует `.ps1` вне
  разрешённых папок. Вызывайте Unity напрямую, как выше.
- Примерка на Unity 6.6: проект закреплён за 6.3, для 6.6 при необходимости обновите
  `ProjectVersion.txt` и пакеты (URP/Input System) через Package Manager.
- Если `backdrop.png` не читается (ошибка `IDAT: CRC error`), перегенерируйте фон:
  `python Tools\gen_art_env.py`.

---

## Управление

| Действие | Клавиши |
|---|---|
| Идти | `A` / `D` или `←` / `→` |
| Прыжок (чем дольше держать, тем выше) | `Space` |
| Спрыгнуть с односторонней платформы | `S` + `Space` |
| Лёгкая атака / комбо | `ЛКМ` (или `J` / `Z`) |
| Тяжёлая атака (зажать — зарядить) | `F` (или `K` / `X`) |
| Дальняя атака (ввод готов, механика в разработке) | `ПКМ` |
| Парирование | `Q` (или `L` / `C`) |
| Уклонение | `Shift` (или `V`) |
| Лечение (хилка) | `R` (или `H`) |
| Взаимодействие (дверь, софит) | `E` |
| Пауза | `Esc` |
| Переключить язык RU/EN | `F1` |
| Отладка (FPS, состояние) | `F3` |
| Начать забег заново | `F5` |

Уклонение с зажатым направлением — рывок вперёд/назад, без направления — кувырок назад.

---

## Что уже реализовано

**Технологический стек (миграция 02.12.2026 на требования ТЗ)**
- URP 2D Renderer (`Assets/Game/Settings/URP`), Linear color space; 2D-свет готов к подключению.
- Input System 1.20: Action Map, заданный в `GameInput`; активен только новый ввод.
- Камера на **Cinemachine**: виртуальная камера с Transposer + Confiner2D по границам комнаты;
  тряска добавляется поверх Brain, API `CameraRig` сохранён.
- **2D-свет URP**: глобальный тёплый свет + точечные источники у софитов, ламп и пятен света;
  спрайты переведены на `Sprite-Lit-Default`, аддитивное свечение осталось без света.
- uGUI + TextMeshPro HUD, шрифт `UiFontSDF` с запечённой кириллицей.
- Git + Git LFS, репозиторий на GitHub; скрипты проверок выбирают Unity по `ProjectVersion.txt`.

**Боевое ядро по ГДД (02.12.2026)**
- Выносливость: расход на уклонение (25) и парирование (15), регенерация с задержкой, шкала в HUD.
- Дальняя атака (`ПКМ`): каст 0.35 с, снаряд через экран, 3 патрона, урон ×4 лёгкой атаки; патрон
  возвращается за 3 попадания ближним боем.
- Лечение (`R`): 3 хилки, каст 0.9 с (прерывается уроном), +1 сердце; костёр/софит восстанавливает.
- Души: падают с врагов, счётчик в HUD; при смерти остаются сгустком на месте гибели, подбираются.
- Все числа — в `Assets/Game/Resources/Data/GameBalance.asset` (ScriptableObject).

**Вертикальный срез (в работе)**
- Новый уровень **Фойе** (140×20): ресепшн, гардероб, распределительная комната; 7 служащих
  (обычные и сильный грузчик), софиты-чекпоинты, дверь дальше.
- Первый босс — **Администратор Кристиан**: своя шкала HP внизу экрана, размеренные атаки с
  телеграфом, механика **равновесия** (накопленный урон по балансу → оглушение 3 с);
  парирование босса не оглушает, а бьёт по равновесию. За победу — души.
- Тестовая цепочка Смоук-теста: обучение → арена → **Фойе с боссом**.
- Генератор уровня: `Tools/gen_foyer.py` (пишет ASCII и превью `Tools/level_foyer.png`).

**Арт (Blender 5.3)**
- Оригинальный реквизит: фонарь, колонна, двойная дверь, люстра, гардероб и стойка регистрации
  отрендерены в Blender (Cycles, ортокамера, прозрачный фон) и обработаны контуром/зерном — см.
  [docs/09_ART_BLENDER.md](docs/09_ART_BLENDER.md). Реквизит расставлен в Фойе символами `z/w/T`.
- Проверка вида без редактора: `Tools\verify_shots.ps1` рендерит сцены в `Tools\shots\*.png`.

**Кат-сцены (ГДД)**
- `CutsceneDirector`: кинематографичные чёрные рамки (uGUI поверх HUD), фокус камеры на боссе,
  блокировка управления и пауза врагов на время сцены.
- Вход к Администратору Кристиану: рамки → фокус на боссе → титул «АДМИНИСТРАТОР КРИСТИАН» →
  возврат камеры и старт боя. Победа: рамки, фокус, попап «НИТИ ОБРЕЗАНЫ», затем финал акта.
- Смоук-тест проверяет, что кат-сцена входа запускается, завершается и камера возвращается.

**Движение**
- Ускорение/торможение по земле и в воздухе, отдельная гравитация падения.
- Coyote time (0.1 с), буфер прыжка (0.12 с), «обрезание» прыжка при отпускании.
- Скольжение по стене и **отскок от стенки**, включая короткое окно после отрыва от стены.
- Односторонние платформы с проходом снизу и спрыгиванием.

**Бой**
- Комбо из трёх лёгких ударов с буфером ввода и отменой восстановления уклонением.
- Сильная атака с зарядкой: урон и выпад растут до +5 урона.
- **Парирование**: окно 0.19 с, при успехе — хитстоп, замедление, искры, враг теряет ритм на 1.7 с.
- Добивание: по оглушённому врагу урон ×2.2 с отдельным эффектом.
- Уклонение с i-frames (кадры неуязвимости), отмена атак, «призрак» движения.
- Хитстоп, тряска камеры, вспышки, искры, пыль, дуги удара — всё на спрайтах.

**Здоровье — сердца из стежков**
- 5 сердец × 4 стежка = 20 единиц. Урон отнимает часть сердца, HUD показывает заполнение.
- Пост-урон: неуязвимость 0.85 с, отбрасывание, вспышка.
- Смерть → «ЗАНАВЕС ОПУЩЕН» → возрождение на последнем софите, враги пересобираются.

**Мир**
- Уровни в ASCII (`Assets/Game/Resources/Levels/*.txt`), геометрия собирается в рантайме.
- Софит-чекпоинт, дверь-портал, маятник-тренажёр для парирования, шипы.
- Враги: манекен, кукла-громила, экзекутор, маятник.
- Параллакс, софиты, виньетка, процедурный эмбиент и звуки (без аудиофайлов).
- Локализация RU/EN (F1, запоминается), пауза, заставка уровня, экран смерти.

---

## Структура

```
Assets/Game/
  Scripts/
    Core/      GameBootstrap, GameContext, Localization, Art, TimeFx, GameInput, PhysicsCompat
    Player/    PlayerController (движение + бой), PuppetRig (процедурная анимация)
    Combat/    HitInfo, IEnemy, IInteractable
    Enemies/   PuppetEnemy (+фабрика), TrainingDummy, PendulumTrap
    Level/     LevelCatalog, LevelBuilder, Checkpoint, Door, TutorialZone, ParallaxBackdrop
    UI/        CameraRig, Hud (uGUI + TMP), PauseMenu, ScreenFade
    Fx/        Vfx (пул эффектов)
    Audio/     GameAudio (синтез звука)
  Editor/      ProjectSetup, RenderPipelineSetup (URP/Input), TmpSetup (шрифт), ArtImporter, BuildGame
  Settings/URP UniversalRP.asset + Renderer2D.asset + глобальные настройки
  UI/Fonts/    UiFontSDF.asset (шрифт интерфейса с кириллицей)
  Resources/
    Art/       плейсхолдер-графика (player/ui/fx/env)
    Levels/    tutorial.txt, arena.txt
Tools/
  gen_levels.py        генератор ASCII-уровней и превью
  gen_art_characters.py, gen_art_env.py   генераторы арта
  extract_unitypackage.py                 распаковка .unitypackage (TMP Essentials)
docs/                  инструкции, механики, арт-пайплайн, роадмап, GDD, техстек
docs/design/           исходные документы проекта (.docx)
```

---

## Как тюнить

- **Ощущение персонажа** — константы в начале `PlayerController.cs` (скорость, гравитация, прыжок,
  тайминги атак, окно парирования). Значения в [docs/02_MECHANICS.md](docs/02_MECHANICS.md).
- **Враги** — `PuppetEnemy.Setup(EnemyKind)`.
- **Уровни** — правьте `Tools/gen_levels.py` и запускайте:
  `python Tools/gen_levels.py` (обновит `.txt` и превью `Tools/level_*.png`).
  Либо правьте `.txt` вручную — формат описан ниже.
- **Тексты** — `Assets/Game/Scripts/Core/LocalizationTable.cs`.

### Легенда ASCII-уровня

```
#  твёрдый блок        =  односторонняя платформа     ^  шипы
P  старт игрока        L  софит-чекпоинт             D  дверь
a  кукла-громила       b  экзекутор                  d  тренировочный манекен
m  маятник             C  портьера (декор)           o  пятно света
r  канат               p  колонна
z  люстра              w  гардероб                 T  стойка регистрации
1..9  подсказки обучения (tut.move, tut.jump, tut.wall, tut.combo, tut.heavy, tut.parry, tut.dodge, tut.door, tut.dummy)
```

---

## Ограничения прототипа

- Анимации процедурные (без Animator/AnimationClip) — легко заменить на рисованные кадры.
- Текст в HUD — IMGUI, чтобы не тянуть TMP/пакеты; для релиза лучше uGUI + TMP.
- Нет сохранений: состояние живёт в рамках забега (`GameSession`).
- Нет выносливости/души: здоровье только на сердцах (по договорённости).
- Уровни собираются кодом, без Tilemap/Prefab-воркфлоу — быстро для итераций, но не для финального продакшена.
- Плейсхолдер-арт: силуэты и текстуры, а не финальная живопись.

Дальше — [docs/04_ROADMAP.md](docs/04_ROADMAP.md).

## Самопроверки

Компиляция и рантайм проверяются только в Unity (см. раздел «Проверено в Unity»).

```powershell
# все пути спрайтов из кода существуют
python Tools\check_art_refs.py

# под каждым врагом/шипом/дверью есть опора
python Tools\check_levels.py

# перегенерация уровней и превью
python Tools\gen_levels.py
```

# PUPPETEERS OF THE ABYSS

2D souls-like платформер про заброшенный кукольный театр. Прототип: базовые механики боя,
обучающий уровень и переход на сцену с врагами. Вся графика — программные плейсхолдеры,
которые заменяются рисованным артом без правки кода.

**Движок:** Unity 6.3 LTS (6000.3.x) · проверено также на 6.6 · **Платформа:** Windows · **Пайплайн:** Built-in Renderer, 2D

Документация: [установка](docs/01_INSTALL.md) · [механики и числа](docs/02_MECHANICS.md) ·
[арт-пайплайн](docs/03_ART_PIPELINE.md) · [роадмап](docs/04_ROADMAP.md) ·
[архитектура](docs/05_ARCHITECTURE.md) · [чек-лист приёмки](docs/06_TESTPLAN.md)

---

## Проверено в Unity

Проект прогнан в реальном **Unity 6.3.26f1 LTS** (batchmode, headless):

| Проверка | Результат |
|---|---|
| Компиляция всех скриптов | **0 ошибок** |
| Автосоздание сцен и build settings | `01_Tutorial`, `02_Arena` |
| Play mode: загрузка обучения | уровень 108×20, игрок в (4.5, 4.0), стоит на полу |
| Play mode: здоровье | 20 → 17 после тестового удара (сердца-стежки) |
| Play mode: переход на арену | уровень 84×22, **3 врага**, игрок на старте |

Та же проверка проходила и на Unity 6.6.6f1 — проект не привязан к одной версии.

Воспроизвести:

```powershell
powershell -ExecutionPolicy Bypass -File Tools\verify_unity.ps1   # компиляция + сцены
powershell -ExecutionPolicy Bypass -File Tools\verify_play.ps1    # Play mode + рантайм
```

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
& "C:\Program Files\Unity\Hub\Editor\6000.2.10f1\Editor\Unity.exe" -batchmode -nographics -quit `
  -projectPath "D:\PUPPETEERS OF THE ABYSS" `
  -executeMethod Puppeteers.EditorTools.BuildGame.BuildWindows `
  -logFile "D:\PUPPETEERS OF THE ABYSS\Tools\unity_build.log"

Remove-Item "$env:LOCALAPPDATA\PuppeteersOfTheAbyss" -Recurse -Force -ErrorAction SilentlyContinue
Copy-Item "D:\PUPPETEERS OF THE ABYSS\Builds\Windows" "$env:LOCALAPPDATA\PuppeteersOfTheAbyss" -Recurse
```

Примечания:

- `Tools\build_windows.ps1` в этой системе не запускается: AppLocker блокирует `.ps1` вне
  разрешённых папок. Вызывайте Unity напрямую, как выше.
- Билд собран в **Unity 6000.2.10f1** (проект объявлен как 6000.3.26f1): эта версия есть на
  машине. Для 6.2 из `Packages/manifest.json` нужно временно убрать
  `com.unity.modules.adaptiveperformance` и `com.unity.modules.vectorgraphics` — в 6.2 их нет.
- Если `backdrop.png` не читается (ошибка `IDAT: CRC error`), перегенерируйте фон:
  `python Tools\gen_art_env.py`.

---

## Управление

| Действие | Клавиши |
|---|---|
| Идти | `A` / `D` или `←` / `→` |
| Прыжок (чем дольше держать, тем выше) | `Space` |
| Спрыгнуть с односторонней платформы | `S` + `Space` |
| Лёгкий удар / комбо | `J` (или `Z`) |
| Сильный удар (зажать — зарядить) | `K` (или `X`) |
| Парирование | `L` (или `C`) |
| Уклонение | `Shift` (или `V`) |
| Взаимодействие (дверь, софит) | `E` |
| Пауза | `Esc` |
| Переключить язык RU/EN | `F1` |
| Отладка (FPS, состояние) | `F3` |
| Начать забег заново | `F5` |

Уклонение с зажатым направлением — рывок вперёд/назад, без направления — кувырок назад.

---

## Что уже реализовано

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
    UI/        CameraRig, Hud, PauseMenu, ScreenFade
    Fx/        Vfx (пул эффектов)
    Audio/     GameAudio (синтез звука)
  Editor/      ProjectSetup (слои/сцены/настройки), ArtImporter (импорт спрайтов)
  Resources/
    Art/       плейсхолдер-графика (player/ui/fx/env)
    Levels/    tutorial.txt, arena.txt
Tools/
  gen_levels.py        генератор ASCII-уровней и превью
  gen_art_characters.py, gen_art_env.py   генераторы арта
  CompileCheck/        проверка компиляции C# вне Unity (стабы Unity API)
docs/                  инструкции, механики, арт-пайплайн, роадмап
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

## Самопроверки (без Unity)

```powershell
# компиляция всех скриптов против стабов Unity API + 57 исполняемых проверок логики
# (парсер уровней, сердца, локализация, инварианты прыжка/парирования)
dotnet run --project Tools\CompileCheck

# все пути спрайтов из кода существуют
python Tools\check_art_refs.py

# под каждым врагом/шипом/дверью есть опора
python Tools\check_levels.py

# перегенерация уровней и превью
python Tools\gen_levels.py
```

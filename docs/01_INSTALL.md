# Установка и первый запуск

## Что нужно установить

| Что | Зачем | Размер |
|---|---|---|
| **Unity Hub** | менеджер версий и проектов | ~150 МБ |
| **Unity 6.3 LTS** (6000.3.x) | сам движок | ~5–8 ГБ |
| **Visual Studio 2022/2026** (уже установлена) | редактирование C# | — |
| Git (уже установлен) | версионирование | — |

Больше ничего не нужно: проект **не требует** пакетов Input System, uGUI, TextMeshPro,
Addressables и т.п. Он собирается на встроенных модулях Unity.

## Шаг 1. Unity Hub

Скачать: https://unity.com/download (Windows → Unity Hub).
Или из консоли:

```powershell
winget install --id Unity.UnityHub -e
```

## Шаг 2. Unity 6.3 LTS

1. Откройте Unity Hub → **Installs** → **Install Editor**.
2. Выберите **Unity 6.3 LTS** (6000.3.x). Проект проверен и на 6.6 — обе версии подходят.
3. Модули — можно оставить только обязательные:
   - **Windows Build Support (IL2CPP)** — нужен для сборки .exe (позже).
   - **Documentation** — по желанию.
   - Visual Studio / Android / iOS / WebGL — **не нужны** для прототипа.
4. Установите и войдите в Unity ID (бесплатная лицензия Personal).

> Версия в проекте записана как `6000.3.26f1` (файл `ProjectSettings/ProjectVersion.txt`).
> Если поставите другую — Unity предложит обновить проект, соглашайтесь.

## Шаг 3. Открыть проект

1. Unity Hub → **Projects** → **Add** → **Add project from disk**.
2. Выберите папку `E:\PUPPETEERS OF THE ABYSS`.
3. Нажмите на проект. Первый запуск занимает 2–5 минут: Unity создаёт `Library/`,
   генерирует недостающие `ProjectSettings/*`, импортирует арт, компилирует скрипты.
4. Дождитесь окончания импорта (индикатор в правом нижнем углу).

При первом открытии автоматически отработает `ProjectSetup`:
- создаст 7 слоёв (`Player`, `Enemy`, `Ground`, `OneWay`, `Hazard`, `Interact`, `Fx`);
- создаст сцены `01_Tutorial` и `02_Arena`;
- пропишет их в Build Settings;
- выставит имя продукта и разрешение 1920×1080.

Проверить вручную: **Tools → Puppeteers → Setup Project**.

## Шаг 4. Запуск

1. В окне Project откройте `Assets/Game/Scenes/01_Tutorial.unity`.
2. **Play**.
3. Если картинка чёрная — подождите 1 секунду (идёт затемнение при старте).

### Автопроверка одной командой

Вместо ручного открытия можно прогнать проект в batchmode — скрипт сам найдёт Unity,
соберёт скрипты, создаст сцены и скажет, всё ли в порядке:

```powershell
powershell -ExecutionPolicy Bypass -File Tools\verify_unity.ps1
```

Ожидаемый вывод: `Compile errors: 0`, обе сцены `created`, `Batch marker: BATCH OK`.
Лог пишется в `Tools/unity_batch.log`.

Полная проверка рантайма (входит в Play mode, собирает мир, наносит тестовый урон
и переходит на арену):

```powershell
powershell -ExecutionPolicy Bypass -File Tools\verify_play.ps1
```

Ожидаемый вывод: `[PUPPETEERS-SMOKE] PASS ... | arena size=84x22 enemies=3`.
Лог: `Tools/unity_play.log`.

Если установлено несколько редакторов, нужный выбирается явно:

```powershell
powershell -ExecutionPolicy Bypass -File Tools\verify_play.ps1 -UnityExe "C:\Program Files\Unity\Hub\Editor\6000.3.26f1\Editor\Unity.exe"
```

## Если что-то пошло не так

**Hub не видит проект.**
Проверьте, что существует файл `ProjectSettings/ProjectVersion.txt`. Если его нет — создайте:

```
m_EditorVersion: 6000.3.26f1
```

**Сцены не создались / пустая сцена.**
Откройте `Assets/Game/Scenes` и создайте сцену вручную (Create → Scene), затем добавьте
на пустой объект компонент `GameBootstrap` и впишите в поле `Level Id` значение `tutorial`.
Либо просто нажмите **Play** в любой пустой сцене — `GameBootstrap` создастся сам
(`RuntimeInitializeOnLoadMethod`), это аварийный, но рабочий путь.

**Нет сцен в Build Settings для сборки.**
**File → Build Profiles** (Unity 6) → убедитесь, что обе сцены в списке.
Или снова `Tools → Puppeteers → Setup Project`.

**Не работает IntelliSense / нет .csproj.**
`Tools → Puppeteers → Install IDE Integration`. Либо Package Manager → **+** →
`com.unity.ide.visualstudio`.

**Ошибка «Input Axis … is not setup».**
Не должна возникать: ввод идёт через `KeyCode`, а не через оси Input Manager.

**Важно: не переключайте `Active Input Handling` на «Input System Package (New)».**
Код прототипа использует старый Input Manager (`Input.GetKey`). Если позже понадобится
новый Input System, сначала нужно переписать `Core/GameInput.cs` (одно место).

**Текст в HUD не отображается / квадраты.**
HUD берёт системный шрифт (`Segoe UI`, `Tahoma`, `Verdana`). На Windows 10/11 он есть.
Если нет — замените список в `Hud.Init()` на установленный шрифт с кириллицей.

## Сборка .exe (когда понадобится)

1. **File → Build Profiles → Windows**.
2. Architecture: `x86_64`, Build — папка `Builds/Windows`.
3. Первая сборка ~2–4 минуты.

## Полезные горячие клавиши Unity

| | |
|---|---|
| `Ctrl+P` | Play/Stop |
| `Ctrl+Shift+P` | пауза во время Play |
| `Ctrl+Alt+P` | покадрово |
| `F3` (в игре) | отладочная строка |

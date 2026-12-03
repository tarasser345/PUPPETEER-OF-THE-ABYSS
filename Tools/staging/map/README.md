# Карта зала (WorldMap) — staging-заметки

Реализация: `Assets/Game/Scripts/UI/WorldMap.cs` (процедурный uGUI + TMP, без новых PNG и без
нейросетей). Интеграция: `Hud.cs` (создаёт карту и показывает подсказку «M — карта» на старте),
`GameInput.cs` (`MapPressed`: M + `<Gamepad>/select`), `PauseMenu.cs` (пункт «КАРТА» — открывает
карту, снимая паузу; Esc/навигация/настройки не сломаны).

## Управление

| Действие | Клавиатура | Геймпад |
| --- | --- | --- |
| Открыть/закрыть | M | Select |
| Закрыть | Esc / B | B (buttonEast) |
| Выбор комнаты | WASD / стрелки | D-pad |
| Доп. информация | Enter / E | A (buttonSouth) |
| Клик по ромбу | ЛКМ | — |

Быстрого перемещения нет. Открытие замораживает игру (`TimeFx.Suspended = true` +
`Time.timeScale = 0` с сохранением и восстановлением значения). Карта не открывается при смерти,
в кат-сцене, магазине, меню Кристиана, книге лора и паузе; из паузы открывается пунктом меню.

## API для автотестов (static)

```csharp
bool WorldMap.OpenForTest();       // открыть (без fade-in, для скриншотов)
void WorldMap.CloseForTest();
bool WorldMap.IsOpen { get; }
int  WorldMap.NodeCount { get; }   // 9
bool WorldMap.SelectForTest(string id); // tutorial/foyer/opera/circus/trial/workshop/ice/corridor/cabinet
string WorldMap.SelectedId { get; }
WorldMap.Instance                  // объект (~WorldMap под ~Hud)
```

## Ключи локализации

Все RU/EN строки — в `Tools/staging/map/localization_patch.md` (таблица `ключ | RU | EN`,
79 ключей). `LocalizationTable.cs` агентом не редактировался. Дополнительно карта использует
существующие `boss.usher`, `boss.richter`, `boss.bonnie`, `boss.puppeteer`, а также
`boss.black`, `boss.director` из патча act3-agent.

## Устойчивость к невлитому Акту III

Флаги `GameSession.BlackDefeated / DirectorDefeated / RelicGlasses` читаются безопасным
reflection-хелпером (`SessionBool`): карта компилируется и работает и до, и после интеграции Акта III.
Секреты/реликвии/боссы считаются по существующим флагам; текущая локация — по
`GameSession.CurrentLevel` + `VisitedLevels`, арена Администратора показывается как текущая точка Фойе.

## Как проверялось (без запуска Unity — параллельные агенты)

1. Статическая компиляция всех runtime-скриптов: временный csproj с glob по
   `Assets/Game/Scripts/**/*.cs` и ссылками из `Assembly-CSharp.csproj` → `dotnet build`:
   0 ошибок (только 2 старых warning'а в PlayerController/TrainingDummy). Временный проект удалён.
2. Сверка ключей: все `L.T("...")` из WorldMap/Hud/PauseMenu присутствуют в патче; парсер
   `Tools/merge_localization_patches.py` (root) читает патч без конфликтов.
3. Геометрия раскладки проверена численно и мокапом (`preview_layout.png` — приблизительный
   мокап композиции, сделанный вне Unity; реальный кадр снимает root в Unity).
4. Проверить в Unity (root): открыть карту в Tutorial и в Фойе, клик/навигацию, закрытие Esc,
   пункт «Карта» из паузы, возврат `Time.timeScale` к 1 после закрытия.

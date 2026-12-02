# C#-прототип импорта LDtk → Unity (staging)

Готовый к копированию код: только `System` + `UnityEngine`/`UnityEditor`, без Newtonsoft,
`System.Text.Json` и внешних пакетов. Проверен сборкой/тестами на .NET (`dotnet run
--project cs/LDtkLoaderTests -- .`), исходники совместимы с C# 9 Unity 6000.3.

## Файлы

| Файл | Назначение | Куда копировать |
|---|---|---|
| `src/LDtkJson.cs` | минимальный JSON-парсер (объекты/массивы/числа/строки/escape) | `Assets/Game/Editor/` (путь A) или `Assets/Game/Scripts/Level/LDtk/` (путь B) |
| `src/LdtkModel.cs` | DTO/парсер LDtk: `LdtkProject`, `LdtkLevel`, `LdtkLayer`, `LdtkEntity`, `LdtkFieldValue` | туда же |
| `src/LdtkAsciiAdapter.cs` | LDtk → ASCII строки + метаданные + плоский список сущностей; маппинг в легаси-символы | туда же |
| `GameBridge/LdtkLevelDefBridge.cs` | заполнение игрового `Puppeteers.LevelDef` | `Assets/Game/Editor/` (путь A, опционально) или `Assets/Game/Scripts/Level/LDtk/` (путь B) |
| `EditorBridge/LdtkEditorImporter.cs` | меню/батч: `.ldtk` → `Assets/Game/Resources/Levels/*.txt` | `Assets/Game/Editor/` |
| `LDtkLoaderTests/*` | staging-тесты и Unity-стабы | **НЕ копировать в Unity** |

## Быстрый старт (путь A)

1. Скопировать `.ldtk`-источники в `Assets/Game/LevelSources/` (папка вне `Resources`).
2. Скопировать 4 файла (`LDtkJson.cs`, `LdtkModel.cs`, `LdtkAsciiAdapter.cs`,
   `LdtkEditorImporter.cs`) в `Assets/Game/Editor/`.
3. Меню **Tools → Puppeteers → Import LDtk Levels (ASCII)**.
   Батч:
   ```powershell
   & "C:\Program Files\Unity\Hub\Editor\6000.3.26f1\Editor\Unity.exe" -batchmode -nographics -quit `
     -projectPath "E:\PUPPETEERS OF THE ABYSS" `
     -executeMethod Puppeteers.EditorTools.LdtkEditorImporter.ImportAll
   ```
4. `powershell -File Tools\bake_levels.ps1` → `verify_unity/play/shots`.

Импортёр пишет ASCII в том же формате, что `LevelCatalog`, включая декор и `N/T`
(побайтовое совпадение с Python-экспортом проверено тестами). `.ldtk` не является типом
ассета Unity, поэтому файлы читаются через `System.IO` — `ScriptedImporter` не нужен.

## API (для пути B / своих утилит)

```csharp
LdtkProject project = LdtkProject.LoadFromJson(jsonText);     // весь проект
LdtkLevel level = project.FindLevel("foyer");                 // уровень по id
int value = level.CellValue(col, row);                        // 0/1/2/3 из IntGrid
level.CellFloor(entity.GridX, entity.GridY, out float x, out float y); // ноги в world-space
LdtkLevelDefData data = LdtkAsciiAdapter.BuildLevelDefData(level);
List<LdtkMappedEntity> entities = LdtkAsciiAdapter.BuildEntities(level);
LevelDef def = LdtkLevelDefBridge.Create(level);              // путь B: игра видит LevelDef
```

Поля сущностей: `entity.FieldString("kind")`, `FieldInt("wave")`, `FieldBool("stash")`,
`Fields` — словарь `LdtkFieldValue`. Слои: `level.Layer("Collisions")`,
`level.Layers["Entities"]`, `level.EntitiesLayer.Entities`.

## Тесты

```powershell
dotnet run --project Tools\staging\ldtk\cs\LDtkLoaderTests -- Tools\staging\ldtk
# PASS (3147 checks): парсинг 5 карт + мир, ASCII-паритет, editor-importer-паритет,
#                      опора/координаты сущностей, легенда символов, боссы, N/T, W
```

## Путь B (краткий план)

1. Скопировать `src/*.cs` + `GameBridge/LdtkLevelDefBridge.cs` в
   `Assets/Game/Scripts/Level/LDtk/` (runtime-сборка, без `UnityEditor`).
2. Положить `.ldtk` в `Assets/Game/Resources/Levels/LDtk/` как `.json` (TextAsset).
3. Патчи `LevelCatalog` (загрузка LDtk поверх ASCII), `LevelBuilder` (вызов
   `LdtkEntitySpawner`), `Door` (гейты `ProgressGate`), `TrialArena` (волны из карты) —
   готовые эскизы кода в `docs/03_UNITY_INTEGRATION.md`, раздел 3.
4. После патчей `verify_unity/play/shots` + смоук-тесты гейтинга дверей и волн.

## Замечания

- `LdtkModel` не валидирует JSON-схему (это делает Python-валидатор в staging);
  в рантайме достаточно структурного парсинга — LDtk-файлы контролируются редактором.
- Ошибки парсинга — `System.FormatException` с указанием offset.
- `LdtkAsciiAdapter` намеренно не экспортирует `poster`/волновые шаблоны и вторую дверь хаба —
  это зона ответственности прямого entity-импорта (путь B).

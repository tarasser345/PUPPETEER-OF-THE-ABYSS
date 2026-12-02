# Импорт LDtk-карт в Unity: план интеграции

Цель: заменить ручной ASCII-экспорт/кодовую сборку уровней на карты LDtk, **не ломая** текущий
пайплайн и визуал (Tilemap + Prefab + декор + NPC). Ниже два пути: сначала безопасный (A),
затем полный (B) — рекомендую делать именно в таком порядке.

## 1. Как устроен текущий пайплайн (as-is)

```
Assets/Game/Resources/Levels/<id>.txt          (ASCII + шапка "key: value")
        │  LevelCatalog.ParseText
        ▼
LevelDef { Id, NameKey, NextLevel, Background, CameraSize, Rows, Width, Height }
        │
        ├─ LevelSceneBaker.BakeAll()   (Editor): геометрия/декор → Grid + Tilemap +
        │      Prefab в Resources/Levels/baked/<id>.prefab
        │
        └─ LevelBuilder.Build(ctx)     (Runtime):
               TryAttachBaked(prefab) → статика из Prefab
               иначе BuildSolids/BuildPlatforms/BuildHazards/BuildDecor из ASCII
               BuildEntities(ctx) → враги/боссы/двери/чекпоинты/интерактив из символов
```

Ключевые точки, которые не надо ломать:

- `LevelDef` — контракт данных (поля см. `Assets/Game/Scripts/Level/LevelDef.cs`);
- `LevelBuilder.TryAttachBaked` — запечённый Prefab остаётся основным путём статики;
- `LevelBuilder.BuildEntities` — единственное место спавна сущностей; сюда добавляется новый путь;
- `LevelSceneBaker` — запекание `Grid + Tilemap + TilemapCollider2D + CompositeCollider2D`,
  а также декор (люстры/колонны/гардеробы/порталы) и односторонние платформы.

## 2. Путь A (рекомендуется первым): Editor-импортёр `.ldtk` → ASCII

Никаких изменений в рантайме. В Unity появляется меню, которое читает `.ldtk` и генерирует
точно такие же ASCII-файлы, что и Python-экспорт из staging (побайтово проверено в C#-тестах),
после чего текущие `LevelCatalog`/`LevelBuilder`/`LevelSceneBaker` работают без правок.

### Шаги

1. Скопировать исходники карт **вне** `Resources`:
   ```
   New-Item -ItemType Directory -Force Assets/Game/LevelSources
   Copy-Item Tools/staging/ldtk/levels/*.ldtk Assets/Game/LevelSources/
   ```
2. Скопировать в `Assets/Game/Editor/` четыре файла (только System + UnityEditor/UnityEngine,
   без Newtonsoft/System.Text.Json):
   - `Tools/staging/ldtk/cs/src/LDtkJson.cs`
   - `Tools/staging/ldtk/cs/src/LdtkModel.cs`
   - `Tools/staging/ldtk/cs/src/LdtkAsciiAdapter.cs`
   - `Tools/staging/ldtk/cs/EditorBridge/LdtkEditorImporter.cs`
   (опционально `cs/GameBridge/LdtkLevelDefBridge.cs` — нужен только для пути B;
   `cs/LDtkLoaderTests/*` — НЕ копировать, это staging-тесты.)
3. В Unity: **Tools → Puppeteers → Import LDtk Levels (ASCII)**.
   В batchmode:
   ```powershell
   & "C:\Program Files\Unity\Hub\Editor\6000.3.26f1\Editor\Unity.exe" -batchmode -nographics -quit `
     -projectPath "E:\PUPPETEERS OF THE ABYSS" `
     -executeMethod Puppeteers.EditorTools.LdtkEditorImporter.ImportAll `
     -logFile "E:\PUPPETEERS OF THE ABYSS\Tools\staging\ldtk\reports\unity_ldtk_import.log"
   ```
   Импортёр перезапишет `Assets/Game/Resources/Levels/<id>.txt` (id берётся из уровня LDtk).
   `.ldtk` не является типом ассета Unity, поэтому импортёр читает файлы через `System.IO`,
   а не через `AssetDatabase` — никакой `ScriptedImporter` не нужен.
4. Перезапечь статику: `powershell -File Tools\bake_levels.ps1`
   (или меню **Tools → Puppeteers → Bake Levels (Tilemap + Prefab)**).
5. Прогнать проверки: `Tools\verify_unity.ps1`, `Tools\verify_play.ps1`, `Tools\verify_shots.ps1`.

### Что даёт путь A

- новые карты в игре **сегодня**, без единой строки изменений в рантайме;
- геометрия, декор, `N`+`T`, boss `K/R/B`, `W`, `D`, `X`, `L`, `V`, `S`, `G`, `Q`, `Y`, `m`, `1..9`
  работают через существующий `LevelBuilder` (все символы проверены на вхождение в легенду);
- сохраняется текущая визуальная плотность: 10–25 декоративных сущностей на локацию.

### Ограничения пути A (сознательные)

- текущий `LevelBuilder` умеет только **одну** дверь на уровень: в foyer работает `D` (opera)
  и `X` (end, после всех боссов), а вторая дверь `next=circus` — только в LDtk-слое Entities;
- `poster` и шаблоны волн `enemy.wave>0` не попадают в ASCII (афиши и так расставляет `PosterWall`);
- гейтинг дверей по прогрессу ограничен «старой» логикой `Door.IsLocked` по `NextLevel`
  (foyer→opera после Кристиана, end — после Бонни+билета). Полный гейтинг — путь B.

## 3. Путь B: прямой runtime-импорт Entity-слоя `.ldtk`

Даёт 100% данных карты (несколько дверей с гейтами, `poster`, волны испытания, декоративные
сущности, метаданные), сохраняя ASCII как fallback.

### Шаги

1. Скопировать в рантайм-сборку (`Assets/Game/Scripts/Level/LDtk/`):
   `LDtkJson.cs`, `LdtkModel.cs`, `LdtkAsciiAdapter.cs`, `LdtkLevelDefBridge.cs`
   (файлы без зависимостей; `LdtkLevelDefBridge` использует только `Puppeteers.LevelDef`).
2. Положить `.ldtk` в `Assets/Game/Resources/Levels/LDtk/` **как `.json`**
   (`tutorial.json`, …): Unity импортирует `.json` как `TextAsset`. Либо написать
   `ScriptedImporter` для `.ldtk` (эскиз ниже) — но для первой итерации достаточно `.json`.
3. Патч `LevelCatalog` (merge LDtk поверх ASCII):
   ```csharp
   static readonly Dictionary<string, LdtkLevel> ldtkLevels = new Dictionary<string, LdtkLevel>();

   public static LdtkLevel GetLdtkLevel(string id)
   {
       EnsureLoaded();
       LdtkLevel level;
       return id != null && ldtkLevels.TryGetValue(id, out level) ? level : null;
   }

   // в EnsureLoaded() после загрузки ASCII:
   TextAsset[] ldtkAssets = Resources.LoadAll<TextAsset>("Levels/LDtk");
   for (int i = 0; i < ldtkAssets.Length; i++)
   {
       LdtkProject project = LdtkProject.LoadFromJson(ldtkAssets[i].text);
       for (int l = 0; l < project.Levels.Count; l++)
       {
           LdtkLevel level = project.Levels[l];
           LevelDef def = LdtkLevelDefBridge.Create(level);   // ASCII + метаданные из IntGrid
           ldtkLevels[def.Id] = level;
           if (!levels.ContainsKey(def.Id)) { levels[def.Id] = def; ordered.Add(def); } // LDtk — приоритет
       }
   }
   ```
4. Патч `LevelBuilder.BuildEntities` — в начале метода:
   ```csharp
   LdtkLevel ldtk = LevelCatalog.GetLdtkLevel(rt.Def.Id);
   if (ldtk != null)
   {
       LdtkEntitySpawner.SpawnAll(ldtk, rt, ctx, entities.transform);
       return;
   }
   // ... current ASCII switch remains as fallback
   ```
5. `LdtkEntitySpawner` — маппинг сущностей на существующие фабрики (эскиз, компилируется в Unity):
   ```csharp
   public static class LdtkEntitySpawner
   {
       public static void SpawnAll(LdtkLevel level, LevelRuntime rt, GameContext ctx, Transform root)
       {
           foreach (LdtkEntity e in level.EntitiesLayer.Entities)
           {
               level.CellFloor(e.GridX, e.GridY, out float x, out float y);
               Vector2 feet = new Vector2(x, y);
               switch (e.Identifier)
               {
                   case "player_spawn": rt.PlayerSpawn = feet + new Vector2(0f, 0.02f); break;
                   case "checkpoint": rt.Lanterns.Add(Checkpoint.Create(root, feet)); break;
                   case "enemy":
                       if (e.FieldInt("wave") > 0) break; // волны спавнит TrialArena
                       rt.AddEnemy(EnemyFactory.Spawn(ParseKind(e.FieldString("kind")), root, feet, rt));
                       break;
                   case "boss":
                       string id = e.FieldString("id");
                       if (id == "boss.usher" && !GameSession.BossDefeated) rt.AddEnemy(BossPuppet.Spawn(root, feet));
                       else if (id == "boss.richter" && !GameSession.RichterDefeated) rt.AddEnemy(BossPuppet.Spawn(root, feet, id));
                       else if (id == "boss.bonnie" && !GameSession.BonnieDefeated) rt.AddEnemy(BossPuppet.Spawn(root, feet, id));
                       break;
                   case "door": rt.Door = Door.Create(root, feet, e.FieldString("next"), e.FieldString("gate")); break;
                   case "playbill":
                       string pid = e.FieldString("id");
                       Playbill.Create(root, feet, pid + ".title", pid + ".body"); break;
                   case "spotlight": SpotlightProp.Create(root, feet); break;
                   case "curtain": CurtainProp.Create(root, feet); break;
                   case "trial_gate": TrialGate.Create(root, feet); break;
                   case "bow_spot": BowSpot.Create(root, feet); break;
                   case "poster": PosterReader.Create(root, feet, e.FieldString("id")); break;
                   case "trap": PendulumTrap.Create(root, feet + new Vector2(0f, 7f)); break;
                   case "tutorial_zone": TutorialZone.Create(root, feet, e.FieldString("key")); break;
                   case "trial_arena": TrialArena.Create(root, feet, rt); break;
                   case "decor": DecorFactory.Spawn(e.FieldString("kind"), root, feet); break;
               }
           }
       }
   }
   ```
   `DecorFactory` — небольшой хелпер, повторяющий `LevelBuilder.BuildDecor` для `w/z/C/p/o/r/T`
   и `TraderKris.Create` для `N` (с той же проверкой `GameSession.BossDefeated`).
6. Патч `Door` для гейтов прогресса (сейчас `IsLocked` различает только `NextLevel`):
   ```csharp
   public string Gate = "None";

   bool IsLocked
   {
       get
       {
           switch (Gate)
           {
               case "Christian": return !GameSession.BossDefeated;
               case "Monocle":   return !GameSession.RelicMonocle;
               case "Ticket":    return !GameSession.RelicTicket;
               case "TrialCleared": return !GameSession.TrialCleared;
               case "Finale":    return !(GameSession.BossDefeated && GameSession.RichterDefeated
                                          && GameSession.BonnieDefeated && GameSession.RelicTicket);
               default: return false;
           }
       }
   }

   public static Door Create(Transform parent, Vector2 position, string nextLevel, string gate = "None")
   { /* ... existing body; door.Gate = gate; */ }
   ```
   (Оставить старую ветку по `NextLevel` для ASCII fallback — обратная совместимость.)
7. Патч `TrialArena`: волны из карты вместо хардкода `dx`:
   ```csharp
   public struct WaveSlot { public EnemyKind Kind; public float Dx; }
   List<List<WaveSlot>> waves;
   public void ConfigureWaves(List<List<WaveSlot>> definitions) { waves = definitions; }
   // StartWave(): если waves != null — спавнить из waves[wave-1]; иначе старый хардкод.
   ```
   `LdtkEntitySpawner` при `trial_arena` собирает слоты из врагов с `wave>0` (позиция — `WorldX - origin.x`).
8. (Опционально) Phase 3: `LevelSceneBaker` может читать Tiles-слои LDtk напрямую и ставить
   `TileBase` по `gridTiles`, а не только строить по IntGrid. Текущий бейкинг по ASCII-геометрии
   уже даёт корректные Tilemap-префабы, поэтому это не обязательно.

### Эскиз `ScriptedImporter` (если не хочется переименовывать `.ldtk` в `.json`)

```csharp
[UnityEditor.AssetImporters.ScriptedImporter(1, "ldtk")]
public sealed class LdtkProjectImporter : UnityEditor.AssetImporters.ScriptedImporter
{
    public override void OnImportAsset(UnityEditor.AssetImporters.AssetImportContext ctx)
    {
        string json = System.IO.File.ReadAllText(ctx.assetPath);
        var text = new UnityEngine.TextAsset(json); // нужен asset-тип, доступный рантайму
        text.name = System.IO.Path.GetFileNameWithoutExtension(ctx.assetPath);
        ctx.AddObjectToAsset("ldtk-json", text);
        ctx.SetMainObject(text);
    }
}
```

> Если object-тип ресурса должен быть доступен в билде, `TextAsset` как главный объект
> ScriptedImporter-а — самый простой вариант; при проблемах используйте custom
> `ScriptableObject` в runtime-сборке и грузите его через `Resources.Load`.

## 4. Сопоставление сущностей

Полная таблица `LDtk entity → игровой API → гейтинг` — в
[`02_MAPS.md`](02_MAPS.md#2-entity-схема). Кратко:

| Entity | Игровой вызов | Условия/флаги |
|---|---|---|
| `player_spawn` | `rt.PlayerSpawn` | — |
| `enemy(kind,wave)` | `EnemyFactory.Spawn` | `wave=0`; иначе шаблон для `TrialArena` |
| `boss(id)` | `BossPuppet.Spawn` | `boss.usher/richter/bonnie` + сессионные флаги |
| `checkpoint` | `Checkpoint.Create` | — |
| `door(next,gate)` | `Door.Create` | `ProgressGate` (см. патч) |
| `playbill(id)` | `Playbill.Create` | локальные ключи `id.title/id.body` |
| `spotlight/curtain/bow_spot/trial_gate/poster/trap` | соответствующие фабрики | как в текущем ASCII |
| `tutorial_zone(key)` | `TutorialZone.Create` | — |
| `trial_arena(waves)` | `TrialArena.Create` | `TrialCleared` после зачистки |
| `decor(kind)` | `DecorFactory` | `Trader` — только после `BossDefeated` |

## 5. Порядок работ и приёмка

1. (staging) `python tools/validate_ldtk.py` — PASS, 0 ошибок/предупреждений.
2. (staging) `dotnet run --project cs/LDtkLoaderTests -- .` — PASS (JSON, адаптер, ASCII-паритет).
3. Путь A: скопировать `.ldtk` + 4 файла → Unity import LDtk → bake → `verify_unity`, `verify_play`,
   `verify_shots`. Ожидаемо: новые размеры/таксономия уровней, декор и `N/T` в фойе, боссы на сценах.
4. Путь B (если нужен полный гейтинг): патчи `LevelCatalog`/`LevelBuilder`/`Door`/`TrialArena`,
   затем повторить п.3 + смоук-тесты: дверь opera закрыта до Кристиана, circus — до монокля,
   end — после Бонни+билета, trial — по моноклю, волны совпадают с картой.
5. Обновить `Tools/bake_levels.ps1` в CI: сначала `LdtkEditorImporter.ImportAll`, затем `BakeAll`.
   При изменении карты в LDtk достаточно сохранить `.ldtk` и повторить импорт — Unity-ассеты
   (`.txt`) перезапишутся, затем бейкинг.

## 6. Совместимость и ограничения

- Unity 6000.3 LTS, C# 9, URP 2D — код использует только `System`/`UnityEngine`/`UnityEditor`,
  никаких новых пакетов;
- `.ldtk`-источники держим вне `Resources`, чтобы не тащить сырой JSON в билд;
- PNG-атлас `art/puppeteers_tiles.png` — **staging-превью** (собран из существующих текстур),
  в `Assets/` не копируется; рантайм-материалы задаёт `LevelSceneBaker`;
- путь A не решает множественные двери/волны/афиши — это путь B;
- альтернатива: официальный community-импортёр **LDtkToUnity** (MIT) — если захочется
  prefab-воркфлоу «из коробки»; наши карты совместимы (IntGrid + Tiles + Entities), но
  потребуется переписать загрузку уровней на импортированные prefab-ы.

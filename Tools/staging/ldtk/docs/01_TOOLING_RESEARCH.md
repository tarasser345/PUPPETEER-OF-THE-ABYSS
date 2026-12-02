# Исследование: инструменты 2D-платформенных уровней в Unity (2025–2026)

Дата обращения к источникам: **2026-12-02**. Все ссылки — в конце документа и в
[`../ref/SOURCES.md`](../ref/SOURCES.md).

Задача: выбрать инструмент, в котором локации собираются **картой, а не кодом**, каждая локация
уникальна, а результат воспроизводимо импортируется в Unity 6000.3 LTS (URP 2D, Tilemap).
Рассмотрены: LDtk, Tiled, встроенный Unity Tilemap + Prefab-воркфлоу, а также импортёры и
процедурные/комнатные подходы.

---

## 1. Сводная таблица

| Критерий | **LDtk 1.5.3** | **Tiled 1.12.2** | **Unity Tilemap + Prefab (native)** |
|---|---|---|---|
| Редактор | Отдельное приложение (Electron), бесплатно, MIT | Отдельное приложение (Qt), GPL-2.0-or-later | Встроен в Unity |
| Формат карты | `.ldtk` — JSON 1.5.3 с официальной JSON-схемой | `.tmx/.tmj` — XML/JSON, богатый формат | `.unity`/`.prefab`/Tilemap-ассеты (бинарь/YAML) |
| «Быстрые» слои | **IntGrid** (абстрактные числа), Tiles, AutoLayer, Entities | Tile layers (GID-тайлы), Object layers, Objects | Tilemap-слои, префабы на сцену |
| Автотайлинг | **Auto-Layer rules**: паттерны, modulo, random, perlin; источник — IntGrid | **Terrains/Wang tiles**, automapping, probabilities | **RuleTile** (2D Tilemap Extras) + ручные правила |
| Entity-слой | Да, типизированные поля (Int/Float/String/Bool/Enum/Point/EntityRef/Array), enum-ы | Да: объекты + custom properties (строки/типы, без enum-редактора) | Префабы; поля — компоненты; нет единого «entity-обозревателя» |
| Unity-интеграция | Community: **LDtkToUnity** (`ScriptedImporter`, MIT) | Community: **SuperTiled2Unity** (`ScriptedImporter`, MIT) | Родная, без импортёра |
| Результат импорта | Сцены/префабы, Tilemap-ы, entity-prefab replacements, поля в компонентах | Сцены/префабы, Tilemap-ы, объекты, `unity:`-свойства в MonoBehaviour | Сцена/префабы как есть |
| Скорость итераций | Высокая: правка в LDtk → save → Unity переимпортирует; world-view, undo, hot-reload правил | Высокая: save → reimport; «Terrain Brush» очень быстрый | Средняя: Tile Palette + ручное рисование; prefab-ы удобны, но нет отдельного уровня-карты |
| Скорость работы с «смысловыми» коллизиями | **Лучшая**: IntGrid отделяет геймплей-значения от тайлов (наши 1/2/3) | Хорошая, но коллизии выражаются тайлами/свойствами объекта | Хорошая, но геометрия сразу завязана на Tilemap/коллайдеры |
| Planted-verticals/большие миры | `worldLayout`: Free, GridVania, LinearH/V; worldGrid | World-файлы (`.world`), несколько карт | Несколько сцен; хосты — вручную |
| Лицензия | LDtk: **MIT**, контент — свободно, включая коммерцию | Редактор: **GPL-2.0-or-later**; карты/контент — без ограничений | Unity-лицензия (Personal/Pro); Tilemap — часть редактора |
| Риски | Моложе Tiled; импортёр community; версии формата (1.5.3 stable / 1.5.4 preview) | GPL-редактор; community-импортёр; объекты слабее типизированы | Нет отдельного «файла локации»; сложнее параллелить правки и ревьюить диффы |
| Наша оценка | **Выбор** | Альтернатива №1 | Обязательная часть рантайма, но не authoring-инструмент |

Импортёры подробнее:

| Импортёр | Версия | Лицензия | Что делает | Для нас |
|---|---|---|---|---|
| [LDtkToUnity / LDtkUnity](https://github.com/Cammin/LDtkToUnity) | 6.12.5 (`com.cammin.ldtkunity`) | MIT | `ScriptedImporter` для `.ldtk`: Tilemap-ы, IntGrid-коллайдеры, animated tiles, entity prefab replacements, поля сущностей/уровней, enum-скрипты, post-import API | Опция «без своего кода»; heavy для текущей архитектуры |
| [SuperTiled2Unity](https://github.com/Seanba/SuperTiled2Unity) | 2.4.0 | MIT | `ScriptedImporter` для Tiled: слои, тайлы, объекты, кастомные свойства через `unity:` | Опция, если команда выберет Tiled |
| [Unity Tilemap + RuleTile](https://docs.unity3d.com/Manual/class-Tilemap.html) | — | Unity | Нативные Tilemap/Tile Palettes/RuleTile, `TilemapCollider2D` + `CompositeCollider2D` | Уже используется в `LevelSceneBaker.cs` |

## 2. Почему профессионалы выбирают LDtk/Tiled, а не «рисуют всё в сцене»

LDtk-витрина ([ldtk.io/showcase](https://ldtk.io/showcase/)) перечисляет коммерческие релизы,
сделанные на LDtk: **Tenjutsu**, **Nuclear Blaze**, **Renaine**, **Tales of Yore**, **Nixie**,
**Cthuloot**, **Chibi Ninja Shino-kun** и др. Это подтверждает: отдельный редактор карт — рабочая
практика для 2D-платформеров/экшенов. Tiled — де-факто стандарт для тайловых игр уже больше
десяти лет; его Terrain Brush и Automapping описаны в официальной документации.

Ключевые причины, по которым индустрия выносит сборку уровней из Unity:

1. **Разделение ответственности.** Левел-дизайнер не трогает сцены/префабы/код; карта — это данные.
   Правки ревьюятся как текст (LDtk JSON/TMX), а не как YAML-сцена Unity.
2. **Скорость итераций.** Отдельный редактор умеет mass-paint, autotile, world-view, undo-history,
   шаблоны/стампы. В Unity Tile Palette каждое изменение требует ручной палитры и слоёв.
3. **Смысловые слои.** IntGrid (LDtk) / terrains (Tiled) позволяют рисовать «твёрдо/платформа/шипы»
   и накладывать визуальные тайлы отдельно — именно так устроен наш геймплей (`#`, `=`, `^`).
4. **Entity-слой с типизированными полями.** Враги/двери/чекпоинты/боссы описываются данными:
   `enemy(kind)`, `door(next, gate)`, `boss(id)` — код спавна один раз, контент добавляется картой.
5. **Импорт в prefab/сцену — автоматический.** Оба импортёра построены на Unity `ScriptedImporter`:
   сохранил карту → Unity переимпортировала; отдельного экспортного шага нет.
6. **Командная работа.** World-файлы и отдельные level-файлы (LDtk «Save levels separately»,
   Tiled world) позволяют параллелить локации и не конфликтовать в одной сцене.

Процедурные/комнатные инструменты (Dungeon Architect, процедурные генераторы, room-based
combinators) решают другую задачу — реплейабельность/рогалик. Для сюжетного souls-like с
**уникальными** локациями и ручным ритмом боёв они дают меньше пользы: уникальность и читаемость
боя важнее вариативности. Мы оставляем их как возможный слой для комнаты испытаний (волны),
но саму арену собираем картой.

## 3. Почему для Puppeteers выбран LDtk

Наша игра уже мыслит «смысловыми» клетками: `#` твёрдое, `=` односторонняя платформа, `^` шипы;
сущности — буквы (`P`, `L`, `D`, `K/R/B`, `a/b/g/d`, `S`, `V`, `G`, `Q`, `W`, `m`). Это **ровно**
модель IntGrid + Entities в LDtk:

- IntGrid `Collisions`: `1 = solid`, `2 = oneway platform`, `3 = hazard` — без привязки к тайлам;
- Entities: `player_spawn`, `enemy(kind)`, `boss(id)`, `checkpoint`, `door(next, gate)`, `playbill(id)`,
  `spotlight`, `curtain`, `trial_gate`, `bow_spot`, `poster(id)` + расширения `trap`, `tutorial_zone`,
  `trial_arena`;
- метаданные уровня — `fieldInstances` (`id`, `name`, `backgroundId`, `cameraSize`, `nextLevel`,
  `musicId`, `hub`), что один-в-один ложится на поля `LevelDef` (`Id`, `NameKey`, `NextLevel`,
  `Background`, `CameraSize`).

Дополнительные плюсы LDtk в нашем контексте:

- **Официальная JSON-схема** [1.5.3](https://ldtk.io/files/JSON_SCHEMA.json) — можно валидировать карты
  в CI/скриптах (мы это сделали: `tools/validate_ldtk.py` использует скачанную схему).
- **Auto-Layer rules** (паттерны/random/perlin) — профессиональный автотайлинг; в этих картах
  визуальные тайлы «предзапечены» детерминированно (см. риски), но правила легко включить в редакторе.
- **Feature-полный импортёр LDtkToUnity** (MIT, OpenUPM): если позже захотим prefab-воркфлоу «из коробки»,
  карты уже совместимы (IntGrid + Entities + Tiles).
- **Лицензия MIT** и бесплатность; контент можно использовать в коммерческом проекте.

Tiled остаётся сильной альтернативой: он старше, у него лучший в классе Terrain Brush и огромная
экосистема, но его объектный слой слабее типизирован (custom properties строками), а IntGrid-абстракции
нет — «смысловые» коллизии пришлось бы кодировать тайлами/свойствами и изобретать конвенции. Для
нашей команды LDtk даёт более чистый контракт «карта → LevelDef/Entity».

**Unity Tilemap** не выбран как авторский инструмент, но остаётся рантайм-форматом: текущий
`LevelSceneBaker` запекает статику в `Grid + Tilemap + TilemapCollider2D + CompositeCollider2D` и
`Prefab`. Мы это сохраняем: LDtk-карта конвертируется в ту же ASCII-геометрию/данные, и бейкинг
работает без переделки (см. `docs/03_UNITY_INTEGRATION.md`).

## 4. Сравнение по скорости/автотайлингу/entity-слою/импорту/лицензии — итог

| Вопрос | Ответ |
|---|---|
| Быстрее всего рисовать геометрию | LDtk IntGrid + Auto-Layer rules; Tiled Terrain Brush — близко |
| Лучший автотайлинг | Tiled Terrains/Wang (зрелее визуально), LDtk Auto-Layer (лучше для геймплей-слоёв) |
| Лучший entity-слой | **LDtk** (типизированные поля, enum, ссылки на сущности) |
| Лучшая Unity-интеграция | У обоих community-импортёры MIT; Unity Tilemap — родная, но не редактор карт |
| Импорт в prefab/сцену | LDtkToUnity / SuperTiled2Unity автоматически; свой загрузчик — тоже вариант (JSON прост) |
| Лицензии | LDtk MIT (редактор+формат), Tiled GPL (редактор), SuperTiled2Unity/LDtkToUnity MIT |
| Риск | версии формата LDtk; но схема и импортёр активны (1.5.3 stable, 1.5.4 preview) |

## 5. Источники

- LDtk: [сайт](https://ldtk.io/), [download (stable 1.5.3)](https://ldtk.io/download/),
  [JSON 1.5.3](https://ldtk.io/json/), [JSON schema 1.5.3](https://ldtk.io/files/JSON_SCHEMA.json),
  [release notes](https://ldtk.io/release-notes/), [showcase](https://ldtk.io/showcase/),
  [GitHub / MIT](https://github.com/deepnight/ldtk), [LICENSE MIT](https://github.com/deepnight/ldtk/blob/master/LICENSE)
- LDtkToUnity: [GitHub](https://github.com/Cammin/LDtkToUnity), [документация](https://cammin.github.io/LDtkToUnity/),
  [package.json 6.12.5](https://github.com/Cammin/LDtkToUnity/blob/master/Assets/LDtkUnity/package.json),
  [LICENSE MIT](https://github.com/Cammin/LDtkToUnity/blob/master/Assets/LDtkUnity/LICENSE.md),
  [OpenUPM](https://openupm.com/packages/com.cammin.ldtkunity/)
- Tiled: [сайт](https://www.mapeditor.org/), [GitHub](https://github.com/mapeditor/tiled),
  [release 1.12.2 (2026-05-27)](https://github.com/mapeditor/tiled/releases/tag/v1.12.2),
  [Terrain Brush docs](https://doc.mapeditor.org/en/stable/manual/terrain/),
  [LICENSE.GPL](https://github.com/mapeditor/tiled/blob/master/LICENSE.GPL)
- SuperTiled2Unity: [GitHub](https://github.com/Seanba/SuperTiled2Unity),
  [документация](https://supertiled2unity.readthedocs.io), [LICENSE MIT](https://github.com/Seanba/SuperTiled2Unity/blob/master/LICENSE)
- Unity: [Tilemap manual](https://docs.unity3d.com/Manual/class-Tilemap.html),
  [ScriptedImporter](https://docs.unity3d.com/Manual/ScriptedImporters.html),
  [Tilemap Extras / RuleTile](https://docs.unity3d.com/Packages/com.unity.2d.tilemap.extras@latest)

# Источники (дата обращения: 2026-12-02)

Внешние факты брались только из перечисленных страниц. Карты/код в этом staging-наборе —
собственная работа; сторонние образцы `.ldtk` в `ref/samples/` используются только как
референс формата (происхождение — официальные примеры LDtk, распространяемые с LDtkToUnity, MIT).

## LDtk

| Что | URL |
|---|---|
| Официальный сайт | https://ldtk.io/ |
| Download (stable 1.5.3; 1.5.4 — preview) | https://ldtk.io/download/ |
| Release notes | https://ldtk.io/release-notes/ |
| JSON format 1.5.3 | https://ldtk.io/json/ |
| **JSON Schema 1.5.3** (используется валидатором) | https://ldtk.io/files/JSON_SCHEMA.json |
| JSON Schema 1.5.4 (preview) | https://ldtk.io/files/next/JSON_SCHEMA.json |
| Showcase игр на LDtk | https://ldtk.io/showcase/ |
| GitHub deepnight/ldtk | https://github.com/deepnight/ldtk |
| LICENSE (MIT) | https://github.com/deepnight/ldtk/blob/master/LICENSE |

## LDtkToUnity (импортёр LDtk → Unity)

| Что | URL |
|---|---|
| GitHub | https://github.com/Cammin/LDtkToUnity |
| Документация | https://cammin.github.io/LDtkToUnity/ |
| package.json (version 6.12.5, min Unity 2019.3) | https://github.com/Cammin/LDtkToUnity/blob/master/Assets/LDtkUnity/package.json |
| LICENSE (MIT) | https://github.com/Cammin/LDtkToUnity/blob/master/Assets/LDtkUnity/LICENSE.md |
| OpenUPM | https://openupm.com/packages/com.cammin.ldtkunity/ |

## Tiled и SuperTiled2Unity

| Что | URL |
|---|---|
| Tiled сайт | https://www.mapeditor.org/ |
| Tiled GitHub | https://github.com/mapeditor/tiled |
| Tiled 1.12.2 release (2026-05-27) | https://github.com/mapeditor/tiled/releases/tag/v1.12.2 |
| Tiled Terrain Brush docs | https://doc.mapeditor.org/en/stable/manual/terrain/ |
| Tiled license (GPL, редактор) | https://github.com/mapeditor/tiled/blob/master/LICENSE.GPL |
| SuperTiled2Unity | https://github.com/Seanba/SuperTiled2Unity |
| SuperTiled2Unity docs | https://supertiled2unity.readthedocs.io |
| SuperTiled2Unity LICENSE (MIT) | https://github.com/Seanba/SuperTiled2Unity/blob/master/LICENSE |

## Unity

| Что | URL |
|---|---|
| Tilemap manual | https://docs.unity3d.com/Manual/class-Tilemap.html |
| ScriptedImporter | https://docs.unity3d.com/Manual/ScriptedImporters.html |
| 2D Tilemap Extras (RuleTile) | https://docs.unity3d.com/Packages/com.unity.2d.tilemap.extras@latest |

## Локальные референсы

- `ref/JSON_SCHEMA_1.5.3.json` — официальная JSON-схема LDtk 1.5.3 (скачана 2026-12-02).
- `ref/JSON_SCHEMA_1.5.4.json` — preview-схема (не используется для валидации карт).
- `ref/samples/Test_file_for_API_showing_all_features.ldtk` — официальный тестовый проект LDtk
  (референс `defs`, полей, слоёв; проверяет, что наш schema-валидатор принимает настоящий файл).
- `ref/samples/Typical_2D_platformer_example.ldtk` — официальный платформерный пример
  (референс `IntGrid`/`AutoLayer`/entity `px`-геометрии).
- `ref/samples/AutoLayers_2_stamps.ldtk` — референс Auto-Layer rules.

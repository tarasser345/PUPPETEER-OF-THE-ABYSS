# Batch 3 references (task-11)

Чистые референсы по одному персонажу для промптов Gemini (Batch 3).
Сгенерировано из Assets/Game/Resources/Art/characters скриптом
Tools/art_redesign/make_batch3_refs.py (детерминированно, Assets не изменяются).

## Спецификация карточек

- 1024×1024 JPG (RGB, quality 95, subsampling 4:4:4), фон — ровный #00FF00.
- Без текста, рамок, теней и подложек — только персонаж на зелёном.
- Источник: characters/<id>/poses/idle.png, если есть (текущий best idle), иначе characters/<id>/body.png.
- Персонаж вырезан по alpha-bbox (alpha > 0), масштабирован LANCZOS (premultiplied alpha)
  до высоты 880 px (ширина ограничена 964 px, чтобы ничего не обрезать),
  центрирован по X; нижняя точка персонажа — y = 974 (margin 50 px до низа).
- Ничего не обрезается: сверху остаётся ~94 px, по бокам — не меньше 30 px.
- Порядок и имена файлов фиксированы; никаких timestamp-полей в выводе.

## Файлы

- hero_reference.jpg — герой (player, poses/idle.png).
- boss_<id>.jpg ×6 — usher, richter, bonnie, puppeteer, black, director.
- enemy_<id>.jpg ×15 — usher, porter, guard, executioner, conductor, violinist,
  chandelier, juggler, strongman, clown, warden, judge, trainee, workshop_apprentice, workshop_doll.
- refs_sheet.jpg — контактный лист всех 22 карточек с подписями.
- refs_manifest.tsv — таблица: файл → группа/id → источник → bbox → масштаб → позиция.
- README.md — этот файл.

## Запуск

    python Tools/art_redesign/make_batch3_refs.py

Скрипт пишет карточки, refs_sheet.jpg, refs_manifest.tsv и печатает проверку
(размер/формат, фон #00FF00, bbox контента, отсутствие обрезки).

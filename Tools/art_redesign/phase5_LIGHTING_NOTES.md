# Phase 5B — свет и финальная арена (task-18)

Image-пасс по P0 Gemini. Pillow/numpy, без Unity/кода. Зона: 4 PNG in-place + 1 новый PNG + Tools/art_redesign/phase5_*.
Бэкапы оригиналов: Tools/art_redesign/phase5_backup/ (в .gitignore, не коммитить).

## 1) Финал: bg_director_arena_gold.png (НОВЫЙ, 2048×1152 RGBA)
- Источник: env/bg_director_arena.png (не изменён) → новый env/bg_director_arena_gold.png.
- Тон: smoothstep-кривая (cutoff 0.032, top 0.90, gamma 1.02): тёмно-коричневый фон уходит в глубокий чёрный; золото/свечи/гало сохранены и подняты (saturation ×1.22, highlights Δ).
- Синие акценты (пламя камина, синие свечи, дым) перекрашены в янтарно-золотые угли: bw=clip((B−R−0.015)/0.12); ember = lum*(1.75, 1.05, 0.42).
- Золотой контровой по ВСЕМ краям кадра (screen, золото (1.0,0.80,0.46)): top 0.50 @ 17% H (power 2.3), bottom 0.30 @ 12% H, left/right 0.34 @ 7.5% W; + тонкая золотая линия 3 px по рамке (top 0.55, sides 0.30, bottom 0.30).
- Метрики: mean lum 37.8 → 31.4; p50 27 → 17; p90 85 → 83; p99 161 → 187; пикселей <8/255: 19% → 39%.
- ВАЖНО (интеграция): в коде пока нет ссылки на bg_director_arena_gold — нужно переключить выбор арены (ParallaxBackdrop/LevelAmbience) на этот путь.
  И: текущая «директорская атмосфера» (directorBlueLight (0.32,0.55,1) intensity 2.4·w, radius 14; shade α .36; mist α .20) красит lit-фон в синий — с золотой ареной это вернёт синеву.
  Для black+gold нужно: blueLight → 0.4–0.8 (или только на персонажей), shade/mist ослабить/сделать тёплыми, оставить золотой halo; либо фон арены unlit. (Код — зона lead.)

## 2) Лёд: bg_ice.png и bg_ice_wide.png (in place; бэкап)
- Маска: эллипс-гауссиана вокруг центрального окна (cx=1024, cy=185, rx=330, ry=310) + вторичный центр арки (cx=1024, cy=560, rx=230, ry=180, вес 0.6); для wide cx += 512.
- Применение: rgb *= 1 − 0.50·mask·smoothstep(0.28,0.73,lum) — только яркие пиксели; оттенок/рисунок не сдвигаются (одинаковый множитель на RGB).
- Метрики (база): ядро (mask>0.55, 8.1% кадра) mean 159.9 → 110.8 (-31%); яркие (lum>0.75) 215.1 → 172.1 (-20%); яркие в ядре -39%; весь кадр 85.8 → 80.4; max 255 → 248.
- bg_ice_wide (3072×1152): та же маска со сдвигом +512 px (центр wide = центр bg_ice; проверено MAD 0.000).

## 3) reception_alcove.png (in place; бэкап)
- Маска: зона стола (x 430–1700, y 730–1024, плавные края) ∪ гауссиана лампы (центр 1405,815; σ 155/160) ∪ ядро лампы (1398,770; σ 66/74).
- Применение: rgb *= 1 − 0.34·mask·smoothstep(0.12,0.50,lum) → темнеют только светлые участки.
- Метрики: зона mean 43.8 → 38.5 (-12%); яркие (>0.45) в зоне -33%; лампа -19%; max в зоне 203 → 158; лицо Кристиана 65.3 → 65.3 (-0.01%, маска max 0.0061).
- Alpha-канал не изменялся (побайтно).

## 4) tiles/corridor/top.png (in place; бэкап)
- Верхняя светлая грань: rows 0–7 пересобраны по старой яркостной текстуре в более яркий/толстый градиент (светло-кремовый → золото); было 5 px до 248,208,151.
- Тень под гранью: rows 8–11 ×0.55 (глубже). Фриз rows 12–31: контраст ×1.45 вокруг 65-го перцентиля строки.
- Alpha не менялась; ширина 256/тайлинг сохранён. Seam LR 10.48 → 13.95 (adjacent 6.61 → 8.09); mean lum 44.9 → 47.4; rim mean 213 → 193.
- Шов остаётся в масштабе исходного шума (seam/adjacent 1.58 → 1.72) — проверено тайлингом ×2 на 4× zoom: стык не читается. На 1600×900 (1 юнит ≈ 62.5 px) светлая грань ≈ 2 px (было ≈ 1.2 px).

## Файлы
- Assets/Game/Resources/Art/env/bg_director_arena_gold.png  (NEW)
- Assets/Game/Resources/Art/env/bg_ice.png, bg_ice_wide.png  (in place)
- Assets/Game/Resources/Art/env/reception_alcove.png  (in place)
- Assets/Game/Resources/Art/env/tiles/corridor/top.png  (in place)
- Tools/art_redesign/phase5_lighting_pass.py — генератор (детерминированный; читает оригиналы из phase5_backup)
- Tools/art_redesign/phase5_lighting_preview.jpg — контакт-лист before|after (4 блока)
- Tools/art_redesign/phase5_ice_hotspot_zoom.jpg — Лёд 1:1 before|after
- Tools/art_redesign/phase5_lighting_manifest.json — sha256/статы/параметры
- Tools/art_redesign/phase5_backup/ — оригиналы (local only, .gitignore)

## Восстановление / повтор
- Вернуть оригиналы: скопировать Tools/art_redesign/phase5_backup/<name> обратно (bg_ice.png, bg_ice_wide.png, reception_alcove.png, corridor_top.png → tiles/corridor/top.png).
- Пересоздать: python Tools/art_redesign/phase5_lighting_pass.py (in-place файлы всегда строятся из бэкапа → идемпотентно).
- .meta не менялись; размеры/режимы PNG сохранены (bg_ice RGB 2048×1152, bg_ice_wide RGB 3072×1152, reception RGBA 2048×1024, top RGBA 256×64).
- Новый bg_director_arena_gold.png получит .meta от Unity при импорте (ArtImporter: Sprite, PPU 256, max 2048 — размер 2048×1152 проходит).


# NANOBANANA PROMPTS — ресепшн Кристиана (Фойе)

**Проект:** Puppeteers of the Abyss
**Задача:** промпты для **Nano Banana 2** (техническое имя — **Gemini 3.1 Flash Image**) под полную замену ресепшн-уголка в Фойе.
**Этап:** подготовка. На этом этапе **ничего не генерируется**: файл содержит готовые промпты, настройки и порядок действий.
**Связанные документы:** `RECEPTION_BRIEF.md` (концепция/интеграция), `prompt_card.md` (короткий копипаст), `composition_guide.png` (зоны).

---

## 0. Модель: что важно знать до генерации

| Факт | Значение | Следствие для промптов |
|---|---|---|
| Nano Banana 2 = Gemini 3.1 Flash Image | выпуск 26–27.02.2026; «Pro-level качество на Flash-скорости» | берём NB2; Nano Banana Pro тоже подойдёт (см. примечание ниже) |
| Разрешения | 512 / 1K / 2K / 4K | черновики — 2K; финал — 4K |
| Аспекты | 1:1, 2:3, 3:2, 3:4, 4:3, 4:5, 5:4, 9:16, 16:9, 21:9 (в док. также 1:4/4:1/1:8/8:1) | **2:1 нет**; генерируем 16:9 и кадрируем до 2:1 |
| Референсы | до 14 изображений | 2–4 референса на генерацию, не больше |
| Текст | модель очень сильна в тексте | **активно подавляем**: blank paper, blank brass plates, no lettering |
| Negative prompt | отдельного параметра negative prompt у Gemini-модели нет; Google рекомендует позитивные формулировки | в промпте — позитивные «blank/empty» + короткий AVOID-блок как страховка |
| Seed | в первой стороне (Gemini app/API) seed не документирован, результат недетерминирован; сторонние хосты иногда дают seed с «best effort» | повторяемость = фиксированный промпт + фиксированные референсы + сохранение выбранного результата; не обещать точный re-roll |
| Водяной знак | SynthID (невидимый) | в промпте просим без видимых watermark/подписей; визуально проверяем |

> **Если в интерфейсе заказчика модель называется «Nano Banana Pro»** — промпты подходят без изменений. Pro также умеет 4K, 14 референсов и 16:9/21:9; разница в скорости/цене. Если доступна «Nano Banana 2.1» — тоже используем, промпты совместимы.

Источники (проверено 2026-12-03):

- Google Cloud Blog: [Bringing Nano Banana 2 to enterprise](https://cloud.google.com/blog/products/ai-machine-learning/bringing-nano-banana-2-to-enterprise) (27.02.2026).
- Google Blog: [Nano Banana 2: How developers can use the new AI image model](https://blog.google/innovation-and-ai/technology/developers-tools/build-with-nano-banana-2/) (26.02.2026).
- Replicate: [Nano Banana 2 model card](https://replicate.com/google/nano-banana-2/readme) — аспекты, 512/1K/2K/4K, 14 референсов.
- Google Cloud docs: [Gemini 3.1 Flash Image (Nano Banana 2)](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/3-1-flash-image?hl=en) — технические спецификации.
- Google AI for Developers: [Image generation](https://ai.google.dev/gemini-api/docs/image-generation) — параметры, аспекты, разрешения.
- Google Cloud Blog: [The ultimate Nano Banana prompting guide](https://cloud.google.com/blog/products/ai-machine-learning/ultimate-prompting-guide-for-nano-banana?hl=en) (05.03.2026) — структура промпта, позитивные формулировки, камера/свет.
- Google Blog: [7 tips to get the most out of Nano Banana Pro](https://blog.google/products-and-platforms/products/gemini/prompting-tips-nano-banana-pro/) — subject/location, composition/aspect, camera, lighting, format.

---

## 1. Что генерировать и в каком порядке

Рекомендуемая цепочка (вариант B — основной):

| № | ID | Что | Промпт | Аспект/разрешение | Референсы | Кол-во кандидатов |
|---|---|---|---|---|---|---|
| 1 | **B1** | Фон: стена, рамы, полки, маски, граммофон, свет, пол; без стойки и фигур | § 4 | 16:9, 2K (черновик) | 0–3: `painted_foyer`, `posters/kris_torn`, `trophies/book_cover` | 2–3 |
| 2 | **B1-fix** | Доводка выбранного B1 (текст/перспектива/палитра) | § 4.3 | как B1 | B1 + правка | 1–2 |
| 3 | **B2** | Передняя стойка: дуб, латунь, звонок, касса, счёты, книга, свеча, кот; alpha/green | § 5 | 16:9, 2K | B1 (обязательно) + `trophies/book_cover` | 2–3 |
| 4 | **B2-alpha** | Кеинг/доводка альфы (не генерация, пост-обработка) | § 5.4 | — | — | — |
| 5 | **C** | Крупный план уголка для меню/промо (опционально) | § 7 | 16:9, 2K | B1 (или B1+B2) | 1–2 |
| 6 | **A** | Fallback: единый фон со стойкой | § 6 | 16:9, 2K | те же, что B1 | 1–2 (только если B не сходится) |
| 7 | **P** | Опциональный проп-пак (маски/звонок/программки на green) | § 8 | 1:1 или 4:3, 1K/2K | `posters/*`, `trophies/*` | 1 |

**Итого:** 6–12 генераций на полный цикл; обязательный минимум — 2–3 B1 + 2–3 B2. Сначала утверждаем **композицию по `composition_guide.png`** (без генераций), затем B1, затем B2.

Порядок важен: B2 генерируется **по принятому B1**, чтобы свет/палитра/зерно совпали. Не генерировать B1 и B2 одновременно «вслепую».

---

## 2. Разрешение, аспект, кроп (обоснование)

### 2.1. Почему 16:9 → 2:1

- Финальный игровой сет — **12×6 мировых юнитов = 2:1**; верх `y = 8` совпадает с мезонином, низ `y = 2` — с полом (см. `RECEPTION_BRIEF.md`, 4.3–4.5).
- **2:1 отсутствует** в списке поддерживаемых аспектов Nano Banana 2 (стандартный набор 1:1…21:9). Поэтому генерируем **16:9**, а затем кадрируем до 2:1.
- 16:9 даёт запас по высоте: верх — тёмный потолок мезонина, низ — тёмный пол; кроп безопасен, если держать смысловые объекты в центральной 2:1-полосе.

### 2.2. Пиксельная математика

| Этап | 2K-черновик | 4K-финал |
|---|---|---|
| Генерация 16:9 | ≈2048×1152 | ≈4096×2304 |
| Кроп до 2:1 | 2048×1024 (снять по 64 px сверху/снизу) | 4096×2048 (снять по 128 px сверху/снизу) |
| Даунскейл в игру | 2048×1024 (уже целевой) | 2048×1024 Lanczos |
| PPU в игре | 2048 / 12 = **170.67** | — |

> `ArtImporter` в проекте ставит `maxTextureSize = 2048`, поэтому финальная текстура — **не больше 2048 по длинной стороне**. 4K-кроп храним как мастер в staging, в `Assets` кладём 2048×1024 (это задача интеграции, не этого этапа).

### 2.3. Безопасные зоны

- **5% (≈100 px)** от каждого края финального 2048×1024 — не размещать важные детали (края растворяются в фойе / уходят под платформы).
- **8% сверху и 8% снизу** 16:9-кадра — потенциальный кроп; там только тёмный потолок/пол.
- Центральная **2:1** полоса 16:9 — весь смысл; всё, что должно остаться, — внутри неё.
- **Нижние 18% экрана** — зона UI-подсказки/действий; в игровом кадре там не должно быть фокусных объектов (в мировой раскладке это ниже линии пола).

### 2.4. Если хост отдаёт только 1K

1K достаточно, чтобы проверить **композицию**, но не для финала: мелкие латунные детали и пыль «замылятся». Финальную версию генерировать в 2K или 4K. Если 4K недоступен — 2K + кроп 2048×1024 является минимально приемлемым игровым ассетом.

---

## 3. Общий стиль, палитра и анти-текст (вставлять в каждый промпт)

### 3.1. STYLE BLOCK (EN) — вставлять дословно

```text
STYLE: a finished hand-painted 2D side-view game environment illustration for a dark fairy-tale souls-like platformer; oil and gouache on canvas, visible brushwork, dry-brush scumbling, linen canvas grain, subtle craquelure, matte finish; fine dark-brown ink contour only on key props (picture frames, masks, gramophone, lamps, bell, cash register), soft painterly edges in the background; Belle Époque abandoned puppet-theatre aesthetic, melancholic and quietly eerie, once-grand now dusty; strictly flat 2D, orthographic side elevation, camera perfectly level and straight-on, vertical and horizontal lines parallel to the image edges, no perspective, no vanishing point, no isometric, no top-down, no 3/4 view, no camera tilt, no lens effects; no photographic realism, no 3D render, no cel-shading, no vector art, no cartoon style.
PALETTE: wine #6E2430, deep wine #4A1622, antique gold #B08A3E, warm brass highlight #C9A45C, candlelight #FFE3B0, amber #E0A45C, ivory porcelain #EFE6D6, bone #D9CDB8, dust grey-brown #8C8173, soot #0A0C10, deep blue-black #12161F, muted patina #4E6B5E; no pure white, no pure black, no neon, no high saturation; limited palette, warm key light against cool dusty shadows.
LIGHT: one warm key light from the upper left, as if from a soot-blackened brass wall lamp with candles; soft amber pool on the central wall and counter, gentle falloff into dusty blue-grey darkness at the edges; tiny soft candle halos, no lens flare, no bloom, no harsh shadows; thin volumetric dust in the light.
TEXTURE/WERA: dust, cobwebs in corners, candle soot, chipped gilding, worn dark oak, fingerprints on brass, faded velvet, foxed paper, scratches, moth holes, tiny ash specks; everything aged, nothing new or clean.
TEXT RULE: all paper, playbills, programmes, ledgers and brass plates are blank or covered with illegible abstract marks; absolutely no readable words, letters, numbers, typography, calligraphy, logos, captions, signatures or watermarks anywhere in the image.
```

### 3.2. Палитра — якоря для промпта

| Роль | HEX |
|---|---|
| Вино | `#6E2430` |
| Вино тёмное | `#4A1622` |
| Золото | `#B08A3E` |
| Латунь светлая | `#C9A45C` |
| Свеча | `#FFE3B0` |
| Янтарь | `#E0A45C` |
| Слоновая кость | `#EFE6D6` |
| Кость | `#D9CDB8` |
| Пыль | `#8C8173` |
| Сажа | `#0A0C10` |
| Глубина | `#12161F` |
| Патина | `#4E6B5E` |

### 3.3. Как бороться с текстом

Nano Banana 2 отлично рисует текст — и будет его добавлять, если дать повод. Правила:

1. Не писать в промпте «вывеска с надписью…», «афиша с именем…», «табличка ОТКРЫТО». Только **blank / empty / removed lettering / abstract marks**.
2. Позитивные формулировки: `blank aged paper`, `polished blank brass plates`, `the sign board is empty, its lettering removed long ago`, `programmes tied with ribbon, covers blank`.
3. Короткий AVOID-блок — в конце промпта (см. 3.4). Он не заменяет позитивные формулировки, а страхует.
4. Если текст всё же появился — **не перегенерировать с нуля**, а сделать edit-запрос (см. 9.2). Модель хорошо убирает надписи, сохраняя остальное.
5. Не просить «текст нечитаемый»: модель может нарисовать псевдобуквы. Просить **blank**.

### 3.4. AVOID-блок (EN) — в конец каждого промпта

```text
AVOID: any text, lettering, words, numbers, typography, labels, captions, signage copy, logos, signatures, watermarks, UI, borders, frames around the image; any people, human figures, characters, puppets, hands, animals, silhouettes of figures; any perspective, 3D, isometric, top-down, tilted horizon, fisheye, depth of field, photographic realism, neon colours, oversaturation, pure white or pure black areas, modern objects, electric lights, snow, rain, blood, gore; any hard rectangular seam or visible edge of the artwork.
```

> В Gemini-модели нет отдельного negative prompt. Этот блок — часть промпта; официальный гайд Google советует **позитивные** формулировки, поэтому основной вес — на `blank/empty`, а AVOID — страховка. Если хост всё же поддерживает negative prompt (сторонние обёртки), можно продублировать туда.

---

## 4. Промпт B1 — ФОН (основной, рекомендуемый)

**Назначение:** живописный фон уголка: стена, рамы, полки, маски, граммофон, лампы, пол; **без стойки, без фигур**. Передняя стойка и Кристиан будут отдельными слоями.

**Настройки:**

- Модель: Nano Banana 2 (Gemini 3.1 Flash Image) или Nano Banana Pro.
- Аспект: **16:9**; разрешение: **2K** (черновик) → **4K** (финал).
- Изображений: 1 на запрос; сделать 2–3 кандидата.
- Референсы (опционально, на 2-й итерации, если стиль/палитра уезжают): `env/painted_foyer.png` — общая палитра и дымка; `posters/kris_torn.png` — характер живописи/контура; `trophies/book_cover.png` — золото/латунь/фактура. Не добавлять больше 3–4, чтобы модель не начала копировать их композицию. **`reference_ingame.png` как стилевой референс не использовать** (см. 10.2).
- Не прикладывать `composition_guide.png` — там текст и аннотации; модель может их нарисовать.

### 4.1. Prompt B1 (полный, копировать целиком)

```text
A hand-painted 2D side-view background plate of the reception nook in an abandoned Belle Époque puppet theatre, for a side-scrolling dark fairy-tale souls-like platformer. The set is an empty alcove tucked under a heavy mezzanine landing, seen in a flat orthographic elevation from the side: the camera is perfectly level and straight-on, at the height of a person standing on the floor; all vertical and horizontal lines stay parallel to the image edges; no perspective, no vanishing point, no tilt, no top-down, no isometric, no 3/4 view. The composition is a theatre set painted on canvas, not a photograph.

PRODUCTION INTENT: this is a background plate only. The lower central part of the image is intentionally quiet, unoccupied dark wall and floor, because a separate painted reception desk and a seated character will be composited there later in the game; do not paint any person, puppet, figure, hands, animal, or seated character anywhere. All paper, playbills, programmes, ledgers and brass nameplates are blank or covered with illegible abstract marks; there are no readable words, letters, numbers, signs, captions or watermarks anywhere.

THE SET: a forgotten theatre foyer at night. A wide wall of faded burgundy damask wallpaper, bleached to dusty rose-brown, with dark oak wainscoting, soot stains, watermarks, peeling paint, fine cobwebs and a century of dust. At the very top of the image hangs the underside of a heavy painted wooden mezzanine landing with carved beams and a narrow dark-red velvet valance in deep shadow; a strip of chipped gilded moulding runs across the upper wall. The left third of the image is a tall dark archway half-lost in smoky blue-grey haze, with a cloakroom counter, brass ticket hooks, a brass key rack with a dozen antique keys on hooks, a heavy brass coat rack with empty hangers, a faded velvet queue rope on brass stanchions, a stack of old luggage and hat boxes; the left edge dissolves into dark foyer arches with a soft painterly falloff, no hard border. The right third holds a black-lacquered side cabinet with a large brass gramophone horn, a dusty stack of shellac records, a glass bell jar, one porcelain mask on a wooden stand, and a tall case clock sinking into shadow; the right edge also dissolves into the dark foyer, no hard border.

THE CENTRAL WALL: three empty gilded playbill frames hang in a row across the upper middle wall, each a vertical 3:4 rectangle with chipped carved gold-leaf mouldings and a dark aged backing of blank foxed paper; under each frame is a small polished brass nameplate, completely blank. Between the frames hang four antique porcelain masks on thin dark strings — expressionless, cracked, ivory-coloured, with empty dark eye sockets and no smile, chipped edges and dust in the cracks. To the left of the frames a narrow dark wooden shelf holds a neat stack of blank programme booklets tied with a faded ribbon, a glass jar of old ticket stubs, and two more porcelain masks resting on small wooden stands; on the right, another narrow shelf holds a row of worn leather-bound ledgers and a brass inkwell. Flanking the quiet central bay, at about one third of the wall height, two narrow empty display shelves with carved wooden brackets and blank brass label strips beneath them wait for a small collection of curiosities; leave both shelves empty. Centered above the three frames hangs a long blank wooden sign board with carved edges, its lettering removed long ago, the face scuffed and dusty and polished blank; a soot-blackened brass wall lamp with three candle flames burns to its left, casting a warm amber glow and a soft smoky halo; a matching lamp on the right is almost dead, with one guttering candle.

THE FLOOR: below, a worn dark oak parquet floor with a strip of old wine-red carpet, its gold border frayed and faded; dust drifts in the corners; a thin brass foot rail runs along the bottom edge. The low foreground is a calm dark band with a soft contact shadow, because the foreground desk will be composited there later; no counter, no furniture, no figures in the lower centre.

LIGHTING AND ATMOSPHERE: warm candle-and-lamp key light from the upper left, amber #E0A45C and candlelight #FFE3B0 highlights; cool dusty blue-grey ambient haze in the recesses and at the edges; deep soot-black #0A0C10 shadows; thin volumetric dusty light shafts; the palette is limited to wine #6E2430, deep wine #4A1622, antique gold #B08A3E, warm brass #C9A45C, ivory #EFE6D6, bone #D9CDB8, dust grey-brown #8C8173, soot #0A0C10 and deep #12161F; no saturated colours, no pure white, no pure black. Rich painterly value range, dark but readable, with a clear focal pool of warm light on the central frames and masks.

STYLE: a finished hand-painted 2D side-view game environment illustration; oil and gouache on canvas, visible brushwork, dry-brush scumbling, linen canvas grain, subtle craquelure, matte finish; fine dark-brown ink contour only on key props (frames, masks, gramophone, lamps, mouldings), soft painterly edges in the background; Belle Époque abandoned puppet-theatre aesthetic, melancholic, intimate, quietly eerie, once-grand and now dusty; strictly flat 2D, orthographic side elevation, no perspective, no isometric, no 3/4 view, no top-down; no photographic realism, no 3D render, no cel-shading, no vector art, no cartoon style.

COMPOSITION: wide 16:9 horizontal composition, designed so that the whole set survives a centre crop to 2:1 (the outer ~6% at the top and bottom will be cropped). Keep all important objects inside the central 2:1 band. Three frames evenly spaced in the upper middle; the blank sign board centred above them; the warm focal pool behind the frames; the left and right thirds fall away into shadow. The lower central band, about 55% of the width and 22% of the height above the floor, stays calm and empty for the composited desk and character. No important object within 5% of any edge. Gentle dark vignette at the corners, edges soft and painted so they can blend into a dark foyer wall; no rectangular border, no frame around the image, no cut-out look.

MATERIALS AND WEAR: dust, cobwebs, candle soot, chipped gilding, worn wood, fingerprint smudges on brass, faded velvet, foxed blank paper, tiny scratches, occasional moth holes; nothing clean or new; no bright metal specular highlights, only soft warm glints.

AVOID: any text, lettering, words, numbers, typography, labels, captions, signage copy, logos, signatures, watermarks, UI, borders, frames around the image; any people, human figures, characters, puppets, hands, animals, silhouettes of figures; any perspective, 3D, isometric, top-down, tilted horizon, fisheye, depth of field, photographic realism, neon colours, oversaturation, pure white or pure black areas, modern objects, electric lights, snow, rain, blood, gore; any hard rectangular seam or visible edge of the artwork.
```

### 4.2. Что должно получиться (признаки годного B1)

- Ни одной читаемой буквы/цифры/логотипа.
- Чётко читаются: три пустые рамы 3:4, пустая вывеска сверху, полки, маски на нитях, граммофон справа, тёплые лампы, арки/гардероб слева.
- Центр нижней части — спокойная тёмная стена/пол (для стойки и Кристиана).
- Края мягкие, без прямоугольного шва; верх тёмный (уйдёт под мезонин/кроп); низ — тёмный пол.
- Палитра вино/золото/сажа/пыль; никакого неона, «мультяшности» или 3D.
- Композиция выглядит как **side-view theatre set**, а не как постер/концепт-арт с перспективой.

### 4.3. Follow-up правки для B1 (в том же диалоге)

```text
Keep everything in the image exactly the same, but remove every letter, word, number and symbol from all paper, frames, programmes and brass plates; replace them with blank aged paper and polished blank brass. Do not change the composition, palette, lighting or brushwork.
```

```text
Repaint this as a strictly flat 2D orthographic side-view game background with no perspective: make every vertical and horizontal architectural line parallel to the image edges, remove any 3D depth or vanishing point, keep the same layout and palette.
```

```text
Keep everything the same, but push the palette toward muted wine #6E2430, antique gold #B08A3E, ivory #EFE6D6 and soot #0A0C10; reduce saturation and add dust and fine canvas grain.
```

---

## 5. Промпт B2 — ПЕРЕДНЯЯ СТОЙКА (отдельный слой, alpha/green)

**Назначение:** дубовая стойка регистрации с латунной кромкой и реквизитом — передний слой, который перекрывает нижнюю часть Кристиана. Сортировка `Enemy + 1`.

**Настройки:**

- Аспект: **16:9**, разрешение **2K** (черновик) → **4K** (финал); тот же кроп 2:1.
- Референс: **принятый B1** (обязательно) — чтобы совпали палитра, свет, зерно. Можно добавить `trophies/book_cover.png`.
- Фон: **плоский хроматический зелёный `#00FF00`** (если хост умеет прозрачный PNG — использовать прозрачный; если нет — зелёный и кеинг).
- Стойка должна занимать ту же зону, что в `composition_guide.png`: центр по X, верх столешницы ≈26% от низа 16:9-кадра (≈1.35 юнита над полом), стойка в ширину ≈60% кадра.

### 5.1. Prompt B2 (полный, копировать целиком)

```text
A hand-painted 2D side-view game prop layer: a massive old theatre reception desk, isolated and ready to be composited in front of a painted background in a side-scrolling dark fairy-tale souls-like platformer. Strictly flat 2D, orthographic side elevation, camera perfectly level and straight-on; the desk front faces the viewer perfectly flat, only a narrow polished top lip is visible, no perspective, no vanishing point, no 3/4 view, no top-down, no isometric, no camera tilt. The desk runs horizontally across the image and is completely isolated on a perfectly flat solid chroma-key green background (#00FF00) with no floor, no wall, no shadow cast on the green, no other objects, no gradients and no texture in the green.

THE DESK: a long, heavy, dark oak reception counter from a Belle Époque theatre box office, about five times as wide as it is tall; worn carved front panels with faded gilded moulding, a polished narrow top lip with a brass edge trim, a thin brass foot rail near the floor, small turned wooden feet, dusty corners, scratches, cigarette burns and chipped varnish. The desk occupies the central 60% of the canvas width, centred horizontally; its top edge sits about 26% up from the bottom of the 16:9 frame; the front of the desk reaches the bottom of the canvas; the area above the desk is empty green.

ON THE DESKTOP: a polished brass service bell on the left third; a small open ledger with blank aged pages; a brass inkwell and a quill; a short stack of blank theatre programmes tied with a ribbon; a small empty wooden book lectern angled toward the viewer at the left of the desktop; a heavy brass cash register with a crank and worn keys in the right third; a wooden abacus with ivory beads; a single candle in a brass holder with a soft warm flame and a drip tray; a dusty leather blotter; a small black cat lying on the far right of the desktop, a calm silhouette with two tiny warm gold eyes and no cartoon expression. Keep the desktop centre quiet and mostly clear: a seated character will be composited behind the desk, so do not paint a character, hands, arms, a torso or any figure; no chair, no stool. All keys, ledgers, programmes, register plates and desk brass are blank or covered with illegible abstract marks: absolutely no readable words, letters, numbers, typography, logos, signatures or watermarks.

STYLE AND LIGHT: match the attached background painting exactly in palette, lighting direction, brushwork and canvas texture. Warm candle-and-lamp key light from the upper left; amber #E0A45C and candlelight #FFE3B0 highlights on brass; wine #6E2430 and deep wine #4A1622 in the carved recesses; antique gold #B08A3E and warm brass #C9A45C gilding; ivory #EFE6D6 paper; soot #0A0C10 deep shadows; dust grey-brown #8C8173 dust; no pure white, no pure black, no neon, no oversaturation. Hand-painted oil and gouache look, visible brushwork, dry-brush texture, linen grain, subtle craquelure, fine dark-brown ink contour on the key props, soft painterly edges; matte finish; no photographic realism, no 3D render, no cel-shading, no vector art, no cartoon style. Everything aged, dusty and worn; no clean glossy new metal.

CONSISTENCY: the horizon/top edge of the desk must be perfectly horizontal and aligned with the 26% guideline; the desk belongs to the same room as the attached background; same warm dust in the air, same gilding wear, same brushwork scale; a soft contact shadow under the desk on the desk itself only, nothing on the green background.

AVOID: any text, lettering, words, numbers, typography, labels, logos, signatures, watermarks; any people, characters, puppets, hands, arms, figures; any perspective, 3D, isometric, top-down, tilted horizon, photographic realism, neon colours, oversaturation; any background scenery, floor, wall, shadow on the green background, green spill on the brass; any hard cut-out halo around the desk.
```

### 5.2. Если хост умеет прозрачный PNG

Заменить абзац про фон на:

```text
The desk is isolated on a fully transparent background (PNG with alpha), with no floor, no wall, no background scenery and no cast shadow on the background; only the desk itself and a soft contact shadow on its own front panels.
```

### 5.3. Признаки годного B2

- Верх столешницы — идеально горизонтальная линия; стойка по центру, ширина ~60% кадра.
- Центр столешницы пуст (под Кристиана), реквизит сгруппирован по краям.
- Палитра/свет/зерно совпадают с B1; латунь тёплая, без «жёлтой заливки».
- Зелёный фон равномерный, без теней и градиентов; по краю стойки нет зелёной каймы.
- Нет текста, фигур, рук; кот — чёрный силуэт с золотыми глазами, без мультяшности.
- Нет перспективы: фасад стойки плоский, виден только узкий верхний срез.

### 5.4. Пост-обработка слоя (staging, не в игре)

1. Кроп 16:9 → 2:1 (как B1), привести к 2048×1024.
2. Хромакей `#00FF00` → альфа: допуск 30–60, мягкий матт 1–2 px, despill зелёного на латуни (уменьшить G-канал в полупрозрачных пикселях).
3. Убрать случайные зелёные пиксели и «мусор»; проверить, что контактная тень осталась только на самой стойке.
4. Сверить с B1: наложить слои, проверить линию столешницы (y = 1.35 юнита от пола = 22.5% высоты 2:1-кадра), совпадение света и зерна.
5. Сохранить `reception_desk_src.png` (2048×1024 RGBA) как мастер для интеграции.

---

## 6. Промпт A — единый фон со стойкой (fallback)

**Назначение:** один живописный холст, где стойка уже врисована. Кристиан рисуется поверх; чтобы его низ не «лежал» на столешнице, на интеграции нужен масочный/обрезанный спрайт NPC (или новая seated-версия). Использовать только если B не сходится по слоям.

**Настройки:** 16:9, 2K/4K, 1–2 кандидата; те же референсы, что B1.

```text
A hand-painted 2D side-view game background of the reception nook in an abandoned Belle Époque puppet theatre, for a side-scrolling dark fairy-tale souls-like platformer. The set is an alcove under a heavy mezzanine landing, seen in a flat orthographic elevation from the side: camera perfectly level and straight-on, all vertical and horizontal lines parallel to the image edges, no perspective, no vanishing point, no 3/4 view, no top-down, no isometric, no tilt. Flat 2D theatre set, not a photograph.

THE SET: a forgotten foyer at night. Faded burgundy damask wallpaper bleached to dusty rose-brown, dark oak wainscoting, soot stains, watermarks, peeling paint, fine cobwebs, a century of dust. At the top, the underside of a heavy painted wooden mezzanine with carved beams and a dark red velvet valance in shadow; a strip of chipped gilded moulding across the upper wall. Left third: a tall dark archway in smoky blue-grey haze, a cloakroom counter, brass ticket hooks, a brass key rack with a dozen antique keys, a heavy coat rack with empty hangers, a velvet queue rope on brass stanchions, old luggage; the left edge dissolves into dark foyer arches, no hard border. Right third: a black-lacquered side cabinet with a large brass gramophone horn, a stack of shellac records, a glass bell jar, a porcelain mask on a stand, a tall case clock in shadow; the right edge dissolves into darkness.

THE RECEPTION DESK (part of the painting, lower centre): a long heavy dark oak reception counter with worn carved front panels, faded gilded moulding, a polished narrow top lip with brass edge trim, a thin brass foot rail, small turned feet; on the desktop a polished brass service bell, an open ledger with blank aged pages, a brass inkwell and quill, a short stack of blank programmes tied with ribbon, a brass cash register with a crank, a wooden abacus with ivory beads, a single candle in a brass holder with a soft warm flame, a dusty leather blotter, an empty wooden book lectern angled toward the viewer at the left of the desktop, and a calm black cat with two tiny warm gold eyes lying on the far right of the desktop. Behind the counter, the centre of the wall is quiet and unoccupied: do not paint any person, puppet, seated figure, hands, arms or character; this area is reserved for a character composited later. All paper, programmes, ledgers, register plates and brass nameplates are blank or covered with illegible abstract marks; no readable words, letters, numbers, typography, logos, signatures or watermarks anywhere.

CENTRAL WALL: three empty gilded playbill frames in a row above the desk, vertical 3:4 rectangles with chipped carved gold-leaf mouldings and dark aged backing of blank foxed paper; under each, a small polished blank brass nameplate. Between the frames, four antique porcelain masks hang on thin dark strings: expressionless, cracked, ivory-coloured, empty dark eye sockets, no smile, chipped edges. Narrow dark wooden shelves beside the frames hold blank programmes tied with faded ribbon, a glass jar of ticket stubs, two porcelain masks on stands, worn leather ledgers and a brass inkwell. Flanking the quiet central bay at about one third of the wall height, two narrow empty display shelves with carved brackets and blank brass label strips wait for a small collection of curiosities; leave them empty. Centered above the frames: a long blank wooden sign board with carved edges, its lettering removed long ago, scuffed and dusty; a soot-blackened brass wall lamp with three candles to its left casts a warm amber glow; a second lamp on the right is almost dead.

FLOOR: worn dark oak parquet with a strip of old wine-red carpet, frayed gold border, dust in the corners, a thin brass foot rail along the bottom edge.

LIGHTING AND PALETTE: warm candle-and-lamp key light from the upper left; amber #E0A45C and candlelight #FFE3B0 highlights; cool dusty blue-grey haze in the recesses; deep soot #0A0C10 shadows; thin volumetric dust shafts; wine #6E2430, deep wine #4A1622, antique gold #B08A3E, warm brass #C9A45C, ivory #EFE6D6, bone #D9CDB8, dust grey-brown #8C8173; no pure white, no pure black, no neon, no oversaturation.

STYLE: finished hand-painted 2D side-view game environment; oil and gouache on canvas, visible brushwork, dry-brush scumbling, linen grain, subtle craquelure, matte finish; fine dark-brown ink contour only on key props; soft painterly edges in the background; Belle Époque abandoned puppet-theatre mood, melancholic and quietly eerie; strictly flat 2D, orthographic side elevation, no perspective, no isometric, no 3/4 view, no top-down; no photographic realism, no 3D render, no cel-shading, no vector art, no cartoon style.

COMPOSITION: wide 16:9, designed to survive a centre crop to 2:1 (outer ~6% top/bottom expendable); the desk horizontal band sits in the lower quarter, its top edge about 24% up from the bottom of the 16:9 frame; the character zone behind the desk centre stays quiet and dark; three frames evenly spaced above; blank sign centred above them; focal warm pool behind the frames; left and right thirds fall into shadow; no important object within 5% of any edge; gentle dark vignette, soft painted edges that can blend into a dark foyer wall; no border, no rectangular frame, no cut-out look.

MATERIALS AND WEAR: dust, cobwebs, candle soot, chipped gilding, worn wood, fingerprints on brass, faded velvet, foxed blank paper, scratches, moth holes; nothing clean or new; soft warm glints only, no harsh metal highlights.

AVOID: any text, lettering, words, numbers, typography, labels, captions, logos, signatures, watermarks, UI, borders, frames around the image; any people, human figures, characters, puppets, hands, silhouettes of figures; any perspective, 3D, isometric, top-down, tilted horizon, photographic realism, neon colours, oversaturation, pure white or black areas, modern objects, electric lights, snow, rain, blood, gore; any hard rectangular seam or visible edge of the artwork.
```

---

## 7. Промпт C — крупный план уголка (меню/промо, опционально)

**Назначение:** насыщенный натюрморт для фона меню Кристиана, презентации заказчику, возможного key art. Не игровой задник.

**Настройки:** 16:9, 2K/4K, 1–2 кандидата; референс — принятый B1 (стиль/свет/палитра); кроп под UI (3:2 из 16:9) — на этапе интеграции UI.

```text
A hand-painted 2D close-up still-life of the reception desk corner in an abandoned Belle Époque puppet theatre, cinematic and intimate, for the menu screen of a dark fairy-tale souls-like game. Strictly flat 2D side view, orthographic, camera perfectly level and straight-on, no perspective, no vanishing point, no 3/4 view, no top-down, no tilt; a theatre set painted on canvas, not a photograph.

THE SCENE: a tight crop of the dark oak reception counter with worn carved panels and faded gilded moulding, a narrow polished top lip and a brass edge trim. On the desktop in the foreground: a polished brass service bell, an open ledger with blank aged pages, a brass inkwell and quill, a short stack of programmes tied with a faded ribbon, a wooden abacus with ivory beads, a brass cash register with a crank and worn keys, a single candle in a brass holder with a warm guttering flame, a dusty leather blotter, and a calm black cat with two tiny warm gold eyes lying on the far right. Behind the desk on the wall: a gilded empty playbill frame with blank foxed paper and a blank brass nameplate; below it, two antique porcelain masks hanging on thin dark strings, expressionless, cracked, ivory, empty dark eye sockets, no smile. To the right, the big brass horn of a gramophone on a black-lacquered cabinet, a stack of shellac records and a glass bell jar. Dust motes in the warm light, cobwebs in the corner, soot on the brass, chipped gilding.

TEXT RULE: every paper, ledger, programme, register plate and brass plaque is blank or covered with illegible abstract marks; absolutely no readable words, letters, numbers, typography, logos, signatures or watermarks.

LIGHTING AND PALETTE: warm candle-and-lamp key light from the upper left, amber #E0A45C and candlelight #FFE3B0 highlights on brass and porcelain, wine #6E2430 and deep wine #4A1622 shadows, antique gold #B08A3E and warm brass #C9A45C, ivory #EFE6D6 and bone #D9CDB8 paper, dust grey-brown #8C8173, soot #0A0C10 deep shadows; cool dusty blue-grey haze at the edges; soft painterly falloff, no hard vignette; no pure white, no pure black, no neon, no oversaturation.

STYLE: finished hand-painted 2D game illustration, oil and gouache on canvas, visible brushwork, dry-brush texture, linen grain, subtle craquelure, matte finish; fine dark-brown ink contour on the key props; soft painterly edges; Belle Époque abandoned puppet-theatre mood, melancholic and quietly eerie; no photographic realism, no 3D render, no cel-shading, no vector art, no cartoon style.

COMPOSITION: wide 16:9 cinematic still-life, designed to survive a 3:2 centre crop for a UI panel; bell and ledger in the left foreground, register and abacus right of centre, cat at the far right, gramophone horn rising on the right, masks and empty gilded frame in the upper background; the warm light pool on the desktop is the focal point; no important object within 5% of any edge; no border, no frame around the image.

AVOID: any text, lettering, words, numbers, typography, labels, logos, signatures, watermarks, UI, borders; any people, characters, puppets, hands, figures; any perspective, 3D, isometric, top-down, photographic realism, neon colours, oversaturation, pure white or black areas; any hard rectangular seam or visible edge of the artwork.
```

---

## 8. Промпт P — опциональный проп-пак (изолированные предметы)

Нужен только если захотим анимировать/подсвечивать отдельные предметы (звонок, маски, программки) или собрать UI-иконки. Не обязателен для основного сеттинга.

**Настройки:** 1:1 или 4:3, 1K/2K, зелёный фон; 1 кандидат. Генерировать **после** B1/B2, по их стилю.

```text
A hand-painted 2D prop sheet on a perfectly flat solid chroma-key green background (#00FF00), no floor, no wall, no cast shadows on the background: five isolated props of an abandoned Belle Époque puppet-theatre box office, arranged with generous spacing, each fully visible and not overlapping: a polished brass service bell with a worn wooden handle; a heavy brass cash register with a crank; a wooden abacus with ivory beads; a stack of three blank aged theatre programmes tied with a faded ribbon; two cracked ivory porcelain masks with empty dark eye sockets and no smile, one lying flat and one hanging from a short dark string. Strictly flat 2D side view, orthographic, camera level and straight-on, no perspective, no 3/4 view, no top-down; hand-painted oil and gouache look, visible brushwork, linen grain, fine dark-brown ink contour, matte finish; palette of antique gold #B08A3E, warm brass #C9A45C, ivory #EFE6D6, wine #6E2430, soot #0A0C10 and dust #8C8173; soft warm key light from the upper left; everything aged, dusty, worn; no text, letters, numbers, logos, signatures or watermarks anywhere; no people, figures or hands; no perspective, 3D, photorealism, neon or oversaturation.
```

---

## 9. Negative prompt и работа с ошибками

### 9.1. Negative prompt (для хостов, где поле есть; для Gemini — часть промпта)

```text
text, lettering, words, numbers, typography, captions, labels, signage copy, logos, signatures, watermarks, UI, frame, border, person, people, human figure, character, puppet, hands, arms, animal, silhouette, perspective, vanishing point, isometric, top-down, 3/4 view, tilted horizon, 3D render, photorealistic, depth of field, fisheye, neon, oversaturated, pure white, pure black, modern objects, electric light, snow, rain, blood, gore, hard rectangular seam, cut-out edge, cartoon, cel-shading, vector art
```

Если использовать негативный список в Gemini-промпте — он идёт в самом конце, после AVOID; вес у него меньше, чем у позитивных описаний.

### 9.2. Типовые сбои и быстрые правки

| Что случилось | Follow-up / что делать |
|---|---|
| Появился текст/буквы | «Keep everything identical, remove every letter/word/number/symbol, replace with blank aged paper and blank brass. Do not change composition, palette or lighting.» |
| Картинка стала 3D/перспективной | «Repaint as strictly flat 2D orthographic side-view game background, all vertical/horizontal lines parallel to image edges, no vanishing point, keep layout and palette.» |
| Слишком чисто/ново | «Add dust, soot, cobwebs, chipped gilding, scratches, worn velvet, foxed paper; keep same composition.» |
| Слишком ярко/неон | «Reduce saturation, push to wine #6E2430, gold #B08A3E, ivory #EFE6D6, soot #0A0C10; add dusty blue-grey shadows.» |
| Рамы заполнены картинками | «Empty the three frames: blank aged paper only, no portraits, no illustrations, no symbols.» |
| Маски улыбаются/милые | «Expressionless porcelain masks, empty dark eye sockets, cracks, no smile, no eyebrows, chipped edges.» |
| Стойка слишком высокая/низкая (B2) | «Move the desk top edge to ~26% from the bottom of the 16:9 frame; keep the desk front reaching the bottom; empty green above.» |
| Стойка поехала по ширине | «Centre the desk horizontally, width about 60% of the canvas; empty green on both sides.» |
| Зелёная кайма после кеинга | Увеличить despill, сузить матт, подчистить вручную; при сильной кайме перегенерировать на сером фоне и маскировать вручную. |
| Не совпадает палитра B1/B2 | Приложить B1 как референс к B2, повторить STYLE/PALETTE/LIGHT-блок дословно; при необходимости — лёгкий color match в PIL. |
| Слишком симметрично/скучно | «Slightly asymmetric composition: left shelf a little lower, masks at different heights, one lamp almost dead; keep the calm centre.» |

### 9.3. Как формулировать правки

- Начинать с **«Keep everything in the image exactly the same…»**, затем одно изменение.
- Не переписывать весь промпт заново без необходимости.
- Для серьёзного изменения стиля — новая генерация с полным промптом, не «edit».

---

## 10. Повторяемость, консистентность, image-to-image

### 10.1. Что реально даёт повторяемость в NB2

1. **Один и тот же промпт + одни и те же референсы + один и тот же хост/модель.** Даже так результат недетерминирован.
2. **Seed:** в первой стороне Gemini seed не документирован; не обещать «тот же результат по seed». На сторонних хостах (Replicate/fal/Ideogram и т.п.) seed может быть в API и даёт best-effort повтор; если заказчик генерирует на таком хосте — записывать seed в имя файла.
3. **Итерации в одном диалоге:** NB2 хорошо держит контекст; правки «сохрани всё, поменяй X» надёжнее, чем новые генерации с нуля.
4. **Сохранять всё:** выбранные PNG, промпт, seed (если есть), дату, модель, версию. В имени файла: `reception_B1_v3_20261203.png`.
5. **Не гоняться за пиксельной идентичностью:** для игры нужен один утверждённый вариант; для слоёв — совпадение стиля, а не идентичность.

### 10.2. Image-to-image и `painted_reception.png`

**Рекомендация:** начинать с **text-to-image** по промптам из этого файла.

Почему не подавать `painted_reception.png` как основной референс:

- у него ровно та проблема, которую мы убираем (плоские прямоугольники, маски-смайлы, «стаканчики», жёсткая рамка);
- NB2 хорошо сохраняет входную картинку; с высокой вероятностью он «перерисует» старую композицию и стиль;
- он тянет палитру и геометрию, а не только раскладку.

Если всё же нужен контроль раскладки:

- Использовать **маски/структурный референс**, если хост это умеет (ComfyUI/ControlNet/региональные маски), а не просто i2i.
- Или подать **`reference_ingame.png`** с явной инструкцией: «match ONLY the placement of the three frames and the horizontal counter band; repaint everything completely in the style described; do not copy the flat geometric shapes, masks, text, colours or lighting of the reference». Ожидать, что модель может «залипнуть» на референсе; проверять и при необходимости отказываться.
- **`composition_guide.png` не подавать в модель**: там текст/подписи/цветные зоны; модель может нарисовать схему.
- Если нужен чистый layout-референс — сделать отдельный blockout без текста (опционально, на этапе генерации).

### 10.3. Консистентность между слоями B1/B2/C

- B2 генерировать **только по принятому B1**: приложить B1 как reference image + написать «match the attached background painting in palette, light direction, brush scale and canvas texture».
- Повторять дословно STYLE, PALETTE, LIGHT-блоки; одинаково описывать материалы (gilding, brass, dust).
- Свет всегда **слева сверху**; на B2 тени под предметами падают вправо-вниз.
- Зерно/фактура: одинаковый масштаб мазка; при расхождении — лёгкий grain overlay и unsharp на слое B2.
- C генерировать по B1 (или B1+B2), чтобы меню и игра выглядели одним миром.
- Проверка «на глаз»: положить B1 и B2 рядом, уменьшить до 25% — должны читаться как одна сцена.

---

## 11. Пост-обработка и приёмка (staging → Assets)

После генерации (делает человек/агент интеграции, **не на этом этапе**):

1. Выбрать кандидатов; отбраковать по чек-листу § 12.
2. Кроп 16:9 → 2:1, ресайз до 2048×1024 (Lanczos), лёгкий unsharp, при необходимости — grain overlay под игру.
3. B1: alpha feather по левому/правому/верхнему краю (80–120 px), чтобы живопись растворялась в фойе; снизу — без фейда.
4. B2: chroma key → alpha, despill, чистка; проверка стыка со стойкой и линией столешницы.
5. Сборка тестового композита в PIL (B1 + Кристиан + B2 + плашки) для согласования до Unity.
6. Сравнение с `reference_ingame.png`: старый прямоугольник исчез, сцена читается, масштаб героя/стойки верный.
7. Только после приёмки — копирование в `Assets/Game/Resources/Art/env/` (следующий этап).

---

## 12. Чек-лист приёмки сгенерированной картинки

**B1 (фон):**

- [ ] Нет ни одной читаемой буквы/цифры/логотипа/водяного знака.
- [ ] Side-view, ортографика, нет перспективы/3D/изометрии.
- [ ] Три пустые рамы 3:4, пустая вывеска, полки, маски, граммофон, лампы — читаются.
- [ ] Нижний центр спокойный/пустой (под стойку и NPC).
- [ ] Палитра вино/золото/сажа/пыль; нет неона и «мультяшности».
- [ ] Края мягкие, без прямоугольного шва; верх тёмный, низ — пол.
- [ ] Верх/низ выдерживают кроп до 2:1 (смысловые объекты в центре).
- [ ] Композиция похожа на промпт, а не на старый референс.

**B2 (стойка):**

- [ ] Верх столешницы горизонтален, ≈26% от низа 16:9, стойка по центру (~60% ширины).
- [ ] Центр столешницы пуст; реквизит по краям; нет фигур/рук.
- [ ] Палитра/свет/зерно совпадают с B1.
- [ ] Зелёный/прозрачный фон чистый, без теней и мусора; после кеинга — без каймы.
- [ ] Нет текста; бумаги/латунь пустые.
- [ ] Кот — чёрный силуэт с золотыми глазами, без мультяшности.

**C (крупный план):**

- [ ] Нет текста; пустые бумаги/плашки.
- [ ] Композиция выдерживает кроп 3:2 под UI.
- [ ] Стиль и палитра совпадают с B1.
- [ ] Нет фигур/лиц (только фарфоровые маски).

---

## 13. Быстрый ответ на вопрос «а можно просто попросить одну картинку?»

Можно, но получится компромисс:

- **Одна картинка (A)** — быстрее, но Кристиан будет «лежать» на стойке, если не обрезать/не перерисовать его спрайт; глубина и окклюзия отсутствуют.
- **Две картинки (B)** — оптимально: фон + передняя стойка; сохраняет текущего Кристиана и даёт настоящее место.
- **Три (B + C)** — если нужен ещё и красивый фон меню/промо.

Рекомендуемый минимум для приёмки: **B1 + B2** (2 изображения + кеинг). C — по желанию.

---

## 14. Приложение: готовые строки настроек

| Параметр | B1 (фон) | B2 (стойка) | C (крупный план) |
|---|---|---|---|
| Модель | Nano Banana 2 / Pro | Nano Banana 2 / Pro | Nano Banana 2 / Pro |
| Aspect | 16:9 | 16:9 | 16:9 |
| Resolution | 2K → 4K | 2K → 4K | 2K |
| Images | 1 (2–3 кандидата) | 1 (2–3 кандидата) | 1 (1–2 кандидата) |
| References | 0–3: `painted_foyer`, `posters/kris_torn`, `trophies/book_cover` | B1 + `trophies/book_cover` | B1 |
| Background | сцена | `#00FF00` / transparent | сцена |
| Post | crop 2:1 → 2048×1024, alpha feather | crop 2:1 → 2048×1024, chroma key/despill | crop 3:2 для UI |
| Файл-результат | `reception_B1_vN.png` | `reception_B2_vN.png` | `reception_C_vN.png` |

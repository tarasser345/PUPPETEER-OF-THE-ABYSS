# FINAL PROMPTS — ресепшн Кристиана, вариант B (согласован)

Заказчик утвердил: **вариант B** (фон + отдельная передняя стойка), текущий спрайт Кристиана,
вывеска «РЕГИСТРАЦИЯ / КАССА» двумя строками, настоящие афиши в рамах + плашки «ПАЛ».
Фон и стойку нужно сгенерировать в **Nano Banana 2** (или Nano Banana Pro) и прислать PNG.

## Настройки генерации

- Модель: **Nano Banana 2** (Gemini 3.1 Flash Image) или **Nano Banana Pro**.
- Аспект: **16:9**, первая итерация **2K**, финал 4K.
- 2–3 кандидата на каждое изображение.
- Референсы (приложить, если модель поддерживает): `Assets/Game/Resources/Art/env/painted_foyer.png`
  (палитра/дымка), `posters/kris_torn.png` (характер живописи).
  Не прикладывать картинки с текстом/постерами как style-референс.
- Все важные детали держать в центральной полосе 2:1: финальный ассет — **2048×1024**
  (из 16:9 2K 2048×1152 обрезать по 64 px сверху/снизу; из 4K — по 128 px).

## B1 — фон (без стойки, без людей, без текста)

```text
A hand-painted 2D side-view background plate of a reception nook in an abandoned Belle Époque puppet theatre, for a side-scrolling dark fairy-tale souls-like platformer. A flat orthographic elevation seen perfectly from the side: all vertical and horizontal lines parallel to the image edges, no perspective, no vanishing point, no tilt, no top-down, no isometric, no 3/4 view. A painted theatre set on canvas, not a photograph.

PRODUCTION INTENT: this is a background plate only. The lower central band is intentionally calm, empty dark floor and wall, because a separate painted reception desk and a character will be composited there later. Do not paint any person, human figure, puppet, character, hands or animal anywhere. All paper, playbills, programmes, ledgers and brass plates are blank or covered with illegible abstract marks: no readable words, letters, numbers, signs, captions or watermarks anywhere.

THE SET: a forgotten theatre foyer at night. Faded burgundy damask wallpaper bleached to dusty rose-brown, dark oak wainscoting, soot stains, watermarks, peeling paint, fine cobwebs, a century of dust. At the top, the underside of a heavy painted wooden mezzanine landing with carved beams and a narrow dark-red velvet valance in shadow; a strip of chipped gilded moulding across the upper wall. Left third: a tall dark archway half-lost in smoky blue-grey haze, a cloakroom counter, brass ticket hooks, a brass key rack with a dozen antique keys, a heavy coat rack with empty hangers, a faded velvet queue rope on brass stanchions, old luggage and hat boxes; the left edge dissolves into dark foyer arches with a soft painterly falloff, no hard border. Right third: a black-lacquered side cabinet with a large brass gramophone horn, a dusty stack of shellac records, a glass bell jar, one porcelain mask on a wooden stand, a tall case clock sinking into shadow; the right edge dissolves into the dark foyer, no hard border.

THE CENTRAL WALL: three empty gilded playbill frames hang in a row across the upper middle wall, each a vertical 3:4 rectangle with chipped carved gold-leaf mouldings and a dark aged backing of blank foxed paper; under each frame is a small polished brass nameplate, completely blank. Between the frames hang four antique porcelain masks on thin dark strings — expressionless, cracked, ivory-coloured, empty dark eye sockets, no smile, chipped edges, dust in the cracks. Centered above the frames hangs a long blank carved wooden sign board, its lettering removed long ago, the face scuffed and dusty; a soot-blackened brass wall lamp with three candle flames burns to its left, casting a warm amber glow and a soft smoky halo; a matching lamp on the right is almost dead, with one guttering candle. Flanking the central bay, two narrow empty display shelves with carved wooden brackets and blank brass label strips beneath them wait for a small collection of curiosities; leave both shelves empty. To the left of the frames a narrow dark wooden shelf holds a neat stack of blank programme booklets tied with a faded ribbon, a glass jar of old ticket stubs, and two more porcelain masks on small wooden stands; on the right, another shelf holds worn leather-bound ledgers and a brass inkwell.

THE FLOOR: a worn dark oak parquet floor with a strip of old wine-red carpet, its gold border frayed and faded; dust drifts in the corners; a thin brass foot rail runs along the bottom edge. The low foreground is a calm dark band with a soft contact shadow, because the foreground desk will be composited there later; no counter, no furniture, no figures in the lower centre.

LIGHTING AND ATMOSPHERE: warm candle-and-lamp key light from the upper left, amber #E0A45C and candlelight #FFE3B0 highlights; cool dusty blue-grey ambient haze in the recesses and at the edges; deep soot-black #0A0C10 shadows; thin volumetric dusty light shafts; palette limited to wine #6E2430, deep wine #4A1622, antique gold #B08A3E, warm brass #C9A45C, ivory #EFE6D6, bone #D9CDB8, dust grey-brown #8C8173 and soot #0A0C10; no saturated colours, no pure white, no pure black. Rich painterly value range, dark but readable, with a clear focal pool of warm light on the central frames and masks.

STYLE: a finished hand-painted 2D side-view game environment illustration; oil and gouache on canvas, visible brushwork, dry-brush scumbling, linen canvas grain, subtle craquelure, matte finish; fine dark-brown ink contour only on key props (frames, masks, gramophone, lamps, mouldings), soft painterly edges in the background; Belle Époque abandoned puppet-theatre aesthetic, melancholic, intimate, quietly eerie, once-grand and now dusty; strictly flat 2D, orthographic side elevation; no photographic realism, no 3D render, no cel-shading, no vector art, no cartoon style.

COMPOSITION: wide 16:9 horizontal composition designed to survive a centre crop to 2:1 (the outer ~6% at top and bottom will be cropped). Keep all important objects inside the central 2:1 band. Three frames evenly spaced in the upper middle; the blank sign board centred above them; the warm focal pool behind the frames; the left and right thirds fall away into shadow. The lower central band, about 55% of the width and 22% of the height above the floor, stays calm and empty for the composited desk and character. No important object within 5% of any edge. Gentle dark vignette at the corners, edges soft and painted so they blend into a dark foyer wall; no rectangular border, no frame around the image, no cut-out look.

MATERIALS AND WEAR: dust, cobwebs, candle soot, chipped gilding, worn wood, fingerprint smudges on brass, faded velvet, foxed blank paper, tiny scratches, occasional moth holes; nothing clean or new; no bright metal specular highlights, only soft warm glints.
```

Negative (дописать в конец промпта, у Gemini нет отдельного negative-поля):

```text
AVOID: any text, lettering, words, numbers, typography, labels, captions, signage copy, logos, signatures, watermarks, UI, borders, frames around the image; any people, human figures, characters, puppets, hands, animals, silhouettes of figures; any perspective, 3D, isometric, top-down, tilted horizon, fisheye, depth of field, photographic realism, neon colours, oversaturation, pure white or pure black areas, modern objects, electric lights, snow, rain, blood, gore; any hard rectangular seam or visible edge of the artwork.
```

## B2 — передняя стойка (отдельный слой)

Приложить **принятый B1** как референс стиля/света. Если Nano Banana 2 умеет прозрачный фон —
просить прозрачный; иначе чистый хромакей `#00FF00`.

```text
Using the attached B1 image ONLY as the style, palette and lighting reference, generate a single isolated foreground prop for a 2D side-scrolling game: the reception desk of an abandoned Belle Époque puppet theatre, painted in exactly the same oil-and-gouache technique, brushwork, value range and warm amber lighting as the reference. This is a foreground cutout layer, not a full scene.

CONTENT — ONLY the desk and the small objects on it: a massive dark carved oak reception counter with chipped gilded mouldings, a worn brass edge rail, three recessed front panels with carved diamond ornaments, brass corner caps and a thin brass foot rail; on the counter top a small brass service bell, a heavy brass cash register with round keys, a wooden abacus with dark beads, an open blank leather ledger with a quill, a brass inkwell, a single lit candle in a brass holder with a warm flame and a curling wisp of smoke, and a small sleeping black cat silhouette with amber eyes curled at the right end of the counter. All papers and ledgers are blank: NO text, letters, numbers or symbols anywhere. No wall, no floor, no carpet, no shelves, no frames, no lamps, no windows, no people, no puppets, no other props behind or around the desk.

LAYOUT: the desk is horizontally centred and spans about 60% of the image width. Its front face reaches the bottom edge of the image; the top surface of the counter lies at about 72% of the image height measured from the top, so the desk occupies the lower ~28% of the canvas. The entire area above the desk is empty background for keying. The silhouette must read clearly as a side-view game prop with a flat orthographic front, no perspective, no 3/4 view.

BACKGROUND FOR KEYING: a perfectly uniform, flat, solid chroma-key green #00FF00 fills everything above and around the desk, with no gradients, no vignette, no shadows cast onto the green, no green spill or green rim light on the desk. Matte painted surfaces only. If transparent PNG output is supported, use a fully transparent background instead of green.

LIGHTING: soft warm amber key light from the upper left, exactly matching the attached B1; gentle warm rim on the top-left edges of the desk; deep soot shadows under the counter and behind the objects; no cool light, no bright speculars, no photographic reflections. Style: same hand-painted 2D game environment illustration, visible brushstrokes, matte, melancholic Belle Époque theatre, dusty and worn, wine-gold-and-soot palette.

Do not add any text, watermark, border, frame, UI, extra objects, characters or background scenery. Keep the desk isolated and readable as a single game asset.
```

## Если модель добавила текст/людей/перспективу

Не генерировать заново, а отредактировать выбранный кадр:

```text
Edit this image: remove ALL lettering, words, numbers, signage and any human/puppet/animal figures if present; keep the composition, lighting, palette and painted style exactly identical; do not change anything else. The frames and nameplates must stay blank. Keep the lower centre empty for the desk.
```

## Что присылать

1. 2–3 кандидата **B1** (16:9, 2K) — можно сразу с выбранным вариантом.
2. 2–3 кандидата **B2** по принятому B1 (16:9, зелёный/прозрачный).
3. Если есть — исходные PNG без сжатия.

Дальше я: обрежу 16:9 → 2:1 (2048×1024), уберу зелёный фон/кайму у стойки,
положу ассеты в `Assets/Game/Resources/Art/env/reception_back.png` и `reception_desk.png`,
подгоню координаты рам/плашек/света, прогоню `verify_unity` / `verify_play` / `verify_shots`,
покажу скриншоты Фойе до/после и запушу.

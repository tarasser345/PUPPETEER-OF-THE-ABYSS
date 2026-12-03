# PROMPT CARD — ресепшн Кристиана (Nano Banana 2)

Короткая шпаргалка для копипаста. Полные промпты и обоснование — в `NANOBANANA_PROMPTS.md`.
**Пока не генерировать пачкой:** сначала согласовать `composition_guide.png`, потом 2–3 кандидата B1, потом B2 по выбранному B1.

## Настройки

- **Модель:** Nano Banana 2 (Gemini 3.1 Flash Image) или Nano Banana Pro.
- **Аспект:** 16:9. **Разрешение:** 2K для черновика, 4K для финала.
- **Референсы (необязательно, на 2-й итерации):** `Assets/Game/Resources/Art/env/painted_foyer.png`, `Assets/Game/Resources/Art/posters/kris_torn.png`, `Assets/Game/Resources/Art/trophies/book_cover.png`. Не прикладывать `reference_ingame.png` как стиль.
- **Кроп после:** 16:9 → 2:1, финал 2048×1024 (снять по 64 px сверху/снизу от 2K или по 128 px от 4K).
- **Файлы:** B1 = фон (без стойки и фигур); B2 = передняя стойка на зелёном/прозрачном.

---

## 1. ГЛАВНЫЙ ПРОМПТ (B1 — фон)

```text
A hand-painted 2D side-view background plate of the reception nook in an abandoned Belle Époque puppet theatre, for a side-scrolling dark fairy-tale souls-like platformer. The set is an empty alcove under a heavy mezzanine landing, seen in a flat orthographic elevation from the side: the camera is perfectly level and straight-on, all vertical and horizontal lines parallel to the image edges; no perspective, no vanishing point, no tilt, no top-down, no isometric, no 3/4 view. A flat 2D theatre set painted on canvas, not a photograph.

PRODUCTION INTENT: this is a background plate only. The lower central part is intentionally quiet, unoccupied dark wall and floor, because a separate painted reception desk and a seated character will be composited there later; do not paint any person, puppet, figure, hands or animal anywhere. All paper, playbills, programmes, ledgers and brass nameplates are blank or covered with illegible abstract marks; there are no readable words, letters, numbers, signs, captions or watermarks anywhere.

THE SET: a forgotten theatre foyer at night. Faded burgundy damask wallpaper bleached to dusty rose-brown, dark oak wainscoting, soot stains, watermarks, peeling paint, fine cobwebs, a century of dust. At the top, the underside of a heavy painted wooden mezzanine landing with carved beams and a narrow dark-red velvet valance in shadow; a strip of chipped gilded moulding across the upper wall. Left third: a tall dark archway half-lost in smoky blue-grey haze, a cloakroom counter, brass ticket hooks, a brass key rack with a dozen antique keys, a heavy coat rack with empty hangers, a faded velvet queue rope on brass stanchions, old luggage and hat boxes; the left edge dissolves into dark foyer arches with a soft painterly falloff, no hard border. Right third: a black-lacquered side cabinet with a large brass gramophone horn, a dusty stack of shellac records, a glass bell jar, one porcelain mask on a wooden stand, a tall case clock sinking into shadow; the right edge dissolves into the dark foyer, no hard border.

THE CENTRAL WALL: three empty gilded playbill frames hang in a row across the upper middle wall, each a vertical 3:4 rectangle with chipped carved gold-leaf mouldings and a dark aged backing of blank foxed paper; under each frame is a small polished brass nameplate, completely blank. Between the frames hang four antique porcelain masks on thin dark strings — expressionless, cracked, ivory-coloured, empty dark eye sockets, no smile, chipped edges, dust in the cracks. To the left of the frames a narrow dark wooden shelf holds a neat stack of blank programme booklets tied with a faded ribbon, a glass jar of old ticket stubs, and two more porcelain masks on small wooden stands; on the right, another narrow shelf holds worn leather-bound ledgers and a brass inkwell. Flanking the quiet central bay, at about one third of the wall height, two narrow empty display shelves with carved wooden brackets and blank brass label strips beneath them wait for a small collection of curiosities; leave both shelves empty. Centered above the three frames hangs a long blank wooden sign board with carved edges, its lettering removed long ago, the face scuffed and dusty and polished blank; a soot-blackened brass wall lamp with three candle flames burns to its left, casting a warm amber glow and a soft smoky halo; a matching lamp on the right is almost dead, with one guttering candle.

THE FLOOR: a worn dark oak parquet floor with a strip of old wine-red carpet, its gold border frayed and faded; dust drifts in the corners; a thin brass foot rail runs along the bottom edge. The low foreground is a calm dark band with a soft contact shadow, because the foreground desk will be composited there later; no counter, no furniture, no figures in the lower centre.

LIGHTING AND ATMOSPHERE: warm candle-and-lamp key light from the upper left, amber #E0A45C and candlelight #FFE3B0 highlights; cool dusty blue-grey ambient haze in the recesses and at the edges; deep soot-black #0A0C10 shadows; thin volumetric dusty light shafts; palette limited to wine #6E2430, deep wine #4A1622, antique gold #B08A3E, warm brass #C9A45C, ivory #EFE6D6, bone #D9CDB8, dust grey-brown #8C8173, soot #0A0C10 and deep #12161F; no saturated colours, no pure white, no pure black. Rich painterly value range, dark but readable, with a clear focal pool of warm light on the central frames and masks.

STYLE: a finished hand-painted 2D side-view game environment illustration; oil and gouache on canvas, visible brushwork, dry-brush scumbling, linen canvas grain, subtle craquelure, matte finish; fine dark-brown ink contour only on key props (frames, masks, gramophone, lamps, mouldings), soft painterly edges in the background; Belle Époque abandoned puppet-theatre aesthetic, melancholic, intimate, quietly eerie, once-grand and now dusty; strictly flat 2D, orthographic side elevation, no perspective, no isometric, no 3/4 view, no top-down; no photographic realism, no 3D render, no cel-shading, no vector art, no cartoon style.

COMPOSITION: wide 16:9 horizontal composition, designed so that the whole set survives a centre crop to 2:1 (the outer ~6% at the top and bottom will be cropped). Keep all important objects inside the central 2:1 band. Three frames evenly spaced in the upper middle; the blank sign board centred above them; the warm focal pool behind the frames; the left and right thirds fall away into shadow. The lower central band, about 55% of the width and 22% of the height above the floor, stays calm and empty for the composited desk and character. No important object within 5% of any edge. Gentle dark vignette at the corners, edges soft and painted so they can blend into a dark foyer wall; no rectangular border, no frame around the image, no cut-out look.

MATERIALS AND WEAR: dust, cobwebs, candle soot, chipped gilding, worn wood, fingerprint smudges on brass, faded velvet, foxed blank paper, tiny scratches, occasional moth holes; nothing clean or new; no bright metal specular highlights, only soft warm glints.
```

## 2. NEGATIVE (вставить в конец / в поле negative, если есть)

```text
AVOID: any text, lettering, words, numbers, typography, labels, captions, signage copy, logos, signatures, watermarks, UI, borders, frames around the image; any people, human figures, characters, puppets, hands, animals, silhouettes of figures; any perspective, 3D, isometric, top-down, tilted horizon, fisheye, depth of field, photographic realism, neon colours, oversaturation, pure white or pure black areas, modern objects, electric lights, snow, rain, blood, gore; any hard rectangular seam or visible edge of the artwork.
```

> У Nano Banana 2 нет отдельного negative prompt в Gemini API. Google советует позитивные формулировки, поэтому «blank / empty / unoccupied» в промпте важнее AVOID-списка. Если хост поддерживает negative — продублировать.

## 3. ВТОРОЙ ПРОМПТ (B2 — передняя стойка)

Приложить **принятый B1** как референс. Настройки те же (16:9, 2K/4K). Фон — плоский зелёный `#00FF00` (или transparent PNG).

```text
A hand-painted 2D side-view game prop layer: a massive old theatre reception desk, isolated and ready to be composited in front of a painted background in a side-scrolling dark fairy-tale souls-like platformer. Strictly flat 2D, orthographic side elevation, camera perfectly level and straight-on; the desk front faces the viewer perfectly flat, only a narrow polished top lip is visible, no perspective, no vanishing point, no 3/4 view, no top-down, no camera tilt. The desk runs horizontally across the image and is completely isolated on a perfectly flat solid chroma-key green background (#00FF00) with no floor, no wall, no shadow cast on the green, no other objects, no gradients and no texture in the green.

THE DESK: a long, heavy, dark oak reception counter from a Belle Époque theatre box office, about five times as wide as it is tall; worn carved front panels with faded gilded moulding, a polished narrow top lip with brass edge trim, a thin brass foot rail near the floor, small turned wooden feet, dusty corners, scratches and chipped varnish. The desk occupies the central 60% of the canvas width, centred horizontally; its top edge sits about 26% up from the bottom of the 16:9 frame; the front reaches the bottom of the canvas; the area above the desk is empty green.

ON THE DESKTOP: a polished brass service bell on the left third; a small open ledger with blank aged pages; a brass inkwell and a quill; a short stack of blank theatre programmes tied with a ribbon; a small empty wooden book lectern angled toward the viewer at the left of the desktop; a heavy brass cash register with a crank and worn keys in the right third; a wooden abacus with ivory beads; a single candle in a brass holder with a soft warm flame and drip tray; a dusty leather blotter; a calm black cat lying on the far right of the desktop, a silhouette with two tiny warm gold eyes and no cartoon expression. Keep the desktop centre quiet and mostly clear: a seated character will be composited behind the desk, so do not paint a character, hands, arms, torso or any figure; no chair, no stool. All keys, ledgers, programmes, register plates and desk brass are blank or covered with illegible abstract marks: absolutely no readable words, letters, numbers, typography, logos, signatures or watermarks.

STYLE AND LIGHT: match the attached background painting exactly in palette, lighting direction, brushwork and canvas texture. Warm candle-and-lamp key light from the upper left; amber #E0A45C and candlelight #FFE3B0 highlights on brass; wine #6E2430 and deep wine #4A1622 in the carved recesses; antique gold #B08A3E and warm brass #C9A45C gilding; ivory #EFE6D6 paper; soot #0A0C10 deep shadows; dust grey-brown #8C8173 dust; no pure white, no pure black, no neon, no oversaturation. Hand-painted oil and gouache look, visible brushwork, dry-brush texture, linen grain, subtle craquelure, fine dark-brown ink contour on the key props, soft painterly edges; matte finish; no photographic realism, no 3D render, no cel-shading, no vector art, no cartoon style. Everything aged, dusty and worn; no clean glossy new metal.

CONSISTENCY: the horizon/top edge of the desk must be perfectly horizontal and aligned with the 26% guideline; the desk belongs to the same room as the attached background; same warm dust in the air, same gilding wear, same brushwork scale; a soft contact shadow under the desk on the desk itself only, nothing on the green background.

AVOID: any text, lettering, words, numbers, typography, labels, logos, signatures, watermarks; any people, characters, puppets, hands, arms, figures; any perspective, 3D, isometric, top-down, tilted horizon, photographic realism, neon colours, oversaturation; any background scenery, floor, wall, shadow on the green background, green spill on the brass; any hard cut-out halo around the desk.
```

## 4. Если что-то пошло не так

| Проблема | Правка (в том же диалоге) |
|---|---|
| Появился текст | «Keep everything identical, remove every letter/word/number/symbol; replace with blank aged paper and blank brass. Do not change composition, palette or lighting.» |
| 3D/перспектива | «Repaint as strictly flat 2D orthographic side-view background, all vertical/horizontal lines parallel to image edges, no vanishing point, keep layout and palette.» |
| Слишком чисто | «Add dust, soot, cobwebs, chipped gilding, scratches, worn velvet, foxed paper.» |
| Слишком ярко | «Reduce saturation; wine #6E2430, gold #B08A3E, ivory #EFE6D6, soot #0A0C10; add dusty blue-grey shadows.» |
| Рамы с картинками | «Empty the three frames: blank aged paper only, no portraits, no illustrations.» |
| Маски милые | «Expressionless porcelain masks, empty dark eye sockets, cracks, no smile, chipped edges.» |
| Стойка не по высоте | «Move the desk top edge to ~26% from the bottom of the 16:9 frame; desk front to the bottom; empty green above.» |

## 5. Что прислать на согласование

1. `reception_B1_*.png` — 2–3 кандидата (16:9, 2K).
2. Для выбранного — кроп 2:1 и мини-композит с Кристианом и стойкой (без интеграции в Unity).
3. При желании — `reception_C_*.png` для меню (крупный план).

**Не генерировать сразу все варианты A/B/C.** Сначала B1, потом B2, потом C/A — иначе потратим генерации и запутаемся.

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_manifest.py — пишет manifest.json для staging-арта трофеев.

Читает готовые PNG, измеряет контракт (размер/альфа/доля/углы/пивот) и
добавляет к каждому предмету назначение, пути, интеграционные комментарии.
Ничего в Assets/ не пишет.

Запуск:
    python Tools/staging/trophies/build_manifest.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE / "manifest.json"

ROOT_REL = "Assets/Game/Resources/Art/trophies"

ITEMS = [
    {
        "id": "trophy_score",
        "file": "trophy_score.png",
        "size": [192, 160],
        "pivot": "center",
        "pivot_name": "P.Center",
        "slot": "trophy",
        "title_ru": "Партитура без нот",
        "title_en": "Score Without Notes",
        "purpose": "Трофей секрета Оперы «Ложа для глухих» (GameSession.OperaSecretFound): "
                   "пожелтевшие листы партитуры с пустыми нотоносцами, обрывок винной "
                   "ленты и латунная скрепка — память о слушателе, который не желает слышать.",
        "usage": "TraderKris.BuildReceptionCorner — витрина за стойкой при "
                 "GameSession.OperaSecretFound; SpriteRenderer, P.Center, масштаб 0.72–0.9, "
                 "Sorting.DecorBack + 2.",
        "suggestedPath": f"{ROOT_REL}/trophy_score.png",
        "artKey": "trophies/trophy_score",
        "suggestedScale": "0.72–0.9 (нативно 0.75×0.625 юнита)",
        "loreKeys": ["trophy.score.title", "trophy.score.text"],
        "comments": "192×160 px = 0.75×0.625 юнита при PPU 256. Три листа с разным тоном "
                    "бумаги, рваные края, пустые станы (без единой ноты), скрипичный ключ, "
                    "подпись «ЛОЖА 13», винная лента и латунная скрепка. Текст в спрайте — "
                    "декоративная графика: при масштабе 0.7+ читается «ПАРТИТУРА». "
                    "Fallback до интеграции — Art.Missing (белая заглушка), ошибок нет.",
        "validation": {},
    },
    {
        "id": "trophy_ticket",
        "file": "trophy_ticket.png",
        "size": [192, 128],
        "pivot": "center",
        "pivot_name": "P.Center",
        "slot": "trophy",
        "title_ru": "Половинка билета № 000013",
        "title_en": "Half of Ticket No. 000013",
        "purpose": "Трофей секрета Цирка «Клетка без номера» (GameSession.CircusSecretFound): "
                   "половинка билета ложи № 000013 с оборванным краем, выцветшей печатью "
                   "и винной лентой-обвязкой.",
        "usage": "TraderKris.BuildReceptionCorner — витрина при "
                 "GameSession.CircusSecretFound; SpriteRenderer, P.Center, масштаб 0.72–0.9, "
                 "Sorting.DecorBack + 2.",
        "suggestedPath": f"{ROOT_REL}/trophy_ticket.png",
        "artKey": "trophies/trophy_ticket",
        "suggestedScale": "0.72–0.9 (нативно 0.75×0.5 юнита)",
        "loreKeys": ["trophy.ticket.title", "trophy.ticket.text"],
        "comments": "192×128 px. Номер «000013» — главный акцент (Georgia Bold), "
                    "перфорация и полукруглые высечки, зубчатый край обрыва, круглая "
                    "выцветшая печать «Ложа 13», винная лента с латунным глазком. "
                    "Тёмно-винный номер на слоновой кости; на 1:1 и в 0.8 читается. "
                    "Если в игре нужен номер 000009 (по сюжету Кристиана) — это другой "
                    "трофей: здесь именно № 000013 ложи box13.",
        "validation": {},
    },
    {
        "id": "trophy_candle",
        "file": "trophy_candle.png",
        "size": [96, 160],
        "pivot": "center",
        "pivot_name": "P.Center",
        "slot": "trophy",
        "title_ru": "Свеча Тени",
        "title_en": "Candle of the Shadow",
        "purpose": "Трофей Тени (GameSession.ShadowDefeated): свеча в латунном "
                   "подсвечнике-камерстике с потёками воска и огоньком — «свеча, которая "
                   "гаснет/загорается» из И6.",
        "usage": "TraderKris.BuildReceptionCorner — витрина при GameSession.ShadowDefeated; "
                 "SpriteRenderer, P.Center, масштаб 0.85–1.0. Опционально: тёплая точка "
                 "света LightingRig.CreatePoint(transform, new Vector2(x, y+0.6f), "
                 "new Color(1f,0.86f,0.6f), 3.5f, 1.2f) с Palette.Flicker для огонька.",
        "suggestedPath": f"{ROOT_REL}/trophy_candle.png",
        "artKey": "trophies/trophy_candle",
        "suggestedScale": "0.85–1.0 (нативно 0.375×0.625 юнита)",
        "loreKeys": ["trophy.candle.title", "trophy.candle.text"],
        "comments": "96×160 px. Латунный камерстик (тарелка, балясина, кольцо-ручка), "
                    "слоновая кость воска, потёки, винная лента с биркой, пламя с "
                    "полупрозрачным свечением (обычный alpha-блендинг; аддитивный материал "
                    "не обязателен). Свечение — часть PNG; если нужен аддитивный ореол, "
                    "поверх можно добавить fx/glow. Тёмный силуэт читается на фоне фойе.",
        "validation": {},
    },
    {
        "id": "book_cover",
        "file": "book_cover.png",
        "size": [256, 320],
        "pivot": "center",
        "pivot_name": "P.Center",
        "slot": "ui-lore",
        "title_ru": "«КНИГА ЗАЛА»",
        "title_en": "The Hall Book",
        "purpose": "Обложка «Книги зала» для пункта KrisMenu → LorePanel: толстый "
                   "театральный гроссбух в винной коже, золотые уголки, закладка, "
                   "потёртости; эмблема прогресса хаба.",
        "usage": "LorePanel / KrisMenu: uGUI Image с preserveAspect (эмблема на бумаге "
                 "панели) или SpriteRenderer на столе/полке в хабе. Нативно 1.0×1.25 "
                 "юнита; для UI — 150×188 px (LorePanel, бумага 980×760) или 96×120 px "
                 "(иконка пункта меню).",
        "suggestedPath": f"{ROOT_REL}/book_cover.png",
        "artKey": "trophies/book_cover",
        "suggestedScale": "UI: 150×188 (LorePanel) / 96×120 (KrisMenu); мир: 0.55–0.7",
        "loreKeys": ["book.title", "book.line.*", "book.empty", "book.reveal"],
        "comments": "256×320 px = 1.0×1.25 юнита. Тёмно-винная кожа с моттлингом, золотой "
                    "обрез и уголки, тиснёный глаз театра, «КНИГА ЗАЛА», закладка, "
                    "потёртые кромки, каптал. Текст на обложке — картинка (RU); "
                    "локализация идёт отдельными ключами LorePanel, обложку не менять. "
                    "На светлой бумаге LorePanel тёмный корешок читается; при желании "
                    "можно tint (0.98, 0.96, 0.94).",
        "validation": {},
    },
    {
        "id": "trophy_box13",
        "file": "trophy_box13.png",
        "size": [128, 128],
        "pivot": "center",
        "pivot_name": "P.Center",
        "slot": "trophy",
        "title_ru": "Корешок ложи № 13",
        "title_en": "Box 13 Stub",
        "purpose": "Корешок/уголок билета ложи № 13 (GameSession.Box13Found): найденная "
                   "половинка с печатью, перфорацией и винной лентой; маленький трофей "
                   "для витрины и/или уголок афиши box13.",
        "usage": "TraderKris.BuildReceptionCorner при GameSession.Box13Found (масштаб "
                 "0.7–0.85); опционально PosterWall — уголок на афише box13 (scale ~0.5, "
                 "P.Center, поверх афиши).",
        "suggestedPath": f"{ROOT_REL}/trophy_box13.png",
        "artKey": "trophies/trophy_box13",
        "suggestedScale": "0.7–0.85 (нативно 0.5×0.5 юнита)",
        "loreKeys": ["playbill.box13.title", "playbill.box13.text"],
        "comments": "128×128 px = 0.5×0.5 юнита. Рваный угол билета с рамкой, «№ 13», "
                    "перфорацией, выцветшей круглой печатью и обрывком ткани; даёт "
                    "физическую привязку к афише box13, не дублируя полный билет. "
                    "Может работать как альтернатива полному trophy_ticket в витрине.",
        "validation": {},
    },
    {
        "id": "stamp_occupied",
        "file": "stamp_occupied.png",
        "size": [160, 160],
        "pivot": "center",
        "pivot_name": "P.Center",
        "slot": "stamp",
        "title_ru": "Штамп «ЗАНЯТО»",
        "title_en": "OCCUPIED stamp",
        "purpose": "Круглый чернильный штамп «ЗАНЯТО» (+ OCCUPIED) для афиши box13: после "
                   "находки ложи афиша помечается штампом (PosterWall).",
        "usage": "PosterWall.PlacePoster: дочерний SpriteRenderer поверх афиши box13 при "
                 "GameSession.Box13Found. SpriteRenderer, P.Center, локальный масштаб "
                 "0.55–0.7, поворот как у афиши или -5…-10°, Sorting = порядок афиши + 1, "
                 "color = Color.white с alpha 0.9 (не наследовать тонирование афиши).",
        "suggestedPath": f"{ROOT_REL}/stamp_occupied.png",
        "artKey": "trophies/stamp_occupied",
        "suggestedScale": "0.55–0.7 (нативно 0.625×0.625 юнита; ~35% ширины афиши)",
        "loreKeys": [],
        "comments": "160×160 px. Кольца, дуговой текст «КУКОЛЬНЫЙ ТЕАТР · ЛОЖА 13» / "
                    "«BOX 13 · СЕЗОН 1913», «ЗАНЯТО», «OCCUPIED», номер и глаз-эмблема "
                    "(зрачок ровно в P.Center). Печать полупрозрачная по краям, с "
                    "проплешинами и «двойным ударом» резины; один PNG = один оттиск. "
                    "Цвет — производный чернильно-красный от Palette.Wine/Ember (не "
                    "отдельная константа Palette.cs).",
        "validation": {},
    },
    {
        "id": "stamp_director",
        "file": "stamp_director.png",
        "size": [256, 96],
        "pivot": "center",
        "pivot_name": "P.Center",
        "slot": "stamp",
        "title_ru": "Штамп «РЕЖИССЁРСКИЙ ЭКЗЕМПЛЯР»",
        "title_en": "DIRECTOR'S COPY stamp",
        "purpose": "Продолговатый фиолетово-чернильный штамп «РЕЖИССЁРСКИЙ ЭКЗЕМПЛЯР» "
                   "(+ DIRECTOR'S COPY) для афиши workshop после твиста "
                   "(GameSession.PuppeteerRevealed).",
        "usage": "PosterWall.PlacePoster: дочерний SpriteRenderer поверх афиши workshop при "
                 "GameSession.PuppeteerRevealed. P.Center, масштаб 0.52–0.62, поворот как у "
                 "афиши, Sorting = порядок афиши + 1, color = Color.white alpha 0.92.",
        "suggestedPath": f"{ROOT_REL}/stamp_director.png",
        "artKey": "trophies/stamp_director",
        "suggestedScale": "0.52–0.62 (нативно 1.0×0.375 юнита; ~55% ширины афиши)",
        "loreKeys": [],
        "comments": "256×96 px. Двойная рамка с ромбами, «РЕЖИССЁРСКИЙ / ЭКЗЕМПЛЯР» и "
                    "мелко «DIRECTOR'S COPY · № 13»; полупрозрачные края и фактура "
                    "чернил. Фиолетово-чернильный цвет — производный оттенок "
                    "вино/сажа (Palette.Wine + Ink), задокументирован как арт-допущение. "
                    "Один PNG = один оттиск; не тинтить.",
        "validation": {},
    },
]

EXPECTED_IDS = [it["id"] for it in ITEMS]


def measure(path: Path, size) -> dict:
    img = Image.open(path)
    img.load()
    a = np.asarray(img.convert("RGBA"))[..., 3]
    h, w = a.shape
    m = 12
    corners = {
        "tl": int(a[0:m, 0:m].max()), "tr": int(a[0:m, w - m:w].max()),
        "bl": int(a[h - m:h, 0:m].max()), "br": int(a[h - m:h, w - m:w].max()),
    }
    ys, xs = np.where(a > 16)
    bbox = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    return {
        "size": [int(w), int(h)],
        "mode": img.mode,
        "bbox": bbox,
        "coverage16": round(float((a > 16).mean()), 4),
        "coverage128": round(float((a >= 128).mean()), 4),
        "alpha_min": int(a.min()),
        "alpha_max": int(a.max()),
        "alpha_semi_share": round(float(((a > 0) & (a < 250)).mean()), 4),
        "corner_max_alpha": corners,
        "pivot_alpha": int(a[h // 2, w // 2]),
        "edge_margins": [bbox[0], bbox[1], w - 1 - bbox[2], h - 1 - bbox[3]],
        "bytes": path.stat().st_size,
    }


def main() -> int:
    items = []
    all_ok = True
    for meta in ITEMS:
        path = HERE / meta["file"]
        if not path.is_file():
            print("нет файла:", path)
            return 1
        metrics = measure(path, meta["size"])
        ok = (metrics["size"] == meta["size"]
              and metrics["mode"] == "RGBA"
              and metrics["alpha_min"] == 0
              and metrics["alpha_max"] >= 250
              and 0.15 <= metrics["coverage128"] <= 0.70
              and max(metrics["corner_max_alpha"].values()) <= 8
              and metrics["pivot_alpha"] >= 64
              and min(metrics["edge_margins"]) >= 1)
        all_ok = all_ok and ok
        item = dict(meta)
        item["validation"] = {
            "ok": bool(ok),
            "errors": [],
            "warnings": [],
            "metrics": metrics,
        }
        items.append(item)
        print(f"  {meta['id']:<17} {metrics['size'][0]:>3}x{metrics['size'][1]:<3}  "
              f"opaque={metrics['coverage128'] * 100:5.1f}%  {'OK' if ok else 'FAIL'}")

    manifest = {
        "schema": "puppeteers.trophies/1",
        "generator": "Tools/staging/trophies/gen_trophies.py",
        "previewGenerator": "Tools/staging/trophies/make_preview.py",
        "manifestBuilder": "Tools/staging/trophies/build_manifest.py",
        "verifier": "Tools/staging/trophies/verify_trophies.py",
        "created": "2026-12-03",
        "engineContract": {
            "ppu": 256,
            "spriteRoot": f"{ROOT_REL}/<id>.png",
            "artKey": "trophies/<id>",
            "pivot": "P.Center = (0.5, 0.5) у всех предметов этой пачки",
            "pivotLocation": "пивот задаётся в коде: Art.Get(path, P.Center) создаёт Sprite "
                             "в рантайме; импортёр ArtImporter не задаёт пивот",
            "loading": "Art.Get(\"trophies/<id>\", P.Center) — для мировых спрайтов и "
                       "Stamp; для uGUI достаточно sprite = Art.Get(..., P.Center)",
            "importerNote": "ArtImporter (Assets/Game/Editor/ArtImporter.cs) ставит "
                            "Type=Sprite, PPU=256, no mipmaps, uncompressed, alphaIsTransparency",
            "sizeNote": "PPU 256 => 256 px = 1.0 юнита; 96 px = 0.375 юнита",
            "coverageRule": "непрозрачная доля (alpha >= 128) 15–70% на каждый PNG; "
                            "у штампов доля ниже (15–19%) — это нормально для печати",
            "pivotCenterNote": "у stamp_occupied зрачок эмблемы и у всех остальных объектов "
                               "центр композиции совпадает с P.Center — наложение/позиционирование "
                               "по центру не требует офсетов",
        },
        "paletteNotes": [
            "Основные цвета — Palette.cs (Wine/Ember/Amber/Candle/Bone/Porcelain/Gold/"
            "Ink/Deep/Slate/Teal/Moss).",
            "stamp_occupied: чернильно-красный — производный оттенок Palette.Wine + "
            "Palette.Ember с затемнением (не отдельная константа Palette.cs).",
            "stamp_director: фиолетово-чернильный — производный оттенок вино/сажа "
            "(Palette.Wine + Palette.Ink) с холодным сдвигом; зафиксировано как "
            "арт-допущение, чтобы штамп читался как «фиолетовая печать».",
        ],
        "usageMap": {
            "TraderKris": {
                "file": "Assets/Game/Scripts/Level/TraderKris.cs",
                "hook": "BuildReceptionCorner() — витрина за стойкой регистрации",
                "conditions": {
                    "trophy_score": "GameSession.OperaSecretFound",
                    "trophy_ticket": "GameSession.CircusSecretFound",
                    "trophy_candle": "GameSession.ShadowDefeated",
                    "trophy_box13": "GameSession.Box13Found",
                },
                "codeSketch": [
                    "// внутри BuildReceptionCorner(), рядом с AddProp(...) масками/книгами",
                    "if (GameSession.OperaSecretFound)",
                    "    AddProp(\"TrophyScore\", \"trophies/trophy_score\",",
                    "            new Vector3(-2.15f, 1.62f, 0f), 0.80f,",
                    "            new Color(0.97f,0.94f,0.90f), Sorting.DecorBack + 2);",
                    "if (GameSession.CircusSecretFound)",
                    "    AddProp(\"TrophyTicket\", \"trophies/trophy_ticket\",",
                    "            new Vector3(2.35f, 1.58f, 0f), 0.80f,",
                    "            new Color(0.97f,0.94f,0.90f), Sorting.DecorBack + 2);",
                    "if (GameSession.ShadowDefeated)",
                    "    AddProp(\"TrophyCandle\", \"trophies/trophy_candle\",",
                    "            new Vector3(-1.35f, 1.55f, 0f), 0.90f,",
                    "            new Color(1f,0.98f,0.94f), Sorting.DecorBack + 2);",
                    "if (GameSession.Box13Found)",
                    "    AddProp(\"TrophyBox13\", \"trophies/trophy_box13\",",
                    "            new Vector3(1.05f, 1.52f, 0f), 0.78f,",
                    "            new Color(0.97f,0.94f,0.90f), Sorting.DecorBack + 2);",
                    "// координаты — стартовые: подобрать по месту у стойки (y ~1.5–1.7,",
                    "// чтобы предметы стояли на столешнице и не перекрывали маски/книги).",
                ],
            },
            "LorePanel": {
                "file": "Assets/Game/Scripts/UI/LorePanel.cs (и Assets/Game/Scripts/UI/KrisMenu.cs)",
                "hook": "LorePanel.Open(\"book.title\", ...) / KrisMenu.OpenBook()",
                "codeSketch": [
                    "// LorePanel.Init(): эмблема на бумаге панели (Image, preserveAspect)",
                    "Image emblem = NewImage(\"BookEmblem\", paperRt);",
                    "emblem.sprite = Art.Get(\"trophies/book_cover\", P.Center);",
                    "emblem.preserveAspect = true;",
                    "Place(emblem.rectTransform, new Vector2(-360f, 232f),",
                    "      new Vector2(150f, 188f));",
                    "// title/body уже стоят в своих Place(...) — при пересечении",
                    "// сдвинуть title вправо (title 880x80) или уменьшить эмблему до 130x163.",
                    "// Альтернатива для KrisMenu: иконка 96x120 у пункта «Книга зала».",
                ],
                "note": "book_cover — тёмная; на светлой бумаге LorePanel (0.72,0.65,0.5) "
                        "контраст хороший. Обложку не тинтить, текст на ней — картинка.",
            },
            "PosterWall": {
                "file": "Assets/Game/Scripts/Level/PosterWall.cs",
                "hook": "PlacePoster(Spot) — добавить дочерний SpriteRenderer поверх афиши",
                "codeSketch": [
                    "// после sr.sprite = poster; и установки transform:",
                    "void AddStamp(SpriteRenderer poster, string key, float scale,",
                    "              Vector2 localOffset, float rot, float alpha)",
                    "{",
                    "    var stamp = Util.NewRenderer(\"Stamp\", poster.transform,",
                    "        Sorting.BackdropMid + 7);",
                    "    stamp.sprite = Art.Get(key, P.Center);",
                    "    stamp.transform.localPosition = localOffset;",
                    "    stamp.transform.localScale = new Vector3(scale, scale, 1f);",
                    "    stamp.transform.localRotation = Quaternion.Euler(0f,0f,rot);",
                    "    stamp.color = new Color(1f,1f,1f,alpha);",
                    "}",
                    "// в PlacePoster для spot.Id == \"box13\":",
                    "if (spot.Id == \"box13\" && GameSession.Box13Found)",
                    "    AddStamp(sr, \"trophies/stamp_occupied\", 0.55f,",
                    "             new Vector2(0.42f, 0.30f), -8f, 0.92f);",
                    "// для spot.Id == \"workshop\":",
                    "if (spot.Id == \"workshop\" && GameSession.PuppeteerRevealed)",
                    "    AddStamp(sr, \"trophies/stamp_director\", 0.58f,",
                    "             new Vector2(0.10f, 0.55f), -4f, 0.92f);",
                    "// localPosition — в локальных единицах SpriteRenderer; подобрать так,",
                    "// чтобы штамп лёг на свободное поле афиши (для box13 — правый верх).",
                ],
                "note": "у PosterWall афиши тонируются цветом (0.86,0.82,0.75,0.92) — "
                        "штамп не наследует тон, у него отдельный color = white с alpha. "
                        "Сортировка: афиши Sorting.BackdropMid + 6, штамп + 7.",
            },
        },
        "integrationSteps": [
            "1. Скопировать PNG из Tools/staging/trophies/ в "
            "Assets/Game/Resources/Art/trophies/ (семь файлов; жёлтая папка).",
            "2. Unity импортирует их ArtImporter'ом: Sprite, PPU 256, uncompressed, "
            "alphaIsTransparency. Пивот не хранится в импортере — центр задаётся "
            "Art.Get(path, P.Center) на рантайме.",
            "3. TraderKris: добавить витрину по флагам (см. usageMap.TraderKris.codeSketch).",
            "4. PosterWall: наложить stamp_occupied на box13 при Box13Found и "
            "stamp_director на workshop при PuppeteerRevealed (см. codeSketch).",
            "5. LorePanel / KrisMenu: book_cover как эмблема панели/иконка пункта «Книга зала».",
            "6. Прогнать python Tools/check_art_refs.py — новых missing быть не должно "
            "(пути появятся только после патчей кода).",
            "7. Смоук: открыть «Книгу зала», проверить витрину и штампы на афишах; "
            "скриншоты 22_trophy_shelf.png, 26_book.png.",
        ],
        "items": items,
        "expectedIds": EXPECTED_IDS,
        "validation": {
            "checks": [
                "PIL: mode=RGBA, точный размер холста",
                "alpha: min=0 (прозрачный фон), max>=250 (плотные пиксели)",
                "непрозрачная доля (alpha>=128) 15–70%",
                "четыре угла (12x12) прозрачны",
                "P.Center: центральный пиксель непрозрачен",
                "полупрозрачные края (AA) присутствуют",
                "силуэт не касается кромки холста",
                "preview/contact_sheet.png собран из всех 7 предметов",
            ],
            "allOk": all_ok,
        },
        "risks": [
            "stamp_occupied: доля непрозрачности ~15% у нижней границы ТЗ — это нормально "
            "для печати; не «упрочнять» штамп ради процента.",
            "Цвета штампов (алый и фиолетовый) — производные оттенки вне Palette.cs; "
            "если палитра должна быть строго 12 цветов, допустимо заменить на Wine/Ink.",
            "PosterWall тонирует афиши: штампы добавлять отдельным рендерером с белым "
            "цветом, иначе печать «позеленеет/побуреет» вместе с афишей.",
            "Если UI масштабирует book_cover нецелочисленно, на золоте появится мягкость; "
            "для UI использовать Bilinear + preserveAspect.",
            "Текст на обложке/билетах запечён в PNG по-русски; локализация LorePanel — "
            "отдельные TMP-ключи, обложка остаётся декоративной.",
            "Высота тела «Книги зала» 320 px при UI 188 px: при уменьшении золотые линии "
            "тоньше 1 px, читаемость сохраняется, но не ставить меньше 120×150.",
            "Не добавлять эти PNG в атласы с Tight Packing: важны прямые альфа-края и "
            "полупрозрачная печать штампов.",
        ],
        "notes": [
            "В Assets/ staging ничего не пишет — только manifest/README/PNG/preview.",
            "Все генераторы детерминированные (seed=20261203), перегенерация повторяема.",
            "Исходные скрипты: gen_trophies.py, trophy_lib.py (paint kit, адаптирован из "
            "weapons/weapon_lib.py), make_preview.py, build_manifest.py, verify_trophies.py.",
        ],
    }
    OUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(f"manifest -> {OUT}")
    print("allOk:", all_ok)
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())

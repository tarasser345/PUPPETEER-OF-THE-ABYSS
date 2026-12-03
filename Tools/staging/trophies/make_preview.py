#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
make_preview.py — контактный лист staging-арта трофеев и «Книги зала».

Собирает preview/contact_sheet.png: все PNG 1:1 с подписями (id, название,
размер, куда идёт), маркерами пивота P.Center, контрактом и мини-мокапами
применения (афиша box13 + штамп, панель «Книги зала», витрина TraderKris).

Запуск:
    python Tools/staging/trophies/make_preview.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trophy_lib as L  # noqa: E402
from trophy_lib import AMBER, BONE, CANDLE, DEEP, GOLD, INK, MOSS, PORCELAIN  # noqa: E402
from trophy_lib import SLATE, TEAL, WINE, mix  # noqa: E402

PREVIEW = HERE / "preview"
POSTERS = HERE.parent / "posters"

ITEMS = [
    dict(id="trophy_score", name="Партитура без нот", size=(192, 160),
         usage="секрет Оперы → витрина TraderKris"),
    dict(id="trophy_ticket", name="Половинка билета № 000013", size=(192, 128),
         usage="секрет Цирка → витрина TraderKris"),
    dict(id="trophy_candle", name="Свеча Тени", size=(96, 160),
         usage="ShadowDefeated → витрина TraderKris"),
    dict(id="trophy_box13", name="Корешок ложи № 13", size=(128, 128),
         usage="Box13Found → витрина / афиша"),
    dict(id="book_cover", name="«Книга зала»", size=(256, 320),
         usage="LorePanel / KrisMenu"),
    dict(id="stamp_occupied", name="Штамп «ЗАНЯТО»", size=(160, 160),
         usage="PosterWall: афиша box13"),
    dict(id="stamp_director", name="Штамп «РЕЖИССЁРСКИЙ ЭКЗЕМПЛЯР»", size=(256, 96),
         usage="PosterWall: афиша workshop"),
]


def load_font(size: int, bold: bool = False):
    return L.font("arial_b" if bold else "arial", size)


def text_w(d, text, font):
    return int(d.textlength(text, font=font))


def make_bg(w: int, h: int) -> Image.Image:
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None, None]
    top = np.array(mix(DEEP, SLATE, 0.22), np.float32)
    bot = np.array(mix(INK, DEEP, 0.35), np.float32)
    grad = top * (1.0 - yy) + bot * yy
    img = np.repeat(np.repeat(grad, w, axis=1), 1, axis=2)
    rng = np.random.default_rng(7)
    noise = rng.normal(0.0, 2.2, (h, w)).astype(np.float32)
    img = np.clip(img + noise[..., None], 0, 255)
    arr = np.empty((h, w, 4), np.uint8)
    arr[..., :3] = img.astype(np.uint8)
    arr[..., 3] = 255
    sheet = Image.fromarray(arr, "RGBA")
    # виньетка
    vig = Image.new("L", (w, h), 0)
    vd = ImageDraw.Draw(vig)
    vd.ellipse([-w * 0.25, -h * 0.30, w * 1.25, h * 1.30], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(max(w, h) * 0.06))
    dark = Image.new("RGBA", (w, h), L.rgba(INK, 255))
    dark.putalpha(ImageChops.invert(vig).point(lambda v: int(v * 0.55)))
    return Image.alpha_composite(sheet, dark)


def rounded_panel(sheet: Image.Image, box, fill, outline, radius=6, width=1):
    layer = Image.new("RGBA", sheet.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)
    return Image.alpha_composite(sheet, layer)


def paste_center(dst, src, cx, cy, alpha=255):
    return L.paste_center(dst, src, cx, cy, alpha)


def draw_pivot_marker(sheet: Image.Image, cx: int, cy: int, color=CANDLE):
    d = ImageDraw.Draw(sheet)
    c = L.rgba(color, 190)
    d.line([(cx - 4, cy), (cx - 1, cy)], fill=c, width=1)
    d.line([(cx + 1, cy), (cx + 4, cy)], fill=c, width=1)
    d.line([(cx, cy - 4), (cx, cy - 1)], fill=c, width=1)
    d.line([(cx, cy + 1), (cx, cy + 4)], fill=c, width=1)
    d.point((cx, cy), fill=L.rgba(CANDLE, 230))


def caption(sheet: Image.Image, cx: int, top: int, item: dict, opaque: float):
    d = ImageDraw.Draw(sheet)
    f_id = load_font(13, bold=True)
    f_name = load_font(12)
    f_meta = load_font(10)
    w = item["size"][0]
    t1 = item["id"]
    t2 = item["name"]
    t3 = f"{item['size'][0]}×{item['size'][1]} px · P.Center · {opaque * 100:.1f}% opaque"
    x1 = cx - text_w(d, t1, f_id) // 2
    d.text((x1, top), t1, font=f_id, fill=L.rgba(PORCELAIN))
    x2 = cx - text_w(d, t2, f_name) // 2
    d.text((x2, top + 18), t2, font=f_name, fill=L.rgba(BONE))
    x3 = cx - text_w(d, t3, f_meta) // 2
    d.text((x3, top + 34), t3, font=f_meta,
           fill=L.rgba(mix(BONE, INK, 0.35)))
    x4 = cx - text_w(d, item["usage"], f_meta) // 2
    d.text((x4, top + 47), item["usage"], font=f_meta,
           fill=L.rgba(mix(AMBER, BONE, 0.35)))


def make_context_strip(sheet: Image.Image, x0: int, y0: int, panel_w: int,
                       panel_h: int, imgs: dict) -> None:
    d = ImageDraw.Draw(sheet)
    gap = 24
    f_cap = load_font(11)
    f_head = load_font(13, bold=True)

    def panel(i: int):
        box = [x0 + i * (panel_w + gap), y0, x0 + i * (panel_w + gap) + panel_w,
               y0 + panel_h]
        rounded_panel(sheet, box, L.rgba(mix(SLATE, INK, 0.45)),
                      L.rgba(mix(TEAL, INK, 0.15)), 6)
        return box

    # 1) афиша box13 + штамп ЗАНЯТО
    box = panel(0)
    poster_path = POSTERS / "box13.png"
    if poster_path.is_file():
        poster = Image.open(poster_path).convert("RGBA")
        scale = 238.0 / poster.height
        poster = L.resize_rgba(poster, (int(round(poster.width * scale)),
                                        int(round(poster.height * scale))))
        px = box[0] + 22
        py = box[1] + 14
        sheet.alpha_composite(poster, (px, py))
        stamp = imgs["stamp_occupied"]
        sc = 0.62
        st = L.resize_rgba(stamp, (int(stamp.width * sc), int(stamp.height * sc)))
        st = L.rotate_rgba(st, -10.0)
        sheet.alpha_composite(st, (px + poster.width - st.width + 16,
                                   py + 26))
    else:
        d.text((box[0] + 14, box[1] + 14), "posters/box13.png", font=f_cap,
               fill=L.rgba(BONE))
    d.text((box[0] + panel_w // 2 - text_w(d, "PosterWall: stamp_occupied поверх афиши box13", f_cap) // 2,
            box[3] + 8), "PosterWall: stamp_occupied поверх афиши box13",
           font=f_cap, fill=L.rgba(BONE))

    # 2) «Книга зала» в панели лора
    box = panel(1)
    paper = [box[0] + 16, box[1] + 14, box[2] - 16, box[3] - 16]
    rounded_panel(sheet, paper, L.rgba(mix(PORCELAIN, BONE, 0.35), 246),
                  L.rgba(mix(INK, WINE, 0.3)), 5)
    book = imgs["book_cover"]
    sc = 104.0 / book.height
    bk = L.resize_rgba(book, (int(round(book.width * sc)),
                              int(round(book.height * sc))))
    sheet.alpha_composite(bk, (paper[0] + 12, paper[1] + 46))
    d.text((paper[0] + 14, paper[1] + 12), "КНИГА ЗАЛА", font=f_head,
           fill=L.rgba(mix(WINE, INK, 0.2)))
    tx = paper[0] + 116
    for i in range(6):
        yy = paper[1] + 58 + i * 20
        ln = 84 if i != 5 else 62
        d.line([(tx, yy), (tx + ln, yy)], fill=L.rgba(mix(WINE, BONE, 0.35), 180),
               width=2)
    d.text((box[0] + panel_w // 2 - text_w(d, "LorePanel / KrisMenu: book_cover как эмблема «Книги зала»", f_cap) // 2,
            box[3] + 8), "LorePanel / KrisMenu: book_cover как эмблема «Книги зала»",
           font=f_cap, fill=L.rgba(BONE))

    # 3) витрина TraderKris
    box = panel(2)
    shelf_y = box[3] - 62
    d.line([(box[0] + 12, shelf_y), (box[2] - 12, shelf_y)],
           fill=L.rgba(mix(WINE, INK, 0.35)), width=3)
    d.line([(box[0] + 12, shelf_y + 3), (box[2] - 12, shelf_y + 3)],
           fill=L.rgba(mix(INK, TEAL, 0.2)), width=2)
    placed = [("trophy_score", 0.60), ("trophy_ticket", 0.60),
              ("trophy_candle", 0.78)]
    widths = []
    for iid, sc in placed:
        im = imgs[iid]
        widths.append(int(round(im.width * sc)))
    total_w = sum(widths) + 12 * (len(placed) - 1)
    xx = box[0] + (panel_w - total_w) // 2
    for (iid, sc) in placed:
        im = imgs[iid]
        im2 = L.resize_rgba(im, (int(round(im.width * sc)),
                                 int(round(im.height * sc))))
        sheet.alpha_composite(im2, (xx, shelf_y - im2.height + 4))
        xx += im2.width + 12
    d.text((box[0] + panel_w // 2 - text_w(d, "TraderKris.BuildReceptionCorner: витрина (масштаб ~0.8)", f_cap) // 2,
            box[3] + 8), "TraderKris.BuildReceptionCorner: витрина (масштаб ~0.8)",
           font=f_cap, fill=L.rgba(BONE))


def main() -> int:
    missing = [it["id"] for it in ITEMS if not (HERE / (it["id"] + ".png")).is_file()]
    if missing:
        print("нет PNG (сначала gen_trophies.py):", missing)
        return 1
    imgs = {it["id"]: Image.open(HERE / (it["id"] + ".png")).convert("RGBA")
            for it in ITEMS}
    metrics = {}
    for it in ITEMS:
        a = np.asarray(imgs[it["id"]])[..., 3]
        metrics[it["id"]] = float((a >= 128).mean())

    pad = 28
    gap_x = 14
    row1 = ITEMS[:4]
    row2 = ITEMS[4:]
    cell1 = 252
    cell2 = 330
    img_h1 = 200
    img_h2 = 344
    cap_h = 66
    header_h = 112
    footer_h = 196
    ctx_head = 34
    ctx_h = 286
    W = pad * 2 + 4 * cell1 + 3 * gap_x
    W2 = pad * 2 + 3 * cell2 + 2 * gap_x
    W = max(W, W2, 1094)
    H = (header_h + img_h1 + cap_h + 10 + img_h2 + cap_h + 12
         + ctx_head + ctx_h + footer_h + pad)

    sheet = make_bg(W, H)
    d = ImageDraw.Draw(sheet)
    f_title = load_font(21, bold=True)
    f_sub = load_font(12)
    f_head = load_font(13, bold=True)
    f_small = load_font(11)
    f_tiny = load_font(10)

    d.text((pad, 16), "PUPPETEERS OF THE ABYSS — трофеи хаба и «Книга зала»",
           font=f_title, fill=L.rgba(PORCELAIN))
    d.text((pad, 46), "staging-арт · PNG RGBA · прозрачный фон · PPU 256 · пивот P.Center · "
                      "палитра Palette.cs · тёмная обводка/потёртости как у оружия и афиш",
           font=f_sub, fill=L.rgba(mix(BONE, INK, 0.25)))
    d.text((pad, 66), "непрозрачная доля каждого предмета 15–70% (alpha ≥ 128) · "
                      "файлы: Assets/Game/Resources/Art/trophies/<id>.png · "
                      "ключ: Art.Get(\"trophies/<id>\", P.Center)",
           font=f_small, fill=L.rgba(mix(AMBER, BONE, 0.25)))
    d.line([(pad, header_h - 12), (W - pad, header_h - 12)],
           fill=L.rgba(mix(AMBER, INK, 0.45)), width=1)

    # --- ряд 1 ---
    row1_w = len(row1) * cell1 + (len(row1) - 1) * gap_x
    x = (W - row1_w) // 2
    y = header_h
    for it in row1:
        cx = x + cell1 // 2
        im = imgs[it["id"]]
        panel = [x + 2, y, x + cell1 - 2, y + img_h1 + 2]
        rounded_panel(sheet, panel, L.rgba(mix(SLATE, INK, 0.50), 220),
                      L.rgba(mix(TEAL, INK, 0.20)), 6)
        iy = y + (img_h1 - im.height) // 2 + 2
        ix = cx - im.width // 2
        sheet.alpha_composite(im, (ix, iy))
        draw_pivot_marker(sheet, cx, iy + im.height // 2)
        caption(sheet, cx, y + img_h1 + 12, it, metrics[it["id"]])
        x += cell1 + gap_x

    # --- ряд 2 ---
    row2_w = len(row2) * cell2 + (len(row2) - 1) * gap_x + 60
    x = (W - row2_w) // 2
    y = header_h + img_h1 + cap_h + 10
    for it in row2:
        cx = x + cell2 // 2
        im = imgs[it["id"]]
        panel = [x + 2, y, x + cell2 - 2, y + img_h2 + 2]
        rounded_panel(sheet, panel, L.rgba(mix(SLATE, INK, 0.50), 220),
                      L.rgba(mix(TEAL, INK, 0.20)), 6)
        iy = y + (img_h2 - im.height) // 2 + 2
        ix = cx - im.width // 2
        sheet.alpha_composite(im, (ix, iy))
        draw_pivot_marker(sheet, cx, iy + im.height // 2)
        caption(sheet, cx, y + img_h2 + 12, it, metrics[it["id"]])
        x += cell2 + gap_x

    # --- мини-мокапы применения ---
    ctx_y = header_h + img_h1 + cap_h + 10 + img_h2 + cap_h + 12
    d.text((pad, ctx_y), "ПРИМЕНЕНИЕ (мини-мокапы, не финальный рендер игры)",
           font=f_head, fill=L.rgba(mix(AMBER, BONE, 0.3)))
    ctx_y += ctx_head
    ctx_x = (W - (3 * 330 + 2 * 24)) // 2
    make_context_strip(sheet, ctx_x, ctx_y, 330, 244, imgs)

    # --- футер ---
    fy = ctx_y + 244 + 58
    d.line([(pad, fy - 8), (W - pad, fy - 8)],
           fill=L.rgba(mix(AMBER, INK, 0.45)), width=1)
    col1 = pad
    col2 = pad + (W - 2 * pad) // 2
    lines1 = [
        "КОНТРАКТ",
        "• PNG RGBA 8-bit, прозрачный внешний фон, углы пустые",
        "• PPU = 256 (Art.Ppu): 256 px = 1.0 юнита",
        "• пивот P.Center = (0.5, 0.5) у всех предметов",
        "• opaque (alpha ≥ 128): 15–70%; края — полупрозрачные",
        "• стиль: Palette.cs (вино/золото/слоновая кость/сажа),",
        "  тёмная обводка, тёплый контровой свет, потёртости, зерно",
    ]
    lines2 = [
        "ИНТЕГРАЦИЯ (Assets/Game/Resources/Art/trophies/*)",
        "• TraderKris.BuildReceptionCorner — витрина по флагам",
        "  OperaSecretFound / CircusSecretFound / Box13Found / ShadowDefeated",
        "• LorePanel / KrisMenu — book_cover как эмблема «Книги зала»",
        "• PosterWall — stamp_occupied поверх box13 (Box13Found),",
        "  stamp_director поверх workshop (PuppeteerRevealed)",
        "• манифест: manifest.json · проверка: verify_trophies.py",
    ]
    for i, line in enumerate(lines1):
        d.text((col1, fy + i * 17), line, font=f_small,
               fill=L.rgba(mix(BONE, INK, 0.10 if i == 0 else 0.38)))
    for i, line in enumerate(lines2):
        d.text((col2, fy + i * 17), line, font=f_small,
               fill=L.rgba(mix(BONE, INK, 0.10 if i == 0 else 0.38)))

    PREVIEW.mkdir(parents=True, exist_ok=True)
    out = PREVIEW / "contact_sheet.png"
    sheet.convert("RGB").save(out, "PNG", optimize=True)
    print(f"contact sheet -> {out} ({sheet.width}x{sheet.height})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

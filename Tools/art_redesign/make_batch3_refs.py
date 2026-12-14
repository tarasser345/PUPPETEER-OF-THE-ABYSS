#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PUPPETEERS OF THE ABYSS - Batch 3 reference cards (task-11).

For tomorrow's Gemini prompts: one clean full-body reference per character,
1024x1024 JPG, flat bright green #00FF00 background, no text / no frames.

Source (from Assets, read-only):
  characters/<id>/poses/idle.png   if it exists ("current best idle")
  characters/<id>/body.png         otherwise
The character is alpha-cropped, scaled to ~880 px tall (width-clamped so it is
never cropped), centred horizontally and placed with its feet 50 px above the
bottom edge (bottom pixel row = 974).

Outputs (Tools/art_redesign/batch3_refs/):
  hero_reference.jpg               x1
  boss_<id>.jpg                    x6  (usher, richter, bonnie, puppeteer, black, director)
  enemy_<id>.jpg                   x15 (usher..workshop_doll)
  refs_sheet.jpg                        contact sheet of all 22
  refs_manifest.tsv                     machine-readable mapping + placement numbers
  README.md                             notes

Deterministic: fixed order, fixed thresholds, fixed JPEG settings, no timestamps.
Run:  python Tools/art_redesign/make_batch3_refs.py
"""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CHARS = os.path.join(ROOT, "Assets", "Game", "Resources", "Art", "characters")
OUT = os.path.join(ROOT, "Tools", "art_redesign", "batch3_refs")

SIZE = 1024
BG = (0, 255, 0)          # #00FF00, flat
TARGET_H = 880            # character bbox height on the card
FOOT_MARGIN = 50          # px from feet to the bottom edge
SIDE_MIN = 30             # px: minimum side margin when width-clamping
JPEG_QUALITY = 95
JPEG_SUBSAMPLING = 0      # 4:4:4 -> flat green stays flat

HERO = ("hero_reference", "hero", "player")
BOSS_IDS = ["usher", "richter", "bonnie", "puppeteer", "black", "director"]
ENEMY_IDS = [
    "usher", "porter", "guard", "executioner", "conductor", "violinist",
    "chandelier", "juggler", "strongman", "clown", "warden", "judge",
    "trainee", "workshop_apprentice", "workshop_doll",
]


def cards():
    """Ordered list of (out_name, group, char_id). 22 cards, deterministic order."""
    out = [HERO]
    for i in BOSS_IDS:
        out.append(("boss_" + i, "boss", "boss_" + i))
    for i in ENEMY_IDS:
        out.append(("enemy_" + i, "enemy", i))
    return out


def pick_source(char_id):
    """Return (abs_path, rel_to_characters, kind). poses/idle.png if present, else body.png."""
    idle = os.path.join(CHARS, char_id, "poses", "idle.png")
    if os.path.exists(idle):
        return idle, char_id + "/poses/idle.png", "poses/idle.png"
    body = os.path.join(CHARS, char_id, "body.png")
    return body, char_id + "/body.png", "body.png"


def _resize_f(ch, w, h):
    """Resize a float32 [0..1] single channel with LANCZOS; returns float32."""
    im = Image.fromarray(ch.astype(np.float32), mode="F")
    return np.asarray(im.resize((w, h), Image.Resampling.LANCZOS), dtype=np.float32)


def make_card(src_path):
    """Render a 1024x1024 RGB uint8 card from one RGBA source. Premultiplied resize."""
    im = Image.open(src_path).convert("RGBA")
    arr = np.asarray(im, dtype=np.float32) / 255.0
    alpha = arr[..., 3]
    ys, xs = np.where(alpha > 0.0)
    if len(xs) == 0:
        raise ValueError("empty alpha: " + src_path)
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    crop = arr[y0:y1, x0:x1]
    bh, bw = crop.shape[0], crop.shape[1]

    scale = TARGET_H / float(bh)
    max_w = SIZE - 2 * SIDE_MIN
    if bw * scale > max_w:
        scale = max_w / float(bw)
    tw = max(1, int(round(bw * scale)))
    th = max(1, int(round(bh * scale)))

    a = crop[..., 3]
    prem = crop[..., :3] * a[..., None]
    ra = np.clip(_resize_f(a, tw, th), 0.0, 1.0)
    rp = np.stack([np.clip(_resize_f(prem[..., c], tw, th), 0.0, 1.0) for c in range(3)], axis=-1)

    canvas = np.zeros((SIZE, SIZE, 3), np.float32)
    canvas[..., 0] = BG[0] / 255.0
    canvas[..., 1] = BG[1] / 255.0
    canvas[..., 2] = BG[2] / 255.0

    px = (SIZE - tw) // 2
    py = SIZE - FOOT_MARGIN - th
    if px < 0 or py < 0:
        raise ValueError("card overflow: " + src_path)
    bg = np.array(BG, np.float32) / 255.0
    canvas[py:py + th, px:px + tw] = rp + (1.0 - ra[..., None]) * bg[None, None, :]

    rgb = np.round(np.clip(canvas, 0.0, 1.0) * 255.0).astype(np.uint8)
    return rgb, dict(src_w=im.width, src_h=im.height, x0=x0, y0=y0, bw=bw, bh=bh,
                     scale=scale, px=px, py=py, tw=tw, th=th)


def save_card(rgb, path):
    Image.fromarray(rgb, "RGB").save(path, "JPEG", quality=JPEG_QUALITY,
                                     subsampling=JPEG_SUBSAMPLING, optimize=True)


def check_card(path):
    """Verify a saved card: 1024x1024 RGB JPEG, flat #00FF00 bg, content placement, no clipping."""
    im = Image.open(path)
    assert im.size == (SIZE, SIZE), (path, im.size)
    assert im.format == "JPEG" and im.mode == "RGB", (path, im.format, im.mode)
    a = np.asarray(im, dtype=np.int16)
    # background sample: 20-px border frame
    border = np.concatenate([
        a[:20].reshape(-1, 3), a[-20:].reshape(-1, 3),
        a[:, :20].reshape(-1, 3), a[:, -20:].reshape(-1, 3)])
    dev = np.abs(border - np.array(BG, dtype=np.int16)).max(axis=1)
    # content mask: differs noticeably from the green bg
    diff = np.abs(a - np.array(BG, dtype=np.int16)).max(axis=2)
    ys, xs = np.where(diff > 40)
    return dict(top=int(ys.min()), bottom=int(ys.max()), left=int(xs.min()), right=int(xs.max()),
                h=int(ys.max() - ys.min() + 1), w=int(xs.max() - xs.min() + 1),
                cx=float((xs.min() + xs.max()) / 2.0),
                bg_maxdev=int(dev.max()), bg_meandev=float(dev.mean()))


# ----------------------------------------------------------------------------- contact sheet
def _font(name, size):
    for cand in (name, "C:/Windows/Fonts/" + name):
        try:
            return ImageFont.truetype(cand, size)
        except Exception:
            pass
    try:
        return ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", size)
    except Exception:
        return ImageFont.load_default()


def build_sheet(items, sheet_path):
    """items: list of dicts {name, group, kind, path}. 6 columns, labelled; dark sheet bg."""
    cols = 6
    cw, ch = 300, 318
    thumb = 270
    pad_x, pad_y = 18, 92
    rows = (len(items) + cols - 1) // cols
    W = cols * cw + 2 * pad_x
    H = pad_y + rows * ch + 34
    sheet = Image.new("RGB", (W, H), (13, 11, 17))
    dr = ImageDraw.Draw(sheet)
    f_title = _font("segoeuib.ttf", 26)
    f_sub = _font("segoeui.ttf", 14)
    f_name = _font("segoeuib.ttf", 15)
    f_src = _font("segoeui.ttf", 11)

    dr.text((pad_x, 16), "PUPPETEERS OF THE ABYSS  /  BATCH 3 REFERENCES  /  22 characters", font=f_title, fill=(243, 226, 188))
    dr.text((pad_x, 52), "1024x1024 JPG  ·  flat #00FF00  ·  no text / no frame  ·  best idle (poses/idle.png) or body.png  ·  height ~880 px  ·  feet at y=974 (margin 50 px)  ·  centred",
            font=f_sub, fill=(150, 143, 128))

    group_col = {"hero": (245, 222, 150), "boss": (255, 178, 92), "enemy": (196, 205, 216)}
    for k, it in enumerate(items):
        x = pad_x + (k % cols) * cw
        y = pad_y + (k // cols) * ch
        im = Image.open(it["path"]).convert("RGB").resize((thumb, thumb), Image.Resampling.LANCZOS)
        sheet.paste(im, (x + (cw - thumb) // 2, y))
        dr.rectangle([x + (cw - thumb) // 2, y, x + (cw - thumb) // 2 + thumb - 1, y + thumb - 1], outline=(44, 40, 36))
        dr.text((x + (cw - thumb) // 2, y + thumb + 5), it["name"], font=f_name, fill=group_col.get(it["group"], (230, 226, 216)))
        src = it["kind"]
        if src == "poses/idle.png":
            src = "best idle: poses/idle.png"
        dr.text((x + (cw - thumb) // 2, y + thumb + 24), src, font=f_src, fill=(136, 130, 120))

    # legend / footer
    ly = pad_y + rows * ch + 6
    dr.text((pad_x, ly), "hero x1  ·  bosses x6  ·  enemies x15 = 22 refs   |   files: *.jpg in this folder  ·  mapping: refs_manifest.tsv  ·  generator: Tools/art_redesign/make_batch3_refs.py",
            font=f_src, fill=(140, 134, 122))
    sheet.save(sheet_path, "JPEG", quality=90, optimize=True)


def write_readme():
    lines = [
        "# Batch 3 references (task-11)",
        "",
        "Чистые референсы по одному персонажу для промптов Gemini (Batch 3).",
        "Сгенерировано из Assets/Game/Resources/Art/characters скриптом",
        "Tools/art_redesign/make_batch3_refs.py (детерминированно, Assets не изменяются).",
        "",
        "## Спецификация карточек",
        "",
        "- 1024×1024 JPG (RGB, quality 95, subsampling 4:4:4), фон — ровный #00FF00.",
        "- Без текста, рамок, теней и подложек — только персонаж на зелёном.",
        "- Источник: characters/<id>/poses/idle.png, если есть (текущий best idle), иначе characters/<id>/body.png.",
        "- Персонаж вырезан по alpha-bbox (alpha > 0), масштабирован LANCZOS (premultiplied alpha)",
        "  до высоты 880 px (ширина ограничена 964 px, чтобы ничего не обрезать),",
        "  центрирован по X; нижняя точка персонажа — y = 974 (margin 50 px до низа).",
        "- Ничего не обрезается: сверху остаётся ~94 px, по бокам — не меньше 30 px.",
        "- Порядок и имена файлов фиксированы; никаких timestamp-полей в выводе.",
        "",
        "## Файлы",
        "",
        "- hero_reference.jpg — герой (player, poses/idle.png).",
        "- boss_<id>.jpg ×6 — usher, richter, bonnie, puppeteer, black, director.",
        "- enemy_<id>.jpg ×15 — usher, porter, guard, executioner, conductor, violinist,",
        "  chandelier, juggler, strongman, clown, warden, judge, trainee, workshop_apprentice, workshop_doll.",
        "- refs_sheet.jpg — контактный лист всех 22 карточек с подписями.",
        "- refs_manifest.tsv — таблица: файл → группа/id → источник → bbox → масштаб → позиция.",
        "- README.md — этот файл.",
        "",
        "## Запуск",
        "",
        "    python Tools/art_redesign/make_batch3_refs.py",
        "",
        "Скрипт пишет карточки, refs_sheet.jpg, refs_manifest.tsv и печатает проверку",
        "(размер/формат, фон #00FF00, bbox контента, отсутствие обрезки).",
        "",
    ]
    return "\n".join(lines)


def main():
    os.makedirs(OUT, exist_ok=True)
    items = []
    manifest_lines = ["file\tgroup\tid\tsource\tsrc_w\tsrc_h\tbbox_x0\tbbox_y0\tbbox_w\tbbox_h\tscale\tplace_x\tplace_y\tplace_w\tplace_h\tcontent_top\tcontent_bottom\tcontent_left\tcontent_right\tbg_maxdev"]
    failures = []
    for name, group, char_id in cards():
        src_path, rel, kind = pick_source(char_id)
        if not os.path.exists(src_path):
            failures.append("MISSING SOURCE " + src_path)
            continue
        rgb, meta = make_card(src_path)
        out_path = os.path.join(OUT, name + ".jpg")
        save_card(rgb, out_path)
        ct = check_card(out_path)
        # sanity: content must not touch the canvas edge and must be ~880 tall
        if ct["top"] < 20 or ct["left"] < 20 or ct["right"] > SIZE - 21 or ct["bottom"] > SIZE - 21:
            failures.append("%s content too close to edge: %s" % (name, ct))
        if abs(ct["h"] - TARGET_H) > 8:
            failures.append("%s content height %d (target %d)" % (name, ct["h"], TARGET_H))
        if abs(ct["cx"] - (SIZE - 1) / 2.0) > 12:
            failures.append("%s not centred: cx %.1f" % (name, ct["cx"]))
        items.append(dict(name=name, group=group, kind=kind, path=out_path))
        manifest_lines.append("\t".join(str(v) for v in [
            name + ".jpg", group, char_id, rel, meta["src_w"], meta["src_h"],
            meta["x0"], meta["y0"], meta["bw"], meta["bh"], "%.5f" % meta["scale"],
            meta["px"], meta["py"], meta["tw"], meta["th"],
            ct["top"], ct["bottom"], ct["left"], ct["right"], ct["bg_maxdev"]]))
        print("%-28s <- %-38s %4dx%-4d -> placed (%d,%d) %dx%d  content top %d bottom %d  bg maxdev %d" % (
            name, rel, meta["bw"], meta["bh"], meta["px"], meta["py"], meta["tw"], meta["th"],
            ct["top"], ct["bottom"], ct["bg_maxdev"]))

    with open(os.path.join(OUT, "refs_manifest.tsv"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(manifest_lines) + "\n")
    with open(os.path.join(OUT, "README.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(write_readme())

    build_sheet(items, os.path.join(OUT, "refs_sheet.jpg"))
    print("cards:", len(items), "| sheet: refs_sheet.jpg | manifest rows:", len(manifest_lines) - 1)
    if failures:
        print("FAILURES:")
        for x in failures:
            print("  ", x)
        return 1
    print("OK: %d refs (hero 1 + bosses 6 + enemies 15)" % len(items))
    return 0


if __name__ == "__main__":
    sys.exit(main())

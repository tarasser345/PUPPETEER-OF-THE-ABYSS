# -*- coding: utf-8 -*-
"""
act2_lib.py — общий фундамент арт-пакета Акта II «Кукольная мастерская».

Пакет — staging: пишет ТОЛЬКО в Tools/staging/act2/. В Assets/ и код игры ничего
не меняется. Генератор переиспользует «кисти» прошлых арт-агентов (read-only):

  * Tools/staging/costumes/costume_lib.py  — перекраска/варп/оверлеи/финишинг костюмов;
  * Tools/staging/costumes/costume_defs.py — готовые примитивы (эполеты, воротники,
    стили обуви/ног, канты, стежки, воск, бахрома) и палитра;
  * Tools/staging/heads/src/heads_lib.py   — живопись масок, шеи, трещины, кинцуги,
    глаза/рты, финишинг головы 160×160;
  * Tools/staging/weapons/weapon_lib.py    — суперсэмплированный Paint, рампы материалов,
    финишинг оружия и проверка контракта P.Blade.

Палитра — строго Assets/Game/Scripts/Core/Palette.cs (12 цветов) и их смеси.
PPU = 256. Пивоты — как в Art.cs: Torso/Limb/Foot/Scarf/Head/Blade/Center.
"""

from __future__ import annotations

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ----------------------------------------------------------------------------
# Пути и зависимости
# ----------------------------------------------------------------------------

ROOT = r"E:\PUPPETEERS OF THE ABYSS"
STAGE = os.path.join(ROOT, "Tools", "staging", "act2")
BASE_PLAYER = os.path.join(ROOT, "Assets", "Game", "Resources", "Art", "player")

_COSTUMES_PKG = os.path.join(ROOT, "Tools", "staging", "costumes")
_HEADS_PKG = os.path.join(ROOT, "Tools", "staging", "heads", "src")
_WEAPONS_PKG = os.path.join(ROOT, "Tools", "staging", "weapons")

for _p in (_COSTUMES_PKG, _HEADS_PKG, _WEAPONS_PKG):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import costume_lib as CL          # noqa: E402
import costume_defs as CD         # noqa: E402
import heads_lib as HL            # noqa: E402
import weapon_lib as WL           # noqa: E402

# ----------------------------------------------------------------------------
# Палитра (Palette.cs) и «семантические» смеси
# ----------------------------------------------------------------------------

INK = CL.INK
DEEP = CL.DEEP
SLATE = CL.SLATE
TEAL = CL.TEAL
MOSS = CL.MOSS
WINE = CL.WINE
EMBER = CL.EMBER
AMBER = CL.AMBER
CANDLE = CL.CANDLE
BONE = CL.BONE
PORCELAIN = CL.PORCELAIN
GOLD = CL.GOLD

PAL = CL.PAL
mix = CL.mix
shade = CL.shade
rgba = CL.rgba

# Общие материалы мастерской (используются костюмами, оружием и декором).
WOOD = mix(AMBER, WINE, 0.42)              # тёплое дерево
WOOD_LIGHT = mix(WOOD, CANDLE, 0.30)
WOOD_DARK = mix(WOOD, INK, 0.55)
WOOD_GREY = mix(BONE, WINE, 0.55)          # серая древесина (шарниры)
LEATHER = mix(EMBER, INK, 0.62)            # кожаный фартук
LEATHER_LIGHT = mix(LEATHER, AMBER, 0.30)
LEATHER_DARK = mix(LEATHER, INK, 0.45)
THREAD = mix(BONE, CANDLE, 0.35)           # светлая нить
THREAD_DIM = mix(THREAD, SLATE, 0.30)
BRASS = GOLD
BRASS_DARK = mix(GOLD, INK, 0.55)
BRASS_LIGHT = mix(AMBER, CANDLE, 0.35)
STEEL = mix(SLATE, BONE, 0.18)
STEEL_DARK = mix(SLATE, INK, 0.45)
STEEL_LIGHT = mix(SLATE, BONE, 0.52)
PRIMER = mix(PORCELAIN, BONE, 0.30)        # белая грунтовка
PRIMER_DARK = mix(PORCELAIN, SLATE, 0.42)
PRIMER_WARM = mix(PORCELAIN, CANDLE, 0.22)
PENCIL = mix(EMBER, WINE, 0.40)            # разметка сборщика
SAWDUST = mix(BONE, CANDLE, 0.45)

RIM = mix(AMBER, CANDLE, 0.30)
RIM_COOL = mix(TEAL, BONE, 0.35)

# Контракт холстов/пивотов (как Art.cs + docs/03)
PPU = 256
PART_SPECS = dict(CL.PART_SPECS)
PART_ORDER = ["torso", "arm_upper", "arm_lower", "leg_upper", "leg_lower", "foot"]
HEAD_SIZE = (160, 160)
HEAD_PIVOT = (0.5, 0.0)
WEAPON_PIVOT = (0.5, 0.0)    # P.Blade
CENTER_PIVOT = (0.5, 0.5)    # P.Center
PROP_HANG_PIVOT = (0.5, 0.0)  # верх по центру: за эту точку подвешивают
ENV_SIZE = (1024, 512)

# Каталоги вывода
COST_DIR = os.path.join(STAGE, "costumes")
HEAD_DIR = os.path.join(STAGE, "heads")
WEAPON_DIR = os.path.join(STAGE, "weapons")
ENV_DIR = os.path.join(STAGE, "env")
PROP_DIR = os.path.join(STAGE, "props")
PREVIEW_DIR = os.path.join(STAGE, "preview")

ALL_DIRS = [STAGE, COST_DIR, HEAD_DIR, WEAPON_DIR, ENV_DIR, PROP_DIR, PREVIEW_DIR]

# ----------------------------------------------------------------------------
# Служебное
# ----------------------------------------------------------------------------


def ensure_dirs():
    for d in ALL_DIRS:
        os.makedirs(d, exist_ok=True)


def deps_report():
    """Файлы общих кистей, от которых зависит генератор (read-only)."""
    return {
        "costume_lib": os.path.join(_COSTUMES_PKG, "costume_lib.py"),
        "costume_defs": os.path.join(_COSTUMES_PKG, "costume_defs.py"),
        "heads_lib": os.path.join(_HEADS_PKG, "heads_lib.py"),
        "weapon_lib": os.path.join(_WEAPONS_PKG, "weapon_lib.py"),
        "palette": os.path.join(ROOT, "Assets", "Game", "Scripts", "Core", "Palette.cs"),
        "art_pivots": os.path.join(ROOT, "Assets", "Game", "Scripts", "Core", "Art.cs"),
        "base_player": BASE_PLAYER,
    }


def save_png(img: Image.Image, path: str) -> None:
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    img.save(path, "PNG", optimize=True)


def load_base(part: str) -> Image.Image:
    return Image.open(os.path.join(BASE_PLAYER, part + ".png")).convert("RGBA")


# ----------------------------------------------------------------------------
# Нейтральный «студийный» фон и сборка куклы (как PuppetRig)
# ----------------------------------------------------------------------------

BG_TOP = (44, 47, 56)
BG_BOT = (23, 25, 31)


def sprites_on_ground(top, bottom, w, h) -> Image.Image:
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    t = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    a = np.array(top, dtype=np.float32)[None, :] * (1.0 - t) + \
        np.array(bottom, dtype=np.float32)[None, :] * t
    rgb = np.repeat(a[:, None, :], w, axis=1)
    arr[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    arr[..., 3] = 255
    return Image.fromarray(arr, "RGBA")


def _ground_shadow(canvas, cx, cy, rx=120.0, ry=17.0):
    W, H = canvas.size
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    alpha = np.clip(1.0 - d, 0, 1) ** 1.6 * 110
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    arr[..., :3] = 6
    arr[..., 3] = alpha.astype(np.uint8)
    return Image.alpha_composite(canvas, Image.fromarray(arr, "RGBA"))


def blit_unit(canvas, part, unit_x, unit_y, pivot, ground_y):
    """unit_x/unit_y — позиция пивота в юнитах от «пятки» (y вверх)."""
    px_x = unit_x * PPU
    px_y = unit_y * PPU
    left = px_x - pivot[0] * part.width
    bottom = px_y - pivot[1] * part.height
    top = ground_y - bottom - part.height
    canvas.alpha_composite(part, (int(round(left)), int(round(top))))


def rotate_about_pivot(img: Image.Image, angle_deg: float, pivot):
    """Повернуть спрайт на angle_deg (PIL: против часовой) вокруг пивота.

    Возвращает (повёрнутое изображение, новые координаты пивота в нём).
    Используется только в превью: в игре оружие крепится под 118°
    (PuppetRig.cs:139-141).
    """
    rot = img.rotate(angle_deg, resample=Image.BICUBIC, expand=True)
    cx, cy = img.width / 2.0, img.height / 2.0
    ncx, ncy = rot.width / 2.0, rot.height / 2.0
    th = math.radians(angle_deg)
    co, si = math.cos(th), math.sin(th)
    dx, dy = pivot[0] - cx, pivot[1] - cy
    nx = ncx + co * dx + si * dy
    ny = ncy - si * dx + co * dy
    return rot, (nx, ny)


def blit_pivot(canvas, img, pivot_px, X, Y):
    """Вставить img так, чтобы точка pivot_px попала в (X, Y) холста."""
    canvas.alpha_composite(img, (int(round(X - pivot_px[0])),
                                 int(round(Y - pivot_px[1]))))


def assemble(parts, head_path=None, head_scale=1.0, weapon_path=None,
             with_scarf=False, W=520, H=760, weapon_angle=-34.0) -> Image.Image:
    """Сборка как PuppetRig.Build: те же позиции в юнитах, PPU=256, лицом вправо.

    Оружие в превью повёрнуто на `weapon_angle` (для читаемости); в игре
    localRotation = 118° (PuppetRig.cs:139-141).
    """
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ox = W // 2
    ground = H - 66
    base_x = ox / PPU
    canvas = _ground_shadow(canvas, ox, ground + 12)

    def add(img, ux, uy, piv):
        blit_unit(canvas, img, ux + base_x, uy, piv, ground)

    hips = 0.98
    for sgn in (-1, 1):
        hx = sgn * 0.12
        add(parts["leg_upper"], hx, hips, (0.5, 1.0))
        add(parts["leg_lower"], hx, hips - 0.52, (0.5, 1.0))
        add(parts["foot"], hx, hips - 0.52 - 0.46, (0.35, 0.70))
    add(parts["torso"], 0.0, hips, (0.5, 0.0))
    if with_scarf and "scarf" in parts:
        add(parts["scarf"], 0.02, hips + 0.74 - 0.12, (0.06, 0.55))
    if head_path and os.path.exists(head_path):
        head = Image.open(head_path).convert("RGBA")
        if abs(head_scale - 1.0) > 1e-4:
            head = head.resize((max(1, int(round(head.width * head_scale))),
                                max(1, int(round(head.height * head_scale)))),
                               Image.LANCZOS)
        add(head, 0.0, hips + 0.74, (0.5, 0.0))
    for sgn in (-1, 1):
        sx = sgn * 0.24
        add(parts["arm_upper"], sx, hips + 0.64, (0.5, 1.0))
        add(parts["arm_lower"], sx, hips + 0.64 - 0.46, (0.5, 1.0))
    if weapon_path and os.path.exists(weapon_path):
        weapon = Image.open(weapon_path).convert("RGBA")
        # рука правой (передней) руки: плечо 0.64 + локоть -0.46 + кисть -0.40
        hand_x = (0.24 + base_x) * PPU
        hand_y = ground - (hips + 0.64 - 0.46 - 0.40) * PPU
        rot, piv = rotate_about_pivot(weapon, weapon_angle,
                                      (weapon.width * 0.5, weapon.height))
        blit_pivot(canvas, rot, piv, hand_x, hand_y)
    bbox = canvas.getbbox()
    return canvas.crop(bbox) if bbox else canvas


def render_character_preview(parts, head_path, out_path, head_scale=1.0,
                             weapon_path=None, with_scarf=False,
                             weapon_angle=-34.0) -> Image.Image:
    puppet = assemble(parts, head_path, head_scale, weapon_path, with_scarf,
                      weapon_angle=weapon_angle)
    pad = 20
    W, H = puppet.width + pad * 2, puppet.height + pad * 2 + 10
    bg = sprites_on_ground(BG_TOP, BG_BOT, W, H)
    d = ImageDraw.Draw(bg)
    d.line([(0, H - 30), (W, H - 30)], fill=(58, 62, 72, 255), width=1)
    bg.alpha_composite(puppet, (pad, pad))
    save_png(bg, out_path)
    return bg


# ----------------------------------------------------------------------------
# Метрики и валидация контракта
# ----------------------------------------------------------------------------


def alpha_array(img):
    return np.asarray(img.convert("RGBA").getchannel("A"))


def alpha_metrics(img: Image.Image):
    a = alpha_array(img)
    ys, xs = np.where(a > 8)
    bbox = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None
    return {
        "size": [int(img.width), int(img.height)],
        "mode": img.mode,
        "bbox": bbox,
        "opaque8": round(float((a > 8).mean()), 4),
        "opaque128": round(float((a >= 128).mean()), 4),
        "alphaMax": int(a.max()),
        "alphaMin": int(a.min()),
    }


def coverage_ok(img: Image.Image, lo=0.10, hi=0.80):
    c = float((alpha_array(img) > 8).mean())
    return lo <= c <= hi, round(c, 4)


def corner_clear(img: Image.Image, limit=4) -> bool:
    a = alpha_array(img)
    return all(int(v) <= limit for v in (a[0, 0], a[0, -1], a[-1, 0], a[-1, -1]))


def anchor_ok(part: str, img: Image.Image) -> bool:
    """Суставная зона пивота непрозрачна — как в проверке костюмов."""
    a = alpha_array(img)
    H, W = a.shape
    if part == "torso":
        return int(a[H - 3, W // 2]) > 40
    if part in ("arm_upper", "arm_lower", "leg_upper", "leg_lower"):
        return int(a[2, W // 2]) > 40
    if part == "foot":
        px, py = int(0.35 * W), int((1 - 0.70) * H)
        return int(a[max(0, py - 2):py + 3, max(0, px - 2):px + 3].max()) > 40
    if part == "scarf":
        px, py = int(0.06 * W), int(0.55 * H)
        return int(a[max(0, py - 3):py + 4, max(0, px - 3):px + 4].max()) > 40
    return True


def validate_costume_part(costume_id: str, part: str, img: Image.Image) -> dict:
    size_expected = PART_SPECS[part][0]
    piv = PART_SPECS[part][1]
    ok_cov, cov = coverage_ok(img)
    rec = {
        "part": part,
        "file": "costumes/%s/%s.png" % (costume_id, part),
        "size": [img.width, img.height],
        "pivot": [piv[0], piv[1]],
        "sizeOk": tuple(img.size) == tuple(size_expected),
        "modeOk": img.mode == "RGBA",
        "cornerClear": corner_clear(img),
        "opaque": cov,
        "opaqueOk": ok_cov,
        "anchorOk": anchor_ok(part, img),
    }
    rec["ok"] = bool(rec["sizeOk"] and rec["modeOk"] and rec["cornerClear"]
                     and rec["opaqueOk"] and rec["anchorOk"])
    return rec


def validate_head(img: Image.Image, neck_width=34) -> dict:
    a = alpha_array(img)
    H, W = a.shape
    half = int(round(neck_width / 2.0))
    neck_col = a[152:160, W // 2 - 2:W // 2 + 3]
    neck_opaque = float((neck_col >= 250).mean()) if neck_col.size else 0.0
    bottom_row = a[H - 1, W // 2 - half:W // 2 + half]
    rec = {
        "size": [W, H],
        "pivot": [HEAD_PIVOT[0], HEAD_PIVOT[1]],
        "sizeOk": (W, H) == HEAD_SIZE,
        "modeOk": img.mode == "RGBA",
        "cornerClear": corner_clear(img),
        "neckBottomOpaque": round(float((bottom_row >= 250).mean()), 3),
        "neckPlugOpaque": round(neck_opaque, 3),
    }
    ok_cov, cov = coverage_ok(img, 0.28, 0.78)
    rec["opaque"] = cov
    rec["opaqueOk"] = ok_cov
    rec["ok"] = bool(rec["sizeOk"] and rec["modeOk"] and rec["cornerClear"]
                     and rec["opaqueOk"] and rec["neckBottomOpaque"] > 0.99)
    return rec


def validate_prop(img: Image.Image, size, pivot_kind="center") -> dict:
    ok_cov, cov = coverage_ok(img)
    a = alpha_array(img)
    rec = {
        "size": [img.width, img.height],
        "sizeOk": tuple(img.size) == tuple(size),
        "modeOk": img.mode == "RGBA",
        "cornerClear": corner_clear(img),
        "opaque": cov,
        "opaqueOk": ok_cov,
    }
    if pivot_kind == "top-center":
        w = img.width
        rec["pivot"] = list(PROP_HANG_PIVOT)
        rec["anchorOk"] = int(a[0:3, w // 2 - 1:w // 2 + 2].max()) > 40
    else:
        rec["pivot"] = list(CENTER_PIVOT)
        h, w = a.shape
        rec["anchorOk"] = int(a[h // 2 - 1:h // 2 + 1, w // 2 - 1:w // 2 + 1].max()) > 40
    rec["ok"] = bool(rec["sizeOk"] and rec["modeOk"] and rec["cornerClear"]
                     and rec["opaqueOk"] and rec["anchorOk"])
    return rec


# ----------------------------------------------------------------------------
# Шрифты и подписи
# ----------------------------------------------------------------------------


def font(size=14, bold=False):
    names = []
    if bold:
        names += [r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\segoeuib.ttf",
                  r"C:\Windows\Fonts\tahomabd.ttf"]
    names += [r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\segoeui.ttf",
              r"C:\Windows\Fonts\tahoma.ttf"]
    for path in names:
        try:
            if os.path.exists(path):
                return ImageFont.truetype(path, size)
        except Exception:
            pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def text(d, xy, s, size=13, fill=BONE, bold=False, anchor=None):
    f = font(size, bold)
    d.text(xy, s, font=f, fill=rgba(fill), anchor=anchor)
    return f


def text_width(d, s, size=13, bold=False):
    return int(d.textlength(s, font=font(size, bold)))


def dashed_line(d, x0, x1, y, color, dash=6, width=1):
    x = x0
    while x < x1:
        d.line([(x, y), (min(x + dash, x1), y)], fill=rgba(color), width=width)
        x += dash * 2

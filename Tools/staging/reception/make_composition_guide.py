# -*- coding: utf-8 -*-
"""
Composition guide for the reception rework (Puppeteers of the Abyss).

Draws:
  A. current in-game screenshot + new zone overlay (approx. on the reference crop);
  B. exact world-unit elevation for the new 12x6 painted set;
  C. three composition variants (A / B / C) + recommendation.

Run: bundled python with Pillow.
Output: composition_guide.png
"""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, "reference_ingame.png")
OUT = os.path.join(HERE, "composition_guide.png")

# --------------------------------------------------------------------------- #
#  palette
# --------------------------------------------------------------------------- #
BG = (16, 12, 17)
PANEL = (26, 20, 24)
PANEL2 = (23, 18, 22)
INK = (10, 8, 11)
GOLD = (176, 138, 62)
GOLD_L = (201, 164, 92)
CANDLE = (255, 227, 176)
BONE = (217, 205, 184)
PORC = (239, 230, 214)
WINE = (110, 36, 48)
WINE_L = (150, 62, 78)
GREEN = (92, 168, 108)
GREEN_D = (44, 92, 58)
BLUE = (86, 150, 210)
MAGENTA = (206, 92, 156)
YELLOW = (232, 188, 78)
CYAN = (86, 188, 196)
ORANGE = (214, 132, 62)
RED = (212, 74, 66)
GREY = (138, 130, 122)

FONT_DIR = r"C:\Windows\Fonts"


def font(name, size):
    path = os.path.join(FONT_DIR, name)
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


F_TITLE = font("georgiab.ttf", 40)
F_SUB = font("georgiab.ttf", 22)
F_H = font("segoeuib.ttf", 26)
F_H2 = font("segoeuib.ttf", 20)
F_B = font("segoeui.ttf", 18)
F_S = font("segoeui.ttf", 15)
F_XS = font("segoeui.ttf", 13)
F_MONO = font("consola.ttf", 13)

W, H = 2400, 1520
img = Image.new("RGBA", (W, H), BG + (255,))
d = ImageDraw.Draw(img)

# PIL's ImageDraw.text on RGBA needs a 4-tuple; our palette constants are RGB.
# Wrap text/multiline_text so callers may pass either 3- or 4-tuples.
_orig_text = d.text
_orig_multiline = d.multiline_text


def _rgba(color):
    if isinstance(color, tuple) and len(color) == 3:
        return color + (255,)
    return color


def _normalize_args(args):
    # Our calls in the artist style are d.text(xy, s, FONT, COLOR), while PIL's
    # positional order is (xy, text, fill, font, ...). Detect and swap.
    if len(args) >= 2 and not isinstance(args[0], tuple) and isinstance(args[1], tuple):
        args = (args[1], args[0]) + args[2:]
    if len(args) >= 2 and isinstance(args[1], tuple) and len(args[1]) == 3:
        args = (args[0], args[1] + (255,)) + args[2:]
    elif len(args) >= 1 and isinstance(args[0], tuple) and len(args[0]) == 3:
        args = (args[0] + (255,),) + args[1:]
    return args


def _text(xy, s, *args, **kwargs):
    if "fill" in kwargs:
        kwargs["fill"] = _rgba(kwargs["fill"])
    return _orig_text(xy, s, *_normalize_args(args), **kwargs)


def _multiline(xy, s, *args, **kwargs):
    if "fill" in kwargs:
        kwargs["fill"] = _rgba(kwargs["fill"])
    return _orig_multiline(xy, s, *_normalize_args(args), **kwargs)


d.text = _text
d.multiline_text = _multiline


def text(xy, s, fnt, fill=BONE, anchor="la", spacing=3):
    d.multiline_text(xy, s, font=fnt, fill=fill, anchor=anchor, spacing=spacing)


def rrect(box, radius, fill=None, outline=None, width=2):
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def alpha_layer():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def dashed_rect(draw, box, color, width=2, dash=10, gap=7):
    x0, y0, x1, y1 = [int(v) for v in box]
    for x in range(x0, x1, dash + gap):
        draw.line([(x, y0), (min(x + dash, x1), y0)], fill=color, width=width)
        draw.line([(x, y1), (min(x + dash, x1), y1)], fill=color, width=width)
    for y in range(y0, y1, dash + gap):
        draw.line([(x0, y), (x0, min(y + dash, y1))], fill=color, width=width)
        draw.line([(x1, y), (x1, min(y + dash, y1))], fill=color, width=width)


def hatched_zone(base, box, color, alpha=70):
    box = [int(v) for v in box]
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    dd = ImageDraw.Draw(layer)
    x0, y0, x1, y1 = box
    for k in range(-(y1 - y0), x1 - x0, 14):
        dd.line([(x0 + k, y0), (x0 + k + (y1 - y0), y1)], fill=color + (alpha,), width=2)
    mask = Image.new("L", base.size, 0)
    ImageDraw.Draw(mask).rectangle(box, fill=255)
    layer.putalpha(Image.composite(layer.getchannel("A"), Image.new("L", base.size, 0), mask))
    base.alpha_composite(layer)


def arrow(draw, p0, p1, color, width=3):
    draw.line([p0, p1], fill=color, width=width)
    # arrowhead
    import math

    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    size = 11
    a = (p1[0] - size * math.cos(ang - 0.45), p1[1] - size * math.sin(ang - 0.45))
    b = (p1[0] - size * math.cos(ang + 0.45), p1[1] - size * math.sin(ang + 0.45))
    draw.polygon([p1, a, b], fill=color)


# --------------------------------------------------------------------------- #
#  background / header
# --------------------------------------------------------------------------- #
# subtle vignette
v = Image.new("L", (W, H), 0)
dv = ImageDraw.Draw(v)
for i in range(60):
    a = int(2 + i * 0.5)
    dv.rectangle([-i * 10, -i * 10, W + i * 10, H + i * 10], outline=a, width=22)
img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 0)))

# top bar
d.rectangle([0, 0, W, 118], fill=(22, 16, 18, 255))
d.line([(0, 118), (W, 118)], fill=GOLD + (140,), width=2)
d.rectangle([40, 30, 52, 88], fill=WINE + (255,))
d.rectangle([40, 30, 52, 88], outline=GOLD + (255,), width=2)
text((72, 24), "PUPPETEERS OF THE ABYSS", F_TITLE, PORC)
text((74, 74), "RECEPTION / FOYER  ·  COMPOSITION GUIDE  ·  v1  ·  2026-12-03  ·  before Nano Banana 2 generation",
     F_SUB, GOLD_L)
text((W - 40, 34), "Tools/staging/reception/", F_S, GREY, anchor="ra")
text((W - 40, 58), "art-direction prep · no images generated", F_S, GREY, anchor="ra")

# sections headers
text((50, 136), "A. CURRENT IN-GAME  +  NEW ZONE OVERLAY", F_H, CANDLE)
text((50, 164), "текущий вид (reference_ingame.png) и зоны новой композиции; схема условная, точные юниты — справа.",
     F_S, GREY)

# --------------------------------------------------------------------------- #
#  A. reference with overlay
# --------------------------------------------------------------------------- #
REF_SCALE = 1.6
ref = Image.open(REF).convert("RGBA")
rw = int(ref.width * REF_SCALE)
rh = int(ref.height * REF_SCALE)
ref = ref.resize((rw, rh), Image.LANCZOS)
AX, AY = 50, 196
img.alpha_composite(ref, (AX, AY))

RX0, RY0 = AX, AY  # top-left of reference in canvas


def P(rx, ry):
    """reference original pixel -> canvas pixel"""
    return (RX0 + rx * REF_SCALE, RY0 + ry * REF_SCALE)


def R(x0, y0, x1, y1):
    return (RX0 + x0 * REF_SCALE, RY0 + y0 * REF_SCALE,
            RX0 + x1 * REF_SCALE, RY0 + y1 * REF_SCALE)


# reference area border
d.rectangle(R(0, 0, 624, 447), outline=GOLD + (170,), width=2)

# translucent overlays
ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
od = ImageDraw.Draw(ov)

# new painted set
od.rounded_rectangle(R(4, 6, 619, 341), radius=8, fill=(176, 138, 62, 26),
                     outline=GOLD_L + (220,), width=3)
# counter layer B2
od.rounded_rectangle(R(172, 250, 560, 349), radius=6, fill=GREEN + (58,), outline=GREEN + (230,), width=3)
# Christian
od.rounded_rectangle(R(283, 238, 341, 351), radius=5, fill=BLUE + (66,), outline=BLUE + (240,), width=3)
# poster frames
for box in ((93, 57, 247, 228), (250, 43, 377, 190), (420, 68, 555, 228)):
    od.rectangle(R(*box), fill=MAGENTA + (34,), outline=MAGENTA + (235,), width=3)
# sign
od.rounded_rectangle(R(104, 96, 500, 139), radius=4, fill=YELLOW + (48,), outline=YELLOW + (235,), width=3)
# trophy shelves (future)
od.rounded_rectangle(R(58, 252, 200, 307), radius=4, fill=CYAN + (46,), outline=CYAN + (230,), width=3)
od.rounded_rectangle(R(370, 252, 532, 307), radius=4, fill=CYAN + (46,), outline=CYAN + (230,), width=3)
# baked props
od.rounded_rectangle(R(18, 188, 100, 300), radius=4, fill=ORANGE + (30,), outline=ORANGE + (210,), width=2)
od.rounded_rectangle(R(398, 182, 512, 305), radius=4, fill=ORANGE + (30,), outline=ORANGE + (210,), width=2)
# book
od.rounded_rectangle(R(284, 300, 330, 341), radius=3, fill=ORANGE + (70,), outline=ORANGE + (235,), width=2)

# UI prompt zone (hatch into separate layer)
img.alpha_composite(ov)
prompt_box = R(351, 347, 624, 447)
hatched_zone(img, prompt_box, RED, alpha=64)
d.rectangle(prompt_box, outline=RED + (210,), width=3)
# floor line
d.line([P(0, 347), P(624, 347)], fill=CANDLE + (235,), width=3)
# mezzanine/overlap top
d.rectangle(R(0, 0, 624, 10), fill=(12, 10, 14, 120))
# platform overlap (left)
d.rounded_rectangle(R(0, 140, 62, 158), radius=3, outline=ORANGE + (220,), width=2)
# player path arrow
arrow(d, P(50, 330), P(270, 330), BONE + (220,), width=4)
# safe margin (5%) inside 12x6 - approximate on reference: inset 30 ref px
dashed_rect(d, R(18, 18, 606, 332), PORC + (150,), width=2, dash=9, gap=7)

# edge feather strips
for box in ((0, 0, 12, 447), (612, 0, 624, 447)):
    hatched_zone(img, R(*box), GOLD_L, alpha=55)

# numbered markers
markers = [
    (1, 300, 175, GOLD_L),
    (2, 365, 300, GREEN),
    (3, 312, 300, BLUE),
    (4, 170, 230, MAGENTA),
    (5, 300, 117, YELLOW),
    (6, 130, 282, CYAN),
    (7, 445, 240, ORANGE),
    (8, 60, 220, ORANGE),
    (9, 475, 390, RED),
    (10, 120, 330, CANDLE),
    (11, 10, 10, GOLD_L),
]
for n, rx, ry, col in markers:
    cx, cy = P(rx, ry)
    r = 14
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=INK + (235,), outline=col + (255,), width=3)
    d.text((cx, cy), str(n), font=font("segoeuib.ttf", 15), fill=col + (255,), anchor="mm")

# only the UI warning stays directly on the frame; the rest are numbered
labels = [
    (P(354, 350)[0], P(354, 350)[1], "UI PROMPT", RED),
]
for x, y, s, col in labels:
    bbox = d.textbbox((x, y), s, font=F_H2)
    d.rounded_rectangle([bbox[0] - 6, bbox[1] - 3, bbox[2] + 6, bbox[3] + 3], radius=3,
                        fill=(12, 9, 12, 225), outline=col + (220,), width=1)
    d.text((x, y), s, font=F_H2, fill=col + (255,))

text(P(4, 352), "пол y=2", F_S, CANDLE)
text(P(6, 12), "мезонин y=8 / планка перекрывает верх", F_XS, BONE)
text(P(4, 137), "ступень y=6 перекрывает левый край", F_XS, ORANGE)
text(P(60, 335), "игрок →", F_XS, BONE)
text(P(4, 420), "нижние 18% экрана: UI", F_XS, RED)

# legend under reference
LY = RY0 + rh + 24
rrect([50, LY, 1060, LY + 350], 8, fill=PANEL + (255,), outline=GOLD + (110,), width=2)
text((66, LY + 10), "A. ЧТО МЕНЯЕТСЯ  ·  нумерация на кадре", F_H2, CANDLE)

import textwrap

legend = [
    (1, GOLD_L, "Сет 12×6 (2048×1024) вместо старой вставки 8×6; края растворяются в фойе."),
    (2, GREEN, "Передняя стойка B2 (RGBA): окклюзия низа Кристиана; верх столешницы y=3.35."),
    (3, BLUE, "Кристиан: текущий спрайт, scale ~1.65, sorting 20; видимая зона над стойкой."),
    (4, MAGENTA, "Три рамы 3:4: реальные афиши павших + плашки «ПАЛ» (TMP)."),
    (5, YELLOW, "Вывеска: TMP в 2 строки на пустой доске; никакого baked-текста."),
    (6, CYAN, "Полки трофеев: 4 динамических гнезда; в живописи — пустые полки."),
    (7, ORANGE, "Живопись: граммофон, маски, ключница, гардероб, кот, звонок, касса, счёты."),
    (8, ORANGE, "Слева — тень/ступени; без фокусных деталей, уходит в глубину."),
    (9, RED, "UI prompt «E — …»: нижние 18% экрана, не занимать фокусом."),
    (10, CANDLE, "Линия пола y=2; низ живописи = пол, без «подставки»."),
    (11, GOLD_L, "Безопасные поля 5% + feather; верх/низ 8% — под кроп 16:9→2:1."),
]
col_x = [66, 566]
col_y = [LY + 46, LY + 46]
col_i = [0, 0]
for n, col, s in legend:
    c = 0 if col_i[0] < 6 else 1
    x = col_x[c]
    y = col_y[c]
    wrapped = textwrap.wrap(s, width=58)
    d.ellipse([x, y + 2, x + 16, y + 18], fill=INK, outline=col, width=2)
    d.text((x + 8, y + 10), str(n), font=font("segoeuib.ttf", 11), fill=col, anchor="mm")
    d.multiline_text((x + 24, y - 1), "\n".join(wrapped), font=F_XS, fill=BONE, spacing=1)
    col_y[c] += 16 + len(wrapped) * 14
    col_i[c] += 1
text((66, LY + 320), "схема — для людей; НЕ прикладывать этот PNG к Nano Banana 2 (внутри текст и аннотации).",
     F_XS, GREY)

# palette chips under legend (2 rows x 5, fits the left column)
PY = LY + 374
text((50, PY), "PALETTE (Palette.cs):", F_H2, GOLD_L)
chips = [("вино", "6E2430"), ("вино т.", "4A1622"), ("золото", "B08A3E"), ("латунь", "C9A45C"),
         ("свеча", "FFE3B0"), ("янтарь", "E0A45C"), ("кость", "D9CDB8"), ("фарфор", "EFE6D6"),
         ("пыль", "8C8173"), ("сажа", "0A0C10")]
for i, (name, hx) in enumerate(chips):
    rgb = tuple(int(hx[i2:i2 + 2], 16) for i2 in (0, 2, 4))
    row, col = divmod(i, 5)
    cx = 60 + col * 196
    cy = PY + 30 + row * 40
    d.rounded_rectangle([cx, cy, cx + 30, cy + 26], radius=3, fill=rgb + (255,), outline=GOLD + (120,), width=1)
    d.text((cx + 36, cy - 1), name, font=F_XS, fill=BONE)
    d.text((cx + 36, cy + 12), "#" + hx, font=F_XS, fill=GREY)

# --------------------------------------------------------------------------- #
#  B. exact elevation in world units
# --------------------------------------------------------------------------- #
BX0 = 1130  # left edge of the elevation diagram (screen space)
BY0 = 214

# world window in the diagram
WX0, WX1 = 4.0, 22.0
WY0, WY1 = -0.8, 10.6
S = 56.0  # px per world unit (relative to final canvas)
DIAG_W = (WX1 - WX0) * S
DIAG_H = (WY1 - WY0) * S


def E(wx, wy):
    return (BX0 + (wx - WX0) * S, BY0 + (WY1 - wy) * S)


def EB(x0, y0, x1, y1):
    p0 = E(x0, y1)
    p1 = E(x1, y0)
    return (p0[0], p0[1], p1[0], p1[1])


# section title
text((BX0, 136), "B. NEW COMPOSITION  ·  WORLD UNITS", F_H, CANDLE)
text((BX0, 164), "12×6 юнитов = 2048×1024 px (2:1) · pivot Base · pos (13.4; 2.0) · floor y=2, mezzanine y=8.",
     F_S, GREY)

# diagram background
rrect([BX0 - 18, BY0 - 26, BX0 + DIAG_W + 18, BY0 + DIAG_H + 18], 8, fill=PANEL2 + (255,),
      outline=GOLD + (90,), width=2)
# grid
for wx in range(int(WX0), int(WX1) + 1):
    col = GOLD + (36,)
    d.line([E(wx, WY0), E(wx, WY1)], fill=col, width=1)
for wy in range(0, 11):
    col = GOLD + (36,)
    d.line([E(WX0, wy), E(WX1, wy)], fill=col, width=1)

# solid ground / foyer context
d.rectangle(EB(WX0, -0.8, WX1, 2.0), fill=(22, 16, 20, 255))
d.line([E(WX0, 2.0), E(WX1, 2.0)], fill=CANDLE + (230,), width=3)
d.text((E(WX0 + 0.1, 2.3)[0], E(WX0 + 0.1, 2.3)[1] - 4), "floor y=2", font=F_S, fill=CANDLE)

# mezzanine and stairs
d.rectangle(EB(10.0, 8.0, 26.0, 8.22), fill=(120, 40, 44, 255))
d.line([E(10.0, 8.22), E(22.0, 8.22)], fill=GOLD + (150,), width=1)
text((E(10.1, 8.35)[0], E(10.1, 8.35)[1]), "мезонин y=8 (перекрывает верх)", F_XS, BONE)
d.rectangle(EB(7.0, 6.0, 9.0, 6.18), fill=(120, 40, 44, 255))
d.rectangle(EB(4.0, 4.0, 6.0, 4.18), fill=(120, 40, 44, 255))
text((E(4.2, 4.45)[0], E(4.2, 4.45)[1]), "ступени", F_XS, GREY)
# spotlight above
sx, sy = E(17.0, 8.5)
d.ellipse([sx - 7, sy - 7, sx + 7, sy + 7], fill=CANDLE + (255,), outline=GOLD + (255,), width=2)
for k in range(3):
    d.line([(sx, sy + 8), (sx - 16 + k * 16, sy + 44)], fill=CANDLE + (50 - k * 10,), width=2)
text((sx + 12, sy - 10), "софит", F_XS, BONE)

# 12x6 painted panel
panel = EB(7.4, 2.0, 19.4, 8.0)
d.rectangle(panel, fill=(46, 26, 28, 235), outline=GOLD_L + (255,), width=3)
text((E(7.6, 7.62)[0], E(7.6, 7.62)[1]), "SET 12×6", F_XS, GOLD_L)

# safe-zone 5%
dashed_rect(d, EB(8.0, 2.6, 18.8, 7.4), PORC + (120,), width=1, dash=7, gap=6)
text((E(8.05, 7.15)[0], E(8.05, 7.15)[1]), "safe 5%", F_XS, PORC)

# counter layer
counter = EB(9.8, 2.0, 17.0, 3.35)
d.rectangle(counter, fill=GREEN + (95,), outline=GREEN + (255,), width=3)
d.line([E(9.8, 3.35), E(17.0, 3.35)], fill=CANDLE + (230,), width=2)
text((E(9.9, 2.55)[0], E(9.9, 2.55)[1]), "B2 · стойка 7.2×1.35", F_XS, GREEN)
text((E(9.9, 2.15)[0], E(9.9, 2.15)[1]), "верх y=3.35", F_XS, BONE)

# Christian zone
d.rectangle(EB(12.6, 2.0, 14.4, 4.2), fill=BLUE + (62,), outline=BLUE + (255,), width=3)
d.rectangle(EB(12.6, 3.35, 14.4, 4.2), fill=BLUE + (115,), outline=BLUE + (220,), width=1)
d.text(E(14.6, 3.7), "NPC (20)\nscale ~1.65", font=F_XS, fill=BLUE)

# book
book = EB(10.9, 3.36, 11.35, 4.05)
d.rectangle(book, fill=ORANGE + (160,), outline=CANDLE + (255,), width=2)
d.text((E(10.2, 4.12)[0], E(10.2, 4.12)[1]), "книга", F_XS, CANDLE)

# poster frames
frames = [(9.59, 4.6, 11.01, 6.5), (12.79, 4.6, 14.21, 6.5), (15.99, 4.6, 17.41, 6.5)]
for i, box in enumerate(frames):
    d.rectangle(EB(*box), fill=MAGENTA + (55,), outline=MAGENTA + (255,), width=2)
    d.rectangle(EB(box[0], box[1] - 0.24, box[2], box[1] - 0.04), fill=ORANGE + (120,), outline=CANDLE + (180,), width=1)
    d.text((E(box[0] + 0.05, box[3] + 0.1)[0], E(box[0] + 0.05, box[3] + 0.1)[1]), "рама", F_XS, MAGENTA)
text((E(8.2, 6.6)[0], E(8.2, 6.6)[1]), "3 афиши", F_XS, MAGENTA)

# sign
sign = EB(11.0, 6.7, 16.0, 7.5)
d.rectangle(sign, fill=YELLOW + (55,), outline=YELLOW + (255,), width=2)
d.text((E(11.05, 7.55)[0], E(11.05, 7.55)[1]), "вывеска TMP 5.0×0.8", F_XS, YELLOW)

# trophy shelves
for box in ((8.85, 3.95, 10.95, 4.15), (16.05, 3.95, 18.15, 4.15)):
    d.rectangle(EB(*box), fill=CYAN + (120,), outline=CYAN + (255,), width=2)
    for t in range(2):
        cxw = box[0] + 0.5 + t * 1.0
        d.ellipse([*E(cxw - 0.08, 4.28), *E(cxw + 0.08, 4.12)], fill=PORC + (255,), outline=CYAN + (255,), width=1)
d.text((E(8.15, 3.62)[0], E(8.15, 3.62)[1]), "4 трофея", F_XS, CYAN)

# masks
for (mx, my) in ((11.62, 5.6), (11.88, 6.12), (15.12, 5.35), (15.38, 5.95)):
    cx, cy = E(mx, my)
    d.ellipse([cx - 9, cy - 11, cx + 9, cy + 11], fill=PORC + (235,), outline=INK + (255,), width=2)
    d.ellipse([cx - 4, cy - 4, cx - 2, cy - 2], fill=INK)
    d.ellipse([cx + 2, cy - 4, cx + 4, cy - 2], fill=INK)
d.text((E(11.05, 5.02)[0], E(11.05, 5.02)[1]), "маски", F_XS, PORC)

# gramophone
d.rectangle(EB(18.2, 3.6, 19.2, 4.1), fill=WINE + (200,), outline=ORANGE + (255,), width=2)
d.ellipse([*E(18.55, 5.15), *E(19.05, 4.65)], outline=CANDLE + (255,), width=2)
d.line([E(18.7, 5.15), E(18.9, 4.15)], fill=CANDLE + (255,), width=2)
d.text((E(17.95, 5.35)[0], E(17.95, 5.35)[1]), "грам.", F_XS, ORANGE)

# key rack / cloakroom
d.rectangle(EB(7.95, 4.55, 8.85, 5.75), fill=ORANGE + (60,), outline=ORANGE + (255,), width=2)
d.text((E(7.1, 5.85)[0], E(7.1, 5.85)[1]), "ключи", F_XS, ORANGE)
dashed_rect(d, EB(7.5, 2.1, 8.8, 3.9), ORANGE + (180,), width=1, dash=6, gap=5)
d.text((E(7.05, 3.45)[0], E(7.05, 3.45)[1]), "гардероб", F_XS, ORANGE)

# small props on the counter
for (pxw, label, col) in ((12.15, "звонок", YELLOW), (15.1, "касса", YELLOW), (16.3, "кот", PORC)):
    cx, cy = E(pxw, 3.35)
    d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=col + (255,), outline=INK + (255,), width=1)
    d.text((cx - 14, cy - 30), label, font=F_XS, fill=col)

# player silhouette
ppx, ppy = E(11.4, 2.0)
d.ellipse([ppx - 13, ppy - 74, ppx + 13, ppy - 48], fill=(210, 205, 200, 210))  # head
d.polygon([(ppx - 12, ppy - 46), (ppx + 12, ppy - 46), (ppx + 17, ppy - 2), (ppx - 17, ppy - 2)],
          fill=(180, 176, 172, 200))  # body
d.text((ppx - 74, ppy - 58), "игрок", font=F_S, fill=BONE)

# dimension arrows
# panel width
p0 = E(7.4, 1.55)
p1 = E(19.4, 1.55)
d.line([p0, p1], fill=GOLD_L + (220,), width=2)
for p in (p0, p1):
    d.line([(p[0], p[1] - 7), (p[0], p[1] + 7)], fill=GOLD_L + (220,), width=2)
d.text(((p0[0] + p1[0]) / 2, p0[1] + 8), "12 u", font=F_S, fill=GOLD_L, anchor="ma")
# counter width
c0 = E(9.8, 0.85)
c1 = E(17.0, 0.85)
d.line([c0, c1], fill=GREEN + (220,), width=2)
for p in (c0, c1):
    d.line([(p[0], p[1] - 6), (p[0], p[1] + 6)], fill=GREEN + (220,), width=2)
d.text(((c0[0] + c1[0]) / 2, c0[1] + 6), "7.2 u", font=F_S, fill=GREEN, anchor="ma")
# height of set
h0 = E(20.0, 2.0)
h1 = E(20.0, 8.0)
d.line([h0, h1], fill=GOLD_L + (220,), width=2)
for p in (h0, h1):
    d.line([(p[0] - 6, p[1]), (p[0] + 6, p[1])], fill=GOLD_L + (220,), width=2)
d.text((h0[0] + 8, (h0[1] + h1[1]) / 2), "6 u", font=F_S, fill=GOLD_L)

# note under diagram
NY = BY0 + DIAG_H + 34
rrect([BX0 - 18, NY, BX0 + DIAG_W + 18, NY + 112], 8, fill=PANEL + (255,), outline=GOLD + (90,), width=2)
note_lines = textwrap.wrap(
    "Генерация: 16:9, 2K→4K, кроп до 2:1 (2048×1024). Живопись: стена, рамы, полки, граммофон, маски, лампы. "
    "Динамика: афиши, трофеи, книга, «ПАЛ», вывеска, Кристиан, игрок. Игрок идёт слева; Кристиан за стойкой.",
    width=118)
yy = NY + 10
for line in note_lines:
    d.text((BX0, yy), line, font=F_S, fill=BONE)
    yy += 21
d.text((BX0, yy + 4),
       "sorting: фон DecorBack -200 → афиши/трофеи +2…+6 → Кристиан 20 → стойка 21 → игрок 40 → HUD.",
       font=F_S, fill=GREY)
d.text((BX0, yy + 26),
       "До генерации: пустые рамы и пустая доска вывески обязательны; все надписи — только на интеграции.",
       font=F_S, fill=GREY)

# --------------------------------------------------------------------------- #
#  C. variants
# --------------------------------------------------------------------------- #
CY0 = NY + 136
text((BX0, CY0), "C. VARIANTS  ·  A / B / C  (рекомендация — B)", F_H, CANDLE)

tiles = [
    ("A", "Цельный фон со стойкой", "1 изображение", WINE_L,
     ["Плюсы: быстро, одна картинка, простая интеграция.",
      "Минусы: нет окклюзии — низ Кристиана «на столешнице»;",
      "нужен масочный/новый seated-спрайт; нет глубины.",
      "Когда: fallback, если B не сойдётся."]),
    ("B", "Фон + передняя стойка", "2 изображения", GREEN,
     ["Плюсы: настоящая окклюзия, глубина, текущий спрайт",
      "Кристиана сохраняется, элементы чинятся отдельно.",
      "Минусы: 2 слоя + кеинг, чуть больше работы.",
      "РЕКОМЕНДУЕТСЯ: основной путь."]),
    ("C", "Крупный план уголка", "1 изображение", BLUE,
     ["Плюсы: максимум деталей и настроения, быстрый «вау»",
      "для заказчика; сразу полезен в меню Кристиана.",
      "Минусы: не заменяет игровой задник; другой кроп.",
      "Когда: бонус к B, меню/промо."]),
]

tile_w = (DIAG_W + 36 - 2 * 16) // 3
for i, (tag, title, cnt, col, lines) in enumerate(tiles):
    tx = BX0 - 18 + i * (tile_w + 16)
    ty = CY0 + 44
    th = 344
    rrect([tx, ty, tx + tile_w, ty + th], 8, fill=PANEL + (255,), outline=col + (170,), width=2)
    d.ellipse([tx + 14, ty + 14, tx + 52, ty + 52], fill=INK, outline=col, width=3)
    d.text((tx + 33, ty + 33), tag, font=font("georgiab.ttf", 24), fill=col, anchor="mm")
    d.text((tx + 64, ty + 16), title, font=F_H2, fill=PORC)
    d.text((tx + 64, ty + 42), cnt, font=F_XS, fill=GREY)
    if tag == "B":
        # little layer stack diagram
        bx0, by0, bx1, by1 = tx + 14, ty + 66, tx + tile_w - 14, ty + 124
        d.rectangle([bx0, by0, bx1, by1], fill=(44, 30, 30, 255), outline=GOLD + (160,), width=1)
        d.rectangle([bx0 + 6, by0 + 8, bx1 - 64, by0 + 30], fill=GOLD + (45,), outline=GOLD_L + (200,), width=1)
        d.text((bx0 + 10, by0 + 11), "фон -200", font=F_XS, fill=GOLD_L)
        d.rectangle([bx0 + 6, by0 + 34, bx1 - 64, by0 + 54], fill=GREEN + (80,), outline=GREEN + (220,), width=1)
        d.text((bx0 + 10, by0 + 37), "стойка 21", font=F_XS, fill=GREEN)
        d.rectangle([bx0 + 20, by0 + 58, bx0 + 58, by0 + 82], fill=BLUE + (130,), outline=BLUE + (240,), width=1)
        d.text((bx0 + 64, by0 + 64), "NPC 20", font=F_XS, fill=BLUE)
    elif tag == "A":
        bx0, by0, bx1, by1 = tx + 14, ty + 66, tx + tile_w - 14, ty + 122
        d.rectangle([bx0, by0, bx1, by1], fill=(44, 30, 30, 255), outline=GOLD + (160,), width=1)
        d.rectangle([bx0 + 18, by0 + 30, bx1 - 18, by1 - 6], fill=GREEN + (80,), outline=GREEN + (220,), width=1)
        d.rectangle([bx0 + 48, by0 + 12, bx0 + 92, by0 + 50], fill=BLUE + (140,), outline=RED + (255,), width=2)
        d.text((bx0 + 96, by0 + 10), "перекрытие", font=F_XS, fill=RED)
    else:
        bx0, by0, bx1, by1 = tx + 14, ty + 66, tx + tile_w - 14, ty + 122
        d.rectangle([bx0, by0, bx1, by1], fill=(44, 30, 30, 255), outline=GOLD + (160,), width=1)
        d.rectangle([bx0 + 40, by0 + 8, bx1 - 40, by1 - 8], outline=BLUE + (230,), width=2)
        d.line([(bx0 + 40, by0 + 8), (bx0 + 24, by0 - 6)], fill=BLUE + (150,), width=1)
        d.line([(bx1 - 40, by1 - 8), (bx1 - 24, by1 + 6)], fill=BLUE + (150,), width=1)
        d.text((bx0 + 46, by0 + 12), "крупный план", font=F_XS, fill=BLUE)
    ly = ty + 142
    for line in lines:
        for wrapped in textwrap.wrap(line, width=42) or [""]:
            d.text((tx + 14, ly), wrapped, font=F_XS, fill=BONE)
            ly += 15
        ly += 2

# --------------------------------------------------------------------------- #
#  footer
# --------------------------------------------------------------------------- #
d.line([(40, H - 64), (W - 40, H - 64)], fill=GOLD + (90,), width=1)
text((50, H - 54),
     "Источники: TraderKris.cs · LevelBuilder.cs · CameraRig.cs · foyer.txt (140×20) · painted_reception.png · "
     "posters/* · trophies/* · Palette.cs · docs/11…13, 17, 18 · reference_ingame.png.",
     F_XS, GREY)
text((W - 50, H - 54), "Puppeteers of the Abyss · reception staging · no assets/code changed",
     F_XS, GREY, anchor="ra")

img.convert("RGB").save(OUT, optimize=True)
print("saved", OUT, img.size)

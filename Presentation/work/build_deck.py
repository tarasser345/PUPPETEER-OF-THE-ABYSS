# -*- coding: utf-8 -*-
"""Builds the PUPPETEERS OF THE ABYSS progress deck."""
import os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.dml.color import RGBColor
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from PIL import Image

ROOT = r"D:\PUPPETEERS OF THE ABYSS"
ART = os.path.join(ROOT, "Presentation", "art")
OUT = os.path.join(ROOT, "Presentation", "PUPPETEERS_OF_THE_ABYSS_Report.pptx")

# ------------------------------------------------------------------ palette
INK = RGBColor(0x0A, 0x0C, 0x10)
DEEP = RGBColor(0x12, 0x16, 0x1F)
SLATE = RGBColor(0x1C, 0x24, 0x31)
WINE = RGBColor(0x6E, 0x24, 0x30)
GOLD = RGBColor(0xC9, 0xA1, 0x5A)
GOLD_D = RGBColor(0x8C, 0x6B, 0x35)
AMBER = RGBColor(0xE0, 0xA4, 0x5C)
IVORY = RGBColor(0xEF, 0xE6, 0xD6)
BONE = RGBColor(0xD9, 0xCD, 0xB8)
MUTED = RGBColor(0x9A, 0x8F, 0x7E)
FAINT = RGBColor(0x6E, 0x67, 0x5B)
RED = RGBColor(0xC8, 0x4A, 0x40)
CARD = RGBColor(0x16, 0x1A, 0x22)
CARD2 = RGBColor(0x11, 0x14, 0x1B)

F_DISPLAY = "Bookman Old Style"
F_HEAD = "Georgia"
F_BODY = "Georgia"
F_SANS = "Segoe UI"
F_SCRIPT = "Segoe Script"
F_MONO = "Consolas"

SW, SH = 13.333, 7.5
prs = Presentation()
prs.slide_width = Inches(SW)
prs.slide_height = Inches(SH)


# ------------------------------------------------------------------ helpers
def blank():
    return prs.slides.add_slide(prs.slide_layouts[6])


def bg(slide, path):
    slide.shapes.add_picture(path, 0, 0, width=prs.slide_width, height=prs.slide_height)


def add_cover(slide, path, x, y, w, h):
    pic = slide.shapes.add_picture(path, Inches(x), Inches(y), Inches(w), Inches(h))
    iw, ih = pic.image.size
    ir = iw / ih
    br = w / h
    if ir > br:
        c = (1 - br / ir) / 2
        pic.crop_left = c
        pic.crop_right = c
    else:
        c = (1 - ir / br) / 2
        pic.crop_top = c
        pic.crop_bottom = c
    return pic


def overlay(slide, name):
    slide.shapes.add_picture(os.path.join(ART, name + ".png"), 0, 0,
                             width=prs.slide_width, height=prs.slide_height)


def set_spc(run, val):
    rPr = run._r.get_or_add_rPr()
    rPr.set("spc", str(int(val)))


def text(slide, s, x, y, w, h, font=F_BODY, size=14, color=IVORY, bold=False,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=None, line=1.0,
         italic=False, caps=False, margin=0):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(margin)
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line
    r = p.add_run()
    r.text = s.upper() if caps else s
    r.font.name = font
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = color
    if spacing:
        set_spc(r, spacing)
    return box


def para(tf, first=False):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = PP_ALIGN.LEFT
    p.line_spacing = 1.08
    p.space_after = Pt(0)
    return p


def add_run(p, s, font=F_BODY, size=12, color=BONE, bold=False, italic=False, spacing=None):
    r = p.add_run()
    r.text = s
    r.font.name = font
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = color
    if spacing:
        set_spc(r, spacing)
    return r


def bullets(slide, items, x, y, w, h, size=12, gap=7, color=BONE, dash_color=GOLD, line=1.08):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = line
        p.space_after = Pt(gap)
        add_run(p, "—  ", F_BODY, size, dash_color)
        if isinstance(item, tuple):
            lead, rest = item
            add_run(p, lead, F_BODY, size, IVORY, bold=True)
            add_run(p, rest, F_BODY, size, color)
        else:
            add_run(p, item, F_BODY, size, color)
    return box


def rect(slide, x, y, w, h, fill=CARD, line=None, lw=0.75, shape=MSO_SHAPE.RECTANGLE, radius=None):
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(lw)
    if radius is not None and shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        shp.adjustments[0] = radius
    shp.text_frame.text = ""
    return shp


def line(slide, x1, y1, x2, y2, color=GOLD, width=0.75, transparency=None):
    shp = slide.shapes.add_connector(1, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    shp.line.color.rgb = color
    shp.line.width = Pt(width)
    if transparency is not None:
        # alpha on the line colour
        solidFill = shp.line.color._xFill
        srgb = solidFill.find(qn("a:srgbClr"))
        if srgb is not None:
            alpha = OxmlElement("a:alpha")
            alpha.set("val", str(int((1 - transparency) * 100000)))
            srgb.append(alpha)
    return shp


def header(slide, kicker, title, page, title_size=31):
    text(slide, kicker, 0.78, 0.43, 9.5, 0.25, F_SANS, 9.5, GOLD, True, spacing=260, caps=True)
    text(slide, title, 0.75, 0.68, 11.2, 0.78, F_HEAD, title_size, IVORY, True, line=0.98)
    line(slide, 0.79, 1.49, 2.02, 1.49, GOLD, 1.1)
    # small diamond at the end of the rule
    d = rect(slide, 2.02, 1.435, 0.105, 0.105, GOLD, None, shape=MSO_SHAPE.DIAMOND)
    footer(slide, page)


def footer(slide, page, note=None):
    line(slide, 0.78, 7.06, 12.55, 7.06, RGBColor(0x2C, 0x30, 0x39), 0.6)
    text(slide, "PUPPETEERS OF THE ABYSS  ·  ПРОТОТИП v0.1", 0.78, 7.14, 7.5, 0.22,
         F_SANS, 7.5, FAINT, spacing=140, caps=True)
    if note:
        text(slide, note, 5.75, 7.13, 5.9, 0.22, F_SANS, 7.3, FAINT, align=PP_ALIGN.RIGHT)
    text(slide, f"{page:02d}", 12.15, 7.1, 0.4, 0.25, F_HEAD, 9, GOLD, True, align=PP_ALIGN.RIGHT)


def notes(slide, text_):
    slide.notes_slide.notes_text_frame.text = text_


def keycap(slide, label, x, y, w=0.62, h=0.32):
    rect(slide, x, y, w, h, RGBColor(0x1F, 0x24, 0x2E), GOLD_D, 0.7, MSO_SHAPE.ROUNDED_RECTANGLE, 0.18)
    text(slide, label, x, y - 0.005, w, h, F_SANS, 8.5, AMBER, True,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, spacing=80)


def big_num(slide, s, x, y, w, h, size=44, color=GOLD, font=F_DISPLAY):
    text(slide, s, x, y, w, h, font, size, color, True, line=0.9)


def script(slide, s, x, y, w, h, size=17, color=RGBColor(0xC9, 0xA9, 0x7A)):
    text(slide, s, x, y, w, h, F_SCRIPT, size, color, italic=False, line=1.05)


def pill(slide, label, x, y, w=1.15, h=0.28, color=GOLD_D):
    rect(slide, x, y, w, h, None, color, 0.7, MSO_SHAPE.ROUNDED_RECTANGLE, 0.5)
    text(slide, label, x, y - 0.01, w, h, F_SANS, 7.8, color, True,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, spacing=90, caps=True)


def ornament(slide, x, y, w=1.8):
    slide.shapes.add_picture(os.path.join(ART, "ornament.png"), Inches(x), Inches(y), width=Inches(w))


# ================================================================== 1 TITLE
s = blank()
bg(s, os.path.join(ART, "title_bg.png"))
overlay(s, "overlay_left")
# frame
for xy in ((0.32, 0.32, 12.69, 0.32, 0), (0.32, 6.86, 12.69, 6.86, 0)):
    pass
line(s, 0.34, 0.34, 12.99, 0.34, GOLD_D, 0.7)
line(s, 0.34, 7.16, 12.99, 7.16, GOLD_D, 0.7)
line(s, 0.34, 0.34, 0.34, 7.16, GOLD_D, 0.7)
line(s, 12.99, 0.34, 12.99, 7.16, GOLD_D, 0.7)
s.shapes.add_picture(os.path.join(ART, "corner.png"), Inches(0.2), Inches(0.2), width=Inches(1.55))
s.shapes.add_picture(os.path.join(ART, "corner.png"), Inches(11.58), Inches(6.0), width=Inches(1.55))

text(s, "ОТЧЁТ О ПРОДЕЛАННОЙ РАБОТЕ  ·  2026", 0.95, 1.18, 8.4, 0.3, F_SANS, 10, GOLD, True, spacing=300)
text(s, "PUPPETEERS", 0.9, 1.55, 8.2, 1.1, F_DISPLAY, 55, IVORY, True, line=0.9)
text(s, "OF THE ABYSS", 0.9, 2.52, 8.2, 1.1, F_DISPLAY, 55, IVORY, True, line=0.9)
text(s, "КУКЛОВОДЫ БЕЗДНЫ", 0.95, 3.62, 7.8, 0.35, F_SANS, 14, GOLD, True, spacing=330)
ornament(s, 0.95, 4.03, 2.2)
text(s, "2D souls-like платформер в заброшенном кукольном театре", 0.95, 4.25, 7.4, 0.55,
     F_BODY, 15, BONE, italic=True, line=1.2)
script(s, "«Занавес поднят. Зрителей нет.»", 0.95, 5.02, 6.0, 0.45, 16, RGBColor(0xC9, 0xA9, 0x7A))
text(s, "ПРОТОТИП v0.1   ·   UNITY 6   ·   WINDOWS", 0.95, 6.52, 7.4, 0.25, F_SANS, 9, MUTED, spacing=200)
notes(s, "Титульный слайд. PUPPETEERS OF THE ABYSS — 2D souls-like платформер о заброшенном кукольном театре. В отчёте: что уже играется, как устроен прототип и что придумано на следующий акт.")

# ================================================================== 2 SUMMARY
s = blank()
bg(s, os.path.join(ART, "bg_content.png"))
header(s, "ИТОГИ ЭТАПА", "Прототип уже играется", 2)
text(s, "Собран вертикальный срез: механики, бой, обучающий уровень и переход на арену. Всё проверено в Unity — от компиляции до Play mode.", 0.75, 1.8, 5.0, 1.25, F_BODY, 13, BONE, line=1.35)
bullets(s, [
    ("Механики: ", "движение, отскок, комбо, сильная атака, парирование, уклонение."),
    ("Уровни: ", "«За кулисами» → «Пустая сцена»."),
    ("Бой: ", "сердца-стежки, хитстоп, добивание, смерть и респавн."),
], 0.78, 3.25, 4.95, 2.5, 11.5, 10)
text(s, "Цифры этапа", 0.78, 5.55, 3.5, 0.3, F_SANS, 9, GOLD, True, spacing=220, caps=True)
line(s, 0.78, 5.86, 5.55, 5.86, GOLD_D, 0.8)
text(s, "108 × 20 клеток обучения  ·  84 × 22 арены  ·  2 сцены  ·  0 ошибок компиляции", 0.78, 5.98, 5.2, 0.7, F_BODY, 9.5, MUTED, line=1.3)

stats = [
    ("06", "БАЗОВЫХ МЕХАНИК", "движение и бой"),
    ("02", "ИГРОВЫЕ СЦЕНЫ", "обучение и арена"),
    ("04", "ТИПА ПРОТИВНИКОВ", "манекен, громила,\nэкзекутор, маятник"),
    ("20", "СТЕЖКОВ ЗДОРОВЬЯ", "5 сердец × 4 стежка"),
]
for i, (num, label, sub) in enumerate(stats):
    col, row = i % 2, i // 2
    x = 6.35 + col * 3.28
    y = 1.75 + row * 2.35
    rect(s, x, y, 3.02, 2.05, CARD, RGBColor(0x4A, 0x3C, 0x24), 0.7)
    text(s, f"{i+1:02d}", x + 0.18, y + 0.12, 0.5, 0.2, F_SANS, 7.5, GOLD_D, True, spacing=120)
    big_num(s, num, x + 0.2, y + 0.32, 2.6, 0.78)
    text(s, label, x + 0.22, y + 1.22, 2.6, 0.25, F_SANS, 8.5, IVORY, True, spacing=180)
    text(s, sub, x + 0.22, y + 1.52, 2.55, 0.42, F_BODY, 8.8, MUTED, line=1.15)
footer(s, 2)
notes(s, "Коротко: прототип — это не набор сцен, а законченный игровой цикл. Игрок учится, дерётся, умирает на софите и переходит на арену.")

# ================================================================== 3 VISION
s = blank()
bg(s, os.path.join(ART, "bg_content.png"))
add_cover(s, os.path.join(ART, "loc_hall.png"), 8.75, 0, 4.58, 7.5)
overlay(s, "overlay_left")
header(s, "ВИДЕНИЕ", "Театр, который пережил своих зрителей", 3, 30)
text(s, "Огромный кукольный театр давно закрыт. Свет ещё горит, нити ещё натянуты, а роль главного героя никто не отменял.", 0.78, 1.78, 7.2, 0.9, F_BODY, 13, BONE, line=1.35)
pillars = [
    ("I", "МЕСТО", "Заброшенный театр как целый мир: фойе, партер, закулисье, мастерская. Каждая зона — декорация со своей механикой."),
    ("II", "ГЕРОЙ", "Кукла-марионетка с трещиной в маске. Он не помнит кукловода — и ищет того, кто двигает нитями."),
    ("III", "БОЙ", "Souls-like ритм: читаемый замах, окно парирования, наказание за жадность и смерть, которая возвращает к софиту."),
]
for i, (rn, name, body_) in enumerate(pillars):
    y = 2.95 + i * 1.23
    text(s, rn, 0.8, y + 0.02, 0.55, 0.45, F_DISPLAY, 18, GOLD, True)
    text(s, name, 1.42, y, 1.5, 0.3, F_SANS, 10, GOLD, True, spacing=220)
    text(s, body_, 3.0, y - 0.02, 5.55, 0.9, F_BODY, 10.8, BONE, line=1.28)
    line(s, 0.8, y + 1.02, 8.15, y + 1.02, RGBColor(0x35, 0x30, 0x28), 0.6)
script(s, "«Театр закрыт. Акт не окончен.»", 0.8, 6.62, 6.0, 0.4, 15)
footer(s, 3)
notes(s, "Три опоры проекта: место, герой, бой. Всё остальное — декорации и враги — растёт из них.")

# ================================================================== 4 MECHANICS
s = blank()
bg(s, os.path.join(ART, "bg_content.png"))
header(s, "ЧТО УЖЕ РАБОТАЕТ", "Шесть базовых механик", 4)
mech = [
    ("01", "A / D", "ДВИЖЕНИЕ", "Инерция, переменная высота прыжка, coyote time 0,1 с и буфер прыжка 0,12 с."),
    ("02", "SPACE", "ОТСКОК ОТ СТЕН", "Скольжение по стене и отскок с импульсом +2,3 юнита. Короткое окно после отрыва."),
    ("03", "J", "ЛЁГКАЯ АТАКА", "Комбо из трёх ударов: буфер ввода, разные замахи и отмена восстановления уклонением."),
    ("04", "K", "СИЛЬНАЯ АТАКА", "Замах с зарядкой: до +5 урона, увеличенный выпад и более долгий хитстоп."),
    ("05", "L", "ПАРИРОВАНИЕ", "Окно 190 мс. Успех — хитстоп, искры и потеря ритма у врага на 1,7 с."),
    ("06", "SHIFT", "УКЛОНЕНИЕ", "i-frames 0,04–0,26 с, рывок по направлению или кувырок назад. Отменяет атаку."),
]
cw, ch = 3.86, 2.12
for i, (num, key, title_, body_) in enumerate(mech):
    col, row = i % 3, i // 3
    x = 0.75 + col * (cw + 0.22)
    y = 1.76 + row * (ch + 0.22)
    rect(s, x, y, cw, ch, CARD, RGBColor(0x44, 0x38, 0x22), 0.7)
    text(s, num, x + cw - 0.55, y + 0.14, 0.4, 0.22, F_SANS, 8, GOLD_D, True, align=PP_ALIGN.RIGHT, spacing=100)
    keycap(s, key, x + 0.2, y + 0.2, 0.78 if len(key) > 2 else 0.58, 0.3)
    text(s, title_, x + 0.2, y + 0.64, cw - 0.4, 0.3, F_SANS, 10, IVORY, True, spacing=180)
    text(s, body_, x + 0.2, y + 0.99, cw - 0.38, 0.9, F_BODY, 9.6, BONE, line=1.25)
text(s, "Все числа — стартовый баланс прототипа; тюнятся в PlayerController.cs и PuppetEnemy.Setup().", 0.78, 6.55, 9.5, 0.3, F_BODY, 8.8, MUTED, italic=True)
footer(s, 4)
notes(s, "Шесть механик, которые уже собраны в один управляемый персонаж. Важно: это не отдельные демо, а связка — уклонение отменяет атаку, парирование открывает добивание.")

# ================================================================== 5 COMBAT
s = blank()
bg(s, os.path.join(ART, "bg_content.png"))
add_cover(s, os.path.join(ART, "shot_combat.png"), 5.55, 0, 7.78, 6.95)
overlay(s, "overlay_left")
header(s, "БОЙ", "Ритм, который надо слышать", 5, 30)
text(s, "Бой построен вокруг чтения телеграфа и наказания за жадность. У каждой атаки есть замах, у каждого промаха — цена.", 0.78, 1.75, 4.55, 1.05, F_BODY, 11.5, BONE, line=1.32)
bullets(s, [
    ("Три лёгких удара ", "складываются в серию; третий — самый тяжёлый."),
    ("Сильная атака ", "копит до +5 урона, но дольше восстанавливается."),
    ("Парирование ", "190 мс: хитстоп, замедление, оглушение 1,7 с."),
    ("Добивание ", "×2,2 по врагу, потерявшему ритм."),
], 0.78, 3.02, 4.55, 2.3, 10.8, 8)
# highlight stat
text(s, "190", 0.78, 5.55, 1.5, 0.6, F_DISPLAY, 34, GOLD, True)
text(s, "мс — окно парирования", 2.05, 5.66, 3.1, 0.3, F_SANS, 9, GOLD, True, spacing=160, caps=True)
script(s, "«Парирование — не защита. Это ставка.»", 0.78, 6.25, 4.5, 0.5, 14)
footer(s, 5, note="Кадр собран из игровых ассетов прототипа")
notes(s, "Здесь показываем боевой цикл: телеграф — парирование — добивание. Парирование рискованное: промах оставляет 0,23 с беспомощности.")

# ================================================================== 6 TUTORIAL
s = blank()
bg(s, os.path.join(ART, "bg_content.png"))
header(s, "УРОВЕНЬ 01", "За кулисами: маршрут обучения", 6, 29)
add_cover(s, os.path.join(ART, "shot_tutorial.png"), 0.75, 1.64, 8.55, 4.81)
# annotation pins
pins = [(2.98, 4.8, "1"), (1.55, 5.1, "2"), (6.85, 4.55, "3"), (7.9, 4.55, "4")]
for px, py, n in pins:
    rect(s, px, py, 0.28, 0.28, RGBColor(0x0E, 0x10, 0x14), GOLD, 1.0, MSO_SHAPE.OVAL)
    text(s, n, px, py - 0.005, 0.28, 0.28, F_SANS, 8, AMBER, True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(s, "108 × 20 клеток   ·   9 обучающих зон   ·   переход на арену", 0.78, 6.55, 8.5, 0.3, F_SANS, 8.5, MUTED, spacing=160, caps=True)
# right column
x = 9.7
text(s, "МАРШРУТ", x, 1.7, 2.9, 0.3, F_SANS, 9, GOLD, True, spacing=230)
line(s, x, 2.0, 12.55, 2.0, GOLD_D, 0.7)
steps = [
    ("1", "СТАРТ", "Движение и прыжок: подсказки включаются по зонам, а не стеной текста."),
    ("2", "СОФИТ", "Чекпоинт: смерть возвращает к последнему огню, враги пересобираются."),
    ("3", "МАНЕКЕН", "Тренажёр для комбо, сильного удара и парирования. Не умирает."),
    ("4", "ДВЕРЬ", "Переход на «Пустую сцену» — первую арену с врагами."),
]
for i, (n, t_, b_) in enumerate(steps):
    y = 2.18 + i * 1.1
    text(s, n, x, y - 0.02, 0.3, 0.3, F_HEAD, 12, GOLD, True)
    text(s, t_, x + 0.38, y - 0.03, 2.45, 0.25, F_SANS, 8.5, IVORY, True, spacing=160)
    text(s, b_, x + 0.38, y + 0.23, 2.55, 0.7, F_BODY, 8.8, MUTED, line=1.22)
footer(s, 6, note="Кадр собран из игровых ассетов прототипа")
notes(s, "Обучающий уровень — это коридор из девяти зон. Игрок не читает инструкцию, а проходит механику и сразу применяет её на манекене.")

# ================================================================== 7 ARENA
s = blank()
bg(s, os.path.join(ART, "bg_content.png"))
header(s, "УРОВЕНЬ 02", "Пустая сцена: проверка боя", 7, 29)
add_cover(s, os.path.join(ART, "shot_arena.png"), 0.75, 1.62, 7.55, 4.25)
text(s, "84 × 22 клетки   ·   3 врага на сцене   ·   маятник-ловушка", 0.78, 6.0, 7.5, 0.3, F_SANS, 8.5, MUTED, spacing=150, caps=True)
text(s, "Сцена собирает все механики вместе: несколько целей, маятник, софит и дверь. Это не финальный бой, а полигон для проверки ощущений.", 0.78, 6.32, 7.5, 0.55, F_BODY, 9.5, BONE, line=1.25)
# table
x = 8.85
text(s, "ПРОТИВНИКИ", x, 1.65, 3.8, 0.3, F_SANS, 9, GOLD, True, spacing=230)
line(s, x, 1.96, 12.55, 1.96, GOLD_D, 0.7)
rows = [("МАНЕКЕН", "∞", "тренажёр"), ("ГРОМИЛА", "16", "3 урона"), ("ЭКЗЕКУТОР", "32", "6 урона"), ("МАЯТНИК", "—", "4 урона")]
for i, (name, hp, dmg) in enumerate(rows):
    y = 2.12 + i * 0.82
    text(s, name, x, y, 1.55, 0.3, F_SANS, 9.5, IVORY, True, spacing=90)
    text(s, hp, x + 1.62, y - 0.02, 0.65, 0.3, F_HEAD, 12, GOLD, True, align=PP_ALIGN.RIGHT)
    text(s, dmg, x + 2.4, y, 1.12, 0.3, F_BODY, 9, MUTED, align=PP_ALIGN.RIGHT)
    line(s, x, y + 0.56, 12.55, y + 0.56, RGBColor(0x33, 0x30, 0x2A), 0.5)
text(s, "HP указан в стежках. Урон — в единицах здоровья.", x, 5.52, 3.8, 0.5, F_BODY, 8, MUTED, italic=True)
# callout
rect(s, x, 6.05, 3.7, 0.75, CARD2, RGBColor(0x4A, 0x3C, 0x24), 0.6)
text(s, "Смерть → софит → враги пересобираются", x + 0.16, 6.15, 3.4, 0.5, F_BODY, 9, BONE, line=1.2)
footer(s, 7, note="Кадр собран из игровых ассетов прототипа")
notes(s, "Арена проверяет сразу несколько врагов и ловушку. Здесь видно, что бой читается на дистанции и что телеграфы не сливаются.")

# ================================================================== 8 FEEL
s = blank()
bg(s, os.path.join(ART, "bg_content.png"))
header(s, "ОЩУЩЕНИЕ", "Обратная связь и HUD", 8, 30)
# hearts
text(s, "СЕРДЦА-СТЕЖКИ", 0.78, 1.66, 3.6, 0.28, F_SANS, 9, GOLD, True, spacing=230)
pips = (4, 4, 3, 2, 0)
for i, p in enumerate(pips):
    s.shapes.add_picture(os.path.join(ROOT, "Assets", "Game", "Resources", "Art", "ui", f"heart_{p}.png"),
                         Inches(0.78 + i * 0.78), Inches(2.0), height=Inches(0.7))
text(s, "5 сердец × 4 стежка = 20 единиц здоровья.\nУрон отнимает часть сердца, HUD показывает заполнение.", 0.78, 2.83, 4.3, 0.8, F_BODY, 10, BONE, line=1.3)
bullets(s, [
    ("Хитстоп ", "55 / 90 / 130 мс — удар чувствуется тяжёлым."),
    ("Эффекты ", "искры, пыль, дуги, вспышки, тряска камеры."),
    ("Попапы ", "«ПАРИРОВАНО», «СБИТ РИТМ», «РАЗРЫВ НИТЕЙ»."),
    ("Смерть ", "«ЗАНАВЕС ОПУЩЕН» и возвращение к софиту."),
], 0.78, 3.9, 4.45, 2.3, 10.4, 8)
# death image
add_cover(s, os.path.join(ART, "shot_death.png"), 5.65, 1.66, 6.95, 3.91)
rect(s, 5.65, 5.57, 6.95, 0.0, None, None)  # spacer
text(s, "ЭКРАН СМЕРТИ", 5.68, 5.62, 3.0, 0.25, F_SANS, 8, GOLD, True, spacing=220)
text(s, "Смерть — часть ритма: она не выкидывает из игры, а возвращает к последнему софиту.", 5.68, 5.9, 6.9, 0.7, F_BODY, 9.5, MUTED, line=1.25)
footer(s, 8, note="Кадры собраны из игровых ассетов прототипа")
notes(s, "Здесь важна не графика, а тактильность: хитстоп, искры, звук, попапы. Сердца-стежки — это и HUD, и метафора куклы, которую зашивают.")

# ================================================================== 9 TECH
s = blank()
bg(s, os.path.join(ART, "bg_content.png"))
header(s, "ТЕХНИКА", "Под капотом прототипа", 9)
text(s, "Unity 6.3 LTS · C# · Built-in Renderer, 2D. Уровни собираются из ASCII-карт в рантайме, персонаж анимируется процедурно — без Animator и импортированных клипов.", 0.78, 1.72, 7.4, 0.85, F_BODY, 11.5, BONE, line=1.32)
# pipeline
steps = [("ASCII-КАРТА", "tutorial.txt\n108×20"), ("LEVELBUILDER", "геометрия,\nвраги, декор"), ("СЦЕНА", "коллайдеры,\nсвет, игра")]
for i, (t_, sub) in enumerate(steps):
    x = 0.78 + i * 2.62
    rect(s, x, 2.95, 2.25, 1.18, CARD, RGBColor(0x44, 0x38, 0x22), 0.7)
    text(s, t_, x + 0.14, 3.08, 2.0, 0.25, F_SANS, 8.6, IVORY, True, spacing=130)
    text(s, sub, x + 0.14, 3.38, 1.95, 0.6, F_MONO, 8.3, MUTED, line=1.2)
    if i < 2:
        text(s, "→", x + 2.27, 3.3, 0.34, 0.4, F_HEAD, 18, GOLD, True, align=PP_ALIGN.CENTER)
# ASCII fragment instead of a tiny preview strip
text(s, "ФРАГМЕНТ УРОВНЯ", 0.78, 4.52, 3.6, 0.25, F_SANS, 8, GOLD, True, spacing=200)
rect(s, 0.78, 4.8, 7.75, 1.55, CARD2, RGBColor(0x3A, 0x31, 0x22), 0.6)
text(s, "background: backstage      camera: 6.8      next: arena", 0.96, 4.92, 7.2, 0.24, F_MONO, 8, MUTED)
text(s, "....Po..C1...........2..o.....C....3..o.....#....L..6..o..m...D...", 0.96, 5.2, 7.4, 0.24, F_MONO, 7.2, RGBColor(0xD8, 0xB4, 0x78))
text(s, "##############################################################", 0.96, 5.47, 7.4, 0.24, F_MONO, 7.2, GOLD_D)
text(s, "P старт   ·   L софит   ·   D дверь   ·   m маятник   ·   ^ шипы", 0.96, 5.82, 7.4, 0.24, F_MONO, 7.0, MUTED)# right column
x = 9.15
text(s, "ИНЖЕНЕРНЫЕ РЕШЕНИЯ", x, 1.72, 3.5, 0.25, F_SANS, 8.5, GOLD, True, spacing=210)
line(s, x, 2.01, 12.55, 2.01, GOLD_D, 0.6)
items = [
    ("Процедурный риг", "позы считаются из скорости и состояния"),
    ("Плейсхолдер-арт", "замена файла без правки кода"),
    ("Один рантайм", "сцены создаются автоматически"),
    ("Проверки", "0 ошибок компиляции, smoke-test Play mode"),
]
for i, (lead, rest) in enumerate(items):
    y = 2.2 + i * 0.98
    text(s, lead, x, y, 3.35, 0.25, F_BODY, 10.5, IVORY, True)
    text(s, rest, x, y + 0.27, 3.35, 0.55, F_BODY, 8.8, MUTED, line=1.2)
text(s, "dotnet run --project Tools\\CompileCheck  →  57 проверок логики", x, 6.25, 3.4, 0.45, F_MONO, 7.5, GOLD_D)
footer(s, 9)
notes(s, "Техническая часть: уровни в ASCII, сборка в рантайме, процедурная анимация. Это позволило быстро итерировать и не зависеть от финального арта.")

# ================================================================== 10 DIVIDER
s = blank()
bg(s, os.path.join(ART, "bg_act.png"))
overlay(s, "overlay_left")
text(s, "АКТ II", 0.85, 1.25, 5.5, 0.35, F_SANS, 11, GOLD, True, spacing=500)
text(s, "НИТИ", 0.78, 1.62, 6.4, 1.5, F_DISPLAY, 78, IVORY, True, line=0.9)
line(s, 0.85, 3.35, 4.1, 3.35, GOLD, 1.2)
text(s, "Что уже придумано и прописано", 0.85, 3.55, 5.2, 0.45, F_BODY, 16, BONE, italic=True)
script(s, "«У каждой куклы есть роль.\nОсталось вспомнить свою.»", 0.85, 4.55, 5.0, 1.0, 17)
text(s, "ГЕРОЙ   ·   СЦЕНАРИЙ   ·   ЛОКАЦИИ   ·   БОССЫ", 0.85, 6.35, 6.0, 0.3, F_SANS, 8.5, MUTED, spacing=220)
footer(s, 10)
notes(s, "Переходим к тому, что пока не играется, но уже придумано: герой, начало игры, первые локации и боссы.")

# ================================================================== 11 CONCEPT
s = blank()
bg(s, os.path.join(ART, "bg_content.png"))
header(s, "КОНЦЕПТ", "Главный герой — Кукла", 11, 30)
# concept sheet with shadow
shadow = rect(s, 0.62, 1.32, 4.25, 5.85, RGBColor(0x05, 0x06, 0x08), None)
shp = s.shapes.add_picture(os.path.join(ART, "concept_sheet.png"), Inches(0.72), Inches(1.2), width=Inches(4.05))
shp.rotation = 1.8
# annotations
x = 5.55
text(s, "СИЛУЭТ И МАТЕРИАЛЫ", x, 1.66, 4.2, 0.25, F_SANS, 8.5, GOLD, True, spacing=220)
line(s, x, 1.95, 12.55, 1.95, GOLD_D, 0.7)
ann = [
    ("МАСКА", "Жемчужный фарфор. Трещина идёт через глаз и залита золотом — кингурой."),
    ("ГЛАЗА", "Две светящиеся жёлтые точки без зрачков. В темноте — единственный тёплый свет."),
    ("ПЛАЩ", "Викторианский, застёгнут ремнём через грудь. Снизу порван, как старая театральная ткань."),
    ("ПРАВАЯ РУКА", "Сломана и спрятана под плащом. Кукла не может опереться на неё — это читается в позе."),
    ("НИТИ", "Мотив марионетки: герой не помнит кукловода, но нити всё ещё тянутся вверх."),
]
for i, (lead, body_) in enumerate(ann):
    y = 2.12 + i * 0.8
    text(s, f"{i+1:02d}", x, y, 0.38, 0.25, F_SANS, 7.8, GOLD_D, True)
    text(s, lead, x + 0.42, y - 0.03, 2.0, 0.25, F_SANS, 9, IVORY, True, spacing=150)
    text(s, body_, x + 0.42, y + 0.24, 6.75, 0.55, F_BODY, 9.2, BONE, line=1.22)
script(s, "«Он не помнит, кто дергал за нити.»", 5.6, 6.05, 6.5, 0.42, 13)
# palette chips
pal = [("ЖЕМЧУГ", RGBColor(0xEF, 0xE6, 0xD6)), ("ЗОЛОТО", RGBColor(0xC9, 0xA1, 0x5A)), ("БОРДО", RGBColor(0x6E, 0x24, 0x30)), ("УГОЛЬ", RGBColor(0x1C, 0x24, 0x31)), ("БЕЖ", RGBColor(0xD9, 0xCD, 0xB8))]
for i, (name, col) in enumerate(pal):
    x0 = 5.6 + i * 1.45
    rect(s, x0, 6.6, 0.22, 0.22, col, RGBColor(0x5A, 0x4A, 0x30), 0.5)
    text(s, name, x0 + 0.3, 6.6, 1.0, 0.22, F_SANS, 7, MUTED, True, spacing=120)
footer(s, 11)
notes(s, "Все ключевые элементы концепта: жемчужная маска, золотая трещина, жёлтые глаза, викторианский рваный плащ и сломанная правая рука. Это не просто описание — это ограничения для анимации и силуэта.")

# ================================================================== 12 STORY
s = blank()
bg(s, os.path.join(ART, "bg_content.png"))
header(s, "СЦЕНАРИЙ", "Начало игры", 12, 30)
text(s, "Пролог — это обучающий уровень. Игрок просыпается в мастерской, учится двигаться и драться, зажигает первый софит и выходит на сцену.", 0.78, 1.72, 9.6, 0.65, F_BODY, 11.5, BONE, line=1.3)
beats = [
    ("01", "ПРОБУЖДЕНИЕ", "Кукла висит на нитях в мастерской. В маске вспыхивает первая искра — и нити рвутся."),
    ("02", "ГОЛОС ИЗ ЗАЛА", "Из темноты доносятся обрывки реплик. Занавес приподнимается сам."),
    ("03", "ПЕРВЫЙ СОФИТ", "Игрок зажигает софит. Театр отвечает светом, пылью и звуком — это чекпоинт."),
    ("04", "ЗА КУЛИСАМИ", "Дверь на сцену открыта. За ней — первый враг и пустая сцена."),
]
for i, (n, t_, b_) in enumerate(beats):
    x = 0.78 + i * 3.0
    rect(s, x, 2.55, 2.78, 2.75, CARD, RGBColor(0x44, 0x38, 0x22), 0.7)
    line(s, x, 2.55, x + 2.78, 2.55, GOLD, 1.2)
    text(s, n, x + 0.18, 2.72, 0.8, 0.45, F_DISPLAY, 22, GOLD, True)
    text(s, t_, x + 0.18, 3.28, 2.45, 0.28, F_SANS, 9, IVORY, True, spacing=150)
    text(s, b_, x + 0.18, 3.66, 2.42, 1.45, F_BODY, 9.4, MUTED, line=1.28)
# closing band
rect(s, 0.78, 5.72, 11.78, 0.98, CARD2, RGBColor(0x44, 0x38, 0x22), 0.6)
script(s, "«Сначала — свет софита. Потом — сцена.»", 1.0, 5.9, 6.6, 0.5, 16)
text(s, "ПРОЛОГ = ОБУЧАЮЩИЙ УРОВЕНЬ  ·  МЕХАНИКИ  ·  СОФИТ  ·  ДВЕРЬ", 8.2, 6.05, 4.1, 0.25, F_SANS, 7.2, GOLD, True, spacing=160, align=PP_ALIGN.RIGHT)
footer(s, 12)
notes(s, "Четыре бита пролога: пробуждение, голос, софит, дверь. Это скелет начала игры, который уже совпадает с обучающим уровнем.")
# ================================================================== 13 LOCATIONS
s = blank()
bg(s, os.path.join(ART, "bg_content.png"))
header(s, "МИР", "Первые локации", 13, 30)
text(s, "Три зоны первого акта: каждая со своим светом, палитрой и правилом боя. Боссы вписаны в пространство, а не висят отдельно.", 0.78, 1.66, 9.6, 0.5, F_BODY, 10.5, BONE, line=1.25)
locs = [
    ("I", "ФОЙЕ", "«ПОЗОЛОЧЕННЫЙ БИЛЕТ»", "loc_foyer.png",
     ["Бархат, касса, афиши, пыль и золотая лепнина.", "Хаб и первый софит. Мини-босс — Билетёр."]),
    ("II", "ПАРТЕР", "«ПУСТЫЕ КРЕСЛА»", "loc_hall.png",
     ["Ряды кресел, ложи, люстра и сцена в глубине.", "Вертикальные подъёмы. Босс — Прима."]),
    ("III", "ЗАКУЛИСЬЕ", "«ЗА КУЛИСАМИ»", "loc_backstage.png",
     ["Канаты, мостки, механизмы и гримёрки.", "Обучение и маятники. Дверь на сцену."]),
]
styles = ["ЗОЛОТО · БАРХАТ · ПЫЛЬ", "БОРДО · СВЕТ · ТЕНИ", "ДЕРЕВО · КАНАТ · ХОЛОД"]
for i, (rn, name, sub, img, points) in enumerate(locs):
    x = 0.75 + i * 4.02
    rect(s, x, 2.36, 3.76, 4.42, CARD, RGBColor(0x44, 0x38, 0x22), 0.7)
    add_cover(s, os.path.join(ART, img), x + 0.08, 2.44, 3.6, 2.08)
    text(s, rn, x + 0.18, 4.62, 0.4, 0.3, F_DISPLAY, 13, GOLD, True)
    text(s, name, x + 0.58, 4.64, 1.8, 0.3, F_SANS, 9.5, IVORY, True, spacing=160)
    text(s, sub, x + 0.18, 4.93, 3.35, 0.25, F_SANS, 7.3, GOLD, True, spacing=110)
    bullets(s, points, x + 0.18, 5.3, 3.35, 1.1, 8.2, 5, MUTED)
    line(s, x + 0.18, 6.28, x + 3.55, 6.28, RGBColor(0x3A, 0x31, 0x22), 0.6)
    text(s, styles[i], x + 0.18, 6.38, 3.35, 0.25, F_SANS, 7.2, GOLD_D, True, spacing=150)
footer(s, 13)
notes(s, "Локации задают палитру и правило: фойе — золото и бархат, партер — бордо и софиты, закулисье — канаты и холодный свет.")

# ================================================================== 14 BOSSES
s = blank()
bg(s, os.path.join(ART, "bg_curtain.png"))
overlay(s, "overlay_left")
header(s, "ПРОТИВНИКИ", "Боссы первого акта", 14, 30)
text(s, "Каждый босс — экзамен на конкретную механику: парирование, движение или чтение телеграфа.", 0.78, 1.7, 8.0, 0.4, F_BODY, 11, BONE, line=1.25)
bosses = [
    ("I", "БИЛЕТЁР", "МИНИ-БОСС ФОЙЕ",
     ["Компостер вместо правой руки.", "Серия из трёх ударов — парируемая.", "Гасит софиты; бой в темноте."],
     "Награда: ключ в партер"),
    ("II", "ПРИМА", "БОСС ПАРТЕРА",
     ["Две фазы: танец и срыв занавеса.", "Веер лезвий на нитях.", "Парируемая серия — окно добивания."],
     "Награда: первый акт"),
    ("III", "КУКЛОВОД", "ТЕНЬ ФИНАЛА",
     ["Тот, кто держит нити.", "Бой за кадром — тизер.", "Появляется в финале акта."],
     "Награда: ответы"),
]
for i, (rn, name, role, points, reward) in enumerate(bosses):
    x = 0.78 + i * 4.02
    text(s, rn, x, 2.35, 0.8, 0.6, F_DISPLAY, 30, GOLD, True)
    text(s, name, x + 0.75, 2.42, 2.8, 0.4, F_SANS, 14, IVORY, True, spacing=170)
    text(s, role, x + 0.75, 2.78, 2.8, 0.25, F_SANS, 7.5, GOLD, True, spacing=180)
    line(s, x, 3.22, x + 3.55, 3.22, RGBColor(0x55, 0x43, 0x2A), 0.7)
    bullets(s, points, x, 3.42, 3.55, 1.55, 9.6, 6, BONE)
    pill(s, reward, x, 5.15, 2.75, 0.28)
line(s, 0.78, 5.95, 12.55, 5.95, RGBColor(0x4A, 0x3C, 0x24), 0.8)
text(s, "ПРАВИЛО АКТА", 0.78, 6.14, 2.0, 0.25, F_SANS, 8.5, GOLD, True, spacing=220)
text(s, "Телеграф не короче 0,45 с   ·   парирование — риск   ·   смерть возвращает к софиту", 0.78, 6.44, 9.5, 0.35, F_BODY, 11, BONE, italic=True)
script(s, "Босс — это экзамен, а не стена.", 9.6, 6.35, 3.0, 0.4, 13)
footer(s, 14)
notes(s, "Боссы — это не просто большие враги. Билетёр проверяет парирование, Прима — движение и смену фаз, Кукловод — обещание финала.")

# ================================================================== 15 NEXT
s = blank()
bg(s, os.path.join(ART, "bg_content.png"))
header(s, "ПЛАН", "Что дальше", 15, 30)
cols = [
    ("v0.2", "«СТАТЬ ИГРОЙ»", ["Нить / стамина на уклонение и сильную атаку.", "Анимации: idle, run, attack, parry, hurt.", "Записанный звук и музыка.", "Сохранения в JSON."]),
    ("v0.3", "«ТЕАТР»", ["Мастерская кукловода: лифты и механизмы.", "Новые враги: марионетка, щитоносец, дирижёр.", "Прима: две фазы, парируемая серия.", "Интерактивные декорации."]),
    ("v1.0", "«БОЛЬШАЯ СЦЕНА»", ["Комнаты и бесшовные переходы.", "Прогрессия: новые сердца и приёмы.", "Полноценный арт и финальный босс.", "Релизная сборка."]),
]
for i, (ver, name, items) in enumerate(cols):
    x = 0.78 + i * 4.02
    text(s, ver, x, 1.82, 1.2, 0.55, F_DISPLAY, 26, GOLD, True)
    text(s, name, x, 2.42, 3.6, 0.28, F_SANS, 9, IVORY, True, spacing=180)
    line(s, x, 2.78, x + 3.5, 2.78, RGBColor(0x4A, 0x3C, 0x24), 0.8)
    bullets(s, items, x, 2.98, 3.5, 2.3, 9.5, 8, BONE)
# closing band
rect(s, 0.78, 5.4, 11.78, 1.26, RGBColor(0x1B, 0x10, 0x14), RGBColor(0x4A, 0x3C, 0x24), 0.8)
line(s, 0.98, 5.62, 4.2, 5.62, GOLD_D, 0.7)
text(s, "«Занавес не опущен.»", 1.0, 5.72, 6.0, 0.55, F_SCRIPT, 23, RGBColor(0xE6, 0xC8, 0x92))
text(s, "Спасибо. Вопросы?", 9.0, 5.78, 3.4, 0.4, F_BODY, 11, IVORY, italic=True, align=PP_ALIGN.RIGHT)
footer(s, 15)
notes(s, "Финал: ближайшие шаги — нить, анимации, звук, сохранения. Дальше — мастерская и Прима. Спасибо.")

prs.save(OUT)
print("saved", OUT, "slides", len(prs.slides))

"""Короткий дек на 5 слайдов по прототипу Puppeteers of the Abyss.

Запуск: python Presentation/build_brief_deck.py
Собирает фоны (PIL) и презентацию (python-pptx) в Presentation/.
"""
import os

from PIL import Image, ImageDraw, ImageFilter
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

ROOT = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(ROOT, "art")
BUILD = os.path.join(ROOT, "brief_bg")
OUT = os.path.join(ROOT, "PUPPETEERS_v0.1_brief.pptx")

INK = RGBColor(0x0E, 0x11, 0x16)
BORDEAUX = RGBColor(0x4A, 0x1A, 0x20)
GOLD = RGBColor(0xC9, 0xA2, 0x27)
AMBER = RGBColor(0xE0, 0xB4, 0x5C)
IVORY = RGBColor(0xEF, 0xE6, 0xD6)
BEIGE = RGBColor(0xC8, 0xBC, 0xA8)
MUTED = RGBColor(0x8C, 0x83, 0x76)
CARD = RGBColor(0x14, 0x18, 0x1E)

HEAD = "Georgia"
BODY = "Segoe UI"


# --------------------------------------------------------------------------- PIL assets
def cover(im, size):
    tw, th = size
    w, h = im.size
    k = max(tw / w, th / h)
    im = im.resize((int(w * k + 0.5), int(h * k + 0.5)), Image.LANCZOS)
    x = (im.size[0] - tw) // 2
    y = (im.size[1] - th) // 2
    return im.crop((x, y, x + tw, y + th))


def make_bg(src, out, size=(1920, 1080), darken=0.55, bottom=0.55, vignette=0.55):
    im = cover(Image.open(src).convert("RGB"), size)
    tint = Image.new("RGB", size, (9, 10, 13))
    im = Image.blend(im, tint, darken)

    # нижний градиент
    grad = Image.new("L", (1, size[1]))
    for y in range(size[1]):
        t = y / (size[1] - 1)
        grad.putpixel((0, y), int(255 * min(1.0, (t ** 1.7) * bottom * 2.2)))
    dark = Image.new("RGB", size, (7, 8, 10))
    im = Image.composite(dark, im, grad.resize(size))

    # виньетка
    v = Image.new("L", (size[0] // 4, size[1] // 4), 0)
    d = ImageDraw.Draw(v)
    d.ellipse([-v.size[0] * 0.18, -v.size[1] * 0.25, v.size[0] * 1.18, v.size[1] * 1.25], fill=255)
    v = v.filter(ImageFilter.GaussianBlur(60)).resize(size)
    dark2 = Image.new("RGB", size, (5, 6, 8))
    im = Image.composite(im, dark2, v.point(lambda p: int(255 - p * vignette)))

    os.makedirs(BUILD, exist_ok=True)
    im.save(out, "JPEG", quality=90)
    return out


def build_backgrounds():
    return {
        "title": make_bg(os.path.join(ART, "title_bg.png"), os.path.join(BUILD, "title.jpg"),
                         darken=0.30, bottom=0.75, vignette=0.35),
        "content": make_bg(os.path.join(ART, "bg_curtain.png"), os.path.join(BUILD, "content.jpg"),
                           darken=0.72, bottom=0.45, vignette=0.55),
        "shots": make_bg(os.path.join(ART, "bg_dark.png"), os.path.join(BUILD, "shots.jpg"),
                         darken=0.80, bottom=0.35, vignette=0.50),
        "level": make_bg(os.path.join(ART, "loc_backstage.png"), os.path.join(BUILD, "level.jpg"),
                         darken=0.74, bottom=0.50, vignette=0.55),
        "hero": make_bg(os.path.join(ART, "bg_act.png"), os.path.join(BUILD, "hero.jpg"),
                        darken=0.76, bottom=0.55, vignette=0.60),
    }


# --------------------------------------------------------------------------- pptx helpers
def textbox(slide, x, y, w, h, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    tf.paragraphs[0].alignment = align
    return tb


def para(tf, first=False, space_before=0, space_after=0, line=1.0, align=PP_ALIGN.LEFT):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = align
    p.space_before = Pt(space_before)
    p.space_after = Pt(space_after)
    p.line_spacing = line
    return p


def run(p, text, font=BODY, size=14, color=BEIGE, bold=False, italic=False, spacing=None):
    r = p.add_run()
    r.text = text
    f = r.font
    f.name = font
    f.size = Pt(size)
    f.bold = bold
    f.italic = italic
    f.color.rgb = color
    if spacing:
        r._r.get_or_add_rPr().set("spc", str(int(spacing)))
    return r


def line(slide, x1, y1, x2, y2, color=GOLD, width=0.75, alpha=None):
    from pptx.enum.shapes import MSO_CONNECTOR
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(width)
    if alpha is not None:
        ln = c.line._get_or_add_ln()
        fill = ln.find(qn("a:solidFill"))
        if fill is not None:
            clr = fill.find(qn("a:srgbClr"))
            if clr is not None:
                a = clr.makeelement(qn("a:alpha"), {"val": str(int(alpha * 1000))})
                clr.append(a)
    return c


def card(slide, x, y, w, h, fill=CARD, alpha=None, border=GOLD, border_alpha=None):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.adjustments[0] = 0.08
    sh.shadow.inherit = False
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    sh.line.color.rgb = border
    sh.line.width = Pt(0.9)
    return sh


def frame(slide, x, y, w, h, color=GOLD, width=0.75):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.shadow.inherit = False
    sh.fill.background()
    sh.line.color.rgb = color
    sh.line.width = Pt(width)
    return sh


def header(slide, label, num):
    tb = textbox(slide, 0.75, 0.5, 8.0, 0.3)
    p = para(tb.text_frame, first=True)
    run(p, label, BODY, 10.5, GOLD, spacing=260)

    tb = textbox(slide, 8.6, 0.5, 3.98, 0.3, align=PP_ALIGN.RIGHT)
    p = para(tb.text_frame, first=True, align=PP_ALIGN.RIGHT)
    run(p, "PUPPETEERS OF THE ABYSS  ·  ПРОТОТИП v0.1", BODY, 9.5, MUTED, spacing=160)

    line(slide, 0.75, 0.92, 12.58, 0.92, GOLD, 0.75, alpha=0.35)

    tb = textbox(slide, 12.1, 7.02, 0.5, 0.3, align=PP_ALIGN.RIGHT)
    p = para(tb.text_frame, first=True, align=PP_ALIGN.RIGHT)
    run(p, "%02d" % num, HEAD, 11, GOLD)


def footer(slide, text_left="PUPPETEERS OF THE ABYSS"):
    tb = textbox(slide, 0.75, 7.02, 8.0, 0.3)
    p = para(tb.text_frame, first=True)
    run(p, text_left, BODY, 9, MUTED, spacing=180)


def heading(slide, x, y, w, title, sub=None, size=34):
    tb = textbox(slide, x, y, w, 1.0)
    tf = tb.text_frame
    p = para(tf, first=True, line=0.95)
    run(p, title, HEAD, size, IVORY, bold=True)
    if sub:
        p2 = para(tf, space_before=6, line=1.0)
        run(p2, sub, HEAD, size * 0.5, AMBER, italic=True)
    return tb


def picture(slide, path, x, y, w, h):
    return slide.shapes.add_picture(path, Inches(x), Inches(y), Inches(w), Inches(h))


# --------------------------------------------------------------------------- slides
def slide_title(prs, bg):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    picture(s, bg, 0, 0, 13.333, 7.5)

    tb = textbox(s, 0.9, 0.75, 9.0, 0.3)
    p = para(tb.text_frame, first=True)
    run(p, "ОТЧЁТ О ПРОДЕЛАННОЙ РАБОТЕ   ·   2026", BODY, 11, GOLD, spacing=300)

    tb = textbox(s, 0.86, 1.55, 11.0, 2.9)
    tf = tb.text_frame
    p = para(tf, first=True, line=0.92)
    run(p, "PUPPETEERS", HEAD, 78, IVORY, bold=True, spacing=40)
    p = para(tf, line=0.92)
    run(p, "OF THE ABYSS", HEAD, 78, IVORY, bold=True, spacing=40)

    line(s, 0.95, 4.28, 3.2, 4.28, GOLD, 1.25, alpha=0.85)

    tb = textbox(s, 0.9, 4.45, 9.0, 0.5)
    p = para(tb.text_frame, first=True)
    run(p, "КУКЛОВОДЫ БЕЗДНЫ", BODY, 17, AMBER, spacing=420)

    tb = textbox(s, 0.9, 5.05, 8.6, 0.9)
    tf = tb.text_frame
    p = para(tf, first=True, line=1.15)
    run(p, "2D souls-like платформер в заброшенном кукольном театре",
        HEAD, 19, BEIGE, italic=True)
    p = para(tf, space_before=4)
    run(p, "«Занавес поднят. Зрителей нет.»", HEAD, 16, MUTED, italic=True)

    line(s, 0.95, 6.45, 12.4, 6.45, GOLD, 0.75, alpha=0.3)

    tb = textbox(s, 0.9, 6.62, 8.0, 0.3)
    p = para(tb.text_frame, first=True)
    run(p, "ПРОТОТИП v0.1   ·   UNITY 6.3 LTS   ·   WINDOWS", BODY, 11, BEIGE, spacing=240)

    tb = textbox(s, 8.0, 6.62, 4.4, 0.3, align=PP_ALIGN.RIGHT)
    p = para(tb.text_frame, first=True, align=PP_ALIGN.RIGHT)
    run(p, "механики · уровень · концепт", HEAD, 12, MUTED, italic=True)


def slide_mechanics(prs, bg):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    picture(s, bg, 0, 0, 13.333, 7.5)
    header(s, "01   ·   ЧТО УЖЕ РАБОТАЕТ", 2)

    heading(s, 0.75, 1.18, 9.5, "Шесть механик и сердца-стежки",
            "Всё это уже играется в билде, а не лежит на бумаге")

    items = [
        ("A / D", "ДВИЖЕНИЕ", "Инерция, переменная высота прыжка, coyote time 0,1 с и буфер 0,12 с"),
        ("SPACE", "ОТСКОК ОТ СТЕН", "Скольжение по стене и отскок с импульсом +2,3 юнита"),
        ("J", "КОМБО", "Три лёгких удара с буфером ввода и отменой в уклонение"),
        ("K", "СИЛЬНАЯ АТАКА", "Замах с зарядкой: до +5 урона и увеличенный выпад"),
        ("L", "ПАРИРОВАНИЕ", "Окно 190 мс, оглушение 1,7 с, добивание ×2,2"),
        ("SHIFT", "УКЛОНЕНИЕ", "i-frames 0,04–0,26 с, рывок или кувырок назад"),
    ]

    x0, y0 = 0.75, 3.02
    w, h, gx, gy = 3.78, 1.52, 0.22, 0.2
    for i, (key, name, desc) in enumerate(items):
        col, row = i % 3, i // 3
        x = x0 + col * (w + gx)
        y = y0 + row * (h + gy)
        card(s, x, y, w, h)

        tb = textbox(s, x + 0.3, y + 0.2, w - 0.6, 0.28)
        p = para(tb.text_frame, first=True)
        run(p, key, BODY, 10, GOLD, spacing=200)

        tb = textbox(s, x + 0.3, y + 0.48, w - 0.6, 0.3)
        p = para(tb.text_frame, first=True)
        run(p, name, HEAD, 14.5, IVORY, bold=True, spacing=30)

        tb = textbox(s, x + 0.3, y + 0.82, w - 0.6, 0.6)
        p = para(tb.text_frame, first=True, line=1.0)
        run(p, desc, BODY, 10.5, BEIGE)

    line(s, 0.75, 6.28, 12.58, 6.28, GOLD, 0.75, alpha=0.25)
    tb = textbox(s, 0.75, 6.42, 11.8, 0.35)
    p = para(tb.text_frame, first=True)
    run(p, "5 сердец × 4 стежка = 20 HP   ·   враги: манекен, громила, экзекутор, маятник   ·   "
           "смерть возвращает к софиту", BODY, 11, BEIGE, spacing=40)
    footer(s)


def slide_shots(prs, bg):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    picture(s, bg, 0, 0, 13.333, 7.5)
    header(s, "02   ·   В КАДРЕ", 3)

    heading(s, 0.75, 1.18, 9.5, "Как это выглядит",
            "Настоящие кадры из собранного билда, без рендеров и мокапов")

    big = os.path.join(ROOT, "shots", "03_arena.png")
    small1 = os.path.join(ROOT, "shots", "01_tutorial.png")
    small2 = os.path.join(ROOT, "shots", "02_dummy.png")

    picture(s, big, 0.75, 2.12, 7.62, 4.29)
    frame(s, 0.75, 2.12, 7.62, 4.29)

    picture(s, small1, 8.62, 2.12, 3.96, 2.0)
    frame(s, 8.62, 2.12, 3.96, 2.0)

    picture(s, small2, 8.62, 4.52, 3.96, 2.0)
    frame(s, 8.62, 4.52, 3.96, 2.0)

    captions = [
        (0.75, 6.52, "АРЕНА  ·  три врага, сердца на три пятых"),
        (8.62, 4.2, "ОБУЧЕНИЕ  ·  старт у занавеса"),
        (8.62, 6.6, "МАНЕКЕН  ·  комбо и подсказки"),
    ]
    for x, y, text in captions:
        tb = textbox(s, x, y, 5.0, 0.25)
        p = para(tb.text_frame, first=True)
        run(p, text, BODY, 9, MUTED, spacing=180)
    footer(s)


def slide_level(prs, bg):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    picture(s, bg, 0, 0, 13.333, 7.5)
    header(s, "03   ·   ТЕСТОВЫЙ УРОВЕНЬ", 4)

    heading(s, 0.75, 1.18, 10.0, "За кулисами → Пустая сцена",
            "Один забег: обучение, первый софит и дверь на арену")

    steps = [
        ("01", "СТАРТ", "Кукла на дощатой сцене, 5 сердец"),
        ("02", "ЯМЫ И ШИПЫ", "Прыжок через провал, цена ошибки — 1 сердце"),
        ("03", "КОЛОДЕЦ", "Серия отскоков от стен наверх"),
        ("04", "МАСТЕРСКАЯ", "Комбо по манекену, маятник для парирования"),
        ("05", "ДВЕРЬ", "Переход на арену с тремя врагами"),
    ]

    y = 3.05
    for i, (num, name, desc) in enumerate(steps):
        line(s, 1.28, y + 0.02, 1.28, y + 0.78, GOLD, 0.75, alpha=0.35)
        tb = textbox(s, 0.75, y, 0.45, 0.3)
        p = para(tb.text_frame, first=True)
        run(p, num, HEAD, 12, GOLD)

        tb = textbox(s, 1.55, y - 0.04, 2.1, 0.3)
        p = para(tb.text_frame, first=True)
        run(p, name, HEAD, 13.5, IVORY, bold=True, spacing=30)

        tb = textbox(s, 3.65, y - 0.02, 3.9, 0.6)
        p = para(tb.text_frame, first=True, line=1.0)
        run(p, desc, BODY, 10.5, BEIGE)

        y += 0.8

    # правая колонка: цифры
    stats = [("108 × 20", "клеток обучения"), ("84 × 22", "клетки арены"),
             ("2", "сцены"), ("4", "типа врагов")]
    yy = 2.98
    for value, label in stats:
        tb = textbox(s, 8.6, yy, 3.6, 0.5)
        p = para(tb.text_frame, first=True, line=0.9)
        run(p, value, HEAD, 24, AMBER, bold=True)

        tb = textbox(s, 8.6, yy + 0.46, 3.6, 0.3)
        p = para(tb.text_frame, first=True, line=1.0)
        run(p, label, BODY, 10, MUTED, spacing=80)

        yy += 0.96

    tb = textbox(s, 8.55, 6.55, 4.0, 0.3)
    p = para(tb.text_frame, first=True)
    run(p, "проверено в Unity: 0 ошибок, Play mode", BODY, 9, MUTED, spacing=120)
    footer(s)


def slide_concept(prs, bg):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    picture(s, bg, 0, 0, 13.333, 7.5)
    header(s, "04   ·   В РАЗРАБОТКЕ", 5)

    concept = os.path.join(ART, "doll_front.png")
    hero_w = 5.0 * 1000.0 / 1520.0
    picture(s, concept, 0.75, 1.25, hero_w, 5.0)
    frame(s, 0.75, 1.25, hero_w, 5.0)

    tb = textbox(s, 0.75, 6.32, 3.55, 0.3)
    p = para(tb.text_frame, first=True)
    run(p, "КОНЦЕПТ  ·  КУКЛА", BODY, 9, MUTED, spacing=220)

    heading(s, 4.75, 1.18, 7.8, "Главный герой — Кукла",
            "Жемчужная маска, золотая трещина, сломанная рука")

    traits = [
        ("МАСКА", "Жемчужный фарфор. Трещина через глаз залита золотом."),
        ("ГЛАЗА", "Две светящиеся жёлтые точки — единственный тёплый свет."),
        ("ПЛАЩ", "Викторианский, застёгнут ремнём, снизу порван."),
        ("РУКА", "Правая сломана и спрятана под плащом — читается в позе."),
    ]
    x0, y0, w, h = 4.75, 2.9, 3.8, 0.96
    for i, (name, desc) in enumerate(traits):
        col, row = i % 2, i // 2
        x = x0 + col * (w + 0.25)
        y = y0 + row * (h + 0.16)
        card(s, x, y, w, h)

        tb = textbox(s, x + 0.24, y + 0.14, w - 0.48, 0.26)
        p = para(tb.text_frame, first=True)
        run(p, name, BODY, 9.5, GOLD, spacing=240)

        tb = textbox(s, x + 0.24, y + 0.4, w - 0.48, 0.5)
        p = para(tb.text_frame, first=True, line=1.0)
        run(p, desc, BODY, 10.5, BEIGE)

    line(s, 4.75, 5.02, 12.5, 5.02, GOLD, 0.75, alpha=0.25)

    tb = textbox(s, 4.75, 5.16, 8.0, 0.3)
    p = para(tb.text_frame, first=True)
    run(p, "ЧТО УЖЕ ПРИДУМАНО", BODY, 9.5, GOLD, spacing=260)

    bottom = [
        ("НАЧАЛО ИГРЫ", "Пролог в мастерской: нити рвутся, первый софит, дверь на сцену."),
        ("ЛОКАЦИИ", "Фойе, партер, закулисье — свет, палитра и правило боя у каждой."),
        ("БОССЫ", "Билетёр (фойе), Прима (партер), Кукловод — тень финала."),
    ]
    x = 4.75
    for name, desc in bottom:
        tb = textbox(s, x, 5.52, 2.45, 0.26)
        p = para(tb.text_frame, first=True)
        run(p, name, HEAD, 10.5, AMBER, bold=True, spacing=60)

        tb = textbox(s, x, 5.8, 2.45, 0.75)
        p = para(tb.text_frame, first=True, line=1.0)
        run(p, desc, BODY, 9, BEIGE)
        x += 2.62

    footer(s)


def main():
    backgrounds = build_backgrounds()

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    slide_title(prs, backgrounds["title"])
    slide_mechanics(prs, backgrounds["content"])
    slide_shots(prs, backgrounds["shots"])
    slide_level(prs, backgrounds["level"])
    slide_concept(prs, backgrounds["hero"])

    try:
        prs.save(OUT)
        print("saved:", OUT, "slides:", len(prs.slides))
    except PermissionError:
        alt = OUT.replace(".pptx", "_v2.pptx")
        prs.save(alt)
        print("saved (original locked):", alt, "slides:", len(prs.slides))


if __name__ == "__main__":
    main()

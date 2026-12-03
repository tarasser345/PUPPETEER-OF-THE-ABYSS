# -*- coding: utf-8 -*-
"""
make_mockups.py — 3 мокапа ресепшн-уголка Кристиана в Фойе (staging, НЕ финальный арт).

Запуск:
    python make_mockups.py

Собирает:
    mockup_A.png   — единый фон: стойка врисована, Кристиан за ней (1 слой)
    mockup_B.png   — фон + отдельная передняя стойка-слой, Кристиан между ними (2 слоя, рекомендация)
    mockup_C.png   — крупный план уголка (меню/промо), без игрока
    contact_sheet.png — A/B/C + reference_ingame для сравнения
    mockup_B_back_layer.png / mockup_B_desk_layer.png — разбивка B на слои

Основа — реальные ассеты игры; недостающие объёмы/свет дорисованы кистью (PIL/numpy).
"""
import os
import sys
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mocklib import *  # noqa

os.makedirs(OUT, exist_ok=True)
random.seed(20261203)


# ================================================================ маски/тени
def feather_mask_rect(cam, x0u, x1u, y0u, y1u, fade=0.55):
    """L-маска прямоугольника в мировых координатах с мягкими левым/правым краями."""
    X0, X1 = cam.X(x0u), cam.X(x1u)
    Y0, Y1 = cam.YB(y1u, y0u)
    xx = np.arange(WW, dtype=np.float32)[None, :]
    yy = np.arange(HH, dtype=np.float32)[:, None]
    f = max(1.0, cam.L(fade))
    mx = np.clip((xx - X0) / f, 0, 1) * np.clip((X1 - xx) / f, 0, 1)
    inside = ((xx >= X0) & (xx <= X1)).astype(np.float32)
    insidey = ((yy >= Y0) & (yy <= Y1)).astype(np.float32)
    m = mx * inside * insidey
    return Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8), "L")


# ================================================================ мир (фон B1)
def build_world(cam):
    scene = Image.new("RGB", (WW, HH), INK)
    draw_foyer_bg(scene, cam)
    draw_floor(scene, cam)

    # стена ниши отдельным RGBA-слоем с мягкими краями (как reception_back с feather)
    wall = Image.new("RGBA", (WW, HH), (0, 0, 0, 0))
    draw_niche_wall(wall, cam)
    m = feather_mask_rect(cam, 6.75, 20.05, 2.0, 8.0, fade=1.05)
    scene.paste(wall, (0, 0), m)

    draw_mezzanine(scene, cam)
    draw_pilasters(scene, cam)

    # левая треть: гардероб, ключница, маски
    draw_wardrobe(scene, cam)
    draw_key_rack(scene, cam, 8.05, 4.70, 8.85, 5.70)

    # афиши + плашки «ИМЯ · ПАЛ»
    draw_poster_frame(scene, cam, 10.30, 4.90, 1.42, 1.90, "posters/kris_torn.png",
                      label="КРИСТИАН · ПАЛ")
    draw_poster_frame(scene, cam, 13.50, 4.90, 1.42, 1.90, "posters/richter.png",
                      label="РИХТЕР · ПАЛ")
    draw_poster_frame(scene, cam, 16.70, 4.90, 1.42, 1.90, "posters/bonnie.png",
                      label="БОННИ · ПАЛ")

    # полки с трофеями
    draw_shelves(scene, cam)

    # маски: две между рамами, две по краям
    draw_wall_masks(scene, cam, [(11.90, 6.10, 0.58), (15.10, 6.10, 0.58),
                                 (8.45, 6.38, 0.42), (18.50, 6.28, 0.42)])

    # подсвечники-лампы
    draw_sconce(scene, cam, 9.25, 5.95, candles=3, lit=1.0)
    draw_sconce(scene, cam, 17.95, 5.95, candles=1, lit=0.7)

    # вывеска
    draw_sign(scene, cam, 11.0, 6.97, 16.0, 7.67, "ЛАВКА КРИСТИАНА", "ДУШИ · СОВЕТЫ")

    # граммофон на шкафчике справа
    draw_gramophone(scene, cam, 18.52, 3.62, 2.55)

    # паутина в верхних углах ниши
    draw_cobweb(scene, cam, 7.80, 7.35, 0.75)
    draw_cobweb(scene, cam, 19.10, 7.35, 0.65, flip=True)

    return scene


def place_christian(scene, cam, clip_below=None, effects=True):
    spr = asset("npc/christian_sitting.png")
    h = 1.65 * 1.25          # scale 1.65 по схеме → рост ~2.06 юнита
    top = 4.34               # верх шляпы; над стойкой видно ~1.04 юнита (голова+плечи)
    wy = top - h
    cast_shadow(scene, spr, cam, 13.50, wy, dx=cam.L(0.14), dy=-cam.L(0.03),
                blur_r=cam.L(0.12), opacity=0.62, color=INK, h_units=h)

    if clip_below is not None:
        # вариант A: низ спрайта жёстко обрезан по линии стойки (маска альфы)
        k = cam.L(h) / spr.height
        nw, nh = int(spr.width * k), int(spr.height * k)
        x0 = int(cam.X(13.50) - nw / 2)
        y0 = int(cam.Y(wy) - nh)
        s = tint_sprite(spr.resize((nw, nh), Image.LANCZOS),
                        mul=(1.12, 0.92, 0.86), add=(9, 4, 2))
        a = np.asarray(s.getchannel("A"), np.float32) / 255.0
        yy = np.arange(nh, dtype=np.float32)[:, None] + y0
        cut = (yy < cam.Y(clip_below)).astype(np.float32)
        m = (a * cut * 255).astype(np.uint8)
        s.putalpha(Image.fromarray(m, "L"))
        paste_rgba(scene, s, x0, y0)
        # тонкая жёсткая линия среза на кромке стойки
        d = ImageDraw.Draw(scene)
        d.line((cam.X(12.55), cam.Y(clip_below) - 1, cam.X(14.45), cam.Y(clip_below) - 1),
               fill=(8, 5, 6, 220), width=2)
        return

    paste_units(scene, spr, cam, 13.50, wy, h_units=h,
                mul=(1.12, 0.92, 0.86), add=(9, 4, 2))
    if not effects:
        return

    # --- эффекты по альфе спрайта: тень по низу тела + тёплый контровой кант
    k = cam.L(h) / spr.height
    nw, nh = int(spr.width * k), int(spr.height * k)
    x0 = int(cam.X(13.50) - nw / 2)
    y0 = int(cam.Y(wy) - nh)
    a = spr.getchannel("A").resize((nw, nh), Image.LANCZOS)
    al = np.asarray(a, np.float32) / 255.0

    dark = Image.new("RGBA", (nw, nh), (0, 0, 0, 0))
    ramp = np.clip((np.arange(nh, dtype=np.float32) - nh * 0.29) / (nh * 0.20), 0, 1)
    garr = np.repeat(ramp[:, None], nw, axis=1)
    dark.putalpha(Image.fromarray((al * garr * 255 * 1.05).astype(np.uint8), "L"))
    scene.paste(dark, (x0, y0), dark)

    edge = ImageChops.subtract(a, ImageChops.offset(a, 5, 0))
    edge = edge.filter(ImageFilter.GaussianBlur(cam.L(0.012)))
    warm = Image.new("RGBA", (nw, nh), (255, 214, 156, 0))
    warm.putalpha(Image.fromarray((np.asarray(edge, np.float32) * 0.85)
                                  .astype(np.uint8), "L"))
    scene.paste(warm, (x0, y0), warm)
    hat = Image.new("RGBA", (nw, nh), (255, 226, 178, 0))
    mh = radial_L(nw * 0.36, nh * 0.05, nw * 0.55, power=2.0, w=nw, h=nh)
    hat.putalpha(Image.fromarray((np.asarray(mh, np.float32) * 0.30 * al)
                                 .astype(np.uint8), "L"))
    scene.paste(hat, (x0, y0), hat)

    # объём: слева тёплый свет (свеча), справа мягкая тень
    xarr = np.linspace(0.0, 1.0, nw, dtype=np.float32)[None, :]
    warm_a = (np.clip(1.0 - xarr * 1.4, 0, 1) ** 1.4) * al * 0.22
    warm = Image.new("RGBA", (nw, nh), (255, 214, 158, 0))
    warm.putalpha(Image.fromarray((warm_a * 255).astype(np.uint8), "L"))
    scene.paste(warm, (x0, y0), warm)
    sh_a = (np.clip((xarr - 0.42) / 0.58, 0, 1) ** 1.2) * al * 0.42
    shd = Image.new("RGBA", (nw, nh), (6, 3, 4, 0))
    shd.putalpha(Image.fromarray((sh_a * 255).astype(np.uint8), "L"))
    scene.paste(shd, (x0, y0), shd)


def place_hands(scene, cam):
    """кисти Кристиана на стойке (из его же спрайта: перчатки-кружки) + рукава."""
    spr = asset("npc/christian_sitting.png")
    for box, wx, rot in [((18, 190, 62, 254), 13.06, -7), ((194, 190, 238, 254), 13.94, 7)]:
        hand = spr.crop(box)
        ellipse_shadow(scene, cam, wx, 3.305, 0.13, 0.028, opacity=0.5, blur_r=0.015)
        d = ImageDraw.Draw(scene)
        cw = cam.L(0.20)
        chh = cam.L(0.11)
        cx_ = cam.X(wx)
        y0 = cam.Y(3.30)
        d.rounded_rectangle((cx_ - cw / 2, y0 - chh * 0.2, cx_ + cw / 2, y0 + chh * 0.8),
                            radius=int(cam.L(0.02)), fill=hx("241820"))
        d.rounded_rectangle((cx_ - cw / 2, y0 - chh * 0.2, cx_ + cw / 2, y0 + chh * 0.8),
                            radius=int(cam.L(0.02)), outline=hx("0C080A"), width=1)
        d.line((cx_ - cw * 0.45, y0 + chh * 0.32, cx_ + cw * 0.45, y0 + chh * 0.32),
               fill=hx("B08A3E"), width=max(1, int(cam.L(0.012))))
        paste_units(scene, hand, cam, wx, 3.30, h_units=0.215, rot=rot,
                    mul=(1.12, 0.98, 0.92), add=(8, 4, 2))


def place_desk(scene, cam, layer=None):
    if layer is None:
        layer = build_desk_layer(cam)
    scene.paste(layer, (0, 0), layer)
    return layer


def place_player(scene, cam, wx=9.95):
    spr = asset("player/silhouette.png")
    h = 2.2
    # тёплый контровой ореол (свет лампы слева)
    a = spr.getchannel("A").resize((int(cam.L(h) * spr.width / spr.height),
                                    int(cam.L(h))), Image.LANCZOS)
    px = int(cam.X(wx) - a.width / 2)
    py = int(cam.Y(2.0) - a.height)
    m = Image.new("L", (WW, HH), 0)
    m.paste(a, (px, py))
    m = m.filter(ImageFilter.GaussianBlur(cam.L(0.05)))
    halo = Image.new("RGB", (WW, HH), hx("C9A45C"))
    g = ImageChops.multiply(halo, Image.merge("RGB", (m, m, m)))
    g = g.point(lambda v: int(v * 0.5))
    scene.paste(ImageChops.add(scene, g), (0, 0))
    # фигура (тёмная, с холодным отсветом)
    k = cam.L(h) / spr.height
    sil = spr.resize((int(spr.width * k), int(spr.height * k)), Image.LANCZOS)
    sil = tint_sprite(sil, mul=(0.30, 0.31, 0.38), add=(3, 3, 5), alpha=0.92)
    paste_rgba(scene, sil, cam.X(wx) - sil.width / 2, cam.Y(2.0) - sil.height)
    ellipse_shadow(scene, cam, wx, 2.0, 0.55, 0.10, opacity=0.85, blur_r=0.07)


# ================================================================ свет/атмосфера
def atmosphere(scene, cam):
    img = scene.copy()
    u = cam.L(1.0)

    # ключевой свет: левый трёхсвечник
    img = glow(img, cam.X(9.25), cam.Y(6.15), u * 4.0, AMBER, 0.30, power=2.2)
    img = glow(img, cam.X(9.25), cam.Y(6.15), u * 1.25, CANDLE, 0.34, power=2.6)
    img = glow(img, cam.X(9.25), cam.Y(6.12), u * 0.36, CANDLE, 0.60, power=2.0)
    # правый умирающий огарок
    img = glow(img, cam.X(17.95), cam.Y(6.15), u * 2.4, AMBER, 0.17, power=2.3)
    img = glow(img, cam.X(17.95), cam.Y(6.12), u * 0.58, CANDLE, 0.30, power=2.2)
    # свеча у места Кристиана (слева) — подсвечивает лицо
    img = glow(img, cam.X(12.34), cam.Y(3.52), u * 1.05, AMBER, 0.22, power=2.2)
    img = glow(img, cam.X(12.34), cam.Y(3.50), u * 0.30, CANDLE, 0.42, power=2.0)
    # свеча на стойке
    img = glow(img, cam.X(15.92), cam.Y(3.98), u * 1.45, AMBER, 0.30, power=2.2)
    img = glow(img, cam.X(15.92), cam.Y(3.96), u * 0.40, CANDLE, 0.48, power=2.0)
    # свеча-трофей на правой полке
    img = glow(img, cam.X(17.55), cam.Y(4.66), u * 1.00, AMBER, 0.20, power=2.2)
    img = glow(img, cam.X(17.55), cam.Y(4.64), u * 0.28, CANDLE, 0.34, power=2.0)
    # общий тёплый фокус на рамах/вывеске
    img = glow(img, cam.X(13.40), cam.Y(5.95), u * 3.1, AMBER, 0.14, power=2.4,
               aspect=1.5)
    # мягкий ореол за Кристианом (голова читается на светлом)
    img = glow(img, cam.X(13.50), cam.Y(4.62), u * 1.30, (255, 206, 150), 0.16,
               power=2.0, aspect=1.5)
    # латунь граммофона
    img = glow(img, cam.X(18.40), cam.Y(4.75), u * 0.55, BRASS, 0.20, power=2.0)
    # отсвет на столешнице и полу
    img = glow(img, cam.X(13.40), cam.Y(3.42), u * 2.6, AMBER, 0.15, power=2.4,
               aspect=2.4)
    img = glow(img, cam.X(13.40), cam.Y(2.0), u * 3.4, AMBER, 0.17, power=2.6,
               aspect=2.6)
    # вертикальные отражения на полу под источниками
    img = glow(img, cam.X(13.40), cam.Y(2.02), u * 1.9, AMBER, 0.09, power=2.2,
               aspect=0.85)
    img = glow(img, cam.X(15.62), cam.Y(2.05), u * 0.9, AMBER, 0.12, power=2.2,
               aspect=0.45)
    # отражения на полу: свеча на стойке, граммофон, гардероб
    img = glow(img, cam.X(15.92), cam.Y(2.0), u * 1.15, AMBER, 0.11, power=2.4,
               aspect=2.0)
    img = glow(img, cam.X(18.40), cam.Y(2.0), u * 0.95, (180, 140, 90), 0.07,
               power=2.4, aspect=2.0)
    img = glow(img, cam.X(8.45), cam.Y(2.0), u * 1.0, (150, 120, 92), 0.05,
               power=2.4, aspect=2.0)
    # свет из-под мезонина сверху
    img = glow(img, cam.X(13.40), cam.Y(8.25), u * 4.0, (220, 170, 120), 0.12,
               power=2.4, aspect=2.0)
    img = glow(img, cam.X(9.25), cam.Y(7.9), u * 2.0, (200, 150, 100), 0.06,
               power=2.2)
    img = glow(img, cam.X(15.10), cam.Y(7.9), u * 2.0, (200, 150, 100), 0.05,
               power=2.2)


    # холодная дымка в арках слева/справа
    cool = (74, 88, 116)
    img = glow(img, cam.X(4.4), cam.Y(6.4), u * 4.4, cool, 0.15, power=2.2)
    img = glow(img, cam.X(22.2), cam.Y(6.8), u * 4.2, cool, 0.13, power=2.2)

    # дымка у пола
    smoke = vgrad([(0.0, (0, 0, 0)), (0.80, (0, 0, 0)), (0.95, (16, 12, 14)),
                   (1.0, (8, 6, 8))])
    img = Image.blend(img, ImageChops.screen(img, blur(smoke, u * 0.6)), 0.5)

    arr = np.asarray(img, np.float32) / 255.0

    # bloom
    lum = arr[:, :, 0] * 0.35 + arr[:, :, 1] * 0.45 + arr[:, :, 2] * 0.2
    hi = np.clip((lum - 0.60) / 0.40, 0, 1)
    hi_img = Image.fromarray((hi * 255).astype(np.uint8), "L").filter(
        ImageFilter.GaussianBlur(u * 0.09))
    hi_arr = np.asarray(hi_img, np.float32)[:, :, None] / 255.0
    warm = np.array([1.0, 0.80, 0.55], np.float32)
    arr = 1.0 - (1.0 - arr) * (1.0 - hi_arr * warm[None, None, :] * 0.40)

    # пыль
    dust_layer = Image.new("RGBA", (WW, HH), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dust_layer)
    rng = random.Random(42)
    spots = [(cam.X(9.25), cam.Y(6.05), u * 2.6), (cam.X(15.92), cam.Y(3.8), u * 1.7),
             (cam.X(17.95), cam.Y(6.0), u * 1.8), (cam.X(13.4), cam.Y(5.7), u * 2.3),
             (cam.X(17.55), cam.Y(4.5), u * 1.2), (cam.X(10.3), cam.Y(5.2), u * 1.6)]
    for i in range(380):
        if rng.random() < 0.70:
            lx, ly, lr = spots[rng.randrange(len(spots))]
            ang = rng.uniform(0, math.tau)
            rad = abs(rng.gauss(0, 0.45)) * lr
            x = lx + math.cos(ang) * rad * rng.uniform(0.6, 1.7)
            y = ly + math.sin(ang) * rad * rng.uniform(0.8, 2.0) - u * 0.15
        else:
            x = rng.uniform(0, WW)
            y = rng.uniform(cam.Y(8.2), cam.Y(1.5))
        if not (0 <= x < WW and 0 <= y < HH):
            continue
        r = rng.choice([0.45, 0.6, 0.75, 0.9, 1.2, 1.7]) * SS
        a = rng.randint(20, 90)
        col = rng.choice([(255, 233, 190), (234, 212, 172), (202, 180, 146)])
        dd.ellipse((x - r, y - r, x + r, y + r), fill=col + (a,))
    for i in range(14):
        lx, ly, lr = spots[rng.randrange(len(spots))]
        x = lx + rng.gauss(0, lr * 0.55)
        y = ly + rng.gauss(0, lr * 0.65)
        r = rng.uniform(1.8, 4.2) * SS
        dd.ellipse((x - r, y - r, x + r, y + r),
                   fill=(255, 230, 182, rng.randint(12, 30)))
    dust_layer = dust_layer.filter(ImageFilter.GaussianBlur(0.8))
    darr = np.asarray(dust_layer, np.float32) / 255.0
    arr = arr + darr[:, :, :3] * darr[:, :, 3:4]

    # виньетка
    xx = np.arange(WW, dtype=np.float32)[None, :]
    yy = np.arange(HH, dtype=np.float32)[:, None]
    d = np.sqrt(((xx - cam.X(13.4)) / (WW * 0.70)) ** 2 +
                ((yy - cam.Y(5.2)) / (HH * 0.80)) ** 2)
    vig = np.clip(1.0 - 0.52 * np.clip((d - 0.54) / 0.74, 0, 1) ** 1.30, 0.32, 1.0)
    arr = arr * vig[:, :, None]

    # верх/низ
    ys = np.arange(HH, dtype=np.float32)[:, None] / HH
    top_dark = 1.0 - 0.36 * np.clip((0.14 - ys) / 0.14, 0, 1) ** 1.4
    bot_dark = 1.0 - 0.46 * np.clip((ys - 0.82) / 0.18, 0, 1) ** 1.5
    arr = arr * (top_dark * bot_dark)[:, :, None]

    # цветокоррекция
    lum = (arr[:, :, 0] * 0.299 + arr[:, :, 1] * 0.587 + arr[:, :, 2] * 0.114)[:, :, None]
    warm_t = np.array([1.045, 1.0, 0.935], np.float32)
    cool_t = np.array([0.93, 0.98, 1.065], np.float32)
    arr = np.clip(arr * (warm_t * lum + cool_t * (1.0 - lum)), 0, 1)
    arr = arr ** np.array([0.95, 0.94, 0.97], np.float32)
    arr = arr * arr * (3.0 - 2.0 * arr) * 0.28 + arr * 0.72
    g = (arr * np.array([0.299, 0.587, 0.114], np.float32)).sum(axis=2, keepdims=True)
    arr = g + (arr - g) * 0.91
    arr = 0.026 + arr * (0.962 - 0.026)
    arr = np.clip(arr, 0, 1)

    # зерно/лён
    rng = np.random.default_rng(7)
    grain = rng.normal(0, 1, (HH, WW)).astype(np.float32)
    gi = Image.fromarray(((grain * 40 + 128).clip(0, 255)).astype(np.uint8), "L")
    gi = gi.filter(ImageFilter.GaussianBlur(0.55))
    garr = np.asarray(gi, np.float32) / 255.0 - 0.5
    arr = arr + garr[:, :, None] * (0.033 * (1.15 - lum))
    linen = (np.sin(np.arange(HH, dtype=np.float32)[:, None] * 0.85) * 0.0040 +
             np.sin(np.arange(WW, dtype=np.float32)[None, :] * 0.52) * 0.0032)
    arr = np.clip(arr + linen[:, :, None], 0, 1)

    return Image.fromarray((arr * 255).astype(np.uint8), "RGB")


# ================================================================ подписи
def draw_caption(img, line1, line2):
    d = ImageDraw.Draw(img, "RGBA")
    scrim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ds = ImageDraw.Draw(scrim)
    for i in range(12):
        a = int(64 * (1 - i / 12.0))
        ds.rectangle((0, H - 160 + i * 13, 980, H - 147 + i * 13), fill=(6, 5, 7, a))
    scrim = scrim.filter(ImageFilter.GaussianBlur(16))
    img.paste(scrim, (0, 0), scrim)
    d = ImageDraw.Draw(img, "RGBA")

    x = 58
    y1 = H - 96
    y2 = H - 68
    d.rectangle((x - 20, y1 - 11, x - 18, y2 + 7), fill=(176, 138, 62, 215))
    f1 = font(F_SEGOE, 15)
    f2 = font(F_SEGOE_L, 13.5)
    text_tracked(d, (x, y1), line1, f1, (232, 217, 189, 238), 2.8, "lm")
    text_tracked(d, (x, y2), line2, f2, (199, 180, 150, 216), 0.4, "lm")
    f3 = font(F_SEGOE_L, 10.5)
    text_tracked(d, (W - 58, H - 34),
                 "PUPPETEERS OF THE ABYSS  ·  RECEPTION / FOYER  ·  STAGING MOCKUP  ·  "
                 "1600×900  ·  НЕ ФИНАЛЬНЫЙ АРТ",
                 f3, (186, 170, 144, 138), 2.2, "rm")
    d.polygon([(W - 42, H - 38), (W - 35, H - 33), (W - 42, H - 28), (W - 49, H - 33)],
              outline=(176, 138, 62, 150))


def save(img, name):
    p = os.path.join(OUT, name)
    img.save(p)
    print("saved", p, img.size)
    return p


# ================================================================ рендеры
CAM_AB = dict(U=100.0, floor=736.0, cx=13.4)
CAM_C = dict(U=152.0, floor=742.0, cx=13.30)


def render_AB(variant):
    cam = Cam(**CAM_AB)
    scene = build_world(cam)
    desk = build_desk_layer(cam)
    if variant == "A":
        place_desk(scene, cam, desk)
        place_christian(scene, cam, clip_below=3.30)
    else:
        place_christian(scene, cam)
        place_desk(scene, cam, desk)
    fin = atmosphere(scene, cam).resize((W, H), Image.LANCZOS)
    if variant == "A":
        draw_caption(fin,
                     "MOCKUP A  ·  ЕДИНЫЙ ФОН (1 ИЗОБРАЖЕНИЕ)  ·  стойка врисована",
                     "Читается сразу и проще в интеграции; но низ Кристиана придётся "
                     "маскировать под стойкой — окклюзии, глубины и переднего слоя нет.")
    else:
        draw_caption(fin,
                     "MOCKUP B  ·  ФОН + ПЕРЕДНЯЯ СТОЙКА (2 СЛОЯ)  ·  РЕКОМЕНДУЕТСЯ",
                     "Правильная окклюзия NPC и глубина; текущий спрайт Кристиана сохранён. "
                     "Риск — совместить свет/масштаб двух слоёв и кейинг альфы.")
    return fin, scene, desk


def render_C():
    cam = Cam(**CAM_C)
    scene = build_world(cam)
    place_christian(scene, cam)
    desk = build_desk_layer(cam)
    place_desk(scene, cam, desk)
    fin = atmosphere(scene, cam).resize((W, H), Image.LANCZOS)
    draw_caption(fin,
                 "MOCKUP C  ·  КРУПНЫЙ ПЛАН УГОЛКА  ·  меню / промо (без игрока)",
                 "Максимум деталей и настроения для меню Кристиана и презентации; "
                 "как игровой задник не работает — другой кадр и без HUD.")
    return fin


# ================================================================ contact sheet
def build_contact_sheet(paths):
    cw, chh = 800, 450
    pad = 34
    top = 128
    label_h = 64
    cols, rows = 2, 2
    Wc = pad * 3 + cw * cols
    Hc = top + pad + (chh + label_h) * rows + 62
    sheet = Image.new("RGB", (Wc, Hc), (16, 13, 16))
    d = ImageDraw.Draw(sheet)
    d.rectangle((0, 0, Wc - 1, Hc - 1), outline=(46, 36, 30))
    d.rectangle((7, 7, Wc - 8, Hc - 8), outline=(28, 22, 20))
    f_title = font(F_CONSTAN_B, 33)
    f_sub = font(F_SEGOE_L, 15)
    text_tracked(d, (pad, 44),
                 "PUPPETEERS OF THE ABYSS · РЕСЕПШН КРИСТИАНА · МОКАПЫ КОМПОЗИЦИИ",
                 f_title, (226, 208, 176), 1.2, "lm")
    text_tracked(d, (pad, 78),
                 "staging-мокапы для выбора композиции before Nano Banana 2  ·  1600×900  ·  "
                 "не финальный арт  ·  основа — реальные ассеты игры (posters/*, trophies/*, "
                 "npc/christian_sitting, env/*)",
                 f_sub, (176, 160, 136), 0.4, "lm")
    d.line((pad, 100, Wc - pad, 100), fill=(70, 54, 40))

    cells = [
        ("A", "ВАРИАНТ A · ЕДИНЫЙ ФОН", "1 изображение · стойка врисована · NPC нужна маска",
         paths["A"], False),
        ("B", "ВАРИАНТ B · ФОН + ПЕРЕДНЯЯ СТОЙКА",
         "2 слоя · правильная окклюзия · РЕКОМЕНДУЕТСЯ", paths["B"], True),
        ("C", "ВАРИАНТ C · КРУПНЫЙ ПЛАН УГОЛКА",
         "1 изображение · меню/промо · без игрока", paths["C"], False),
        ("REF", "СЕЙЧАС В ИГРЕ · reference_ingame",
         "что заменяем: плоские «афиши»-прямоугольники, маски-смайлы, стойка-тумбочка",
         paths["REF"], False),
    ]
    f_cell = font(F_GEORGIA_B, 19)
    f_cellsub = font(F_SEGOE_L, 13.5)
    f_badge = font(F_SEGOE, 12)
    for i, (key, title, sub, path, rec) in enumerate(cells):
        col = i % cols
        row = i // cols
        x = pad + col * (cw + pad)
        y = top + pad + row * (chh + label_h)
        d.rectangle((x - 1, y - 1, x + cw + 1, y + chh + 1), outline=(52, 40, 32))
        im = Image.open(path).convert("RGB")
        if key == "REF":
            im2 = im.copy()
            im2.thumbnail((cw, chh), Image.LANCZOS)
            bgc = Image.new("RGB", (cw, chh), (10, 8, 11))
            bgc.paste(im2, ((cw - im2.width) // 2, (chh - im2.height) // 2))
            im = bgc
        else:
            im = im.resize((cw, chh), Image.LANCZOS)
        sheet.paste(im, (x, y))
        ty = y + chh + 18
        text_tracked(d, (x, ty), title, f_cell, (214, 196, 164), 1.0, "lm")
        text_tracked(d, (x, ty + 24), sub, f_cellsub, (166, 150, 128), 0.3, "lm")
        if rec:
            bx0, by0 = x + cw - 182, y + 14
            d.rounded_rectangle((bx0, by0, bx0 + 168, by0 + 30), radius=15,
                                fill=(24, 20, 14), outline=(176, 138, 62))
            text_tracked(d, (bx0 + 84, by0 + 15), "РЕКОМЕНДУЕТСЯ", f_badge,
                         (232, 205, 146), 1.4, "mm")
    f_foot = font(F_SEGOE_L, 13)
    text_tracked(d, (pad, Hc - 34),
                 "Вывод: A — быстрый fallback (нужна маска/новый seated-спрайт); "
                 "B — основной путь, сохраняет текущего NPC и даёт глубину; "
                 "C — бонус для меню/промо.  Рекомендация: B.",
                 f_foot, (196, 176, 148), 0.4, "lm")
    text_tracked(d, (Wc - pad, Hc - 34), "Puppeteers of the Abyss · staging · mockups",
                 f_foot, (128, 116, 100), 0.6, "rm")
    p = os.path.join(OUT, "contact_sheet.png")
    sheet.save(p)
    print("saved", p, sheet.size)
    return p


# ================================================================ main
def main():
    print("render A ...")
    A, scene_a, desk_a = render_AB("A")
    save(A, "mockup_A.png")
    print("render B ...")
    B, scene_b, desk_b = render_AB("B")
    save(B, "mockup_B.png")
    print("render C ...")
    C = render_C()
    save(C, "mockup_C.png")

    cam = Cam(**CAM_AB)
    back = atmosphere(build_world(cam), cam).resize((W, H), Image.LANCZOS)
    back.save(os.path.join(OUT, "mockup_B_back_layer.png"))
    print("saved back layer")

    desk_layer = build_desk_layer(cam).resize((W, H), Image.LANCZOS)
    prev = Image.new("RGB", (W, H), (20, 17, 20))
    dd = ImageDraw.Draw(prev)
    sq = 40
    for yy in range(0, H, sq):
        for xx in range(0, W, sq):
            if (xx // sq + yy // sq) % 2 == 0:
                dd.rectangle((xx, yy, xx + sq - 1, yy + sq - 1), fill=(30, 26, 30))
    prev.paste(desk_layer, (0, 0), desk_layer)
    prev.save(os.path.join(OUT, "mockup_B_desk_layer.png"))
    print("saved desk layer")

    build_contact_sheet({
        "A": os.path.join(OUT, "mockup_A.png"),
        "B": os.path.join(OUT, "mockup_B.png"),
        "C": os.path.join(OUT, "mockup_C.png"),
        "REF": os.path.join(STAGE, "reference_ingame.png"),
    })
    print("done")


if __name__ == "__main__":
    main()

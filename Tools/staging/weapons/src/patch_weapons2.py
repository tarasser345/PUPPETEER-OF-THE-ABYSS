# -*- coding: utf-8 -*-
"""Временный патч №2 gen_weapons.py (колокол, клинок v2, блики булавы). Удаляется после прогона."""
p = r'Tools\staging\weapons\gen_weapons.py'
s = open(p, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (old[:70], s.count(old))
    s = s.replace(old, new)


# --- F. колокол Кристиана: выпуклый профиль, язык и читаемые ключи ---
rep("""    cup = p.mask_ribbon([(32, 118), (32, 104), (32, 88), (32, 70), (32, 52), (32, 40)],
                        [13.0, 22.0, 29.0, 35.0, 40.0, 43.0])""",
    """    cup = p.mask_ribbon([(32, 118), (32, 104), (32, 88), (32, 70), (32, 52), (32, 40)],
                        [14.5, 24.0, 31.0, 37.0, 41.0, 43.0])""")
rep("""    # подвеска языка
    p.line([(21.0, 36.0), (26.0, 43.0), (31.0, 45.0)], mix(GOLD, INK, 0.5), 0.45, alpha=180)
    clapper = p.mask_ellipse(32.0, 46.0, 3.2, 3.0)
    p.paint(clapper, mix(GOLD, INK, 0.20))
    p.hshade(clapper, BRASS)
    p.ellipse(31.0, 44.8, 1.0, 0.8, mix(CANDLE, AMBER, 0.4), alpha=210)""",
    """    # язык колокола
    p.line([(22.0, 37.6), (27.0, 41.0), (30.2, 41.8)], mix(GOLD, INK, 0.5),
           0.5, alpha=185)
    clapper = p.mask_ellipse(32.0, 42.0, 3.9, 3.4)
    p.paint(clapper, mix(GOLD, INK, 0.18))
    p.hshade(clapper, BRASS)
    p.ellipse(30.8, 40.8, 1.2, 0.9, mix(CANDLE, AMBER, 0.4), alpha=215)
    p.line([(32.0, 38.8), (32.0, 40.0)], mix(GOLD, INK, 0.6), 0.4, alpha=200)""")
rep("""    # --- связка ключей на цепочке (визитная карточка швейцара) ---
    chain = [(50.0, 43.0), (54.0, 50.0), (55.0, 58.0), (51.5, 66.0),
             (47.0, 73.0), (43.0, 79.0)]
    for i, (x, y) in enumerate(chain):
        ring = p.mask_ring(x, y, 2.6 if i % 2 == 0 else 1.6,
                           3.2 if i % 2 == 0 else 2.2, 0.9)
        p.paint(ring, mix(GOLD, INK, 0.35))
        p.hshade(ring, BRASS_DARK)
    for kx, ky, rot in ((52.0, 87.0, 0.25), (44.0, 95.0, -0.35)):
        # бородка ключа
        key_bit = p.mask_poly([(kx + 1.0, ky), (kx + 5.2, ky + 1.0),
                               (kx + 5.2, ky + 3.6), (kx + 8.0, ky + 4.4),
                               (kx + 6.6, ky + 6.0), (kx + 1.0, ky + 5.4)])
        p.paint(key_bit, mix(GOLD, INK, 0.26))
        p.hshade(key_bit, BRASS)
        # кольцо-ушкo
        bow = p.mask_ring(kx + 0.6, ky - 1.6, 3.0, 3.4, 1.4)
        p.paint(bow, mix(GOLD, INK, 0.28))
        p.hshade(bow, BRASS)
        p.inner_rim(bow, mix(CANDLE, AMBER, 0.3), 80, 0.4)
        p.line([(kx + 1.8, ky + 1.2), (kx + 1.8, ky + 4.4)],
               mix(AMBER, GOLD, 0.3), 0.35, alpha=180)""",
    """    # --- связка ключей на цепочке (визитная карточка швейцара) ---
    chain = [(51.0, 43.5), (54.4, 47.6), (57.0, 52.4), (58.6, 57.4), (58.4, 61.6)]
    for i, (x, y) in enumerate(chain):
        ring = p.mask_ring(x, y, 2.3 if i % 2 == 0 else 1.4,
                           2.9 if i % 2 == 0 else 2.0, 0.8)
        p.paint(ring, mix(GOLD, INK, 0.38))
        p.hshade(ring, BRASS_DARK)
    for kx, ky in ((57.6, 64.4), (56.4, 78.6)):
        # кольцо-ушко ключа
        bow = p.mask_ring(kx, ky, 3.2, 3.8, 1.5)
        p.paint(bow, mix(GOLD, INK, 0.28))
        p.hshade(bow, BRASS)
        p.inner_rim(bow, mix(CANDLE, AMBER, 0.3), 90, 0.4)
        # стержень
        p.line([(kx, ky + 3.4), (kx, ky + 12.6)], mix(GOLD, INK, 0.32), 1.5, alpha=245)
        p.line([(kx + 0.5, ky + 4.0), (kx + 0.5, ky + 11.8)],
               mix(AMBER, GOLD, 0.3), 0.35, alpha=190)
        # бородка с зубом
        p.poly([(kx + 0.8, ky + 9.6), (kx + 5.4, ky + 10.2), (kx + 5.4, ky + 12.2),
                (kx + 7.4, ky + 12.8), (kx + 7.4, ky + 14.6), (kx + 0.8, ky + 14.2)],
               mix(GOLD, INK, 0.28))
        p.line([(kx + 1.0, ky + 10.6), (kx + 5.2, ky + 11.1)], mix(AMBER, CANDLE, 0.3),
               0.3, alpha=190)""")

# --- G. клинок героя v2: узкое лезвие как в базовом blade + тонкая гарда ---
start = s.index("    steel = mix(SLATE, TEAL, 0.42)")
end = s.index("    return p.finish(contour=2, rim_strength=170")
new_blade = '''    steel = mix(SLATE, TEAL, 0.42)
    # --- клинок: узкое ножничное лезвие, остриё вверху, тупое ребро слева ---
    blade_pts = [(28.4, 178.0), (27.6, 156.0), (28.4, 134.0), (27.6, 112.0),
                 (28.2, 92.0), (29.6, 72.0), (31.2, 52.0), (32.8, 34.0),
                 (34.0, 20.0), (35.4, 10.0), (36.8, 5.0),
                 (38.4, 14.0), (39.6, 30.0), (40.8, 50.0), (41.8, 72.0),
                 (42.4, 94.0), (41.8, 116.0), (42.6, 138.0), (42.2, 158.0),
                 (43.0, 174.0), (41.2, 181.0)]
    blade = p.mask_poly(blade_pts)
    blade = p.bite(blade, SEED + 252, count=7, radius=(0.4, 1.2),
                   where=lambda x, y: 10 < y < 175)
    p.paint(blade, mix(SLATE, TEAL, 0.40))
    p.hshade(blade, [
        (0.00, mix(INK, SLATE, 0.60)),
        (0.20, mix(SLATE, INK, 0.62)),
        (0.46, mix(SLATE, TEAL, 0.30)),
        (0.68, mix(SLATE, BONE, 0.36)),
        (0.84, mix(BONE, AMBER, 0.30)),
        (1.00, mix(SLATE, INK, 0.66)),
    ])
    # тёмная кромка-спина слева
    spine = p.mask_ribbon([(27.6, 180), (27.0, 152), (27.8, 122), (28.2, 96),
                           (29.8, 72), (31.4, 50), (33.0, 28)],
                          [3.6, 3.2, 2.9, 2.6, 2.4, 2.0, 1.4])
    p.paint(L.ImageChops.multiply(spine, blade), mix(INK, SLATE, 0.22), 140)
    # яркая режущая кромка справа
    edge = p.mask_ribbon([(39.6, 178), (40.9, 152), (41.4, 126), (41.8, 100),
                          (41.5, 74), (40.5, 52), (39.2, 32), (38.0, 16)],
                         [2.8, 2.6, 2.5, 2.4, 2.3, 2.0, 1.7, 1.2])
    p.paint(L.ImageChops.multiply(edge, blade), mix(AMBER, BONE, 0.30), 215)
    p.line([(40.2, 174), (41.4, 152), (41.8, 126), (42.2, 100), (41.9, 74),
            (40.9, 52), (39.6, 32), (38.2, 16)],
           mix(CANDLE, PORCELAIN, 0.35), 0.7, alpha=235)
    # центральное ребро
    ridge = [(30.8, 172), (31.5, 140), (32.0, 108), (33.0, 76), (34.4, 46), (35.6, 20)]
    p.line(ridge, mix(BONE, AMBER, 0.35), 0.45, alpha=145)
    p.line([(x + 0.6, y) for x, y in ridge], mix(CANDLE, PORCELAIN, 0.35), 0.28, alpha=80)
    # зазубрины на кромке и трещина
    p.poly([(29.6, 118.0), (33.0, 114.4), (30.4, 110.8), (28.4, 113.2)],
           mix(INK, SLATE, 0.25))
    p.line([(29.6, 118.0), (33.0, 114.4), (30.4, 110.8)],
           mix(BONE, AMBER, 0.3), 0.35, alpha=125)
    p.line([(31.2, 96), (35.0, 100.6), (32.8, 106.0), (37.4, 110.8), (35.0, 114.4)],
           mix(INK, SLATE, 0.2), 0.55, alpha=180)
    p.line([(31.9, 97.0), (34.8, 100.8), (33.0, 105.4)],
           mix(PORCELAIN, CANDLE, 0.4), 0.28, alpha=95)
    for y in (66.0, 104.0, 142.0):
        p.poly([(42.4, y), (40.2, y + 2.2), (42.0, y + 4.0)], mix(INK, TEAL, 0.2))

    # --- тонкая гарда-ножницы + сломанная правая ветвь ---
    guard = p.mask_poly([(13.4, 182.2), (21.0, 179.4), (30.0, 181.0), (34.6, 179.8),
                         (44.0, 180.8), (51.0, 183.4), (49.4, 188.6), (40.0, 186.0),
                         (34.6, 187.8), (28.0, 186.2), (19.0, 189.2), (14.8, 187.4)])
    p.paint(guard, mix(SLATE, INK, 0.45))
    p.hshade(guard, IRON)
    p.inner_rim(guard, mix(SLATE, BONE, 0.35), 110, 0.55)
    p.line([(14.4, 183.0), (21.2, 180.4), (31.0, 182.0), (44.8, 181.4), (50.2, 184.0)],
           mix(SLATE, BONE, 0.3), 0.45, alpha=150)
    # сломанный кончик правой ветви
    p.poly([(51.0, 183.4), (54.8, 181.2), (54.0, 186.4), (50.2, 188.4)],
           mix(SLATE, INK, 0.35))
    p.line([(51.2, 183.8), (54.0, 181.8)], mix(BONE, SLATE, 0.3), 0.32, alpha=140)
    # винт ножниц с прорезью
    screw = p.mask_ellipse(34.4, 185.2, 4.3, 3.8)
    p.paint(screw, mix(GOLD, INK, 0.26))
    p.hshade(screw, BRASS)
    p.inner_rim(screw, mix(CANDLE, AMBER, 0.3), 110, 0.45)
    p.line([(31.8, 184.4), (37.0, 186.0)], mix(INK, GOLD, 0.3), 0.45, alpha=200)
    # кольцо-петля ножниц слева
    loop = p.mask_ring(20.2, 207.0, 7.8, 11.8, 3.4)
    loop = p.bite(loop, SEED + 253, count=3, radius=(0.4, 1.0))
    p.paint(loop, mix(SLATE, INK, 0.40))
    p.hshade(loop, IRON)
    p.inner_rim(loop, mix(SLATE, BONE, 0.35), 120, 0.5)
    p.line([(14.2, 200.0), (17.4, 194.6)], mix(BONE, SLATE, 0.3), 0.32, alpha=120)
    # перемычка петли к рукояти
    strap = p.mask_ribbon([(24.6, 194.0), (24.2, 202.0), (25.6, 212.0)],
                          [3.8, 3.2, 2.8])
    p.paint(strap, mix(SLATE, INK, 0.38))
    p.hshade(strap, IRON)

    # --- рукоять: тёмная кожа, латунная пятка у пивота ---
    grip = round_rect_mask(p, 27.0, 194.0, 37.0, 246.0, 2.4)
    p.paint(grip, mix(LEATHER_BLACK[2][1], INK, 0.12))
    p.hshade(grip, LEATHER_BLACK)
    add_wrap(p, 27.7, 197, 36.3, 243, n=6, color=mix(WINE, INK, 0.42),
             hi=mix(GOLD, AMBER, 0.28))
    p.inner_rim(grip, mix(AMBER, GOLD, 0.35), 80, 0.5)
    pom = round_rect_mask(p, 27.6, 242.0, 36.6, 256.0, 2.4)
    p.paint(pom, mix(GOLD, INK, 0.26))
    p.hshade(pom, BRASS)
    p.inner_rim(pom, mix(CANDLE, AMBER, 0.3), 110, 0.55)
    add_rivet(p, 32.0, 249.0, 1.0)
    # тёмное винное пятно-потёртость на коже у гарды
    p.radial(grip, 31.0, 203.0, 4.2, 6.0, mix(WINE, INK, 0.40), 80, 1.8)

    # --- потёртости металла ---
    p.scratches_in(blade, SEED + 254, 30, color=mix(BONE, CANDLE, 0.3),
                   alpha=(16, 52), length=(3, 15), width=(0.3, 0.55))
    for y in (52.0, 88.0, 126.0, 158.0):
        p.line([(41.4, y), (40.5, y + 5.0)], mix(CANDLE, PORCELAIN, 0.3), 0.35, alpha=150)
    p.edge_specks(blade, SEED + 255, 16, INK, (35, 110), (0.4, 1.2))
    p.speckle(blade, SEED + 256, 22, mix(INK, TEAL, 0.35), alpha=(14, 42),
              radius=(0.4, 1.0))
    p.scratches_in(guard, SEED + 257, 8, color=mix(BONE, SLATE, 0.3),
                   alpha=(14, 40), length=(2, 6), width=(0.3, 0.45))

'''
s = s[:start] + new_blade + s[end:]

# --- H. булава: светлая кромка на правых шипах (свет справа) ---
rep("""    p.inner_rim(head_all, mix(SLATE, BONE, 0.38), 110, 0.8)
    # грани и рёбра""",
    """    p.inner_rim(head_all, mix(SLATE, BONE, 0.38), 110, 0.8)
    # светлая кромка на правых шипах (свет справа)
    p.line([(45.6, 140.0), (54.4, 133.6), (58.8, 128.0)],
           mix(SLATE, BONE, 0.45), 0.55, alpha=175)
    p.line([(43.2, 116.0), (51.0, 101.0), (54.8, 91.0)],
           mix(SLATE, BONE, 0.40), 0.5, alpha=160)
    p.line([(43.2, 160.0), (51.0, 172.0), (54.2, 181.0)],
           mix(SLATE, BONE, 0.40), 0.5, alpha=160)
    p.line([(33.6, 108.0), (34.0, 66.0)], mix(SLATE, BONE, 0.32), 0.5, alpha=145)
    p.line([(20.4, 132.0), (10.0, 128.6), (5.6, 126.0)],
           mix(INK, SLATE, 0.25), 0.6, alpha=150)
    # грани и рёбра""")

open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('patched F-H ok')

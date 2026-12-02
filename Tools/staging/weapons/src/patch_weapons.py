# -*- coding: utf-8 -*-
"""Временный патч gen_weapons.py (правки силуэтов после арт-ревью). Удаляется после прогона."""
p = r'Tools\staging\weapons\gen_weapons.py'
s = open(p, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (old[:60], s.count(old))
    s = s.replace(old, new)


# --- A. clown_popper / boss_bonnie_popper: убрать светлые линии за силуэтом ---
rep("""        p.paint(L.ImageChops.multiply(band, cone), mix(wine, INK, 0.10), 220)
        p.line([(6, y0 + 0.6), (58, y0 + 0.6)], mix(CANDLE, PORCELAIN, 0.3), 0.4,
               alpha=120, caps=False)""",
    """        p.paint(L.ImageChops.multiply(band, cone), mix(wine, INK, 0.10), 220)""")
rep("""        p.paint(L.ImageChops.multiply(band, cone), mix(wine, INK, 0.08), 225)
        p.line([(4, y0 + 0.6), (92, y0 + 0.6)], mix(PORCELAIN, CANDLE, 0.35), 0.5,
               alpha=130, caps=False)""",
    """        p.paint(L.ImageChops.multiply(band, cone), mix(wine, INK, 0.08), 225)""")

# --- B. juggler_pin: убрать странные концентрические кольца на луковице ---
rep("""    # винтовые полосы на луковице и теле
    for t, a in ((0.30, 175), (0.52, 175), (0.74, 175)):
        ring = p.mask_ring(32, 54, 17.2 * t + 0.8, 29.0 * t + 0.8, 1.0)
        p.paint(ring, mix(wine, INK, 0.15), 90)
""", "")

# --- C. судья: тёмное дерево головы (меньше бордо) + ленты-хвосты ---
rep("""    p.paint(head, mix(WINE, INK, 0.52))
    p.hshade(head, [
        (0.00, mix(WINE, INK, 0.78)),
        (0.26, mix(WINE, INK, 0.38)),
        (0.55, mix(WINE, EMBER, 0.20)),
        (0.76, mix(AMBER, WINE, 0.30)),
        (0.90, mix(GOLD, AMBER, 0.25)),
        (1.00, mix(WINE, INK, 0.70)),
    ])""",
    """    p.paint(head, mix(WINE, INK, 0.62))
    p.hshade(head, [
        (0.00, mix(INK, WINE, 0.55)),
        (0.26, mix(WINE, INK, 0.56)),
        (0.55, mix(WINE, INK, 0.20)),
        (0.76, mix(AMBER, WINE, 0.26)),
        (0.90, mix(GOLD, AMBER, 0.20)),
        (1.00, mix(INK, WINE, 0.52)),
    ])""")
rep("""    p.paint(handle, mix(WINE, INK, 0.46))
    p.hshade(handle, [
        (0.00, mix(WINE, INK, 0.80)),
        (0.28, mix(WINE, INK, 0.40)),
        (0.58, mix(WINE, EMBER, 0.20)),
        (0.80, mix(AMBER, WINE, 0.28)),
        (1.00, mix(WINE, INK, 0.70)),
    ])""",
    """    p.paint(handle, mix(WINE, INK, 0.56))
    p.hshade(handle, [
        (0.00, mix(INK, WINE, 0.58)),
        (0.28, mix(WINE, INK, 0.52)),
        (0.58, mix(WINE, INK, 0.20)),
        (0.80, mix(AMBER, WINE, 0.24)),
        (1.00, mix(INK, WINE, 0.52)),
    ])""")
rep("""    # винная лента правосудия на рукояти
    knot = p.mask_ellipse(48.0, 96.0, 5.6, 3.6)
    p.paint(knot, mix(WINE, INK, 0.22))
    p.hshade(knot, [(0.0, mix(WINE, INK, 0.55)), (0.6, mix(EMBER, WINE, 0.2)),
                    (1.0, mix(WINE, INK, 0.55))])
    for ctrl, widths in (([(51, 98), (58, 106), (60, 118), (57, 126)], [4.6, 4.0, 3.0, 1.4]),
                         ([(50, 98), (54, 110), (52, 122), (48, 128)], [4.2, 3.4, 2.6, 1.2])):
        rib = p.mask_ribbon(ctrl, widths)
        p.paint(rib, mix(WINE, INK, 0.16))
        p.hshade(rib, [(0.0, mix(WINE, INK, 0.50)), (0.55, mix(EMBER, WINE, 0.22)),
                       (1.0, mix(WINE, INK, 0.55))])
        p.line(ctrl, mix(EMBER, WINE, 0.25), 0.35, alpha=160)""",
    """    # винная лента правосудия на рукояти
    knot = p.mask_ellipse(48.0, 94.6, 5.2, 3.4)
    p.paint(knot, mix(WINE, INK, 0.22))
    p.hshade(knot, [(0.0, mix(WINE, INK, 0.55)), (0.6, mix(EMBER, WINE, 0.2)),
                    (1.0, mix(WINE, INK, 0.55))])
    cloth_tails(p, [
        ([(47.0, 97.0), (43.6, 106.0), (41.2, 116.0), (39.2, 123.0)],
         [4.0, 3.2, 2.2, 0.8]),
        ([(46.4, 97.4), (44.4, 107.0), (45.2, 117.0)], [3.2, 2.4, 0.7]),
    ], mix(WINE, INK, 0.16), seed=SEED + 219)""")

# --- D. Рихтер: ленты вместо «крючков» ---
rep("""    # винный бант Рихтера
    for ctrl, widths in (([(19.0, 219.0), (24.0, 226.0), (26.5, 236.0), (25.0, 244.0)],
                          [3.6, 3.2, 2.4, 1.0]),
                         ([(20.0, 220.0), (22.0, 230.0), (20.0, 238.0)], [3.0, 2.4, 0.9])):
        rib = p.mask_ribbon(ctrl, widths)
        p.paint(rib, mix(WINE, INK, 0.18))
        p.hshade(rib, [(0.0, mix(WINE, INK, 0.5)), (0.55, mix(EMBER, WINE, 0.2)),
                       (1.0, mix(WINE, INK, 0.55))])
        p.line(ctrl, mix(EMBER, WINE, 0.25), 0.3, alpha=160)""",
    """    # винный бант Рихтера
    knot = p.mask_ellipse(13.2, 220.4, 3.2, 2.5)
    p.paint(knot, mix(WINE, INK, 0.22))
    p.hshade(knot, [(0.0, mix(WINE, INK, 0.55)), (0.6, mix(EMBER, WINE, 0.2)),
                    (1.0, mix(WINE, INK, 0.55))])
    cloth_tails(p, [
        ([(12.4, 222.2), (10.2, 230.0), (8.8, 238.0), (8.2, 244.0)],
         [3.2, 2.6, 1.6, 0.5]),
        ([(13.4, 222.4), (14.2, 231.0), (13.2, 238.0)], [2.6, 2.0, 0.6]),
    ], mix(WINE, INK, 0.16), seed=SEED + 236)""")

# --- E. здоровяк: перекрыть диски, убрать центральное кольцо из-под дисков ---
start = s.index("    # --- диски: два блина")
end = s.index("    return p.finish(contour=2, rim_strength=155")
new_block = '''    # --- диски: два блина на одном грифе (верхний перекрывает нижний) ---
    disc(p, 64, 152, 45.0, 38.0, mix(SLATE, INK, 0.18), SEED + 174,
         rim=GOLD, hub=True, bolts=0)
    disc(p, 64, 86, 47.0, 40.0, mix(SLATE, INK, 0.10), SEED + 175,
         rim=GOLD, hub=False, bolts=0)
    # концентрические накладки-рёбра
    for t in (0.86, 0.62):
        for cy, rx, ry in ((152, 45.0, 38.0), (86, 47.0, 40.0)):
            ring = p.mask_ring(64, cy, rx * t, ry * t, 0.9)
            p.paint(ring, mix(INK, SLATE, 0.35), 90)
    # звезда силача на верхнем диске
    star = p.mask_poly(star_poly(64, 86, 12.5, 5.2, 5))
    p.paint(star, mix(GOLD, INK, 0.25))
    p.inner_rim(star, mix(CANDLE, AMBER, 0.35), 110, 0.45)
    p.ellipse(64, 86, 2.4, 2.4, mix(GOLD, INK, 0.30))
    # заклёпки-болты на дисках
    for a in (0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5):
        ang = math.pi * a
        add_rivet(p, 64 + math.cos(ang) * 45 * 0.80, 152 + math.sin(ang) * 38 * 0.80, 1.25)
        add_rivet(p, 64 + math.cos(ang) * 47 * 0.80, 86 + math.sin(ang) * 40 * 0.80, 1.25)
    # верхняя торцевая втулка и навершие
    cap = round_rect_mask(p, 54.0, 26.0, 74.0, 37.0, 2.2)
    p.paint(cap, mix(GOLD, INK, 0.25))
    p.hshade(cap, BRASS)
    p.inner_rim(cap, mix(CANDLE, AMBER, 0.3), 120, 0.55)
    finial = p.mask_ellipse(64, 22.0, 6.0, 4.4)
    p.paint(finial, mix(GOLD, INK, 0.22))
    p.hshade(finial, BRASS)
    p.ellipse(62.2, 20.6, 1.8, 1.2, mix(CANDLE, AMBER, 0.4), alpha=215)
    # кольцо-фиксатор под верхним диском
    add_collar(p, 55.0, 36.0, 73.0, 42.0, BRASS_DARK, 1.4)
    add_collar(p, 55.0, 190.0, 73.0, 198.0, BRASS_DARK, 1.6)
    # царапины/потёртости металла
    for cy, rx, ry in ((152, 45.0, 38.0), (86, 47.0, 40.0)):
        disc_mask = p.mask_ellipse(64, cy, rx, ry)
        p.scratches_in(disc_mask, SEED + 176 + cy, 22, color=mix(BONE, SLATE, 0.4),
                       alpha=(16, 52), length=(2, 11), width=(0.3, 0.55))
        p.edge_specks(disc_mask, SEED + 177 + cy, 12, INK, (40, 120), (0.6, 1.5))
    p.edge_specks(bar, SEED + 178, 8, INK, (30, 100), (0.5, 1.2))

'''
s = s[:start] + new_block + s[end:]

open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('patched A-E ok')

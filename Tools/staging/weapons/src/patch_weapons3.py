# -*- coding: utf-8 -*-
"""Временный патч №3: профиль колокола и тон клинка v2. Удаляется после прогона."""
p = r'Tools\staging\weapons\gen_weapons.py'
s = open(p, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (old[:70], s.count(old))
    s = s.replace(old, new)


# --- колокол: чуть вогнутый профиль чаши (ближе к колоколу, не к кубку) ---
rep("""    cup = p.mask_ribbon([(32, 118), (32, 104), (32, 88), (32, 70), (32, 52), (32, 40)],
                        [14.5, 24.0, 31.0, 37.0, 41.0, 43.0])""",
    """    cup = p.mask_ribbon([(32, 118), (32, 104), (32, 88), (32, 70), (32, 52), (32, 40)],
                        [14.5, 21.0, 27.5, 34.5, 40.0, 43.0])""")

# --- клинок v2: светлее сталь (как у базового blade) + меньше кольцо-петля ---
rep("""    p.paint(blade, mix(SLATE, TEAL, 0.40))
    p.hshade(blade, [
        (0.00, mix(INK, SLATE, 0.60)),
        (0.20, mix(SLATE, INK, 0.62)),
        (0.46, mix(SLATE, TEAL, 0.30)),
        (0.68, mix(SLATE, BONE, 0.36)),
        (0.84, mix(BONE, AMBER, 0.30)),
        (1.00, mix(SLATE, INK, 0.66)),
    ])""",
    """    p.paint(blade, mix(SLATE, BONE, 0.22))
    p.hshade(blade, [
        (0.00, mix(INK, SLATE, 0.55)),
        (0.18, mix(SLATE, INK, 0.52)),
        (0.44, mix(SLATE, BONE, 0.30)),
        (0.66, mix(BONE, SLATE, 0.42)),
        (0.82, mix(BONE, CANDLE, 0.45)),
        (0.93, mix(AMBER, BONE, 0.35)),
        (1.00, mix(SLATE, INK, 0.58)),
    ])""")
rep("""    p.paint(guard, mix(SLATE, INK, 0.45))""",
    """    p.paint(guard, mix(SLATE, INK, 0.58))""")
rep("""    loop = p.mask_ring(20.2, 207.0, 7.8, 11.8, 3.4)""",
    """    loop = p.mask_ring(21.0, 206.0, 6.6, 10.2, 3.0)""")

open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('patched I ok')

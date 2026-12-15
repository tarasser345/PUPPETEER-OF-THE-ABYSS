from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[3]
SHOTS = ROOT / 'Tools' / 'shots'
OUT = ROOT / 'Tools' / 'art_redesign' / 'preview' / 'phase6_shots_sheet.jpg'
items = [
    ('09_curtain', '09_curtain — новые афиши в Фойе'),
    ('09b_poster_lore', '09b_poster_lore — LorePanel: лицевая + ОБОРОТ'),
    ('11_cutscene', '11_cutscene — новая реплика Кристиана'),
    ('13_richter', '13_richter — Рихтер'),
    ('14_circus', '14_circus — Цирк / новая афиша'),
    ('15_bonnie', '15_bonnie — Бонни'),
    ('05_foyer_hub', '05_foyer_hub — Фойе'),
    ('06_kris_menu', '06_kris_menu — Кристиан: новый тон'),
    ('16_trial', '16_trial — Комната испытаний'),
]
TW, TH = 520, 293
GAP = 14
cols = 3
rows = (len(items) + cols - 1) // cols
W = cols * TW + (cols + 1) * GAP
H = 66 + rows * (TH + 34 + GAP) + GAP
sheet = Image.new('RGB', (W, H), (18, 15, 14))
d = ImageDraw.Draw(sheet)
try:
    fhead = ImageFont.truetype('C:/Windows/Fonts/georgiab.ttf', 28)
    fcap = ImageFont.truetype('C:/Windows/Fonts/georgiai.ttf', 17)
except Exception:
    fhead = fcap = ImageFont.load_default()
d.text((GAP + 4, 16), 'PUPPETEERS OF THE ABYSS · Phase 6 — «Сезон, который не закрылся»', font=fhead, fill=(227, 212, 180))
for i, (name, cap) in enumerate(items):
    x = GAP + (i % cols) * (TW + GAP)
    y = 66 + (i // cols) * (TH + 34 + GAP)
    im = Image.open(SHOTS / (name + '.png')).convert('RGB').resize((TW, TH), Image.LANCZOS)
    sheet.paste(im, (x, y))
    d.text((x + 2, y + TH + 5), cap, font=fcap, fill=(190, 174, 148))
sheet.save(OUT, quality=90)
print('saved', OUT, sheet.size)
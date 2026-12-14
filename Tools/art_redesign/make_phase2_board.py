#!/usr/bin/env python3
"""Build the Phase 2 final board (16 frames) from Tools/shots."""
from PIL import Image, ImageDraw, ImageFont
import os
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
shots=[('01_tutorial','ЗАКУЛИСЬЕ / ОБУЧЕНИЕ'),('02_foyer','ФОЙЕ'),('03_foyer_boss','АДМИНИСТРАТОР КРИСТИАН'),('05_foyer_hub','РЕСЕПШН КРИСТИАНА'),('12_opera','ОПЕРА'),('13_richter','РИХТЕР'),('15_bonnie','ОМЕРЗИТЕЛЬНЫЙ БОННИ'),('16_trial','КОМНАТА ИСПЫТАНИЙ'),('20_workshop','КУКОЛЬНАЯ МАСТЕРСКАЯ'),('21_puppeteer','КУКЛОВОД'),('24_ice','ЛЕДОВЫЙ ДВОРЕЦ'),('25_black','МИСТЕР БЛЭК'),('26_corridor','КОРИДОР ВОЗВРАЩЕНИЯ'),('27_cabinet','КАБИНЕТ / ФИНАЛЬНАЯ АРЕНА'),('28_director','ИСТИННЫЙ КУКЛОВОД'),('23_archive','АРХИВ ЗАЛА')]
cols,cw,ch,bar=4,480,270,28
sh=Image.new('RGB',(cols*cw,4*(ch+bar)),(12,10,16)); d=ImageDraw.Draw(sh)
try: font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)
except Exception: font=ImageFont.load_default()
for i,(name,label) in enumerate(shots):
    im=Image.open(os.path.join(ROOT,'Tools','shots',name+'.png')).convert('RGB').resize((cw,ch),Image.Resampling.LANCZOS)
    x=(i%cols)*cw; y=(i//cols)*(ch+bar); sh.paste(im,(x,y)); d.rectangle([x,y+ch,x+cw,y+ch+bar],fill=(18,14,24)); d.text((x+10,y+ch+4),label,font=font,fill=(246,226,184))
out=os.path.join(ROOT,'Tools','art_redesign','preview','final_board_phase2.jpg'); sh.save(out,quality=92); print(out,sh.size)
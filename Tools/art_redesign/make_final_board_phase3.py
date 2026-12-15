from PIL import Image, ImageDraw, ImageFont
names=[('01_tutorial','Закулисье: новый foreground'),('02_foyer','Фойе: новый foreground'),('13_richter','Рихтер: рисованный лист 8 поз'),('15_bonnie','Бонни: рисованный лист 8 поз'),('21_puppeteer','Кукловод: рисованный лист 8 поз'),('24_ice','Лёд: foreground + новая программка'),('25_black','Мистер Блэк: рисованный лист 8 поз'),('26_corridor','Коридор: foreground'),('27_cabinet','Кабинет: новая рамка + арена'),('28_director','Истинный Кукловод: арена и новый лист'),('19_heal_burst','Hero attack/лечение: покадровые клипы'),('04_foyer_door','Новая дверь-портал')]
W,H=1920,1680; cols=3; rows=4; tw,th=600,338; pad=24; top=70; lab=28
out=Image.new('RGB',(W,H),(16,16,20)); d=ImageDraw.Draw(out)
f=ImageFont.truetype(r'C:\Windows\Fonts\segoeui.ttf',24); fb=ImageFont.truetype(r'C:\Windows\Fonts\segoeuib.ttf',30); fs=ImageFont.truetype(r'C:\Windows\Fonts\segoeui.ttf',20)
d.text((pad,14),'PUPPETEERS OF THE ABYSS — Batch 3: Gemini 4 Neon',font=fb,fill=(238,226,195))
for i,(n,t) in enumerate(names):
  r,c=divmod(i,cols); x=pad+c*(tw+pad); y=top+r*(th+lab+pad)
  im=Image.open('Tools/shots/'+n+'.png').convert('RGB').resize((tw,th))
  out.paste(im,(x,y)); d.rectangle([x,y,x+tw-1,y+th-1],outline=(80,64,42),width=1)
  d.text((x+4,y+th+5),t,font=fs,fill=(223,204,161))
out.save('Tools/art_redesign/preview/final_board_phase3.jpg',quality=90)
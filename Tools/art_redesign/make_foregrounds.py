from PIL import Image, ImageFilter, ImageEnhance, ImageDraw
import numpy as np, os
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
keys=['tutorial','foyer','opera','circus','trial','workshop','ice','corridor','cabinet']
shot={'tutorial':'01_tutorial','foyer':'02_foyer','opera':'12_opera','circus':'14_circus','trial':'16_trial','workshop':'20_workshop','ice':'24_ice','corridor':'26_corridor','cabinet':'27_cabinet'}
outdir=os.path.join(ROOT,'Assets','Game','Resources','Art','env')
W,H=2048,1152
def smooth(t):
    t=np.clip(t,0,1); return t*t*(3-2*t)
for k in keys:
    src=Image.open(os.path.join(ROOT,'Assets','Game','Resources','Art','env','bg_'+k+'.png')).convert('RGB')
    # enlarged & softened near-camera plate
    fg=src.resize((int(W*1.30),int(H*1.30)),Image.Resampling.LANCZOS)
    left=(fg.width-W)//2; top=(fg.height-H)//2; fg=fg.crop((left,top,left+W,top+H))
    fg=fg.filter(ImageFilter.GaussianBlur(2.1))
    fg=ImageEnhance.Brightness(fg).enhance(0.44)
    fg=ImageEnhance.Color(fg).enhance(0.85)
    arr=np.asarray(fg).astype(np.float32)
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    u=xx/W; v=yy/H
    # ragged curtain edges: sides with folds, top with swags
    left_edge=0.075+0.022*np.sin(v*15.0)+0.012*np.sin(v*31.0+0.7)
    right_edge=0.075+0.022*np.sin(v*14.0+2.1)+0.012*np.sin(v*29.0+1.3)
    top_edge=0.085+0.024*np.sin(u*12.0+0.5)+0.011*np.sin(u*23.0+2.0)
    bot_edge=0.035
    d=np.minimum(np.minimum(u-left_edge, (1-u)-right_edge), np.minimum(v-top_edge, (1-v)-bot_edge))
    # opaque outside the central aperture, transparent inside (feather ~5.5% of height)
    a=1.0-smooth(d/0.048)
    # top & bottom vignette softening; reduce alpha at very top to reveal arches slightly
    a=np.clip(a,0,1)*0.90
    rgba=np.dstack([arr,np.rint(a*255).astype(np.float32)]).astype(np.uint8)
    out=Image.fromarray(rgba,'RGBA'); out.save(os.path.join(outdir,'fg_'+k+'.png'),optimize=True)
    print(k,os.path.getsize(os.path.join(outdir,'fg_'+k+'.png'))//1024,'KB')
# preview: composite first frames at 800x450
cw,ch=800,450; sheet=Image.new('RGB',(cw*3,ch*3),(10,10,14))
for i,k in enumerate(keys):
    sh=Image.open(os.path.join(ROOT,'Tools','shots',shot[k]+'.png')).convert('RGB').resize((cw,ch),Image.Resampling.LANCZOS)
    f=Image.open(os.path.join(outdir,'fg_'+k+'.png')).convert('RGBA').resize((cw,ch),Image.Resampling.LANCZOS)
    sh.paste(f,(0,0),f); sheet.paste(sh,((i%3)*cw,(i//3)*ch))
sheet.save(os.path.join(ROOT,'Tools','art_redesign','preview','foregrounds_sheet.jpg'),quality=90)
print('preview done')
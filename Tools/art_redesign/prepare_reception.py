from PIL import Image, ImageEnhance
import numpy as np, os
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
src=os.path.join(ROOT,'Tools','art_redesign','source','reception_neon.jpg')
dst=os.path.join(ROOT,'Assets','Game','Resources','Art','env','reception_full.png')
im=Image.open(src).convert('RGB')
w,h=im.size; want=2/1; nh=int(round(w/want)); top=(h-nh)//2; im=im.crop((0,top,w,top+nh)).resize((2048,1024),Image.Resampling.LANCZOS)
im=ImageEnhance.Brightness(im).enhance(1.04)
arr=np.asarray(im).astype(np.float32); H,W=arr.shape[:2]
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
def ramp(d,e):
    t=np.clip(d/e,0,1); return t*t*(3-2*t)
a=np.minimum(np.minimum(ramp(xx,110),ramp(W-1-xx,110)),np.minimum(ramp(yy,72),ramp(H-1-yy,30)))
out=np.dstack([arr,a*255]).astype(np.uint8)
Image.fromarray(out,'RGBA').save(dst,optimize=True); print('saved',dst,os.path.getsize(dst)//1024,'KB')
pv=os.path.join(ROOT,'Tools','art_redesign','preview','reception_full.jpg'); Image.fromarray(out,'RGBA').convert('RGB').resize((1024,512)).save(pv,quality=90); print(pv)

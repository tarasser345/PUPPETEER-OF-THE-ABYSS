from PIL import Image
import os, glob
root = r'Assets/Game/Resources/Art/env'
for p in sorted(glob.glob(root + r'/painted_*.png') + glob.glob(root + r'/reception_*.png')):
    im = Image.open(p).convert('RGB').resize((64,64))
    px = list(im.getdata())
    n=len(px); r=sum(c[0] for c in px)//n; g=sum(c[1] for c in px)//n; b=sum(c[2] for c in px)//n
    lum=(0.2126*r+0.7152*g+0.0722*b)/255
    print(os.path.basename(p), f'#{r:02x}{g:02x}{b:02x}', f'avg=({r},{g},{b}) lum={lum:.2f}', Image.open(p).size)
print('--- costumes sample average ---')
for p in sorted(glob.glob(r'Assets/Game/Resources/Art/costumes/*/torso.png')):
    im=Image.open(p).convert('RGBA'); a=[q for q in im.getdata() if q[3]>40]
    n=max(1,len(a)); r=sum(q[0] for q in a)//n; g=sum(q[1] for q in a)//n; b=sum(q[2] for q in a)//n
    print(p.split('costumes')[-1].split(os.sep)[1], f'#{r:02x}{g:02x}{b:02x}', n)
print('--- posters average ---')
for p in sorted(glob.glob(r'Assets/Game/Resources/Art/posters/*.png')):
    if '_torn' in p: continue
    im=Image.open(p).convert('RGB').resize((48,64)); px=list(im.getdata()); n=len(px)
    r=sum(c[0] for c in px)//n; g=sum(c[1] for c in px)//n; b=sum(c[2] for c in px)//n
    print(os.path.basename(p), f'#{r:02x}{g:02x}{b:02x}')
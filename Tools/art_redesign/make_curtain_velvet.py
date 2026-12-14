from PIL import Image, ImageFilter
import numpy as np, collections
im=Image.open('Tools/art_redesign/preview/_curtain_candidate_c.jpg').convert('RGB')  # 512x1024
a=np.asarray(im).astype(np.float32)/255.0; r,g,b=a[...,0],a[...,1],a[...,2]
m=(r>g*1.18+0.02)&(r>b*1.02)&(r>0.08)
# keep largest connected comps (ds=2)
small=m[::2,::2]; h,w=small.shape; lab=np.zeros((h,w),np.int32); comps=[]; cid=0
for sy in range(h):
    for sx in range(w):
        if not small[sy,sx] or lab[sy,sx]: continue
        cid+=1; q=collections.deque([(sy,sx)]); lab[sy,sx]=cid; area=0
        while q:
            y,x=q.popleft(); area+=1
            for ny,nx in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
                if 0<=ny<h and 0<=nx<w and small[ny,nx] and not lab[ny,nx]: lab[ny,nx]=cid; q.append((ny,nx))
        comps.append((area,cid))
comps.sort(reverse=True); keep={cid for area,cid in comps[:4]}
big=np.isin(lab,list(keep)); full=np.repeat(np.repeat(big,2,0),2,1)[:1024,:512]
mf=Image.fromarray((full*255).astype('uint8')).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(1.2))
alpha=np.asarray(mf).astype(np.float32)/255.0
# faden edges / fade bottom slightly
yy,xx=np.mgrid[0:1024,0:512].astype(np.float32)
edge=np.minimum(np.minimum(xx,511-xx),np.minimum(yy,1023-yy)); alpha*=np.clip(edge/25.0,0,1)
rgba=np.dstack([a,alpha[...,None]]); out=Image.fromarray((rgba*255).astype('uint8'),'RGBA')
out.save('Tools/art_redesign/preview/_curtain_new.png')
bg=Image.new('RGB',(512*2,1024),(24,20,28)); bg.paste(out,(0,0),out); bg.paste(im,(512,0)); bg.save('Tools/art_redesign/preview/_curtain_new_check.jpg',quality=90)
print('saved')
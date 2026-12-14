#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Split Gemini hero 8-pose sheet (connected components) into keyed aligned pose sprites."""
import os, sys, numpy as np, collections
from PIL import Image, ImageDraw, ImageFont
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT,'Tools','art_redesign'))
from prepare_characters import key_green, TARGET_H
SRC=os.path.join(ROOT,'Tools','art_redesign','source','hero_poses_8_neon.jpg')
OUT=os.path.join(ROOT,'Assets','Game','Resources','Art','characters','player')
POSES=os.path.join(OUT,'poses'); os.makedirs(POSES, exist_ok=True)
PREV=os.path.join(ROOT,'Tools','art_redesign','preview')
names=['idle','run1','run2','jump','attack_windup','attack_strike','hit','death']
im=Image.open(SRC).convert('RGB'); W,H=im.size; keyed=key_green(im)
arr=np.asarray(keyed).copy(); a=arr[...,3]>30; h,w=a.shape
lab=np.zeros((h,w),np.int32); comps=[]
for y0 in range(h):
    row=a[y0]
    for x0 in np.nonzero(row & (lab[y0]==0))[0]:
        cid=len(comps)+1; q=collections.deque([(y0,int(x0))]); lab[y0,x0]=cid; area=0; xmin=xmax=int(x0); ymin=ymax=y0
        while q:
            y,x=q.popleft(); area+=1
            if x<xmin: xmin=x
            if x>xmax: xmax=x
            if y<ymin: ymin=y
            if y>ymax: ymax=y
            if x>0 and a[y,x-1] and lab[y,x-1]==0: lab[y,x-1]=cid; q.append((y,x-1))
            if x+1<w and a[y,x+1] and lab[y,x+1]==0: lab[y,x+1]=cid; q.append((y,x+1))
            if y>0 and a[y-1,x] and lab[y-1,x]==0: lab[y-1,x]=cid; q.append((y-1,x))
            if y+1<h and a[y+1,x] and lab[y+1,x]==0: lab[y+1,x]=cid; q.append((y+1,x))
        comps.append((area,cid,xmin,xmax,ymin,ymax))
main=[c for c in comps if c[0]>1500]
assert len(main)==8, [c[:2] for c in comps]
main.sort(key=lambda c: (0 if (c[4]+c[5])/2 < h/2 else 1, (c[2]+c[3])/2))
cells=[]
for (area,cid,xmin,xmax,ymin,ymax),name in zip(main,names):
    m=(lab==cid)
    sub=arr[ymin:ymax+1,xmin:xmax+1].copy(); sm=m[ymin:ymax+1,xmin:xmax+1]
    sub[~sm]=0; cell=Image.fromarray(sub,'RGBA'); cells.append(cell); print(name,cell.size,area)
idle_h=cells[0].height; scale=TARGET_H/idle_h; print('idle_h',idle_h,'scale',round(scale,4))
def centered(cell):
    a2=np.asarray(cell); h2,w2=a2.shape[:2]
    band=max(2,int(h2*0.07)); aa=a2[h2-band:,:,3].astype(np.float32); xx=np.arange(w2,dtype=np.float32)[None,:]
    c=float((aa*xx).sum()/aa.sum()) if aa.sum()>0 else w2*0.5
    half=max(c,w2-c)+4; nw=int(np.ceil(half*2)); canvas=np.zeros((h2,nw,4),np.uint8); off=int(round(half-c))
    s0=max(0,-off); d0=max(0,off); ln=min(w2-s0,nw-d0); canvas[:,d0:d0+ln]=a2[:,s0:s0+ln]
    out=np.zeros((h2+4,nw,4),np.uint8); out[2:2+h2]=canvas; return Image.fromarray(out,'RGBA')
finals=[]
for name,cell in zip(names,cells):
    if abs(scale-1.0)>1e-4:
        cell=cell.resize((max(1,int(round(cell.width*scale))),max(1,int(round(cell.height*scale)))),Image.Resampling.LANCZOS)
    f=centered(cell); finals.append(f)
    p=os.path.join(POSES,name+'.png'); f.save(p,optimize=True)
    if name=='idle': f.save(os.path.join(OUT,'body.png'),optimize=True)
    print('%-14s -> %s  %d KB' % (name, f.size, os.path.getsize(p)//1024))
scr=Image.new('RGB',(4*460,2*560),(30,26,32)); d=ImageDraw.Draw(scr)
try: font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
except Exception: font=ImageFont.load_default()
for i,(nm,f) in enumerate(zip(names,finals)):
    t=f.copy(); t.thumbnail((360,470)); x=(i%4)*460+(460-t.width)//2; y=(i//4)*560+20; scr.paste(t,(x,y),t); d.text(((i%4)*460+18,(i//4)*560+505), nm+'  '+str(f.size), font=font, fill=(243,226,181))
scr.save(os.path.join(PREV,'hero_poses_sheet.jpg'),quality=92); print('preview saved')
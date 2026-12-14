#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Chroma-key Gemini character art onto transparent full-body sprites for Unity."""
import os, sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, 'Tools', 'art_redesign', 'source')
KEYED = os.path.join(ROOT, 'Tools', 'art_redesign', 'characters')
OUT = os.path.join(ROOT, 'Assets', 'Game', 'Resources', 'Art', 'characters')
PREVIEW = os.path.join(ROOT, 'Tools', 'art_redesign', 'preview')
TARGET_H = 900

def smoothstep(a,b,x):
    t=np.clip((x-a)/(b-a+1e-9),0.0,1.0); return t*t*(3-2*t)

def key_green(im, lo=16.0, hi=96.0):
    arr = np.asarray(im.convert('RGB')).astype(np.float32)
    r,g,b = arr[...,0], arr[...,1], arr[...,2]
    dom = g - np.maximum(r,b)
    alpha = 1.0 - smoothstep(lo, hi, dom)
    alpha[dom <= lo] = 1.0
    # All green-dominant pixels stay transparent — including enclosed gaps (arm-on-hip, between cape folds).
    # Bright golden sparks have low green dominance and remain opaque.
    # Mild despill: never let green exceed the other channels by more than a small rim.
    lim = np.maximum(r,b) + 12.0
    g2 = np.minimum(g, lim)
    arr[...,1] = g2
    # Slight alpha cleanup: remove isolated weak haze near background.
    alpha = np.clip((alpha - 0.06) / 0.94, 0.0, 1.0)
    rgba = np.dstack([arr, alpha*255.0]).astype(np.uint8)
    return Image.fromarray(rgba, 'RGBA')

def crop_character(keyed, pad=4, feet_center=True):
    a = np.asarray(keyed)[...,3]
    ys,xs = np.where(a > 24)
    if len(xs)==0: raise ValueError('empty alpha')
    x0,x1,y0,y1 = xs.min(), xs.max()+1, ys.min(), ys.max()+1
    sub = np.asarray(keyed)[y0:y1, x0:x1].copy()
    h,w = sub.shape[:2]
    if feet_center:
        band = max(2, int(h*0.07))
        aa = sub[h-band:, :, 3].astype(np.float32)
        xx = np.arange(w, dtype=np.float32)[None,:]
        denom = aa.sum()
        c = float((aa*xx).sum()/denom) if denom>0 else w*0.5
        half = max(c, w-c) + pad
        nw = int(np.ceil(half*2))
        canvas = np.zeros((h, nw, 4), np.uint8)
        off = int(round(half - c))
        s0 = max(0, -off); d0 = max(0, off)
        ln = min(w - s0, nw - d0)
        canvas[:, d0:d0+ln] = sub[:, s0:s0+ln]
        sub = canvas; w = nw
    else:
        canvas = np.zeros((h, w+pad*2, 4), np.uint8); canvas[:,pad:pad+w]=sub; sub=canvas; w+=pad*2
    # transparent sliver top/bottom so the silhouette is not clipped
    out = np.zeros((h+4, w, 4), np.uint8); out[2:2+h]=sub
    im = Image.fromarray(out,'RGBA')
    if im.height > TARGET_H:
        nh=TARGET_H; nw=max(1,int(round(im.width*nh/im.height))); im=im.resize((nw,nh), Image.Resampling.LANCZOS)
    return im

def process_single(slug, src_name, dst_id, flip=False, **kw):
    p=os.path.join(SRC, src_name)
    im=Image.open(p)
    if flip: im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    keyed=key_green(im)
    os.makedirs(KEYED, exist_ok=True)
    keyed.save(os.path.join(KEYED, slug+'_keyed.png'))
    final=crop_character(keyed, **kw)
    d=os.path.join(OUT, dst_id); os.makedirs(d, exist_ok=True)
    final.save(os.path.join(d,'body.png'), optimize=True)
    print('%-20s -> %-20s %s %dKB' % (slug, dst_id, final.size, os.path.getsize(os.path.join(d,'body.png'))//1024))
    return final


def save_character(final, dst_id):
    d=os.path.join(OUT, dst_id); os.makedirs(d, exist_ok=True)
    p=os.path.join(d,'body.png'); final.save(p, optimize=True)
    print('  -> %-22s %s %dKB' % (dst_id, final.size, os.path.getsize(p)//1024))

def group_runs(keyed, min_gap=16, min_area=0.001):
    a=np.asarray(keyed)[...,3]
    present=(a>55).sum(axis=0)>2
    h,w=present.shape[0],len(present)
    raw=[]; i=0
    while i<w:
        if not present[i]: i+=1; continue
        j=i
        while j<w and present[j]: j+=1
        raw.append([i,j]); i=j
    merged=[]
    for r in raw:
        if merged and r[0]-merged[-1][1] < min_gap: merged[-1][1]=r[1]
        else: merged.append(r[:])
    out=[]
    for x0,x1 in merged:
        area=float((a[:,x0:x1]>55).sum())
        if area < min_area*h*w or (x1-x0) < 24: continue
        out.append((x0,x1))
    return out

def process_group(slug, src_name, names, splits=None, flip=False, min_gap=16):
    im=Image.open(os.path.join(SRC, src_name))
    if flip: im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    keyed=key_green(im)
    os.makedirs(KEYED, exist_ok=True); keyed.save(os.path.join(KEYED, slug+'_keyed.png'))
    a=np.asarray(keyed)[...,3]
    w=keyed.width
    runs=group_runs(keyed, min_gap=min_gap)
    print(slug, 'auto runs:', [(x0,x1,x1-x0) for x0,x1 in runs])
    if splits is not None:
        xs=[0]+list(splits)+[w]
        boxes=[(xs[i],xs[i+1]) for i in range(len(xs)-1)]
    else:
        boxes=runs
    if len(boxes)!=len(names):
        print('WARN expected',len(names),'got',len(boxes),'— slice manually')
        return None
    finals=[]
    for name,(x0,x1) in zip(names,boxes):
        sub=keyed.crop((int(x0),0,int(x1),keyed.height))
        sub=keep_large_components(sub, min_ratio=0.22)
        # remove horizontal dust outside the main silhouette of this slice
        arr=np.asarray(sub); ys,xs=np.where(arr[...,3]>20)
        sub=sub.crop((xs.min(),ys.min(),xs.max()+1,ys.max()+1))
        final=crop_character(sub)
        save_character(final,name); finals.append(final)
    return finals

def keep_large_components(rgba, min_ratio=0.035, ds=4):
    """Drop tiny disconnected fragments left by neighbouring figures/weapons at a slice edge."""
    import collections
    arr=np.asarray(rgba).copy(); a=arr[...,3]
    small=a[::ds,::ds]>40
    h,w=small.shape; lab=np.zeros((h,w),np.int32); comps=[]
    for sy in range(h):
        for sx in range(w):
            if not small[sy,sx] or lab[sy,sx]: continue
            cid=len(comps)+1; q=collections.deque([(sy,sx)]); lab[sy,sx]=cid; area=0; x0=x1=sx; y0=y1=sy
            while q:
                y,x=q.popleft(); area+=1; x0=min(x0,x); x1=max(x1,x); y0=min(y0,y); y1=max(y1,y)
                for ny,nx in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
                    if 0<=ny<h and 0<=nx<w and small[ny,nx] and not lab[ny,nx]:
                        lab[ny,nx]=cid; q.append((ny,nx))
            comps.append((cid,area,(x0,x1,y0,y1)))
    if not comps: return rgba
    mx=max(c[1] for c in comps); allow=np.zeros((h,w),bool)
    for cid,area,_ in comps:
        if area >= mx*min_ratio: allow |= lab==cid
    af=np.repeat(np.repeat(allow,ds,0),ds,1)[:arr.shape[0],:arr.shape[1]]
    if af.shape != a.shape:
        pad=np.zeros(a.shape,bool); pad[:af.shape[0],:af.shape[1]]=af; af=pad
    arr[...,3]=np.where(af, a, 0).astype(np.uint8); arr[...,:3]=np.where(af[...,None], arr[...,:3], 0)
    return Image.fromarray(arr,'RGBA')

def recolor(src_id, dst_id, mode='mirror'):
    import colorsys
    im=Image.open(os.path.join(OUT,src_id,'body.png')).convert('RGBA')
    arr=np.asarray(im).astype(np.float32)/255.0
    rgb=arr[...,:3]; alpha=arr[...,3:]
    if mode=='mirror':
        rgb2=np.zeros_like(rgb)
        rgb2[...,0]=np.clip(rgb[...,0]*0.55+rgb[...,2]*0.25,0,1)
        rgb2[...,1]=np.clip(rgb[...,1]*0.88+rgb[...,2]*0.18,0,1)
        rgb2[...,2]=np.clip(rgb[...,2]*1.25+rgb[...,1]*0.10+0.08,0,1)
        lum=rgb.mean(2,keepdims=True); rgb2=np.clip(rgb2*0.72+lum*0.28+0.06,0,1)
    elif mode=='shadow':
        rgb2=rgb*0.42; rgb2[...,0]*=1.12; rgb2[...,2]*=1.22; rgb2[...,1]*=0.9
        rgb2=np.clip(rgb2,0,1)
    else:
        rgb2=rgb
    out=np.concatenate([rgb2,alpha],axis=2); out=np.clip(out*255,0,255).astype(np.uint8)
    d=os.path.join(OUT,dst_id); os.makedirs(d,exist_ok=True); Image.fromarray(out,'RGBA').save(os.path.join(d,'body.png'),optimize=True)
    print('recolor',src_id,'->',dst_id,mode)


def process_group_components(slug, src_name, names, flip=False, ds=4, min_ratio=0.15):
    """Extract characters by alpha connected components (handles overlapping weapon columns)."""
    import collections
    im=Image.open(os.path.join(SRC, src_name))
    if flip: im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    keyed=key_green(im); os.makedirs(KEYED, exist_ok=True); keyed.save(os.path.join(KEYED, slug+'_keyed.png'))
    arr=np.asarray(keyed).copy(); a=arr[...,3]; H,W=a.shape
    small=a[::ds,::ds]>40; h,w=small.shape; lab=np.zeros((h,w),np.int32); comps=[]; cid=0
    for sy in range(h):
        for sx in range(w):
            if not small[sy,sx] or lab[sy,sx]: continue
            cid+=1; q=collections.deque([(sy,sx)]); lab[sy,sx]=cid; area=0; x0=x1=sx; y0=y1=sy
            while q:
                y,x=q.popleft(); area+=1; x0=min(x0,x); x1=max(x1,x); y0=min(y0,y); y1=max(y1,y)
                for ny,nx in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
                    if 0<=ny<h and 0<=nx<w and small[ny,nx] and not lab[ny,nx]: lab[ny,nx]=cid; q.append((ny,nx))
            comps.append(dict(cid=cid,area=area,b=(x0*ds,x1*ds,y0*ds,y1*ds)))
    mx=max(c['area'] for c in comps); comps=[c for c in comps if c['area']>=mx*min_ratio]
    comps.sort(key=lambda c:(c['b'][0]+c['b'][1])*0.5)
    print(slug,'components:',[(c['area'],c['b']) for c in comps])
    if len(comps)!=len(names):
        print('WARN expected',len(names),'got',len(comps)); return None
    parent=np.repeat(np.repeat(lab,ds,0),ds,1)[:H,:W]
    if parent.shape!=(H,W):
        pad=np.zeros((H,W),np.int32); pad[:parent.shape[0],:parent.shape[1]]=parent; parent=pad
    finals=[]
    for name,c in zip(names,comps):
        m=(parent==c['cid']) & (a>8)
        sub=np.zeros_like(arr); sub[m]=arr[m]
        x0,x1,y0,y1=c['b']; x0=max(0,x0-6); x1=min(W,x1+8); y0=max(0,y0-6); y1=min(H,y1+8)
        sub=Image.fromarray(sub[y0:y1,x0:x1],'RGBA')
        final=crop_character(sub)
        save_character(final,name); finals.append(final)
    return finals

def main():
    which = sys.argv[1] if len(sys.argv)>1 else 'hero'
    if which=='hero':
        process_single('hero','hero_neon.jpg','player')
    elif which=='boss_usher':
        process_single('boss_usher','boss_usher_neon.jpg','boss_usher')
    elif which=='boss_richter':
        process_single('boss_richter','boss_richter_neon.jpg','boss_richter')
    elif which=='boss_bonnie':
        process_single('boss_bonnie','boss_bonnie_neon.jpg','boss_bonnie')
    elif which=='boss_puppeteer':
        process_single('boss_puppeteer','boss_puppeteer_neon.jpg','boss_puppeteer')
    elif which=='boss_black':
        process_single('boss_black','boss_black_neon.jpg','boss_black')
    elif which=='boss_director':
        process_single('boss_director','boss_director_neon.jpg','boss_director')
    else:
        print('unknown', which)

if __name__=='__main__': main()

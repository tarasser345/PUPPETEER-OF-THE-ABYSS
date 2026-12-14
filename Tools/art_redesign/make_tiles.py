#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Procedural biome tilesets for PUPPETEERS OF THE ABYSS (wall 256x256 + top 256x64)."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'Assets', 'Game', 'Resources', 'Art', 'env', 'tiles')
PREVIEW = os.path.join(ROOT, 'Tools', 'art_redesign', 'preview')

BIOMES = {
    'theatre':  dict(ink='#06110e', base='#112820', mid='#204334', hi='#3e6851', trim='#b38f4a', accent='#f3dfa4', seed=101),
    'opera':    dict(ink='#110a10', base='#24141c', mid='#3c2029', hi='#68474a', trim='#bc914d', accent='#f5dcad', seed=202),
    'circus':   dict(ink='#160d09', base='#2c1b12', mid='#4b3121', hi='#785137', trim='#c5944e', accent='#f7d08c', seed=303),
    'trial':    dict(ink='#0c0d0d', base='#1e201f', mid='#333431', hi='#595346', trim='#b07a31', accent='#f3bd62', seed=404),
    'workshop': dict(ink='#130b07', base='#271910', mid='#463020', hi='#785537', trim='#b89158', accent='#f6deb0', seed=505),
    'ice':      dict(ink='#04101c', base='#0c243c', mid='#1b4667', hi='#4e92ba', trim='#a8dbf2', accent='#effcff', seed=606),
    'corridor': dict(ink='#080a17', base='#11172e', mid='#1f2545', hi='#4e3b55', trim='#9c5f4d', accent='#f0b27c', seed=707),
    'cabinet':  dict(ink='#100906', base='#23150e', mid='#432818', hi='#76502d', trim='#c89a52', accent='#f8d691', seed=808),
}

def hexrgb(h):
    h = h.lstrip('#'); return np.array([int(h[i:i+2], 16) for i in (0,2,4)], dtype=np.float32)

def pal(spec):
    return {k: hexrgb(v) for k,v in spec.items() if isinstance(v,str)}

def smoothstep(a,b,x):
    t = np.clip((x-a)/(b-a+1e-9), 0.0, 1.0); return t*t*(3-2*t)

def mixc(a,b,t):
    t = np.asarray(t, dtype=np.float32)
    if t.ndim == 2: t = t[...,None]
    return a*(1.0-t)+b*t

def noise(shape, wl, seed, octaves=1, persistence=0.5):
    h,w = shape; wlx,wly = (wl,wl) if np.isscalar(wl) else wl
    out = np.zeros((h,w), np.float32); amp=1.0; tot=0.0
    for i in range(octaves):
        rng = np.random.default_rng(seed + 1009*i)
        white = rng.standard_normal((h,w)).astype(np.float32)
        F = np.fft.rfft2(white)
        fy = np.fft.fftfreq(h).astype(np.float32)[:,None]; fx = np.fft.rfftfreq(w).astype(np.float32)[None,:]
        env = np.exp(-0.5*((fx*wlx)**2 + (fy*wly)**2))
        n = np.fft.irfft2(F*env, s=(h,w)).astype(np.float32)
        n = (n-n.mean())/(n.std()+1e-9); out += n*amp; tot += amp; amp *= persistence; wlx*=0.5; wly*=0.5
    return out/tot

def emboss(height, lx=0.65, ly=0.9):
    gx = (np.roll(height,-1,1)-np.roll(height,1,1))*0.5
    gy = (np.roll(height,-1,0)-np.roll(height,1,0))*0.5
    return gx*lx + gy*ly

def masonry(h,w,rows=2,cols=2):
    yy,xx = np.mgrid[0:h,0:w]
    bh=h//rows; bw=w//cols; r=yy//bh; ly=(yy%bh).astype(np.float32)
    xo=(xx+(r%2)*(bw//2))%w; c=xo//bw; lx=(xo%bw).astype(np.float32)
    edge=np.minimum(np.minimum(lx,bw-1-lx), np.minimum(ly,bh-1-ly)).astype(np.float32)
    return r,c,lx,ly,edge,(r*cols+c).astype(int)

def make_wall(p, seed):
    H=W=256; yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    r,c,lx,ly,edge,bid=masonry(H,W,2,2)
    n=noise((H,W),30,seed,3,0.55); n2=noise((H,W),11,seed+13,3,0.55); g=noise((H,W),2.6,seed+5,2,0.5)
    rng=np.random.default_rng(seed+99); tones=0.86+0.22*rng.random(4); tone=tones[bid]
    t=np.clip(0.50+0.25*n+0.08*g,0,1)
    col=mixc(p['ink'], p['base'], np.clip(0.25+0.75*t,0,1))
    col=mixc(col, p['mid'], np.clip((t-0.38)*1.15,0,0.9))
    col=col*(tone[...,None])*(1.0+0.13*g[...,None])
    # raised block bevel: light on top-left, deep on bottom-right
    hgt=0.6*smoothstep(1.2,8.0,edge)+0.12*n2
    col=col+np.clip(emboss(hgt),-0.2,0.2)[...,None]*230.0
    # mortar grooves
    mortar=1.0-smoothstep(1.4,4.2,edge)
    col=mixc(col, p['ink']*0.55, mortar*0.86)
    # mineral veins / inlay
    vn=noise((H,W),36,seed+31,2,0.55)
    vein=np.exp(-((vn-0.35)/0.11)**2)
    col=col+p['trim'][None,None,:]*(vein*0.22)[...,None]
    # fine brush grain
    brush=noise((H,W),(2.2,6.0),seed+77,2,0.5)
    col=col+brush[...,None]*7.0
    return np.clip(col,0,255).astype(np.float32)

def make_top(p, seed):
    H,W=64,256; yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    wall=make_wall(p,seed)[:H,:].copy()
    col=wall*0.92
    # darker lower lip
    col=col*(1.0-0.30*smoothstep(12,62,yy))[...,None]
    # bright beveled lip
    rim=np.exp(-((yy-2.0)/1.75)**2)
    hi=(p['accent']*1.08+12.0)
    col=mixc(col, hi[None,None,:], rim*0.92)
    band=np.exp(-((yy-7.3)/1.8)**2); col=mixc(col, p['hi']*1.35, band*0.55)
    sh=np.exp(-((yy-11.5)/2.4)**2); col=col*(1.0-0.34*sh[...,None])
    # decorative frieze: repeating brass/ice diamonds between two rails
    d1=np.abs((yy-19.5)/8.0); dx=np.abs(((xx+16)%32)-16)/13.0; diam=np.clip((1.0-(dx+d1))*6.0,0,1)
    d_in=np.abs((yy-19.5)/4.6); dx_in=np.abs(((xx+16)%32)-16)/7.2; inner=np.clip((1.0-(dx_in+d_in))*6.0,0,1)
    col=mixc(col, p['trim']*0.95, diam*0.84)
    col=mixc(col, p['accent']*0.90, inner*0.80)
    # small bead between diamonds
    bd=np.sqrt((((xx+0)%32)-0.0)**2 + ((yy-19.5)*1.1)**2)
    bead=np.clip((3.2-bd)*1.6,0,1); col=mixc(col, p['trim']*0.72, bead*0.8)
    # rails
    for cy,al in ((12.7,0.6),(27.5,0.65)):
        ra=np.exp(-((yy-cy)/1.1)**2); col=mixc(col, p['trim']*0.85, ra*al)
    # deep shadow under molding
    sh2=np.exp(-((yy-33.0)/4.0)**2); col=col*(1.0-0.46*sh2[...,None])
    grain=noise((64,W),2.4,seed+88,2,0.5); col=col+grain[...,None]*6.0
    # fade bottom into dark
    col=mixc(col, p['ink']*0.75, smoothstep(40,64,yy)*0.92)
    return np.clip(col,0,255).astype(np.float32)

def make_sheet(saved):
    os.makedirs(PREVIEW, exist_ok=True)
    cw,ch=480,268; cols=4; rows=2; bar=28
    sheet=Image.new('RGB',(cols*cw,rows*(ch+bar)),(13,11,17)); dr=ImageDraw.Draw(sheet)
    try: font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
    except Exception: font=ImageFont.load_default()
    for i,b in enumerate(BIOMES):
        w=Image.open(os.path.join(OUT,b,'wall.png')).convert('RGB')
        t=Image.open(os.path.join(OUT,b,'top.png')).convert('RGB')
        # mini composition: wall tiled 2x1 strip, top drawn 2 copies below
        p=Image.new('RGB',(cw,ch),(10,9,13))
        wp=w.resize((224,224)); p.paste(wp,(16,12)); p.paste(wp,(240,12));
        tp=t.resize((448,46)); p.paste(tp,(16,238-46+0))
        p=p.crop((0,0,cw,ch));
        x=(i%cols)*cw; y=(i//cols)*(ch+bar); sheet.paste(p,(x,y)); dr.text((x+12,y+ch+2),b,font=font,fill=(240,222,180))
    out=os.path.join(PREVIEW,'tiles_sheet.jpg'); sheet.save(out,quality=92); print('SHEET',out)

def main():
    os.makedirs(OUT,exist_ok=True)
    for b,spec in BIOMES.items():
        p=pal(spec); d=os.path.join(OUT,b); os.makedirs(d,exist_ok=True)
        w=Image.fromarray(np.clip(make_wall(p,spec['seed']),0,255).astype(np.uint8),'RGB'); w.save(os.path.join(d,'wall.png'),optimize=True)
        t=Image.fromarray(np.clip(make_top(p,spec['seed']),0,255).astype(np.uint8),'RGB'); t.save(os.path.join(d,'top.png'),optimize=True)
        # seam metrics
        wa=np.asarray(w,dtype=np.float32); lr=np.abs(wa[:,0]-wa[:,-1]).mean(); tb=np.abs(wa[0]-wa[-1]).mean()
        ta=np.asarray(t,dtype=np.float32); lrt=np.abs(ta[:,0]-ta[:,-1]).mean()
        print('%-9s wall LR %.2f TB %.2f mean %.1f | top LR %.2f mean %.1f' % (b,lr,tb,wa.mean(),lrt,ta.mean()))
    make_sheet(BIOMES)

if __name__ == '__main__': main()
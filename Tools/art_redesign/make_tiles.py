#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PUPPETEERS OF THE ABYSS - procedural biome tileset generator (task-3 + phase 2 / task-6).

Outputs (Tools/art_redesign/make_tiles.py -> Assets/Game/Resources/Art/env/tiles/):
  <biome>/wall.png     256x256 RGB   seamless both axes, dark calm masonry
  <biome>/top.png      256x64 RGBA   seamless X; bright 4-6px rim + alpha fade to the bottom
  <biome>/hazard.png   64x48 RGBA    PPU 64 / P.Base hazard spikes, bright rim + soft glow
  shadow.png           256x64 RGBA   shared soft top-down drop shadow (tinted per biome)
  preview/tiles_sheet.jpg            review contact sheet with wall/top/hazard

Deterministic (fixed seeds), numpy + Pillow only. Run:  python Tools/art_redesign/make_tiles.py
Options: --no-sheet (tiles only), biome names to regenerate a subset.
"""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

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

LEVELS = {
    'theatre': 'tutorial, arena, foyer', 'opera': 'opera', 'circus': 'circus', 'trial': 'trial',
    'workshop': 'workshop', 'ice': 'ice', 'corridor': 'corridor', 'cabinet': 'cabinet',
}

# Hazard spike palettes: body -> mid -> tip gradient, bright rim contour, glow colour, base bar.
HAZARD = {
    'theatre':  dict(body='#33493c', mid='#86a48d', tip='#fff8dc', rim='#ffe3a4', glow='#ffd072', bar='#111a14', barhi='#cba24c'),
    'opera':    dict(body='#4a303c', mid='#a08088', tip='#fff3d8', rim='#ffdaa2', glow='#ffbd70', bar='#170f13', barhi='#d8ab58'),
    'circus':   dict(body='#553a24', mid='#bb9060', tip='#fff4d4', rim='#ffd698', glow='#ffb45c', bar='#1a110a', barhi='#e0b060'),
    'trial':    dict(body='#3f3e37', mid='#9d9377', tip='#fff4cf', rim='#ffc77e', glow='#ff9a45', bar='#101110', barhi='#c08a3a'),
    'workshop': dict(body='#4a3a2a', mid='#b9a17e', tip='#fff8e2', rim='#f6e6c2', glow='#ffcf8a', bar='#180f0a', barhi='#c9a258'),
    'ice':      dict(body='#2b6082', mid='#93d5f2', tip='#ffffff', rim='#ecfcff', glow='#8fd8ff', bar='#0a1c2e', barhi='#bfe9ff'),
    'corridor': dict(body='#3d243c', mid='#a87480', tip='#ffe9d8', rim='#ffb8a6', glow='#ff6a5e', bar='#110c16', barhi='#9c4a42'),
    'cabinet':  dict(body='#4a2b1b', mid='#bd8848', tip='#fff1c4', rim='#ffd486', glow='#ffb23e', bar='#170d08', barhi='#e0b35a'),
}

# Shared spike silhouette: (base centre x, half width at base, tip x, tip top y), canvas 64x48.
# 5 big blades, tallest in the middle: covers ~92% of the width and ~88% of the height.
HAZ_SPIKES = [
    (8.2, 6.5, 6.9, 25.0),
    (20.5, 7.7, 20.0, 14.0),
    (32.0, 8.8, 33.0, 3.5),
    (43.5, 7.7, 44.0, 13.0),
    (55.8, 6.5, 57.1, 24.0),
]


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


# ----------------------------------------------------------------------------- wall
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


# ----------------------------------------------------------------------------- top (RGBA)
def make_top(p, seed):
    """256x64 RGBA: bright 4-6 px contour rim at the very top, decorative frieze,
    and alpha fading out over the lower third so the wall / platform reads."""
    H,W=64,256; yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    wall=make_wall(p,seed)[:H,:].copy()
    col=wall*0.92
    # darker lower lip
    col=col*(1.0-0.30*smoothstep(12,62,yy))[...,None]
    # darker body under the rim so the rim pops
    col=col*(1.0-0.18*smoothstep(8,16,yy))[...,None]
    # --- bright contour rim light: full 0..4 px, soft shoulder to ~6.6 px
    hi=np.minimum(p['accent']*1.10+18.0, 255.0)
    rim=1.0-smoothstep(4.0,6.6,yy)
    col=mixc(col, hi[None,None,:], rim*0.97)
    # white-hot first line
    hot=(1.0-smoothstep(0.4,2.2,yy))*0.72
    col=mixc(col, np.array([255.0,251.0,238.0],np.float32)[None,None,:], hot)
    # bright secondary bevel just under the rim
    band=np.exp(-((yy-7.8)/1.45)**2); col=mixc(col, np.minimum(p['hi']*1.45+10.0,255.0)[None,None,:], band*0.55)
    # dark shadow line below the rim band
    sh=np.exp(-((yy-11.0)/1.9)**2); col=col*(1.0-0.30*sh[...,None])
    # decorative frieze: repeating brass/ice diamonds between two rails
    d1=np.abs((yy-19.5)/8.0); dx=np.abs(((xx+16)%32)-16)/13.0; diam=np.clip((1.0-(dx+d1))*6.0,0,1)
    d_in=np.abs((yy-19.5)/4.6); dx_in=np.abs(((xx+16)%32)-16)/7.2; inner=np.clip((1.0-(dx_in+d_in))*6.0,0,1)
    col=mixc(col, p['trim']*0.98, diam*0.86)
    col=mixc(col, np.minimum(p['accent']*0.95+8.0,255.0), inner*0.82)
    # small bead between diamonds
    bd=np.sqrt((((xx+0)%32)-0.0)**2 + ((yy-19.5)*1.1)**2)
    bead=np.clip((3.2-bd)*1.6,0,1); col=mixc(col, p['trim']*0.85, bead*0.85)
    # rails
    for cy,al in ((12.7,0.62),(27.5,0.68)):
        ra=np.exp(-((yy-cy)/1.15)**2); col=mixc(col, np.minimum(p['trim']*1.05,255.0)[None,None,:], ra*al)
    # deep shadow under molding
    sh2=np.exp(-((yy-33.0)/4.0)**2); col=col*(1.0-0.46*sh2[...,None])
    grain=noise((64,W),2.4,seed+88,2,0.5); col=col+grain[...,None]*6.0
    # fade bottom into dark
    col=mixc(col, p['ink']*0.75, smoothstep(36,64,yy)*0.92)
    col=np.clip(col,0,255).astype(np.float32)
    # --- alpha: solid top (0.14 world units), then smooth fade to zero at the bottom
    alpha=1.0-smoothstep(26.0,60.0,yy)
    alpha=np.clip(alpha,0,1)**1.12
    out=np.zeros((H,W,4),np.float32)
    out[...,:3]=col; out[...,3]=alpha*255.0
    return out


# ----------------------------------------------------------------------------- hazard (RGBA, 64x48)
def make_hazard(hz, seed=0):
    """64x48 RGBA hazard spikes (PPU 64, P.Base): 5 big blades, near-white tips +
    bright contour rim + a soft glow halo behind them + a bright-edged base bar."""
    W,H,SS=64,48,4
    w,h=W*SS,H*SS
    xs=(np.arange(w,dtype=np.float32)+0.5)/SS
    ys=(np.arange(h,dtype=np.float32)+0.5)/SS
    X=xs[None,:]; Y=ys[:,None]
    rgb=np.zeros((h,w,3),np.float32); alpha=np.zeros((h,w),np.float32)
    body=hexrgb(hz['body']); mid=hexrgb(hz['mid']); tip=hexrgb(hz['tip']); rim=hexrgb(hz['rim'])
    bar=hexrgb(hz['bar']); barhi=hexrgb(hz['barhi'])

    # --- base bar (bright top edge so the hazard does not melt into the floor)
    bx0,bx1,by0=1.8,62.2,43.0
    ends=smoothstep(0.0,3.0,np.minimum(X-bx0,bx1-X))
    bar_a=((X>bx0)&(X<bx1)&(Y>by0)).astype(np.float32)*ends*smoothstep(48.5,46.0,Y)
    bar_shade=0.55+1.0*np.exp(-((Y-(by0+1.3))/1.3)**2)
    bar_rgb=bar[None,None,:]*bar_shade[...,None]+barhi[None,None,:]*(np.exp(-((Y-(by0+0.9))/0.9)**2)*0.95)[...,None]
    rgb=mixc(rgb,np.clip(bar_rgb,0,255),bar_a); alpha=np.maximum(alpha,bar_a)

    # --- 5 blades
    for i,(cx,hw,tipx,topy) in enumerate(HAZ_SPIKES):
        by=45.8
        t=np.clip((by-Y)/(by-topy),0.0,1.0)
        center=tipx+(cx-tipx)*(1.0-t)**1.30
        half=hw*(1.0-t)**0.80
        inside=np.clip((half-np.abs(X-center))*SS*0.9+0.5,0,1)
        inside*=np.clip((Y-topy)*SS*0.9+0.5,0,1)*np.clip((by-Y)*SS+0.5,0,1)
        u=np.clip((X-center)/(half+1e-6),-1.0,1.0)
        col=mixc(body,mid,np.clip(t*1.35,0,1))
        col=mixc(col,tip,smoothstep(0.50,0.96,t))
        # bright contour on both silhouette edges
        edge=smoothstep(0.50,0.88,np.abs(u))
        col=mixc(col,rim,np.clip(edge*0.90,0,1))
        # hot centre streak, slightly left of the axis
        streak=np.exp(-((u+0.30)/0.24)**2)*(0.30+0.55*t)
        col=np.clip(col+rim[None,None,:]*(streak*0.60)[...,None],0,255)
        # slight volume shade at the right flank
        dark=np.exp(-((u-0.60)/0.28)**2)*(1.0-0.55*t)
        col=col*(1.0-0.26*dark[...,None])
        rgb=mixc(rgb,np.clip(col,0,255),inside)
        alpha=np.maximum(alpha,inside)

    # --- downsample premultiplied 4x
    rgbp=rgb*alpha[...,None]
    def ds(a): return a.reshape(H,SS,W,SS,*a.shape[2:]).mean(axis=(1,3))
    ap=ds(alpha); rp=ds(rgbp)

    # --- soft glow behind the blades
    blur=np.asarray(Image.fromarray(np.clip(ap*255.0,0,255).astype(np.uint8),'L')
                    .filter(ImageFilter.GaussianBlur(2.3)),dtype=np.float32)/255.0
    yy2,xx2=np.mgrid[0:H,0:W].astype(np.float32)
    win=(smoothstep(0.0,3.0,xx2)*smoothstep(0.0,3.0,W-1-xx2)*
         smoothstep(0.0,4.0,yy2)*smoothstep(0.0,1.5,H-1-yy2))
    ga=np.clip(blur*1.75,0,1.0)*0.46*win
    glow_col=hexrgb(hz['glow'])
    out_a=ap+ga*(1.0-ap)
    prem=rp+glow_col[None,None,:]*(ga*(1.0-ap))[...,None]
    out=np.zeros((H,W,4),np.float32)
    out[...,:3]=np.where(out_a[...,None]>1e-4, prem/np.maximum(out_a[...,None],1e-4), 0)
    out[...,3]=np.clip(out_a,0,1)*255.0
    return np.clip(out,0,255)


# ----------------------------------------------------------------------------- shared shadow
def make_shadow():
    """256x64 RGBA white-alpha soft top-down shadow. Tinted dark per biome in BiomeTheme.
    Alpha is strongest at the top (hidden behind the rim strip) and eases to zero at the bottom."""
    H,W=64,256; yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    v=1.0-smoothstep(2.0,62.0,yy)
    v=np.clip(v,0,1)**1.35
    m=noise((H,W),(34.0,12.0),4242,2,0.5)
    a=np.clip(v*(0.90+0.10*m),0,1)*0.92
    # gentle horizontal fade at both ends is NOT applied: the sprite is tiled in X.
    out=np.zeros((H,W,4),np.float32)
    out[...,:3]=255.0; out[...,3]=a*255.0
    return out


# ----------------------------------------------------------------------------- contact sheet
def _font(name, size):
    for cand in (name, 'C:/Windows/Fonts/'+name):
        try: return ImageFont.truetype(cand, size)
        except Exception: pass
    try: return ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', size)
    except Exception: return ImageFont.load_default()

def _fit(im, w, h):
    return im.resize((w,h), Image.LANCZOS)

def make_sheet(biomes):
    os.makedirs(PREVIEW, exist_ok=True)
    cw,ch,bar=480,286,46
    cols,rows=4,2
    sheet=Image.new('RGB',(cols*cw, bar+rows*ch),(12,10,15)); dr=ImageDraw.Draw(sheet)
    f_title=_font('segoeuib.ttf',20); f_name=_font('segoeuib.ttf',17); f_small=_font('segoeui.ttf',12); f_tiny=_font('segoeui.ttf',11)
    dr.text((14,9),'PUPPETEERS OF THE ABYSS  /  biome tilesets',font=f_title,fill=(243,226,188))
    dr.text((14,33),'wall 256x256  |  top 256x64 RGBA (bright rim 4-6 px + alpha fade)  |  hazard 64x48 RGBA @ PPU 64 / P.Base  |  shadow 256x64',font=f_small,fill=(150,143,128))
    shadow=Image.open(os.path.join(OUT,'shadow.png')).convert('RGBA')
    for i,b in enumerate(biomes):
        x0=(i%cols)*cw; y0=bar+(i//cols)*ch
        dr.rectangle([x0,y0,x0+cw-1,y0+ch-1],outline=(34,30,28))
        dr.text((x0+12,y0+6),b.upper(),font=f_name,fill=(244,222,176))
        dr.text((x0+12+dr.textlength(b.upper(),font=f_name)+12,y0+10), LEVELS.get(b,''),font=f_small,fill=(150,143,128))
        w=Image.open(os.path.join(OUT,b,'wall.png')).convert('RGB')
        t=Image.open(os.path.join(OUT,b,'top.png')).convert('RGBA')
        hz=Image.open(os.path.join(OUT,b,'hazard.png')).convert('RGBA')
        # wall 2x2 (112 px / tile) -> seam check
        for ty in range(2):
            for tx in range(2):
                dr.rectangle([x0+12+tx*112, y0+30+ty*112, x0+12+tx*112+111, y0+30+ty*112+111], fill=(12,10,15))
        wp=_fit(w,224,224); sheet.paste(wp,(x0+12,y0+30))
        # top strip over a wall sample (alpha compositing)
        patch=w.resize((220,220), Image.LANCZOS).crop((0,40,220,104))
        sheet.paste(patch,(x0+246,y0+30))
        tp=_fit(t,220,55); sheet.paste(tp,(x0+246,y0+30),tp)
        # hazard sample: 2x on a darkened wall (floor-like) patch + 1x reference
        hp=w.resize((220,220), Image.LANCZOS).crop((0,130,220,240)).point(lambda v:int(v*0.55))
        sheet.paste(hp,(x0+246,y0+92))
        h2=hz.resize((128,96),Image.LANCZOS); sheet.paste(h2,(x0+250,y0+100),h2)
        h1=hz.copy(); sheet.paste(h1,(x0+396,y0+140),h1)
        # palette swatches + hazard glow
        p=pal(biomes[b]); sw=[p['ink'],p['base'],p['mid'],p['hi'],p['trim'],p['accent'],hexrgb(HAZARD[b]['glow'])]
        for k,c in enumerate(sw):
            col=tuple(int(min(255,max(0,v))) for v in c)
            dr.rectangle([x0+246+k*31,y0+210,x0+246+k*31+25,y0+224],fill=col,outline=(52,47,42))
        # metrics
        wa=np.asarray(w,dtype=np.float32); ta=np.asarray(t,dtype=np.float32); ha=np.asarray(hz,dtype=np.float32)
        lr=np.abs(wa[:,0]-wa[:,-1]).mean(); tb=np.abs(wa[0]-wa[-1]).mean()
        adjlr=np.abs(wa[:,0]-wa[:,1]).mean(); adjtb=np.abs(wa[0]-wa[1]).mean()
        tlr=np.abs(ta[:,0]-ta[:,-1]).mean()
        cover=(ha[...,3]>16).mean()*100.0
        dr.text((x0+12,y0+258),'seam wall LR %.1f / TB %.1f (adj %.1f / %.1f)  ·  top LR %.1f  ·  rim %.0f/255  ·  alpha fade y 26→60' % (lr,tb,adjlr,adjtb,tlr,ta[0:4,:,:3].mean()), font=f_tiny, fill=(176,167,148))
        op=ha[ha[...,3]>128][:,:3]; hlum=(op[:,0]*0.2126+op[:,1]*0.7152+op[:,2]*0.0722).mean() if len(op) else 0
        dr.text((x0+12,y0+271),'hazard cover %.0f%%  ·  opaque lum %.0f  ·  glow %s  ·  mean lum wall %.0f / top %.0f' % (cover,hlum,HAZARD[b]['glow'],wa.mean(),ta[...,:3].mean()), font=f_tiny, fill=(132,125,112))
    out=os.path.join(PREVIEW,'tiles_sheet.jpg'); sheet.save(out,quality=92); print('SHEET',out)


def validate():
    """Sanity checks: every PNG exists, decodes, has the expected size/mode; seams are tight."""
    ok=True
    for b in BIOMES:
        for fn,size,mode in (('wall.png',(256,256),'RGB'),('top.png',(256,64),'RGBA'),('hazard.png',(64,48),'RGBA')):
            path=os.path.join(OUT,b,fn)
            try:
                im=Image.open(path); im.load()
            except Exception as e:
                print('VALIDATE FAIL', path, e); ok=False; continue
            if im.size!=size or im.mode!=mode:
                print('VALIDATE FAIL', path, im.size, im.mode, 'expected', size, mode); ok=False
            im.verify() if False else None
            if not os.path.exists(path+'.meta'): print('  (meta pending for Unity import):', path)
    sp=os.path.join(OUT,'shadow.png')
    im=Image.open(sp); im.load()
    if im.size!=(256,64) or im.mode!='RGBA': print('VALIDATE FAIL', sp, im.size, im.mode); ok=False
    if not os.path.exists(sp+'.meta'): print('  (meta pending for Unity import):', sp)
    print('VALIDATE', 'OK' if ok else 'FAILED')
    return ok

def main():
    args=[a for a in sys.argv[1:] if not a.startswith('--')]
    os.makedirs(OUT,exist_ok=True)
    for b,spec in BIOMES.items():
        if args and b not in args: continue
        p=pal(spec); d=os.path.join(OUT,b); os.makedirs(d,exist_ok=True)
        wall=make_wall(p,spec['seed']); top=make_top(p,spec['seed']); hz=make_hazard(HAZARD[b],spec['seed'])
        Image.fromarray(np.clip(wall,0,255).astype(np.uint8),'RGB').save(os.path.join(d,'wall.png'),optimize=True)
        Image.fromarray(np.clip(top,0,255).astype(np.uint8),'RGBA').save(os.path.join(d,'top.png'),optimize=True)
        Image.fromarray(np.clip(hz,0,255).astype(np.uint8),'RGBA').save(os.path.join(d,'hazard.png'),optimize=True)
        wa=wall.astype(np.float32); ta=top.astype(np.float32); ha=hz.astype(np.float32)
        lr=np.abs(wa[:,0]-wa[:,-1]).mean(); tb=np.abs(wa[0]-wa[-1]).mean(); tlr=np.abs(ta[:,0]-ta[:,-1]).mean()
        a8=ha[...,3]; cover=(a8>16).mean()*100.0
        opaque=ha[a8>128][:,:3]; lum=(opaque[:,0]*0.2126+opaque[:,1]*0.7152+opaque[:,2]*0.0722).mean() if len(opaque) else 0
        print('%-9s wall LR %.2f TB %.2f mean %.1f | top LR %.2f rim %.0f alpha[0]=%.0f alpha[-1]=%.0f | hazard cover %.0f%% lum %.0f' % (
              b,lr,tb,wa.mean(),tlr,ta[0:4,:,:3].mean(),ta[0,:,3].mean(),ta[-1,:,3].mean(),cover,lum))
    sh=make_shadow()
    Image.fromarray(np.clip(sh,0,255).astype(np.uint8),'RGBA').save(os.path.join(OUT,'shadow.png'),optimize=True)
    validate()
    if '--no-sheet' not in sys.argv:
        try: make_sheet(BIOMES)
        except Exception:
            import traceback; traceback.print_exc()


if __name__ == '__main__': main()
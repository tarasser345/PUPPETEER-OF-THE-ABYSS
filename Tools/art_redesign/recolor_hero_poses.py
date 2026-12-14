#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Derive mirror / boss_shadow full pose sets from the new hero poses."""
import os, numpy as np
from PIL import Image
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CH=os.path.join(ROOT,'Assets','Game','Resources','Art','characters')
SRC=os.path.join(CH,'player')
def recolor_rgb(rgb, mode):
    if mode=='mirror':
        rgb2=np.zeros_like(rgb)
        rgb2[...,0]=np.clip(rgb[...,0]*0.55+rgb[...,2]*0.25,0,1)
        rgb2[...,1]=np.clip(rgb[...,1]*0.88+rgb[...,2]*0.18,0,1)
        rgb2[...,2]=np.clip(rgb[...,2]*1.25+rgb[...,1]*0.10+0.08,0,1)
        lum=rgb.mean(2,keepdims=True); rgb2=np.clip(rgb2*0.72+lum*0.28+0.06,0,1)
    elif mode=='shadow':
        rgb2=rgb*0.42; rgb2[...,0]*=1.12; rgb2[...,2]*=1.22; rgb2[...,1]*=0.9; rgb2=np.clip(rgb2,0,1)
    else: rgb2=rgb
    return rgb2
for dst,mode in [('mirror','mirror'),('boss_shadow','shadow')]:
    od=os.path.join(CH,dst,'poses'); os.makedirs(od,exist_ok=True)
    # body.png == idle pose
    srcs=[('body.png',None)] + [('poses/'+n+'.png', n) for n in ('idle','run1','run2','jump','attack_windup','attack_strike','hit','death')]
    for rel,nm in srcs:
        p=os.path.join(SRC,rel); im=Image.open(p).convert('RGBA'); arr=np.asarray(im).astype(np.float32)/255.0
        a=arr[...,3:]; rgb=recolor_rgb(arr[...,:3],mode); out=np.concatenate([rgb,a],axis=2)
        out=np.clip(out*255,0,255).astype(np.uint8); dstp=os.path.join(od if nm else os.path.join(CH,dst), nm+'.png' if nm else 'body.png')
        os.makedirs(os.path.dirname(dstp),exist_ok=True); Image.fromarray(out,'RGBA').save(dstp,optimize=True)
    print('recolored',dst)
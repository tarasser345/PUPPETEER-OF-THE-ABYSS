#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Trim Blender pose renders into pivot-aligned sprites under characters/<id>/poses/."""
import os, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TMP=os.path.join(ROOT,'Tools','art_redesign','blender','tmp')
CH=os.path.join(ROOT,'Assets','Game','Resources','Art','characters')
PREV=os.path.join(ROOT,'Tools','art_redesign','preview')
BOSSS=['boss_black','boss_bonnie','boss_director','boss_puppeteer','boss_richter','boss_usher']
ENEMIES=['chandelier','clown','conductor','executioner','guard','judge','juggler','porter','strongman','trainee','usher','violinist','warden','workshop_apprentice','workshop_doll']
POSES=['run1','run2','jump','attack_windup','attack_strike','hit','death']
def trim(cid,pose):
    im=Image.open(os.path.join(TMP,cid+'_'+pose+'.png')).convert('RGBA'); arr=np.asarray(im); S=im.width; a=arr[...,3]
    ys,xs=np.where(a>8)
    if len(xs)==0: raise RuntimeError('empty '+cid+'_'+pose)
    warn=[]
    if xs.min()<=2 or xs.max()>=S-3 or ys.min()<=2 or ys.max()>=S-3: warn.append('TOUCHES_BORDER')
    cx=S//2; half=max(cx-int(xs.min())+4, int(xs.max())-cx+4)
    top=max(0,int(ys.min())-2); bot=min(S,int(ys.max())+2)
    w=2*half; h=bot-top; out=np.zeros((h,w,4),np.uint8)
    xoff=half-cx; sx0=max(0,-xoff); dx0=max(0,xoff); ln=min(S-sx0,w-dx0)
    if ln>0: out[:,dx0:dx0+ln]=arr[top:bot,sx0:sx0+ln]
    od=os.path.join(CH,cid,'poses'); os.makedirs(od,exist_ok=True)
    Image.fromarray(out,'RGBA').save(os.path.join(od,pose+'.png'),optimize=True)
    return w,h,warn
def load_thumb(cid,pose,size):
    im=Image.open(os.path.join(CH,cid,'poses',pose+'.png')).convert('RGBA'); im.thumbnail((size,size),Image.Resampling.LANCZOS); return im
def sheet(chars,path,cell=200):
    head=cell*1.25; rh=cell+26; cols=len(POSES); W=int(cols*head); H=int(len(chars)*rh+30)
    sh=Image.new('RGB',(W,H),(24,21,28)); d=ImageDraw.Draw(sh)
    try: f=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',15); fb=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',17)
    except Exception: f=fb=ImageFont.load_default()
    for i,p in enumerate(POSES): d.text((int(i*head+8),4),p,fill=(244,226,180),font=fb)
    for r,cid in enumerate(chars):
        y=30+r*rh; d.text((4,y+rh//2),cid,fill=(230,210,170),font=f)
        for i,p in enumerate(POSES):
            t=load_thumb(cid,p,cell); sh.paste(t,(int(i*head+(head-t.width)//2), y+(cell-t.height)//2),t)
    sh.save(path,quality=90); print('sheet',path,sh.size)
def main():
    warn=[]
    for cid in BOSSS+ENEMIES:
        for p in POSES:
            w,h,warnlist=trim(cid,p)
            if warnlist: warn.append((cid,p,w,h))
    print('trimmed', (len(BOSSS)+len(ENEMIES))*len(POSES), 'warnings', warn[:20])
    sheet(BOSSS, os.path.join(PREV,'poses_bosses_sheet.jpg'), 190)
    sheet(ENEMIES[:5], os.path.join(PREV,'poses_enemies_1_sheet.jpg'), 170)
    sheet(ENEMIES[5:10], os.path.join(PREV,'poses_enemies_2_sheet.jpg'), 170)
    sheet(ENEMIES[10:], os.path.join(PREV,'poses_enemies_3_sheet.jpg'), 170)
if __name__=='__main__': main()
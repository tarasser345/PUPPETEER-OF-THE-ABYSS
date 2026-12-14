"""Verify new 16:9 backdrops and bounded-parallax math (read-only).
Run: python Tools/art_redesign/notes/verify_backdrop_math.py
Exit 0 when all present backgrounds are valid; prints which level ids are missing."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
ART = os.path.join(ROOT, "Assets", "Game", "Resources", "Art", "env")
LEVELS = {
 "tutorial": (108,20,6.8), "arena": (84,22,7.4), "foyer": (140,20,7.4),
 "opera": (160,22,7.8), "circus": (150,20,7.6), "trial": (64,18,7.2),
 "workshop": (150,22,7.4), "ice": (160,24,7.6), "corridor": (120,20,7.2), "cabinet": (60,20,7.4),
}
OVERSCAN=1.10; SHIFT_X=0.60; SHIFT_Y=0.55; MAX_X=0.80; MAX_Y=0.50
def main():
    try:
        from PIL import Image
    except Exception as e:
        print("Pillow required:", e); return 2
    bad=[]; missing=[]
    print("id        size        ratio   mx     my     dxMax  dyMax  status")
    for lid,(w,h,s) in LEVELS.items():
        p=os.path.join(ART,"bg_%s.png"%lid)
        if not os.path.exists(p): missing.append(lid); print("%-9s MISSING bg_%s.png"%(lid,lid)); continue
        im=Image.open(p); iw,ih=im.size; ratio=iw/ih
        vh=2*s; vw=vh*16/9
        bgw=vw*OVERSCAN; bgh=vh*OVERSCAN   # 16:9 plate at cover scale on 16:9 view
        mx=(bgw-vw)/2; my=(bgh-vh)/2
        dx=min(MAX_X,SHIFT_X*mx); dy=min(MAX_Y,SHIFT_Y*my)
        ok = abs(ratio-16/9)<0.002 and dx<=mx and dy<=my and iw>=2048 and ih>=1152
        print("%-9s %4dx%-4d %.3f  %.3f  %.3f  %.3f  %.3f  %s"%(lid,iw,ih,ratio,mx,my,dx,dy,"OK" if ok else "BAD"))
        if not ok: bad.append(lid)
    if missing: print("Missing (%d/10): %s"%(len(missing),", ".join(missing)))
    if bad: print("BAD:", ", ".join(bad)); return 1
    print("OK: present backdrops valid; missing=%d (legacy fallback allowed)"%len(missing))
    return 0
if __name__=="__main__": sys.exit(main())
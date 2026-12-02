import sys, os
sys.path.insert(0, r"E:\PUPPETEERS OF THE ABYSS\Tools\staging\costumes")
from PIL import Image, ImageDraw
import costume_lib as L
D = r"E:\PUPPETEERS OF THE ABYSS\Tools\staging\costumes"
cid = sys.argv[1] if len(sys.argv) > 1 else "boss_usher"
parts = ["torso","arm_upper","arm_lower","leg_upper","leg_lower","foot"]
parts += [p for p in ["scarf"] if os.path.exists(os.path.join(D,cid,p+".png"))]
ims = [Image.open(os.path.join(D,cid,p+".png")).convert("RGBA") for p in parts]
sc = 2
pad=8
w = max(i.width for i in ims)*sc; h = max(i.height for i in ims)*sc
cols=4; rows=(len(ims)+cols-1)//cols
sheet = Image.new("RGBA",(cols*(w+pad)+pad, rows*(h+pad)+pad),(60,62,72,255))
for i,im in enumerate(ims):
    im2 = im.resize((im.width*sc, im.height*sc), Image.LANCZOS)
    x = pad+(i%cols)*(w+pad)+(w-im2.width)//2
    y = pad+(i//cols)*(h+pad)+(h-im2.height)//2
    sheet.alpha_composite(im2,(x,y))
sheet.save(os.path.join(D,"_scratch",cid+"_parts_zoom.png"))
print("ok", cid)

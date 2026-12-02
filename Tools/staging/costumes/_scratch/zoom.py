from PIL import Image
import os
SRC = r"E:\PUPPETEERS OF THE ABYSS\Assets\Game\Resources\Art\player"
OUT = r"E:\PUPPETEERS OF THE ABYSS\Tools\staging\costumes\_scratch"
for name, sc in [("torso.png",3),("arm_upper.png",4),("arm_lower.png",4),("leg_upper.png",4),("leg_lower.png",4),("foot.png",6),("scarf.png",2)]:
    im = Image.open(os.path.join(SRC,name)).convert("RGBA")
    bg = Image.new("RGBA", im.size, (60,60,70,255))
    bg.alpha_composite(im)
    bg = bg.resize((im.width*sc, im.height*sc), Image.NEAREST)
    bg.save(os.path.join(OUT, "zoom_"+name))
    print(name, im.size)

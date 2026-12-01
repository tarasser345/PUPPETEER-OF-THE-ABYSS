# -*- coding: utf-8 -*-
import os, sys, math
sys.path.insert(0, os.path.dirname(__file__))
import make_art as A
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageOps

OUT = A.OUT
W, H = 1920, 1080
img = Image.new("RGBA", (W, H), (10, 11, 15, 255))
# far theatre
A.draw_backdrop(img, 0.38, 1.2)
# heavy side curtains
A.draw_curtain_side(img, "left", 340, 0.5)
A.draw_curtain_side(img, "right", 340, 0.5)
# stage floor
A.draw_floor(img, 920)
# spotlights
img = A.screen_glow(img, (1200, 30), 950, (255, 205, 140), 80)
img = A.screen_glow(img, (860, 140), 420, (255, 190, 110), 45)
# subtle light cones on their own layer
cones = Image.new("RGBA", (W, H), (0, 0, 0, 0))
cd = ImageDraw.Draw(cones)
cd.polygon([(1080, 0), (1190, 0), (1540, 920), (1160, 920)], fill=(255, 205, 150, 12))
cd.polygon([(840, 0), (920, 0), (1050, 920), (820, 920)], fill=(255, 205, 150, 8))
cones = cones.filter(ImageFilter.GaussianBlur(28))
img = Image.alpha_composite(img, cones)
# hanging ropes
for x in (690, 760, 1260, 1330):
    rope = A.load("env/rope.png").resize((12, 620), Image.LANCZOS)
    rope = A.tint(rope, (130, 108, 82)); rope.putalpha(70)
    img.alpha_composite(rope, (x, 0))
# dust
img = A.dust(img, 220, (0, 0, W, 1000), (255, 225, 180), 70)
# empty stage: one lone sword planted at right
blade = A.load("player/blade.png").resize((165, 660), Image.LANCZOS)
blade = blade.rotate(180, expand=True, resample=Image.BICUBIC)
img.alpha_composite(blade, (1545, 420))

# foreground vignette + grain
img = A.draw_vignette(img, 200)
img = Image.alpha_composite(img, A.grain((W, H), 12, 24))
img.convert("RGB").save(os.path.join(OUT, "title_bg.png"), quality=95)
print("title_bg")

# -*- coding: utf-8 -*-
"""Builds atmospheric gameplay stills and textures for the PUPPETEERS deck.
All imagery is composed from the project's own art assets (Assets/Game/Resources/Art).
"""
import math, random, os
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageEnhance, ImageOps

ROOT = r"D:\PUPPETEERS OF THE ABYSS"
ART = os.path.join(ROOT, "Assets", "Game", "Resources", "Art")
OUT = os.path.join(ROOT, "Presentation", "art")
os.makedirs(OUT, exist_ok=True)
R = random.Random(11)

INK = (10, 12, 16)
DEEP = (18, 22, 31)
SLATE = (28, 36, 49)
WINE = (110, 36, 48)
GOLD = (176, 138, 62)
AMBER = (224, 164, 92)
CANDLE = (255, 227, 176)
BONE = (217, 205, 184)
PORCELAIN = (239, 230, 214)


def load(rel):
    return Image.open(os.path.join(ART, rel)).convert("RGBA")


def scaled(img, k):
    if k == 1:
        return img
    return img.resize((max(1, int(img.width * k)), max(1, int(img.height * k))), Image.LANCZOS)


def tint(img, color):
    r, g, b, a = img.split()
    if max(color) <= 1.5:
        color = tuple(int(c * 255) for c in color)
    else:
        color = tuple(int(c) for c in color)
    solid = Image.new("RGBA", img.size, color + (255,))
    rgb = ImageChops.multiply(img.convert("RGB"), solid.convert("RGB"))
    out = rgb.convert("RGBA")
    out.putalpha(a)
    return out


def screen_glow(base, center, radius, color, alpha=120, blend="screen"):
    """Soft radial glow painted additively-ish onto base."""
    w = h = int(radius * 2)
    g = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(g)
    for i in range(18, 0, -1):
        rr = radius * i / 18.0
        a = int(alpha * (1 - i / 19.0) ** 2)
        d.ellipse((radius - rr, radius - rr, radius + rr, radius + rr), fill=a)
    g = g.filter(ImageFilter.GaussianBlur(radius * 0.12))
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    col = Image.new("RGBA", (w, h), color + (255,))
    layer.paste(col, (int(center[0] - radius), int(center[1] - radius)), g)
    if blend == "add":
        return ImageChops.add(base, layer)
    return Image.alpha_composite(base, layer)


def radial(size, color, alpha=80):
    w, h = size
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    for i in range(20, 0, -1):
        a = int(alpha * (1 - i / 21.0) ** 2)
        d.ellipse((w / 2 - w * i / 40, h / 2 - h * i / 40, w / 2 + w * i / 40, h / 2 + h * i / 40), fill=a)
    m = m.filter(ImageFilter.GaussianBlur(w * 0.06))
    layer = Image.new("RGBA", size, color + (255,))
    layer.putalpha(m)
    return layer


def vgrad(size, top, bottom):
    w, h = size
    img = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        img.putpixel((0, y), tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return img.resize((w, h), Image.BILINEAR)


def cover(img, size):
    w, h = size
    s = max(w / img.width, h / img.height)
    im = img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.LANCZOS)
    x = (im.width - w) // 2
    y = (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def tile(img, size):
    w, h = size
    out = Image.new("RGBA", size)
    for y in range(0, h, img.height):
        for x in range(0, w, img.width):
            out.paste(img, (x, y))
    return out


def grain(size, amount=14, alpha=26):
    w, h = size
    n = Image.effect_noise((w, h), amount).convert("L")
    n = Image.merge("RGBA", (n, n, n, n.point(lambda v: min(alpha, v // 3))))
    return n


def vignette(size, strength=180):
    w, h = size
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    d.ellipse((-w * 0.18, -h * 0.22, w * 1.18, h * 1.22), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(w * 0.09))
    m = m.point(lambda v: int((255 - v) * strength / 255))
    return Image.merge("RGBA", (Image.new("L", (w, h), 0),) * 3 + (m,))


def dust(img, n=130, area=None, color=(255, 220, 170), vmax=70):
    w, h = img.size
    x0, y0, x1, y1 = area or (0, 0, w, h)
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(n):
        x = R.uniform(x0, x1); y = R.uniform(y0, y1)
        r = R.uniform(0.6, 2.3)
        a = int(R.uniform(10, vmax))
        d.ellipse((x - r, y - r, x + r, y + r), fill=color + (a,))
    return Image.alpha_composite(img, layer.filter(ImageFilter.GaussianBlur(0.4)))


def paste_screen(base, sprite, pos, tintc=None, alpha=255):
    """Additive-ish placement for FX textures that carry an opaque black background."""
    if tintc is not None:
        sprite = tint(sprite, tintc)
    if alpha != 255:
        a = sprite.split()[3].point(lambda v: v * alpha // 255)
        sprite = sprite.copy(); sprite.putalpha(a)
    scr = ImageChops.screen(base.convert("RGB"), sprite.convert("RGB"))
    base.paste(scr, (int(pos[0]), int(pos[1])), sprite.split()[3])


def paste_pivot(canvas, sprite, pivot, target, angle=0.0, flip=False, tintc=None, alpha=255):
    """Paste sprite so that its pivot lands on target; rotates around pivot."""
    if flip:
        sprite = ImageOps.mirror(sprite)
        pivot = (sprite.width - pivot[0], pivot[1])
    if tintc is not None:
        sprite = tint(sprite, tintc)
    if alpha != 255:
        a = sprite.split()[3].point(lambda v: v * alpha // 255)
        sprite = sprite.copy(); sprite.putalpha(a)
    if abs(angle) > 0.05:
        rot = sprite.rotate(angle, resample=Image.BICUBIC, expand=True)
        cx, cy = sprite.width / 2, sprite.height / 2
        vx, vy = pivot[0] - cx, pivot[1] - cy
        a = math.radians(angle)
        rx = math.cos(a) * vx + math.sin(a) * vy
        ry = -math.sin(a) * vx + math.cos(a) * vy
        px = rot.width / 2 + rx
        py = rot.height / 2 + ry
    else:
        rot = sprite
        px, py = pivot
    canvas.alpha_composite(rot, (int(target[0] - px), int(target[1] - py)))


# ---------------------------------------------------------------- puppet rig

class Rig:
    """2D marionette built on the same pivots as PuppetRig.cs."""
    def __init__(self, k=0.55, tintc=None, weapon=True, scarf=True):
        self.k = k
        self.tintc = tintc
        self.weapon = weapon
        self.scarf = scarf
        self.head = load("player/head.png")
        self.torso = load("player/torso.png")
        self.arm_u = load("player/arm_upper.png")
        self.arm_l = load("player/arm_lower.png")
        self.leg_u = load("player/leg_upper.png")
        self.leg_l = load("player/leg_lower.png")
        self.foot = load("player/foot.png")
        self.scarf_img = load("player/scarf.png")
        self.blade = load("player/blade.png")

    def draw(self, canvas, pos, facing=1, torso_lean=0, head_tilt=0,
             shoulder_far=8, elbow_far=12, shoulder_near=-6, elbow_near=14,
             hip_far=4, knee_far=2, hip_near=-4, knee_near=-2,
             blade_angle=118, scarf_angle=8, alpha=255, enemy=False,
             custom_head=None):
        k = self.k
        U = 256 * k
        x, y = pos
        y -= 0.98 * U  # pos is the character's feet; rig origin is the hips
        f = facing
        torso_pos = (x, y)

        # a faint halo separates the dark torso from the dark stage
        canvas.alpha_composite(radial((int(360 * k), int(300 * k)), (255, 198, 130), 55),
                               (int(x - 180 * k), int(y - 215 * k)))

        # legs behind the torso
        for side, hp_ang, kn_ang in ((-1, hip_far, knee_far), (1, hip_near, knee_near)):
            hx = 0.12 * side
            hp = (torso_pos[0] + hx * U * f, torso_pos[1])
            paste_pivot(canvas, scaled(self.leg_u, k), (self.leg_u.width * 0.5 * k, 0), hp,
                        angle=hp_ang * f, flip=(f < 0), tintc=self.tintc, alpha=alpha)
            a = math.radians(hp_ang)
            kp = (hp[0] + math.sin(a) * 0.5625 * U, hp[1] + math.cos(a) * 0.5625 * U)
            paste_pivot(canvas, scaled(self.leg_l, k), (self.leg_l.width * 0.5 * k, 0), kp,
                        angle=kn_ang * f, flip=(f < 0), tintc=self.tintc, alpha=alpha)
            a2 = math.radians(kn_ang)
            ap = (kp[0] + math.sin(a2) * 0.5 * U, kp[1] + math.cos(a2) * 0.5 * U)
            paste_pivot(canvas, scaled(self.foot, k), (0.35 * self.foot.width * k, 0.7 * self.foot.height * k), ap,
                        angle=0, flip=(f < 0), tintc=self.tintc, alpha=alpha)

        # cloak behind the body
        if self.scarf:
            paste_pivot(canvas, scaled(self.scarf_img, k),
                        (0.06 * self.scarf_img.width * k, 0.55 * self.scarf_img.height * k),
                        (torso_pos[0] + 0.02 * U * f, torso_pos[1] - 0.74 * U), angle=-scarf_angle * f,
                        flip=(f > 0), tintc=self.tintc, alpha=alpha)

        # torso
        paste_pivot(canvas, scaled(self.torso, k), (80 * k, 0), torso_pos,
                    angle=-torso_lean * f, flip=(f < 0), tintc=self.tintc, alpha=alpha)
        # neck, rotated with the torso
        lean = math.radians(-torso_lean * f)
        nx = -0.74 * math.sin(lean)
        ny = 0.74 * math.cos(lean)
        neck = (torso_pos[0] + nx * U, torso_pos[1] - ny * U)
        # head
        head_img = custom_head if custom_head is not None else self.head
        hk = k * (0.60 if custom_head is not None else 1.0)
        paste_pivot(canvas, scaled(head_img, hk), (head_img.width * 0.5 * hk, 0), neck,
                    angle=(-head_tilt * f), flip=(f < 0), tintc=self.tintc if custom_head is None else None,
                    alpha=alpha)
        # arms: far arm, then near arm with the blade
        for side, sh, el in ((-1, shoulder_far, elbow_far), (1, shoulder_near, elbow_near)):
            sx = 0.24 * side
            rx = sx * math.cos(lean) - 0.64 * math.sin(lean)
            ry = sx * math.sin(lean) + 0.64 * math.cos(lean)
            sp = (torso_pos[0] + rx * U * f, torso_pos[1] - ry * U)
            sh_ang = sh * f
            paste_pivot(canvas, scaled(self.arm_u, k), (self.arm_u.width * 0.5 * k, 0), sp,
                        angle=sh_ang, flip=(f < 0), tintc=self.tintc, alpha=alpha)
            a = math.radians(sh_ang)
            ep = (sp[0] + math.sin(a) * 0.5 * U, sp[1] + math.cos(a) * 0.5 * U)
            el_ang = el * f
            paste_pivot(canvas, scaled(self.arm_l, k), (self.arm_l.width * 0.5 * k, 0), ep,
                        angle=el_ang, flip=(f < 0), tintc=self.tintc, alpha=alpha)
            if side == 1 and self.weapon:
                a2 = math.radians(el_ang)
                hp = (ep[0] + math.sin(a2) * 0.4375 * U, ep[1] + math.cos(a2) * 0.4375 * U)
                paste_pivot(canvas, scaled(self.blade, k), (self.blade.width * 0.5 * k, 0), hp,
                            angle=-blade_angle * f, flip=(f < 0), tintc=None, alpha=alpha)


def enemy_head(kind="grunt"):
    """Hand-painted cracked mask for enemy puppets."""
    W = H = 220
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if kind == "exec":
        d.ellipse((30, 8, 190, 212), fill=(96, 84, 80, 255), outline=(24, 20, 20, 255), width=6)
        d.polygon([(35, 70), (18, 50), (40, 52)], fill=(70, 60, 58, 255))
        d.polygon([(185, 70), (202, 50), (180, 52)], fill=(70, 60, 58, 255))
    else:
        d.ellipse((32, 22, 188, 204), fill=(110, 96, 90, 255), outline=(24, 20, 20, 255), width=6)
    # cracks
    cracks = [[(110, 22), (118, 70), (100, 92), (112, 124)],
              [(170, 60), (160, 96), (174, 126), (166, 160)]]
    for c in cracks:
        d.line(c, fill=(30, 24, 22, 255), width=3)
    # eyes
    for ex in (82, 148):
        d.ellipse((ex - 20, 92, ex + 20, 138), fill=(20, 16, 14, 255))
        d.ellipse((ex - 7, 110, ex + 7, 124), fill=(255, 199, 92, 255))
        d.ellipse((ex - 3, 113, ex + 3, 121), fill=(255, 240, 190, 255))
    # stitched mouth
    d.arc((72, 140, 150, 190), 15, 165, fill=(30, 24, 22, 255), width=4)
    for i in range(5):
        xx = 84 + i * 15
        d.line((xx, 156, xx + 2, 172), fill=(30, 24, 22, 255), width=2)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for ex in (82, 148):
        for rr in range(28, 0, -2):
            gd.ellipse((ex - rr, 115 - rr * .75, ex + rr, 115 + rr * .75), fill=(255, 180, 70, max(1, int(26 * (1 - rr / 30)))))
    glow = glow.filter(ImageFilter.GaussianBlur(5))
    return Image.alpha_composite(glow, im)


# ---------------------------------------------------------------- props

def draw_backdrop(img, dark=0.55, blur=1.0):
    bg = cover(load("env/backdrop.png"), img.size)
    bg = ImageEnhance.Brightness(bg).enhance(dark)
    bg = ImageEnhance.Color(bg).enhance(0.95)
    if blur:
        bg = bg.filter(ImageFilter.GaussianBlur(blur))
    img.alpha_composite(bg)


def draw_curtain_side(img, side="left", width=300, dark=0.55):
    cur = load("env/curtain.png")
    s = img.height / cur.height * 1.15
    cur = cur.resize((int(cur.width * s), int(img.height * 1.15)), Image.LANCZOS)
    cur = cur.crop((0, 0, width, img.height))
    if side == "right":
        cur = ImageOps.mirror(cur)
    cur = tint(cur, (int(90 * dark), int(90 * dark), int(90 * dark)))
    img.alpha_composite(cur, (0 if side == "left" else img.width - width, 0))


def draw_floor(img, y=900, h=None, tintc=(0.44, 0.48, 0.58)):
    h = h or img.height - y
    # procedural dark stone: quieter than the wall texture, still hand-painted
    fl = vgrad((img.width, h), (30, 34, 44), (11, 13, 18)).convert("RGBA")
    d = ImageDraw.Draw(fl, "RGBA")
    for _ in range(420):
        x = R.uniform(0, img.width); yy = R.uniform(0, h)
        ln = R.uniform(10, 80)
        d.line((x, yy, x + ln, yy + R.uniform(-2, 2)), fill=(180, 170, 150, R.randint(3, 10)), width=1)
    for _ in range(26):
        x = R.uniform(0, img.width); yy = R.uniform(0, h)
        d.ellipse((x, yy, x + R.uniform(20, 90), yy + R.uniform(8, 30)), fill=(90, 32, 40, R.randint(6, 14)))
    # vertical stone joints
    for x in range(-40, img.width + 80, 180):
        d.line((x, y, x + 40, img.height), fill=(8, 10, 14, 80), width=3)
    img.alpha_composite(fl, (0, y))
    # floor line
    d = ImageDraw.Draw(img)
    d.line([(0, y), (img.width, y)], fill=(24, 20, 18, 230), width=5)
    # planks top
    plank = load("env/plank.png")
    s = 160 / plank.width
    plank = plank.resize((int(plank.width * s), int(plank.height * s)), Image.LANCZOS)
    plank = tint(plank, (190, 175, 155))
    pl = tile(plank, (img.width, 34))
    img.alpha_composite(pl, (0, y - 22))


def draw_vignette(img, strength=190):
    v = vignette(img.size, strength)
    return Image.alpha_composite(img, v)


def shade(img, color=(10, 12, 16), alpha=60):
    layer = Image.new("RGBA", img.size, color + (alpha,))
    return Image.alpha_composite(img, layer)


def heart_row(img, pips=(4, 4, 4, 2, 1), x=64, y=52, size=92, gap=100):
    d = ImageDraw.Draw(img)
    for i, p in enumerate(pips):
        h = load(f"ui/heart_{p}.png").resize((size, size), Image.LANCZOS)
        # drop shadow
        sh = Image.new("RGBA", (size + 16, size + 16), (0, 0, 0, 0))
        sh.paste(Image.new("RGBA", (size, size), (0, 0, 0, 150)), (8, 8))
        sh = sh.filter(ImageFilter.GaussianBlur(5))
        img.alpha_composite(sh, (x + i * gap - 8, y - 8))
        img.alpha_composite(h, (x + i * gap, y))
    d.line((x - 4, y + size + 8, x + 4 * gap + size, y + size + 8), fill=(150, 116, 54, 80), width=2)


def prompt_plate(img, text, y=940, width=620, font_size=30):
    from PIL import ImageFont
    fr = load("ui/frame.png").resize((width, 112), Image.LANCZOS)
    x = (img.width - width) // 2
    img.alpha_composite(fr, (x, y))
    f = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", font_size)
    d = ImageDraw.Draw(img)
    bbox = d.textbbox((0, 0), text, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text((x + (width - tw) / 2, y + 56 - th / 2 - 4), text, font=f, fill=(255, 227, 176, 245))


def hud_text(img, text, pos, size=22, color=(220, 208, 188, 150), font="segoeui.ttf", anchor="mm"):
    from PIL import ImageFont
    f = ImageFont.truetype(os.path.join(r"C:\Windows\Fonts", font), size)
    d = ImageDraw.Draw(img)
    d.text(pos, text, font=f, fill=color, anchor=anchor)


def level_title(img, text, sub=""):
    from PIL import ImageFont
    f = ImageFont.truetype(r"C:\Windows\Fonts\georgia.ttf", 46)
    f2 = ImageFont.truetype(r"C:\Windows\Fonts\georgia.ttf", 20)
    d = ImageDraw.Draw(img)
    d.text((img.width / 2 + 2, 92 + 2), text, font=f, fill=(0, 0, 0, 160), anchor="ma")
    d.text((img.width / 2, 92), text, font=f, fill=(232, 220, 200, 225), anchor="ma")
    if sub:
        d.text((img.width / 2, 150), sub, font=f2, fill=(190, 155, 95, 180), anchor="ma")


def heat_haze(img):
    """Painterly warm/cool grade and slight diffusion."""
    blur = img.filter(ImageFilter.GaussianBlur(1.2))
    img = Image.blend(img, blur, 0.18)
    r, g, b, a = img.split()
    r = r.point(lambda v: min(255, int(v * 1.04 + 2)))
    b = b.point(lambda v: min(255, int(v * 0.98)))
    img = Image.merge("RGBA", (r, g, b, a))
    return Image.alpha_composite(img, grain(img.size, 10, 20))


# ---------------------------------------------------------------- scenes

def make_tutorial():
    W, H = 1920, 1080
    img = Image.new("RGBA", (W, H), DEEP + (255,))
    # back wall / backstage
    wall = load("env/wall.png")
    wall = tint(wall, (0.36, 0.41, 0.5))
    wall = wall.resize((320, 320), Image.LANCZOS)
    img.alpha_composite(tile(wall, (W, H)))
    # huge curtain backdrop right
    cur = load("env/curtain.png")
    cur = cur.resize((700, 1400), Image.LANCZOS)
    cur = tint(cur, (0.62, 0.56, 0.58))
    img.alpha_composite(cur, (1180, -120))
    draw_curtain_side(img, "left", 250, 0.35)
    # arch of backdrop faint top
    bd = cover(load("env/backdrop.png"), (W, H))
    bd = ImageEnhance.Brightness(bd).enhance(0.22)
    bd = bd.filter(ImageFilter.GaussianBlur(3))
    img.alpha_composite(bd)
    # spotlights
    img = screen_glow(img, (700, 100), 700, (255, 200, 130), 55)
    img = screen_glow(img, (1500, 160), 520, (255, 190, 120), 40)
    draw_floor(img, 900)
    # platform right
    for x0, w in ((1120, 430),):
        p = load("env/plank.png").resize((w, 44), Image.LANCZOS)
        p = tint(p, (205, 190, 170))
        img.alpha_composite(p, (x0, 700))
        sh = Image.new("RGBA", (w + 40, 60), (0, 0, 0, 0))
        sh.paste(Image.new("RGBA", (w, 20), (0, 0, 0, 120)), (20, 20))
        sh = sh.filter(ImageFilter.GaussianBlur(10))
        img.alpha_composite(sh, (x0 - 20, 730))
    # lantern checkpoint left
    lan = load("env/lantern.png").resize((130, 195), Image.LANCZOS)
    img.alpha_composite(lan, (150, 705))
    img = screen_glow(img, (215, 780), 220, (255, 190, 100), 100)
    # door far right
    door = load("env/door.png").resize((245, 367), Image.LANCZOS)
    img.alpha_composite(door, (1520, 531))
    # hanging ropes
    for rx in (420, 980, 1320):
        rope = load("env/rope.png").resize((13, 640), Image.LANCZOS)
        rope = tint(rope, (120, 100, 82))
        rope.putalpha(110)
        img.alpha_composite(rope, (rx, 0))
    # dust
    img = dust(img, 180, (0, 0, W, 900), (255, 224, 180), 60)
    # player
    rig = Rig(k=0.57)
    rig.draw(img, (500, 900), facing=1, torso_lean=1, head_tilt=0,
             shoulder_far=6, elbow_far=12, shoulder_near=-4, elbow_near=16,
             hip_far=5, knee_far=2, hip_near=-5, knee_near=-3, blade_angle=18, scarf_angle=20)
    # puppet strings
    d = ImageDraw.Draw(img)
    for sx in (490, 508):
        pts = [(sx, 0), (sx - 4, 240), (sx + 2, 430)]
        d.line(pts, fill=(196, 158, 96, 42), width=2)
    # dummy in background
    dum = Rig(k=0.35, tintc=(0.62, 0.55, 0.5), weapon=False)
    dum.draw(img, (1370, 700), facing=-1, torso_lean=0, head_tilt=-4,
             shoulder_far=10, elbow_far=6, shoulder_near=-10, elbow_near=6,
             hip_far=2, knee_far=1, hip_near=-2, knee_near=-1, scarf_angle=0)
    # title & hud
    level_title(img, "ЗА КУЛИСАМИ", "АКТ I · ПЫЛЬ И НИТИ")
    heart_row(img, (4, 4, 4, 3, 2), x=70, y=58, size=88, gap=96)
    prompt_plate(img, "A / D — идти вперёд и назад", y=930, width=640, font_size=28)
    hud_text(img, "A/D — идти   ·   SPACE — прыжок   ·   J — удар   ·   K — сильный удар   ·   L — парирование   ·   SHIFT — уклонение",
             (W / 2, H - 28), 18, (210, 198, 180, 120))
    img = heat_haze(img)
    img = draw_vignette(img, 170)
    img.convert("RGB").save(os.path.join(OUT, "shot_tutorial.png"), quality=95)
    print("tutorial", img.size)


def make_combat():
    W, H = 1920, 1080
    img = Image.new("RGBA", (W, H), DEEP + (255,))
    draw_backdrop(img, 0.5, 1.2)
    # side curtains
    draw_curtain_side(img, "left", 260, 0.55)
    draw_curtain_side(img, "right", 230, 0.5)
    img = screen_glow(img, (880, 0), 800, (255, 205, 135), 90)
    draw_floor(img, 880)
    # seats hint
    seats = load("env/seats.png").resize((1100, 275), Image.LANCZOS)
    seats = tint(seats, (0.28, 0.3, 0.36)); seats.putalpha(160)
    img.alpha_composite(seats, (760, 690))
    # dust
    img = dust(img, 220, (0, 0, W, 880), (255, 220, 170), 65)
    # enemy 1 (grunt) left of player, in windup
    rig_e = Rig(k=0.55, tintc=(0.52, 0.44, 0.46), weapon=False, scarf=False)
    rig_e.draw(img, (560, 880), facing=1, torso_lean=8, head_tilt=-6,
               shoulder_far=-24, elbow_far=-40, shoulder_near=30, elbow_near=50,
               hip_far=10, knee_far=-8, hip_near=-10, knee_near=6, blade_angle=30, scarf_angle=-8,
               custom_head=enemy_head("grunt"))
    # player in heavy strike, facing right
    rig = Rig(k=0.58)
    rig.draw(img, (1080, 880), facing=1, torso_lean=14, head_tilt=-4,
             shoulder_far=-28, elbow_far=-14, shoulder_near=64, elbow_near=86,
             hip_far=14, knee_far=-4, hip_near=-12, knee_near=6, blade_angle=96, scarf_angle=22)
    # slash arc
    slash = load("fx/slash.png").resize((360, 360), Image.LANCZOS)
    paste_screen(img, slash, (1160, 420), (255, 220, 160), 235)
    # sparks + ring
    for i, (sx, sy, r, a) in enumerate([(1290, 600, 110, 220), (1340, 660, 70, 180), (1230, 540, 60, 160)]):
        sp = load("fx/spark.png").resize((r, r), Image.LANCZOS)
        paste_screen(img, sp, (sx - r // 2, sy - r // 2), (255, 225, 170), a)
    ring = load("fx/ring.png").resize((300, 300), Image.LANCZOS)
    paste_screen(img, ring, (1210, 470), None, 120)
    # executioner right, big
    rig_x = Rig(k=0.9, tintc=(0.36, 0.3, 0.32), weapon=True, scarf=False)
    rig_x.draw(img, (1570, 880), facing=-1, torso_lean=-6, head_tilt=3,
               shoulder_far=18, elbow_far=30, shoulder_near=-18, elbow_near=20,
               hip_far=4, knee_far=2, hip_near=-4, knee_near=-2, blade_angle=14, scarf_angle=4,
               custom_head=enemy_head("exec"))
    # popup
    hud_text(img, "ПАРИРОВАНО", (W / 2, 265), 76, (255, 227, 176, 240), "georgia.ttf")
    hud_text(img, "СБИТ РИТМ", (W / 2, 370), 28, (214, 170, 104, 200), "georgia.ttf")
    # HUD
    heart_row(img, (4, 4, 3, 2, 0), x=70, y=58, size=88, gap=96)
    prompt_plate(img, "L — парирование. Мгновение до удара — и сталь отскочит", y=930, width=820, font_size=27)
    hud_text(img, "A/D — идти   ·   SPACE — прыжок   ·   J — удар   ·   K — сильный удар   ·   L — парирование   ·   SHIFT — уклонение",
             (W / 2, H - 28), 18, (210, 198, 180, 120))
    level_title(img, "ПУСТАЯ СЦЕНА", "АКТ I · ПЫЛЬ И НИТИ")
    img = heat_haze(img)
    img = draw_vignette(img, 185)
    img.convert("RGB").save(os.path.join(OUT, "shot_combat.png"), quality=95)
    print("combat", img.size)


def make_movement():
    W, H = 1920, 1080
    img = Image.new("RGBA", (W, H), DEEP + (255,))
    # quiet backstage wall
    wall = load("env/wall.png").resize((360, 360), Image.LANCZOS)
    wall = tint(wall, (0.24, 0.29, 0.38)); wall.putalpha(120)
    img.alpha_composite(tile(wall, (W, H)))
    shade_l = Image.new("RGBA", (W, H), (6, 8, 12, 120))
    img.alpha_composite(shade_l)
    # vertical shaft sides
    for x0, x1 in ((0, 330), (1590, W)):
        side = vgrad((x1 - x0, H), (18, 21, 28), (8, 10, 14)).convert("RGBA")
        wl = load("env/wall.png").resize((240, 240), Image.LANCZOS)
        wl = tint(wl, (0.18, 0.22, 0.3)); wl.putalpha(130)
        side.alpha_composite(tile(wl, (x1 - x0, H)))
        img.alpha_composite(side, (x0, 0))
        d = ImageDraw.Draw(img)
        d.line([(x1 - 2, 0), (x1 - 2, H)], fill=(120, 96, 58, 60), width=3)
    draw_floor(img, 960)
    # platforms
    for x0, y0, w in ((360, 760, 280), (620, 480, 250), (1080, 700, 340)):
        p = load("env/plank.png").resize((w, 40), Image.LANCZOS)
        p = tint(p, (190, 175, 155))
        img.alpha_composite(p, (x0, y0))
    # wall jump player mid-air, back to the right wall
    rig = Rig(k=0.58)
    rig.draw(img, (1440, 590), facing=1, torso_lean=-9, head_tilt=5,
             shoulder_far=-38, elbow_far=-15, shoulder_near=42, elbow_near=58,
             hip_far=-18, knee_far=45, hip_near=24, knee_near=30, blade_angle=112, scarf_angle=-26)
    # afterimage silhouettes
    sil = load("player/silhouette.png").resize((200, 250), Image.LANCZOS)
    sil = tint(sil, (255, 190, 100)); sil.putalpha(50)
    img.alpha_composite(sil, (1260, 400))
    sil2 = tint(sil, (255, 190, 100)); sil2.putalpha(24)
    img.alpha_composite(sil2, (1160, 370))
    # wall impact dust/sparks
    for sx, sy, r in ((1510, 520, 150), (1490, 640, 90)):
        sp = load("fx/spark.png").resize((r, r), Image.LANCZOS)
        paste_screen(img, sp, (sx, sy), (255, 220, 160), 150)
    img = screen_glow(img, (1400, 80), 620, (255, 200, 130), 60)
    img = dust(img, 160, (330, 0, 1590, 900), (255, 224, 180), 55)
    hud_text(img, "SPACE — ОТСКОК ОТ СТЕНКИ", (W / 2, 190), 36, (255, 227, 176, 220), "georgia.ttf")
    hud_text(img, "держите направление к стене · прыжок возвращает импульс", (W / 2, 248), 24, (214, 198, 176, 160), "segoeui.ttf")
    heart_row(img, (4, 4, 4, 4, 3), x=70, y=58, size=88, gap=96)
    hud_text(img, "A/D — идти   ·   SPACE — прыжок   ·   J — удар   ·   K — сильный удар   ·   L — парирование   ·   SHIFT — уклонение",
             (W / 2, H - 28), 18, (210, 198, 180, 120))
    img = heat_haze(img)
    img = draw_vignette(img, 170)
    img.convert("RGB").save(os.path.join(OUT, "shot_movement.png"), quality=95)
    print("movement", img.size)


def make_arena():
    W, H = 1920, 1080
    img = Image.new("RGBA", (W, H), DEEP + (255,))
    draw_backdrop(img, 0.62, 0.6)
    draw_curtain_side(img, "left", 210, 0.6)
    draw_curtain_side(img, "right", 210, 0.6)
    img = screen_glow(img, (960, 60), 900, (255, 205, 140), 75)
    draw_floor(img, 900)
    # seats foreground silhouette
    seats = load("env/seats.png").resize((900, 225), Image.LANCZOS)
    seats = tint(seats, (0.16, 0.18, 0.22)); seats.putalpha(160)
    img.alpha_composite(seats, (0, 860))
    img = dust(img, 180, (0, 0, W, 900), (255, 220, 170), 55)
    # player small, centered left
    rig = Rig(k=0.5)
    rig.draw(img, (640, 900), facing=1, torso_lean=4, head_tilt=0,
             shoulder_far=4, elbow_far=14, shoulder_near=-4, elbow_near=16,
             hip_far=8, knee_far=-2, hip_near=-8, knee_near=2, blade_angle=18, scarf_angle=20)
    # three enemies across stage
    e1 = Rig(k=0.5, tintc=(0.5, 0.42, 0.44), weapon=False, scarf=False)
    e1.draw(img, (1060, 900), facing=-1, torso_lean=3, head_tilt=-3,
            shoulder_far=6, elbow_far=12, shoulder_near=-6, elbow_near=16,
            hip_far=3, knee_far=1, hip_near=-3, knee_near=-1, blade_angle=104, scarf_angle=4, custom_head=enemy_head("grunt"))
    e2 = Rig(k=0.56, tintc=(0.48, 0.4, 0.42), weapon=False, scarf=False)
    e2.draw(img, (1320, 900), facing=-1, torso_lean=6, head_tilt=-4,
            shoulder_far=10, elbow_far=18, shoulder_near=-8, elbow_near=20,
            hip_far=8, knee_far=-2, hip_near=-8, knee_near=2, blade_angle=100, scarf_angle=0, custom_head=enemy_head("grunt"))
    e3 = Rig(k=0.85, tintc=(0.34, 0.28, 0.3), weapon=True, scarf=False)
    e3.draw(img, (1650, 900), facing=-1, torso_lean=-3, head_tilt=2,
            shoulder_far=20, elbow_far=30, shoulder_near=-20, elbow_near=20,
            hip_far=4, knee_far=1, hip_near=-4, knee_near=-1, blade_angle=14, scarf_angle=0, custom_head=enemy_head("exec"))
    # pendulum
    d = ImageDraw.Draw(img)
    cx, cy = 250, 170
    d.line((cx, 0, cx, cy), fill=(160, 130, 82, 160), width=5)
    blade = load("player/blade.png").resize((80, 320), Image.LANCZOS)
    blade = blade.rotate(-24, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(blade, (cx - 40, cy - 20))
    # UI: boss bar? no. title + hearts
    heart_row(img, (4, 4, 4, 4, 4), x=70, y=58, size=88, gap=96)
    level_title(img, "ПУСТАЯ СЦЕНА", "АКТ I · ПЫЛЬ И НИТИ")
    prompt_plate(img, "E — открыть дверь на сцену", y=930, width=620, font_size=28)
    img = heat_haze(img)
    img = draw_vignette(img, 175)
    img.convert("RGB").save(os.path.join(OUT, "shot_arena.png"), quality=95)
    print("arena", img.size)


def make_textures():
    # dark paper background
    W, H = 1920, 1080
    img = vgrad((W, H), (26, 29, 35), (9, 10, 13)).convert("RGBA")
    # damask-like faint pattern via repeated ornament? use soft radial light and fibers
    img = screen_glow(img, (1530, 120), 900, (190, 145, 80), 22)
    img = screen_glow(img, (300, 900), 800, (90, 50, 60), 26)
    # fibers
    d = ImageDraw.Draw(img, "RGBA")
    for _ in range(900):
        x = R.uniform(0, W); y = R.uniform(0, H)
        ln = R.uniform(3, 28)
        a = R.randint(4, 14)
        d.line((x, y, x + ln, y + R.uniform(-1.5, 1.5)), fill=(220, 205, 180, a), width=1)
    img = Image.alpha_composite(img, grain((W, H), 16, 26))
    img = draw_vignette(img, 160)
    img.convert("RGB").save(os.path.join(OUT, "bg_dark.png"), quality=94)

    # curtain divider
    img = Image.new("RGBA", (W, H), (8, 8, 10, 255))
    cur = load("env/curtain.png")
    cur = cur.resize((1600, 2400), Image.LANCZOS)
    cur = cur.crop((0, 500, 1600, 1580))
    cur = tint(cur, (0.62, 0.52, 0.54))
    img.alpha_composite(cur, (160, 0))
    img = screen_glow(img, (1500, 150), 700, (255, 180, 100), 50)
    img = draw_vignette(img, 230)
    img = Image.alpha_composite(img, grain((W, H), 20, 30))
    img.convert("RGB").save(os.path.join(OUT, "bg_curtain.png"), quality=94)

    # act title with two curtains parting
    img = Image.new("RGBA", (W, H), (8, 8, 10, 255))
    left = load("env/curtain.png").resize((1000, 1800), Image.LANCZOS).crop((0, 300, 720, 1380))
    right = ImageOps.mirror(left)
    left = tint(left, (0.55, 0.45, 0.48)); right = tint(right, (0.5, 0.42, 0.46))
    img.alpha_composite(left, (-80, 0)); img.alpha_composite(right, (W - 640, 0))
    img = screen_glow(img, (W / 2, 500), 600, (255, 205, 140), 55)
    img = draw_vignette(img, 210)
    img = Image.alpha_composite(img, grain((W, H), 18, 28))
    img.convert("RGB").save(os.path.join(OUT, "bg_act.png"), quality=94)


def make_location_panels():
    def base():
        return Image.new("RGBA", (1000, 1250), (12, 13, 17, 255))

    # FOYER: door, lanterns, checkered floor, curtains
    img = base()
    wall = load("env/wall.png").resize((360, 360), Image.LANCZOS)
    wall = tint(wall, (0.38, 0.4, 0.46))
    img.alpha_composite(tile(wall, (1000, 800)), (0, 0))
    img = screen_glow(img, (500, 180), 500, (255, 195, 115), 70)
    door = load("env/door.png").resize((380, 570), Image.LANCZOS)
    img.alpha_composite(door, (310, 280))
    for x in (120, 780):
        lan = load("env/lantern.png").resize((120, 180), Image.LANCZOS)
        img.alpha_composite(lan, (x, 470))
        img = screen_glow(img, (x + 60, 540), 190, (255, 190, 100), 90)
    # floor
    fl = load("env/wall.png").resize((260, 260), Image.LANCZOS)
    fl = tint(fl, (0.22, 0.22, 0.26))
    img.alpha_composite(tile(fl, (1000, 440)), (0, 810))
    d = ImageDraw.Draw(img)
    for i in range(-10, 20):
        d.line((i * 90, 1250, 500 + i * 20, 810), fill=(100, 86, 64, 22), width=2)
    for j in range(0, 440, 44):
        d.line([(0, 810 + j), (1000, 810 + j)], fill=(100, 86, 64, 18), width=2)
    img = screen_glow(img, (500, 1200), 500, (80, 30, 40), 80)
    img = dust(img, 90, (0, 0, 1000, 1000), (255, 220, 170), 60)
    img = draw_vignette(img, 200)
    img.convert("RGB").save(os.path.join(OUT, "loc_foyer.png"), quality=93)

    # AUDITORIUM: backdrop, seats, curtain edges
    img = base()
    bd = cover(load("env/backdrop.png"), (1000, 1000))
    bd = ImageEnhance.Brightness(bd).enhance(0.7)
    img.alpha_composite(bd, (0, 0))
    img = screen_glow(img, (500, 90), 620, (255, 200, 130), 55)
    seats = load("env/seats.png").resize((1100, 275), Image.LANCZOS)
    img.alpha_composite(seats, (0, 760))
    cur = load("env/curtain.png").resize((420, 1400), Image.LANCZOS).crop((0, 250, 320, 1390))
    cur = tint(cur, (0.55, 0.46, 0.48))
    img.alpha_composite(cur, (-40, 0)); img.alpha_composite(ImageOps.mirror(cur), (760, 0))
    img = dust(img, 90, (0, 0, 1000, 900), (255, 220, 170), 60)
    img = draw_vignette(img, 210)
    img.convert("RGB").save(os.path.join(OUT, "loc_hall.png"), quality=93)

    # BACKSTAGE: ropes, planks, pillar, work light
    img = base()
    wall = load("env/wall.png").resize((400, 400), Image.LANCZOS)
    wall = tint(wall, (0.32, 0.36, 0.43))
    img.alpha_composite(tile(wall, (1000, 1250)))
    for x in (120, 340, 700, 880):
        rope = load("env/rope.png").resize((20, 1000), Image.LANCZOS)
        rope = tint(rope, (120, 100, 80)); rope.putalpha(180)
        img.alpha_composite(rope, (x, 0))
    pillar = load("env/pillar.png").resize((260, 1040), Image.LANCZOS)
    img.alpha_composite(pillar, (380, 210))
    # planks
    for y in (420, 720, 980):
        p = load("env/plank.png").resize((700, 50), Image.LANCZOS)
        img.alpha_composite(p, (150 + (y // 7) % 80, y))
    lan = load("env/lantern.png").resize((110, 165), Image.LANCZOS)
    img.alpha_composite(lan, (760, 520))
    img = screen_glow(img, (815, 590), 260, (255, 190, 100), 85)
    img = screen_glow(img, (260, 200), 400, (255, 190, 100), 45)
    img = dust(img, 90, (0, 0, 1000, 1000), (255, 220, 170), 60)
    img = draw_vignette(img, 200)
    img.convert("RGB").save(os.path.join(OUT, "loc_backstage.png"), quality=93)


def make_boss_silhouettes():
    # Three atmospheric silhouette cards, abstract but readable.
    specs = [
        ("boss_usher", "БИЛЕТЁР", "сгорбленный силуэт с фонарём и компостером", (255, 185, 95)),
        ("boss_prima", "ПРИМА", "высокая фигура на нитях, корона из игл", (255, 210, 150)),
        ("boss_puppeteer", "КУКЛОВОД", "рука и клубок нитей в свете софита", (255, 170, 80)),
    ]
    for name, title, sub, glowc in specs:
        W, H = 800, 1000
        img = Image.new("RGBA", (W, H), (10, 11, 14, 255))
        img = screen_glow(img, (400, 300), 420, glowc, 65)
        d = ImageDraw.Draw(img)
        # floor
        d.rectangle((0, 860, W, H), fill=(20, 20, 24, 255))
        d.line((0, 860, W, 860), fill=(150, 110, 52, 120), width=3)
        if name == "boss_usher":
            # hunched body
            d.polygon([(300, 860), (330, 520), (400, 440), (500, 470), (540, 860)], fill=(7, 7, 9, 255))
            d.ellipse((345, 360, 475, 500), fill=(7, 7, 9, 255))
            d.ellipse((400, 410, 416, 426), fill=(255, 190, 90, 255))
            # lantern
            d.line((560, 480, 600, 640), fill=(7, 7, 9, 255), width=8)
            img = screen_glow(img, (600, 690), 130, (255, 190, 90), 130)
            d.rounded_rectangle((560, 640, 640, 750), 12, fill=(26, 20, 16, 255), outline=(190, 150, 70, 255), width=3)
        elif name == "boss_prima":
            # tutu + long body, threads
            d.polygon([(360, 840), (390, 600), (410, 600), (440, 840)], fill=(7, 7, 9, 255))
            d.ellipse((300, 560, 500, 700), fill=(7, 7, 9, 255))  # tutu
            d.polygon([(370, 560), (390, 330), (410, 330), (430, 560)], fill=(7, 7, 9, 255))
            d.ellipse((355, 230, 445, 340), fill=(7, 7, 9, 255))
            for ang in range(0, 360, 30):
                x = 400 + math.cos(math.radians(ang)) * 70
                y = 240 + math.sin(math.radians(ang)) * 55
                d.line((400, 285, x, y), fill=(7, 7, 9, 255), width=5)
            for i in range(5):
                d.line((300 + i * 50, 0, 380 + i * 8, 250), fill=(190, 150, 80, 55), width=2)
            for ex in (382, 418):
                d.ellipse((ex - 5, 280, ex + 5, 290), fill=(255, 210, 150, 255))
            # arms
            d.line((380, 400, 260, 520), fill=(7, 7, 9, 255), width=16)
            d.line((420, 400, 540, 520), fill=(7, 7, 9, 255), width=16)
        else:
            # giant hand + strings
            d.ellipse((170, 380, 630, 840), fill=(7, 7, 9, 255))
            for i in range(5):
                x = 230 + i * 85
                d.line((x, 520, x - 30 + i * 12, 250), fill=(7, 7, 9, 255), width=38)
                d.line((x, 520, x - 30 + i * 12, 250), fill=(12, 12, 16, 255), width=26)
            for i in range(12):
                x = 120 + i * 50
                d.line((x, 0, 300 + i * 18, 500), fill=(190, 150, 80, 45), width=2)
            # eye in palm
            d.ellipse((360, 570, 440, 650), fill=(255, 190, 90, 255))
            d.ellipse((385, 595, 415, 625), fill=(16, 12, 10, 255))
        img = dust(img, 80, (0, 0, W, 900), (255, 220, 170), 60)
        img = draw_vignette(img, 230)
        img.convert("RGB").save(os.path.join(OUT, name + ".png"), quality=93)
        print(name)


if __name__ == "__main__":
    make_textures()
    make_tutorial()
    make_combat()
    make_movement()
    make_arena()
    make_location_panels()
    make_boss_silhouettes()
    print("done")







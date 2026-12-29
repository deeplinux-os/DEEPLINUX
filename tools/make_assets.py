#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بيبني كل صور الهوية البصرية لـ DEEPLINUX من الصفر (قابل للتكرار).

كل الأصول بتتولد من نفس لوحة ألوان واجهة der3: خلفية #08070F، بنفسجي #8B5CF6،
سماوي #22D3EE. مفيش صور جاهزة مستوردة، فإعادة التوليد بتدي نفس النتيجة.

    python3 tools/make_assets.py --out deeplinux/branding/assets
"""
import argparse
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FONT = os.path.join(ROOT, "deeplinux", "branding", "fonts", "Cairo.ttf")
# شعار DEEPLINUX (من المستخدم، خلفية شفافة). المصدر الأساسي هو الملف الشفاف.
LOGO = os.path.join(ROOT, "deeplinux", "branding", "logo", "deeplinux-logo-transparent.png")

BG = (8, 7, 15)
VIO = (139, 92, 246)
VIO2 = (167, 139, 250)
CY = (34, 211, 238)
WHITE = (242, 240, 250)
DIM = (110, 106, 136)


def font(size, weight="Bold"):
    f = ImageFont.truetype(FONT, size)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def base_canvas(w, h, violet=0.30, cyan=0.14):
    """خلفية متدرجة + هالات بنفسجية/سماوية زي واجهة der3."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    top = np.array([13, 11, 24], dtype=np.float32)
    bot = np.array(BG, dtype=np.float32)
    t = (y / max(h - 1, 1))[:, :, None]
    img = top * (1 - t) + bot * t

    def glow(cx, cy, radius, color, strength):
        d = np.sqrt(((x - cx * w) / radius) ** 2 + ((y - cy * h) / radius) ** 2)
        a = np.clip(1 - d, 0, 1) ** 2 * strength
        return a[:, :, None] * np.array(color, dtype=np.float32)

    img += glow(0.88, -0.06, w * 0.62, VIO, violet)
    img += glow(0.06, 0.04, w * 0.48, CY, cyan)
    img += glow(0.50, 1.18, w * 0.55, VIO, 0.13)
    img = np.clip(img, 0, 255).astype(np.uint8)
    return Image.fromarray(img, "RGB").convert("RGBA")


def add_grid(img, step=64, alpha=9):
    """شبكة خفيفة بتدي إحساس تقني من غير ما تشتت."""
    w, h = img.size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for gx in range(0, w, step):
        d.line([(gx, 0), (gx, h)], fill=(255, 255, 255, alpha), width=1)
    for gy in range(0, h, step):
        d.line([(0, gy), (w, gy)], fill=(255, 255, 255, alpha), width=1)
    return Image.alpha_composite(img, layer)


def load_logo():
    return Image.open(LOGO).convert("RGBA")


def place_logo(img, cx, cy, height, glow=0.0, tint=VIO):
    """يحط الشعار بنسبة أبعاده الأصلية بالظبط — مفيش تمديد ولا قص."""
    logo = load_logo()
    w = max(1, int(round(logo.width * height / logo.height)))
    logo = logo.resize((w, int(round(height))), Image.LANCZOS)
    x, y = int(round(cx - w / 2)), int(round(cy - height / 2))
    if glow:
        halo = logo.filter(ImageFilter.GaussianBlur(height * 0.09))
        t = Image.new("RGBA", halo.size, tint + (255,))
        t.putalpha(halo.getchannel("A").point(lambda v: int(v * glow)))
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        layer.alpha_composite(t, (x, y))
        img = Image.alpha_composite(img, layer)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    layer.alpha_composite(logo, (x, y))
    return Image.alpha_composite(img, layer)


def tracked(draw, xy, text, f, fill, tracking=0, anchor="mm"):
    """نص بمسافات بين الحروف (زي التاجلاين) — PIL ماعندهاش letter-spacing."""
    widths = [draw.textlength(ch, font=f) for ch in text]
    total = sum(widths) + tracking * (len(text) - 1)
    x, y = xy
    if anchor[0] == "m":
        x -= total / 2
    elif anchor[0] == "r":
        x -= total
    for ch, cw in zip(text, widths):
        draw.text((x, y), ch, font=f, fill=fill, anchor="l" + anchor[1])
        x += cw + tracking
    return total


def glow_text(img, xy, text, f, fill, tracking=0, blur=18, strength=0.85):
    """نص بهالة: نسخة مموّهة تحت النص الحاد."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    tracked(d, xy, text, f, fill + (255,), tracking)
    halo = layer.filter(ImageFilter.GaussianBlur(blur))
    a = halo.split()[3].point(lambda v: int(v * strength))
    halo.putalpha(a)
    out = Image.alpha_composite(img, halo)
    sharp = Image.new("RGBA", img.size, (0, 0, 0, 0))
    tracked(ImageDraw.Draw(sharp), xy, text, f, fill + (255,), tracking)
    return Image.alpha_composite(out, sharp)


def wordmark(img, cy, size, tagline_size=None, sub=None):
    w, h = img.size
    f = font(size, "Bold")
    img = glow_text(img, (w / 2, cy), "DEEPLINUX", f, WHITE, tracking=size * 0.06,
                    blur=size * 0.22, strength=0.55)
    d = ImageDraw.Draw(img)
    if tagline_size:
        f2 = font(tagline_size, "SemiBold")
        tracked(d, (w / 2, cy + size * 0.95), "GO DEEP. THINK BEYOND.", f2,
                VIO2 + (255,), tracking=tagline_size * 0.42)
    if sub:
        f3 = font(sub, "Regular")
        tracked(d, (w / 2, cy + size * 0.95 + (tagline_size or 0) * 2.1), sub_text, f3,
                DIM + (255,), tracking=sub * 0.35)
    return img


def make_wallpaper(w=1920, h=1080):
    img = add_grid(base_canvas(w, h))
    img = place_logo(img, w / 2, h * 0.285, h * 0.225, glow=0.55)
    img = wordmark(img, h * 0.505, int(h * 0.118), tagline_size=int(h * 0.029))
    d = ImageDraw.Draw(img)
    # خط فاصل رفيع تحت التاجلاين
    y = int(h * 0.655)
    d.line([(w * 0.40, y), (w * 0.60, y)], fill=(255, 255, 255, 26), width=2)
    f = font(int(h * 0.016), "Medium")
    tracked(d, (w / 2, h * 0.895), "ARABIC CYBERSECURITY  ·  OPEN SOURCE  ·  FREE", f,
            DIM + (235,), tracking=int(h * 0.0045))
    return img.convert("RGB")


def make_login(w=1920, h=1080):
    """نفس الخلفية بس أهدى في النص، عشان شاشة الدخول تقرا."""
    img = add_grid(base_canvas(w, h, violet=0.26, cyan=0.12))
    # تعتيم خفيف في النص
    scrim = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(scrim)
    for i in range(h):
        d.line([(0, i), (w, i)], fill=(6, 5, 12, int(46 * (1 - abs(i - h / 2) / (h / 1.4)))))
    img = Image.alpha_composite(img, scrim)
    img = place_logo(img, w * 0.105, h * 0.135, h * 0.105, glow=0.35)
    d = ImageDraw.Draw(img)
    f = font(int(h * 0.048), "Bold")
    tracked(d, (w * 0.055, h * 0.205), "DEEPLINUX", f, WHITE + (255,), tracking=int(h * 0.003))
    f2 = font(int(h * 0.017), "SemiBold")
    tracked(d, (w * 0.055, h * 0.275), "GO DEEP. THINK BEYOND.", f2, VIO2 + (240,),
            tracking=int(h * 0.0035))
    return img.convert("RGB")


def make_grub_splash(w=1024, h=768):
    img = add_grid(base_canvas(w, h, violet=0.34, cyan=0.10), step=48, alpha=7)
    # خلفية البوت = شعار بس. النصوص بترسمها GRUB نفسها من theme.txt
    # (عشان متبقاش مكررة أو متداخلة على شاشة حقيقية).
    img = place_logo(img, w / 2, h * 0.135, h * 0.195, glow=0.5)
    d = ImageDraw.Draw(img)
    d.rectangle([0, h - int(h * 0.045), w, h], fill=(0, 0, 0, 60))
    return img.convert("RGB")


def make_isolinux_splash(w=640, h=480):
    img = add_grid(base_canvas(w, h, violet=0.34, cyan=0.10), step=40, alpha=7)
    # نفس القاعدة: شعار بس، وسيسمكس بيرسم عنوان المنيو فوقه
    img = place_logo(img, w / 2, h * 0.18, h * 0.20, glow=0.5)
    return img.convert("RGB")


def make_plymouth_logo(height=256):
    logo = load_logo()
    w = int(round(logo.width * height / logo.height))
    return logo.resize((w, height), Image.LANCZOS)


def make_logo(height=512):
    logo = load_logo()
    w = int(round(logo.width * height / logo.height))
    return logo.resize((w, height), Image.LANCZOS)


def make_select(h=36):
    """صور تحديد المنيو في GRUB (شرايح 5×36: بداية/وسط/نهاية)."""
    out = {}
    for name, rounded in (("select_w", "left"), ("select_c", None), ("select_e", "right")):
        im = Image.new("RGBA", (5, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 4, h - 1], fill=(139, 92, 246, 105))
        d.rectangle([0, 0, 4, 1], fill=(167, 139, 250, 190))
        d.rectangle([0, h - 2, 4, h - 1], fill=(139, 92, 246, 150))
        if rounded == "left":
            for i in range(6):
                d.rectangle([0, 0, 4, i], fill=(0, 0, 0, 0))
                d.rectangle([0, h - 1 - i, 4, h - 1], fill=(0, 0, 0, 0))
        out[name] = im
    return out


sub_text = ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "deeplinux", "branding", "assets"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    made = []

    def save(img, name):
        p = os.path.join(a.out, name)
        img.save(p, optimize=True)
        made.append((name, img.size, os.path.getsize(p)))

    # الخلفية وشاشة الدخول: فن المستخدم النهائي (deeplinux/branding/assets/deeplinux-wallpaper.png)
    # مش بنولّدها هنا — الملف بيتنسخ زي ما هو من غير أي إعادة ترميز.
    save(make_grub_splash(), "grub-splash-1024x768.png")
    save(make_isolinux_splash(), "isolinux-splash-640x480.png")
    save(make_plymouth_logo(), "deeplinux-logo-256.png")
    save(make_logo(), "deeplinux-logo-512.png")
    for k, v in make_select().items():
        save(v, f"grub-{k}.png")

    for n, s, b in made:
        print(f"  {n:44s} {s[0]}x{s[1]}  {b/1024:6.1f} KB")
    print(f"\n  {len(made)} ملف في {a.out}")


if __name__ == "__main__":
    main()

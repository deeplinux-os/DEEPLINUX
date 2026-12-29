#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DEEPLINUX OS 1.0 — تصميم الإشعارات الزجاجية (رسم تصميمي).

الزجاج هنا محسوب فعلاً: بناخد نفس منطقة الخلفية اللي تحت الكارت ونعمل عليها
Gaussian blur بنفس قوة الـblur المضبوطة في picom، وبعدين نركّبها بحواف مدوّرة
مع لمعة علوية وحد رفيع وظل. دي نفس نتيجة الـdual_kawase اللي المركّب بيعملها،
مش شفافية مرسومة.

    python3 tools/render_notifications.py
"""
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "deeplinux", "branding", "assets")
FONTS = os.path.join(ROOT, "deeplinux", "branding", "fonts")
OUT = os.path.join(ROOT, "deeplinux", "branding", "os-previews-notify")

FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
CAIRO = os.path.join(FONTS, "Cairo.ttf")

VIO = (124, 92, 255)
CYAN = (34, 211, 238)


def font(size, bold=False, arabic=False):
    if arabic and os.path.exists(CAIRO):
        return ImageFont.truetype(CAIRO, int(size))
    return ImageFont.truetype(FONT_B if bold else FONT_R, int(size))


def wallpaper(w, h):
    img = Image.open(os.path.join(ASSETS, "deeplinux-wallpaper.png")).convert("RGB")
    sw, sh = img.size
    scale = max(w / sw, h / sh)
    img = img.resize((int(sw * scale) + 1, int(sh * scale) + 1), Image.LANCZOS)
    left = (img.width - w) // 2
    top = (img.height - h) // 2
    return img.crop((left, top, left + w, top + h))


def rounded_mask(size, radius):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius, fill=255)
    return m


def glass(base, box, radius=22, blur=26, light=False, tint=0.16):
    """كارت زجاج: بلور حقيقي للخلفية اللي تحته + طبقة لون + حد + لمعة."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    behind = base.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(blur))
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    mask = rounded_mask((w, h), radius)

    # 1) البلور نفسه
    card.paste(behind, (0, 0), mask)

    # 2) طبقة زجاج: فاتحة شوية في الدارك، بيضا في اللايت
    tint_layer = Image.new("RGBA", (w, h), (255, 255, 255, int(255 * tint)) if not light
                           else (255, 255, 255, int(255 * 0.62)))
    card = Image.alpha_composite(card, Image.composite(
        tint_layer, Image.new("RGBA", (w, h), (0, 0, 0, 0)), mask))

    # 3) لمعة علوية بتخفت لتحت (زي حرف الزجاج)
    sheen = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sheen)
    steps = max(1, int(h * 0.55))
    for i in range(steps):
        a = int(46 * (1 - i / steps))
        sd.line([(0, i), (w, i)], fill=(255, 255, 255, a))
    card = Image.alpha_composite(card, Image.composite(
        sheen, Image.new("RGBA", (w, h), (0, 0, 0, 0)), mask))

    # 4) حد رفيع
    border = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(border)
    bd.rounded_rectangle([0, 0, w - 1, h - 1], radius=radius,
                         outline=(255, 255, 255, 110 if not light else 210), width=1)
    # حرف الزجاج بيلقط النور: خط رفيع بنفسجي/سماوي فوق الحد العلوي
    for i in range(min(w, 220)):
        a = int(120 * (1 - i / 220))
        bd.point((int(w * 0.12) + i, 1), fill=(150, 130, 255, a))
    card = Image.alpha_composite(card, border)
    return card


def shadow(base, box, radius=22, spread=26, alpha=110):
    x0, y0, x1, y1 = box
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([x0, y0 + 10, x1, y1 + 10], radius=radius, fill=(0, 0, 0, alpha))
    layer = layer.filter(ImageFilter.GaussianBlur(spread))
    return Image.alpha_composite(base.convert("RGBA"), layer)


def pill(d, box, text, fnt, filled=False, light=False):
    if filled:
        d.rounded_rectangle(box, radius=(box[3] - box[1]) // 2, fill=VIO)
        colour = (255, 255, 255)
    else:
        d.rounded_rectangle(box, radius=(box[3] - box[1]) // 2,
                            fill=None, outline=(255, 255, 255, 120) if not light else (0, 0, 0, 90),
                            width=1)
        colour = (240, 238, 248) if not light else (30, 26, 44)
    d.text(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), text, font=fnt, fill=colour, anchor="mm")


def card(base, box, icon, title, body, actions, light=False, radius=22, tint=0.10):
    base = shadow(base, box, radius=radius)
    layer = glass(base, box, radius=radius, light=light, tint=tint)
    base.paste(layer, (box[0], box[1]), layer)
    d = ImageDraw.Draw(base)
    x0, y0, x1, _ = box
    ink = (24, 20, 36) if light else (245, 243, 252)
    dim = (86, 80, 108) if light else (198, 194, 218)

    # أيقونة التطبيق
    ico = os.path.join(ROOT, "deeplinux", "branding", "preview-icons", icon + ".png")
    if os.path.exists(ico):
        im = Image.open(ico).convert("RGBA").resize((34, 34), Image.LANCZOS)
        base.paste(im, (x0 + 18, y0 + 16), im)

    tf = font(15, bold=True)
    d.text((x0 + 62, y0 + 22), title, font=tf, fill=ink, anchor="lm")
    d.text((x1 - 18, y0 + 22), "الآن", font=font(11, arabic=True), fill=dim, anchor="rm")
    bf = font(13, arabic=True)
    d.text((x0 + 62, y0 + 46), body, font=bf, fill=dim, anchor="lm")

    bx = x0 + 18
    by = box[3] - 42
    for label, filled in actions:
        wpx = d.textlength(label, font=font(12, arabic=True)) + 34
        pill(d, (bx, by, bx + wpx, by + 26), label, font(12, arabic=True), filled=filled, light=light)
        bx += wpx + 8
    return base


def group_pill(base, box, text, light=False):
    layer = glass(base, box, radius=(box[3] - box[1]) // 2, blur=14, light=light, tint=0.08)
    base.paste(layer, (box[0], box[1]), layer)
    d = ImageDraw.Draw(base)
    ink = (24, 20, 36) if light else (240, 238, 248)
    d.text(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), text,
           font=font(12, arabic=True), fill=ink, anchor="mm")
    return base


def desktop(w, h, light=False):
    base = wallpaper(w, h).convert("RGBA")
    if light:
        # نسخة النهار: نفس الخلفية بس أفتح شوية — من غير ستارة بتغسل الصورة
        from PIL import ImageEnhance
        base = ImageEnhance.Brightness(base.convert("RGB")).enhance(1.35).convert("RGBA")

    right = w - 24
    top = 24
    cw = 380
    x0 = right - cw

    b1 = (x0, top, right, top + 118)
    base = card(base, b1, "updates", "DEEPLINUX Updates",
                "٦ تحديثات جاهزة — ٢١٠ ميجا نزلت في الخلفية",
                [("ثبّت", True), ("إخفاء", False)], light=light)

    b2 = (x0, b1[3] + 12, right, b1[3] + 12 + 106)
    base = card(base, b2, "firewall", "الجدار الناري",
                "اتحجب ٣ محاولات على المنفذ ٢٢ في آخر ساعة",
                [("اعرض", False)], light=light)

    gb = (x0 + 40, b2[3] + 12, right, b2[3] + 12 + 30)
    base = group_pill(base, gb, "٣ إشعارات تانية — اضغط للتجميع", light=light)

    d = ImageDraw.Draw(base)
    d.text((24, h - 26), "PREVIEW — notification design, blur computed from the wallpaper "
                         "(same strength as picom dual_kawase)", font=font(10), fill=(150, 146, 170))
    return base.convert("RGB")


def over_content(scene_path, out_name, light=False):
    """الإشعارات فوق نافذة فاتحة: هنا البلور بيبان لأنه بيلوّر محتوى حقيقي."""
    base = Image.open(scene_path).convert("RGBA")
    w, h = base.size
    right = w - 24
    top = 24
    cw = 380
    x0 = right - cw
    b1 = (x0, top, right, top + 118)
    base = card(base, b1, "updates", "DEEPLINUX Updates",
                "٦ تحديثات جاهزة — ٢١٠ ميجا نزلت في الخلفية",
                [("ثبّت", True), ("إخفاء", False)], light=light)
    b2 = (x0, b1[3] + 12, right, b1[3] + 12 + 106)
    base = card(base, b2, "firewall", "الجدار الناري",
                "اتحجب ٣ محاولات على المنفذ ٢٢ في آخر ساعة",
                [("اعرض", False)], light=light)
    d = ImageDraw.Draw(base)
    d.text((w - 24, h - 16), "PREVIEW — glass over a bright window; the blur is computed "
                             "from the pixels behind each card", font=font(10),
           fill=(150, 146, 170), anchor="rm")
    base.convert("RGB").save(os.path.join(OUT, out_name), optimize=True)
    print(f"  {out_name:36s} {os.path.getsize(os.path.join(OUT, out_name))/1024:7.1f} KB")


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, light in (("notifications-dark", False), ("notifications-light", True)):
        for w, h in ((1600, 1000), (900, 600)):
            im = desktop(w, h, light=light)
            p = os.path.join(OUT, f"{name}-{w}x{h}.png")
            im.save(p, optimize=True)
            print(f"  {os.path.basename(p):36s} {os.path.getsize(p)/1024:7.1f} KB")
    scene = os.path.join(ROOT, "deeplinux", "branding", "os-previews-en", "os-en-4-files.png")
    if os.path.exists(scene):
        over_content(scene, "notifications-over-content-1280x800.png", light=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

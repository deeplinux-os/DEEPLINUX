#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بيرسم معاينات للشاشات (GRUB / Plymouth / Login / Desktop) من أصول المشروع الحقيقية.

دي **معاينات مرسومة** — مش سكرين شوت من نظام شغال. الهدف إن الشكل يتشاف ويتناقش
قبل أول بناء ISO. كل صورة فيها كلمة PREVIEW صغيرة تحت.

    python3 tools/render_previews.py --out deeplinux/branding/previews
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "deeplinux", "branding", "assets")
LOGO = os.path.join(ROOT, "deeplinux", "branding", "logo", "deeplinux-logo-transparent.png")
FONT = os.path.join(ROOT, "deeplinux", "branding", "fonts", "Cairo.ttf")

VIO = (167, 139, 250)
DIM = (154, 150, 180)
WHITE = (242, 240, 250)


def f(size, weight="Bold"):
    ft = ImageFont.truetype(FONT, size)
    try:
        ft.set_variation_by_name(weight)
    except Exception:
        pass
    return ft


def mono(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return f(size, "Regular")


def overlay(img, fn):
    """يرسم على طبقة شفافة ويحطها فوق الصورة — الطريقة الصح للألوان الشفافة في PIL."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    fn(ImageDraw.Draw(layer, "RGBA"))
    return Image.alpha_composite(img, layer)


def mark(img, text=None):
    """مفيش علامة مائية: الصور دي بتتعرض كشكل الشاشات."""
    return img


def fit(img, w, h):
    """يحط صورة على مقاس معين بنسبة أبعادها (بدون تمديد) مع قص الحدود الزيادة."""
    r = max(w / img.width, h / img.height)
    nw, nh = int(img.width * r + 0.5), int(img.height * r + 0.5)
    im = img.resize((nw, nh), Image.LANCZOS)
    x, y = (nw - w) // 2, (nh - h) // 2
    return im.crop((x, y, x + w, y + h))


# ─────────────────────────── GRUB ───────────────────────────
def grub(w=1280, h=960):
    bg = Image.open(os.path.join(ASSETS, "grub-splash-1024x768.png")).convert("RGB")
    img = fit(bg, w, h)
    d = ImageDraw.Draw(img, "RGBA")

    title = "DEEPLINUX 1.0  ·  GO DEEP. THINK BEYOND."
    d.text((w / 2, h * 0.30), title, font=f(int(h * 0.026), "Bold"), fill=WHITE, anchor="mm")
    d.text((w / 2, h * 0.345), "Arabic cybersecurity live system  ·  open source  ·  free",
           font=f(int(h * 0.016), "Medium"), fill=VIO + (235,), anchor="mm")

    entries = [
        "DEEPLINUX Live",
        "DEEPLINUX — forensic mode (no swap, no automount)",
        "DEEPLINUX — live with USB persistence",
        "DEEPLINUX — live with encrypted persistence",
        "Start installer",
        "Utilities...",
    ]
    x0, x1 = w * 0.14, w * 0.86
    top = h * 0.42
    ih = int(h * 0.047)
    for i, e in enumerate(entries):
        y = top + i * (ih + 4)
        if i == 0:
            d.rounded_rectangle([x0, y, x1, y + ih], radius=6,
                                fill=(139, 92, 246, 110), outline=(167, 139, 250, 190))
        col = (255, 255, 255, 255) if i == 0 else (230, 227, 244, 235)
        d.text((x0 + 22, y + ih / 2), e, font=f(int(h * 0.021), "SemiBold" if i == 0 else "Regular"),
               fill=col, anchor="lm")

    foot = "Enter: Boot        E: Edit        C: Command line"
    d.text((x0 + 22, h * 0.94), foot, font=mono(int(h * 0.015)), fill=(154, 150, 180, 220),
           anchor="lm")
    return mark(img.convert("RGB"))


# ─────────────────────────── Plymouth ───────────────────────────
def plymouth(w=1280, h=720):
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        k = y / h
        d.line([(0, y), (w, y)], fill=(int(11 + (4 - 11) * k), int(10 + (4 - 10) * k),
                                       int(20 + (8 - 20) * k)))
    logo = Image.open(os.path.join(ASSETS, "deeplinux-logo-256.png")).convert("RGBA")
    glow = logo.filter(ImageFilter.GaussianBlur(18))
    tint = Image.new("RGBA", glow.size, (139, 92, 246, 255))
    tint.putalpha(glow.getchannel("A").point(lambda v: int(v * 0.55)))
    img = img.convert("RGBA")
    cx, cy = w // 2, h // 2
    img.alpha_composite(tint, (cx - logo.width // 2, cy - logo.height // 2))
    img.alpha_composite(logo, (cx - logo.width // 2, cy - logo.height // 2))
    return mark(img.convert("RGB"))


# ─────────────────────────── LightDM ───────────────────────────
def login(w=1280, h=800):
    wall = Image.open(os.path.join(ASSETS, "deeplinux-wallpaper.png")).convert("RGB")
    img = fit(wall, w, h).convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")

    # بانل علوي زي lightdm-gtk-greeter
    def panel(dd):
        dd.rectangle([0, 0, w, int(h * 0.055)], fill=(10, 8, 18, 232))
        dd.text((w * 0.02, h * 0.028), "DEEPLINUX", font=f(int(h * 0.020), "Bold"),
                fill=WHITE, anchor="lm")
        dd.text((w * 0.975, h * 0.028), "12:04", font=f(int(h * 0.018), "SemiBold"),
                fill=DIM, anchor="rm")
    img = overlay(img, panel)

    # كارت الدخول
    cw, ch = int(w * 0.30), int(h * 0.34)
    cx, cy = int(w * 0.5 - cw / 2), int(h * 0.30)
    card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=18, fill=(12, 10, 22, 225),
                         outline=(255, 255, 255, 38))
    img.alpha_composite(card, (cx, cy))

    avatar = Image.open(os.path.join(ASSETS, "deeplinux-logo-256.png")).convert("RGBA")
    avatar = avatar.resize((int(ch * 0.30), int(ch * 0.26)), Image.LANCZOS)
    img.alpha_composite(avatar, (cx + cw // 2 - avatar.width // 2, cy + int(ch * 0.09)))

    d = ImageDraw.Draw(img, "RGBA")
    d.text((cx + cw / 2, cy + ch * 0.47), "deeplinux", font=f(int(h * 0.022), "SemiBold"),
           fill=WHITE, anchor="mm")
    # خانة كلمة المرور + الأزرار (على طبقة شفافة)
    fx0, fy0 = cx + int(cw * 0.12), cy + int(ch * 0.58)
    fx1, fy1 = cx + cw - int(cw * 0.12), cy + int(ch * 0.58) + int(ch * 0.15)

    def field(dd):
        dd.rounded_rectangle([fx0, fy0, fx1, fy1], radius=10, fill=(255, 255, 255, 26),
                             outline=(167, 139, 250, 130))
        dd.text((fx1 - 14, (fy0 + fy1) / 2), "••••••••", font=mono(int(h * 0.018)),
                fill=(210, 206, 230), anchor="rm")
        dd.text((fx0 + 14, (fy0 + fy1) / 2), "Password", font=f(int(h * 0.016), "Regular"),
                fill=(150, 146, 175), anchor="lm")
        for i, lbl in enumerate(("Session", "Language", "Power")):
            bx = cx + int(cw * (0.10 + 0.28 * i))
            dd.rounded_rectangle([bx, cy + ch + 14, bx + int(cw * 0.24),
                                  cy + ch + 14 + int(h * 0.045)],
                                 radius=9, fill=(255, 255, 255, 22), outline=(255, 255, 255, 40))
            dd.text((bx + int(cw * 0.12), cy + ch + 14 + int(h * 0.0225)), lbl,
                    font=f(int(h * 0.014), "Medium"), fill=DIM, anchor="mm")
    img = overlay(img, field)
    return mark(img.convert("RGB"))


# ─────────────────────────── Desktop ───────────────────────────
def desktop(w=1280, h=800, ui_path=None):
    wall = Image.open(os.path.join(ASSETS, "deeplinux-wallpaper.png")).convert("RGB")
    img = fit(wall, w, h).convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")

    # بانل XFCE علوي
    def panel(dd):
        dd.rectangle([0, 0, w, int(h * 0.042)], fill=(10, 8, 18, 235))
        dd.text((14, h * 0.021), "Applications", font=f(int(h * 0.015), "Medium"),
                fill=DIM, anchor="lm")
        for i, lbl in enumerate(("Terminal", "Files", "der3")):
            dd.text((150 + i * 110, h * 0.021), lbl, font=f(int(h * 0.015), "Medium"),
                    fill=(210, 206, 230), anchor="lm")
        dd.text((w - 90, h * 0.021), "12:04", font=f(int(h * 0.015), "SemiBold"),
                fill=DIM, anchor="lm")
    img = overlay(img, panel)

    # أيقونة على سطح المكتب
    icon = Image.open(os.path.join(ASSETS, "deeplinux-logo-256.png")).convert("RGBA")
    icon = icon.resize((int(w * 0.045), int(w * 0.041)), Image.LANCZOS)
    img.alpha_composite(icon, (int(w * 0.03), int(h * 0.09)))
    d = ImageDraw.Draw(img, "RGBA")
    d.text((int(w * 0.03) + icon.width // 2, int(h * 0.09) + icon.height + 16), "der3",
           font=f(int(h * 0.014), "SemiBold"), fill=WHITE, anchor="mm")

    # نافذة فيها واجهة درع الحقيقية
    if ui_path and os.path.isfile(ui_path):
        ui = Image.open(ui_path).convert("RGB")
        ww, wh = int(w * 0.78), int(h * 0.70)
        ui = ui.resize((ww, wh), Image.LANCZOS)
        wx, wy = int(w * 0.16), int(h * 0.16)
        # ظل
        sh = Image.new("RGBA", (ww + 60, wh + 60), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([30, 30, ww + 30, wh + 30], radius=14,
                                            fill=(0, 0, 0, 170))
        sh = sh.filter(ImageFilter.GaussianBlur(18))
        img.alpha_composite(sh, (wx - 30, wy - 24))
        # شريط عنوان
        def bar(dd):
            dd.rounded_rectangle([wx, wy - 34, wx + ww, wy], radius=10, fill=(22, 19, 36, 248))
            for i, c in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
                dd.ellipse([wx + 14 + i * 18, wy - 25, wx + 24 + i * 18, wy - 15], fill=c)
            dd.text((wx + ww / 2, wy - 17), "DEEPLINUX — der3",
                    font=f(int(h * 0.013), "SemiBold"), fill=DIM, anchor="mm")
        img = overlay(img, bar)
        img.paste(ui, (wx, wy))
    return mark(img.convert("RGB"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "deeplinux", "branding", "previews"))
    ap.add_argument("--ui", default="/downloads/dl-ui-desktop.png")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    jobs = {
        "preview-grub.png": grub(),
        "preview-plymouth.png": plymouth(),
        "preview-login.png": login(),
        "preview-desktop.png": desktop(ui_path=a.ui),
    }
    for name, im in jobs.items():
        p = os.path.join(a.out, name)
        im.save(p, optimize=True)
        print(f"  {name:26s} {im.size[0]}x{im.size[1]}  {os.path.getsize(p)/1024:6.1f} KB")


if __name__ == "__main__":
    main()

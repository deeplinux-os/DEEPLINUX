#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""معاينات شاشات المثبّت بتصميم DEEPLINUX (عربي).

دي **معاينات مرسومة** لشكل الشاشات، مش لقطات من مثبّت شغال — وكل صورة
مكتوب عليها PREVIEW تحت.

    python3 tools/render_installer_previews.py --out deeplinux/branding/installer-previews
"""
import argparse
import os

from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "deeplinux", "branding", "assets")
LOGO = os.path.join(ROOT, "deeplinux", "branding", "logo", "deeplinux-logo-transparent.png")
FONT = os.path.join(ROOT, "deeplinux", "branding", "fonts", "Cairo.ttf")

W, H = 1280, 800
BG = (247, 246, 250)
PANEL = (255, 255, 255)
INK = (26, 22, 38)
DIM = (108, 104, 132)
VIO = (124, 58, 237)
VIO_SOFT = (243, 240, 255)
LINE = (226, 223, 236)

STEPS = ["الترحيب", "اللغة", "لوحة المفاتيح", "الشبكة", "القرص", "المستخدم", "التثبيت", "النهاية"]


def f(size, weight="Regular"):
    ft = ImageFont.truetype(FONT, size)
    try:
        ft.set_variation_by_name(weight)
    except Exception:
        pass
    return ft


def ar(d, xy, text, font, fill=INK, anchor="rm"):
    """نص عربي بمحاذاة يمين."""
    d.text(xy, text, font=font, fill=fill, anchor=anchor, direction="rtl", language="ar")


def base(step_index):
    """إطار النافذة: شريط علوي بالشعار + قائمة خطوات على اليمين + مساحة المحتوى."""
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # شريط علوي
    d.rectangle([0, 0, W, 84], fill=PANEL)
    d.line([0, 84, W, 84], fill=LINE, width=1)
    logo = Image.open(LOGO).convert("RGBA")
    lh = 46
    logo = logo.resize((int(logo.width * lh / logo.height), lh), Image.LANCZOS)
    img.paste(logo, (W - 30 - logo.width, 22), logo)
    tx = W - 30 - logo.width - 52
    ar(d, (tx, 30), "DEEPLINUX", f(24, "Bold"), INK, "rm")
    ar(d, (tx, 58), "GO DEEP. THINK BEYOND.", f(11, "SemiBold"), VIO, "rm")
    ar(d, (34, 42), "الإصدار 1.0 — مثبّت النظام", f(14), DIM, "lm")

    # قائمة الخطوات (يمين)
    d.rectangle([W - 300, 84, W, H], fill=(252, 251, 254))
    d.line([W - 300, 84, W - 300, H], fill=LINE, width=1)
    ar(d, (W - 40, 120), "خطوات التثبيت", f(15, "Bold"), DIM, "rm")
    y = 160
    for i, s in enumerate(STEPS):
        done = i < step_index
        cur = i == step_index
        if cur:
            d.rounded_rectangle([W - 276, y - 16, W - 34, y + 16], radius=10, fill=VIO_SOFT)
        colour = VIO if (cur or done) else DIM
        ar(d, (W - 74, y), s, f(15, "Bold" if cur else "Regular"), colour, "rm")
        # دائرة الحالة
        cx = W - 42
        if done:
            d.ellipse([cx - 7, y - 7, cx + 7, y + 7], fill=(52, 211, 153))
        elif cur:
            d.ellipse([cx - 8, y - 8, cx + 8, y + 8], outline=VIO, width=3)
        else:
            d.ellipse([cx - 6, y - 6, cx + 6, y + 6], outline=LINE, width=2)
        y += 62

    # عنوان الصفحة
    return img, d


def title_block(d, step_index, heading, sub):
    ar(d, (W - 340, 140), heading, f(30, "Bold"), INK, "rm")
    ar(d, (W - 340, 186), sub, f(15), DIM, "rm")
    d.line([40, 222, W - 340, 222], fill=LINE, width=1)


def buttons(d, primary="التالي", secondary="رجوع"):
    y = H - 84
    d.rounded_rectangle([40, y, 190, y + 46], radius=10, fill=VIO)
    ar(d, (115, y + 23), primary, f(15, "Bold"), (255, 255, 255), "mm")
    d.rounded_rectangle([205, y, 335, y + 46], radius=10, outline=LINE, width=2, fill=PANEL)
    ar(d, (270, y + 23), secondary, f(15, "SemiBold"), DIM, "mm")


def field(d, x, y, w, label, value="", hint=None, h=46):
    ar(d, (x + w, y - 16), label, f(13, "SemiBold"), DIM, "rm")
    d.rounded_rectangle([x, y, x + w, y + h], radius=9, fill=PANEL, outline=LINE, width=2)
    if value:
        ar(d, (x + w - 14, y + h / 2), value, f(15), INK, "rm")
    if hint:
        ar(d, (x + w, y + h + 20), hint, f(12), DIM, "rm")


def radio(d, x, y, label, on=False):
    d.ellipse([x, y, x + 20, y + 20], outline=VIO if on else LINE, width=3 if on else 2,
              fill=PANEL)
    if on:
        d.ellipse([x + 5, y + 5, x + 15, y + 15], fill=VIO)
    ar(d, (x - 12, y + 10), label, f(15, "SemiBold" if on else "Regular"), INK, "rm")


def check(d, x, y, label, on=True):
    d.rounded_rectangle([x, y, x + 20, y + 20], radius=5, outline=VIO if on else LINE,
                        width=2, fill=VIO if on else PANEL)
    if on:
        d.line([x + 5, y + 10, x + 9, y + 15, x + 16, y + 5], fill=(255, 255, 255), width=3)
    ar(d, (x - 12, y + 10), label, f(15), INK, "rm")


def mark(img):
    d = ImageDraw.Draw(img)
    d.rectangle([0, H - 26, W, H], fill=(18, 14, 30))
    d.text((14, H - 13), "PREVIEW — تصميم مقترح، مش لقطة من مثبّت شغال", font=f(12, "SemiBold"),
           fill=(190, 186, 210), anchor="lm")
    return img


# ───────────────────────── الشاشات ─────────────────────────
def welcome():
    img, d = base(0)
    title_block(d, 0, "أهلاً بيك في DEEPLINUX", "خطوتين ويعمل عندك نظام كامل، بالعربي.")
    d.rounded_rectangle([40, 260, W - 340, 470], radius=14, fill=PANEL, outline=LINE, width=2)
    logo = Image.open(LOGO).convert("RGBA")
    lh = 120
    logo = logo.resize((int(logo.width * lh / logo.height), lh), Image.LANCZOS)
    img.paste(logo, (W - 340 - 36 - logo.width, 292), logo)
    tx = W - 340 - 36 - logo.width - 40
    ar(d, (tx, 300), "DEEPLINUX 1.0", f(24, "Bold"), INK, "rm")
    ar(d, (tx, 338), "نظام أمن سيبراني عربي — 60 أداة، كل واحدة بشرحها.", f(15), DIM, "rm")
    ar(d, (tx, 372), "GO DEEP. THINK BEYOND.", f(13, "SemiBold"), VIO, "rm")
    ar(d, (tx, 412), "التثبيت مش بيمسح ملفاتك إلا بعد ما تأكد في خطوة القرص.", f(13), DIM, "rm")
    check(d, W - 380, 500, "موافق على إعدادات التثبيت الافتراضية")
    buttons(d, "التالي", "خروج")
    return mark(img)


def language():
    img, d = base(1)
    title_block(d, 1, "اختيار اللغة", "اللغة اللي هتستخدمها في النظام وفي شاشات التثبيت.")
    rows = [("العربية (مصر)", True), ("English (US)", False), ("Français", False),
            ("Español", False), ("Deutsch", False)]
    y = 260
    for name, on in rows:
        if on:
            d.rounded_rectangle([40, y - 14, W - 340, y + 30], radius=10, fill=VIO_SOFT)
        radio(d, W - 340 - 34, y, name, on)
        y += 62
    ar(d, (W - 340, 620), "اللغة المختارة: ar_EG.UTF-8 — بتتطبق على النظام كله بعد التثبيت.",
       f(13), DIM, "rm")
    buttons(d)
    return mark(img)


def keyboard():
    img, d = base(2)
    title_block(d, 2, "لوحة المفاتيح", "اختار تخطيط الكيبورد، وجرّبه هنا قبل ما تكمل.")
    field(d, 40, 280, 380, "التخطيط", "مصري (eg)")
    field(d, 450, 280, 380, "تخطيط إضافي", "إنجليزي أمريكي (us)")
    d.rounded_rectangle([40, 400, W - 340, 520], radius=12, fill=PANEL, outline=LINE, width=2)
    ar(d, (W - 380, 425), "جرّب الكتابة هنا:", f(13, "SemiBold"), DIM, "rm")
    ar(d, (W - 380, 465), "السلام عليكم — 1234", f(18), INK, "rm")
    ar(d, (W - 340, 560), "التبديل بين التخطيطين: Alt + Shift", f(13), DIM, "rm")
    buttons(d)
    return mark(img)


def disk():
    img, d = base(4)
    title_block(d, 4, "إعداد القرص", "اختار القرص والطريقة. التثبيت الكامل بيمسح القرص المختار.")
    d.rounded_rectangle([40, 260, W - 340, 380], radius=12, fill=PANEL, outline=LINE, width=2)
    ar(d, (W - 380, 282), "القرص المختار", f(13, "SemiBold"), DIM, "rm")
    ar(d, (W - 380, 316), "/dev/nvme0n1 — 512 جيجا SSD", f(17, "SemiBold"), INK, "rm")
    ar(d, (W - 380, 352), "التقسيم: تلقائي — الجذر 480 جيجا، Swap 16 جيجا", f(13), DIM, "rm")
    y = 420
    for label, on in [("مسح القرص وتثبيت DEEPLINUX (موصى به)", True),
                      ("تثبيت جنب النظام الحالي", False),
                      ("تقسيم يدوي", False)]:
        radio(d, W - 340 - 34, y, label, on)
        y += 56
    d.rounded_rectangle([40, 600, W - 340, 660], radius=10, fill=(255, 244, 230),
                        outline=(250, 200, 140), width=2)
    ar(d, (W - 380, 630), "تحذير: كل حاجة على القرص المختار هتتمسح. خد نسخة احتياطية الأول.",
       f(13, "SemiBold"), (150, 90, 20), "rm")
    buttons(d, "ابدأ التثبيت", "رجوع")
    return mark(img)


def user():
    img, d = base(5)
    title_block(d, 5, "حساب المستخدم", "ده الحساب اللي هتستخدمه في النظام بعد التثبيت.")
    field(d, 40, 270, 480, "الاسم الكامل", "عبد الفتاح عبد الحميد")
    field(d, 40, 360, 480, "اسم المستخدم", "deeplinux")
    field(d, 40, 450, 480, "كلمة المرور", "••••••••••••", "12 حرف على الأقل")
    field(d, 40, 570, 480, "تأكيد كلمة المرور", "••••••••••••")
    d.rounded_rectangle([560, 260, W - 340, 520], radius=12, fill=VIO_SOFT, outline=LINE, width=2)
    ar(d, (W - 380, 285), "إعدادات جاهزة", f(14, "Bold"), VIO, "rm")
    ar(d, (W - 380, 320), "اللغة: العربية (مصر)", f(13), INK, "rm")
    ar(d, (W - 380, 350), "الكيبورد: مصري + إنجليزي", f(13), INK, "rm")
    ar(d, (W - 380, 380), "المنطقة الزمنية: القاهرة", f(13), INK, "rm")
    ar(d, (W - 380, 410), "أدوات درع: متثبتة وجاهزة", f(13), INK, "rm")
    ar(d, (W - 380, 470), "الحساب ده مش بيدخل بصلاحيات root تلقائياً.", f(12), DIM, "rm")
    buttons(d)
    return mark(img)


def progress():
    img, d = base(6)
    title_block(d, 6, "جاري التثبيت", "متقفلش الجهاز. العملية بتاخد 10–20 دقيقة.")
    d.rounded_rectangle([40, 260, W - 340, 470], radius=14, fill=PANEL, outline=LINE, width=2)
    ar(d, (W - 380, 288), "بينسخ ملفات النظام…", f(18, "Bold"), INK, "rm")
    # شريط تقدم
    x0, x1, y0 = 80, W - 380, 360
    d.rounded_rectangle([x0, y0, x1, y0 + 14], radius=7, fill=(235, 232, 244))
    d.rounded_rectangle([x0, y0, x0 + int((x1 - x0) * 0.62), y0 + 14], radius=7, fill=VIO)
    ar(d, (x1, y0 + 44), "62%", f(14, "Bold"), VIO, "rm")
    ar(d, (x1, y0 + 80), "فاضل حوالي 7 دقايق", f(13), DIM, "rm")
    # سجل الخطوات
    y = 500
    for label, state in [("تجهيز القرص", "تم"), ("نسخ الملفات", "شغال"),
                         ("تثبيت أدوات درع", "منتظر"), ("إعداد الإقلاع", "منتظر")]:
        colour = (52, 211, 153) if state == "تم" else VIO if state == "شغال" else DIM
        d.ellipse([W - 340 - 20, y - 8, W - 340, y + 8], fill=colour)
        ar(d, (W - 380, y), label, f(15, "SemiBold" if state == "شغال" else "Regular"), INK, "rm")
        ar(d, (W - 380, y + 26), state, f(12), colour, "rm")
        y += 62
    buttons(d, "إلغاء", "تفاصيل")
    return mark(img)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "deeplinux", "branding",
                                                 "installer-previews"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    screens = {
        "installer-1-welcome.png": welcome(),
        "installer-2-language.png": language(),
        "installer-3-keyboard.png": keyboard(),
        "installer-4-disk.png": disk(),
        "installer-5-user.png": user(),
        "installer-6-progress.png": progress(),
    }
    for name, im in screens.items():
        p = os.path.join(a.out, name)
        im.save(p, optimize=True)
        print(f"  {name:28s} {im.size[0]}x{im.size[1]}  {os.path.getsize(p)/1024:6.1f} KB")


if __name__ == "__main__":
    main()

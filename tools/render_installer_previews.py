#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""معاينات شاشات مثبّت DEEPLINUX (Calamares) بتصميم DEEPLINUX.

دي **معاينات مرسومة** لشكل الشاشات، مش لقطات من مثبّت شغال — وكل صورة
مكتوب عليها PREVIEW تحت. الترتيب بيطابق sequence في settings.conf.

    python3 tools/render_installer_previews.py --out deeplinux/branding/installer-previews
"""
import argparse
import json
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGO = os.path.join(ROOT, "deeplinux", "branding", "logo", "deeplinux-logo-transparent.png")
FONT = os.path.join(ROOT, "deeplinux", "branding", "fonts", "Cairo.ttf")
LANGS = os.path.join(ROOT, "deeplinux", "installer", "languages.json")
CJK_FONT = "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf"
LATIN_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

W, H = 1280, 800
BG = (11, 9, 18)
PANEL = (20, 17, 31)
PANEL2 = (27, 23, 48)
INK = (237, 235, 247)
DIM = (156, 151, 181)
VIO = (91, 61, 245)
VIO_SOFT = (30, 25, 54)
CYAN = (34, 211, 238)
LINE = (42, 37, 64)
OK = (52, 211, 153)

STEPS = ["الترحيب", "اللغة", "المنطقة والتنسيقات", "لوحة المفاتيح", "القرص",
         "المستخدم", "الملخص", "التثبيت", "النهاية"]


def f(size, weight="Regular"):
    ft = ImageFont.truetype(FONT, size)
    try:
        ft.set_variation_by_name(weight)
    except Exception:
        pass
    return ft


def ar(d, xy, text, font, fill=INK, anchor="rm"):
    d.text(xy, text, font=font, fill=fill, anchor=anchor, direction="rtl", language="ar")


def en(d, xy, text, font, fill=INK, anchor="lm"):
    d.text(xy, text, font=font, fill=fill, anchor=anchor)


def base(step_index):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    d.rectangle([0, 0, W, 84], fill=PANEL)
    d.line([0, 84, W, 84], fill=LINE, width=1)
    logo = Image.open(LOGO).convert("RGBA")
    lh = 44
    logo = logo.resize((int(logo.width * lh / logo.height), lh), Image.LANCZOS)
    img.paste(logo, (W - 30 - logo.width, 22), logo)
    tx = W - 30 - logo.width - 50
    en(d, (tx, 32), "DEEPLINUX", f(22, "Bold"), INK, "rm")
    en(d, (tx, 58), "GO DEEP. THINK BEYOND.", f(10, "SemiBold"), CYAN, "rm")
    ar(d, (34, 42), "الإصدار 1.0 — مثبّت النظام", f(14), DIM, "lm")

    d.rectangle([W - 300, 84, W, H], fill=(15, 12, 25))
    d.line([W - 300, 84, W - 300, H], fill=LINE, width=1)
    ar(d, (W - 40, 116), "خطوات التثبيت", f(14, "Bold"), DIM, "rm")
    y = 156
    for i, s in enumerate(STEPS):
        done_ = i < step_index
        cur = i == step_index
        if cur:
            d.rounded_rectangle([W - 278, y - 16, W - 30, y + 16], radius=10, fill=VIO_SOFT)
            d.rounded_rectangle([W - 30, y - 16, W - 26, y + 16], radius=2, fill=VIO)
        colour = INK if cur else (DIM if not done_ else (120, 115, 145))
        ar(d, (W - 74, y), s, f(14, "Bold" if cur else "Regular"), colour, "rm")
        cx = W - 44
        if done_:
            d.ellipse([cx - 6, y - 6, cx + 6, y + 6], fill=OK)
        elif cur:
            d.ellipse([cx - 8, y - 8, cx + 8, y + 8], outline=VIO, width=3)
        else:
            d.ellipse([cx - 5, y - 5, cx + 5, y + 5], outline=LINE, width=2)
        y += 62
    return img, d


def title_block(d, heading, sub):
    ar(d, (W - 340, 138), heading, f(29, "Bold"), INK, "rm")
    ar(d, (W - 340, 182), sub, f(15), DIM, "rm")
    d.line([40, 218, W - 340, 218], fill=LINE, width=1)


def buttons(d, primary="التالي", secondary="رجوع", y=None):
    y = y or (H - 84)
    d.rounded_rectangle([40, y, 190, y + 46], radius=10, fill=VIO)
    ar(d, (115, y + 23), primary, f(15, "Bold"), (255, 255, 255), "mm")
    d.rounded_rectangle([205, y, 335, y + 46], radius=10, outline=LINE, width=2, fill=PANEL)
    ar(d, (270, y + 23), secondary, f(15, "SemiBold"), DIM, "mm")


def card(d, box, radius=14):
    d.rounded_rectangle(box, radius=radius, fill=PANEL, outline=LINE, width=2)


def field(d, x, y, w, label, value="", hint=None, h=46):
    ar(d, (x + w, y - 16), label, f(13, "SemiBold"), DIM, "rm")
    d.rounded_rectangle([x, y, x + w, y + h], radius=9, fill=PANEL2, outline=LINE, width=2)
    if value:
        ar(d, (x + w - 14, y + h / 2), value, f(15), INK, "rm")
    if hint:
        ar(d, (x + w, y + h + 20), hint, f(12), DIM, "rm")


def radio(d, x, y, label, on=False, sub=None, font_size=15):
    d.ellipse([x, y, x + 20, y + 20], outline=VIO if on else LINE, width=3 if on else 2, fill=BG)
    if on:
        d.ellipse([x + 5, y + 5, x + 15, y + 15], fill=VIO)
    ar(d, (x - 12, y + 10), label, f(font_size, "SemiBold" if on else "Regular"), INK, "rm")
    if sub:
        ar(d, (x - 12, y + 32), sub, f(12), DIM, "rm")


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


def welcome():
    img, d = base(0)
    title_block(d, "أهلاً بيك في DEEPLINUX OS", "خطوات قليلة ويبقى عندك نظام كامل، بالعربي أو بأي لغة تختارها.")
    card(d, [40, 250, W - 340, 452])
    logo = Image.open(LOGO).convert("RGBA")
    lh = 116
    logo = logo.resize((int(logo.width * lh / logo.height), lh), Image.LANCZOS)
    img.paste(logo, (W - 340 - 34 - logo.width, 280), logo)
    tx = W - 340 - 34 - logo.width - 40
    ar(d, (tx, 288), "DEEPLINUX OS 1.0", f(23, "Bold"), INK, "rm")
    ar(d, (tx, 326), "نظام أمن سيبراني عربي — 60 أداة، كل واحدة بشرحها.", f(14), DIM, "rm")
    en(d, (tx, 362), "GO DEEP. THINK BEYOND.", f(12, "SemiBold"), CYAN, "rm")
    ar(d, (tx, 404), "التثبيت مش بيمسح حاجة إلا بعد ما تأكد في خطوة القرص.", f(13), DIM, "rm")

    ar(d, (W - 380, 480), "لغة المثبّت والنظام", f(13, "SemiBold"), DIM, "rm")
    d.rounded_rectangle([40, 500, 520, 548], radius=9, fill=PANEL2, outline=LINE, width=2)
    ar(d, (506, 524), "العربية (مصر) — ar_EG", f(15), INK, "rm")
    d.polygon([(58, 518), (74, 518), (66, 530)], fill=DIM)
    ar(d, (W - 380, 566), "65 لغة متاحة في المثبّت — بتختارها في الخطوة الجاية.", f(12), DIM, "rm")

    y = 610
    for label, on in [("القرص فيه مساحة كافية", True), ("الذاكرة 1 جيجا أو أكتر", True),
                      ("متصل بالكهرباء", True)]:
        check(d, W - 380, y, label, on)
        y += 40
    buttons(d, "التالي", "خروج")
    return mark(img)


def language():
    img, d = base(1)
    title_block(d, "اختيار اللغة", "لغة المثبّت نفسه، ولغة النظام المثبَّت: القوائم، الاتجاه، الخط، والكيبورد.")
    data = json.load(open(LANGS, encoding="utf-8"))
    pick = ["ar", "en_GB", "fr", "es", "de", "tr_TR", "ru", "zh_CN"]
    by = {l["locale"]: l for l in data["languages"]}
    cjk = ImageFont.truetype(CJK_FONT, 17)
    y = 250
    for code in pick:
        l = by[code]
        on = code == "ar"
        if on:
            d.rounded_rectangle([40, y - 14, W - 340, y + 30], radius=10, fill=VIO_SOFT)
        cx = W - 348
        d.ellipse([cx, y - 2, cx + 20, y + 18], outline=VIO if on else LINE,
                  width=3 if on else 2, fill=BG)
        if on:
            d.ellipse([cx + 5, y + 3, cx + 15, y + 13], fill=VIO)
        nx = cx - 28
        if code in ("zh_CN", "ja"):
            d.text((nx, y + 8), l["native"], font=cjk, fill=INK, anchor="rm")
        elif l["rtl"]:
            ar(d, (nx, y + 8), l["native"], f(17, "SemiBold" if on else "Regular"), INK, "rm")
        else:
            d.text((nx, y + 8), l["native"], font=ImageFont.truetype(LATIN_FONT, 17),
                   fill=INK, anchor="rm")
        en(d, (nx - 200, y + 8), l["name"], f(13), DIM, "rm")
        if l["rtl"]:
            d.rounded_rectangle([60, y - 4, 116, y + 20], radius=6, fill=(24, 40, 44))
            en(d, (88, y + 8), "RTL", f(11, "SemiBold"), CYAN, "mm")
        y += 54
    ar(d, (W - 340, 700), f"{data['count']} لغة في القائمة الكاملة (تمرير لتحت) — دي ترجمات المثبّت نفسه.",
       f(12), DIM, "rm")
    buttons(d)
    return mark(img)


def locale():
    img, d = base(2)
    title_block(d, "المنطقة والتنسيقات", "اللغة اخترتها. هنا بتظبط المنطقة وتنسيقات التاريخ والأرقام.")
    field(d, 450, 270, 380, "اللغة", "العربية (مصر)")
    field(d, 40, 270, 380, "المنطقة", "مصر")
    card(d, [40, 380, W - 340, 600])
    ar(d, (W - 380, 402), "معاينة التنسيقات", f(14, "Bold"), VIO, "rm")
    rows = [("التاريخ", "29/12/2026"), ("الوقت", "22:05"),
            ("الأرقام", "١٢٣٬٤٥٦٬٧٨٩"), ("العملة", "١٬٢٥٠٫٠٠ ج.م"),
            ("اتجاه الواجهة", "من اليمين لليسار (RTL)")]
    y = 442
    for k, v in rows:
        ar(d, (W - 380, y), k, f(13), DIM, "rm")
        ar(d, (W - 560, y), v, f(15, "SemiBold"), INK, "rm")
        y += 30
    ar(d, (W - 340, 630), "التنسيقات دي بتتطبق على النظام كله بعد التثبيت، مش على المثبّت بس.",
       f(12), DIM, "rm")
    buttons(d)
    return mark(img)


def keyboard():
    img, d = base(3)
    title_block(d, "لوحة المفاتيح", "التخطيط الافتراضي جاي من اللغة اللي اخترتها، وبتقدر تضيف تخطيط تاني.")
    field(d, 40, 280, 380, "التخطيط", "مصري (eg)")
    field(d, 450, 280, 380, "تخطيط إضافي", "إنجليزي أمريكي (us)")
    card(d, [40, 400, W - 340, 520])
    ar(d, (W - 380, 424), "جرّب الكتابة هنا:", f(13, "SemiBold"), DIM, "rm")
    ar(d, (W - 380, 466), "السلام عليكم — 1234", f(19), INK, "rm")
    ar(d, (W - 340, 560), "التبديل بين التخطيطين: Alt + Shift", f(13), DIM, "rm")
    ar(d, (W - 340, 592), "نفس التخطيط بيتكتب في النظام المثبَّت.", f(12), DIM, "rm")
    buttons(d)
    return mark(img)


def disk():
    img, d = base(4)
    title_block(d, "إعداد القرص", "اختار الطريقة. أي حاجة هتتمسح على القرص مش بترجع.")
    card(d, [40, 236, W - 340, 318])
    ar(d, (W - 380, 256), "القرص المختار", f(12, "SemiBold"), DIM, "rm")
    en(d, (W - 380, 288), "/dev/nvme0n1 — 512 GB NVMe SSD", f(14, "SemiBold"), INK, "rm")
    ar(d, (48, 288), "متاح كمان: /dev/sdb — فلاشة USB 32 جيجا", f(11), DIM, "lm")
    opts = [("مسح القرص وتثبيت DEEPLINUX", "تقسيم تلقائي: EFI + جذر + Swap", True),
            ("استبدال قسم موجود", "بيثبت مكان قسم واحد، والباقي زي ما هو", False),
            ("تثبيت جنب النظام الحالي", "بيصغّر قسم ويحط DEEPLINUX جنبه", False),
            ("تقسيم يدوي", "أنت بتحدد كل قسم: الحجم، نظام الملفات، نقطة التركيب", False)]
    y = 348
    for label, sub, on in opts:
        radio(d, W - 340 - 34, y, label, on, sub=sub, font_size=14)
        y += 60
    check(d, W - 380, 606, "تشفير القرص (LUKS2) — بيسأل كلمة سر بعد كده", True)
    d.rounded_rectangle([40, 648, W - 340, 694], radius=10, fill=(38, 26, 12),
                        outline=(120, 80, 20), width=2)
    ar(d, (W - 380, 671), "تحذير: كل حاجة على القرص المختار هتتمسح. خد نسخة احتياطية الأول.",
       f(12, "SemiBold"), (245, 190, 110), "rm")
    buttons(d, "التالي", "رجوع")
    return mark(img)


def manual():
    img, d = base(4)
    title_block(d, "التقسيم اليدوي", "لكل قسم: الحجم، نظام الملفات، نقطة التركيب، والتشفير.")
    cols = [("القسم", W - 380), ("الحجم", W - 640), ("نظام الملفات", W - 790),
            ("نقطة التركيب", W - 940), ("تشفير", 130)]
    y = 246
    for name, x in cols:
        ar(d, (x, y), name, f(11, "Bold"), DIM, "rm")
    d.line([40, y + 18, W - 340, y + 18], fill=LINE, width=1)
    rows = [("/dev/nvme0n1p1", "512M", "fat32", "/boot/efi", True),
            ("/dev/nvme0n1p2", "480G", "ext4", "/", True),
            ("/dev/nvme0n1p3", "16G", "swap", "—", True),
            ("مساحة حرة", "14G", "—", "—", False)]
    y = 292
    for dev, size, fs, mp, enc in rows:
        en(d, (W - 380, y), dev, f(12, "SemiBold" if "nvme" in dev else "Regular"),
           INK if "nvme" in dev else DIM, "rm")
        en(d, (W - 640, y), size, f(12), INK, "rm")
        en(d, (W - 790, y), fs, f(12), INK if fs != "—" else DIM, "rm")
        en(d, (W - 940, y), mp, f(12), INK if mp != "—" else DIM, "rm")
        if enc:
            d.ellipse([118, y - 9, 136, y + 9], fill=VIO)
            ar(d, (128, y), "", f(10))
        d.line([40, y + 22, W - 340, y + 22], fill=(30, 26, 44), width=1)
        y += 48
    # أزرار الجدول
    x = 40
    for label in ["إضافة قسم", "حذف", "تعديل", "تشفير القسم"]:
        w = 150 if label == "تشفير القسم" else 110
        d.rounded_rectangle([x, 486, x + w, 524], radius=8, outline=LINE, width=2, fill=PANEL2)
        ar(d, (x + w / 2, 505), label, f(11, "SemiBold"), INK, "mm")
        x += w + 12
    card(d, [40, 546, W - 340, 632])
    ar(d, (W - 380, 566), "التشفير (LUKS2)", f(12, "Bold"), VIO, "rm")
    ar(d, (W - 380, 596), "الأقسام المقفولة بتتشفّر، وكلمة السر بتتحدد في الخطوة اللي بعدها.",
       f(12), DIM, "rm")
    buttons(d, "التالي", "رجوع")
    return mark(img)


def usb():
    img, d = base(4)
    title_block(d, "القرص — USB والأقراص الخارجية", "المثبّت بيقرا كل الأقراص المتوصلة: داخلية، خارجية، وفلاشات.")
    rows = [("/dev/nvme0n1", "512 GB", "NVMe SSD — داخلي", False),
            ("/dev/sdb", "32 GB", "USB flash — متوصل", True),
            ("/dev/sdc", "1 TB", "USB-HDD — خارجي", False),
            ("/dev/sr0", "—", "DVD drive", False)]
    y = 250
    for dev, size, kind, sel in rows:
        if sel:
            d.rounded_rectangle([40, y - 16, W - 340, y + 30], radius=10, fill=VIO_SOFT)
        d.ellipse([W - 374, y - 2, W - 354, y + 18], outline=VIO if sel else LINE,
                  width=3 if sel else 2, fill=BG)
        if sel:
            d.ellipse([W - 369, y + 3, W - 359, y + 13], fill=VIO)
        en(d, (W - 396, y + 8), dev, f(13, "SemiBold"), INK, "rm")
        en(d, (W - 540, y + 8), size, f(12), INK, "rm")
        ar(d, (W - 600, y + 8), kind, f(12), DIM, "rm")
        y += 58
    card(d, [40, 520, W - 340, 636])
    ar(d, (W - 380, 542), "قبل ما تكمل", f(12, "Bold"), VIO, "rm")
    ar(d, (W - 380, 572), "الفلاشة اللي أقلعت منها مش بتظهر كهدف، عشان منمسحهاش وهي شغالة.",
       f(12), INK, "rm")
    ar(d, (W - 380, 602), "النظام بيقلع من الفلاشة (ISO هجين)، وينفع تثبّته على فلاشة تانية.",
       f(12), DIM, "rm")
    buttons(d, "التالي", "رجوع")
    return mark(img)

def user():
    img, d = base(5)
    title_block(d, "حساب المستخدم", "ده الحساب اللي هتستخدمه في النظام بعد التثبيت.")
    field(d, 40, 265, 460, "الاسم الكامل", "عبد الفتاح عبد الحميد")
    field(d, 40, 355, 460, "اسم المستخدم", "deeplinux")
    field(d, 40, 445, 460, "كلمة المرور", "••••••••••••", "12 حرف على الأقل")
    field(d, 40, 560, 460, "تأكيد كلمة المرور", "••••••••••••")
    card(d, [540, 250, W - 340, 520])
    ar(d, (W - 380, 274), "إعدادات جاهزة من اختياراتك", f(14, "Bold"), VIO, "rm")
    ar(d, (W - 380, 310), "اللغة: العربية (مصر) — RTL", f(13), INK, "rm")
    ar(d, (W - 380, 340), "الكيبورد: مصري + إنجليزي", f(13), INK, "rm")
    ar(d, (W - 380, 370), "المنطقة الزمنية: القاهرة", f(13), INK, "rm")
    ar(d, (W - 380, 400), "أدوات درع: متثبتة وجاهزة", f(13), INK, "rm")
    ar(d, (W - 380, 458), "الحساب ده مش بيدخل بصلاحيات root تلقائياً.", f(12), DIM, "rm")
    buttons(d)
    return mark(img)


def summary():
    img, d = base(6)
    title_block(d, "الملخص", "راجع قبل ما نبدأ. أي حاجة مش عاجباك، ارجع وعدّلها.")
    card(d, [40, 246, W - 340, 560])
    rows = [("اللغة", "العربية (مصر) — ar_EG.UTF-8"),
            ("الاتجاه والتنسيقات", "من اليمين لليسار، تاريخ 29/12/2026، أرقام عربية"),
            ("لوحة المفاتيح", "مصري (eg) + إنجليزي أمريكي (us)"),
            ("القرص", "/dev/nvme0n1 — مسح كامل + تقسيم تلقائي"),
            ("المستخدم", "عبد الفتاح عبد الحميد (deeplinux)"),
            ("الإقلاع", "GRUB — UEFI و BIOS")]
    y = 280
    for k, v in rows:
        ar(d, (W - 380, y), k, f(13), DIM, "rm")
        ar(d, (W - 560, y), v, f(15, "SemiBold"), INK, "rm")
        d.line([60, y + 22, W - 380, y + 22], fill=LINE, width=1)
        y += 46
    ar(d, (W - 340, 590), "لما تدوس «ابدأ التثبيت» مفيش رجوع.", f(12, "SemiBold"), (245, 190, 110), "rm")
    buttons(d, "ابدأ التثبيت", "رجوع")
    return mark(img)


def progress():
    img, d = base(7)
    title_block(d, "جاري التثبيت", "متقفلش الجهاز. العملية بتاخد 10–20 دقيقة.")
    card(d, [40, 246, W - 340, 452])
    ar(d, (W - 380, 274), "بينسخ ملفات النظام…", f(18, "Bold"), INK, "rm")
    x0, x1, y0 = 80, W - 380, 340
    d.rounded_rectangle([x0, y0, x1, y0 + 14], radius=7, fill=(35, 30, 52))
    d.rounded_rectangle([x0, y0, x0 + int((x1 - x0) * 0.62), y0 + 14], radius=7, fill=VIO)
    ar(d, (x1, y0 + 44), "62%", f(14, "Bold"), VIO, "rm")
    ar(d, (x1, y0 + 80), "فاضل حوالي 7 دقايق", f(13), DIM, "rm")
    y = 490
    for label, state in [("تجهيز القرص", "تم"), ("نسخ الملفات", "شغال"),
                         ("كتابة اللغة والكيبورد", "شغال"), ("إعداد الإقلاع", "منتظر")]:
        colour = OK if state == "تم" else VIO if state == "شغال" else DIM
        d.ellipse([W - 340 - 20, y - 8, W - 340, y + 8], fill=colour)
        ar(d, (W - 380, y), label, f(15, "SemiBold" if state == "شغال" else "Regular"), INK, "rm")
        ar(d, (W - 380, y + 26), state, f(12), colour, "rm")
        y += 58
    buttons(d, "إلغاء", "تفاصيل")
    return mark(img)


def done():
    img, d = base(8)
    title_block(d, "خلص التثبيت", "النظام متثبت وجاهز. شيل فلاشة التثبيت وأعد التشغيل.")
    card(d, [40, 246, W - 340, 470])
    logo = Image.open(LOGO).convert("RGBA")
    lh = 96
    logo = logo.resize((int(logo.width * lh / logo.height), lh), Image.LANCZOS)
    img.paste(logo, (W - 340 - 40 - logo.width, 280), logo)
    tx = W - 340 - 40 - logo.width - 40
    ar(d, (tx, 290), "DEEPLINUX OS متثبت", f(21, "Bold"), INK, "rm")
    ar(d, (tx, 328), "هيقلع بالعربي، بنفس اللغة والكيبورد اللي اخترتهم.", f(14), DIM, "rm")
    ar(d, (tx, 360), "أدوات درع موجودة على سطح المكتب وفي القائمة.", f(13), DIM, "rm")
    ar(d, (W - 380, 420), "لو عايز تعيد التشغيل، اضغط الزرار اللي تحت.", f(13), DIM, "rm")
    check(d, W - 380, 500, "إعادة التشغيل الآن", True)
    buttons(d, "إنهاء", "تفاصيل")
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
        "installer-3-locale.png": locale(),
        "installer-4-keyboard.png": keyboard(),
        "installer-5-disk.png": disk(),
        "installer-5b-manual.png": manual(),
        "installer-5c-usb.png": usb(),
        "installer-6-user.png": user(),
        "installer-7-summary.png": summary(),
        "installer-8-progress.png": progress(),
        "installer-9-done.png": done(),
    }
    for old in os.listdir(a.out):
        if old.startswith("installer-") and old not in screens:
            os.remove(os.path.join(a.out, old))
    for name, im in screens.items():
        p = os.path.join(a.out, name)
        im.save(p, optimize=True)
        print(f"  {name:28s} {im.size[0]}x{im.size[1]}  {os.path.getsize(p)/1024:6.1f} KB")


if __name__ == "__main__":
    main()

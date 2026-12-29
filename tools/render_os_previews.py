#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""معاينات سطح مكتب DEEPLINUX OS — رسم، مش لقطات من نظام شغال.

كل صورة معلّمة PREVIEW تحت. الخلفية هي فن المستخدم الحقيقي، والشعار هو شعاره،
والمقاس 1280x800 عشان يتقرا من الموبايل.

    python3 tools/render_os_previews.py --out deeplinux/branding/os-previews
"""
import argparse
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BRAND = os.path.join(ROOT, "deeplinux", "branding")
WALL = os.path.join(BRAND, "assets", "deeplinux-wallpaper.png")
LOGO = os.path.join(BRAND, "logo", "deeplinux-logo-transparent.png")
FONT = os.path.join(BRAND, "fonts", "Cairo.ttf")
LATIN = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

W, H = 1280, 800
INK = (240, 238, 248)
DIM = (168, 163, 190)
FAINT = (120, 115, 145)
VIO = (124, 92, 255)
VIO_D = (86, 58, 210)
CYAN = (34, 211, 238)
PANEL_BG = (12, 10, 20)
WIN_BG = (18, 15, 28)
WIN_BAR = (26, 22, 40)
LINE = (46, 40, 68)
OK = (52, 211, 153)


ICONS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "deeplinux", "branding", "preview-icons")


def app_icon(name, size):
    p = os.path.join(ICONS_DIR, name + ".png")
    if not os.path.exists(p):
        return None
    return Image.open(p).convert("RGBA").resize((size, size), Image.LANCZOS)


def f(size, weight="Regular"):
    ft = ImageFont.truetype(FONT, size)
    try:
        ft.set_variation_by_name(weight)
    except Exception:
        pass
    return ft


def ar(d, xy, text, font, fill=INK, anchor="rm"):
    d.text(xy, text, font=font, fill=fill, anchor=anchor, direction="rtl", language="ar")


def lt(d, xy, text, font, fill=INK, anchor="lm"):
    d.text(xy, text, font=font, fill=fill, anchor=anchor)


def logo_img(height):
    im = Image.open(LOGO).convert("RGBA")
    return im.resize((int(im.width * height / im.height), height), Image.LANCZOS)


def wallpaper():
    im = Image.open(WALL).convert("RGB")
    s = max(W / im.width, H / im.height)
    im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.LANCZOS)
    x, y = (im.width - W) // 2, (im.height - H) // 2
    im = im.crop((x, y, x + W, y + H)).convert("RGBA")
    shade = Image.new("RGBA", (W, H), (8, 6, 14, 96))
    return Image.alpha_composite(im, shade)


def rr(d, box, r, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def _glyph_drawn(kind, size=26, colour=INK):
    """أيقونة بسيطة مرسومة (مفيش أيقونات نظام حقيقية في المعاينة)."""
    s = size
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    p = max(2, s // 12)
    if kind == "terminal":
        rr(d, (1, 2, s - 2, s - 3), 5, outline=colour, width=p)
        d.line([(s * 0.22, s * 0.34), (s * 0.42, s * 0.5), (s * 0.22, s * 0.66)],
               fill=colour, width=p, joint="curve")
        d.line([(s * 0.52, s * 0.68), (s * 0.78, s * 0.68)], fill=colour, width=p)
    elif kind == "folder":
        rr(d, (1, s * 0.28, s - 2, s - 3), 4, outline=colour, width=p)
        d.line([(1, s * 0.28), (s * 0.42, s * 0.28)], fill=colour, width=p)
        rr(d, (s * 0.12, s * 0.14, s * 0.46, s * 0.3), 3, outline=colour, width=p)
    elif kind == "gear":
        d.ellipse([s * 0.3, s * 0.3, s * 0.7, s * 0.7], outline=colour, width=p)
        for i in range(8):
            import math
            a = i * math.pi / 4
            cx, cy = s / 2, s / 2
            d.line([(cx + 0.28 * s * math.cos(a), cy + 0.28 * s * math.sin(a)),
                    (cx + 0.44 * s * math.cos(a), cy + 0.44 * s * math.sin(a))],
                   fill=colour, width=p)
    elif kind == "globe":
        d.ellipse([2, 2, s - 3, s - 3], outline=colour, width=p)
        d.ellipse([s * 0.34, 2, s * 0.66, s - 3], outline=colour, width=max(1, p - 1))
        d.line([(3, s / 2), (s - 3, s / 2)], fill=colour, width=max(1, p - 1))
    elif kind == "shield":
        d.polygon([(s / 2, 2), (s - 3, s * 0.22), (s - 3, s * 0.58),
                   (s / 2, s - 2), (3, s * 0.58), (3, s * 0.22)], outline=colour, width=p)
    elif kind == "monitor":
        rr(d, (2, 4, s - 3, s * 0.66), 4, outline=colour, width=p)
        d.line([(s / 2, s * 0.66), (s / 2, s * 0.84)], fill=colour, width=p)
        d.line([(s * 0.3, s * 0.86), (s * 0.7, s * 0.86)], fill=colour, width=p)
    elif kind == "file":
        d.polygon([(s * 0.24, 2), (s * 0.66, 2), (s * 0.8, s * 0.2),
                   (s * 0.8, s - 3), (s * 0.24, s - 3)], outline=colour, width=p)
    elif kind == "user":
        d.ellipse([s * 0.34, s * 0.12, s * 0.66, s * 0.44], outline=colour, width=p)
        d.arc([s * 0.18, s * 0.46, s * 0.82, s * 1.06], 180, 360, fill=colour, width=p)
    elif kind == "lock":
        rr(d, (s * 0.2, s * 0.44, s * 0.8, s - 3), 3, outline=colour, width=p)
        d.arc([s * 0.32, s * 0.1, s * 0.68, s * 0.5], 180, 360, fill=colour, width=p)
    elif kind == "wifi":
        for i, r in enumerate((0.16, 0.3, 0.44)):
            d.arc([s / 2 - r * s, s * 0.62 - r * s, s / 2 + r * s, s * 0.62 + r * s],
                  200, 340, fill=colour, width=max(1, p - 1))
        d.ellipse([s / 2 - 2, s * 0.6, s / 2 + 2, s * 0.64], fill=colour)
    elif kind == "battery":
        rr(d, (2, s * 0.32, s * 0.82, s * 0.7), 3, outline=colour, width=max(1, p - 1))
        d.rectangle([s * 0.84, s * 0.42, s * 0.94, s * 0.6], fill=colour)
        d.rectangle([5, s * 0.38, s * 0.6, s * 0.64], fill=colour)
    elif kind == "volume":
        d.polygon([(s * 0.18, s * 0.38), (s * 0.4, s * 0.38), (s * 0.6, s * 0.2),
                   (s * 0.6, s * 0.8), (s * 0.4, s * 0.62), (s * 0.18, s * 0.62)], fill=colour)
        d.arc([s * 0.5, s * 0.28, s * 0.86, s * 0.72], 300, 60, fill=colour, width=max(1, p - 1))
    return im


def panel(img, d, menu_open=False):
    d.rectangle([0, 0, W, 46], fill=PANEL_BG)
    d.line([0, 46, W, 46], fill=(255, 255, 255, 18), width=1)
    lg = logo_img(24)
    img.paste(lg, (W - 22 - lg.width, 11), lg)
    tx = W - 22 - lg.width - 10
    ar(d, (tx, 23), "DEEPLINUX", f(14, "Bold"), INK, "rm")
    # أيقونات سريعة
    x = tx - 90
    for kind in ("terminal", "folder", "globe", "gear"):
        img.paste(glyph(kind, 20, DIM), (x, 13), glyph(kind, 20, DIM))
        x -= 30
    # يسار: ساعة + مؤشرات
    lt(d, (22, 23), "22:05", f(14, "SemiBold"), INK, "lm")
    ar(d, (196, 23), "الثلاثاء ٢٩ ديسمبر", f(12), DIM, "rm")
    xi = 214
    for kind in ("battery", "volume", "wifi"):
        img.paste(glyph(kind, 18, DIM), (xi, 14), glyph(kind, 18, DIM))
        xi += 28
    # مؤشر اللغة
    d.ellipse([xi + 6, 12, xi + 28, 34], fill=(40, 32, 70), outline=VIO, width=1)
    ar(d, (xi + 17, 23), "ع", f(12, "Bold"), INK, "mm")


def dock(img, d, highlight=None):
    icons = [("terminal", "الطرفية"), ("shield", "درع"), ("globe", "المتصفح"),
             ("folder", "الملفات"), ("gear", "الإعدادات"), ("file", "المستندات")]
    n = len(icons)
    bw = n * 56 + 24
    x0 = (W - bw) // 2
    rr(d, (x0, H - 78, x0 + bw, H - 18), 16, fill=(14, 11, 24), outline=(62, 55, 88), width=1)
    x = x0 + 20
    for kind, label in icons:
        if highlight == kind:
            d.ellipse([x - 4, H - 74, x + 48, H - 22], fill=(60, 45, 110))
        img.paste(glyph(kind, 30, INK if highlight == kind else DIM), (x + 7, H - 63),
                  glyph(kind, 30, INK if highlight == kind else DIM))
        x += 56



GLYPH_ICONS = {
    "terminal": "terminal", "folder": "files", "globe": "firefox", "gear": "settings",
    "shield": "firewall", "brand": "brand", "file": "documents", "monitor": "monitor", "wifi": "wifi",
    "battery": "battery", "volume": "volume", "user": "users", "lock": "firewall",
    "download": "downloads", "home": "home", "search": "logs",
}


def glyph(kind, size=26, colour=INK):
    """Every icon on every surface comes from the Papirus set.

    The drawn shapes stay only as a last-resort fallback for a name the theme
    does not carry; nothing on the product surface is hand-drawn art.
    """
    name = GLYPH_ICONS.get(kind)
    if name:
        p = os.path.join(ICONS_DIR, name + ".png")
        if os.path.exists(p):
            return Image.open(p).convert("RGBA").resize((size, size), Image.LANCZOS)
    return _glyph_drawn(kind, size, colour)


def window(img, d, box, title, icon="terminal", body_bg=WIN_BG, radius=14):
    x0, y0, x1, y1 = box
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([x0 + 4, y0 + 10, x1 + 6, y1 + 12], radius=radius,
                                             fill=(0, 0, 0, 120))
    img.alpha_composite(shadow)
    d = ImageDraw.Draw(img)
    rr(d, box, radius, fill=body_bg, outline=LINE, width=1)
    d.rounded_rectangle([x0, y0, x1, y0 + 40], radius=radius, fill=WIN_BAR)
    d.rectangle([x0, y0 + 24, x1, y0 + 40], fill=WIN_BAR)
    ar(d, (x1 - 40, y0 + 20), title, f(13, "SemiBold"), INK, "rm")
    img.paste(glyph(icon, 18, DIM), (x1 - 32, y0 + 11), glyph(icon, 18, DIM))
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse([x0 + 16 + i * 18, y0 + 15, x0 + 26 + i * 18, y0 + 25], fill=c)
    return d


def mark(img, label):
    d = ImageDraw.Draw(img)
    d.rectangle([0, H - 26, W, H], fill=(16, 12, 26))
    d.text((14, H - 13), "PREVIEW — " + label, font=f(12, "SemiBold"), fill=(186, 181, 206), anchor="lm")


# ───────────────────────── الشاشات ─────────────────────────
def desktop():
    img = wallpaper()
    d = ImageDraw.Draw(img)
    panel(img, d)
    dock(img, d)
    # أيقونات سطح المكتب (يمين)
    items = [("brand", "درع"), ("brand", "المثبّت"), ("folder", "المستندات")]
    y = 90
    for kind, label in items:
        rr(d, (W - 104, y, W - 28, y + 62), 12, fill=(26, 22, 40))
        img.paste(glyph(kind, 30, INK), (W - 81, y + 8), glyph(kind, 30, INK))
        ar(d, (W - 66, y + 50), label, f(10), INK, "mm")
        y += 78
    # بطاقة ترحيب
    rr(d, (56, 150, 470, 300), 16, fill=(14, 11, 22), outline=(62, 55, 88), width=1)
    lg = logo_img(46)
    img.paste(lg, (56 + 24, 172), lg)
    ar(d, (470 - 28, 180), "أهلاً يا عبد الفتاح", f(19, "Bold"), INK, "rm")
    ar(d, (470 - 28, 214), "DEEPLINUX OS 1.0 — 60 أداة بالعربي، جاهزة.", f(12), DIM, "rm")
    rr(d, (56 + 24, 246, 200, 282), 9, fill=VIO)
    ar(d, (56 + 24 + 88, 264), "افتح درع", f(12, "Bold"), (255, 255, 255), "mm")
    rr(d, (212, 246, 330, 282), 9, fill=None, outline=LINE, width=1)
    ar(d, (271, 264), "دليل الاستخدام", f(12), DIM, "mm")
    mark(img, "سطح مكتب DEEPLINUX OS — رسم تصميمي")
    return img


def menu():
    img = wallpaper()
    d = ImageDraw.Draw(img)
    panel(img, d)
    dock(img, d)
    box = (W - 430, 52, W - 16, 560)
    rr(d, box, 16, fill=(14, 11, 24), outline=LINE, width=1)
    d.ellipse([W - 90, 68, W - 62, 96], fill=(40, 32, 70), outline=VIO, width=1)
    ar(d, (W - 76, 82), "ع", f(13, "Bold"), INK, "mm")
    ar(d, (W - 104, 74), "عبد الفتاح", f(14, "Bold"), INK, "rm")
    ar(d, (W - 104, 96), "deeplinux@DEEPLINUX-OS", f(11), FAINT, "rm")
    rr(d, (W - 414, 112, W - 32, 148), 9, fill=(26, 21, 42), outline=LINE, width=1)
    ar(d, (W - 430, 130), "دوّر على تطبيق أو أداة…", f(12), FAINT, "rm")
    # الفئات (يمين) + التطبيقات (شمال)
    cats = ["المفضلة", "الأمن السيبراني", "الشبكات", "التحليل الجنائي",
            "التطوير", "الرسومات", "الإنترنت", "النظام", "الإعدادات"]
    y = 172
    for i, c in enumerate(cats):
        if i == 0:
            rr(d, (W - 420, y - 15, W - 300, y + 15), 8, fill=(48, 36, 88))
        ar(d, (W - 412, y), c, f(12, "SemiBold" if i == 0 else "Regular"),
           INK if i == 0 else DIM, "rm")
        y += 32
    apps = [("shield", "درع — أدوات الأمن"), ("terminal", "الطرفية"), ("globe", "Firefox"),
            ("folder", "مدير الملفات"), ("monitor", "مثبّت DEEPLINUX"),
            ("gear", "الإعدادات"), ("file", "محرر النصوص"), ("wifi", "الشبكة")]
    y = 172
    for kind, label in apps:
        rr(d, (W - 296, y - 15, W - 44, y + 17), 9, fill=(26, 22, 40))
        img.paste(glyph(kind, 20, INK), (W - 66, y - 8), glyph(kind, 20, INK))
        ar(d, (W - 78, y), label, f(12), INK, "rm")
        y += 40
    ar(d, (W - 32, 536), "Esc للإغلاق · 9 أقسام · 60 أداة", f(11), FAINT, "rm")
    mark(img, "قائمة التطبيقات مفتوحة — رسم تصميمي")
    return img

def apps():
    img = wallpaper()
    d = ImageDraw.Draw(img)
    panel(img, d)
    dock(img, d)
    box = (56, 64, W - 56, 618)
    window(img, d, box, "كل التطبيقات - DEEPLINUX OS", "monitor")
    d = ImageDraw.Draw(img)
    rr(d, (box[0] + 1, box[1] + 41, box[2] - 1, box[3] - 1), 0, fill=(16, 13, 26))
    rr(d, (box[0] + 20, box[1] + 52, box[2] - 20, box[1] + 92), 10,
       fill=(26, 21, 42), outline=LINE, width=1)
    ar(d, (box[2] - 40, box[1] + 72), "ابحث عن تطبيق أو أداة", f(13), FAINT, "rm")
    lt(d, (box[0] + 34, box[1] + 72), "Ctrl+K", f(11), FAINT, "lm")
    chips = ['الكل', 'الأمن', 'الشبكة', 'التحليل الجنائي', 'التطوير', 'الإنترنت', 'النظام', 'الإعدادات']
    x = box[2] - 20
    for i, c in enumerate(chips):
        wid = d.textlength(c, font=f(11)) + 28
        rr(d, (x - wid, box[1] + 104, x, box[1] + 132), 14,
           fill=(58, 42, 106) if i == 0 else (26, 21, 42), outline=LINE, width=1)
        ar(d, (x - wid / 2, box[1] + 118), c, f(11), INK if i == 0 else DIM, "mm")
        x -= wid + 8
    tiles = [('terminal', 'Terminal'), ('firefox', 'Firefox'), ('files', 'Files'),
             ('editor', 'Text Editor'), ('settings', 'Settings'), ('network', 'Network'),
             ('software', 'Software'), ('logs', 'Logs'),
             ('burpsuite', 'Burp Suite'), ('wireshark', 'Wireshark'), ('nmap', 'nmap'),
             ('metasploit', 'Metasploit'), ('ghidra', 'Ghidra'), ('zaproxy', 'ZAP'),
             ('autopsy', 'Autopsy'), ('sqlmap', 'sqlmap'),
             ('python', 'Python'), ('git', 'Git'), ('code', 'Code'),
             ('monitor', 'System Monitor'), ('archive', 'Archives'), ('updates', 'Updates'),
             ('users', 'Users'), ('power', 'Power'), ('mail', 'Mail'), ('tor', 'Tor'),
             ('wifi', 'Wi-Fi'), ('firewall', 'Firewall'), ('dev', 'Development'),
             ('internet', 'Internet'), ('graphics', 'Graphics'), ('system', 'System')]
    cols = 8
    gw = (box[2] - box[0] - 40) / cols
    y0 = box[1] + 150
    rh = 98
    for i, (name, label) in enumerate(tiles):
        cx = box[2] - 20 - gw * (i % cols) - gw / 2
        cy = y0 + (i // cols) * rh
        ic = app_icon(name, 46)
        if ic is not None:
            img.paste(ic, (int(cx - 23), int(cy)), ic)
        ar(d, (cx, cy + 62), label, f(10.5), INK, "mm")
    ar(d, (box[2] - 20, box[3] - 22), "60 أداة في 8 أقسام - كل أداة ليها مدخلها",
       f(11), FAINT, "rm")
    ar(d, (box[0] + 20, box[3] - 22), "صفحة 1 من 3", f(11), FAINT, "lm")
    mark(img, "صفحة التطبيقات: بحث فوق، أقسام، شبكة بتتمدد مع الشاشة - رسم تصميمي")
    return img


def files():
    img = wallpaper()
    d = ImageDraw.Draw(img)
    panel(img, d)
    dock(img, d, highlight="folder")
    box = (110, 90, W - 110, H - 120)
    window(img, d, box, "الملفات — /home/deeplinux", "folder")
    d = ImageDraw.Draw(img)
    sb = 220
    sx = box[2] - sb
    rr(d, (sx, box[1] + 41, box[2] - 1, box[3] - 1), 0, fill=(22, 18, 34))
    ar(d, (box[2] - 24, box[1] + 66), "الأماكن", f(12, "Bold"), DIM, "rm")
    places = [("folder", "الرئيسية"), ("file", "المستندات"), ("folder", "التنزيلات"),
              ("monitor", "سطح المكتب"), ("shield", "مشاريع درع"), ("globe", "الشبكة")]
    y = box[1] + 104
    for kind, label in places:
        sel = label == "الرئيسية"
        if sel:
            rr(d, (sx + 12, y - 16, box[2] - 12, y + 16), 8, fill=(48, 36, 88))
        img.paste(glyph(kind, 16, DIM), (sx + 26, y - 8), glyph(kind, 16, DIM))
        ar(d, (box[2] - 26, y), label, f(12), INK if sel else DIM, "rm")
        y += 36
    ar(d, (sx - 24, box[1] + 66), "الرئيسية  ›  مشاريع درع", f(12), DIM, "rm")
    rows = [("folder", "المستندات", "مجلد", "٢٩ ديسمبر ٢٢:٠٤"),
            ("folder", "التنزيلات", "مجلد", "٢٩ ديسمبر ٢١:٥٠"),
            ("shield", "der3", "مجلد مشروع", "٢٩ ديسمبر ٢٢:٠١"),
            ("file", "ملاحظات-البناء.md", "٣٫٢ كيلوبايت", "٢٩ ديسمبر ٢١:٥٨"),
            ("file", "deeplinux-1.0-live-amd64.iso", "٣٫٤ جيجابايت", "٢٩ ديسمبر ٢١:٤٧"),
            ("file", "دليل-درع.pdf", "١٫١ ميجابايت", "٢٩ ديسمبر ٢٠:١٢")]
    y = box[1] + 110
    d.line([box[0] + 24, y - 20, sx - 24, y - 20], fill=LINE, width=1)
    for kind, name, kindtxt, date in rows:
        if name == "der3":
            rr(d, (box[0] + 18, y - 14, sx - 18, y + 30), 8, fill=(48, 36, 88))
        img.paste(glyph(kind, 22, INK), (sx - 60, y - 2), glyph(kind, 22, INK))
        ar(d, (sx - 78, y + 8), name, f(13, "SemiBold" if name == "der3" else "Regular"), INK, "rm")
        ar(d, (box[0] + 440, y + 8), kindtxt, f(11), DIM, "rm")
        ar(d, (box[0] + 200, y + 8), date, f(11), FAINT, "rm")
        y += 54
    mark(img, "مدير الملفات — رسم تصميمي")
    return img

def terminal():
    img = wallpaper()
    d = ImageDraw.Draw(img)
    panel(img, d)
    dock(img, d, highlight="terminal")
    box = (70, 90, W - 70, H - 96)
    window(img, d, box, "kitty — zsh", "terminal", body_bg=(10, 8, 16))
    d = ImageDraw.Draw(img)
    mono = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 14)
    mono_b = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 14)
    # tab bar
    ty = box[1] + 42
    d.rectangle([box[0] + 1, ty, box[2] - 1, ty + 30], fill=(22, 18, 36))
    d.rectangle([box[0] + 1, ty, box[0] + 210, ty + 30], fill=(10, 8, 16))
    lt(d, (box[0] + 18, ty + 15), "1  zsh", mono, INK)
    lt(d, (box[0] + 200, ty + 15), "+", mono_b, DIM)
    lt(d, (box[0] + 236, ty + 15), "2  der3 doctor", mono, FAINT)
    ar(d, (box[2] - 24, ty + 15), "", mono)
    x = box[0] + 22
    y = ty + 52
    L = [
        ("DEEPLINUX OS 1.0", mono_b, CYAN),
        ("GO DEEP. THINK BEYOND.", mono, DIM),
        ("60 tools · 8 sections · 'der3 doctor' shows what is installed", mono, FAINT),
        ("", mono, DIM),
        ("deeplinux@deeplinux-os ~ ❯ der3", mono_b, INK),
        ("SECTION            TOOLS   READY   WHAT IT IS", mono_b, DIM),
        ("Reconnaissance     10      10      Map the network before touching anything.", mono, INK),
        ("Web                13      13      Paths, versions, known issues.", mono, INK),
        ("Passwords          6       6       Hash cracking and wordlists.", mono, INK),
        ("Wireless           5       5       Scan and test wireless networks.", mono, INK),
        ("", mono, DIM),
        ("deeplinux@deeplinux-os ~ ❯ der3 show nmap", mono_b, INK),
        ("  nmap  Port and service scanner", mono_b, CYAN),
        ("  Reconnaissance · level: Beginner · installed", mono, DIM),
        ("  example: nmap -sV -T4 192.168.1.0/24", mono, OK),
        ("", mono, DIM),
        ("deeplinux@deeplinux-os ~ ❯ der3 find w", mono_b, INK),
        ("", mono, DIM),
        ("deeplinux@deeplinux-os ~ ❯ ", mono_b, INK),
    ]
    ghost_at = None
    for text, font, colour in L:
        if text:
            lt(d, (x, y), text, font, colour)
            if "find w" in text:
                ghost_at = (x + d.textlength(text, font=mono_b), y)
        y += 24
    if ghost_at:
        lt(d, ghost_at, "ifi", mono, (105, 100, 135))
    # hint bar
    d.rectangle([box[0] + 1, box[3] - 34, box[2] - 1, box[3] - 1], fill=(22, 18, 36))
    lt(d, (box[0] + 20, box[3] - 17),
       "Ctrl+P palette   ·   Ctrl+R history   ·   Ctrl+Shift+F search   ·   Ctrl+Shift+E links   ·   Ctrl+Shift+T tab   ·   Ctrl+Shift+\\ split",
       ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 12), FAINT)
    mark(img, "الطرفية (zsh) — المحتوى إنجليزي بالكامل — رسم تصميمي")
    return img
def settings():
    img = wallpaper()
    d = ImageDraw.Draw(img)
    panel(img, d)
    dock(img, d, highlight="gear")
    box = (110, 90, W - 110, H - 116)
    window(img, d, box, "الإعدادات — اللغة والمنطقة", "gear")
    d = ImageDraw.Draw(img)
    cats = [("gear", "المظهر"), ("monitor", "الشاشة"), ("globe", "اللغة والمنطقة"),
            ("wifi", "الشبكة"), ("volume", "الصوت"), ("user", "المستخدمون"),
            ("lock", "الخصوصية"), ("file", "التطبيقات")]
    y = box[1] + 84
    for kind, label in cats:
        sel = label == "اللغة والمنطقة"
        if sel:
            rr(d, (box[2] - 236, y - 16, box[2] - 14, y + 18), 9, fill=(48, 36, 88))
        img.paste(glyph(kind, 18, INK if sel else DIM), (box[2] - 60, y - 8),
                  glyph(kind, 18, INK if sel else DIM))
        ar(d, (box[2] - 76, y), label, f(12, "SemiBold" if sel else "Regular"),
           INK if sel else DIM, "rm")
        y += 44
    x0 = box[0] + 26
    xr = box[2] - 300
    ar(d, (xr, box[1] + 78), "اللغة والمنطقة", f(17, "Bold"), INK, "rm")
    ar(d, (xr, box[1] + 108), "بتتطبق على النظام كله بعد إعادة الدخول.", f(11), DIM, "rm")
    fields = [("اللغة", "العربية (مصر)"), ("المنطقة", "مصر"),
              ("تنسيق التاريخ", "٢٩/١٢/٢٠٢٦"), ("تنسيق الأرقام", "١٢٣٬٤٥٦"),
              ("اتجاه الواجهة", "من اليمين لليسار"), ("المنطقة الزمنية", "القاهرة (UTC+2)")]
    y = box[1] + 148
    for label, value in fields:
        ar(d, (xr, y), label, f(12), DIM, "rm")
        rr(d, (x0, y - 17, xr - 150, y + 17), 8, fill=(28, 23, 44), outline=LINE, width=1)
        ar(d, (xr - 164, y), value, f(12), INK, "rm")
        y += 50
    rr(d, (x0, y + 4, xr - 150, y + 44), 9, fill=(28, 23, 44), outline=LINE, width=1)
    ar(d, (xr - 164, y + 24), "الخلفية: صورة DEEPLINUX (الوحيدة المتاحة)", f(12), INK, "rm")
    mark(img, "إعدادات اللغة والمنطقة — رسم تصميمي")
    return img

def about():
    img = wallpaper()
    d = ImageDraw.Draw(img)
    panel(img, d)
    dock(img, d)
    box = (250, 100, W - 250, H - 120)
    window(img, d, box, "حول النظام", "monitor")
    d = ImageDraw.Draw(img)
    lg = logo_img(84)
    img.paste(lg, ((W - lg.width) // 2, box[1] + 62), lg)
    ar(d, (W / 2, box[1] + 172), "DEEPLINUX OS 1.0", f(24, "Bold"), INK, "mm")
    lt(d, (W / 2, box[1] + 206), "GO DEEP. THINK BEYOND.", f(11, "SemiBold"), CYAN, "mm")
    ar(d, (W / 2, box[1] + 236), "نظام أمن سيبراني — الإنجليزية هي الافتراضي، والعربية لغة تانية كاملة", f(12), DIM, "mm")
    rows = [("النواة", "Linux® 6.x — amd64"), ("سطح المكتب", "XFCE 4.20"),
            ("اللغة", "العربية (مصر) — ar_EG.UTF-8"), ("المثبّت", "Calamares 3.4"),
            ("أدوات درع", "60 أداة موثّقة بالعربي")]
    y = box[1] + 282
    for label, value in rows:
        ar(d, (box[2] - 40, y), label, f(12), DIM, "rm")
        ar(d, (box[2] - 190, y), value, f(12, "SemiBold"), INK, "rm")
        d.line([box[0] + 40, y + 22, box[2] - 40, y + 22], fill=LINE, width=1)
        y += 44
    ar(d, (W / 2, box[3] - 56), "صنع وتطوير: عبد الفتاح عبد الحميد · الترخيص GPL-3.0-or-later",
       f(12, "SemiBold"), DIM, "mm")
    ar(d, (W / 2, box[3] - 30),
       "Linux® علامة مسجلة لـ Linus Torvalds — تُستخدم وصفياً، ومفيش أي ارتباط أو رعاية",
       f(9), FAINT, "mm")
    mark(img, "حول النظام — رسم تصميمي")
    return img

def login():
    img = wallpaper()
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 46], fill=(10, 8, 16))
    ar(d, (W - 24, 23), "22:05", f(14, "SemiBold"), INK, "rm")
    ar(d, (W - 86, 23), "الثلاثاء ٢٩ ديسمبر", f(12), DIM, "rm")
    x = 26
    for name, label in (("power", ""), ("session", "XFCE"), ("keyboard", "US")):
        ic = app_icon(name, 18)
        if ic is not None:
            img.paste(ic, (int(x), 14), ic)
        x += 26
        if label:
            lt(d, (x, 23), label, f(12), DIM, "lm")
            x += d.textlength(label, font=f(12)) + 12
    cw, ch = 520, 384
    cx, cy = (W - cw) // 2, 196
    lg = logo_img(64)
    img.paste(lg, ((W - lg.width) // 2, cy - 92), lg)
    rr(d, (cx, cy, cx + cw, cy + ch), 20, fill=(13, 10, 21), outline=(64, 56, 92), width=1)
    av = 96
    ax, ay = W // 2 - av // 2, cy + 28
    d.ellipse([ax - 2, ay - 2, ax + av + 2, ay + av + 2], outline=VIO, width=2)
    d.ellipse([ax, ay, ax + av, ay + av], fill=(40, 32, 70))
    ar(d, (W // 2, ay + av // 2), "ع", f(30, "Bold"), INK, "mm")
    ar(d, (W // 2, ay + av + 26), "عبد الفتاح عبد الحميد", f(18, "Bold"), INK, "mm")
    lt(d, (W // 2, ay + av + 50), "deeplinux-os", f(11), FAINT, "mm")
    fx0, fx1 = cx + 40, cx + cw - 40
    fy0, fy1 = ay + av + 62, ay + av + 110
    rr(d, (fx0, fy0, fx1, fy1), 11, fill=(24, 19, 38), outline=VIO, width=2)
    lock = app_icon("lock", 18)
    if lock is not None:
        img.paste(lock, (int(fx1 - 34), int(fy0 + 16)), lock)
    ar(d, (fx1 - 52, (fy0 + fy1) // 2), "\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022",
       f(15, "Bold"), INK, "rm")
    eye = app_icon("reveal", 18)
    if eye is not None:
        img.paste(eye, (int(fx0 + 16), int(fy0 + 16)), eye)
    wy = fy1 + 16
    warn = app_icon("warning", 16)
    if warn is not None:
        img.paste(warn, (int(W // 2 + 78), int(wy - 2)), warn)
    ar(d, (W // 2 + 56, wy + 6), "Caps Lock شغال", f(12), (255, 190, 90), "rm")
    by = cy + ch - 60
    rr(d, (W // 2 - 90, by, W // 2 + 90, by + 40), 10, fill=VIO)
    ar(d, (W // 2, by + 20), "تسجيل الدخول", f(13, "Bold"), (255, 255, 255), "mm")
    ar(d, (W // 2, cy + ch + 36),
       "دخول Enter      ·      تنقّل Tab      ·      مسح Esc      ·      الجلسة F1      ·      اللغة F2",
       f(12), (212, 208, 232), "mm")
    ar(d, (W // 2, cy + ch + 72), "DEEPLINUX OS 1.0", f(11, "Bold"), DIM, "mm")
    mark(img, "شاشة الدخول (slick-greeter) — رسم تصميمي")
    return img


def multiwindow():
    img = wallpaper()
    d = ImageDraw.Draw(img)
    panel(img, d)
    dock(img, d)
    fb = (330, 110, W - 40, H - 150)
    window(img, d, fb, "الملفات — مشاريع درع", "folder")
    d = ImageDraw.Draw(img)
    for i, name in enumerate(["der3", "branding", "site", "tests"]):
        y = fb[1] + 90 + i * 46
        kind = "file" if name == "tests" else "folder"
        img.paste(glyph(kind, 20, DIM), (fb[2] - 60, y - 8), glyph(kind, 20, DIM))
        ar(d, (fb[2] - 76, y), name, f(12), INK, "rm")
    ab = (450, 170, 1000, 330)
    window(img, d, ab, "حول النظام", "monitor")
    d = ImageDraw.Draw(img)
    lg = logo_img(38)
    img.paste(lg, (ab[0] + 26, ab[1] + 62), lg)
    ar(d, (ab[2] - 26, ab[1] + 66), "DEEPLINUX OS 1.0", f(15, "Bold"), INK, "rm")
    ar(d, (ab[2] - 26, ab[1] + 94), "60 أداة · عربي كامل · XFCE", f(11), DIM, "rm")
    ar(d, (ab[2] - 26, ab[1] + 122), "صنع وتطوير: عبد الفتاح عبد الحميد", f(11), DIM, "rm")
    tb = (120, 330, 760, H - 90)
    window(img, d, tb, "الطرفية", "terminal", body_bg=(10, 8, 16))
    d = ImageDraw.Draw(img)
    y = tb[1] + 66
    for text, colour in [("deeplinux@deeplinux-os:~$ der3 find wifi", INK),
                         ("3 أدوات: wifite · reaver · bettercap", OK),
                         ("deeplinux@deeplinux-os:~$ der3 run nmap", INK),
                         ("…", DIM)]:
        ar(d, (tb[2] - 26, y), text, f(12), colour, "rm")
        y += 28
    mark(img, "أكثر من نافذة مع بعض — رسم تصميمي")
    return img

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "deeplinux", "branding", "os-previews"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    screens = {
        "os-1-desktop.png": desktop(),
        "os-2-menu.png": menu(),
        "os-3-apps.png": apps(),
        "os-4-files.png": files(),
        "os-5-terminal.png": terminal(),
        "os-6-settings.png": settings(),
        "os-7-about.png": about(),
        "os-8-login.png": login(),
        "os-9-multiwindow.png": multiwindow(),
    }
    for name, im in screens.items():
        p = os.path.join(a.out, name)
        im.convert("RGB").save(p, optimize=True)
        print(f"  {name:24s} {im.size[0]}x{im.size[1]}  {os.path.getsize(p)/1024:6.1f} KB")


if __name__ == "__main__":
    main()

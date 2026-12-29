#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DEEPLINUX OS 1.0 — إشعارات على نموذج iOS 26 (رسم تصميمي).

الزجاج محسوب: بناخد البكسلات اللي تحت الكارت ونعمل عليها Gaussian blur بنفس
قوة picom، وبعدين طبقة لون خفيفة + حد رفيع بيلقط النور + ظل ناعم. مفيش لمعة زيادة.

الحالات التلاتة:
  1) إشعار واحد مفتوح
  2) ستاك مطويّ (الأحدث فوق، والحواف اللي تحته بتبان)
  3) ستاك مفرود (fan out)
"""
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "deeplinux", "branding", "assets")
ICONS = os.path.join(ROOT, "deeplinux", "branding", "preview-icons")
FONTS = os.path.join(ROOT, "deeplinux", "branding", "fonts")
OUT = os.path.join(ROOT, "deeplinux", "branding", "os-previews-notify")

FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
CAIRO = os.path.join(FONTS, "Cairo.ttf")

CARD_W = 460          # أوسع بكتير من قبل
PAD = 22              # حشو داخلي سخي
RADIUS = 30           # زوايا كبيرة متساوية
PANEL = 44            # ارتفاع الشريط العلوي
MARGIN = 18           # مسافة ثابتة تحت الشريط
GAP = 14


def font(size, bold=False, arabic=False):
    if arabic and os.path.exists(CAIRO):
        return ImageFont.truetype(CAIRO, int(size))
    return ImageFont.truetype(FONT_B if bold else FONT_R, int(size))


def wallpaper(w, h, bright=1.0):
    img = Image.open(os.path.join(ASSETS, "deeplinux-wallpaper.png")).convert("RGB")
    sw, sh = img.size
    scale = max(w / sw, h / sh)
    img = img.resize((int(sw * scale) + 1, int(sh * scale) + 1), Image.LANCZOS)
    left, top = (img.width - w) // 2, (img.height - h) // 2
    img = img.crop((left, top, left + w, top + h))
    if bright != 1.0:
        from PIL import ImageEnhance
        img = ImageEnhance.Brightness(img).enhance(bright)
    return img


def mask_round(size, radius):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius, fill=255)
    return m


def glass(base, box, radius=RADIUS, blur=30, light=False, tint=0.14):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    behind = base.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(blur))
    mask = mask_round((w, h), radius)
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    card.paste(behind, (0, 0), mask)
    fill = (255, 255, 255, int(255 * (0.60 if light else tint)))
    card = Image.alpha_composite(card, Image.composite(
        Image.new("RGBA", (w, h), fill), Image.new("RGBA", (w, h), (0, 0, 0, 0)), mask))
    edge = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(edge).rounded_rectangle(
        [0, 0, w - 1, h - 1], radius=radius,
        outline=(255, 255, 255, 210 if light else 105), width=1)
    card = Image.alpha_composite(card, edge)
    return card


def drop_shadow(base, box, radius=RADIUS, blur=22, alpha=105, dy=8):
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle(
        [box[0], box[1] + dy, box[2], box[3] + dy], radius=radius, fill=(0, 0, 0, alpha))
    return Image.alpha_composite(base, layer.filter(ImageFilter.GaussianBlur(blur)))


def icon_tile(base, x, y, name, size=44):
    path = os.path.join(ICONS, name + ".png")
    if os.path.exists(path):
        im = Image.open(path).convert("RGBA").resize((size, size), Image.LANCZOS)
        base.paste(im, (x, y), im)
        return
    d = ImageDraw.Draw(base)
    d.rounded_rectangle([x, y, x + size, y + size], radius=12, fill=(90, 70, 150))


def action_pill(d, x, y, label, fnt, filled, light):
    w = d.textlength(label, font=fnt) + 44
    h = 40
    if filled:
        d.rounded_rectangle([x, y, x + w, y + h], radius=h // 2, fill=(124, 92, 255))
        colour = (255, 255, 255)
    else:
        d.rounded_rectangle([x, y, x + w, y + h], radius=h // 2,
                            outline=(255, 255, 255, 110) if not light else (0, 0, 0, 70),
                            width=1)
        colour = (238, 236, 248) if not light else (28, 24, 40)
    d.text((x + w / 2, y + h / 2), label, font=fnt, fill=colour, anchor="mm")
    return w


def wrap(d, text, fnt, max_w, max_lines=2):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if d.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
            if len(lines) == max_lines:
                break
    if cur and len(lines) < max_lines:
        lines.append(cur)
    return lines


def card_height(d, body_lines, has_actions, big=False):
    h = PAD + 44 + 14                      # أيقونة + مسافة
    h += 22 * body_lines + 6               # النص
    if has_actions:
        h += 52                            # صف الأزرار
    h += PAD - 6
    return h + (10 if big else 0)


def draw_card(base, box, app, body, actions, lang="en", light=False, blur=30, time_pad=0):
    base = drop_shadow(base, box)
    layer = glass(base, box, blur=blur, light=light)
    base.paste(layer, (box[0], box[1]), layer)
    d = ImageDraw.Draw(base)
    x0, y0, x1, _ = box
    ink = (18, 15, 28) if light else (247, 245, 252)
    dim = (92, 86, 112) if light else (196, 192, 214)

    rtl = lang == "ar"
    if rtl:
        # في العربي الأيقونة على اليمين والنص بيبدأ من اليمين
        icon_tile(base, x1 - PAD - 44, y0 + PAD, app.get("icon", "updates"))
        d.text((x1 - PAD - 44 - 14, y0 + PAD + 12), app["name"],
               font=font(17, bold=True, arabic=True), fill=ink, anchor="rm")
        d.text((x0 + PAD + time_pad, y0 + PAD + 12), app["time"],
               font=font(13, arabic=True), fill=dim, anchor="lm")
    else:
        icon_tile(base, x0 + PAD, y0 + PAD, app.get("icon", "updates"))
        d.text((x0 + PAD + 44 + 14, y0 + PAD + 12), app["name"],
               font=font(17, bold=True, arabic=False), fill=ink, anchor="lm")
        d.text((x1 - PAD - time_pad, y0 + PAD + 12), app["time"],
               font=font(13, arabic=False), fill=dim, anchor="rm")

    bf = font(15, arabic=(lang == "ar"))
    by = y0 + PAD + 44 + 12
    for line in wrap(d, body, bf, (x1 - PAD) - (x0 + PAD)):
        if rtl:
            d.text((x1 - PAD, by), line, font=bf, fill=ink, anchor="rm")
        else:
            d.text((x0 + PAD, by), line, font=bf, fill=ink, anchor="lm")
        by += 22

    if actions:
        ay = box[3] - PAD - 40
        if lang == "ar":
            # من اليمين للشمال: الإجراء الأساسي أول حاجة تقع عليها العين
            ax = x1 - PAD
            for label, filled in actions:
                fnt = font(14, bold=filled, arabic=True)
                w = int(d.textlength(label, font=fnt)) + 44
                action_pill(d, ax - w, ay, label, fnt, filled, light)
                ax -= w + 10
        else:
            ax = x0 + PAD
            for label, filled in actions:
                ax += action_pill(d, ax, ay, label, font(14, bold=filled, arabic=False),
                                  filled, light) + 10
    return base


def peek_card(base, box, radius=RADIUS, light=False):
    """حواف الكروت اللي تحت في الستاك — زجاج من غير محتوى."""
    base = drop_shadow(base, box, alpha=70)
    layer = glass(base, box, radius=radius, blur=26, light=light, tint=0.10)
    base.paste(layer, (box[0], box[1]), layer)
    return base


def scene(kind, w=1600, h=1000, light=False, lang="en"):
    base = wallpaper(w, h, bright=1.35 if light else 1.0).convert("RGBA")
    d = ImageDraw.Draw(base)
    right = w - 26
    top = PANEL + MARGIN
    x0 = right - CARD_W

    texts = {
        "en": {
            "updates": {"name": "DEEPLINUX Updates", "time": "now", "icon": "papirus-software-update"},
            "fw": {"name": "Firewall", "time": "2m ago", "icon": "papirus-security"},
            "notes": {"name": "DEEPLINUX System", "time": "12m ago", "icon": "papirus-snapshot"},
            "updates_body": "6 updates are ready. They downloaded in the background — install when you want.",
            "fw_body": "3 connection attempts on port 22 were blocked in the last hour.",
            "notes_body": "The system snapshot taken before the last update is ready to roll back to.",
            "install": "Install", "hide": "Hide", "review": "Review", "restore": "Restore",
            "more": "+3", "single": "single notification",
        },
        "ar": {
            "updates": {"name": "تحديثات DEEPLINUX", "time": "الآن", "icon": "papirus-software-update"},
            "fw": {"name": "الجدار الناري", "time": "من دقيقتين", "icon": "papirus-security"},
            "notes": {"name": "نظام DEEPLINUX", "time": "من ١٢ دقيقة", "icon": "papirus-snapshot"},
            "updates_body": "٦ تحديثات جاهزة، نزلت في الخلفية — ثبّتها وقت ما تحب.",
            "fw_body": "اتحجب ٣ محاولات اتصال على المنفذ ٢٢ في آخر ساعة.",
            "notes_body": "نسخة النظام اللي اتاخدت قبل آخر تحديث جاهزة للرجوع ليها.",
            "install": "ثبّت", "hide": "إخفاء", "review": "راجع", "restore": "رجّع",
            "more": "+٣", "single": "إشعار واحد",
        },
    }[lang]

    # كارت الإشعارات: نحدد الارتفاع من طول النص
    probe = ImageDraw.Draw(base)
    bf = font(15, arabic=(lang == "ar"))
    n_lines = len(wrap(probe, texts["updates_body"], bf, CARD_W - 2 * PAD))
    c1_h = card_height(probe, n_lines, True)

    if kind == "single":
        box = (int(x0), int(top), int(right), int(top + c1_h))
        base = draw_card(base, box, texts["updates"], texts["updates_body"],
                         [(texts["install"], True), (texts["hide"], False)], lang, light)
    elif kind == "stack":
        # الستاك المطويّ: الكارت الأحدث قدام، وتحته حواف الكروت الأقدم،
        # وعدّاد صغير جوه الكارت نفسه (مش شريحة منفصلة).
        badge = texts["more"]
        probe = ImageDraw.Draw(base)
        bw = int(probe.textlength(badge, font=font(12, bold=True, arabic=(lang == "ar")))) + 22
        for i, inset in enumerate((10, 5)):
            ub = (int(x0 + inset), int(top + (10 if i == 0 else 5)),
                  int(right - inset), int(top + c1_h + (18 if i == 0 else 9)))
            base = peek_card(base, ub, light=light)
        box = (int(x0), int(top), int(right), int(top + c1_h))
        base = draw_card(base, box, texts["updates"], texts["updates_body"],
                         [(texts["install"], True), (texts["hide"], False)], lang, light,
                         time_pad=bw + 10)
        d = ImageDraw.Draw(base)
        # شارة العدد: خلفية غامقة والنص فاتح — تتقرا في الثيمين.
        # في العربي بتقع على الشمال (الأيقونة على اليمين) عشان مايتغطّاش.
        if lang == "ar":
            badge_box = (int(x0 + PAD), int(top + PAD + 1),
                         int(x0 + PAD + bw), int(top + PAD + 25))
        else:
            bx1 = int(right - PAD)
            badge_box = (bx1 - bw, int(top + PAD + 1), bx1, int(top + PAD + 25))
        d.rounded_rectangle(badge_box, radius=12,
                            fill=(12, 10, 20, 70) if not light else (0, 0, 0, 26))
        d.text(((badge_box[0] + badge_box[2]) / 2, (badge_box[1] + badge_box[3]) / 2), badge,
               font=font(12, bold=True, arabic=(lang == "ar")),
               fill=(240, 238, 250) if not light else (28, 24, 40), anchor="mm")
    else:  # expanded — الستاك مفرود
        y = top
        n2 = len(wrap(probe, texts["fw_body"], bf, CARD_W - 2 * PAD))
        c2_h = card_height(probe, n2, True)
        n3 = len(wrap(probe, texts["notes_body"], bf, CARD_W - 2 * PAD))
        c3_h = card_height(probe, n3, True)
        base = draw_card(base, (int(x0), int(y), int(right), int(y + c1_h)), texts["updates"],
                         texts["updates_body"], [(texts["install"], True),
                                                 (texts["hide"], False)], lang, light)
        y += c1_h + GAP
        base = draw_card(base, (int(x0), int(y), int(right), int(y + c2_h)), texts["fw"], texts["fw_body"],
                         [(texts["review"], False)], lang, light)
        y += c2_h + GAP
        base = draw_card(base, (int(x0), int(y), int(right), int(y + c3_h)), texts["notes"], texts["notes_body"],
                         [(texts["restore"], False)], lang, light)

    d = ImageDraw.Draw(base)
    d.text((24, h - 24),
           f"PREVIEW — iOS 26 model · {kind} · language follows the system ({lang.upper()}) · "
           "blur computed from the pixels behind each card",
           font=font(10), fill=(150, 146, 170))
    return base.convert("RGB")


def main():
    os.makedirs(OUT, exist_ok=True)
    jobs = []
    for kind in ("single", "stack", "expanded"):
        jobs.append((f"notifications-ios26-{kind}", kind, False, "en"))
        jobs.append((f"notifications-ios26-{kind}-light", kind, True, "en"))
    jobs.append(("notifications-ios26-stack-ar", "stack", False, "ar"))
    for name, kind, light, lang in jobs:
        im = scene(kind, light=light, lang=lang)
        p = os.path.join(OUT, name + "-1600x1000.png")
        im.save(p, optimize=True)
        print(f"  {os.path.basename(p):48s} {os.path.getsize(p)/1024:7.1f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

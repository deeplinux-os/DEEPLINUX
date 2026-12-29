#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DEEPLINUX OS 1.0 - login notification states and the lock screen.

Renders the states the greeter can actually be in, in both languages:
wrong password, account locked with the remaining time, authentication service
unreachable, and the idle lock screen. Same grid, same icons (Papirus), same
Cairo/DejaVu pairing as the rest of the system.

    python3 tools/render_login_states.py
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_responsive import (  # noqa: E402
    ASSETS, DIM, FAINT, INK, LINE, VIO, f, icon, rr, wallpaper,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "deeplinux", "branding", "os-previews-login")

W, H = 1280, 800

AR_FONT = os.path.join(ASSETS, "..", "fonts", "Cairo.ttf")


def fa(size, weight="Regular"):
    """Arabic text is drawn in Cairo, the font the system ships for Arabic."""
    path = AR_FONT if os.path.exists(AR_FONT) else \
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(path, int(size))


def logo(size):
    p = os.path.join(ASSETS, "deeplinux-logo-256.png")
    return Image.open(p).convert("RGBA").resize((size, size), Image.LANCZOS)


def frame(rtl=False):
    img = wallpaper(W, H)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 46], fill=(10, 8, 16))
    if rtl:
        # indicators on the left, date on the right, time to the left of the date
        x = 26
        for name in ("power", "session", "keyboard"):
            ic = icon(name, 18)
            if ic is not None:
                img.paste(ic, (x, 14), ic)
            x += 28
        d.text((W - 26, 23), "الثلاثاء ٢٩ ديسمبر", font=fa(13), fill=DIM, anchor="rm")
        dw = d.textlength("الثلاثاء ٢٩ ديسمبر", font=fa(13))
        d.text((W - 26 - dw - 20, 23), "22:05", font=f(14, "Bold"), fill=INK, anchor="rm")
    else:
        d.text((24, 23), "22:05", font=f(14, "Bold"), fill=INK, anchor="lm")
        d.text((86, 23), "Tue 29 Dec", font=f(12), fill=DIM, anchor="lm")
        x = W - 26
        for name in ("power", "session", "keyboard"):
            ic = icon(name, 18)
            if ic is not None:
                img.paste(ic, (x - 18, 14), ic)
            x -= 28
    return img, d


def card(img, d, rtl=False, banner=None, shake=0):
    cw, ch = 540, 400 if banner else 372
    cx = (W - cw) // 2 + shake
    cy = 150
    lg = logo(64)
    img.paste(lg, ((W - 64) // 2, cy - 92), lg)
    rr(d, (cx, cy, cx + cw, cy + ch), 18, fill=(13, 10, 21), outline=(64, 56, 92), width=1)
    av = 92
    ax = cx + cw // 2 - av // 2
    ay = cy + 26
    d.ellipse([ax, ay, ax + av, ay + av], fill=(40, 32, 70), outline=VIO, width=2)
    d.text((cx + cw // 2, ay + av // 2), "ع" if rtl else "AA",
           font=f(30, "Bold"), fill=INK, anchor="mm")
    if rtl:
        d.text((cx + cw // 2, ay + av + 24), "عبد الفتاح عبد الحميد",
               font=fa(18), fill=INK, anchor="mm")
    else:
        d.text((cx + cw // 2, ay + av + 24), "Abdelfatah Abdelhamed",
               font=f(17, "Bold"), fill=INK, anchor="mm")
    d.text((cx + cw // 2, ay + av + 46), "deeplinux-os", font=f(11), fill=FAINT, anchor="mm")
    fy0 = ay + av + 64
    rr(d, (cx + 30, fy0, cx + cw - 30, fy0 + 46), 10, fill=(24, 19, 38),
       outline=(196, 92, 110) if banner and banner["kind"] == "error" else VIO, width=2)
    lk = icon("lock", 16)
    if lk is not None:
        img.paste(lk, (cx + 46, fy0 + 15), lk)
    d.text((cx + 72, fy0 + 23), "\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022",
           font=f(14, "Bold"), fill=INK, anchor="lm")
    ey = icon("reveal", 16)
    if ey is not None:
        img.paste(ey, (cx + cw - 62, fy0 + 15), ey)
    y = fy0 + 58
    if banner:
        b = banner
        colours = {
            "error": ((58, 20, 32), (206, 96, 116)),
            "locked": ((58, 42, 16), (226, 176, 84)),
            "network": ((32, 30, 44), (140, 134, 168)),
        }
        fill, edge = colours[b["kind"]]
        rr(d, (cx + 30, y, cx + cw - 30, y + 56), 10, fill=fill, outline=edge, width=1)
        ic = icon(b["icon"], 20)
        if ic is not None:
            img.paste(ic, (cx + 46, y + 18), ic)
        if rtl:
            d.text((cx + cw - 78, y + 22), b["title"], font=fa(13), fill=INK, anchor="rm")
            d.text((cx + cw - 78, y + 40), b["detail"], font=fa(11.5),
                   fill=(214, 208, 226), anchor="rm")
        else:
            d.text((cx + 78, y + 22), b["title"], font=f(12, "Bold"), fill=INK, anchor="lm")
            d.text((cx + 78, y + 40), b["detail"], font=f(11), fill=(214, 208, 226), anchor="lm")
        y += 70
    by = cy + ch - 62
    rr(d, (cx + cw // 2 - 90, by, cx + cw // 2 + 90, by + 40), 10,
       fill=(70, 64, 88) if banner and banner.get("disable") else VIO)
    d.text((cx + cw // 2, by + 20), "تسجيل الدخول" if rtl else "Sign in",
           font=fa(13) if rtl else f(12, "Bold"), fill=(255, 255, 255), anchor="mm")
    hint = ("Enter للدخول   ·   Esc للمسح" if rtl else "Enter sign in   ·   Esc clear")
    d.text((W // 2, cy + ch + 30), hint, font=fa(12) if rtl else f(11),
           fill=(214, 210, 232), anchor="mm")
    return img


def state(name, rtl, banner=None, shake=0):
    img, d = frame(rtl)
    card(img, d, rtl=rtl, banner=banner, shake=shake)
    tag = "PREVIEW - login state: %s" % name
    d.text((20, H - 22), tag, font=f(11), fill=(150, 145, 175), anchor="lm")
    return img


def lock_screen(rtl):
    img = wallpaper(W, H)
    overlay = Image.new("RGBA", (W, H), (6, 5, 12, 226))
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    # a clean surface behind the text column so the artwork's mark never sits
    # under the clock, the date, the avatar or the name
    veil = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    vd = ImageDraw.Draw(veil)
    rr(vd, (W // 2 - 320, 146, W // 2 + 320, 646), 30, fill=(8, 6, 14, 242))
    img = Image.alpha_composite(img.convert("RGBA"), veil).convert("RGB")
    d = ImageDraw.Draw(img)
    d.text((W // 2, 210), "22:05", font=f(96, "Bold"), fill=INK, anchor="mm")
    d.text((W // 2, 286), "الثلاثاء ٢٩ ديسمبر" if rtl else "Tuesday 29 December",
           font=fa(17) if rtl else f(16), fill=(206, 200, 226), anchor="mm")
    av = 84
    ax = W // 2 - av // 2
    d.ellipse([ax, 360, ax + av, ay_end(av)], fill=(40, 32, 70), outline=VIO, width=2)
    d.text((W // 2, 360 + av // 2), "ع" if rtl else "AA", font=f(28, "Bold"), fill=INK, anchor="mm")
    d.text((W // 2, 480), "عبد الفتاح عبد الحميد" if rtl else "Abdelfatah Abdelhamed",
           font=fa(19) if rtl else f(18, "Bold"), fill=INK, anchor="mm")
    rr(d, (W // 2 - 210, 516, W // 2 + 210, 566), 12, fill=(18, 15, 28), outline=VIO, width=2)
    lk = icon("lock", 18)
    if rtl:
        if lk is not None:
            img.paste(lk, (W // 2 + 172, 532), lk)
        d.text((W // 2 + 156, 541), "كلمة السر للفتح", font=fa(13), fill=FAINT, anchor="rm")
    else:
        if lk is not None:
            img.paste(lk, (W // 2 - 190, 532), lk)
        d.text((W // 2 - 160, 541), "Password to unlock", font=f(12), fill=FAINT, anchor="lm")
    d.text((W // 2, 604), "Enter للفتح   ·   Esc للقفل" if rtl else "Enter to unlock   ·   Esc to stay locked",
           font=fa(12.5) if rtl else f(12), fill=(214, 210, 232), anchor="mm")
    lg = logo(48)
    img.paste(lg, (W // 2 - 24, 690), lg)
    d.text((20, H - 22), "PREVIEW - idle lock screen", font=f(11), fill=(150, 145, 175), anchor="lm")
    return img


def ay_end(av):
    return 360 + av


STATES = {
    "wrong-password": dict(banner={"kind": "error", "icon": "warning",
                                   "title": "Incorrect password",
                                   "detail": "Try again. 2 attempts left before the account locks."},
                           shake=6),
    "account-locked": dict(banner={"kind": "locked", "icon": "lock",
                                   "title": "Account locked for 4:52",
                                   "detail": "Too many wrong passwords. Try again when the timer ends.",
                                   "disable": True}),
    "auth-unreachable": dict(banner={"kind": "network", "icon": "network",
                                     "title": "Authentication service unreachable",
                                     "detail": "Check the network, then try again."}),
}

AR = {
    "wrong-password": {"kind": "error", "icon": "warning",
                       "title": "كلمة السر غلط",
                       "detail": "جرّب تاني. فاضل محاولتين والحساب يتقفل."},
    "account-locked": {"kind": "locked", "icon": "lock",
                       "title": "الحساب مقفول لمدة 4:52",
                       "detail": "محاولات كثيرة خاطئة. جرّب تاني لما العدّاد يخلص.",
                       "disable": True},
    "auth-unreachable": {"kind": "network", "icon": "network",
                         "title": "خدمة التحقق مش شغالة",
                         "detail": "اتأكد من اتصال الشبكة وجرّب تاني."},
}


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, kw in STATES.items():
        for rtl in (False, True):
            banner = AR[name] if rtl else kw["banner"]
            im = state(name, rtl, banner=banner, shake=kw.get("shake", 0))
            p = os.path.join(OUT, "login-%s-%s.png" % (name, "ar" if rtl else "en"))
            im.save(p, optimize=True)
            print("  %-34s %6.1f KB" % (os.path.basename(p), os.path.getsize(p) / 1024))
    for rtl in (False, True):
        im = lock_screen(rtl)
        p = os.path.join(OUT, "lock-screen-%s.png" % ("ar" if rtl else "en"))
        im.save(p, optimize=True)
        print("  %-34s %6.1f KB" % (os.path.basename(p), os.path.getsize(p) / 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main())

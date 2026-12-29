#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DEEPLINUX OS 1.0 - responsive design renders.

Draws the two screens that carry the most layout weight (the applications page
and the login card) at three window sizes: a narrow phone-sized window, a small
laptop, and a large desktop. The reflow rules are the ones the real screens use:
the grid takes its column count from the width, the login card is capped and
centred, and the hint row wraps instead of clipping.

    python3 tools/render_responsive.py
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICONS = os.path.join(ROOT, "deeplinux", "branding", "preview-icons")
ASSETS = os.path.join(ROOT, "deeplinux", "branding", "assets")
OUT = os.path.join(ROOT, "deeplinux", "branding", "os-previews-responsive")

INK = (240, 238, 248)
DIM = (176, 171, 200)
FAINT = (128, 123, 152)
VIO = (124, 92, 255)
CYAN = (34, 211, 238)
LINE = (52, 45, 76)
WIN_BG = (16, 13, 26)

FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def f(size, weight="Regular"):
    return ImageFont.truetype(FONT_B if weight == "Bold" else FONT_R, int(size))


def icon(name, size):
    p = os.path.join(ICONS, name + ".png")
    if not os.path.exists(p):
        return None
    return Image.open(p).convert("RGBA").resize((size, size), Image.LANCZOS)


def wallpaper(w, h):
    img = Image.open(os.path.join(ASSETS, "deeplinux-wallpaper.png")).convert("RGB")
    sw, sh = img.size
    scale = max(w / sw, h / sh)
    img = img.resize((int(sw * scale) + 1, int(sh * scale) + 1), Image.LANCZOS)
    left = (img.width - w) // 2
    top = (img.height - h) // 2
    return img.crop((left, top, left + w, top + h))


def rr(d, box, r, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def panel(img, d, w, compact=False):
    d.rectangle([0, 0, w, 44], fill=(10, 8, 16))
    lg = Image.open(os.path.join(ASSETS, "deeplinux-logo-256.png")).convert("RGBA")
    lg = lg.resize((22, 22), Image.LANCZOS)
    img.paste(lg, (16, 11), lg)
    d.text((46, 22), "DEEPLINUX", font=f(13, "Bold"), fill=INK, anchor="lm")
    if not compact:
        x = 150
        for name in ("files", "terminal", "firefox", "settings"):
            ic = icon(name, 18)
            if ic is not None:
                img.paste(ic, (x, 13), ic)
            x += 28
    # right side indicators
    x = w - 24
    for name in ("power", "volume", "wifi"):
        ic = icon(name, 16)
        if ic is not None:
            img.paste(ic, (x - 16, 14), ic)
        x -= 24
    d.text((x - 6, 22), "22:05" if compact else "Tue 29 Dec   22:05",
           font=f(12), fill=DIM, anchor="rm")


TILES = [("terminal", "Terminal"), ("firefox", "Firefox"), ("files", "Files"),
         ("editor", "Text Editor"), ("settings", "Settings"), ("network", "Network"),
         ("software", "Software"), ("logs", "Logs"),
         ("burpsuite", "Burp Suite"), ("wireshark", "Wireshark"), ("nmap", "nmap"),
         ("metasploit", "Metasploit"), ("ghidra", "Ghidra"), ("zaproxy", "ZAP"),
         ("autopsy", "Autopsy"), ("sqlmap", "sqlmap"),
         ("python", "Python"), ("git", "Git"), ("code", "Code"),
         ("monitor", "System Monitor"), ("archive", "Archives"), ("updates", "Updates"),
         ("users", "Users"), ("power", "Power"), ("mail", "Mail"), ("tor", "Tor"),
         ("wifi", "Wi-Fi"), ("firewall", "Firewall")]

CHIPS = ["All", "Security", "Network", "Forensics", "Development", "System"]


def apps(w, h):
    img = wallpaper(w, h)
    d = ImageDraw.Draw(img)
    panel(img, d, w, compact=w < 720)
    m = 20 if w >= 720 else 12
    top = 60
    rr(d, (m, top, w - m, h - 20), 14, fill=WIN_BG, outline=LINE, width=1)
    # search
    sy = top + 16
    rr(d, (m + 14, sy, w - m - 14, sy + 38), 10, fill=(26, 21, 42), outline=LINE, width=1)
    d.text((m + 30, sy + 19), "Search apps and tools", font=f(12), fill=FAINT, anchor="lm")
    if w > 560:
        d.text((w - m - 26, sy + 19), "Ctrl+K", font=f(11), fill=FAINT, anchor="rm")
    # chips, wrapped
    cy = sy + 54
    x = m + 14
    for i, c in enumerate(CHIPS):
        wid = d.textlength(c, font=f(11)) + 26
        if x + wid > w - m - 14:
            x = m + 14
            cy += 34
        rr(d, (x, cy, x + wid, cy + 28), 14,
           fill=(58, 42, 106) if i == 0 else (26, 21, 42), outline=LINE, width=1)
        d.text((x + wid / 2, cy + 14), c, font=f(11), fill=INK if i == 0 else DIM, anchor="mm")
        x += wid + 8
    # grid: the tiles scale with the viewport and the block is centred in what is left
    grid_top = cy + 44
    grid_bottom = h - 46
    avail_w = (w - 2 * m) - 28
    avail_h = grid_bottom - grid_top
    tile = 140 if w >= 1200 else (96 if w >= 700 else 84)
    cols = max(2, min(10, int(avail_w // tile)))
    cell = avail_w / cols
    rows_needed = (len(TILES) + cols - 1) // cols
    row_h = min(150.0, avail_h / max(1, rows_needed))
    icon_sz = int(max(34, min(96, min(cell * 0.5, row_h * 0.52))))
    label_gap = icon_sz * 0.42 + 12
    block_h = rows_needed * row_h
    start_y = grid_top + max(0.0, (avail_h - block_h) / 2)
    for i, (name, label) in enumerate(TILES):
        cx = m + 14 + cell * (i % cols) + cell / 2
        cyy = start_y + (i // cols) * row_h + (row_h - icon_sz - label_gap) / 2
        ic = icon(name, icon_sz)
        if ic is not None:
            img.paste(ic, (int(cx - icon_sz / 2), int(cyy)), ic)
        d.text((cx, cyy + icon_sz + label_gap * 0.6), label,
               font=f(max(9, min(12, icon_sz * 0.24))), fill=INK, anchor="mm")
    d.text((m + 14, h - 30), f"{cols} columns at {w}px wide", font=f(10), fill=FAINT, anchor="lm")
    d.text((w - m - 14, h - 30), "PREVIEW", font=f(10, "Bold"), fill=FAINT, anchor="rm")
    return img


def login(w, h):
    img = wallpaper(w, h)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w, 44], fill=(10, 8, 16))
    d.text((20, 22), "22:05", font=f(13, "SemiBold" if False else "Bold"), fill=INK, anchor="lm")
    x = w - 20
    for name in ("power", "session", "keyboard"):
        ic = icon(name, 16)
        if ic is not None:
            img.paste(ic, (x - 16, 14), ic)
        x -= 24
    lg = Image.open(os.path.join(ASSETS, "deeplinux-logo-256.png")).convert("RGBA")
    lgs = 56 if w < 700 else 64
    lg = lg.resize((lgs, lgs), Image.LANCZOS)
    cw = min(520, w - 48)
    ch = 372 if h > 620 else 330
    cx = (w - cw) // 2
    cy = max(96, (h - ch) // 2 + 20)
    img.paste(lg, ((w - lgs) // 2, cy - lgs - 26), lg)
    rr(d, (cx, cy, cx + cw, cy + ch), 18, fill=(13, 10, 21), outline=(64, 56, 92), width=1)
    av = 84 if w < 700 else 96
    ax = w // 2 - av // 2
    ay = cy + 26
    d.ellipse([ax, ay, ax + av, ay + av], fill=(40, 32, 70), outline=VIO, width=2)
    d.text((w // 2, ay + av // 2), "AA", font=f(av * 0.32, "Bold"), fill=INK, anchor="mm")
    d.text((w // 2, ay + av + 24), "Abdelfatah Abdelhamed", font=f(17, "Bold"), fill=INK, anchor="mm")
    d.text((w // 2, ay + av + 46), "deeplinux-os", font=f(11), fill=FAINT, anchor="mm")
    fy0 = ay + av + 64
    rr(d, (cx + 28, fy0, cx + cw - 28, fy0 + 44), 10, fill=(24, 19, 38), outline=VIO, width=2)
    lk = icon("lock", 16)
    if lk is not None:
        img.paste(lk, (cx + 44, fy0 + 14), lk)
    d.text((cx + 70, fy0 + 22), "\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022",
           font=f(14, "Bold"), fill=INK, anchor="lm")
    ey = icon("reveal", 16)
    if ey is not None:
        img.paste(ey, (cx + cw - 60, fy0 + 14), ey)
    wy = fy0 + 54
    wn = icon("warning", 14)
    if wn is not None:
        img.paste(wn, (cx + 30, wy), wn)
    d.text((cx + 52, wy + 8), "Caps Lock is on", font=f(11), fill=(255, 190, 90), anchor="lm")
    by = cy + ch - 58
    rr(d, (w // 2 - 80, by, w // 2 + 80, by + 38), 10, fill=VIO)
    d.text((w // 2, by + 19), "Sign in", font=f(12, "Bold"), fill=(255, 255, 255), anchor="mm")
    # the hints get their own surface so they never sit on a bright band of the artwork
    hint = "Enter sign in   \u00b7   Tab move   \u00b7   Esc clear"
    hint2 = "DEEPLINUX OS 1.0"
    box_top = cy + ch + 22
    box_w = min(460, w - 40)
    box_h = 62
    rr(d, (w / 2 - box_w / 2, box_top, w / 2 + box_w / 2, box_top + box_h), 12,
       fill=(11, 9, 18), outline=LINE, width=1)
    d.text((w // 2, box_top + 20), hint, font=f(11), fill=(220, 216, 238), anchor="mm")
    d.text((w // 2, box_top + 44), hint2, font=f(10, "Bold"), fill=DIM, anchor="mm")
    return img


SIZES = [(480, 800, "phone"), (900, 600, "small"), (1600, 1000, "large")]


def main():
    os.makedirs(OUT, exist_ok=True)
    for w, h, name in SIZES:
        for screen, fn in (("apps", apps), ("login", login)):
            im = fn(w, h)
            p = os.path.join(OUT, f"{screen}-{name}-{w}x{h}.png")
            im.save(p, optimize=True)
            print(f"  {os.path.basename(p):34s} {os.path.getsize(p) / 1024:6.1f} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())

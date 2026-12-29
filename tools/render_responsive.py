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


def clip(d, text, font, max_w):
    """Trim a line to the width it has, with an ellipsis when it does not fit."""
    if d.textlength(text, font=font) <= max_w:
        return text
    while text and d.textlength(text + "\u2026", font=font) > max_w:
        text = text[:-1]
    return text + "\u2026"


def win(d, w, h, title, ico, m=None, top=60, bottom=20, compact=None):
    """Window frame with the same margins the real screens use at each width."""
    if compact is None:
        compact = w < 720
    if m is None:
        m = 12 if compact else 20
    box = (m, top, w - m, h - bottom)
    rr(d, box, 14, fill=WIN_BG, outline=LINE, width=1)
    d.rectangle([box[0] + 1, box[1] + 1, box[2] - 1, box[1] + 40], fill=(22, 18, 36))
    ic = icon(ico, 16)
    if ic is not None:
        d._image.paste(ic, (box[0] + 14, box[1] + 13), ic)
    d.text((box[0] + 40, box[1] + 21), clip(d, title, f(12, "Bold"), box[2] - box[0] - 90),
           font=f(12, "Bold"), fill=INK, anchor="lm")
    for i, name in enumerate(("conceal", "reveal", "warning")):
        gi = icon(name, 10)
        if gi is not None:
            d._image.paste(gi, (box[2] - 26 - i * 20, box[1] + 16), gi)
    return box


def settings(w, h):
    img = wallpaper(w, h)
    d = ImageDraw.Draw(img)
    d._image = img
    panel(img, d, w, compact=w < 720)
    box = win(d, w, h, "Settings \u2014 Language & Region", "settings")
    cats = [("settings", "Appearance"), ("monitor", "Display"), ("internet", "Language & Region"),
            ("network", "Network"), ("volume", "Sound"), ("users", "Users"),
            ("lock", "Privacy"), ("documents", "Applications")]
    fields = [("Language", "English (United States)"), ("Region", "United States"),
              ("Date format", "2026-12-29"), ("Number format", "123,456.78"),
              ("Text direction", "Left to right"), ("Time zone", "Africa/Cairo (UTC+2)")]
    body_top = box[1] + 41
    if w >= 760:
        # wide: category column on the left, fields on the right
        sx = box[0]
        rr(d, (sx + 1, body_top, sx + 232, box[3] - 1), 0, fill=(22, 18, 34))
        d.text((sx + 24, body_top + 24), "Categories", font=f(12, "Bold"), fill=DIM, anchor="lm")
        y = body_top + 64
        for name, label in cats:
            sel = label == "Language & Region"
            if sel:
                rr(d, (sx + 12, y - 16, sx + 220, y + 18), 9, fill=(48, 36, 88))
            ic = icon(name, 18)
            if ic is not None:
                img.paste(ic, (sx + 24, y - 9), ic)
            d.text((sx + 52, y), label, font=f(12, "SemiBold" if sel else "Regular"),
                   fill=INK if sel else DIM, anchor="lm")
            y += 44
        xl = sx + 268
        xr = min(box[2] - 24, xl + 720)
        d.text((xl, body_top + 40), "Language & Region", font=f(17, "Bold"), fill=INK, anchor="lm")
        d.text((xl, body_top + 68), "Applies to the whole system after signing in again.",
               font=f(11), fill=DIM, anchor="lm")
        y = body_top + 110
        for label, value in fields:
            d.text((xl, y), label, font=f(12), fill=DIM, anchor="lm")
            rr(d, (xr - 330, y - 17, xr, y + 17), 8, fill=(28, 23, 44), outline=LINE, width=1)
            d.text((xr - 316, y), clip(d, value, f(12), 300), font=f(12), fill=INK, anchor="lm")
            y += 50
        rr(d, (xr - 330, y + 4, xr, y + 44), 9, fill=(28, 23, 44), outline=LINE, width=1)
        d.text((xr - 316, y + 24), clip(d, "Wallpaper: DEEPLINUX (the only one shipped)", f(12), 300),
               font=f(12), fill=INK, anchor="lm")
    else:
        # narrow: the category column becomes a wrapping chip row above the fields
        d.text((box[0] + 14, body_top + 22), "Language & Region", font=f(14, "Bold"), fill=INK, anchor="lm")
        cy = body_top + 44
        x = box[0] + 14
        for i, (name, label) in enumerate(cats):
            wid = d.textlength(label, font=f(11)) + 24
            if x + wid > box[2] - 14:
                x = box[0] + 14
                cy += 32
            rr(d, (x, cy, x + wid, cy + 26), 13,
               fill=(58, 42, 106) if label == "Language & Region" else (26, 21, 42),
               outline=LINE, width=1)
            d.text((x + wid / 2, cy + 13), label, font=f(11),
                   fill=INK if label == "Language & Region" else DIM, anchor="mm")
            x += wid + 7
        # fields stack: label above the value, the value fills the row
        y = cy + 46
        for label, value in fields:
            if y + 46 > box[3] - 14:
                break
            d.text((box[0] + 14, y), label, font=f(10), fill=DIM, anchor="lm")
            rr(d, (box[0] + 14, y + 10, box[2] - 14, y + 40), 8,
               fill=(28, 23, 44), outline=LINE, width=1)
            d.text((box[0] + 26, y + 25), clip(d, value, f(12), box[2] - box[0] - 60),
                   font=f(12), fill=INK, anchor="lm")
            y += 52
    d.text((box[0] + 14, h - 30), "PREVIEW", font=f(10, "Bold"), fill=FAINT, anchor="lm")
    d.text((box[2] - 14, h - 30), f"{w}px wide", font=f(10), fill=FAINT, anchor="rm")
    return img


def files(w, h):
    img = wallpaper(w, h)
    d = ImageDraw.Draw(img)
    d._image = img
    panel(img, d, w, compact=w < 720)
    box = win(d, w, h, "Files \u2014 /home/deeplinux", "files")
    body_top = box[1] + 41
    places = [("home", "Home"), ("documents", "Documents"), ("downloads", "Downloads"),
              ("monitor", "Desktop"), ("security", "der3 project"), ("internet", "Network")]
    rows = [("files", "Documents", "Folder", "29 Dec 22:04"),
            ("files", "Downloads", "Folder", "29 Dec 21:50"),
            ("security", "der3", "Project folder", "29 Dec 22:01"),
            ("documents", "build-notes.md", "3.2 KB", "29 Dec 21:58"),
            ("documents", "deeplinux-1.0-live-amd64.iso", "3.4 GB", "29 Dec 21:47"),
            ("documents", "der3-guide.pdf", "1.1 MB", "29 Dec 20:12")]
    if w >= 760:
        sx = box[0]
        rr(d, (sx + 1, body_top, sx + 210, box[3] - 1), 0, fill=(22, 18, 34))
        d.text((sx + 22, body_top + 25), "Places", font=f(12, "Bold"), fill=DIM, anchor="lm")
        y = body_top + 62
        for name, label in places:
            sel = label == "Home"
            if sel:
                rr(d, (sx + 12, y - 15, sx + 198, y + 17), 8, fill=(48, 36, 88))
            ic = icon(name, 16)
            if ic is not None:
                img.paste(ic, (sx + 24, y - 8), ic)
            d.text((sx + 50, y), label, font=f(12), fill=INK if sel else DIM, anchor="lm")
            y += 36
        x0 = sx + 234
    else:
        # narrow: places become a chip row, the sidebar is gone
        cy = body_top + 12
        x = box[0] + 12
        for name, label in places:
            wid = d.textlength(label, font=f(11)) + 22
            if x + wid > box[2] - 12:
                break
            rr(d, (x, cy, x + wid, cy + 26), 13,
               fill=(58, 42, 106) if label == "Home" else (26, 21, 42), outline=LINE, width=1)
            d.text((x + wid / 2, cy + 13), label, font=f(11),
                   fill=INK if label == "Home" else DIM, anchor="mm")
            x += wid + 7
        x0 = box[0] + 12
    crumb_y = box[1] + (58 if w < 760 else 62)
    d.text((x0, crumb_y + (26 if w < 760 else 0)), clip(d, "Home  \u203a  der3 project", f(11), box[2] - x0 - 14),
           font=f(11), fill=DIM, anchor="lm")
    x_end = min(box[2] - 14, x0 + 900) if w >= 760 else box[2] - 14
    list_top = crumb_y + (56 if w < 760 else 46)
    d.line([x0, list_top - 10, x_end, list_top - 10], fill=LINE, width=1)
    y = list_top + 14
    name_w = (x_end - x0) - (200 if w >= 760 else 0)
    for name, label, kindtxt, date in rows:
        if y + 34 > box[3] - 10:
            break
        if label == "der3":
            rr(d, (x0 - 6, y - 14, x_end + 6, y + 28), 8, fill=(48, 36, 88))
        ic = icon(name, 20)
        if ic is not None:
            img.paste(ic, (x0 + 12, y - 3), ic)
        d.text((x0 + 44, y + 7), clip(d, label, f(13, "SemiBold" if label == "der3" else "Regular"), name_w - 60),
               font=f(13, "SemiBold" if label == "der3" else "Regular"), fill=INK, anchor="lm")
        if w >= 760:
            d.text((x_end - 196, y + 7), kindtxt, font=f(11), fill=DIM, anchor="lm")
            d.text((x_end - 10, y + 7), date, font=f(11), fill=FAINT, anchor="rm")
        else:
            d.text((x0 + 44, y + 24), f"{kindtxt}  \u00b7  {date}", font=f(10), fill=FAINT, anchor="lm")
        y += 54 if w >= 760 else 50
    d.text((box[0] + 14, h - 30), "PREVIEW", font=f(10, "Bold"), fill=FAINT, anchor="lm")
    d.text((box[2] - 14, h - 30), f"{w}px wide", font=f(10), fill=FAINT, anchor="rm")
    return img


def about(w, h):
    img = wallpaper(w, h)
    d = ImageDraw.Draw(img)
    d._image = img
    panel(img, d, w, compact=w < 720)
    box = win(d, w, h, "About", "monitor")
    body_top = box[1] + 41
    lg = Image.open(os.path.join(ASSETS, "deeplinux-logo-256.png")).convert("RGBA")
    lgs = 64 if w < 620 else 84
    lg = lg.resize((lgs, lgs), Image.LANCZOS)
    cy = body_top + 18
    img.paste(lg, ((w - lgs) // 2, cy), lg)
    d.text((w // 2, cy + lgs + 22), "DEEPLINUX OS 1.0", font=f(20 if w < 620 else 24, "Bold"),
           fill=INK, anchor="mm")
    d.text((w // 2, cy + lgs + 48), "GO DEEP. THINK BEYOND.", font=f(10, "Bold"), fill=CYAN, anchor="mm")
    # the one-line description wraps to a second line instead of losing its ending
    desc = "A security workstation. English by default, Arabic as a full second language."
    dfont = f(11)
    dmax = w - 2 * box[0] - 40
    if d.textlength(desc, font=dfont) <= dmax:
        d.text((w // 2, cy + lgs + 72), desc, font=dfont, fill=(212, 208, 232), anchor="mm")
    else:
        mid = desc.rfind(" ", 0, len(desc) // 2 + 12)
        line1, line2 = desc[:mid], desc[mid + 1:]
        d.text((w // 2, cy + lgs + 66), line1, font=dfont, fill=(212, 208, 232), anchor="mm")
        d.text((w // 2, cy + lgs + 82), line2, font=dfont, fill=(212, 208, 232), anchor="mm")
    rows = [("Kernel", "Linux\u00ae 6.x \u2014 amd64"), ("Desktop", "XFCE 4.20"),
            ("Language", "English (US) \u2014 en_US.UTF-8"), ("Installer", "Calamares 3.4"),
            ("der3 tools", "60 tools, English in the terminal")]
    y = cy + lgs + 104
    for label, value in rows:
        if y + 26 > box[3] - 52:
            break
        if w >= 620:
            d.text((box[0] + 40, y), label, font=f(12), fill=DIM, anchor="lm")
            d.text((box[2] - 40, y), clip(d, value, f(12, "SemiBold"), (box[2] - box[0]) * 0.58),
                   font=f(12, "SemiBold"), fill=INK, anchor="rm")
            d.line([box[0] + 40, y + 18, box[2] - 40, y + 18], fill=LINE, width=1)
            y += 40
        else:
            # narrow: label above the value, both left aligned
            d.text((box[0] + 20, y), label, font=f(10), fill=DIM, anchor="lm")
            d.text((box[0] + 20, y + 18), clip(d, value, f(12, "SemiBold"), box[2] - box[0] - 40),
                   font=f(12, "SemiBold"), fill=INK, anchor="lm")
            d.line([box[0] + 20, y + 32, box[2] - 20, y + 32], fill=LINE, width=1)
            y += 44
    d.text((w // 2, box[3] - 44), clip(d, "Built by Abdelfatah Abdelhamed \u00b7 GPL-3.0-or-later", f(11, "SemiBold"), w - 80),
           font=f(11, "SemiBold"), fill=DIM, anchor="mm")
    # the trademark note: full sentence when it fits, split over two lines when it does not
    note = ("Linux\u00ae is a registered trademark of Linus Torvalds \u2014 used descriptively; no affiliation or endorsement claimed")
    nf = f(8)
    if d.textlength(note, font=nf) <= w - 130:
        d.text((w // 2, box[3] - 22), note, font=nf, fill=FAINT, anchor="mm")
    else:
        d.text((w // 2, box[3] - 30), "Linux\u00ae is a registered trademark of Linus Torvalds.",
               font=nf, fill=FAINT, anchor="mm")
        d.text((w // 2, box[3] - 18), "Used descriptively; no affiliation or endorsement claimed.",
               font=nf, fill=FAINT, anchor="mm")
    d.text((box[0] + 14, h - 16), "PREVIEW", font=f(9, "Bold"), fill=FAINT, anchor="lm")
    d.text((box[2] - 14, h - 16), f"{w}px wide", font=f(9), fill=FAINT, anchor="rm")
    return img


def terminal(w, h):
    img = wallpaper(w, h)
    d = ImageDraw.Draw(img)
    d._image = img
    panel(img, d, w, compact=w < 720)
    box = win(d, w, h, "kitty \u2014 zsh", "terminal")
    d.rectangle([box[0] + 1, box[1] + 41, box[2] - 1, box[1] + 41], fill=(22, 18, 36))
    ty = box[1] + 41
    d.rectangle([box[0] + 1, ty, box[2] - 1, ty + 28], fill=(22, 18, 36))
    d.rectangle([box[0] + 1, ty, box[0] + 190, ty + 28], fill=(10, 8, 16))
    d.text((box[0] + 16, ty + 14), "1  zsh", font=f(11, "Bold"), fill=INK, anchor="lm")
    d.text((box[0] + 180, ty + 14), "+", font=f(11, "Bold"), fill=DIM, anchor="lm")
    if w >= 560:
        d.text((box[0] + 210, ty + 14), "2  der3 doctor", font=f(11), fill=FAINT, anchor="lm")
    fs = 10 if w < 720 else 12
    lh = fs + 6
    lines = [
        ("DEEPLINUX OS 1.0", "Bold", CYAN),
        ("GO DEEP. THINK BEYOND.", "Regular", DIM),
        ("60 tools \u00b7 8 sections \u00b7 'der3 doctor' shows what is installed", "Regular", FAINT),
        ("", "Regular", DIM),
        ("deeplinux@deeplinux-os ~ \u276f der3", "Bold", INK),
        ("SECTION            TOOLS   READY   WHAT IT IS", "Bold", DIM),
        ("Reconnaissance     10      10      Map the network first.", "Regular", INK),
        ("Web                13      13      Paths, versions, known issues.", "Regular", INK),
        ("Passwords          6       6       Hash cracking and wordlists.", "Regular", INK),
        ("Wireless           5       5       Scan and test wireless networks.", "Regular", INK),
        ("", "Regular", DIM),
        ("deeplinux@deeplinux-os ~ \u276f der3 show nmap", "Bold", INK),
        ("  nmap  Port and service scanner", "Bold", CYAN),
        ("  Reconnaissance \u00b7 level: Beginner \u00b7 installed", "Regular", DIM),
        ("  example: nmap -sV -T4 192.168.1.0/24", "Regular", (120, 220, 140)),
        ("", "Regular", DIM),
        ("deeplinux@deeplinux-os ~ \u276f der3 find w", "Bold", INK),
        ("", "Regular", DIM),
        ("deeplinux@deeplinux-os ~ \u276f ", "Bold", INK),
    ]
    x = box[0] + 18
    y = ty + 44
    limit = box[3] - 46
    for text, weight, colour in lines:
        if y > limit:
            break
        if text:
            d.text((x, y), clip(d, text, f(fs, weight), box[2] - x - 16), font=f(fs, weight),
                   fill=colour, anchor="lm")
        y += lh
    # the footer hints wrap instead of running off the edge
    hints = "Ctrl+P palette   \u00b7   Ctrl+R history   \u00b7   Ctrl+Shift+F search   \u00b7   Ctrl+Shift+E links   \u00b7   Ctrl+Shift+T tab   \u00b7   Ctrl+Shift+\\ split"
    d.rectangle([box[0] + 1, box[3] - 34, box[2] - 1, box[3] - 1], fill=(22, 18, 36))
    hf = f(9 if w < 720 else 11)
    maxw = box[2] - box[0] - 30
    words = hints.split("   ")
    lines_out, cur = [], ""
    for word in words:
        trial = (cur + "   " + word) if cur else word
        if d.textlength(trial, font=hf) > maxw:
            lines_out.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines_out.append(cur)
    lines_out = lines_out[:2]
    ly = box[3] - 17 - (len(lines_out) - 1) * 7
    for line in lines_out:
        d.text((box[0] + 18, ly), line, font=hf, fill=FAINT, anchor="lm")
        ly += 14
    d.text((box[2] - 14, h - 12), "PREVIEW", font=f(9, "Bold"), fill=FAINT, anchor="rm")
    return img


SIZES = [(480, 800, "phone"), (900, 600, "small"), (1600, 1000, "large")]


def main():
    os.makedirs(OUT, exist_ok=True)
    for w, h, name in SIZES:
        for screen, fn in (("apps", apps), ("login", login), ("settings", settings),
                          ("files", files), ("about", about), ("terminal", terminal)):
            im = fn(w, h)
            p = os.path.join(OUT, f"{screen}-{name}-{w}x{h}.png")
            im.save(p, optimize=True)
            print(f"  {os.path.basename(p):34s} {os.path.getsize(p) / 1024:6.1f} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())

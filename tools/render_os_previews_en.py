#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DEEPLINUX OS — English LTR preview screens (the shipped default).

Drawings, not captures. Every image is marked PREVIEW at the bottom.
The Arabic-mode previews come from render_os_previews.py (RTL), and the
terminal stays English in both modes by design.

    python3 tools/render_os_previews_en.py --out deeplinux/branding/os-previews-en
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_os_previews import (  # noqa: E402
    W, H, INK, DIM, FAINT, VIO, VIO_D, CYAN, LINE, OK, WIN_BG, WIN_BAR,
    wallpaper, glyph, logo_img, f, rr, lt,
)

MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


ICONS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "deeplinux", "branding", "preview-icons")


def app_icon(name, size):
    p = os.path.join(ICONS_DIR, name + ".png")
    if not os.path.exists(p):
        return None
    return Image.open(p).convert("RGBA").resize((size, size), Image.LANCZOS)


def mono(size, bold=False):
    return ImageFont.truetype(MONO_B if bold else MONO, size)


def panel(img, d):
    d.rectangle([0, 0, W, 46], fill=(12, 10, 20))
    d.line([0, 46, W, 46], fill=(60, 54, 82), width=1)
    lg = logo_img(24)
    img.paste(lg, (20, 11), lg)
    lt(d, (20 + lg.width + 10, 23), "DEEPLINUX", f(14, "Bold"), INK)
    x = 20 + lg.width + 96
    for kind in ("terminal", "folder", "globe", "gear"):
        img.paste(glyph(kind, 20, DIM), (x, 13), glyph(kind, 20, DIM))
        x += 30
    # right side: indicators + clock
    xi = W - 250
    for kind in ("wifi", "volume", "battery"):
        img.paste(glyph(kind, 18, DIM), (xi, 14), glyph(kind, 18, DIM))
        xi += 28
    lt(d, (W - 56, 23), "22:05", f(14, "SemiBold"), INK, "rm")
    lt(d, (W - 116, 23), "Tue 29 Dec", f(12), DIM, "rm")
    d.ellipse([W - 36, 12, W - 14, 34], fill=(40, 32, 70), outline=VIO, width=1)
    lt(d, (W - 25, 23), "EN", f(9, "Bold"), INK, "mm")


def dock(img, d, highlight=None):
    icons = [("terminal", "Terminal"), ("shield", "der3"), ("globe", "Browser"),
             ("folder", "Files"), ("gear", "Settings"), ("file", "Documents")]
    bw = len(icons) * 56 + 24
    x0 = (W - bw) // 2
    rr(d, (x0, H - 78, x0 + bw, H - 18), 16, fill=(14, 11, 24), outline=(62, 55, 88), width=1)
    x = x0 + 20
    for kind, _ in icons:
        if highlight == kind:
            d.ellipse([x - 4, H - 74, x + 48, H - 22], fill=(60, 45, 110))
        img.paste(glyph(kind, 30, INK if highlight == kind else DIM), (x + 7, H - 63),
                  glyph(kind, 30, INK if highlight == kind else DIM))
        x += 56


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
    img.paste(glyph(icon, 18, DIM), (x0 + 20, y0 + 11), glyph(icon, 18, DIM))
    lt(d, (x0 + 48, y0 + 20), title, f(13, "SemiBold"), INK)
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse([x1 - 34 - i * 18, y0 + 15, x1 - 24 - i * 18, y0 + 25], fill=c)
    return d


def mark(img, label):
    d = ImageDraw.Draw(img)
    d.rectangle([0, H - 26, W, H], fill=(16, 12, 26))
    d.text((14, H - 13), "PREVIEW — " + label, font=f(12, "SemiBold"),
           fill=(186, 181, 206), anchor="lm")


def desktop():
    img = wallpaper()
    d = ImageDraw.Draw(img)
    panel(img, d)
    dock(img, d)
    items = [("brand", "der3"), ("brand", "Installer"), ("folder", "Documents")]
    y = 90
    for kind, label in items:
        rr(d, (28, y, 104, y + 62), 12, fill=(26, 22, 40))
        img.paste(glyph(kind, 30, INK), (51, y + 8), glyph(kind, 30, INK))
        lt(d, (66, y + 50), label, f(10), INK, "mm")
        y += 78
    rr(d, (W - 470, 150, W - 56, 300), 16, fill=(14, 11, 22), outline=(62, 55, 88), width=1)
    lg = logo_img(46)
    img.paste(lg, (W - 446, 172), lg)
    lt(d, (W - 380, 180), "Welcome, Abdelfatah", f(19, "Bold"), INK)
    lt(d, (W - 380, 214), "DEEPLINUX OS 1.0 — 60 tools, one clean system.", f(12), DIM)
    rr(d, (W - 380, 246, W - 236, 282), 9, fill=VIO)
    lt(d, (W - 308, 264), "Open der3", f(12, "Bold"), (255, 255, 255), "mm")
    rr(d, (W - 224, 246, W - 92, 282), 9, fill=None, outline=LINE, width=1)
    lt(d, (W - 158, 264), "Read the docs", f(12), DIM, "mm")
    mark(img, "desktop, English default (LTR) — design render")
    return img


def menu():
    img = wallpaper()
    d = ImageDraw.Draw(img)
    panel(img, d)
    dock(img, d)
    box = (16, 52, 430, 560)
    rr(d, box, 16, fill=(14, 11, 24), outline=LINE, width=1)
    d.ellipse([36, 68, 64, 96], fill=(40, 32, 70), outline=VIO, width=1)
    lt(d, (49, 82), "A", f(13, "Bold"), INK, "mm")
    lt(d, (76, 74), "Abdelfatah", f(14, "Bold"), INK)
    lt(d, (76, 96), "deeplinux@DEEPLINUX-OS", f(11), FAINT)
    rr(d, (32, 112, 414, 148), 9, fill=(26, 21, 42), outline=LINE, width=1)
    lt(d, (44, 130), "Search apps and tools…", f(12), FAINT)
    cats = ["Favorites", "Security", "Networking", "Forensics",
            "Development", "Graphics", "Internet", "System", "Settings"]
    y = 172
    for i, c in enumerate(cats):
        if i == 0:
            rr(d, (30, y - 15, 150, y + 15), 8, fill=(48, 36, 88))
        lt(d, (38, y), c, f(12, "SemiBold" if i == 0 else "Regular"), INK if i == 0 else DIM)
        y += 32
    apps = [("shield", "der3 — security tools"), ("terminal", "Terminal"), ("globe", "Firefox"),
            ("folder", "Files"), ("monitor", "DEEPLINUX Installer"),
            ("gear", "Settings"), ("file", "Text editor"), ("wifi", "Network")]
    y = 172
    for kind, label in apps:
        rr(d, (170, y - 15, 414, y + 17), 9, fill=(26, 22, 40))
        img.paste(glyph(kind, 20, INK), (186, y - 8), glyph(kind, 20, INK))
        lt(d, (216, y), label, f(12), INK)
        y += 40
    lt(d, (32, 536), "Esc to close · 9 sections · 60 tools", f(11), FAINT)
    mark(img, "application menu, English default — design render")
    return img


def apps():
    img = wallpaper()
    d = ImageDraw.Draw(img)
    panel(img, d)
    dock(img, d)
    box = (56, 64, W - 56, 618)
    window(img, d, box, "Applications - DEEPLINUX OS", "monitor")
    d = ImageDraw.Draw(img)
    rr(d, (box[0] + 1, box[1] + 41, box[2] - 1, box[3] - 1), 0, fill=(16, 13, 26))
    rr(d, (box[0] + 20, box[1] + 52, box[2] - 20, box[1] + 92), 10,
       fill=(26, 21, 42), outline=LINE, width=1)
    lt(d, (box[0] + 40, box[1] + 72), "Search apps and tools", f(13), FAINT)
    lt(d, (box[2] - 34, box[1] + 72), "Ctrl+K", f(11), FAINT, "rm")
    chips = ['All', 'Security', 'Network', 'Forensics', 'Development', 'Internet', 'System', 'Settings']
    x = box[0] + 20
    for i, c in enumerate(chips):
        wid = d.textlength(c, font=f(11)) + 28
        rr(d, (x, box[1] + 104, x + wid, box[1] + 132), 14,
           fill=(58, 42, 106) if i == 0 else (26, 21, 42), outline=LINE, width=1)
        lt(d, (x + wid / 2, box[1] + 118), c, f(11), INK if i == 0 else DIM, "mm")
        x += wid + 8
    tiles = [('terminal', 'Terminal'), ('firefox', 'Firefox'), ('files', 'Files'), ('editor', 'Text Editor'), ('settings', 'Settings'), ('network', 'Network'), ('software', 'Software'), ('logs', 'Logs'), ('burpsuite', 'Burp Suite'), ('wireshark', 'Wireshark'), ('nmap', 'Nmap'), ('metasploit', 'Metasploit'), ('ghidra', 'Ghidra'), ('zaproxy', 'ZAP'), ('autopsy', 'Autopsy'), ('sqlmap', 'sqlmap'), ('python', 'Python'), ('git', 'Git'), ('code', 'Code'), ('monitor', 'System Monitor'), ('archive', 'Archives'), ('updates', 'Updates'), ('users', 'Users'), ('power', 'Power'), ('mail', 'Mail'), ('tor', 'Tor'), ('wifi', 'Wi-Fi'), ('firewall', 'Firewall'), ('dev', 'Development'), ('internet', 'Internet'), ('graphics', 'Graphics'), ('system', 'System')]
    cols = 8
    gw = (box[2] - box[0] - 40) / cols
    y0 = box[1] + 150
    rh = 98
    for i, (name, label) in enumerate(tiles):
        cx = box[0] + 20 + gw * (i % cols) + gw / 2
        cy = y0 + (i // cols) * rh
        ic = app_icon(name, 46)
        if ic is not None:
            img.paste(ic, (int(cx - 23), int(cy)), ic)
        lt(d, (cx, cy + 62), label, f(10.5), INK, "mm")
    lt(d, (box[0] + 20, box[3] - 22),
       "60 tools in 8 sections - every tool has its own entry", f(11), FAINT)
    lt(d, (box[2] - 20, box[3] - 22), "1 / 3", f(11), FAINT, "rm")
    mark(img, "applications page: search on top, sections, adaptive grid - design render")
    return img


def files():
    img = wallpaper()
    d = ImageDraw.Draw(img)
    panel(img, d)
    dock(img, d, highlight="folder")
    box = (110, 90, W - 110, H - 120)
    window(img, d, box, "Files — /home/deeplinux", "folder")
    d = ImageDraw.Draw(img)
    sx = box[0]
    rr(d, (sx, box[1] + 41, sx + 220, box[3] - 1), 0, fill=(22, 18, 34))
    lt(d, (sx + 24, box[1] + 66), "Places", f(12, "Bold"), DIM)
    places = [("folder", "Home"), ("file", "Documents"), ("folder", "Downloads"),
              ("monitor", "Desktop"), ("shield", "der3 project"), ("globe", "Network")]
    y = box[1] + 104
    for kind, label in places:
        sel = label == "Home"
        if sel:
            rr(d, (sx + 12, y - 16, sx + 208, y + 16), 8, fill=(48, 36, 88))
        img.paste(glyph(kind, 16, DIM), (sx + 26, y - 8), glyph(kind, 16, DIM))
        lt(d, (sx + 52, y), label, f(12), INK if sel else DIM)
        y += 36
    lt(d, (sx + 244, box[1] + 66), "Home  ›  der3 project", f(12), DIM)
    rows = [("folder", "Documents", "Folder", "29 Dec 22:04"),
            ("folder", "Downloads", "Folder", "29 Dec 21:50"),
            ("shield", "der3", "Project folder", "29 Dec 22:01"),
            ("file", "build-notes.md", "3.2 KB", "29 Dec 21:58"),
            ("file", "deeplinux-1.0-live-amd64.iso", "3.4 GB", "29 Dec 21:47"),
            ("file", "der3-guide.pdf", "1.1 MB", "29 Dec 20:12")]
    y = box[1] + 110
    d.line([sx + 244, y - 20, box[2] - 24, y - 20], fill=LINE, width=1)
    for kind, name, kindtxt, date in rows:
        if name == "der3":
            rr(d, (sx + 238, y - 14, box[2] - 18, y + 30), 8, fill=(48, 36, 88))
        img.paste(glyph(kind, 22, INK), (sx + 258, y - 2), glyph(kind, 22, INK))
        lt(d, (sx + 292, y + 8), name, f(13, "SemiBold" if name == "der3" else "Regular"), INK)
        lt(d, (box[2] - 320, y + 8), kindtxt, f(11), DIM)
        lt(d, (box[2] - 150, y + 8), date, f(11), FAINT)
        y += 54
    mark(img, "file manager, English default — design render")
    return img


def terminal():
    img = wallpaper()
    d = ImageDraw.Draw(img)
    panel(img, d)
    dock(img, d, highlight="terminal")
    box = (70, 90, W - 70, H - 96)
    window(img, d, box, "kitty — zsh", "terminal", body_bg=(10, 8, 16))
    d = ImageDraw.Draw(img)
    ty = box[1] + 42
    d.rectangle([box[0] + 1, ty, box[2] - 1, ty + 30], fill=(22, 18, 36))
    d.rectangle([box[0] + 1, ty, box[0] + 210, ty + 30], fill=(10, 8, 16))
    lt(d, (box[0] + 18, ty + 15), "1  zsh", mono(14), INK)
    lt(d, (box[0] + 200, ty + 15), "+", mono(14, True), DIM)
    lt(d, (box[0] + 236, ty + 15), "2  der3 doctor", mono(14), FAINT)
    x = box[0] + 22
    y = ty + 52
    lines = [
        ("DEEPLINUX OS 1.0", mono(14, True), CYAN),
        ("GO DEEP. THINK BEYOND.", mono(14), DIM),
        ("60 tools · 8 sections · 'der3 doctor' shows what is installed", mono(14), FAINT),
        ("", mono(14), DIM),
        ("deeplinux@deeplinux-os ~ ❯ der3", mono(14, True), INK),
        ("SECTION            TOOLS   READY   WHAT IT IS", mono(14, True), DIM),
        ("Reconnaissance     10      10      Map the network before touching anything.", mono(14), INK),
        ("Web                13      13      Paths, versions, known issues.", mono(14), INK),
        ("Passwords          6       6       Hash cracking and wordlists.", mono(14), INK),
        ("Wireless           5       5       Scan and test wireless networks.", mono(14), INK),
        ("", mono(14), DIM),
        ("deeplinux@deeplinux-os ~ ❯ der3 show nmap", mono(14, True), INK),
        ("  nmap  Port and service scanner", mono(14, True), CYAN),
        ("  Reconnaissance · level: Beginner · installed", mono(14), DIM),
        ("  example: nmap -sV -T4 192.168.1.0/24", mono(14), OK),
        ("", mono(14), DIM),
        ("deeplinux@deeplinux-os ~ ❯ der3 find w", mono(14, True), INK),
        ("", mono(14), DIM),
        ("deeplinux@deeplinux-os ~ ❯ ", mono(14, True), INK),
    ]
    ghost = None
    for text, font, colour in lines:
        if text:
            lt(d, (x, y), text, font, colour)
            if "find w" in text:
                ghost = (x + d.textlength(text, font=font), y)
        y += 24
    if ghost:
        lt(d, ghost, "ifi", mono(14), (105, 100, 135))
    d.rectangle([box[0] + 1, box[3] - 34, box[2] - 1, box[3] - 1], fill=(22, 18, 36))
    lt(d, (box[0] + 20, box[3] - 17),
       "Ctrl+P palette   ·   Ctrl+R history   ·   Ctrl+Shift+F search   ·   Ctrl+Shift+E links   ·   Ctrl+Shift+T tab   ·   Ctrl+Shift+\\ split",
       mono(12), FAINT)
    mark(img, "terminal, English always (also in Arabic mode) — design render")
    return img


def settings():
    img = wallpaper()
    d = ImageDraw.Draw(img)
    panel(img, d)
    dock(img, d, highlight="gear")
    box = (110, 90, W - 110, H - 116)
    window(img, d, box, "Settings — Language & Region", "gear")
    d = ImageDraw.Draw(img)
    cats = [("gear", "Appearance"), ("monitor", "Display"), ("globe", "Language & Region"),
            ("wifi", "Network"), ("volume", "Sound"), ("user", "Users"),
            ("lock", "Privacy"), ("file", "Applications")]
    y = box[1] + 84
    for kind, label in cats:
        sel = label == "Language & Region"
        if sel:
            rr(d, (box[0] + 14, y - 16, box[0] + 236, y + 18), 9, fill=(48, 36, 88))
        img.paste(glyph(kind, 18, INK if sel else DIM), (box[0] + 24, y - 8),
                  glyph(kind, 18, INK if sel else DIM))
        lt(d, (box[0] + 52, y), label, f(12, "SemiBold" if sel else "Regular"),
           INK if sel else DIM)
        y += 44
    xl = box[0] + 300
    xr = box[2] - 26
    lt(d, (xl, box[1] + 78), "Language & Region", f(17, "Bold"), INK)
    lt(d, (xl, box[1] + 108), "Applies to the whole system after signing in again.", f(11), DIM)
    fields = [("Language", "English (United States)"), ("Region", "United States"),
              ("Date format", "2026-12-29"), ("Number format", "123,456.78"),
              ("Text direction", "Left to right"), ("Time zone", "Africa/Cairo (UTC+2)")]
    y = box[1] + 148
    for label, value in fields:
        lt(d, (xl, y), label, f(12), DIM)
        rr(d, (xr - 330, y - 17, xr, y + 17), 8, fill=(28, 23, 44), outline=LINE, width=1)
        lt(d, (xr - 316, y), value, f(12), INK)
        y += 50
    rr(d, (xr - 330, y + 4, xr, y + 44), 9, fill=(28, 23, 44), outline=LINE, width=1)
    lt(d, (xr - 316, y + 24), "Wallpaper: DEEPLINUX (the only one shipped)", f(12), INK)
    mark(img, "settings / language & region, English default — design render")
    return img


def about():
    img = wallpaper()
    d = ImageDraw.Draw(img)
    panel(img, d)
    dock(img, d)
    box = (250, 100, W - 250, H - 120)
    window(img, d, box, "About", "monitor")
    d = ImageDraw.Draw(img)
    lg = logo_img(84)
    img.paste(lg, ((W - lg.width) // 2, box[1] + 62), lg)
    lt(d, (W / 2, box[1] + 172), "DEEPLINUX OS 1.0", f(24, "Bold"), INK, "mm")
    lt(d, (W / 2, box[1] + 206), "GO DEEP. THINK BEYOND.", f(11, "SemiBold"), CYAN, "mm")
    lt(d, (W / 2, box[1] + 236), "A security workstation. English by default, Arabic as a full second language.",
       f(12), (212, 208, 232), "mm")
    rows = [("Kernel", "Linux® 6.x — amd64"), ("Desktop", "XFCE 4.20"),
            ("Language", "English (US) — en_US.UTF-8"), ("Installer", "Calamares 3.4"),
            ("der3 tools", "60 tools, English in the terminal")]
    y = box[1] + 282
    for label, value in rows:
        lt(d, (box[0] + 40, y), label, f(12), DIM)
        lt(d, (box[2] - 190, y), value, f(12, "SemiBold"), INK)
        d.line([box[0] + 40, y + 22, box[2] - 40, y + 22], fill=LINE, width=1)
        y += 44
    lt(d, (W / 2, box[3] - 56), "Built by Abdelfatah Abdelhamed · GPL-3.0-or-later",
       f(12, "SemiBold"), DIM, "mm")
    lt(d, (W / 2, box[3] - 30),
       "Linux® is a registered trademark of Linus Torvalds — used descriptively; no affiliation or endorsement claimed",
       f(9), FAINT, "mm")
    mark(img, "about, English default — design render")
    return img


def login():
    img = wallpaper()
    d = ImageDraw.Draw(img)
    # the greeter's own top panel: clock on the left, session and language on the right
    d.rectangle([0, 0, W, 46], fill=(10, 8, 16))
    lt(d, (24, 23), "22:05", f(14, "SemiBold"), INK, "lm")
    lt(d, (86, 23), "Tue 29 Dec", f(12), DIM, "lm")
    x = W - 26
    for name, label in (("power", ""), ("session", "XFCE"), ("keyboard", "US")):
        ic = app_icon(name, 18)
        if ic is not None:
            img.paste(ic, (int(x - 18), 14), ic)
        x -= 26
        if label:
            lt(d, (x, 23), label, f(12), DIM, "rm")
            x -= d.textlength(label, font=f(12)) + 12
    # the card
    cw, ch = 520, 384
    cx, cy = (W - cw) // 2, 196
    lg = logo_img(64)
    img.paste(lg, ((W - lg.width) // 2, cy - 92), lg)
    rr(d, (cx, cy, cx + cw, cy + ch), 20, fill=(13, 10, 21), outline=(64, 56, 92), width=1)
    av = 96
    ax, ay = W // 2 - av // 2, cy + 28
    d.ellipse([ax - 2, ay - 2, ax + av + 2, ay + av + 2], outline=VIO, width=2)
    d.ellipse([ax, ay, ax + av, ay + av], fill=(40, 32, 70))
    lt(d, (W // 2, ay + av // 2), "AA", f(30, "Bold"), INK, "mm")
    lt(d, (W // 2, ay + av + 26), "Abdelfatah Abdelhamed", f(18, "Bold"), INK, "mm")
    lt(d, (W // 2, ay + av + 50), "deeplinux-os", f(11), FAINT, "mm")
    # password field with the reveal control
    fx0, fx1 = cx + 40, cx + cw - 40
    fy0, fy1 = ay + av + 62, ay + av + 110
    rr(d, (fx0, fy0, fx1, fy1), 11, fill=(24, 19, 38), outline=VIO, width=2)
    lock = app_icon("lock", 18)
    if lock is not None:
        img.paste(lock, (int(fx0 + 16), int(fy0 + 16)), lock)
    lt(d, (fx0 + 46, (fy0 + fy1) // 2), "\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022",
       f(15, "Bold"), INK, "lm")
    eye = app_icon("reveal", 18)
    if eye is not None:
        img.paste(eye, (int(fx1 - 34), int(fy0 + 16)), eye)
    # caps lock warning, straight from the greeter
    wy = fy1 + 16
    warn = app_icon("warning", 16)
    if warn is not None:
        img.paste(warn, (int(W // 2 - 96), int(wy - 2)), warn)
    lt(d, (W // 2 - 72, wy + 6), "Caps Lock is on", f(12), (255, 190, 90), "lm")
    # sign-in row
    by = cy + ch - 60
    rr(d, (W // 2 - 90, by, W // 2 + 90, by + 40), 10, fill=VIO)
    lt(d, (W // 2, by + 20), "Sign in", f(13, "Bold"), (255, 255, 255), "mm")
    # keyboard hints
    lt(d, (W // 2, cy + ch + 36),
       "Enter  sign in      ·      Tab  move      ·      Esc  clear      ·      F1  session      ·      F2  language",
       f(12), (212, 208, 232), "mm")
    lt(d, (W // 2, cy + ch + 72), "DEEPLINUX OS 1.0", f(11, "Bold"), DIM, "mm")
    mark(img, "login screen (slick-greeter), English default - design render")
    return img


def multiwindow():
    img = wallpaper()
    d = ImageDraw.Draw(img)
    panel(img, d)
    dock(img, d)
    fb = (330, 110, W - 40, H - 150)
    window(img, d, fb, "Files — der3 project", "folder")
    d = ImageDraw.Draw(img)
    for i, name in enumerate(["der3", "branding", "site", "tests"]):
        y = fb[1] + 90 + i * 46
        kind = "file" if name == "tests" else "folder"
        img.paste(glyph(kind, 20, DIM), (fb[0] + 40, y - 8), glyph(kind, 20, DIM))
        lt(d, (fb[0] + 72, y), name, f(12), INK)
    ab = (450, 170, 1000, 330)
    window(img, d, ab, "About", "monitor")
    d = ImageDraw.Draw(img)
    lg = logo_img(38)
    img.paste(lg, (ab[0] + 26, ab[1] + 62), lg)
    lt(d, (ab[0] + 80, ab[1] + 66), "DEEPLINUX OS 1.0", f(15, "Bold"), INK)
    lt(d, (ab[0] + 80, ab[1] + 94), "60 tools · English default · XFCE", f(11), DIM)
    lt(d, (ab[0] + 80, ab[1] + 122), "Built by Abdelfatah Abdelhamed", f(11), DIM)
    tb = (120, 330, 760, H - 90)
    window(img, d, tb, "Terminal", "terminal", body_bg=(10, 8, 16))
    d = ImageDraw.Draw(img)
    y = tb[1] + 66
    for text, colour in [("deeplinux@deeplinux-os ~ ❯ der3 find wifi", INK),
                         ("3 tools: wifite · reaver · bettercap", OK),
                         ("deeplinux@deeplinux-os ~ ❯ der3 run nmap", INK),
                         ("…", DIM)]:
        lt(d, (tb[0] + 26, y), text, mono(12), colour)
        y += 28
    mark(img, "several windows, English default — design render")
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "deeplinux", "branding", "os-previews-en"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    screens = {
        "os-en-1-desktop.png": desktop(),
        "os-en-2-menu.png": menu(),
        "os-en-3-apps.png": apps(),
        "os-en-4-files.png": files(),
        "os-en-5-terminal.png": terminal(),
        "os-en-6-settings.png": settings(),
        "os-en-7-about.png": about(),
        "os-en-8-login.png": login(),
        "os-en-9-multiwindow.png": multiwindow(),
    }
    for name, im in screens.items():
        p = os.path.join(a.out, name)
        im.convert("RGB").save(p, optimize=True)
        print(f"  {name:26s} {im.size[0]}x{im.size[1]}  {os.path.getsize(p)/1024:6.1f} KB")


if __name__ == "__main__":
    main()

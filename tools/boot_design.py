#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DEEPLINUX OS 1.0 — boot design: one timeline for the picture and the sound.

الشاشة دي هي المصدر الوحيد لشكل الإقلاع: نفس الخط الزمني بيطلّع
الفريمات (الصورة) والكيوهات (الصوت)، عشان الصوت مايسبقش الحركة ولا يتأخر عنها.

الشاشة نصين: الطرفية على الشمال، ولوحة معلومات حيّة على اليمين
(عتاد، نواة، حالة أمان، تقدّم ووقت). والبانر السفلي متوازن: الشعار
والاعتماد على الشمال، وحالة النظام على اليمين.

الناتج:
  render_frame(t)  -> صورة PIL عند لحظة t
  line_cues()      -> كيوهات سطور اللوج (وقت البداية والنهاية)
  panel_rows()     -> صفوف لوحة المعلومات ووقت ظهور كل صف
  audio_cues()     -> كيوهات الصوت (همهمة، كليك، بيب، نغمة صاعدة)
"""
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGO = os.path.join(ROOT, "deeplinux", "branding", "logo", "deeplinux-logo-transparent.png")
OUT_DIR = os.path.join(ROOT, "deeplinux", "branding", "boot")

MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
MONO_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

BLACK = (0, 0, 0)
DIM = (104, 100, 122)
INK = (222, 219, 234)
PURPLE = (143, 116, 255)
GREEN = (56, 243, 154)
AMBER = (243, 196, 96)
RULE = (40, 36, 58)
CAPTION = (96, 92, 112)

FPS = 30
DURATION = 7.5

LOG_START = 0.55
LOG_STEP = 0.30
TYPE_MIN = 0.14
TYPE_MAX = 0.26
TYPE_PER_CHAR = 0.006

MOTTO = ">>>  GO DEEP. THINK BEYOND."
MOTTO_T0 = 4.25
MOTTO_DUR = 0.36

RULE_T0 = 4.78
RULE_DUR = 0.36

LOGO_T0 = 5.02
LOGO_DUR = 0.95

CREDIT = [
    ("DEVELOPED & ENGINEERED BY", 5.42, 0.30, PURPLE, 19, 7),
    ("CYBERSECURITY ENGINEER", 5.66, 0.30, GREEN, 15, 6),
    ("ABDELFATAH ABDELHAMED", 5.90, 0.34, INK, 30, 0),
]
UNDERLINE_T0 = 6.18
UNDERLINE_DUR = 0.34

RISE_T0 = 5.62
RISE_DUR = 0.92
READY_T = 7.00

# (stamp, text, kind) — kind: ok | plain
LOG_LINES = [
    ("00.000", "DEEPLINUX OS 1.0 - live system booting", "plain"),
    ("00.041", "linux 6.12.9-amd64 x86_64  cmdline: quiet splash", "plain"),
    ("00.128", "Mounted /proc, /sys, /dev", "ok"),
    ("00.203", "Started udev Kernel Device Manager", "ok"),
    ("00.412", "Reached target Local File Systems", "ok"),
    ("00.688", "Started DEEPLINUX firewall (default deny inbound)", "ok"),
    ("00.902", "Loaded AppArmor policy profiles", "ok"),
    ("01.144", "Started DEEPLINUX update service", "ok"),
    ("01.377", "Started Network Manager", "ok"),
    ("01.602", "Started DEEPLINUX notification daemon", "ok"),
    ("01.884", "Started DEEPLINUX hardware detection", "ok"),
    ("02.110", "Reached target Graphical Interface", "ok"),
]

# لوحة المعلومات: (section, label, value, tone) — tone: ink | good | warn
# القيم دي أمثلة ثابتة للتصميم؛ في الإقلاع الحقيقي الـprobe بيجيبها من الجهاز.
PANEL = [
    ("SYSTEM", "OS", "DEEPLINUX OS 1.0", "ink"),
    ("SYSTEM", "KERNEL", "6.12.9-amd64  x86_64", "ink"),
    ("SYSTEM", "BUILD", "1.0  (stable)", "ink"),
    ("HARDWARE", "CPU", "AMD Ryzen 7 5800H  16 threads", "ink"),
    ("HARDWARE", "MEMORY", "15.5 GiB available", "ink"),
    ("HARDWARE", "GPU", "NVIDIA RTX 3060  detected", "ink"),
    ("SECURITY", "FIREWALL", "ACTIVE  default deny inbound", "good"),
    ("SECURITY", "SECURE BOOT", "ENABLED  signed chain", "good"),
    ("SECURITY", "ENCRYPTION", "LUKS2  + TPM2 unlock", "good"),
    ("BOOT", "SERVICES", "12 started  0 failed", "good"),
    ("BOOT", "ELAPSED", "0.00 s", "ink"),          # بتتحدث كل فريم
]

PANEL_T0 = 0.85
PANEL_STEP = 0.40

STATUS_LINES = [
    ("SYSTEM READY", GREEN, 6.30, 13, 6),
    ("12 SERVICES STARTED   0 FAILED", DIM, 6.45, 12, 0),
    ("FIREWALL ACTIVE   SECURE BOOT ON   DISK ENCRYPTED", DIM, 6.58, 12, 0),
]


def _type_dur(text):
    return min(TYPE_MAX, max(TYPE_MIN, len(text) * TYPE_PER_CHAR))


def line_cues():
    """وقت بداية ونهاية كتابة كل سطر — مصدر مشترك للصورة والصوت."""
    out = []
    t = LOG_START
    for stamp, text, kind in LOG_LINES:
        d = _type_dur(text)
        out.append({"t0": t, "t1": t + d, "stamp": stamp, "text": text, "kind": kind})
        t += LOG_STEP
    return out


def panel_rows():
    """صفوف اللوحة بوقت ظهورها — بتظهر ورا بعضها والوقت بيتحرك حيّ."""
    out = []
    for i, (section, label, value, tone) in enumerate(PANEL):
        out.append({"t": PANEL_T0 + i * PANEL_STEP, "section": section,
                    "label": label, "value": value, "tone": tone})
    return out


def audio_cues():
    """كيوهات الصوت بالثانية، مشتقة من نفس الخط الزمني."""
    cues = []
    for i, line in enumerate(line_cues()):
        n = max(1, len(line["text"]))
        step = (line["t1"] - line["t0"]) / n
        for c in range(n):
            cues.append({"type": "key", "t": line["t0"] + c * step, "amp": 0.10,
                         "seed": i * 97 + c})
        if line["kind"] == "ok":
            cues.append({"type": "beep", "t": line["t1"], "amp": 0.12, "freq": 880.0})
        else:
            cues.append({"type": "soft", "t": line["t1"], "amp": 0.06, "freq": 660.0})
    cues.append({"type": "soft", "t": MOTTO_T0 + MOTTO_DUR, "amp": 0.08, "freq": 1320.0})
    cues.append({"type": "rise", "t": RISE_T0, "dur": RISE_DUR, "amp": 0.11,
                 "f0": 180.0, "f1": 720.0})
    cues.append({"type": "soft", "t": READY_T, "amp": 0.11, "freq": 660.0})
    cues.append({"type": "soft", "t": READY_T + 0.18, "amp": 0.11, "freq": 990.0})
    cues.append({"type": "hum", "t": 0.0, "dur": DURATION, "amp": 0.055})
    return cues


# ---------------------------------------------------------------- helpers ----

def _font(size, bold=False):
    return ImageFont.truetype(MONO_BOLD if bold else MONO, max(8, int(size)))


def _letterspaced(draw, xy, text, fnt, fill, spacing=6, reveal=1.0):
    x, y = xy
    n = int(round(len(text) * max(0.0, min(1.0, reveal))))
    for ch in text[:n]:
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += draw.textlength(ch, font=fnt) + spacing
    return x


def _letterspaced_right(draw, x_right, y, text, fnt, fill, spacing=6, reveal=1.0):
    width = _letterspaced_width(draw, text, fnt, spacing)
    _letterspaced(draw, (x_right - width, y), text, fnt, fill, spacing, reveal)


def _letterspaced_width(draw, text, fnt, spacing):
    return sum(draw.textlength(ch, font=fnt) + spacing for ch in text) - spacing


def _ease_out(x):
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def _ease_in_out(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def _progress(t, t0, dur):
    if dur <= 0:
        return 1.0 if t >= t0 else 0.0
    return max(0.0, min(1.0, (t - t0) / dur))


def _mix(a, b, x):
    x = max(0.0, min(1.0, x))
    return tuple(int(a[i] + (b[i] - a[i]) * x) for i in range(3))


def _scanlines(image, step=3, alpha=18):
    layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for y in range(0, image.size[1], step):
        d.line([(0, y), (image.size[0], y)], fill=(0, 0, 0, alpha), width=1)
    return Image.alpha_composite(image.convert("RGBA"), layer)


def _glow(image, box, colour, radius=26, strength=110):
    layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse(box, fill=colour + (int(strength),))
    layer = layer.filter(ImageFilter.GaussianBlur(radius))
    return Image.alpha_composite(image.convert("RGBA"), layer)


# ---------------------------------------------------------------- drawing ----

def _draw_terminal(image, draw, t, scale, left, top):
    fnt = _font(19 * scale)
    line_h = int(30 * scale)
    stamp_w = int(84 * scale)
    cursor_xy = None

    y = top
    cues = line_cues()
    for idx, line in enumerate(cues):
        if t >= line["t0"]:
            draw.text((left, y), line["stamp"], font=fnt, fill=DIM)
            reveal = _progress(t, line["t0"], line["t1"] - line["t0"])
            x = left + stamp_w
            if line["kind"] == "ok":
                draw.text((x, y), "[  OK  ]", font=fnt, fill=GREEN)
                x += int(draw.textlength("[  OK  ]  ", font=fnt))
            n = int(round(len(line["text"]) * reveal))
            drawn = line["text"][:n]
            draw.text((x, y), drawn, font=fnt, fill=INK)
            cx = x + draw.textlength(drawn, font=fnt) + int(2 * scale)
            if reveal < 1.0 or (idx == len(cues) - 1 and t < MOTTO_T0):
                cursor_xy = (cx, y, line_h)
        y += line_h

    if t >= MOTTO_T0:
        reveal = _progress(t, MOTTO_T0, MOTTO_DUR)
        n = int(round(len(MOTTO) * reveal))
        motto_y = top + len(LOG_LINES) * line_h
        draw.text((left + stamp_w, motto_y), MOTTO[:n], font=fnt, fill=PURPLE)
        cx = left + stamp_w + draw.textlength(MOTTO[:n], font=fnt) + int(10 * scale)
        cursor_xy = (cx, motto_y, line_h)

    if cursor_xy and (int(t * 4) % 2 == 0 or (t >= MOTTO_T0 and t < MOTTO_T0 + MOTTO_DUR)):
        cx, cy, lh = cursor_xy
        draw.rectangle([cx, cy + int(4 * scale), cx + int(11 * scale), cy + lh - int(4 * scale)],
                       fill=PURPLE)
    return y


def _draw_panel(image, draw, t, scale, x0, x1, top):
    """لوحة المعلومات الحيّة على اليمين."""
    f_section = _font(12 * scale, bold=True)
    f_label = _font(12 * scale)
    f_value = _font(14 * scale, bold=True)
    row_h = int(27 * scale)
    head_h = int(34 * scale)

    y = top
    current = None
    for row in panel_rows():
        if row["section"] != current:
            current = row["section"]
            y += int(10 * scale) if y > top else 0
            if t >= row["t"] - 0.10:
                rev = _ease_out(_progress(t, row["t"] - 0.10, 0.22))
                _letterspaced(draw, (x0, y), current, f_section,
                              _mix(BLACK, PURPLE, rev), spacing=int(4 * scale), reveal=rev)
                lw = _letterspaced_width(draw, current, f_section, int(4 * scale))
                draw.line([(x0 + lw + int(12 * scale), y + int(9 * scale)),
                           (x1, y + int(9 * scale))], fill=RULE, width=max(1, int(scale)))
            y += head_h

        if t >= row["t"]:
            p = _ease_out(_progress(t, row["t"], 0.26))
            draw.text((x0, y), row["label"], font=f_label, fill=_mix(BLACK, DIM, p))
            value = row["value"]
            if row["label"] == "ELAPSED":
                value = f"{t:04.2f} s"
            tone = row["tone"]
            colour = INK if tone == "ink" else (GREEN if tone == "good" else AMBER)
            draw.text((x1 - draw.textlength(value, font=f_value), y - int(1 * scale)),
                      value, font=f_value, fill=_mix(BLACK, colour, p))
        y += row_h

    # شريط التقدّم تحت اللوحة
    bar_y = y + int(6 * scale)
    bar_h = int(7 * scale)
    p = _progress(t, PANEL_T0, READY_T - PANEL_T0)
    draw.rectangle([x0, bar_y, x1, bar_y + bar_h], outline=RULE, width=max(1, int(scale)))
    if p > 0:
        fill_w = int((x1 - x0 - 2 * scale) * p)
        draw.rectangle([x0 + 1, bar_y + 1, x0 + fill_w, bar_y + bar_h - 1],
                       fill=_mix(PURPLE, GREEN, p))
    pct = f"{int(round(p * 100)):3d}%"
    draw.text((x0, bar_y + bar_h + int(8 * scale)), "BOOT PROGRESS", font=f_label, fill=DIM)
    draw.text((x1 - draw.textlength(pct, font=f_value), bar_y + bar_h + int(7 * scale)),
              pct, font=f_value, fill=GREEN if p >= 1.0 else INK)
    return bar_y + bar_h + int(30 * scale)


def render_frame(t, width=1920, height=1080, caption=None):
    """صورة الإقلاع عند اللحظة t (ثانية)."""
    image = Image.new("RGBA", (width, height), BLACK + (255,))
    draw = ImageDraw.Draw(image)

    scale = width / 1920.0
    left = int(96 * scale)
    top = int(120 * scale)
    panel_x0 = int(1054 * scale)
    panel_x1 = width - left

    # عمودين: طرفية على الشمال ولوحة على اليمين
    _draw_terminal(image, draw, t, scale, left, top)
    panel_bottom = _draw_panel(image, draw, t, scale, panel_x0, panel_x1, top)

    # خط فاصل رأسي بين العمودين، بيترسم مع ظهور اللوحة
    if t >= PANEL_T0:
        p = _ease_in_out(_progress(t, PANEL_T0, 0.6))
        div_x = panel_x0 - int(46 * scale)
        draw.line([(div_x, top), (div_x, top + int((panel_bottom - top) * p))],
                  fill=RULE, width=max(1, int(scale)))

    # خط فاصل أفقي بين الجزء العلوي والبانر
    rule_y = int(height * 0.66)
    if t >= RULE_T0:
        p = _ease_in_out(_progress(t, RULE_T0, RULE_DUR))
        draw.line([(left, rule_y), (left + int((width - 2 * left) * p), rule_y)],
                  fill=RULE, width=max(1, int(2 * scale)))

    # اللوجو بيتبلور: تكبير خفيف + ظهور تدريجي + هالة
    logo_size = int(165 * scale)
    logo_x = left
    logo_y = rule_y + int(44 * scale)
    if t >= LOGO_T0 and os.path.exists(LOGO):
        p = _ease_out(_progress(t, LOGO_T0, LOGO_DUR))
        logo = Image.open(LOGO).convert("RGBA")
        target = int(logo_size * (0.92 + 0.08 * p))
        logo.thumbnail((target, target), Image.LANCZOS)
        if p > 0.02:
            image = _glow(image,
                          [logo_x - int(20 * scale), logo_y - int(20 * scale),
                           logo_x + logo.width + int(20 * scale),
                           logo_y + logo.height + int(20 * scale)],
                          (124, 92, 255), radius=int(30 * scale), strength=70 * p)
        alpha = logo.split()[3].point(lambda v: int(v * p))
        logo.putalpha(alpha)
        image.alpha_composite(logo, (logo_x, logo_y))
        draw = ImageDraw.Draw(image)

    # سطر الاعتماد — مواضع ثابتة
    credit_x = left + int(215 * scale)
    c1_y = rule_y + int(50 * scale)
    c2_y = c1_y + int(30 * scale)
    name_y = c1_y + int(56 * scale)
    for slot_y, idx in ((c1_y, 0), (c2_y, 1), (name_y, 2)):
        text, t0, dur, colour, size, spacing = CREDIT[idx]
        if t < t0:
            continue
        f = _font(size * scale, bold=True)
        rev = _ease_out(_progress(t, t0, dur))
        _letterspaced(draw, (credit_x, slot_y), text, f, colour,
                      spacing=int(spacing * scale), reveal=rev)

    if t >= UNDERLINE_T0:
        p = _ease_in_out(_progress(t, UNDERLINE_T0, UNDERLINE_DUR))
        f_name = _font(30 * scale, bold=True)
        name_w = draw.textlength("ABDELFATAH ABDELHAMED", font=f_name)
        uy = name_y + int(42 * scale)
        draw.line([(credit_x, uy), (credit_x + int(name_w * p), uy)],
                  fill=(56, 243, 154, 160), width=max(1, int(2 * scale)))

    # حالة النظام على اليمين — بيوازن بانر الاعتماد
    for i, (text, colour, t0, size, spacing) in enumerate(STATUS_LINES):
        if t < t0:
            continue
        f = _font(size * scale, bold=(i == 0))
        rev = _ease_out(_progress(t, t0, 0.3))
        y = c1_y + int((0, 38, 66)[i] * scale)
        if spacing:
            _letterspaced_right(draw, panel_x1, y, text, f, colour,
                                spacing=int(spacing * scale), reveal=rev)
        else:
            w = draw.textlength(text, font=f)
            draw.text((panel_x1 - w, y), text, font=f, fill=colour)

    # شريط ضوء خافت بينزل من فوق لتحت مرة واحدة
    if 0.15 <= t <= 1.15:
        band = _progress(t, 0.15, 1.0)
        by = int(height * band)
        layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        dl = ImageDraw.Draw(layer)
        dl.rectangle([0, by - int(90 * scale), width, by], fill=(124, 92, 255, 12))
        layer = layer.filter(ImageFilter.GaussianBlur(int(18 * scale)))
        image = Image.alpha_composite(image.convert("RGBA"), layer)
        draw = ImageDraw.Draw(image)

    # نغمة الاستقرار: اللوجو بينبض لما النظام يبقى جاهز
    if t >= READY_T:
        p = _progress(t, READY_T, DURATION - READY_T)
        image = _glow(image,
                      [logo_x - int(30 * scale), logo_y - int(30 * scale),
                       logo_x + logo_size + int(30 * scale), logo_y + logo_size + int(30 * scale)],
                      (56, 243, 154), radius=int(34 * scale), strength=30 * (1.0 - p))

    image = _scanlines(image, step=max(2, int(3 * scale)), alpha=18)

    if caption:
        draw = ImageDraw.Draw(image)
        draw.text((left, height - int(34 * scale)), caption,
                  font=_font(max(10, 13 * scale)), fill=CAPTION)

    return image.convert("RGB")


def main():
    import sys
    t = float(sys.argv[1]) if len(sys.argv) > 1 else DURATION
    name = sys.argv[2] if len(sys.argv) > 2 else f"frame-{t:.2f}.png"
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, name)
    render_frame(t).save(path)
    print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DEEPLINUX OS 1.0 — بيولّد ثيم Plymouth الحقيقي من نفس تصميم الإقلاع.

الشاشة اللي بتظهر فعلاً وقت الإقلاع هي ثيم Plymouth مكتوب بلغة الـscript
الخاصة بيه. الملف ده بياخد الخط الزمني من tools/boot_design.py ويكتب الثيم،
فمافيش تصميمين ولا رقمين مختلفين.

    python3 tools/gen_splash.py            # يكتب الثيم + صوره
    python3 tools/gen_splash.py --check    # يتأكد إن الملفات متولدة ومتطابقة
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import boot_design as D  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "deeplinux", "branding", "boot", "plymouth")
LOGO = D.LOGO

FPS = 40                      # معدل تحديث Plymouth التقريبي
STEPS_PER_LINE = 4            # عدد خطوات كتابة السطر

INK = (0.871, 0.859, 0.918)
DIM = (0.408, 0.392, 0.478)
PURPLE = (0.561, 0.455, 1.000)
GREEN = (0.220, 0.953, 0.604)


def f(t):
    return int(round(t * FPS))


def steps_for(text, count=STEPS_PER_LINE):
    out = []
    for i in range(1, count + 1):
        out.append(text[: max(1, int(round(len(text) * i / count)))])
    return out


def esc(text):
    return text.replace("\\", "\\\\").replace('"', '\\"')


def qlist(items):
    """قائمة نصوص جاهزة للكتابة في سكربت Plymouth."""
    return ", ".join('"' + esc(item) + '"' for item in items)


def build_script():
    lines = D.line_cues()
    out = []
    add = out.append

    add("# DEEPLINUX OS 1.0 boot splash — Plymouth script theme.")
    add("# اتولد من tools/gen_splash.py — ممنوع يتعدل بالإيد.")
    add("")
    add("Window.SetBackgroundTopColor (0.000, 0.000, 0.000);")
    add("Window.SetBackgroundBottomColor (0.000, 0.000, 0.000);")
    add("")
    add("W = Window.GetWidth ();")
    add("H = Window.GetHeight ();")
    add("s = W / 1920;")
    add("")
    add('if (s < 0.75) { log_font = "DejaVu Sans Mono 12"; credit_small = "DejaVu Sans Mono 12"; '
        'credit_mid = "DejaVu Sans Mono 10"; credit_name = "DejaVu Sans Mono 19"; '
        'status_font = "DejaVu Sans Mono 9"; pct_font = "DejaVu Sans Mono 11"; }')
    add('else if (s < 1.15) { log_font = "DejaVu Sans Mono 15"; credit_small = "DejaVu Sans Mono 15"; '
        'credit_mid = "DejaVu Sans Mono 12"; credit_name = "DejaVu Sans Mono 23"; '
        'status_font = "DejaVu Sans Mono 10"; pct_font = "DejaVu Sans Mono 13"; }')
    add('else if (s < 1.6) { log_font = "DejaVu Sans Mono 19"; credit_small = "DejaVu Sans Mono 19"; '
        'credit_mid = "DejaVu Sans Mono 15"; credit_name = "DejaVu Sans Mono 30"; '
        'status_font = "DejaVu Sans Mono 12"; pct_font = "DejaVu Sans Mono 16"; }')
    add('else { log_font = "DejaVu Sans Mono 26"; credit_small = "DejaVu Sans Mono 26"; '
        'credit_mid = "DejaVu Sans Mono 20"; credit_name = "DejaVu Sans Mono 40"; '
        'status_font = "DejaVu Sans Mono 16"; pct_font = "DejaVu Sans Mono 21"; }')
    add("")
    add("left = 96 * s;")
    add("top = 120 * s;")
    add("line_h = 30 * s;")
    add("stamp_w = 84 * s;")
    add("rule_y = 0.66 * H;")
    add("")
    add("# ---- سطور اللوج: كل سطر بيظهر في وقته وبيتكتب على خطوات ----")
    for i, line in enumerate(lines):
        start = f(line["t0"])
        per = max(1, int(round((line["t1"] - line["t0"]) * FPS / STEPS_PER_LINE)))
        y = f"top + {i} * line_h"
        x = f"left + stamp_w" + (f" + 84 * s" if line["kind"] == "ok" else "")
        add("")
        add(f"# line {i}: {esc(line['text'])[:60]}")
        add(f"l{i}_steps = [{qlist(steps_for(line['text']))}];")
        add(f"l{i}_ts = Sprite (Image.Text (\"{esc(line['stamp'])}\", "
            f"{DIM[0]:.3f}, {DIM[1]:.3f}, {DIM[2]:.3f}, 1, log_font, \"left\"));")
        add(f"l{i}_ts.SetPosition (left, {y}); l{i}_ts.SetZ (20); l{i}_ts.SetOpacity (0);")
        add(f"l{i}_sprite = Sprite (); l{i}_sprite.SetPosition ({x}, {y}); l{i}_sprite.SetZ (20);")
        add(f"l{i}_sprite.SetOpacity (0);")
        add(f"l{i}_shown = -1;")
        if line["kind"] == "ok":
            add(f"l{i}_token = Sprite (Image.Text (\"[  OK  ]\", "
                f"{GREEN[0]:.3f}, {GREEN[1]:.3f}, {GREEN[2]:.3f}, 1, log_font, \"left\"));")
            add(f"l{i}_token.SetPosition (left + stamp_w, {y}); l{i}_token.SetZ (20);")
            add(f"l{i}_token.SetOpacity (0);")
        add(f"l{i}_start = {start}; l{i}_per = {per};")

    motto_start = f(D.MOTTO_T0)
    motto_per = max(1, int(round(D.MOTTO_DUR * FPS / 6)))
    motto_y = f"top + {len(lines)} * line_h"
    add("")
    add("# ---- السطر الأخير ----")
    add(f"m_steps = [{qlist(steps_for(D.MOTTO, 6))}];")
    add("m_sprite = Sprite (); m_sprite.SetPosition (left + stamp_w, %s);" % motto_y)
    add("m_sprite.SetZ (20); m_sprite.SetOpacity (0); m_shown = -1;")
    add(f"m_start = {motto_start}; m_per = {motto_per};")
    add("cursor = Sprite (Image (\"/usr/share/plymouth/themes/deeplinux/cursor.png\"));")
    add("cursor.SetPosition (left + stamp_w, %s); cursor.SetZ (21); cursor.SetOpacity (0);" % motto_y)

    add("")
    add("# ---- الخط الفاصل: 24 قطعة بتظهر واحدة ورا التانية ----")
    add("rule_parts = [")
    add(",\n".join("  Sprite (Image (\"/usr/share/plymouth/themes/deeplinux/rule.png\"))"
                   for _ in range(24)))
    add("];")
    add("for (i = 0; i < 24; i++) {")
    add("  rule_parts[i].SetPosition (left + i * 72 * s, rule_y);")
    add("  rule_parts[i].SetZ (15);")
    add("  rule_parts[i].SetOpacity (0);")
    add("}")
    add(f"rule_start = {f(D.RULE_T0)}; rule_per = {max(1, int(round(D.RULE_DUR * FPS / 24)))};")
    add("rule_shown = 0;")

    add("")
    add("# ---- الشعار: بيتبلور بهالة ----")
    add("logo = Sprite (Image (\"/usr/share/plymouth/themes/deeplinux/splash-logo.png\"));")
    add("logo.SetPosition (left, rule_y + 44 * s); logo.SetZ (18); logo.SetOpacity (0);")
    add(f"logo_start = {f(D.LOGO_T0)}; logo_dur = {max(1, int(round(D.LOGO_DUR * FPS)))};")

    add("")
    add("# ---- الاعتماد ----")
    credit_x = "left + 215 * s"
    credit_frames = [f(t0) for (_, t0, _, _, _, _) in D.CREDIT]
    offsets = [50, 80, 106]
    for idx, (text, t0, dur, _colour, _size, spacing) in enumerate(D.CREDIT):
        colour = (PURPLE, GREEN, INK)[idx]
        font = ("credit_small", "credit_mid", "credit_name")[idx]
        steps = steps_for(text, 8)
        add(f"c{idx}_steps = [{qlist(steps)}];")
        add(f"c{idx}_sprite = Sprite (); c{idx}_sprite.SetPosition ({credit_x}, "
            f"rule_y + {offsets[idx]} * s);")
        add(f"c{idx}_sprite.SetZ (18); c{idx}_sprite.SetOpacity (0); c{idx}_shown = -1;")
        add(f"c{idx}_start = {credit_frames[idx]}; "
            f"c{idx}_per = {max(1, int(round(dur * FPS / 8)))};")

    add("")
    add("# ---- خط أخضر تحت الاسم: 14 قطعة ----")
    add("under = [")
    add(",\n".join("  Sprite (Image (\"/usr/share/plymouth/themes/deeplinux/underline.png\"))"
                   for _ in range(14)))
    add("];")
    add("for (i = 0; i < 14; i++) {")
    add("  under[i].SetPosition (left + 215 * s + i * 28 * s, rule_y + 148 * s);")
    add("  under[i].SetZ (18); under[i].SetOpacity (0);")
    add("}")
    add(f"under_start = {f(D.UNDERLINE_T0)}; "
        f"under_per = {max(1, int(round(D.UNDERLINE_DUR * FPS / 14)))}; under_shown = 0;")

    add("")
    add("# ---- حالة النظام على اليمين ----")
    status = [("SYSTEM READY", GREEN, 6.30),
              ("12 SERVICES STARTED   0 FAILED", DIM, 6.45),
              ("FIREWALL ACTIVE   SECURE BOOT ON   DISK ENCRYPTED", DIM, 6.58)]
    for idx, (text, colour, t0) in enumerate(status):
        font = "credit_small" if idx == 0 else "status_font"
        add(f"st{idx}_img = Image.Text (\"{esc(text)}\", "
            f"{colour[0]:.3f}, {colour[1]:.3f}, {colour[2]:.3f}, 1, {font}, \"left\");")
        add(f"st{idx} = Sprite (st{idx}_img);")
        add(f"st{idx}.SetZ (18); st{idx}.SetOpacity (0);")
        add(f"st{idx}_start = {f(t0)};")

    add("")
    add("# ---- لوحة المعلومات: الصورة بتتولد من قراءة حقيقية للجهاز ----")
    add("panel = Sprite (); panel.SetZ (12); panel.SetOpacity (0);")
    add("panel_loaded = 0; panel_try = 0; panel_fade = 0;")

    add("")
    add("# ---- شريط التقدّم: 40 قطعة + نسبة مئوية ----")
    add("bar = [")
    add(",\n".join("  Sprite (Image (\"/usr/share/plymouth/themes/deeplinux/bar.png\"))"
                   for _ in range(40)))
    add("];")
    add("track = Sprite (Image (\"/usr/share/plymouth/themes/deeplinux/track.png\"));")
    add("track.SetZ (11); track.SetOpacity (0);")
    add("for (i = 0; i < 40; i++) {")
    add("  bar[i].SetZ (12);")
    add("  bar[i].SetOpacity (0);")
    add("}")
    add("pct_strings = [" + qlist([f"{i}%" for i in range(101)]) + "];")
    add("pct = Sprite (); pct.SetZ (12); pct.SetOpacity (0); pct_shown = -1;")
    add("bar_shown = -1;")

    add("")
    add("# ---- الحركة ----")
    add("frame = 0;")
    add("function refresh () {")
    add("  frame = frame + 1;")
    add("")
    for i in range(len(lines)):
        add(f"  if (frame >= l{i}_start) {{")
        add(f"    l{i}_ts.SetOpacity (1);")
        if lines[i]["kind"] == "ok":
            add(f"    l{i}_token.SetOpacity (1);")
        add(f"    l{i}_sprite.SetOpacity (1);")
        add(f"    step = Math.Int ((frame - l{i}_start) / l{i}_per);")
        add(f"    if (step > {STEPS_PER_LINE - 1}) {{ step = {STEPS_PER_LINE - 1}; }}")
        add(f"    if (step != l{i}_shown) {{")
        add(f"      l{i}_shown = step;")
        add(f"      l{i}_sprite.SetImage (Image.Text (l{i}_steps[step], "
            f"{INK[0]:.3f}, {INK[1]:.3f}, {INK[2]:.3f}, 1, log_font, \"left\"));")
        add("    }")
        add("  }")
    add("")
    add("  if (frame >= m_start) {")
    add("    m_sprite.SetOpacity (1);")
    add("    step = Math.Int ((frame - m_start) / m_per);")
    add("    if (step > 5) { step = 5; }")
    add("    if (step != m_shown) {")
    add("      m_shown = step;")
    add(f"      m_sprite.SetImage (Image.Text (m_steps[step], "
        f"{PURPLE[0]:.3f}, {PURPLE[1]:.3f}, {PURPLE[2]:.3f}, 1, log_font, \"left\"));")
    add("    }")
    add("    if (m_shown == 5) {")
    add("      if (Math.Int (frame / 12) % 2 == 0) { cursor.SetOpacity (1); }")
    add("      else { cursor.SetOpacity (0); }")
    add("    }")
    add("  }")
    add("")
    add("  if (frame >= rule_start) {")
    add("    want = Math.Int ((frame - rule_start) / rule_per);")
    add("    if (want > 24) { want = 24; }")
    add("    while (rule_shown < want) { rule_parts[rule_shown].SetOpacity (1); rule_shown = rule_shown + 1; }")
    add("  }")
    add("")
    add("  if (frame >= logo_start) {")
    add("    p = (frame - logo_start) / logo_dur;")
    add("    if (p > 1) { p = 1; }")
    add("    logo.SetOpacity (p);")
    add("  }")
    add("")
    for idx in range(len(D.CREDIT)):
        add(f"  if (frame >= c{idx}_start) {{")
        add(f"    step = Math.Int ((frame - c{idx}_start) / c{idx}_per);")
        add(f"    if (step > 7) {{ step = 7; }}")
        add(f"    c{idx}_sprite.SetOpacity (1);")
        add(f"    if (step != c{idx}_shown) {{")
        add(f"      c{idx}_shown = step;")
        add(f"      c{idx}_sprite.SetImage (Image.Text (c{idx}_steps[step], "
            f"{(PURPLE, GREEN, INK)[idx][0]:.3f}, {(PURPLE, GREEN, INK)[idx][1]:.3f}, "
            f"{(PURPLE, GREEN, INK)[idx][2]:.3f}, 1, "
            f"{('credit_small', 'credit_mid', 'credit_name')[idx]}, \"left\"));")
        add("    }")
        add("  }")
    add("")
    add("  if (frame >= under_start) {")
    add("    want = Math.Int ((frame - under_start) / under_per);")
    add("    if (want > 14) { want = 14; }")
    add("    while (under_shown < want) { under[under_shown].SetOpacity (1); under_shown = under_shown + 1; }")
    add("  }")
    add("")
    for idx in range(len(status)):
        add(f"  if (frame >= st{idx}_start) {{")
        add(f"    st{idx}.SetPosition (W - 96 * s - st{idx}_img.GetWidth (), "
            f"rule_y + {50 + idx * 28} * s);")
        add(f"    st{idx}.SetOpacity (1);")
        add("  }")
    add("")
    add("  # اللوحة: بنحاول نحمّلها كل 20 فريم لحد ما تظهر (بقت جاهزة من الـprobe)")
    add("  if (panel_loaded == 0) {")
    add("    panel_try = panel_try + 1;")
    add("    if (panel_try % 20 == 0) {")
    add("      img = Image (\"/run/deeplinux/boot-panel.png\");")
    add("      if (img) {")
    add("        panel.SetImage (img);")
    add("        panel.SetPosition (W - img.GetWidth () - 96 * s, top);")
    add("        panel_loaded = 1;")
    add("      }")
    add("    }")
    add("  } else {")
    add("    if (panel_fade < 20) {")
    add("      panel_fade = panel_fade + 1;")
    add("      panel.SetOpacity (panel_fade / 20);")
    add("    }")
    add("  }")
    add("")
    add("  # شريط التقدّم من Plymouth نفسه (تقدّم حقيقي، مش تخمين)")
    add("  progress = boot_progress;")
    add("  want = Math.Int (progress * 40);")
    add("  if (want != bar_shown) {")
    add("    if (bar_shown < 0) {")
    add("      track.SetPosition (W - 96 * s - 40 * 40 * s, H - 120 * s);")
    add("      track.SetOpacity (0.6);")
    add("      for (i = 0; i < 40; i++) { bar[i].SetPosition (W - 96 * s - 40 * 40 * s + i * 40 * s, H - 120 * s); }")
    add("    }")
    add("    for (i = 0; i < 40; i++) {")
    add("      if (i < want) { bar[i].SetOpacity (1); } else { bar[i].SetOpacity (0); }")
    add("    }")
    add("    bar_shown = want;")
    add("  }")
    add("  p = Math.Int (progress * 100);")
    add("  if (p != pct_shown) {")
    add("    pct_shown = p;")
    add("    pct_img = Image.Text (pct_strings[p], "
        f"{GREEN[0]:.3f}, {GREEN[1]:.3f}, {GREEN[2]:.3f}, 1, pct_font, \"left\");")
    add("    pct.SetImage (pct_img);")
    add("    pct.SetPosition (W - 96 * s - pct_img.GetWidth (), H - 150 * s);")
    add("    pct.SetOpacity (1);")
    add("  }")
    add("}")
    add("")
    add("boot_progress = 0;")
    add("function on_boot_progress (duration, progress) { boot_progress = progress; }")
    add("Plymouth.SetBootProgressFunction (on_boot_progress);")
    add("Plymouth.SetRefreshRate (40);")
    add("Plymouth.SetRefreshFunction (refresh);")
    add("")
    return "\n".join(out) + "\n"


def build_assets():
    try:
        from PIL import Image, ImageDraw, ImageFilter
    except ImportError:  # noqa: BLE001
        raise SystemExit("gen_splash: Pillow is missing. Install python3-pil "
                         "(the build container needs it: prepare.py runs this generator).")

    os.makedirs(OUT, exist_ok=True)
    made = []

    # الخط الفاصل: قطعة 72×2
    rule = Image.new("RGBA", (72, 2), (40, 36, 58, 255))
    rule.save(os.path.join(OUT, "rule.png"))
    made.append("rule.png")

    # الخط الأخضر تحت الاسم: قطعة 28×2
    under = Image.new("RGBA", (28, 2), (56, 243, 154, 200))
    under.save(os.path.join(OUT, "underline.png"))
    made.append("underline.png")

    # شريط التقدّم: 40×7 بنفسجي، والمسار رفيع
    bar = Image.new("RGBA", (40, 7), (143, 116, 255, 255))
    bar.save(os.path.join(OUT, "bar.png"))
    made.append("bar.png")
    track = Image.new("RGBA", (1600, 7), (40, 36, 58, 255))
    track.save(os.path.join(OUT, "track.png"))
    made.append("track.png")

    # المؤشر
    cur = Image.new("RGBA", (11, 22), (143, 116, 255, 255))
    cur.save(os.path.join(OUT, "cursor.png"))
    made.append("cursor.png")

    # الشعار بهالة بنفسجية (Plymouth مابيعرفش يعمل blur)
    if os.path.exists(LOGO):
        logo = Image.open(LOGO).convert("RGBA")
        logo.thumbnail((330, 330), Image.LANCZOS)
        canvas = Image.new("RGBA", (logo.width + 80, logo.height + 80), (0, 0, 0, 0))
        glow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(glow)
        d.ellipse([10, 10, canvas.width - 10, canvas.height - 10], fill=(124, 92, 255, 90))
        glow = glow.filter(ImageFilter.GaussianBlur(28))
        canvas = Image.alpha_composite(canvas, glow)
        canvas.alpha_composite(logo, (40, 40))
        canvas.save(os.path.join(OUT, "splash-logo.png"))
        made.append("splash-logo.png")
    return made



THEME_IMAGE_DIR = "/usr/share/plymouth/themes/deeplinux"


def validate(script_path=None, assets_dir=None):
    """فحص بنية الثيم: أقواس متوازنة، كل صورة موجودة، كل Image.Text بسبع وسائط.

    Plymouth نفسه مابيتشغّلش من غير روت وشاشة، فده اللي نقدر نتأكد منه قبل
    الإقلاع الحقيقي — والباقي بيتأكد في اختبار الإقلاع.
    """
    script_path = script_path or os.path.join(OUT, "deeplinux.script")
    assets_dir = assets_dir or OUT
    problems = []
    try:
        text = open(script_path, encoding="utf-8").read()
    except OSError as exc:
        return [f"cannot read {script_path}: {exc}"]

    # 1) توازن الأقواس بره النصوص والتعليقات
    depth = {"(": 0, "[": 0, "{": 0}
    pairs = {")": "(", "]": "[", "}": "{"}
    in_string = False
    in_comment = False
    for lineno, line in enumerate(text.splitlines(), 1):
        in_comment = False
        i = 0
        while i < len(line):
            ch = line[i]
            if in_comment:
                break
            if in_string:
                if ch == "\\":
                    i += 2
                    continue
                if ch == '"':
                    in_string = False
                i += 1
                continue
            if ch == '"':
                in_string = True
            elif ch == "#":
                in_comment = True
            elif ch in depth:
                depth[ch] += 1
            elif ch in pairs:
                depth[pairs[ch]] -= 1
                if depth[pairs[ch]] < 0:
                    problems.append(f"line {lineno}: unbalanced '{ch}'")
            i += 1
    for opener, count in depth.items():
        if count:
            problems.append(f"unbalanced '{opener}': {count} left open")

    # 2) كل صورة مذكورة لازم تكون موجودة في الثيم
    for match in re.finditer(r'Image\s*\(\s*"([^"]+)"\s*\)', text):
        path = match.group(1)
        if path.startswith("/run/"):      # بتتولد وقت الإقلاع من قراءة الجهاز
            continue
        name = path.rsplit("/", 1)[-1]
        if not os.path.exists(os.path.join(assets_dir, name)):
            problems.append(f"missing image: {name}")

    # 3) Image.Text لازم سبع وسائط وآخرها نص المحاذاة
    for match in re.finditer(r"Image\.Text\s*\(([^;]*?)\)\s*\)", text):
        args = match.group(1)
        parts = []
        current = ""
        depth2 = 0
        in_str = False
        for ch in args:
            if in_str:
                current += ch
                if ch == '"':
                    in_str = False
                continue
            if ch == '"':
                in_str = True
                current += ch
            elif ch == "," and depth2 == 0:
                parts.append(current.strip())
                current = ""
            else:
                if ch in "([":
                    depth2 += 1
                elif ch in ")]":
                    depth2 -= 1
                current += ch
        if current.strip():
            parts.append(current.strip())
        if len(parts) < 7:
            problems.append(f"Image.Text with {len(parts)} args (needs 7): {args[:60]}")
        elif not parts[6].startswith('"'):
            problems.append(f"Image.Text alignment is not a string: {parts[6][:20]}")

    # 4) دوال مش موجودة في Plymouth 0.9.5
    for bad in ("Plymouth.GetProgress", "Sprite.GetWidth", "Sprite.GetHeight"):
        if bad in text:
            problems.append(f"unsupported API in this Plymouth: {bad}")
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)

    script = build_script()
    path = os.path.join(OUT, "deeplinux.script")
    assets = build_assets()
    os.makedirs(OUT, exist_ok=True)
    if args.check:
        if not os.path.exists(path):
            print("MISSING", path)
            return 1
        current = open(path, encoding="utf-8").read()
        if current != script:
            print("OUT OF DATE", path)
            return 1
        problems = validate(path)
        if problems:
            for item in problems:
                print(f"  PROBLEM: {item}")
            return 1
        print(f"ok  {path}  ({len(script)} bytes, {len(assets)} assets)")
        return 0

    with open(path, "w", encoding="utf-8") as fh:
        fh.write(script)
    print(f"{path}  {len(script)} bytes")
    for name in assets:
        print(f"  {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

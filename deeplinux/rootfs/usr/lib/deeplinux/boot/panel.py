#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DEEPLINUX OS 1.0 — لوحة معلومات الإقلاع: قراءة حقيقية من الجهاز + صورة للـPlymouth.

اللوحة اللي على يمين شاشة الإقلاع مش أرقام مكتوبة بالإيد: البايلد بيشغّل
السكربت ده قبل ما شاشة الإقلاع تظهر، بيقرا المعالج والرام والكارت والنواة
وحالة الأمان من /proc و/sys، ويرسم صورة PNG بالبيانات دي. Plymouth بيحطها
مكانها. لو حاجة مش معروفة، بتتكتب unknown — مفيش رقم مخترع.

    panel.py --png /run/deeplinux/boot-panel.png --json /run/deeplinux/boot-panel.json
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys

VERSION = "1.0"
SECURE_BOOT_VAR = "SecureBoot-8be4df61-93ca-11d2-aa0d-00e098032b8c"

VENDORS = {
    "8086": "Intel", "1002": "AMD Radeon", "10de": "NVIDIA", "1af4": "virtio",
    "15ad": "VMware SVGA", "1234": "QEMU VGA", "1b36": "QEMU",
}

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
]

DIM = (104, 100, 122)
INK = (222, 219, 234)
PURPLE = (143, 116, 255)
GREEN = (56, 243, 154)
AMBER = (243, 196, 96)
RULE = (40, 36, 58)


# ------------------------------------------------------------------ probe ----

def _read(path, default=""):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read().strip()
    except OSError:
        return default


def _read_bytes(path, default=b""):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return default


def cpu(root="/"):
    """"(model, threads)" — من /proc/cpuinfo الحقيقي."""
    text = _read(os.path.join(root, "proc/cpuinfo"))
    model = ""
    threads = 0
    for line in text.splitlines():
        if line.startswith("processor"):
            threads += 1
        elif line.startswith("model name") and not model:
            model = line.split(":", 1)[1].strip()
    if not model:
        model = _read(os.path.join(root, "proc/device-tree/model")) or "unknown CPU"
    model = re.sub(r"\s+", " ", model)
    for junk in ("(R)", "(TM)", "(tm)", "CPU ", "Processor "):
        model = model.replace(junk, "")
    model = model.strip(" -@")
    if len(model) > 34:
        model = model[:33].rstrip() + "…"
    return model, threads


def memory_gib(root="/"):
    for line in _read(os.path.join(root, "proc/meminfo")).splitlines():
        if line.startswith("MemTotal:"):
            try:
                return round(int(line.split()[1]) / 1024.0 / 1024.0, 1)
            except (IndexError, ValueError):
                return 0.0
    return 0.0


def gpu(root="/"):
    """"(name, driver)" — من /sys/class/drm، ومن lspci لو موجود."""
    for card in sorted(glob.glob(os.path.join(root, "sys/class/drm/card[0-9]*/device"))):
        cls = _read(os.path.join(card, "class")).lower()
        if not cls.startswith("0x03"):
            continue
        vendor = _read(os.path.join(card, "vendor")).lower().replace("0x", "")
        driver = ""
        link = os.path.join(card, "driver")
        if os.path.islink(link):
            driver = os.path.basename(os.path.realpath(link))
        name = ""
        try:
            out = subprocess.run(["lspci", "-mm", "-s", os.path.basename(
                os.path.dirname(card))], capture_output=True, text=True, timeout=3)
            m = re.search(r'"([^"]+)"', out.stdout or "")
            if m:
                name = m.group(1)
        except (OSError, subprocess.SubprocessError):
            pass
        if not name:
            name = VENDORS.get(vendor, f"vendor {vendor or '????'}")
        if driver:
            name = f"{name}  {driver}"
        return name, driver
    return "not detected", ""


def kernel(root="/"):
    try:
        return os.uname().release, os.uname().machine
    except AttributeError:          # غير لينكس
        return "unknown", "unknown"


def version(root="/"):
    """إصدار DEEPLINUX — إصدار واحد بس في النظام كله.

    مابنقراش VERSION_ID من /etc/os-release: ده ممكن يطلع رقم التوزيعة اللي
    الصورة اتبنت عليها، والرقم ده مش بتاعنا.
    """
    text = _read(os.path.join(root, "etc/deeplinux/version"))
    if text:
        return text.split()[0]
    return VERSION


def secure_boot(root="/"):
    """"ENABLED" / "DISABLED" / "BIOS (no UEFI)"."""
    if not os.path.isdir(os.path.join(root, "sys/firmware/efi")):
        return "BIOS (no UEFI)", "bios"
    data = _read_bytes(os.path.join(root, "sys/firmware/efi/efivars", SECURE_BOOT_VAR))
    if len(data) >= 5:
        return ("ENABLED" if data[4] else "DISABLED"), "uefi"
    return "unknown", "uefi"


def encryption(root="/"):
    """LUKS نشط؟ من أجهزة الـmapper الحقيقية."""
    if glob.glob(os.path.join(root, "dev/mapper/*-crypt")) or \
            glob.glob(os.path.join(root, "dev/mapper/luks-*")):
        return "LUKS2 active", True
    try:
        out = subprocess.run(["lsblk", "-nro", "TYPE"], capture_output=True, text=True, timeout=3)
        if "crypt" in (out.stdout or "").split():
            return "LUKS2 active", True
    except (OSError, subprocess.SubprocessError):
        pass
    return "not detected", False


def firewall(root="/"):
    marker = os.path.join(root, "etc/deeplinux/firewall/active")
    if os.path.exists(marker):
        return "ACTIVE  default deny inbound", True
    return "NOT ACTIVE", False


def apparmor(root="/"):
    state = _read(os.path.join(root, "sys/module/apparmor/parameters/enabled"))
    return state.upper().startswith("Y")


def probe(root="/"):
    model, threads = cpu(root)
    gpu_name, _ = gpu(root)
    sb, fw_mode = secure_boot(root)
    enc, enc_on = encryption(root)
    release, machine = kernel(root)
    rows = [
        ("SYSTEM", "OS", f"DEEPLINUX OS {version(root)}", "ink"),
        ("SYSTEM", "KERNEL", f"{release}  {machine}", "ink"),
        ("SYSTEM", "BUILD", f"{version(root)}  (stable)", "ink"),
        ("HARDWARE", "CPU", f"{model}  {threads} thread" + ("" if threads == 1 else "s")
         if threads else model, "ink"),
        ("HARDWARE", "MEMORY", f"{memory_gib(root)} GiB total", "ink"),
        ("HARDWARE", "GPU", gpu_name, "ink" if gpu_name != "not detected" else "warn"),
        ("SECURITY", "FIREWALL", firewall(root)[0], "good" if firewall(root)[1] else "warn"),
        ("SECURITY", "SECURE BOOT", sb if fw_mode == "bios" else f"{sb}  signed chain",
         "good" if sb == "ENABLED" else "warn"),
        ("SECURITY", "ENCRYPTION", enc, "good" if enc_on else "warn"),
        ("SECURITY", "APPARMOR", "ENFORCING" if apparmor(root) else "not loaded",
         "good" if apparmor(root) else "warn"),
    ]
    return {"rows": [{"section": s, "label": l, "value": v, "tone": t} for s, l, v, t in rows],
            "meta": {"cpu": model, "threads": threads, "gpu": gpu_name,
                     "kernel": release, "machine": machine, "secure_boot": sb,
                     "firewall": firewall(root)[1], "encryption": enc_on,
                     "apparmor": apparmor(root), "version": version(root)}}


# ----------------------------------------------------------------- render ----

def _font(size, bold=False):
    from PIL import ImageFont
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            return ImageFont.truetype(path, max(8, int(size)))
    return ImageFont.load_default()


def _letterspaced(draw, xy, text, fnt, fill, spacing):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += draw.textlength(ch, font=fnt) + spacing
    return x


def _width(draw, text, fnt, spacing):
    return sum(draw.textlength(ch, font=fnt) + spacing for ch in text) - spacing


def render(rows, width=1920):
    """يرسم اللوحة على مقاسها بس (مش الشاشة كلها) ويرجّع صورة RGBA."""
    from PIL import Image, ImageDraw

    scale = width / 1920.0
    x0 = int(20 * scale)
    x1 = int(750 * scale)
    top = int(6 * scale)
    f_section = _font(12 * scale, bold=True)
    f_label = _font(12 * scale)
    f_value = _font(14 * scale, bold=True)
    row_h = int(27 * scale)
    head_h = int(34 * scale)

    height = int(top * 2 + 4 * (head_h + 3 * row_h) + 3 * 10 * scale + 20 * scale)
    image = Image.new("RGBA", (int(x1 + 20 * scale), height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    y = top
    current = None
    for row in rows:
        if row["section"] != current:
            if current is not None:
                y += int(10 * scale)
            current = row["section"]
            _letterspaced(draw, (x0, y), current, f_section, PURPLE, int(4 * scale))
            lw = _width(draw, current, f_section, int(4 * scale))
            draw.line([(x0 + lw + int(12 * scale), y + int(9 * scale)), (x1, y + int(9 * scale))],
                      fill=RULE, width=max(1, int(scale)))
            y += head_h
        draw.text((x0, y), row["label"], font=f_label, fill=DIM)
        value = row["value"]
        colour = {"ink": INK, "good": GREEN, "warn": AMBER}.get(row["tone"], INK)
        draw.text((x1 - draw.textlength(value, font=f_value), y - int(1 * scale)),
                  value, font=f_value, fill=colour)
        y += row_h

    return image.crop((0, 0, image.size[0], min(height, y + int(14 * scale))))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--png", default="/run/deeplinux/boot-panel.png")
    ap.add_argument("--json", dest="json_path", default="/run/deeplinux/boot-panel.json")
    ap.add_argument("--width", type=int, default=0)
    ap.add_argument("--root", default="/")
    args = ap.parse_args(argv)

    width = args.width
    if not width:
        try:
            vw = _read("/sys/class/graphics/fb0/virtual_size").split(",")[0]
            width = int(vw)
        except (OSError, ValueError):
            width = 1920
    if width < 800:
        width = 1920

    data = probe(args.root)
    try:
        os.makedirs(os.path.dirname(args.json_path), exist_ok=True)
        with open(args.json_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
    except OSError as exc:
        print(f"panel: json not written: {exc}", file=sys.stderr)

    try:
        image = render(data["rows"], width)
        os.makedirs(os.path.dirname(args.png), exist_ok=True)
        image.save(args.png)
        print(f"panel: {args.png} {image.size[0]}x{image.size[1]}")
    except Exception as exc:                      # مايفشّلش الإقلاع أبداً
        print(f"panel: png not written: {exc}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

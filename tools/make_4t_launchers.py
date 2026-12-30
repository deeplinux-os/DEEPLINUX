#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DEEPLINUX OS 1.0 — بيولّد لانشرات 4T على سطح المكتب ومدخلات القائمة.

اثنا عشر أداة، لكل واحدة:
  * ملف .desktop في /usr/share/applications (مدخل القائمة، ملك النظام)
  * ملف .desktop في /etc/skel/Desktop (بيتوزّع لكل مستخدم جديد)
  * أيقوناتها بكل المقاسات في /usr/share/icons/hicolor

الأيقونات جاية من branding/icons/4t (خلفية شفافة، مقاسات 24 لحد 512).
المولّد ده بيكتب في deeplinux/rootfs (المصدر)، وtools/prepare.py بينقلها للصورة
ومش محتاجة أي خطوة بعد التثبيت.

    python3 tools/make_4t_launchers.py
    python3 tools/make_4t_launchers.py --check
"""
import argparse
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICONS = os.path.join(ROOT, "branding", "icons", "4t")
INCLUDE = os.path.join(ROOT, "deeplinux", "rootfs")
APPS = os.path.join(INCLUDE, "usr", "share", "applications")
SKEL = os.path.join(INCLUDE, "etc", "skel", "Desktop")
HICOLOR = os.path.join(INCLUDE, "usr", "share", "icons", "hicolor")
SIZES = (24, 32, 48, 64, 128, 256, 512)

# الاسم، الأمر، الاسم الإنجليزي، الاسم العربي، الوصف الإنجليزي، الوصف العربي، التصنيفات
TOOLS = [
    ("4t-tools", "/usr/local/bin/4t-tools", "4T-TOOLS", "4T-TOOLS — مجموعة الأدوات",
     "The whole 4T toolkit in one place", "مجموعة أدوات 4T كلها في مكان واحد",
     "Security;System;"),
    ("4t-link", "/usr/local/bin/4t-link", "4T-LINK", "4T-LINK — تقييم هدف",
     "One-target assessment: recon to bilingual report",
     "تقييم هدف واحد: من الاستطلاع للتقرير بلغتين", "Security;Network;"),
    ("4t-engage", "/usr/local/bin/4t-engage", "4T-ENGAGE", "4T-ENGAGE — مساحة العمل",
     "Engagement workspace, scope and evidence", "مساحة التقييم والنطاق والدليل",
     "Security;Utility;"),
    ("4t-report", "/usr/local/bin/4t-report", "4T-REPORT", "4T-REPORT — التقارير",
     "Bilingual assessment reports", "تقارير التقييم بالعربي والإنجليزي",
     "Security;Office;"),
    ("4t-lab", "/usr/local/bin/4t-lab", "4T-LAB", "4T-LAB — المختبر المعزول",
     "Isolated lab for malware and practice", "مختبر معزول للبرمجيات الخبيثة والتدريب",
     "Security;System;"),
    ("4t-guide", "/usr/local/bin/4t-guide", "4T-GUIDE", "4T-GUIDE — الدليل",
     "Offline Arabic guide to every tool", "دليل عربي بدون إنترنت لكل أداة",
     "Documentation;Security;"),
    ("4t-archive", "/usr/local/bin/4t-archive", "4T-ARCHIVE", "4T-ARCHIVE — الأرشيف",
     "Archive and extract evidence safely", "أرشفة واستخراج الأدلة بأمان",
     "Utility;Archiving;"),
    ("4t-bulletin", "/usr/local/bin/4t-bulletin", "4T-BULLETIN", "4T-BULLETIN — النشرة",
     "Weekly Arabic security bulletin", "النشرة الأمنية الأسبوعية بالعربي",
     "Security;Network;"),
    ("4t-keys", "/usr/local/bin/4t-keys", "4T-KEYS", "4T-KEYS — الاختصارات",
     "Keyboard shortcuts and settings", "الاختصارات والإعدادات",
     "Settings;Utility;"),
    ("4t-bench", "/usr/local/bin/4t-bench", "4T-BENCH", "4T-BENCH — القياس",
     "Performance measurement", "قياس أداء النظام", "System;Utility;"),
    ("4t-usb", "/usr/local/bin/4t-usb", "4T-USB", "4T-USB — الفلاشة",
     "Write the image to a USB stick safely", "كتابة الصورة على فلاشة بأمان",
     "System;Utility;"),
    ("4t-firewall", "/usr/local/bin/4t-firewall", "4T-FIREWALL", "4T-FIREWALL — الجدار الناري",
     "Firewall rules and status", "قواعد الجدار الناري وحالته", "Security;Network;"),
]


def desktop_entry(key, command, name_en, name_ar, comment_en, comment_ar, categories):
    return f"""[Desktop Entry]
Type=Application
Version=1.0
Name={name_en}
Name[ar]={name_ar}
Comment={comment_en}
Comment[ar]={comment_ar}
Exec={command}
Icon=/usr/share/icons/hicolor/256x256/apps/{key}.png
Terminal=false
Categories={categories}
StartupNotify=true
StartupWMClass={key}
X-DEEPLINUX-System=true
X-DEEPLINUX-Locked=true
X-GNOME-Autostart-enabled=false
"""


def build():
    written = []
    for size in SIZES:
        os.makedirs(os.path.join(HICOLOR, f"{size}x{size}", "apps"), exist_ok=True)
    os.makedirs(APPS, exist_ok=True)
    os.makedirs(SKEL, exist_ok=True)
    for key, command, *_rest in TOOLS:
        entry = desktop_entry(key, command, *_rest)
        for folder in (APPS, SKEL):
            path = os.path.join(folder, f"{key}.desktop")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(entry)
            os.chmod(path, 0o644)
            written.append(path)
        for size in SIZES:
            source = os.path.join(ICONS, f"{key}-{size}.png")
            if not os.path.exists(source):
                raise SystemExit(f"missing icon {source} — run the icon step first")
            target = os.path.join(HICOLOR, f"{size}x{size}", "apps", f"{key}.png")
            shutil.copyfile(source, target)
            written.append(target)
    return written


def check():
    problems = []
    for key, command, *_rest in TOOLS:
        for folder in (APPS, SKEL):
            path = os.path.join(folder, f"{key}.desktop")
            if not os.path.exists(path):
                problems.append(f"missing {path}")
                continue
            text = open(path, encoding="utf-8").read()
            for needle in (f"Exec={command}", f"Icon=/usr/share/icons/hicolor/256x256/apps/{key}.png",
                           "X-DEEPLINUX-Locked=true", "Name[ar]="):
                if needle not in text:
                    problems.append(f"{path}: missing {needle}")
        for size in SIZES:
            if not os.path.exists(os.path.join(HICOLOR, f"{size}x{size}", "apps", f"{key}.png")):
                problems.append(f"missing icon {key} at {size}")
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(prog="make_4t_launchers")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    if args.check:
        problems = check()
        for problem in problems:
            print(f"  ! {problem}")
        print(f"{len(TOOLS)} launchers, {len(SIZES)} icon sizes each, "
              f"{'OK' if not problems else str(len(problems)) + ' problems'}")
        return 1 if problems else 0
    written = build()
    print(f"wrote {len(written)} files for {len(TOOLS)} tools")
    return 0


if __name__ == "__main__":
    sys.exit(main())

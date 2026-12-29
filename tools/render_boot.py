#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DEEPLINUX OS 1.0 — رندر ثابت لشاشة الإقلاع (تصميم، مش لقطة).

الفريم النهائي من نفس الخط الزمني اللي بيشغّل الحركة والصوت (boot_design.py).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import boot_design  # noqa: E402

CAPTION = "PREVIEW - render of the boot design, not a captured boot"


def main():
    os.makedirs(boot_design.OUT_DIR, exist_ok=True)
    for w, h, name in ((1920, 1080, "boot-1920x1080.png"),
                       (1366, 768, "boot-1366x768.png")):
        image = boot_design.render_frame(boot_design.DURATION, w, h, caption=CAPTION)
        path = os.path.join(boot_design.OUT_DIR, name)
        image.save(path)
        print(f"{name:24s} {os.path.getsize(path)/1024:8.1f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

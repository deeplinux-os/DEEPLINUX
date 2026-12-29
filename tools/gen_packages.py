#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بيولّد قائمة حزم كالي من كتالوج درع — عشان الكتالوج والـISO ما يختلفوش أبداً.

    python3 tools/gen_packages.py            # يكتب الملف
    python3 tools/gen_packages.py --check    # يتأكد إن الملف مطابق للكتالوج
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_CATALOG = os.path.join(ROOT, "deeplinux", "der3", "catalog", "der3-catalog.json")
DEFAULT_OUT = os.path.join(ROOT, "kali-config", "variant-deeplinux",
                           "package-lists", "deeplinux-tools.list.chroot")

# أسماء الحزم في كالي مش دايماً زي اسم الأمر:
# netcat في الكتالوج = الحزمة netcat-traditional في كالي.
# كل تعديل هنا لازم يكون متأكد من فهرس كالي (tests بيتأكد من الاسم في اللقطة).
PKG_OVERRIDES = {
    "netcat": "netcat-traditional",
}


def packages_for(catalog_path=DEFAULT_CATALOG):
    with open(catalog_path, encoding="utf-8") as f:
        cat = json.load(f)
    pkgs = set()
    for t in cat["tools"]:
        pkgs.add(PKG_OVERRIDES.get(t["pkg"], t["pkg"]))
    return sorted(pkgs), len(cat["tools"])


def render(catalog_path=DEFAULT_CATALOG):
    pkgs, n_tools = packages_for(catalog_path)
    head = (
        "## DEEPLINUX — حزم أدوات درع\n"
        "##\n"
        f"## ملف متولّد آلياً من كتالوج درع ({n_tools} أداة). ممنوع التعديل بالإيد.\n"
        "## لتحديثه:  python3 tools/gen_packages.py\n"
        "##\n"
        "## ملاحظة: kali-linux-default بتجيب معظم الأدوات دي بالفعل؛\n"
        "## السطور دي بتضمن إن كل أداة في الكتالوج موجودة على الـISO حتى لو\n"
        "## ميتاباكدج كالي اتغير في المستقبل.\n\n"
    )
    return head + "\n".join(pkgs) + "\n"


def write_list(catalog_path=DEFAULT_CATALOG, out_path=DEFAULT_OUT):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(render(catalog_path))
    return out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalog", default=DEFAULT_CATALOG)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    want = render(a.catalog)
    if a.check:
        have = open(a.out, encoding="utf-8").read() if os.path.isfile(a.out) else ""
        if have != want:
            print("  ✗ قائمة الحزم مش مطابقة للكتالوج — شغّل tools/gen_packages.py")
            return 1
        print("  ✓ قائمة الحزم مطابقة للكتالوج")
        return 0
    write_list(a.catalog, a.out)
    pkgs, n = packages_for(a.catalog)
    print(f"  كتبت {len(pkgs)} حزمة لـ{n} أداة في {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

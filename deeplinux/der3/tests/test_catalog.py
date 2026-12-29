# -*- coding: utf-8 -*-
"""اختبارات الكتالوج — كل أداة لازم تكون كاملة وصحيحة البنية."""
import json
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAT_PATH = os.path.join(ROOT, "catalog", "der3-catalog.json")

ARABIC = re.compile(r"[\u0600-\u06FF]")
REQUIRED = {"id", "cmd", "pkg", "cat", "lvl", "ar", "desc", "example", "tags"}


class CatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(CAT_PATH, encoding="utf-8") as f:
            cls.cat = json.load(f)

    def test_top_level(self):
        for k in ("schema", "version", "name_ar", "base", "tagline", "categories", "tools"):
            self.assertIn(k, self.cat)
        self.assertEqual(self.cat["name_ar"], "درع")
        self.assertTrue(self.cat["base"].startswith("deeplinux"))

    def test_categories_complete(self):
        ids = [c["id"] for c in self.cat["categories"]]
        self.assertEqual(len(ids), len(set(ids)), "فيه قسم مكرر")
        self.assertGreaterEqual(len(ids), 6)
        for c in self.cat["categories"]:
            for k in ("id", "ar", "en", "blurb"):
                self.assertTrue(c.get(k), f"قسم {c['id']} ناقصه {k}")
            self.assertRegex(c["ar"], ARABIC, "اسم القسم لازم يكون عربي")

    def test_tools_complete(self):
        self.assertGreaterEqual(len(self.cat["tools"]), 40, "الكتالوج لازم يكون مختار فعلاً")
        for t in self.cat["tools"]:
            missing = REQUIRED - set(t)
            self.assertFalse(missing, f"أداة {t.get('id')} ناقصة: {missing}")
            for k in ("id", "cmd", "pkg", "desc", "example"):
                self.assertTrue(t[k].strip(), f"{t['id']}: {k} فاضي")
            self.assertIn(t["lvl"], (1, 2, 3), f"{t['id']}: مستوى غلط")
            self.assertRegex(t["ar"], ARABIC, f"{t['id']}: الاسم العربي مش عربي")
            self.assertRegex(t["desc"], ARABIC, f"{t['id']}: الشرح مش عربي")
            self.assertGreaterEqual(len(t["desc"]), 40, f"{t['id']}: الشرح قصير أوي")
            self.assertIsInstance(t["tags"], list)
            self.assertTrue(t["tags"], f"{t['id']}: مفيش كلمات بحث")
            self.assertIn(t["cat"], [c["id"] for c in self.cat["categories"]],
                          f"{t['id']}: قسم غير موجود")

    def test_ids_and_commands_unique(self):
        ids = [t["id"] for t in self.cat["tools"]]
        self.assertEqual(len(ids), len(set(ids)), "فيه أداة مكررة بالـid")
        cmds = [t["cmd"] for t in self.cat["tools"]]
        self.assertEqual(len(cmds), len(set(cmds)), "فيه أمر مكرر")

    def test_example_looks_like_a_command(self):
        for t in self.cat["tools"]:
            ex = t["example"].strip()
            self.assertFalse(ex.startswith("sudo apt"), f"{t['id']}: المثال أمر تثبيت مش استخدام")
            first = ex.split()[0].lstrip("$").split("/")[-1]
            # المثال لازم يبدأ بأمر الأداة نفسها (أو بـsudo قبلها)
            allowed = {t["cmd"], t["cmd"].split()[0]}
            self.assertIn(first, allowed | {"sudo"}, f"{t['id']}: المثال مش بيبدأ بأمر الأداة")

    def test_every_category_has_enough_tools(self):
        for c in self.cat["categories"]:
            n = len([t for t in self.cat["tools"] if t["cat"] == c["id"]])
            self.assertGreaterEqual(n, 3, f"قسم {c['id']} فيه {n} أدوات بس")


if __name__ == "__main__":
    unittest.main()

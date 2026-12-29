# -*- coding: utf-8 -*-
"""اختبارات سطر الأوامر: تشغيل حقيقي لـ der3 والتأكد من خرجه وسلوكه."""
import json
import os
import re
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DER3 = os.path.join(ROOT, "bin", "der3")
ENV = dict(os.environ, NO_COLOR="1", PYTHONIOENCODING="utf-8")


def run(*args, timeout=30):
    p = subprocess.run([sys.executable, DER3, *args], capture_output=True,
                       text=True, encoding="utf-8", env=ENV, timeout=timeout)
    return p.returncode, p.stdout, p.stderr


class CliTest(unittest.TestCase):
    def test_version(self):
        code, out, _ = run("--version")
        self.assertEqual(code, 0)
        self.assertIn("0.1", out)

    def test_dashboard_lists_categories(self):
        code, out, err = run()
        self.assertEqual(code, 0, err)
        self.assertIn("درع", out)
        self.assertIn("جمع المعلومات", out)
        self.assertIn("التحليل الجنائي", out)

    def test_cats(self):
        code, out, _ = run("cats")
        self.assertEqual(code, 0)
        self.assertIn("فحص الويب", out)

    def test_ls_category(self):
        code, out, _ = run("ls", "web")
        self.assertEqual(code, 0)
        for tool in ("sqlmap", "nikto", "nuclei"):
            self.assertIn(tool, out)

    def test_ls_unknown_category_fails(self):
        code, _, err = run("ls", "nope")
        self.assertEqual(code, 2)
        self.assertIn("قسم غير معروف", err)

    def test_show_tool(self):
        code, out, _ = run("show", "sqlmap")
        self.assertEqual(code, 0)
        self.assertIn("حقن SQL", out)
        self.assertIn("sqlmap -u", out)
        self.assertIn("der3 run sqlmap", out)

    def test_show_by_command_name(self):
        code, out, _ = run("show", "msfconsole")
        self.assertEqual(code, 0)
        self.assertIn("metasploit-framework", out)

    def test_show_unknown(self):
        code, _, err = run("show", "not-a-tool")
        self.assertEqual(code, 2)
        self.assertIn("مفيش أداة", err)

    def test_find_arabic(self):
        code, out, _ = run("find", "واي فاي")
        self.assertEqual(code, 0)
        self.assertIn("aircrack-ng", out)

    def test_find_english(self):
        code, out, _ = run("find", "sqli")
        self.assertEqual(code, 0)
        self.assertIn("sqlmap", out)

    def test_find_normalizes_hamza(self):
        # "إختراق" و"اختراق" لازم يرجعوا نفس النتيجة بالظبط
        _, a, _ = run("find", "اختراق")
        _, b, _ = run("find", "إختراق")
        n = lambda out: int(re.search(r"البحث عن «[^»]*»: (\d+)", out).group(1))
        self.assertGreater(n(a), 0, "البحث العربي مش لاقي حاجة")
        self.assertEqual(n(a), n(b))

    def test_doctor_runs(self):
        code, out, _ = run("doctor")
        self.assertEqual(code, 0)
        self.assertIn("مش مثبت", out)

    def test_install_is_preview_only_by_default(self):
        code, out, _ = run("install", "web")
        self.assertEqual(code, 0)
        self.assertIn("sudo apt install -y", out)
        self.assertIn("معاينة بس", out)
        self.assertNotIn("جاري التثبيت", out)

    def test_install_dedupes_packages(self):
        # metasploit-framework و msfvenom نفس الحزمة: لازم تظهر مرة واحدة
        code, out, _ = run("install", "metasploit-framework", "msfvenom", "sqlmap")
        self.assertEqual(code, 0)
        self.assertEqual(out.count("· metasploit-framework"), 1)

    def test_run_refuses_tool_outside_catalog(self):
        code, _, err = run("run", "rm")
        self.assertEqual(code, 2)
        self.assertIn("مش بيعرف", err)

    def test_run_missing_tool_gives_install_hint(self):
        code, _, err = run("run", "nmap", "--help")
        if code == 0:
            self.skipTest("nmap مثبت على الجهاز")
        self.assertEqual(code, 4)
        self.assertIn("apt install -y nmap", err)

    def test_catalog_override(self):
        p = subprocess.run([sys.executable, DER3, "--catalog", "/nope.json", "cats"],
                           capture_output=True, text=True, encoding="utf-8", env=ENV)
        self.assertEqual(p.returncode, 3)
        self.assertIn("كتالوج", p.stderr)


if __name__ == "__main__":
    unittest.main()

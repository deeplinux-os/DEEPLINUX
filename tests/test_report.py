#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات التقرير العربي: الخط بيغطي أشكال الحروف، والـPDF بيطلع فعلاً."""
import importlib.machinery
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "deeplinux", "rootfs", "usr", "local", "bin")


def load(name, filename):
    loader = importlib.machinery.SourceFileLoader(name, os.path.join(BIN, filename))
    spec = importlib.util.spec_from_loader(name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


report = load("dl_report", "dl-report")
engage = load("dl_engage", "dl-engage")


class FontTest(unittest.TestCase):
    def test_a_font_with_full_presentation_forms_is_picked(self):
        chosen = report.pick_arabic_font(report.ARABIC_CANDIDATES)
        coverage = report.arabic_form_coverage(chosen)
        # 141 شكل هو كل نطاق FE70–FEFF؛ أقل من كده معناه حروف هتطلع متباعدة
        self.assertGreaterEqual(coverage, 100,
                                f"{chosen} covers only {coverage} Arabic forms")

    def test_cairo_alone_is_not_enough(self):
        cairo = os.path.join(ROOT, "deeplinux", "branding", "fonts", "Cairo.ttf")
        if not os.path.exists(cairo):
            self.skipTest("Cairo.ttf not in this checkout")
        self.assertLess(report.arabic_form_coverage(cairo), 141,
                        "لو Cairo بقى كامل التغطية، الاختبار ده مش محتاج")

    def test_shaping_returns_arabic_presentation_forms(self):
        shaped = report.shape("تقرير تقييم أمني", "ar")
        self.assertTrue(any("\uFE70" <= ch <= "\uFEFF" for ch in shaped),
                        "النص ماتشكّلش: مفيش أشكال عربية موصولة")


class BilingualShapingTest(unittest.TestCase):
    def test_english_report_shapes_arabic_runs(self):
        shaped = report.shape("Update OpenSSH إصدار قديم", "en")
        self.assertIn("DLArabic", shaped, "المقطع العربي ماخدش خط عربي")
        self.assertIn("Update OpenSSH", shaped, "النص الإنجليزي اتغيّر")
        self.assertTrue(any("\uFE70" <= ch <= "\uFEFF" for ch in shaped),
                        "المقطع العربي ماتشكّلش فالتقرير الإنجليزي")

    def test_english_text_without_arabic_is_untouched(self):
        self.assertEqual(report.shape("Plain finding", "en"), "Plain finding")

    def test_severity_becomes_a_provisional_cvss_score(self):
        score, provisional = report.cvss_of({"severity": "high"})
        self.assertTrue(provisional)
        self.assertGreaterEqual(score, 7.0)
        self.assertLess(score, 9.0)

    def test_a_recorded_cvss_score_wins(self):
        score, provisional = report.cvss_of({"severity": "high", "cvss": 5.3})
        self.assertFalse(provisional)
        self.assertEqual(score, 5.3)


class PdfTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.saved = (engage.BASE, report.ENGAGE_HOME)
        engage.BASE = self.tmp
        report.ENGAGE_HOME = self.tmp
        self.eng = engage.Engagement.create("acme", "شركة أكمي", "web", ["10.10.0.0/24"])
        self.eng.add_target("10.10.0.5", "السيرفر الرئيسي")
        self.eng.capture(["echo", "10.10.0.5"], "ok\n", "", 0, 0.1, "10.10.0.5")
        os.makedirs(os.path.join(self.eng.path, "findings"), exist_ok=True)
        with open(os.path.join(self.eng.path, "findings", "001.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"title": "ثغرة تجريبية", "severity": "high",
                       "description": "وصف",
                       "repro": ["nmap -sV 10.10.0.5", "افتح المنفذ 22"],
                       "impact": "دخول غير مصرح",
                       "recommendation": "تحديث"}, f, ensure_ascii=False)

    def tearDown(self):
        engage.BASE, report.ENGAGE_HOME = self.saved
        shutil.rmtree(self.tmp)

    def test_builds_an_arabic_pdf(self):
        out = os.path.join(self.tmp, "report-ar.pdf")
        path = report.build("acme", "ar", out)
        self.assertTrue(os.path.exists(path))
        self.assertGreater(os.path.getsize(path), 8000)
        with open(path, "rb") as f:
            head = f.read(5)
        self.assertEqual(head, b"%PDF-")

    def test_builds_an_english_pdf(self):
        out = os.path.join(self.tmp, "report-en.pdf")
        path = report.build("acme", "en", out)
        self.assertGreater(os.path.getsize(path), 8000)

    @staticmethod
    def _flat(text):
        """pdftotext بيرجّع أشكال الحروف الموصولة وبترتيب بصري، فبنفكهم قبل المقارنة."""
        import unicodedata
        clean = "".join(ch for ch in text if unicodedata.category(ch) != "Cf")
        return unicodedata.normalize("NFKC", clean)

    def _has(self, text, phrase):
        flat = self._flat(text)
        return phrase in flat or phrase[::-1] in flat

    def _pages(self, path):
        """عدد الصفحات وكلامها، من غير أي مكتبة خارجية."""
        raw = subprocess.run(["pdftotext", "-layout", path, "-"], check=True,
                             capture_output=True).stdout.decode("utf-8", "replace")
        return raw.split("\f")

    def test_report_has_a_management_summary_and_closing_page(self):
        out = os.path.join(self.tmp, "report-ar2.pdf")
        pages = self._pages(report.build("acme", "ar", out))
        self.assertGreaterEqual(len(pages), 6)
        joined = "\n".join(pages)
        self.assertTrue(self._has(joined, "ملخص للإدارة"), "صفحة الملخص التنفيذي ناقصة")
        self.assertTrue(self._has(joined, "نهاية التقرير"), "صفحة الختام ناقصة")

    def test_table_of_contents_lists_pages(self):
        out = os.path.join(self.tmp, "report-ar3.pdf")
        joined = "\n".join(self._pages(report.build("acme", "ar", out)))
        self.assertTrue(self._has(joined, "المحتوى"), "جدول المحتويات ناقص")
        self.assertTrue(self._has(joined, "الملحق التقني"), "الملحق مش في المحتويات")

    def test_cvss_and_remediation_reach_the_findings_page(self):
        out = os.path.join(self.tmp, "report-ar4.pdf")
        joined = "\n".join(self._pages(report.build("acme", "ar", out)))
        self.assertIn("CVSS", joined)
        self.assertTrue(self._has(joined, "خطوات إعادة الإنتاج"), "خطوات الاستنساخ ناقصة")
        self.assertTrue(self._has(joined, "ليه ده مهم"), "قسم التأثير ناقص")
        self.assertTrue(self._has(joined, "الإصلاح المطلوب"), "المعالجة ناقصة")


if __name__ == "__main__":
    unittest.main()

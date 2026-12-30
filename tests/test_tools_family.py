#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات أدوات العائلة: الأرشيف، المختبر، الدليل، النشرة."""
import os
import subprocess
import sys
import tarfile
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "deeplinux", "rootfs", "usr", "local", "bin")
GUIDE = os.path.join(ROOT, "deeplinux", "rootfs", "usr", "share", "4t", "guide")


def run(tool, *args, env=None):
    environment = dict(os.environ)
    environment.update(env or {})
    return subprocess.run([sys.executable, os.path.join(BIN, tool), *args],
                          capture_output=True, text=True, env=environment)


class ArchiveTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.folder = os.path.join(self.tmp, "evidence")
        os.makedirs(self.folder)
        with open(os.path.join(self.folder, "stdout.txt"), "w") as handle:
            handle.write("output\n")
        with open(os.path.join(self.folder, "meta.json"), "w") as handle:
            handle.write('{"command": ["nmap"]}\n')

    def test_pack_writes_archive_and_manifest(self):
        out = os.path.join(self.tmp, "e.tar.gz")
        result = run("4t-archive", "pack", self.folder, "-o", out)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(os.path.exists(out))
        with tarfile.open(out) as tar:
            self.assertIn("MANIFEST.json", tar.getnames())
            self.assertIn("stdout.txt", tar.getnames())

    def test_extract_refuses_a_path_that_escapes(self):
        evil = os.path.join(self.tmp, "evil.tar.gz")
        with tarfile.open(evil, "w:gz") as tar:
            info = tarfile.TarInfo("../escaped.txt")
            info.size = 1
            import io
            tar.addfile(info, io.BytesIO(b"x"))
        destination = os.path.join(self.tmp, "dest")
        result = run("4t-archive", "extract", evil, destination)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("refused", result.stderr + result.stdout)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "escaped.txt")))

    def test_round_trip(self):
        out = os.path.join(self.tmp, "e.tar.gz")
        run("4t-archive", "pack", self.folder, "-o", out)
        destination = os.path.join(self.tmp, "back")
        result = run("4t-archive", "extract", out, destination)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(os.path.exists(os.path.join(destination, "stdout.txt")))


class LabTest(unittest.TestCase):
    def test_status_reports_an_engine_or_refuses(self):
        result = run("4t-lab", "status")
        self.assertIn("isolation engine", result.stdout)

    def test_refuses_to_run_without_isolation(self):
        tmp = tempfile.mkdtemp()
        sample = os.path.join(tmp, "sample.sh")
        with open(sample, "w") as handle:
            handle.write("#!/bin/sh\necho hi\n")
        result = run("4t-lab", "run", sample, env={"PATH": "/nonexistent"})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("refusing", result.stderr + result.stdout)


class GuideTest(unittest.TestCase):
    def test_lists_installed_pages(self):
        result = run("4t-guide", env={"DL_GUIDE_DIR": GUIDE})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("4T-LINK", result.stdout)
        self.assertIn("4T-ENGAGE", result.stdout)

    def test_every_tool_has_an_arabic_page(self):
        expected = {"tools", "link", "engage", "report", "lab", "guide", "archive",
                    "bulletin", "keys", "bench", "usb", "firewall", "install"}
        present = {os.path.splitext(n)[0] for n in os.listdir(GUIDE) if n.endswith(".md")}
        missing = expected - present
        self.assertFalse(missing, f"صفحات ناقصة في الدليل: {sorted(missing)}")
        for name in sorted(present):
            text = open(os.path.join(GUIDE, name + ".md"), encoding="utf-8").read()
            self.assertTrue(any("\u0600" <= ch <= "\u06FF" for ch in text),
                            f"{name}.md مش فيه عربي")

    def test_shows_one_page(self):
        result = run("4t-guide", "link", env={"DL_GUIDE_DIR": GUIDE})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("4t-link assess", result.stdout)


class BulletinTest(unittest.TestCase):
    def test_without_cache_it_says_so_and_writes_the_file(self):
        tmp = tempfile.mkdtemp()
        result = run("4t-bulletin", env={"DL_BULLETIN_CACHE": os.path.join(tmp, "none.json"),
                                        "HOME": tmp})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("النشرة", result.stdout)
        self.assertTrue(os.path.exists(os.path.join(
            tmp, ".local", "share", "deeplinux", "bulletin.txt")))

    def test_with_a_cache_it_lists_the_newest(self):
        tmp = tempfile.mkdtemp()
        cache = os.path.join(tmp, "bulletin.json")
        with open(cache, "w", encoding="utf-8") as handle:
            handle.write('{"vulnerabilities": [{"cveID": "CVE-2026-0001", '
                         '"vendorProject": "Acme", "product": "Portal", '
                         '"vulnerabilityName": "RCE", "dateAdded": "2026-12-01"}]}')
        result = run("4t-bulletin", env={"DL_BULLETIN_CACHE": cache, "HOME": tmp})
        self.assertIn("CVE-2026-0001", result.stdout)
        self.assertIn("Acme", result.stdout)


if __name__ == "__main__":
    unittest.main()


class BenchTest(unittest.TestCase):
    """4T-BENCH لازم يقول السبب لما القياس يفشل، مش صفر."""

    def test_reports_a_reason_when_the_program_cannot_start(self):
        result = run("4t-bench", "--json", env={"DISPLAY": ""})
        self.assertEqual(result.returncode, 0, result.stderr)
        import json as _json
        data = _json.loads(result.stdout)
        self.assertIn("terminals", data)
        for name, entry in data["terminals"].items():
            if entry:
                self.assertTrue("rss_mb" in entry or "error" in entry,
                                f"{name} has neither a measurement nor a reason")

    def test_shell_start_is_measured(self):
        result = run("4t-bench", "--json", env={"DISPLAY": ""})
        import json as _json
        data = _json.loads(result.stdout)
        bash = data["shells"].get("bash")
        self.assertTrue(bash, "bash start time missing")
        self.assertGreater(bash["median_ms"], 0)

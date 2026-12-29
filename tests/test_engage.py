#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مساحة عمل التقييم: النطاق المحمي، الأهداف، والدليل."""
import importlib.machinery
import importlib.util
import json
import os
import shutil
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "deeplinux", "rootfs", "usr", "local", "bin", "dl-engage")


def load():
    loader = importlib.machinery.SourceFileLoader("dl_engage", PATH)
    spec = importlib.util.spec_from_loader("dl_engage", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


eng = load()


class ScopeTest(unittest.TestCase):
    def test_cidr_membership(self):
        self.assertTrue(eng.in_scope(["10.10.0.0/24"], "10.10.0.5")[0])
        self.assertFalse(eng.in_scope(["10.10.0.0/24"], "10.10.1.5")[0])

    def test_single_host(self):
        self.assertTrue(eng.in_scope(["10.10.0.5"], "10.10.0.5")[0])
        self.assertFalse(eng.in_scope(["10.10.0.5"], "10.10.0.6")[0])

    def test_domain_and_wildcard(self):
        self.assertTrue(eng.in_scope(["*.acme.test"], "app.acme.test")[0])
        self.assertTrue(eng.in_scope(["*.acme.test"], "acme.test")[0])
        self.assertFalse(eng.in_scope(["*.acme.test"], "notacme.test")[0])

    def test_empty_scope_refuses_everything(self):
        ok, reason = eng.in_scope([], "10.10.0.5")
        self.assertFalse(ok)
        self.assertIn("no scope", reason)

    def test_target_is_cleaned_of_scheme_port_and_path(self):
        self.assertTrue(eng.in_scope(["10.10.0.0/24"], "http://10.10.0.5:8080/admin")[0])

    def test_target_detected_from_a_command_line(self):
        self.assertEqual(eng.target_of(["-sV", "-p", "80,443", "10.10.0.5"]), "10.10.0.5")
        self.assertEqual(eng.target_of(["-u", "https://acme.test/login"]),
                         "https://acme.test/login")
        self.assertEqual(eng.target_of(["-o", "out.txt"]), "")


class EngagementTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.saved = eng.BASE
        eng.BASE = self.tmp

    def tearDown(self):
        eng.BASE = self.saved
        shutil.rmtree(self.tmp)

    def test_create_and_reload(self):
        e = eng.Engagement.create("Acme Web!", "Acme", "web", ["10.10.0.0/24"])
        self.assertEqual(e.slug, "acme-web")
        again = eng.Engagement.load("acme-web")
        self.assertEqual(again.data["client"], "Acme")
        self.assertEqual(again.data["scope"], ["10.10.0.0/24"])
        for sub in ("evidence", "reports", "screenshots", "notes"):
            self.assertTrue(os.path.isdir(os.path.join(again.path, sub)))

    def test_duplicate_is_refused(self):
        eng.Engagement.create("acme", "Acme", "web", [])
        with self.assertRaises(FileExistsError):
            eng.Engagement.create("acme", "Acme", "web", [])

    def test_target_outside_scope_is_marked_out(self):
        e = eng.Engagement.create("acme", "Acme", "web", ["10.10.0.0/24"])
        inside = e.add_target("10.10.0.9")
        outside = e.add_target("192.168.1.9")
        self.assertEqual(inside["status"], "new")
        self.assertEqual(outside["status"], "out")
        self.assertIn("not in the engagement scope", outside["scope_reason"])

    def test_status_change(self):
        e = eng.Engagement.create("acme", "Acme", "web", ["10.10.0.0/24"])
        e.add_target("10.10.0.9")
        t = e.set_status("10.10.0.9", "vuln")
        self.assertEqual(t["status"], "vuln")
        with self.assertRaises(ValueError):
            e.set_status("10.10.0.9", "maybe")
        with self.assertRaises(KeyError):
            e.set_status("10.10.0.99", "vuln")

    def test_evidence_capture_writes_command_output_and_hash(self):
        e = eng.Engagement.create("acme", "Acme", "web", ["10.10.0.0/24"])
        folder = e.capture(["nmap", "-sV", "10.10.0.9"], "22/tcp open ssh\n", "", 0, 1.23,
                           "10.10.0.9")
        self.assertTrue(os.path.isdir(folder))
        self.assertIn("22/tcp open ssh", open(os.path.join(folder, "stdout.txt")).read())
        meta = json.load(open(os.path.join(folder, "meta.json")))
        self.assertEqual(meta["target"], "10.10.0.9")
        self.assertEqual(meta["returncode"], 0)
        self.assertEqual(len(meta["sha256"]["stdout"]), 64)
        self.assertEqual(e.data["commands"], 1)

    def test_run_refuses_a_target_outside_scope(self):
        eng.Engagement.create("acme", "Acme", "web", ["10.10.0.0/24"])
        rc = eng.main(["run", "acme", "echo", "192.168.1.5"])
        self.assertEqual(rc, 4)

    def test_run_captures_a_real_command(self):
        e = eng.Engagement.create("acme", "Acme", "web", ["10.10.0.0/24"])
        rc = eng.main(["run", "acme", "echo", "10.10.0.9"])
        self.assertEqual(rc, 0)
        evidence = os.listdir(e.evidence_dir())
        self.assertEqual(len(evidence), 1)
        self.assertIn("10.10.0.9", open(os.path.join(
            e.evidence_dir(), evidence[0], "stdout.txt")).read())

    def test_run_refuses_when_no_target_in_the_command(self):
        eng.Engagement.create("acme", "Acme", "web", ["10.10.0.0/24"])
        rc = eng.main(["run", "acme", "whoami"])
        self.assertEqual(rc, 4)


if __name__ == "__main__":
    unittest.main()

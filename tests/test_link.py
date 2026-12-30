#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات 4T-LINK: البوابة، النطاق، الفحص، التوحيد، والتقرير."""
import importlib.machinery
import importlib.util
import json
import os
import shutil
import socket
import tempfile
import threading
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "deeplinux", "rootfs", "usr", "local", "bin")


def load(name, filename):
    loader = importlib.machinery.SourceFileLoader(name, os.path.join(BIN, filename))
    spec = importlib.util.spec_from_loader(name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


link = load("t4_link", "4t-link")
engage = load("t4_engage2", "4t-engage")


class ParseTest(unittest.TestCase):
    def test_url_with_port(self):
        info = link.parse_target("https://example.com:8443/login")
        self.assertEqual(info["host"], "example.com")
        self.assertEqual(info["port"], 8443)
        self.assertEqual(info["scheme"], "https")
        self.assertTrue(info["is_domain"])

    def test_bare_ip_defaults_to_http_80(self):
        info = link.parse_target("10.10.0.5")
        self.assertEqual((info["host"], info["port"], info["scheme"]), ("10.10.0.5", 80, "http"))
        self.assertFalse(info["is_domain"])


class MergeTest(unittest.TestCase):
    def test_same_host_port_title_is_one_finding(self):
        a = link.finding("h", 443, "x", "low", "Same", "نفسه", "d", "و", ["c"], "i", "أ",
                         "r", "ص")
        b = link.finding("h", 443, "x", "low", "Same", "نفسه", "d", "و", ["c"], "i", "أ",
                         "r", "ص")
        merged = link.merge_findings([], [a, b])
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0]["id"], "001")

    def test_findings_are_numbered_by_severity(self):
        low = link.finding("h", 80, "l", "low", "Low", "منخفض", "d", "و", ["c"], "i", "أ",
                           "r", "ص")
        high = link.finding("h", 80, "h", "high", "High", "عالي", "d", "و", ["c"], "i", "أ",
                            "r", "ص")
        merged = link.merge_findings([], [low, high])
        self.assertEqual([f["title"] for f in merged], ["High", "Low"])
        self.assertEqual([f["id"] for f in merged], ["001", "002"])


class PortScanTest(unittest.TestCase):
    def test_finds_a_listening_socket(self):
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        port = server.getsockname()[1]
        thread = threading.Thread(target=lambda: server.accept(), daemon=True)
        thread.start()
        try:
            found = link.tcp_scan("127.0.0.1", [port], timeout=2.0)
            self.assertEqual(found, [port])
        finally:
            server.close()


class GateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.saved = engage.BASE
        engage.BASE = self.tmp
        self.eng = engage.Engagement.create("lab", "Lab", "internal", ["127.0.0.1/32"])

    def tearDown(self):
        engage.BASE = self.saved
        shutil.rmtree(self.tmp)

    def test_refuses_without_authorisation(self):
        with self.assertRaises(SystemExit) as caught:
            link.gate(self.eng, link.parse_target("127.0.0.1"), "en")
        self.assertIn("authorisation", str(caught.exception))

    def test_refuses_outside_scope_even_with_authorisation(self):
        self.eng.data["authorisation"] = {"signed": True, "by": "tester"}
        with self.assertRaises(SystemExit) as caught:
            link.gate(self.eng, link.parse_target("10.9.9.9"), "en")
        self.assertIn("outside the protected scope", str(caught.exception))

    def test_passes_inside_scope(self):
        self.eng.data["authorisation"] = {"signed": True, "by": "tester"}
        self.assertTrue(link.gate(self.eng, link.parse_target("127.0.0.1"), "en"))


class AssessTest(unittest.TestCase):
    """تقييم حقيقي على سيرفر محلي: لازم يطلع نتائج ودليل وتقرير."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.saved = (engage.BASE, link.engage.BASE)
        engage.BASE = self.tmp
        link.engage.BASE = self.tmp
        self.eng = engage.Engagement.create("lab", "Lab", "internal", ["127.0.0.1/32"])
        self.eng.data["authorisation"] = {"signed": True, "by": "tester"}
        self.eng.save()

    def tearDown(self):
        engage.BASE, link.engage.BASE = self.saved
        shutil.rmtree(self.tmp)

    def _serve(self):
        from http.server import BaseHTTPRequestHandler, HTTPServer

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                body = b"<html><title>lab</title><body>ok</body></html>"
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.send_header("Server", "LabServer/1.0")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        return server

    def test_full_assessment_writes_findings_evidence_and_report(self):
        server = self._serve()
        port = server.server_address[1]
        try:
            code = link.main(["assess", "127.0.0.1", "--engagement", "lab",
                              "--profile", "internal", "--ports", str(port),
                              "--report", "ar", "--lang", "en"])
        finally:
            server.shutdown()
        self.assertEqual(code, 0)
        findings_dir = os.path.join(self.eng.path, "findings")
        names = [n for n in os.listdir(findings_dir) if n.endswith(".json")]
        self.assertTrue(names, "مفيش نتائج اتسجلت")
        with open(os.path.join(findings_dir, names[0]), encoding="utf-8") as handle:
            first = json.load(handle)
        for field in ("title", "title_ar", "repro", "recommendation", "recommendation_ar"):
            self.assertIn(field, first)
        self.assertTrue(os.path.isdir(os.path.join(self.eng.path, "evidence")))
        self.assertTrue(os.listdir(os.path.join(self.eng.path, "evidence")))
        report = os.path.join(self.eng.path, "reports", "lab-ar.pdf")
        self.assertTrue(os.path.exists(report))
        self.assertGreater(os.path.getsize(report), 8000)
        with open(os.path.join(self.eng.path, "assessment.json"), encoding="utf-8") as handle:
            summary = json.load(handle)
        self.assertEqual(summary["target"], "127.0.0.1")
        self.assertIn("ports", summary["stages"])

    def test_confirm_does_not_run_without_the_explicit_flag(self):
        finding_dir = os.path.join(self.eng.path, "findings")
        os.makedirs(finding_dir, exist_ok=True)
        with open(os.path.join(finding_dir, "001.json"), "w", encoding="utf-8") as handle:
            json.dump({"id": "001", "host": "127.0.0.1", "title": "t", "severity": "low",
                       "repro": ["true"], "confirmed": False}, handle)
        code = link.main(["confirm", "lab", "001", "--lang", "en"])
        self.assertEqual(code, 0)
        with open(os.path.join(finding_dir, "001.json"), encoding="utf-8") as handle:
            self.assertFalse(json.load(handle)["confirmed"])


if __name__ == "__main__":
    unittest.main()

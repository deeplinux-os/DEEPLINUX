#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات ربط شاشة الإقلاع بالنظام الحقيقي: الثيم + اللوحة + الصوت."""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import gen_splash  # noqa: E402

BOOT_DIR = os.path.join(ROOT, "deeplinux", "rootfs", "usr", "lib", "deeplinux", "boot")


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, os.path.join(BOOT_DIR, filename))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


panel = load("dl_boot_panel", "panel.py")
audio = load("dl_boot_audio", "boot-audio.py")


class ThemeTest(unittest.TestCase):
    def test_generated_theme_is_up_to_date(self):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "gen_splash.py"), "--check"],
                           capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_theme_has_no_structural_problems(self):
        self.assertEqual(gen_splash.validate(), [])

    def test_every_theme_asset_exists(self):
        for name in ("rule.png", "underline.png", "bar.png", "track.png",
                     "cursor.png", "splash-logo.png"):
            self.assertTrue(os.path.isfile(os.path.join(gen_splash.OUT, name)), name)

    def test_theme_only_uses_apis_this_plymouth_has(self):
        script = open(os.path.join(gen_splash.OUT, "deeplinux.script"), encoding="utf-8").read()
        self.assertIn("Plymouth.SetBootProgressFunction", script)
        self.assertNotIn("Plymouth.GetProgress", script)
        self.assertIn("Plymouth.SetRefreshRate (40)", script)

    def test_no_arabic_inside_string_literals(self):
        """Plymouth مابيشكّلش عربي، فأي نص عربي لازم يبقى في تعليق بس."""
        script = open(os.path.join(gen_splash.OUT, "deeplinux.script"), encoding="utf-8").read()
        for line in script.splitlines():
            code = line.split("#", 1)[0]
            for ch in code:
                self.assertLess(ord(ch), 128, f"non-ASCII in code: {line[:60]}")


class PanelTest(unittest.TestCase):
    def fake_root(self):
        root = tempfile.mkdtemp()
        os.makedirs(os.path.join(root, "proc"))
        os.makedirs(os.path.join(root, "etc/deeplinux"))
        with open(os.path.join(root, "proc/cpuinfo"), "w") as f:
            f.write("processor\t: 0\nmodel name\t: AMD Ryzen 7 5800H with Radeon Graphics\n"
                    "processor\t: 1\nmodel name\t: AMD Ryzen 7 5800H with Radeon Graphics\n")
        with open(os.path.join(root, "proc/meminfo"), "w") as f:
            f.write("MemTotal:       16269232 kB\n")
        with open(os.path.join(root, "etc/deeplinux/version"), "w") as f:
            f.write("1.0\n")
        return root

    def test_reads_the_real_machine_files(self):
        root = self.fake_root()
        data = panel.probe(root)
        values = {row["label"]: row["value"] for row in data["rows"]}
        self.assertIn("5800H", values["CPU"])
        self.assertIn("2 threads", values["CPU"])
        self.assertIn("15.5", values["MEMORY"])
        self.assertEqual(values["OS"], "DEEPLINUX OS 1.0")
        shutil.rmtree(root)

    def test_missing_everything_does_not_crash(self):
        root = tempfile.mkdtemp()
        data = panel.probe(root)
        values = {row["label"]: row["value"] for row in data["rows"]}
        self.assertIn("unknown", values["CPU"])
        self.assertEqual(values["FIREWALL"], "NOT ACTIVE")
        self.assertEqual(values["SECURE BOOT"], "BIOS (no UEFI)")
        shutil.rmtree(root)

    def test_renders_a_panel_image(self):
        root = self.fake_root()
        image = panel.render(panel.probe(root)["rows"], 1920)
        self.assertGreater(image.size[0], 600)
        self.assertGreater(image.size[1], 300)
        self.assertEqual(image.mode, "RGBA")
        shutil.rmtree(root)

    def test_writes_png_and_json(self):
        root = self.fake_root()
        tmp = tempfile.mkdtemp()
        png = os.path.join(tmp, "panel.png")
        js = os.path.join(tmp, "panel.json")
        rc = panel.main(["--png", png, "--json", js, "--width", "1920", "--root", root])
        self.assertEqual(rc, 0)
        self.assertTrue(os.path.getsize(png) > 1000)
        data = json.load(open(js))
        self.assertEqual(data["meta"]["version"], "1.0")
        shutil.rmtree(root)
        shutil.rmtree(tmp)


class BootAudioTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.conf = os.path.join(self.tmp, "boot.conf")
        self.saved = (audio.CONF, audio.WAV, audio.STATE, audio.MUTED_FLAG)
        audio.CONF = self.conf
        audio.WAV = os.path.join(self.tmp, "missing.wav")
        audio.STATE = os.path.join(self.tmp, "state")
        audio.MUTED_FLAG = os.path.join(self.tmp, "muted")
        with open(self.conf, "w") as f:
            f.write("# comment\nsound = on\n")

    def tearDown(self):
        audio.CONF, audio.WAV, audio.STATE, audio.MUTED_FLAG = self.saved
        shutil.rmtree(self.tmp)

    def test_set_off_then_on_roundtrip(self):
        audio.set_conf("off")
        self.assertEqual(audio.conf_get("sound", "on"), "off")
        audio.set_conf("on")
        self.assertEqual(audio.conf_get("sound", "on"), "on")
        # التعليق بيفضل مكانه
        self.assertIn("# comment", open(self.conf).read())

    def test_sound_off_means_silence_without_error(self):
        audio.set_conf("off")
        self.assertEqual(audio.play(background=False), 0)
        self.assertIn("sound off", open(audio.STATE).read())

    def test_muted_flag_skips(self):
        open(audio.MUTED_FLAG, "w").close()
        self.assertEqual(audio.play(background=False), 0)
        self.assertIn("muted", open(audio.STATE).read())

    def test_missing_wav_skips_without_error(self):
        self.assertEqual(audio.play(background=False), 0)
        self.assertIn("missing", open(audio.STATE).read())

    def test_no_sound_card_is_not_an_error(self):
        audio.sound_card_present = lambda: False
        open(audio.WAV, "w").close()
        self.assertEqual(audio.play(background=False), 0)
        self.assertIn("no sound card", open(audio.STATE).read())


class WiringTest(unittest.TestCase):
    def test_units_exist_and_do_not_block_boot(self):
        units = os.path.join(ROOT, "deeplinux", "rootfs", "etc", "systemd", "system")
        for name in ("deeplinux-boot-audio.service", "deeplinux-boot-panel.service"):
            text = open(os.path.join(units, name), encoding="utf-8").read()
            self.assertIn("Type=oneshot", text)
            self.assertIn("ExecStart=-", text)          # الفشل مايفشّلش الإقلاع
        self.assertIn("--background", open(os.path.join(
            units, "deeplinux-boot-audio.service"), encoding="utf-8").read())

    def test_boot_audio_wav_ships_with_the_image(self):
        wav = os.path.join(ROOT, "deeplinux", "branding", "boot", "boot-audio.wav")
        self.assertTrue(os.path.isfile(wav))
        self.assertGreater(os.path.getsize(wav), 100000)
        import wave
        with wave.open(wav) as w:
            self.assertEqual(w.getnchannels(), 1)
            self.assertEqual(w.getframerate(), 48000)
            self.assertAlmostEqual(w.getnframes() / 48000.0, 7.5, places=1)


if __name__ == "__main__":
    unittest.main()

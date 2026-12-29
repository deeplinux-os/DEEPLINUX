#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات الطرفية: الإعدادات اللي بقت في الصورة، والقياس اللي بيشتغل."""
import configparser
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOTFS = os.path.join(ROOT, "deeplinux", "rootfs")


def read(*parts):
    with open(os.path.join(ROOTFS, *parts), encoding="utf-8") as f:
        return f.read()


class KittyTest(unittest.TestCase):
    def setUp(self):
        self.conf = read("etc/xdg/kitty/kitty.conf")

    def test_has_tabs_and_splits(self):
        self.assertIn("enabled_layouts", self.conf)
        self.assertIn("new_tab_with_cwd", self.conf)
        self.assertIn("launch --location=vsplit", self.conf)

    def test_identity_colours(self):
        self.assertIn("background               #0a0810", self.conf)
        self.assertIn("cursor                   #22d3ee", self.conf)

    def test_shell_integration_and_scrollback(self):
        self.assertIn("shell_integration        enabled", self.conf)
        self.assertIn("scrollback_lines         100000", self.conf)

    def test_font_is_mono_with_ligatures(self):
        self.assertIn("JetBrains Mono", self.conf)
        self.assertIn("disable_ligatures        never", self.conf)


class ZshTest(unittest.TestCase):
    def setUp(self):
        self.zsh = read("etc/zsh/zshrc")

    def test_completion_suggestions_highlighting(self):
        for needle in ("compinit", "zsh-autosuggestions", "zsh-syntax-highlighting"):
            self.assertIn(needle, self.zsh)

    def test_history_is_shared_and_large(self):
        self.assertIn("SHARE_HISTORY", self.zsh)
        self.assertIn("HISTSIZE=100000", self.zsh)

    def test_palette_is_bound(self):
        self.assertIn("dl-palette-widget", self.zsh)
        self.assertIn("bindkey '^P'", self.zsh)


class SshTest(unittest.TestCase):
    def test_defaults_are_sane(self):
        conf = read("etc/ssh/ssh_config.d/10-deeplinux.conf")
        for needle in ("ControlMaster auto", "ServerAliveInterval 30",
                       "HashKnownHosts yes", "ForwardX11 no", "PasswordAuthentication no"):
            self.assertIn(needle, conf)


class ShortcutTest(unittest.TestCase):
    def test_ctrl_alt_t_opens_the_terminal(self):
        xml = read("etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-keyboard-shortcuts.xml")
        self.assertIn("&lt;Primary&gt;&lt;Alt&gt;t", xml)
        self.assertIn("kitty", xml)


class BenchTest(unittest.TestCase):
    def test_runs_and_writes_json(self):
        out = subprocess.run([sys.executable, os.path.join(ROOTFS, "usr/local/bin/dl-bench"),
                              "--json"], capture_output=True, text=True, timeout=120)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn('"shells"', out.stdout)
        self.assertIn('"terminals"', out.stdout)

    def test_table_output_is_readable(self):
        out = subprocess.run([sys.executable, os.path.join(ROOTFS, "usr/local/bin/dl-bench")],
                             capture_output=True, text=True, timeout=120)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("DEEPLINUX terminal benchmark", out.stdout)
        self.assertIn("start (median)", out.stdout)


if __name__ == "__main__":
    unittest.main()

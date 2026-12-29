#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات اختصارات ويندوز: الجدول، وأوامر xfconf، والقفل والتشغيل."""
import importlib.machinery
import importlib.util
import os
import shutil
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "deeplinux", "rootfs", "usr", "local", "bin", "dl-keys")


def load():
    loader = importlib.machinery.SourceFileLoader("dl_keys", PATH)
    spec = importlib.util.spec_from_loader("dl_keys", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


keys = load()


class TableTest(unittest.TestCase):
    REQUIRED = {
        "show-desktop": "<Super>d",
        "file-manager": "<Super>e",
        "lock": "<Super>l",
        "run": "<Super>r",
        "search": "<Super>s",
        "close": "<Alt>F4",
        "switch-alt-tab": "<Alt>Tab",
        "snap-left": "<Super>Left",
        "snap-right": "<Super>Right",
        "snap-up": "<Super>Up",
        "snap-down": "<Super>Down",
        "screenshot": "Print",
        "screenshot-region": "<Super><Shift>s",
        "display": "<Super>p",
    }

    def test_every_required_shortcut_is_present(self):
        table = {item["id"]: item["key"] for item in keys.SHORTCUTS}
        for shortcut_id, key in self.REQUIRED.items():
            self.assertEqual(table.get(shortcut_id), key, shortcut_id)

    def test_ids_are_unique(self):
        ids = [item["id"] for item in keys.SHORTCUTS]
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_entry_has_both_languages_and_a_target(self):
        for item in keys.SHORTCUTS:
            self.assertTrue(item["en"] and item["ar"], item["id"])
            if item["channel"] == "wm":
                self.assertTrue(item["property"].startswith("/general/"), item["id"])
            else:
                self.assertTrue(item["command"], item["id"])

    def test_application_shortcuts_are_documented(self):
        text = " ".join(row[0] for row in keys.APP_SHORTCUTS)
        for combo in ("Ctrl+C", "Ctrl+V", "Ctrl+X", "Ctrl+Z", "Ctrl+Y", "Ctrl+A",
                      "Ctrl+S", "Ctrl+P", "Ctrl+F"):
            self.assertIn(combo, text)


class CommandTest(unittest.TestCase):
    def test_window_manager_shortcut_goes_to_xfwm4(self):
        item = keys.entry("snap-left")
        argv = keys.commands_for(item)[0]
        self.assertEqual(argv[:4], ["xfconf-query", "-c", "xfwm4", "-p"])
        self.assertEqual(argv[4], "/general/tile_window_key_left")
        self.assertIn("<Super>Left", argv)

    def test_command_shortcut_goes_to_keyboard_shortcuts(self):
        item = keys.entry("file-manager")
        argv = keys.commands_for(item)[0]
        self.assertEqual(argv[1:3], ["-c", "xfce4-keyboard-shortcuts"])
        self.assertEqual(argv[4], "/commands/custom/<Super>e")
        self.assertIn("thunar", argv)

    def test_disabling_removes_the_binding(self):
        item = keys.entry("lock")
        argv = keys.commands_for(item, enabled=False)[0]
        self.assertIn("-r", argv)

    def test_changing_a_key_clears_the_old_one_first(self):
        item = keys.entry("lock")
        cmds = keys.commands_for(item, key="<Super>F12")
        self.assertEqual(len(cmds), 2)
        first = " ".join(cmds[0])
        second = " ".join(cmds[1])
        self.assertIn("/commands/custom/<Super>l", first)
        self.assertIn("-r", cmds[0])
        self.assertIn("/commands/custom/<Super>F12", second)


class StateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.saved = keys.STATE
        keys.STATE = os.path.join(self.tmp, "shortcuts.json")

    def tearDown(self):
        keys.STATE = self.saved
        shutil.rmtree(self.tmp)

    def test_default_is_on(self):
        self.assertTrue(keys.is_on(keys.entry("lock"), {}))

    def test_state_roundtrip(self):
        keys.save_state({"lock": {"enabled": False}})
        self.assertFalse(keys.is_on(keys.entry("lock"), keys.load_state()))

    def test_unknown_shortcut_raises(self):
        with self.assertRaises(KeyError):
            keys.entry("no-such-thing")


if __name__ == "__main__":
    unittest.main()

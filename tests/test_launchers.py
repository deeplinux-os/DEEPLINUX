#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات لانشرات 4T: التوليد، الحارس، والقفل."""
import importlib.machinery
import importlib.util
import os
import shutil
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SBIN = os.path.join(ROOT, "deeplinux", "rootfs", "usr", "local", "sbin")
CHROOT = os.path.join(ROOT, "deeplinux", "rootfs")
TOOLS = ("4t-tools", "4t-link", "4t-engage", "4t-report", "4t-lab", "4t-guide",
         "4t-archive", "4t-bulletin", "4t-keys", "4t-bench", "4t-usb", "4t-firewall")


def load_guard():
    loader = importlib.machinery.SourceFileLoader(
        "t4_guard", os.path.join(SBIN, "4t-desktop-guard"))
    spec = importlib.util.spec_from_loader("t4_guard", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


guard = load_guard()


class LauncherFilesTest(unittest.TestCase):
    def test_every_tool_has_a_system_entry_and_a_skel_entry(self):
        for key in TOOLS:
            for folder in ("usr/share/applications", "etc/skel/Desktop"):
                path = os.path.join(CHROOT, folder, f"{key}.desktop")
                self.assertTrue(os.path.exists(path), f"missing {path}")

    def test_entries_carry_the_right_icon_and_command(self):
        for key in TOOLS:
            path = os.path.join(CHROOT, "usr/share/applications", f"{key}.desktop")
            text = open(path, encoding="utf-8").read()
            self.assertIn(f"Exec=/usr/local/bin/{key}", text)
            self.assertIn(f"Icon=/usr/share/icons/hicolor/256x256/apps/{key}.png", text)
            self.assertIn("X-DEEPLINUX-Locked=true", text)
            self.assertIn("Name[ar]=", text)

    def test_icons_are_installed_at_every_size(self):
        for key in TOOLS:
            for size in (24, 32, 48, 64, 128, 256, 512):
                path = os.path.join(CHROOT, "usr/share/icons/hicolor",
                                    f"{size}x{size}", "apps", f"{key}.png")
                self.assertTrue(os.path.exists(path), f"missing {path}")

    def test_the_guard_units_exist_and_are_wired(self):
        service = os.path.join(CHROOT, "etc/systemd/system/4t-desktop-guard.service")
        path_unit = os.path.join(CHROOT, "etc/systemd/system/4t-desktop-guard.path")
        self.assertIn("4t-desktop-guard", open(service, encoding="utf-8").read())
        self.assertIn("PathExistsGlob", open(path_unit, encoding="utf-8").read())

    def test_the_hook_stages_but_does_not_freeze_the_skel_launchers(self):
        """ملف مقفول جوه chroot بيكسر lb clean --purge بعد بناء ناجح."""
        hook = os.path.join(ROOT, "kali-config/variant-deeplinux/hooks/live/"
                                  "zz-deeplinux.chroot")
        text = open(hook, encoding="utf-8").read()
        self.assertNotIn("chattr +i", text, "chattr +i جوه الـchroot بيكسر التنظيف")
        self.assertIn("/etc/skel/Desktop/4t-*.desktop", text)
        self.assertIn("4t-desktop-guard.service", text)

    def test_the_guard_locks_the_skel_copies(self):
        self.assertTrue(hasattr(guard, "lock_skel"))
        source = open(os.path.join(SBIN, "4t-desktop-guard"), encoding="utf-8").read()
        self.assertIn("def lock_skel", source)
        self.assertIn("lock_skel(not args.no_immutable", source)


class GuardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.saved = guard.SOURCE
        # مصدر النظام في الاختبار: لانشرات الشجرة نفسها
        guard.SOURCE = os.path.join(CHROOT, "usr/share/applications")
        self.home = os.path.join(self.tmp, "user")
        os.makedirs(self.home)

    def tearDown(self):
        guard.SOURCE = self.saved
        shutil.rmtree(self.tmp)

    def test_restores_every_missing_launcher(self):
        actions = guard.restore(self.home, dry_run=False, use_immutable=False)
        desktop = os.path.join(self.home, "Desktop")
        for key in TOOLS:
            self.assertTrue(os.path.exists(os.path.join(desktop, f"{key}.desktop")))
        self.assertGreaterEqual(len(actions), len(TOOLS))

    def test_puts_back_a_launcher_that_was_removed(self):
        guard.restore(self.home, dry_run=False, use_immutable=False)
        victim = os.path.join(self.home, "Desktop", "4t-link.desktop")
        os.unlink(victim)
        actions = guard.restore(self.home, dry_run=False, use_immutable=False)
        self.assertTrue(os.path.exists(victim))
        self.assertTrue(any("restore" in action and "4t-link" in action for action in actions))

    def test_repairs_an_emptied_launcher(self):
        guard.restore(self.home, dry_run=False, use_immutable=False)
        victim = os.path.join(self.home, "Desktop", "4t-report.desktop")
        open(victim, "w").close()
        guard.restore(self.home, dry_run=False, use_immutable=False)
        self.assertGreater(os.path.getsize(victim), 100)

    def test_dry_run_changes_nothing(self):
        actions = guard.restore(self.home, dry_run=True, use_immutable=False)
        self.assertTrue(actions)
        self.assertFalse(os.path.exists(os.path.join(self.home, "Desktop")))

    def test_check_reports_what_is_missing(self):
        guard.restore(self.home, dry_run=False, use_immutable=False)
        os.unlink(os.path.join(self.home, "Desktop", "4t-bench.desktop"))
        missing, _unlocked = guard.check(self.home)
        self.assertEqual(missing, ["4t-bench"])


class LockCheckScriptTest(unittest.TestCase):
    def test_script_exists_and_tests_a_real_delete(self):
        path = os.path.join(CHROOT, "usr/local/bin/4t-lock-check")
        self.assertTrue(os.path.exists(path))
        text = open(path, encoding="utf-8").read()
        self.assertIn("rm -f", text)
        self.assertIn("lsattr", text)
        self.assertIn("root can always unlock", text)


if __name__ == "__main__":
    unittest.main()

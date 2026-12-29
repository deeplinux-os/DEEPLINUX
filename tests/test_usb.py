#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات صانع فلاشة USB: الأمان أولاً (مايلمسش قرص داخلي أبداً)."""
import importlib.machinery
import importlib.util
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "deeplinux", "rootfs", "usr", "local", "bin", "deeplinux-usb")


def load():
    loader = importlib.machinery.SourceFileLoader("dl_usb", PATH)
    spec = importlib.util.spec_from_loader("dl_usb", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


usb = load()


class SizeTest(unittest.TestCase):
    def test_sizes(self):
        self.assertEqual(usb.parse_size("8G"), 8192)
        self.assertEqual(usb.parse_size("8192"), 8192)
        self.assertEqual(usb.parse_size("512M"), 512)
        self.assertEqual(usb.parse_size("1.5G"), 1536)
        self.assertEqual(usb.parse_size("1T"), 1048576)

    def test_bad_sizes(self):
        for bad in ("", "abc", "-4G", "0"):
            with self.assertRaises(ValueError):
                usb.parse_size(bad)


class DeviceNameTest(unittest.TestCase):
    def test_base_and_partitions(self):
        self.assertEqual(usb.base_of("/dev/sdb3"), "sdb")
        self.assertEqual(usb.base_of("/dev/sdb"), "sdb")
        self.assertEqual(usb.base_of("/dev/nvme0n1p2"), "nvme0n1")
        self.assertEqual(usb.partition_device("/dev/sdb", 3), "/dev/sdb3")
        self.assertEqual(usb.partition_device("/dev/nvme0n1", 3), "/dev/nvme0n1p3")


class SafetyTest(unittest.TestCase):
    def setUp(self):
        self.sysroot = tempfile.mkdtemp()

        def make(name, removable, sectors):
            d = os.path.join(self.sysroot, name)
            os.makedirs(os.path.join(d, "device"), exist_ok=True)
            open(os.path.join(d, "removable"), "w").write(removable)
            open(os.path.join(d, "size"), "w").write(str(sectors))
            open(os.path.join(d, "device", "model"), "w").write("TestStick")

        make("sda", "0", 500 * 1024 ** 3 // 512)       # قرص داخلي 500GB
        make("sdb", "1", 32 * 1024 ** 3 // 512)        # فلاشة 32GB
        make("sdc", "1", 2 * 1024 ** 3 // 512)         # فلاشة 2GB صغيرة

    def test_internal_disk_is_refused(self):
        reason = usb.refuse_reason("/dev/sda", 4000, 0, sys_root=self.sysroot,
                                   mounts_text="")
        self.assertIsNotNone(reason)
        self.assertIn("removable", reason)

    def test_internal_disk_refused_even_when_free(self):
        reason = usb.refuse_reason("/dev/sda", 100, 1024, sys_root=self.sysroot,
                                   mounts_text="")
        self.assertIn("removable", reason)

    def test_removable_drive_is_allowed(self):
        self.assertIsNone(usb.refuse_reason("/dev/sdb", 4000, 8192,
                                            sys_root=self.sysroot, mounts_text=""))

    def test_mounted_drive_is_refused(self):
        mounts = "/dev/sdb1 /media/usb ext4 rw 0 0\n/dev/sda2 / ext4 rw 0 0\n"
        reason = usb.refuse_reason("/dev/sdb", 4000, 0, sys_root=self.sysroot,
                                   mounts_text=mounts)
        self.assertIn("in use", reason)

    def test_root_device_is_refused(self):
        mounts = "/dev/sda2 / ext4 rw 0 0\n"
        reason = usb.refuse_reason("/dev/sda", 100, 0, sys_root=self.sysroot,
                                   mounts_text=mounts)
        self.assertIsNotNone(reason)

    def test_too_small_drive_is_refused(self):
        reason = usb.refuse_reason("/dev/sdc", 4000, 0, sys_root=self.sysroot,
                                   mounts_text="")
        self.assertIn("needs", reason)

    def test_persistence_that_does_not_fit_is_refused(self):
        reason = usb.refuse_reason("/dev/sdb", 4000, 30000, sys_root=self.sysroot,
                                   mounts_text="")
        self.assertIn("does not fit", reason)

    def test_tiny_persistence_is_refused(self):
        reason = usb.refuse_reason("/dev/sdb", 4000, 100, sys_root=self.sysroot,
                                   mounts_text="")
        self.assertIn("smaller than", reason)

    def test_path_must_be_a_device(self):
        self.assertIn("full path", usb.refuse_reason("sdb", 100, 0, sys_root=self.sysroot))

    def test_list_only_shows_removable(self):
        drives = usb.list_drives(self.sysroot)
        names = [d["device"] for d in drives]
        self.assertIn("/dev/sdb", names)
        self.assertNotIn("/dev/sda", names)


class LayoutTest(unittest.TestCase):
    def test_small_stick_runs_live_only_and_says_so(self):
        persist, work, note = usb.auto_layout(32 * 1024, 4000)
        self.assertEqual((persist, work), (0, 0))
        self.assertIn("64 GB", note)
        self.assertIn("saves nothing", note)

    def test_64gb_stick_gets_system_persistence_and_work_area(self):
        persist, work, note = usb.auto_layout(64 * 1024, 4000)
        self.assertEqual(note, "")
        self.assertGreaterEqual(persist, usb.MIN_PERSIST_MB)
        self.assertGreaterEqual(work, usb.MIN_WORK_MB)
        self.assertLessEqual(persist + work, 64 * 1024 - 4000)

    def test_bigger_stick_gets_more_work_space(self):
        small_p, small_w, _ = usb.auto_layout(64 * 1024, 4000)
        big_p, big_w, _ = usb.auto_layout(128 * 1024, 4000)
        self.assertGreater(big_w, small_w)
        self.assertLessEqual(big_p, usb.DEFAULT_PERSIST_CAP_MB)

    def test_requested_size_is_respected_when_it_fits(self):
        persist, work, note = usb.auto_layout(64 * 1024, 4000, want_persist_mb=10000)
        self.assertEqual(note, "")
        self.assertEqual(persist, 10000)
        self.assertGreaterEqual(work, usb.MIN_WORK_MB)

    def test_requested_size_is_capped_to_leave_work_space(self):
        persist, work, _ = usb.auto_layout(64 * 1024, 4000, want_persist_mb=200000)
        self.assertGreaterEqual(work, usb.MIN_WORK_MB)
        self.assertLess(persist, 200000)


class PlanTest(unittest.TestCase):
    def test_plain_plan_has_no_cryptsetup(self):
        steps = usb.plan("/x.iso", "/dev/sdb", 4000, 8192, encrypt=False, part_number=3)
        flat = " ".join(" ".join(s["argv"]) for s in steps)
        self.assertIn("mkpart", flat)
        self.assertIn("persistence", flat)
        self.assertNotIn("cryptsetup", flat)
        self.assertIn("/dev/sdb3", flat)

    def test_encrypted_plan_formats_luks2_and_closes(self):
        steps = usb.plan("/x.iso", "/dev/sdb", 4000, 8192, encrypt=True, part_number=3)
        flat = " ".join(" ".join(s["argv"]) for s in steps)
        self.assertIn("luksFormat", flat)
        self.assertIn("luks2", flat)
        self.assertIn("cryptsetup close dlpersist", flat)
        self.assertIn("/dev/mapper/dlpersist", flat)

    def test_partition_starts_after_the_image(self):
        steps = usb.plan("/x.iso", "/dev/sdb", 4000, 8192, part_number=3)
        mkpart = [s for s in steps if "mkpart" in s["argv"]][0]["argv"]
        start = int(mkpart[-2])
        self.assertGreaterEqual(start, 4001)
        self.assertEqual(int(mkpart[-1]) - start, 8192)

    def test_work_area_is_a_second_partition_labelled_work(self):
        steps = usb.plan("/x.iso", "/dev/sdb", 4000, 15000, part_number=3, work_mb=40000)
        flat = " ".join(" ".join(s["argv"]) for s in steps)
        self.assertIn("mkfs.ext4 -L DEEPLINUX DATA /dev/sdb4", flat)
        mkparts = [s["argv"] for s in steps if "mkpart" in s["argv"]]
        self.assertEqual(len(mkparts), 2)
        self.assertEqual(int(mkparts[1][-2]), int(mkparts[0][-1]))

    def test_no_work_area_when_not_asked(self):
        steps = usb.plan("/x.iso", "/dev/sdb", 4000, 15000, part_number=3)
        flat = " ".join(" ".join(s["argv"]) for s in steps)
        self.assertNotIn("DEEPLINUX DATA", flat)

    def test_windows_icon_is_written_to_save_and_work_areas(self):
        steps = usb.plan("/x.iso", "/dev/sdb", 4000, 15000, part_number=3, work_mb=40000)
        flat = " ".join(" ".join(s["argv"]) for s in steps)
        self.assertIn("autorun.inf", flat)
        self.assertIn("deeplinux.ico", flat)
        self.assertIn(usb.AUTORUN_DATA, flat)
        self.assertIn(usb.AUTORUN_SAVE, flat)

    def test_no_persistence_means_no_partition_steps(self):
        steps = usb.plan("/x.iso", "/dev/sdb", 4000, 0, part_number=3)
        self.assertEqual(steps, [])

    def test_next_partition_number_from_parted(self):
        printed = ("BYT;\n/dev/sdb:29819MiB:scsi:512:512:msdos:TestStick;\n"
                   "1:0.03MiB:4096MiB:4096MiB:::boot, hidden;\n"
                   "2:4096MiB:4100MiB:4MiB:::;\n")
        self.assertEqual(usb.next_partition_number(printed), 3)


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات شاشة الإقلاع: الحركة والصوت من نفس الخط الزمني."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import boot_design  # noqa: E402


class TestTimeline(unittest.TestCase):
    def test_lines_are_ordered_and_fit_the_duration(self):
        cues = boot_design.line_cues()
        self.assertEqual(len(cues), len(boot_design.LOG_LINES))
        for a, b in zip(cues, cues[1:]):
            self.assertLess(a["t0"], b["t0"])
        self.assertLess(cues[-1]["t1"], boot_design.MOTTO_T0)
        self.assertLess(boot_design.MOTTO_T0, boot_design.DURATION)

    def test_typing_never_overlaps_the_next_line(self):
        for a, b in zip(boot_design.line_cues(), boot_design.line_cues()[1:]):
            self.assertLessEqual(a["t1"], b["t0"] + 1e-9)


class TestAudioSync(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cues = boot_design.audio_cues()
        cls.lines = boot_design.line_cues()

    def test_a_key_click_per_typed_character(self):
        keys = [c for c in self.cues if c["type"] == "key"]
        self.assertEqual(len(keys), sum(len(l["text"]) for l in self.lines))

    def test_first_click_lands_on_the_first_line(self):
        keys = sorted(c["t"] for c in self.cues if c["type"] == "key")
        self.assertAlmostEqual(keys[0], self.lines[0]["t0"], places=6)

    def test_beep_exactly_when_an_ok_stage_completes(self):
        beeps = sorted(c["t"] for c in self.cues if c["type"] == "beep")
        ends = sorted(l["t1"] for l in self.lines if l["kind"] == "ok")
        self.assertEqual(len(beeps), len(ends))
        for b, e in zip(beeps, ends):
            self.assertAlmostEqual(b, e, places=6)

    def test_no_cue_before_zero_or_after_the_end(self):
        for c in self.cues:
            self.assertGreaterEqual(c["t"], 0.0)
            self.assertLessEqual(c["t"] + c.get("dur", 0.0), boot_design.DURATION + 1e-9)

    def test_rise_starts_before_the_logo_has_finished_resolving(self):
        rise = [c for c in self.cues if c["type"] == "rise"][0]
        self.assertGreaterEqual(rise["t"], boot_design.LOGO_T0)
        self.assertLess(rise["t"], boot_design.LOGO_T0 + boot_design.LOGO_DUR)

    def test_ready_tone_lands_after_the_rise(self):
        soft = sorted(c["t"] for c in self.cues if c["type"] == "soft")
        self.assertAlmostEqual(soft[-2], boot_design.READY_T, places=6)
        self.assertGreater(soft[-1], boot_design.READY_T)


class TestSoundLevel(unittest.TestCase):
    def test_peak_is_low(self):
        import numpy as np
        import boot_motion
        s = boot_motion.synth(boot_design.audio_cues(), boot_design.DURATION)
        self.assertLessEqual(float(np.max(np.abs(s))), 0.31)

    def test_beeps_are_audible_at_their_cue(self):
        import numpy as np
        import boot_motion
        s = boot_motion.synth(boot_design.audio_cues(), boot_design.DURATION)
        sr = boot_motion.SR
        for t in [l["t1"] for l in boot_design.line_cues() if l["kind"] == "ok"]:
            seg = s[int(t * sr): int((t + 0.05) * sr)]
            self.assertGreater(float(np.max(np.abs(seg))), 0.05)


class TestPanel(unittest.TestCase):
    def test_every_panel_row_is_up_before_the_ready_tone(self):
        rows = boot_design.panel_rows()
        self.assertEqual(len(rows), len(boot_design.PANEL))
        self.assertLess(max(r["t"] for r in rows), boot_design.READY_T)

    def test_panel_fills_across_the_boot_not_at_once(self):
        rows = boot_design.panel_rows()
        self.assertGreater(rows[-1]["t"] - rows[0]["t"], 2.0)

    def test_sections_are_in_order(self):
        order = []
        for section, _, _, _ in boot_design.PANEL:
            if not order or order[-1] != section:
                order.append(section)
        self.assertEqual(order, ["SYSTEM", "HARDWARE", "SECURITY", "BOOT"])


class TestFrames(unittest.TestCase):
    def test_renders_at_two_sizes(self):
        for w, h in ((1920, 1080), (1366, 768)):
            img = boot_design.render_frame(boot_design.DURATION, w, h)
            self.assertEqual(img.size, (w, h))
            self.assertEqual(img.mode, "RGB")

    def test_labels_differ_between_render_and_capture(self):
        import render_boot
        self.assertIn("PREVIEW", render_boot.CAPTION)
        import boot_motion
        self.assertIn("CAPTURE", boot_motion.CAPTION)


if __name__ == "__main__":
    unittest.main()

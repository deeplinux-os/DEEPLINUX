#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DEEPLINUX OS 1.0 — تشغيل الحركة والصوت بتاع الإقلاع وتسجيلهم في فيديو.

البرنامج ده بيشغّل نفس الخط الزمني اللي في boot_design.py:
  - بيرسم فريم لكل 1/30 ثانية بالظبط من نفس الكود اللي بيرسم الشاشة الثابتة
  - بيعمل ملف صوت من نفس الكيوهات (همهمة + كليك مع كل حرف + بيب مع كل مرحلة
    + نغمة صاعدة في الآخر)
  - بيلزقهم ببعض بـ ffmpeg

الناتج مش لقطة شاشة لنظام شغّال: ده تسجيل لمخرجات البرنامج نفسه (فريماته
وصوته) عشان يتقاس الإحساس قبل ما يتحط في الصورة.
"""
import argparse
import math
import os
import shutil
import subprocess
import sys
import wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import boot_design  # noqa: E402

CAPTION = "CAPTURE - animation + audio engine output (not an ISO boot)"
SR = 48000


# ---------------------------------------------------------------- audio ------

def _env_exp(n, tau):
    return [math.exp(-(i / SR) / tau) for i in range(n)]


def synth(cues, duration, sr=SR):
    """تركيب الصوت — من غير مكتبات صوت، حساب مباشر."""
    import numpy as np

    n = int(duration * sr)
    buf = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(7)

    def add(start, sig):
        i0 = int(start * sr)
        if i0 >= n:
            return
        sig = sig[: n - i0]
        buf[i0:i0 + len(sig)] += sig

    for c in cues:
        kind = c["type"]
        if kind == "hum":
            m = int(c["dur"] * sr)
            t = np.arange(m) / sr
            lfo = 0.85 + 0.15 * np.sin(2 * np.pi * 0.22 * t)
            sig = (np.sin(2 * np.pi * 48.0 * t)
                   + 0.4 * np.sin(2 * np.pi * 96.0 * t)
                   + 0.15 * np.sin(2 * np.pi * 144.0 * t)) * lfo
            fade_in = np.clip(t / 0.6, 0, 1)
            fade_out = np.clip((c["dur"] - t) / 0.9, 0, 1)
            add(c["t"], sig * fade_in * fade_out * c["amp"] / 1.55)

        elif kind == "key":
            m = int(0.016 * sr)
            t = np.arange(m) / sr
            noise = rng.normal(0, 1, m)
            # كليك حاد: ضوضاء بتخفت بسرعة + رنة صغيرة
            sig = noise * np.exp(-t / 0.0022) * 0.8
            sig += np.sin(2 * np.pi * 2400.0 * t) * np.exp(-t / 0.0015) * 0.35
            add(c["t"], sig * c["amp"] * 0.5)

        elif kind in ("beep", "soft"):
            dur = 0.05 if kind == "beep" else 0.09
            m = int(dur * sr)
            t = np.arange(m) / sr
            f = c["freq"]
            sig = (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t))
            env = np.exp(-t / (0.016 if kind == "beep" else 0.030))
            env *= np.clip(t / 0.003, 0, 1)
            add(c["t"], sig * env * c["amp"])

        elif kind == "rise":
            m = int(c["dur"] * sr)
            t = np.arange(m) / sr
            x = t / c["dur"]
            # صعود أُسّي في التردد + توافق خامس
            f = c["f0"] * (c["f1"] / c["f0"]) ** x
            phase = 2 * np.pi * np.cumsum(f) / sr
            sig = np.sin(phase) + 0.3 * np.sin(1.5 * phase)
            env = np.sin(np.pi * np.clip(x, 0, 1)) ** 1.2
            add(c["t"], sig * env * c["amp"] / 1.3)

    peak = float(np.max(np.abs(buf))) or 1.0
    buf = buf / peak * 0.30          # مستوى منخفض عن قصد
    return buf


def write_wav(path, samples, sr=SR):
    import numpy as np

    pcm = np.clip(samples, -1.0, 1.0)
    pcm = (pcm * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    return path


# ---------------------------------------------------------------- frames -----

def render_frames(outdir, width, height, fps=boot_design.FPS, duration=boot_design.DURATION):
    if os.path.isdir(outdir):
        shutil.rmtree(outdir)
    os.makedirs(outdir, exist_ok=True)
    total = int(round(duration * fps))
    for i in range(total):
        t = i / fps
        frame = boot_design.render_frame(t, width, height, caption=CAPTION)
        frame.save(os.path.join(outdir, f"f{i:05d}.png"))
    return total


def mux(frames_dir, wav_path, out_path, fps=boot_design.FPS):
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-framerate", str(fps), "-i", os.path.join(frames_dir, "f%05d.png"),
        "-i", wav_path,
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "128k", "-shortest",
        out_path,
    ]
    subprocess.run(cmd, check=True)
    return out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--fps", type=int, default=boot_design.FPS)
    ap.add_argument("--out", default=os.path.join(boot_design.OUT_DIR, "boot-motion-capture.mp4"))
    ap.add_argument("--keep-frames", action="store_true")
    args = ap.parse_args()

    os.makedirs(boot_design.OUT_DIR, exist_ok=True)
    frames = "/tmp/boot-motion/frames"
    wav = "/tmp/boot-motion/boot-audio.wav"
    os.makedirs(os.path.dirname(wav), exist_ok=True)

    cues = boot_design.audio_cues()
    write_wav(wav, synth(cues, boot_design.DURATION))
    total = render_frames(frames, args.width, args.height, args.fps, boot_design.DURATION)
    mux(frames, wav, args.out, args.fps)

    size = os.path.getsize(args.out) / 1024
    print(f"frames   {total} @ {args.fps}fps  {args.width}x{args.height}")
    print(f"audio    {len(cues)} cues, peak 0.30, {boot_design.DURATION:.2f}s")
    print(f"video    {args.out}  {size:.1f} KB")

    if not args.keep_frames:
        shutil.rmtree(frames, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

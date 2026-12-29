#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DEEPLINUX OS 1.0 — صوت الإقلاع.

همهمة من أول ثانية، كليك مع كل سطر بيتكتب، بيب مع كل مرحلة بتخلص، ونغمة
صاعدة لما النظام يبقى جاهز — كل ده من ملف واحد مرسوم على نفس خط زمني
الشاشة (tools/boot_design.py).

قواعد ثابتة:
- الجهاز اللي ملهوش كارت صوت بيقلع في صمت، من غير أي خطأ ومن غير أي تأخير.
- لو الإعدادات قافلة الصوت، مفيش حاجة بتشتغل.
- مفتاح M أثناء الإقلاع بيكتم الصوت ده بس (مش بيغيّر الإعداد).
- الخدمة بترجع فوراً؛ المشغّل بيشتغل في الخلفية فمابيأخرش الإقلاع.
"""
import argparse
import os
import select
import shutil
import subprocess
import sys
import time

CONF = "/etc/deeplinux/boot.conf"
WAV = "/usr/lib/deeplinux/boot/boot-audio.wav"
MUTED_FLAG = "/run/deeplinux/boot-sound-muted"
STATE = "/run/deeplinux/boot-audio.state"
TTYS = ("/dev/tty0", "/dev/console", "/dev/tty1")

PLAYERS = [
    (["aplay", "-q"], "aplay"),
    (["paplay"], "paplay"),
    (["pw-play"], "pw-play"),
]


def conf_get(key, default):
    try:
        with open(CONF, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                if k.strip() == key:
                    return v.strip().strip('"').lower()
    except OSError:
        pass
    return default


def sound_card_present():
    """كارت صوت حقيقي موجود؟ من غير ما نفترض."""
    try:
        text = open("/proc/asound/cards", encoding="utf-8", errors="replace").read()
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("---"):
                continue
            if "no soundcards" in line.lower():
                continue
            return True
    except OSError:
        pass
    try:
        return bool(os.listdir("/dev/snd"))
    except OSError:
        return False


def player_command():
    for argv, binary in PLAYERS:
        if shutil.which(binary):
            return argv + [WAV]
    return None


def write_state(text):
    try:
        os.makedirs(os.path.dirname(STATE), exist_ok=True)
        with open(STATE, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    except OSError:
        pass


def watch_for_mute(proc, timeout):
    """يستنى مفتاح M على الكونسول. أي فشل هنا معناه: كمّل من غير مراقبة."""
    fds = []
    for path in TTYS:
        try:
            fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
            fds.append(fd)
        except OSError:
            continue
    if not fds:
        return False
    deadline = time.monotonic() + timeout
    try:
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                return False
            ready, _, _ = select.select(fds, [], [], 0.15)
            for fd in ready:
                try:
                    data = os.read(fd, 16)
                except OSError:
                    data = b""
                if b"m" in data.lower():
                    return True
    finally:
        for fd in fds:
            try:
                os.close(fd)
            except OSError:
                pass
    return False


def set_conf(value):
    """يكتب الإعداد في /etc/deeplinux/boot.conf (بيتنده من الإعدادات)."""
    value = "on" if value in ("on", "yes", "true", "1") else "off"
    lines = []
    try:
        with open(CONF, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        lines = ["# DEEPLINUX OS 1.0 — إعداد تجربة الإقلاع / boot experience"]
    out = []
    found = False
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped \
                and stripped.split("=", 1)[0].strip() == "sound":
            out.append(f"sound = {value}")
            found = True
        else:
            out.append(line)
    if not found:
        out.append(f"sound = {value}")
    os.makedirs(os.path.dirname(CONF), exist_ok=True)
    with open(CONF, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    return value


def play(background=True, ignore_config=False):
    if not ignore_config:
        if conf_get("sound", "on") in ("off", "no", "false", "0"):
            write_state("skipped: sound off in /etc/deeplinux/boot.conf")
            return 0
        if os.path.exists(MUTED_FLAG):
            write_state("skipped: muted flag present")
            return 0
    if not os.path.exists(WAV):
        write_state(f"skipped: {WAV} missing")
        return 0
    if not sound_card_present():
        write_state("skipped: no sound card on this machine")
        return 0
    cmd = player_command()
    if cmd is None:
        write_state("skipped: no player (aplay/paplay/pw-play)")
        return 0

    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            start_new_session=True)
    write_state(f"playing pid {proc.pid}")
    if background:
        return 0
    if watch_for_mute(proc, timeout=12.0):
        try:
            proc.terminate()
        except OSError:
            pass
        write_state("muted by key during boot")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true", help="شغّل الصوت دلوقتي من الإعدادات")
    ap.add_argument("--background", action="store_true", help="ارجع فوراً (وضع الإقلاع)")
    ap.add_argument("--set", choices=("on", "off"), help="فعّل/اقفل صوت الإقلاع في الإعدادات")
    args = ap.parse_args(argv)

    if args.set:
        value = set_conf(args.set)
        print(f"boot sound: {value}")
        return 0

    if args.test:
        return play(background=False, ignore_config=True)

    if args.background:
        # فورك بسيط: الأب يرجع فوراً عشان الخدمة ماتأخرش الإقلاع
        try:
            pid = os.fork()
        except OSError:
            return play(background=False)
        if pid:
            return 0
        os.setsid()
        try:
            os.close(0)
            os.close(1)
            os.close(2)
        except OSError:
            pass
        return play(background=False)

    return play(background=False)


if __name__ == "__main__":
    raise SystemExit(main())

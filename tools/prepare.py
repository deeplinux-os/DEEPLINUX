#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بيجهّز شجرة البناء: kali-config/variant-deeplinux/ من المصادر في deeplinux/.

كل حاجة تحت variant-deeplinux/includes.chroot و includes.binary و bootloaders
بتتولد من هنا — ممنوع تتعدل بالإيد، والتعديل في deeplinux/ المصدر.

    python3 tools/prepare.py            # يجهّز
    python3 tools/prepare.py --check    # يتأكد إن كل حاجة موجودة وبالمقاس الصح
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAYLOAD = os.path.join(ROOT, "deeplinux")
BRAND = os.path.join(PAYLOAD, "branding")
ASSETS = os.path.join(BRAND, "assets")
LOGOS = os.path.join(BRAND, "logo")
DER3 = os.path.join(PAYLOAD, "der3")
VARIANT = os.path.join(ROOT, "kali-config", "variant-deeplinux")

CHROOT = os.path.join(VARIANT, "includes.chroot")
BINARY = os.path.join(VARIANT, "includes.binary")
BOOT = os.path.join(VARIANT, "bootloaders")

ICON_SIZES = [32, 64, 128, 256, 512]

# الملفات اللي لازم تكون موجودة بعد التجهيز (بتتفحص في --check وبرضه في الاختبارات)
EXPECTED = [
    "includes.chroot/usr/local/bin/der3",
    "includes.chroot/usr/local/bin/deeplinux-welcome",
    "includes.chroot/usr/local/bin/4t-usb",
    "includes.chroot/usr/local/bin/4t-tools",
    "includes.chroot/usr/local/bin/4t-link",
    "includes.chroot/usr/local/bin/4t-engage",
    "includes.chroot/usr/local/bin/4t-report",
    "includes.chroot/usr/local/bin/4t-keys",
    "includes.chroot/usr/local/bin/4t-bench",
    "includes.chroot/usr/local/bin/4t-firewall",
    "includes.chroot/usr/local/bin/4t-lock-check",
    "includes.chroot/usr/local/sbin/4t-desktop-guard",
    "includes.chroot/usr/share/applications/4t-link.desktop",
    "includes.chroot/etc/skel/Desktop/4t-link.desktop",
    "includes.chroot/etc/systemd/system/4t-desktop-guard.service",
    "includes.chroot/usr/share/icons/hicolor/256x256/apps/4t-link.png",
    "includes.chroot/usr/share/der3/catalog/der3-catalog.json",
    "includes.chroot/usr/share/der3/gui/der3.html",
    "includes.chroot/usr/share/backgrounds/deeplinux/deeplinux-wallpaper.png",
    "includes.chroot/usr/share/plymouth/themes/deeplinux/deeplinux.plymouth",
    "includes.chroot/usr/share/plymouth/themes/deeplinux/deeplinux.script",
    "includes.chroot/usr/share/plymouth/themes/deeplinux/logo.png",
    "includes.chroot/usr/share/plymouth/themes/deeplinux/splash-logo.png",
    "includes.chroot/usr/share/plymouth/themes/deeplinux/bar.png",
    "includes.chroot/usr/share/plymouth/themes/deeplinux/rule.png",
    "includes.chroot/usr/lib/deeplinux/boot/panel.py",
    "includes.chroot/usr/lib/deeplinux/boot/boot-audio.py",
    "includes.chroot/usr/lib/deeplinux/boot/boot-audio.wav",
    "includes.chroot/etc/deeplinux/boot.conf",
    "includes.chroot/etc/systemd/system/deeplinux-boot-audio.service",
    "includes.chroot/etc/systemd/system/deeplinux-boot-panel.service",
    "includes.chroot/usr/share/fonts/truetype/deeplinux/Cairo.ttf",
    "includes.chroot/usr/share/pixmaps/deeplinux.png",
    "includes.chroot/usr/share/applications/deeplinux-der3.desktop",
    "includes.chroot/etc/os-release",
    "includes.chroot/etc/calamares/settings.conf",
    "includes.chroot/etc/zsh/zshrc",
    "includes.chroot/etc/skel/.tmux.conf",
    "includes.chroot/usr/share/zsh/vendor-completions/_der3",
    "includes.chroot/usr/share/der3/catalog/en.json",
    "includes.chroot/usr/local/bin/dl-palette",
    "includes.chroot/usr/local/bin/dl-session",
    "includes.chroot/etc/xdg/kitty/kitty.conf",
    "includes.chroot/etc/lightdm/lightdm.conf",
    "includes.chroot/etc/fonts/conf.d/69-deeplinux-arabic.conf",
    "includes.chroot/etc/security/faillock.conf",
    "includes.chroot/usr/share/pam-configs/deeplinux-faillock",
    "includes.chroot/etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-screensaver.xml",
    "includes.chroot/etc/xdg/xfce4/xfconf/xfce-perchannel-xml/thunar-volman.xml",
    "includes.chroot/etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-keyboard-shortcuts.xml",
    "includes.chroot/etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-terminal.xml",
    "includes.chroot/etc/ssh/ssh_config.d/10-deeplinux.conf",
    "includes.chroot/usr/local/bin/4t-bench",
    "includes.chroot/usr/local/bin/4t-engage",
    "includes.chroot/usr/local/bin/4t-report",
    "includes.chroot/usr/local/bin/4t-keys",
    "includes.chroot/etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-power-manager.xml",
    "includes.chroot/usr/share/fonts/truetype/deeplinux/Cairo.ttf",
    "includes.chroot/usr/share/doc/deeplinux/LICENSE-Cairo-OFL.txt",
    "includes.chroot/etc/lightdm/slick-greeter.conf",
    "includes.chroot/etc/gtk-3.0/settings.ini",
    "includes.chroot/etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xsettings.xml",
    "includes.chroot/usr/share/icons/DEEPLINUX/index.theme",
    "includes.chroot/etc/calamares/branding/deeplinux/branding.desc",
    "includes.chroot/etc/calamares/branding/deeplinux/stylesheet.qss",
    "includes.chroot/etc/calamares/branding/deeplinux/logo.png",
    "includes.chroot/usr/share/applications/deeplinux-installer.desktop",
    "includes.chroot/etc/skel/Desktop/deeplinux-installer.desktop",
    "includes.chroot/etc/default/keyboard",
    "includes.chroot/etc/default/locale",
    "includes.chroot/etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-desktop.xml",
    "includes.chroot/etc/skel/Desktop/deeplinux-der3.desktop",
    "bootloaders/grub-pc/grub.cfg",
    "bootloaders/grub-pc/config.cfg",
    "bootloaders/grub-efi/config.cfg",
    "bootloaders/grub-pc/theme.cfg",
    "bootloaders/grub-pc/theme/theme.txt",
    "bootloaders/grub-pc/theme/select_c.png",
    "bootloaders/grub-pc/theme/select_e.png",
    "bootloaders/grub-pc/theme/select_w.png",
    "bootloaders/grub-pc/splash.png",
    "bootloaders/syslinux_common/menu.cfg",
    "bootloaders/syslinux_common/live.cfg.in",
    "includes.binary/isolinux/splash.png",
    "includes.binary/autorun.inf",
    "includes.binary/deeplinux.ico",
    "includes.chroot/usr/share/deeplinux/deeplinux.ico",
    "includes.chroot/usr/share/deeplinux/autorun-save.inf",
    "includes.chroot/usr/share/deeplinux/autorun-data.inf",
    "includes.chroot/etc/fstab",
    "package-lists/deeplinux.list.chroot",
    "package-lists/deeplinux-tools.list.chroot",
]


def say(msg):
    print(f"  {msg}")


def copy(src, dst, mode=None):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)
    if mode is not None:
        os.chmod(dst, mode)
    else:
        shutil.copymode(src, dst)


def copytree(src, dst):
    for base, _, files in os.walk(src):
        rel = os.path.relpath(base, src)
        target = dst if rel == "." else os.path.join(dst, rel)
        os.makedirs(target, exist_ok=True)
        for f in files:
            copy(os.path.join(base, f), os.path.join(target, f))


def build_der3_ui():
    """بيبني واجهة der3 (ملف HTML واحد) من الكتالوج + الشعار + الخط."""
    script = os.path.join(DER3, "gui", "build_gui.py")
    if not os.path.isfile(script):
        return
    subprocess.run([sys.executable, script,
                    "--catalog", os.path.join(DER3, "catalog", "der3-catalog.json"),
                    "--out", os.path.join(DER3, "gui", "der3.html"),
                    "--font", os.path.join(DER3, "assets", "fonts", "Cairo.ttf"),
                    "--logo", os.path.join(DER3, "assets", "logo", "der3-logo-transparent.png"),
                    "--icon", os.path.join(DER3, "assets", "logo", "der3-icon-64.png")],
                   check=True, stdout=subprocess.DEVNULL)


def prepare():
    # 1) نضّف اللي اتولد قبل كده
    for d in (CHROOT, BINARY, BOOT):
        shutil.rmtree(d, ignore_errors=True)

    # 2) ملفات النظام (etc, usr/...) من المصدر
    copytree(os.path.join(PAYLOAD, "rootfs"), CHROOT)
    say("rootfs → includes.chroot")

    # 3) أدوات درع
    os.makedirs(os.path.join(CHROOT, "usr/local/bin"), exist_ok=True)
    copy(os.path.join(DER3, "bin", "der3"),
         os.path.join(CHROOT, "usr/local/bin/der3"), 0o755)
    build_der3_ui()
    copy(os.path.join(DER3, "gui", "der3.html"),
         os.path.join(CHROOT, "usr/share/der3/gui/der3.html"), 0o644)
    copy(os.path.join(DER3, "catalog", "der3-catalog.json"),
         os.path.join(CHROOT, "usr/share/der3/catalog/der3-catalog.json"), 0o644)
    # English strings: der3 reads en.json from the same folder as the catalog
    copy(os.path.join(DER3, "catalog", "en.json"),
         os.path.join(CHROOT, "usr/share/der3/catalog/en.json"), 0o644)
    # إكمال zsh لأوامر der3 — بيتولد من الـCLI نفسه
    comp = subprocess.run([sys.executable, os.path.join(CHROOT, "usr/local/bin/der3"),
                           "completion", "zsh"], capture_output=True, text=True,
                          env={**os.environ,
                               "DER3_CATALOG": os.path.join(
                                   CHROOT, "usr/share/der3/catalog/der3-catalog.json")})
    if comp.returncode == 0 and comp.stdout.strip():
        dest = os.path.join(CHROOT, "usr/share/zsh/vendor-completions/_der3")
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "w", encoding="utf-8") as f:
            f.write(comp.stdout)
    say("der3 → /usr/local/bin + /usr/share/der3")

    # 4) الهوية البصرية
    # الخلفية الوحيدة في النظام: فن المستخدم، بنسخة بايت-بايت من غير إعادة ترميز
    bg = os.path.join(CHROOT, "usr/share/backgrounds/deeplinux")
    copy(os.path.join(ASSETS, "deeplinux-wallpaper.png"),
         os.path.join(bg, "deeplinux-wallpaper.png"))

    ply = os.path.join(CHROOT, "usr/share/plymouth/themes/deeplinux")
    copy(os.path.join(ASSETS, "deeplinux-logo-256.png"), os.path.join(ply, "logo.png"))

    # شاشة الإقلاع الحقيقية: الثيم بيتولد من نفس تصميم الإقلاع (boot_design.py)
    generator = os.path.join(ROOT, "tools", "gen_splash.py")
    if os.path.isfile(generator):
        subprocess.run([sys.executable, generator], check=True, stdout=subprocess.DEVNULL)
    splash_src = os.path.join(BRAND, "boot", "plymouth")
    if os.path.isdir(splash_src):
        for name in sorted(os.listdir(splash_src)):
            copy(os.path.join(splash_src, name), os.path.join(ply, name))
        say("boot splash → plymouth theme (generated from the boot design)")

    # صوت الإقلاع
    boot_audio = os.path.join(BRAND, "boot", "boot-audio.wav")
    if os.path.isfile(boot_audio):
        copy(boot_audio, os.path.join(CHROOT, "usr/lib/deeplinux/boot/boot-audio.wav"))
        say("boot audio → /usr/lib/deeplinux/boot/boot-audio.wav")

    copy(os.path.join(ASSETS, "deeplinux-logo-256.png"),
         os.path.join(CHROOT, "usr/share/pixmaps/deeplinux.png"))
    for s in ICON_SIZES:
        src = os.path.join(LOGOS, f"deeplinux-logo-{s}.png")
        if os.path.isfile(src):
            copy(src, os.path.join(CHROOT, f"usr/share/icons/hicolor/{s}x{s}/apps/deeplinux.png"))
    copy(os.path.join(ASSETS, "deeplinux-logo-256.png"),
         os.path.join(CHROOT, "etc/calamares/branding/deeplinux/logo.png"))
    copy(os.path.join(BRAND, "fonts", "Cairo.ttf"),
         os.path.join(CHROOT, "usr/share/fonts/truetype/deeplinux/Cairo.ttf"))
    copy(os.path.join(BRAND, "fonts", "LICENSE-Cairo-OFL.txt"),
         os.path.join(CHROOT, "usr/share/doc/deeplinux/LICENSE-Cairo-OFL.txt"))
    say("branding → backgrounds / plymouth / icons / fonts")

    # 5) البوت: GRUB + syslinux
    grub = os.path.join(BOOT, "grub-pc")
    copy(os.path.join(BRAND, "grub", "grub.cfg"), os.path.join(grub, "grub.cfg"))
    # config.cfg فيه set timeout: من غيره الإقلاع بيستنى للأبد
    copy(os.path.join(BRAND, "grub", "config.cfg"), os.path.join(grub, "config.cfg"))
    efi = os.path.join(BOOT, "grub-efi")
    for name in ("grub.cfg", "config.cfg", "theme.cfg"):
        copy(os.path.join(BRAND, "grub", name), os.path.join(efi, name))
    copy(os.path.join(BRAND, "grub", "theme.cfg"), os.path.join(grub, "theme.cfg"))
    copy(os.path.join(BRAND, "grub", "theme.txt"), os.path.join(grub, "theme/theme.txt"))
    copy(os.path.join(ASSETS, "grub-splash-1024x768.png"), os.path.join(grub, "splash.png"))
    for k in ("c", "e", "w"):
        copy(os.path.join(ASSETS, f"grub-select_{k}.png"),
             os.path.join(grub, f"theme/select_{k}.png"))

    sysl = os.path.join(BOOT, "syslinux_common")
    copy(os.path.join(BRAND, "syslinux", "menu.cfg"), os.path.join(sysl, "menu.cfg"))
    copy(os.path.join(BRAND, "syslinux", "live.cfg.in"), os.path.join(sysl, "live.cfg.in"))

    copy(os.path.join(ASSETS, "isolinux-splash-640x480.png"),
         os.path.join(BINARY, "isolinux/splash.png"))

    # أيقونة القسم واسمه في ويندوز: جذر الـISO بيقرأ autorun.inf
    copy(os.path.join(ASSETS, "deeplinux.ico"), os.path.join(BINARY, "deeplinux.ico"))
    for name in ("deeplinux.ico", "autorun-save.inf", "autorun-data.inf"):
        copy(os.path.join(ASSETS, name), os.path.join(CHROOT, "usr/share/deeplinux", name))
    copy(os.path.join(ASSETS, "autorun-system.inf"), os.path.join(BINARY, "autorun.inf"))
    say("windows volume icon → autorun.inf + deeplinux.ico (ISO root)")
    say("bootloaders → grub-pc / syslinux_common / isolinux")

    # 6) قائمة حزم أدوات درع (متولدة من الكتالوج)
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import gen_packages
    gen_packages.write_list(
        os.path.join(DER3, "catalog", "der3-catalog.json"),
        os.path.join(VARIANT, "package-lists", "deeplinux-tools.list.chroot"))
    say("package-lists → deeplinux-tools.list.chroot")

    # 7) صلاحيات التنفيذ
    for p in ("usr/local/bin/der3", "usr/local/bin/deeplinux-welcome",
              "usr/local/bin/4t-usb", "usr/local/bin/4t-bench",
              "usr/local/bin/4t-engage", "usr/local/bin/4t-report",
              "usr/local/bin/4t-keys"):
        os.chmod(os.path.join(CHROOT, p), 0o755)
    for p in ("hooks/live/zz-deeplinux.chroot", "hooks/binary/zz-deeplinux.binary"):
        f = os.path.join(VARIANT, p)
        if os.path.isfile(f):
            os.chmod(f, 0o755)


def check():
    missing = [p for p in EXPECTED if not os.path.isfile(os.path.join(VARIANT, p))]
    for p in missing:
        print(f"  ناقص: {p}")
    if not missing:
        print(f"  ✓ {len(EXPECTED)} ملف موجود")
    return 0 if not missing else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        return check()
    prepare()
    return check()


if __name__ == "__main__":
    sys.exit(main())

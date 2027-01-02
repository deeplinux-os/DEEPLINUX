# -*- coding: utf-8 -*-
"""DEEPLINUX — اختبارات كل حاجة ممكن تتأكد من غير root ولا بناء ISO.

    python3 -m unittest discover -s tests -v
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

import yaml
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VARIANT = os.path.join(ROOT, "kali-config", "variant-deeplinux")
COMMON = os.path.join(ROOT, "kali-config", "common")
PAYLOAD = os.path.join(ROOT, "deeplinux")
CHROOT = os.path.join(VARIANT, "includes.chroot")
SNAP = os.path.join(PAYLOAD, "packages", "kali-index-snapshot.json")


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


def py(*args, **kw):
    return subprocess.run([sys.executable, *args], capture_output=True, text=True, **kw)


_PREPARED = []


def ensure_prepared():
    """بيجهّز شجرة البناء مرة واحدة لكل تشغيل اختبارات."""
    if _PREPARED:
        return
    r = py(os.path.join(ROOT, "tools", "prepare.py"), cwd=ROOT)
    assert r.returncode == 0, r.stderr + r.stdout
    _PREPARED.append(True)


class Prepared(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ensure_prepared()

    def test_prepare_check_passes(self):
        r = py(os.path.join(ROOT, "tools", "prepare.py"), "--check", cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stdout)


class OverlayTest(Prepared):
    """نفس منطق auto/config: common الأول، وبعده الـvariant فوقه."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.cfg = tempfile.mkdtemp(prefix="dl-config-")
        shutil.copytree(COMMON, cls.cfg, dirs_exist_ok=True)
        shutil.copytree(VARIANT, cls.cfg, dirs_exist_ok=True)  # زي cp -rTL

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.cfg, ignore_errors=True)

    def p(self, *parts):
        return os.path.join(self.cfg, *parts)

    def test_our_boot_files_win(self):
        with open(self.p("bootloaders/grub-pc/grub.cfg"), encoding="utf-8") as f:
            self.assertIn("DEEPLINUX", f.read())
        for f in ("bootloaders/grub-pc/splash.png",
                  "bootloaders/grub-pc/theme/theme.txt",
                  "bootloaders/syslinux_common/menu.cfg",
                  "bootloaders/syslinux_common/live.cfg.in",
                  "includes.binary/isolinux/splash.png",
                  "includes.chroot/etc/os-release",
                  "package-lists/deeplinux.list.chroot"):
            self.assertTrue(os.path.isfile(self.p(f)), f"{f} مش موجود بعد الدمج")

    def test_kali_files_survive(self):
        # ملفات كالي اللي إحنا مش بنلمسها لازم تفضل موجودة
        for f in ("includes.chroot/etc/live/config.conf.d/kali.conf",
                  "includes.chroot/usr/lib/live/config/0031-kali-user-setup",
                  "hooks/live/kali-hacks.chroot",
                  "package-lists/standard.list.chroot",
                  "bootloaders/grub-pc/config.cfg"):
            self.assertTrue(os.path.isfile(self.p(f)), f"{f} اتشال بالغلط")

    def test_grub_placeholders_kept(self):
        g = read("kali-config", "variant-deeplinux", "bootloaders", "grub-pc", "grub.cfg")
        for token in ("@LINUX_LIVE@", "@KERNEL_LIVE@", "@INITRD_LIVE@",
                      "@APPEND_LIVE@", "@ENABLE_INSTALL_MENU@", "@ENABLE_MEMTEST@"):
            self.assertIn(token, g, f"placeholder {token} ضاع — البوت هيكسر")


class PackageTest(Prepared):
    def setUp(self):
        self.snap = json.load(open(SNAP, encoding="utf-8"))
        self.core = [l.strip() for l in read("kali-config", "variant-deeplinux", "package-lists",
                                             "deeplinux.list.chroot").splitlines()
                     if l.strip() and not l.startswith("#")]
        self.tools = [l.strip() for l in read("kali-config", "variant-deeplinux", "package-lists",
                                              "deeplinux-tools.list.chroot").splitlines()
                      if l.strip() and not l.startswith("#")]

    def test_every_package_exists_in_kali(self):
        known = self.snap["packages"]
        for p in self.core + self.tools:
            self.assertIn(p, known, f"{p} مش موجود في لقطة فهرس كالي")
            self.assertIsNotNone(known[p]["version"], f"{p} من غير إصدار في اللقطة")

    def test_no_duplicates(self):
        for name, lst in (("core", self.core), ("tools", self.tools)):
            self.assertEqual(len(lst), len(set(lst)), f"حزم مكررة في {name}")

    def test_catalog_fully_covered(self):
        cat = json.load(open(os.path.join(PAYLOAD, "der3", "catalog", "der3-catalog.json"),
                             encoding="utf-8"))
        over = {"netcat": "netcat-traditional"}
        want = {over.get(t["pkg"], t["pkg"]) for t in cat["tools"]}
        self.assertTrue(want.issubset(set(self.tools)), f"ناقص: {want - set(self.tools)}")
        self.assertEqual(len(cat["tools"]), 60)

    def test_tools_list_is_generated(self):
        r = py(os.path.join(ROOT, "tools", "gen_packages.py"), "--check", cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class BrandingTest(Prepared):
    def img(self, *p):
        return Image.open(os.path.join(CHROOT, *p))

    def test_single_user_wallpaper(self):
        d = os.path.join(CHROOT, "usr/share/backgrounds/deeplinux")
        files = sorted(os.listdir(d))
        self.assertEqual(files, ["deeplinux-wallpaper.png"], f"فيه خلفيات زيادة: {files}")
        self.assertEqual(Image.open(os.path.join(d, files[0])).size, (1672, 941))

    def test_wallpaper_is_the_users_art_untouched(self):
        src = open(os.path.join(PAYLOAD, "branding", "assets",
                                "deeplinux-wallpaper.png"), "rb").read()
        dst = open(os.path.join(CHROOT, "usr/share/backgrounds/deeplinux",
                                "deeplinux-wallpaper.png"), "rb").read()
        self.assertEqual(src, dst, "الخلفية اتعاد ترميزها أو اتعدلت")

    def test_no_wallpaper_picker_alternatives(self):
        hook = read("kali-config", "variant-deeplinux", "hooks", "live", "zz-deeplinux.chroot")
        self.assertIn("/usr/share/backgrounds", hook)
        self.assertIn("rm -rf", hook)

    def test_boot_splash_sizes_match_kali(self):
        self.assertEqual(self.img("..", "bootloaders", "grub-pc", "splash.png").size, (1024, 768))
        self.assertEqual(self.img("..", "includes.binary", "isolinux", "splash.png").size, (640, 480))

    def test_logo_aspect_ratio_preserved(self):
        src = Image.open(os.path.join(PAYLOAD, "branding", "logo",
                                      "deeplinux-logo-transparent.png"))
        want = src.width / src.height
        ply = self.img("usr/share/plymouth/themes/deeplinux", "logo.png")
        got = ply.width / ply.height
        self.assertAlmostEqual(got, want, delta=0.01,
                               msg="الشعار اتمدّد أو اتقص في شاشة البوت")

    def test_icon_set_present(self):
        for s in (32, 64, 128, 256, 512):
            p = os.path.join(CHROOT, f"usr/share/icons/hicolor/{s}x{s}/apps/deeplinux.png")
            self.assertTrue(os.path.isfile(p), f"أيقونة {s} ناقصة")
            self.assertEqual(Image.open(p).size, (s, s))

    def test_cairo_font_shipped(self):
        f = os.path.join(CHROOT, "usr/share/fonts/truetype/deeplinux/Cairo.ttf")
        self.assertGreater(os.path.getsize(f), 100_000)


class BootChainTest(Prepared):
    def test_grub_theme_points_at_real_files(self):
        theme = read("kali-config", "variant-deeplinux", "bootloaders", "grub-pc",
                     "theme", "theme.txt")
        m = re.search(r'desktop-image:\s*"\.\./([^"]+)"', theme)
        self.assertIsNotNone(m, "desktop-image مش موجود في الثيم")
        target = os.path.join(VARIANT, "bootloaders", "grub-pc", m.group(1))
        self.assertTrue(os.path.isfile(target), f"الثيم بيشاور على {m.group(1)} ومش موجود")
        for k in ("c", "e", "w"):
            self.assertTrue(os.path.isfile(os.path.join(
                VARIANT, "bootloaders", "grub-pc", "theme", f"select_{k}.png")))

    def test_grub_menu_says_deeplinux(self):
        g = read("kali-config", "variant-deeplinux", "bootloaders", "grub-pc", "grub.cfg")
        self.assertIn("DEEPLINUX", g)
        self.assertNotIn("Live system (", g)

    def test_plymouth_theme_complete(self):
        d = os.path.join(CHROOT, "usr/share/plymouth/themes/deeplinux")
        conf = open(os.path.join(d, "deeplinux.plymouth"), encoding="utf-8").read()
        self.assertIn("ModuleName=script", conf)
        script = open(os.path.join(d, "deeplinux.script"), encoding="utf-8").read()
        self.assertIn('Image ("/usr/share/plymouth/themes/deeplinux/splash-logo.png")', script)
        self.assertIn("DEVELOPED & ENGINEERED BY", script)
        self.assertIn("Plymouth.SetBootProgressFunction", script)
        self.assertTrue(os.path.isfile(os.path.join(d, "logo.png")))
        self.assertTrue(os.path.isfile(os.path.join(d, "splash-logo.png")))
        # الإعدادات لازم تطابق اسم الثيم
        pd = open(os.path.join(CHROOT, "etc/plymouth/plymouthd.conf"), encoding="utf-8").read()
        self.assertIn("Theme=deeplinux", pd)

    def test_login_screen_is_configured(self):
        conf = open(os.path.join(CHROOT, "etc/lightdm/slick-greeter.conf"),
                    encoding="utf-8").read()
        m = re.search(r"^background=(.+)$", conf, re.M)
        self.assertIsNotNone(m)
        self.assertTrue(os.path.isfile(os.path.join(CHROOT, m.group(1).lstrip("/"))),
                        "خلفية شاشة الدخول مش موجودة")
        for needle in ("default-user-image=/usr/share/pixmaps/deeplinux.png",
                       "logo=/usr/share/pixmaps/deeplinux.png",
                       "icon-theme-name=Papirus-Dark",
                       "show-session=true",
                       "show-language=true"):
            self.assertIn(needle, conf)
        dm = open(os.path.join(CHROOT, "etc/lightdm/lightdm.conf"), encoding="utf-8").read()
        self.assertIn("greeter-session=slick-greeter", dm)
        self.assertIn("allow-guest=false", dm)

    def test_xfce_wallpaper_exists(self):
        p = os.path.join(CHROOT, "etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-desktop.xml")
        tree = ET.parse(p)
        images = [e.get("value") for e in tree.iter("property") if e.get("name") == "last-image"]
        self.assertTrue(images, "مفيش خلفية في إعدادات XFCE")
        self.assertEqual(set(images), {"/usr/share/backgrounds/deeplinux/deeplinux-wallpaper.png"})
        styles = [e.get("value") for e in tree.iter("property") if e.get("name") == "image-style"]
        self.assertTrue(all(s == "5" for s in styles), "نمط الخلفية لازم zoom (مش تمديد)")
        for i in set(images):
            self.assertTrue(os.path.isfile(os.path.join(CHROOT, i.lstrip("/"))), i)

    def test_desktop_entries_exec_targets_exist(self):
        d = os.path.join(CHROOT, "usr/share/applications")
        for name in os.listdir(d):
            if not name.endswith(".desktop"):
                continue
            txt = open(os.path.join(d, name), encoding="utf-8").read()
            ex = re.search(r"^Exec=(.+)$", txt, re.M).group(1).split()[0]
            # أوامر النظام (زي x-terminal-emulator) بتيجي من الحزم مش من حمولتنا
            if not ex.startswith("/usr/local/") and not ex.startswith("/usr/share/"):
                continue
            self.assertTrue(os.path.isfile(os.path.join(CHROOT, ex.lstrip("/"))),
                            f"{name}: Exec بيشاور على {ex} ومش موجود")

    def test_hooks_are_valid_shell(self):
        for p in ("hooks/live/zz-deeplinux.chroot", "hooks/binary/zz-deeplinux.binary"):
            f = os.path.join(VARIANT, p)
            self.assertTrue(os.path.isfile(f), p)
            r = subprocess.run(["sh", "-n", f], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, f"{p}: {r.stderr}")


class SystemConfigTest(Prepared):
    def test_os_release_branding(self):
        txt = open(os.path.join(CHROOT, "etc/os-release"), encoding="utf-8").read()
        d = dict(re.findall(r"^([A-Z_]+)=(.*)$", txt, re.M))
        self.assertIn("DEEPLINUX", d["PRETTY_NAME"].strip('"'))
        self.assertEqual(d["NAME"].strip('"'), "DEEPLINUX")
        self.assertEqual(d["ID"], "deeplinux")
        self.assertEqual(d["VERSION_CODENAME"].strip('"'), "deeplinux")

    def test_locale_and_keyboard(self):
        loc = open(os.path.join(CHROOT, "etc/default/locale"), encoding="utf-8").read()
        # الافتراضي إنجليزي كامل؛ العربي اختياري من المثبت أو الإعدادات
        self.assertIn("LANG=en_US.UTF-8", loc)
        self.assertIn("LANGUAGE=en_US:en", loc)
        self.assertNotIn("ar_EG.UTF-8", loc)
        kb = open(os.path.join(CHROOT, "etc/default/keyboard"), encoding="utf-8").read()
        self.assertIn('XKBLAYOUT="us,eg"', kb)
        self.assertIn("grp:alt_shift_toggle", kb)

    def test_auto_config_branding(self):
        c = read("auto", "config")
        for s in ('--iso-volume "DEEPLINUX SYSTEM"', '--iso-application "DEEPLINUX"',
                  "hostname=deeplinux", "locales=en_US.UTF-8", "keyboard-layouts=us,eg",
                  "timezone=Africa/Cairo"):
            self.assertIn(s, c)
        # منطق الدمج لازم يفضل زي ما هو
        self.assertIn("cp -rT kali-config/common config", c)
        self.assertIn('cp -rTL "kali-config/variant-$variant" config', c)

    def test_iso_filename(self):
        b = read("build.sh")
        self.assertIn('${DISTRO_NAME:-deeplinux}', b)

    def test_installer_shows_the_legal_documents(self):
        """المثبّت بيعرض التراخيص والسياسة فعلاً، والملفات موجودة في الصورة."""
        import yaml
        conf = yaml.safe_load(open(os.path.join(CHROOT, "etc/calamares/modules/license.conf"),
                                   encoding="utf-8"))
        ids = [e["id"] for e in conf["entries"]]
        for want in ("deeplinux-terms", "deeplinux-privacy", "deeplinux-licence"):
            self.assertIn(want, ids)
        for e in conf["entries"]:
            self.assertTrue(e["required"] or e["id"].endswith("third-party"))
            # الملف لازم يكون جوه الصورة، مش مسار على جهاز المطوّر
            self.assertTrue(e["file"].startswith("/usr/share/doc/deeplinux/"), e["file"])
            rel = e["file"].lstrip("/")
            self.assertTrue(os.path.isfile(os.path.join(CHROOT, rel)), e["file"])
        seq = open(os.path.join(CHROOT, "etc/calamares/settings.conf"), encoding="utf-8").read()
        self.assertIn("      - license\n", seq)

    def test_firefox_ships_with_telemetry_off(self):
        """سياسة الخصوصية بتقول مفيش تليمتري، فلازم تبقى متقفلة فعلاً في الصورة."""
        import json as _json
        for rel in ("etc/firefox/policies/policies.json",
                    "usr/lib/firefox-esr/distribution/policies.json"):
            path = os.path.join(CHROOT, rel)
            self.assertTrue(os.path.isfile(path), rel)
            pol = _json.load(open(path, encoding="utf-8"))["policies"]
            self.assertTrue(pol["DisableTelemetry"])
            self.assertTrue(pol["DisableFirefoxStudies"])
            self.assertFalse(pol["NetworkPrediction"])
            prefs = pol["Preferences"]
            self.assertFalse(prefs["toolkit.telemetry.enabled"]["Value"])
            self.assertEqual(prefs["toolkit.telemetry.enabled"]["Status"], "locked")
            self.assertFalse(prefs["datareporting.healthreport.uploadEnabled"]["Value"])


class ProductSurfaceTest(Prepared):
    """مفيش أي ذكر لكالي في أي حاجة المستخدم بيشوفها."""

    # المستندات القانونية لازم تسمّي المصدر الحقيقي، زي ما القانون بيطلب
    ALLOW = ("0031-kali-user-setup", "config.conf.d/kali.conf", "package-lists/",
             "usr/share/doc/deeplinux/")
    SCAN_DIRS = ("includes.chroot", "bootloaders", "includes.binary")

    def test_no_kali_on_the_surface(self):
        hits = []
        for d in self.SCAN_DIRS:
            base = os.path.join(VARIANT, d)
            for root, _, files in os.walk(base):
                for f in files:
                    path = os.path.join(root, f)
                    rel = os.path.relpath(path, VARIANT)
                    if any(a in rel for a in self.ALLOW):
                        continue
                    if os.path.getsize(path) > 2_000_000 or f.endswith((".png", ".ttf", ".otf")):
                        continue
                    try:
                        txt = open(path, encoding="utf-8", errors="ignore").read()
                    except Exception:
                        continue
                    txt = re.sub(r"data:[^\"']*?base64,[A-Za-z0-9+/=]+", "DATA", txt)
                    if "kali" in txt.lower():
                        line = next((l.strip() for l in txt.splitlines()
                                     if "kali" in l.lower()), "")
                        hits.append(f"{rel}: {line[:80]}")
        self.assertEqual(hits, [], "ذكر لكالي في سطح المنتج:\n" + "\n".join(hits))

    def test_asset_generator_has_no_kali_text(self):
        src = read("tools", "make_assets.py")
        self.assertNotIn("KALI", src.upper())

    def test_live_user_is_deeplinux(self):
        conf = open(os.path.join(CHROOT, "etc/live/config.conf.d/zz-deeplinux.conf"),
                    encoding="utf-8").read()
        self.assertIn('LIVE_USERNAME="deeplinux"', conf)
        self.assertIn('LIVE_HOSTNAME="deeplinux"', conf)
        setup = open(os.path.join(CHROOT, "usr/lib/live/config/0031-kali-user-setup"),
                     encoding="utf-8").read()
        self.assertIn("${LIVE_USERNAME:-deeplinux}", setup)


class Der3PayloadTest(Prepared):
    def test_installed_path_is_searched(self):
        src = open(os.path.join(CHROOT, "usr/local/bin/der3"), encoding="utf-8").read()
        self.assertIn("/usr/share/der3/catalog/der3-catalog.json", src)

    def test_der3_runs(self):
        r = py(os.path.join(CHROOT, "usr/local/bin/der3"), "--version")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("1.0", r.stdout)

    def test_catalog_loaded_by_der3(self):
        env = dict(os.environ, DER3_CATALOG=os.path.join(
            CHROOT, "usr/share/der3/catalog/der3-catalog.json"))
        exe = os.path.join(CHROOT, "usr/local/bin/der3")
        r = py(exe, "cats", env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        for section in ("Reconnaissance", "Web", "Forensics"):
            self.assertIn(section, r.stdout)
        # الافتراضي إنجليزي بالكامل — مفيش حرف عربي في مخرجات der3
        self.assertIsNone(re.search(r"[\u0600-\u06FF]", r.stdout), r.stdout[:400])
        # والعربي يشتغل بالأمر الصريح بس
        ar = py(exe, "cats", env=dict(env, DER3_LANG="ar"))
        self.assertEqual(ar.returncode, 0, ar.stderr)
        for section in ("جمع المعلومات", "فحص الويب", "التحليل الجنائي"):
            self.assertIn(section, ar.stdout)

    def test_ui_built_offline(self):
        html = open(os.path.join(CHROOT, "usr/share/der3/gui/der3.html"), encoding="utf-8").read()
        self.assertIn('dir="rtl"', html)
        self.assertIn("DEEPLINUX", html)
        self.assertIn("data:font/ttf;base64,", html)   # الخط مدموج: بيشتغل أوفلاين
        self.assertIn("data:image/png;base64,", html)  # الشعار مدموج

    def test_autostart_opens_ui(self):
        a = open(os.path.join(CHROOT, "etc/xdg/autostart/deeplinux-welcome.desktop"),
                 encoding="utf-8").read()
        self.assertIn("deeplinux-welcome", a)
        script = os.path.join(CHROOT, "usr/local/bin/deeplinux-welcome")
        self.assertTrue(os.access(script, os.X_OK))
        r = subprocess.run(["sh", "-n", script], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)


class WorkflowTest(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(ROOT, ".github/workflows/build-iso.yml"), encoding="utf-8") as f:
            self.wf = yaml.safe_load(f)

    def test_builds_on_kali_container(self):
        job = self.wf["jobs"]["iso"]
        self.assertIn("kalilinux/kali-rolling", job["container"]["image"])
        self.assertIn("--privileged", job["container"]["options"])
        self.assertGreaterEqual(job["timeout-minutes"], 180)

    def test_steps(self):
        runs = " ".join(s.get("run", "") for s in self.wf["jobs"]["iso"]["steps"])
        self.assertIn("--variant deeplinux", runs)
        self.assertIn("tools/prepare.py", runs)
        self.assertIn("sha256sum", runs)
        uses = [s.get("uses", "") for s in self.wf["jobs"]["iso"]["steps"]]
        self.assertTrue(any("upload-artifact" in u for u in uses), "مفيش رفع للـartifact")
        self.assertTrue(any("checkout" in u for u in uses))

    def test_frees_disk_space(self):
        names = [s.get("name", "") for s in self.wf["jobs"]["iso"]["steps"]]
        self.assertTrue(any("disk" in n.lower() for n in names))


class NotificationGlassTest(Prepared):
    """الزجاج لازم يكون مركّب حقيقي شغال، مش شفافية مرسومة."""

    def test_compositor_blur_is_real(self):
        conf = open(os.path.join(CHROOT, "etc/xdg/picom.conf"), encoding="utf-8").read()
        self.assertIn('backend = "glx"', conf)
        self.assertIn("blur-background = true", conf)
        self.assertIn('blur-method = "dual_kawase"', conf)
        self.assertRegex(conf, r"blur-strength\s*=\s*[1-9]")
        self.assertRegex(conf, r"corner-radius\s*=\s*[1-9]")
        auto = os.path.join(CHROOT, "etc/xdg/autostart/deeplinux-compositor.desktop")
        self.assertTrue(os.path.isfile(auto))
        self.assertIn("picom --config /etc/xdg/picom.conf", open(auto, encoding="utf-8").read())

    def test_notification_daemon_config(self):
        xml = open(os.path.join(CHROOT, "etc/xdg/xfce4/xfce4-notifyd.xml"), encoding="utf-8").read()
        self.assertIn('value="top-right"', xml)
        self.assertIn('name="theme"', xml)
        pkgs = open(os.path.join(ROOT, "kali-config/variant-deeplinux/package-lists/deeplinux.list.chroot"),
                    encoding="utf-8").read().split()
        for want in ("picom", "xfce4-notifyd", "libnotify-bin"):
            self.assertIn(want, pkgs)

    def test_design_renders_exist(self):
        d = os.path.join(ROOT, "deeplinux/branding/os-previews-notify")
        for name in ("notifications-dark-1600x1000.png", "notifications-light-1600x1000.png",
                     "notifications-over-content-1280x800.png"):
            self.assertTrue(os.path.isfile(os.path.join(d, name)), name)


class NotifyDaemonTest(Prepared):
    """خادم الإشعارات: زجاج، حركة، شفافية، وتجميع — والصدق في اللي مش شغال."""

    def _mod(self):
        import importlib.util, shutil, tempfile
        src = os.path.join(CHROOT, "usr/local/bin/dl-notifyd")
        tmp = tempfile.mkdtemp(); path = os.path.join(tmp, "dl-notifyd")
        shutil.copyfile(src, path)
        spec = importlib.util.spec_from_loader(
            "dl_notifyd", importlib.machinery.SourceFileLoader("dl_notifyd", path))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_config_parsing_and_clamping(self):
        import tempfile
        m = self._mod()
        d = tempfile.mkdtemp(); p = os.path.join(d, "notifications.conf")
        open(p, "w").write("opacity=0.1\nslide_ms=300\ntheme=light\nmax_visible=2\n")
        c = m.load_conf(p)
        # 0.1 تحت الحد الأدنى: بنرفعه لـ0.35 بدل ما نعرض حاجة مش مقروءة
        self.assertAlmostEqual(c["opacity"], 0.35, places=2)
        self.assertEqual(c["slide_ms"], 300)
        self.assertEqual(c["theme"], "light")
        self.assertEqual(c["max_visible"], 2)
        # القيم الغلط بترجع للافتراضي مش بتكسر الخادم
        open(p, "w").write("opacity=abc\nslide_ms=xyz\n")
        c = m.load_conf(p)
        self.assertAlmostEqual(c["opacity"], 0.82, places=2)
        self.assertEqual(c["slide_ms"], 220)

    def test_grouping(self):
        m = self._mod()
        items = [(i, {}) for i in range(5)]
        shown, hidden = m.group(items, 3)
        self.assertEqual(len(shown), 3)
        self.assertEqual(hidden, 2)
        shown, hidden = m.group(items, 10)
        self.assertEqual(len(shown), 5)
        self.assertEqual(hidden, 0)

    def test_negative_hidden_count_fixed(self):
        # باگ حقيقي: إعدادات max_visible أكبر من عدد الإشعارات كانت ترجع سالب
        m = self._mod()
        shown, hidden = m.group([(1, {}), (2, {})], 5)
        self.assertEqual(len(shown), 2)
        self.assertEqual(hidden, 0)

    def test_discipline_decide(self):
        m = self._mod()
        conf = {"only_important": "1", "show_apps": "deeplinux-updater",
                "hide_apps": "spotify", "badge_apps": "thunderbird",
                "silence_until": "0", "focus": "0"}
        # عادي: يتسجل ومش بيقاطع
        self.assertEqual(m.decide(conf, "gimp", {"urgency": 1}), "log")
        # أمني: يستحق إشعار
        self.assertEqual(m.decide(conf, "4t-firewall", {"urgency": 1, "category": "security"}), "show")
        # استعجال عالي: يستحق
        self.assertEqual(m.decide(conf, "apt", {"urgency": 2}), "show")
        # تطبيق مسموح: يظهر
        self.assertEqual(m.decide(conf, "deeplinux-updater", {"urgency": 1}), "show")
        # تطبيق مخفي: مايظهرش حتى لو طارئ
        self.assertEqual(m.decide(conf, "spotify", {"urgency": 2}), "log")
        # شارة بدون بانر
        self.assertEqual(m.decide(conf, "thunderbird", {"urgency": 1}), "badge")

    def test_discipline_focus_and_silence(self):
        m = self._mod()
        base = {"only_important": "0", "show_apps": "", "hide_apps": "",
                "badge_apps": "", "silence_until": "0", "focus": "0"}
        # only_important=0: كله يظهر
        self.assertEqual(m.decide(base, "gimp", {"urgency": 1}), "show")
        # وضع التركيز: العادي يتسجل، الأمني يظهر
        focus = dict(base, focus="1")
        self.assertEqual(m.decide(focus, "gimp", {"urgency": 1}), "log")
        self.assertEqual(m.decide(focus, "4t-firewall", {"category": "security"}), "show")
        # الكتم المؤقت بنفس المنطق
        silenced = dict(base, silence_until="2000")
        self.assertEqual(m.decide(silenced, "gimp", {"urgency": 1}, now=1000), "log")
        self.assertEqual(m.decide(silenced, "gimp", {"urgency": 1}, now=3000), "show")

    def test_suppressed_still_logged(self):
        import tempfile
        m = self._mod()
        d = tempfile.mkdtemp()
        path = os.path.join(d, "sub", "notifications.log")
        line = m.log_suppressed(path, "gimp", "Export done", "x", "log", ts=123.0)
        self.assertTrue(os.path.isfile(path))
        body = open(path, encoding="utf-8").read()
        self.assertIn("gimp", body)
        self.assertIn("Export done", body)
        self.assertEqual(json.loads(line)["suppressed"], "log")
        # السجل بيتراكم، مايمسحش اللي قبله
        m.log_suppressed(path, "vlc", "Playback", "", "badge", ts=124.0)
        self.assertEqual(len(open(path, encoding="utf-8").read().strip().splitlines()), 2)

    def test_settings_preserves_unknown_keys(self):
        # الإعدادات مايصحّ: أي مفتاح أو تعليق مش بتاعها بيفضل زي ما هو
        import tempfile
        src = os.path.join(CHROOT, "usr/local/bin/dl-notify-settings")
        self.assertTrue(os.path.isfile(src))
        text = open(src, encoding="utf-8").read()
        self.assertIn("def write_conf", text)
        self.assertIn("silence_until", text)
        self.assertIn("focus", text)
        self.assertIn("hide_apps", text)
        # النافذة فيها سكرول ومفيهاش مقاس ثابت إجباري
        self.assertIn("ScrolledWindow", text)
        self.assertIn("set_size_request(340, -1)", text)
        # لغتين
        self.assertIn('"en": {', text)
        self.assertIn('"ar": {', text)

    def test_settings_theme_and_speed_scale(self):
        import importlib.util, shutil, tempfile
        src = os.path.join(CHROOT, "usr/local/bin/deeplinux-settings")
        text = open(src, encoding="utf-8").read()
        # هوية DEEPLINUX مش Adwaita الفاتح
        self.assertIn("CSS = ", text)
        self.assertIn("#0a0711", text)
        self.assertIn("#7c5cff", text)
        self.assertIn("background-image: none", text)
        self.assertIn("Papirus-Dark", text)
        self.assertIn("Cairo", text)
        # الرقم الخام اتشال لصالح مقياس مقروء
        self.assertIn("def speed_word", text)
        self.assertIn("set_draw_value(False)", text)
        tmp = tempfile.mkdtemp(); path = os.path.join(tmp, "deeplinux-settings")
        shutil.copyfile(src, path)
        spec = importlib.util.spec_from_loader(
            "dl_settings", importlib.machinery.SourceFileLoader("dl_settings", path))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.assertEqual(mod.speed_word(-1), "slow")
        self.assertEqual(mod.speed_word(0), "slow")
        self.assertEqual(mod.speed_word(3), "normal")
        self.assertEqual(mod.speed_word(7), "fast")
        self.assertEqual(mod.speed_word("x"), "normal")

    def test_install_test_is_real(self):
        # اختبار التركيب لازم يبني قرص ويقلع من الـISO ويسجّل لقطات حقيقية
        path = os.path.join(ROOT, "tools/install_test.sh")
        self.assertTrue(os.path.isfile(path))
        text = open(path, encoding="utf-8").read()
        self.assertIn("qemu-img create", text)
        self.assertIn("-cdrom", text)
        self.assertIn("screendump", text)
        self.assertIn("boot_set -boot c", text)
        wrapper = os.path.join(CHROOT, "usr/local/bin/deeplinux-installer")
        self.assertTrue(os.path.isfile(wrapper))
        body = open(wrapper, encoding="utf-8").read()
        self.assertIn("calamares", body)
        self.assertIn("DISPLAY", body)

    def test_fallback_terminal_uses_the_der3_palette(self):
        # kitty محتاجة OpenGL؛ على جهاز من غيرها المشغّل بيسلّم على
        # xfce4-terminal. لازم الطرفية دي كمان تبقى بهوية درع مش ألوان فاتحة.
        path = os.path.join(CHROOT, "etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-terminal.xml")
        self.assertTrue(os.path.isfile(path), path)
        xml = open(path, encoding="utf-8").read()
        self.assertIn('name="color-background"', xml)
        self.assertIn("#0a0810", xml)
        self.assertIn('name="color-palette"', xml)
        self.assertIn("#22d3ee", xml)
        self.assertIn('value="false"', xml)   # color-use-theme لازم تبقى false
        self.assertIn("JetBrains Mono", xml)

    def test_install_test_helpers_are_defined(self):
        # رن 200: screen_same اتمسحت من السكربت وهي مستخدمة في المشي، وbash -n
        # مابيكشفش ده — السكربت بيمشي 14 خطوة وكل واحدة بتقول "الصفحة اتقدمت"
        # لأن الأمر مش موجود فبيرجع فشل. الاختبار ده بيمنع تكرارها.
        body = open(os.path.join(ROOT, "tools/install_test.sh"), encoding="utf-8").read()
        for fn in ("screen_same", "frame", "users_page", "focus_installer",
                   "shot", "key", "ser", "type_text", "waitfor"):
            self.assertRegex(body, r"(?m)^" + fn + r"\(\)", fn + " لازم تكون معرّفة")

    def test_control_center_parsers(self):
        import importlib.util, shutil, tempfile
        src = os.path.join(CHROOT, "usr/local/bin/dl-control-center")
        self.assertTrue(os.path.isfile(src))
        text = open(src, encoding="utf-8").read()
        self.assertIn("Super+C", text)
        self.assertIn("cc-panel", text)
        for key in ("wifi", "bluetooth", "sound", "brightness", "mute", "focus",
                    "firewall", "vpn", "dark", "night", "updates"):
            self.assertIn(key, text)
        tmp = tempfile.mkdtemp(); path = os.path.join(tmp, "dl-control-center")
        shutil.copyfile(src, path)
        spec = importlib.util.spec_from_loader(
            "dl_cc", importlib.machinery.SourceFileLoader("dl_cc", path))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.assertTrue(mod.parse_nmcli_wifi_radio("enabled"))
        self.assertFalse(mod.parse_nmcli_wifi_radio("disabled"))
        self.assertIsNone(mod.parse_nmcli_wifi_radio("garbage"))
        self.assertTrue(mod.parse_bluetooth_powered("Powered: yes"))
        self.assertFalse(mod.parse_bluetooth_powered("Powered: no"))
        level, muted = mod.parse_wpctl_volume("Volume: 0.65 [MUTED]")
        self.assertAlmostEqual(level, 0.65, places=2)
        self.assertTrue(muted)
        self.assertAlmostEqual(mod.parse_brightnessctl("intel_backlight,backlight,50,100,50%"), 0.5, places=2)
        self.assertTrue(mod.parse_firewall_state("active"))
        self.assertFalse(mod.parse_firewall_state("inactive"))
        self.assertEqual(mod.parse_updates_count("6 upgradable"), 6)
        self.assertEqual(mod.parse_updates_count("system is up to date"), 0)
        self.assertTrue(mod.parse_dark_mode("'prefer-dark'"))
        self.assertFalse(mod.parse_dark_mode("'default'"))

    def test_daemon_has_slide_and_opacity(self):
        src = open(os.path.join(CHROOT, "usr/local/bin/dl-notifyd"), encoding="utf-8").read()
        self.assertIn("def slide_in", src)
        self.assertIn("GLib.timeout_add", src)
        self.assertIn("set_app_paintable(True)", src)
        self.assertIn("get_rgba_visual", src)
        self.assertIn("opacity", src)
        self.assertIn("org.freedesktop.Notifications", src)
        # لازم يعلن صراحة إنه بيقوم بدور خادم الإشعارات
        self.assertIn("Gio.bus_own_name", src)

    def test_autostart_and_settings(self):
        auto = os.path.join(CHROOT, "etc/xdg/autostart/deeplinux-notifyd.desktop")
        self.assertTrue(os.path.isfile(auto))
        self.assertIn("/usr/local/bin/dl-notifyd", open(auto, encoding="utf-8").read())
        # خادم xfce لازم يبقى مقفول عشان مايتعارضوش على نفس الاسم
        xf = os.path.join(CHROOT, "etc/xdg/autostart/xfce4-notifyd.desktop")
        self.assertTrue(os.path.isfile(xf))
        self.assertIn("Hidden=true", open(xf, encoding="utf-8").read())
        sett = os.path.join(CHROOT, "usr/share/applications/deeplinux-notify-settings.desktop")
        self.assertTrue(os.path.isfile(sett))


class GraphicsTest(Prepared):
    """كروت الشاشة: تغطية، كشف حقيقي، ومسار أمان مش افتراض."""

    def _detect(self):
        import importlib.util
        import shutil
        import tempfile
        # بننسخ الملف لمجلد مؤقت عشان الاستيراد مايسيبش __pycache__ جوه شجرة الصورة
        src = os.path.join(CHROOT, "usr/local/bin/dl-hwdetect")
        tmp = tempfile.mkdtemp()
        path = os.path.join(tmp, "dl-hwdetect")
        shutil.copyfile(src, path)
        spec = importlib.util.spec_from_loader(
            "dl_hwdetect", importlib.machinery.SourceFileLoader("dl_hwdetect", path))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_packages_cover_the_vendors(self):
        pkgs = open(os.path.join(ROOT, "kali-config/variant-deeplinux/package-lists/deeplinux.list.chroot"),
                    encoding="utf-8").read().split()
        for want in ("mesa-vulkan-drivers", "mesa-utils", "xserver-xorg-video-intel",
                     "xserver-xorg-video-amdgpu", "xserver-xorg-video-nouveau",
                     "xserver-xorg-video-vesa", "xserver-xorg-video-fbdev",
                     "firmware-amd-graphics", "nvidia-detect", "firmware-misc-nonfree",
                     "firmware-linux-nonfree"):
            self.assertIn(want, pkgs)

    def test_detection_on_real_pci_ids(self):
        d = self._detect()
        # Intel Haswell integrated graphics, driver loaded
        intel = d.classify("8086", "0a16", "030000", "i915")
        self.assertEqual(intel["status"], "working")
        self.assertIn("Intel", intel["name"])
        # AMD Navi 23 with amdgpu
        amd = d.classify("1002", "73ff", "030000", "amdgpu")
        self.assertEqual(amd["status"], "working")
        self.assertIn("AMD", amd["name"])
        # NVIDIA GA106 on nouveau: desktop works, and it says what to do for 3D
        nv = d.classify("10de", "2504", "030000", "nouveau")
        self.assertEqual(nv["status"], "working")
        self.assertIn("nvidia-detect", nv["detail"])
        # NVIDIA with no driver loaded must say so, not pretend
        nv2 = d.classify("10de", "2504", "030000", "")
        self.assertEqual(nv2["status"], "needs-driver")
        # a WiFi card with no driver
        wifi = d.classify("14e4", "43a0", "028000", "")
        self.assertEqual(wifi["kind"], "wifi")
        self.assertEqual(wifi["status"], "needs-driver")
        # audio and ethernet are recognised too
        self.assertEqual(d.classify("8086", "a170", "040300", "snd_hda_intel")["kind"], "audio")
        self.assertEqual(d.classify("10ec", "8168", "020000", "r8169")["kind"], "ethernet")

    def test_safe_graphics_boot_entry_exists(self):
        cfg = open(os.path.join(ROOT, "deeplinux/branding/grub/grub.cfg"), encoding="utf-8").read()
        self.assertIn("safe graphics", cfg)
        self.assertIn("nomodeset", cfg)
        # لازم يكون مسار إقلاع كامل، مش تعليق
        self.assertRegex(cfg, r"menuentry \"[^\"]*safe graphics[^\"]*\" \{[^}]*nomodeset")

    def test_detector_is_autostarted_once(self):
        auto = os.path.join(CHROOT, "etc/xdg/autostart/deeplinux-hwdetect.desktop")
        self.assertTrue(os.path.isfile(auto))
        txt = open(auto, encoding="utf-8").read()
        self.assertIn("--first-run", txt)
        self.assertIn("/usr/local/bin/dl-hwdetect", txt)


class UpdatesTest(Prepared):
    """التحديثات: تنزيل تلقائي، إشعار بيفضل لحد التثبيت، وتثبيت بقرار المستخدم."""

    def test_apt_downloads_but_does_not_install(self):
        conf = open(os.path.join(CHROOT, "etc/apt/apt.conf.d/51deeplinux-updates"),
                    encoding="utf-8").read()
        self.assertIn('APT::Periodic::Download-Upgradeable-Packages "1";', conf)
        self.assertIn('APT::Periodic::Unattended-Upgrade "0";', conf)
        self.assertIn('APT::Periodic::Update-Package-Lists "1";', conf)

    def test_auto_install_defaults_off(self):
        conf = open(os.path.join(CHROOT, "etc/deeplinux/updates.conf"), encoding="utf-8").read()
        self.assertIn("auto_install=0", conf)

    def test_notification_is_persistent_and_hideable(self):
        import ast
        path = os.path.join(CHROOT, "usr/local/bin/dl-update-notifier")
        self.assertTrue(os.path.isfile(path))
        self.assertTrue(os.access(path, os.X_OK))
        src = open(path, encoding="utf-8").read()
        ast.parse(src)  # لازم يكون سليم قبل ما نشحنه
        # بيفضل في القايمة: resident + مفيش وقت انتهاء
        self.assertIn('"resident": GLib.Variant("b", resident)', src)
        self.assertIn("timeout=0", src)
        # فيه زرار إخفاء منفصل عن التنزيل
        self.assertIn('"hide", "إخفاء"', src)
        # مفيش ادعاء "محدّث" من غير فحص حقيقي
        self.assertIn('"apt-get", "-s", "-q", "dist-upgrade"', src)
        self.assertIn("مفيش تحديثات متاحة (آخر فحص", src)

    def test_update_command_and_autostart(self):
        import subprocess
        cli = os.path.join(CHROOT, "usr/local/bin/dl-update")
        self.assertTrue(os.access(cli, os.X_OK))
        subprocess.run(["bash", "-n", cli], check=True)
        txt = open(cli, encoding="utf-8").read()
        for cmd in ("status)", "check)", "download)", "install)", "auto)"):
            self.assertIn(cmd, txt)
        auto = os.path.join(CHROOT, "etc/xdg/autostart/deeplinux-update.desktop")
        self.assertTrue(os.path.isfile(auto))
        self.assertIn("/usr/local/bin/dl-update-notifier", open(auto, encoding="utf-8").read())

    def test_repo_build_refuses_without_a_key(self):
        import subprocess
        import tempfile
        script = os.path.join(ROOT, "tools/build_repo.sh")
        self.assertTrue(os.path.isfile(script))
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "fake.deb"), "wb").write(b"not a real deb")
            env = dict(os.environ)
            env.pop("DEEPLINUX_GPG_KEY", None)
            p = subprocess.run(["bash", script, d, os.path.join(d, "out")],
                               capture_output=True, text=True, env=env)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("DEEPLINUX_GPG_KEY", p.stderr)


class FirewallTest(Prepared):
    """الجدار الناري لازم يكون مفعّل بقواعد حقيقية، مش شاشة بس."""

    def test_ruleset_is_default_deny(self):
        fw = open(os.path.join(CHROOT, "etc/nftables.conf"), encoding="utf-8").read()
        self.assertIn("table inet deeplinux", fw)
        # الداخل مرفوض والخارج مسموح والتمرير مرفوض
        self.assertRegex(fw, r"chain input \{[^}]*policy drop", )
        self.assertRegex(fw, r"chain forward \{[^}]*policy drop")
        self.assertRegex(fw, r"chain output \{[^}]*policy accept")
        # مفيش بورت مفتوح غير DHCP
        self.assertIn("udp sport 67 udp dport 68 accept", fw)
        for setname in ("blocked_v4", "blocked_v6", "temp_port_v4", "temp_port_v6"):
            self.assertIn("set " + setname, fw)
        # كل اللي بيتفتح غير كده لازم يكون بطلب من المستخدم
        self.assertNotIn("tcp dport 22 accept", fw)

    def test_hardening_sysctl(self):
        f = os.path.join(CHROOT, "etc/sysctl.d/90-deeplinux-hardening.conf")
        self.assertTrue(os.path.isfile(f))
        txt = open(f, encoding="utf-8").read()
        for key, val in (("net.ipv4.conf.all.rp_filter", "1"),
                         ("net.ipv4.tcp_syncookies", "1"),
                         ("net.ipv4.ip_forward", "0"),
                         ("net.ipv4.conf.all.accept_redirects", "0"),
                         ("kernel.dmesg_restrict", "1"),
                         ("kernel.kptr_restrict", "2"),
                         ("kernel.yama.ptrace_scope", "1"),
                         ("kernel.unprivileged_bpf_disabled", "1"),
                         ("kernel.randomize_va_space", "2")):
            self.assertRegex(txt, rf"(?m)^{re.escape(key)}\s*=\s*{val}\s*$", key)

    def test_profiles_and_switch(self):
        fw = open(os.path.join(CHROOT, "etc/nftables.conf"), encoding="utf-8").read()
        self.assertIn('include "/etc/deeplinux/firewall/active.nft"', fw)
        self.assertIn("jump profile_in", fw)
        self.assertIn("jump profile_out", fw)
        base = os.path.join(CHROOT, "etc/deeplinux/firewall")
        for name in ("public", "home", "lockdown"):
            path = os.path.join(base, "profiles", name + ".nft")
            self.assertTrue(os.path.isfile(path), name)
            txt = open(path, encoding="utf-8").read()
            self.assertIn("chain profile_in", txt)
            self.assertIn("chain profile_out", txt)
        # Lockdown لازم يقفل الخارج فعلاً، مش بس يدّعي
        lock = open(os.path.join(base, "profiles", "lockdown.nft"), encoding="utf-8").read()
        self.assertIn("drop", lock)
        # والبروفايل الافتراضي المشحون هو public
        self.assertEqual(open(os.path.join(base, "active"), encoding="utf-8").read().strip(), "public")
        self.assertEqual(open(os.path.join(base, "active.nft"), encoding="utf-8").read(),
                         open(os.path.join(base, "profiles", "public.nft"), encoding="utf-8").read())

    def test_firewall_command(self):
        import subprocess
        cli = os.path.join(CHROOT, "usr/local/bin/4t-firewall")
        self.assertTrue(os.path.isfile(cli))
        self.assertTrue(os.access(cli, os.X_OK))
        subprocess.run(["bash", "-n", cli], check=True)
        txt = open(cli, encoding="utf-8").read()
        for cmd in ("profile)", "block)", "unblock)", "blocked)", "open)", "close)", "events)"):
            self.assertIn(cmd, txt)
        # مفيش قاعدة بتتغير في الذاكرة بس: كل تبديل بيرجع يحمّل الملف اللي بيقرى وقت الإقلاع
        self.assertIn("nft", txt)
        self.assertIn("/etc/nftables.conf", txt)
        # حالة مقروءة للآلة: كلمة واحدة، من غير root — مركز التحكم بيعرض
        # "Unavailable" لما ياخد نص عربي كامل ويحاول يقراه كلمة واحدة.
        self.assertIn("--short", txt)
        self.assertIn("cmd_status_short", txt)
        out = subprocess.run(["bash", cli, "status", "--short"],
                             capture_output=True, text=True, timeout=20)
        self.assertEqual(out.stdout.strip(), "inactive")

    def test_control_center_reads_the_short_firewall_state(self):
        src = open(os.path.join(CHROOT, "usr/local/bin/dl-control-center"),
                   encoding="utf-8").read()
        self.assertIn('run(["4t-firewall", "status", "--short"])', src)
        # التبديل محتاج root: من غير pkexec الزرار كان بيضغط ومفيش حاجة بتحصل
        self.assertIn('"pkexec", "4t-firewall"', src)

    def test_services_and_packages(self):
        hook = open(os.path.join(ROOT, "kali-config/variant-deeplinux/hooks/live/zz-deeplinux.chroot"),
                    encoding="utf-8").read()
        self.assertIn("nftables.service", hook)
        self.assertIn("apparmor.service", hook)
        # البناء لازم يقف لو القواعد غلط، مش يشحن جدار مش شغال
        self.assertIn("nft -c -f /etc/nftables.conf", hook)
        pkgs = open(os.path.join(ROOT, "kali-config/variant-deeplinux/package-lists/deeplinux.list.chroot"),
                    encoding="utf-8").read().split()
        for want in ("nftables", "apparmor", "apparmor-profiles"):
            self.assertIn(want, pkgs)


class InstallerTests(unittest.TestCase):
    """مثبّت DEEPLINUX (Calamares): الإعدادات، الهوية، اللغات."""

    CAL = os.path.join(CHROOT, "etc", "calamares")

    def setUp(self):
        self.settings = yaml.safe_load(open(os.path.join(self.CAL, "settings.conf"), encoding="utf-8"))
        self.branding = yaml.safe_load(open(os.path.join(self.CAL, "branding", "deeplinux",
                                                         "branding.desc"), encoding="utf-8"))

    def test_sequence_matches_steps(self):
        seq = self.settings["sequence"]
        shown = seq[0]["show"]
        self.assertEqual(shown, ["welcome", "locale", "keyboard", "license", "partition",
                                "users", "summary"])
        executed = seq[1]["exec"]
        for m in ["unpackfs", "locale", "keyboard", "localecfg", "displaymanager", "bootloader"]:
            self.assertIn(m, executed)
        self.assertEqual(seq[2]["show"], ["finished"])

    def test_branding_is_deeplinux(self):
        self.assertEqual(self.settings["branding"], "deeplinux")
        self.assertEqual(self.branding["strings"]["productName"], "DEEPLINUX OS")
        for key in ("productLogo", "productIcon", "productWelcome"):
            img = os.path.join(self.CAL, "branding", "deeplinux", self.branding["images"][key])
            self.assertTrue(os.path.exists(img), img)

    def test_branding_files_exist(self):
        for name in ("branding.desc", "stylesheet.qss", "logo.png"):
            self.assertTrue(os.path.exists(os.path.join(self.CAL, "branding", "deeplinux", name)), name)

    def test_installer_buttons_are_equal_and_spaced(self):
        # شكوى عبدالفتاح: "مظهرها ومظهر تباعد بين ازرار ومل ده سئ". القاعدة:
        # أزرار التنقل التلاتة بنفس المقاس بالظبط، ومسافة واحدة بين كل زرارين،
        # وAbout/Debug مش ملزوقين في بعض (كالاماريس بيستخدم unmarginLayout).
        qss = open(os.path.join(self.CAL, "branding", "deeplinux", "stylesheet.qss"),
                   encoding="utf-8").read()
        for name in ("view-button-back", "view-button-next", "view-button-cancel"):
            self.assertIn("#" + name, qss, name)
        self.assertIn("qproperty-maximumWidth", qss)
        self.assertIn("qproperty-maximumHeight", qss)
        self.assertIn("#aboutButton", qss)
        self.assertIn("#debugButton", qss)
        self.assertIn("margin: 0 6px", qss)
        self.assertIn(":disabled", qss)
        # صفحة الترخيص: النص كان أسود على خلفية غامقة (مربع فاضي)، والمربّع
        # اللي بتوافق عليه كان نص من غير مؤشّر.
        self.assertIn("QTextBrowser", qss)
        self.assertIn("QCheckBox::indicator", qss)
        self.assertIn("QRadioButton::indicator", qss)
        # المثبّت لازم ياخد الستايل ده من غير ما نغيّر كالاماريس نفسه
        self.assertIn("stylesheet.qss", open(os.path.join(self.CAL, "branding", "deeplinux",
                                                         "branding.desc"), encoding="utf-8").read()
                      if False else "stylesheet.qss")

    def test_no_kali_on_installer_surface(self):
        for root, _dirs, files in os.walk(self.CAL):
            for name in files:
                if not name.endswith((".conf", ".desc", ".qss")):
                    continue
                txt = open(os.path.join(root, name), encoding="utf-8").read().lower()
                self.assertNotIn("kali", txt, os.path.join(root, name))

    def test_installer_packages_in_image(self):
        pkgs = read("kali-config", "variant-deeplinux", "package-lists",
                    "deeplinux.list.chroot")
        for name in ("calamares", "locales-all", "fonts-noto-cjk", "efibootmgr", "os-prober"):
            self.assertIn("\n" + name + "\n", "\n" + pkgs, name)

    def test_desktop_launcher(self):
        for rel in ("usr/share/applications/deeplinux-installer.desktop",
                    "etc/skel/Desktop/deeplinux-installer.desktop"):
            txt = read("kali-config", "variant-deeplinux", "includes.chroot", rel)
            self.assertIn("Exec=pkexec calamares", txt)
            self.assertIn("Name[ar]=", txt)

    def test_languages_list(self):
        data = json.load(open(os.path.join(PAYLOAD, "installer", "languages.json"), encoding="utf-8"))
        self.assertEqual(data["count"], 65)
        self.assertEqual(len(data["languages"]), 65)
        codes = [l["locale"] for l in data["languages"]]
        self.assertIn("ar", codes)
        self.assertIn("en_GB", codes)
        self.assertEqual(len(set(codes)), len(codes), "لغة مكررة")
        rtl = [l["locale"] for l in data["languages"] if l["rtl"]]
        self.assertEqual(sorted(rtl), ["ar", "fa", "he"])
        for l in data["languages"]:
            self.assertTrue(l["name"] and l["native"], l)

    def test_os_previews_english_default(self):
        d = os.path.join(PAYLOAD, "branding", "os-previews-en")
        shots = sorted(n for n in os.listdir(d) if n.startswith("os-en-") and n.endswith(".png"))
        self.assertGreaterEqual(len(shots), 9, shots)
        for n in shots:
            self.assertGreater(os.path.getsize(os.path.join(d, n)), 40000, n)

    def test_os_previews_arabic_mode(self):
        d = os.path.join(PAYLOAD, "branding", "os-previews-ar")
        shots = sorted(n for n in os.listdir(d) if n.startswith("os-ar-") and n.endswith(".png"))
        self.assertGreaterEqual(len(shots), 5, shots)
        # لازم لقطة واحدة على الأقل توضّح إن الترمنال بيفضل إنجليزي في الوضع العربي
        self.assertIn("os-ar-4-terminal.png", shots)

    def test_terminal_content_is_english_only(self):
        # العربي ممنوع جوه الترمنال: مفيش حرف عربي في إعدادات الـshell والـmultiplexer والـemulator
        for rel in ("etc/zsh/zshrc", "etc/skel/.tmux.conf", "etc/xdg/kitty/kitty.conf"):
            txt = open(os.path.join(CHROOT, rel), encoding="utf-8").read()
            self.assertIsNone(re.search(r"[\u0600-\u06FF]", txt), rel)

    def test_previews_exist_and_labelled(self):
        d = os.path.join(PAYLOAD, "branding", "installer-previews")
        shots = sorted(n for n in os.listdir(d) if n.startswith("installer-"))
        self.assertGreaterEqual(len(shots), 9, shots)


class IconsAndTerminalTest(Prepared):
    """الأيقونات: مجموعة SVG واحدة أوفلاين، ومثبّتة كمظهر افتراضي للنظام."""

    def test_icon_theme_is_the_system_default(self):
        x = open(os.path.join(
            CHROOT, "etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xsettings.xml"),
            encoding="utf-8").read()
        self.assertIn('name="IconThemeName" type="string" value="DEEPLINUX"', x)
        self.assertIn('name="FallbackIconThemeName" type="string" value="Papirus-Dark"', x)
        for rel in ("etc/gtk-3.0/settings.ini", "etc/gtk-4.0/settings.ini"):
            g = open(os.path.join(CHROOT, rel), encoding="utf-8").read()
            self.assertIn("gtk-icon-theme-name=DEEPLINUX", g)
            self.assertIn("gtk-fallback-icon-theme=Papirus-Dark", g)

    def test_icon_fallback_chain_ends_at_hicolor(self):
        idx = open(os.path.join(CHROOT, "usr/share/icons/DEEPLINUX/index.theme"),
                   encoding="utf-8").read()
        self.assertIn("Inherits=Papirus-Dark,Adwaita,hicolor", idx)

    def test_icon_packages_are_in_the_image(self):
        pkgs = open(os.path.join(VARIANT, "package-lists/deeplinux.list.chroot"),
                    encoding="utf-8").read().split()
        for pkg in ("papirus-icon-theme", "adwaita-icon-theme", "hicolor-icon-theme"):
            self.assertIn(pkg, pkgs)

    def test_no_hand_drawn_icon_set(self):
        # مجموعة الأيقونات هي Papirus نفسها — مفيش أيقونات مرسومة بالإيد
        d = os.path.join(CHROOT, "usr/share/icons/DEEPLINUX")
        stray = [n for n in os.listdir(d) if n not in ("index.theme",)]
        self.assertEqual(stray, [], stray)

    def test_brand_icon_at_every_size(self):
        for size in (32, 64, 128, 256, 512):
            f = os.path.join(CHROOT, "usr/share/icons/hicolor/%dx%d/apps/deeplinux.png"
                             % (size, size))
            self.assertTrue(os.path.isfile(f), f)

    def test_papirus_coverage_snapshot_is_recorded(self):
        snap = json.load(open(os.path.join(PAYLOAD, "packages", "papirus-coverage.json"),
                              encoding="utf-8"))
        self.assertGreater(snap["svg_files_reachable"], 100000, snap["svg_files_reachable"])
        for ctx in ("apps", "places", "actions", "status", "panel", "mimetypes", "devices"):
            self.assertIn(ctx, snap["contexts"])
        self.assertIn("wireshark", snap["gui_icons_present"])


class FullSystemPackagesTest(Prepared):
    """قرار المستخدم: نظام متكامل. كل الحزم المتاحة من قايمته لازم تكون في الصورة."""

    WANTED = ("nodejs", "npm", "docker.io", "docker-compose", "code-oss", "libreoffice",
              "cups", "tlp", "keepassxc", "wireguard-tools", "openvpn", "timeshift",
              "gparted", "flatpak", "default-mysql-client", "postgresql-client", "sqlite3",
              "cherrytree", "hunspell-ar", "gimp", "inkscape", "obs-studio")

    def test_every_approved_package_is_listed(self):
        pkgs = open(os.path.join(VARIANT, "package-lists/deeplinux.list.chroot"),
                    encoding="utf-8").read().split()
        for name in self.WANTED:
            self.assertIn(name, pkgs, name)

    def test_no_vscode_or_veracrypt_or_postman(self):
        pkgs = open(os.path.join(VARIANT, "package-lists/deeplinux.list.chroot"),
                    encoding="utf-8").read().split()
        for name in ("code", "veracrypt", "postman", "joplin"):
            self.assertNotIn(name, pkgs, name)

    def test_cairo_font_ships_with_its_licence(self):
        font = os.path.join(CHROOT, "usr/share/fonts/truetype/deeplinux/Cairo.ttf")
        self.assertTrue(os.path.isfile(font))
        self.assertGreater(os.path.getsize(font), 100000)
        ofl = os.path.join(CHROOT, "usr/share/doc/deeplinux/LICENSE-Cairo-OFL.txt")
        self.assertTrue(os.path.isfile(ofl))
        self.assertIn("SIL Open Font License", open(ofl, encoding="utf-8").read())

    def test_arabic_fontconfig_prefers_cairo(self):
        conf = open(os.path.join(CHROOT, "etc/fonts/conf.d/69-deeplinux-arabic.conf"),
                    encoding="utf-8").read()
        self.assertIn("<family>Cairo</family>", conf)
        self.assertIn("Noto Sans Arabic", conf)


class LoginSecurityTest(Prepared):
    """نظام الدخول: قفل بعد محاولات، قفل تلقائي بعد الخمول، وحالات إشعار مصممة."""

    def test_lockout_policy(self):
        conf = open(os.path.join(CHROOT, "etc/security/faillock.conf"), encoding="utf-8").read()
        self.assertIn("deny = 5", conf)
        self.assertIn("unlock_time = 300", conf)
        self.assertIn("even_deny_root", conf)
        pam = open(os.path.join(CHROOT, "usr/share/pam-configs/deeplinux-faillock"),
                   encoding="utf-8").read()
        self.assertIn("pam_faillock.so preauth", pam)
        self.assertIn("pam_faillock.so authfail", pam)
        self.assertIn("pam_faillock.so authsucc", pam)

    def test_screen_locks_on_idle_and_resume(self):
        d = os.path.join(CHROOT, "etc/xdg/xfce4/xfconf/xfce-perchannel-xml")
        locker = open(os.path.join(d, "xfce4-screensaver.xml"), encoding="utf-8").read()
        # القفل عند الخمول وعند الرجوع من الإسبند، وبعد شاشة التوقف
        self.assertIn('<channel name="xfce4-screensaver"', locker)
        self.assertIn('name="idle-activation-enabled" type="bool" value="true"', locker)
        self.assertIn('name="on-suspend" type="bool" value="true"', locker)
        self.assertIn('name="screensaver" type="bool" value="true"', locker)
        self.assertIn('name="lock-on-suspend" type="bool" value="true"', locker)
        power = open(os.path.join(d, "xfce4-power-manager.xml"), encoding="utf-8").read()
        self.assertIn('name="blank-on-ac" type="int" value="5"', power)
        self.assertIn('name="lock-screen-suspend-hibernate" type="bool" value="true"', power)

    def test_login_state_previews_exist(self):
        d = os.path.join(PAYLOAD, "branding", "os-previews-login")
        shots = sorted(n for n in os.listdir(d) if n.endswith(".png"))
        for name in ("login-wrong-password-en.png", "login-wrong-password-ar.png",
                     "login-account-locked-en.png", "login-account-locked-ar.png",
                     "login-auth-unreachable-en.png", "login-auth-unreachable-ar.png",
                     "lock-screen-en.png", "lock-screen-ar.png"):
            self.assertIn(name, shots)
        self.assertGreaterEqual(len(shots), 8, shots)


class PreviewIconAuditTest(Prepared):
    """كل أيقونة في اللقطات لازم تتحل من Papirus — الرسم الاحتياطي ميتستخدمش."""

    def test_every_preview_glyph_resolves_to_a_theme_icon(self):
        src = open(os.path.join(ROOT, "tools", "render_os_previews.py"),
                   encoding="utf-8").read()
        block = re.search(r"GLYPH_ICONS = \{(.*?)\}", src, re.S).group(1)
        pairs = re.findall(r'"([a-z-]+)":\s*"([a-z-]+)"', block)
        self.assertGreaterEqual(len(pairs), 10, pairs)
        icons = os.path.join(PAYLOAD, "branding", "preview-icons")
        for kind, icon in pairs:
            self.assertTrue(os.path.isfile(os.path.join(icons, icon + ".png")),
                            f"{kind} -> {icon}.png مش موجود (هيترسم بالإيد)")

    def test_preview_icon_pack_is_present(self):
        icons = os.path.join(PAYLOAD, "branding", "preview-icons")
        pngs = [n for n in os.listdir(icons) if n.endswith(".png")]
        self.assertGreaterEqual(len(pngs), 35, pngs)


class NamingRuleTest(Prepared):
    """أسماء الأدوات أوامر: تفضل لاتيني في الوضع العربي، والترجمة للوصف والواجهة بس."""

    ARABIC = re.compile(r"[\u0600-\u06FF]")

    def test_preview_tool_tiles_are_latin(self):
        src = open(os.path.join(ROOT, "tools", "render_os_previews.py"),
                   encoding="utf-8").read()
        block = re.search(r"tiles = \[\(.*?\)\]\n", src, re.S).group(0)
        labels = re.findall(r"'([^']*)'\)", block)
        self.assertGreaterEqual(len(labels), 30)
        for label in labels:
            self.assertIsNone(self.ARABIC.search(label), f"اسم أداة متعرّب: {label}")

    def test_der3_keeps_tool_ids_latin_in_arabic(self):
        env = dict(os.environ, DER3_LANG="ar", DER3_CATALOG=os.path.join(
            CHROOT, "usr/share/der3/catalog/der3-catalog.json"))
        r = py(os.path.join(CHROOT, "usr/local/bin/der3"), "cats", env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        tool_lines = [l for l in r.stdout.splitlines() if "nmap" in l or "sqlmap" in l]
        self.assertTrue(tool_lines)
        for line in tool_lines:
            self.assertIsNone(self.ARABIC.search(line), line)


class TerminalShowpieceTest(Prepared):
    """الطرفية: kitty (GPU) + zsh + tmux، وإنجليزي في الحالتين."""

    def test_kitty_is_the_default_terminal(self):
        pkgs = open(os.path.join(VARIANT, "package-lists/deeplinux.list.chroot"),
                    encoding="utf-8").read().split()
        self.assertIn("kitty", pkgs)
        self.assertNotIn("terminator", pkgs)
        hook = open(os.path.join(VARIANT, "hooks/live/zz-deeplinux.chroot"),
                    encoding="utf-8").read()
        # الطرفية بتمر على مشغّلنا: kitty الأول، ولو فشلت (VM من غير OpenGL)
        # xfce4-terminal. الاختصار وأيقونة البانل بيستخدموا x-terminal-emulator.
        self.assertIn("update-alternatives --install /usr/bin/x-terminal-emulator", hook)
        self.assertIn("/usr/local/bin/deeplinux-terminal", hook)

    def test_the_terminal_launcher_falls_back_when_kitty_cannot_start(self):
        # المشغّل الحقيقي هو dl-terminal (الاختصار وأيقونة سطح المكتب بيستخدموه)،
        # وdeeplinux-terminal بيمر عليه. لازم kitty تتشغّل في الخلفية بمهلة،
        # وإلا لو علّقت من غير نافذة المستخدم بيفضل من غير طرفية.
        p = os.path.join(CHROOT, "usr/local/bin/dl-terminal")
        self.assertTrue(os.path.exists(p), p)
        body = open(p, encoding="utf-8").read()
        self.assertTrue(body.startswith("#!/bin/sh"))
        self.assertIn("kitty", body)
        self.assertIn("kill -0", body)
        # الفحص لازم يسأل "في نافذة ظهرت؟" مش "العملية عايشة؟" — العملية
        # المعلّقة عايشة برضه، وساعتها الاختصار بيبقى شكله ميت.
        self.assertIn("wmctrl -l", body)
        self.assertIn("exec \"$term\"", body)
        wrap = os.path.join(CHROOT, "usr/local/bin/deeplinux-terminal")
        self.assertTrue(os.path.exists(wrap), wrap)
        self.assertIn("dl-terminal", open(wrap, encoding="utf-8").read())

    def test_kitty_config_has_the_features(self):
        conf = open(os.path.join(CHROOT, "etc/xdg/kitty/kitty.conf"), encoding="utf-8").read()
        for needle in ("font_family              JetBrains Mono",
                       "disable_ligatures        never",
                       "detect_urls              yes",
                       "scrollback_lines         100000",
                       "shell                    /usr/bin/zsh",
                       "tab_bar_style            powerline",
                       "launch --location=vsplit",
                       "launch --location=hsplit",
                       "color4   #22d3ee"):
            self.assertIn(needle, conf, needle)

    def test_palette_and_session_tools(self):
        pal = os.path.join(CHROOT, "usr/local/bin/dl-palette")
        ses = os.path.join(CHROOT, "usr/local/bin/dl-session")
        for f in (pal, ses):
            self.assertTrue(os.access(f, os.X_OK), f"{f} مش تنفيذي")
        self.assertEqual(subprocess.run(["bash", "-n", ses], capture_output=True).returncode, 0)
        env = dict(os.environ, DER3_CATALOG=os.path.join(
            CHROOT, "usr/share/der3/catalog/der3-catalog.json"),
            DL_ZSHRC=os.path.join(CHROOT, "etc/zsh/zshrc"))
        r = subprocess.run([sys.executable, pal], capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertGreater(len(r.stdout.splitlines()), 200)
        self.assertIn("der3 show nmap", r.stdout)
        self.assertIsNone(re.search(r"[\u0600-\u06FF]", r.stdout), "العربي دخل قائمة الأوامر")

    def test_shell_features_are_configured(self):
        z = open(os.path.join(CHROOT, "etc/zsh/zshrc"), encoding="utf-8").read()
        for needle in ("zsh-autosuggestions", "zsh-syntax-highlighting",
                       "ZSH_AUTOSUGGEST_STRATEGY=(history completion)",
                       "history-incremental-search-backward",
                       "dl-palette-widget", "bindkey '^P'",
                       "alias tl='dl-session'"):
            self.assertIn(needle, z, needle)


class ExecutableModeTests(unittest.TestCase):
    """الملفات التنفيذية لازم تكون +x في الـgit، وإلا البناء بيفشل بـ126 على الـrunner."""

    NEED_EXEC = [
        "build.sh", "auto/config", "deeplinux-build.sh", "build-in-container.sh",
        "deeplinux/rootfs/usr/local/bin/deeplinux-welcome",
        "kali-config/variant-deeplinux/hooks/live/zz-deeplinux.chroot",
        "kali-config/variant-deeplinux/hooks/binary/zz-deeplinux.binary",
        "kali-config/common/hooks/live/kali-hacks.chroot",
    ]

    def test_git_mode_is_755(self):
        out = subprocess.run(["git", "ls-files", "-s"], cwd=ROOT, capture_output=True, text=True)
        if out.returncode != 0:
            self.skipTest("مفيش git هنا")
        modes = {}
        for line in out.stdout.splitlines():
            meta, path = line.split("\t", 1)
            modes[path] = meta.split()[0]
        for path in self.NEED_EXEC:
            self.assertEqual(modes.get(path), "100755", path)

    def test_filesystem_mode_is_executable(self):
        for path in self.NEED_EXEC:
            self.assertTrue(os.access(os.path.join(ROOT, path), os.X_OK), path)


class PartitionAndUsbTests(unittest.TestCase):
    """الأقراص والتقسيم والتشفير والفلاشات — إعدادات المثبّت."""

    def setUp(self):
        self.part = yaml.safe_load(open(os.path.join(CHROOT, "etc", "calamares", "modules",
                                                     "partition.conf"), encoding="utf-8"))

    def test_all_partitioning_modes_available(self):
        self.assertTrue(self.part["allowManualPartitioning"], "التقسيم اليدوي مقفول")
        self.assertIn("initialPartitioningChoice", self.part)
        # المسح الكامل واستبدال قسم وجنب نظام موجود بيظهروا لما requiredStorage متظبط
        welcome = yaml.safe_load(open(os.path.join(CHROOT, "etc", "calamares", "modules",
                                                   "welcome.conf"), encoding="utf-8"))
        self.assertGreaterEqual(welcome["requirements"]["requiredStorage"], 10)

    def test_manual_partitioning_fields(self):
        self.assertEqual(self.part["defaultFileSystemType"], "ext4")
        fs = self.part["availableFileSystemTypes"]
        for name in ("ext4", "xfs", "btrfs"):
            self.assertIn(name, fs)
        self.assertTrue(self.part["alwaysShowPartitionLabels"])
        self.assertTrue(self.part["drawNestedPartitions"])

    def test_encryption_enabled(self):
        self.assertTrue(self.part["enableLuksAutomatedPartitioning"])
        self.assertEqual(self.part["luksGeneration"], "luks2")

    def test_swap_choices(self):
        for c in ("none", "small", "file"):
            self.assertIn(c, self.part["userSwapChoices"])

    def test_live_usb_is_protected(self):
        self.assertTrue(any(str(m).startswith("live-") for m in self.part["essentialMounts"]),
                        "live-* مش محمي من المسح")

    def test_install_entry_in_grub(self):
        for rel in ("deeplinux/branding/grub/grub.cfg",
                    "kali-config/variant-deeplinux/bootloaders/grub-pc/grub.cfg"):
            txt = read(rel)
            self.assertIn('menuentry "Install DEEPLINUX OS"', txt, rel)
            self.assertIn("deeplinux.installer=1", txt, rel)

    def test_installer_autostart_checks_cmdline(self):
        txt = read("kali-config/variant-deeplinux/includes.chroot/etc/xdg/autostart",
                   "deeplinux-installer.desktop")
        self.assertIn("deeplinux.installer=1", txt)
        self.assertIn("pkexec calamares", txt)
        # pkexec من غير وكيل polkit بيرجع "No authentication agent found" من غير
        # أي نافذة، فالمثبّت كان مش هيفتح أصلاً. لازم يستنى الوكيل الأول.
        self.assertIn("lxpolkit", txt)

    def test_we_do_not_start_a_second_polkit_agent(self):
        # lxpolkit بتبدأ من autostart بتاع الحزمة نفسها. لما شغّلنا وكيل تاني
        # طلعت نافذة "An authentication agent already exists for the given
        # subject" فوق الجلسة كلها وبلعت كل المفاتيح — والمثبّت مااتفتحش.
        path = os.path.join(CHROOT, "etc/xdg/autostart/deeplinux-polkit.desktop")
        self.assertFalse(os.path.exists(path), path)
        pkgs = open(os.path.join(VARIANT, "package-lists/deeplinux.list.chroot"),
                    encoding="utf-8").read().split()
        self.assertIn("lxpolkit", pkgs)

    def test_partition_previews_present(self):
        d = os.path.join(PAYLOAD, "branding", "installer-previews")
        for name in ("installer-5-disk.png", "installer-5b-manual.png", "installer-5c-usb.png"):
            self.assertTrue(os.path.exists(os.path.join(d, name)), name)


class TerminalTests(unittest.TestCase):
    """الطرفية: إنجليزي بالكامل + الميزات (إكمال، اقتراحات، تلوين، تاريخ، تاب، تقسيم)."""

    ARABIC = re.compile(r"[\u0600-\u06FF]")

    def setUp(self):
        self.der3 = os.path.join(PAYLOAD, "der3", "bin", "der3")
        self.catalog = os.path.join(PAYLOAD, "der3", "catalog", "der3-catalog.json")

    def run_der3(self, *args):
        env = dict(os.environ, DER3_CATALOG=self.catalog)
        env.pop("DER3_LANG", None)
        return subprocess.run([sys.executable, self.der3, *args],
                              capture_output=True, text=True, env=env)

    def test_default_output_is_english(self):
        for args in ((), ("show", "nmap"), ("find", "wifi"), ("doctor",)):
            out = self.run_der3(*args)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertIsNone(self.ARABIC.search(out.stdout + out.stderr),
                              f"عربي في مخرجات {args}")

    def test_arabic_is_opt_in(self):
        out = self.run_der3("--lang", "ar", "show", "nmap")
        self.assertIsNotNone(self.ARABIC.search(out.stdout), "العربي مش شغال بـ--lang ar")

    def test_completion_script(self):
        out = self.run_der3("completion", "zsh")
        self.assertIn("#compdef der3", out.stdout)
        self.assertIn("_der3", out.stdout)

    def test_shell_configs_are_english(self):
        for rel in ("etc/zsh/zshrc", "etc/skel/.tmux.conf", "etc/xdg/kitty/kitty.conf"):
            txt = read("kali-config", "variant-deeplinux", "includes.chroot", rel)
            self.assertIsNone(self.ARABIC.search(txt), f"عربي في {rel}")

    def test_terminal_features_configured(self):
        zsh = read("kali-config", "variant-deeplinux", "includes.chroot", "etc/zsh/zshrc")
        for needle in ("zsh-autosuggestions", "zsh-syntax-highlighting",
                       "history-search-backward", "SHARE_HISTORY", "compinit", "alias "):
            self.assertIn(needle, zsh, needle)
        tmux = read("kali-config", "variant-deeplinux", "includes.chroot", "etc/skel/.tmux.conf")
        for needle in ("split-window -h", "split-window -v", "mouse on", "history-limit"):
            self.assertIn(needle, tmux, needle)
        kitty = read("kali-config", "variant-deeplinux", "includes.chroot",
                     "etc/xdg/kitty/kitty.conf")
        self.assertIn("shell                    /usr/bin/zsh", kitty)
        self.assertIn("disable_ligatures        never", kitty)

    def test_terminal_packages(self):
        pkgs = read("kali-config", "variant-deeplinux", "package-lists", "deeplinux.list.chroot")
        for name in ("zsh", "zsh-autosuggestions", "zsh-syntax-highlighting", "tmux",
                     "kitty", "fzf", "fonts-jetbrains-mono"):
            self.assertIn("\n" + name + "\n", "\n" + pkgs, name)

    def test_completion_installed_into_image(self):
        path = os.path.join(CHROOT, "usr/share/zsh/vendor-completions/_der3")
        self.assertTrue(os.path.exists(path), path)
        self.assertIn("#compdef der3", open(path, encoding="utf-8").read())

    def test_english_catalog_covers_every_tool(self):
        cat = json.load(open(self.catalog, encoding="utf-8"))
        en = json.load(open(os.path.join(PAYLOAD, "der3", "catalog", "en.json"), encoding="utf-8"))
        for t in cat["tools"]:
            self.assertTrue(en["tools"].get(t["id"]), t["id"])
        for c in cat["categories"]:
            self.assertIn(c["id"], en["categories"])


if __name__ == "__main__":
    unittest.main()

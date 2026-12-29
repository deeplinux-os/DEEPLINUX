# DEEPLINUX

**GO DEEP. THINK BEYOND.**

A complete, ready-to-run cybersecurity live system, Arabic first: the whole desktop, the
toolkit interface and the documentation for every tool are in Arabic, and the system boots
straight into a working environment with 60 curated tools.

Created and developed by **Abdelfatah Abdelhamed**.

---

## What it is

DEEPLINUX ships as one bootable hybrid image (BIOS + UEFI) with:

- **An Arabic desktop** — `ar_EG.UTF-8` locale, Egyptian and US keyboard layouts, Cairo and
  Noto/Amiri Arabic fonts, right-to-left interface.
- **`der3`, the Arabic toolkit** — 60 curated tools in 8 sections. Every tool has an Arabic
  name, a plain-Arabic explanation, a difficulty level and a ready-to-run example. Terminal
  (`der3 ls`, `der3 show nmap`, `der3 find حقن`) and a one-file offline RTL web interface
  (`der3 gui`).
- **One visual identity** — the same palette and logo from the boot menu, through the boot
  splash and the login screen, to the desktop and the app icon.
- **Live, persistence and installer modes** — run from a USB stick without touching the host,
  keep changes on the stick, or install to a disk.

## What is in this repository

| Part | Where |
|---|---|
| Build scripts (live image) | `build.sh`, `build-in-container.sh`, `auto/` |
| Base configuration and packages | `kali-config/common/`, `kali-config/variant-deeplinux/` |
| Branding sources (logo, boot graphics, wallpapers) | `deeplinux/branding/` |
| `der3` Arabic toolkit payload | `deeplinux/der3/` |
| Build tooling | `tools/` |
| CI (image + website) | `.github/workflows/` |
| Website | `site/` |
| Tests | `tests/` |

## Build the image

```bash
sudo apt install -y live-build cdebootstrap debootstrap apt-utils xorriso \
     squashfs-tools mtools dosfstools isolinux syslinux-common syslinux-efi \
     grub-pc-bin grub-efi-amd64-bin rsync file python3

sudo ./deeplinux-build.sh --verbose
# → output/deeplinux-1.0-live-amd64.iso
```

Or push to `main`: the **Build DEEPLINUX ISO** workflow builds the image on a GitHub runner and
uploads it with a SHA-256 checksum. Details in [`docs/BUILD.md`](docs/BUILD.md).

## Honest status

- **No image has been built or booted yet.** The build project, the branding, the Arabic layer
  and the toolkit are complete and covered by automated tests, but the first real build is what
  proves the boot chain, the Arabic desktop and the installer.
- The website is complete and static; it says plainly that no public image exists yet.

## Licence and attribution

- DEEPLINUX build scripts, variant configuration and branding: **GPL-3.0**. The full text is in
  [`LICENSE`](LICENSE).
- The upstream project this build derives from, its commit, the exact changes made, and the
  attribution notices are recorded in [`UPSTREAM.md`](UPSTREAM.md) and in the NOTICE section at
  the end of [`LICENSE`](LICENSE).
- Third-party tools shipped in the image remain under their own licences and belong to their
  authors.
- Cairo font: SIL Open Font License 1.1.

**Trademark:** `Linux®` is the registered trademark of Linus Torvalds in the U.S. and other
countries. A distribution that uses the word "Linux" in its name needs a sublicense from the
Linux Foundation (Linux Mark Institute), and the sublicense requires this line on the
documentation and the website:

> The registered trademark Linux® is used pursuant to a sublicense from the Linux Foundation,
> the exclusive licensee of Linus Torvalds, owner of the mark on a world-wide basis.

The sublicense application is submitted; until it is granted, the line appears on the docs and
the site footer marked as pending. It is deliberately not on the boot screens.

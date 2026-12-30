# DEEPLINUX OS

**GO DEEP. THINK BEYOND.**

An Arabic-first cybersecurity live system: the desktop, the toolkit interface and the
documentation for every tool are in Arabic, and the machine boots straight into a working
environment with 60 curated tools.

Created and developed by **Abdelfatah Abdelhamed**.

- Website: **https://deeplinux-os.github.io/DEEPLINUX/**
- Releases: **https://github.com/deeplinux-os/DEEPLINUX/releases**
- Single-file download mirror: **https://sourceforge.net/projects/deeplinux/files/**

---

## What it is

DEEPLINUX ships as one bootable hybrid image (BIOS + UEFI):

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

## Download and install

Releases are published on the [releases page](https://github.com/deeplinux-os/DEEPLINUX/releases).
Because GitHub caps a single release asset at 2 GiB and the image is about 7.3 GB, each release
ships the image as numbered parts, with `SHA256SUMS`, `SHA256SUMS.asc` and a `JOIN.txt`:

```bash
# 1. download every part of the release, then join them
cat deeplinux-1.0-live-amd64.iso.part-* > deeplinux-1.0-live-amd64.iso

# 2. check the whole image against the published checksum
sha256sum -c SHA256SUMS --ignore-missing

# 3. check that the checksum file itself is ours
gpg --import deeplinux-archive-keyring.asc        # from the release, or deeplinux/repo/keys/
gpg --verify SHA256SUMS.asc SHA256SUMS
```

A single un-split file is mirrored on SourceForge for people who would rather download one
file. Both places carry the same image and the same checksum.

**Write it to a USB stick** (at least 8 GB, contents are erased):

```bash
sudo dd if=deeplinux-1.0-live-amd64.iso of=/dev/sdX bs=4M status=progress oflag=sync
```

On Windows use balenaEtcher or Rufus in DD mode. Then boot from the stick: the live session
runs without touching the disk, persistence keeps your changes on the stick, and the installer
puts DEEPLINUX on a disk.

**Try it without a USB stick** (needs KVM):

```bash
qemu-system-x86_64 -enable-kvm -m 4096 -cdrom deeplinux-1.0-live-amd64.iso -boot once=d
```

## Verifying what you downloaded

Every image is signed with the project key:

```
95DC 9C43 78E2 CE87 EC9C  A0D2 804C A2CC 66B6 E05A
uid  DEEPLINUX OS 1.0 <dev@deeplinux.os>   (ed25519, expires 2029-12-28)
```

The public half lives in this repository at
[`deeplinux/repo/keys/deeplinux-archive-keyring.asc`](deeplinux/repo/keys/deeplinux-archive-keyring.asc)
and inside the image at `/usr/share/keyrings/deeplinux-archive-keyring.gpg`. The private half
is never in this repository: it is stored encrypted, and the passphrase lives only in GitHub
Actions secrets.

## Updating from inside the system

The image points at this repository's own Pages site for updates. The **APT repository**
workflow builds, signs and publishes that repository there whenever it runs (on a `v*` tag or
by hand from the Actions tab):

```
deb [signed-by=/usr/share/keyrings/deeplinux-archive-keyring.gpg] https://deeplinux-os.github.io/DEEPLINUX/apt stable main
```

## Build it yourself

```bash
sudo apt install -y live-build cdebootstrap debootstrap apt-utils xorriso \
  squashfs-tools mtools dosfstools isolinux syslinux-common syslinux-efi \
  grub-pc-bin grub-efi-amd64-bin shim-signed rsync file python3

git clone https://github.com/deeplinux-os/DEEPLINUX && cd DEEPLINUX
sudo ./deeplinux-build.sh --verbose
# → output/deeplinux-1.0-live-amd64.iso
```

Or let GitHub build it: **Actions → Build DEEPLINUX ISO → Run workflow**. A full
`kali-linux-default` image takes 60–120 minutes and about 20 GB of disk. Details in
[`docs/BUILD.md`](docs/BUILD.md).

## What is in this repository

| Part | Where |
|---|---|
| Build scripts (live image) | `build.sh`, `build-in-container.sh`, `deeplinux-build.sh`, `auto/` |
| Base configuration and packages | `kali-config/common/`, `kali-config/variant-deeplinux/` |
| Branding sources (logo, boot graphics, wallpapers) | `deeplinux/branding/` |
| `der3` Arabic toolkit payload | `deeplinux/der3/` |
| APT repository tooling and keys | `deeplinux/repo/`, `tools/` |
| CI: image, releases, APT repo, website | `.github/workflows/` |
| Website sources | `site/` |
| Documentation | `docs/` |
| Tests | `tests/` |

## License

DEEPLINUX itself is released under the **GNU General Public License v2.0** — see
[`LICENSE`](LICENSE) and [`LICENSE-DEEPLINUX`](LICENSE-DEEPLINUX). It is built on Kali Linux;
Kali's own components keep their licenses, and the upstream provenance is recorded in
[`UPSTREAM.md`](UPSTREAM.md), [`NOTICE`](NOTICE) and [`LICENSE.kali-live`](LICENSE.kali-live).

DEEPLINUX curates and documents upstream open-source tools; it does not reimplement them.

# Building DEEPLINUX

The image is produced with Kali's own `live-build` scripts (vendored here, see
`UPSTREAM.md`). Nothing in the build needs DEEPLINUX-specific tooling beyond Python 3.

## Option A — GitHub Actions (no local machine needed)

1. Push the repository to GitHub.
2. Actions → **Build DEEPLINUX ISO** → *Run workflow* (optionally set a version).
3. When it finishes, download the `deeplinux-iso-1.0` artifact and verify:

```bash
sha256sum -c SHA256SUMS
```

The job runs inside the `kalilinux/kali-rolling` container with `--privileged`, frees disk
space first (a full image needs ~20 GB), builds, checks that the ISO is larger than 1.5 GB,
and uploads it with a SHA-256 checksum and the build log.

Expect **60–120 minutes** for a full `kali-linux-default` image. The workflow timeout is
350 minutes.

## Option B — a Kali machine

```bash
sudo apt update
sudo apt install -y live-build cdebootstrap debootstrap apt-utils xorriso \
     squashfs-tools mtools dosfstools isolinux syslinux-common syslinux-efi \
     grub-pc-bin grub-efi-amd64-bin grub-efi-amd64-signed shim-signed \
     rsync file python3 ca-certificates git curl zstd

git clone <this repo> deeplinux && cd deeplinux
sudo ./deeplinux-build.sh --verbose
```

Output: `output/deeplinux-1.0-live-amd64.iso` plus a build log.

## Testing the image

```bash
sudo apt install -y qemu qemu-system-x86 ovmf
qemu-system-x86_64 -enable-kvm -m 4096 \
  -cdrom output/deeplinux-1.0-live-amd64.iso -boot once=d
# UEFI:
qemu-system-x86_64 -enable-kvm -m 4096 \
  -drive if=pflash,format=raw,readonly=file=/usr/share/OVMF/OVMF_CODE.fd \
  -drive if=pflash,format=raw,file=/usr/share/OVMF/OVMF_VARS.fd \
  -cdrom output/deeplinux-1.0-live-amd64.iso -boot once=d
```

Or write it to a USB stick with `dd` / balenaEtcher and boot a real machine.

## What the automated tests cover (no root needed)

`python3 -m unittest discover -s tests -v`

- The variant overlay is assembled exactly the way `auto/config` does it
  (`cp -rT common config` then `cp -rTL variant config`), and our files really override
  Kali's: boot menu, splash, package lists, os-release.
- Every package in the image exists in Kali rolling (checked against a snapshot of the
  Kali package index taken 2026-12-29, `deeplinux/packages/kali-index-snapshot.json`).
- Every one of the 60 `der3` tools has its package in the generated package list, so the
  catalogue and the image cannot drift apart.
- GRUB keeps every `@PLACEHOLDER@` that live-build substitutes, and every file the theme
  points at exists.
- Plymouth theme files, LightDM background, XFCE wallpaper, desktop entries and hook
  scripts are present, parse, and point at real paths.
- Branding images have the right dimensions and the logo keeps its 849:739 aspect ratio
  (never stretched, never cropped).
- `der3` runs from the payload and reports its version.

## What only a real build can prove

These are unverified until an ISO is actually built and booted:

1. **`lb build` completes.** Dependency resolution, `live-build` behaviour and the
   debootstrap of Kali rolling are only exercised on a real run.
2. **The image boots** (BIOS and UEFI), reaches the GRUB menu with the DEEPLINUX theme, the
   Plymouth splash and the LightDM/XFCE desktop.
3. **Arabic rendering on a real desktop**: Cairo font, RTL layout in XFCE, Arabic text in
   the der3 UI inside Firefox.
4. **The `binary` hook that renames "Live system (amd64)"** depends on where `live-build`
   puts `boot/grub/grub.cfg`; a real build shows whether it matched.
5. **Persistence and forensic boot entries** work with a real USB stick.
6. **Wi-Fi/network firmware** and monitor-mode tools depend on hardware, not on this repo.
7. **The ISO fits the artifact limits** and boots from the written USB.

## Known deliberate trade-offs

- The live user is still **`kali`** (hostname is `deeplinux`). Kali's
  `0031-kali-user-setup` and several scripts assume that user name; renaming it is a
  contained patch that should only ship after a real boot test.
- `os-release` keeps `ID=kali` so Kali tooling keeps working; the user-visible name is
  `DEEPLINUX`.
- Arabic text is **not** used inside GRUB or Plymouth: neither engine shapes Arabic, so the
  boot chain stays English and Arabic takes over from LightDM onwards.

# DEEPLINUX OS 1.0 — Third-party notices

This file lists the components DEEPLINUX adds to, or configures on top of, the
Debian/Kali base, with the licence that governs each. Everything else installed on
the system is a Debian or Kali package, and its licence text is on the machine at
`/usr/share/doc/<package>/copyright`. That file, not this summary, is the
authoritative statement for each package.

## The base

| Component | What it is | Licence | Where the text is |
| --- | --- | --- | --- |
| Debian | the distribution the packages come from | each package has its own; Debian's own files are mostly GPL-2.0-or-later | `/usr/share/doc/*/copyright` |
| Kali Linux | the security-tool packaging, and the live-build scripts this image is built with | live-build scripts: GPL-2.0 (the `LICENSE` in this repository, vendored unchanged) | `/usr/share/doc/*/copyright` |
| Linux kernel | the operating system kernel | GPL-2.0 | `/usr/share/doc/linux-image-*/copyright` |

DEEPLINUX is a separate project built on these. It is not Debian, it is not Kali
Linux, and it is not endorsed by either.

## Fonts

| Component | Licence | Text shipped at |
| --- | --- | --- |
| Cairo | SIL Open Font License 1.1 | `/usr/share/doc/deeplinux/LICENSE-Cairo-OFL.txt` |

The OFL requires that the font keeps its reserved name unless it is modified, and
that the licence text travels with it. Both hold: the file ships unmodified and the
licence is installed beside it.

## Icons

| Component | Licence | Note |
| --- | --- | --- |
| Papirus icon theme | GPL-3.0, with some parts LGPL-3.0 | installed as a package and used unmodified; `/usr/share/doc/papirus-icon-theme/copyright` |

DEEPLINUX does not draw or ship its own icon set. Every application icon in the
system comes from Papirus, and the DEEPLINUX icon theme inherits from it. The
project logo and the wallpaper are the project's own artwork, not Papirus files.

## Applications DEEPLINUX configures

These are Debian/Kali packages used unmodified, with configuration added by us:

| Component | Licence | What we changed |
| --- | --- | --- |
| Calamares | GPL-3.0-or-later | branding, text and module settings only |
| XFCE | GPL-2.0-or-later and LGPL-2.1-or-later across its components | theme, panel and session defaults |
| Firefox ESR | MPL-2.0 | one policies file that disables telemetry, studies, Pocket and network prediction |
| kitty | GPL-3.0 | one configuration file |
| slick-greeter / LightDM | GPL-3.0 / GPL-2.0-or-later | greeter and session configuration |

## Marks

- **Linux®** is a registered trademark of Linus Torvalds. It is used here
  descriptively, to name the kernel, and this project claims no endorsement.
- **Debian** is a registered trademark of Software in the Public Interest, Inc.
- **Kali Linux** is a trademark of Offensive Security.

These names appear in the documentation and in the package metadata that came from
upstream, to state where the software comes from. They are not used as the name of
this product.

## Source code

The licences above that require source to be made available (GPL, LGPL) are
satisfied by the public sources: the Debian and Kali package archives, the upstream
projects, and this repository for everything DEEPLINUX added. Nothing in the image
is a closed modification of a copyleft component.

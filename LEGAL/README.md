# Legal layer — where each file goes

| File | Purpose | Ships where |
| --- | --- | --- |
| `PRIVACY-POLICY.md` | what the system does and does not collect | image: `/usr/share/doc/deeplinux/`, About link, website page, installer screen |
| `TERMS-OF-USE.md` | licence, warranty, lawful-use and marks terms | image: `/usr/share/doc/deeplinux/`, About link, website page, installer screen |
| `THIRD-PARTY-NOTICES.md` | component and licence inventory | image: `/usr/share/doc/deeplinux/`, website page |

The image copies these into `/usr/share/doc/deeplinux/` from `deeplinux/rootfs/`,
which is the source of truth for anything that goes into the ISO.

Two things are deliberately **not** written yet:

1. **The project's own licence file** (`LICENSE-DEEPLINUX`). The repository's
   `LICENSE` is the GPL-2.0 text vendored with the Kali live-build tree, so it
   documents upstream, not this project. The DEEPLINUX layer needs its own licence
   file, and the choice between GPL-3.0-or-later and something else is the owner's
   decision, not something to be filled in silently.
2. **The Arabic edition** of each document. The system ships English by default and
   Arabic as a full second language, so both editions are needed before this is
   finished.

Until both are done, none of these files are wired into the image, the installer or
the website.

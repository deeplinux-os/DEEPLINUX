# Legal layer — what exists and where it goes

| File | Purpose | Ships where |
| --- | --- | --- |
| `../LICENSE-DEEPLINUX` | the licence of the DEEPLINUX layer: GPL-3.0-or-later, verbatim GNU GPL v3 text | repository root; image: `/usr/share/doc/deeplinux/` |
| `../LICENSE` | the GPL-2.0 text vendored with the Kali live-build tree; governs those upstream files only | unchanged, repository root |
| `../NOTICE` | copyright, which licence covers what, and the marks | repository root; image: `/usr/share/doc/deeplinux/` |
| `PRIVACY-POLICY.md` | what the system does and does not collect | image, About link, website page, installer screen |
| `TERMS-OF-USE.md` | licence, warranty, lawful use and marks | image, About link, website page, installer screen |
| `THIRD-PARTY-NOTICES.md` | component and licence inventory | image, website page |

`deeplinux/rootfs/` is the source of truth for anything that goes into the ISO: a
file placed there is copied into the variant tree by `tools/prepare.py`.

## Rules this layer follows

- The owner's decision, 29 Dec 2026: the DEEPLINUX layer is **GPL-3.0-or-later**.
  The upstream GPL-2.0 text stays in `LICENSE` because that is what upstream
  shipped; it is not our licence and must not be rewritten.
- About, the website and the installer say **GPL-3.0-or-later**, matching
  `LICENSE-DEEPLINUX`.
- Debian and Kali are named in the legal documents and in `UPSTREAM.md` because a
  legal notice has to name the real upstream to be truthful. They stay off the
  product UI and off the installer screens.
- Nothing here claims a trademark sublicence. "Linux®" is named as belonging to
  Linus Torvalds, used descriptively, with no affiliation or endorsement claimed.

## Still open

- Arabic edition of each document. The system ships English by default with Arabic
  as a full second language, so both are needed before this is finished.
- Wiring: `/usr/share/doc/deeplinux/`, the About link, the website page and the
  installer screen. `tests/test_project.py` scans the image tree for the upstream
  name, so that test needs an explicit allowance for the legal documents when they
  land in `deeplinux/rootfs/`.

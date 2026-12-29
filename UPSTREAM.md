# Upstream

This repository is a fork of Kali's live image build scripts:

- Repository: <https://gitlab.com/kalilinux/build-scripts/kali-live>
- Commit vendored: `adb2e38941662f105b57134e0155ec468da294ad` (2026-10-12)
- Licence: GPL-2.0 (`LICENSE`, the text vendored with the upstream tree)

## What we changed in the upstream tree

Only four things, kept deliberately small so upstream can be re-synced:

1. `auto/config` — ISO identity and boot parameters:
   - `--iso-application "DEEPLINUX"`, `--iso-publisher "DEEPLINUX Project"`,
     `--iso-volume "DEEPLINUX Live"`.
   - `--bootappend-live` gains `hostname=deeplinux locales=ar_EG.UTF-8
     keyboard-layouts=eg,us timezone=Africa/Cairo`.
2. `build.sh` — one line: the output ISO file name uses `${DISTRO_NAME:-deeplinux}`
   instead of the hardcoded `kali-linux`.
3. `kali-config/variant-deeplinux/` — our variant (new directory, upstream untouched).
4. `deeplinux/`, `tools/`, `tests/`, `.github/` — our own files.

## Re-syncing with upstream

```bash
git clone --depth 1 https://gitlab.com/kalilinux/build-scripts/kali-live.git /tmp/kali-live
rsync -a --exclude .git /tmp/kali-live/ ./
git diff --stat   # re-apply the four changes above if upstream moved them
python3 tools/prepare.py && python3 -m unittest discover -s tests
```

# DEEPLINUX package repository

The project's own updates ship as Debian packages from a repository we control, so a
DEEPLINUX fix does not have to wait for an upstream package.

## Layout

```
pool/main/                     the .deb files
dists/stable/Release           index of indexes, signed
dists/stable/InRelease         the same, clearsigned
dists/stable/Release.gpg       detached signature
dists/stable/main/binary-amd64/Packages(.gz)
```

## Building it

`tools/build_repo.sh <debs-dir> <out-dir>` with `DEEPLINUX_GPG_KEY` set to the
project key. Without a key it refuses to build: an unsigned repository would be a
lie to every machine that trusts it.

## Trust on the machine

The keyring is installed at `/usr/share/keyrings/deeplinux-archive-keyring.gpg` and
every source line is pinned to it with `signed-by=`, so a mirror compromise cannot
swap packages. The source line lives in `/etc/deeplinux/updates.conf` and is
disabled until the repository actually exists at a real address.

## What is honest about this today

- The build script exists and is tested for its refusal path (no key, no repo).
- No repository is published yet, and no key has been created. Creating the key is
  the owner's decision: it is the root of trust for every installed machine.
- Until both exist, updates come from the upstream distributions only, and the
  update notification says exactly that by showing real package counts from apt.

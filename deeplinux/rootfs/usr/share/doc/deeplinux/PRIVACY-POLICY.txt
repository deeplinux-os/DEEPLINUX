# DEEPLINUX OS 1.0 — Privacy Policy

Last updated: 29 December 2026. This policy ships with the system, so the copy on
your machine is the one that applies to it.

## The short version

- DEEPLINUX collects nothing about you.
- There is no telemetry, no analytics, no crash reporting, no account, and no
  activation of any kind.
- Nothing is sent to the DEEPLINUX project when you install, boot or use the system.
- The only network traffic is what you start, plus the ordinary plumbing described
  below that any Linux system needs to work.

## What leaves your machine, and when

1. **Address and name service.** Your network gives the machine an IP address and
   answers DNS lookups. Those requests go to your router or to the DNS server your
   network provides.
2. **Time sync.** The system clock is kept correct over the network by the time
   service the base system ships. It sends the time request only, no identifiers.
3. **Package updates.** When you run the package manager, or when the system's
   update timer runs, it contacts the software mirrors configured in
   `/etc/apt/sources.list`. The mirror sees your IP address and which packages you
   ask about, the same as any download.
4. **The browser.** Firefox is installed and configured by us with telemetry,
   studies, crash reporting, Pocket, Firefox Accounts, search suggestions and
   network prediction turned off, and the telemetry settings are locked so an
   update cannot quietly turn them back on. The browser still reaches the sites
   you visit, and it may fetch its own update and blocklist data. What those sites
   do with your visit is covered by their policies, not this one.
5. **Anything you start yourself.** If you install from Flatpak, add a remote, or
   run a tool that talks to the network, that tool's traffic is its own.

We do not operate any server that the system contacts.

## What stays on the machine

Your files, shell history, application settings, logs and Timeshift snapshots stay
in local storage. Nothing uploads them. Backups are yours to make; the system does
not copy anything off the machine.

## What we do not do

- No usage statistics, no device fingerprinting, no advertising identifiers.
- No data is sold, shared or transferred to anyone, because none is collected.
- No remote access to your machine, and no way for us to disable it remotely.

## Third-party software

DEEPLINUX is built from Debian and Kali packages, and it ships third-party
applications. Each one is governed by its own license and, where it has one, its
own privacy policy. The authoritative list of what is installed, and the license
text for each package, is on your machine under `/usr/share/doc/<package>/`.
Our own additions are listed in `THIRD-PARTY-NOTICES.md`.

## Children

The system is a general-purpose operating system and is not directed at children.
It collects no personal data from anyone, of any age.

## Changes

A change to this policy ships with a new release and carries a new date at the top.
The version history is public in the project repository.

## Contact

Questions about this policy: the project repository's issue tracker.

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بيبني موقع DEEPLINUX الثابت (إنجليزي، LTR) من كتالوج درع.

    python3 tools/build_site.py            # يكتب site/
    python3 tools/build_site.py --check    # يتأكد إن الموقع مطابق للكتالوج

المخرج: مجلد site/ جاهز لـGitHub Pages — HTML/CSS/JS بس، مفيش أي بناء.
"""
import argparse
import json
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
CATALOG = os.path.join(ROOT, "deeplinux", "der3", "catalog", "der3-catalog.json")
BRAND = os.path.join(ROOT, "deeplinux", "branding")
ASSETS = os.path.join(SITE, "assets")

VERSION = "1.0"
TAGLINE = "GO DEEP. THINK BEYOND."
DEV = "Abdelfatah Abdelhamed"

# وصف إنجليزي قصير لكل أداة (الكتالوج نفسه عربي، والموقع إنجليزي)
EN = {
    "nmap": "Port and service scanner. The first tool on any network job.",
    "rustscan": "Scans all 65,535 ports in seconds, then hands them to nmap.",
    "arp-scan": "Lists every device on the local network with its MAC and vendor.",
    "netdiscover": "Finds hosts on a wireless network without DHCP.",
    "dnsrecon": "Collects DNS records, mail servers and tries zone transfers.",
    "dnsenum": "Enumerates DNS records and hunts for subdomains.",
    "fierce": "Discovers subdomains and the IPs behind a domain.",
    "theharvester": "Harvests emails, names and hosts from public sources.",
    "amass": "Maps a whole organisation's external attack surface.",
    "subfinder": "Fast passive subdomain discovery from dozens of sources.",
    "nikto": "Web server scanner for risky files and outdated software.",
    "whatweb": "Fingerprints the CMS, server and versions behind a site.",
    "wafw00f": "Detects and identifies web application firewalls.",
    "gobuster": "Brute-forces directories and files with a wordlist.",
    "ffuf": "Very fast fuzzing for paths, parameters and subdomains.",
    "feroxbuster": "Recursive content discovery that follows every directory.",
    "wpscan": "WordPress scanner: version, plugins, users and weak passwords.",
    "nuclei": "Runs thousands of community templates for known issues.",
    "sqlmap": "Detects and exploits SQL injection, and dumps databases.",
    "commix": "Finds OS command injection in web forms.",
    "xsser": "Tests pages and parameters for cross-site scripting.",
    "burpsuite": "Intercepting proxy for hands-on web testing.",
    "zaproxy": "Open-source web proxy with an automated scanner.",
    "hydra": "Password testing against SSH, FTP, HTTP and more.",
    "john": "Cracks password hashes with wordlists and rules.",
    "hashcat": "GPU-accelerated hash cracking for hundreds of formats.",
    "crunch": "Generates wordlists from length, charset and pattern rules.",
    "cewl": "Builds a wordlist from the words on a target site.",
    "wordlists": "The ready-made wordlists that ship with the system.",
    "aircrack-ng": "Wireless suite: monitor mode, capture and WEP/WPA cracking.",
    "wifite": "Automates the wireless workflow from scan to crack.",
    "reaver": "Attacks WPS-enabled routers to recover their passphrase.",
    "kismet": "Passive wireless detector and network discovery.",
    "bettercap": "Full network and wireless attack framework.",
    "responder": "Poison LLMNR/NBT-NS and capture Windows hashes.",
    "wireshark": "Deep packet analysis with a graphical interface.",
    "tcpdump": "Command-line packet capture you can open in Wireshark.",
    "mitmproxy": "Interactive HTTPS proxy for inspecting and editing traffic.",
    "netcat": "Direct TCP/UDP connections, listeners and file transfer.",
    "metasploit-framework": "The exploitation framework: modules, payloads, sessions.",
    "msfvenom": "Builds custom payloads for the target platform.",
    "searchsploit": "Offline search of the Exploit-DB archive.",
    "setoolkit": "Social-engineering toolkit: cloning, phishing, payloads.",
    "armitage": "Graphical front end for the Metasploit framework.",
    "netexec": "Password spraying and command execution across Windows networks.",
    "impacket-scripts": "Python implementations of Windows protocols and tools.",
    "evil-winrm": "Interactive Windows shell over WinRM.",
    "smbmap": "Enumerates SMB shares and your permissions on each.",
    "enum4linux": "Pulls users, groups and shares from Windows and Samba.",
    "chisel": "TCP tunnel over HTTP for reaching internal networks.",
    "proxychains4": "Forces any tool through a SOCKS or TOR proxy.",
    "sshuttle": "VPN over SSH with no setup on the remote side.",
    "socat": "Connects any two endpoints: sockets, files, serial lines.",
    "autopsy": "Graphical forensic analysis of disk images.",
    "binwalk": "Finds and extracts embedded files inside firmware.",
    "foremost": "Recovers deleted files by carving file signatures.",
    "steghide": "Hides and extracts data inside images and audio.",
    "radare2": "Reverse-engineering framework in the terminal.",
    "ghidra": "Decompiler that turns binaries back into readable C.",
    "gdb": "The debugger, with exploit-development add-ons.",
}

CAT_EN = {
    "recon": ("Reconnaissance", "Map the network and the domain before touching anything."),
    "web": ("Web", "The way in for most engagements: paths, versions, known issues."),
    "pass": ("Passwords", "Credential testing, hash cracking and wordlist building."),
    "wifi": ("Wireless", "Scan, analyse and test wireless networks around you."),
    "mitm": ("Sniffing & MITM", "See what crosses the wire and understand it."),
    "exploit": ("Exploitation", "Turn a finding into real control of a machine."),
    "post": ("Post-Exploitation", "Move through the network once you are inside."),
    "forensics": ("Forensics", "Unpack files, recover data and analyse unknown binaries."),
}

LEVELS = {1: "Beginner", 2: "Intermediate", 3: "Advanced"}

NAV = [("index.html", "Overview"), ("tools.html", "Tools"), ("docs.html", "Documentation"),
       ("download.html", "Download")]


def load():
    with open(CATALOG, encoding="utf-8") as f:
        return json.load(f)


def e(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def head(title, desc, depth=0, active=""):
    nav = "".join(
        f'<a href="{u}"{" class=active" if u == active else ""}>{e(t)}</a>' for u, t in NAV)
    return f"""<!DOCTYPE html>
<html lang="en" dir="ltr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="theme-color" content="#07060D">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="assets/wallpaper.png">
<link rel="icon" href="assets/logo-256.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/style.css">
</head>
<body>
<div class="announce"><span class="dot"></span> Pre-release · v{VERSION} is in development · no public ISO yet</div>
<header class="nav">
  <div class="wrap nav-in">
    <a class="brand" href="index.html">
      <img src="assets/logo.png" alt="DEEPLINUX logo">
      <span>DEEPLINUX</span>
    </a>
    <nav>{nav}</nav>
    <a class="nav-cta" href="download.html">Get DEEPLINUX OS</a>
    <button class="burger" aria-label="Menu">≡</button>
  </div>
</header>
"""


FOOT = f"""
<footer>
  <div class="wrap foot">
    <div class="foot-brand">
      <img src="assets/logo.png" alt="">
      <div>
        <strong>DEEPLINUX OS</strong>
        <span>{TAGLINE}</span>
      </div>
    </div>
    <div class="foot-links">
      <a href="tools.html">Tools</a>
      <a href="docs.html">Documentation</a>
      <a href="download.html">Download</a>
    </div>
    <div class="foot-meta">
      <p>Created and developed by <strong>{DEV}</strong>.</p>
      <p>Free and open source. Linux® is the registered trademark of Linus Torvalds in the U.S.
        and other countries.</p>
      <p class="trademark">The registered trademark Linux® is used pursuant to a sublicense from
        the Linux Foundation, the exclusive licensee of Linus Torvalds, owner of the mark on a
        world-wide basis. <em>Sublicense application pending.</em></p>
    </div>
  </div>
</footer>
<script src="assets/app.js"></script>
</body>
</html>
"""


def index_page(cat):
    n = len(cat["tools"])
    cats = cat["categories"]
    feat = [
        ("Arabic first", "The whole system speaks Arabic: locale, fonts, keyboard layouts and a "
                         "toolkit UI written in Arabic, not translated into it."),
        ("60 curated tools", "Eight sections, from reconnaissance to forensics. Every tool has an "
                             "Arabic name, an explanation and a ready-to-run example."),
        ("One visual identity", "The same palette from the boot menu to the desktop: near-black, "
                                "violet and cyan."),
        ("Nothing reinvented", "The tools are the upstream open-source packages. DEEPLINUX curates, "
                               "explains and organises them."),
        ("Free, no account", "No licence key, no telemetry, no sign-up. Write it to a USB stick and "
                             "boot."),
        ("Built to be rebuilt", "The entire image is reproducible from a GitHub runner with one "
                                "workflow."),
    ]
    feat_html = "".join(
        f'<article class="card"><h3>{e(a)}</h3><p>{e(b)}</p></article>' for a, b in feat)

    cat_html = ""
    for c in cats:
        tools = [t for t in cat["tools"] if t["cat"] == c["id"]]
        en, blurb = CAT_EN.get(c["id"], (c["en"], ""))
        chips = "".join(f'<span class="chip mono">{e(t["cmd"])}</span>' for t in tools[:6])
        more = f'<span class="chip muted">+{len(tools) - 6} more</span>' if len(tools) > 6 else ""
        cat_html += f"""
        <article class="cat-card">
          <div class="cat-top"><h3>{e(en)}</h3><span class="count">{len(tools)}</span></div>
          <p>{e(blurb)}</p>
          <div class="chips">{chips}{more}</div>
        </article>"""

    preview = "".join(
        f'<article class="tool-card" data-cat="{t["cat"]}">'
        f'<div class="tc-top"><code>{e(t["cmd"])}</code>'
        f'<span class="lvl l{t["lvl"]}">{LEVELS[t["lvl"]]}</span></div>'
        f'<p class="ar" dir="rtl" lang="ar">{e(t["ar"])}</p>'
        f'<p class="tc-desc">{e(EN.get(t["id"], ""))}</p></article>'
        for t in cat["tools"][:9])

    return head(f"DEEPLINUX OS — an Arabic-first cybersecurity workstation",
                "DEEPLINUX OS is a free, Arabic-first cybersecurity live system: 60 curated tools "
                "with Arabic documentation, one consistent identity, built to be rebuilt.",
                active="index.html") + f"""
<section class="hero">
  <div class="hero-bg" style="background-image:url('assets/wallpaper.png')"></div>
  <div class="wrap hero-in">
    <img class="hero-logo" src="assets/logo.png" alt="DEEPLINUX">
    <p class="eyebrow"><span class="line"></span>{TAGLINE}</p>
    <h1>A cybersecurity workstation<br><span class="grad">that speaks Arabic.</span></h1>
    <p class="lede">DEEPLINUX OS is a free live system for Arabic-speaking security students and
      practitioners: {n} curated tools, each with an Arabic name and explanation, wrapped in one
      consistent identity from the boot menu to the desktop.</p>
    <div class="cta">
      <a class="btn primary" href="download.html">Download &amp; install</a>
      <a class="btn" href="docs.html">Read the docs</a>
    </div>
    <dl class="stats">
      <div><dt>{n}</dt><dd>curated tools</dd></div>
      <div><dt>{len(cats)}</dt><dd>sections</dd></div>
      <div><dt>100%</dt><dd>Arabic toolkit UI</dd></div>
      <div><dt>0</dt><dd>cost, accounts or keys</dd></div>
    </dl>
  </div>
</section>

<section class="wrap section">
  <h2>What DEEPLINUX OS is</h2>
  <p class="sub">A complete, ready-to-run security environment — not a wall of unexplained
    tools.</p>
  <div class="grid three">{feat_html}</div>
</section>

<section class="wrap section">
  <h2>Everything in the box</h2>
  <p class="sub">Eight sections, {n} tools. Every one has an Arabic name, a plain-Arabic
    explanation, a difficulty level and a working example command.</p>
  <div class="grid two">{cat_html}</div>
  <div class="center"><a class="btn" href="tools.html">Browse all {n} tools</a></div>
</section>

<section class="wrap section">
  <h2>One look, start to finish</h2>
  <p class="sub">The boot menu, the boot splash, the login screen and the toolkit all share the
    same design language.</p>
  <div class="shots">
    <figure><img src="assets/boot.png" alt="DEEPLINUX boot menu"><figcaption>Boot menu</figcaption></figure>
    <figure><img src="assets/login.png" alt="DEEPLINUX login screen"><figcaption>Login</figcaption></figure>
    <figure><img src="assets/ui.png" alt="der3 toolkit interface"><figcaption>der3 toolkit</figcaption></figure>
  </div>
  <p class="note">Design renders of the shipped assets. The first real build is what confirms them
    on hardware.</p>
</section>

<section class="wrap section">
  <div class="dev-card">
    <div class="dev-txt">
      <p class="eyebrow"><span class="line"></span>Creator</p>
      <h2>{DEV}</h2>
      <p>DEEPLINUX OS is designed, built and maintained by {DEV}: the system image, the der3
        toolkit, the Arabic tool catalogue and the visual identity.</p>
      <a class="btn" href="docs.html">How it is built</a>
    </div>
    <img class="dev-logo" src="assets/logo.png" alt="">
  </div>
</section>
""" + FOOT


def tools_page(cat):
    cats = cat["categories"]
    chips = '<button class="chip-btn on" data-f="all">All</button>' + "".join(
        f'<button class="chip-btn" data-f="{c["id"]}">{e(CAT_EN.get(c["id"], (c["en"],))[0])}'
        f' <span>{len([t for t in cat["tools"] if t["cat"] == c["id"]])}</span></button>'
        for c in cats)

    cards = ""
    for t in cat["tools"]:
        cards += f"""
      <article class="tool-card" data-cat="{t['cat']}" data-name="{e(t['cmd'] + ' ' + t['ar'] + ' ' + EN.get(t['id'], ''))}">
        <div class="tc-top"><code>{e(t['cmd'])}</code>
          <span class="lvl l{t['lvl']}">{LEVELS[t['lvl']]}</span></div>
        <p class="ar" dir="rtl" lang="ar">{e(t['ar'])}</p>
        <p class="tc-desc">{e(EN.get(t['id'], ''))}</p>
        <pre class="cmd">$ {e(t['example'])}</pre>
        <p class="tc-meta">{e(CAT_EN.get(t['cat'], (t['cat'],))[0])} · pkg <code>{e(t['pkg'])}</code></p>
      </article>"""

    return head("Tools — DEEPLINUX OS", f"All {len(cat['tools'])} tools in DEEPLINUX OS, with an "
                "explanation and an example for each.", active="tools.html") + f"""
<section class="wrap page-head">
  <h1>The toolkit</h1>
  <p class="lede">{len(cat['tools'])} tools in {len(cats)} sections. Every entry carries an Arabic
    name, a plain explanation, a level and a command you can run as-is.</p>
  <div class="toolbar">
    <input id="q" type="search" placeholder="Search tools, Arabic names or keywords…" autocomplete="off">
  </div>
  <div class="chips filter" id="filters">{chips}</div>
  <p class="count-line"><span id="shown">{len(cat['tools'])}</span> tools shown</p>
</section>
<section class="wrap">
  <div class="grid tools" id="tools">{cards}
  </div>
  <p class="empty" id="empty" hidden>No tool matches that search.</p>
</section>
""" + FOOT


def docs_page(cat):
    return head("Documentation — DEEPLINUX OS", "Install DEEPLINUX OS, use the der3 toolkit and build "
                "the image yourself.", active="docs.html") + f"""
<section class="wrap page-head">
  <h1>Documentation</h1>
  <p class="lede">Everything you need to run DEEPLINUX OS, use the toolkit and build the image
    yourself.</p>
</section>

<section class="wrap doc">
  <aside class="toc">
    <a href="#requirements">Requirements</a>
    <a href="#install">Install to a USB stick</a>
    <a href="#first-boot">First boot</a>
    <a href="#toolkit">Using der3</a>
    <a href="#build">Build the image</a>
    <a href="#trademark">Trademark</a>
    <a href="#status">Project status</a>
    <a href="#faq">FAQ</a>
  </aside>

  <div class="doc-body">
    <h2 id="requirements">Requirements</h2>
    <ul>
      <li>A 64-bit x86 machine with at least 4 GB of RAM (8 GB for heavy tooling).</li>
      <li>A USB stick of 8 GB or more.</li>
      <li>UEFI or legacy BIOS — both are supported.</li>
      <li>An existing Linux® or Windows machine to write the stick from.</li>
    </ul>

    <h2 id="install">Install to a USB stick</h2>
    <p>Write the image to the stick, then boot from it. Nothing is installed on the host disk
      unless you choose the installer.</p>
    <pre class="code"><code># 1. verify the download
sha256sum -c SHA256SUMS

# 2. write it (replace sdX with your stick — this erases it)
sudo dd if=deeplinux-{VERSION}-live-amd64.iso of=/dev/sdX bs=4M status=progress oflag=sync</code></pre>
    <p class="note">On Windows, use balenaEtcher or Rufus in DD mode. Double-check the device name
      before running <code>dd</code>: it destroys everything on the target.</p>

    <h2 id="first-boot">First boot</h2>
    <ol>
      <li>At the boot menu choose <strong>DEEPLINUX Live</strong>. The forensic entry mounts
        nothing; the persistence entries keep your changes on the stick.</li>
      <li>The system boots into an Arabic XFCE desktop as the <code>deeplinux</code> user.</li>
      <li>The der3 toolkit opens at login. Close it and reopen from the desktop icon or with
        <code>der3 gui</code>.</li>
    </ol>

    <h2 id="toolkit">Using der3</h2>
    <p>der3 is the Arabic toolkit inside DEEPLINUX. It works in the terminal and in the browser.</p>
    <pre class="code"><code>der3                    # sections overview
der3 ls web             # tools in one section
der3 show sqlmap        # Arabic explanation, level and example
der3 find حقن            # Arabic search (ignores hamza and taa marbuta)
der3 run nmap -sV 10.10.10.5
der3 doctor             # what is installed, what is missing
der3 gui                # the graphical interface</code></pre>

    <h2 id="build">Build the image</h2>
    <p>The image is built with <code>live-build</code> from the repository. The recommended route
      is the GitHub Actions workflow: it runs inside a Debian-based container, frees disk space,
      builds, verifies the ISO size, and uploads the ISO with a SHA-256 checksum.</p>
    <pre class="code"><code># on any Debian-based host with root
sudo apt install -y live-build cdebootstrap debootstrap apt-utils xorriso \\
     squashfs-tools mtools dosfstools isolinux syslinux-common syslinux-efi \\
     grub-pc-bin grub-efi-amd64-bin rsync file python3

sudo ./deeplinux-build.sh --verbose
# → output/deeplinux-{VERSION}-live-amd64.iso</code></pre>
    <p>Expect 60–120 minutes for a full image, and about 20 GB of free disk space.</p>

    <h2 id="status">Project status</h2>
    <p>DEEPLINUX OS {VERSION} is <strong>pre-release</strong>. The build project, the branding, the
      Arabic layer and the toolkit are complete and covered by automated tests, but
      <strong>no image has been built and booted yet</strong>. The first build is what proves the
      boot chain, the Arabic desktop and the installer.</p>

    <h2 id="faq">FAQ</h2>
    <dl class="faq">
      <dt>Is DEEPLINUX OS a new distribution?</dt>
      <dd>It is a complete, bootable system built from upstream open-source packages, with its own
        identity, its own Arabic layer and its own build pipeline. The tools are not rewritten:
        they are curated, documented in Arabic and shipped together.</dd>
      <dt>Do I need to know Arabic to use it?</dt>
      <dd>No. The toolkit's interface and documentation are Arabic, but every command is standard
        and the desktop works in English too.</dd>
      <dt>Can I install it to a disk?</dt>
      <dd>The image includes an installer entry in the boot menu, in addition to live and
        persistence modes.</dd>
      <dt>Does it phone home?</dt>
      <dd>No telemetry, no account, no licence server.</dd>
    </dl>

    <h2 id="trademark">Trademark</h2>
    <p>Linux® is the registered trademark of Linus Torvalds in the U.S. and other countries.
      The registered trademark Linux® is used pursuant to a sublicense from the Linux Foundation,
      the exclusive licensee of Linus Torvalds, owner of the mark on a world-wide basis.
      <em>The sublicense application is pending.</em></p>
  </div>
</section>
""" + FOOT


def download_page(cat):
    return head("Download — DEEPLINUX OS", "Download DEEPLINUX OS, verify it, and write it to a USB "
                "stick.", active="download.html") + f"""
<section class="wrap page-head">
  <h1>Download</h1>
  <p class="lede">One image, everything included: the system, the Arabic layer and all {len(cat['tools'])}
    tools.</p>
</section>

<section class="wrap section">
  <div class="dl-card">
    <div class="dl-main">
      <p class="eyebrow"><span class="line"></span>Current status</p>
      <h2>No public image yet</h2>
      <p>The {VERSION} image has not been built yet. The build project is finished and tested, and
        the first image will be produced by the CI workflow. Until it exists, there is nothing to
        download — and this page will not offer a file that does not exist.</p>
      <div class="cta">
        <a class="btn primary" href="docs.html#build">Build it yourself</a>
        <a class="btn" href="tools.html">See what is inside</a>
      </div>
    </div>
    <div class="dl-side">
      <h3>When it ships</h3>
      <ul class="spec">
        <li><span>File</span><code>deeplinux-{VERSION}-live-amd64.iso</code></li>
        <li><span>Format</span>hybrid ISO (BIOS + UEFI)</li>
        <li><span>Size</span>about 3–4 GB</li>
        <li><span>Checksum</span>SHA-256, published with it</li>
        <li><span>Cost</span>free</li>
        <li><span>Licence</span>GPL-3.0-or-later (our layer), upstream licences for the base</li>
      </ul>
    </div>
  </div>
</section>

<section class="wrap section">
  <h2>What you will get</h2>
  <div class="grid three">
    <article class="card"><h3>A live system</h3><p>Boots from the stick and runs in RAM. Nothing
      on the host machine is touched unless you start the installer.</p></article>
    <article class="card"><h3>Persistence</h3><p>Keep files and settings between boots, plain or
      encrypted, from the same stick.</p></article>
    <article class="card"><h3>An installer</h3><p>Install to a disk from the boot menu when you
      want a permanent machine.</p></article>
  </div>
</section>

<section class="wrap section" id="usb">
  <h2>Try it from a USB stick</h2>
  <p class="note">Use a <b>64 GB</b> stick or larger. On a 64 GB stick the installer tool lays the
    drive out for you: the system, a save area for your settings and files, and the rest as a work
    area for tests and reports (it appears as <code>/work</code>). On a smaller stick DEEPLINUX
    still runs live, but nothing is saved between boots — and the tool tells you that before it
    writes anything.</p>

  <h3>From Windows</h3>
  <ol class="spec">
    <li><span>1</span>Download the image and check its SHA-256 (above).</li>
    <li><span>2</span>Write it with Rufus: pick the stick, choose the ISO, and let it write in
      <b>DD mode</b> when it asks.</li>
    <li><span>3</span>Boot from the stick and choose <b>DEEPLINUX live</b>. You get the full
      system without installing anything.</li>
    <li><span>4</span>Want your files kept between boots? The save area is created by the
      DEEPLINUX USB tool, which runs on Linux today. From Windows you can try everything live; it
      just will not remember changes.</li>
  </ol>

  <h3>From Linux</h3>
  <pre class="code"><code>sudo deeplinux-usb --list                       # which sticks are plugged in
sudo deeplinux-usb --iso deeplinux-VERSION-live-amd64.iso \
     --device /dev/sdX --persistence 8G --encrypt
# add --yes only when you are sure: it erases that stick</code></pre>
  <p class="note">Then boot the stick and pick <b>live with encrypted persistence</b> (or
    <b>live with USB persistence</b> if you did not encrypt). The tool refuses any drive that is
    not removable, any drive that is mounted, and any drive that holds your running system.</p>

  <h3>What the stick looks like</h3>
  <ul class="spec">
    <li><span>DEEPLINUX SYSTEM</span>the system itself. Read-only: the image is a read-only
      filesystem, Windows cannot write to it, and Linux mounts it read-only. You cannot delete the
      system from inside the running system or from Windows.</li>
    <li><span>DEEPLINUX SAVE</span>your settings and files, kept between boots. Encrypted if you
      asked for it; the passphrase is asked at boot.</li>
    <li><span>DEEPLINUX DATA</span>the work area, mounted at <code>/work</code> while the system
      runs — reports, evidence, test output.</li>
  </ul>
  <p class="note">Each of these shows the DEEPLINUX icon in Windows, not the generic drive icon.
    That comes from an <code>autorun.inf</code> and an icon file on the stick itself.</p>

  <h3>Your internal disk</h3>
  <p>The live session does not write to the disk inside your machine. Internal drives are not
    auto-mounted; only removable media are. Nothing is written to a disk unless you start the
    installer yourself, choose a disk, and confirm the erase. We test this on every build by
    booting the image next to a disk with a known checksum and comparing it byte for byte
    afterwards, and we test that the system volume refuses writes.</p>
</section>

<section class="wrap section">
  <h2>Verify before you boot</h2>
  <pre class="code"><code>sha256sum -c SHA256SUMS
# deeplinux-{VERSION}-live-amd64.iso: OK</code></pre>
  <p class="note">Only trust an image whose checksum matches the one published with the release.</p>
</section>
""" + FOOT


CSS = r"""/* DEEPLINUX — site styles. Dark, violet, cyan; one system from boot to desktop. */
:root{
  --bg:#07060D; --bg2:#0B0916; --panel:rgba(255,255,255,.035);
  --line:rgba(255,255,255,.09); --line2:rgba(255,255,255,.16);
  --txt:#F4F2FA; --dim:#9C98B4; --dim2:#6C6884;
  --vio:#8B5CF6; --vio2:#A78BFA; --cy:#22D3EE;
  --wrap:1180px; --r:16px;
}
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth}
body{background:var(--bg);color:var(--txt);font-family:Inter,system-ui,-apple-system,Segoe UI,sans-serif;
  line-height:1.65;-webkit-font-smoothing:antialiased;font-weight:400}
img{max-width:100%;display:block}
a{color:inherit;text-decoration:none}
code,.mono,pre{font-family:"JetBrains Mono",ui-monospace,SFMono-Regular,Menlo,monospace}
.wrap{max-width:var(--wrap);margin:0 auto;padding:0 24px}
::selection{background:rgba(139,92,246,.35)}

/* announcement */
.announce{background:linear-gradient(90deg,rgba(139,92,246,.18),rgba(34,211,238,.12));
  border-bottom:1px solid var(--line);font-size:12.5px;color:var(--dim);
  text-align:center;padding:8px 16px;letter-spacing:.01em}
.announce .dot{display:inline-block;width:6px;height:6px;border-radius:50%;background:var(--cy);
  box-shadow:0 0 8px var(--cy);margin-right:8px;vertical-align:middle}

/* nav */
.nav{position:sticky;top:0;z-index:50;backdrop-filter:blur(18px) saturate(140%);
  -webkit-backdrop-filter:blur(18px);background:rgba(7,6,13,.78);border-bottom:1px solid var(--line)}
.nav-in{display:flex;align-items:center;gap:28px;height:66px}
.brand{display:flex;align-items:center;gap:10px;font-weight:800;letter-spacing:.10em;font-size:15px}
.brand img{height:26px;width:auto}
.nav nav{display:flex;gap:26px;margin-left:auto}
.nav nav a{color:var(--dim);font-size:14px;font-weight:500;padding:6px 0;border-bottom:2px solid transparent}
.nav nav a:hover{color:var(--txt)}
.nav nav a.active{color:var(--txt);border-bottom-color:var(--vio)}
.nav-cta{background:linear-gradient(140deg,rgba(139,92,246,.95),rgba(124,58,237,.9));
  border:1px solid rgba(167,139,250,.55);border-radius:10px;padding:9px 16px;font-size:13.5px;
  font-weight:600;box-shadow:0 10px 26px -14px rgba(139,92,246,.95)}
.burger{display:none;background:none;border:0;color:var(--txt);font-size:22px;cursor:pointer}

/* hero */
.hero{position:relative;overflow:hidden;border-bottom:1px solid var(--line)}
.hero-bg{position:absolute;inset:0;background-size:cover;background-position:center;
  filter:saturate(.95) brightness(.62);opacity:.95}
.hero:after{content:"";position:absolute;inset:0;
  background:linear-gradient(180deg,rgba(7,6,13,.55),rgba(7,6,13,.92) 60%,var(--bg))}
.hero-in{position:relative;z-index:2;padding:96px 24px 88px}
.hero-logo{position:absolute;right:24px;top:50%;transform:translateY(-54%);height:min(46vh,380px);
  width:auto;opacity:.95;filter:drop-shadow(0 30px 70px rgba(139,92,246,.35));
  pointer-events:none}
.hero h1,.hero .lede,.hero .eyebrow,.hero .cta,.hero .stats{position:relative;z-index:2}
.eyebrow{display:flex;align-items:center;gap:12px;color:var(--vio2);font-size:12.5px;
  font-weight:600;letter-spacing:.22em;text-transform:uppercase}
.eyebrow .line{width:28px;height:1px;background:var(--vio2);display:inline-block}
.hero h1{font-size:clamp(38px,5.6vw,66px);line-height:1.06;letter-spacing:-.025em;
  font-weight:800;margin:20px 0 22px;max-width:19ch}
.grad{background:linear-gradient(96deg,var(--vio2),var(--cy));-webkit-background-clip:text;
  background-clip:text;color:transparent}
.lede{color:var(--dim);font-size:17px;max-width:62ch}
.cta{display:flex;gap:12px;margin-top:30px;flex-wrap:wrap}
.btn{display:inline-flex;align-items:center;gap:8px;height:46px;padding:0 22px;border-radius:11px;
  border:1px solid var(--line2);background:rgba(255,255,255,.05);font-size:14px;font-weight:600;
  transition:.16s}
.btn:hover{background:rgba(255,255,255,.1)}
.btn.primary{background:linear-gradient(140deg,rgba(139,92,246,.98),rgba(124,58,237,.92));
  border-color:rgba(167,139,250,.6);box-shadow:0 16px 34px -18px rgba(139,92,246,1)}
.btn.primary:hover{filter:brightness(1.08)}
.stats{display:flex;gap:52px;margin-top:64px;flex-wrap:wrap}
.stats dt{font-size:30px;font-weight:800;letter-spacing:-.02em}
.stats dd{font-size:12.5px;color:var(--dim2);font-weight:500}

/* sections */
.section{padding:84px 0}
.section h2{font-size:clamp(26px,3.2vw,36px);letter-spacing:-.02em;font-weight:800}
.sub{color:var(--dim);margin:12px 0 40px;max-width:70ch}
.grid{display:grid;gap:18px}
.grid.three{grid-template-columns:repeat(3,1fr)}
.grid.two{grid-template-columns:repeat(2,1fr)}
.grid.tools{grid-template-columns:repeat(3,1fr);margin-top:8px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:var(--r);padding:24px}
.card h3{font-size:16px;font-weight:700;margin-bottom:8px}
.card p{color:var(--dim);font-size:14px}
.center{text-align:center;margin-top:36px}

.cat-card{background:var(--panel);border:1px solid var(--line);border-radius:var(--r);padding:22px}
.cat-top{display:flex;justify-content:space-between;align-items:center}
.cat-top h3{font-size:15.5px;font-weight:700}
.count{font-size:12px;color:var(--dim2);border:1px solid var(--line);border-radius:8px;padding:1px 8px}
.cat-card p{color:var(--dim);font-size:13.5px;margin:8px 0 14px}
.chips{display:flex;flex-wrap:wrap;gap:6px}
.chip{font-size:11.5px;padding:3px 9px;border-radius:7px;border:1px solid var(--line);
  color:var(--dim);background:rgba(255,255,255,.03)}
.chip.muted{color:var(--dim2)}

/* screenshots */
.shots{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.shots figure{border:1px solid var(--line);border-radius:var(--r);overflow:hidden;background:var(--panel)}
.shots img{width:100%;height:100%;object-fit:cover;aspect-ratio:16/10}
.shots figcaption{font-size:12px;color:var(--dim2);padding:10px 14px;border-top:1px solid var(--line)}

/* developer */
.dev-card{display:grid;grid-template-columns:1fr auto;gap:32px;align-items:center;
  background:linear-gradient(120deg,rgba(139,92,246,.14),rgba(34,211,238,.06) 60%,transparent);
  border:1px solid var(--line);border-radius:22px;padding:40px}
.dev-card h2{font-size:30px;font-weight:800;letter-spacing:-.02em;margin:10px 0 12px}
.dev-card p{color:var(--dim);max-width:56ch}
.dev-card .btn{margin-top:20px}
.dev-logo{height:130px;width:auto;opacity:.9}

/* page head + tools */
.page-head{padding:70px 24px 18px}
.page-head h1{font-size:clamp(32px,4.4vw,52px);font-weight:800;letter-spacing:-.025em}
.toolbar{margin:28px 0 14px}
#q{width:100%;max-width:520px;height:46px;border-radius:11px;border:1px solid var(--line);
  background:rgba(255,255,255,.04);color:var(--txt);padding:0 16px;font-size:14px;font-family:inherit;
  outline:none}
#q:focus{border-color:rgba(139,92,246,.6);box-shadow:0 0 0 4px rgba(139,92,246,.12)}
.filter{margin:14px 0 8px}
.chip-btn{font-family:inherit;font-size:12.5px;color:var(--dim);background:rgba(255,255,255,.04);
  border:1px solid var(--line);border-radius:9px;padding:7px 12px;cursor:pointer;transition:.15s}
.chip-btn:hover{color:var(--txt)}
.chip-btn.on{color:#fff;border-color:rgba(167,139,250,.6);background:rgba(139,92,246,.22)}
.chip-btn span{color:var(--dim2);font-size:11px}
.count-line{color:var(--dim2);font-size:12.5px;margin-top:6px}
.tool-card{background:var(--panel);border:1px solid var(--line);border-radius:var(--r);padding:20px;
  transition:.18s}
.tool-card:hover{border-color:var(--line2);background:rgba(255,255,255,.055);transform:translateY(-2px)}
.tc-top{display:flex;justify-content:space-between;align-items:center;gap:10px}
.tc-top code{font-size:14.5px;font-weight:600;color:#fff}
.lvl{font-size:10.5px;padding:2px 8px;border-radius:7px;border:1px solid var(--line);white-space:nowrap}
.lvl.l1{color:#6EE7B7;border-color:rgba(110,231,183,.3);background:rgba(52,211,153,.08)}
.lvl.l2{color:#FCD34D;border-color:rgba(252,211,77,.28);background:rgba(251,191,36,.08)}
.lvl.l3{color:#FCA5A5;border-color:rgba(252,165,165,.28);background:rgba(248,113,113,.08)}
.ar{color:var(--vio2);font-size:12.5px;font-weight:600;margin:6px 0 8px;text-align:right}
.tc-desc{color:var(--dim);font-size:13px}
.cmd{margin-top:12px;background:rgba(0,0,0,.42);border:1px solid var(--line);border-radius:10px;
  padding:10px 12px;font-size:11.5px;color:#A5F3FC;overflow:auto;white-space:pre-wrap;word-break:break-all}
.tc-meta{margin-top:10px;font-size:11px;color:var(--dim2)}
.empty{color:var(--dim2);text-align:center;padding:60px 0}

/* docs */
.doc{display:grid;grid-template-columns:220px 1fr;gap:48px;padding-bottom:90px;align-items:start}
.toc{position:sticky;top:96px;display:flex;flex-direction:column;gap:10px;
  border-left:1px solid var(--line);padding-left:18px}
.toc a{color:var(--dim);font-size:13.5px}
.toc a:hover{color:var(--txt)}
.doc-body h2{font-size:22px;font-weight:700;margin:44px 0 14px;letter-spacing:-.01em}
.doc-body h2:first-child{margin-top:0}
.doc-body p,.doc-body li{color:var(--dim);font-size:15px}
.doc-body ul,.doc-body ol{padding-left:20px;display:grid;gap:8px;margin:8px 0 8px}
.code{background:rgba(0,0,0,.45);border:1px solid var(--line);border-radius:12px;padding:16px 18px;
  overflow:auto;margin:14px 0;font-size:12.5px;color:#A5F3FC;line-height:1.85}
.note{font-size:13px;color:#FDE68A;background:rgba(251,191,36,.07);border:1px solid rgba(251,191,36,.22);
  border-radius:10px;padding:12px 14px;margin:12px 0}
.faq dt{font-weight:700;margin-top:20px;font-size:15px}
.faq dd{color:var(--dim);font-size:14.5px;margin-top:6px}

/* download */
.dl-card{display:grid;grid-template-columns:1.4fr .9fr;gap:0;border:1px solid var(--line);
  border-radius:22px;overflow:hidden;background:var(--panel)}
.dl-main{padding:40px}
.dl-main h2{font-size:28px;font-weight:800;margin:10px 0 12px;letter-spacing:-.02em}
.dl-main p{color:var(--dim);max-width:56ch}
.dl-side{padding:34px 30px;border-left:1px solid var(--line);background:rgba(139,92,246,.06)}
.dl-side h3{font-size:13px;letter-spacing:.14em;text-transform:uppercase;color:var(--dim2);margin-bottom:16px}
.spec{list-style:none;display:grid;gap:12px}
.spec li{display:flex;justify-content:space-between;gap:14px;font-size:13px;color:var(--dim);
  border-bottom:1px solid rgba(255,255,255,.05);padding-bottom:10px}
.spec span{color:var(--dim2)}
.spec code{font-size:11.5px;color:#A5F3FC;word-break:break-all}

/* footer */
footer{border-top:1px solid var(--line);background:var(--bg2);padding:44px 0}
.foot{display:grid;grid-template-columns:auto auto 1fr;gap:48px;align-items:start}
.foot-brand{display:flex;align-items:center;gap:12px}
.foot-brand img{height:34px;width:auto}
.foot-brand strong{display:block;letter-spacing:.10em;font-size:14px}
.foot-brand span{font-size:11px;color:var(--dim2);letter-spacing:.16em}
.foot-links{display:flex;flex-direction:column;gap:8px;font-size:13.5px;color:var(--dim)}
.foot-links a:hover{color:var(--txt)}
.foot-meta{text-align:right;color:var(--dim2);font-size:12px;display:grid;gap:6px}
.foot-meta strong{color:var(--dim)}
.foot-meta .trademark{font-size:11.5px;line-height:1.65;opacity:.7;max-width:46ch}

@media(max-width:980px){
  .hero-logo{display:none}
  .grid.three,.grid.tools{grid-template-columns:repeat(2,1fr)}
  .doc{grid-template-columns:1fr}.toc{position:static;flex-direction:row;flex-wrap:wrap;
    border-left:0;border-bottom:1px solid var(--line);padding:0 0 14px}
  .dl-card{grid-template-columns:1fr}.dl-side{border-left:0;border-top:1px solid var(--line)}
  .foot{grid-template-columns:1fr;gap:26px}.foot-meta{text-align:left}
  .dev-card{grid-template-columns:1fr}.dev-logo{height:90px}
}
@media(max-width:720px){
  .nav nav{display:none}.burger{display:block;margin-left:auto}.nav-cta{display:none}
  .nav.open nav{display:flex;position:absolute;top:66px;left:0;right:0;flex-direction:column;
    background:var(--bg2);border-bottom:1px solid var(--line);padding:16px 24px;gap:14px}
  .grid.three,.grid.two,.grid.tools,.shots{grid-template-columns:1fr}
  .hero-in{padding:64px 24px}.stats{gap:28px}.section{padding:60px 0}
  .dl-main,.dev-card{padding:24px}
}
"""

JS = r"""// DEEPLINUX — tool search and filters (no dependencies)
(function () {
  var q = document.getElementById('q');
  var filters = document.getElementById('filters');
  var cards = Array.prototype.slice.call(document.querySelectorAll('#tools .tool-card'));
  var shown = document.getElementById('shown');
  var empty = document.getElementById('empty');
  if (!cards.length) return;
  var state = { cat: 'all', text: '' };

  function apply() {
    var n = 0;
    cards.forEach(function (c) {
      var okCat = state.cat === 'all' || c.dataset.cat === state.cat;
      var okText = !state.text || c.dataset.name.toLowerCase().indexOf(state.text) !== -1;
      var show = okCat && okText;
      c.style.display = show ? '' : 'none';
      if (show) n++;
    });
    if (shown) shown.textContent = n;
    if (empty) empty.hidden = n !== 0;
  }

  if (q) q.addEventListener('input', function () {
    state.text = q.value.trim().toLowerCase();
    apply();
  });

  if (filters) filters.addEventListener('click', function (ev) {
    var b = ev.target.closest('.chip-btn');
    if (!b) return;
    filters.querySelectorAll('.chip-btn').forEach(function (x) { x.classList.remove('on'); });
    b.classList.add('on');
    state.cat = b.dataset.f;
    apply();
  });

  var burger = document.querySelector('.burger');
  var nav = document.querySelector('.nav');
  if (burger && nav) burger.addEventListener('click', function () { nav.classList.toggle('open'); });
})();
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    cat = load()

    missing = [t["id"] for t in cat["tools"] if t["id"] not in EN]
    if missing:
        print("  !! أدوات من غير وصف إنجليزي:", missing)
        return 1

    os.makedirs(ASSETS, exist_ok=True)
    pages = {
        "index.html": index_page(cat),
        "tools.html": tools_page(cat),
        "docs.html": docs_page(cat),
        "download.html": download_page(cat),
    }
    for name, html in pages.items():
        p = os.path.join(SITE, name)
        if a.check:
            have = open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
            if have != html:
                print(f"  !! {name} مش مطابق — شغّل tools/build_site.py")
                return 1
        else:
            open(p, "w", encoding="utf-8").write(html)

    if not a.check:
        open(os.path.join(ASSETS, "style.css"), "w", encoding="utf-8").write(CSS)
        open(os.path.join(ASSETS, "app.js"), "w", encoding="utf-8").write(JS)
        open(os.path.join(SITE, ".nojekyll"), "w").write("")

        copies = {
            os.path.join(BRAND, "logo", "deeplinux-logo-transparent.png"): "logo.png",
            os.path.join(BRAND, "logo", "deeplinux-logo-256.png"): "logo-256.png",
            os.path.join(BRAND, "assets", "deeplinux-wallpaper.png"): "wallpaper.png",
            os.path.join(BRAND, "previews", "preview-grub.png"): "boot.png",
            os.path.join(BRAND, "previews", "preview-login.png"): "login.png",
            os.path.join(BRAND, "previews", "preview-desktop.png"): "desktop.png",
        }
        for src, dst in copies.items():
            if os.path.isfile(src):
                shutil.copyfile(src, os.path.join(ASSETS, dst))
        ui = os.environ.get("DEEPLINUX_UI", "/downloads/dl-ui-desktop.png")
        if os.path.isfile(ui):
            shutil.copyfile(ui, os.path.join(ASSETS, "ui.png"))

    total = sum(os.path.getsize(os.path.join(SITE, f)) for f in os.listdir(SITE)
                if f.endswith(".html"))
    print(f"  ✓ {len(pages)} صفحة، {len(cat['tools'])} أداة، {total/1024:.0f} كيلو HTML → {SITE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

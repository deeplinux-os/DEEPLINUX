#!/bin/bash
# DEEPLINUX 1.0 — أمر واحد: يبني الحزم، يوقّع المستودع، ويجهّز شجرة النشر.
#
#   DEEPLINUX_GPG_KEY=<key id> tools/repo_publish.sh <debs-dir> <out-dir> [iso]
#
# الناتج شجرة جاهزة للنشر على GitHub Pages:
#   <out>/apt/...                 مستودع APT موقّع (InRelease + Release.gpg)
#   <out>/apt/deeplinux-archive-keyring.asc   المفتاح العام
#   <out>/releases/index.html     صفحة الإصدارات بالـSHA256
#
# مفيش توقيع = مفيش نشر. السكربت بيفشل ومابيكمّلش.
set -euo pipefail

DEBS=${1:?استخدم: repo_publish.sh <debs-dir> <out-dir> [iso]}
OUT=${2:?استخدم: repo_publish.sh <debs-dir> <out-dir> [iso]}
ISO=${3:-}
HERE="$(cd "$(dirname "$0")/.." && pwd)"
VERSION="${DEEPLINUX_VERSION:-1.0}"
KEY=${DEEPLINUX_GPG_KEY:-}

[ -n "$KEY" ] || { echo "!! DEEPLINUX_GPG_KEY مش موجود — مفيش مستودع من غير توقيع." >&2; exit 1; }
gpg --list-secret-keys "$KEY" >/dev/null 2>&1 || { echo "!! المفتاح $KEY مش في keyring." >&2; exit 1; }

echo "== 1) بناء المستودع الموقّع"
rm -rf "$OUT/apt"
mkdir -p "$OUT/apt"
"$HERE/tools/build_repo.sh" "$DEBS" "$OUT/apt"

echo "== 2) المفتاح العام جوه المستودع"
gpg --armor --export "$KEY" > "$OUT/apt/deeplinux-archive-keyring.asc"
gpg --export "$KEY" > "$OUT/apt/deeplinux-archive-keyring.gpg"

echo "== 3) صفحة الإصدارات"
mkdir -p "$OUT/releases"
if [ -n "$ISO" ] && [ -f "$ISO" ]; then
  ISO_NAME=$(basename "$ISO")
  ISO_SIZE=$(stat -c %s "$ISO")
  ISO_SHA=$(sha256sum "$ISO" | awk '{print $1}')
else
  ISO_NAME=""; ISO_SIZE=""; ISO_SHA=""
fi
{
  echo '<!DOCTYPE html><html lang="en" dir="ltr"><head><meta charset="utf-8">'
  echo '<meta name="viewport" content="width=device-width, initial-scale=1">'
  echo "<title>Releases — DEEPLINUX OS ${VERSION}</title>"
  echo '<link rel="stylesheet" href="../assets/style.css"></head><body>'
  echo '<main class="wrap" style="padding:48px 0">'
  echo "<h1>DEEPLINUX OS ${VERSION}</h1>"
  echo "<p>Current version: <strong>${VERSION}</strong></p>"
  if [ -n "$ISO_NAME" ]; then
    echo "<h2>ISO</h2><table><tr><th>File</th><td>${ISO_NAME}</td></tr>"
    echo "<tr><th>Size</th><td>${ISO_SIZE} bytes</td></tr>"
    echo "<tr><th>SHA256</th><td><code>${ISO_SHA}</code></td></tr></table>"
  else
    echo "<p>No ISO attached to this build.</p>"
  fi
  if [ -f "$OUT/apt/dists/stable/Release" ]; then
  echo "<h2>APT repository</h2>"
  echo '<pre>deb [signed-by=/usr/share/keyrings/deeplinux-archive-keyring.gpg] '
  echo "https://deeplinux-os.github.io/DEEPLINUX/apt stable main</pre>"
  echo '<p>Key: <a href="../apt/deeplinux-archive-keyring.asc">deeplinux-archive-keyring.asc</a></p>'
  else
    echo "<h2>APT repository</h2>"
    echo "<p>Not published yet in this build. No source line is offered until the"
    echo "repository and its signed Release file are actually online.</p>"
  fi
  echo '</main></body></html>'
} > "$OUT/releases/index.html"

echo "== 4) تحقق من التوقيع"
gpg --verify "$OUT/apt/dists/stable/InRelease" >/dev/null 2>&1 \
  && echo "   InRelease موقّع وصحيح" \
  || { echo "!! التوقيع مش صحيح — مش هنشر" >&2; exit 1; }

echo "جاهز للنشر: $OUT"

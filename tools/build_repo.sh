#!/bin/bash
# DEEPLINUX OS 1.0 — بناء مستودع APT الخاص بالمشروع.
#
# بياخد أي ملفات .deb في مجلد وبيطلع مستودع apt موقّع:
#   dists/stable/main/binary-amd64/{Packages,Packages.gz}
#   dists/stable/Release + InRelease
#
# التوقيع بمفتاح المشروع. المفتاح مش موجود في المستودع ومش بيتولد هنا:
# لازم يكون معاك مفتاح GPG بتاع المشروع، وبعدين:
#   export DEEPLINUX_GPG_KEY="<key id>"
#   tools/build_repo.sh debs/ out/
# لو المفتاح مش موجود، السكربت بيفشل ويقول كده — مش بيطلع مستودع غير موقّع
# والناس تتحايل عليه.
set -euo pipefail

IN=${1:?استخدم: tools/build_repo.sh <مجلد الـdeb> <مجلد الخروج>}
OUT=${2:?استخدم: tools/build_repo.sh <مجلد الـdeb> <مجلد الخروج>}
KEY=${DEEPLINUX_GPG_KEY:-}

[ -d "$IN" ] || { echo "مفيش مجلد اسمه $IN" >&2; exit 1; }
ls "$IN"/*.deb >/dev/null 2>&1 || { echo "مفيش ملفات .deb في $IN" >&2; exit 1; }

if [ -z "$KEY" ]; then
  echo "لازم DEEPLINUX_GPG_KEY — مفيش مستودع من غير توقيع." >&2
  exit 1
fi
gpg --list-secret-keys "$KEY" >/dev/null 2>&1 || {
  echo "المفتاح $KEY مش موجود في keyring بتاعك." >&2; exit 1; }

BIN="$OUT/dists/stable/main/binary-amd64"
mkdir -p "$BIN" "$OUT/pool/main"
cp -f "$IN"/*.deb "$OUT/pool/main/"

cd "$OUT"
apt-ftparchive packages pool > "$BIN/Packages"
gzip -9 -kf "$BIN/Packages"
apt-ftparchive \
  -o APT::FTPArchive::Release::Origin="DEEPLINUX" \
  -o APT::FTPArchive::Release::Label="DEEPLINUX" \
  -o APT::FTPArchive::Release::Suite="stable" \
  -o APT::FTPArchive::Release::Codename="stable" \
  -o APT::FTPArchive::Release::Architectures="amd64" \
  -o APT::FTPArchive::Release::Components="main" \
  release dists/stable > dists/stable/Release

gpg --default-key "$KEY" --clearsign -o dists/stable/InRelease dists/stable/Release
gpg --default-key "$KEY" -abs -o dists/stable/Release.gpg dists/stable/Release

echo "المستودع جاهز في $OUT"
echo "سطر المستخدم في النظام:"
echo "  deb [signed-by=/usr/share/keyrings/deeplinux-archive-keyring.gpg] <URL> stable main"

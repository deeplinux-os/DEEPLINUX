#!/bin/bash
# DEEPLINUX 1.0 — بناء حزم .deb بتاعتنا من شجرة الصورة نفسها.
#
#   tools/build_debs.sh <out-dir>
#
# بتبني حزم المشروع (مش حزم كالي): الإعدادات، مركز التحكم، أدوات الإشعارات،
# ومفتاح المستودع. نفس الملفات اللي في الصورة بالظبط — مصدر واحد للحقيقة.
set -euo pipefail

OUT=${1:?استخدم: build_debs.sh <out-dir>}
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ROOTFS="$ROOT/deeplinux/rootfs"
VERSION="${DEEPLINUX_VERSION:-1.0}"
ARCH=all
mkdir -p "$OUT"
OUT="$(cd "$OUT" && pwd)"

build_one() {
  local name="$1" depends="$2"; shift 2
  local root; root=$(mktemp -d)
  mkdir -p "$root/DEBIAN"

  # كل مسار: bin/ → تنفيذي، غير كده ملف إعداد 644
  local path
  for path in "$@"; do
    local src="$ROOTFS$path"
    [ -e "$src" ] || { echo "!! ناقص في الصورة: $src" >&2; exit 1; }
    case "$path" in
      */bin/*) install -Dm755 "$src" "$root$path" ;;
      *)       install -Dm644 "$src" "$root$path" ;;
    esac
  done

  local size; size=$(du -sk "$root" | awk '{print $1}')
  cat > "$root/DEBIAN/control" <<EOF
Package: $name
Version: $VERSION
Architecture: $ARCH
Maintainer: DEEPLINUX <dev@deeplinux.os>
Installed-Size: $size
Depends: $depends
Section: misc
Priority: optional
Homepage: https://deeplinux-os.github.io/DEEPLINUX/
Description: DEEPLINUX OS $name
 Part of DEEPLINUX OS $VERSION.
EOF
  dpkg-deb --root-owner-group --build "$root" "$OUT/${name}_${VERSION}_${ARCH}.deb" >/dev/null
  rm -rf "$root"
  echo "  $(basename "$OUT/${name}_${VERSION}_${ARCH}.deb")"
}

echo "== بناء الحزم في $OUT"
build_one deeplinux-settings "python3, python3-gi, gir1.2-gtk-3.0, xfconf" \
  /usr/local/bin/deeplinux-settings \
  /usr/local/bin/dl-control-center \
  /usr/local/bin/dl-notify-settings \
  /usr/local/bin/dl-notifyd \
  /usr/local/bin/dl-usb-log \
  /usr/local/bin/dl-firewall \
  /usr/local/bin/dl-update \
  /usr/local/bin/dl-update-notifier \
  /usr/share/applications/deeplinux-control-center.desktop \
  /usr/share/applications/deeplinux-notify-settings.desktop \
  /etc/deeplinux/notifications.conf

build_one deeplinux-keyring "gnupg" \
  /usr/share/keyrings/deeplinux-archive-keyring.gpg \
  /usr/share/keyrings/deeplinux-archive-keyring.asc

ls -l "$OUT"/*.deb

#!/bin/bash
# DEEPLINUX 1.0 — تقسيم الـISO لأجزاء أقل من 2 GiB للنشر على GitHub Releases.
#
#   tools/split_release.sh <iso> <out-dir> [part-size]
#
# الافتراضي 1900M (تحت حد GitHub 2 GiB). بيطلّع:
#   deeplinux-1.0.iso.part-aa, -ab, ...   الأجزاء
#   SHA256SUMS                            بصمة الـISO الكامل + بصمة كل جزء
#   JOIN.txt                              أمر واحد للجمع والتحقق
set -euo pipefail

ISO=${1:?استخدم: split_release.sh <iso> <out-dir> [part-size]}
OUT=${2:?استخدم: split_release.sh <iso> <out-dir> [part-size]}
PART=${3:-1900M}

[ -f "$ISO" ] || { echo "مفيش ملف $ISO" >&2; exit 1; }
mkdir -p "$OUT"
BASE=$(basename "$ISO")

echo "== بصمة الـISO الكامل"
sha256sum "$ISO" > "$OUT/SHA256SUMS"

echo "== التقسيم إلى $PART"
rm -f "$OUT/$BASE".part-*
split -b "$PART" -d -a 2 "$ISO" "$OUT/$BASE.part-"

echo "== بصمات الأجزاء"
( cd "$OUT" && sha256sum "$BASE".part-* >> SHA256SUMS )

PARTS=$(cd "$OUT" && ls "$BASE".part-* | wc -l)
cat > "$OUT/JOIN.txt" <<EOF
DEEPLINUX OS $BASE — $PARTS جزء

Linux / macOS:
  cat $BASE.part-* > $BASE
  sha256sum -c SHA256SUMS --ignore-missing

Windows (PowerShell):
  Get-Content $BASE.part-* -Raw | Set-Content -NoNewline $BASE
  Get-FileHash $BASE -Algorithm SHA256

بصمة الملف الكامل موجودة في أول سطر من SHA256SUMS.
EOF

echo "== الناتج في $OUT"
ls -lh "$OUT" | tail -n +2
echo "عدد الأجزاء: $PARTS"

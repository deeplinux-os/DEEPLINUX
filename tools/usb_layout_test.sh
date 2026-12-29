#!/usr/bin/env bash
# DEEPLINUX — فحص الـISO كفلاشة: الاسم والأيقونة والحماية من الكتابة.
#
#   sudo tools/usb_layout_test.sh /path/to/deeplinux.iso
#
# بيفحص حاجات بتتشاف من غير إقلاع: اسم القسم اللي هيظهر في ويندوز، وجود
# autorun.inf والأيقونة جوه الصورة، وإن قسم النظام مابيقبلش كتابة.
set -uo pipefail

ISO="${1:?usage: usb_layout_test.sh ISO}"
status=0
MNT="$(mktemp -d)"
LOOP=""

cleanup() {
  mountpoint -q "$MNT" && umount "$MNT" 2>/dev/null
  [ -n "$LOOP" ] && losetup -d "$LOOP" 2>/dev/null
  rmdir "$MNT" 2>/dev/null
}
trap cleanup EXIT

echo "== 1) اسم القسم (اللي ويندوز هيقراه)"
LABEL="$(blkid -s LABEL -o value "$ISO" 2>/dev/null || true)"
echo "   label: '${LABEL}'"
if [ "$LABEL" != "DEEPLINUX SYSTEM" ]; then
  echo "!! فشل: الاسم لازم يكون DEEPLINUX SYSTEM"
  status=1
fi

echo "== 2) الأيقونة و autorun.inf جوه الصورة"
LOOP="$(losetup -f --show -P "$ISO")" || { echo "!! losetup فشل"; exit 1; }
PART="${LOOP}p1"; [ -b "$PART" ] || PART="$LOOP"
if mount -o ro "$PART" "$MNT" 2>/dev/null; then
  if [ -f "$MNT/autorun.inf" ]; then
    echo "   autorun.inf: $(tr '\n' ' ' < "$MNT/autorun.inf")"
    grep -qi "icon=deeplinux.ico" "$MNT/autorun.inf" || { echo "!! مفيش سطر الأيقونة"; status=1; }
  else
    echo "!! فشل: مفيش autorun.inf في جذر الصورة"
    status=1
  fi
  [ -f "$MNT/deeplinux.ico" ] || { echo "!! فشل: مفيش deeplinux.ico"; status=1; }

  echo "== 3) قسم النظام ما بيقبلش كتابة"
  if touch "$MNT/should-not-exist" 2>/dev/null; then
    echo "!! فشل: الكتابة نجحت على قسم النظام"
    status=1
  else
    echo "   ✓ الكتابة مرفوضة (نظام ملفات للقراءة فقط)"
  fi
  umount "$MNT"
else
  echo "!! مقدرتش أmount قسم النظام — الفحص ماحصلش"
  status=1
fi

if [ "$status" -eq 0 ]; then
  echo "== النتيجة: نجح"
else
  echo "== النتيجة: فشل"
fi
exit "$status"

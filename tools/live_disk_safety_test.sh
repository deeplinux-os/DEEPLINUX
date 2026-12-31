#!/usr/bin/env bash
# DEEPLINUX — إثبات إن الجلسة الحية مابتلمسش القرص الداخلي.
#
#   tools/live_disk_safety_test.sh /path/to/deeplinux.iso /tmp/shots-safety
#
# الطريقة: بنعمل قرص "داخلي" فيه ملف علامة، بنحسب بصمته، بنقلع الـISO في وضع
# live عادي (نفس اللي مستخدم ويندوز هيشوفه)، بنستنى سطح المكتب، بنطفي الجهاز،
# وبعدها بنقارن البصمة. أي بايت اتغيّر = فشل، ومفيش "غالباً".
set -uo pipefail

ISO="${1:?usage: live_disk_safety_test.sh ISO OUTDIR}"
OUT="${2:?usage: live_disk_safety_test.sh OUTDIR}"
mkdir -p "$OUT"

DISK="$OUT/internal.img"
MON=/tmp/deeplinux-safety-mon.sock
PIDF=/tmp/deeplinux-safety-qemu.pid
LOG="$OUT/serial.log"
rm -f "$DISK" "$MON" "$PIDF" "$LOG"

echo "== 1) قرص داخلي فيه ملف علامة"
truncate -s 512M "$DISK"
mkfs.ext4 -q -F -L INTERNAL "$DISK" || { echo "!! mkfs.ext4 فشل"; exit 1; }
printf 'DEEPLINUX-CANARY %s\n' "$(date -u +%FT%TZ)" > "$OUT/canary.txt"
debugfs -w -R "write $OUT/canary.txt canary.txt" "$DISK" >/dev/null 2>&1 || {
  echo "!! كتابة ملف العلامة فشلت"; exit 1; }

BEFORE="$(sha256sum "$DISK" | awk '{print $1}')"
echo "   before: $BEFORE"

echo "== 2) إقلاع الجلسة الحية (وضع live عادي) مع القرص الداخلي موصّل"
qemu-system-x86_64 \
  -machine q35 -m "${SAFETY_MEM:-4096}" -smp "${SAFETY_CPUS:-2}" \
  -drive file="$DISK",if=virtio,format=raw,cache=none \
  -cdrom "$ISO" -boot d \
  -display none \
  -monitor "unix:$MON,server,nowait" \
  -serial "file:$LOG" \
  -netdev user,id=n0 -device e1000,netdev=n0 \
  -no-reboot -daemonize -pidfile "$PIDF" || { echo "!! QEMU فشل يبدأ"; exit 1; }

send() { printf '%s\n' "$1" | socat - UNIX-CONNECT:"$MON" >/dev/null 2>&1; }
alive() { [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; }
trap 'alive && kill "$(cat "$PIDF")" 2>/dev/null' EXIT

echo "== 3) استنى سطح المكتب (حتى ${SAFETY_WAIT:-600} ثانية)"
sleep 5
send "screendump $OUT/01-boot.ppm"
reached=0
waited=0
while [ "$waited" -lt "${SAFETY_WAIT:-600}" ]; do
  alive || break
  sleep 20
  waited=$((waited+20))
  send "screendump $OUT/live-$waited.ppm"
  # السيريال مالوش علاقة بالديسكتوب الرسومي؛ الدليل هو دقة الشاشة (720×400 نصية
  # مقابل 1280×800 رسومية).
  _w=$(sed -n '2p' "$OUT/live-$waited.ppm" 2>/dev/null | tr -s ' ' | cut -d' ' -f1)
  case "$_w" in
    ''|*[!0-9]*) : ;;
    *) [ "$_w" -ge 1024 ] && { reached=1; break; } ;;
  esac
  if grep -qiE "lightdm|xfce|deeplinux login" "$LOG" 2>/dev/null; then
    reached=1
    break
  fi
done
send "screendump $OUT/02-desktop.ppm"
echo "   reached desktop: $reached (after ${waited}s)"

echo "== 4) إغلاق نظيف"
send "system_powerdown"
for _ in $(seq 1 30); do alive || break; sleep 2; done
alive && { echo "   !! ماقفلش لوحده، بنقفله بالقوة"; send "quit"; sleep 3; }
alive && kill "$(cat "$PIDF")" 2>/dev/null
sleep 2

echo "== 5) مقارنة البصمة"
AFTER="$(sha256sum "$DISK" | awk '{print $1}')"
echo "   after:  $AFTER"

status=0
if [ "$BEFORE" != "$AFTER" ]; then
  echo "!! فشل: القرص الداخلي اتغيّر — الجلسة الحية لمسته"
  echo "   ده ممنوع: المستخدم اللي بيجرّب من فلاشة على ويندوز مايتلمسش الهارد بتاعه."
  status=1
else
  echo "   ✓ القرص الداخلي زي ما هو بالبايت، مفيش أي كتابة عليه"
fi

if ! debugfs -R "stat canary.txt" "$DISK" 2>/dev/null | grep -q "Inode:"; then
  echo "!! فشل: ملف العلامة مش موجود بعد الإقلاع"
  status=1
fi

if [ "$reached" -ne 1 ]; then
  echo "   ملاحظة: ماقدرتش أتأكد إن الجلسة وصلت سطح المكتب من السيريال —"
  echo "   بص على $OUT/02-desktop.ppm قبل ما تعتبر النتيجة نهائية."
  status=1
fi

ls -la "$OUT"
exit "$status"

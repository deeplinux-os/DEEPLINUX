#!/usr/bin/env bash
# DEEPLINUX — إقلاع حقيقي للـISO في QEMU بدون شاشة، ولقطات من شاشة الجهاز نفسه.
#
#   tools/boot_test.sh /path/to/deeplinux.iso /tmp/shots
#
# الصور بتتسحب بأمر screendump من QEMU monitor (لقطة حقيقية من framebuffer الجهاز)،
# والقوائم بتتحرك بـsendkey. مفيش أي رسم أو تمثيل هنا.
set -uo pipefail

ISO="${1:?usage: boot_test.sh ISO OUTDIR}"
OUT="${2:?usage: boot_test.sh ISO OUTDIR}"
mkdir -p "$OUT"
MON=/tmp/deeplinux-mon.sock
LOG="$OUT/serial.log"
PIDF=/tmp/deeplinux-qemu.pid
rm -f "$MON" "$LOG" "$PIDF"

MEM="${BOOT_MEM:-3072}"
CPUS="${BOOT_CPUS:-2}"

echo "== QEMU: $ISO (mem ${MEM}M, ${CPUS} vcpu, TCG)"
qemu-system-x86_64 \
  -machine q35 -m "$MEM" -smp "$CPUS" \
  -cdrom "$ISO" -boot d \
  -display none \
  -monitor "unix:$MON,server,nowait" \
  -serial "file:$LOG" \
  -netdev user,id=n0 -device e1000,netdev=n0 \
  -no-reboot -daemonize -pidfile "$PIDF" || { echo "QEMU فشل يبدأ"; exit 1; }

sleep 3
send() { printf '%s\n' "$1" | socat - UNIX-CONNECT:"$MON" >/dev/null 2>&1; }
shot() { send "screendump $OUT/$1.ppm"; sleep 2; }
key()  { send "sendkey $1"; sleep "${2:-0.5}"; }
alive() { [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; }
waitfor() { local n="$1"; while [ "$n" -gt 0 ]; do alive || { echo "  !! الجهاز وقف"; return 1; }; sleep 10; n=$((n-10)); done; }

echo "== 1) إمساك قائمة الإقلاع (العدّاد في GRUB 5 ثواني — بنبعت Esc بدري وبنكرر)"
for i in $(seq 1 24); do
  key esc 0.3
  sleep 1
  case "$i" in 6|12|18|24) shot "01-grub-$i" ;; esac
done
shot 01-grub-menu

echo "== 2) اختيار Install DEEPLINUX OS (خامس إدخال) وبدء الإقلاع"
for _ in 1 2 3 4; do key Down 0.7; done
shot 02-grub-install-selected
key ret 1

echo "== 3) شاشة الإقلاع"
waitfor 120
shot 03-boot
waitfor 180
shot 04-boot2

echo "== 4) استنى النظام/المثبّت"
for i in 5 6 7 8 9 10; do
  waitfor 150
  shot "0$i-later-$i"
  alive || break
done

echo "== 5) الحكم: هل الإقلاع وصل فعلاً؟"
verdict=0
if grep -qiE "lightdm|slick-greeter|xfce|calamares" "$LOG" 2>/dev/null; then
  echo "   ✓ سيريال الجهاز بيقول إن الجلسة/المثبّت اشتغل"
else
  echo "!! فشل: السيريال مافيهوش أي أثر لسطح المكتب أو المثبّت — الإقلاع ما وصلش"
  tail -30 "$LOG" 2>/dev/null
  verdict=1
fi
# آخر لقطة لازم تكون فيها رسم فعلي، مش شاشة سودة
last=$(ls -1 "$OUT"/*.ppm 2>/dev/null | tail -1)
if [ -n "$last" ]; then
  size=$(stat -c %s "$last")
  if [ "$size" -lt 100000 ]; then
    echo "!! فشل: آخر لقطة ($(basename "$last")) حجمها $size بايت — شاشة سودة"
    verdict=1
  else
    echo "   ✓ آخر لقطة فيها محتوى ($size بايت)"
  fi
fi

echo "== 6) إغلاق"
send "quit"
sleep 2
alive && kill "$(cat "$PIDF")" 2>/dev/null
ls -la "$OUT"
exit "$verdict"

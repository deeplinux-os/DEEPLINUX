#!/usr/bin/env bash
# DEEPLINUX — إقلاع حقيقي للـISO في QEMU بدون شاشة، ولقطات من شاشة الجهاز نفسه.
#
#   tools/boot_test.sh /path/to/deeplinux.iso /tmp/shots
#
# بيسحب الصور بأمر screendump من QEMU monitor (لقطة حقيقية من framebuffer الجهاز)،
# وبيحرّك القوائم بـsendkey. مفيش أي رسم أو تمثيل هنا.
set -uo pipefail

ISO="${1:?usage: boot_test.sh ISO OUTDIR}"
OUT="${2:?usage: boot_test.sh ISO OUTDIR}"
mkdir -p "$OUT"
MON=/tmp/deeplinux-mon.sock
LOG="$OUT/serial.log"
rm -f "$MON" "$LOG"

MEM="${BOOT_MEM:-3072}"
CPUS="${BOOT_CPUS:-2}"

echo "== QEMU: $ISO (mem ${MEM}M, ${CPUS} vcpu, TCG — مفيش KVM على الـrunner)"
qemu-system-x86_64 \
  -machine q35 -m "$MEM" -smp "$CPUS" \
  -cdrom "$ISO" -boot d \
  -display none \
  -monitor "unix:$MON,server,nowait" \
  -serial "file:$LOG" \
  -netdev user,id=n0 -device e1000,netdev=n0 \
  -no-reboot -daemonize -pidfile /tmp/deeplinux-qemu.pid || {
    echo "QEMU فشل يبدأ"; exit 1; }

sleep 3
send() { printf '%s\n' "$1" | socat - UNIX-CONNECT:"$MON" >/dev/null 2>&1; }
shot() { send "screendump $OUT/$1.ppm"; sleep 2; }
key()  { send "sendkey $1"; sleep "${2:-0.6}"; }
alive() { kill -0 "$(cat /tmp/deeplinux-qemu.pid 2>/dev/null)" 2>/dev/null; }

waitfor() { # waitfor SECONDS
  local n="$1"
  while [ "$n" -gt 0 ]; do
    alive || { echo "  !! الجهاز وقف"; return 1; }
    sleep 10; n=$((n-10))
  done
  return 0
}

echo "== 1) قائمة الإقلاع (GRUB)"
waitfor 40
shot 01-grub

echo "== 2) اختيار Install DEEPLINUX OS (خامس إدخال) وبدء الإقلاع"
for _ in 1 2 3 4; do key Down 0.8; done
shot 02-grub-install-selected
key ret 1

echo "== 3) شاشة الإقلاع / splash"
waitfor 120
shot 03-boot
waitfor 180
shot 04-boot2

echo "== 4) استنى سطح المكتب والمثبّت يفتح"
for i in 5 6 7 8 9 10; do
  waitfor 180
  shot "0$i-boot-$i"
  alive || break
done

echo "== 5) إغلاق الجهاز"
send "quit"
sleep 2
kill "$(cat /tmp/deeplinux-qemu.pid 2>/dev/null)" 2>/dev/null
ls -la "$OUT"

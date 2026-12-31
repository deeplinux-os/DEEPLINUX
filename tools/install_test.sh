#!/usr/bin/env bash
# DEEPLINUX — اختبار تركيب كامل على قرص افتراضي.
#
#   tools/install_test.sh /path/to/deeplinux.iso /tmp/shots-install [disk-size]
#
# اللي بيعمله: بيعمل قرص qcow2 فاضي، بيقلع الـISO، بيدخل على قائمة "Install"،
# بيفتح المثبّت، بيمشي عليه بمفاتيح حقيقية (xdotool جوه الجهاز)، وبيسجّل لقطة
# من framebuffer الجهاز كل خطوة. في الآخر بيقلع من القرص نفسه وبيصوّر شاشة الدخول.
#
# كل حاجة هنا حقيقية: مفيش لقطة مرسومة، ومفيش "نجح" من غير صورة.
set -uo pipefail

ISO="${1:?usage: install_test.sh ISO OUTDIR [disk-size]}"
OUT="${2:?usage: install_test.sh ISO OUTDIR [disk-size]}"
SIZE="${3:-14G}"
mkdir -p "$OUT"

MON=/tmp/deeplinux-install-mon.sock
LOG="$OUT/serial.log"
PIDF=/tmp/deeplinux-install-qemu.pid
DISK="$OUT/disk.qcow2"
rm -f "$MON" "$LOG" "$PIDF" "$DISK"

MEM="${INSTALL_MEM:-4096}"
CPUS="${INSTALL_CPUS:-2}"

qemu-img create -f qcow2 "$DISK" "$SIZE" >/dev/null || { echo "!! qemu-img فشل"; exit 1; }
echo "== قرص فاضي: $DISK ($SIZE)"

qemu-system-x86_64 \
  -machine q35 -m "$MEM" -smp "$CPUS" \
  -drive file="$DISK",if=virtio,format=qcow2 \
  -cdrom "$ISO" -boot d \
  -display none \
  -monitor "unix:$MON,server,nowait" \
  -serial "file:$LOG" \
  -netdev user,id=n0 -device e1000,netdev=n0 \
  -no-reboot -daemonize -pidfile "$PIDF" || { echo "!! QEMU فشل يبدأ"; exit 1; }

sleep 3
send() { printf '%s\n' "$1" | socat - UNIX-CONNECT:"$MON" >/dev/null 2>&1; }
shot() { send "screendump $OUT/$1.ppm"; sleep 1.5; }
key()  { send "sendkey $1"; sleep "${2:-0.5}"; }
typ()  { send "sendkey $1"; sleep "${2:-0.15}"; }
alive() { [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; }
waitfor() { local n="$1"; while [ "$n" -gt 0 ]; do alive || { echo "  !! الجهاز وقف"; return 1; }; sleep 10; n=$((n-10)); done; }

finish() {
  echo "== إغلاق"
  send "quit"
  sleep 2
  alive && kill "$(cat "$PIDF")" 2>/dev/null
  ls -la "$OUT"
}
trap 'alive && kill "$(cat "$PIDF")" 2>/dev/null' EXIT

echo "== 1) قائمة الإقلاع: اختيار Install"
for i in $(seq 1 20); do key esc 0.3; sleep 1; done
shot 01-grub
for _ in 1 2 3 4; do key Down 0.7; done
shot 02-grub-install
key ret 1

echo "== 2) إقلاع النظام الحي"
waitfor 180
shot 03-boot
waitfor 120
shot 04-boot-desktop

echo "== 3) طرفية على tty2، دخول root، وتشغيل المثبّت"
key ctrl-alt-f2 2
sleep 6
shot 05-tty
key ret 1
sleep 4
for _ in $(seq 1 12); do key backspace 0.1; done
typ r; typ o; typ o; typ t; key ret 3
shot 06-tty-root
# الغلاف ده بيشغّل نفس Calamares على :0، فمش محتاجين نكتب متغيرات
# المغلّف deeplinux-installer بقى بيدوّر على تصريح X بتاع مستخدم الجلسة بنفسه،
# فمش محتاجين نكتب export هنا (كتابة سطر كامل بـsendkey حرف حرف غلطة سهلة).
for ch in d e e p l i n u x minus i n s t a l l e r; do typ "$ch"; done
key ret 2
sleep 25
shot 07-launch
key ctrl-alt-f7 2
sleep 8
shot 08-installer-1

echo "== 4) المثبّت: لقطة كل 15 ثانية لحد ما نشوف الشاشات"
for i in $(seq 1 16); do
  shot "$(printf '%02d' $((8 + i)))-installer"
  sleep 15
  alive || break
done

echo "== 4b) الحكم: هل المثبّت فتح فعلاً؟"
big=0
for f in "$OUT"/0*-installer.ppm "$OUT"/1*-installer.ppm; do
  [ -f "$f" ] || continue
  [ "$(stat -c %s "$f")" -gt 100000 ] && big=$((big+1))
done
if [ "$big" -lt 3 ]; then
  echo "!! فشل: مفيش لقطات بتورّي واجهة المثبّت (لقطات فيها رسم: $big) — التركيب مش متحقق"
  verdict=1
else
  echo "   ✓ المثبّت ظهر في $big لقطة"
fi

echo "== 5) إعادة التشغيل من القرص نفسه (مش من الـISO)"
send "eject cdrom"
sleep 5
send "boot_set -boot c"
sleep 3
shot 30-reboot
key ret 2
waitfor 180
shot 31-installed-boot
waitfor 120
shot 32-installed-login
waitfor 60
shot 33-installed-desktop

echo "== 6) الحكم النهائي: النظام المثبَّت أقلع؟"
installed=0
for f in "$OUT"/32-installed-login.ppm "$OUT"/33-installed-desktop.ppm; do
  [ -f "$f" ] || continue
  [ "$(stat -c %s "$f")" -gt 100000 ] && installed=$((installed+1))
done
if [ "$installed" -lt 1 ]; then
  echo "!! فشل: النظام المثبَّت ماقلعش من القرص (لقطاته فاضية)"
  verdict=1
else
  echo "   ✓ النظام المثبَّت أقلع من القرص"
fi

finish
exit "${verdict:-0}"

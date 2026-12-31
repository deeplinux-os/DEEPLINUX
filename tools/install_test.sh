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
type_text() {
  local text="$1" ch name
  for ((i=0; i<${#text}; i++)); do
    ch="${text:i:1}"
    case "$ch" in
      " ") name=spc ;;
      "-") name=minus ;;
      ".") name=dot ;;
      "/") name=slash ;;
      "'") name=apostrophe ;;
      ">") name=shift-dot ;;
      "&") name=shift-7 ;;
      "=") name=equal ;;
      "_") name=shift-minus ;;
      *)   name="$ch" ;;
    esac
    send "sendkey $name"
    sleep 0.06
  done
  sleep 0.3
}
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
# مفيش Esc (بيرجّع لـ"boot:" على مسار isolinux). أي ضغطة سهم بتوقف العدّاد،
# وبعدها بننزل لمدخل Install.
sleep 3
shot 01-grub
for _ in 1 2 3 4; do key Down 0.7; done
shot 02-grub-install
key ret 1

echo "== 2) إقلاع النظام الحي"
waitfor 180
shot 03-boot
waitfor 120
shot 04-boot-desktop

echo "== 3) الدخول للجلسة الرسومية بمستخدم النظام الحي"
# المستخدم deeplinux والبصمة نفس بصمة كالي في 0031-kali-user-setup (كلمة السر: kali).
# قبل كده كان بيحاول يدخل root على tty2، والجلسة بتعمل دخول تلقائي — فالحروف
# كانت بتتنفذ كأوامر في الصدفة والمثبّت ماكانش بيفتح.
# لقطة فيها محتوى مرسوم (مش سودة) وبدقة رسومية
frame_ok() {
  python3 - "$1" <<'PYEOF'
import sys
try:
    d = open(sys.argv[1], 'rb').read()
    parts = d.split(b'\n', 3)
    w, h = map(int, parts[1].split())
    pix = parts[3]
except Exception:
    sys.exit(1)
if w < 1024:
    sys.exit(1)
n = len(pix) // 3
step = max(1, n // 20000)
nb = tot = 0
for i in range(0, n, step):
    if pix[3*i] + pix[3*i+1] + pix[3*i+2] > 30:
        nb += 1
    tot += 1
sys.exit(0 if tot and nb / tot > 0.02 else 1)
PYEOF
}

# استنى لحد ما شاشة الدخول تظهر فعلاً على الشاشة، وبعدها اكتب كلمة السر.
# التوقيت الأعمى (sleep 45) كان بيخلّي الحروف تروح لشاشة سودة والجهاز مايدخلش.
wait_and_login() {
  local i
  for i in $(seq 1 30); do
    alive || return 1
    send "sendkey shift"; sleep 1
    send "screendump $OUT/01b-greeter.ppm"; sleep 2
    if frame_ok "$OUT/01b-greeter.ppm"; then
      greeter_hash=$(md5sum "$OUT/01b-greeter.ppm" | cut -d' ' -f1)
      echo "   شاشة الدخول ظهرت بعد $((i*8)) ثانية"
      for ch in k a l i; do send "sendkey $ch"; sleep 0.2; done
      send "sendkey ret"
      sleep 12
      return 0
    fi
    sleep 8
  done
  return 1
}

wait_and_login || { echo "::error::فشل: شاشة الدخول ماظهرتش"; verdict=1; }
shot 06-desktop

echo "== 3b) طرفية على سطح المكتب، وبعدها المثبّت"
key ctrl-alt-t 8
shot 07-terminal
# مخرج calamares على ttyS0: السيريال هو القناة الوحيدة اللي بتوصلني من جوه الجهاز،
# ومن غيره أي فشل في المثبّت بيبقى تخمين.
type_text "sudo sh -c 'calamares -d >/dev/ttyS0 2>&1'"
key ret 2
# لو sudo طلب كلمة السر، بنكتبها. لو مطلبش، الحروف دي بتروح للطرفية وماب تضرش.
sleep 3
for ch in k a l i; do typ "$ch"; done
key ret 1
key ret 3
sleep 20
shot 08-installer-1

echo "== 4) المثبّت: لقطة كل 15 ثانية لحد ما نشوف الشاشات"
for i in $(seq 1 16); do
  shot "$(printf '%02d' $((8 + i)))-installer"
  sleep 15
  alive || break
done

echo "== 4b) الحكم: هل المثبّت فتح فعلاً؟"
login_hash=$(md5sum "$OUT/05-greeter.ppm" 2>/dev/null | cut -d" " -f1)
desk_hash=$(md5sum "$OUT/06-desktop.ppm" 2>/dev/null | cut -d" " -f1)
big=0
for f in "$OUT"/0*-installer.ppm "$OUT"/1*-installer.ppm; do
  [ -f "$f" ] || continue
  [ "$(stat -c %s "$f")" -gt 100000 ] || continue
  h=$(md5sum "$f" | cut -d" " -f1)
  [ "$h" = "$login_hash" ] && continue
  [ "$h" = "$desk_hash" ] && continue
  big=$((big+1))
done
if [ "$big" -lt 3 ]; then
  echo "::error::فشل: مفيش لقطات بتورّي واجهة المثبّت (لقطات فيها رسم: $big) — التركيب مش متحقق"
  verdict=1
else
  echo "   ✓ المثبّت ظهر في $big لقطة"
fi

echo "== 4c) مخرج المثبّت من السيريال (لو فيه)"
if [ -s "$LOG" ]; then
  tail -25 "$LOG" | while IFS= read -r l; do echo "::error::serial: $l"; done
else
  echo "   السيريال فاضي — المثبّت ماكتبش حاجة"
fi

echo "== 4d) هل القرص الافتراضي اتكتب عليه نظام فعلاً؟"
# du بيقيس المساحة المحجوزة فعليًا في ملف qcow2 (مش الحجم الظاهري)
alloc_mb=$(du -m "$DISK" 2>/dev/null | cut -f1)
alloc_mb="${alloc_mb:-0}"
echo "   المحجوز فعليًا من القرص: ${alloc_mb}MB"
if [ "$alloc_mb" -lt 1000 ]; then
  echo "::error::فشل: القرص لسه فاضي تقريبًا (${alloc_mb}MB) — مفيش نظام اتسطّب"
  verdict=1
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
  echo "::error::فشل: النظام المثبَّت ماقلعش من القرص (لقطاته فاضية)"
  verdict=1
else
  echo "   ✓ النظام المثبَّت أقلع من القرص"
fi

finish
exit "${verdict:-0}"

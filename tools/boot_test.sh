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

wait_for_menu() {
  local i prev="" cur
  for i in $(seq 1 40); do
    alive || return 1
    # أي ضغطة بتصفّر عدّاد القائمة (5 ثواني)، فبنبعت Down+Up (صافي صفر) كل دورة
    # عشان القائمة ما تقلعش لوحدها وإحنا بنستنى.
    send "sendkey Down"; sleep 0.2; send "sendkey Up"; sleep 0.2
    send "screendump $OUT/.menu-probe.ppm" >/dev/null 2>&1; sleep 2
    cur=$(md5sum "$OUT/.menu-probe.ppm" 2>/dev/null | cut -d' ' -f1)
    if [ -n "$prev" ] && [ "$cur" = "$prev" ] && [ "$(stat -c %s "$OUT/.menu-probe.ppm" 2>/dev/null || echo 0)" -gt 20000 ]; then
      return 0
    fi
    prev="$cur"
    sleep 2
  done
  return 1
}

echo "== 1) القائمة بتظهر لوحدها ٥ ثواني"
# مفيش Esc هنا: على مسار isolinux أي ضغطة بتوقف العدّاد، وEsc بيرجّع لـ"boot:"
# والجهاز ما بيقلعش خالص — ده اللي كان بيخلّي الاختبار يفشل.
sleep 3
shot 01-grub-menu

echo "== 2) الإقلاع من المدخل الافتراضي (live)"
# الاختبار ده عن الإقلاع مش عن التسطيب: بنسيب القائمة تقلع لوحدها. قبل كده
# كنا بنضغط أسهم قبل ما القائمة تظهر أصلاً، فالضغطات كانت بتروح للفراغ
# والنتيجة كانت نفسها — نجاح بالحظ.
wait_for_menu || echo "::warning::قائمة الإقلاع ماظهرتش — بنكمل بالافتراضي"
shot 02-grub-default-selected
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

echo "== 5) الحكم: هل الإقلاع وصل فعلاً؟"
# السيريال مالوش علاقة بالجلسة الرسومية، والحجم مش دليل (PPM دايمًا بنفس الحجم).
# الدليل: لقطة 1280×800 وفيها بكسلات مرسومة.
verdict=0
ok=0
for f in "$OUT"/*.ppm; do
  [ -f "$f" ] || continue
  if frame_ok "$f"; then ok=$((ok+1)); fi
done
if [ "$ok" -gt 0 ]; then
  echo "   ✓ فيه $ok لقطة بدقة رسومية وفيها محتوى مرسوم"
else
  echo "!! فشل: مفيش ولا لقطة بتورّي شاشة رسومية فيها محتوى — الإقلاع ما وصلش"
  tail -20 "$LOG" 2>/dev/null
  verdict=1
fi

echo "== 6) إغلاق"
send "quit"
sleep 2
alive && kill "$(cat "$PIDF")" 2>/dev/null
ls -la "$OUT"
exit "$verdict"

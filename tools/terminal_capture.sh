#!/usr/bin/env bash
# DEEPLINUX — لقطات حقيقية للطرفية من إقلاع حقيقي.
#
#   tools/terminal_capture.sh /path/to/deeplinux.iso /tmp/shots-terminal
#
# بيفتح الجلسة الحية، بيفتح الطرفية بـCtrl+Alt+T، بيشغّل أوامر حقيقية،
# وبياخد لقطة من framebuffer الجهاز نفسه في كل خطوة. مفيش رسم ولا محاكاة.
set -uo pipefail

ISO="${1:?usage: terminal_capture.sh ISO OUTDIR}"
OUT="${2:?usage: terminal_capture.sh ISO OUTDIR}"
mkdir -p "$OUT"
MON=/tmp/deeplinux-term-mon.sock
PIDF=/tmp/deeplinux-term-qemu.pid
LOG="$OUT/serial.log"
rm -f "$MON" "$PIDF" "$LOG"

qemu-system-x86_64 \
  -machine q35 -m "${TERM_MEM:-4096}" -smp "${TERM_CPUS:-2}" \
  -cdrom "$ISO" -boot d \
  -display none \
  -monitor "unix:$MON,server,nowait" \
  -serial "file:$LOG" \
  -netdev user,id=n0 -device e1000,netdev=n0 \
  -no-reboot -daemonize -pidfile "$PIDF" || { echo "!! QEMU فشل يبدأ"; exit 1; }

send() { printf '%s\n' "$1" | socat - UNIX-CONNECT:"$MON" >/dev/null 2>&1; }
shot() { send "screendump $OUT/$1.ppm"; sleep 2; }
key()  { send "sendkey $1"; sleep "${2:-0.4}"; }
alive() { [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; }
trap 'alive && kill "$(cat "$PIDF")" 2>/dev/null' EXIT

# حروف sendkey: الحروف والأرقام بأسمائها، والباقي بأسماء QEMU
type_text() {
  local text="$1" ch name
  for (( i=0; i<${#text}; i++ )); do
    ch="${text:$i:1}"
    case "$ch" in
      " ") name=spc ;;
      "-") name=minus ;;
      ".") name=dot ;;
      "/") name=slash ;;
      "_") name=shift-minus ;;
      *)   name="$ch" ;;
    esac
    send "sendkey $name"
    sleep 0.06
  done
  sleep 0.3
}

echo "== 1) قائمة الإقلاع: بنسيبها تقلع لوحدها (أول إدخال هو الحي)"
# مفيش Esc: على مسار isolinux الضغط بيرجّع لـ"boot:" والجهاز ما بيقلعش.
sleep 3
shot 01-grub

echo "== 2) استنى سطح المكتب"
# سطح المكتب رسومي على tty7، فمفيش أي سطر عنه على السيريال — البحث في السيريال
# كان بيفشل دايمًا. الدليل الصح هو دقة الشاشة نفسها: نصّية 720×400، رسومية 1280×800.
desktop_on_screen() {
  rm -f "$OUT/probe.ppm"
  send "screendump $OUT/probe.ppm"
  sleep 2
  [ -s "$OUT/probe.ppm" ] || return 1
  _w=$(sed -n '2p' "$OUT/probe.ppm" | tr -s ' ' | cut -d' ' -f1)
  case "$_w" in ''|*[!0-9]*) return 1 ;; esac
  [ "$_w" -ge 1024 ]
}
waited=0
reached=0
while [ "$waited" -lt "${TERM_WAIT:-540}" ]; do
  alive || break
  sleep 20; waited=$((waited+20))
  if desktop_on_screen; then
    reached=1; break
  fi
done
shot 02-desktop
if [ "$reached" -ne 1 ]; then
  echo "!! فشل: الجلسة الحية ما وصلتش سطح المكتب — اللقطات مش دليل على حاجة"
  tail -40 "$LOG" 2>/dev/null
  exit 1
fi

echo "== 3) الطرفية: Ctrl+Alt+T"
key ctrl-alt-t 6
shot 03-terminal

echo "== 4) dl-bench (قياس حقيقي على الجهاز)"
type_text "dl-bench"
key ret 1
sleep 12
shot 04-dl-bench

echo "== 5) تقسيم الشاشة: Ctrl+Shift+minus + der3"
key ctrl-shift-minus 3
type_text "der3 doctor"
key ret 1
sleep 6
shot 05-split-der3

# فحص إن اللقطات مش شاشة سودة: لقطة سطح المكتب لازم تكون أكبر من 8 كيلوبايت
for f in 02-desktop.ppm 03-terminal.ppm; do
  [ -f "$OUT/$f" ] || { echo "!! فشل: مفيش لقطة $f"; exit 1; }
  size=$(stat -c %s "$OUT/$f")
  if [ "$size" -lt 100000 ]; then
    echo "!! فشل: $f حجمه $size بايت — ده مش سطح مكتب مرسوم"
    exit 1
  fi
done
echo "== اللقطات فيها محتوى فعلي"

echo "== 6) إغلاق"
send "system_powerdown"
for _ in $(seq 1 20); do alive || break; sleep 2; done
alive && kill "$(cat "$PIDF")" 2>/dev/null
ls -la "$OUT"

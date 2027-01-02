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
SER=/tmp/deeplinux-term-ser.sock
SERIN=/tmp/deeplinux-term-ser.in
PIDF=/tmp/deeplinux-term-qemu.pid
LOG="$OUT/serial.log"
rm -f "$MON" "$SER" "$SERIN" "$PIDF" "$LOG"

qemu-system-x86_64 \
  -machine q35 -m "${TERM_MEM:-4096}" -smp "${TERM_CPUS:-2}" \
  -cdrom "$ISO" -boot d \
  -display none \
  -monitor "unix:$MON,server,nowait" \
  -serial "unix:$SER,server=on,wait=off" \
  -netdev user,id=n0 -device e1000,netdev=n0 \
  -no-reboot -daemonize -pidfile "$PIDF" || { echo "!! QEMU فشل يبدأ"; exit 1; }

send() { printf '%s\n' "$1" | socat - UNIX-CONNECT:"$MON" >/dev/null 2>&1; }
# كونسول سيريال قابل للكتابة: نشوف النوافذ المفتوحة بالاسم من جوه الجهاز
rm -f "$SERIN"; mkfifo "$SERIN"
( socat UNIX-CONNECT:"$SER" - < "$SERIN" >> "$LOG" 2>/dev/null ) &
SER_PID=$!
exec 9>"$SERIN"
ser() { printf '%s\r' "$1" >&9; }
shot() { send "sendkey shift"; sleep 1; send "screendump $OUT/$1.ppm"; sleep 2; }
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
      for ch in d e e p l i n u x; do send "sendkey $ch"; sleep 0.2; done
      send "sendkey ret"
      sleep 12
      return 0
    fi
    sleep 8
  done
  return 1
}

echo "== 1b) شاشة الدخول: بنستنى ظهورها فعلاً وبعدها بندخل"
# التوقيت الأعمى كان بيخلّي الحروف تروح لشاشة سودة. دلوقتي بنستنى لقطة فيها
# محتوى، وبعدها بنكتب كلمة سر مستخدم النظام الحي (deeplinux).
wait_and_login || { echo "!! فشل: شاشة الدخول ماظهرتش"; exit 1; }

echo "== 2) استنى سطح المكتب"
# سطح المكتب رسومي على tty7، فمفيش أي سطر عنه على السيريال — البحث في السيريال
# كان بيفشل دايمًا. الدليل الصح هو دقة الشاشة نفسها: نصّية 720×400، رسومية 1280×800.
# دليل "الشاشة فيها محتوى" مش الحجم ولا الدقة لوحدهم: لقطة 1280×800 ممكن تكون
# سودة بالكامل (شاشة مبطّية). بنعدّ البكسلات غير السودة في اللقطة نفسها.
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

desktop_on_screen() {
  rm -f "$OUT/probe.ppm"
  # أي ضغطة بترجّع الشاشة من التبطيط قبل التصوير
  send "sendkey shift"; sleep 1
  send "screendump $OUT/probe.ppm"
  sleep 2
  [ -s "$OUT/probe.ppm" ] || return 1
  frame_ok "$OUT/probe.ppm" || return 1
  # لازم تكون شاشة مختلفة عن شاشة الدخول، وإلا يبقى لسه مادخلناش
  if [ -n "${greeter_hash:-}" ]; then
    _h=$(md5sum "$OUT/probe.ppm" | cut -d' ' -f1)
    [ "$_h" = "$greeter_hash" ] && return 1
  fi
  return 0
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

# هل في نافذة اتفتحت؟ بنقارن وسط الشاشة دلوقتي بسطح المكتب اللي اتلقط قبلها.
# (الخلفية عندنا غامقة أصلاً، فقياس "نسبة السواد" كان هيقول أي كلام.)
window_open_hint() {  # $1 = لقطة الأساس (قبل الضغط)
  send "screendump $OUT/.term-probe.ppm" >/dev/null 2>&1 || return 1
  python3 - "$OUT/${1:-02-desktop.ppm}" "$OUT/.term-probe.ppm" <<'PYEOF'
import sys
def load(p):
    d = open(p, 'rb').read()
    parts = d.split(b'\n', 3)
    w, h = map(int, parts[1].split())
    return w, h, parts[3]
try:
    w1, h1, a = load(sys.argv[1])
    w2, h2, b = load(sys.argv[2])
except Exception:
    sys.exit(1)
if (w1, h1) != (w2, h2):
    sys.exit(0)
x0, x1 = int(w1 * 0.2), int(w1 * 0.8)
y0, y1 = int(h1 * 0.2), int(h1 * 0.8)
diff = tot = 0
for y in range(y0, y1, 4):
    for x in range(x0, x1, 4):
        i = 3 * (y * w1 + x)
        if abs(a[i] - b[i]) + abs(a[i+1] - b[i+1]) + abs(a[i+2] - b[i+2]) > 60:
            diff += 1
        tot += 1
# نافذة طرفية بتغطي مساحة كبيرة. نافذة خطأ صغيرة (~٦٪ من الشاشة) مش طرفية —
# وده اللي خلّى الوظيفة "تنجح" ونافذة "authentication agent already exists"
# هي اللي على الشاشة.
sys.exit(0 if tot and diff / tot > 0.20 else 1)
PYEOF
}

echo "== 2b) نقفل أي لوحة مفتوحة، وبعدها بنقيس التغيير على أساسها"
for _ in 1 2; do key esc 1; done
sleep 3
shot 02b-desktop-clean

echo "== 3) الطرفية: الاختصار Ctrl+Alt+T"
# مركز التحكم بيفتح تلقائيًا مع الدخول وبيقعد فوق كل حاجة. في رن 183 كان هو
# اللي في 03-terminal و04-dl-bench، يعني اللقطة مكانتش دليل على أي حاجة.
# بنقفله الأول، وبعدها بنجرّب الاختصار زي المستخدم بالظبط.
if [ -s "$LOG" ]; then
  ser ""; sleep 1
  ser "deeplinux"; sleep 2
  ser "deeplinux"; sleep 3
  ser "export DISPLAY=:0 XAUTHORITY=/home/deeplinux/.Xauthority"; sleep 1
  ser "pkill -f dl-control-center"; sleep 2
  ser "pkill -f firefox-esr"; sleep 1
fi
# العدّ من جوه الجهاز بين علامتين مافيهمش أسماء البرامج. قبل كده الـgrep كان
# بيلاقي كلمة kitty في سطر الأمر اللي راجع على السيريال نفسه، فيقول "تمام"
# والطرفية مش مفتوحة أصلاً.
termwin_count() {
  ser 'echo ZQ$(wmctrl -lx 2>/dev/null | grep -ciE "kitty|qterminal|xfce4-terminal")QZ'
  sleep 5
  tail -c 6000 "$LOG" | tr -d '\r' | grep -o 'ZQ[0-9]*QZ' | tail -1 | tr -d 'ZQ ' 
}
raise_term() {
  for w in kitty qterminal xfce4-terminal; do ser "/usr/local/bin/dl-raise $w"; sleep 2; done
}
# تشخيص الاختصار نفسه: مين مسؤول عنه وهل مربوط فعلاً
ser "pgrep -a xfsettingsd | head -1"; sleep 1
ser "pgrep -a xfconfd | head -1"; sleep 1
ser "xfconf-query -c xfce4-keyboard-shortcuts -p '/commands/custom/<Primary><Alt>t' -v"; sleep 3
  # أسماء خصائص xfce4-terminal في xfconf (النسخة اللي في الصورة بتستخدم xfconf
  # مش terminalrc) — بنقراها من الجهاز نفسه عشان نظبّط ألوانها على هوية درع.
  ser "xfconf-query -c xfce4-terminal -l | head -40"; sleep 4
send "sendkey ctrl-alt-t"
sleep 14
n_term=$(termwin_count)
echo "   نوافذ طرفية بعد Ctrl+Alt+T: ${n_term:-?}"
if [ "${n_term:-0}" -lt 1 ] 2>/dev/null; then
  # الاختصار مااشتغلش — بنشغّل نفس المسار اللي المستخدم بيوصله (dl-terminal)
  # ونسجّل اللي بيطلع منه، عشان نعرف الاختصار هو المشكلة ولا البرنامج.
  echo "   الاختصار مافتحش نافذة — بنشغّل dl-terminal من جوه الجهاز"
  ser "/usr/local/bin/dl-terminal >/tmp/dl-term.log 2>&1 &"; sleep 12
  raise_term
  n_term=$(termwin_count)
  echo "   نوافذ طرفية بعد dl-terminal مباشرة: ${n_term:-?}"
fi
if [ "${n_term:-0}" -lt 1 ] 2>/dev/null; then
  # آخر محاولة: qterminal صريح — لو دي فتحت، المشكلة في kitty/OpenGL
  ser "qterminal >/tmp/dl-term2.log 2>&1 &"; sleep 10
  raise_term
  n_term=$(termwin_count)
  echo "   نوافذ طرفية بعد qterminal: ${n_term:-?}"
fi
raise_term
shot 03-terminal
# لو لسه مفيش نافذة (مثلاً الاختصار مش متحمّل)، بنجرب من قائمة التطبيقات بالمفاتيح
if ! window_open_hint 02b-desktop-clean.ppm; then
  echo "   الاختصار ما فتحش نافذة — بنجرب من قائمة التطبيقات"
  send "sendkey alt-f2"; sleep 3
  type_text "x-terminal-emulator"; key ret 1
  sleep 12
  shot 03b-terminal-appfinder
fi
# الحكم النهائي من جوه الجهاز نفسه: عدّ نوافذ الطرفية بـwmctrl. اللقطة لوحدها
# مش دليل — مركز التحكم وقائمة التطبيقات بيغطوا الشاشة زي أي نافذة.
verdict_term=$(termwin_count)
echo "::notice::term windows: ${verdict_term:-unknown}"
tail -c 1200 "$LOG" | tr -d '\r' | tr '\n' ' ' | cut -c1-300
if [ "${verdict_term:-0}" -lt 1 ] 2>/dev/null; then
  echo "::error::الطرفية مااتفتحتش: Ctrl+Alt+T وdl-terminal وqterminal كلهم، ومفيش نافذة في wmctrl"
  exit 1
fi
echo "   ✓ فيه نافذة طرفية مفتوحة (wmctrl من جوه الجهاز)"
echo "== 4) dl-bench (قياس حقيقي على الجهاز)"
# dl-bench بيقيس ٥ تشغيلات للصدفة والطرفية، فبياخد أكتر من ١٢ ثانية — اللقطة
# كانت بتطلع والأمر لسه ماخلصش وده كان شكله إنه مابيعملش حاجة.
type_text "dl-bench"
key ret 1
sleep 28
shot 04-dl-bench

echo "== 4b) قائمة التطبيقات: المفضلة لازم تكون أدواتنا مش روابط كالي"
# sendkey super_l لوحده مش بيفتح القائمة (xfce محتاج الضغط والتحرير كاختصار)،
# فاللقطة كانت بتطلع سطح المكتب. بنفتحها بأمرها — نفس القائمة اللي المستخدم
# بيشوفها — وبعدها بنقفلها.
if [ -s "$LOG" ]; then
  ser "pkill -f dl-control-center"; sleep 1
  ser "DISPLAY=:0 XAUTHORITY=/home/deeplinux/.Xauthority xfce4-popup-whiskermenu"; sleep 5
fi
shot 04b-menu
send "sendkey esc"

echo "== 5) تقسيم الشاشة: Ctrl+Shift+minus + der3"
key ctrl-shift-minus 3
type_text "der3 doctor"
key ret 1
sleep 6
shot 05-split-der3

# فحص إن اللقطات مش شاشة سودة: لقطة سطح المكتب لازم تكون أكبر من 8 كيلوبايت
for f in 02-desktop.ppm 03-terminal.ppm; do
  [ -f "$OUT/$f" ] || { echo "!! فشل: مفيش لقطة $f"; exit 1; }
  if ! frame_ok "$OUT/$f"; then
    echo "!! فشل: $f مش لقطة سطح مكتب فيها محتوى (سودة أو نصّية)"
    exit 1
  fi
done
echo "== اللقطات فيها محتوى فعلي"

echo "== 6) إغلاق"
send "system_powerdown"
for _ in $(seq 1 20); do alive || break; sleep 2; done
alive && kill "$(cat "$PIDF")" 2>/dev/null
ls -la "$OUT"

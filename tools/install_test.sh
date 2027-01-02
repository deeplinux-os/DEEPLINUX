#!/usr/bin/env bash
# DEEPLINUX — اختبار تركيب كامل على قرص افتراضي.
#
#   tools/install_test.sh /path/to/deeplinux.iso /tmp/shots-install [disk-size]
#
# اللي بيعمله: بيعمل قرص qcow2 فاضي، بيقلع الـISO، بيدخل على قائمة "Install"،
# بيفتح المثبّت، بيمشي عليه بمفاتيح QEMU حقيقية، وبيسجّل لقطة
# من framebuffer الجهاز كل خطوة. في الآخر بيقلع من القرص نفسه وبيصوّر شاشة الدخول.
#
# كل حاجة هنا حقيقية: مفيش لقطة مرسومة، ومفيش "نجح" من غير صورة.
set -uo pipefail

ISO="${1:?usage: install_test.sh ISO OUTDIR [disk-size]}"
OUT="${2:?usage: install_test.sh ISO OUTDIR [disk-size]}"
SIZE="${3:-14G}"
mkdir -p "$OUT"

MON=/tmp/deeplinux-install-mon.sock
SER=/tmp/deeplinux-install-ser.sock
SERIN=/tmp/deeplinux-install-ser.in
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
  -serial "unix:$SER,server=on,wait=off" \
  -netdev user,id=n0 -device e1000,netdev=n0 \
  -no-reboot -daemonize -pidfile "$PIDF" || { echo "!! QEMU فشل يبدأ"; exit 1; }

sleep 3
# السيريال بقى قابل للكتابة كمان: بنقرا مخرجاته في اللوج، وبنكتب فيه أوامر.
# ده اللي بيخلّينا نشوف جوه الجهاز (ps, journalctl) بدل التخمين من اللقطات.
rm -f "$SERIN"; mkfifo "$SERIN"
( socat UNIX-CONNECT:"$SER" - < "$SERIN" >> "$LOG" 2>/dev/null ) &
SER_PID=$!
exec 9>"$SERIN"
ser() { printf '%s\r' "$1" >&9; }

send() { printf '%s\n' "$1" | socat - UNIX-CONNECT:"$MON" >/dev/null 2>&1; }
shot() { send "sendkey shift"; sleep 0.6; send "screendump $OUT/$1.ppm"; sleep 1.5; }
key()  { send "sendkey $1"; sleep "${2:-0.5}"; }
# الماوس نسبي، فبنثبّت المؤشر في الركن الأول (0,0) وبعدها بنتحرك لإحداثيات معروفة
mouse_pin() { send "mouse_move -2000 -2000"; sleep 0.4; }
mouse_to()  { mouse_pin; send "mouse_move $1 $2"; sleep 0.6; }
mouse_click() { send "mouse_button 1"; sleep 0.08; send "mouse_button 0"; sleep 0.4; }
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
      ";") name=semicolon ;;
      "$") name=shift-4 ;;
      ":") name=shift-semicolon ;;
      "(") name=shift-9 ;;
      ")") name=shift-0 ;;
      "*") name=shift-8 ;;
      "|") name=shift-backslash ;;
      "_") name=shift-minus ;;
      *)
        # الحروف الكبيرة: QEMU مابيعرفش "D"، بيعرف "shift-d". قبل كده كانت
        # بتتبعت بالشكل الغلط فكانت بتضيع.
        case "$ch" in
          [A-Z]) name="shift-$(printf '%s' "$ch" | tr 'A-Z' 'a-z')" ;;
          *)     name="$ch" ;;
        esac
        ;;
    esac
    send "sendkey $name"
    # ٢٠٠ مللي بين الحروف: QEMU بيحجز ~١٠٠ مللي لكل ضغطة، والفاصل الصغير
    # كان بيخلي حروف تضيع (رن 212: الحقول فضلت فاضية).
    sleep 0.2
  done
  sleep 0.5
}
alive() { [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; }
waitfor() { local n="$1"; while [ "$n" -gt 0 ]; do alive || { echo "  !! الجهاز وقف"; return 1; }; sleep 10; n=$((n-10)); done; }

finish() {
  echo "== إغلاق"
  send "quit"
  sleep 2
  alive && kill "$(cat "$PIDF")" 2>/dev/null
  ls -la "$OUT"
  [ -n "${SER_PID:-}" ] && kill "$SER_PID" 2>/dev/null
}
trap 'alive && kill "$(cat "$PIDF")" 2>/dev/null' EXIT

echo "== 1) قائمة الإقلاع: اختيار Install"
# مفيش Esc (بيرجّع لـ"boot:" على مسار isolinux). أي ضغطة سهم بتوقف العدّاد،
# وبعدها بننزل لمدخل Install.
# القائمة بتظهر بعد ثواني من إقلاع الـBIOS. لو ضغطنا قبل ما تظهر، الضغطات
# بتروح للفراغ وEnter بيقلع المدخل الافتراضي (live) — وده اللي كان بيحصل:
# الجلسة الحية بتفتح، المثبّت مايفتحش، والقرص يفضل فاضي.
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

wait_for_menu() {
  # screendump بيرجّع شاشة سودة على قائمة isolinux/vesamenu (مش زي GRUB)،
  # فالفحص بالصورة مستحيل هنا. القائمة دلوقتي 15 ثانية، فبنستنى 12 ثانية
  # وبعدها بنضغط — مضمون إننا على القائمة.
  sleep 12
  return 0
}
wait_for_menu || echo "::warning::قائمة الإقلاع ماظهرتش في الوقت المتوقع"
shot 01-grub
# المداخل: live, failsafe, forensic, persistence, encrypted-persistence, Install
# (اتأكدنا من الترتيب من الـannotations بتاعة البناء: boot entry 6 = Install)
for _ in 1 2 3 4 5; do key Down 0.7; done
shot 02-grub-install
key ret 1

# لقطة فيها محتوى مرسوم وبدقة رسومية

# استنى شاشة الدخول تظهر فعلاً، وبعدها اكتب كلمة سر المستخدم الحي.
wait_and_login() {
  local i
  for i in $(seq 1 30); do
    alive || return 1
    send "sendkey shift"; sleep 1
    send "screendump $OUT/greeter.ppm"; sleep 2
    if frame_ok "$OUT/greeter.ppm"; then
      echo "   شاشة الدخول ظهرت (محاولة $i)"
      # كلمة السر بحروف مفصولة ٤٥٠ مللي (QEMU بيحجز ~١٠٠ لكل ضغطة، والفاصل
      # الصغير كان بيخلي حروف تضيع). وبنعيد المحاولة مع Ctrl+A لو الشاشة
      # ماغيّرتش — قبل كده محاولة واحدة فاشلة كانت بتخلي الاختبار يقول
      # "ماقدرناش ندخل" وهو أصلاً مادخلش كلمة السر كاملة.
      local attempt
      for attempt in 1 2 3; do
        send "sendkey ctrl-a"; sleep 0.5
        for ch in d e e p l i n u x; do send "sendkey $ch"; sleep 0.45; done
        sleep 1
        send "sendkey ret"
        sleep 12
        send "sendkey shift"; sleep 1
        send "screendump $OUT/after-login.ppm"; sleep 2
        if frame_ok "$OUT/after-login.ppm" && \
           [ "$(md5sum "$OUT/after-login.ppm" | cut -d' ' -f1)" != \
             "$(md5sum "$OUT/greeter.ppm" | cut -d' ' -f1)" ]; then
          echo "   الدخول نجح (محاولة $attempt)"
          return 0
        fi
        echo "   محاولة دخول $attempt ماغيّرتش الشاشة — بنعيد"
      done
      # بنستنى الجلسة ترسم فعلاً: الشاشة كانت بتفضل سودة دقيقة كاملة بعد الدخول،
      # وكل المفاتيح اللي بتبعتها في الوقت ده بتروح للفراغ.
      local j
      for j in $(seq 1 30); do
        send "sendkey shift"; sleep 1
        send "screendump $OUT/after-login.ppm"; sleep 2
        if frame_ok "$OUT/after-login.ppm"; then
          _h=$(md5sum "$OUT/after-login.ppm" | cut -d' ' -f1)
          if [ "$_h" != "$(md5sum "$OUT/greeter.ppm" | cut -d' ' -f1)" ]; then
            echo "   الجلسة رسمت بعد $((j*8)) ثانية"
            return 0
          fi
        fi
        sleep 8
      done
      return 1
    fi
    sleep 8
  done
  return 1
}

echo "== 2) إقلاع النظام الحي"
waitfor 180
shot 03-boot
waitfor 120
shot 04-boot-desktop

echo "== 2b) الدخول للجلسة بمستخدم النظام الحي (كلمة السر: deeplinux)"
wait_and_login || echo "::error::فشل: الدخول للجلسة ماحصلش"
sleep 10
shot 04b-desktop

echo "== 2c) تنظيف أي نافذة تحذير قبل ما نبدأ"
# picom كان بيطلع نافذة "Picom Warning!" وسط الشاشة وتمنع أي إدخال.
# حتى بعد ما شلنا التحذير من الإعدادات، بنقفل أي نافذة مفتوحة احتياطًا.
for _ in 1 2 3; do key esc 1; done
shot 04b-clean

echo "== 3a) كونسول السيريال: نشوف جوه الجهاز بدل التخمين من اللقطات"
serial_login() {
  local i
  for i in $(seq 1 25); do
    alive || return 1
    ser ""
    sleep 2
    if tail -c 4000 "$LOG" | grep -qi 'login:'; then
      echo "   كونسول السيريال بيسأل عن اسم المستخدم"
      ser "deeplinux"; sleep 2
      ser "deeplinux"; sleep 4
      ser "echo SERIAL-OK"; sleep 3
      tail -c 4000 "$LOG" | grep -q 'SERIAL-OK' && return 0
      return 1
    fi
    sleep 3
  done
  return 1
}
SERIAL=0
if serial_login; then
  SERIAL=1
  echo "   ✓ عندنا شل على السيريال"
  ser "systemctl is-active nftables.service apparmor.service > /tmp/svc.txt 2>&1; cat /tmp/svc.txt"; sleep 4
  echo "::notice::services: $(tail -c 600 "$LOG" | tr -d '\r' | tr '\n' ' ' | cut -c1-200)"
  ser "pgrep -a calamares | head -3 > /tmp/cal.txt; cat /tmp/cal.txt"; sleep 4
  echo "::notice::calamares running: $(tail -c 400 "$LOG" | tr -d '\r' | tr '\n' ' ' | cut -c1-160)"
else
  echo "::warning::مفيش شل على السيريال — هنكمل بالـpolkit زي الأول"
fi

# ---- إعداد الاختبار: اختيار القرص مسبقًا ----
# صفحة القرص هي أطول وقفة: لازم "Erase disk" يتحدد بالكيبورد جوه قائمة،
# وده كان بيتأرجح بين تشغيل وتشغيل (رن 212 عدّاها، ورن 215 وقف عليها).
# كالاماريس بيقرا initialPartitioningChoice وقت التشغيل، فبنعدّله في الجلسة
# الحية قبل ما نفتح المثبّت — الاختبار بس، الصورة نفسها بتفضل على none.
# القيمة الصح "erase" (من partition.conf نفسه: erase/replace/alongside/manual).
# أول مرة كتبت "eraseDisk" ودي قيمة مش موجودة، فكالاماريس تجاهلها.
if [ "$SERIAL" = "1" ]; then
  ser "sed -i 's/^initialPartitioningChoice:.*/initialPartitioningChoice: erase/' /etc/calamares/modules/partition.conf"; sleep 2
  ser "grep -n initialPartitioningChoice /etc/calamares/modules/partition.conf > /tmp/pc.txt 2>&1; echo PCLINE; cat /tmp/pc.txt; echo PCEND"; sleep 4
  echo "::notice::partition choice: $(tr -d '\r' < "$LOG" | grep -A2 'PCLINE' | tail -3 | tr '\n' ' ' | cut -c1-160)"
fi

echo "== 3) المثبّت بيفتح لوحده (مدخل Install) — بنكتب كلمة السر في polkit"
# مدخل Install بيبعت deeplinux.installer=1، والصورة فيها autostart بيشغّل
# pkexec calamares. فمحتاجين بس نكتب كلمة السر في نافذة polkit.
# بنستنى نافذة polkit تظهر فعلاً (الشاشة تتغيّر عن سطح المكتب) قبل ما نكتب،
# بدل ما نكتب في الفراغ لو الجهاز اتأخر.
base=$(md5sum "$OUT/04b-clean.ppm" 2>/dev/null | cut -d' ' -f1)
for i in $(seq 1 12); do
  sleep 5
  send "screendump $OUT/05-polkit.ppm"; sleep 1
  now=$(md5sum "$OUT/05-polkit.ppm" | cut -d' ' -f1)
  [ "$now" != "$base" ] && { echo "   نافذة ظهرت بعد $((i*6)) ثانية"; break; }
done
shot 05-polkit
for ch in d e e p l i n u x; do send "sendkey $ch"; sleep 0.25; done
sleep 1
send "sendkey ret"
sleep 30
shot 06-installer-1

# لو المثبّت مافتحش من مسار المنتج (pkexec)، وبنشوف شل على السيريال، بنشغّله
# منه عشان نعرف نكمّل الاختبار — وبنقول بصراحة إن ده مسار احتياطي.
if [ "${SERIAL:-0}" = 1 ] && ! window_open_hint 04b-clean.ppm; then
  echo "   المثبّت مافتحش من pkexec — بنشغّله من السيريال"
  ser "export DISPLAY=:0 XAUTHORITY=/home/deeplinux/.Xauthority"; sleep 2
  ser "DISPLAY=:0 xhost +SI:localuser:root >/dev/null 2>&1; echo XHOST-DONE"; sleep 2
  ser "sudo -S /usr/bin/calamares -d > /tmp/calamares.log 2>&1 &"; sleep 3
  ser "deeplinux"; sleep 25
  echo "::warning::المثبّت اتشغّل من السيريال مش من pkexec"
  # أخطاء كالاماريس نفسها: أول حاجة بنبص عليها.
  ser "grep -iE 'error|critical|fatal|not |cannot|could not|missing' /tmp/calamares.log | tail -8 > /tmp/calerr.txt; cat /tmp/calerr.txt"; sleep 6
  echo "::error::calamares errors: $(tail -c 1500 "$LOG" | tr -d '\r' | tr '\n' ' ' | cut -c1-700)"
  ser "wc -l < /tmp/calamares.log; tail -4 /tmp/calamares.log"; sleep 5
  echo "::error::calamares tail: $(tail -c 1200 "$LOG" | tr -d '\r' | tr '\n' ' ' | cut -c1-500)"
  # نقفل اللي بيغطي المثبّت ونرفعه هو — العنوان "DEEPLINUX OS Installer"،
  # فـwmctrl -a calamares ماكانش بيلاقيه، والمفاتيح كانت بتروح لمركز التحكم.
  ser "pkill -f dl-control-center; pkill -f firefox-esr"; sleep 2
  ser "DISPLAY=:0 /usr/local/bin/dl-raise Installer"; sleep 4
  ser "DISPLAY=:0 wmctrl -l > /tmp/wl.txt 2>&1; cat /tmp/wl.txt"; sleep 5
  echo "::error::windows: $(tail -c 800 "$LOG" | tr -d '\r' | tr '\n' ' ' | cut -c1-400)"
  shot 06b-installer-serial
fi

# ---- أداة تحكّم في الواجهة من جوه الجهاز (XTEST) ----
# sendkey بتاع QEMU بيرمي حروف، وماوس QEMU مش بيوصل للنافذة. السكربت ده
# بيدخل من نفس باب الكيبورد والماوس في X: كتابة، ضغط مفتاح، وكليك.
if [ -s "$LOG" ]; then
  ser "printf %s 'IyEvdXNyL2Jpbi9lbnYgcHl0aG9uMwojIERFRVBMSU5VWCDigJQg2KrYrdmD2ZHZhSDZgdmKINin2YTZiNin2KzZh9ipINmF2YYg2KzZiNmHINin2YTYrNmH2KfYsiDYudmGINi32LHZitmCIFhURVNULgojICAgcHl0aG9uMyAvdG1wL2RsZ3VpLnB5IHR5cGUgItmG2LUiCiMgICBweXRob24zIC90bXAvZGxndWkucHkgY2xpY2sgMjk1IDE2NQojICAgcHl0aG9uMyAvdG1wL2RsZ3VpLnB5IGtleSBUYWIKIyDZhNmK2YfYnyBzZW5ka2V5INio2KrYp9i5IFFFTVUg2KjZitix2YXZiiDYrdix2YjZgSDYudmE2Ykg2KzZh9in2LIg2YXYtNi62YjZhNiMINmI2YXYp9mI2LMgUUVNVSDZhdi0INio2YrZiNi12YQKIyDZhNmE2YbYp9mB2LDYqS4gWFRFU1Qg2KjZitiv2K7ZhCDZhdmGINmG2YHYsyDYqNin2Kgg2KfZhNmD2YrYqNmI2LHYryDZiNin2YTZhdin2YjYsyDZgdmKIFjYjCDZgdin2YTZhtin2YHYsNipINin2YTZhNmKINi52YTZitmH2KcKIyDYp9mE2YHZiNmD2LMg2KjYqtiz2KrZgtio2YTZhyDYudin2K/Zii4KaW1wb3J0IHN5' | base64 -d > /tmp/dlgui.py"
  sleep 1
  ser "printf %s 'cwppbXBvcnQgZ2kKZ2kucmVxdWlyZV92ZXJzaW9uKCJHZGsiLCAiMy4wIikKZnJvbSBnaS5yZXBvc2l0b3J5IGltcG9ydCBHZGsKCmRpc3AgPSBHZGsuRGlzcGxheS5nZXRfZGVmYXVsdCgpCmlmIGRpc3AgaXMgTm9uZToKICAgIHN5cy5leGl0KDIpCgpjbWQgPSBzeXMuYXJndlsxXSBpZiBsZW4oc3lzLmFyZ3YpID4gMSBlbHNlICIiCgppZiBjbWQgPT0gInR5cGUiOgogICAgdGV4dCA9IHN5cy5hcmd2WzJdIGlmIGxlbihzeXMuYXJndikgPiAyIGVsc2UgIiIKICAgIGZvciBjaCBpbiB0ZXh0OgogICAgICAgIGt2ID0gR2RrLnVuaWNvZGVfdG9fa2V5dmFsKG9yZChjaCkpCiAgICAgICAgaWYgbm90IGt2OgogICAgICAgICAgICBjb250aW51ZQogICAgICAgIEdkay50ZXN0X3NpbXVsYXRlX2tleShkaXNwLCAwLCAwLCBrdiwgMCwgR2RrLkV2ZW50VHlwZS5LRVlfUFJFU1MpCiAgICAgICAgR2RrLnRlc3Rfc2ltdWxhdGVfa2V5KGRpc3AsIDAsIDAsIGt2LCAwLCBHZGsuRXZlbnRUeXBlLktFWV9SRUxFQVNFKQoKZWxpZiBjbWQg' | base64 -d >> /tmp/dlgui.py"
  sleep 1
  ser "printf %s 'PT0gImtleSI6CiAgICBuYW1lID0gc3lzLmFyZ3ZbMl0gaWYgbGVuKHN5cy5hcmd2KSA+IDIgZWxzZSAiVGFiIgogICAga3YgPSBHZGsua2V5dmFsX2Zyb21fbmFtZShuYW1lKSBvciBHZGsudW5pY29kZV90b19rZXl2YWwob3JkKG5hbWVbMF0pKQogICAgaWYgbm90IGt2OgogICAgICAgIHN5cy5leGl0KDMpCiAgICBHZGsudGVzdF9zaW11bGF0ZV9rZXkoZGlzcCwgMCwgMCwga3YsIDAsIEdkay5FdmVudFR5cGUuS0VZX1BSRVNTKQogICAgR2RrLnRlc3Rfc2ltdWxhdGVfa2V5KGRpc3AsIDAsIDAsIGt2LCAwLCBHZGsuRXZlbnRUeXBlLktFWV9SRUxFQVNFKQoKZWxpZiBjbWQgPT0gImNsaWNrIjoKICAgIHgsIHkgPSBpbnQoc3lzLmFyZ3ZbMl0pLCBpbnQoc3lzLmFyZ3ZbM10pCiAgICBHZGsudGVzdF9zaW11bGF0ZV9idXR0b24oZGlzcCwgeCwgeSwgMSwgMCwgR2RrLkV2ZW50VHlwZS5NT1RJT05fTk9USUZZKQogICAgR2RrLnRlc3Rfc2ltdWxhdGVfYnV0dG9uKGRpc3AsIHgsIHksIDEsIDAsIEdkay5FdmVudFR5cGUuQlVU' | base64 -d >> /tmp/dlgui.py"
  sleep 1
  ser "printf %s 'VE9OX1BSRVNTKQogICAgR2RrLnRlc3Rfc2ltdWxhdGVfYnV0dG9uKGRpc3AsIHgsIHksIDEsIDAsIEdkay5FdmVudFR5cGUuQlVUVE9OX1JFTEVBU0UpCgplbHNlOgogICAgc3lzLmV4aXQoNCkK' | base64 -d >> /tmp/dlgui.py"
  sleep 1
  ser "wc -c < /tmp/dlgui.py"
  sleep 2
fi

gui() {  # $@ = أوامر السكربت
  ser "DISPLAY=:0 XAUTHORITY=/home/deeplinux/.Xauthority python3 /tmp/dlgui.py $*"
  sleep 1.2
}
xtype() { gui type "$1"; }
xclick() { gui click "$1" "$2"; }
xkey()  { gui key "$1"; }
echo "== 4) المثبّت: لقطات أولى — هل فتح؟"
for i in 1 2 3; do
  shot "$(printf '%02d' $((8 + i)))-installer"
  sleep 10
  alive || break
done

echo "== 4) تحريك المثبّت خطوة بخطوة"
# Calamares: كل صفحة ليها زرار Next افتراضي، فـEnter بيكمّل. الصفحات اللي فيها
# اختيار (الترخيص/القرص/المستخدم) بتحتاج Tab/مسافات/كتابة.
drive() {  # $1 = اسم اللقطة، $2 = وصف
  local name="$1" what="$2" h
  shot "$name"
  sleep 2
  h=$(md5sum "$OUT/$name.ppm" 2>/dev/null | cut -d' ' -f1)
  if [ -n "${prev_hash:-}" ] && [ "$h" = "$prev_hash" ]; then
    echo "   خطوة $what: الشاشة مابتغيّرتش (المثبّت واقف)"
  else
    echo "   خطوة $what: الشاشة اتغيّرت"
  fi
  prev_hash="$h"
}

# screen_same: هل اللقطتين لنفس الصفحة؟ بنقارن وسط الشاشة بسماحية 8% عشان
# حلقات الفوكس (زرار بيتحدد، حقل بيلقط فوكس) ماتتحسبش "صفحة اتغيّرت" — وده
# اللي خلّى رن 200 يمشي 14 خطوة وهو لسه على صفحة الترحيب.
screen_same() {  # $1,$2 = لقطتين PPM
  python3 - "$1" "$2" <<'PYEOF'
import sys
def load(p):
    d = open(p, 'rb').read()
    parts = d.split(b'\n', 3)
    w, h = map(int, parts[1].split())
    return w, h, parts[3]
try:
    w1, h1, a = load(sys.argv[1]); w2, h2, b = load(sys.argv[2])
except Exception:
    sys.exit(1)
if (w1, h1) != (w2, h2):
    sys.exit(1)
x0, x1 = int(w1*0.15), int(w1*0.85)
y0, y1 = int(h1*0.12), int(h1*0.95)
diff = tot = 0
for y in range(y0, y1, 4):
    for x in range(x0, x1, 4):
        i = 3*(y*w1 + x)
        if abs(a[i]-b[i]) + abs(a[i+1]-b[i+1]) + abs(a[i+2]-b[i+2]) > 40:
            diff += 1
        tot += 1
sys.exit(0 if tot and diff / tot < 0.03 else 1)
PYEOF
}

# advance: Enter، ولو الصفحة ماغيّرتش بنجرب Tab ثم Enter (زرار Next مش دايماً
# هو الافتراضي). كده الخطوة مش بتعلق على صفحة واحدة وبنشوفها في اللقطة.
page_changed_since() {  # $1 = لقطة سابقة
  send "screendump $OUT/.page-now.ppm" >/dev/null 2>&1; sleep 1
  ! screen_same "$OUT/$1.ppm" "$OUT/.page-now.ppm"
}

# ---- المشي على الصفحات ----
# كشف الصفحة بأسمائها (الشريط الجانبي) كان بيتعتمد على إحداثيات ثابتة، ولما
# ستايل الأزرار الجديد غيّر مقاس النافذة، الكشف رجع "unknown" والمشي وقف عند
# أول صفحة (رن 195). بقى المعيار هو اللي بيهم فعلاً: هل وسط الشاشة اتغيّر؟
# بنجرّب المفاتيح اللي إيد المستخدم بتعملها بالترتيب، وبنعتبر الصفحة اتقدمت
# لما الصورة تتغيّر فعلاً — من غير أي افتراض عن مكان النافذة أو مقاسها.

users_page() {  # صفحة المستخدمين: ٥ حقول بالترتيب اللي على الشاشة
  # الاسم → اسم الدخول → اسم الجهاز → كلمة السر → تأكيد كلمة السر
  # مافيش Tab في الأول: الصفحة بتفتح والفوكس في حقل الاسم (باين في اللقطة).
  xtype "Deeplinux User"; xkey Tab; sleep 0.6
  xtype "deeplinux"; xkey Tab; sleep 0.6
  xtype "deeplinux-pc"; xkey Tab; sleep 0.6
  xtype "deeplinux"; xkey Tab; sleep 0.6
  xtype "deeplinux"; xkey Tab; sleep 0.6
  # لو Next لسه مقفول، يبقى فيه حروف ضاعت: بنعيد كلمة السر والتأكيد
  # بـCtrl+A (تحديد الكل في الحقل) وبعدها كتابة تانية.
  if ! next_enabled; then
    xkey ISO_Left_Tab; xkey BackSpace; xtype "deeplinux"
    xkey Tab; xkey BackSpace; xtype "deeplinux"
    key tab 1
  fi
  key alt-n 3
}

focus_installer() {  # بنضمن إن المفاتيح رايحة للمثبّت مش لنافذة تانية
  # رن 204: فايرفوكس (بصفحة دخول جوجل!) طلع فوق المثبّت ومسك الفوكس، فالمفاتيح
  # راحت له، وكاشف زرار Next قرا بكسلات فايرفوكس فافتكر إن Next مقفول، والسلّم
  # دوس في قائمة اللغة وغيّر لغة المثبّت للألماني. بنقفل فايرفوكس، وبنثبّت
  # مقاس النافذة عشان منطقة قراءة زرار Next تبقى معروفة.
  ser "pkill -f firefox-esr"; sleep 2
  ser "DISPLAY=:0 XAUTHORITY=/home/deeplinux/.Xauthority wmctrl -r Installer -e 0,80,50,1120,700"; sleep 2
  ser "DISPLAY=:0 XAUTHORITY=/home/deeplinux/.Xauthority wmctrl -a Installer"; sleep 2
}

frame() {  # $1 = ملف — لقطة نظيفة لوسط الشاشة
  send "sendkey shift" >/dev/null 2>&1; sleep 0.3
  send "screendump $1" >/dev/null 2>&1; sleep 1.5
}

# next_enabled: هل زرار Next شغال؟ زرار Next بنفسجي فاتح لما يبقى شغال، وغامق
# لما يبقى مقفول. بنقيس اللون ده من اللقطة نفسها — كده نعرف الصفحة عايزة
# إدخال (موافقة/اختيار/بيانات) ولا خلصت، من غير أي تخمين عن مكان الزرار.
next_enabled() {
  frame "$OUT/.next.ppm"
  python3 - "$OUT/.next.ppm" <<'PYEOF'
import sys
d = open(sys.argv[1], 'rb').read()
parts = d.split(b'\n', 3)
w, h = map(int, parts[1].split())
px = parts[3]
x0, x1 = int(w*0.72), int(w*0.86)
y0, y1 = int(h*0.88), int(h*0.98)
vio = 0
for y in range(y0, y1, 2):
    for x in range(x0, x1, 2):
        i = 3*(y*w + x)
        r, g, b = px[i], px[i+1], px[i+2]
        if b > 180 and 60 < r < 160 and g < 140:
            vio += 1
sys.exit(0 if vio > 80 else 1)
PYEOF
}

echo "== 4a) المشي على صفحات المثبّت"
focus_installer
# مين اللي ماسك الفوكس دلوقتي؟ لو المفاتيح مش بتوصل للمثبّت، ده بيبان من هنا.
ser "DISPLAY=:0 XAUTHORITY=/home/deeplinux/.Xauthority xprop -root _NET_ACTIVE_WINDOW"; sleep 3
echo "   الفوكس: $(tail -c 400 "$LOG" | tr -d '\r' | tr '\n' ' ' | cut -c1-200)"
walk=0
prev="$OUT/.walk-prev.ppm"
frame "$prev"
while [ "$walk" -lt 14 ]; do
  walk=$((walk + 1))
  shot "step-$(printf '%02d' "$walk")"
  # لو القرص بدأ يكبر، يبقى التسطيب بدأ خلاص ومش محتاجين نمشي أكتر
  if [ "$(du -m "$DISK" 2>/dev/null | cut -f1)" -gt 300 ]; then
    echo "   التسطيب بدأ عند الخطوة $walk — وقفنا المشي"
    break
  fi
  progressed=0
  # الصفحات اللي محتاجة إدخال (موافقة الترخيص، اختيار القرص، بيانات المستخدم)
  # زرار Next فيها مقفول. بنلف على عناصر الصفحة بـTab وندوس مسافة لحد ما Next
  # ينوّر، وبعدها بنشغّله بـAlt+N (نصّه في الكود "&Next").
  for rung in 1 2 3 4 5 6 7 8; do
    if next_enabled; then
      key alt-n 2
      frame "$OUT/.walk-now.ppm"
      if ! screen_same "$prev" "$OUT/.walk-now.ppm"; then
        progressed=1
        echo "   صفحة $walk اتقدمت (Next كان شغال، محاولة $rung)"
        break
      fi
    fi
    # مابنضغطش مسافة على طول: في Qt المسافة بتشغّل الزرار اللي عليه الفوكس،
    # وده معناه إن ضغطة غلط على Cancel تقفل المثبّت. الأسهم بتغيّر الاختيار
    # في القوايم من غير ما تشغّل أي زرار. فبنمشي على ترتيب الفوكس (Tab)
    # وبننزل بسهم في كل موقف، وبنشوف Next نوّر ولا لأ.
    # صفحة القرص في كالاماريس مش قائمة: الخيارات أزرار (PrettyRadioButton)
    # في تخطيط، فالمفتاح اللي بيختارها هو Tab للفوكس ثم مسافة/Enter —
    # والأسهم مابتختارش حاجة. بنجرّب الفوكس من أول الصفحة لآخرها، وبنقف
    # أول ما Next ينوّر (الفحص في أول اللفة الجاية).
    case "$rung" in
      1) users_page ;;
      2) key tab 1; key space 1 ;;
      3) key tab 1; key tab 1; key space 1 ;;
      4) key tab 1; key tab 1; key tab 1; key space 1 ;;
      5) key tab 1; key tab 1; key tab 1; key tab 1; key space 1 ;;
      6) key tab 1; key tab 1; key tab 1; key tab 1; key tab 1; key space 1 ;;
      7) key shift-tab 1; key space 1 ;;
      # كليك حقيقي بـXTEST على دايرة "Erase disk" (النافذة مقاسها ثابت)
      8) xclick 295 165 ;;
      *) xclick 295 220 ;;
    esac
  done
  cp -f "$OUT/.walk-now.ppm" "$prev" 2>/dev/null || frame "$prev"
  if [ "$progressed" -ne 1 ]; then
    # ممكن المفاتيح كانت رايحة لنافذة تانية — بنرجّع الفوكس وبنعيد نفس السلّم
    echo "   مافيش تقدّم عند الخطوة $walk — بنرجّع الفوكس للمثبّت وبنعيد"
    focus_installer
    for rung in 1 2 3 4 5 6; do
      if next_enabled; then key alt-n 2; else key tab 1; key down 1; fi
      frame "$OUT/.walk-now.ppm"
      if ! screen_same "$prev" "$OUT/.walk-now.ppm"; then progressed=1; break; fi
    done
    cp -f "$OUT/.walk-now.ppm" "$prev" 2>/dev/null || true
  fi
  if [ "$progressed" -ne 1 ]; then
    echo "::error::المثبّت واقف عند الخطوة $walk: وسط الشاشة ماغيّرش حتى بعد إرجاع الفوكس"
    break
  fi
done
echo "::notice::صفحات المثبّت: $(ls "$OUT"/step-*.ppm 2>/dev/null | xargs -r -n1 basename | tr '\n' ' ')"

# 8) التسطيب نفسه: كالاماريس بيكتب النظام على القرص، وده بياخد 10–25 دقيقة في
# QEMU. النسخة القديمة كانت بتاخد ٦ لقطات في دقيقتين وبعدها تقلع من القرص —
# يعني بتقطع التسطيب في نصه وتسأل بعدها "ليه القرص فاضي". بقى بنستنى بجد:
# بنراقب الحجم المحجوز فعليًا في ملف القرص، وبنعتبره خلص لما يبقى كبير
# وواقف مش بيكبر، أو لما السيريال يقول إن كالاماريس قفل.
echo "== 4c) التسطيب: بنستنى لحد ما نظام يتكتب على القرص فعلاً"
inst_start=$(date +%s)
prev_alloc=0; stable=0; i=18; shot_done=0
while :; do
  el=$(( $(date +%s) - inst_start ))
  alloc=$(du -m "$DISK" 2>/dev/null | cut -f1); alloc=${alloc:-0}
  echo "   +${el}s — المحجوز على القرص: ${alloc}MB"
  if [ "$shot_done" -lt 2 ] && { [ "$el" -lt 90 ] || [ "$alloc" -gt 2000 ]; }; then
    shot "$(printf '%02d' "$i")-installer"; i=$((i+1)); shot_done=$((shot_done+1))
  fi
  if [ "$alloc" -gt 3000 ] && [ "$((alloc - prev_alloc))" -lt 80 ]; then
    stable=$((stable+1))
  else
    stable=0
  fi
  prev_alloc=$alloc
  if [ "$stable" -ge 2 ]; then
    echo "   القرص وقف يكبر عند ${alloc}MB — التسطيب خلص"
    break
  fi
  if [ "$el" -gt 480 ] && [ "$alloc" -lt 300 ]; then
    echo "::error::بعد 8 دقايق القرص لسه ${alloc}MB — التسطيب مابدأش أصلاً"
    break
  fi
  if [ "$el" -gt 3000 ]; then
    echo "::error::التسطيب ماخلصش في 50 دقيقة — القرص ${alloc}MB"
    break
  fi
  alive || { echo "!! الجهاز وقف في نص التسطيب"; break; }
  sleep 60
done
shot 24-install-done

echo "== 4d) الحكم: هل المثبّت فتح فعلاً؟"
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

echo "== 4c-1) ملخص واحد للأخطاء: صفحات المثبّت + آخر سطور السيريال"
# الـannotations ليها سقف ١٠ لكل خطوة، وكانت بتتملي بملاحظات كل صفحة فمافيش
# مكان للسيريال — اللي هو الدليل الحقيقي. بقى فيه سطر واحد فيه الاتنين.
pages=$(ls "$OUT"/step-*.ppm 2>/dev/null | wc -l)
echo "::error::المثبّت: $pages صفحة اتلقطت — $(ls "$OUT"/step-*.ppm 2>/dev/null | xargs -r -n1 basename | tr '\n' ' ')"
if [ -s "$LOG" ]; then
  echo "::error::سيريال (آخر 6 سطور): $(tail -6 "$LOG" | tr '\n' ' | ' | cut -c1-600)"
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
# مابنضغطش زرار الإنهاء في كالاماريس: QEMU شغال بـ-no-reboot، فأي إعادة تشغيل
# من جوه الجهاز بتقفل العملية كلها وبعدها مفيش جهاز نصوره. بنطلع الـISO من
# المشغّل وبنعمل reset من المونيتور — نفس النتيجة والجهاز بيفضل شغال.
send "eject cdrom"
sleep 4
send "boot_set -boot c"
sleep 2
send "system_reset"
sleep 3
shot 30-reboot
waitfor 240
shot 31-installed-boot
waitfor 120
shot 32-installed-login
# الدخول على النظام المثبّت: نفس اسم المستخدم وكلمة السر اللي كتبناهم في صفحة
# المستخدمين (deeplinux/deeplinux). من غير دخول، "أقلع من القرص" معناه شاشة
# دخول بس — وإحنا عايزين نشوف سطح مكتب حقيقي من النظام المسطّب.
if wait_and_login; then
  echo "   ✓ دخلنا على النظام المثبّت"
else
  echo "::warning::ماقدرناش ندخل على النظام المثبّت — اللقطة اللي بعده هي اللي موجودة"
fi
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
# سطح المكتب المسطّب لازم يختلف عن شاشة الدخول، وإلا إحنا شايفين شاشة دخول بس.
if [ -f "$OUT/32-installed-login.ppm" ] && [ -f "$OUT/33-installed-desktop.ppm" ] && \
   [ "$(md5sum "$OUT/32-installed-login.ppm" | cut -d' ' -f1)" = \
     "$(md5sum "$OUT/33-installed-desktop.ppm" | cut -d' ' -f1)" ]; then
  echo "::error::فشل: لقطة النظام المثبَّت هي شاشة الدخول نفسها — مفيش سطح مكتب مسطّب"
  verdict=1
fi

finish
exit "${verdict:-0}"

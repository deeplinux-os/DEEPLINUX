#!/usr/bin/env bash
# درع (Der3) — سكربت تثبيت الطبقة على DEEPLINUX.
# الاستخدام:
#   sudo ./install.sh              # تثبيت الطبقة بس (الأدوات تتثبت لوحدها)
#   sudo ./install.sh --tools      # تثبيت الطبقة + كل أدوات الكتالوج من مستودع النظام
#   ./install.sh --dry-run         # يطبع الأوامر من غير ما ينفذ حاجة
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PREFIX_BIN="/usr/local/bin"
SHARE="/usr/share/der3"
DRY=0
WITH_TOOLS=0
WITH_LOCALE=0

for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY=1 ;;
    --tools)   WITH_TOOLS=1 ;;
    --locale)  WITH_LOCALE=1 ;;
    -h|--help) sed -n '2,7p' "$0"; exit 0 ;;
    *) echo "خيار غير معروف: $arg"; exit 2 ;;
  esac
done

run() {
  if [ "$DRY" = "1" ]; then
    echo "  [معاينة] $*"
  else
    echo "  + $*"
    "$@"
  fi
}

echo
echo "درع — تثبيت الطبقة العربية على DEEPLINUX"
echo "المصدر: $HERE"
echo

# 1) تأكيد إن الجهاز DEEPLINUX
if [ -r /etc/os-release ]; then
  . /etc/os-release
  if ! echo "${ID:-} ${NAME:-}" | grep -qi deeplinux; then
    echo "  ! الجهاز دا مش DEEPLINUX (${PRETTY_NAME:-unknown})."
    echo "    الطبقة مصممة لـDEEPLINUX. كمّل على مسؤوليتك."
    echo
  else
    echo "  ✓ الأساس: ${PRETTY_NAME}"
  fi
fi

# 2) صلاحيات
if [ "$DRY" != "1" ] && [ "$(id -u)" != "0" ]; then
  echo "  ! محتاج root. شغّله بـ sudo."
  exit 1
fi

# 3) الملفات
echo "  · نسخ الأداة والكتالوج والواجهة"
run install -d "$SHARE" "$SHARE/gui" "$SHARE/catalog"
run install -m 0755 "$HERE/bin/der3" "$PREFIX_BIN/der3"
run install -m 0644 "$HERE/catalog/der3-catalog.json" "$SHARE/catalog/der3-catalog.json"
run install -m 0644 "$HERE/gui/der3.html" "$SHARE/gui/der3.html"

# 4) الخط العربي
echo "  · تركيب خط Cairo"
run install -d /usr/share/fonts/truetype/der3
run install -m 0644 "$HERE/assets/fonts/Cairo.ttf" /usr/share/fonts/truetype/der3/Cairo.ttf
if [ "$DRY" != "1" ]; then fc-cache -f >/dev/null 2>&1 || true; else echo "  [معاينة] fc-cache -f"; fi

# 5) اختصار في قائمة التطبيقات
echo "  · اختصار درع في قائمة التطبيقات"
run install -m 0644 "$HERE/desktop/der3.desktop" /usr/share/applications/der3.desktop
if [ "$DRY" != "1" ]; then
  update-desktop-database /usr/share/applications >/dev/null 2>&1 || true
else
  echo "  [معاينة] update-desktop-database"
fi

# 6) لغة عربية (اختياري)
if [ "$WITH_LOCALE" = "1" ]; then
  echo "  · تفعيل ar_EG.UTF-8"
  if [ "$DRY" = "1" ]; then
    echo "  [معاينة] sed -i 's/^# *ar_EG.UTF-8/ar_EG.UTF-8/' /etc/locale.gen && locale-gen"
  else
    grep -q '^ar_EG.UTF-8' /etc/locale.gen || sed -i 's/^# *ar_EG.UTF-8/ar_EG.UTF-8/' /etc/locale.gen
    locale-gen
  fi
fi

# 7) أدوات الكتالوج (اختياري)
if [ "$WITH_TOOLS" = "1" ]; then
  echo "  · تثبيت أدوات الكتالوج من مستودع النظام"
  if [ "$DRY" = "1" ]; then
    "$HERE/bin/der3" install
  else
    "$PREFIX_BIN/der3" install --yes
  fi
fi

echo
echo "  ✓ خلص. جرّب:"
echo "      der3                 # لوحة الأقسام"
echo "      der3 doctor          # إيه المثبت وإيه الناقص"
echo "      der3 gui             # الواجهة الرسومية"
echo

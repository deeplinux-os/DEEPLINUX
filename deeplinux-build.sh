#!/usr/bin/env bash
# DEEPLINUX — بنية البناء. بيجهّز شجرة variant-deeplinux وبعدين ينادي build.sh بتاع كالي.
#
#   sudo ./deeplinux-build.sh                    # بناء كامل
#   sudo ./deeplinux-build.sh --verbose          # بتفاصيل أكتر
#   sudo ./deeplinux-build.sh --version 1.0.1    # إصدار مختلف
#   ./deeplinux-build.sh --prepare-only          # تجهيز الشجرة بس (من غير بناء)
set -euo pipefail
cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")"

VERSION="${DEEPLINUX_VERSION:-1.0}"
ARGS=()
PREPARE_ONLY=0
for a in "$@"; do
  case "$a" in
    --prepare-only) PREPARE_ONLY=1 ;;
    --verbose) DEBUG=1 ;;              # build.sh مبياخدش --verbose؛ بيتمرر لـlb عن طريق DEBUG
    *) ARGS+=("$a") ;;
  esac
done

echo "== DEEPLINUX: تجهيز شجرة البناء"
python3 tools/prepare.py
python3 tools/gen_packages.py --check
echo

if [ "$PREPARE_ONLY" = "1" ]; then
  echo "== خلص التجهيز بس (--prepare-only)."
  exit 0
fi

echo "== DEEPLINUX: بدء البناء (كالي rolling، variant=deeplinux، إصدار=${VERSION})"
echo "   ملاحظة: البناء محتاج root ونت و~20 جيجا مساحة."
echo
exec ./build.sh --variant deeplinux --version "${VERSION}" "${ARGS[@]}"

#!/bin/bash
# DEEPLINUX 1.0 — توليد مفتاح توقيع مستودع APT.
#
#   tools/repo_keygen.sh [uid]
#
# بيعمل مفتاح RSA 4096 لمدة سنتين، ويطلّع منه حاجتين:
#   1. المفتاح العام → deeplinux/repo/keys/deeplinux-archive-keyring.asc (ده اللي بيتنشر)
#   2. المفتاح الخاص → فضل في keyring بتاعك، السكربت بيقولك مكانه بالظبط
#
# المفتاح الخاص عمره ما بيتكتب في الريبو ولا بيتبعت في أي محادثة.
# في CI بيتحط في GitHub Secret اسمه DEEPLINUX_GPG_KEY.
set -euo pipefail

UID_NAME="${1:-DEEPLINUX OS 1.0 <dev@deeplinux.os>}"
OUT_DIR="$(cd "$(dirname "$0")/.." && pwd)/deeplinux/repo/keys"
mkdir -p "$OUT_DIR"

if gpg --list-secret-keys "DEEPLINUX" >/dev/null 2>&1; then
  echo "فيه مفتاح DEEPLINUX موجود بالفعل:" >&2
  gpg --list-secret-keys --keyid-format long DEEPLINUX >&2
  echo "لو عايز مفتاح جديد، امسح القديم بنفسك الأول. مش هعمل ده من نفسي." >&2
  exit 1
fi

echo "== توليد مفتاح التوقيع (RSA 4096، سنتين)"
gpg --batch --pinentry-mode loopback --passphrase '' \
    --quick-generate-key "$UID_NAME" rsa4096 sign 2y

KEY_ID=$(gpg --list-secret-keys --with-colons "DEEPLINUX" | awk -F: '/^sec/{print $5; exit}')
[ -n "$KEY_ID" ] || { echo "!! فشل توليد المفتاح" >&2; exit 1; }

echo "== تصدير المفتاح العام"
gpg --armor --export "$KEY_ID" > "$OUT_DIR/deeplinux-archive-keyring.asc"
gpg --export "$KEY_ID" > "$OUT_DIR/deeplinux-archive-keyring.gpg"

cat <<EOF

خلص. المفتاح: $KEY_ID

1) المفتاح العام (بيتنشر مع النظام والموقع):
   $OUT_DIR/deeplinux-archive-keyring.asc
   $OUT_DIR/deeplinux-archive-keyring.gpg

2) المفتاح الخاص (مايتنشرش أبداً):
   في keyring بتاعك: ~/.gnupg
   عشان CI يوقّع، حطّه في GitHub Secret اسمه DEEPLINUX_GPG_KEY:
     gpg --armor --export-secret-keys $KEY_ID
   انسخ الناتج كله والصقه في قيمة الـSecret. بعد كده امسحه من أي ملف مؤقت.

3) للتوقيع محلياً:
   export DEEPLINUX_GPG_KEY=$KEY_ID
EOF

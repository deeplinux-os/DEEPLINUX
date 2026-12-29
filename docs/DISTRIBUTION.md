# DEEPLINUX 1.0 — التوزيع: المستودع، التوقيع، والنشر

الهدف: إصدار جديد = أمر واحد، وكل حاجة موقّعة وقابلة للتكرار.

## المفتاح

- **العام** بيتنشر: `deeplinux/repo/keys/deeplinux-archive-keyring.asc` وجوه النظام في
  `/usr/share/keyrings/deeplinux-archive-keyring.gpg`، ومكتوب على الموقع.
- **الخاص** مش موجود في الريبو كنص صريح: هو مشفّر AES-256 في
  `deeplinux/repo/keys/signing-key.asc.gpg`، وكلمة فك التشفير (64 حرف) في GitHub Secret
  اسمه `DEEPLINUX_GPG_PASSPHRASE`. السكربت بيفشل لو الـSecret مش موجود.

توليد مفتاح جديد (مرة واحدة، على جهاز المالك):

```bash
tools/repo_keygen.sh "DEEPLINUX OS 1.0 <dev@deeplinux.os>"
# بيطبع المفتاح العام في الريبو، وتعليمات حفظ الخاص
```

رفع المفتاح الخاص كـSecret (مرة واحدة):

```bash
# المفتاح الخاص يتشفّر بكلمة قوية، والكلمة تتحط في الـSecret:
gpg --symmetric --cipher-algo AES256 -o deeplinux/repo/keys/signing-key.asc.gpg key.asc
gh secret set DEEPLINUX_GPG_PASSPHRASE --repo deeplinux-os/DEEPLINUX
```

## الإصدار بأمر واحد

```bash
export DEEPLINUX_GPG_KEY=<KEY_ID>
tools/build_debs.sh /tmp/debs                 # يبني حزم المشروع من شجرة الصورة
tools/repo_publish.sh /tmp/debs /tmp/public   # يوقّع ويجهّز شجرة النشر
```

`repo_publish.sh` بيفشل لو مفيش مفتاح، وبيفشل لو التوقيع الناتج مش صحيح. مفيش
مستودع غير موقّع بيخرج من السكربت.

في CI نفس الحاجة بتحصل في `.github/workflows/apt-repo.yml` (يدوي أو على tag `v*`).
المستودع بيتحط في `site/apt/` وصفحة الإصدارات في `site/releases/`، والموقع بينشر
مجلد `site/` بالكامل عن طريق `pages.yml`. يعني مفيش فرع `gh-pages` ومفيش أي إعداد
في المستودع مطلوب — الصفحات شغالة بالفعل على GitHub Actions.

## سطر المستودع في النظام

```
deb [signed-by=/usr/share/keyrings/deeplinux-archive-keyring.gpg] https://deeplinux-os.github.io/DEEPLINUX/apt stable main
```

## ISO

- حجم الـISO حوالي 7.35 GB، وحد GitHub لأصول الإصدارات 2 GiB — فالتوزيع على SourceForge،
  والموقع بيشاور على SourceForge مش على أصل GitHub.
- كل إصدار لازم ينشر معاه SHA256، وصفحة الإصدارات بتتولد من `repo_publish.sh` بالـSHA256
  الفعلي للملف.

## اللي محتاج صاحب الحساب يعمله بنفسه

1. تشغيل `tools/repo_keygen.sh` (أو توفير مفتاح موجود) ورفع المفتاح الخاص كـSecret.
2. إنشاء مشروع SourceForge باسم `deeplinux` ورفع الـISO عليه، وبعدها رابط التحميل في
   الموقع يتغيّر للرابط الحقيقي (مش هخترع رابط قبل ما المشروع يوجد).
3. لا شيء غير ده: الصفحات مفعّلة بالفعل وبتتنشر من `site/`.

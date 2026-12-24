#!/usr/bin/env bash
# Build va ky APK app cua con (Nam Linh Digital tren dien thoai cua con). Dung trong CI (xem .github/workflows/build-android.yml).
# Bien moi truong:
#   ANDROID_JAR   duong dan android.jar (android-23)
#   KEYSTORE      file .p12 de ky
#   KS_PASS       mat khau keystore (mat khau key dung chung)
#   KS_ALIAS      alias key (mac dinh namlinh-test)
#   OUT_DIR       thu muc dau ra (mac dinh ./out)
set -euo pipefail
cd "$(dirname "$0")/.."

ANDROID_JAR="${ANDROID_JAR:-/usr/lib/android-sdk/platforms/android-23/android.jar}"
KS_ALIAS="${KS_ALIAS:-namlinh-test}"
OUT_DIR="${OUT_DIR:-out}"
: "${KEYSTORE:?Thieu KEYSTORE}"
: "${KS_PASS:?Thieu KS_PASS}"

VERSION_NAME=$(sed -n 's/.*android:versionName="\([^"]*\)".*/\1/p' AndroidManifest.xml | head -1)
rm -rf build "$OUT_DIR" && mkdir -p build/classes build/gen build/dex "$OUT_DIR"

aapt package -f -M AndroidManifest.xml -S res -A assets -I "$ANDROID_JAR" -J build/gen -F build/res.apk
ZXING_JAR="libs/zxing-core-3.4.1.jar"
javac -encoding UTF-8 -source 8 -target 8 -bootclasspath "$ANDROID_JAR" -cp "$ANDROID_JAR:$ZXING_JAR" \
  -d build/classes $(find src build/gen -name '*.java')
# Dong goi cac lop ZXing vao APK (dex cung voi ung dung).
(cd build/classes && unzip -q -o "../../$ZXING_JAR" -x 'META-INF/*')
dalvik-exchange --dex --output=build/dex/classes.dex build/classes
cp build/res.apk build/unsigned.apk
(cd build/dex && aapt add ../unsigned.apk classes.dex)
zipalign -f -p 4 build/unsigned.apk build/aligned.apk

OUT="$OUT_DIR/NamLinhDigital-Con-${VERSION_NAME}.apk"
apksigner sign --ks "$KEYSTORE" --ks-type PKCS12 --ks-key-alias "$KS_ALIAS" \
  --ks-pass "pass:$KS_PASS" --key-pass "pass:$KS_PASS" --out "$OUT" build/aligned.apk
rm -f "$OUT.idsig"
apksigner verify "$OUT"
aapt dump badging "$OUT" | head -1
echo "Built $OUT"

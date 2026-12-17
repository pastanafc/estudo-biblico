#!/bin/bash
# Compila o APK sem Gradle: aapt + javac + dx + zipalign + apksigner.
# Requer (Ubuntu): android-sdk-platform-23 aapt dalvik-exchange zipalign apksigner, JDK.
set -e
cd "$(dirname "$0")"
SDK=/usr/lib/android-sdk/platforms/android-23/android.jar
KS=${KEYSTORE:-chave/meus-estudos.jks}
rm -rf build && mkdir -p build/gen build/obj
aapt package -f -m -M AndroidManifest.xml -S res -I $SDK -J build/gen -F build/base.apk
javac -nowarn --release 8 -encoding UTF-8 -classpath $SDK -d build/obj $(find src build/gen -name '*.java') 2>&1 | grep -v "warning: \[options\]" || true
dalvik-exchange --dex --output=build/classes.dex build/obj
(cd build && aapt add base.apk classes.dex >/dev/null)
zipalign -f 4 build/base.apk build/alinhado.apk
if [ ! -f "$KS" ]; then
  mkdir -p "$(dirname "$KS")"
  keytool -genkeypair -keystore "$KS" -storepass "${KS_PASS:?defina KS_PASS}" -keypass "$KS_PASS" -alias meusestudos \
    -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Meus Estudos, O=Fabricio Pastana Advocacia, C=BR" >/dev/null 2>&1
fi
apksigner sign --ks "$KS" --ks-pass pass:$KS_PASS --ks-key-alias meusestudos --out MeusEstudos.apk build/alinhado.apk
apksigner verify --print-certs MeusEstudos.apk | head -2
ls -la MeusEstudos.apk

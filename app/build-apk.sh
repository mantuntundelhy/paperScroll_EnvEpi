#!/usr/bin/env bash
# Build the PaperScroll Android APK (Linux / macOS). One APK for everybody: it asks for the server address on
# first launch. Optional: pre-fill that address, or sign a release build.
#   ./build-apk.sh                              # debug-signed
#   ./build-apk.sh http://100.x.y.z:8766        # with the address pre-filled
#   RELEASE=1 PAPERSCROLL_KEYSTORE=… PAPERSCROLL_KEYSTORE_PASSWORD=… ./build-apk.sh
# Needs Node.js 20+, JDK 21 (JAVA_HOME) and the Android SDK with platform 35 (ANDROID_HOME).
set -euo pipefail
SERVER="${1:-${PAPERSCROLL_SERVER:-}}"
SERVER="${SERVER%/}"
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(dirname "$HERE")"
: "${JAVA_HOME:?set JAVA_HOME to a JDK 21}"; : "${ANDROID_HOME:?set ANDROID_HOME to your Android SDK}"
cd "$HERE"
[ -d node_modules ] || npm ci
rm -rf www && cp -r shell www
echo "sdk.dir=$ANDROID_HOME" > android/local.properties
npx cap sync android
[ -z "$SERVER" ] || node scripts/set-server.mjs "$SERVER"
if [ -n "${RELEASE:-}" ]; then
  : "${PAPERSCROLL_KEYSTORE:?RELEASE needs PAPERSCROLL_KEYSTORE}"
  (cd android && ./gradlew assembleRelease --no-daemon --console=plain); APK=android/app/build/outputs/apk/release/app-release.apk
else
  (cd android && ./gradlew assembleDebug --no-daemon --console=plain); APK=android/app/build/outputs/apk/debug/app-debug.apk
fi
mkdir -p "$ROOT/dist" "$ROOT/web/download"
cp "$APK" "$ROOT/dist/PaperScroll.apk"
cp "$ROOT/dist/PaperScroll.apk" "$ROOT/web/download/PaperScroll.apk"
echo "BUILD_OK  ($ROOT/dist/PaperScroll.apk)"

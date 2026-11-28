# Android app

The Android app is a thin [Capacitor](https://capacitorjs.com) shell around the interface served by **your own**
PaperScroll server. It adds native touches (haptics, share sheet, file export, status-bar colours, back button,
splash screen) and an offline page. Because the interface is loaded from the server, later UI updates reach the
phone without reinstalling.

**One APK works for everybody.** Nothing about your computer is built in: on first launch the app asks for the
address of your server, tests it and remembers it.

## 1. Get the APK

- **Download** `PaperScroll-<version>.apk` from [GitHub Releases](https://github.com/yanggoumao2/paperscroll/releases/latest)
  (release-signed, Android 6.0+), **or**
- **build it yourself** (below), **or**
- if your server has a copy, open `http://<server-address>/download/PaperScroll.apk` on the phone.

Allow installing from this source when Android asks. To update later, install the new APK over the old one —
your library lives on the computer and is kept. (APKs signed with different keys cannot replace each other: if
you switch between a downloaded and a self-built APK, uninstall first.)

## 2. Connect it to your computer

1. Make the server reachable from the phone — usually Tailscale, see [server.md](server.md#reach-it-from-your-phone).
2. On the computer, open PaperScroll → *Settings* → **手机连接 (phone connection)**. It lists the addresses this
   computer can be reached at, e.g. `http://100.x.y.z:8766`, with a QR code.
3. Open the app, type that address (`100.x.y.z` alone is enough — it tries the usual ports) and tap **连接**.

To switch to another computer later: *Settings → 连接 → 更换电脑*, or *更换电脑地址* on the offline page.

## 3. Build it yourself (optional)

### Windows (no Android Studio needed)

```powershell
cd paperscroll\app
# one-time: portable JDK 21 + Android SDK into ..\toolchain (~2 GB, git-ignored)
powershell -ExecutionPolicy Bypass -File scripts\setup-android.ps1
# build (needs Node.js 20+)
powershell -ExecutionPolicy Bypass -File build-apk.ps1
# optional: pre-fill your address on the setup page
powershell -ExecutionPolicy Bypass -File build-apk.ps1 -Server http://100.x.y.z:8766
```

If you already have JDK 21 and the Android SDK, set `JAVA_HOME` and `ANDROID_HOME` and skip the setup script.
Gradle 8.11 does **not** run on JDK 22+; use JDK 21.

### Linux / macOS

```bash
cd paperscroll/app
export JAVA_HOME=/path/to/jdk-21
export ANDROID_HOME=$HOME/Android/Sdk        # needs platforms;android-35 and build-tools;35.0.0
./build-apk.sh                               # or: ./build-apk.sh http://100.x.y.z:8766 to pre-fill
```

The SDK packages can be installed with `sdkmanager "platform-tools" "platforms;android-35" "build-tools;35.0.0"`
or through Android Studio.

### Output

- `dist/PaperScroll.apk` — debug-signed unless you sign a release (below), ~5 MB, Android 6.0+ (API 23).
- A copy in `web/download/PaperScroll.apk`, so phones can download it from your server.

### Release signing

Create a keystore once and **keep it** (every update must be signed with the same key):

```bash
keytool -genkeypair -keystore release.jks -alias paperscroll -keyalg RSA -keysize 4096 -validity 36500
```

Then build with `PAPERSCROLL_KEYSTORE=/path/release.jks PAPERSCROLL_KEYSTORE_PASSWORD=…` set
(`build-apk.ps1 -Release`, or `RELEASE=1 ./build-apk.sh`). Never commit the keystore or its password.

## How it works

- `app/shell/` holds the only bundled pages: the setup page (`index.html`) and the offline page.
- `ServerConfigPlugin` stores the address in the app's private preferences. Pages switch it with links:
  `paperscroll://set?url=…`, `paperscroll://reset`, `paperscroll://retry`.
- `MainActivity` reads the saved address before the Capacitor bridge starts and uses it as `server.url`, so the
  interface and native plugins run on your server's origin.
- The WebView's user agent ends in `PaperScrollShell/2`, which tells the interface it can offer *更换电脑*.

## Customising

| What | Where |
|---|---|
| App name / package id | `app/capacitor.config.json` (`appName`, `appId`) and `app/android/app/build.gradle` (`applicationId`, `namespace`) |
| Icon and splash | edit `app/icon/icon.html`, then `app/icon/render-icons.ps1` (headless Edge) and `python app/icon/make-res.py` |
| Splash / window colours | `app/android/app/src/main/res/values/ps_colors.xml` (+ `values-night/`) |
| Setup / offline pages | `app/shell/` |

## Notes

- The app ignores the system font-size setting (WebView text zoom) because it breaks the one-card-per-screen
  layout; use *Settings → 阅读 → 字号* in the app instead.
- Cleartext HTTP is allowed because traffic inside a tailnet is already encrypted by WireGuard. On an untrusted
  network use HTTPS instead (e.g. `tailscale serve --https`).
- Some Android skins (Huawei, Xiaomi, OPPO…) stop VPN apps in the background: allow Tailscale to run in the
  background and exclude it from battery optimisation.

# Android app

The Android app is a thin [Capacitor](https://capacitorjs.com) shell around the interface served by **your own**
PaperScroll server. It adds native touches (haptics, share sheet, file export, status-bar colours, back button,
splash screen) and an offline page. Because the interface is loaded from the server, later UI updates reach the
phone without reinstalling.

**One APK works for everybody.** Nothing about your computer is built in: on first launch the app pairs with your
computer (QR code, or pick it on the same Wi-Fi and type a 6-digit code) and remembers it.

## 1. Get the APK

- **Download** `PaperScroll-<version>.apk` from the original project's
  [GitHub Releases](https://github.com/yanggoumao2/paperscroll/releases/latest) (release-signed, Android 6.0+). The
  app is only a shell: the environmental epidemiology interface and library come from your computer, so the
  original APK works unchanged, **or**
- **build it yourself** (below), **or**
- if your server has a copy, open `http://<server-address>/download/PaperScroll.apk` on the phone.

Allow installing from this source when Android asks. To update later, install the new APK over the old one —
your library lives on the computer and is kept. (APKs signed with different keys cannot replace each other: if
you switch between a downloaded and a self-built APK, uninstall first.)

## 2. Pair it with your computer

On the computer: PaperScroll tray icon → **连接手机…** (or *Settings → 手机连接*). Then any of:

- **Scan with the phone's camera.** The page that opens offers *用 App 打开* (or the APK if the app is missing).
- **Scan inside the app**: *扫描电脑上的二维码* on the setup page (asks for camera permission once).
- **Same Wi-Fi**: the setup page lists computers found on the network (mDNS); tap yours and type the 6-digit code.
- **By address**: *手动输入电脑地址*, e.g. `192.168.1.23` or a Tailscale `100.x.y.z`, then the 6-digit code.

The app stores every address the computer reported (Wi-Fi, Tailscale) and on each start uses the first one that
answers, so the same pairing works at home and, with Tailscale, away from home (set it up on the computer under
*Settings → 手机连接 → 在外面也能用*, install Tailscale on the phone from Google Play or the
[official APK](https://pkgs.tailscale.com/stable/#android), sign in with the same account and scan again). To pair again or switch computers:
*Settings → 连接 → 重新配对*, or the button on the offline page.

## 3. Build it yourself (optional)

### Windows (no Android Studio needed)

```powershell
cd paperScroll_EnvEpi\app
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
cd paperScroll_EnvEpi/app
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

- `app/shell/` holds the only bundled pages: the setup page (`index.html`, with the jsQR scanner) and the offline page.
- `ServerConfigPlugin` stores the computer's addresses and access token in the app's private preferences and finds
  computers on the Wi-Fi (`discover()`, Android NSD, service `_paperscroll._tcp`). Pages change the pairing with
  links: `paperscroll://pair?t=…&a=…&n=…`, `paperscroll://reset`, `paperscroll://retry`; the same `pair` link opens
  the app from the browser.
- `MainActivity` probes the saved addresses (`/api/ping`, ~1.5 s), sets the token cookie for them, and uses the
  first that answers as `server.url` before the Capacitor bridge starts, so the interface and native plugins run on
  your server's origin.
- The WebView's user agent ends in `PaperScrollShell/2`, which tells the interface it can offer *重新配对*.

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
- Cleartext HTTP is allowed: on your own Wi-Fi and inside a tailnet (encrypted by WireGuard) that is acceptable,
  and requests carry the pairing token. On an untrusted network use Tailscale or HTTPS (`tailscale serve --https`).
- Some Android skins (Huawei, Xiaomi, OPPO…) stop VPN apps in the background: allow Tailscale to run in the
  background and exclude it from battery optimisation.

# Desktop app

The desktop app runs the PaperScroll server in the background with a tray icon and its own window, keeps your
library on your computer and lets your phone connect to it.

> **This edition has no prebuilt installers.** The installers on the original project's Releases page are the
> arXiv version. Build the desktop app yourself ([Windows](#build-the-windows-app-yourself),
> [Linux / macOS](#linux-and-macos)), run it from source, or simply run the server with `./start.sh`
> ([server.md](server.md)). The environmental epidemiology edition keeps its data in its own folder
> (`PaperScroll-EnvEpi`), so it can be installed next to the original PaperScroll without touching it.

## Install (Windows 10/11, 64-bit)

1. Build `PaperScroll-Setup-<version>.exe` ([below](#build-the-windows-app-yourself)), or take it from this
   repository's Releases if you published one.
2. Run it. No administrator rights are needed; it installs for your user only.
   Windows SmartScreen may say *"Windows protected your PC"* because the installer is not code-signed:
   click **More info → Run anyway**.
3. PaperScroll opens in its own window (its own icon in the taskbar; nothing to do with your web browser). Pick your directions, write one sentence about your research and start
   scrolling; then enter an OpenAlex API key under *设置 → 论文库*. The first sync downloads two years of papers
   and the embedding model (~120 MB) in the background.
4. When Windows asks whether PaperScroll may use the network, click **Allow** — this lets your phone on the same
   Wi-Fi reach it.

Closing the window does not quit PaperScroll: it keeps running in the tray (the icon near the clock), so the phone
can still connect and papers keep syncing. Use the tray menu to open it again or to quit:

| Menu | |
|---|---|
| 打开 PaperScroll | open the window (also: double-click the icon) |
| 连接手机… | show the pairing QR code |
| 立即同步论文 | fetch new papers now (it also syncs twice a day by itself) |
| 开机时自动启动 | start with Windows, so the phone can always connect |
| 打开数据文件夹 | `%APPDATA%\PaperScroll-EnvEpi`: database, figures, model, settings, logs |
| 退出 | stop PaperScroll |

Uninstalling keeps your data folder; delete it by hand to remove everything.

## Connect your phone

On the computer: tray → **连接手机…** (or *Settings → 手机连接*). It shows a QR code and a 6-digit code.

- **Android**: scan the QR code with the phone's camera (or inside the PaperScroll app). If the app is not
  installed yet, the page offers the APK. Alternatively open the app, pick your computer from *同一个 Wi-Fi 下的电脑*
  and type the 6-digit code.
- **iPhone / iPad**: scan the QR code with the Camera app, open it in Safari, then *Share → Add to Home Screen*.

<p align="center"><img src="images/pairing.png" width="640" alt="Android app setup page and the pairing page opened by the QR code"></p>
<p align="center"><sub>Left: the Android app's first screen (on a phone it lists the computers on your Wi-Fi). Right: the page the QR code opens.</sub></p>

The phone is now paired: only paired devices can open your PaperScroll. *Settings → 手机连接 → 取消所有设备的配对*
revokes all of them.

### Away from home

At home the phone talks to the computer over Wi-Fi. To use it elsewhere (lab, train), PaperScroll uses
[Tailscale](https://tailscale.com), a free private network between your own devices (no public IP, nothing exposed
to the internet). *Settings → 手机连接 → 在外面也能用* walks through it with buttons:

1. computer: install Tailscale (download button; then "重新检测");
2. computer: sign in (opens the sign-in page in your browser; Google / Microsoft / GitHub accounts work);
3. computer: 开启外网访问 (PaperScroll runs `tailscale serve` on port 8766 for you; it never changes a port 8766
   forwarding that something else set up);
4. phone: install Tailscale (App Store / Google Play / official APK) and sign in with the same account;
5. phone: scan the QR code again, so it also knows the Tailscale address. From then on the app uses whichever
   address answers.

The buttons only work in the desktop app's own window, so a paired phone cannot make the computer sign in to
anything. On Linux, `tailscale serve` may first need `sudo tailscale set --operator=$USER`.

## Updates

Tray menu → *更新到 …* or *Settings → 关于与更新 → 检查更新 / 立即更新* looks at the latest release of this
repository (`mantuntundelhy/paperScroll_EnvEpi`, set as `REPO` in `desktop/paperscroll_desktop.py`), downloads the
new installer, checks its size and SHA-256 against the release's `SHA256SUMS.txt`, installs it silently and opens
PaperScroll again. The library, likes, notes and settings in `%APPDATA%\PaperScroll-EnvEpi` are not touched.
(Windows installer only; on Linux and macOS install the new package.) While the repository is private, or has no
release, the check simply finds nothing; running from source, update with `git pull`.

## Linux and macOS

GitHub Actions (`.github/workflows/desktop.yml`, run by hand or on a `v*` tag) builds the packages on Windows,
Ubuntu and macOS; each build is started once headless and must answer the API. These builds have not been tested
for this edition yet.

- **Linux** (x86_64): `PaperScroll-<version>-linux-x86_64.tar.gz`. Unpack, run `./install.sh` (installs for your
  user into `~/.local/share/paperscroll-envepi-app`, adds a menu entry, starts it; `./install.sh --uninstall`
  removes it; the library in `~/.local/share/paperscroll-envepi` is kept).
  The window uses Qt WebEngine (bundled). The tray icon needs a desktop with a system tray (KDE, Xfce, Cinnamon;
  GNOME needs the AppIndicator extension); without one, closing the window quits PaperScroll.
- **macOS** (Apple silicon): `PaperScroll-<version>-macos.zip`, unzip and drag *PaperScroll.app* to Applications.
  The app is not notarised: the first time, right-click → *Open*.

Build yourself: `bash desktop/build.sh` (needs uv). Or run from source:

```bash
git clone https://github.com/mantuntundelhy/paperScroll_EnvEpi.git && cd paperScroll_EnvEpi
uv venv desktop/.venv --python 3.12
uv pip install --python desktop/.venv/bin/python -r server/pyproject.toml pystray pillow pywebview
desktop/.venv/bin/python desktop/paperscroll_desktop.py
```

## Build the Windows app yourself

```powershell
powershell -ExecutionPolicy Bypass -File desktop\build-windows.ps1
```

It needs [uv](https://docs.astral.sh/uv/) and downloads the Python packages, PyInstaller and Inno Setup on first
use. Output: `dist\desktop\PaperScroll\` (portable folder) and `dist\PaperScroll-Setup-<version>.exe`. If
`web\download\PaperScroll.apk` exists (built with `app\build-apk.ps1`), it is bundled, so phones can download the
Android app straight from the computer.

## How it works

- `paperscroll_desktop.py` starts the same FastAPI server as `server/run.py` in a background thread, with data in
  `%APPDATA%\PaperScroll-EnvEpi` (`~/Library/Application Support/PaperScroll-EnvEpi`,
  `~/.local/share/paperscroll-envepi`).
- It listens on all network interfaces (port 8765, or the next free one) and announces itself on the local network
  (mDNS `_paperscroll._tcp`). Every request needs the access token from pairing (`server/paperscroll/auth.py`).
- The window is a native window with an embedded web view ([pywebview](https://pywebview.flowrl.com): the
  WebView2 component that ships with Windows 10/11, WKWebView on macOS). It keeps its own storage, separate from
  any browser. If no web view is available (very old Windows without WebView2), it falls back to an Edge/Chrome
  app window or the default browser.
- Starting a second time brings up the window of the running instance.

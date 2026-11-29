# Desktop app

The desktop app is the easiest way to run PaperScroll: one installer, no Python, no command line. It runs the
PaperScroll server in the background, keeps your library on your computer and lets your phone connect to it.

## Install (Windows 10/11, 64-bit)

1. Download `PaperScroll-Setup-<version>.exe` from [GitHub Releases](https://github.com/yanggoumao2/paperscroll/releases/latest).
2. Run it. No administrator rights are needed; it installs for your user only.
   Windows SmartScreen may say *"Windows protected your PC"* because the installer is not code-signed:
   click **More info → Run anyway**.
3. PaperScroll opens in its own window (its own icon in the taskbar; nothing to do with your web browser). Write one sentence about your research and start scrolling. The first
   sync downloads recent papers and the embedding model (~120 MB) in the background.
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
| 打开数据文件夹 | `%APPDATA%\PaperScroll`: database, figures, model, settings, logs |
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

At home the phone talks to the computer over Wi-Fi. To use it elsewhere (lab, train), install
[Tailscale](https://tailscale.com/download) on the computer and on the phone and sign in with the same account.
The desktop app notices Tailscale and sets up the forwarding itself (`tailscale serve` on port 8766); scan the QR
code once more so the phone learns the Tailscale address. From then on the app picks whichever address answers.

## macOS and Linux

The desktop app is the same Python program (`desktop/paperscroll_desktop.py`); macOS and Linux packages are not
published yet. Until then, run it from source:

```bash
git clone https://github.com/yanggoumao2/paperscroll && cd paperscroll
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
  `%APPDATA%\PaperScroll` (`~/Library/Application Support/PaperScroll`, `~/.local/share/paperscroll`).
- It listens on all network interfaces (port 8765, or the next free one) and announces itself on the local network
  (mDNS `_paperscroll._tcp`). Every request needs the access token from pairing (`server/paperscroll/auth.py`).
- The window is a native window with an embedded web view ([pywebview](https://pywebview.flowrl.com): the
  WebView2 component that ships with Windows 10/11, WKWebView on macOS). It keeps its own storage, separate from
  any browser. If no web view is available (very old Windows without WebView2), it falls back to an Edge/Chrome
  app window or the default browser.
- Starting a second time brings up the window of the running instance.

"""PaperScroll desktop app.

Runs the PaperScroll server in the background, shows an icon in the system tray and opens the interface in its
own window (Edge/Chrome "app" window, or the default browser). Everything a user would otherwise set up by hand
is done here: the data folder, listening on the local network, pairing, Tailscale forwarding, start at login.

    PaperScroll.exe                 start (or, if already running, just open the window)
    PaperScroll.exe --background    start without opening a window (used at login)

Run from source:  python desktop/paperscroll_desktop.py
"""
from __future__ import annotations

import json
import logging
import logging.handlers
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

APP = "PaperScroll"
FROZEN = getattr(sys, "frozen", False)
BASE = Path(getattr(sys, "_MEIPASS", "")) if FROZEN else Path(__file__).resolve().parents[1]
RELEASES = "https://github.com/yanggoumao2/paperscroll/releases/latest"


def data_dir() -> Path:
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming") / APP
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "paperscroll"


os.environ.setdefault("PAPERSCROLL_DATA", str(data_dir()))
os.environ.setdefault("PAPERSCROLL_WEB", str(BASE / "web"))
os.environ.setdefault("HF_HOME", str(Path(os.environ["PAPERSCROLL_DATA"]) / "hf"))
if not FROZEN:
    sys.path.insert(0, str(BASE / "server"))

from paperscroll import __version__, auth, config  # noqa: E402

config.DATA.mkdir(parents=True, exist_ok=True)
if sys.stdout is None or sys.stderr is None:   # windowed build: no console
    _out = open(config.DATA / "desktop-console.log", "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stdout or _out
    sys.stderr = sys.stderr or _out
    import faulthandler
    faulthandler.enable(_out)   # a crash in native code (ONNX runtime, tray) still leaves a trace
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
                    handlers=[logging.handlers.RotatingFileHandler(config.LOG_PATH, maxBytes=2_000_000, backupCount=3,
                                                                   encoding="utf-8")])
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("paperscroll.desktop")


# ------------------------------------------------------------------ first run and the server

def first_run_config() -> dict:
    """Desktop defaults: phones on the same Wi-Fi can reach it (pairing required), Tailscale is used if present."""
    new = not config.CONFIG_PATH.exists()
    cfg = config.load()
    if new:
        cfg.update(host="0.0.0.0", auto_tailscale=True)
        config.save(cfg)
    return cfg


def ping(port: int) -> dict | None:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/ping", timeout=2) as r:
            d = json.loads(r.read())
            return d if d.get("app") == "paperscroll" else None
    except Exception:
        return None


def port_free(host: str, port: int) -> bool:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind((host, port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def pick_port(cfg: dict) -> int:
    port = int(cfg.get("port", 8765))
    if port_free(cfg["host"], port):
        return port
    for p in range(8767, 8800):
        if port_free(cfg["host"], p):
            cfg["port"] = p
            config.save(cfg)
            log.info("port %s busy, using %s", port, p)
            return p
    raise SystemExit("no free port")


def start_server(cfg: dict, port: int):
    import uvicorn
    from paperscroll.main import app
    server = uvicorn.Server(uvicorn.Config(app, host=cfg["host"], port=port, log_level="warning", log_config=None))
    t = threading.Thread(target=server.run, name="server", daemon=True)
    t.start()
    for _ in range(150):
        if server.started:
            break
        time.sleep(0.1)
    return server, t


# ------------------------------------------------------------------ window

def local_url(port: int, frag: str = "") -> str:
    return f"http://127.0.0.1:{port}/?t={auth.token()}{frag}"


def _browser_app() -> list[str] | None:
    """A Chromium browser that can open a page as a plain app window."""
    if sys.platform == "win32":
        for root in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA")):
            for rel in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
                if root and (Path(root) / rel).exists():
                    return [str(Path(root) / rel)]
        return None
    if sys.platform == "darwin":
        for app in ("Google Chrome", "Microsoft Edge", "Chromium"):
            exe = Path(f"/Applications/{app}.app/Contents/MacOS/{app}")
            if exe.exists():
                return [str(exe)]
        return None
    for name in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge"):
        if shutil.which(name):
            return [shutil.which(name)]
    return None


def open_window(port: int, frag: str = "") -> None:
    url = local_url(port, frag)
    exe = _browser_app()
    if exe:
        try:
            subprocess.Popen(exe + [f"--app={url}", "--no-first-run", "--no-default-browser-check"])
            return
        except OSError:
            pass
    webbrowser.open(url)


# ------------------------------------------------------------------ start at login

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def _launch_cmd() -> str:
    if FROZEN:
        return f'"{sys.executable}" --background'
    pyw = Path(sys.executable).with_name("pythonw.exe")
    return f'"{pyw if pyw.exists() else sys.executable}" "{Path(__file__).resolve()}" --background'


def autostart_enabled() -> bool:
    if sys.platform == "win32":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
                winreg.QueryValueEx(k, APP)
                return True
        except OSError:
            return False
    return _autostart_file().exists()


def _autostart_file() -> Path:
    if sys.platform == "darwin":
        return Path.home() / "Library" / "LaunchAgents" / "org.kunyu.paperscroll.plist"
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "autostart" / "paperscroll.desktop"


def set_autostart(on: bool) -> None:
    if sys.platform == "win32":
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            if on:
                winreg.SetValueEx(k, APP, 0, winreg.REG_SZ, _launch_cmd())
            else:
                try:
                    winreg.DeleteValue(k, APP)
                except OSError:
                    pass
        return
    f = _autostart_file()
    if not on:
        f.unlink(missing_ok=True)
        return
    f.parent.mkdir(parents=True, exist_ok=True)
    args = [sys.executable, "--background"] if FROZEN else [sys.executable, str(Path(__file__).resolve()), "--background"]
    if sys.platform == "darwin":
        items = "".join(f"<string>{a}</string>" for a in args)
        f.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<plist version="1.0"><dict><key>Label</key>'
                     f'<string>org.kunyu.paperscroll</string><key>ProgramArguments</key><array>{items}</array>'
                     '<key>RunAtLoad</key><true/></dict></plist>\n', encoding="utf-8")
    else:
        f.write_text("[Desktop Entry]\nType=Application\nName=PaperScroll\nExec=" + " ".join(f'"{a}"' for a in args)
                     + "\nX-GNOME-Autostart-enabled=true\n", encoding="utf-8")


# ------------------------------------------------------------------ updates

def newer_release() -> str | None:
    """Tag of a newer GitHub release, if any (checked once at start; failures are ignored)."""
    try:
        req = urllib.request.Request("https://api.github.com/repos/yanggoumao2/paperscroll/releases/latest",
                                     headers={"User-Agent": "PaperScroll-desktop", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=8) as r:
            tag = json.loads(r.read()).get("tag_name", "").lstrip("v")
        as_tuple = lambda v: tuple(int(x) for x in v.split(".")[:3] if x.isdigit())   # noqa: E731
        return tag if tag and as_tuple(tag) > as_tuple(__version__) else None
    except Exception:
        return None


# ------------------------------------------------------------------ tray

def _icon_image():
    from PIL import Image
    for p in (BASE / "desktop" / "icon.png", BASE / "web" / "icon-192.png"):
        if p.exists():
            return Image.open(p)
    return Image.new("RGB", (64, 64), (194, 59, 34))


def run_tray(port: int, server) -> None:
    import pystray
    from pystray import Menu, MenuItem as Item
    update = {"tag": None}

    def sync(_icon=None, _item=None):
        from paperscroll import jobs
        jobs.trigger()
        icon.notify("开始同步论文", APP)

    def quit_(_icon=None, _item=None):
        server.should_exit = True
        icon.stop()

    def toggle_autostart(_icon, _item):
        set_autostart(not autostart_enabled())

    def open_data(_icon=None, _item=None):
        if sys.platform == "win32":
            os.startfile(config.DATA)   # noqa: S606
        else:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(config.DATA)])

    menu = Menu(
        Item("打开 PaperScroll", lambda: open_window(port), default=True),
        Item("连接手机…", lambda: open_window(port, "#connect")),
        Item("立即同步论文", sync),
        Menu.SEPARATOR,
        Item("开机时自动启动", toggle_autostart, checked=lambda _i: autostart_enabled()),
        Item("打开数据文件夹", open_data),
        Item(lambda _i: f"有新版本 {update['tag']}，去下载" if update["tag"] else f"版本 {__version__}",
             lambda: webbrowser.open(RELEASES), enabled=lambda _i: bool(update["tag"])),
        Menu.SEPARATOR,
        Item("退出", quit_),
    )
    icon = pystray.Icon(APP, _icon_image(), f"{APP} · 运行中", menu)

    def later():
        update["tag"] = newer_release()
        if update["tag"]:
            icon.update_menu()
            icon.notify(f"PaperScroll {update['tag']} 已发布，点托盘菜单去下载", APP)
    threading.Thread(target=later, daemon=True).start()
    icon.run()


# ------------------------------------------------------------------ main

def main() -> None:
    background = "--background" in sys.argv
    cfg = first_run_config()
    port = int(cfg.get("port", 8765))
    other = ping(port)
    if other:   # already running: this launch only opens the window
        if not background:
            open_window(port)
        return
    port = pick_port(cfg)
    log.info("PaperScroll desktop %s starting on %s:%s, data %s", __version__, cfg["host"], port, config.DATA)
    server, thread = start_server(cfg, port)
    if not server.started:
        log.error("server did not start")
        return
    if not background:
        open_window(port)
    try:
        run_tray(port, server)
    except Exception:   # no tray available (some Linux desktops): keep serving until killed
        log.exception("tray unavailable")
        thread.join()
    server.should_exit = True
    thread.join(timeout=10)


if __name__ == "__main__":
    main()

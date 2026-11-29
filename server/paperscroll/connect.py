"""Which addresses a phone can use to reach this server, and the pairing link shown as a QR code.

Nothing here is specific to one machine: the LAN address is taken from the outgoing network interface, and
Tailscale (if installed and signed in) is asked for this computer's tailnet address and name. The phone app is
given all of them and uses whichever answers (LAN at home, Tailscale elsewhere)."""
from __future__ import annotations

import json
import logging
import shutil
import socket
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

from . import auth, config

log = logging.getLogger("paperscroll.connect")
SERVE_PORT = 8766   # tailscale serve forwards this tailnet port to the local server


def _tailscale() -> str | None:
    exe = shutil.which("tailscale")
    if not exe and sys.platform == "win32":
        p = Path(r"C:\Program Files\Tailscale\tailscale.exe")
        exe = str(p) if p.exists() else None
    if not exe and sys.platform == "darwin":
        p = Path("/Applications/Tailscale.app/Contents/MacOS/Tailscale")
        exe = str(p) if p.exists() else None
    return exe


def _run(args: list[str], timeout: float = 4) -> str:
    try:
        flags = 0x08000000 if sys.platform == "win32" else 0   # CREATE_NO_WINDOW: no console flash under pythonw
        return subprocess.run(args, capture_output=True, text=True, timeout=timeout, creationflags=flags).stdout
    except Exception:
        return ""


def _open(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=0.8):
            return True
    except OSError:
        return False


def lan_ip() -> str | None:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 9))   # no packet is sent; this only picks the outgoing interface
        ip = s.getsockname()[0]
        return None if ip.startswith("127.") or ip.startswith("100.") else ip
    except OSError:
        return None
    finally:
        s.close()


def tailscale_info() -> dict:
    """{'exe', 'ip', 'name'}; ip is None when Tailscale is missing, stopped or signed out."""
    exe = _tailscale()
    ip, name = None, None
    if exe:
        ip = (_run([exe, "ip", "-4"]).split() or [None])[0]
        try:
            st = json.loads(_run([exe, "status", "--json"]) or "{}")
            name = (st.get("Self") or {}).get("DNSName", "").rstrip(".") or None
        except ValueError:
            pass
    return {"exe": exe, "ip": ip, "name": name}


def serve_target(exe: str | None = None) -> str | None:
    """Where `tailscale serve` forwards tailnet port 8766 (e.g. '127.0.0.1:8765'), or None."""
    exe = exe or _tailscale()
    if not exe:
        return None
    try:
        st = json.loads(_run([exe, "serve", "status", "--json"]) or "{}")
        return ((st.get("TCP") or {}).get(str(SERVE_PORT)) or {}).get("TCPForward")
    except ValueError:
        return None


def _serves_us(exe: str | None, port: int) -> bool:
    t = serve_target(exe) or ""
    return t.rsplit(":", 1)[-1] == str(port) and t.split(":")[0] in ("127.0.0.1", "localhost")


def auto_tailscale() -> str:
    """Desktop app: make the server reachable over Tailscale without the user typing a command."""
    port = int(config.load().get("port", 8765))
    ts = tailscale_info()
    if not ts["ip"]:
        return "no tailscale"
    if _serves_us(ts["exe"], port):
        return "already"
    if serve_target(ts["exe"]):   # port 8766 is forwarded somewhere else: the user set that up, leave it
        log.info("tailscale serve %s already forwards to %s; not changed", SERVE_PORT, serve_target(ts["exe"]))
        return "taken"
    out = _run([ts["exe"], "serve", "--bg", f"--tcp={SERVE_PORT}", f"tcp://127.0.0.1:{port}"], timeout=15)
    ok = _serves_us(ts["exe"], port)
    log.info("tailscale serve on %s: %s %s", SERVE_PORT, "ok" if ok else "failed", out.strip()[:200])
    return "started" if ok else "failed"


def computer_name() -> str:
    return socket.gethostname() or "PaperScroll"


def addresses() -> dict:
    cfg = config.load()
    port = int(cfg.get("port", 8765))
    on_lan = cfg.get("host") in ("0.0.0.0", "::")
    shown: list[dict] = []     # listed on the settings page
    targets: list[str] = []    # handed to the phone app, tried in this order
    if on_lan:
        ip = lan_ip()
        if ip:
            shown.append({"url": f"http://{ip}:{port}", "how": "同一 Wi-Fi（局域网）"})
            targets.append(f"http://{ip}:{port}")
    ts = tailscale_info()
    if ts["ip"]:
        if _serves_us(ts["exe"], port):
            shown.append({"url": f"http://{ts['ip']}:{SERVE_PORT}", "how": "Tailscale（不在同一 Wi-Fi 时用）"})
            targets.append(f"http://{ts['ip']}:{SERVE_PORT}")
        elif not on_lan and not serve_target(ts["exe"]):
            shown.append({"url": f"http://{ts['ip']}:{SERVE_PORT}", "how": "Tailscale：还没转发，见下方命令",
                          "todo": f"tailscale serve --bg --tcp={SERVE_PORT} tcp://127.0.0.1:{port}"})
        if on_lan:
            targets.append(f"http://{ts['ip']}:{port}")   # direct, if the firewall lets it through
        if ts["name"] and _open(ts["name"], 443):
            shown.append({"url": f"https://{ts['name']}", "how": "Tailscale HTTPS（iPhone 推荐）"})
            targets.append(f"https://{ts['name']}")
    targets = list(dict.fromkeys(targets))
    name = computer_name()
    pair_url = None
    if targets:
        pair_url = (f"{targets[0]}/pair?t={quote(auth.token())}&a={quote(','.join(targets), safe='')}"
                    f"&n={quote(name)}")
    return {"addresses": shown, "targets": targets, "pair_url": pair_url, "name": name,
            "pair": auth.pair_code(), "tailscale": bool(ts["exe"]), "tailscale_on": bool(ts["ip"]),
            "host": cfg.get("host"), "port": port}

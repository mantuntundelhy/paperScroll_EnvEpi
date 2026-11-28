"""Which addresses a phone can use to reach this server (shown with a QR code on the settings page).

Nothing here is specific to one machine: Tailscale is asked for this computer's tailnet address and name, and the
LAN address is only offered when the server listens on all interfaces (host 0.0.0.0 in data/config.json)."""
from __future__ import annotations

import json
import shutil
import socket
import subprocess
import sys
from pathlib import Path

from . import config


def _tailscale() -> str | None:
    exe = shutil.which("tailscale")
    if not exe and sys.platform == "win32":
        p = Path(r"C:\Program Files\Tailscale\tailscale.exe")
        exe = str(p) if p.exists() else None
    if not exe and sys.platform == "darwin":
        p = Path("/Applications/Tailscale.app/Contents/MacOS/Tailscale")
        exe = str(p) if p.exists() else None
    return exe


def _run(args: list[str]) -> str:
    try:
        flags = 0x08000000 if sys.platform == "win32" else 0   # CREATE_NO_WINDOW: no console flash under pythonw
        return subprocess.run(args, capture_output=True, text=True, timeout=4, creationflags=flags).stdout
    except Exception:
        return ""


def _open(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=0.8):
            return True
    except OSError:
        return False


def _lan_ip() -> str | None:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 9))   # no packet is sent; this only picks the outgoing interface
        ip = s.getsockname()[0]
        return None if ip.startswith("127.") or ip.startswith("100.") else ip
    except OSError:
        return None
    finally:
        s.close()


def addresses() -> dict:
    cfg = config.load()
    port = int(cfg.get("port", 8765))
    out: list[dict] = []
    ts = _tailscale()
    ts_ip, ts_name = None, None
    if ts:
        ts_ip = (_run([ts, "ip", "-4"]).split() or [None])[0]
        try:
            st = json.loads(_run([ts, "status", "--json"]) or "{}")
            ts_name = (st.get("Self") or {}).get("DNSName", "").rstrip(".") or None
        except ValueError:
            pass
    if ts_ip:
        for p, how in ((8766, "Tailscale（tailscale serve 转发，推荐）"), (port, "Tailscale（直连端口）")):
            if _open(ts_ip, p):
                out.append({"url": f"http://{ts_ip}:{p}", "how": how})
                break
        else:
            out.append({"url": f"http://{ts_ip}:8766", "how": "Tailscale：还没转发，见下方命令", "todo":
                        f"tailscale serve --bg --tcp=8766 tcp://127.0.0.1:{port}"})
        if ts_name and _open(ts_name, 443):
            out.append({"url": f"https://{ts_name}", "how": "Tailscale HTTPS（iPhone 推荐，分享/复制可用）"})
    if cfg.get("host") in ("0.0.0.0", "::"):
        ip = _lan_ip()
        if ip:
            out.append({"url": f"http://{ip}:{port}", "how": "同一 Wi-Fi（局域网）"})
    return {"addresses": out, "tailscale": bool(ts), "host": cfg.get("host"), "port": port}

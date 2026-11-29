"""Announce the server on the local network (mDNS / DNS-SD, service type _paperscroll._tcp), so the phone app can
list "computers found on this Wi-Fi" without anyone typing an address. Announcing reveals only the computer's
name and address; using the server still needs pairing (auth.py)."""
from __future__ import annotations

import logging
import socket

from . import __version__, connect

log = logging.getLogger("paperscroll.discovery")
TYPE = "_paperscroll._tcp.local."
_zc = None
_info = None


def start(port: int) -> None:
    global _zc, _info
    ip = connect.lan_ip()
    if not ip:
        return
    try:
        from zeroconf import ServiceInfo, Zeroconf
        name = connect.computer_name()
        _info = ServiceInfo(TYPE, f"{name}.{TYPE}", addresses=[socket.inet_aton(ip)], port=port,
                            properties={"v": __version__, "name": name}, server=f"{name}.local.")
        _zc = Zeroconf()
        _zc.register_service(_info, allow_name_change=True)
        log.info("announced %s on %s:%s", TYPE, ip, port)
    except Exception as e:   # optional: pairing by QR code or address still works
        log.warning("mDNS announcement failed: %s", e)
        _zc = None


def stop() -> None:
    global _zc
    if _zc:
        try:
            _zc.unregister_service(_info)
            _zc.close()
        except Exception:
            pass
        _zc = None

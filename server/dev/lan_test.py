"""Which addresses would be put in the pairing QR code on this computer (read-only).
    server/.venv python server/dev/lan_test.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ifaddr  # noqa: E402

from paperscroll import connect  # noqa: E402

for ad in ifaddr.get_adapters():
    v4 = [ip.ip for ip in ad.ips if isinstance(ip.ip, str)]
    if v4:
        print(f"{'virtual' if connect.VIRTUAL.search(ad.nice_name + ' ' + ad.name) else 'real   '}  {ad.nice_name[:50]:50s} {v4}")
print("chosen for the QR code:", connect.lan_ips())

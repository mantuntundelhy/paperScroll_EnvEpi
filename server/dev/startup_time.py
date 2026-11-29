"""How long until the server answers, and until the first feed comes back, on a copy of a real library.
    server/.venv python server/dev/startup_time.py DATA_COPY_DIR PORT"""
import json
import os
import sys
import threading
import time
import urllib.request
from pathlib import Path

data, port = sys.argv[1], int(sys.argv[2])
os.environ["PAPERSCROLL_DATA"] = data
os.environ["PAPERSCROLL_AUTH"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
cfg_path = Path(data) / "config.json"
cfg = json.loads(cfg_path.read_text(encoding="utf-8-sig"))
cfg.update(host="127.0.0.1", port=port, auto_tailscale=False)   # a copy: no LAN announcement, no Tailscale changes
cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")

import uvicorn  # noqa: E402

from paperscroll import jobs  # noqa: E402

jobs.trigger = lambda *a, **k: False      # no sync from a copy
t0 = time.time()
from paperscroll.main import app  # noqa: E402

server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
threading.Thread(target=server.run, daemon=True).start()
while not server.started:
    time.sleep(0.05)
print(f"server answering after {time.time() - t0:.1f} s")
req = urllib.request.Request(f"http://127.0.0.1:{port}/api/feed", data=json.dumps({"n": 6}).encode(),
                             headers={"Content-Type": "application/json"}, method="POST")
t1 = time.time()
with urllib.request.urlopen(req, timeout=120) as r:
    out = json.loads(r.read())
print(f"first feed after {time.time() - t0:.1f} s from start ({time.time() - t1:.1f} s request): "
      f"{len(out['cards'])} cards, indexed {out['indexed']}")
t2 = time.time()
with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/ping", timeout=5) as r:
    print(f"ping during/after load: {time.time() - t2:.2f} s")
server.should_exit = True

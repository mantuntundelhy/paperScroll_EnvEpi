"""Pairing / access-token checks against a throw-away data directory (never the live one).
Run: .venv\\Scripts\\python.exe dev\\auth_test.py"""
import os
import sys
import tempfile
from pathlib import Path

os.environ["PAPERSCROLL_DATA"] = tempfile.mkdtemp(prefix="ps-auth-")
os.environ["PAPERSCROLL_AUTH"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from paperscroll import auth, config, connect, discovery, jobs  # noqa: E402

jobs.start = jobs.stop = lambda *a, **k: None          # no sync, no model download
discovery.start = discovery.stop = lambda *a, **k: None
connect.tailscale_info = lambda: {"exe": None, "ip": None, "name": None, "state": None, "auth_url": None}
connect.lan_ip = lambda: "192.168.1.23"
connect.lan_ips = lambda: ["192.168.1.23"]

from fastapi.testclient import TestClient  # noqa: E402
from paperscroll.main import app  # noqa: E402

ok = True


def check(name, cond):
    global ok
    ok &= bool(cond)
    print(("PASS " if cond else "FAIL ") + name)


with TestClient(app, base_url="http://192.168.1.23:8765") as c:
    tok = auth.token()
    check("token persisted in config", config.load()["access_token"] == tok)
    check("ping is public", c.get("/api/ping").json()["app"] == "paperscroll")
    check("ping says unpaired", c.get("/api/ping").json()["paired"] is False)
    r = c.get("/api/status"); check("api without token -> 401", r.status_code == 401 and r.json().get("unpaired"))
    r = c.get("/"); check("page without token -> locked page", "先和电脑配对" in r.text)
    r = c.get("/app.js"); check("app.js without token -> locked page", "先和电脑配对" in r.text)
    check("pair page is public", "配对" in c.get("/pair?t=x").text)
    check("apk folder is public (404 not locked)", c.get("/download/none.apk").status_code == 404)
    check("manifest public without token", "?t=" not in c.get("/manifest.webmanifest").json()["start_url"])
    r = c.get("/api/status", headers={auth.HEADER: "wrong"}); check("wrong token -> 401", r.status_code == 401)
    r = c.get("/api/status", headers={auth.HEADER: tok}); check("header token -> 200", r.status_code == 200)

    c.cookies.clear()
    r = c.get("/?t=" + tok + "&p=2501.00001", follow_redirects=False)
    print("   ", r.status_code, r.headers.get("location"), r.headers.get("set-cookie", "")[:30])
    check("?t= sets cookie and redirects without it", r.status_code == 303 and r.headers["location"] == "/?p=2501.00001"
          and auth.COOKIE in r.headers.get("set-cookie", ""))
    check("cookie now works", c.get("/api/status").status_code == 200)
    check("manifest start_url carries token when paired", c.get("/manifest.webmanifest").json()["start_url"] == "/?t=" + tok)
    info = c.get("/api/connect").json()
    check("connect lists LAN address", info["targets"] == ["http://192.168.1.23:8765"])
    check("pair url carries token and addresses", info["pair_url"].startswith("http://192.168.1.23:8765/pair?t=")
          and "a=http%3A%2F%2F192.168.1.23%3A8765" in info["pair_url"])
    code = info["pair"]["code"]
    check("6-digit code", len(code) == 6 and code.isdigit())

with TestClient(app) as phone:   # a second device without the cookie
    r = phone.post("/api/pair", json={"code": "000000" if code != "000000" else "111111"})
    check("wrong code -> 403", r.status_code == 403)
    r = phone.post("/api/pair", json={"code": code})
    check("right code -> token", r.status_code == 200 and r.json()["token"] == tok and r.json()["targets"])
    r = phone.post("/api/pair", json={"code": code}); check("code is single-use", r.status_code == 403)
    code2 = auth.pair_code()["code"]
    for _ in range(5):
        phone.post("/api/pair", json={"code": "abc"})
    check("5 wrong tries burn the code", phone.post("/api/pair", json={"code": code2}).status_code == 403)
    code3 = auth.pair_code()["code"]
    check("then the new code works", phone.post("/api/pair", json={"code": code3}).status_code == 200)

with TestClient(app) as c:
    c.cookies.set(auth.COOKIE, tok)
    r = c.post("/api/connect/reset"); new = config.load()["access_token"]
    check("reset issues a new token", r.status_code == 200 and new != tok)
    check("this browser keeps working after reset", c.get("/api/status").status_code == 200)
with TestClient(app) as old:
    old.cookies.set(auth.COOKIE, tok)
    check("old token rejected after reset", old.get("/api/status").status_code == 401)

print("ALL PASS" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)

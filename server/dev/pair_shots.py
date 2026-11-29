"""End-to-end pairing check in a headless browser against a running server with pairing on (e.g. the packaged
desktop app started with a throw-away PAPERSCROLL_DATA). Usage:
    promo venv python server/dev/pair_shots.py BASE_URL TOKEN OUTDIR
Checks: unpaired browser gets the locked page; the QR link pairs a browser (cookie) and the interface loads;
desktop settings show QR + pairing code; the pairing page per platform; the Android setup page."""
import json
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

base, token, out = sys.argv[1].rstrip("/"), sys.argv[2], Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
root = Path(__file__).resolve().parents[2]
IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"
ANDROID = "Mozilla/5.0 (Linux; Android 14; HUAWEI) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Mobile Safari/537.36"
ok = True


def check(name, cond):
    global ok
    ok &= bool(cond)
    print(("PASS " if cond else "FAIL ") + name)


def api(path, body=None, method=None):
    req = urllib.request.Request(base + path, data=json.dumps(body).encode() if body is not None else None,
                                 method=method, headers={"x-paperscroll-token": token, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


prof = api("/api/profile")
if not prof.get("topic"):
    api("/api/profile", {"topic": "robot manipulation with diffusion policies and vision-language-action models",
                         "keywords": "", "prefs": prof.get("prefs")}, "PUT")
info = api("/api/connect")
# a test instance bound to 127.0.0.1 has no phone-reachable address; build the link the server would give
pair_url = info["pair_url"] or f"{base}/pair?t={token}&a={base}&n=Test"
print("targets:", info["targets"])

with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge")
    # 1. a stranger
    pg = b.new_page(viewport={"width": 1100, "height": 800})
    pg.goto(base + "/"); time.sleep(0.5)
    check("unpaired browser sees the locked page", "先和电脑配对" in pg.content())
    pg.screenshot(path=str(out / "1_locked.png")); pg.close()

    # 2. the desktop window (opened by the app with ?t=)
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    pg = ctx.new_page(); pg.goto(f"{base}/?t={token}")
    check("token removed from the address bar", "t=" not in pg.url)
    pg.wait_for_selector(".card:not(.skeleton) h2", timeout=90000)
    check("feed loads after pairing", pg.locator(".card:not(.skeleton) h2").count() > 0)
    pg.goto(base + "/?from=tray#connect")
    pg.wait_for_selector("#connect-section:not(.hidden) #c-list > *", timeout=30000)
    code = pg.locator("#c-code").inner_text().replace(" ", "")
    check("settings show the 6-digit code", len(code) == 6 and code.isdigit())
    check("settings show a QR code when there is an address", (pg.locator("#c-qr svg").count() > 0) == bool(info["pair_url"]))
    time.sleep(0.8); pg.locator("#connect-section").screenshot(path=str(out / "2_connect.png")); ctx.close()

    # 3. pairing page as each phone sees it after scanning
    for name, ua, vp in (("android", ANDROID, {"width": 390, "height": 844}), ("iphone", IPHONE, {"width": 390, "height": 844})):
        ctx = b.new_context(viewport=vp, user_agent=ua, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = ctx.new_page(); pg.goto(pair_url); time.sleep(0.6)
        pg.screenshot(path=str(out / f"3_pair_{name}.png"))
        if name == "android":
            href = pg.locator("#open-app").get_attribute("href")
            check("android pair page links into the app", href.startswith("intent://pair?t=") and "package=org.kunyu.paperscroll" in href)
        else:
            pg.click("#open-ios"); pg.wait_for_selector(".card:not(.skeleton) h2", timeout=60000); time.sleep(2.5)
            check("iphone: token kept in the address for Add to Home Screen", "t=" in pg.url)
            m = pg.evaluate("fetch('/manifest.webmanifest',{credentials:'include'}).then(r=>r.json())")
            check("iphone: manifest start_url carries the token", m["start_url"].startswith("/?t="))
            pg.screenshot(path=str(out / "4_iphone_feed.png"))
        ctx.close()

    # 4. Android app setup page (bundled in the APK; no native bridge here)
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    pg = ctx.new_page(); pg.goto((root / "app" / "shell" / "index.html").as_uri()); time.sleep(0.6)
    pg.screenshot(path=str(out / "5_android_setup.png"), full_page=True); ctx.close()
    b.close()

# 5. pairing by code, as the app does it
code = api("/api/connect")["pair"]["code"]
req = urllib.request.Request(base + "/api/pair", data=json.dumps({"code": code}).encode(), headers={"Content-Type": "application/json"})
with urllib.request.urlopen(req, timeout=10) as r:
    check("pairing code returns the token", json.loads(r.read())["token"] == token)
print("ALL PASS" if ok else "SOME FAILED")

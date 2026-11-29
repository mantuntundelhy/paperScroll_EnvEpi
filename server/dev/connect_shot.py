"""Screenshot of Settings → 手机连接 (addresses + Tailscale steps) against a running sandbox.
    promo venv python server/dev/connect_shot.py BASE OUT.png"""
import sys
import time

from playwright.sync_api import sync_playwright

base, out = sys.argv[1].rstrip("/"), sys.argv[2]
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge")
    pg = b.new_page(viewport={"width": 1280, "height": 1400})
    pg.goto(base + "/?from=tray#connect")
    pg.wait_for_selector("#ts-wizard .ts-steps", timeout=90000); time.sleep(1.5)
    pg.locator("#connect-section").screenshot(path=out)
    print(pg.inner_text("#c-list"))
    print([x.inner_text()[:40] for x in pg.locator(".ts-steps > li").all()])
    b.close()

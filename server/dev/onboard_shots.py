"""Screenshots of the first-run page (fresh server) and the category picker (sandbox server).
    promo venv python server/dev/onboard_shots.py FRESH_BASE SANDBOX_BASE OUTDIR"""
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

fresh, sandbox, out = sys.argv[1].rstrip("/"), sys.argv[2].rstrip("/"), Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
errors = []
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge")
    for name, vp, scale in (("wide", {"width": 1440, "height": 900}, 1), ("phone", {"width": 390, "height": 844}, 2)):
        ctx = b.new_context(viewport=vp, device_scale_factor=scale)
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(fresh + "/"); pg.wait_for_selector("#ob-fields button", timeout=30000); time.sleep(1)
        pg.click('#ob-fields button[data-i="5"]'); pg.click('#ob-fields button[data-i="11"]'); time.sleep(0.5)
        pg.screenshot(path=str(out / f"onboard_{name}.png"), full_page=True)
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(sandbox + "/"); pg.wait_for_selector(".card:not(.skeleton) h2", timeout=90000)
        pg.click('.tabbar button[data-view="settings"]'); time.sleep(2.5)
        pg.click("#s-cat-pick"); time.sleep(0.8)
        pg.screenshot(path=str(out / f"picker_{name}.png"))
        pg.click('.cp-jump button[data-g="4"]'); time.sleep(1.2)
        pg.screenshot(path=str(out / f"picker_physics_{name}.png"))
        ctx.close()
    b.close()
print("page errors:", errors or "none")

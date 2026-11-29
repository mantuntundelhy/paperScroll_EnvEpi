"""Screenshots of the wide-screen (desktop) layout and the phone layout against a running sandbox server.
    promo venv python server/dev/desktop_shots.py BASE OUTDIR"""
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

base, out = sys.argv[1].rstrip("/"), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
errors = []

with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge")
    for name, vp in (("wide1440", {"width": 1440, "height": 900}), ("wide1180", {"width": 1180, "height": 860}),
                     ("phone", {"width": 390, "height": 844})):
        ctx = b.new_context(viewport=vp, device_scale_factor=1 if name != "phone" else 2)
        pg = ctx.new_page()
        pg.on("pageerror", lambda e, n=name: errors.append(f"{n}: {e}"))
        pg.goto(base + "/")
        pg.wait_for_selector(".card:not(.skeleton) h2", timeout=90000)
        time.sleep(2.5)
        pg.screenshot(path=str(out / f"{name}_feed.png"))
        if name != "phone":
            for k in (2, 3, 4):
                pg.keyboard.press("ArrowDown"); time.sleep(3)
                pg.screenshot(path=str(out / f"{name}_feed{k}.png"))
            pg.keyboard.press("Enter"); time.sleep(1.2)
            pg.screenshot(path=str(out / f"{name}_detail.png"))
            pg.keyboard.press("Escape"); time.sleep(0.4)
        pg.click('.tabbar button[data-view="settings"]'); time.sleep(2)
        pg.screenshot(path=str(out / f"{name}_settings.png"))
        pg.click("#s-cat-pick"); time.sleep(0.8)
        pg.screenshot(path=str(out / f"{name}_picker.png"))
        pg.fill("#cp-q", "机器人"); time.sleep(0.4)
        pg.screenshot(path=str(out / f"{name}_picker_search.png"))
        pg.keyboard.press("Escape"); time.sleep(0.3)
        if not pg.locator("#sheet").is_hidden():
            pg.click("#cp-ok")
        pg.click('.tabbar button[data-view="library"]'); time.sleep(1.5)
        pg.screenshot(path=str(out / f"{name}_library.png"))
        ctx.close()
    b.close()
print("page errors:", errors or "none")

"""Phone-size feed card and close-reading sheet, for checking how the text is set.
    promo venv python server/dev/phone_detail.py BASE OUTDIR"""
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

base, out = sys.argv[1].rstrip("/"), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
UA = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Mobile Safari/537.36"
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge")
    ctx = b.new_context(viewport={"width": 360, "height": 780}, device_scale_factor=3, user_agent=UA, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    pg.goto(base + "/"); pg.wait_for_selector(".card:not(.skeleton) h2", timeout=90000); time.sleep(3)
    pg.screenshot(path=str(out / "phone_card.png"))
    pg.click(".card.in .actions [data-act=detail]"); time.sleep(1.2)
    pg.evaluate("document.querySelector('.sheet .abs').scrollIntoView({block: 'start'})"); time.sleep(0.5)
    pg.screenshot(path=str(out / "phone_detail.png"))
    print("text-align:", pg.evaluate("getComputedStyle(document.querySelector('.sheet .abs')).textAlign"),
          "font:", pg.evaluate("getComputedStyle(document.querySelector('.sheet .abs')).fontSize"))
    b.close()

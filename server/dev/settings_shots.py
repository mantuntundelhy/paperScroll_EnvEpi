"""Settings page checks against a running sandbox: key states, OpenAlex usage, recommender reset button, about
section, category picker bulk buttons and sticky headers. promo venv python server/dev/settings_shots.py BASE OUTDIR"""
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

base, out = sys.argv[1].rstrip("/"), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
errors = []
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge")
    pg = b.new_page(viewport={"width": 1400, "height": 1000})
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(base + "/"); pg.wait_for_selector(".card:not(.skeleton) h2", timeout=90000)
    pg.click('.tabbar button[data-view="settings"]'); time.sleep(3)
    print("openalex key state:", pg.inner_text("#k-openalex"))
    print("deepl key state:", pg.inner_text("#k-deepl"))
    print("s2 key state:", pg.inner_text("#k-s2"))
    print("openalex usage:", pg.inner_text("#s-oa-usage"))
    print("version:", pg.inner_text("#s-version"), "| update box:", pg.inner_text("#s-update"))
    print("topic suggestions:", pg.locator("#s-topic-sugg button").count())
    pg.locator("#s-oa-usage").scroll_into_view_if_needed(); time.sleep(0.5)
    pg.screenshot(path=str(out / "settings_keys.png"))
    pg.locator("#about-section").scroll_into_view_if_needed(); time.sleep(0.5)
    pg.screenshot(path=str(out / "settings_about.png"))
    pg.click("#s-cat-pick"); time.sleep(0.8)
    n0 = pg.inner_text("#cp-n")
    pg.click('button[data-none="0"]'); time.sleep(0.3); n1 = pg.inner_text("#cp-n")
    pg.click('button[data-all="0"]'); time.sleep(0.3); n2 = pg.inner_text("#cp-n")
    print("picker:", n0, "-> clear CS:", n1, "-> all CS:", n2)
    pg.mouse.move(1000, 600); pg.mouse.wheel(0, 900); time.sleep(0.8)
    pg.screenshot(path=str(out / "picker_scrolled.png"))
    pg.click("#cp-clear"); time.sleep(0.3); print("after 全部清空:", pg.inner_text("#cp-n"))
    b.close()
print("page errors:", errors or "none")

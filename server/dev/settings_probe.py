"""Open Settings and print console errors / page errors and the status box (to debug loadSettings).
    promo venv python server/dev/settings_probe.py BASE"""
import sys
import time

from playwright.sync_api import sync_playwright

base = sys.argv[1].rstrip("/")
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge")
    pg = b.new_page(viewport={"width": 1400, "height": 1000})
    msgs = []
    pg.on("console", lambda m: msgs.append(f"console.{m.type}: {m.text}"))
    pg.on("pageerror", lambda e: msgs.append(f"pageerror: {e}"))
    pg.goto(base + "/"); pg.wait_for_selector(".card:not(.skeleton) h2", timeout=90000)
    pg.click('.tabbar button[data-view="settings"]'); time.sleep(3)
    print("status box:", pg.inner_text("#s-status")[:200])
    for sel in ("#k-openalex", "#k-deepl", "#s-oa-usage", "#s-version", "#s-update"):
        print(sel, "=>", pg.inner_text(sel)[:120])
    print("topic suggestions:", pg.locator("#s-topic-sugg button").count())
    print("\n".join(m for m in msgs if "Password field" not in m) or "no console errors")
    print(pg.evaluate("""async () => { try { const r = await fetch('/api/status'); return r.status + ' ' + (await r.text()).slice(0, 300); } catch (e) { return String(e); } }"""))
    b.close()

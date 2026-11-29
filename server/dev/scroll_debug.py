"""Scroll through the feed with the keyboard and report, per card, whether a wide spread left space unused
(figure column empty under a panorama figure, rest of the abstract hidden, problem/method/result clamped while
the text column has room). promo venv python server/dev/scroll_debug.py BASE WIDTH HEIGHT N OUTDIR"""
import json
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

base, w, h, n, out = sys.argv[1].rstrip("/"), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), Path(sys.argv[5])
out.mkdir(parents=True, exist_ok=True)
JS = """() => {
  const feed = document.querySelector('#feed'); const i = Math.round(feed.scrollTop / feed.clientHeight);
  const el = document.querySelectorAll('#feed .card')[i]; const q = (s) => el.querySelector(s);
  const ct = q('.col-text'), meta = q('.meta'), rest = q('.rest'), sp = q('.spread');
  const lastText = [...el.querySelectorAll('.col-text .g-row, .col-text .tldr')].pop();
  const gap = ct && meta && lastText ? Math.round(meta.getBoundingClientRect().top - lastText.getBoundingClientRect().bottom) : null;
  const clamped = [...el.querySelectorAll('.g-row')].some((d) => d.scrollHeight > d.clientHeight + 1);
  const restShown = !!(rest && rest.style.display !== 'none');
  const restRoom = rest && sp ? Math.round(sp.getBoundingClientRect().bottom - rest.getBoundingClientRect().bottom) : null;
  return { i, id: el.dataset.id, spread: sp && sp.className, hasRest: !!rest, restShown, restRoom, clamped, gapAboveMeta: gap };
}"""
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge")
    pg = b.new_page(viewport={"width": w, "height": h})
    pg.goto(base + "/")
    pg.wait_for_selector(".card:not(.skeleton) h2", timeout=90000)
    time.sleep(3)
    for k in range(n):
        info = pg.evaluate(JS)
        bad = info["spread"] and (("pano" in info["spread"] and info["hasRest"] and not info["restShown"])
                                  or (info["clamped"] and (info["gapAboveMeta"] or 0) > 60))
        print(("BAD " if bad else "ok  ") + json.dumps(info))
        pg.screenshot(path=str(out / (f"bad_{k}.png" if bad else f"card_{k}.png")))
        pg.keyboard.press("ArrowDown"); time.sleep(2.5)
    b.close()

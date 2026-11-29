"""Why is the rest of the abstract hidden on this card? Shows where it sits with a 2-line clamp.
    promo venv python server/dev/rest_probe.py BASE ID WIDTH HEIGHT"""
import json
import sys
import time

from playwright.sync_api import sync_playwright

base, pid, w, h = sys.argv[1].rstrip("/"), sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge")
    pg = b.new_page(viewport={"width": w, "height": h})
    pg.goto(f"{base}/?p={pid}")
    pg.wait_for_selector(".card:not(.skeleton) h2", timeout=90000)
    time.sleep(4)
    print(json.dumps(pg.evaluate("""() => {
      const el = document.querySelector('.card:not(.skeleton)'); const rest = el.querySelector('.rest');
      const sp = el.querySelector('.spread');
      rest.style.display = '-webkit-box'; rest.style.webkitLineClamp = '2';
      const r = rest.getBoundingClientRect(), s = sp.getBoundingClientRect();
      const cs = getComputedStyle(rest);
      return { parent: rest.parentNode.className, gridRow: cs.gridRowStart + '/' + cs.gridRowEnd, gridCol: cs.gridColumnStart,
               restTop: Math.round(r.top), restBottom: Math.round(r.bottom), restH: Math.round(r.height),
               spreadBottom: Math.round(s.bottom), rows: getComputedStyle(sp).gridTemplateRows,
               kids: [...sp.children].map((k) => k.className) };
    }"""), indent=1))
    b.close()

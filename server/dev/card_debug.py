"""Open one paper as the first card (/?p=ID) at a given window size, screenshot it and print the fitting state.
    promo venv python server/dev/card_debug.py BASE ID WIDTH HEIGHT OUT.png"""
import json
import sys
import time

from playwright.sync_api import sync_playwright

base, pid, w, h, out = sys.argv[1].rstrip("/"), sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge")
    pg = b.new_page(viewport={"width": w, "height": h})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"{base}/?p={pid}")
    pg.wait_for_selector(".card:not(.skeleton) h2", timeout=90000)
    time.sleep(4)
    pg.screenshot(path=out)
    info = pg.evaluate("""() => {
      const el = document.querySelector('.card:not(.skeleton)'); const q = (s) => el.querySelector(s);
      const r = (x) => x ? (({top, bottom, left, right}) => ({top: Math.round(top), bottom: Math.round(bottom), left: Math.round(left), right: Math.round(right)}))(x.getBoundingClientRect()) : null;
      const rest = q('.rest'), img = q('.plate img');
      return { id: el.dataset.id, spread: q('.spread') && q('.spread').className, img: img && [img.naturalWidth, img.naturalHeight],
        plateH: q('.plate') && q('.plate').style.height, rest: rest && { display: rest.style.display, clamp: rest.style.webkitLineClamp, len: rest.textContent.length, rect: r(rest) },
        clamps: [...el.querySelectorAll('.g-row')].map((d) => d.style.webkitLineClamp), colText: r(q('.col-text')), meta: r(q('.meta')),
        spreadRect: r(q('.spread')) };
    }""")
    print(json.dumps(info, indent=1))
    print("errors:", errs or "none")
    b.close()

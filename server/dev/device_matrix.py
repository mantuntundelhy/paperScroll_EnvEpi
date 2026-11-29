"""Phones, tablets and desktop window sizes: screenshots plus layout checks (no sideways scrolling, the card's
text and actions inside the screen, navigation reachable). promo venv python server/dev/device_matrix.py BASE OUTDIR"""
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

base, out = sys.argv[1].rstrip("/"), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
IOS = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"
IPAD = "Mozilla/5.0 (iPad; CPU OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"
ANDROID = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Mobile Safari/537.36"
DEVICES = [
    ("iphone-se", 375, 667, 2, IOS, True),
    ("iphone-pro-max", 430, 932, 3, IOS, True),
    ("android-small", 360, 780, 3, ANDROID, True),
    ("android-large", 412, 915, 2.6, ANDROID, True),
    ("ipad-portrait", 820, 1180, 2, IPAD, True),
    ("ipad-landscape", 1180, 820, 2, IPAD, True),
    ("laptop-1280", 1280, 720, 1, None, False),
    ("desktop-1920", 1920, 1080, 1, None, False),
]
CHECK = """() => {
  const vw = innerWidth, vh = innerHeight, bad = [];
  if (document.documentElement.scrollWidth > vw + 1) bad.push('sideways scroll ' + document.documentElement.scrollWidth + '>' + vw);
  const feed = document.querySelector('#feed'); const i = Math.round(feed.scrollTop / feed.clientHeight);
  const el = document.querySelectorAll('#feed .card')[i];
  if (el) {
    const r = el.getBoundingClientRect();
    for (const b of el.querySelectorAll('.actions button')) {
      const q = b.getBoundingClientRect();
      if (q.right > vw + 1 || q.bottom > vh + 1 || q.left < -1 || q.width < 30) bad.push('action off screen ' + b.dataset.act);
    }
    const txt = el.querySelector('.col-text') || el.querySelector('.card-body');
    if (txt) { const t = txt.getBoundingClientRect(); if (t.right > vw + 1) bad.push('text wider than screen'); }
    const h2 = el.querySelector('h2'); if (h2 && h2.getBoundingClientRect().top < 0) bad.push('title above the screen');
  }
  for (const b of document.querySelectorAll('.tabbar button[data-view]')) {
    const q = b.getBoundingClientRect(); if (q.bottom > vh + 1 || q.right > vw + 1 || q.height < 20) bad.push('nav button off screen ' + b.dataset.view);
  }
  return bad;
}"""
problems = 0
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge")
    for name, w, h, dpr, ua, mobile in DEVICES:
        kw = dict(viewport={"width": w, "height": h}, device_scale_factor=dpr)
        if ua:
            kw.update(user_agent=ua, is_mobile=mobile, has_touch=True)
        ctx = b.new_context(**kw)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(base + "/"); pg.wait_for_selector(".card:not(.skeleton) h2", timeout=90000); time.sleep(3)
        bad = pg.evaluate(CHECK)
        pg.screenshot(path=str(out / f"{name}_1feed.png"))
        pg.evaluate("document.querySelector('#feed').scrollBy(0, document.querySelector('#feed').clientHeight)"); time.sleep(2.5)
        bad += [x + " (card 2)" for x in pg.evaluate(CHECK)]
        pg.screenshot(path=str(out / f"{name}_2feed.png"))
        pg.click(".card.in .actions [data-act=detail]"); time.sleep(1.2)
        pg.screenshot(path=str(out / f"{name}_3detail.png"))
        pg.click(".sheet-backdrop", position={"x": 5, "y": 5}); time.sleep(0.5)
        pg.click('.tabbar button[data-view="settings"]'); time.sleep(2.5)
        if pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1"):
            bad.append("settings: sideways scroll")
        pg.screenshot(path=str(out / f"{name}_4settings.png"))
        pg.click("#s-cat-pick"); time.sleep(0.8)
        pg.screenshot(path=str(out / f"{name}_5picker.png"))
        ctx.close()
        problems += len(bad) + len(errs)
        print(f"{'ok ' if not bad and not errs else 'BAD'} {name:16s} {bad + errs}")
    b.close()
print("ALL OK" if not problems else f"{problems} problems")

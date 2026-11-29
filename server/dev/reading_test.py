"""Every option under Settings → 阅读 must visibly change the feed. Clicks each one in the real settings page and
measures the current card, wide (desktop) and phone size. promo venv python server/dev/reading_test.py BASE OUTDIR"""
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

base, out = sys.argv[1].rstrip("/"), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if detail else ""))


MEASURE = """() => {
  const feed = document.querySelector('#feed'); const i = Math.round(feed.scrollTop / feed.clientHeight);
  const el = document.querySelectorAll('#feed .card')[i];
  const rows = [...el.querySelectorAll('.g-row')];
  const plate = el.querySelector('.plate');
  const rest = el.querySelector('.rest');
  return { bg: getComputedStyle(document.body).backgroundColor, rows: rows.length,
    complete: rows.every((d) => d.scrollHeight <= d.clientHeight + 1),
    rowFont: rows.length ? parseFloat(getComputedStyle(rows[0]).fontSize) : 0,
    fig: plate ? plate.getBoundingClientRect().height : 0, byline: !!el.querySelector('.byline'),
    bylineLen: (el.querySelector('.byline') || {}).textContent ? el.querySelector('.byline').textContent.length : 0,
    rest: !!(rest && rest.style.display !== 'none'), affs: (el.querySelector('.affs') || {}).textContent || '',
    id: el.dataset.id, spread: (el.querySelector('.spread') || {}).className, H2: (el.querySelector('.spread') || {}).clientHeight,
    nat: (() => { const i = el.querySelector('.plate img'); return i ? [i.naturalWidth, i.naturalHeight, i.complete] : null; })(),
    plateStyle: plate ? plate.style.height : null };
}"""


def setting(pg, sel):
    pg.click('.tabbar button[data-view="settings"]'); time.sleep(0.8)
    pg.click(sel); time.sleep(0.4)
    pg.click('.tabbar button[data-view="feed"]'); time.sleep(1.5)
    return pg.evaluate(MEASURE)


def font(pg, v):
    pg.click('.tabbar button[data-view="settings"]'); time.sleep(0.8)
    pg.evaluate(f"(() => {{ const r = document.querySelector('#s-font'); r.value = {v}; r.dispatchEvent(new Event('input')); }})()")
    time.sleep(0.4)
    pg.click('.tabbar button[data-view="feed"]'); time.sleep(1.5)
    return pg.evaluate(MEASURE)


with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge")
    for name, vp in (("wide", {"width": 1400, "height": 1000}), ("phone", {"width": 390, "height": 844})):
        for scheme in ("light", "dark"):
            ctx = b.new_context(viewport=vp, color_scheme=scheme)
            pg = ctx.new_page()
            pg.goto(base + "/"); pg.wait_for_selector(".card:not(.skeleton) h2", timeout=90000); time.sleep(3)
            if scheme == "light":
                paper = setting(pg, '#s-theme button[data-v="paper"]')
                night = setting(pg, '#s-theme button[data-v="night"]')
                auto = setting(pg, '#s-theme button[data-v="auto"]')
                check(f"{name}: 纸面 vs 夜读 change the page colour", paper["bg"] != night["bg"], f"{paper['bg']} / {night['bg']}")
                check(f"{name}: 跟随系统 (light system) = 纸面", auto["bg"] == paper["bg"], auto["bg"])
                std = setting(pg, '#s-density button[data-v="std"]')
                mn = setting(pg, '#s-density button[data-v="min"]')
                full = setting(pg, '#s-density button[data-v="full"]')
                check(f"{name}: 精简 shows only the method sentence", mn["rows"] == 1 and not mn["byline"] and not mn["rest"], str(mn["rows"]))
                check(f"{name}: 精简 gives the figure more room", mn["fig"] >= std["fig"] - 1, f"{mn['fig']:.0f} vs {std['fig']:.0f} | min {mn['id']} {mn['spread']} H2={mn['H2']} nat={mn['nat']} style={mn['plateStyle']} | std {std['id']} {std['spread']} nat={std['nat']} style={std['plateStyle']}")
                check(f"{name}: 标准 shows problem/method/result + authors", std["rows"] >= 2 and std["byline"], str(std["rows"]))
                # a phone screen cannot always hold very long abstracts; 详读 must at least be as complete as 标准
                check(f"{name}: 详读 at least as complete as 标准", full["complete"] or not std["complete"], f"{full['complete']} vs {std['complete']}")
                check(f"{name}: 详读 differs from 标准 (figure smaller or text more complete)",
                      full["fig"] < std["fig"] - 1 or (full["complete"] and not std["complete"]) or len(full["affs"]) > len(std["affs"])
                      or full["bylineLen"] > std["bylineLen"],
                      f"fig {full['fig']:.0f} vs {std['fig']:.0f}, complete {full['complete']} vs {std['complete']}")
                setting(pg, '#s-density button[data-v="std"]')
                small, big = font(pg, 14), font(pg, 21)
                check(f"{name}: 字号 14 → 21 makes the text bigger", big["rowFont"] > small["rowFont"] + 3, f"{small['rowFont']} → {big['rowFont']}")
                font(pg, 16)
                pg.screenshot(path=str(out / f"{name}_std.png"))
            else:
                dark = pg.evaluate(MEASURE)
                light_ref = "rgb(243, 238, 228)"
                check(f"{name}: 跟随系统 follows a dark system", dark["bg"] != light_ref, dark["bg"])
            ctx.close()
    b.close()
print("ALL PASS" if ok else "SOME FAILED")

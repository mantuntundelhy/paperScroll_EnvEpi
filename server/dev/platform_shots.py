"""Screenshots for the platform work, against the sandbox (port 8799): desktop settings (phone connection + QR),
iPad and iPhone feed, and the Android setup page. Usage: promo venv python server/dev/platform_shots.py OUTDIR"""
import sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
root = Path(__file__).resolve().parents[2]
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge")
    # desktop browser: settings → 手机连接
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    pg.goto("http://127.0.0.1:8799/"); pg.wait_for_selector(".card:not(.skeleton) h2", timeout=60000)
    pg.click('.tabbar button[data-view="settings"]'); pg.wait_for_selector("#connect-section:not(.hidden) .addr, #connect-section:not(.hidden) .hint", timeout=20000)
    time.sleep(1); pg.screenshot(path=str(out / "desktop_settings.png")); pg.close()
    # iPad portrait and iPhone, Safari-like user agents
    for name, vp, ua in (("ipad", {"width": 820, "height": 1180}, "Mozilla/5.0 (iPad; CPU OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"),
                         ("iphone", {"width": 390, "height": 844}, "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")):
        ctx = b.new_context(viewport=vp, user_agent=ua, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = ctx.new_page(); pg.goto("http://127.0.0.1:8799/"); pg.wait_for_selector(".card:not(.skeleton) h2", timeout=60000)
        time.sleep(2); pg.screenshot(path=str(out / f"{name}_feed.png")); ctx.close()
    # Android setup page (bundled in the APK)
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    pg = ctx.new_page(); pg.goto((root / "app" / "shell" / "index.html").as_uri()); time.sleep(0.5)
    pg.screenshot(path=str(out / "android_setup.png")); ctx.close()
    b.close()
print("ok")

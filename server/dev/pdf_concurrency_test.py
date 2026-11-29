"""Papers without a figure get their PDF's first page. Several at once used to crash the whole app inside PDFium
(not thread-safe). Requests 6 such pictures in parallel against a running server and checks it is still alive.
    python server/dev/pdf_concurrency_test.py BASE DATA_DIR"""
import concurrent.futures as cf
import sqlite3
import sys
import time
import urllib.request
from pathlib import Path

base, data = sys.argv[1].rstrip("/"), Path(sys.argv[2])
con = sqlite3.connect(f"file:{data / 'paperscroll.db'}?mode=ro", uri=True)
ids = [r[0] for r in con.execute("SELECT id FROM papers WHERE fig_state=2 ORDER BY published DESC LIMIT 6")]
print("papers without a figure:", ids)


def get(pid):
    t = time.time()
    try:
        with urllib.request.urlopen(f"{base}/api/img/{pid}", timeout=180) as r:
            return pid, r.status, len(r.read()), round(time.time() - t, 1)
    except urllib.error.HTTPError as e:
        return pid, e.code, 0, round(time.time() - t, 1)
    except Exception as e:
        return pid, repr(e)[:60], 0, round(time.time() - t, 1)


with cf.ThreadPoolExecutor(6) as ex:
    for row in ex.map(get, ids):
        print("  ", row)
try:
    with urllib.request.urlopen(f"{base}/api/ping", timeout=5) as r:
        print("server still alive:", r.read().decode())
        print("PASS")
except Exception as e:
    print("FAIL server died:", e)

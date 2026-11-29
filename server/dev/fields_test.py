"""Checks for field / category handling, in a throw-away data folder:
  * papers from categories no longer followed are not recommended (liked ones are kept)
  * a fresh install waits for the first-run setup before the first sync; saving the topic starts it
  * categories added while a sync runs are fetched by a follow-up run
    server/.venv python server/dev/fields_test.py"""
import json
import os
import sys
import tempfile
from pathlib import Path

tmp = tempfile.mkdtemp(prefix="ps-fields-")
os.environ["PAPERSCROLL_DATA"] = tmp
os.environ["PAPERSCROLL_AUTH"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from paperscroll import config, db, embed, jobs, rank  # noqa: E402

ok = True


def check(name, cond):
    global ok
    ok &= bool(cond)
    print(("PASS " if cond else "FAIL ") + name)


db.init() if hasattr(db, "init") else None
con = db.connect()
with db.writer() as w:
    for pid, cats in (("p-ai", "cs.AI cs.LG"), ("p-ro", "cs.RO"), ("p-ph", "quant-ph"), ("p-liked", "math.PR"),
                      ("p-cs-other", "cs.DB")):
        w.execute("INSERT INTO papers(id, version, title, abstract, authors, categories, primary_cat, published, updated) "
                  "VALUES(?,1,?,?,?,?,?,?,?)", (pid, pid, "abstract", "[]", cats, cats.split()[0],
                                                "2026-11-20T00:00:00Z", "2026-11-20T00:00:00Z"))
    w.execute("INSERT INTO interactions(id, liked) VALUES('p-liked', 1)")

cfg = config.load(); cfg["categories"] = ["cs.AI", "quant-ph"]; config.save(cfg)
out = rank._outside_categories(con)
check("unfollowed categories excluded", out == {"p-ro", "p-cs-other"})
cfg["categories"] = ["cs"]; config.save(cfg)
check("archive-level code 'cs' matches cs.*", rank._outside_categories(con) == {"p-ph"})
con.close()

# fresh install: no synced categories, no topic -> start() must not sync
calls = []
jobs.trigger = lambda *a, **k: calls.append("trigger") or True
embed.INDEX.reload = lambda: None
embed.model = lambda: None
jobs._scheduler = lambda: None
db.kv_set("synced_cats", None) if hasattr(db, "kv_set") else None
jobs.start()
check("fresh install waits for first-run setup", calls == [])

# saving the topic (first-run page) starts the sync
from fastapi.testclient import TestClient  # noqa: E402
from paperscroll import main  # noqa: E402
main.jobs.trigger = jobs.trigger
c = TestClient(main.app)
r = c.put("/api/profile", json={"topic": "quantum error correction", "keywords": "", "prefs": {}})
print("  profile response:", r.status_code, r.text[:200])
check("profile saved", r.status_code == 200)
check("saving the first topic starts the sync", calls == ["trigger"])

# after a sync, topic set -> start() syncs again only when stale / categories changed (unchanged behaviour)
db.kv_set("synced_cats", json.dumps(["cs"]))
calls.clear()
jobs.start()
check("existing install still catches up on start", calls == ["trigger"])
check("_unsynced reports newly added categories", (cfg.update(categories=["cs", "quant-ph"]) or config.save(cfg)) is None
      and jobs._unsynced() == {"quant-ph"})
print("ALL PASS" if ok else "SOME FAILED")

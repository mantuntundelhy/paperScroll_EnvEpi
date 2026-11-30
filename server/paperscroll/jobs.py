"""Background pipeline: OpenAlex ingest -> local embeddings -> Europe PMC abstracts -> prune -> citation refresh.
Runs once at startup if needed, then at the configured local times (default 12:35 and 23:30)."""
from __future__ import annotations

import json
import logging
import threading
import time
from datetime import datetime, timedelta, timezone

from . import config, db, embed, envepi, europepmc, openalex

log = logging.getLogger("paperscroll.jobs")

STATUS: dict = {"state": "idle", "step": "", "ingest": "", "embed": "", "s2": "", "openalex": "", "epmc": "", "last_sync": None,
                "last_error": None}
_stop = threading.Event()
_run_lock = threading.Lock()


def _utc(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _needs_backfill() -> bool:
    return db.kv_get("envepi_synced") != envepi.sources_hash()


def _unsynced() -> set[str]:
    return {"envepi"} if _needs_backfill() else set()


def run_pipeline(full: bool = False) -> None:
    if not _run_lock.acquire(blocking=False):
        return
    again = False
    try:
        cfg = config.load()
        window = int(cfg["window_days"])
        now = datetime.now(timezone.utc)
        STATUS.update(state="running", last_error=None)

        STATUS["step"] = "OpenAlex 论文"
        prog = lambda s: STATUS.__setitem__("ingest", s)
        h = envepi.sources_hash()
        if full or _needs_backfill():   # first run, or authors / topics / journals changed: fetch the whole window
            envepi.ingest(now - timedelta(days=window), progress=prog)
            db.kv_set("envepi_synced", h)
            db.kv_set("synced_cats", json.dumps(["envepi"]))
        else:                           # journals post-date papers and OpenAlex indexes them late: look back 60 days
            envepi.ingest(now - timedelta(days=60), progress=prog)

        STATUS["step"] = "embedding"
        embed.embed_pending(_stop, STATUS)
        embed.INDEX.reload()            # the feed can start while the abstracts are being upgraded

        STATUS["step"] = "Europe PMC"
        if europepmc.enrich_pending(_stop, STATUS):
            STATUS["step"] = "embedding"
            embed.embed_pending(_stop, STATUS)

        STATUS["step"] = "pruning"
        envepi.cleanup()
        cutoff = (now - timedelta(days=window + 2)).date().isoformat()
        with db.writer() as w:
            w.execute("DELETE FROM papers WHERE published < ? AND id NOT IN "
                      "(SELECT id FROM interactions WHERE liked=1 OR saved=1 OR comment IS NOT NULL)", (cutoff,))
        embed.INDEX.reload()

        STATUS["last_sync"] = datetime.now().isoformat(timespec="minutes")
        db.kv_set("last_sync", STATUS["last_sync"])

        STATUS["step"] = "OpenAlex 引用数"
        openalex.enrich_pending(_stop, STATUS)
        embed.INDEX.reload()   # citation features changed
        STATUS.update(state="idle", step="")
        again = _needs_backfill()   # authors / topics / journals were edited while this run was going
    except Exception as ex:
        log.exception("pipeline failed")
        STATUS.update(state="error", last_error=str(ex))
    finally:
        _run_lock.release()
    if again and not _stop.is_set():
        trigger()


def trigger(full: bool = False) -> bool:
    if _run_lock.locked():
        return False
    threading.Thread(target=run_pipeline, args=(full,), daemon=True).start()
    return True


def _scheduler() -> None:
    fired: set[str] = set()
    while not _stop.is_set():
        cfg = config.load()
        now = datetime.now()
        key = now.strftime("%Y-%m-%d %H:%M")
        if now.strftime("%H:%M") in cfg.get("sync_times", []) and key not in fired:
            fired.add(key)
            trigger()
        _stop.wait(20)


def start() -> None:
    STATUS["last_sync"] = db.kv_get("last_sync")
    # loading a large library takes several seconds (about 15 s for 67k papers): do it in the background so the
    # server answers at once; /api/feed waits for it (INDEX.ready)
    threading.Thread(target=embed.INDEX.reload, name="index-load", daemon=True).start()
    threading.Thread(target=embed.model, daemon=True).start()   # warm the model so the first topic is fast
    threading.Thread(target=_scheduler, daemon=True).start()
    # catch up on start: never synced, categories changed, or last sync > 12 h ago
    last = STATUS["last_sync"]
    stale = (not last) or (datetime.now() - datetime.fromisoformat(last) > timedelta(hours=12))
    synced = db.kv_get("envepi_synced")
    profile = json.loads(db.kv_get("profile") or "{}")
    if not synced and not (profile.get("topic") or "").strip():
        # fresh install: the first-run page asks for the field (categories) first; saving it starts the sync
        log.info("waiting for the first-run setup before the first sync")
        return
    if stale or _needs_backfill():
        trigger()


def stop() -> None:
    _stop.set()

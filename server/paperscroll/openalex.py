"""OpenAlex budget bookkeeping and the weekly citation-count refresh for the journal papers (see envepi.py).

OpenAlex bills every request against a daily budget: without a key all users behind the same public IP
share a small free budget, with a free personal key there is far more. We therefore look papers up in
batches of 50 DOIs, cap our own daily request count, stop as soon as the server says the budget is
low, and pick up where we left off on the next run."""
from __future__ import annotations

import json
import logging
import re
import time
from datetime import date, datetime, timedelta, timezone

import httpx

from . import config, db

log = logging.getLogger("paperscroll.openalex")

URL = "https://api.openalex.org/works"
BATCH = 50
DAILY_CAP_NOKEY = 400      # requests/day we allow ourselves on the shared free budget (≈ 20k papers)
DAILY_CAP_KEY = 8000       # requests/day with a personal key
SERIES = ("lecture notes", "communications in computer and information science", "advances in intelligent systems",
          "smart innovation", "springer proceedings", "ceur workshop")
ARXIV_ID = re.compile(r"(?:arxiv\.org/(?:abs|pdf)/|10\.48550/arxiv\.)(\d{4}\.\d{4,5})", re.I)
REPO_NAMES = {"arxiv", "arxiv (cornell university)", "corr", "ssrn", "zenodo", "biorxiv", "medrxiv", "research square"}


def _venue(item: dict) -> str:
    """First non-repository location that is a conference or journal."""
    locs = [item.get("primary_location") or {}] + (item.get("locations") or [])
    for loc in locs:
        src = loc.get("source") or {}
        name = (src.get("display_name") or "").strip()
        if not name or name.lower() in REPO_NAMES or src.get("type") == "repository" or name.lower().startswith(SERIES):
            continue
        if src.get("type") in ("conference", "journal", "book series", None):
            return name
    return ""


def _budget() -> tuple[str, int]:
    today = date.today().isoformat()
    if db.kv_get("oa_day") != today:
        db.kv_set("oa_day", today)
        db.kv_set("oa_count", "0")
    return today, int(db.kv_get("oa_count") or 0)


def _remember_limits(r) -> None:
    """What OpenAlex itself reports about the budget (shown in Settings)."""
    lim, rem = r.headers.get("X-RateLimit-Limit"), r.headers.get("X-RateLimit-Remaining")
    if lim or rem:
        db.kv_set("oa_limits", json.dumps({"limit": lim, "remaining": rem,
                                           "at": datetime.now().isoformat(timespec="minutes")}))


def usage() -> dict:
    """Today's own request count, our cap, and OpenAlex's last reported budget."""
    cfg = config.load()
    key = (cfg.get("openalex_api_key") or "").strip()
    _, used = _budget()
    try:
        lim = json.loads(db.kv_get("oa_limits") or "null")
    except ValueError:
        lim = None
    return {"used": used, "cap": DAILY_CAP_KEY if key else DAILY_CAP_NOKEY, "papers_per_request": BATCH,
            "has_key": bool(key), "server": lim}


def check_key(key: str | None = None) -> dict:
    """One minimal request: is the key accepted, and what budget does OpenAlex report?"""
    key = (key if key is not None else config.load().get("openalex_api_key") or "").strip()
    params = {"per-page": 1, "select": "id"}
    if key:
        params["api_key"] = key
    try:
        r = httpx.get(URL, params=params, timeout=20, follow_redirects=True)
    except Exception as ex:
        return {"ok": False, "error": f"连不上 OpenAlex：{ex!r}"}
    _remember_limits(r)
    if r.status_code in (401, 403):
        return {"ok": False, "error": "OpenAlex 不接受这个 key（401/403）"}
    if r.status_code == 429:
        return {"ok": False, "error": "今日额度已用完（429）", **usage()}
    if r.status_code != 200:
        return {"ok": False, "error": f"HTTP {r.status_code}"}
    return {"ok": True, **usage()}


def enrich_pending(stop_event, status) -> int:
    """Refresh citation counts of papers not looked at for a week (50 OpenAlex works per request)."""
    cfg = config.load()
    key = (cfg.get("openalex_api_key") or "").strip()
    cap = DAILY_CAP_KEY if key else DAILY_CAP_NOKEY
    stale = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat(timespec="seconds")
    con = db.connect()
    ids = [r["id"] for r in con.execute(
        "SELECT p.id FROM papers p LEFT JOIN interactions i ON i.id = p.id "
        "WHERE p.id LIKE 'W%' AND (p.oa_at IS NULL OR p.oa_at < ?) "
        "ORDER BY (COALESCE(i.liked, 0) + COALESCE(i.saved, 0)) DESC, p.oa_at", (stale,))]
    con.close()
    _, used = _budget()
    done = 0
    with httpx.Client(follow_redirects=True, timeout=40) as client:
        for i in range(0, len(ids), BATCH):
            if stop_event.is_set():
                break
            if used >= cap:
                status["openalex"] = f"今日额度已用完，{done} 篇已更新；明天继续（剩 {len(ids) - i} 篇）"
                return done
            chunk = ids[i:i + BATCH]
            params = {"filter": "openalex:" + "|".join(chunk), "select": "id,cited_by_count", "per-page": BATCH}
            if key:
                params["api_key"] = key
            try:
                r = client.get(URL, params=params)
            except Exception as ex:
                log.info("OpenAlex error %r", ex)
                status["openalex"] = f"网络错误，{done} 篇已更新；下次同步继续"
                return done
            used += 1
            db.kv_set("oa_count", str(used))
            _remember_limits(r)
            if r.status_code == 429:
                status["openalex"] = f"OpenAlex 今日额度已用完，{done} 篇已更新；明天继续"
                return done
            if r.status_code != 200:
                log.warning("OpenAlex HTTP %s: %s", r.status_code, r.text[:200])
                status["openalex"] = f"HTTP {r.status_code}，{done} 篇已更新"
                return done
            found = {(it.get("id") or "").rsplit("/", 1)[-1]: it.get("cited_by_count") for it in r.json().get("results", [])}
            now = datetime.now(timezone.utc).isoformat(timespec="seconds")
            with db.writer() as w:
                w.executemany("UPDATE papers SET oa_at=?, citations=MAX(COALESCE(?, 0), COALESCE(citations, 0)) WHERE id=?",
                              [(now, found.get(p), p) for p in chunk])
            done += len(chunk)
            status["openalex"] = f"引用数 {done}/{len(ids)}"
            time.sleep(0.15 if key else 1.0)
    status["openalex"] = f"引用数已更新 {done} 篇" if done else "引用数都是最新的"
    return done

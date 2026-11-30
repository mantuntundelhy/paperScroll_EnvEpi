"""Environmental-epidemiology paper source (replaces arXiv).

Papers come from OpenAlex in two streams:
  * followed authors  – every journal article / review by the OpenAlex author ids in the sources file;
  * the field         – articles whose primary OpenAlex topic is an environmental-health topic AND that appear in
                        one of the curated high-quality journals.
Europe PMC then supplies the structured abstract and the PMC id (see europepmc.py); figures come from PMC.

The sources live in `envepi_sources.json` next to this file; an edited copy in data/sources.json takes precedence
(the Settings page writes that copy when you add or remove an author)."""
from __future__ import annotations

import hashlib
import json
import logging
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

from . import config, db

log = logging.getLogger("paperscroll.envepi")

URL = "https://api.openalex.org/works"
DEFAULT_SOURCES = Path(__file__).with_name("envepi_sources.json")
PAGE = 200
SELECT = ("id,doi,ids,title,publication_date,type,primary_location,best_oa_location,authorships,primary_topic,"
          "abstract_inverted_index,cited_by_count,updated_date")
CATEGORY = "envepi"
# population-study wording: in toxicology-heavy topics a field paper must use some of it (title or abstract)
EPI_RE = re.compile(r"\b(?:cohort|participants?|population|residents|inhabitants|children|adolescents|pregnan\w*|women|men|"
                    r"adults|older adults|elderly|patients|mortality|morbidity|incidence|prevalence|hospitali[sz]\w*|"
                    r"emergency|associations?|associated|odds|hazard ratio|risk of|NHANES|biobank|birth|epidemiolog\w*|"
                    r"case[- ]control|cross[- ]sectional|time[- ]series|case[- ]crossover|meta[- ]analys\w*)\b", re.I)


# ------------------------------------------------------------------ sources file

def _user_path() -> Path:
    return config.DATA / "sources.json"


def sources() -> dict:
    for p in (_user_path(), DEFAULT_SOURCES):
        if p.exists():
            try:
                return json.loads(p.read_text(encoding="utf-8"))
            except ValueError:
                log.warning("cannot read %s", p)
    return {"authors": [], "topics": [], "journals": []}


def save_sources(s: dict) -> None:
    config.DATA.mkdir(parents=True, exist_ok=True)
    tmp = _user_path().with_suffix(".tmp")
    tmp.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(_user_path())


def top_journals() -> set[str]:
    """Journals marked top=true in the sources file: tagged 顶刊 on the card and weighted by the quality knob."""
    return {j["name"] for j in sources().get("journals", []) if j.get("top")}


def sources_hash(s: dict | None = None) -> str:
    """Changes when the set of authors / topics / journals changes (then the whole window is fetched again)."""
    s = s or sources()
    key = json.dumps([sorted(i for a in s.get("authors", []) for i in a.get("openalex", [])),
                      sorted(t["id"] for t in s.get("topics", [])),
                      sorted(j["id"] for j in s.get("journals", [])),
                      sorted(s.get("epi_only_topics", []))])
    return hashlib.sha1(key.encode()).hexdigest()[:12]


# ------------------------------------------------------------------ OpenAlex helpers

def _key() -> str:
    return (config.load().get("openalex_api_key") or "").strip()


def _short(u: str | None) -> str:
    return (u or "").rsplit("/", 1)[-1]


def abstract_from_index(inv: dict | None) -> str:
    if not inv:
        return ""
    pos = []
    for word, idx in inv.items():
        for i in idx:
            pos.append((i, word))
    pos.sort()
    return " ".join(w for _, w in pos)


def _get(client: httpx.Client, params: dict) -> dict:
    key = _key()
    if key:
        params = {**params, "api_key": key}
    last = None
    for attempt in range(6):
        try:
            r = client.get(URL, params=params, timeout=90)
            if r.status_code == 200:
                _count_request(r)
                return r.json()
            if r.status_code == 429:
                raise RuntimeError("OpenAlex 今日额度已用完（429）；在设置里填 OpenAlex API key，或明天再同步")
            last = f"HTTP {r.status_code}: {r.text[:200]}"
            if 400 <= r.status_code < 500:
                break
        except httpx.HTTPError as ex:
            last = repr(ex)
        time.sleep(min(60, 3 * 2 ** attempt))
    raise RuntimeError(f"OpenAlex failed: {last}")


def _count_request(r) -> None:
    from . import openalex
    try:
        _, used = openalex._budget()
        db.kv_set("oa_count", str(used + 1))
        openalex._remember_limits(r)
    except Exception:
        pass


def _iter_works(client: httpx.Client, flt: str, progress=None, label=""):
    cursor, n, total = "*", 0, None
    while cursor:
        d = _get(client, {"filter": flt, "per-page": PAGE, "cursor": cursor, "select": SELECT})
        total = d.get("meta", {}).get("count", total)
        res = d.get("results") or []
        for w in res:
            yield w
        n += len(res)
        if progress:
            progress(f"{label} {n}/{total}")
        cursor = d.get("meta", {}).get("next_cursor") if res else None
        time.sleep(0.15)


def work_row(w: dict, followed: dict[str, str], now_iso: str) -> dict | None:
    title = (w.get("title") or "").strip()
    if not title:
        return None
    loc = w.get("primary_location") or {}
    src = loc.get("source") or {}
    best = w.get("best_oa_location") or {}
    ids = w.get("ids") or {}
    authors, follow_names = [], []
    for a in w.get("authorships") or []:
        au = a.get("author") or {}
        name = au.get("display_name") or a.get("raw_author_name") or ""
        aff = [i.get("display_name") for i in (a.get("institutions") or []) if i.get("display_name")]
        if not aff and a.get("raw_affiliation_strings"):
            aff = a["raw_affiliation_strings"][:1]
        f = followed.get(_short(au.get("id")))
        authors.append({"name": name, "aff": aff, **({"f": f} if f else {})})   # f: the followed author's name
        if f and f not in follow_names:
            follow_names.append(f)
    doi = (w.get("doi") or "").replace("https://doi.org/", "")
    pdf = best.get("pdf_url") or ""
    landing = loc.get("landing_page_url") or (f"https://doi.org/{doi}" if doi else "")
    return {
        "id": _short(w["id"]),
        "version": 1,
        "title": title,
        "abstract": abstract_from_index(w.get("abstract_inverted_index")),
        "authors": json.dumps(authors, ensure_ascii=False),
        "categories": CATEGORY + (" follow" if follow_names else ""),
        "primary_cat": ((w.get("primary_topic") or {}).get("display_name") or ""),
        "published": w.get("publication_date") or "",
        "updated": w.get("updated_date") or "",
        "comment": "",
        "journal_ref": src.get("display_name") or "",
        "doi": doi,
        "venue": src.get("display_name") or "",
        "citations": w.get("cited_by_count") or 0,
        "pmid": _short(ids.get("pmid")),
        "pmcid": _short(ids.get("pmcid")),
        "oa_pdf": pdf,
        "landing": landing,
        "followed": ", ".join(follow_names),
        "wtype": w.get("type") or "",
        "oa_at": now_iso,
        "added": now_iso,
    }


UPSERT = """
INSERT INTO papers(id, version, title, abstract, authors, categories, primary_cat, published, updated, comment,
                   journal_ref, doi, venue, citations, pmid, pmcid, oa_pdf, landing, followed, wtype, oa_at, added)
VALUES(:id, :version, :title, :abstract, :authors, :categories, :primary_cat, :published, :updated, :comment,
       :journal_ref, :doi, :venue, :citations, :pmid, :pmcid, :oa_pdf, :landing, :followed, :wtype, :oa_at, :added)
ON CONFLICT(id) DO UPDATE SET
  title=excluded.title,
  abstract=CASE WHEN papers.abs_src='epmc' THEN papers.abstract ELSE excluded.abstract END,
  authors=excluded.authors, categories=excluded.categories, primary_cat=excluded.primary_cat,
  published=excluded.published, updated=excluded.updated, journal_ref=excluded.journal_ref, doi=excluded.doi,
  venue=excluded.venue, citations=MAX(COALESCE(excluded.citations, 0), COALESCE(papers.citations, 0)),
  pmid=COALESCE(NULLIF(excluded.pmid, ''), papers.pmid), pmcid=COALESCE(NULLIF(excluded.pmcid, ''), papers.pmcid),
  oa_pdf=excluded.oa_pdf, landing=excluded.landing, followed=excluded.followed, wtype=excluded.wtype,
  oa_at=excluded.oa_at,
  emb=CASE WHEN papers.title IS excluded.title AND (papers.abs_src='epmc' OR papers.abstract IS excluded.abstract)
           THEN papers.emb ELSE NULL END
"""


def ingest(since: datetime, progress=None) -> int:
    """Fetch both streams published on/after `since`; returns the number of works written."""
    s = sources()
    followed = {i: a["name"] for a in s.get("authors", []) for i in a.get("openalex", [])}
    base = f"from_publication_date:{since:%Y-%m-%d},type:article|review,primary_location.source.type:journal"
    streams = []
    ids = list(followed)
    for k in range(0, len(ids), 50):            # OpenAlex accepts at most 100 values per filter
        streams.append(("关注作者", f"authorships.author.id:{'|'.join(ids[k:k + 50])},{base}"))
    topics = [t["id"] for t in s.get("topics", [])]
    journals = [j["id"] for j in s.get("journals", [])]
    if topics and journals:
        for k in range(0, len(journals), 90):   # OpenAlex accepts at most 100 values per filter
            streams.append(("领域论文", f"primary_topic.id:{'|'.join(topics)},"
                                        f"primary_location.source.id:{'|'.join(journals[k:k + 90])},{base}"))
    epi_only = set(s.get("epi_only_topics", []))
    now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")
    n, seen = 0, set()
    with httpx.Client(headers={"User-Agent": "paperscroll/0.1 (personal paper reader)"}, follow_redirects=True) as client:
        for label, flt in streams:
            batch = []
            for w in _iter_works(client, flt, progress, label):
                row = work_row(w, followed, now_iso)
                if not row or row["id"] in seen:
                    continue
                if not row["followed"] and _short((w.get("primary_topic") or {}).get("id")) in epi_only \
                        and not EPI_RE.search(row["title"] + " " + row["abstract"]):
                    continue   # laboratory toxicology, not a population study
                seen.add(row["id"])
                batch.append(row)
                if len(batch) >= 400:
                    with db.writer() as con:
                        con.executemany(UPSERT, batch)
                    n += len(batch)
                    batch = []
            if batch:
                with db.writer() as con:
                    con.executemany(UPSERT, batch)
                n += len(batch)
            log.info("%s: %d works so far", label, n)
    return n


def cleanup() -> int:
    """Remove field papers that the current sources no longer admit (journal dropped, followed author removed,
    toxicology filter). Liked, saved and annotated papers stay."""
    s = sources()
    journals = {j["name"] for j in s.get("journals", [])}
    topics = {t["name"] for t in s.get("topics", [])}
    followed = {a["name"] for a in s.get("authors", [])}
    epi_names = {t["name"] for t in s.get("topics", []) if t["id"] in set(s.get("epi_only_topics", []))}
    con = db.connect()
    keep = {r["id"] for r in con.execute(
        "SELECT id FROM interactions WHERE liked=1 OR saved=1 OR (comment IS NOT NULL AND comment!='')")}
    drop = []
    for r in con.execute("SELECT id, title, abstract, venue, primary_cat, followed FROM papers"):
        if r["id"] in keep:
            continue
        fol = [x.strip() for x in (r["followed"] or "").split(",") if x.strip() in followed]
        if fol:
            continue
        if r["venue"] not in journals or r["primary_cat"] not in topics or \
                (r["primary_cat"] in epi_names and not EPI_RE.search(f"{r['title']} {r['abstract'] or ''}")):
            drop.append((r["id"],))
    con.close()
    if drop:
        with db.writer() as w:
            w.executemany("DELETE FROM papers WHERE id=?", drop)
    log.info("cleanup: %d papers no longer match the sources", len(drop))
    return len(drop)


def search_authors(name: str) -> list[dict]:
    """Candidates for 'follow this author': OpenAlex author profiles matching the name, biggest first."""
    params = {"search": name, "per-page": 10,
              "select": "id,display_name,works_count,cited_by_count,last_known_institutions,topics"}
    key = _key()
    if key:
        params["api_key"] = key
    r = httpx.get("https://api.openalex.org/authors", params=params, timeout=30, follow_redirects=True)
    r.raise_for_status()
    out = []
    for a in r.json().get("results", []):
        out.append({"id": _short(a["id"]), "name": a.get("display_name"), "works": a.get("works_count"),
                    "cited": a.get("cited_by_count"),
                    "inst": [i.get("display_name") for i in (a.get("last_known_institutions") or [])][:2],
                    "topics": [t.get("display_name") for t in (a.get("topics") or [])][:3]})
    out.sort(key=lambda a: -(a["works"] or 0))
    return out

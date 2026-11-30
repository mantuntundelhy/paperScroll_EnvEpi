"""Missing abstracts from PubMed / Europe PMC.

OpenAlex has no abstract for many Elsevier papers (none yet for some very recent ones, and only a one-sentence
teaser for e.g. JAMA Network Open). For those we fetch
the original abstract, with its section labels (Background / Methods / Findings …):
  * papers with a PMID   -> PubMed efetch, 50 per request;
  * the rest, by DOI     -> Europe PMC search, 25 per request.
Both services are slow from some networks (10–50 s per request), so requests run four at a time and only papers
without an abstract are looked up."""
from __future__ import annotations

import html
import logging
import re
import threading
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import httpx

from . import db

log = logging.getLogger("paperscroll.epmc")

EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/searchPOST"
EFETCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
UA = "paperscroll/0.1 (personal paper reader)"
WORKERS = 4


def clean_abstract(raw: str) -> str:
    """Europe PMC abstract HTML -> plain text with 'Label: ' section markers."""
    t = raw or ""
    t = re.sub(r"<h4>\s*(.*?)\s*</h4>", lambda m: f" {m.group(1).strip().rstrip(':')}: ", t, flags=re.I | re.S)
    t = re.sub(r"<(?:sub|sup)>(.*?)</(?:sub|sup)>", r"\1", t, flags=re.I | re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    t = html.unescape(html.unescape(t))
    t = re.sub(r"\s*For the [^.]{0,160}translations? of the abstract see[^.]*\.?", " ", t, flags=re.I)
    return re.sub(r"\s+", " ", t).strip()


def _post(client: httpx.Client, url: str, data: dict) -> httpx.Response:
    last = None
    for attempt in range(4):
        try:
            r = client.post(url, data=data, timeout=180)
            if r.status_code == 200:
                return r
            last = f"HTTP {r.status_code}"
            if r.status_code in (400, 404, 405):
                break
        except httpx.HTTPError as ex:
            last = repr(ex)
        time.sleep(3 * 2 ** attempt)
    raise RuntimeError(last)


def _pubmed(client: httpx.Client, pmids: list[str]) -> dict[str, tuple[str, str]]:
    """pmid -> (abstract with 'Label: ' markers, pmcid)."""
    r = _post(client, EFETCH, {"db": "pubmed", "retmode": "xml", "id": ",".join(pmids)})
    out = {}
    for art in ET.fromstring(r.content).iter("PubmedArticle"):
        pmid = art.findtext(".//MedlineCitation/PMID") or ""
        parts = []
        for at in art.iter("AbstractText"):
            text = re.sub(r"\s+", " ", "".join(at.itertext())).strip()
            if not text:
                continue
            label = (at.get("Label") or "").strip()
            if label.lower() in ("translation", "translations", "funding") or re.match(r"for the .{0,120}translations? of the abstract", text, re.I):
                continue
            parts.append(f"{label.capitalize()}: {text}" if label else text)
        pmc = ""
        for aid in art.iter("ArticleId"):
            if aid.get("IdType") == "pmc":
                pmc = (aid.text or "").strip()
        out[pmid] = (" ".join(parts), pmc)
    return out


def _epmc(client: httpx.Client, dois: list[str]) -> dict[str, tuple[str, str, str]]:
    """doi (lower case) -> (abstract, pmid, pmcid)."""
    q = " OR ".join(f'DOI:"{d}"' for d in dois)
    r = _post(client, EPMC, {"query": q, "format": "json", "resultType": "core", "pageSize": 100})
    out = {}
    for it in r.json().get("resultList", {}).get("result", []):
        d = (it.get("doi") or "").lower()
        if d:
            out[d] = (clean_abstract(it.get("abstractText") or ""), it.get("pmid") or "", it.get("pmcid") or "")
    return out


def enrich_pending(stop_event, status) -> int:
    now = datetime.now(timezone.utc)
    retry = (now - timedelta(days=7)).isoformat(timespec="seconds")
    con = db.connect()
    rows = con.execute(
        "SELECT id, doi, pmid, length(COALESCE(abstract, '')) AS alen FROM papers WHERE (doi != '' OR pmid != '') "
        "AND length(COALESCE(abstract, '')) < 400 "
        "AND (epmc_at IS NULL OR (epmc_at < ? AND published > ?)) ORDER BY published DESC",
        (retry, (now - timedelta(days=180)).date().isoformat())).fetchall()
    con.close()
    by_pmid = [r for r in rows if r["pmid"]]
    by_doi = [r for r in rows if not r["pmid"]]
    jobs = [("pm", by_pmid[i:i + 50]) for i in range(0, len(by_pmid), 50)] + \
           [("doi", by_doi[i:i + 25]) for i in range(0, len(by_doi), 25)]
    lock = threading.Lock()
    tally = {"done": 0, "filled": 0, "errors": 0}

    def run(job):
        kind, chunk = job
        if stop_event.is_set():
            return
        try:
            with httpx.Client(headers={"User-Agent": UA}, follow_redirects=True) as client:
                if kind == "pm":
                    got = _pubmed(client, [r["pmid"] for r in chunk])
                    hits = {r["id"]: (got.get(r["pmid"], ("", ""))[0], r["pmid"], got.get(r["pmid"], ("", ""))[1]) for r in chunk}
                else:
                    got = _epmc(client, [r["doi"] for r in chunk])
                    hits = {r["id"]: got.get(r["doi"].lower(), ("", "", "")) for r in chunk}
        except Exception as ex:
            log.info("abstract lookup failed (%s, %d papers): %r", kind, len(chunk), ex)
            with lock:
                tally["errors"] += 1
            return
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        ups = []
        old = {r["id"]: r["alen"] for r in chunk}
        for pid, (abs_, pmid, pmcid) in hits.items():
            # only a real abstract, and only when it is longer than OpenAlex's (journal teasers are one sentence)
            abs_ = abs_ if abs_ and len(abs_) >= 200 and len(abs_) > old.get(pid, 0) + 40 else None
            ups.append((abs_, pmid or None, pmcid or None, stamp, pid))
        with db.writer() as w:
            w.executemany(
                "UPDATE papers SET emb=CASE WHEN ?1 IS NOT NULL THEN NULL ELSE emb END,"
                " abstract=COALESCE(?1, abstract), abs_src=CASE WHEN ?1 IS NOT NULL THEN 'epmc' ELSE abs_src END,"
                " pmid=COALESCE(NULLIF(?2, ''), pmid), pmcid=COALESCE(NULLIF(?3, ''), pmcid), epmc_at=?4 "
                "WHERE id=?5", ups)
        with lock:
            tally["done"] += len(chunk)
            tally["filled"] += sum(1 for u in ups if u[0])
            status["epmc"] = f"补摘要 {tally['done']}/{len(rows)}（补到 {tally['filled']} 篇）"

    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        list(ex.map(run, jobs))
    status["epmc"] = (f"补摘要完成：查了 {tally['done']} 篇，补到 {tally['filled']} 篇"
                      + (f"；{tally['errors']} 批网络错误，下次同步重试" if tally["errors"] else ""))
    return tally["filled"]

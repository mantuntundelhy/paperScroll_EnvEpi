"""Key figure from the open-access PMC version of a journal paper, and a resized local image cache.
Papers without a PMC figure get the first page of their open-access PDF, if the publisher serves one."""
from __future__ import annotations

import asyncio
import io
import json
import logging
import re
import threading
from html.parser import HTMLParser
from urllib.parse import urljoin

import httpx

from . import config, db

log = logging.getLogger("paperscroll.fig")
UA = "paperscroll/0.1 (personal paper reader)"


class _Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, str]] = []
        self.fig_depth = None
        self.fig_img = None
        self.first_img = None
        self.aff_depth = None
        self.affs: list[str] = []
        self._buf: list[str] = []
        self.done = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class") or ""
        self.stack.append((tag, cls))
        depth = len(self.stack)
        if tag == "figure" and "ltx_figure" in cls and "ltx_table" not in cls and self.fig_img is None:
            self.fig_depth = depth
        if tag == "img" and a.get("src"):
            if self.fig_depth is not None and self.fig_img is None:
                self.fig_img = a["src"]
            if self.first_img is None and "ltx_graphics" in cls:
                self.first_img = a["src"]
        if self.aff_depth is None and ("ltx_role_affiliation" in cls or "ltx_role_address" in cls):
            self.aff_depth = depth
            self._buf = []
        if tag in ("br",) and self.aff_depth is not None:
            self._buf.append("\n")
        if tag == "img":
            self.stack.pop()   # void element

    def handle_endtag(self, tag):
        if not self.stack:
            return
        # pop to the matching tag (HTML may be sloppy)
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                depth = i + 1
                if self.aff_depth is not None and depth <= self.aff_depth:
                    txt = "".join(self._buf)
                    txt = re.sub(r"Affiliation:\s*", "\n", txt.replace("\xa0", " "))
                    txt = re.sub(r"[*†‡§¶∗]\s*(Equal|Corresponding|Project|Work done)[^\n]*", "", txt, flags=re.I)
                    for part in re.split(r"\n|;", txt):
                        part = re.sub(r"^[\s\d*†‡§¶,∗♠♣♡♢♮\[\]()]+", "", part).strip(" ,[]")
                        if 3 < len(part) < 160 and "@" not in part and not re.search(r"[{}\\]", part) and len(re.findall(r"[A-Za-z\u4e00-\u9fff]", part)) >= 4:
                            self.affs.append(part)
                    self.aff_depth = None
                if self.fig_depth is not None and depth <= self.fig_depth:
                    self.fig_depth = None
                del self.stack[i:]
                return

    def handle_data(self, data):
        if self.aff_depth is not None:
            self._buf.append(data)


def parse_html(html: str, base: str) -> tuple[str | None, list[str]]:
    p = _Parser()
    try:
        p.feed(html[:3_000_000])
    except Exception:
        pass
    src = p.fig_img or p.first_img
    url = urljoin(base, src) if src else None
    affs, seen = [], set()
    for a in p.affs:
        k = a.lower()
        if k not in seen:
            seen.add(k)
            affs.append(a)
    return url, affs[:6]


# PMC Article Datasets: NCBI's open-access subset on AWS Open Data, meant for programmatic access (the PMC website
# itself now answers scripts with a browser check). metadata/PMC<id>.<version>.json lists the article's files.
PMC_S3 = "https://pmc-oa-opendata.s3.amazonaws.com"
_IMG_EXT = (".jpg", ".jpeg", ".png", ".webp", ".gif")


def _https(s3_url: str) -> str:
    return PMC_S3 + "/" + s3_url.split("?", 1)[0].removeprefix("s3://pmc-oa-opendata/")


def _stem(name: str) -> str:
    name = name.rsplit("/", 1)[-1]
    base, dot, ext = name.rpartition(".")
    return base if dot and ("." + ext.lower()) in _IMG_EXT + (".tif", ".tiff", ".eps", ".svg") else name


def _first_fig_href(xml: str) -> str | None:
    """xlink:href of Figure 1's graphic in a JATS article (skips inline formulas, thumbnails, extended data).
    Figures may sit in a floats group at the end, so document order alone is not enough."""
    figs = []
    for m in re.finditer(r"<fig[\s>].*?</fig>", xml, flags=re.S):
        block = m.group(0)
        href = None
        for g in re.finditer(r"<graphic\b[^>]*>", block):
            if 'content-type="thumb' not in g.group(0):
                h = re.search(r'href="([^"]+)"', g.group(0))
                if h:
                    href = h.group(1)
                    break
        if not href:
            continue
        label = re.sub(r"<[^>]+>", "", (re.search(r"<label>(.*?)</label>", block, re.S) or [None, ""])[1])
        if re.search(r"extended|supplement|appendix|^s\d|fig(?:ure)?\.?\s*s\d", label, re.I):
            continue
        num = re.search(r"(\d+)", label)
        figs.append((int(num.group(1)) if num else 999, len(figs), href))
    return min(figs)[2] if figs else None


def _pick(media: list[str], href: str | None) -> str | None:
    imgs = [u for u in media if u.lower().endswith(_IMG_EXT)]
    if not imgs:
        return None
    rank = lambda u: _IMG_EXT.index("." + u.rsplit(".", 1)[-1].lower())   # prefer jpg/png over webp, gif last
    if href:
        hit = [u for u in imgs if _stem(u) == _stem(href)]
        if hit:
            return min(hit, key=rank)
    # no XML: guess by the usual figure file names (f001, g001, fig1, F1), never inline formulas or icons
    figs = [u for u in imgs if re.search(r"(?:^|[-_.])(?:f|g|fig|figure)0*1$", _stem(u), re.I)]
    return min(figs, key=rank) if figs else None


async def _pmc_open_figure(client: httpx.AsyncClient, pmcid: str) -> tuple[int, str | None]:
    """(state, url) of the first figure of the latest version of an open-access PMC article."""
    pmc = pmcid if pmcid.upper().startswith("PMC") else "PMC" + pmcid
    r = await client.get(f"{PMC_S3}/", params={"list-type": "2", "prefix": f"metadata/{pmc}."}, timeout=20)
    r.raise_for_status()
    keys = re.findall(r"<Key>(metadata/[^<]+?\.(\d+)\.json)</Key>", r.text)
    if not keys:
        return 2, None                      # not in the open-access subset
    key = max(keys, key=lambda k: int(k[1]))[0]
    r = await client.get(f"{PMC_S3}/{key}", timeout=20)
    r.raise_for_status()
    meta = r.json()
    media = [_https(u) for u in meta.get("media_urls") or []]
    if not any(u.lower().endswith(_IMG_EXT) for u in media):
        return 2, None
    href = None
    if meta.get("xml_url"):
        try:
            x = await client.get(_https(meta["xml_url"]), timeout=30)
            if x.status_code == 200:
                href = _first_fig_href(x.text)
        except Exception:
            pass
    fig = _pick(media, href)
    return (1, fig) if fig else (2, None)


async def fetch_one(client: httpx.AsyncClient, pid: str) -> None:
    """The key figure of a paper. With a PMC version: Figure 1 from PMC's open-access dataset. Open-access papers
    without one: the publisher's full-size Figure 1 (Springer Nature / BMC, Elsevier), otherwise Figure 1 or the first
    page taken from the open PDF and cached right away. State 1 = figure, 2 = none or a first page, 3 = retry later."""
    con = db.connect()
    row = con.execute("SELECT pmcid, doi, oa_pdf FROM papers WHERE id=?", (pid,)).fetchone()
    con.close()
    state, fig = 2, None
    pmcid = (row["pmcid"] if row else "") or ""
    oa_pdf = (row["oa_pdf"] if row else "") or ""
    if pmcid:
        state = 3
        try:
            state, fig = await _pmc_open_figure(client, pmcid)
        except Exception as ex:
            log.info("PMC figure lookup failed %s: %r", pid, ex)
    elif oa_pdf:
        state = 3
        try:
            fig = await _publisher_figure(client, row["doi"] or "", oa_pdf)
            state = 1 if fig else await _oa_pdf_picture(client, pid, oa_pdf)
        except Exception as ex:
            log.info("open-access figure lookup failed %s: %r", pid, ex)
    with db.writer() as w:
        w.execute("UPDATE papers SET fig_state=?, fig_url=? WHERE id=?", (state, fig, pid))


async def _publisher_figure(client: httpx.AsyncClient, doi: str, oa_pdf: str) -> str | None:
    """Figure 1 on the publisher's image server, for open-access papers whose figure URL follows from the DOI / PII."""
    from urllib.parse import quote, unquote
    doi, cands = doi.lower(), []
    m = re.match(r"10\.(?:1038|1186|1007)/s(\d{5})-(\d{3})-(\d+)-[0-9x]$", doi)
    if m:   # 10.1038/s41370-026-00969-1 -> 41370_2026_969_Fig1_HTML
        name = f"{m.group(1)}_{2000 + int(m.group(2))}_{int(m.group(3))}_Fig1_HTML"
        base = f"https://media.springernature.com/full/springer-static/image/art%3A{quote(doi, safe='')}/MediaObjects/{name}"
        cands = [base + ".png", base + ".jpg"]
    elif doi.startswith("10.1016/"):
        pii = None
        m = re.search(r"(?:pii[=/]|/PII)(S[0-9X()\-]+)", unquote(oa_pdf), re.I)
        if m:
            p = re.sub(r"[^0-9A-Za-z]", "", m.group(1)).upper()
            pii = p if len(p) == 17 else None
        if not pii:
            try:
                r = await client.get(f"https://doi.org/{doi}", follow_redirects=False, timeout=15)
                m = re.search(r"/pii/(S[0-9X]{16})", r.headers.get("location", ""), re.I)
                pii = m.group(1).upper() if m else None
            except Exception:
                pass
        if pii:
            cands = [f"https://ars.els-cdn.com/content/image/1-s2.0-{pii}-gr1_lrg.jpg"]
    for u in cands:
        try:
            r = await client.head(u, timeout=15)
            if r.status_code == 405:
                r = await client.get(u, timeout=25)
            if r.status_code == 200 and r.headers.get("content-type", "").startswith("image/"):
                return u
        except Exception:
            continue
    return None


async def _oa_pdf_picture(client: httpx.AsyncClient, pid: str, url: str) -> int:
    """Download the open PDF once; cache its Figure 1 (state 1) or its first page (state 2). Raises on network
    errors so the paper is tried again later."""
    config.FIG_DIR.mkdir(parents=True, exist_ok=True)
    path = config.FIG_DIR / f"{_safe(pid)}.jpg"
    none = path.with_suffix(".none")
    r = await client.get(url, timeout=45)
    if r.status_code != 200 or not r.content.startswith(b"%PDF") or len(r.content) > PDF_MAX:
        if r.status_code in (401, 403, 404, 410, 418) or r.status_code == 200:
            none.touch()   # blocked or not a PDF: it will not work later either
            return 2
        raise RuntimeError(f"PDF HTTP {r.status_code}")
    got = await asyncio.to_thread(_render_isolated, r.content, _pdf_pick)
    kind, data = got if got else (None, None)
    data = _to_jpeg(data) if data else None
    if not data:
        none.touch()
        return 2
    path.write_bytes(data)
    none.unlink(missing_ok=True)
    return 1 if kind == "fig" else 2


async def ensure(pids: list[str]) -> None:
    """Fetch figure/affiliations for papers not yet checked (or errored), in parallel."""
    if not pids:
        return
    con = db.connect()
    q = ",".join("?" * len(pids))
    todo = [r["id"] for r in con.execute(f"SELECT id FROM papers WHERE id IN ({q}) AND fig_state IN (0,3)", pids)]
    con.close()
    if not todo:
        return
    async with httpx.AsyncClient(headers={"User-Agent": UA}, follow_redirects=True) as client:
        tasks = []
        for p in todo:   # the feed and the image endpoint ask for the same papers: look each one up once
            t = _INFLIGHT.get(p)
            if t is None:
                t = _INFLIGHT[p] = asyncio.ensure_future(fetch_one(client, p))
                t.add_done_callback(lambda _t, p=p: _INFLIGHT.pop(p, None))
            tasks.append(t)
        await asyncio.gather(*tasks, return_exceptions=True)


_INFLIGHT: dict[str, asyncio.Future] = {}


def _safe(pid: str) -> str:
    return re.sub(r"[^0-9A-Za-z._-]", "_", pid)


PDF_MAX = 40_000_000


def _render_first_page(data: bytes) -> bytes | None:
    """Page 1 of a PDF as a JPEG (pypdfium2; CPU-bound, run in a thread)."""
    try:
        import pypdfium2 as pdfium
        pdf = pdfium.PdfDocument(data)
        page = pdf[0]
        im = page.render(scale=1400 / max(page.get_width(), 1)).to_pil().convert("RGB")
        page.close(); pdf.close()
        im.thumbnail((1280, 1700))
        out = io.BytesIO()
        im.save(out, "JPEG", quality=80, optimize=True)
        return out.getvalue()
    except Exception as ex:
        log.info("pdf render failed: %r", ex)
        return None


def _pdf_figure(data: bytes, web: bytes) -> bytes | None:
    """The print-resolution copy of a figure embedded in the article PDF: an image of the same shape and content as
    the small web copy (vector figures have none). Runs in the helper process; returns PNG bytes or None."""
    try:
        import pypdfium2 as pdfium
        import pypdfium2.raw as raw
        from PIL import Image, ImageChops, ImageStat
        ref = Image.open(io.BytesIO(web)).convert("L")
        ar, small = ref.width / ref.height, ref.resize((48, 48))
        pdf = pdfium.PdfDocument(data)
        try:
            for i in range(min(len(pdf), 20)):
                page = pdf[i]
                for o in page.get_objects(filter=[raw.FPDF_PAGEOBJ_IMAGE]):
                    w, h = o.get_px_size()
                    if w < ref.width * 1.25 or abs((w / h) / ar - 1) > 0.04:
                        continue
                    try:
                        im = o.get_bitmap(render=True).to_pil().convert("RGB")
                    except Exception:
                        continue
                    diff = ImageStat.Stat(ImageChops.difference(im.convert("L").resize((48, 48)), small)).mean[0]
                    if diff < 22:   # same picture (0 = identical); a different figure of the same shape scores far higher
                        out = io.BytesIO()
                        im.save(out, "PNG")
                        return out.getvalue()
                page.close()
        finally:
            pdf.close()
    except Exception as ex:
        log.info("pdf figure skipped: %r", ex)
    return None


def _pdf_pick(data: bytes):
    """("fig", PNG) for the first figure-like image in a PDF, else ("page", JPEG) of its first page. Runs in the
    helper process. A figure is a sizeable raster image set wide on the page: not a logo, banner, cover or scan."""
    try:
        import pypdfium2 as pdfium
        import pypdfium2.raw as raw
        from PIL import ImageStat
        pdf = pdfium.PdfDocument(data)
        try:
            for i in range(min(len(pdf), 15)):
                page = pdf[i]
                pw, ph = page.get_size()
                for o in page.get_objects(filter=[raw.FPDF_PAGEOBJ_IMAGE]):
                    w, h = o.get_px_size()
                    left, bottom, right, top = o.get_bounds()
                    dw, dh = right - left, top - bottom
                    if w < 500 or h < 250 or w / h > 6 or h / w > 4:
                        continue
                    if dw < 0.4 * pw or dh < 0.12 * ph or (dw > 0.93 * pw and dh > 0.85 * ph):
                        continue
                    if i == 0 and bottom > 0.8 * ph:   # masthead / journal banner
                        continue
                    try:
                        im = o.get_bitmap(render=True).to_pil().convert("RGB")
                    except Exception:
                        continue
                    if max(ImageStat.Stat(im.convert("L")).stddev) < 12:   # blank or a flat colour block
                        continue
                    out = io.BytesIO()
                    im.save(out, "PNG")
                    return ("fig", out.getvalue())
        finally:
            pdf.close()
    except Exception as ex:
        log.info("pdf figure search failed: %r", ex)
    cover = _render_first_page(data)
    return ("page", cover) if cover else None


_POOL = None
_POOL_LOCK = threading.Lock()


def _watch_parent(parent: int) -> None:
    """In the helper process: exit when the app is gone (killed, crashed, or replaced by an update)."""
    import os
    import time

    def watch():
        while True:
            time.sleep(3)
            try:
                if os.getppid() != parent:
                    os._exit(0)
                if os.name == "nt":
                    import ctypes
                    h = ctypes.windll.kernel32.OpenProcess(0x1000 | 0x00100000, False, parent)   # QUERY_LIMITED | SYNCHRONIZE
                    if not h or ctypes.windll.kernel32.WaitForSingleObject(h, 0) == 0:          # gone / exited
                        os._exit(0)
                    ctypes.windll.kernel32.CloseHandle(h)
                else:
                    os.kill(parent, 0)
            except OSError:
                os._exit(0)
    threading.Thread(target=watch, daemon=True).start()


def _render_isolated(data: bytes, fn=None, *args) -> bytes | None:
    """Render in a separate process, one PDF at a time. PDFium is not thread-safe (two renders at once crashed the
    whole app), and a broken PDF can crash it too: then only the helper process dies and the picture is skipped."""
    global _POOL
    from concurrent.futures import ProcessPoolExecutor
    from concurrent.futures.process import BrokenProcessPool
    with _POOL_LOCK:
        try:
            if _POOL is None:
                import os
                _POOL = ProcessPoolExecutor(max_workers=1, initializer=_watch_parent, initargs=(os.getpid(),))
            return _POOL.submit(fn or _render_first_page, data, *args).result(timeout=90)
        except BrokenProcessPool:
            log.warning("PDF renderer crashed; picture skipped")
            _POOL = None
            return None
        except Exception as ex:
            log.info("pdf render skipped: %r", ex)
            return None


async def _pdf_cover(pid: str) -> bytes | None:
    """JPEG of the open-access PDF's first page; b"" when there will never be one (no open PDF, publisher blocks
    it, not a PDF, too large, unrenderable), None when it may work later (network)."""
    con = db.connect()
    row = con.execute("SELECT oa_pdf FROM papers WHERE id=?", (pid,)).fetchone()
    con.close()
    url = (row["oa_pdf"] if row else "") or ""
    if not url:
        return b""
    async with httpx.AsyncClient(headers={"User-Agent": UA}, follow_redirects=True) as client:
        try:
            r = await client.get(url, timeout=45)
        except Exception as ex:
            log.info("pdf fetch failed %s: %r", pid, ex)
            return None
    if r.status_code in (401, 403, 404, 410, 418):
        return b""
    if r.status_code != 200:
        return None
    if not r.content.startswith(b"%PDF") or len(r.content) > PDF_MAX:
        return b""
    return await asyncio.to_thread(_render_isolated, r.content) or b""


async def image_bytes(pid: str) -> bytes | None:
    """Return a phone-sized JPEG of the key figure (or of the PDF's first page), cached on disk."""
    config.FIG_DIR.mkdir(parents=True, exist_ok=True)
    path = config.FIG_DIR / f"{_safe(pid)}.jpg"
    none = path.with_suffix(".none")   # no picture could be made: do not download the PDF again on every view
    if path.exists():
        return path.read_bytes()
    if none.exists():
        return None
    data = await _figure(pid)
    if not data:
        data = await _pdf_cover(pid)
    if data:
        path.write_bytes(data)
        return data
    if data == b"":
        none.touch()
    return None


FIG_MAX = 2400   # longest side of a cached figure: sharp on a 3x phone screen and when zoomed in full screen

# Publishers deposit ~700 px web copies in PMC; Springer Nature / BMC and Elsevier keep the full-size figure on their
# own image servers under the same figure name (open-access papers: the image the article page itself shows).
_SN_FILE = re.compile(r"^(\d+_\d{4}_\d+_Fig\d+_HTML)\.\w+$")
_SN_DOI = ("10.1038/", "10.1186/", "10.1007/")
_ELS_FILE = re.compile(r"^(gr\d+)\.\w+$")


async def _hires(client: httpx.AsyncClient, fig_url: str, doi: str) -> list[str]:
    """Full-size versions of a PMC figure to try first (empty when the publisher has none we know of)."""
    from urllib.parse import quote
    name, doi = fig_url.rsplit("/", 1)[-1], doi.lower()
    m = _SN_FILE.match(name)
    if m and doi.startswith(_SN_DOI):
        base = f"https://media.springernature.com/full/springer-static/image/art%3A{quote(doi, safe='')}/MediaObjects/{m.group(1)}"
        return [base + ".png", base + ".jpg"]
    m = _ELS_FILE.match(name)
    if m and doi.startswith("10.1016/"):
        try:   # the DOI redirects to linkinghub.elsevier.com/retrieve/pii/<PII>
            r = await client.get(f"https://doi.org/{doi}", follow_redirects=False, timeout=15)
            pii = re.search(r"/pii/([A-Z0-9]+)", r.headers.get("location", ""), re.I)
            if pii:
                return [f"https://ars.els-cdn.com/content/image/1-s2.0-{pii.group(1).upper()}-{m.group(1)}_lrg.jpg"]
        except Exception:
            pass
    return []


def _to_jpeg(data: bytes) -> bytes | None:
    """Phone-sized JPEG; a JPEG that is already small enough is kept as it is (no second round of artefacts)."""
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(data))
        if im.format == "JPEG" and im.mode == "RGB" and max(im.size) <= FIG_MAX:
            return data
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, (255, 255, 255))
            bg.paste(im, mask=im.split()[-1])
            im = bg
        else:
            im = im.convert("RGB")
        im.thumbnail((FIG_MAX, FIG_MAX), Image.LANCZOS)
        out = io.BytesIO()
        im.save(out, "JPEG", quality=88, optimize=True, progressive=True)
        return out.getvalue()
    except Exception:
        return None   # SVG or unreadable: the caller falls back to the PDF's first page


async def _figure(pid: str) -> bytes | None:
    con = db.connect()
    row = con.execute("SELECT fig_url, doi FROM papers WHERE id=?", (pid,)).fetchone()
    con.close()
    if not row or not row["fig_url"]:
        return None
    async with httpx.AsyncClient(headers={"User-Agent": UA}, follow_redirects=True) as client:
        for url in await _hires(client, row["fig_url"], row["doi"] or ""):
            try:
                r = await client.get(url, timeout=25)
                if r.status_code == 200 and (data := _to_jpeg(r.content)):
                    return data
            except Exception:
                continue
        try:
            r = await client.get(row["fig_url"], timeout=25)   # S3 labels images binary/octet-stream: check the bytes
            web = r.content if r.status_code == 200 else None
        except Exception:
            web = None
        if not web:
            return None
        sharp = await _pdf_copy(client, row["fig_url"], web)
        return _to_jpeg(sharp) if sharp else _to_jpeg(web)


async def _pdf_copy(client: httpx.AsyncClient, fig_url: str, web: bytes) -> bytes | None:
    """PMC web copies are ~700 px; the article PDF in the same dataset usually embeds the figure at print resolution."""
    m = re.match(re.escape(PMC_S3) + r"/(PMC\d+\.\d+)/", fig_url)
    if not m:
        return None
    try:
        from PIL import Image
        if max(Image.open(io.BytesIO(web)).size) >= 1400:
            return None
        meta = (await client.get(f"{PMC_S3}/metadata/{m.group(1)}.json", timeout=20)).json()
        if not meta.get("pdf_url"):
            return None
        r = await client.get(_https(meta["pdf_url"]), timeout=60)
        if r.status_code != 200 or not r.content.startswith(b"%PDF") or len(r.content) > PDF_MAX:
            return None
    except Exception:
        return None
    return await asyncio.to_thread(_render_isolated, r.content, _pdf_figure, web)

<p align="center">
  <img src="docs/images/logo.png" width="96" alt="PaperScroll logo">
</p>

<h1 align="center">PaperScroll · Environmental Epidemiology Edition</h1>

<p align="center">
  <b>Scroll environmental epidemiology papers like short videos — a private, self-hosted paper feed for your phone.</b><br>
  One paper per screen · background / methods / findings at a glance · new work from the field's leading researchers · recommendations that learn from you
</p>

<p align="center">
  <a href="README.zh-CN.md">中文说明</a> ·
  <a href="docs/envepi.md">Sources and how to edit them (中文)</a> ·
  <a href="docs/server.md">Server setup</a> ·
  <a href="docs/android.md">Android app</a> ·
  <a href="docs/ios.md">iPhone / iPad</a>
</p>

<p align="center">
  <img src="docs/images/feed.jpg" width="820" alt="Three cards on a phone: new papers by Gasparrini, Bell and Schwartz">
</p>

---

## Why

New environmental epidemiology papers are spread over dozens of journals, hundreds a week: heat and mortality, PM2.5
and cardiovascular disease, wildfire smoke, climate-change attribution, green space and noise. Just following a few
leading researchers and scanning the top journals' tables of contents takes hours.

PaperScroll turns them into a feed you can swipe through. Every card shows the key figure and the three sentences of
the abstract that state the **problem**, the **method** and the **result**; structured abstracts are split by their own
Background / Methods / Findings sections. A few seconds tell you whether a paper deserves a closer read. Your likes,
saves and skips quietly steer what comes next.

Everything runs on a computer you own. There is no account, no cloud service and no LLM bill: metadata comes from
OpenAlex, abstracts from PubMed / Europe PMC, figures from PubMed Central, and embeddings are computed locally on the
CPU. The phone talks to your computer over your Wi-Fi at home and over [Tailscale](https://tailscale.com) elsewhere.

<p align="center">
  <img src="docs/images/desktop.jpg" width="820" alt="Two-column layout on a computer: key figure on the left, problem, method and result on the right">
</p>

## Where the papers come from

Two streams, the last two years by default, updated daily:

**① Followed authors** — every journal article and review by these researchers, matched by their OpenAlex author
profiles (checked against institution and research topics, so namesakes are left out). Cards highlight followed
authors in red, and *why recommended* names them.

| | |
|---|---|
| Core | Antonio Gasparrini (LSHTM) · Yuming Guo (Monash) · Haidong Kan (Fudan) · Hualiang Lin (Sun Yat-sen) |
| Temperature, climate and health | Ben Armstrong (LSHTM) · Ana M. Vicedo-Cabrera (Bern) · Masahiro Hashizume (Tokyo) · Ho Kim (Seoul National) · Aurelio Tobías (IDAEA-CSIC) · Kristie L. Ebi (Washington) · Shilu Tong (QUT / Shanghai Jiao Tong) · Joan Ballester (ISGlobal) · Rachel Lowe (BSC) · Cunrui Huang (Tsinghua) · Wenjia Cai (Tsinghua) |
| Air pollution and health | Michelle L. Bell (Yale) · Joel Schwartz (Harvard) · Francesca Dominici (Harvard) · Antonella Zanobetti (Harvard) · Francine Laden (Harvard) · Michael Brauer (UBC / IHME) · Bert Brunekreef (Utrecht) · Gerard Hoek (Utrecht) · Annette Peters (Helmholtz Munich) · Jonathan M. Samet (Colorado) · Aaron J. Cohen (HEI) · Kai Chen (Yale) · Renjie Chen (Fudan) · Xia Meng (Fudan) · Shanshan Li (Monash) · Tiantian Li (China CDC) |
| Built environment | Mark J. Nieuwenhuijsen (ISGlobal) |

*Settings → 论文库* lets you look up and follow more authors by name, or unfollow them.

**② The field** — papers whose OpenAlex topic is environmental health and that appear in one of 64 high-quality journals.

- Topics: air quality and health, climate change and health, urban green space, environment and cognitive ageing,
  thermoregulation, noise, indoor air, endocrine-disrupting chemicals, heavy metals, statistical methods in epidemiology.
  The last three contain many laboratory toxicology studies; only population studies are kept.
- Journals: the Lancet family (incl. Planetary Health, Public Health, Regional Health), NEJM, the JAMA family, BMJ, the
  Nature family (incl. Medicine, Climate Change, Sustainability, Health, Communications), Science / Science Advances,
  PNAS, Environmental Health Perspectives, Environment International, Environmental Science & Technology, Epidemiology,
  the American / International / European Journal of Epidemiology, JESEE, Environmental Research, Science of the Total
  Environment, Environmental Pollution, and the main cardiovascular and respiratory journals. Full list:
  [`server/paperscroll/envepi_sources.json`](server/paperscroll/envepi_sources.json).

How to change authors, journals or topics: [docs/envepi.md](docs/envepi.md).

## Features

**Reading**
- One paper per screen; swipe (or mouse wheel / ↑↓ on a computer); pull down or tap ↻ for a fresh batch.
- *At a glance*: problem / method / result sentences — by section for structured abstracts, otherwise picked by study
  aim, design and effect estimates (RR / OR / HR, 95% CI). Always verbatim, never invented; numbers highlighted.
- Study-design tags above the title: cohort, time series, case-crossover, cross-sectional, meta-analysis, systematic
  review, Mendelian randomisation, quasi-experiment, multi-country/multi-city, projection, methods.
- Open-access papers show the first figure of their PubMed Central full text, otherwise the first page of an open PDF;
  tap for a full-screen view.
- Journal stamp, publication date, citation count (OpenAlex, refreshed weekly), authors and institutions.
- *Close reading*: the whole abstract coloured by sentence role, with links to the journal (DOI), the free PMC full
  text, the PDF, PubMed and OpenAlex.
- On-demand translation (DeepL, a free key is enough).
- Paper / night themes, adjustable font size, three density levels; two columns on a computer, single cards on phones.

**Recommendations**
- On first start pick the directions you care about (heat/cold, air pollution, wildfire smoke, climate attribution and
  projection, extreme weather, green space/noise, chemical exposures, methods, multi-country collaboration) and a
  suggested topic, or write one sentence in English.
- Ranked by semantic similarity (multilingual MiniLM embeddings), keyword matches (SQLite FTS5 / BM25), recency and citations.
- Learns from likes, saves, notes, figure views, close reading and link clicks; *not interested* and quick skips count
  against. Several interests are recognised and served separately.
- Four knobs (recency, fit, quality, novelty) and occasional adjacent-field cards against filter bubbles.

**Library and export**
- Liked / saved / annotated / hidden lists with margin notes.
- Export to BibTeX (`@article` with journal, DOI and PMID), Markdown, CSV or JSON — ready for Zotero or EndNote.
- Liked, saved and annotated papers are never pruned.

**Phones**
- Android app (pair by QR code); iPhone / iPad via Safari *Add to Home Screen*. The interface is served by your
  computer, so the original PaperScroll Android app works with this edition too.
- Same Wi-Fi works directly; elsewhere use Tailscale. Only paired devices get access.

## Quick start

### 1. Computer: run from source

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) — it installs Python 3.12 and every dependency
itself. Works on macOS, Linux and Windows.

```bash
git clone https://github.com/mantuntundelhy/paperScroll_EnvEpi.git
cd paperScroll_EnvEpi
./start.sh            # macOS / Linux; Python, dependencies and the database all stay inside this folder
```

Windows (PowerShell):

```powershell
cd paperScroll_EnvEpi\server
uv sync
uv run python run.py
```

Open the printed address `http://127.0.0.1:8765/?t=…` (it carries your access token).

### 2. First start

1. On the welcome page pick your directions and topic, then *开始刷*; papers start downloading in the background.
2. In *Settings → 论文库* enter an **OpenAlex API key** and save ([free](https://openalex.org/settings/api)). Without a
   key everyone on your network shares a $0.10/day budget that runs out quickly; a key gives $1/day, and a full
   sync needs only a few dozen requests.
3. The first library takes 2–3 minutes to fetch (~6,000 papers), a few minutes to download the embedding model
   (~120 MB) and embed, then fetches missing abstracts from PubMed (10–30 minutes depending on your network). You can
   use the feed meanwhile.

It then syncs at 12:35 and 23:30 every day while the computer is on. To start it at login and keep it running, see
[docs/server.md](docs/server.md#run-it-in-the-background).

If huggingface.co is unreachable (e.g. mainland China), the model is downloaded from hf-mirror.com automatically.

### 3. Phone: scan to pair

On the computer open *Settings → 手机连接* for a QR code and a 6-digit code.

- **Android**: scan the code with the camera or a browser; without the app the page offers the APK (the one from the
  [original releases](https://github.com/yanggoumao2/paperscroll/releases/latest) works), then tap *用 App 打开*.
- **iPhone / iPad**: scan with the Camera app, open the link in **Safari**, tap *开始使用*, then *Share → Add to Home Screen*.

Details: [docs/android.md](docs/android.md), [docs/ios.md](docs/ios.md).

### 4. Away from home (optional)

*Settings → 手机连接 → 在外面也能用* walks you through [Tailscale](https://tailscale.com): install, sign in, turn on
access; install Tailscale on the phone with the same account and scan the QR code again. It is free, encrypts the
traffic between your own devices and exposes nothing to the internet. Details:
[docs/server.md](docs/server.md#reach-it-from-your-phone).

## Configuration

Most settings live in the app: topic and keywords, the four ranking knobs, theme, font size, density, followed
authors, retention window (180 days to 5 years), OpenAlex / DeepL keys, resetting the recommender.

| File | Content |
|---|---|
| `data/config.json` | port, sync times, retention window, API keys, access token (git-ignored) |
| `data/sources.json` | written once you change followed authors in Settings; takes precedence from then on |
| `server/paperscroll/envepi_sources.json` | default followed authors, topics and journals |
| `data/paperscroll.db` | papers, embeddings, full-text index, your likes / saves / notes |

Back up `data/paperscroll.db` and `data/config.json` to keep your library. Other options and environment variables:
[docs/configuration.md](docs/configuration.md).

## Differences from the original PaperScroll

| | Original | Environmental epidemiology edition |
|---|---|---|
| Papers | arXiv categories | OpenAlex: followed authors + environmental-health topics × top journals |
| Abstracts | arXiv | OpenAlex; PubMed / Europe PMC originals (with section labels) when missing or too short |
| Figures | first figure of the arXiv HTML / PDF first page | first figure of the PMC open-access full text / open PDF first page |
| At a glance | CS cues (we propose / outperforms …) | structured-abstract sections; epidemiology cues (aimed to / case-crossover / 95% CI …) |
| Type tags | benchmark, dataset, real robot, theory … | study design: cohort, time series, case-crossover, meta-analysis … |
| Settings | arXiv category picker | followed authors (OpenAlex search, tick every profile of the same person) |
| Default window | 90 days | 2 years |
| Export | arXiv `@misc` | journal `@article` (DOI, PMID) |

## Known limitations

- Only PMC open-access papers have a key figure; most publishers block direct PDF downloads, so those cards are text only.
- Entries without an abstract are not recommended — mostly ISEE conference abstracts in *Environmental Epidemiology*
  and Lancet / Nature comments and correspondence.
- Every paper of a followed author is included, including collaborations outside environmental health; ranking pushes
  the ones unrelated to your topic down.
- The desktop installer and Android build scripts (`desktop/`, `app/`) come from the original project and have not
  been rebuilt or tested for this edition.

## Privacy and security

- Your topic, reading history and notes stay on your computer. Outgoing requests go only to OpenAlex, PubMed /
  Europe PMC and PubMed Central, and contain only author / journal / topic ids and the papers' DOIs and PMIDs.
- Only devices **paired** with the computer get access (QR code or a 6-digit code, valid for 10 minutes, 5 attempts).
  Do not expose the port to the internet; use Tailscale when away. See [docs/server.md](docs/server.md#security).

## Acknowledgements

Adapted from [PaperScroll](https://github.com/yanggoumao2/paperscroll) by Kunyu Yang (MIT License).

## License

[MIT](LICENSE) © 2026 Kunyu Yang (original PaperScroll) and mantuntundelhy (environmental epidemiology edition). Paper metadata, abstracts and figures belong to their authors and publishers;
this software only caches them locally for personal reading.

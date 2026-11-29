<p align="center">
  <img src="docs/images/logo.png" width="96" alt="PaperScroll logo">
</p>

<h1 align="center">PaperScroll</h1>

<p align="center">
  <b>Scroll arXiv like short videos — a private, self-hosted paper feed for your phone.</b><br>
  One paper per screen · the problem, method and result at a glance · recommendations that learn from you.
</p>

<p align="center">
  Inspired by <a href="https://paperdance.org">PaperDance</a> · <a href="README.zh-CN.md">中文说明</a> ·
  <a href="docs/desktop.md">Desktop app</a> ·
  <a href="docs/server.md">Server setup</a> ·
  <a href="docs/android.md">Android app</a> ·
  <a href="docs/ios.md">iPhone / iPad</a> ·
  <a href="docs/how-it-works.md">How it works</a> ·
  <a href="docs/faq.md">FAQ</a>
</p>

https://github.com/user-attachments/assets/83b980bd-9705-48e1-a686-40216ee145d5

<p align="center"><sub>▶ One-minute introduction (English voice-over, Chinese subtitles)</sub></p>

<p align="center">
  <img src="docs/images/feed.jpg" width="820" alt="Three PaperScroll cards on a phone">
</p>

> **Status: actively maintained.** New features and fixes land regularly; see [CHANGELOG.md](CHANGELOG.md).
> Questions, bugs or ideas: open an issue or write to **kyyang26@m.fudan.edu.cn**.

---

## Why

PaperScroll is **inspired by [PaperDance](https://paperdance.org)** (纸上跳舞), which showed how pleasant it is to
browse new papers as a swipeable feed. We built PaperScroll as an open-source, self-hosted take on that idea:
it runs entirely on your own computer, comes with a native Android app and an iPhone/iPad home-screen app, and adds a few things of its own
(problem / method / result at a glance, venue levels, local recommendations that learn from you).


Keeping up with arXiv means skimming hundreds of new titles a day. PaperScroll turns that into a feed you
can swipe through on the bus: every card shows the key figure and the three sentences of the abstract that
state the **problem**, the **method** and the **result**, so you can decide in a few seconds whether a paper
deserves a closer read. Your likes, saves and skips quietly steer what comes next.

Everything runs on a computer you own. There is no account, no cloud service and no LLM bill: papers come
straight from arXiv, embeddings are computed locally on the CPU, and the phone talks to your computer
over your private network (e.g. [Tailscale](https://tailscale.com)).

## Features

**Reading**
- Full-screen cards, one paper per swipe; pull down or tap ↻ for a fresh batch.
- *At a glance*: the problem / method / result sentences picked out of the abstract (verbatim, never invented),
  with numbers such as `+12.3%` or `2.5×` highlighted.
- The paper's key figure from the official arXiv HTML version; tap for a full-screen, zoomable view.
- Method name and paper type (benchmark, dataset, survey, real-robot, theory) as a kicker above the title.
- Venue stamp with its level, e.g. **CVPR 2026 · CCF-A · CORE A\***, from the CCF list and the CORE ranking.
- Citation counts and published venues from [OpenAlex](https://openalex.org) (optionally Semantic Scholar).
- Links to code and project pages found in the abstract; page and figure counts from the arXiv comment.
- *Close reading* sheet: the full abstract with each sentence coloured by its role, plus PDF / HTML / arXiv links.
- Paper and night themes, adjustable font size and density, justified text with proper English hyphenation.
- The interface is currently in Simplified Chinese (papers are shown in their original English); an English UI is on the roadmap.

**Recommending**
- Describe your research in one sentence; the feed ranks papers by semantic similarity (multilingual
  MiniLM embeddings), keyword match (SQLite FTS5 / BM25), freshness and venue quality.
- Learns from you: likes, saves and notes pull the profile towards similar work; "not interested" pushes away.
- Four knobs: recency, topical strictness, quality (accepted / highly cited) and novelty.
- Occasional *adjacent-field* cards to keep you from living in a bubble.
- Every card says why it was picked ("top 1% match · mentions *diffusion policy*").

**Keeping**
- Library of liked / saved / noted / hidden papers with margin notes.
- Export to BibTeX, Markdown, CSV or JSON, straight to the Android share sheet.
- Not only computer science: the first run asks for your field (16 presets from AI to math, physics, statistics,
  biology and economics); Settings lists all 155 arXiv categories. Daily background sync of the categories you choose,
  keeping a rolling window (90 days by default; liked, saved and noted papers are never pruned).

**Running**
- One small Python server (FastAPI + SQLite) on Windows, Linux or macOS; about 0.7 GB on disk for
  ~50k papers, near-zero CPU when idle.
- Android app is a thin shell that loads the interface from your server, so UI updates need no reinstall; one
  APK for everyone — it asks for your server's address on first launch.
- iPhone and iPad: Safari → *Add to Home Screen* gives the same full-screen app, no App Store needed.
- Also works in any browser (desktop or mobile) at the server's address.

## Architecture

```
 ┌───────────── your computer ─────────────┐          ┌──── your phone ────┐
 │ arXiv API ──► ingest ──► SQLite + FTS5   │          │                    │
 │ arXiv HTML ─► key figure, affiliations   │  private │  PaperScroll APK   │
 │ OpenAlex ───► citations, venue           │◄────────►│  (Capacitor shell) │
 │ fastembed ──► local embeddings (CPU)     │ network  │   or any browser   │
 │ FastAPI ────► /api/feed, /api/... + web/ │ Tailscale│                    │
 └──────────────────────────────────────────┘          └────────────────────┘
```

| Path | What |
|---|---|
| `server/` | Python backend: ingest, enrichment, ranking, HTTP API ([details](docs/how-it-works.md)) |
| `web/` | The interface — plain HTML/CSS/JS, no build step, served by the backend |
| `app/` | Android shell (Capacitor 7) and build scripts |
| `data/` | Created at runtime: database, figure cache, model, `config.json`, logs (git-ignored) |
| `docs/` | Guides |

## Quick start

**1. Computer: install the PaperScroll desktop app** (Windows 10/11)

Download `PaperScroll-Setup-<version>.exe` from [Releases](https://github.com/yanggoumao2/paperscroll/releases/latest)
and run it. No Python, no command line and no administrator rights needed. A window opens: describe your research
in one English sentence and start scrolling. PaperScroll stays in the tray, starts with Windows and syncs new papers
twice a day. The first sync downloads papers and the embedding model (~120 MB) in the background; you can use it
meanwhile. When Windows asks whether PaperScroll may use the network, click **Allow**.

> The installer is not code-signed, so SmartScreen may warn: *More info → Run anyway*.

**2. Phone: scan to pair**

On the computer, tray icon → **连接手机… (connect phone)** shows a QR code and a 6-digit code.
- **Android**: scan the QR code with the camera. If the app is missing, the page offers it; then tap *用 App 打开*.
  Or open the app, pick your computer under *同一个 Wi-Fi 下的电脑* and type the code.
- **iPhone / iPad**: scan the QR code, open it in Safari, then *Share → Add to Home Screen*.

Only paired devices can open your PaperScroll. On the same Wi-Fi it just works. **Away from home**: install
[Tailscale](https://tailscale.com/download) on the computer and the phone with the same account; the desktop app
sets up the forwarding itself — scan the code once more. Details: [docs/desktop.md](docs/desktop.md).

Linux (x86_64) and macOS (Apple silicon) packages are on the same Releases page (built and start-tested by GitHub Actions; the macOS build has not been tried by hand yet). Away from home: *Settings → 手机连接 → 在外面也能用* sets up Tailscale step by step.

<details>
<summary>Run from source (developers, macOS, Linux)</summary>

You need Python 3.11–3.12 and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/yanggoumao2/paperscroll.git
cd paperscroll/server
uv sync                      # creates server/.venv with the dependencies
uv run python run.py         # prints the address with your access token: http://127.0.0.1:8765/?t=…
```

Open the printed address. Background service: [docs/server.md](docs/server.md#run-it-in-the-background).
Tray app from source: `python desktop/paperscroll_desktop.py` ([docs/desktop.md](docs/desktop.md)).
Phones: [docs/android.md](docs/android.md), [docs/ios.md](docs/ios.md).
</details>

If huggingface.co is unreachable (e.g. mainland China), the model is downloaded from hf-mirror.com automatically.

## Configuration

Most settings live in the app (*Settings*): research topic and keywords, the four ranking knobs, theme,
font size, arXiv categories, retention window and API keys. They are stored in `data/config.json` and the
database. See [docs/configuration.md](docs/configuration.md) for every option, including environment variables.

Optional free API keys make enrichment faster:
- **OpenAlex** (citations, venues) — <https://openalex.org/settings/api>. Without a key PaperScroll uses
  the small anonymous daily budget and backfills over a few days.
- **Semantic Scholar** (TL;DR summaries) — <https://www.semanticscholar.org/product/api>.

## Privacy and security

- Your topic, interactions and notes never leave your computer. Outgoing requests go only to arXiv,
  OpenAlex and (if configured) Semantic Scholar, and contain paper identifiers only.
- Only devices **paired** with the computer can use it (QR code, or a 6-digit code valid for 10 minutes and
  5 attempts). The server listens on the local network so phones on the same Wi-Fi can connect; never forward the
  port to the internet — use Tailscale away from home. See [docs/server.md](docs/server.md#security).

## Roadmap

- [ ] English interface (i18n)
- [ ] Fallback key figure from the PDF for papers without an arXiv HTML version
- [ ] Optional on-device or local-LLM one-line summaries
- [x] Release-signed APK in GitHub Releases; iPhone/iPad as a Home Screen web app
- [x] Windows desktop installer with QR pairing for phones
- [x] macOS / Linux packages (CI builds)
- [ ] Native iOS shell (needs a Mac and an Apple developer account — contributions welcome)
- [ ] More sources (OpenReview, bioRxiv) and author/venue follow lists

Suggestions are welcome — open an issue, or pick an item and send a pull request.

## Contributing

PaperScroll is open to everyone: bug fixes, better designs, new paper sources, docs.
Have a better approach? Open an issue to discuss it, then fork the repository and send a pull request —
every merged pull request makes you a contributor. See [CONTRIBUTING.md](CONTRIBUTING.md) for the workflow and
how to make sure you are credited. For anything else, contact **Kunyu Yang** at **kyyang26@m.fudan.edu.cn**.

<a href="https://github.com/yanggoumao2/paperscroll/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=yanggoumao2/paperscroll" alt="Contributors">
</a>

## Acknowledgements

Inspired by [PaperDance](https://paperdance.org); PaperScroll is an independent project and not affiliated with it.
Data from [arXiv](https://arxiv.org) (thank you to arXiv for use of its open access interoperability),
[OpenAlex](https://openalex.org) and [Semantic Scholar](https://www.semanticscholar.org).
Venue levels from the [CCF recommended list](https://www.ccf.org.cn/) via
[CCFrank4dblp](https://github.com/WenyanLiu/CCFrank4dblp) and the [CORE rankings](https://portal.core.edu.au/conf-ranks/).
Third-party components are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## License

[MIT](LICENSE) © 2026 Kunyu Yang. Paper metadata, abstracts and figures belong to their authors and are shown
under arXiv's terms; PaperScroll only caches them locally for personal reading.

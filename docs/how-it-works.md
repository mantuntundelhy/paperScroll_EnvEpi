# How it works

## Pipeline

Runs on start (if the last sync is older than 12 h or the sources changed) and at the configured `sync_times`
(`server/paperscroll/jobs.py`).

1. **Ingest** (`envepi.py`) — two OpenAlex queries, 200 works per page with a cursor:
   - *followed authors*: `authorships.author.id` is one of the OpenAlex author ids in the sources file;
   - *the field*: `primary_topic.id` is one of the environmental-health topics **and**
     `primary_location.source.id` is one of the curated journals.

   Both are limited to journal articles and reviews published inside the window. When the sources change
   (an author followed or unfollowed, a journal or topic edited) the whole window is fetched again; otherwise each
   sync looks back 60 days, because journal papers often reach OpenAlex weeks after their publication date. For
   toxicology-heavy topics (`epi_only_topics`) a field paper is kept only if its title or abstract uses
   population-study wording (cohort, participants, mortality, association, …).
2. **Embed** (`embed.py`) — [fastembed](https://github.com/qdrant/fastembed) runs
   `paraphrase-multilingual-MiniLM-L12-v2` (384-d, ONNX, CPU) on *title + abstract*. Vectors are stored in SQLite
   and kept in memory as a normalised matrix. The index is reloaded right away, so the feed works while the next
   steps run.
3. **Abstracts** (`europepmc.py`) — OpenAlex has no abstract for many Elsevier papers and only a one-sentence
   teaser for some journals. Papers whose abstract is missing or shorter than 400 characters are looked up in
   PubMed (efetch, by PMID, 50 per request) or Europe PMC (by DOI, 25 per request), four requests at a time.
   PubMed's section labels are kept (`Background: … Methods: … Findings: …`). Recent papers are retried weekly.
   Changed abstracts are embedded again.
4. **Clean up and prune** — papers that the current sources no longer admit are removed, and so are papers older
   than the window, except liked, saved or annotated ones.
5. **Citations** (`openalex.py`) — citation counts are refreshed weekly, 50 works per request.
6. **Figures** (`figures.py`) — on demand: Figure 1 of the open-access PubMed Central version, taken from NCBI's
   [PMC Article Datasets](https://pmc.ncbi.nlm.nih.gov/tools/pmcaws/) on AWS Open Data (the PMC website itself answers
   scripts with a browser check). PMC holds ~700 px web copies, so for Springer Nature / BMC and Elsevier papers the
   full-size figure is taken from the publisher's image server; for other publishers the print-resolution copy is
   taken from the article PDF in the same dataset (an embedded image of the same shape and content; vector figures
   keep the web copy). Open-access papers without a PMC version get Figure 1 from the publisher's image server
   (Springer Nature / BMC, Elsevier / Lancet, derived from the DOI or PII), otherwise the first figure-sized image of
   the open PDF, otherwise its first page rendered with PDFium in a helper process. Images are resized to ≤2400 px and cached in `data/figs/`. Most publishers block direct PDF downloads, so many papers have no picture.

## Ranking (`rank.py`, `recsys.py`)

```
profile  q = topic + 0.7 · mean(liked, saved, noted) − 0.35 · mean(hidden)      (Rocchio, then normalised)
score      = z(cosine(q, paper))                      semantic similarity, standardised over candidates
           + w_fit · BM25(keywords, title + abstract)   SQLite FTS5
           + recency bonus                             exp(−age / 4 d) or exp(−age / 21 d)
           + quality bonus                             top journal (top=true in the sources file, 1.5×) or log(1 + citations)
           + novelty · Gumbel noise                    sampling instead of a fixed order
```

Papers already shown, hidden, or without an abstract are excluded. Each batch of six interleaves 0–3
*adjacent-field* cards drawn from papers with a moderate similarity. Every card carries its similarity percentile,
the keywords it mentions and the followed authors on it, shown as *为何推荐 (why recommended)*. Likes, saves,
notes and hides update the profile immediately; the recommender (v2) also separates several interests.

## At a glance (`glance.py`)

No language model is involved, so nothing is paraphrased or invented.

- **Structured abstracts** (labels such as Background, Objective, Methods, Design, Findings, Results,
  Interpretation, Conclusions — with colons from PubMed, or without them as in some OpenAlex abstracts) are split
  by section: *problem* comes from the background/objective section (preferring the stated aim or knowledge gap),
  *method* from the methods section, *result* from the findings/results section (preferring sentences with effect
  estimates), falling back to the first conclusion. Funding and translation notes are dropped.
- **Unstructured abstracts** are split into sentences and scored with cue patterns:
  - *method* — "we conducted / used / applied …", study designs (case-crossover, time-series, cohort, distributed
    lag, two-stage meta-analysis, Mendelian randomisation, …), "data from …";
  - *problem* — among the sentences before the method: "remains unclear", "evidence is limited", "little is known",
    "this study aimed to …";
  - *result* — among the sentences after the method: "associated with", RR / OR / HR, "95% CI", "excess deaths",
    "attributable", percentages.

It also tags the study design from the title and abstract: meta-analysis, systematic review, review,
case-crossover, time series, Mendelian randomisation, cohort, cross-sectional, randomised trial, quasi-experiment,
multi-country/multi-city, projection, methods. When a rule misfires, the *close reading* sheet still shows the
whole abstract.

## Interface (`web/`)

Plain HTML, CSS and JavaScript without a build step. Layout of a card is computed on the device (`fitCard` in
`app.js`): the figure spans the full width at its natural height up to 40% of the card, the three paragraphs
receive the remaining lines in the order method → result → problem, and less important elements step aside only
when even two lines each do not fit. English text is hyphenated with TeX patterns (`web/vendor/hyphen*`), since
Android WebView cannot hyphenate on its own. Followed authors are highlighted in the byline; top journals get a
*顶刊* tag on the journal stamp.

## HTTP API

| Method | Path | |
|---|---|---|
| GET | `/api/status` | library size, sync state, abstract and citation progress |
| GET / PUT | `/api/profile` | topic, keywords, ranking knobs |
| PUT | `/api/config` | window, API keys |
| GET | `/api/sources` | followed authors, topics, journals |
| POST / DELETE | `/api/sources/author` | `{name}` → OpenAlex candidates; `{name, ids}` → follow; `?name=` → unfollow |
| POST | `/api/sync` | start a sync now |
| POST | `/api/feed` | next batch of cards `{n, pin}` |
| POST | `/api/event` | `like`, `unlike`, `save`, `unsave`, `hide`, `comment`, `view`, `skip` |
| POST | `/api/reset_seen` | forget shown papers |
| GET | `/api/paper/{id}` · `/api/img/{id}` | one card · its key figure (`id` is the OpenAlex work id, `W…`) |
| GET | `/api/library?kind=` | `like`, `save`, `note`, `hidden`, `all` |
| GET | `/api/export?kind=&fmt=` | `bibtex`, `md`, `csv`, `json` |

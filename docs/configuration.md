# Configuration

## In the app (*设置 / Settings*)

| Section | Setting | Effect |
|---|---|---|
| 我的课题 (Topic) | one-sentence research description | the main query vector; write it in English |
| | keywords (comma-separated) | boost exact matches (BM25) and appear in *why recommended* |
| | 时间 (recency) | newest only · fresher first · don't care |
| | 主题贴合 (fit) | strict · balanced · broad (also controls how many adjacent-field cards appear) |
| | 成色 (quality) | everything · prefer top journals · prefer highly cited · classics |
| | 新鲜感 (novelty) | stable · balanced · more surprises (adds randomness to the ranking) |
| 阅读 (Reading) | theme | follow system · paper · night |
| | density | minimal (method only) · standard · full |
| | font size | 14–21 px; the card re-flows to fit |
| 论文库 (Library) | followed authors | look up a researcher by name in OpenAlex, tick every profile that belongs to them, follow; × unfollows |
| | retention window | 180 / 365 / 730 / 1095 / 1825 days; older papers are pruned unless liked, saved or noted |
| | OpenAlex API key | needed for comfortable syncing ([get one](https://openalex.org/settings/api)) |
| | 立即同步 / 重置已看 | sync now · forget which papers you have already seen |
| 翻译 (Translation) | DeepL API key, target language | on-demand translation of a card, the close-reading sheet or selected text |
| 连接 (Connection) | server address | only in the Android app; switches to another PaperScroll server |

## Sources: authors, topics, journals

`server/paperscroll/envepi_sources.json` holds the defaults; once you change followed authors in Settings, the
edited copy `data/sources.json` is used instead (edit that one from then on). Any change to the sources makes the
next sync fetch the whole window again and remove papers that no longer qualify.

```json
{
  "authors":  [{"name": "Antonio Gasparrini", "openalex": ["A5027193250"], "inst": "LSHTM"}, …],
  "topics":   [{"id": "T10190", "name": "Air Quality and Health Impacts", "zh": "空气质量与健康"}, …],
  "journals": [{"id": "S49861241", "name": "The Lancet", "top": true}, …],
  "epi_only_topics": ["T10686", "T10790", "T11002"]
}
```

| Key | Meaning |
|---|---|
| `authors` | followed researchers; `openalex` lists every OpenAlex author profile of that person (OpenAlex often splits one person into several) |
| `topics` | OpenAlex topic ids for the field stream; `zh` is the label shown on cards |
| `journals` | OpenAlex source ids for the field stream; `top: true` adds the *顶刊* tag and the quality bonus |
| `epi_only_topics` | topics where field papers must use population-study wording (keeps laboratory toxicology out) |

Look up ids at <https://openalex.org> (an author's, topic's or journal's page shows its id, e.g. `A5027193250`,
`T10190`, `S49861241`). More in [envepi.md](envepi.md) (Chinese).

## `data/config.json`

Created on first start. Edit it while the server is stopped, or use the app for the settings above.

```json
{
  "source": "envepi",
  "categories": ["envepi"],
  "window_days": 730,
  "sync_times": ["12:35", "23:30"],
  "host": "0.0.0.0",
  "port": 8765,
  "access_token": "…created on first start…",
  "openalex_api_key": "",
  "deepl_api_key": ""
}
```

| Key | Default | Notes |
|---|---|---|
| `source` | `envepi` | marks a config of this edition; a config from the original arXiv version is switched over on first start |
| `window_days` | `730` | rolling window kept in the database |
| `sync_times` | `["12:35", "23:30"]` | local times for the incremental sync |
| `host` | `0.0.0.0` | all interfaces, so phones on the same Wi-Fi can pair; `127.0.0.1` = this computer (and `tailscale serve`) only |
| `port` | `8765` | the desktop app moves to the next free port if 8765 is taken |
| `access_token` | random | what pairing hands out; every request needs it ([Security](server.md#security)). Delete it (server stopped) or use *取消所有设备的配对* to unpair every device |
| `auto_tailscale` | `false` (`true` in the desktop app) | run `tailscale serve --bg --tcp=8766 tcp://127.0.0.1:<port>` on start when Tailscale is signed in and 8766 is free |
| `openalex_api_key` | empty | without a key everyone behind your IP shares $0.10/day; a free key gives $1/day (a full sync needs a few dozen requests) |
| `deepl_api_key` | empty | translation |
| `recommender` | `v2` | `v1` = the original Rocchio ranking only |

## Environment variables

| Variable | Effect |
|---|---|
| `PAPERSCROLL_DATA` | put `data/` somewhere else (e.g. a bigger disk) |
| `PAPERSCROLL_WEB` | serve the interface from another folder (the desktop build uses its bundled copy) |
| `PAPERSCROLL_AUTH=0` | switch the pairing check off — for local tests only |
| `HF_ENDPOINT` | Hugging Face mirror for the model download (set automatically to hf-mirror.com when huggingface.co is unreachable) |
| `HTTPS_PROXY` / `HTTP_PROXY` | proxy for OpenAlex / PubMed / Europe PMC / model download (honoured by httpx and Hugging Face) |
| `PAPERSCROLL_SERVER` | default server address for `app/build-apk.*` |

## Files in `data/`

| Path | Content |
|---|---|
| `paperscroll.db` | SQLite database: papers, embeddings, full-text index, your interactions, notes, profile |
| `figs/` | cached key figures (JPEG, ≤1280 px) |
| `models/`, `hf/` | the embedding model |
| `config.json` | settings above, including API keys |
| `sources.json` | your edited followed authors / topics / journals (only after you change them) |
| `paperscroll.log`, `server-console.log` | logs (rotated at 2 MB) |

Back up `paperscroll.db`, `config.json` and `sources.json` to keep your library; everything else can be re-downloaded.

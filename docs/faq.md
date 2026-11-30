# FAQ and troubleshooting

**The first sync stops with "OpenAlex 今日额度已用完（429）".**
Without an API key, everyone behind your public IP shares OpenAlex's free $0.10/day budget, which other users on
the same network may have used up. Get a free key at <https://openalex.org/settings/api>, enter it under
*设置 → 论文库* and save — saving starts a sync. With a key a full sync needs only a few dozen of the 10,000 daily
requests.

**"补摘要" (fetching abstracts) takes a long time.**
PubMed and Europe PMC can be slow from some networks (10–50 s per request). Only papers without a usable abstract
are looked up, four requests at a time, and the feed works meanwhile; papers without an abstract are simply not
recommended until it arrives. A proxy (`HTTPS_PROXY`) can help.

**Why are some papers missing from the feed?**
Entries without an abstract are never recommended: mostly ISEE conference abstracts in *Environmental
Epidemiology* and comments or correspondence in the Lancet / Nature journals. They stay in the library database.

**A followed author's paper is off-topic.**
Every journal paper of a followed author is included, collaborations outside environmental health too. Mark it
*不想看*; the ranking learns from that and already pushes papers far from your topic down. If an author's OpenAlex
profile mixes in a different person, unfollow them and follow again ticking only the right profile(s).

**A researcher I follow seems to be missing papers.**
OpenAlex often splits one person into several author profiles. Unfollow and look them up again under
*设置 → 论文库*; tick every profile whose institution and topics fit. Papers in non-journal venues (preprint servers,
datasets) are not included.

**The app says it cannot reach the computer (连不上电脑).**
Check, in order: the computer is on and the server runs (`http://127.0.0.1:8765` works on the computer);
Tailscale on the phone says *Connected*; `http://<address>/api/status` opens in the phone's browser.
Android skins such as EMUI/HarmonyOS, MIUI or ColorOS often stop VPN apps in the background — allow Tailscale
to run in the background and exempt it from battery optimisation. See
[server.md → Reach it from your phone](server.md#reach-it-from-your-phone).

**Everything is slow over Tailscale.**
Run `tailscale ping <phone>` on the computer. `via DERP(...)` means relayed traffic. The usual cause is a proxy in
TUN mode on the computer capturing Tailscale's own traffic — exclude `100.64.0.0/10` from the TUN or add a
`PROCESS-NAME,tailscaled(.exe),DIRECT` rule, then check again for a direct connection.

**Recommendations look off-topic.**
Write the topic in English and be specific ("heat-related mortality in older adults, case time-series designs",
not "climate and health"). Add a few keywords (PM2.5, heatwave, DLNM). Like or save a handful of good papers and
mark bad ones *not interested*; the profile adapts immediately. Set *主题贴合 (fit)* to *strict*.

**I have seen everything / the feed is empty.**
Widen the window, follow more authors, relax *fit*, or use *重置已看 (reset seen)* in Settings.

**Some cards have no figure.**
Figures come from the open-access PubMed Central version of a paper, or from the first page of an open-access PDF.
Most publishers do not allow direct PDF downloads, so subscription papers show text only.

**The problem / method / result sentences are wrong for a paper.**
They are picked by rules, not by a language model, so unusual abstracts can fool them. Structured abstracts
(Background / Methods / Findings) are split by their own sections and are usually right. The *精读 (close reading)*
sheet always shows the full abstract.

**What does 顶刊 mean?**
The journal is marked `top: true` in the sources file (Lancet, NEJM, JAMA, BMJ, Nature, Science, EHP, Environment
International, ES&T, Epidemiology, IJE, AJE and a few more). The *成色 → 优先顶刊* knob ranks them higher. Edit the
list in the sources file ([configuration.md](configuration.md#sources-authors-topics-journals)).

**Text is huge / the layout overflows on my phone.**
Install the latest APK (it ignores the system font scale), then pick a size under *设置 → 阅读 → 字号*.

**Can I use it without the Android app?** Yes — any browser on any device that can reach the server.
On Android/iOS use *Add to home screen*.

**Can several people share one server?** Not yet: there is one profile and one library per server.

**Where is my data, and how do I back it up?** In `data/` next to the code (or `PAPERSCROLL_DATA`).
Back up `paperscroll.db`, `config.json` and `sources.json`. *书房 → 导出* gives BibTeX/Markdown/CSV/JSON.

**How much traffic does it use?** The first sync downloads roughly 30–60 MB of metadata from OpenAlex and ~240 MB
for the model, plus the missing abstracts from PubMed; daily syncs are a few MB plus figures for the papers you
actually see.

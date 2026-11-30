"""'At a glance' structure for a paper, extracted from its title/abstract/comment with rules (no LLM).

Splits the abstract into sentences and picks the one that states the problem, the one that states the
method and the one that states the result, plus the method name, paper type, code/project links and
page/figure counts. Structured journal abstracts (Background / Methods / Findings / Interpretation) are split by
their own section labels. Everything is verbatim text from the abstract, so it can never invent claims."""
from __future__ import annotations

import re

_ABBR = re.compile(r"(?:\b(?:e\.g|i\.e|et al|vs|cf|Fig|Eq|Sec|approx|resp|No|etc)\.)$", re.I)
_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(\"'\[])")

_METHOD = [
    (re.compile(r"^(?:here,?\s+|in this (?:paper|work|study|letter),?\s+|to (?:address|tackle|overcome|bridge|fill|close|this end)[^,]{0,80},\s*)?"
                r"we\s+(?:propose|introduce|present|develop|design|devise|build|formulate|put forward)", re.I), 6),
    (re.compile(r"\b(?:this|our) (?:paper|work|study|letter) (?:proposes|introduces|presents|develops)", re.I), 6),
    (re.compile(r"\bwe (?:propose|introduce|present|develop|design|devise|construct|curate|release|build|formulate)\b", re.I), 5),
    (re.compile(r"\b(?:called|named|dubbed|termed)\b", re.I), 2),
    (re.compile(r"\b(?:our (?:method|approach|framework|model|system|key idea|insight))\b", re.I), 2),
    (re.compile(r"\b(?:we (?:show|study|investigate|explore|analy[sz]e|leverage|train|use|adopt|frame|cast|treat|reformulate))\b", re.I), 1),
    # epidemiology: what was done, with which design and data
    (re.compile(r"\b(?:we|this study|the study|authors) (?:conducted|performed|used|applied|employed|analy[sz]ed|collected|"
                r"estimated|assessed|evaluated|examined|investigated|linked|included|fitted|quantified|recruited|followed|"
                r"leveraged|obtained|identified|compiled|developed|constructed)\b", re.I), 4),
    (re.compile(r"\b(?:case[- ]crossover|time[- ]series|cohort|cross[- ]sectional|distributed[- ]lag|DLNM|conditional "
                r"(?:logistic|poisson)|quasi[- ]poisson|meta[- ]analys[ie]s|difference[- ]in[- ]differences|mendelian "
                r"randomi[sz]ation|machine[- ]learning|two[- ]stage|multi[- ](?:country|city|centre|center|location)|"
                r"nationwide|prospective|retrospective|generalized (?:additive|linear)|mixed[- ]effects?)\b", re.I), 3),
    (re.compile(r"\b(?:data (?:from|on)|using data|participants|records of|were obtained|were collected|were included|"
                r"was applied|were applied|was used|were used|was conducted|was performed|were estimated)\b", re.I), 2),
]
_RESULT = [
    (re.compile(r"\b(?:outperform\w*|surpass\w*|beat\w*|exceed\w*)\b", re.I), 4),
    (re.compile(r"\bstate[- ]of[- ]the[- ]art\b|\bSOTA\b", re.I), 3),
    (re.compile(r"\d+(?:\.\d+)?\s?(?:%|×|x\b|-fold|\s?fold\b|\s?percentage points|\s?pp\b)", re.I), 3),
    (re.compile(r"\b(?:achiev\w*|improv\w*|reduc\w*|boost\w*|gain\w*|speed[- ]?up\w*|faster|accelerat\w*|success rate)\b", re.I), 2),
    (re.compile(r"\b(?:experiments?|results?|evaluations?|empirical\w*)\b.{0,40}\b(?:show|demonstrate|reveal|indicate|confirm|suggest)", re.I), 3),
    (re.compile(r"\b(?:we (?:show|demonstrate|find|observe)|extensive)\b", re.I), 1),
    # epidemiology: effect estimates
    (re.compile(r"\b(?:associated with|associations? (?:between|of|with)|was linked|were linked|increased (?:the )?(?:risk|odds|hazard)|"
                r"higher risk|elevated risk|lower risk)\b", re.I), 3),
    (re.compile(r"95\s?%\s?(?:CI|confidence interval|eCI|UI|uncertainty interval)|\b(?:RR|OR|HR|IRR|aOR|aHR|PAF|AF)\b|"
                r"relative risk|odds ratio|hazard ratio|excess (?:deaths|mortality|risk)|attributable", re.I), 4),
]
_PROBLEM = [
    (re.compile(r"\b(?:however|yet|but|nevertheless|despite|although|while)\b", re.I), 3),
    (re.compile(r"\b(?:remains?|still)\b.{0,40}\b(?:challeng\w*|open|unclear|difficult|limited|unsolved|elusive)", re.I), 4),
    (re.compile(r"\b(?:challeng\w*|limitation\w*|limited|struggle\w*|fail\w*|lack\w*|costly|expensive|bottleneck\w*|"
                r"suffer\w*|hinder\w*|insufficient|unexplored|underexplored|overlooked|prohibitive|brittle|scarce)\b", re.I), 2),
    (re.compile(r"\b(?:is (?:crucial|critical|essential|important|key)|plays? a (?:key|crucial|central) role)\b", re.I), 1),
    # epidemiology: the knowledge gap and the aim
    (re.compile(r"\b(?:little is known|remains? (?:unclear|unknown|limited|scarce|sparse|inconsistent|understudied|"
                r"uncertain|poorly understood)|evidence (?:is|was|remains) (?:limited|scarce|sparse|lacking|inconsistent|"
                r"mixed)|knowledge gap|few studies|have not been|has not been|is lacking|are lacking|unclear)\b", re.I), 4),
    (re.compile(r"\b(?:we aimed|this study aimed|aimed to|objectives? (?:was|were|of this study)|we sought to|"
                r"to (?:examine|investigate|assess|evaluate|quantify|explore|estimate|characteri[sz]e) (?:the|whether|how))\b", re.I), 4),
]
_AVAIL = re.compile(r"\b(?:code|data|dataset|models?|weights|checkpoints|project page|videos?)\b.{0,60}\b(?:available|released?|open[- ]?sourced?|at https?)|\bavailable at\b", re.I)
_URL = re.compile(r"https?://[^\s<>\"'\)\]\},;]+")
_CODE_HOSTS = ("github.com", "gitlab.com", "huggingface.co", "bitbucket.org", "codeberg.org")


def clean(text: str) -> str:
    """Strip LaTeX markup that sometimes survives in abstracts."""
    t = re.sub(r"\\(?:textbf|textit|emph|texttt|mathrm|mathbf|text|textsc|mathcal)\{([^{}]*)\}", r"\1", text or "")
    t = re.sub(r"\\([%&_#])", r"\1", t)
    t = re.sub(r"\$([^$]{1,60})\$", lambda m: re.sub(r"[{}\\]|_|\^", "", m.group(1)), t)
    t = t.replace("---", "—").replace("--", "–").replace("~", " ").replace("``", "\u201c").replace("''", "\u201d")
    return t


def sentences(text: str) -> list[str]:
    text = re.sub(r"\s+", " ", clean(text).strip())
    out: list[str] = []
    for part in _SPLIT.split(text):
        if out and (_ABBR.search(out[-1]) or len(out[-1]) < 25):
            out[-1] = out[-1] + " " + part
        else:
            out.append(part)
    return [s for s in out if s]


_SECTIONS = [
    ("problem", r"background|introduction|context|rationale|objectives?|aims?|purpose|importance|aims? and objectives?|"
                r"background and aims?|background and objectives?|study question|question"),
    ("method", r"methods?|materials? and methods?|design|setting|participants|exposures?|main outcomes? and measures?|"
               r"outcomes?|study design|methodology|approach|data sources?|design,? setting,? and participants|"
               r"methods and findings"),
    ("result", r"findings|results?|main results|main findings|key results"),
    ("conclusion", r"conclusions?|interpretation|discussion|significance|implications|conclusions? and relevance|"
                   r"what this study adds|summary"),
    ("drop", r"funding|translation|trial registration|registration|graphical abstract|keywords?"),
]
_SEC_KIND = {}
for _k, _alts in _SECTIONS:
    for _a in _alts.split("|"):
        _SEC_KIND[_a] = _k
_SEC_RE = re.compile(r"(?:^|(?<=\s))(" + "|".join(a for _, a in _SECTIONS) + r")\s*:\s+", re.I)
_SEC_BARE = re.compile(r"(?:^|(?<=[.!?)\]]\s))(" + "|".join(a for _, a in _SECTIONS) + r")\s+(?=[A-Z0-9(])")


def _sec_kind(label: str) -> str:
    l = label.lower()
    if l in _SEC_KIND:
        return _SEC_KIND[l]
    for _k, _alts in _SECTIONS:
        if re.fullmatch(_alts, l):
            return _k
    return "problem"


def sections(abstract: str) -> list[tuple[str, str]] | None:
    """Split a structured abstract ("Background: … Methods: … Findings: …") into (kind, text) parts.
    OpenAlex abstracts lose the colons ("Background Heat … Methods We …"); those count only when the abstract starts
    with a label and has at least three of them."""
    t = re.sub(r"\s+", " ", (abstract or "").strip())
    for rx, need in ((_SEC_RE, 2), (_SEC_BARE, 3)):
        ms = list(rx.finditer(t))
        if len(ms) >= need and ms[0].start() <= 2:
            out = []
            for i, m in enumerate(ms):
                body = t[m.end():ms[i + 1].start() if i + 1 < len(ms) else len(t)].strip()
                if body:
                    out.append((_sec_kind(m.group(1)), body))
            if len({k for k, _ in out}) >= 2:
                return out
    return None


def _score(s: str, rules) -> int:
    return sum(w for rx, w in rules if rx.search(s))


def _tidy(s: str) -> str:
    s = re.sub(r"^(?:however|moreover|furthermore|additionally|in addition|notably|specifically|importantly|finally),\s*", "", s, flags=re.I)
    s = re.sub(r"^(?:here,?\s+|in this (?:paper|work|study|letter),?\s+)", "", s, flags=re.I)
    return s[:1].upper() + s[1:] if s else s


def _name(title: str, method: str) -> str:
    m = re.match(r"^\s*([^:]{2,40}?)\s*:\s+\S", title or "")
    if m and len(m.group(1).split()) <= 4 and not re.search(r"\b(?:towards?|on|how|why|when|what|beyond|rethinking)\b", m.group(1), re.I):
        cand = m.group(1).strip()
        # an acronym or CamelCase prefix (ChinaHEART, MCC) is a name; a topic phrase before the colon is not
        if " " not in cand and re.search(r"[A-Z].*[A-Z]|\d", cand[1:] if len(cand) > 1 else ""):
            return cand
    m = re.search(r"\b(?:called|named|dubbed|termed)\s+([A-Z][\w\-+.²³]*[A-Za-z0-9+])", method or "")
    if m:
        return m.group(1)
    m = re.search(r"\b(?:propose|introduce|present)s?\s+([A-Z][a-z]*[A-Z][\w\-+]*|[A-Z]{2,}[\w\-+]*)\b", method or "")
    return m.group(1) if m else ""


def _kinds(title: str, abstract: str) -> list[str]:
    """Study design, read from the title first and then the abstract (at most three tags)."""
    t, a = (title or "").lower(), (abstract or "").lower()
    both = t + " " + a
    k = []
    if re.search(r"meta[- ]analys", t):
        k.append("Meta 分析")
    elif re.search(r"\b(?:systematic review|scoping review|umbrella review)\b", t):
        k.append("系统综述")
    elif re.search(r"\b(?:review|overview|perspective|commentary|viewpoint)\b", t):
        k.append("综述")
    for rx, label in ((r"case[- ]crossover", "病例交叉"), (r"time[- ]series", "时间序列"),
                      (r"mendelian randomi[sz]ation", "孟德尔随机化"), (r"\bcohort\b", "队列研究"),
                      (r"cross[- ]sectional", "横断面"), (r"randomi[sz]ed (?:controlled|crossover|trial)", "随机试验"),
                      (r"difference[- ]in[- ]differences|quasi[- ]experiment|natural experiment", "准实验")):
        if re.search(rx, both):
            k.append(label)
    if re.search(r"multi[- ](?:country|city|location|centre|center)|\b(?:\d{2,}|several|multiple) (?:countries|cities)\b", both):
        k.append("多国/多城市")
    if re.search(r"\b(?:projection|projected|future climate|scenarios?\b.{0,40}\b(?:ssp|rcp))", both):
        k.append("未来预估")
    if re.search(r"\b(?:distributed lag|statistical (?:method|framework|approach)|novel (?:method|model|framework))\b", t):
        k.append("方法学")
    return k[:3]


def _structured(secs: list[tuple[str, str]]) -> tuple[list[str], dict[str, int]]:
    sents: list[str] = []
    kinds: list[str] = []
    for k, body in secs:
        if k == "drop":
            continue
        for x in sentences(body):
            sents.append(x)
            kinds.append(k)
    idx = lambda k: [i for i, kk in enumerate(kinds) if kk == k]
    roles: dict[str, int] = {}
    p, m, r, c = idx("problem"), idx("method"), idx("result"), idx("conclusion")
    if p:   # the aim / knowledge gap; the last background sentence when nothing stands out
        roles["problem"] = max(p, key=lambda i: (_score(sents[i], _PROBLEM), i))
    if m:
        roles["method"] = max(m, key=lambda i: (_score(sents[i], _METHOD), -i))
    if r:
        roles["result"] = max(r, key=lambda i: (_score(sents[i], _RESULT), -i))
    elif c:
        roles["result"] = c[0]
    return sents, roles


def analyze(title: str, abstract: str, comment: str | None = None) -> dict:
    secs = sections(abstract)
    sents = sentences(abstract) if not secs else []
    n = len(sents)
    roles: dict[str, int] = {}
    if secs:
        sents, roles = _structured(secs)
        n = 0
    if n:
        ms = [_score(s, _METHOD) for s in sents]
        mi = max(range(n), key=lambda i: (ms[i], -i)) if max(ms) > 0 else min(1, n - 1)
        roles["method"] = mi
        if mi > 0:
            ps = [_score(s, _PROBLEM) + (1 if i == mi - 1 else 0) for i, s in enumerate(sents[:mi])]
            roles["problem"] = max(range(mi), key=lambda i: (ps[i], i))
        after = list(range(mi + 1, n))
        if after:
            rs = {i: _score(sents[i], _RESULT) + (i - mi) * 0.1 - (20 if _AVAIL.search(sents[i]) else 0) for i in after}
            best = max(after, key=lambda i: rs[i])
            if rs[best] >= 2:
                roles["result"] = best
            else:
                tail = [i for i in after if not _AVAIL.search(sents[i])]
                if tail:
                    roles["result"] = tail[-1]
        elif n >= 2 and "problem" not in roles:
            roles["result"] = n - 1
    blob = f"{abstract or ''} {comment or ''}"
    code_soon = bool(re.search(r"\b(?:code|models?|data)\b.{0,40}\b(?:will be|to be)\b.{0,30}\b(?:released|available|open)", blob, re.I))
    code, project = [], []
    for u in _URL.findall(blob):
        u = u.rstrip(".")
        if u in code or u in project:
            continue
        (code if any(h in u for h in _CODE_HOSTS) else project).append(u)
    pages = re.search(r"(\d+)\s*pages", comment or "", re.I)
    figs = re.search(r"(\d+)\s*figures", comment or "", re.I)
    method = sents[roles["method"]] if "method" in roles else ""
    return {
        "title": clean(title),
        "problem": _tidy(sents[roles["problem"]]) if "problem" in roles else "",
        "method": _tidy(method),
        "result": _tidy(sents[roles["result"]]) if "result" in roles else "",
        "roles": {k: v for k, v in roles.items()},   # sentence indices, for colouring the full abstract
        "sents": sents,
        "name": _name(title, method),
        "kinds": _kinds(title, abstract),
        "code": code[:2],
        "project": project[:2],
        "code_soon": code_soon and not code,
        "pages": int(pages.group(1)) if pages else None,
        "figures": int(figs.group(1)) if figs else None,
    }

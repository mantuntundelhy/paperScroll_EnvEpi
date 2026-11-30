# 环境流行病学版：数据从哪来、怎么改

这个版本不再同步 arXiv，改为刷环境流行病学的期刊论文。

## 论文来源

| 来源 | 内容 | 代码 |
|---|---|---|
| OpenAlex | 两路论文：① **关注作者**（按 OpenAlex 作者 ID）的全部期刊论文 / 综述；② **领域论文**：主要主题属于环境健康（空气质量与健康、气候变化与健康、绿地、噪声、体温调节、内分泌干扰物、重金属、室内空气、流行病学统计方法等），并且发表在精选的约 60 种高质量期刊上 | `server/paperscroll/envepi.py` |
| PubMed / Europe PMC | OpenAlex 缺摘要或摘要太短时，补上原版摘要（保留 Background / Methods / Findings 等结构标签） | `server/paperscroll/europepmc.py` |
| PubMed Central | 开放获取论文的第一张图，作为卡片配图；不在 PMC 的论文尝试用开放 PDF 首页，拿不到就不显示图 | `server/paperscroll/figures.py` |
| OpenAlex | 每周更新一次引用数 | `server/paperscroll/openalex.py` |

默认保留最近两年（设置 → 论文库 → 保留最近，可选 180 天到 5 年）。同步时间不变（每天 12:35 / 23:30），每次回看 60 天，
因为期刊论文进 OpenAlex 往往比出版日期晚。

没有摘要的条目（主要是 *Environmental Epidemiology* 上的 ISEE 会议摘要，以及 Lancet / Nature 的评论和通信）留在库里，但不会推荐。

## 改关注作者、期刊、主题

- **关注作者**：设置 → 论文库 →「查找并关注」，输入英文名，在候选档案里勾选属于这个人的（OpenAlex 常把一个人拆成几个档案，看机构和研究主题判断），点 × 取消关注。
- **期刊和主题**：编辑 `server/paperscroll/envepi_sources.json`（默认清单）。从设置里改过作者之后，生效的是 `data/sources.json`，要改期刊或主题就改这个文件。
  - `journals`：OpenAlex 期刊（source）ID 和名称；
  - `topics`：OpenAlex 主题 ID、英文名和中文名（卡片左上角显示中文名）；
  - `epi_only_topics`：这些主题里实验毒理研究很多，非关注作者的论文必须在标题或摘要里出现人群研究用语（cohort、participants、mortality、association 等）才收录。

  改完后点「立即同步」：来源变化会自动重新拉取整个时间窗，不再符合条件的论文会被清理（喜欢、收藏、写过笔记的保留）。

## 卡片

- 「问题 / 方法 / 结果」：结构化摘要直接按 Background / Methods / Findings(Results) 段落取句；非结构化摘要按流行病学提示词挑句（研究目的、研究设计、效应值和 95% CI）。
- 标题上方的标签是研究设计：Meta 分析、系统综述、队列研究、时间序列、病例交叉、横断面、孟德尔随机化、准实验、多国/多城市、未来预估、方法学。
- 关注作者在作者行里用红色标出，「为何推荐」会写明是哪位关注作者。
- 精读页的链接：期刊页面（DOI）、PMC 全文（免费时）、PDF（开放获取时）、PubMed、OpenAlex。

## OpenAlex API key

论文采集靠 OpenAlex。没有 key 时，同一 IP 每天共享 0.1 美元的免费额度，很容易用完；免费申请的个人 key 每天 1 美元（约 1 万次请求），
一次完整采集只要几十次请求。key 保存在 `data/config.json`（已被 git 忽略）。

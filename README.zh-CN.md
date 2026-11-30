<p align="center">
  <img src="docs/images/logo.png" width="96" alt="PaperScroll">
</p>

<h1 align="center">PaperScroll · 环境流行病学版</h1>

<p align="center">
  <b>像刷短视频一样刷环境流行病学论文：部署在自己电脑上、在手机上读的私人论文流。</b><br>
  一屏一篇 · 背景 / 方法 / 结果一眼看懂 · 关注领域大牛的新作 · 越刷越懂你
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="docs/envepi.md">数据来源与修改方法</a> ·
  <a href="docs/server.md">服务端部署</a> ·
  <a href="docs/android.md">安卓 App</a> ·
  <a href="docs/ios.md">iPhone / iPad</a>
</p>

<p align="center">
  <img src="docs/images/feed.jpg" width="820" alt="手机上的三张卡片：Gasparrini、Bell、Schwartz 的新论文">
</p>

---

## 这是什么

环境流行病学的新论文散落在几十种期刊上，每周都有几百篇：高温与死亡、PM2.5 与心血管病、野火烟雾、气候变化归因、绿地和噪声……
光是盯住几位领域大牛的新作、再扫一遍顶刊目录，就要花不少时间。

PaperScroll 环境流行病学版把这些论文变成一个可以上下滑的信息流。每张卡片给出论文的关键配图，以及从摘要原文里挑出的
**问题、方法、结果**三句话；结构化摘要直接按 Background / Methods / Findings 分段取句。几秒钟就能判断一篇值不值得细读。
你的喜欢、收藏和跳过会悄悄调整之后推给你的内容。

所有东西都跑在你自己的电脑上：不需要注册账号、不依赖云服务、也不用付大模型的钱。论文元数据来自 OpenAlex，摘要来自
PubMed / Europe PMC，配图来自 PubMed Central，向量在本地 CPU 上计算。手机在同一个 Wi-Fi 下直接连电脑，在外面通过
[Tailscale](https://tailscale.com) 私有网络连。

<p align="center">
  <img src="docs/images/desktop.jpg" width="820" alt="电脑上的双栏版式：左边关键配图，右边问题、方法、结果">
</p>

## 论文从哪来

两路来源合在一起，默认保留最近两年，每天自动更新：

**① 关注作者**：下面这些学者的全部期刊论文和综述，按 OpenAlex 作者档案收录（已按机构和研究主题核对过，同名的其他人不会混进来）。
卡片上会用红色标出关注作者，「为何推荐」写明是谁。

| | |
|---|---|
| 核心关注 | Antonio Gasparrini (LSHTM) · Yuming Guo (Monash) · Haidong Kan (复旦) · Hualiang Lin (中山大学) |
| 温度、气候与健康 | Ben Armstrong (LSHTM) · Ana M. Vicedo-Cabrera (Bern) · Masahiro Hashizume (东京大学) · Ho Kim (首尔大学) · Aurelio Tobías (IDAEA-CSIC) · Kristie L. Ebi (华盛顿大学) · Shilu Tong (QUT / 上海交大) · Joan Ballester (ISGlobal) · Rachel Lowe (BSC) · Cunrui Huang (清华) · Wenjia Cai (清华) |
| 空气污染与健康 | Michelle L. Bell (Yale) · Joel Schwartz (Harvard) · Francesca Dominici (Harvard) · Antonella Zanobetti (Harvard) · Francine Laden (Harvard) · Michael Brauer (UBC / IHME) · Bert Brunekreef (Utrecht) · Gerard Hoek (Utrecht) · Annette Peters (Helmholtz Munich) · Jonathan M. Samet (Colorado) · Aaron J. Cohen (HEI) · Kai Chen (Yale) · Renjie Chen (复旦) · Xia Meng (复旦) · Shanshan Li (Monash) · Tiantian Li (中国疾控中心) |
| 建成环境 | Mark J. Nieuwenhuijsen (ISGlobal) |

在「设置 → 论文库」里可以按英文名查找并关注更多作者，或者取消关注。

**② 领域论文**：OpenAlex 主题属于环境健康，并且发表在 64 种高质量期刊上的论文。

- 主题：空气质量与健康、气候变化与健康、城市绿地与健康、环境与认知老化、体温调节与生理反应、噪声与健康、室内空气、
  内分泌干扰物、重金属暴露、流行病学统计方法。后三类里实验毒理研究很多，只保留人群研究。
- 期刊：Lancet 系列（含 Planetary Health、Public Health、Regional Health）、NEJM、JAMA 系列、BMJ、Nature 系列（含 Medicine、
  Climate Change、Sustainability、Health、Communications）、Science / Science Advances、PNAS、Environmental Health Perspectives、
  Environment International、Environmental Science & Technology、Epidemiology、American / International / European Journal of
  Epidemiology、JESEE、Environmental Research、Science of the Total Environment、Environmental Pollution，以及心血管、呼吸方向的主要期刊。
  完整清单见 [`server/paperscroll/envepi_sources.json`](server/paperscroll/envepi_sources.json)。

改作者、期刊或主题的方法见 [docs/envepi.md](docs/envepi.md)。

## 功能

**阅读**
- 一屏一篇，上下滑（电脑上用滚轮或 ↑↓ 键）；下拉或点 ↻ 换一批。
- 「问题 / 方法 / 结果」三段：结构化摘要按段落取句，非结构化摘要按研究目的、研究设计、效应值（RR / OR / HR、95% CI）挑句。
  都是原文，不改写、不编造；百分比等数字高亮。
- 标题上方是研究设计标签：队列研究、时间序列、病例交叉、横断面、Meta 分析、系统综述、孟德尔随机化、准实验、多国/多城市、未来预估、方法学。
- 开放获取论文显示 PubMed Central 全文里的第一张图；没有的话尝试开放 PDF 的首页。点图全屏放大。
- 期刊印章、发表日期、引用数（OpenAlex，每周更新）、第一作者和机构。
- 「精读」：完整摘要按句子作用着色，附期刊页面（DOI）、PMC 免费全文、PDF、PubMed、OpenAlex 链接。
- 按需翻译（DeepL，免费 key 即可）：整篇、精读或只翻选中的文字。
- 纸面 / 夜读主题，字号可调；信息量三档：精简、标准、详读。电脑上是双栏版式，手机和平板竖屏是单栏卡片。

**推荐**
- 第一次打开选你关心的方向（高温/寒冷、空气污染、野火烟雾、气候变化归因与预估、极端天气、绿地/噪声、化学暴露、方法学、
  多国协作），再点几个建议的研究课题，或者自己写一句英文，就能开始刷。
- 按语义相似度（多语言 MiniLM 向量）、关键词匹配（SQLite FTS5 / BM25）、新鲜度和引用数综合排序。
- 会学习：喜欢、收藏、笔记、看图、精读、点链接会多推相似的，「不想看」和秒划走会少推；识别你的多个兴趣分别推荐。
- 四个旋钮：时间、主题贴合度、成色、新鲜感；不时插入「邻近领域」卡片，避免信息茧房。

**收藏与导出**
- 书房：喜欢 / 收藏 / 笔记 / 不感兴趣分栏，支持写旁注。
- 导出 BibTeX（`@article`，含 journal、DOI、PMID）、Markdown、CSV、JSON，可直接导入 Zotero / EndNote。
- 喜欢、收藏、写过笔记的论文永不清理。

**手机**
- 安卓 App（扫码配对）；iPhone / iPad 用 Safari「添加到主屏幕」，全屏使用。界面都从你的电脑加载，所以原版 PaperScroll 的
  安卓 App 也能直接连这个版本。
- 同一个 Wi-Fi 直接用；在外面用 Tailscale。只有配对过的设备能访问。

## 快速开始

### 1. 电脑：从源码运行

需要 [uv](https://docs.astral.sh/uv/getting-started/installation/)（它会自动装好 Python 3.12 和所有依赖），macOS、Linux、Windows 都可以。

```bash
git clone https://github.com/mantuntundelhy/paperScroll_EnvEpi.git
cd paperScroll_EnvEpi
./start.sh            # macOS / Linux；Python、依赖、数据库都放在这个文件夹里
```

Windows 用 PowerShell：

```powershell
cd paperScroll_EnvEpi\server
uv sync
uv run python run.py
```

终端会打印一个带访问令牌的地址 `http://127.0.0.1:8765/?t=…`，用浏览器打开。

### 2. 第一次打开

1. 引导页选方向、写课题，点「开始刷」，后台就开始拉论文。
2. 到「设置 → 论文库」填 **OpenAlex API key** 并保存（[免费申请](https://openalex.org/settings/api)）。
   不填也能用，但同一网络下所有人共享每天 0.1 美元的免费额度，很容易用完；有 key 每天 1 美元，一次完整采集只用几十次请求。
3. 第一次建库：拉取约 6000 篇论文 2–3 分钟，下载向量模型（约 120 MB）并计算向量几分钟，然后到 PubMed 补摘要
   （取决于网络，可能 10–30 分钟）。期间可以正常刷。

之后每天 12:35 和 23:30 自动同步（电脑要开着）。想让它开机自启、常驻后台，见 [docs/server.md](docs/server.md#run-it-in-the-background)。

国内网络：OpenAlex 通常可以直连；PubMed / Europe PMC 可能比较慢，但只影响补摘要的速度；Hugging Face 连不上时会自动改用
hf-mirror.com 下载模型。

### 3. 手机：扫码配对

电脑上打开「设置 → 手机连接」，会显示一个二维码和一个 6 位配对码。

- **安卓**：用相机或浏览器扫二维码；没装 App 的话页面会提供下载（[原版 Releases](https://github.com/yanggoumao2/paperscroll/releases/latest)
  的 APK 就可以），装好后回到这一页点「用 App 打开」。
- **iPhone / iPad**：用系统相机扫码，在 **Safari** 里打开，点「开始使用」，再点「分享 → 添加到主屏幕」。

详见 [docs/android.md](docs/android.md)、[docs/ios.md](docs/ios.md)。

### 4. 在外面也能用（可选）

在「设置 → 手机连接 → 在外面也能用」里按步骤安装 [Tailscale](https://tailscale.com)、登录、开启外网访问，手机也装
Tailscale 并登录同一个账号，再扫一次二维码。Tailscale 免费，在你自己的设备之间建一条加密通道，不会把电脑暴露到公网。
详见 [docs/server.md](docs/server.md#reach-it-from-your-phone)。

## 配置

大部分设置在「设置」页：研究课题和关键词、四个推荐旋钮、主题、字号、信息量、关注作者、保留天数（180 天到 5 年）、
OpenAlex / DeepL key、重置推荐系统。

| 文件 | 内容 |
|---|---|
| `data/config.json` | 端口、同步时间、保留天数、API key、访问令牌（已被 git 忽略） |
| `data/sources.json` | 在设置里改过关注作者后生成，此后以它为准 |
| `server/paperscroll/envepi_sources.json` | 默认的关注作者、主题、期刊清单 |
| `data/paperscroll.db` | 论文、向量、全文索引、你的喜欢 / 收藏 / 笔记 |

备份 `data/paperscroll.db` 和 `data/config.json` 就能保留整个论文库。其余选项和环境变量见 [docs/configuration.md](docs/configuration.md)。

## 和原版 PaperScroll 的区别

| | 原版 | 环境流行病学版 |
|---|---|---|
| 论文来源 | arXiv 类目 | OpenAlex：关注作者 + 环境健康主题 × 高质量期刊 |
| 摘要 | arXiv | OpenAlex，缺失或过短时用 PubMed / Europe PMC 原版（保留结构标签） |
| 配图 | arXiv HTML 版第一张图 / PDF 首页 | PMC 开放全文第一张图 / 开放 PDF 首页 |
| 三句话提取 | 面向 CS 论文（we propose / outperforms…） | 按结构化摘要分段；流行病学用语（aimed to / case-crossover / 95% CI…） |
| 论文类型标签 | 基准、数据集、真机、理论… | 研究设计：队列、时间序列、病例交叉、Meta 分析… |
| 设置 | arXiv 类目选择器 | 关注作者（OpenAlex 查找、勾选同一人的多个档案） |
| 默认保留 | 90 天 | 2 年 |
| 导出 | arXiv `@misc` | 期刊 `@article`（DOI、PMID） |

## 已知限制

- 只有 PMC 开放获取的论文有关键配图；大多数出版社的 PDF 不允许直接下载，这些论文只显示文字。
- 没有摘要的条目不会推荐，主要是 *Environmental Epidemiology* 上的 ISEE 会议摘要，以及 Lancet / Nature 的评论和通信。
- 关注作者的全部论文都会收录，包括他们偏离环境健康的合作论文；推荐排序会把和你课题不相关的往后放。
- 桌面安装包和安卓 App 的构建脚本（`desktop/`、`app/`）沿用原版，没有针对本版本重新构建和测试。

## 隐私与安全

- 你的课题、阅读记录和笔记只存在你自己的电脑上。对外请求只发往 OpenAlex、PubMed / Europe PMC 和 PubMed Central，
  内容只有作者 / 期刊 / 主题编号和论文的 DOI、PMID。
- 只有和电脑**配对过**的设备才能访问（扫码或 6 位配对码，配对码 10 分钟有效、最多试 5 次）。不要把端口直接暴露到公网，
  在外面请用 Tailscale。详见 [docs/server.md](docs/server.md#security)。

## 致谢

本项目改编自杨昆谕（Kunyu Yang）的 [PaperScroll](https://github.com/yanggoumao2/paperscroll)（MIT 许可证）。

## 许可证

[MIT](LICENSE) © 2026 Kunyu Yang（PaperScroll 原版）、mantuntundelhy（环境流行病学版）。论文元数据、摘要和图片版权归原作者和出版方所有；本软件只在本地缓存，供个人阅读。

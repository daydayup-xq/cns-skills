<div align="center">

<img src="./assets/banner_zh.png" alt="CNS Skills — 把上限留给 AI，只把下限锁死。" width="100%" />

<br />

**把上限留给 AI，只把下限锁死。** 四套极简科研 Skill，覆盖实验、顶刊制图与论文写作。

[English](./README.md) · [简体中文](./README.zh-CN.md) · [🤝 赞助伙伴](#-赞助伙伴) · [♡ 支持作者](#-支持作者)

[![Status: Beta](https://img.shields.io/badge/Status-Beta-orange.svg)](#项目状态)
[![License: PolyForm Noncommercial](https://img.shields.io/badge/License-PolyForm%20Noncommercial-8A2BE2.svg)](./LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![支持代理](https://img.shields.io/badge/Agents-Claude%20Code%20%7C%20Codex%20%7C%20Antigravity%20%7C%20Cursor-2A8C6E.svg)](#快速开始)

<br />

<a href="#figure-1-实际出图效果展示cns-figure-skill-mode-1">
  <img src="./examples/fig1_showcase/hero_banner.png" alt="CNS Figure Skill 跨学科 Figure 1 实测效果" width="100%" />
</a>

<sub><code>cns-figure-skill</code> 零上下文生成的跨学科 Figure 1 与 Mode 2 结果大图实测效果（绘图模型：<code>gemini-4-neon-high</code> / <code>gemini-helium-high</code>；局部视觉元素由 Antigravity <code>image-generator</code> 生成；覆盖分子生物学 <em>Nature</em> · 临床肿瘤 <em>Cell</em> · 地球与气候 <em>Science</em> · 材料/AI4Science <em>Nature</em> · 顶会 <em>NeurIPS</em> / <em>ICLR</em>）——严格物理栏宽、矢量 PDF/SVG/PNG 与静默无损 PPTX。<a href="#figure-1-实际出图效果展示cns-figure-skill-mode-1"><strong>查看全部 12 组 Mode 1 Fig. 1 案例 ↓</strong></a> · <a href="#实验结果大图与跨图配色连续性展示cns-figure-skill-mode-2"><strong>查看 Mode 2 结果大图与跨图配色连续性 ↓</strong></a></sub>

</div>

> **Beta 阶段。** 四套技能均处于 pre-1.0 的持续加固期，接口、CLI 参数与文件布局仍可能随版本变化。如需用于生产环境，请固定 commit 或 tag。

---

## 🤝 赞助伙伴

感谢以下赞助伙伴为 **CNS Skills** 与 **CNS 顶刊论文主图灵感画廊** 的开源维护与科研效率生态提供支持。点击横幅或链接即可访问，完整说明可展开查看。

<table>
  <tr>
    <td width="50%" valign="top">
      <a href="https://xqai.top"><strong>XQAI · AI 会员自助充值中心</strong></a><br>
      <a href="https://xqai.top"><img src="./assets/xqai-banner.svg" alt="XQAI AI 会员自助充值中心 — ChatGPT Plus / Pro" width="430"></a><br>
      <sub>ChatGPT Plus / Pro 24 小时自助充值 · 无需密码｜<a href="https://xqai.top"><strong>访问 xqai.top ↗</strong></a></sub>
      <details>
        <summary><sub>详细介绍与使用说明</sub></summary>
        <p>感谢 <strong>XQAI (https://xqai.top)</strong> 对本项目的赞助支持！</p>
        <ul>
          <li><strong>安全自助充值，告别代充风险</strong>：全程官方卡密自助操作，<b>无需向第三方提供账号密码</b>，避免手工代充导致的封号与隐私风险。</li>
          <li><strong>24 小时全自动开通/续费</strong>：支持 ChatGPT Plus 与 ChatGPT Pro 会员自助充值，实验迭代、绘图与论文投稿冲刺随时可用。</li>
          <li><strong>CNS Skills 高效搭档</strong>：可直接配合 Codex 或 ChatGPT Plus / Pro 驱动 <code>$cns-research-skill</code>、<code>$cns-figure-skill</code>、<code>$cns-writing-skill</code> 与 <code>$cns-evolve-skill</code>，打通实验、制图、写作与技能进化全链路。</li>
        </ul>
        <a href="https://xqai.top">立即访问 XQAI 自助充值中心 ↗</a>
      </details>
    </td>
    <td width="50%" valign="top">
      <a href="#-支持作者"><strong>💖 虚位以待 · 成为赞助伙伴</strong></a><br><br>
      <sub>欢迎科研 AI 工具、云计算、API 平台及学术社区联系赞助或资源支持，共同维持 CNS Skills 与开源顶刊图库持续免费开放与迭代。</sub><br><br>
      <sub>👉 <a href="#-支持作者">请作者喝杯咖啡 ☕</a> · <a href="https://daydayup-xq.github.io/cns-paper-figure-gallery/support.html">支持与赞助页面 ↗</a></sub>
    </td>
  </tr>
</table>

<sub>赞助伙伴介绍由合作方提供，服务详情、价格与可用性以伙伴官网实时页面为准。</sub>

---

## 问题出在哪里

今天的顶级模型已经能写出不错的实验脚本、绘图代码和学术段落。真正容易出问题的是**长周期下的连续性与纪律性**：项目变大后，规范脚本被 `train_v2` 副本和孤儿 CSV 淹没；创新退化成不断叠加辅助 Loss 并用生造词包装；无头服务器静默回退到丑陋字体；同一个数字在代码、图表与正文之间悄悄漂移；初稿则逐渐滑向套路化的“AI 腔”。

**CNS Skills** 是面向这些失效模式的一套小而克制的补丁——名字取自 *Cell*、*Nature*、*Science*，但适用于任何科学与工程领域。它不重教模型已经会的东西，只锁住那些会悄悄崩坏的不变量，把科学判断留给模型与作者本人。

---

## 为什么会有这套设计

我们试用过的大多数科研 Agent Skill 都**太重了**。只想改一段话，却要先走完多阶段仪式；几十条强制规则、状态文件和检查清单，在任何真正的工作开始之前就先吃掉了上下文；交接被固化成流程，脚手架常常比研究本身更碍事。模型越强，这种框架越像是需要你去“操作”的东西，而不是拿来“用”的工具。

这套 Skill 是对这种重量的刻意反叛。正常使用时，它应该几乎不可见；只在即将犯下某个具体错误的瞬间，才让你感觉到它的存在。因此这里每一个设计选择都偏向减法：给失效点打补丁，而不是重教模型；把连续性放在磁盘上，而不是放进仪式里；只对脆弱不变量设卡；删掉不再值得保留的规则。

我们宁愿交付四个能融进工作流、用完即忘的小 Skill，也不想要一个需要你花精力去管理的大框架。

---

## 设计理念

### 1. 给失效点打补丁，而不是给研究者立规矩
真实科研从来不是线性流水线。当你明确知道要哪张图、或只想把某一段话收紧，Skill 会直接上手，不弹问卷、不走仪式。只有当你面对一堆零散实验、准备重大转向、或要从零搭建论文时，结构才出现——而且只为真正需要它的地方服务。

### 2. 磁盘才是真源，而不是聊天窗口
实验在算力服务器上跨 Session、跨 Agent 推进，图表与论文稍后在本地完成。每套 Skill 都能 100% 独立使用，并各自把一小份持久产物写到磁盘：`cns-research-skill` 将核验过的 `Source_Data/` 与溯源交给 `cns-figure-skill`，后者再沉淀 4 段式 `FigX/README.md` 交给 `cns-writing-skill`。连续性可以跨越上下文清空、模型切换与不同 Agent，而且不强制任何交接仪式。

### 3. 机器薄弱处上约束，模型强大处给自由
死板的模板只会削弱强模型，换个领域就失效。这些 Skill 是精准补丁，不是教程：发散、实验设计与行文交给模型，而真源索引、冻结评测哈希、复杂度红线、物理排版尺寸、字体嵌入、引用完整性与数值可追溯性，则交给确定性工具兜底。

### 4. 复杂度必须自己挣得来
每新增一个 Loss、模块、规则或子图，都要先回答“为什么更简单的方案不够”。研究 Skill 内置 `OVER-PATCHED` 熔断，并要求假设先能讲给高中生听懂，才允许继续堆术语；进化 Skill 对 Harness 自身执行同一逻辑：**删除 > 合并 > 移动 > 新增**，任何新增都必须经过真实使用的影子试用才能留下。

### 5. 交付之前，先借一双陌生的眼睛
重大研究转向、组合主图与成段初稿，都会在剥离上下文后接受零背景审查——高中生直觉、奥卡姆式反堆叠、3 秒视觉清晰度与期刊编辑级严谨度。问题在你被迫自己发现之前，就已经浮出水面。

---

## 架构

```
 cns-research-skill            cns-figure-skill            cns-writing-skill
 ──────────────────            ────────────────────────            ─────────────────
 实验、谱系、真源       ──▶    图表、Source_Data/          ──▶     论文、引用、活蓝图
 .cns/ 状态与快照              FigX/README.md 交接说明
          ▲
          │  审计、剪枝、进化已安装的 Skill
 ┌────────┴─────────┐
 │ cns-evolve-skill │
 └──────────────────┘
```

每一条箭头都是磁盘上的普通文件，而不是隐藏的会话状态。你可以只用其中一个，也可以四套全用；整套系统会自然退化到当前真正需要的程度。

---

## 四套核心技能

| Skill | 职责 | 状态 |
|---|---|---|
| **`cns-research-skill`** | 面向长程 AI/ML 实验的研究 Harness：白名单真源索引（`.cns/TRUTH_MAP.json` + `.rgignore`）、`src/`+`base_src/`+`scratch/` 防堆积布局、默认 `uv` 环境、北极星主旨与阶段重心、杂乱老项目接管、反叠 Loss 的高中生直觉发散、异步启动锁快照、`compare` 防泄露审计、有界快照池 + `restore`、Top-3 Frontier、停滞检测与下游作图交接。 | `v1.1.0-beta` |
| **`cns-figure-skill`** | 覆盖全篇论文所有图表的统一制图套件，通过 Step 0 清晰分流 **Mode 1（Fig. 1 概念/机制/架构主图）**（按目标期刊/会议自动路由对标参考：默认对标三大正刊、自动匹配 CNS 画廊收录期刊、未收录会议/期刊自动联网找近期范例；跨学科前端 HTML/CSS/SVG 矢量总装、零 Type 3 字体与印刷审计、可选无文字透明图标与静默无损 `svgBlip` `.pptx` / 1:1 原生复刻）与 **Mode 2（数据驱动结果大图 `Fig. 2–N`）**（精确毫米 Matplotlib、可选复合图密度预算、透明语义符号与任务原生微示意图），共用锁定色板与 4 段式写作交接。 | `v2.5.0-beta` |
| **`cns-writing-skill`** | 校准目标期刊近年的真实叙事习惯，维护单一活蓝图，干净地核查引用与数值，并执行双视角盲审。 | `v2.3.0-beta` |
| **`cns-evolve-skill`** | 面向任意本地 Skill 的正则化自进化元技能（Google *RRSI* + Anthropic 减法 + *Darwin* 平局归短棘轮）：3 层作用域防火墙防止单请求过拟合、主动剪除无用堆积模块（`Prune Set B_t`）、14 天真实验证影子试用、离线 dream 巩固，以及脱敏后经人工批准才提交的上游 GitHub Issue 草稿。 | `v1.1.0-beta` |

---

## 向高水平论文的图学习

图是论文的第一印象——读者还没读摘要，就已经先看到了版式、层级与视觉焦点。**[CNS Paper Figure Gallery](https://daydayup-xq.github.io/cns-paper-figure-gallery/)** 是一个持续更新的配套灵感库，收录 *Cell*、*Nature*、*Science* 正刊及核心子刊的主图（Fig. 1 / 图形摘要）与实验结果大图（Fig. 2–6），支持按视觉范式、色系、学科方向与期刊级别检索，保留完整 DOI 来源，并可导出 AI 绘图配色。

设计组合图之前，先去逛一逛：观察高水平论文如何建立层级、选择主视觉面板、克制用色、控制面板数量。然后让 `cns-figure-skill` 复现的是这套**方法论**——而不是某篇论文的具体内容。

---

## Figure 1 实际出图效果展示（`cns-figure-skill` Mode 1）

下方所有案例均由**零上下文子代理**直接按 `cns-figure-skill` 端到端生成（前端 HTML/CSS/SVG + 内置 TrueType Helvetica 同度量字体 + 确定性 SVG/PDF 印刷审计——**零瞎编数据**、严格物理栏宽）。

- **所用模型说明**：案例 **1–4** 与 **6–9** 由 **`gemini-4-neon-high`** 编写前端 HTML/SVG 代码绘制；案例 **5** 与 **10–12**（以及下方全部 Mode 2 结果图案例）由 **`gemini-helium-high`** 编写绘制；案例 **5**、**8** 与 **10** 中内嵌的局部无文字透明视觉元素由 Antigravity **`image-generator`** 生成后经 `slice_icon_sheet()` 泛洪抠图透明嵌入。

### 一、真实论文原图 vs. `cns-figure-skill` 出图左右对比

> 原论文配图版权归原作者与出版方所有，此处仅作带完整引用的学术效果对照展示。

#### 1. Gated Attention for Large Language Models（*NeurIPS 2025 Best Paper*，[arXiv:2505.06708](https://arxiv.org/abs/2505.06708)）

| 原论文配图（Fig. 1） | `cns-figure-skill` 出图（`gemini-4-neon-high`，零上下文） |
| :---: | :---: |
| ![Gated Attention 原图 Fig 1](./examples/fig1_showcase/01_gated_attn_orig.png) | ![Gated Attention cns-figure-skill 出图](./examples/fig1_showcase/01_gated_attn_ours.png) |

<details>
<summary>查看使用的提示词</summary>

```text
Use $cns-figure-skill to design a publication-grade NeurIPS conference Figure 1 (single direct final draft; choose whatever physical column width, aspect ratio, structural framing, and palette best fit this paper's core insight) for the paper text at paper_text/gated_attn_2505_06708.txt ("Gated Attention for Large Language Models: Non-linearity, Sparsity, and Attention-Sink-Free", NeurIPS 2025 Best Paper).
```

</details>

#### 2. Diffusion Language Models Know the Answer Before Decoding（*ICLR 2026 Oral*，[arXiv:2508.19982](https://arxiv.org/abs/2508.19982)）

同一篇论文下展示正交的 **Visual Language × Compositional Topology** 多样性：将原论文的方法示意图（Fig. 3）与零上下文独立生成的 **V1 开放技术线稿** 和 **V2 范式对照 + 实证混合版** 直接对比。

| 原论文方法图（Fig. 3） | `cns-figure-skill` — V1 开放技术线稿（`gemini-4-neon-high`） | `cns-figure-skill` — V2 范式对照 + 实证混合（`gemini-4-neon-high`） |
| :---: | :---: | :---: |
| ![Prophet 原图 Fig 3](./examples/fig1_showcase/02_dlm_prophet_orig_fig3.png) | ![Prophet V1 出图](./examples/fig1_showcase/02_dlm_prophet_ours_v1.png) | ![Prophet V2 出图](./examples/fig1_showcase/02_dlm_prophet_ours_v2.png) |

<details>
<summary>查看使用的提示词（V1 与 V2）</summary>

```text
# 变体 1（V1 — 开放技术线稿）
Use $cns-figure-skill to design a publication-grade ICLR 2026 Figure 1 (1 direct draft, using Open Technical Linework) for paper_text/2508_19982v5.txt ("Diffusion Language Models Know the Answer Before Decoding", ICLR 2026 Oral).

# 变体 2（V2 — 范式对照 / 实证混合版）
Use $cns-figure-skill to design a publication-grade ICLR 2026 Figure 1 (1 direct draft, using Paradigm Contrast / Hybrid Teaser — using ONLY real verified numbers from the paper text if including data, zero fabrication) for paper_text/2508_19982v5.txt ("Diffusion Language Models Know the Answer Before Decoding", ICLR 2026 Oral).
```

</details>

#### 3. Q-RAG: Long Context Multi-Step Retrieval（*ICLR 2026 Oral*，[arXiv:2511.07328](https://arxiv.org/abs/2511.07328)）

| 原论文配图（Fig. 1） | `cns-figure-skill` 出图（`gemini-4-neon-high`，零上下文） |
| :---: | :---: |
| ![Q-RAG 原图 Fig 1](./examples/fig1_showcase/03_qrag_orig.png) | ![Q-RAG cns-figure-skill 出图](./examples/fig1_showcase/03_qrag_ours.png) |

<details>
<summary>查看使用的提示词</summary>

```text
Use $cns-figure-skill to design a publication-grade ICLR / NeurIPS top-conference Figure 1 (single direct final draft, 170 mm width) for paper_text/qrag_2511_07328_text.txt ("Q-RAG: Long Context Multi-Step Retrieval via Value-Based Embedder Training", ICLR 2026 Oral).
```

</details>

#### 4. Spatially-Grounded Long Video Generation with Self Geometry Forcing（[arXiv:2612.21014](https://arxiv.org/abs/2612.21014)）

*（原论文 Fig. 1 为视频帧效果拼图，此处对照原论文对应的整体架构图 Fig. 2。）*

| 原论文架构图（Fig. 2） | `cns-figure-skill` 出图（`gemini-4-neon-high`，零上下文） |
| :---: | :---: |
| ![Self Geometry Forcing 原图 Fig 2](./examples/fig1_showcase/04_self_geom_orig_fig2.png) | ![Self Geometry Forcing cns-figure-skill 出图](./examples/fig1_showcase/04_self_geom_ours.png) |

<details>
<summary>查看使用的提示词</summary>

```text
Use $cns-figure-skill to design a publication-grade CVPR / ICLR conference Figure 1 (single direct final draft; choose whatever physical column width, aspect ratio, structural framing, and palette best fit this paper's core architecture) for paper_text/2612_21014v1.txt ("Spatially-Grounded Long Video Generation with Self Geometry Forcing").
```

</details>

#### 5. Bridge RNAs Direct Programmable Recombination（*Nature* 2024，[10.1038/s41586-024-07552-4](https://doi.org/10.1038/s41586-024-07552-4)）

*（原 *Nature* Fig. 1 同时包含机制与系统发育/结合实验数据；本次测试刻意仅给纯机制文本以验证**零瞎编数据**约束，并将无文字透明分子图标与精确碱基配对矢量同框混排。）*

| 原论文配图（*Nature* Fig. 1，OA CC-BY） | `cns-figure-skill` 出图（`gemini-helium-high` + `image-generator` 局部图标，183 mm） |
| :---: | :---: |
| ![Bridge RNA 原图 Fig 1](./examples/fig1_showcase/05_bridge_rna_orig.png) | ![Bridge RNA cns-figure-skill 出图](./examples/fig1_showcase/05_bridge_rna_ours.png) |

<details>
<summary>查看使用的提示词</summary>

```text
Use $cns-figure-skill to design a flagship Nature Figure 1 (183 mm double-column, pure conceptual/mechanistic — NO experimental data provided, zero fabrication) for "Bridge RNAs direct programmable recombination of target and donor DNA" (IS110 family recombinase):
1. Natural IS110 mobile element (LE/RE flanking a 2-nt CT core, recombinase + non-coding bridge RNA expressed upon circularization).
2. Bispecific dual-loop Bridge RNA base-pairing: Target-binding loop (TBL: LTG/RTG -> Target LT/RT) and Donor-binding loop (DBL: LDG/RDG -> Donor LD/RD) flanking matching 2-nt cores.
3. Three scarless zero-DSB programmable genome rearrangements: Insertion, Excision, and Inversion.
```

</details>

---

### 二、跨学科零数据概念主图测试（地球科学 · 凝聚态物理 · 神经免疫 · AI 推理）

覆盖 *Science*、*Nature*、*Cell* 与顶会规范的 4 个跨领域纯机制简报测试，严格遵守不伪造任何实验曲线或统计数字。

| 地球与海洋科学（*Science*，180 mm · `gemini-4-neon-high`） | 凝聚态物理（*Nature*，183 mm · `gemini-4-neon-high`） |
| :---: | :---: |
| ![深海生物碳泵](./examples/fig1_showcase/06_earth_science_ours.png) | ![魔角双层石墨烯](./examples/fig1_showcase/07_physics_matbg_ours.png) |

| 神经科学与肠道菌群（*Cell*，174 mm · `gemini-4-neon-high` + `image-generator` 局部图标） | 可验证测试时推理（*NeurIPS/ICML*，170 mm · `gemini-4-neon-high`） |
| :---: | :---: |
| ![肠脑轴迷走神经机制](./examples/fig1_showcase/08_cell_gutbrain_ours.png) | ![LSR-Search 架构图](./examples/fig1_showcase/09_ai_lsr_search_ours.png) |

<details>
<summary>查看 4 个跨学科测试使用的提示词</summary>

```text
# 6. 地球与海洋科学（Science，180 mm）
Use $cns-figure-skill to design a publication-grade Science Figure 1 (180 mm double-column, uppercase bold A, B, C, 1 direct draft — strictly mechanistic/conceptual, zero fabricated numbers) for:
"Deep-Ocean Biological Carbon Pump & Mineral-Ballast Export Under Stratification":
- Surface euphotic zone: phytoplankton fix dissolved CO2 into POC; coccolithophores (CaCO3) and diatoms (opal) provide mineral ballast.
- Twilight zone (100-1000 m): heterotrophic bacteria & zooplankton remineralize unprotected aggregates (shallow DIC recycling), while ballasted aggregates transit fast through the oxycline into the bathypelagic (>1000 m) for centennial-millennial sequestration.
- Warming & stratification perturbation: stronger pycnocline reduces winter nutrient mixing, shifts community to smaller picophytoplankton with less ballast, and shoals remineralization depth.

# 7. 凝聚态物理（Nature，183 mm）
Use $cns-figure-skill to design a Nature Figure 1 (183 mm double-column, lowercase bold a, b, c, pure vector SVG — zero fabricated data) for:
"Magic-Angle Twisted Bilayer Graphene (MATBG): Moire Superlattice, Flat Bands & Dual-Gate Tunable Correlated Phases" covering moire superlattice geometry (theta ~ 1.1 deg, AA/AB/BA domains), Brillouin zone folding into flat bands separated by gaps Delta from remote bands, and the dual-gate hBN/graphite Hall-bar cross-section.

# 8. 神经科学与肠道菌群（Cell，174 mm）
Use $cns-figure-skill to design a Cell Figure 1 (174 mm double-column, uppercase bold A, B, C, embedding text-free transparent RGBA biological icons — zero fabricated data) for:
"Gut-Brain Vagus Nerve Microbiome-Metabolite Axis in Neuroinflammation" covering gut lumen SCFAs/indoles & tight-junction barrier vs. dysbiosis/LPS translocation, dual ascending vagal-afferent and humoral routes to the CNS, and homeostatic vs. reactive microglia states.

# 9. 可验证测试时推理（NeurIPS / ICML，170 mm）
Use $cns-figure-skill to design a NeurIPS/ICML conference Figure 1 (170 mm width, pure editorial vector SVG — zero fabricated benchmarks) for:
"Sparse Latent-Routed Tree Search (LSR-Search) for Verifiable Test-Time Reasoning" depicting problem encoding into latent reasoning state z_t, top-k sparse expert router g(z_t) = Softmax(TopK(W_g z_t)), and iterative tree expansion with step-level process verifier pruning.
```

</details>

---

### 三、V3 科学插画板与自然原色纯矢量案例（Mode 1）

额外 3 组 `gemini-helium-high` 实测案例，重点验证 **AI 原创色板**、**V3 科学插画板**与**主体自然原色**（人体解剖器官、金属催化剂）——零瞎编数据。

#### 10. 地球与气候 — 全球海洋–大气–冰冻圈临界点级联（*Science*，180 mm · V3 科学插画板、AI 原创 `boreal_canopy` · `gemini-helium-high` + `image-generator` 局部元素）

![地球临界点定稿 V3 主图](./examples/fig1_showcase/10_earth_tipping_v3_ours.png)

#### 11–12. 主体自然原色纯矢量科学插画板（`gemini-helium-high`，零位图）

| 11. 生理与代谢 — 肠–肝–脑迷走神经轴（*Nature*，183 mm · 纯矢量 SVG，遵循器官自然配色） | 12. 化学与催化 — Cu–Ag 串联 CO₂ 电催化（*Nature*，183 mm · 纯矢量 SVG，金属 Cu/Ag 配色与定性能垒示意） |
| :---: | :---: |
| ![肠肝脑迷走神经轴](./examples/fig1_showcase/11_anatomy_gut_liver_brain_ours.png) | ![Cu-Ag 串联电催化](./examples/fig1_showcase/12_electrocatalysis_cu_ag_ours.png) |

<details>
<summary>查看案例 10–12 使用的提示词</summary>

```text
# 10. 地球临界点级联（Science，180 mm — 双方案探索门控）
Use $cns-figure-skill to explore 2 distinct conceptual Figure 1 variants for Science (180 mm double-column, pure conceptual — zero fabricated numbers):
"Global Ocean-Atmosphere-Cryosphere Tipping Cascade under Arctic Sea-Ice Loss":
(1) Arctic sea-ice albedo retreat & Greenland meltwater freshening, (2) AMOC weakening meridional overturning transect, (3) southward ITCZ shift, and (4) Amazon canopy dieback/fire carbon feedback closing back to Arctic warming.
Keep figures_final/palette.json unlocked until I confirm the chosen variant and palette.

# 11. 肠–肝–脑迷走神经轴（Nature，183 mm — 遵循解剖自然原色）
Use $cns-figure-skill to design a single direct draft Nature Figure 1 (183 mm double-column, lowercase bold a, b, pure vector SVG — zero fabricated data) for:
"Vagus-nerve-mediated gut-liver-brain metabolic axis controlling hepatic gluconeogenesis" covering portal GLP-1/lipid delivery, vagal afferent/NTS/DMV parasympathetic relay, and hepatocyte p-AMPK -> ACC/malonyl-CoA/CPT1 beta-oxidation in parallel with nuclear PEPCK (PCK1) / G6Pase (G6PC) suppression.

# 12. Cu–Ag 串联 CO2 电催化（Nature，183 mm — 纯矢量 SVG）
Use $cns-figure-skill to design a Nature Figure 1 (183 mm double-column, lowercase bold a, b, pure vector SVG — zero fabricated data) for:
"Tandem Cu-Ag Electrocatalytic CO2-to-C2H4 Cascade" depicting Ag nanoparticle CO2 -> *CO activation, interfacial *CO spillover to stepped Cu facets for *OCCO coupling to C2H4, and a qualitative (not-to-scale) free-energy reaction sketch comparing isolated Cu vs. tandem Cu-Ag.
```

</details>

---

## 实验结果大图与跨图配色连续性展示（`cns-figure-skill` Mode 2）

下方所有数据驱动结果图均由 **`gemini-helium-high`** 基于 **`cns_figure_kit.py`** 端到端生成（精确毫米 Matplotlib、内置 TrueType `Nimbus Sans`、强制从 `Source_Data/` CSV 读取、通过 `export_and_audit(strict=True)`：`ok: true`、`0` 重叠、`0` 回退字体、`0` 警告），覆盖 **4 类期刊/会议预设**（*Nature* `183 mm`、*Cell* `174 mm`、*Science* `180 mm`、*ICLR* `170 mm`）与 22 套内置色板中的 **4 套代表色系**（`sapphire_amber`、`moss_star_islet`、`cobalt_flame`、`coral_slate`）。

> **合成演示数据说明。** 为展示 Mode 2 排版工艺、统计标注规范与跨图配色连续性，同时避免二次分发第三方实验数据，下方每条曲线、散点与指标均严格从写入 `Source_Data/` 的确定性合成演示 CSV 读取（代码中零硬编码数组，不代表真实临床或观测结论）。

#### R1. 材料与 AI4Science — 跨晶系零样本迁移基准（*Nature*，`183 mm` · Anchor A 主视觉 · `sapphire_amber` + 正交 `cns_ortho_seq_teal`）

包含无边框分布外划分微示意图（`a`）、7 模型 12 折原始点与 CI 对比（`b`）、正交青色 `6 × 6` 迁移 MAE 热图（`c`），以及 **Anchor A 主视觉**奇偶校验 + 残差散点与边缘堆叠直方图（`d`）。

![GeoDiff-3D Nature Mode 2 复合结果图](./examples/results_showcase/r01_materials_geodiff_nature.png)

<details>
<summary>查看使用的提示词</summary>

```text
Use $cns-figure-skill (Mode 2) to build a Nature double-column Figure 2 (183 mm, lowercase bold a-d, locked sapphire_amber palette with orthogonal sequential teal heatmap) from synthetic Source_Data CSVs for "Zero-shot cross-family crystal property prediction by GeoDiff-3D":
(a) borderless out-of-family holdout-split mini-schematic (4 training families vs. held-out Perovskites & MOFs),
(b) 7-model formation-energy R^2 benchmark (n = 12 folds/model, raw points + mean ± SD + paired t P vs. EquiformerV2),
(c) 6x6 pairwise transfer MAE heatmap using orthogonal cns_ortho_seq_teal,
(d) Hero held-out parity scatter (n = 240 crystals) with ±MAE band, residual subplot, and marginal stacked histogram.
```

</details>

#### R2. 生物医学与临床肿瘤 — 抗 PD-1 响应与无进展生存期（*Cell*，`174 mm` · 莫兰迪编辑色 · `moss_star_islet`）

包含无边框临床采样与用药时间轴（`A`，零卡片框线）、应答/非应答配对 CD8+ 效应评分半小提琴 + 患者连线与双侧 Wilcoxon 精确 `P`（`B`）、零碰撞差异表达火山图及 6 个经典标志基因标注（`C`），以及阶梯状 Kaplan–Meier PFS 曲线、Greenwood 95% CI 带、Cox HR、log-rank `P`、对齐 `No. at risk` 行与右侧终点汇总表（`D`）。

![临床肿瘤 Cell Mode 2 复合结果图](./examples/results_showcase/r02_clinical_oncology_cell.png)

<details>
<summary>查看使用的提示词</summary>

```text
Use $cns-figure-skill (Mode 2) to build a Cell double-column Figure 2 (174 mm, uppercase bold A-D, locked Morandi palette moss_star_islet) from synthetic Source_Data CSVs:
(A) compact borderless clinical sampling & anti-PD-1 response timeline (no boxed cards),
(B) paired Baseline vs. Week-4 CD8+ effector score shift (n = 14 Responders + n = 14 Non-responders, half-violins + raw paired trajectories + exact two-sided Wilcoxon signed-rank P),
(C) differential expression volcano plot (n = 1,200 genes, FDR = 0.05 & |log2FC| = 1 dashed lines, 6 collision-free markers),
(D) Kaplan-Meier PFS curves (High n = 48 vs. Low n = 46, Greenwood 95% CI, censored ticks, Cox HR, log-rank P, aligned No. at risk micro-table).
```

</details>

#### R3. 地球与气候物理 — 多海盆海洋增暖与深度异常（*Science*，`180 mm` · Anchor B 同构小多图 · `cobalt_flame`）

展示 **Anchor B（同构 `2 × 3` 小多图网格）**：6 大海盆严格等尺寸、共享纵轴、`0` 基准与 `2020` 分界虚线、折叠内侧刻度与顶部单条共享图例（`A`）；右侧配以 `make_palette_diverging_cmap()`（`TwoSlopeNorm` `0 °C` 居中）渲染的 `6 × 5` 海盆-深度温度异常发散矩阵及等高纤细色条（`B`）。

![海洋增暖 Science Mode 2 Anchor B](./examples/results_showcase/r03_climate_basins_science.png)

<details>
<summary>查看使用的提示词</summary>

```text
Use $cns-figure-skill (Mode 2) to build a Science double-column Figure 3 (180 mm, uppercase bold A-B, locked diverging palette cobalt_flame) from synthetic Source_Data CSVs:
(A) Anchor B homogeneous 2x3 small-multiple grid of 6 ocean basins (1980-2100 OHC anomaly, SSP2-4.5 vs. SSP5-8.5, n = 12 ensemble mean ± 95% CI, shared y-axis, collapsed interior ticks, single shared perimeter legend),
(B) 6x5 late-century basin-by-depth temperature-anomaly diverging matrix centered at 0 C via make_palette_diverging_cmap(pal) and TwoSlopeNorm with a slim height-matched colorbar.
```

</details>

#### R4. 跨图配色连续性与诚实缺失值 — Mode 1 Fig. 1 → Mode 2 Fig. 2（*ICLR*，`170 mm` · 单一锁定 `coral_slate`）

**Mode 1 HTML/SVG Fig. 1** 锁定的 `figures_final/palette.json` 会被 **Mode 2 Matplotlib Fig. 2** 自动继承，全篇每个方法色相严格一致。`Dense Transformer` 在 `64k` 处如实中断并标注 `OOM (no data)`，绝不强行连线或插值伪造 `128k` 数据点（`NaN`）。

| Fig. 1 — Mode 1 架构与实证混合主图（HTML/SVG，锁定 `palette.json`） | Fig. 2 — Mode 2 吞吐与显存扩展曲线（Matplotlib，继承 `palette.json` + 诚实 OOM 断线） |
| :---: | :---: |
| ![SR-SSM ICLR Fig 1 混合主图](./examples/results_showcase/r04_iclr_srssm_fig1_hybrid.png) | ![SR-SSM ICLR Fig 2 结果图](./examples/results_showcase/r04_iclr_srssm_fig2_results.png) |

<details>
<summary>查看使用的提示词（Fig. 1 → Fig. 2）</summary>

```text
# 第 1 步 — Mode 1 Fig. 1（ICLR，170 mm，锁定 figures_final/palette.json 为 coral_slate）
Use $cns-figure-skill to build an ICLR 170 mm hybrid Figure 1 for SR-SSM combining (a) the dual-path token-router / sparse-attention / selective-SSM architecture schematic and (b) a verified 128k LongBench accuracy & relative FLOPs teaser (from synthetic Source_Data).

# 第 2 步 — Mode 2 Fig. 2（自动复用同一份 coral_slate 色板）
Use $cns-figure-skill (Mode 2) to plot ICLR 170 mm Figure 2 (inference throughput and peak GPU memory across 4k-128k context, n = 5 runs/length) reusing figures_final/palette.json unchanged. Keep Dense Transformer 128k strictly NaN (OOM) — never bridge or impute the missing point.
```

</details>

---

## 快速开始

### 最简单的安装方式，是一句话

不需要读任何参数，直接告诉你正在用的 Agent：

> 把 `https://github.com/daydayup-xq/cns-skills` 里的 CNS Skills 安装到这台机器上，跑一遍自检，然后告诉我哪些技能可用。

Agent 会自己 clone、执行 `python3 install.py`、验证四套技能，并汇报探测到的环境。整个安装就结束了。

如果你想自己动手：

```bash
git clone https://github.com/daydayup-xq/cns-skills.git
cd cns-skills
python3 install.py
```

`install.py` 会自动探测 **Claude Code**、**Codex**、**Antigravity**、**Cursor** 与 `~/.agents/skills`，也可显式指定环境、单个技能或项目工作区：

```bash
python3 install.py --target codex              # 或 claude / antigravity / cursor / agents
python3 install.py --skill research            # 或 figure / writing / evolve / all
python3 install.py --workspace /path/to/repo   # 安装到 <repo>/.agents/skills/
```

**运行环境**

- `cns-research-skill`、`cns-writing-skill` 与 `cns-evolve-skill` 仅依赖 **Python 3.9+ 标准库**，零三方安装。
- `cns-figure-skill` 需要 `pip install matplotlib numpy pillow`（`pymupdf` 与 `python-pptx` 均为可选依赖，缺失时温和降级）。

### 只保留一套科研管理 Skill

这四套技能有意覆盖完整链路，因此会和通用的“科研管理”“实验追踪”“论文工作流”类 Skill 产生职责重叠。如果两套 Harness 同时声称管理 `.cns/`、真源索引、阶段状态或 run ledger，它们一定会打架：提示重复、目录冲突，Agent 最后读到哪条规则就听哪条。

安装前，建议让 Agent 列出已安装的 Skill，清理掉你并不常用的科研管理类 Skill。原则很简单：**一个职责只留一个主人**——一套科研 Harness、一套绘图流程、一套写作流程。如果只想先对比再决定，可以用 `python3 install.py --uninstall` 干净地移除 CNS 技能。

### 初次上手很轻，老项目也能直接迁移

**全新项目**

> 用 `$cns-research-skill` 初始化一个干净的 `.cns/` 工作区，锁定研究主旨与阶段重心，并搭好 `src/`、`eval/`、`configs/`、`outputs/`。

**已有项目**

> 用 `$cns-research-skill` 接管这个仓库。先只做扫描，告诉我重复版本和孤儿结果，在我确认之前不要改动任何文件。

接管默认是只读的；`--apply` 才写入真源索引与 `.rgignore`，`--tidy` 只有在明确批准后才会归档文件。你不需要先把仓库整理好——可以原地迁移，边用边收敛。

### 一个项目里出现多个研究问题时

当新问题有独立的判断标准时，研究助手会主动询问是否划为子课题。围绕同一问题换方法、做消融可以直接继续。确认拆分后，各子课题共用项目记录，最后可以通过联合实验检验组合效果。详见[子课题用法](skills/cns-research-skill/README.md#research-tracks)。

### 在对话中直接使用

- **接管并整理已有老仓库**：“用 `$cns-research-skill` 盘点这个项目，隔离旧版脚本与孤儿结果，锁定我们的研究主旨与阶段重心，初始化 `.cns/`。”
- **找局限、发散并自主推进实验**：“用 `$cns-research-skill` 读取全历史演化谱系，先客观评估我们的思路，给出 3 个高中生能听懂的创新假设（含反共识方向），确认后直接推进实验。”
- **技能体检、剪除冗余或向上游提 Issue**：“用 `$cns-evolve-skill` 体检本地已装的 Skill、剪掉无效堆积模块，或把刚复现的通用 Bug 脱敏拟成 GitHub Issue 与最小修复方案。”
- **设计 Fig. 1 / 架构或机制主图**：“用 `$cns-figure-skill` 从 CNS 画廊检索对标范式，生成无文字局部生物/机制图标，并用前端 SVG + 内置 `Nimbus Sans` 组装成投稿级 Fig. 1（导出矢量 PDF/SVG/PNG）。”
- **明确需求直接画图**：“用 `$cns-figure-skill` 根据 `analysis/results.csv` 画一张 Nature 风格的 Fig. 2。”
- **梳理零散实验找重点**：“用 `$cns-figure-skill` 帮我把 `outputs/` 下的实验梳理成清晰的多图故事主线。”
- **基于成图写论文或改稿**：“用 `$cns-writing-skill` 读取 `./figures_final` 里的图表说明，按 Nature 风格先定蓝图再分段写 Results。”

---

## 项目状态

四套技能目前均为 **Beta**。它们已在真实科研中日常使用，但仍在持续加固边界情况，CLI 接口尚未冻结。以下部分仍可能出现不兼容变更：

- `cns_lab.py` 参数与 `.cns/` 状态格式；
- `cns_evolve.py` 的 shadow / dream 状态结构；
- 图表目录约定与交接说明字段。

如需稳定依赖，请固定具体 commit 或 tag。

---

## ♡ 支持作者

### 请作者喝杯咖啡 ☕

如果 **CNS Skills** 帮你在实验演进、顶刊级制图或论文写作上省下时间，欢迎随意支持，帮助我持续打磨工具、补充测试与维护开源生态。

<table>
  <tr>
    <td align="center" valign="top"><strong>微信支付</strong><br><a href="./assets/wechat-pay.jpg"><img src="./assets/wechat-pay.jpg" alt="微信收款码，点击查看原图" width="220"></a></td>
    <td align="center" valign="top"><strong>赞助伙伴 · XQAI</strong><br><a href="https://xqai.top"><img src="./assets/xqai-banner.svg" alt="XQAI AI 会员自助充值中心" width="320"></a><br><br><sub>ChatGPT Plus / Pro 24h 全自动自助充值：<a href="https://xqai.top"><strong>https://xqai.top ↗</strong></a></sub></td>
  </tr>
</table>

<sub>点击微信收款码可查看原图；手机浏览可保存图片，在微信扫一扫中从相册选择。也可访问网页端 <a href="https://daydayup-xq.github.io/cns-paper-figure-gallery/support.html">支持页面 ↗</a>。</sub>

打赏完全自愿，金额随意。感谢你的支持，点个 **Star**、分享给同伴和提 Issue 反馈也同样重要。

---

## 许可协议

本项目采用 [**PolyForm Noncommercial License 1.0.0**](./LICENSE) 发布。

- **免费**用于个人学习、学术研究、教学及其他非商业用途。
- **商业使用**——包括付费产品、SaaS 服务、付费课程及企业内部营利性工作流——须向版权持有人单独获取商业授权。
- 内置 `Nimbus Sans` 字体仍遵循 AGPL-3.0 及字体嵌入例外条款，详见 [THIRD_PARTY.md](./THIRD_PARTY.md)。

---

[许可协议](./LICENSE) · [内置字体许可说明](./THIRD_PARTY.md) · [参与贡献](./CONTRIBUTING.md) · [更新日志](./CHANGELOG.md)

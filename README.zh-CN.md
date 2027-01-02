<div align="center">

<img src="./assets/banner_zh.png" alt="CNS Skills — 把上限留给 AI，只把下限锁死。" width="100%" />

<br />

**把上限留给 AI，只把下限锁死。** 四套极简科研 Skill，覆盖实验、顶刊制图与论文写作。

[English](./README.md) · [简体中文](./README.zh-CN.md) · [🌐 项目官网](https://daydayup-xq.github.io/cns-skills/) · [🚀 一句话安装](#-一句话安装与快速开始) · [🎨 配套 CNS 画廊](https://daydayup-xq.github.io/cns-paper-figure-gallery/) · [📺 视频教程与社区](#-视频教程与社区) · [♡ 支持作者](#-支持作者)

[![Website](https://img.shields.io/website?down_color=lightgrey&label=Website&up_color=2ea44f&up_message=online&url=https://daydayup-xq.github.io/cns-skills/)](https://daydayup-xq.github.io/cns-skills/)
[![Status: Beta](https://img.shields.io/badge/Status-Beta-orange.svg)](#项目状态)
[![License: MIT](https://img.shields.io/badge/License-MIT-2ea44f.svg)](./LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![支持代理](https://img.shields.io/badge/Agents-Claude%20Code%20%7C%20Codex%20%7C%20Antigravity%20%7C%20Cursor-2A8C6E.svg)](#-一句话安装与快速开始)
[![Stars](https://img.shields.io/github/stars/daydayup-xq/cns-skills?style=social)](https://github.com/daydayup-xq/cns-skills)

<br />

<a href="#figure-1-实际出图效果展示cns-figure-skill-mode-1">
  <img src="./examples/fig1_showcase/hero_banner.png" alt="CNS Figure Skill 跨学科 Figure 1 实测效果" width="100%" />
</a>

<sub><code>cns-figure-skill</code> 跨 <strong>4 大前沿模型</strong>零上下文实测出图（<code>claude-opus-5-5-high</code> · <code>gpt-6.3-astra</code> · <code>gemini-4-neon-high</code> · <code>gemini-helium-high</code>；局部元素可选 Antigravity <code>image-generator</code>），覆盖 <em>Nature</em>、<em>Cell</em>、<em>Science</em> 与 <em>NeurIPS / ICLR</em>——严格物理栏宽、矢量 PDF/SVG/PNG 与静默无损 PPTX。<a href="#figure-1-实际出图效果展示cns-figure-skill-mode-1"><strong>Mode 1 精选 ↓</strong></a> · <a href="#实验结果大图与跨图配色连续性展示cns-figure-skill-mode-2"><strong>Mode 2 精选 ↓</strong></a> · <a href="./skills/cns-figure-skill/README.md#multi-model-zero-context-showcase-gallery"><strong>全部 26 组完整画廊 →</strong></a></sub>

</div>

> **Beta 阶段 · MIT 开源。** 四套技能均已在真实科研中日常使用，采用宽松的 [MIT License](./LICENSE)（学术与商业均可免费使用）；接口与布局在 1.0 前仍可能迭代，生产依赖可固定 commit 或 tag。

---

## 🚀 一句话安装与快速开始

不需要读任何参数，把下面这句话直接发给你正在用的 AI Agent（**Claude Code / Codex / Antigravity / Cursor** 均可）：

```text
请从 https://github.com/daydayup-xq/cns-skills 帮我安装 CNS Skills 到这台机器，跑一遍自检，并告诉我哪些技能可用。
```

Agent 会自动 clone、运行 `python3 install.py`、探测环境并完成校验。

### 装完直接抄作业（把下面任意一句发给 Agent）

| 科研场景 | 发给 Agent 的一句话 | 调用技能 |
|---|---|---|
| **画顶刊 Fig. 1 主图 / 架构图** | 用 `$cns-figure-skill` 从 CNS 画廊检索对标范式，按 Nature 183mm 宽输出矢量 PDF/SVG/PNG 与可编辑 PPTX。 | `cns-figure-skill` (Mode 1) |
| **画 Fig. 2–N 实验结果大图** | 用 `$cns-figure-skill` 根据 `analysis/results.csv` 按 Nature 双栏标准画组合结果图，并跑完零警告印刷审计。 | `cns-figure-skill` (Mode 2) |
| **接管杂乱实验仓库 / 推进消融** | 用 `$cns-research-skill` 先只读扫描这个仓库，标出重复脚本和孤儿结果，确认后再初始化 `.cns/`。 | `cns-research-skill` |
| **基于成图写论文 / 审稿盲审** | 用 `$cns-writing-skill` 读取 `./figures_final` 的图表说明，校准 Nature 叙事习惯，先定蓝图再分段起草 Results。 | `cns-writing-skill` |
| **给本地 Skill 体检与剪枝** | 用 `$cns-evolve-skill` 体检本地已装的 Skill，剪掉限制强模型发挥的冗余规则。 | `cns-evolve-skill` |

> **🎨 姊妹开源图库（零门槛网页直达）**：画图前想先看 *Cell / Nature / Science* 真原图怎么排版配色？前往 **[CNS Paper Figure Gallery（13,000+ 张顶刊主图与结果图 · MIT）](https://daydayup-xq.github.io/cns-paper-figure-gallery/)**（[GitHub 仓库](https://github.com/daydayup-xq/cns-paper-figure-gallery)）——支持按学科/色系/版式秒搜，也支持直接把网址扔给 AI 找对标图与 HEX 色卡。

<details>
<summary><strong>🛠️ 手动命令行安装、依赖说明与进阶参数（展开查看）</strong></summary>

```bash
git clone https://github.com/daydayup-xq/cns-skills.git
cd cns-skills
python3 install.py
```

指定目标 Agent、单个技能或仅安装到当前项目工作区：

```bash
python3 install.py --link                      # 单源软链接安装（默认开启每周静默自动更新）
python3 install.py --target codex              # 或 claude / antigravity / cursor / agents
python3 install.py --skill research            # 或 figure / writing / evolve / all
python3 install.py --workspace /path/to/repo   # 安装到 <repo>/.agents/skills/
python3 install.py --update                    # 立即检查 GitHub 更新（--auto-update off 可关闭自动更新）
python3 install.py --uninstall                 # 干净卸载
```

- `cns-research-skill`、`cns-writing-skill` 与 `cns-evolve-skill` 仅依赖 **Python 3.9+ 标准库**，零三方安装。
- `cns-figure-skill` 需要 `pip install matplotlib numpy pillow`（`pymupdf` 与 `python-pptx` 均为可选依赖，缺失时温和降级）。

</details>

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

以下为精选代表案例，全部由**零上下文代理**跨 **`claude-opus-5-5-high`**、**`gpt-6.3-astra`**、**`gemini-4-neon-high`** 与 **`gemini-helium-high`** 端到端生成（前端 HTML/CSS/SVG + 内置 TrueType Helvetica 同度量字体 + 确定性 SVG/PDF 印刷审计——**零瞎编数据**、严格物理栏宽）。

### 精选真实论文左右对比

> 原论文配图版权归原作者与出版方所有，此处仅作带完整引用的学术效果对照展示。

#### 1. Gated Attention for Large Language Models（*NeurIPS 2025 Best Paper*，[arXiv:2505.06708](https://arxiv.org/abs/2505.06708)）

| 原论文配图（Fig. 1） | `cns-figure-skill` 出图（`gemini-4-neon-high`，零上下文） |
| :---: | :---: |
| ![Gated Attention 原图 Fig 1](./examples/fig1_showcase/01_gated_attn_orig.png) | ![Gated Attention cns-figure-skill 出图](./examples/fig1_showcase/01_gated_attn_ours.png) |

#### 5. Bridge RNAs Direct Programmable Recombination（*Nature* 2024，[10.1038/s41586-024-07552-4](https://doi.org/10.1038/s41586-024-07552-4)）

| 原论文配图（*Nature* Fig. 1，OA CC-BY） | `cns-figure-skill` 出图（`gemini-helium-high` + `image-generator` 局部图标，183 mm） |
| :---: | :---: |
| ![Bridge RNA 原图 Fig 1](./examples/fig1_showcase/05_bridge_rna_orig.png) | ![Bridge RNA cns-figure-skill 出图](./examples/fig1_showcase/05_bridge_rna_ours.png) |

### 精选纯矢量多模型机制主图

| 13. 低温量子互联电光换能（*Nature*，`183 mm` · **`claude-opus-5-5-high`** · `cryo_slate_copper_teal`） | 14. 仿生叶片 Z 型光生物催化（*Science*，`180 mm` · **`gpt-6.3-astra`** · `chlorophyll_solar`） |
| :---: | :---: |
| ![低温量子互联](./examples/fig1_showcase/13_quantum_interconnect_opus55.png) | ![仿生叶片 Z 型光生物催化](./examples/fig1_showcase/14_artificial_leaf_gpt63.png) |

> **查看全部 14 组 Mode 1 案例与提示词**（含 *ICLR 2026 Oral* `Prophet` V1/V2 与 `Q-RAG`、`Self Geometry Forcing`、深海碳泵、魔角石墨烯、肠脑轴、`LSR-Search`、地球临界点 V3、自然原色解剖与 Cu–Ag 电催化）：前往 **[`skills/cns-figure-skill/README.md` → Complete Mode 1 Showcase (Cases 1–14)](./skills/cns-figure-skill/README.md#complete-mode-1-showcase-cases-114)**。

---

## 实验结果大图与跨图配色连续性展示（`cns-figure-skill` Mode 2）

精选 **6 组多模型正文主图**（覆盖 **Claude Opus 5.5**、**Codex GPT-6.3 Astra** 与 **Gemini 4 Neon**）外加 **1 组跨图配色连续性示范**（`gemini-helium-high`），全部由 **`cns_figure_kit.py`** 端到端生成（精确毫米 Matplotlib、内置 TrueType `Nimbus Sans`、`Source_Data/` CSV 溯源、`export_and_audit(strict=True)` 返回 `ok: true`、`0` 重叠、`0` 回退字体、`0` 警告）。

> **合成演示数据说明。** 下方每条曲线、散点、矩阵与统计值均严格从写入 `Source_Data/` 的确定性合成演示 CSV 读取（代码中零硬编码数组，不代表真实临床或观测结论）。

| R5. 单细胞图谱与点图（*Nature*，`183 mm` · **`claude-opus-5-5-high`** · `phylogeny_jewel`） | R8. 神经动力学与跨时解码（*Cell*，`174 mm` · **`claude-opus-5-5-high`** · `dusk_plum_peach`） |
| :---: | :---: |
| ![单细胞图谱 Nature Mode 2](./examples/results_showcase/r05_scrna_atlas_nature_opus55.png) | ![神经动力学 Cell Mode 2](./examples/results_showcase/r08_neuro_dynamics_cell_opus55.png) |

| R9. 蛋白质 DMS 与酶动力学（*Nature*，`183 mm` · **`gpt-6.3-astra`** · `abyssal_teal`） | R11. 量子相图与隧道谱（*Science*，`180 mm` · **`gpt-6.3-astra`** · `iris_rose`） |
| :---: | :---: |
| ![蛋白质 DMS Nature Mode 2](./examples/results_showcase/r09_protein_dms_nature_gpt63.png) | ![量子相图 Science Mode 2](./examples/results_showcase/r11_quantum_phase_science_gpt63.png) |

| R10. 空间蛋白组与多组学（*Cell*，`174 mm` · **`gemini-4-neon-high`** · `cobalt_flame`） | R7. 缩放律、Pareto 与消融瀑布（*ICLR*，`170 mm` · **`gemini-4-neon-high`** · `okabe_ito_cns`） |
| :---: | :---: |
| ![空间蛋白组 Cell Mode 2](./examples/results_showcase/r10_spatial_omics_cell_neon.png) | ![缩放律 ICLR Mode 2](./examples/results_showcase/r07_scaling_pareto_iclr_neon.png) |

### 跨图配色连续性示范（`R4` · *ICLR*，`170 mm` · `coral_slate` · `gemini-helium-high`）

**Mode 1 HTML/SVG Fig. 1** 锁定的 `figures_final/palette.json` 会被 **Mode 2 Matplotlib Fig. 2** 原样继承，并在 `128k` `OOM` 处如实中断（保留 `NaN`，绝不插值伪造）。

| Fig. 1 — Mode 1 架构与实证混合主图（锁定 `palette.json`） | Fig. 2 — Mode 2 吞吐与显存扩展曲线（继承 `palette.json` + 诚实 OOM 断线） |
| :---: | :---: |
| ![SR-SSM ICLR Fig 1 混合主图](./examples/results_showcase/r04_iclr_srssm_fig1_hybrid.png) | ![SR-SSM ICLR Fig 2 结果图](./examples/results_showcase/r04_iclr_srssm_fig2_results.png) |

> **查看全部 12 组 Mode 2 案例与提示词**：前往 **[`skills/cns-figure-skill/README.md` → Complete Mode 2 Results Showcase (R1–R12)](./skills/cns-figure-skill/README.md#complete-mode-2-results-showcase-r1r12)**——完整收录材料 `GeoDiff-3D`（**R1**）、临床肿瘤生存分析（**R2**）、海洋增暖 Anchor B 小多图（**R3**）、固态电池电化学（**R6**）与多队列微生物组 Meta 分析（**R12**）。

---

## 安装细节与多项目用法

> 完整一键安装命令与高频提问表见顶部 [🚀 一句话安装与快速开始](#-一句话安装与快速开始)。以下补充多 Skill 冲突预防、新老项目接管与子课题分支用法。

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

## 📺 视频教程与社区

- **抖音实战演示与持续更新**：关注作者抖音 **[晓庆在学习（读博版）↗](https://www.douyin.com/user/MS4wLjABAAAAJ1JAmqyZ45QsjJGThwosaf_tHrKzCD_ygkWyB-0I1no)**，观看终端零剪辑实战录屏、跨模型盲测对比与每月顶刊配图拆解。
- **姊妹项目联动**：**[CNS Paper Figure Gallery（13,000+ 张 CNS 论文主图与结果图）↗](https://github.com/daydayup-xq/cns-paper-figure-gallery)** · **[在线画廊 ↗](https://daydayup-xq.github.io/cns-paper-figure-gallery/)**
- **问题反馈与 PR 共建**：遇到跨学科适配、绘图审计或安装边界问题，欢迎直接提 [GitHub Issue](https://github.com/daydayup-xq/cns-skills/issues) 或 PR（提交 PR 欢迎附 1 分钟实战录屏或前后对比图，合并后将在发版日志与教程中署名推荐，详见 [CONTRIBUTING.md](./CONTRIBUTING.md)）。

<!-- 如需展示抖音号 / 微信交流群二维码，将图片放到 assets/douyin-qr.png 与 assets/wechat-group-qr.png 后取消下方注释即可：
<table>
  <tr>
    <td align="center"><b>抖音实战教程</b><br><img src="./assets/douyin-qr.png" width="200" alt="抖音二维码"></td>
    <td align="center"><b>科研 AI 交流群</b><br><img src="./assets/wechat-group-qr.png" width="200" alt="交流群二维码"></td>
  </tr>
</table>
-->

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

本项目采用 [**MIT License**](./LICENSE) 开源发布。

- **个人学习、学术研究、教学及商业用途**均可自由使用、修改与分发，保留版权声明与许可文件即可。
- 内置 `Nimbus Sans` 字体仍遵循 GNU AGPL v3.0 及字体嵌入例外条款（嵌入生成的 PDF/SVG/论文不受 AGPL 传染），详见 [THIRD_PARTY.md](./THIRD_PARTY.md)。

---

## ⭐ Star History

<a href="https://www.star-history.com/#daydayup-xq/cns-skills&Date">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=daydayup-xq/cns-skills&type=Date&theme=dark" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/svg?repos=daydayup-xq/cns-skills&type=Date" />
   <img alt="Star History Chart" src="https://api.star-history.com/svg?repos=daydayup-xq/cns-skills&type=Date" />
 </picture>
</a>

---

[许可协议 (MIT)](./LICENSE) · [内置字体许可说明](./THIRD_PARTY.md) · [参与贡献](./CONTRIBUTING.md) · [更新日志](./CHANGELOG.md) · [配套 CNS 画廊](https://github.com/daydayup-xq/cns-paper-figure-gallery)

<div align="center">

# CNS Skills

**面向 AI 科研代理的 CNS（*Cell / Nature / Science*）正刊级实验绘图工程与论文协作套件**

[English](./README.md) · [简体中文](./README.zh-CN.md)

[![CI](https://github.com/daydayup-xq/cns-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/daydayup-xq/cns-skills/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![支持代理](https://img.shields.io/badge/Agents-Claude%20Code%20%7C%20Codex%20%7C%20Antigravity%20%7C%20Cursor-2A8C6E.svg)](#-30-秒快速开始)
[![目标期刊](https://img.shields.io/badge/Venues-Cell%20%7C%20Nature%20%7C%20Science-D84A3A.svg)](#-双核解耦协同工作流)

</div>

---

AI 代理写画图脚本和学术初稿很快，但如果没有硬性的物理毫米版面约束、无头服务器字体兜底、全局调色盘纪律和机械/视觉审计关卡，产出往往会出现字符裁切、静默回退成 `DejaVuSans` 撑爆排版、彩虹杂色、篡改核心数字以及千篇一律的“AI 腔”。

**`cns-skills`** 面向**全学科通用科研与工程场景**（物理、化学、材料、生物、医学、地学、机器学习），通过两套**高度解耦**的 Skill 解决科研产出“最后两公里”：既可完全独立使用，也能通过标准化目录与轻量握手包无缝衔接“算力服务器出图 → 本地电脑写论文”流程。

<p align="center">
  <img src="./examples/synthetic_showcase/assets/showcase_nature_183mm.png" alt="cns-results-figure-skill 生成的 Nature 183 mm 合成示例主图" width="100%" />
</p>
<p align="center">
  <em>由 <code>examples/synthetic_showcase/generate_showcase.py</code> 基于全合成数据生成的 Nature 双栏（183.0 × 108.0 mm）示例图：内置类 Helvetica 度量的 Nimbus Sans 字体（零回退）、主焦-基线降维色阶、离散/连续正交色标、窄边距对齐色条，以及保持原图像素的纯矢量比例尺与 ROI 框。</em>
</p>

---

## 核心设计理念

- **真实科研工作流优先（服务器出图 → 本地写作）**：服务器端将所有图表稳定输出至唯一规范目录 `figures_final/FigX/` 并自动维护 4 节结构化 `README.md`；需要本地写论文时，一键调用 `build_ai_handoff_package()` 打包轻量交接压缩包即可。
- **严守跨学科通用性，拒绝单篇过拟合**：不包含锁定某一特定领域或单一论文的微观画法，只保留所有顶刊通用的版面尺度、视觉重心、统计透明与学术审稿铁律。
- **零摩擦自适应入口**：目标明确时不问卷拖延、直接画图或直接微调段落；面对零散实验或整篇起草时才启动四桶证据分诊与分阶段把关。

---

## 双核解耦、协同工作流

| Skill | 核心职责 | 内置脚本与运行依赖 | 文档入口 |
|---|---|---|---|
| **`cns-results-figure-skill`** (`v2.3.0`) | 可选证据分诊、毫米级正刊绘图、工作区调色板锁定、PyMuPDF 矢量与拥挤检测、`FigX/` 生命周期管理与写作交接打包 | `cns_figure_kit.py`（`matplotlib`、`numpy`、`pillow`；`pymupdf` 可选） | [SKILL.md](./skills/cns-results-figure-skill/SKILL.md) |
| **`cns-writing-skill`** (`v2.3.0`) | 近 1–2 年目标期刊 5 维叙事习惯校准、`MANUSCRIPT_BLUEPRINT.md` 蓝图追踪、分阶段起草/外科式精修、BibTeX/DOI 核验与零上下文双镜盲审 | `manuscript_hygiene.py`（**纯 Python 3.9+ 标准库，零三方依赖**） | [SKILL.md](./skills/cns-writing-skill/SKILL.md) |

```text
  计算服务器 / 实验数据                              本地主机 / 论文撰写
  ─────────────────────────────────────────────     ──────────────────────────────────────────
  原始实验结果 / CSV / 影像                         01_OVERALL_STORY_AND_PLAN.md + Fig*/README.md
         │                                                 │
         ▼                                                 ▼
  [cns-results-figure-skill]                        [cns-writing-skill]
   ├─ 可选 4-Bucket 实验证据分诊                     ├─ --scan-handoff 自动吸入图表事实与边界
   ├─ 物理毫米画布 + 内置 Nimbus Sans 字体           ├─ 目标期刊近 1–2 年 5 维叙事习惯校准
   ├─ 视觉重心分叉（单核心 Hero / 同构多子图矩阵）   ├─ Phase 0–4 分阶段把关 / Express 极速精修
   ├─ 矢量 PDF 审计 + 3 秒盲审视觉检查               ├─ 标准库 BibTeX / CrossRef DOI / 顺位核验
   └─ 规范 figures_final/FigX/ 与轻量交接包 ───────▶└─ 零上下文双镜（可读性 + 严谨度）盲审
```

---

## 30 秒快速开始

### 1. 克隆并用零依赖安装器一键安装

```bash
git clone https://github.com/daydayup-xq/cns-skills.git
cd cns-skills
python3 install.py
```

`install.py` 仅使用 Python 3.9+ 标准库，自动探测已安装的 AI 客户端目录，也可按需指定：

```bash
python3 install.py --target claude       # 安装至 ~/.claude/skills/
python3 install.py --target codex        # 安装至 ~/.codex/skills/
python3 install.py --target antigravity  # 安装至 ~/.gemini/config/skills/
python3 install.py --target cursor       # 安装至 ~/.cursor/skills/
python3 install.py --workspace /path/to/repo  # 仅安装到指定项目 .agents/skills/
python3 install.py --list                # 查看版本与探测到的代理目录
```

### 2. 安装绘图运行时依赖（写作 Skill 无需任何依赖）

- **`cns-writing-skill`**：纯 Python 标准库实现，零额外安装。
- **`cns-results-figure-skill`**：

```bash
pip install matplotlib numpy pillow pymupdf
```

*（在受限或未安装 `pymupdf` 的环境中，`cns_figure_kit.py` 会自动温和降级，依然正常注册内置字体并导出 PDF/SVG/PNG。）*

---

## 核心工程规范与特性一览

### 绘图 Skill（`cns-results-figure-skill`）

- **绝对物理毫米尺寸（`make_mm_figure`, `ax_mm`）**：内置 *Nature* (`89 / 120 / 183 mm`，小写粗体 **a, b, c**)、*Cell* (`85 / 114 / 174 mm`)、*Science* (`57 / 120 / 180 mm`) 预设；严禁使用 `bbox_inches="tight"` 防止跨图对齐错位。
- **内置 `NimbusSans-*.otf` 杜绝 `DejaVuSans` 回退**：自动注册类 Helvetica 字体（`pdf.fonttype = 42`、`svg.fonttype = "none"`），自动拦截原始 Unicode 上下标触发字体回退，并在导出时检查 `> 16 mm` 边缘大块死白与 `< 1.8 pt` 相邻水平表头拥挤碰撞。
- **视觉重心二选一分叉（`Hero` vs `同构小子图集群`）**：单一重磅发现主导时给予 `45–60%` 面积与最高对比度；若证据分散于多队列、多条件或跨基准系统而无单一戏剧性个例，则统一尺寸、轴限、基准线与折叠内刻度，让**同构子图矩阵集体充当视觉锚点**。
- **无停顿正交调色盘与主次层级**：`ensure_project_palette()` 自动复用或锁定工作区 `palette.json`（含红绿色盲对比告警），`rank_tier_colors()` 让主系列与关键对比脱颖而出、背景基线退入中性灰阶，`get_orthogonal_cmap()` 保持连续热图与离散分类色正交。
- **高分辨率成像底图 + 纯矢量叠层**：`embed_raster_plate()` 以 450 DPI 上限 Lanczos 降采样控制 PDF 体积，同时完整保留原始全分辨率像素坐标系，使 `add_scale_bar()` 与 `add_roi_box()` 坐标精准对齐。
- **唯一输出规范与防误伤保护**：固定产出到 `figures_final/FigX/`，内置兄弟图 SHA-256 防误改校验（`snapshot_untouched_figures()` / `verify_untouched_figures()`）、过期大改归档（`archive_superseded_figure()`）及按需交接打包（`build_ai_handoff_package()`）。

### 写作 Skill（`cns-writing-skill`）

- **自由 / 严格双入口与用户最高覆盖权**：局部润色自动走 **Express Surgical Mode** 直接修改验证；整篇或完整章节走 **Phase 0–4 阶段把关**，并随时响应用户对流程、批次或盲审的显式覆盖。
- **事实神圣、叙事主动拔高**：严禁编造数字或文献；面对尚未提炼故事主线的原始 `Fig*/README.md`，主动给出 1–2 套更贴合 CNS 顶刊高度的叙事主线候选供作者拍板。
- **近 1–2 年目标期刊 5 维叙事校准（`Step 0.2`）**：不仅对齐字数格式，还专门校准受众视野、Results 小节开篇动作、方法与发现篇幅切分、数字节制感及基准/发现重心配比。
- **纯标准库机械检查、BibTeX 与 CrossRef DOI 核验（`manuscript_hygiene.py`）**：
  - `--scan-handoff` 自动吸入所有 `Fig*/README.md`、`FIGURE_LEGENDS.md` 与 `02_DATA_RESOURCES.md`。
  - 区分阻断性 `errors`（`[VERIFY]`/`TODO`、`.tex` 残留反引号、TeX 编译错误、缺失 `.bib` 引用键、无效 DOI、`--strict-order` 乱序）与建议性 `warnings`（破折号密度、未引用 `.bib` 条目），且在单章审查时智能容忍正常的跨章节回引。
- **全平台零上下文双镜盲审**：**Lens A（大同行/受过良好教育外行的首遍可读性）** 与 **Lens B（目标期刊审稿人严谨度、叙事契合度与反过度防御检查）** 独立打分并驱动精修至 `>= 8.0 / 10` 且零阻断问题。

---

## 常用提示词模板

<details>
<summary><b>1. 明确目标时直接出图（零冗余追问）</b></summary>

```text
请使用 $cns-results-figure-skill，基于 analysis/results.csv 和 imaging/plate.tif 绘制 Nature Fig. 2：
panel a 为流程示意图与多基线缩放曲线，panel b 为预测与实测一致性散点，panel c 为 n=10 小样本组间分布，
panel d 为正交响应热图及带矢量比例尺的高分图像。全部规范输出至 figures_final/Fig2/ 并完成审计。
```

</details>

<details>
<summary><b>2. 一堆零散实验需要梳理主线与分桶（4-Bucket Triage）</b></summary>

```text
请用 $cns-results-figure-skill 的 Evidence Triage 模式梳理 outputs/ 下所有已完成实验：
帮我分出 Main Spine (Fig. 1–4)、Extended Data、Rebuttal Reserve 与缺失关键实验预警，
并将方案写入 figures_final/STORY_OUTLINE.md。
```

</details>

<details>
<summary><b>3. 服务器打包交接包 → 本地撰写论文</b></summary>

```text
# 第一步（服务器端）：
调用 cns_figure_kit.build_ai_handoff_package() 将 figures_final/ 打包为 outputs/Manuscript_AI_Handoff.zip。

# 第二步（本地解压后）：
请使用 $cns-writing-skill 基于 ./Manuscript_AI_Handoff 撰写投往 Nature 的论文初稿：
先执行 --scan-handoff 吸入全部图表说明并完成 Step 0.2 近两年期刊叙事习惯校准，给出蓝图确认后分阶段推进。
```

</details>

<details>
<summary><b>4. 局部润色与全篇 BibTeX / 图表顺位核验</b></summary>

```text
请用 $cns-writing-skill 的 Express Surgical 模式润色 sections/03_results.tex 与 refs.bib：
提升可读性并去除多余的自我辩护，保持原有实验数值一字不改，
然后运行 manuscript_hygiene.py --bib refs.bib --strict-order 完成全篇核验。
```

</details>

---

## 本地测试与构建发布包

```bash
# 运行完整单元测试、语法边界检查、包构建测试与跨学科纯度扫描
python3 -m unittest discover -s tests -v

# 在临时目录校验示例图渲染与 PyMuPDF 矢量检查
python3 examples/synthetic_showcase/generate_showcase.py --check

# 在 dist/ 下生成可复现的 Release ZIP 与 SHA256SUMS.txt
python3 build.py
```

欢迎提交 Issue 或 PR——贡献前请先阅读 [CONTRIBUTING.md](./CONTRIBUTING.md)（重点遵守跨学科通用性与零私有数据泄漏原则）。

---

## 开源协议

- **脚本、文档、模板与提示词**：[MIT License](./LICENSE)
- **内置字体文件（`NimbusSans-*.otf`）**：URW++ GNU AGPL v3.0 **含字体嵌入例外条款**（详见 [THIRD_PARTY.md](./THIRD_PARTY.md) 与 [assets/fonts/LICENSE](./skills/cns-results-figure-skill/assets/fonts/LICENSE)）。将上述字体嵌入您生成的论文 PDF 或矢量插图**不会**触发任何传染性开源协议限制。

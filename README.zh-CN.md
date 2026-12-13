<div align="center">

# CNS Skills

**四套克制的技能，让前沿模型在完整科研链路上保持诚实——从长程实验循环，到正刊级制图，再到旗舰论文写作。**

[English](./README.md) · [简体中文](./README.zh-CN.md)

[![Status: Beta](https://img.shields.io/badge/Status-Beta-orange.svg)](#项目状态)
[![License: PolyForm Noncommercial](https://img.shields.io/badge/License-PolyForm%20Noncommercial-8A2BE2.svg)](./LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![支持代理](https://img.shields.io/badge/Agents-Claude%20Code%20%7C%20Codex%20%7C%20Antigravity%20%7C%20Cursor-2A8C6E.svg)](#快速开始)

</div>

> **Beta 阶段。** 四套技能均处于 pre-1.0 的持续加固期，接口、CLI 参数与文件布局仍可能随版本变化。如需用于生产环境，请固定 commit 或 tag。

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
实验在算力服务器上跨 Session、跨 Agent 推进，图表与论文稍后在本地完成。每套 Skill 都能 100% 独立使用，并各自把一小份持久产物写到磁盘：`cns-research-skill` 将核验过的 `Source_Data/` 与溯源交给 `cns-results-figure-skill`，后者再沉淀 4 段式 `FigX/README.md` 交给 `cns-writing-skill`。连续性可以跨越上下文清空、模型切换与不同 Agent，而且不强制任何交接仪式。

### 3. 机器薄弱处上约束，模型强大处给自由
死板的模板只会削弱强模型，换个领域就失效。这些 Skill 是精准补丁，不是教程：发散、实验设计与行文交给模型，而真源索引、冻结评测哈希、复杂度红线、物理排版尺寸、字体嵌入、引用完整性与数值可追溯性，则交给确定性工具兜底。

### 4. 复杂度必须自己挣得来
每新增一个 Loss、模块、规则或子图，都要先回答“为什么更简单的方案不够”。研究 Skill 内置 `OVER-PATCHED` 熔断，并要求假设先能讲给高中生听懂，才允许继续堆术语；进化 Skill 对 Harness 自身执行同一逻辑：**删除 > 合并 > 移动 > 新增**，任何新增都必须经过真实使用的影子试用才能留下。

### 5. 交付之前，先借一双陌生的眼睛
重大研究转向、组合主图与成段初稿，都会在剥离上下文后接受零背景审查——高中生直觉、奥卡姆式反堆叠、3 秒视觉清晰度与期刊编辑级严谨度。问题在你被迫自己发现之前，就已经浮出水面。

---

## 架构

```
 cns-research-skill            cns-results-figure-skill            cns-writing-skill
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
| **`cns-results-figure-skill`** | 将核验数据做成正刊级组合图：可选故事分诊、自动化矢量质检、视觉清晰度自查，以及结构化的写作交接说明。 | `v2.3.0-beta` |
| **`cns-writing-skill`** | 校准目标期刊近年的真实叙事习惯，维护单一活蓝图，干净地核查引用与数值，并执行双视角盲审。 | `v2.3.0-beta` |
| **`cns-evolve-skill`** | 面向任意本地 Skill 的正则化自进化元技能（Google *RRSI* + Anthropic 减法 + *Darwin* 平局归短棘轮）：3 层作用域防火墙防止单请求过拟合、主动剪除无用堆积模块（`Prune Set B_t`）、14 天真实验证影子试用、离线 dream 巩固，以及脱敏后经人工批准才提交的上游 GitHub Issue 草稿。 | `v1.1.0-beta` |

---

## 向高水平论文的图学习

图是论文的第一印象——读者还没读摘要，就已经先看到了版式、层级与视觉焦点。**[CNS Paper Figure Gallery](https://daydayup-xq.github.io/cns-paper-figure-gallery/)** 是一个持续更新的配套灵感库，收录 *Cell*、*Nature*、*Science* 正刊及核心子刊的主图（Fig. 1 / 图形摘要）与实验结果大图（Fig. 2–6），支持按视觉范式、色系、学科方向与期刊级别检索，保留完整 DOI 来源，并可导出 AI 绘图配色。

设计组合图之前，先去逛一逛：观察高水平论文如何建立层级、选择主视觉面板、克制用色、控制面板数量。然后让 `cns-results-figure-skill` 复现的是这套**方法论**——而不是某篇论文的具体内容。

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
- `cns-results-figure-skill` 需要 `pip install matplotlib numpy pillow pymupdf`（`pymupdf` 可选，缺失时温和降级）。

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
- **明确需求直接画图**：“用 `$cns-results-figure-skill` 根据 `analysis/results.csv` 画一张 Nature 风格的 Fig. 2。”
- **梳理零散实验找重点**：“用 `$cns-results-figure-skill` 帮我把 `outputs/` 下的实验梳理成清晰的多图故事主线。”
- **基于成图写论文或改稿**：“用 `$cns-writing-skill` 读取 `./figures_final` 里的图表说明，按 Nature 风格先定蓝图再分段写 Results。”

---

## 项目状态

四套技能目前均为 **Beta**。它们已在真实科研中日常使用，但仍在持续加固边界情况，CLI 接口尚未冻结。以下部分仍可能出现不兼容变更：

- `cns_lab.py` 参数与 `.cns/` 状态格式；
- `cns_evolve.py` 的 shadow / dream 状态结构；
- 图表目录约定与交接说明字段。

如需稳定依赖，请固定具体 commit 或 tag。

---

## 许可协议

本项目采用 [**PolyForm Noncommercial License 1.0.0**](./LICENSE) 发布。

- **免费**用于个人学习、学术研究、教学及其他非商业用途。
- **商业使用**——包括付费产品、SaaS 服务、付费课程及企业内部营利性工作流——须向版权持有人单独获取商业授权。
- 内置 `Nimbus Sans` 字体仍遵循 AGPL-3.0 及字体嵌入例外条款，详见 [THIRD_PARTY.md](./THIRD_PARTY.md)。

---

[许可协议](./LICENSE) · [内置字体许可说明](./THIRD_PARTY.md) · [参与贡献](./CONTRIBUTING.md) · [更新日志](./CHANGELOG.md)

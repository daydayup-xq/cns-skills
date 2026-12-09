<div align="center">

# CNS Skills

**面向 AI 代理的正刊级科研绘图工程与学术论文协作技能套件**

[English](./README.md) · [简体中文](./README.zh-CN.md)

[![CI](https://github.com/daydayup-xq/cns-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/daydayup-xq/cns-skills/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![支持代理](https://img.shields.io/badge/Agents-Claude%20Code%20%7C%20Codex%20%7C%20Antigravity%20%7C%20Cursor-2A8C6E.svg)](#-快速开始)

</div>

---

今天的顶级 AI 已经很擅长写画图代码和学术草稿，但缺乏刊物级约束时依然容易翻车：Linux 服务器静默回退丑字体、多子图缺乏视觉主次、从图到文的数值悄悄漂移、整篇初稿充斥着套路化的“AI 腔”。

**CNS Skills** 面向**全学科科研与工程场景**，把 *Cell / Nature / Science* 级别的制图与写作准则浓缩成两个极简、克制的技能包——**帮科研人员避开机械陷阱，同时把判断力与创造力还给 AI 和作者自己**。

<p align="center">
  <img src="./examples/synthetic_showcase/assets/showcase_nature_183mm.png" alt="cns-results-figure-skill 生成的 Nature 宽度合成示例图" width="100%" />
</p>
<p align="center">
  <em>基于全合成数据渲染的双栏示例：主次分明的视觉层级、克制的焦点配色与零回退矢量字体。</em>
</p>

---

## 设计理念

1. **顺应真实科研节奏，不强迫走固定流程**
   实际科研从不是教科书式的线性流水线。当你明确要画哪张图、或只想润色某一段话时，Skill 会直接上手交付，不弹繁琐问卷；只有当你面对一堆零散实验不知从何讲起、或准备从零规划整篇论文时，才介入帮你梳理主线与分阶段把关。

2. **画图与写论文彻底解耦，又天然衔接**
   很多科研场景下，实验与出图在算力服务器上反复迭代，论文撰写则稍后在本地完成。两套 Skill 均支持完全独立使用；同时，每张图都会自动维护一份给人和 AI 共同阅读的简要说明（核心结论、样本量、关键数值与结论边界）——后续写作无需重读原始数据与绘图脚本，就能准确落笔。

3. **底层机械问题硬兜底，高层表达留给模型创造力**
   用死板的图表模板或固定写作套话去框住顶级模型，只会让论文千篇一律、且换个学科就完全失效。因此这里不收录单篇/单领域的具体画法，而是跨学科通用：把容易悄悄出错的物理排版尺寸、无头服务器字体嵌入、配色冲突与引用/顺位核查交给确定性代码兜底，把结构美感与科学叙事空间留给 AI 与作者。

4. **交付之前，先过一遍“陌生读者与审稿人”视角**
   重要主图和成段初稿在交给你之前，会剥离全部前情上下文，分别接受一轮零背景的 3 秒视觉清晰度检查与双视角审稿检查（大同行第一遍可读性 + 期刊编辑严谨度与反过度防御检查），提前暴露看不清的排版或经不起推敲的表达。

---

## 两个核心技能

| Skill | 职责 | 入口 |
|---|---|---|
| **`cns-results-figure-skill`** | 负责从数据到正刊级组合图的全流程：可选实验故事分诊、毫米级排版与自动化质检、视觉清晰度自查，以及沉淀给后续写作的交接说明。 | [SKILL.md](./skills/cns-results-figure-skill/SKILL.md) |
| **`cns-writing-skill`** | 负责论文规划、起草与精修：先校准目标期刊近年的真实叙事习惯，维护一份活蓝图与事实清单，自动完成文献/顺位核查与双视角盲审。 | [SKILL.md](./skills/cns-writing-skill/SKILL.md) |

---

## 快速开始

```bash
git clone https://github.com/daydayup-xq/cns-skills.git
cd cns-skills
python3 install.py
```

`install.py` 会自动探测并安装到本机已有的 **Claude Code**、**Codex**、**Antigravity** 或 **Cursor** 目录，也可显式指定目标或只装进当前项目：

```bash
python3 install.py --target claude             # 或 codex / antigravity / cursor
python3 install.py --workspace /path/to/repo   # 安装到项目 <repo>/.agents/skills/
```

**运行环境**：
- `cns-writing-skill` 仅依赖 **Python 3.9+ 标准库**，零三方安装。
- `cns-results-figure-skill` 需要 `pip install matplotlib numpy pillow pymupdf`（无 `pymupdf` 亦可正常出图并温和降级）。

### 在对话中直接使用

- **明确需求直接画图**：“用 `$cns-results-figure-skill` 根据 `analysis/results.csv` 画一张 Nature 风格的 Fig. 2。”
- **梳理零散实验找重点**：“用 `$cns-results-figure-skill` 帮我把 `outputs/` 下的实验梳理成清晰的多图故事主线。”
- **基于成图写论文或改稿**：“用 `$cns-writing-skill` 读取 `./figures_final` 里的图表说明，按 Nature 风格先定蓝图再分段写 Results。”

---

[MIT 开源协议](./LICENSE) · [内置字体许可说明](./THIRD_PARTY.md) · [参与贡献](./CONTRIBUTING.md)

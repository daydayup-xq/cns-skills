<div align="center">

# CNS Skills

**Publication-grade scientific figure engineering and flagship manuscript co-authoring skills for AI coding agents.**

[English](./README.md) · [简体中文](./README.zh-CN.md)

[![CI](https://github.com/daydayup-xq/cns-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/daydayup-xq/cns-skills/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Agents](https://img.shields.io/badge/Agents-Claude%20Code%20%7C%20Codex%20%7C%20Antigravity%20%7C%20Cursor-2A8C6E.svg)](#-30-second-quick-start)
[![Venues](https://img.shields.io/badge/Venues-Cell%20%7C%20Nature%20%7C%20Science-D84A3A.svg)](#-two-decoupled-skills-one-coherent-pipeline)

</div>

---

AI agents can write plotting scripts and academic prose fast—but without hard physical geometry, font-fallback guards, palette discipline, and verification gates, their outputs suffer from clipped captions, silent `DejaVuSans` substitutions on headless Linux servers, rainbow clutter, ungrounded numbers, and repetitive AI phrasing.

**`cns-skills`** solves both halves of flagship scientific production across **all scientific and engineering disciplines** (physics, chemistry, materials, biology, medicine, earth science, and machine learning) through two cleanly decoupled skills that work **100% standalone** or connect natively via a server-to-local handoff package.

<p align="center">
  <img src="./examples/synthetic_showcase/assets/showcase_nature_183mm.png" alt="Synthetic 183 mm Nature double-column showcase rendered by cns-results-figure-skill" width="100%" />
</p>
<p align="center">
  <em>Synthetic 183.0 × 108.0 mm Nature-width showcase rendered by <code>examples/synthetic_showcase/generate_showcase.py</code>: bundled Helvetica-metric Nimbus Sans (zero fallbacks), focal-vs-baseline color hierarchy, orthogonal diverging gradient, slim edge-aligned colorbar, and full-res coordinate preservation under vector scale bars &amp; ROI boxes.</em>
</p>

---

## Why `cns-skills`?

- **Built for real cross-machine workflows**: Server plotting environments render crisp figures into one canonical `figures_final/FigX/` directory with machine-readable 4-section `README.md` summaries; optional `build_ai_handoff_package()` bundles everything into a lightweight ZIP for your local manuscript-writing agent.
- **Cross-disciplinary by design**: Zero domain lock-in or single-paper chart recipes—only universal flagship composition, visual hierarchy, statistical transparency, and editorial rigor laws.
- **Zero-pause engineering ergonomics**: Never stalls simple tasks with questionnaires; goes straight to plotting when your figure is clear, and runs surgical prose edits without ceremony when you only want a paragraph tightened.

---

## Two Decoupled Skills, One Coherent Pipeline

| Skill | Responsibility | Core Script & Runtime | Details |
|---|---|---|---|
| **`cns-results-figure-skill`** (`v2.3.0`) | Evidence triage (optional), exact millimeter CNS plotting, palette continuity, PyMuPDF vector/bounds QA, `FigX/` lifecycle, and writer handoff packaging | `cns_figure_kit.py` (`matplotlib`, `numpy`, `pillow`; optional `pymupdf`) | [SKILL.md](./skills/cns-results-figure-skill/SKILL.md) |
| **`cns-writing-skill`** (`v2.3.0`) | Empirical 5-habit venue calibration, `MANUSCRIPT_BLUEPRINT.md` compass, stage-gated drafting or surgical edits, BibTeX/DOI & hygiene checks, Dual-Lens blind review | `manuscript_hygiene.py` (**Python 3.9+ stdlib only**) | [SKILL.md](./skills/cns-writing-skill/SKILL.md) |

```text
  Compute Server / Data                             Local Machine / Manuscript
  ─────────────────────────────────────────────     ──────────────────────────────────────────
  Raw Experiments / CSVs                            01_OVERALL_STORY_AND_PLAN.md + Fig*/README.md
         │                                                 │
         ▼                                                 ▼
  [cns-results-figure-skill]                        [cns-writing-skill]
   ├─ Optional 4-Bucket Story Triage                 ├─ --scan-handoff auto-ingestion
   ├─ Exact mm Canvas + Bundled Nimbus Sans          ├─ Empirical 5-Habit Venue Calibration
   ├─ Visual-Anchor Fork (Hero vs Small-Multiples)   ├─ Phase 0–4 Stage-Gated or Surgical Mode
   ├─ Automated PyMuPDF + 3-Sec Visual Blind QA      ├─ Stdlib BibTeX / CrossRef DOI / Hygiene
   └─ Canonical figures_final/FigX/ & Handoff ZIP ──▶└─ Zero-Context Dual-Lens Blind Review
```

---

## 30-Second Quick Start

### 1. Clone and install into your AI agents

```bash
git clone https://github.com/daydayup-xq/cns-skills.git
cd cns-skills
python3 install.py
```

`install.py` requires **only Python 3.9+ standard library** and auto-detects existing agent directories:

```bash
python3 install.py --target claude       # -> ~/.claude/skills/
python3 install.py --target codex        # -> ~/.codex/skills/
python3 install.py --target antigravity  # -> ~/.gemini/config/skills/
python3 install.py --target cursor       # -> ~/.cursor/skills/
python3 install.py --workspace /path/to/repo  # -> <repo>/.agents/skills/
python3 install.py --list                # Inspect versions & detected paths
```

### 2. Install plotting runtime (figure skill only)

- **`cns-writing-skill`** runs with **zero** third-party Python dependencies.
- **`cns-results-figure-skill`** requires:

```bash
pip install matplotlib numpy pillow pymupdf
```

*(If `pymupdf` is omitted on a restricted machine, `cns_figure_kit.py` degrades cleanly and still binds bundled fonts and exports PDF/SVG/PNG.)*

---

## Core Engineering & Design Guarantees

### `cns-results-figure-skill`

- **Exact Physical Millimeters (`make_mm_figure`, `ax_mm`)**: Native presets for *Nature* (`89 / 120 / 183 mm`, lowercase bold **a, b, c**), *Cell* (`85 / 114 / 174 mm`), and *Science* (`57 / 120 / 180 mm`). Forbids `bbox_inches="tight"` so column widths and alignments never drift.
- **Bundled `NimbusSans-*.otf` & Zero `DejaVu` Fallback**: Registers Helvetica-metric OpenType fonts directly on headless Linux (`pdf.fonttype = 42`, `svg.fonttype = "none"`), catches raw Unicode subscripts/superscripts (`₁`, `₂`, `⁻`) before fallback occurs, detects touching horizontal headers (`< 1.8 pt` clearance), and flags excessive `> 16 mm` blank margins.
- **Visual-Anchor Fork (`Hero` vs. `Homogeneous Small-Multiples`)**: Gives a flagship discovery `45–60%` visual weight when one result leads—or automatically pivots to a tight, shared-limit homogeneous grid when no single dramatic case dominates and consistency across regimes carries the claim.
- **Zero-Pause Orthogonal Palettes & Visual Hierarchy**: Auto-persists workspace colors in `figures_final/palette.json` (`ensure_project_palette`), checks red-green deuteranopia separation, highlights focal vs. comparator baselines over a neutral slate ladder (`rank_tier_colors`), and keeps continuous colormaps perceptually orthogonal to categorical groups (`get_orthogonal_cmap`).
- **High-Res Imaging Plates + Vector Overlays**: `embed_raster_plate()` caps embedded rasters cleanly at `450 DPI` via Lanczos while keeping original full-resolution pixel coordinates intact for pure-vector `add_scale_bar()` and `add_roi_box()`.
- **Canonical Output Tree & Sibling Protection**: Keeps one tidy `figures_final/FigX/` directory (`Main.{pdf,svg,png}`, `FIGURE_LEGENDS.md`, 4-section `README.md`, `Extended_Data/`, `Source_Data/INDEX.csv`), protects untouched figures via SHA-256 (`snapshot_untouched_figures()` / `verify_untouched_figures()`), archives structural redesigns cleanly, and builds compact laptop-ready ZIPs on demand (`build_ai_handoff_package()`).

### `cns-writing-skill`

- **Adaptive Entry Router**: Jumps straight to targeted edits in **Express Surgical Mode** for paragraph polishing, or executes **Phases 0–4** (`Blueprint -> Stage Draft -> Hygiene + Blind Review -> User Checkpoint -> Whole-Paper Audit`) for full manuscripts—always honoring explicit user overrides.
- **Facts Are Sacred; Framing Is Co-Elevated**: Never invents metrics or citations; proactively proposes 1–2 elevated narrative theses when given raw `Fig*/README.md` files without a finalized story arc.
- **Empirical 5-Habit Venue Calibration (`Step 0.2`)**: Calibrates against recent (1–2 year) papers in the target journal across audience pitch radius, Results opening moves, method-to-insight split, evidence pacing, and benchmark/discovery balance.
- **Deterministic Stdlib Hygiene, BibTeX & DOI Checker (`manuscript_hygiene.py`)**:
  - `--scan-handoff` ingests figure handoff docs and claim guardrails automatically.
  - Hard-blocks (`exit 1`) on `[VERIFY]`/`TODO` placeholders, stray Markdown backticks in `.tex`, LaTeX `.log` errors, missing `.bib` citation keys, invalid CrossRef DOIs (`--verify-doi`), and out-of-order citations under `--strict-order`.
  - Tolerates normal mid-paper back-references during single-section drafts and reports em-dash density or uncited `.bib` keys as non-blocking warnings.
- **Host-Agnostic Zero-Context Dual-Lens Blind Review**: Evaluates each stage separately under **Lens A** (first-pass broad-peer readability) and **Lens B** (target-journal rigor, narrative fit & anti-defensive restraint) toward `>= 8.0 / 10` and zero blockers.

---

## Prompt Playbook

<details>
<summary><b>1. Direct Figure Production (Plot Immediately Without Extra Prompts)</b></summary>

```text
Use $cns-results-figure-skill to build Nature Fig. 2 from analysis/results.csv and imaging/plate.tif.
Show the workflow strip and scaling hierarchy in panel a, parity scatter in panel b, small-sample
distributions (n=10 replicates) in panel c, and orthogonal heatmap + scale-bar plate in panel d.
Export into figures_final/Fig2/ and run full audits.
```

</details>

<details>
<summary><b>2. Unsorted Experiments -> 4-Bucket Evidence Triage</b></summary>

```text
Use $cns-results-figure-skill in Evidence Triage mode on our experimental summaries in outputs/.
Sort all results into Main Spine (Fig. 1–4), Extended Data, Rebuttal Reserve, and Gap Alerts,
and write figures_final/STORY_OUTLINE.md before we plot.
```

</details>

<details>
<summary><b>3. Package Figures on Server -> Draft Manuscript Locally</b></summary>

```text
# Step A (On compute server):
Package figures_final/ into outputs/Manuscript_AI_Handoff.zip via cns_figure_kit.build_ai_handoff_package().

# Step B (On local laptop with the extracted handoff bundle):
Use $cns-writing-skill on ./Manuscript_AI_Handoff targeting Nature flagship format.
First run --scan-handoff and Step 0.2 venue calibration, present MANUSCRIPT_BLUEPRINT.md for approval
(Gate 0), then draft Results stage by stage.
```

</details>

<details>
<summary><b>4. Express Surgical Polish + BibTeX / Order Verification</b></summary>

```text
Use $cns-writing-skill in Express Surgical mode on sections/03_results.tex and refs.bib:
tighten prose clarity, eliminate defensive disclaimers, verify all citations and monotonic figure
order via manuscript_hygiene.py --bib refs.bib --strict-order, and keep exact reported metrics unchanged.
```

</details>

---

## Canonical Workspace Layout (`figures_final/`)

```text
figures_final/
├── palette.json                     # Project-wide locked palette + CVD check
├── STORY_OUTLINE.md                 # Optional high-level narrative spine across figures
├── Main_Figures_All.pdf             # Merged vector manuscript figures
├── Extended_Data_All.pdf            # Merged Extended Data PDF
└── Fig1/
    ├── Main.pdf / Main.svg / Main.png
    ├── README.md                    # Standardized 4-section writer handoff summary
    ├── FIGURE_LEGENDS.md            # Telegraphic caption (80–280 words per figure block)
    ├── Extended_Data/
    └── Source_Data/INDEX.csv
```

---

## Development, Testing & Release Packaging

```bash
# Run full unit, hygiene, packaging, and cross-disciplinary purity test suite
python3 -m unittest discover -s tests -v

# Verify showcase generation & audits in a clean temporary directory
python3 examples/synthetic_showcase/generate_showcase.py --check

# Build deterministic distribution ZIPs and SHA256SUMS.txt into dist/
python3 build.py
```

Contributions are welcome—please read [CONTRIBUTING.md](./CONTRIBUTING.md) first (especially the Cross-Disciplinary Universality and Zero-Leakage rules).

---

## License

- **Code, prompts, and documentation**: [MIT License](./LICENSE)
- **Bundled font files (`NimbusSans-*.otf`)**: URW++ GNU AGPL v3.0 **with the Font Embedding Exception** ([THIRD_PARTY.md](./THIRD_PARTY.md), [assets/fonts/LICENSE](./skills/cns-results-figure-skill/assets/fonts/LICENSE)). Embedding these fonts in generated PDFs/SVGs imposes **no** copyleft obligations on your figures or papers.

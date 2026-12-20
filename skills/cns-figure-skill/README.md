# `cns-figure-skill`

> **Status: Beta** (`v2.5.0-beta`) — figure conventions may still change.

A discipline-agnostic AI agent skill covering **all figures across a scientific manuscript** for *Cell*, *Nature*, *Science*, sub-journals, and top conferences through two clearly separated modes:

- **Mode 1 — Conceptual, Mechanism & Architecture Main Figures (`Fig. 1` / Graphical Abstract)**: Target-venue reference routing (defaults to the 3 CNS flagship journals *Cell/Nature/Science*, auto-matches CNS portfolio journals in the live **CNS Paper Figure Gallery**, and falls back to web search for external conferences/journals) + orthogonal **Visual Language (`V1–V3`) × Compositional Topology** routing + **22 curated multi-style CNS palettes** (multi-variant exploration pairs distinct style families with an AI-original palette and asks the user to confirm which palette to lock; unspecified single drafts pick subject-native colors for natural-color subjects such as anatomy or Earth) + optional text-free transparent AI icons (`slice_icon_sheet()`) + master **Frontend HTML/CSS/SVG assembly with TrueType Helvetica-metric `@font-face` (`0` Type 3 fonts)**, dual SVG & physical PDF print audits (`audit_svg_html()`, `audit_pdf_print()`), headless Chromium vector `Main.pdf`/`Main.svg`/`Main.png` export (`render_html_to_pdf_png()`), silent lossless `svgBlip` `.pptx` packaging (`package_svg_as_pptx()`), and `python-pptx` mm helpers (`make_cns_pptx()`, `audit_pptx_figure()`) for deep 1:1 native `.pptx` replication (`scripts/cns_fig1_kit.py`).
- **Mode 2 — Data-Driven Results Figures (`Fig. 2–N` / Extended Data)**: Exact physical millimeter geometry, bundled Helvetica-metric `Nimbus Sans`, immutable-once-locked workspace palettes (`ensure_project_palette(..., default_preset="auto", discipline=...)` picking randomly from 22 curated presets when unset, or accepting a subject-native preset/custom dict for natural-color subjects), Visual-Anchor Fork, optional `results` Gallery layout grounding & Composite Density Budget, exact-mm transparent semantic icons (`add_rgba_icon()`), task-native mini-schematics, honest statistical encoding, automated vector/font QA, and `Source_Data/` provenance (`scripts/cns_figure_kit.py`).

Full agent instructions live in [`SKILL.md`](./SKILL.md) and [`references/`](./references/).

## Figure Inspiration

New Mode 1 figures use target-venue benchmarks (skip on minor edits). Mode 2 layout benchmarking is optional. For covered venues use the companion **[CNS Paper Figure Gallery](https://daydayup-xq.github.io/cns-paper-figure-gallery/)** static Agent API (`13,048` published *Cell*, *Nature*, and *Science* figures — `8,270` hero/overview figures and `4,778` results figures) to benchmark hierarchy, density, typography scale, and motif-to-vector balance before drawing — reproducing publication craft, never another paper's content or data.

## Installation

Recommended (from the repository root):

```bash
python3 install.py --skill figure
```

Or copy this directory directly into your agent's skill folder (`~/.claude/skills/`, `~/.codex/skills/`, `~/.gemini/config/skills/`, or `~/.cursor/skills/`).

**Dependencies**:
- Core: `pip install matplotlib numpy pillow`
- Mode 1 vector export needs headless Chrome/Edge/Chromium. Install `pymupdf` for PDF font/bounds audits, PNG rasterization and PDF merging. PPTX creation requires `python-pptx`, with LibreOffice (`soffice`) for automated slide comparison. Report missing outputs and skipped checks.

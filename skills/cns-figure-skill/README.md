# `cns-figure-skill`

> **Status: Beta** (`v2.5.0-beta`) — figure conventions may still change.

A discipline-agnostic AI agent skill covering **all figures across a scientific manuscript** for *Cell*, *Nature*, *Science*, sub-journals, and top conferences through two clearly separated modes:

- **Mode 1 — Conceptual, Mechanism & Architecture Main Figures (`Fig. 1` / Graphical Abstract)**: Target-venue reference routing (defaults to the 3 CNS flagship journals *Cell/Nature/Science*, auto-matches CNS portfolio journals in the live **CNS Paper Figure Gallery**, and falls back to web search for external conferences/journals) + orthogonal **Visual Language (`V1–V3`) × Compositional Topology** routing + optional text-free transparent AI icons (`slice_icon_sheet()`) + master **Frontend HTML/CSS/SVG assembly with TrueType Helvetica-metric `@font-face` (`0` Type 3 fonts)**, dual SVG & physical PDF print audits (`audit_svg_html()`, `audit_pdf_print()`), headless Chromium vector `Main.pdf`/`Main.svg`/`Main.png` export (`render_html_to_pdf_png()`), silent lossless `svgBlip` `.pptx` packaging (`package_svg_as_pptx()`), and `python-pptx` mm helpers (`make_cns_pptx()`, `audit_pptx_figure()`) for deep 1:1 native `.pptx` replication (`scripts/cns_fig1_kit.py`).
- **Mode 2 — Data-Driven Results Figures (`Fig. 2–N` / Extended Data)**: Exact physical millimeter geometry, bundled Helvetica-metric `Nimbus Sans`, locked workspace palettes, Visual-Anchor Fork, optional `results` Gallery layout grounding & Composite Density Budget, exact-mm transparent semantic icons (`add_rgba_icon()`), task-native mini-schematics, honest statistical encoding, automated vector/font QA, and `Source_Data/` provenance (`scripts/cns_figure_kit.py`).

Full agent instructions live in [`SKILL.md`](./SKILL.md) and [`references/`](./references/).

## Figure Inspiration

Both modes connect optionally to the companion **[CNS Paper Figure Gallery](https://daydayup-xq.github.io/cns-paper-figure-gallery/)** static Agent API (`13,048` published *Cell*, *Nature*, and *Science* figures — `8,270` hero/overview figures and `4,778` results figures) to benchmark hierarchy, density, typography scale, and motif-to-vector balance before drawing — reproducing publication craft, never another paper's content or data.

## Installation

Recommended (from the repository root):

```bash
python3 install.py --skill figure
```

Or copy this directory directly into your agent's skill folder (`~/.claude/skills/`, `~/.codex/skills/`, `~/.gemini/config/skills/`, or `~/.cursor/skills/`).

**Dependencies**:
- Core: `pip install matplotlib numpy pillow`
- Optional: `pymupdf` (PDF font/bounds audit & PNG rasterization), headless Chrome/Edge/Chromium (vector PDF export for Mode 1 HTML/SVG), `python-pptx` + LibreOffice (`soffice`) for optional editable `.pptx` delivery. All optional tools degrade gracefully when absent.

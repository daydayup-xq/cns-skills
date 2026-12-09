# `cns-results-figure-skill` (v2.3)

A standalone, cross-disciplinary skill for triaging experimental results, designing, plotting, auditing, and packaging **Cell**, **Nature**, and **Science** (CNS) publication-ready results figures with physical-millimeter precision, universal visual hierarchy rules, and writer-ready `FigX/README.md` handoff bundles for `cns-writing-skill`.

## Key Capabilities

1. **Zero-Friction Adaptive Entry**: Goes straight to optimal plotting when the figure target is clear, and runs a **4-Bucket Evidence Triage** (`Main Spine`, `Extended Data`, `Rebuttal Reserve`, `Gap Alert`) whenever organizing unsorted experiments into `figures_final/STORY_OUTLINE.md`.
2. **Visual-Anchor Fork (`Hero Panel` vs `Homogeneous Small-Multiples`)**: Chooses between a dominant `45–60%` flagship Hero panel and a unified homogeneous small-multiple grid (when no single striking case dominates), paired with domain-agnostic layout primitives (`rank_tier_colors`, `add_reference_line`, `add_slim_colorbar`, `draw_workflow_node`, `draw_workflow_arrow`).
3. **High-Resolution Raster & Vector Overlays**: `embed_raster_plate()` (Lanczos cap at `450 DPI`) keeps PDFs compact while preserving full-resolution pixel coordinates for vector `add_scale_bar()` and `add_roi_box()`.
4. **Zero-Pause Orthogonal Palettes**: `ensure_project_palette()` auto-locks or reuses `figures_final/palette.json` without interrupting, flags low-contrast red-green custom pairs, and keeps continuous heatmaps orthogonal via `get_orthogonal_cmap()`.
5. **Graceful Cross-Machine Audits & Typography**: Ships `NimbusSans-*.otf` (Helvetica metrics), custom mathtext (`pdf.fonttype=42`, `svg.fonttype="none"`), PyMuPDF font/bounds/crowded-header checks (degrading gracefully if `pymupdf` is not installed), outer dead-whitespace hints (`> 16 mm`), and per-block `check_legend_completeness()` across Main + Extended Data legends.
6. **Canonical `figures_final/FigX/` & On-Demand Writer Handoff**: Standardized 4-section `FigX/README.md` (`format_fig_readme`) + telegraphic `FIGURE_LEGENDS.md` + optional `build_ai_handoff_package()` for `cns-writing-skill`.

## Package Structure

```text
cns-results-figure-skill/
├── SKILL.md
├── README.md
├── agents/openai.yaml
├── assets/fonts/
│   ├── NimbusSans-{Regular,Bold,Italic,BoldItalic}.otf
│   ├── COPYING
│   └── LICENSE
├── scripts/
│   └── cns_figure_kit.py
└── references/
    ├── composition-and-archetypes.md
    ├── schematics-icons-and-palettes.md
    ├── story-triage-and-handoff.md
    ├── text-economy-and-typography.md
    ├── visual-blind-review-prompt.md
    └── directory-and-archival-spec.md
```

## Installation

Recommended (from the repository root):

```bash
python3 install.py --skill figure
```

Or copy `cns-results-figure-skill/` manually into your agent skill directory:
- **Codex CLI**: `~/.codex/skills/cns-results-figure-skill/`
- **Antigravity**: `~/.gemini/config/skills/cns-results-figure-skill/`
- **Claude Code**: `~/.claude/skills/cns-results-figure-skill/`
- **Cursor**: `~/.cursor/skills/cns-results-figure-skill/`

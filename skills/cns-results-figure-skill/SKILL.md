---
name: cns-results-figure-skill
description: "Create, triage, plot, audit, and package Cell, Nature, and Science (CNS) publication-grade scientific results figures with millimeter precision, bundled Helvetica-metric fonts, zero-friction orthogonal palettes, visual-anchor selection (hero panel or homogeneous small-multiples), structured 4-section per-figure READMEs, canonical FigX directories, and optional AI manuscript handoff packaging."
license: "PolyForm-Noncommercial-1.0.0 (scripts & docs); AGPL-3.0 with font-embedding exception (assets/fonts)"
metadata:
  version: "2.3.0-beta"
  journals: "Cell, Nature, Science"
  runtime: "Python 3.9+ (matplotlib, numpy, pillow; optional pymupdf for PDF audit)"
---

# CNS Results Figure Skill (v2.3)

Build flagship **Cell**, **Nature**, and **Science** (CNS) results figures across any scientific or engineering discipline using exact physical millimeter geometry, bundled Helvetica-metric typography, universal visual hierarchy rules, automated audits, and writer-ready `FigX/README.md` handoff memory.

Works 100% standalone, ingests upstream verified `Source_Data/experiment_summary.csv` + `PROVENANCE.md` + `EXPERIMENT_STORY_HANDOFF.md` from **`cns-research-skill`** when present, and shakes hands natively with **`cns-writing-skill`** via `figures_final/STORY_OUTLINE.md`, 4-section `FigX/README.md`, `FIGURE_LEGENDS.md`, and optional `DATA_RESOURCES.md`.

**Importing the bundled kit from any working directory**: Add `<skill_dir>/scripts` (where `<skill_dir>` is the folder containing this `SKILL.md`) to `sys.path`:
```python
import sys
sys.path.insert(0, "<skill_dir>/scripts")
import cns_figure_kit as cns
```

---

## Step 0 — Adaptive Zero-Friction Entry

1. **Direct Plot Mode (Default)** — When the user specifies a figure, target dataset, or edit: skip story brainstorming immediately, select the optimal visual composition for that claim, build directly into `figures_final/FigX/`, and iterate on rendered PNGs.
2. **Evidence Triage Mode (On Request / Unsorted Experiments)** — Only when the user brings unsorted analyses or asks how to partition `Fig. 1–N`, run the **4-Bucket Triage** (`Main Spine` vs `Extended Data` vs `Rebuttal Reserve` vs `Missing Killer-Experiment Alert`) and save `figures_final/STORY_OUTLINE.md` ([references/story-triage-and-handoff.md](references/story-triage-and-handoff.md)).

---

## Step 1 — Pre-Plot Contract, Zero-Pause Palette & Color Orthogonality

Lock five basics silently before coding (read `figures_final/STORY_OUTLINE.md` or `MANUSCRIPT_BLUEPRINT.md` if present):

1. **Journal preset** (`nature` default): `nature` (`183 mm`, lowercase bold **a, b, c**), `cell` (`174 mm`, uppercase **A, B, C**), `science` (`180 mm`, uppercase **A, B, C**); keep heights within page caps (`234–247 mm`).
2. **Evidence tiers**: Assign `Tier 1 (Primary Story)` vs `Tier 2 (Support)` vs `Tier 3 (Controls -> Extended_Data/)`.
3. **Source Data integrity**: Plotted values must trace directly to `Source_Data/` files; protect sibling figures via `snapshot_untouched_figures()` / `verify_untouched_figures()`.
4. **Zero-Friction Workspace Palette & Baseline Ladder**:
   - Call `ensure_project_palette(project_root, default_preset=...)`. Reuses any existing workspace palette or auto-locks the best-matching preset into `figures_final/palette.json` without halting execution (`save_project_palette()` also records a contrast warning if a custom red/green pair collides). Note in one line at delivery that `palette.json` can be swapped.
   - Use `rank_tier_colors()` on multi-baseline (`>= 5`) comparisons (1 vivid focal hue + secondary comparator + neutral slate ladder, avoiding rainbow clutter), and `get_orthogonal_cmap(pal, kind=...)` when discrete groups share a canvas with continuous heatmaps ([references/schematics-icons-and-palettes.md](references/schematics-icons-and-palettes.md)).

---

## Step 2 — Visual-Anchor Fork & Balanced Physical Layout

1. **Choose the Visual Center of Gravity Strategy** ([references/composition-and-archetypes.md](references/composition-and-archetypes.md)):
   - **Anchor A (Dominant Hero Discovery)**: When one primary finding, mechanism, or quantitative relationship carries the claim, let it command `45–60%` footprint and peak chromatic contrast, supported by concise side panels.
   - **Anchor B (Homogeneous Small-Multiple Grid)**: When no single striking case dominates and evidence rests equally across conditions, regimes, cohorts, or benchmarks, **replace the single hero plot with a tight uniform grid of identically sized subplots** sharing bounds, reference lines (`add_reference_line`), collapsed interior ticks, and one perimeter key/colorbar.
2. **Balanced Fullness & Honest Dynamic Range**:
   - Use fixed mm geometry (`make_mm_figure`, `ax_mm`; **never** `bbox_inches="tight"`), slim edge-aligned colorbars (`add_slim_colorbar`), white halos (`edgecolor="#FFFFFF"`) on foreground points over dense backgrounds, explicit percentile color clipping where outliers would wash out dynamic range, individual points overlaid whenever `n <= 15`, and `< 16 mm` outer blank margins.
   - For high-resolution physical or biological imaging plates, use `embed_raster_plate(..., max_dpi=450)` + pure-vector `add_scale_bar()` and `add_roi_box()`.

---

## Step 3 — Workflow Micro-Schematics & AI-Generated Icons

- When introducing an unfamiliar apparatus, protocol, or benchmark, open with a flat 3–4 step micro-schematic (`Input -> Intervention -> Readout`) via `draw_workflow_node()` / `draw_workflow_arrow()`.
- Whenever schematic silhouettes, instruments, or specimen icons are needed, generate **text-free flat `#FFFFFF` artwork** (`#303A40` outlines, harmonized muted fills), trim with `crop_white_bg_icon()`, overlay vector `Nimbus Sans` text (pure-vector fallback if offline), and enforce strict 1-icon-per-concept uniqueness across hierarchy levels.

---

## Step 4 — Three-Tier Detail Routing & Bundled Typography

1. **Tier 1 (Canvas)**: `2–5` word titles (`<= 42` chars axis labels), `1–2` concise stats callouts, and explicit directional `Δ` sign conventions.
2. **Tier 2 (`FIGURE_LEGENDS.md`)**: Telegraphic `80–280` words per figure (`Main` and each `Extended Data` figure audited independently per block by `check_legend_completeness()`) covering subject, `n`, dispersion/error-bar definition (`SD/SEM/CI/IQR`), and statistical tests (or `"All panels are descriptive."`).
3. **Tier 3 (`FigX/README.md`)**: Always write/update the standardized 4-section `FigX/README.md` via `format_fig_readme()`.
4. **Zero-Fallback Font Discipline**: `install_cns_style()` registers bundled `NimbusSans-*.otf` (`pdf.fonttype=42`, `svg.fonttype="none"`). Forbid raw Unicode sub/superscripts (`₁`, `₂`, `₀`, `⁺`, `⁻`) — use Matplotlib mathtext (`r"$\log_{10}$"`) and Unicode `−`.

---

## Step 5 — Canonical `figures_final/FigX/` & On-Demand Handoff Packaging

Keep all final files inside **one canonical directory** (`figures_final/Fig1/`, `Fig2/`, ...). Archive structural redesigns with `archive_superseded_figure()`, purge stale drafts with `cleanup_scratch_files()`, verify `verify_source_data_index()`, and call `rebuild_combined_pdfs()`. Only when the user asks to package for a local/writing AI, call `build_ai_handoff_package()` ([references/directory-and-archival-spec.md](references/directory-and-archival-spec.md)).

---

## Step 6 — Automated + Tiered Visual QA Loop

1. Always export via `export_and_audit(fig, out_prefix, expected_data_sig=sig)`: enforces data-signature invariance, `NimbusSans` fonts (`pymupdf` audited cleanly when installed, degrading gracefully if absent), `outside_text == []`, `unicode_issues == []`, and advisory checks for touching horizontal headers (`crowded_labels`) and `> 16 mm` outer dead whitespace.
2. **Tiered Visual Check**: Always inspect every rendered PNG directly; run 1 round of zero-context multimodal blind review ([references/visual-blind-review-prompt.md](references/visual-blind-review-prompt.md)) on newly designed `Main` figures unless fast direct delivery is requested.

### Reference Library
- [references/composition-and-archetypes.md](references/composition-and-archetypes.md) — CNS dimensions, Visual-Anchor Fork (`Hero` vs `Small-Multiples`), universal composition principles, and imaging overlays.
- [references/schematics-icons-and-palettes.md](references/schematics-icons-and-palettes.md) — Zero-pause palettes, `rank_tier_colors`, orthogonal heatmaps, workflow micro-schematics, and AI text-free icons.
- [references/story-triage-and-handoff.md](references/story-triage-and-handoff.md) — 4-bucket triage, `STORY_OUTLINE.md`, 4-section `README.md`, and on-demand writer handoff packaging.
- [references/text-economy-and-typography.md](references/text-economy-and-typography.md) — Concise text budgets, Nimbus mathtext rules, numeric alignment, and `check_legend_completeness()`.
- [references/visual-blind-review-prompt.md](references/visual-blind-review-prompt.md) — Tiered 3-second visual blind review rubric.
- [references/directory-and-archival-spec.md](references/directory-and-archival-spec.md) — `figures_final/FigX/` schema, archival lifecycle, and optional R equivalence.

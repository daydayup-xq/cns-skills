---
name: cns-figure-skill
description: "Unified full-manuscript scientific figure skill for Cell, Nature, Science (CNS), sub-journals, and top conferences. Cleanly routes between two dedicated engines sharing one locked palette and writer handoff: Mode 1 (Figure 1, study overview, mechanism, architecture, and graphical abstracts via live CNS Gallery anchoring, orthogonal Visual Language x Compositional Topology routing, optional text-free transparent AI icons, Frontend HTML/CSS/SVG with TrueType Helvetica-metric fonts, vector PDF/SVG/PNG, and on-demand editable PPTX) and Mode 2 (data-driven composite results figures Fig. 2-N in exact-mm Matplotlib/Nimbus Sans vector geometry with Source_Data provenance, optional composite density guidance, semantic icons, and task-native mini-schematics)."
license: "PolyForm-Noncommercial-1.0.0 (scripts & docs); AGPL-3.0 with font-embedding exception (assets/fonts)"
metadata:
  version: "2.5.0-beta"
  journals: "Cell, Nature, Science, sub-journals, top conferences"
  runtime: "Python 3.9+ (matplotlib, numpy, pillow; optional pymupdf, Chrome/Edge headless, python-pptx)"
---

# CNS Figure Skill (`cns-figure-skill` v2.5) — Unified Fig. 1 & Results Figure Suite

Create publication-grade **Cell**, **Nature**, **Science** (CNS), sub-journal, and top-conference figures across any scientific or engineering discipline using **one skill with two strictly separated rendering workflows**.

**Shared palette rule**: If `figures_final/palette.json` already exists, both modes reuse it. Otherwise, Mode 1 lets exploratory variants choose distinct palettes and locks the chosen winner via `save_project_palette()`, while Mode 2 auto-locks silently via `ensure_project_palette()`.

```python
import sys
sys.path.insert(0, "<skill_dir>/scripts")
import cns_figure_kit as cns   # Mode 2: exact-mm Matplotlib plots, shared palette, legends & handoff
import cns_fig1_kit as fig1    # Mode 1: HTML/SVG, PPTX export + shared Gallery, icon-slicing & PDF print audits
```

---

## Step 0 — Clear Route Decision (Choose One Mode Before Reading Further)

Inspect the user's inputs and pick **the matching mode immediately** — never mix Mode 1's HTML/SVG workflow into quantitative plotting, and never fabricate data panels inside conceptual Fig. 1s:

| User Input & Figure Role | Mode to Use | Primary Engine & Script | Read Only | Hard Boundary |
|---|---|---|---|---|
| **Figure 1 / Overview / Mechanism / Architecture / Graphical Abstract** *(text, abstract, methods, or code + optional reference image; conceptual, mechanistic, or structural)* | **Mode 1: Conceptual & Overview Figure** | **Frontend HTML/CSS + inline SVG** (`cns_fig1_kit.py`: `search_gallery_inspiration(target_venue=...)`, `wrap_cns_svg_html`, `audit_svg_html`, `render_html_to_pdf_png`, `audit_pdf_print`, optional `slice_icon_sheet`, optional `package_svg_as_pptx` / `make_cns_pptx`) | [references/fig1-overview-and-pptx.md](references/fig1-overview-and-pptx.md) + Mode 1 section of [references/visual-blind-review-prompt.md](references/visual-blind-review-prompt.md) | On a new Fig. 1, ask in one line whether to explore `2–3` distinct `(Visual Language, Topology)` variants or build `1` direct draft (unless already specified or editing); benchmark against the target venue (CNS flagships default, Gallery auto-match, or web search for external venues); skip Mode 2 steps; **never fabricate data** |
| **Quantitative Results Figure (`Fig. 2–N` / Extended Data)** *(concrete `CSV`/`JSON`/`Source_Data/`/imaging plates; empirical plots, heatmaps, distributions, benchmarks — optionally opened with a compact `~20–30%` task-native mini-schematic)* | **Mode 2: Data-Driven Results Figure** | **Exact-mm Matplotlib vector** (`cns_figure_kit.py`: `make_mm_figure`, `ax_mm`, `install_cns_style`, `export_and_audit`, optional `add_rgba_icon`) | **Mode 2 (Steps 1–5) below** + `composition-and-archetypes.md`, `schematics-icons-and-palettes.md` | Skip Mode 1 HTML/SVG pipeline; never replace empirical plots with AI-generated imagery |
| **Hybrid Figure** *(Fig. 1 combining a major conceptual schematic WITH verified `Source_Data/` or headline paper numbers)* | **Mode 1 Shell + Verified Empirical Panels** | Follow the Hybrid Assembly Recipe in [references/fig1-overview-and-pptx.md](references/fig1-overview-and-pptx.md) (exact-scale SVG for compact 2–6 metric teasers; exact-mm Mode 2 Matplotlib embeds for full `Source_Data/` plots) | Both relevant references | Every plotted value must trace to real data or manuscript numbers; zero fabricated curves or ticks |
| **Unsorted Experiments (`"Plan Fig. 1–N"`)** | **Mode 0: Evidence Triage** | 4-Bucket Triage → `figures_final/STORY_OUTLINE.md` (pause for author confirmation unless asked to plan & render in one pass) | [references/story-triage-and-handoff.md](references/story-triage-and-handoff.md) | Skip triage whenever the user already specifies which figure to build |

---

## Mode 2 (Steps 1–5) — Data-Driven Results Figures

*(Use only when plotting verified quantitative data or imaging plates. For Mode 1 conceptual/Fig. 1 figures, jump directly to [references/fig1-overview-and-pptx.md](references/fig1-overview-and-pptx.md) and the Shared Delivery Contract below.)*

### Step 1 — Pre-Plot Contract, Data Integrity & Zero-Pause Palette

Lock four basics silently before coding (read `figures_final/STORY_OUTLINE.md` or `MANUSCRIPT_BLUEPRINT.md` if present):

1. **Journal preset** (`nature` default): `nature` (`89/120/183 mm`, lowercase bold **a, b, c**), `cell` (`85/114/174 mm`, uppercase **A, B, C**), `science` (`57/120/180 mm`, uppercase **A, B, C**), `conference` (`82/120/170 mm`, bold **(a), (b)** or **a, b**); keep heights within page caps (`230–247 mm`).
2. **Evidence tiers & encoding honesty**: Assign `Tier 1 (Primary Story)` vs `Tier 2 (Support)` vs `Tier 3 (Controls -> Extended_Data/)`. Never silently bridge missing (`NaN`) observations across gaps, keep bar baselines at zero, compute repeated-measure error bands over independent sampling units (`n`), and record justified row exclusions before/after counts.
3. **Source Data integrity**: Plotted values must trace directly to `Source_Data/` files; protect sibling figures via `snapshot_untouched_figures()` / `verify_untouched_figures()`.
4. **Zero-Friction Workspace Palette & Baseline Ladder**:
   - Call `ensure_project_palette(project_root, default_preset=...)` to reuse or auto-lock `figures_final/palette.json` without pausing. Note in one line at delivery that `palette.json` can be swapped.
   - Use `rank_tier_colors()` on multi-baseline (`>= 5`) comparisons and `get_orthogonal_cmap(pal, kind=...)` whenever discrete groups share a canvas with continuous heatmaps ([references/schematics-icons-and-palettes.md](references/schematics-icons-and-palettes.md)).

### Step 2 — Visual-Anchor Fork, Optional Composites & Balanced Physical Layout

1. **Choose the Visual Center of Gravity Strategy** ([references/composition-and-archetypes.md](references/composition-and-archetypes.md)):
   - **Anchor A (Dominant Hero Discovery)**: Let one primary finding command `45–60%` footprint and peak chromatic contrast, flanked by concise side panels.
   - **Anchor B (Homogeneous Small-Multiple Grid)**: When evidence rests equally across parallel conditions/regimes/benchmarks, use a tight uniform grid of identically sized subplots with shared bounds, `add_reference_line`, collapsed interior ticks, and one perimeter key/colorbar.
   - *(Optional)* Ground multi-panel rhythm in real published results layouts via `fig1.search_gallery_inspiration(section="results", target_venue=...)` (defaults to CNS flagships, auto-matches CNS publishers/journals, or prompts web search for external venues), and consider high-density **composite panels** (distribution + raw points, matrix + aligned marginal tracks, scatter + marginal/inset, paired contrast + `Δ` strip, multi-track profile) whenever they add distinct signal within the **Composite Density Budget** (`<= 2–3` layers/panel, zero clutter).
2. **Balanced Fullness & Honest Dynamic Range**:
   - Use fixed mm geometry (`make_mm_figure`, `ax_mm`; **never** `bbox_inches="tight"`), slim edge-aligned colorbars (`add_slim_colorbar`), white halos on foreground points over dense clouds, explicit percentile clipping when outliers wash out dynamic range, individual points whenever `n <= 15`, and `< 16 mm` outer blank margins.
   - For high-resolution physical, biological, or domain-tool imaging plates (e.g., microscopy, EM, 3D structure renders), use `embed_raster_plate(..., max_dpi=450)` + pure-vector `add_scale_bar()` and `add_roi_box()`.

### Step 3 — Task-Native Mini-Schematics & Semantic Icons (Inside Data Figures)

- When a results figure benefits from clarifying an experimental setup, downstream evaluation split, or multi-system/multi-species comparison, pair a compact, borderless **task-native mini-schematic** (typically `~20–30%` area — depict the concrete physical setup, split mask, waveform/signal contrast, state transition, or borderless timeline; **avoid generic `[Box]→[Box]` flowcharts** and zero invented numbers) and/or subtle text-free transparent **semantic logos** (`slice_icon_sheet()` / `crop_white_bg_icon()` + exact-mm `add_rgba_icon()`, `3.5–7 mm`) alongside the empirical panels ([references/schematics-icons-and-palettes.md](references/schematics-icons-and-palettes.md)).

### Step 4 — Three-Tier Detail Routing & Bundled Typography

1. **Tier 1 (Canvas)**: `2–5` word titles (`<= 42` chars axis labels), `1–2` concise stats callouts, and explicit directional `Δ` sign conventions.
2. **Tier 2 (`FIGURE_LEGENDS.md`)**: Telegraphic `80–280` words per figure (`Main` and each `Extended Data` block audited independently by `check_legend_completeness()`) covering subject, `n`, dispersion/error-bar definition (`SD/SEM/CI/IQR`), and statistical tests (or `"All panels are descriptive."`).
3. **Zero-Fallback Font Discipline**: `install_cns_style()` registers bundled `NimbusSans-*.otf` (`pdf.fonttype=42`, `svg.fonttype="none"`). Forbid raw Unicode sub/superscripts (`₁`, `₂`, `₀`, `⁺`, `⁻`) — use Matplotlib mathtext (`r"$\log_{10}$"`) and Unicode `−`.

### Step 5 — Mode 2 Automated + Tiered Visual QA Loop

1. Always export via `export_and_audit(fig, out_prefix, expected_data_sig=sig)`: enforces data-signature invariance, `NimbusSans` fonts (`pymupdf` audited when installed, degrading gracefully if absent), `outside_text == []`, `unicode_issues == []`, and advisory checks for crowded headers and `> 16 mm` outer dead whitespace. Optional secondary check: `fig1.audit_pdf_print()` verifies zero Type 3 fonts and zero line/curve-through-text crossings.
2. **Tiered Visual Check**: Always inspect every rendered PNG directly; run 1 round of zero-context multimodal blind review ([references/visual-blind-review-prompt.md](references/visual-blind-review-prompt.md)) on newly designed `Main` figures unless fast direct delivery or a minor tweak is requested.

---

## Shared Delivery Contract (Both Modes)

1. **Canonical `figures_final/FigX/` Bundle**: Keep final deliverables inside one live slot (`Main.pdf`, `Main.svg`, `Main.png`, `FIGURE_LEGENDS.md`, and standardized 4-section `README.md` via `format_fig_readme()`). For pure conceptual Mode 1 legends, call `check_legend_completeness(..., descriptive_only=True)`.
2. **Lifecycle & Hygiene**: Protect sibling figures (`snapshot_untouched_figures` / `verify_untouched_figures`), archive structural redesigns (`archive_superseded_figure`), purge stale drafts (`cleanup_scratch_files`, keeping `Fig1/concepts/`), verify `Source_Data/INDEX.csv` whenever empirical data exist, and call `rebuild_combined_pdfs()`. Only when the user asks to package for a writing AI, call `build_ai_handoff_package()` ([references/directory-and-archival-spec.md](references/directory-and-archival-spec.md)).
3. **On-Demand Editable Files**: Default `Main.svg` and `Main.pdf` open losslessly in Illustrator, Inkscape, Affinity, and Figma. For `.pptx`, either run silent zero-popup `fig1.package_svg_as_pptx()` (official Office `svgBlip` + materialized arrowheads, ~99% fidelity; right-click `Convert to Shape` in PowerPoint/WPS) or — for deep native text-box/connector editing without clicking Convert to Shape — have a frontier model **1:1 replicate** the approved `Main.png` natively via `python-pptx` (`fig1.make_cns_pptx()` / `add_mm_*()`), reusing `palette.json`, `Fig1_source.html`, and sliced icons in `concepts/`, verified via `fig1.audit_pptx_figure()` + `fig1.make_side_by_side_diff()`.

---

### Reference Library
- [references/fig1-overview-and-pptx.md](references/fig1-overview-and-pptx.md) — **Mode 1**: Fig. 1 / Overview / Mechanism / Architecture / Graphical Abstract pipeline (live CNS Gallery anchoring, orthogonal Visual Language × Topology routing, Hybrid recipe, HTML/CSS/SVG export, dual audits & editable `.pptx`).
- [references/composition-and-archetypes.md](references/composition-and-archetypes.md) — **Mode 2**: CNS & conference dimensions, Visual-Anchor Fork (`Hero` vs `Small-Multiples`), optional `results` Gallery grounding & Composite Density Budget, and imaging overlays.
- [references/schematics-icons-and-palettes.md](references/schematics-icons-and-palettes.md) — Shared palettes, `rank_tier_colors`, orthogonal heatmaps, task-native mini-schematics, and exact-mm transparent semantic icons.
- [references/story-triage-and-handoff.md](references/story-triage-and-handoff.md) — Mode 0 4-bucket triage, `STORY_OUTLINE.md`, 4-section `README.md`, and on-demand writer handoff packaging.
- [references/text-economy-and-typography.md](references/text-economy-and-typography.md) — Concise text budgets, Nimbus mathtext rules, numeric alignment, and `check_legend_completeness()`.
- [references/visual-blind-review-prompt.md](references/visual-blind-review-prompt.md) — Tiered 3-second visual blind review rubric (Mode 2) & Fact-Only Proofreader / Aesthetic Craft Review (Mode 1).
- [references/directory-and-archival-spec.md](references/directory-and-archival-spec.md) — `figures_final/FigX/` schema (Mode 1 & Mode 2), archival lifecycle, and optional R equivalence.

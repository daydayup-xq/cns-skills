# Mode 1 — Conceptual, Mechanism & Architecture Main Figures (Fig. 1 / Graphical Abstract)

Use **Mode 1** whenever the user brings **text descriptions** (paper body, abstract, methods, architecture/mechanism notes) plus **optional reference figure(s)** to design a **Figure 1, study overview, mechanism schematic, architecture diagram, or graphical abstract** for *Cell*, *Nature*, *Science*, sub-journals, or top conferences. *(For quantitative data figures driven by `Source_Data/` CSVs or imaging plates, stay in **Mode 2** in `SKILL.md`.)*

**Core Architectural Principles (High-Trust, Minimal Rules)**:
1. **Honest Evidence Boundary (Zero Fabricated Results)**: Figure 1 presents the work as a whole — *it may include real results when verified `Source_Data/` or manuscript numbers exist, and unquantified qualitative sketches (e.g., schematic `ΔG` energy profile, band curve, or geographic silhouette with zero fake numeric ticks) are completely legal, but it must NEVER fabricate synthetic quantitative data panels (invented `n`, `P` values, percentages, or fake numeric plots).*
2. **Orthogonal Style Routing (`Visual Language` × `Compositional Topology`)**: Choose a **Visual Language** (surface & palette grammar) independently from **Compositional Topology** (dictated by the paper's logic, width per [journal preset](composition-and-archetypes.md), including `57 mm` for Science single-column, free flow-driven aspect ratio):

| Visual Language | Surface & Rendering Grammar | Palette Voice |
|---|---|---|
| **V1 · Open Technical Linework** | Pure `#FFFFFF` canvas, zero background card washes, crisp `0.5–0.9 pt` geometry, hairline dashed grouping only where needed | Monochrome slate/graphite + 1–2 razor-sharp focal accents |
| **V2 · Tonal Editorial Wash** | Borderless ultra-pale tonal zones (`ink → mid → mist`, `5–12%` fills, zero heavy outlines) separating stages, depths, or states | 2 harmonious dominant hues + 1 muted supporting accent |
| **V3 · Illustrated Scientific Plate** | Soft-matte organic, anatomical, specimen, or apparatus motifs (text-free transparent icons or shaded multi-layer SVG paths) bridged by clean vector callouts or zoom cones | Muted natural palette anchored to the motifs |

   - **Compositional Topologies** *(combine freely with V1–V3)*: **Unified Flow** (continuous pipeline/architecture, zero panel letters) · **Paradigm Contrast** (muted baseline/problem vs. focal method) · **Cycle / Multi-Scale Zoom** (closed catalytic/feedback loop or macro→micro zoom cones) · **Staged Multi-Panel** (asymmetric 2–4 panels with bold journal letters).
   - *(For abstract algorithmic/mathematical work where V3 motifs feel contrived, explore V1 vs. V2 across two distinct Topologies.)*
3. **Hybrid Figure Assembly (Conceptual + Verified Empirical Data)**:
   - Compact headline teasers (`2–6` verified manuscript numbers/bars/lollipops) may be drawn programmatically at exact zero-anchored scale inside the Mode 1 SVG for unified typography.
   - Full empirical panels backed by `Source_Data/` CSVs (distributions, heatmaps, scatters) should be materialized in `Source_Data/`, rendered at exact sub-panel mm via **Mode 2** Matplotlib (`export_and_audit()`), and embedded `1:1` mm into the Mode 1 HTML/SVG shell (`preserveAspectRatio="xMidYMid meet"`).
4. **Right Engine & On-Demand Editable Delivery**:
   - Build master layout, vector schematics, and typography in **Frontend HTML/CSS + inline SVG** (`wrap_cns_svg_html(..., prefer_truetype=True)`, verify zero Type 3 glyph programs in the PDF) exporting exact physical-mm vector **`Main.pdf` + `Main.svg`** (directly editable in Illustrator, Inkscape, Affinity, Figma) and 300 DPI **`Main.png`**.
   - Export `.pptx` only on request using the two routes in Stage 4.

---

## Stage 1 — Target-Venue & Live CNS Paper Figure Gallery Anchoring

Skip on minor surgical edits to an existing Fig. 1. For new figures, anchor layout richness, typography scale, and motif restraint against **real published figures from the target venue** (never copy another paper's composition or content):

1. **Priority 1 — User Reference(s)**: Inspect user-supplied reference figures and note their visual craft.
2. **Priority 2 — Target-Venue Routing (CNS Flagships Default → Gallery Auto-Match → Web Search Fallback)**:
   - **Default (no venue specified)**: automatically benchmarks against the **three CNS flagship journals (*Cell*, *Nature*, *Science*)** (`tier="flagship"`).
   - **Target journal/publisher inside CNS Gallery** (*Nature* / *Nature Portfolio*, *Science* / AAAS, *Cell* / *Cell Press*): pass `target_venue="..."` to `search_gallery_inspiration()` to automatically match that publisher/journal inside the 13,048-figure index (fall back to `pattern="graphical-abstract"` if `mechanism` returns field photographs).
   - **Target journal/conference outside CNS Gallery** (e.g., *ICLR*, *NeurIPS*, *ICML*, *CVPR*, *ACL*, *Lancet*, *NEJM*, *JACS*, *PRL*, *PNAS*): `search_gallery_inspiration(target_venue=...)` returns `venue_in_gallery=False` (`reference_source="web-search"`) — **search the web directly** (arXiv HTML, OpenReview, or open-access journal articles) for 2–3 recent published figures from that exact target venue as visual benchmarks.
   ```python
   import sys
   sys.path.insert(0, "<skill_dir>/scripts")
   import cns_fig1_kit as fig1

   res = fig1.search_gallery_inspiration(
       discipline="bio-med",     # bio-med | mat-chem | energy-env | phys-eng | ai-comp | inter-soc
       pattern="mechanism",      # graphical-abstract | mechanism | pipeline | multipanel | characterization
       target_venue=None,        # None -> CNS flagships (Cell/Nature/Science); or e.g. "Nature Methods" / "ICLR"
       limit=6,
   )
   if res["ok"] and res["venue_in_gallery"] and res["items"]:
       refs = fig1.download_gallery_refs(res["items"], out_dir="figures_final/Fig1/concepts/gallery_refs", limit=3)
   ```
   Verify the returned journal and tier before claiming an exact match. Filters can fall back to broader results. For `venue_in_gallery=False`, perform the web search above. If offline or no suitable references are available, report the gap and use supplied references and the craft rules below.

---

## Stage 2 — Style-Count Gate & Multi-Style Independent Exploration

1. **Default One-Line Style-Count Question (New Fig. 1 Only)**:
   - Unless the user already specified a count/style or asked for a surgical edit to an existing Fig. 1, ask **one concise question** before generating:
     > *"Would you like **2–3 distinct style variants** (combining different Visual Languages `V1–V3` and Topologies) to compare side-by-side, or **1 direct draft**?"*
2. **Brief, Palette & Font Scale**: Distill the paper's core 1-sentence claim, verify every module, mechanism, notation, and arrow against the manuscript/codebase, and compute exact print scaling via `compute_svg_font_scale(W_MM, viewbox_width)` (returns printed `pt` and `0.4 pt` stroke floors).
   - Apply the [shared palette rule](../SKILL.md) before drafting, including for Hybrid panels. Keep any existing lock unchanged.
3. **Text-Free Illustration & Motif Factory (Recommended for Concrete Physical / Natural / Biological Entities)**:
   - When a figure depicts complex real-world entities (biological organs/organisms, physical apparatus, geographic/ecological systems, or domain-specific emblems) and an image-generation tool is available, prefer generating `1–2` strictly text-free `#FFFFFF` soft-matte scientific illustration sheets (2–3 wide-spaced editorial motifs per sheet; attach the first sheet as a style anchor if generating a second sheet), and include at least one `V3` candidate when exploring `2–3` variants on such subjects. Extract transparent RGBA assets via `slice_icon_sheet(..., include_data_uri=True)`.
   - *Pure-vector / no-imagegen fallback*: Represent the subject through authentic domain structure (continuous physical cross-sections, layered spatial gradients, crisp technical geometry, or real projected vector contours) rather than simplistic hand-coded clip-art silhouettes.
4. **Parallel Divergent Artists (When Exploring `2–3` Variants)**:
   - Assign each parallel artist a **distinct `(Visual Language, Topology)` pair** (e.g., `(V1, Unified Flow)` vs. `(V2, Paradigm Contrast)` or `(V3, Cycle / Multi-Scale Zoom)`), a different target-venue benchmark when available, and full freedom over width and aspect ratio (each writing a `<= 5`-sentence `plan.md` first). For an unlocked project, assign palettes via the [multi-variant protocol](schematics-icons-and-palettes.md) before dispatch. Keep candidates in memory until confirmation.
   - Stitch rendered PNGs with `make_concept_contact_sheet()`, **explicitly list each variant's palette swatches/HEX codes**, and **ask the user to confirm both the layout direction and which palette to lock** on unlocked projects (mix-and-match allowed). Lock the confirmed winner immediately via `fig1.save_project_palette(project_root, winner)`. With an existing lock, ask only about layout.

---

## Stage 3 — Publication Craft & SVG Micro-Playbook

1. **Positive SVG Craft**:
   - Pick a clean `viewBox` (`~5–7 px/mm`, e.g., `915`–`1120` wide for full column) and check `compute_svg_font_scale(W_MM, viewbox_width)` before placing strokes (`>= recommended_min_stroke_px_0_4pt`; watch out for `<g transform="scale(...)">` shrinking strokes!) and text (`8 pt` bold panel letters, `6.5–7.0 pt` primary labels, `5.2–6.0 pt` secondary annotations).
   - Use compact `<marker>` arrowheads (`4–7 px`) with **`refX` placed inside the wide base** (e.g., `fig1.svg_arrow_marker_def("arr", "#1F2429")` with `refX="1.8"` + `stroke-linecap="butt"`, terminating the line `~5 px` before the target — never place `refX` near the narrow tip or the stroke will poke out past the arrowhead!), orthogonal or gentle Bézier connectors keeping `>= 3 px` clearance from text/nodes, and solid vs. dashed strokes for primary vs. secondary/feedback flows.
   - Build depth through subtle `<linearGradient>` shading or `5–12%` opacity tonal washes rather than heavy borders or drop shadows.
2. **Zero Top Banner & Heading Restraint**: Never render a top figure title banner, `"Figure 1"`, or journal/conference names on the canvas. Start at `2–3%` tight margins. Label multi-panel figures (`>= 2` panels) with crisp `8 pt` bold panel letters (`a, b, c` Nature / `A, B, C` Cell & Science / `(a), (b)` Conference) without sentence-long bold headings; for a single unified continuous schematic, **omit panel letters entirely**. Move prose to `FIGURE_LEGENDS.md`.
3. **Visual Craft & Anti-Slop Guardrails**:
   - **No middle-dot (`·`) phrase chaining** (avoid `"20 ms bins · 39 phonemes · CTC"` — use clean line breaks or short labels).
   - **Semantic necessity & craft fidelity for icons/motifs**: Include an icon or emblem only when it represents a real entity in the paper (e.g., an agent emblem in an agent paper, an organ in physiology, an instrument in physics) — never as decorative filler for abstract terms, and never oversized over scientific structure. Never substitute crude low-fidelity clip-art (rudimentary geometric stick-figures, rough low-vertex hand-typed maps/anatomy, or generic slide pictograms) for complex real-world entities.
   - **Domain framing over slide-deck chrome**: Avoid thick uniform cartoon outlines, heavy gray T/cross grid dividers, nested box-in-box clutter, and decorative stacked card/banner walls when continuous spatial structure or open technical whitespace fits the science better.
   - **Visual structure over prose boxes**: Convey mechanisms through spatial flow, state transitions, and visual structure rather than multi-line prose bullet lists stuffed inside boxes; keep node labels concise (typically 1–2 short lines).
4. **TrueType Print Fonts & Exact Subscripts**:
   - Wrap via `wrap_cns_svg_html(svg_markup, width_mm=W_MM, journal=JOURNAL, embed_fonts=True, prefer_truetype=True)` (prefers Helvetica-metric TrueType fonts and falls back to bundled `NimbusSans-*.otf` on bare servers).
   - Keep body `<text>` within `5.0–9.0 pt` printed size; use `<tspan dy="..." font-size="...">` for sub/superscripts and true minus `−`. Forbid raw Unicode `₁₂₀⁺⁻` and rare math glyphs absent from standard Helvetica/Arial TrueType (`∈`, `∝`, `⇌`, script `𝒜`) that trigger Chromium Type 3 fallback — draw arrows/symbols as SVG paths or standard ASCII/Greek so `type3_count == 0`.
   - Set `preserveAspectRatio="xMidYMid meet"` on every `<image>` element.

---

## Stage 4 — Dual Deterministic Audits, Export & Decoupled Proofreading

1. **Static SVG Audit + Headless Vector Export + Physical PDF Print Audit**:
   ```python
   from pathlib import Path

   W_MM, JOURNAL = 183.0, "nature"  # e.g. 174/'cell', 180/'science', 170 or 82/'conference'
   html_str = fig1.wrap_cns_svg_html(svg_markup, width_mm=W_MM, journal=JOURNAL, embed_fonts=True, prefer_truetype=True)
   html_path = Path("figures_final/Fig1/Fig1_source.html")
   html_path.parent.mkdir(parents=True, exist_ok=True)
   html_path.write_text(html_str, encoding="utf-8")

   svg_audit = fig1.audit_svg_html(html_path, journal=JOURNAL, width_mm=W_MM)
   if not svg_audit["ok"]:
       raise ValueError(svg_audit["errors"])
   export = fig1.render_html_to_pdf_png(html_path, "figures_final/Fig1", stem="Main", dpi=300)
   if not export["rendered"] or not all(export[k] for k in ("pdf", "png", "svg")):
       raise RuntimeError(f"Incomplete export: {export}")
   pdf_audit = fig1.audit_pdf_print(export["pdf"], expected_width_mm=W_MM, journal=JOURNAL)
   ```
   - **Mandatory pass gate**: Require `pdf_audit["pymupdf_available"]` and `pdf_audit["ok"]`. Review both audits’ warnings even on success. `line_through_text` is warning-only. Always inspect `Main.png` directly AND resolve `type3_count > 0`, `text_collisions`, `line_through_text` (covers both straight segments and curved Béziers), clipped bounds, and `< 4.8 pt` text (audit floor, keep body labels at `5.0–9.0 pt`), then re-export and re-audit until clean.
2. **Decoupled Review (Skip on Minor Tweaks)**:
   - During direct PNG inspection (both single-draft and multi-variant), check visual craft fidelity against the Stage 3 guardrails.
   - *When authoring 1 direct draft (optional craft check)*: run 1 zero-context **Mode 1 Aesthetic & Craft Blind Review** ([visual-blind-review-prompt.md](visual-blind-review-prompt.md#mode-1-zero-context-aesthetic--craft-blind-review-optional--single-draft)).
   - *Post-selection (mandatory on newly finalized Fig. 1)*: run 1 isolated **Mode 1 Fact-Only Proofreader** pass at 3× magnification ([visual-blind-review-prompt.md](visual-blind-review-prompt.md#mode-1-fact-only-proofreader-post-selection)) checking ONLY factual fidelity against the paper/code and sheet faults (plus Mode 2 Lens B statistical check if Hybrid) — zero aesthetic meddling. When isolated subagent dispatch is unavailable, perform a strict 3× factual self-proofread against the source text and note it in delivery. Fix confirmed faults with minimal edits.
3. **Optional Editable `.pptx` Deliverable (On Request — Zero-Popup Lossless `svgBlip` or Frontier 1:1 Native Replication)**:
   - **Fast silent `.pptx` (default on request, cross-platform)**: `package_svg_as_pptx()` strips embedded fonts, materializes `<marker>` arrowheads as `<polygon>` triangles and embeds the vector via Office `svgBlip` with a PNG fallback.
     ```python
     from pathlib import Path

     # A missing fallback produces a blank slide in non-SVG viewers.
     if not Path("figures_final/Fig1/Main.png").is_file():
         raise FileNotFoundError("Render the matching Main.png first")
     fig1.package_svg_as_pptx("figures_final/Fig1/Main.svg", "figures_final/Fig1/Fig1_vector.pptx", width_mm=W_MM, journal=JOURNAL)
     ```
     *(Opens with ~99% color/gradient fidelity; in PowerPoint 2019+/365 or modern WPS, right-click → **Convert to Shape** ungroups directly into editable shapes without losing arrowheads.)*
   - **Deep native editable `.pptx` (when co-authors need native text boxes & connectors ready immediately without clicking Convert to Shape)**: have a frontier model **1:1 replicate** the approved `Main.png` natively in `python-pptx` (`fig1.make_cns_pptx()` / `add_mm_*()` plus native fills/gradients), directly **reusing** the exact canvas dimensions, locked `palette.json`, coordinates/labels from `Fig1_source.html`, and already-sliced transparent RGBA icons in `concepts/`. Use the same `canvas_scale` for `make_cns_pptx`, every `add_mm_*` call and the audit (native default `1.0`, packaged SVG default `2.0`). Verify via:
     ```python
     from pathlib import Path

     fig_dir = Path("figures_final/Fig1")
     deck = fig_dir / "Fig1_editable.pptx"
     pptx_audit = fig1.audit_pptx_figure(deck, expected_width_mm=W_MM, canvas_scale=1.0)
     print(pptx_audit["warnings"])  # Check physical width and font size even if ok=True.
     if not pptx_audit["ok"]:
         raise ValueError(pptx_audit["errors"])
     # Render separately so the default stem "Main" cannot overwrite the approved figure.
     review = fig_dir / "concepts" / "pptx_review"
     proof = fig1.render_pptx_to_images(deck, review)
     if proof["rendered"]:
         fig1.make_side_by_side_diff(fig_dir / "Main.png", proof["png"], review / "diff.png")
     else:
         print(proof["note"])  # Report visual comparison as pending.
     ```

### Canonical `figures_final/Fig1/` Outputs
- `Main.pdf`, `Main.svg`, `Main.png` (exact physical mm vector & 300 DPI raster deliverables, compatible with `rebuild_combined_pdfs()`)
- `Fig1_source.html` + `build_fig1.py` (reproducible source)
- `Fig1_vector.pptx` (packaged SVG) or `Fig1_editable.pptx` (native), only on request
- `concepts/` (Gallery benchmarks, icon sheets, parallel drafts & contact sheet; preserved by `cleanup_scratch_files()` and excluded from `build_ai_handoff_package()`)
- `README.md` (4-section writer handoff via `format_fig_readme()`) & `FIGURE_LEGENDS.md` (`check_legend_completeness(..., descriptive_only=True)` when purely conceptual)

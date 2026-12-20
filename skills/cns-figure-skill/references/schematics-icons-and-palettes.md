# Workspace Palettes, Workflow Micro-Schematics & AI Icon Protocol

## 1. Zero-Friction Workspace Palette Continuity Protocol

Color inconsistency across figures is one of the fastest giveaways of fragmented figure production. Follow this zero-interruption decision tree:

1. **Unified Palette Resolution (`ensure_project_palette` / `save_project_palette`)**:
   ```python
   from cns_figure_kit import ensure_project_palette

   pal = ensure_project_palette(project_root=".", default_preset="coral_slate")
   ```
   - If `figures_final/palette.json` exists, both Mode 1 and Mode 2 reuse the locked project palette across every panel and figure.
   - If no `palette.json` exists yet: **Mode 2** auto-locks the best-matching preset silently via `ensure_project_palette()` (noting in one line at delivery that `palette.json` can be swapped), while **Mode 1** lets exploratory variants pick distinct palettes freely and locks the author-chosen winner afterward via `save_project_palette(project_root, {"name": "...", "primary": "#...", "secondary": "#..."})` (or a preset key).

| Preset key | Primary (Hero) | Secondary (Comparator) | Accent / Pos | Negative | Neutral | Best suited for |
|---|---|---|---|---|---|---|
| `coral_slate` *(default)* | `#D84A3A` | `#3B75A9` | `#2A8C6E` | `#B83B3A` | `#8D96A0` | Balanced CNS default across experimental & computational sciences |
| `sapphire_amber` | `#1F629D` | `#D97B1D` | `#2E8B57` | `#B63A3A` | `#8B95A1` | Benchmarks, physical curves, multi-condition comparisons |
| `emerald_teal` | `#1E847F` | `#C95D3F` | `#446D9C` | `#B93F3A` | `#8A969C` | Spatial maps, imaging plates, earth & natural systems |
| `iris_rose` | `#A9366E` | `#3D5D9B` | `#2C8A78` | `#A9366E` | `#8E939E` | Multi-state transitions, spectroscopy, mechanistic contrasts |
| `okabe_ito_cns` | `#0072B2` | `#D55E00` | `#009E73` | `#D55E00` | `#8C969E` | Maximum CVD-safe perceptual separation across 4–6 series |

*(Custom or monochrome-plus-single-accent palettes—e.g. charcoal `#2B3440` + one focal vermilion/cobalt/plum accent—are equally first-class: pass a custom dict or `custom_overrides` to `save_project_palette()` whenever a cleaner restrained voice fits better.)*

### Palette Discipline & Orthogonal Gradient Rules
- Keep semantic identity colors constant paper-wide (`Treatment / Perturbed` = `primary`, `Control / Reference` = `neutral` or `secondary`, `Model A` vs `Model B` never swap hues between `Fig. 2` and `Fig. 4`).
- **Focal vs baseline hierarchy (`rank_tier_colors`)**: When `>= 5` methods, conditions, or baselines appear together, call `rank_tier_colors(n_items, focal_idx=0, comparator_indices=(1,), palette=pal)` to highlight the focal series (`primary`) and leading comparator (`secondary`) against an ordered neutral slate ladder rather than rainbow clutter.
- **Keep discrete group hues orthogonal to continuous heatmaps**: When a figure uses discrete categorical identity colors alongside a quantitative heatmap or colorbar (e.g., density, intensity, significance gradient), never use the exact same hue pair for both unless showing the identical metric. Call `get_orthogonal_cmap(pal, kind="sequential" | "diverging")` so continuous gradients use an independent hue family.
- Never mix rainbow (`jet`, `hsv`) or default `tab10` colormaps alongside a locked palette. Use `get_orthogonal_cmap(...)` or `make_diverging_cmap(pal["secondary"], "#F7F8FA", pal["primary"])`.

---

## 2. Task-Native Mini-Schematics (Inside Results Figures)

When a results figure introduces a specialized downstream task, generalization split, physical apparatus, or assay protocol (e.g., `panel a` preceding empirical panels `b–f`), **never draw a generic PowerPoint box-arrow flowchart** (`[Input] → [Model] → [Probe] → [Output]`). Follow the universal flagship rule — **depict the concrete scientific object, not a row of labeled boxes** — keeping the mini-schematic compact (`<= 20–25%` of canvas area), borderless, and native to the discipline:

- **Evaluation / Split / Condition Matrix** *(cross-context, OOD, transfer, or combinatorial design)*: A compact grid of tiles distinguishing observed/training conditions (muted slate) from held-out or transfer test targets (hatched/dashed accent tiles).
- **Signal / Spectrum / Sequence Contrast Sketch** *(genomics, spectroscopy, electronics, climate, time-series)*: A crisp reference vs. perturbed waveform, track, band profile, or sequence ribbon highlighting the exact feature or shift (`Δ`) measured below.
- **Physical, Structural, or State-Transition Cutout** *(devices, materials, molecules, cells, ecology, control loops)*: A minimal cross-section, locus/molecule cutout, population manifold shift, or sensor–actuator loop showing the actual geometry or transition.
- **Borderless Experimental or Sampling Timeline** *(in vivo studies, cycling/aging protocols, field campaigns)*: A single crisp horizontal axis (`t_0 — t_1 — t_n`) with subtle event arrows and 1–2 minimalist specimen/apparatus glyphs — zero enclosing boxes.

Craft guardrails:
- Draw natively in Matplotlib vector (`Polygon`, `PathPatch`, `FancyArrowPatch`, `Rectangle`, `Circle`, crisp `Nimbus Sans`, optional `3.5–6 mm` transparent RGBA emblems via `add_rgba_icon()`) so typography and palette match the quantitative panels seamlessly. (Reserve `draw_workflow_node()` for compact single-label pills, never a 4-box wall.)
- Keep `<= 20–25%` of total figure area, borderless `#FFFFFF` ground, muted semantic tints echoing the data panels below, and **zero fabricated benchmark numbers inside the schematic**.

---

## 3. Semantic AI Icons & Exact-mm Vector-Over-Raster Placement

Minimalist transparent symbol logos (e.g., organism/species silhouettes, organ/tissue glyphs, material/device emblems, or measurement modality icons) make multi-condition results figures scannable at a glance when kept subtle and disciplined:

1. **Generate strictly text-free `#FFFFFF` icon sheets** via your available image-generation tool with wide spacing between symbols:
   - `"Pure solid #FFFFFF background, minimalist soft-matte scientific journal vector illustration style"`
   - `"Clean muted editorial fills, delicate uniform outlines, ZERO text, ZERO letters, ZERO numbers, ZERO borders, ZERO drop shadows"`
2. **Extract lossless transparent RGBA icons** (border flood-fill + soft alpha feathering keeps internal white highlights opaque):
   - Single icon: `icon_rgba, _ = crop_white_bg_icon("icon_raw.png", remove_bg=True)`
   - Multi-icon sheet: `icons = cns_fig1_kit.slice_icon_sheet("icon_sheet.png", out_dir, names=["item_a", "item_b", "item_c"])`
3. **Place at exact physical millimeter size on any Matplotlib axis (`add_rgba_icon`)**:
   ```python
   from cns_figure_kit import add_rgba_icon

   # Subtle 4.5 mm semantic emblem anchored beside an axis category or panel header
   add_rgba_icon(ax, "icons/item_a.png", xy=(-0.08, idx), width_mm=4.5, xycoords=ax.get_yaxis_transform(), box_alignment=(1.0, 0.5))
   ```
   - Size semantic logos subtly (`3.5–7.0 mm` wide) so they clarify categories without competing with plotted data; never reuse one icon for two distinct concepts.
   - Add all text labels via `ax.text(...)` / `text_mm(...)` in `Nimbus Sans` so PDF text remains razor-sharp and searchable.
4. **Offline / No-Imagegen Pure-Vector Fallback**:
   - When no image generator is available, construct crisp geometric vector badges with `FancyBboxPatch`, `Polygon`, `Circle`, and `PathPatch` using the locked project palette.

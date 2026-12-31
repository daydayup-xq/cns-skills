# Workspace Palettes, Workflow Micro-Schematics & AI Icon Protocol

## 1. Workspace Palette Continuity & Curated Random Selection Protocol

Color inconsistency across figures is one of the fastest giveaways of fragmented figure production, while falling back to one fixed default produces recognizable AI sameness across papers. Follow this three-rule protocol:

1. **Immutable Once Confirmed (`figures_final/palette.json`)**:
   - If `figures_final/palette.json` already exists, **both Mode 1 and Mode 2 strictly reuse it** across every figure (`Fig. 1–N`). On disk, `palette.json` nests color tokens under `"palette"`; `ensure_project_palette()` returns the flat palette dict directly, while `discover_or_load_palette()` returns `{"palette": ...}`. Never re-roll or call `save_project_palette()` on an existing lock. It overwrites the file.
2. **Unspecified Single Draft / Mode 2 (`ensure_project_palette(..., default_preset="auto")`)**:
   ```python
   from cns_figure_kit import ensure_project_palette

   pal = ensure_project_palette(project_root=".", default_preset="auto", discipline="bio-med")
   ```
   - Automatically checks `figures_final/palette.json`, then infers existing workspace `.svg`/`.py` colors if present, and otherwise **randomly picks one discipline-appropriate palette from the 28 curated CNS presets** (`pick_curated_palette()`), locking it immediately to `figures_final/palette.json`. Pass an explicit `default_preset` only when requested or required by the natural-color rule below. Workspace inference takes precedence over this default. For a specified palette on an unlocked project, save it directly before drawing. Note the locked preset name in one line at delivery.
   - **Subjects with Inherent Natural/Canonical Colors**: for anatomy/organs/blood, Earth/oceans/terrain/vegetation, plants/chlorophyll, or standard fluorescence channels, avoid blind randomization that produces unnatural hues; instead choose a harmonizing preset from the 28 curated palettes or synthesize a subject-native palette dict and pass it via `ensure_project_palette(project_root, default_preset=...)` (preserving any existing lock/inference while locking the new palette cleanly).
3. **Multi-Variant Exploration (`2–3` Variants, Unlocked Workspace) — AI-Original Palette + User Confirmation Gate**:
   - Do **not** restrict all parallel variants to fixed presets. Keep candidate colors in memory, including for Hybrid plots. Do not call `ensure_project_palette()` during exploration or save before confirmation. Draw distinct curated style families via `sample_distinct_palettes(n=variant_count - 1, discipline=...)` **and design at least 1 AI-original bespoke palette reasoned from the paper's domain and visual language** (check deuteranopia contrast and inspect `contrast_warning` in the saved JSON when finalizing — written only when primary–secondary deuteranopia separation is low and omitted when contrast passes).
   - Alongside the variant previews / contact sheet, **list each variant's palette swatches & HEX codes explicitly and ask the user to confirm both the layout direction and which palette to lock** (mix-and-match allowed). Once confirmed, immediately lock via `save_project_palette(project_root, palette_or_name=winner)` so Mode 2 inherits it permanently. The return value is a file path.

### 28 Curated CNS Palettes (Grouped by Style Family)

| Style Family | Preset Key | Primary | Secondary | Accent | Best-Fit Disciplines |
|---|---|---|---|---|---|
| `balanced-cns` | `coral_slate` *(default)* | `#D84A3A` | `#3B75A9` | `#E69F00` | all (`bio-med`, `ai-comp`, `mat-chem`, `phys-eng`, `energy-env`, `inter-soc`) |
| `balanced-cns` | `sapphire_amber` | `#1F629D` | `#D97B1D` | `#2E8B57` | `ai-comp`, `phys-eng`, `mat-chem`, `energy-env`, `inter-soc` |
| `balanced-cns` | `emerald_teal` | `#1E847F` | `#C95D3F` | `#446D9C` | `bio-med`, `energy-env`, `phys-eng`, `mat-chem` |
| `balanced-cns` | `iris_rose` | `#A9366E` | `#3D5D9B` | `#2C8A78` | `bio-med`, `phys-eng`, `mat-chem`, `ai-comp` |
| `balanced-cns` | `harbor_olive` | `#466F87` | `#E48578` | `#98AF1E` | `energy-env`, `bio-med`, `mat-chem`, `inter-soc` |
| `balanced-cns` | `mint_sea_salt` | `#18679B` | `#4BAAC7` | `#34AC89` | `bio-med`, `energy-env`, `ai-comp`, `mat-chem` |
| `morandi-editorial` | `dusk_plum_peach` | `#57576C` | `#E7C082` | `#C0989F` | `bio-med`, `inter-soc`, `mat-chem`, `ai-comp` |
| `morandi-editorial` | `misty_slate_sand` | `#4C5587` | `#D9BEB4` | `#986D76` | `mat-chem`, `phys-eng`, `energy-env`, `bio-med` |
| `morandi-editorial` | `mist_blue_rose` | `#6C94C6` | `#CD6566` | `#6B536C` | `bio-med`, `ai-comp`, `inter-soc` |
| `morandi-editorial` | `moss_star_islet` | `#5B425F` | `#CB746D` | `#6595A1` | `bio-med`, `energy-env`, `mat-chem` |
| `morandi-editorial` | `peach_morning_mist` | `#964651` | `#6987B5` | `#D77262` | `bio-med`, `phys-eng`, `mat-chem`, `ai-comp` |
| `morandi-editorial` | `peach_dawn_shore` | `#4F4D67` | `#F5B9B8` | `#547A93` | `bio-med`, `inter-soc`, `mat-chem` |
| `morandi-editorial` | `apricot_lotus_breeze` | `#354B74` | `#C86B76` | `#739DCF` | `bio-med`, `ai-comp`, `inter-soc`, `energy-env` |
| `morandi-editorial` | `iris_garden` | `#574482` | `#EE677B` | `#8470C5` | `bio-med`, `inter-soc`, `ai-comp`, `mat-chem` |
| `pastel-wash` | `ocean_mist` | `#5878A6` | `#F4A7AE` | `#A6D0C6` | `energy-env`, `mat-chem`, `bio-med`, `ai-comp` |
| `pastel-wash` | `jade_peach_silk` | `#4B8380` | `#E1BCA9` | `#67A6BC` | `bio-med`, `mat-chem`, `energy-env` |
| `diverging-editorial` | `twilight_terracotta` | `#645AA0` | `#DF8F79` | `#4973A8` | `ai-comp`, `phys-eng`, `energy-env`, `inter-soc` |
| `diverging-editorial` | `cobalt_flame` | `#497AB7` | `#F27144` | `#FCB567` | `phys-eng`, `energy-env`, `ai-comp`, `bio-med` |
| `diverging-editorial` | `twilight_bay` | `#2F477F` | `#DA6155` | `#368D9B` | `energy-env`, `ai-comp`, `phys-eng`, `bio-med`, `inter-soc` |
| `vivid-qualitative` | `nature_vivid` | `#3182BD` | `#D95F02` | `#984EA3` | `bio-med`, `ai-comp`, `phys-eng`, `mat-chem`, `inter-soc` |
| `vivid-qualitative` | `phylogeny_jewel` | `#0E998A` | `#810F7C` | `#ED7D31` | `bio-med`, `energy-env`, `inter-soc` |
| `vivid-qualitative` | `okabe_ito_cns` | `#0072B2` | `#D55E00` | `#009E73` | all (`bio-med`, `ai-comp`, `mat-chem`, `phys-eng`, `energy-env`, `inter-soc`) |
| `editorial-monochrome` | `abyssal_teal` | `#008B82` | `#3D3539` | `#0F9EA8` | `bio-med`, `ai-comp`, `mat-chem`, `phys-eng` |
| `editorial-monochrome` | `blush_creek` | `#0F3C5A` | `#ED9393` | `#6095AA` | `bio-med`, `mat-chem`, `phys-eng`, `ai-comp` |
| `editorial-monochrome` | `glacier_blues` | `#263C80` | `#57A5D4` | `#8AD1DE` | `phys-eng`, `ai-comp`, `energy-env`, `bio-med` |
| `earth-organic` | `apricot_bay` | `#914B43` | `#89B7AA` | `#ECB35A` | `energy-env`, `bio-med`, `inter-soc` |
| `earth-organic` | `coral_sunset` | `#913857` | `#F38164` | `#F6AB69` | `bio-med`, `energy-env`, `inter-soc`, `mat-chem` |
| `earth-organic` | `lime_oolong` | `#205B51` | `#F2AA47` | `#90B957` | `energy-env`, `bio-med`, `mat-chem`, `inter-soc` |

*(Custom or AI-designed palettes—such as monochrome charcoal `#2B3440` + one focal vermilion/cobalt/plum accent—are equally first-class: pass a custom dict or `custom_overrides` to `save_project_palette()` once confirmed by the author.)*

### Palette Discipline & Orthogonal Gradient Rules
- Keep semantic identity colors constant paper-wide (`Treatment / Perturbed` = `primary`, `Control / Reference` = `neutral` or `secondary`, `Model A` vs `Model B` never swap hues between `Fig. 2` and `Fig. 4`).
- **Focal vs baseline hierarchy (`rank_tier_colors`)**: When `>= 5` methods, conditions, or baselines appear together, call `rank_tier_colors(n_items, focal_idx=0, comparator_indices=(1,), palette=pal)` to highlight the focal series (`primary`) and leading comparator (`secondary`) against an ordered neutral slate ladder rather than rainbow clutter.
- **Palette-matched vs orthogonal gradients**: Call `make_palette_diverging_cmap(pal)` for a palette-anchored diverging matrix (uses curated `diverging_stops` when defined, else `secondary → #F7F8FA → primary`). When discrete categorical identity colors share a canvas with a quantitative heatmap or colorbar, call `get_orthogonal_cmap(pal, kind="sequential")` or use `kind="diverging"` so continuous gradients use an independent hue family.
- Never mix rainbow (`jet`, `hsv`) or default `tab10` colormaps alongside a locked palette.

---

## 2. Task-Native Mini-Schematics (Inside Results Figures)

When a results figure introduces a specialized downstream task, generalization split, physical apparatus, or assay protocol (e.g., `panel a` preceding empirical panels `b–f`), **never draw a generic PowerPoint box-arrow flowchart** (`[Input] → [Model] → [Probe] → [Output]`). Follow the universal flagship rule — **depict the concrete scientific object, not a row of labeled boxes** — keeping the mini-schematic compact, borderless, and native to the discipline:

- **Evaluation / Split / Condition Matrix** *(cross-context, OOD, transfer, or combinatorial design)*: A compact grid of tiles distinguishing observed/training conditions (muted slate) from held-out or transfer test targets (hatched/dashed accent tiles).
- **Signal / Spectrum / Sequence Contrast Sketch** *(genomics, spectroscopy, electronics, climate, time-series)*: A crisp reference vs. perturbed waveform, track, band profile, or sequence ribbon highlighting the exact feature or shift (`Δ`) measured below.
- **Physical, Structural, or State-Transition Cutout** *(devices, materials, molecules, cells, ecology, control loops)*: A minimal cross-section, locus/molecule cutout, population manifold shift, or sensor–actuator loop showing the actual geometry or transition.
- **Borderless Experimental or Sampling Timeline** *(in vivo studies, cycling/aging protocols, field campaigns)*: A single crisp horizontal axis (`t_0 — t_1 — t_n`) with subtle event arrows and 1–2 minimalist specimen/apparatus glyphs — zero enclosing boxes.

Craft guardrails:
- Draw natively in Matplotlib vector (`Polygon`, `PathPatch`, `FancyArrowPatch`, `Rectangle`, `Circle`, the selected family, optional `3.5–6 mm` transparent RGBA emblems via `add_rgba_icon()`) so typography and palette match the quantitative panels seamlessly. (Reserve `draw_workflow_node()` for compact single-label pills, never a 4-box wall.)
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
   - Add all text labels via `ax.text(...)` / `text_mm(...)` in the selected family so PDF text remains razor-sharp and searchable.
4. **Offline / No-Imagegen Pure-Vector Fallback**:
   - When no image generator is available, construct crisp geometric vector badges with `FancyBboxPatch`, `Polygon`, `Circle`, and `PathPatch` using the locked project palette.

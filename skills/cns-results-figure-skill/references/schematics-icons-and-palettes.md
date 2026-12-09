# Workspace Palettes, Workflow Micro-Schematics & AI Icon Protocol

## 1. Zero-Friction Workspace Palette Continuity Protocol

Color inconsistency across figures is one of the fastest giveaways of fragmented figure production. Follow this zero-interruption decision tree:

1. **Always resolve via `ensure_project_palette(...)`**:
   ```python
   from cns_figure_kit import ensure_project_palette

   pal = ensure_project_palette(project_root=".", default_preset="coral_slate")
   ```
   - If `figures_final/palette.json` exists, reuses the locked project palette across every panel and figure.
   - If existing scripts/SVGs already establish recurring hues, adopts them cleanly and persists `palette.json`.
   - If no palette exists yet and the user specified none, **immediately auto-locks the best-matching preset** (`coral_slate` default, `sapphire_amber` for multi-method comparisons, `emerald_teal` for spatial/imaging plates) into `figures_final/palette.json` without halting execution, and notes in one line at delivery that presets or custom hex colors can be swapped cleanly.

| Preset key | Primary (Hero) | Secondary (Comparator) | Accent / Pos | Negative | Neutral | Best suited for |
|---|---|---|---|---|---|---|
| `coral_slate` *(default)* | `#D84A3A` | `#3B75A9` | `#2A8C6E` | `#B83B3A` | `#8D96A0` | Balanced CNS default across experimental & computational sciences |
| `sapphire_amber` | `#1F629D` | `#D97B1D` | `#2E8B57` | `#B63A3A` | `#8B95A1` | Benchmarks, physical curves, multi-condition comparisons |
| `emerald_teal` | `#1E847F` | `#C95D3F` | `#446D9C` | `#B93F3A` | `#8A969C` | Spatial maps, imaging plates, earth & natural systems |
| `iris_rose` | `#A9366E` | `#3D5D9B` | `#2C8A78` | `#A9366E` | `#8E939E` | Multi-state transitions, spectroscopy, mechanistic contrasts |
| `okabe_ito_cns` | `#0072B2` | `#D55E00` | `#009E73` | `#D55E00` | `#8C969E` | Maximum CVD-safe perceptual separation across 4–6 series |

### Palette Discipline & Orthogonal Gradient Rules
- Keep semantic identity colors constant paper-wide (`Treatment / Perturbed` = `primary`, `Control / Reference` = `neutral` or `secondary`, `Model A` vs `Model B` never swap hues between `Fig. 2` and `Fig. 4`).
- **Focal vs baseline hierarchy (`rank_tier_colors`)**: When `>= 5` methods, conditions, or baselines appear together, call `rank_tier_colors(n_items, focal_idx=0, comparator_indices=(1,), palette=pal)` to highlight the focal series (`primary`) and leading comparator (`secondary`) against an ordered neutral slate ladder rather than rainbow clutter.
- **Keep discrete group hues orthogonal to continuous heatmaps**: When a figure uses discrete categorical identity colors alongside a quantitative heatmap or colorbar (e.g., density, intensity, significance gradient), never use the exact same hue pair for both unless showing the identical metric. Call `get_orthogonal_cmap(pal, kind="sequential" | "diverging")` so continuous gradients use an independent hue family.
- Never mix rainbow (`jet`, `hsv`) or default `tab10` colormaps alongside a locked palette. Use `get_orthogonal_cmap(...)` or `make_diverging_cmap(pal["secondary"], "#F7F8FA", pal["primary"])`.

---

## 2. Experimental & Analytical Workflow Micro-Schematics

When introducing an unfamiliar experimental protocol, physical apparatus, or specialized benchmark, render a crisp **3–4 step left-to-right flow banner** (`10–14 mm` tall) directly above or beside its quantitative readout:

```text
[ Input / System ]  --->  [ Intervention / Model ]  --->  [ Quantitative Readout ]
```

Implementation pattern with `cns_figure_kit`:
```python
ax_flow = ax_mm(fig, x_mm, y_mm, w_mm, 12.0, spines=())
ax_flow.set_xlim(0, 10)
ax_flow.set_ylim(0, 2.4)
ax_flow.axis("off")

draw_workflow_node(ax_flow, (0.2, 0.45), 2.5, 1.45, "Input\nsystem", facecolor="#F4F6F8", edgecolor=pal["line"])
draw_workflow_arrow(ax_flow, (2.78, 1.18), (3.42, 1.18), color=pal["line"])
draw_workflow_node(ax_flow, (3.5, 0.45), 2.8, 1.45, "Tested\nintervention", facecolor=lighten(pal["primary"], 0.85), edgecolor=pal["primary"], textcolor=pal["primary"])
draw_workflow_arrow(ax_flow, (6.38, 1.18), (7.02, 1.18), color=pal["line"])
draw_workflow_node(ax_flow, (7.1, 0.45), 2.7, 1.45, "Shift vs\nbaseline", facecolor=lighten(pal["secondary"], 0.86), edgecolor=pal["secondary"], textcolor=pal["secondary"])
```

Guidelines:
- Keep `1–3` short words per node (max `2` short lines).
- Encode the tested intervention or focal readout with a soft tint (`lighten(color, 0.85)`) matching the paired bar/curve below.
- Leave clean `>= 0.5 mm` air between arrow tips and box borders.

---

## 3. AI-Generated Icons & Vector-Over-Raster Assembly

Baked-in raster typography inside PNG diagrams almost always blurs, misaligns, or mismatches Matplotlib font weights. Whenever a figure requires schematic silhouettes, physical apparatus, specimen icons, or workflow emblems:

1. **Generate strictly text-free `#FFFFFF` artwork** using your workspace image generator (`imagegen` or `image-generator`) with these mandatory prompt constraints:
   - `"Pure solid #FFFFFF background, flat 2D scientific journal vector illustration style"`
   - `"Clean uniform #303A40 dark slate outlines, soft muted editorial flat fills"`
   - `"ZERO text, ZERO letters, ZERO numbers, ZERO labels, ZERO drop shadows, ZERO borders"`
   - Request a generous gutter between separate icons when generating multi-icon sheets (e.g., `"two silhouettes side-by-side separated by wide pure white space"`).
2. **Crop cleanly & inspect**:
   ```python
   icon_rgba, bbox = crop_white_bg_icon("assets/icons_raw.png", threshold=244, pad_px=4)
   ax_icon.imshow(icon_rgba)
   ax_icon.axis("off")
   ```
3. **Add all labels in Matplotlib vector text**:
   - Place category names, brackets, scale bars, or wordmarks via `ax.text(...)` / `text_mm(...)` in `Nimbus Sans` so PDF text remains crisp and searchable at any zoom.
4. **Strict Icon-to-Concept Uniqueness**:
   - Never reuse the exact same icon asset to represent two distinct physical concepts, system scales, or hierarchy levels on the same figure.
5. **Offline / No-Imagegen Pure-Vector Fallback**:
   - When no image generation tool is reachable, construct crisp geometric vector badges using `FancyBboxPatch`, `Polygon`, `Circle`, and `PathPatch` filled from the locked project palette, preserving identical layout geometry and vector typography.

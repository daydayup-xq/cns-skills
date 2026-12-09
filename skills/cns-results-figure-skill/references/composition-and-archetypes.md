# Universal Composition Laws & Visual-Anchor Fork

## 1. Flagship Journal Physical Geometry (`mm`)

Always construct canvases in physical millimeters (`make_mm_figure`, `ax_mm`). Never pass `bbox_inches="tight"`, because tight cropping destroys column widths, misaligns stacked rows across figures, and makes panel labels drift in multi-figure manuscripts.

| Journal | Single column | 1.5 column | Double column | Max full-page height | Panel label format |
|---|---:|---:|---:|---:|---|
| **Nature** | 89 mm | 120 mm | 183 mm | 247 mm | Bold lowercase: **a, b, c** (`8 pt`) |
| **Cell** | 85 mm | 114 mm | 174 mm | 234 mm | Bold uppercase: **A, B, C** (`8 pt`) |
| **Science** | 57 mm | 120 mm | 180 mm | 240 mm | Bold uppercase: **A, B, C** (`8 pt`) |

Baseline spacing and typography:
- Outer canvas safe margins: `>= 2.0 mm` left/right, `>= 3.0 mm` top/bottom; avoid leaving `> 16 mm` of outer dead whitespace.
- Structural gutter between unrelated panels: `6.0–9.0 mm`; internal gutter within a related sub-cluster: `2.5–4.5 mm`.
- Minimum printed font size at `100%` column width: `5.0 pt` (`5.4–6.0 pt` ticks, `6.5 pt` axis labels, `7.0 pt` titles, `8.0 pt` panel identifiers).

---

## 2. Visual Center of Gravity Fork (`Anchor A` vs `Anchor B`)

Choose the overall figure hierarchy that matches the structure of your evidence:

- **Anchor A — Dominant Hero Panel**:
  When one primary experiment, mechanism, or quantitative relationship carries the main claim, give that **Tier 1 Hero** panel `45–60%` of the canvas footprint and peak foreground chromatic contrast. Flank it with concise **Tier 2** supporting panels while moving routine controls, sensitivity sweeps, or secondary breakdowns (**Tier 3**) to `Extended_Data/`.
- **Anchor B — Homogeneous Small-Multiple Grid (Replacement Visual Anchor)**:
  When no single dramatic case dominates and the claim rests on systematic consistency across parallel conditions, regimes, benchmarks, or cohorts, **replace the single hero panel with a tight, uniform grid of identically sized subplots** serving collectively as the figure's visual center of gravity. Lock identical millimeter tile dimensions, shared axis limits and reference lines, collapsed interior tick labels, and one shared key or colorbar along the grid perimeter.

---

## 3. Universal Composite & Clarity Principles

1. **Balanced density & tight data framing**: Every square centimeter should earn its space with data, structural encoding, or compact orienting labels. Trim axis limits cleanly to frame data plus `5–8%` breathing room, and align slim colorbars (`2.0–2.4 mm` wide) directly beside their owning panels.
2. **Combine compatible orthogonal layers naturally**:
   - Overlay individual observations directly onto summary distributions whenever sample size is modest (`n <= 15`, standard CNS transparency policy).
   - Pair dense 2D scatters or phase maps with aligned marginal distributions when boundary/edge densities clarify overlap.
   - Open unfamiliar experimental setups or specialized analytical pipelines with a compact 3–4 step workflow strip (`draw_workflow_node` / `draw_workflow_arrow`, `10–14 mm` tall) leading directly into its quantitative readout.
3. **Focal signal vs neutral baseline hierarchy (`rank_tier_colors`)**: When comparing `>= 5` methods, conditions, or baselines simultaneously, reserve `primary` for the focal series and `secondary` for the leading comparator(s), placing background baselines along an ordered neutral slate-grey ladder rather than rainbow clutter.
4. **Direct legibility & honest dynamic range**:
   - Prefer direct inline/endpoint labels or borderless keys (`frameon=False`, placed on the first/top-left panel of small multiples rather than stranded at the far right).
   - Mark zero, unity, threshold, or `y = x` parity lines with subtle dashed references (`add_reference_line`).
   - Add crisp white halos (`edgecolor="#FFFFFF"`) around foreground points over dense background clouds.
   - When extreme outliers would wash out mid-range structure on a heatmap or intensity plate, clip color limits explicitly (e.g., `95th–98th` percentile) and mark capped ticks on the colorbar (e.g., `>= 3`).

---

## 4. High-Resolution Physical & Imaging Plates

```python
from cns_figure_kit import add_roi_box, add_scale_bar, embed_raster_plate

ax_img = ax_mm(fig, x_mm, y_mm, 54.0, 42.0, spines=())
embed_raster_plate(ax_img, "plate_raw.tif", width_mm=54.0, height_mm=42.0, max_dpi=450)
add_roi_box(ax_img, xy=(420, 310), width=160, height=160, color="#FFFFFF", label="ROI")
add_scale_bar(ax_img, length_data=180, label="50 µm", loc="lower right", color="#FFFFFF")
```

`embed_raster_plate()` caps effective resolution cleanly at `450 DPI` via Lanczos resampling while preserving full-resolution pixel coordinates for pure-vector `add_scale_bar()` and `add_roi_box()` overlays across microscopy, electron microscopy, pathology, astronomy, or spatial maps.

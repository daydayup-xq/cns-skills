# Universal Composition Laws & Visual-Anchor Fork

## 1. Flagship Journal Physical Geometry (`mm`)

Always construct canvases in physical millimeters (`make_mm_figure`, `ax_mm`). Never pass `bbox_inches="tight"`, because tight cropping destroys column widths, misaligns stacked rows across figures, and makes panel labels drift in multi-figure manuscripts.

| Journal | Single column | 1.5 column | Double column | Max full-page height | Panel label format |
|---|---:|---:|---:|---:|---|
| **Nature** | 89 mm | 120 mm | 183 mm | 247 mm | Bold lowercase: **a, b, c** (`8 pt`) |
| **Cell** | 85 mm | 114 mm | 174 mm | 234 mm | Bold uppercase: **A, B, C** (`8 pt`) |
| **Science** | 57 mm | 120 mm | 180 mm | 240 mm | Bold uppercase: **A, B, C** (`8 pt`) |
| **Top Conference** | 82 mm | 120 mm | 170 mm | 230 mm | Bold `(a), (b)` or `a, b` (`8 pt`) |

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

## 3. Optional Gallery Layout Grounding & Composite Density Budget

1. **Optional Live Target-Venue & CNS Gallery Layout Grounding (`section="results"`)**:
   When designing a new multi-panel results figure, you may optionally inspect 2–3 real published results figures via `cns_fig1_kit.search_gallery_inspiration(section="results", discipline=..., pattern=..., target_venue=...)` (defaults to the 3 CNS flagship journals *Cell/Nature/Science*, auto-matches CNS portfolio journals, or instructs a web search for external venues like *ICLR*, *NeurIPS*, *Lancet*, *JACS*; patterns: `quantitative-benchmark`, `omics-matrix`, `imaging-characterization`, `structural-molecular`, `spatial-system`, `mechanism-validation`) to calibrate panel proportions, whitespace rhythm, and legend placement. Never borrow data or force a mismatching grid.
2. **Optional High-Density Composite Panels (Suggested, Never Mandatory)**:
   When the data naturally reward richer context, you are free to replace a bare bar or boxplot with a cleaner high-information composite panel:
   - **Distribution + raw honesty**: half-violin / raincloud + jittered points + median/IQR bar (or `n <= 15` raw points over summary).
   - **Matrix + aligned metadata**: clustered heatmap with pixel-aligned marginal bar/strip tracks or hierarchical dendrogram.
   - **2D cloud + marginal / zoom**: dense scatter, volcano, or embedding paired with marginal density histograms or a clean zoomed ROI inset.
   - **Paired contrast + effect**: paired slope/dumbbell aligned with a compact `Δ`-effect strip.
   - **Multi-track profile**: stacked genomic, temporal, or spectral tracks sharing one x-axis and highlight window.
3. **Composite Density Budget (Anti-Clutter Guardrail)**:
   - *Distinct-question test*: Add a secondary layer only when it reveals information the primary mark hides (spread, sample count, cluster identity, or marginal total); never double-encode the exact same number.
   - *Layer & anchor rhythm*: Keep each composite panel to `<= 2–3` harmonized layers sharing one coordinate system and muted palette; balance `1–2` dense composite anchor panels with calmer single-layer companion panels so the figure breathes.
   - *Clutter veto*: Strip back to the simpler single-layer form if an extra layer pushes text below `5.0 pt`, forces cramped/rotated ticks, or introduces `> 3` competing hues inside one panel.
4. **Balanced density, focal hierarchy & honest dynamic range**:
   - Trim axis limits cleanly to frame data plus `5–8%` breathing room, align slim colorbars (`2.0–2.4 mm` wide) directly beside their owning panels, and add white halos (`edgecolor="#FFFFFF"`) around foreground points over dense clouds.
   - When comparing `>= 5` methods, conditions, or baselines simultaneously, call `rank_tier_colors()` so the focal series (`primary`) and leading comparator (`secondary`) stand cleanly against an ordered neutral slate ladder.
   - Prefer direct inline/endpoint labels or borderless keys (`frameon=False`), mark zero/unity/`y = x` parity with subtle dashed lines (`add_reference_line`), and clip extreme heatmap outliers explicitly (`95th–98th` percentile) with capped colorbar ticks (e.g., `>= 3`).

---

## 4. High-Resolution Physical & Imaging Plates

```python
from cns_figure_kit import add_roi_box, add_scale_bar, ax_mm, embed_raster_plate

ax_img = ax_mm(fig, x_mm, y_mm, 54.0, 42.0, spines=())
embed_raster_plate(ax_img, "plate_raw.tif", width_mm=54.0, height_mm=42.0, max_dpi=450)
add_roi_box(ax_img, xy=(420, 310), width=160, height=160, color="#FFFFFF", label="ROI")
add_scale_bar(ax_img, length_data=180, label="50 µm", loc="lower right", color="#FFFFFF")
```

`embed_raster_plate()` caps effective resolution cleanly at `450 DPI` via Lanczos resampling while preserving full-resolution pixel coordinates for pure-vector `add_scale_bar()` and `add_roi_box()` overlays across microscopy, electron microscopy, pathology, astronomy, or spatial maps.

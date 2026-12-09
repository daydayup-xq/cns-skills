# Tiered Visual Blind Review & 3-Second Squint Test

## When to Trigger vs Skip

Keep routine iterations snappy by gating multimodal subagent review strictly on visual milestone complexity:

| Change type | Verification path |
|---|---|
| **Newly created `Main` figure** or **major structural layout redesign** | Automated `export_and_audit()` + `check_legend_completeness()` -> **1 round zero-context multimodal blind review** (send ONLY `Main.png` + `FIGURE_LEGENDS.md`) -> apply critical visual fixes before delivery |
| Minor tweak (`label`, `font size`, `ylim`, color polish) or **`Extended_Data/`** figure | Automated `export_and_audit()` + **direct single-agent visual inspection** of the saved PNG (no subagent overhead unless requested) |

## Zero-Context Multimodal Reviewer Dispatch

Invoke an isolated read-only subagent (using a separate provider/vision model if supported by your environment, otherwise a fresh native read-only subagent with zero plotting history) passing ONLY:
1. Target journal preset (`Nature`, `Cell`, or `Science`).
2. Image file: `<fig_dir>/Main.png`.
3. Paired legend: `<fig_dir>/FIGURE_LEGENDS.md`.

Do **NOT** pass plotting scripts or author explanations of what the figure is trying to show—the figure must speak for itself in 3 seconds.

## Review Rubric Prompt

```text
You are reviewing a newly rendered CNS scientific results figure as a zero-context
senior journal editor seeing ONLY the rendered PNG and its paired caption.

Evaluate strictly across two lenses:

### Visual Lens A — 3-Second Squint Test & Composition Hierarchy
1. Visual Center of Gravity: Within 3 seconds, does the viewer's eye land immediately
   on the primary scientific finding rather than secondary controls or decorations?
2. Density & Gutters: Are there awkward dead voids, crushed labels, cramped ticks,
   overlapping scatter points lacking white halos, or clipped edge elements?
3. Instant Clarity: Are abbreviations/workflow nodes self-explanatory at first glance,
   and do panel flow/small multiples align cleanly across rows/columns?

### Visual Lens B — Palette Orthogonality & CNS Reporting Rigor
1. Semantic Color Separation: Do discrete group/method identity colors stay cleanly
   distinct from continuous heatmap/colorbar gradients, and stay consistent across panels?
2. Complete Statistical Encoding: Can the viewer identify exact sample sizes (n),
   error-bar/dispersion meanings (SD, SEM, 95% CI, IQR), difference directionality (Δ),
   baseline dashed references, and imaging scale bars?
3. Figure-Legend Sync: Do all symbols, colors, and panel labels in the PNG match the
   legend verbatim?

Return:
- Visual Pass / Revise verdict (PASS requires no readability/rigor blockers)
- Up to 4 high-impact concrete fixes (exact panel + element + specific fix)
```

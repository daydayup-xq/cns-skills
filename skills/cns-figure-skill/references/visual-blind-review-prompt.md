# Tiered Visual Blind Review & 3-Second Squint Test

## When to Trigger vs Skip (Both Modes)

Keep routine iterations snappy by gating isolated subagent review strictly on visual milestone complexity:

| Change type | Verification path |
|---|---|
| **Newly created `Main` figure** or **major structural layout redesign** | **Mode 2**: `export_and_audit()` + `check_legend_completeness()` -> **1 round zero-context multimodal blind review** (venue preset, `Main.png` and `FIGURE_LEGENDS.md` only). For requested fast Mode 2 delivery, keep audits and direct PNG inspection but skip the isolated review.<br>**Mode 1**: `audit_svg_html()` + `audit_pdf_print()` + direct PNG inspection -> **1 round Mode 1 Fact-Only Proofreader** post-selection (plus optional Aesthetic Craft Review on single-draft builds). |
| Minor tweak (`label`, `font size`, `ylim`, color polish) or **`Extended_Data/`** figure | Automated audits + **direct single-agent visual inspection** of the saved PNG (skip isolated reviewer & Gallery lookup unless requested) |

## Mode 2 — Zero-Context Multimodal Reviewer Dispatch

Invoke an isolated read-only subagent (using a separate provider/vision model if supported by your environment, otherwise a fresh native read-only subagent with zero plotting history) passing ONLY:
1. Target venue preset (`Nature`, `Cell`, `Science`, or `Top Conference`).
2. Image file: `<fig_dir>/Main.png`.
3. Paired legend: `<fig_dir>/FIGURE_LEGENDS.md`.

Do **NOT** pass plotting scripts or author explanations of what the figure is trying to show—the figure must speak for itself in 3 seconds.

### Review Rubric Prompt

```text
You are reviewing a newly rendered CNS / top-conference scientific results figure as a
zero-context senior editor seeing ONLY the rendered PNG and its paired caption.

Evaluate strictly across two lenses:

### Visual Lens A — 3-Second Squint Test & Composition Hierarchy
1. Visual Center of Gravity: Within 3 seconds, does the viewer's eye land immediately
   on the primary scientific finding rather than secondary controls or decorations?
2. Density & Gutters: Are there awkward dead voids, crushed labels, cramped ticks,
   overlapping scatter points lacking white halos, or clipped edge elements?
3. Instant Clarity: Are abbreviations/mini-schematics self-explanatory at first glance,
   and do panel flow/small multiples align cleanly across rows/columns?

### Visual Lens B — Palette Orthogonality & Reporting Rigor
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

---

## Mode 1 — Fact-Only Proofreader (Post-Selection)

When finalizing a direct draft or the author's selected layout, decouple **factual/technical proofreading** from aesthetic taste so approved compositions are never disrupted. Send the rendered `Main.png` (300 DPI / 3× magnification), the paper text/methods snippet, and `FIGURE_LEGENDS.md` to an isolated reviewer (or perform a strict 3× factual self-proofread only when isolated subagents cannot be spawned):

```text
You are a strict fact-and-layout proofreader checking an author-approved scientific
Figure 1 at 3x printed magnification against the paper text and caption.

Report FACTUAL and TECHNICAL faults ONLY:
1. Against the paper / data:
   - Any component, arrow direction, stage order, skip connection, resolution tap,
     chemical/mathematical symbol, or number that contradicts the paper or is fabricated
     without source-data backing.
   - Any fake quantitative panel (invented n, P-values, or fabricated numeric ticks)
     masquerading as real experimental results (unquantified qualitative sketches with
     no fake numbers are allowed).
2. On the sheet:
   - Text overlapping text, lines/curves/arrows passing through text, clipped edges,
     misspellings, one concept given two inconsistent names, or stretched icons.

For each confirmed fault, state: (1) exact location, (2) what currently stands there,
(3) what the paper/spec requires. Do NOT comment on taste, color preference, or suggest
layout redesigns. Write "PASS — no factual or technical faults" if clean.
```

## Mode 1 — Zero-Context Aesthetic & Craft Blind Review (Optional / Single-Draft)

Use when evaluating a single-draft Mode 1 Fig. 1 for publication craft before final delivery (send ONLY `Main.png` and `FIGURE_LEGENDS.md`):

```text
You are reviewing a publication-targeted Fig. 1 / overview schematic as a zero-context
senior art director seeing ONLY the rendered PNG and caption.

Evaluate strictly:
1. Publication Frame & Typography: Free of top banner titles, leaked venue names,
   sentence-long panel titles, oversized PPT headings, and middle-dot (·) AI phrase
   chains? Are body labels at crisp 6.5–8 pt print scale where space permits (panel letters / focal
   headers <= 9.0 pt)?
2. Anti-Cartoon & Visual Craft: Free of thick uniform black cartoon outlines, nested
   box-in-box cards, heavy gray T/cross dividers, decorative filler icons, crude low-fidelity
   clip-art standing in for complex real-world entities, and flat rainbow hues? Verify any
   icons/motifs depict actual paper entities at publication-grade fidelity. Is the palette
   disciplined (1-2 dominant hues + optional subtle accents) and surface styling appropriate
   (clean open white space, hairline grouping, or continuous domain structure)?
3. Content-Driven Balance & Honesty: Does the layout match the paper's actual logic
   (not a canned template), maintain balanced whitespace free of dead voids or cramped
   collisions without fake data panels, and convey the central story within 3 seconds?

Return:
- Visual Pass / Revise verdict
- Up to 4 concrete surgical fixes (exact panel + element + specific correction)
```

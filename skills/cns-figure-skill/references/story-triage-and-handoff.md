# Evidence Triage, 3-Tier Detail Routing & On-Demand Writer Handoff

## 1. Adaptive Zero-Friction Entry Mode

Do **NOT** burden the user with unnecessary questionnaires when they already know what figure they want:

- **Default Direct Mode** *(User specifies Fig X / experiment / layout target)*: Skip triage and follow the [mode decision](../SKILL.md) including the new Mode 1 style-count question. For a direct draft, pick the single highest-impact composition aligned with the claim, plot into `figures_final/FigX/`, and report the verified result.
- **4-Bucket Evidence Triage** *(Trigger ONLY when the user presents unsorted experiments, asks what story to build, or asks how to organize a full paper's figures)*: Sort every available result ruthlessly into four buckets, save `figures_final/STORY_OUTLINE.md`, and **pause for author sign-off on `STORY_OUTLINE.md` and any Gap/Killer-Experiment alerts before rendering figures** (unless the user explicitly asked to plan and plot in one pass):

| Bucket | Role | Admission Criterion |
|---|---|---|
| **1. Main Spine (`Fig. 1..N`)** | Progressive scientific narrative | Each main figure proves ONE non-redundant step of the core claim; weak or duplicate plots never dilute a main hero figure |
| **2. Extended Data (`ED01..`)** | Controls & deep breakdowns | Full cohort splits, hyperparameter sweeps, collinear confounder checks, small-`n` breakdowns |
| **3. Rebuttal Reserve (`REBUTTAL_NOTES.md`)** | Pre-computed defense checks | Sensitivity audits or minor methodological checks held in reserve rather than volunteered on main figures |
| **4. Gap / Killer-Experiment Alert** | Critical missing link | Flag any single experiment or statistical control needed to turn a correlational claim into a publishable flagship arc |

### Lightweight `figures_final/STORY_OUTLINE.md` Template

```markdown
# Working Manuscript Story Spine

- **Target Venue**: <Nature / Cell / Science / Top Conference>
- **Governing Arc (2-4 sentences)**: <How Fig. 1 -> Fig. N builds one coherent discovery>
- **Visual Center of Gravity**: <e.g., Setup & Calibration ~30% (Fig. 1-2) vs Core Discovery, Mechanism & Validation ~70% (Fig. 3-5)>

| Figure | Core Question | Width (journal preset, mm) | Primary Visual Form (Non-Recurring) | Hero Claim / Anchor Panel | Extended Data Scope | Claim Boundary / Guardrail | Status |
|---|---|---|---|---|---|---|---|
| Fig. 1 | ... | 183 mm | Conceptual / mechanism overview | ... | ... | ... | Supported |
```

**Whole-Paper Visual Rhythm Rule**: Plan chart forms and column widths across `Fig. 1–N` together so consecutive main figures do not recycle the exact same bar/heatmap/boxplot grid, and alternate single-column (`57 mm` Science, otherwise `82–89 mm`), 1.5-column (`114–120 mm`), and full-width (`170–183 mm`) displays where evidence weight warrants it.

---

## 2. Three-Tier Information Routing (Canvas vs Legend vs Handoff README)

Respect the distinct job of each text layer so figures stay clean and captions stay journal-ready:

1. **Tier 1 — Figure Canvas** *(Ultra-minimal, `<= 5` word titles)*: Visual variables, crisp tick units, `1–2` inline micro-callouts (`+38%`, `P = 0.002`, `n = 6`), and zero narrative prose.
2. **Tier 2 — `FigX/FIGURE_LEGENDS.md`** *(Telegraphic CNS caption, `80–280` words)*: Panel subject, exact sample sizes (`n`), center and error-bar/box definitions (`mean +/- SD`, `median +/- IQR`, `95% CI`), statistical test with sidedness and FDR correction, and symbol/scale-bar definitions. **Do not** repeat every plotted number or write long experimental methods.
3. **Tier 3 — Standardized 4-Section `FigX/README.md`** *(Writer-handoff memory updated whenever `FigX` is generated or revised)*:
   Generate via `cns_figure_kit.format_fig_readme(...)` (`panel_rows=[{"panel", "task", "values", "takeaway"}]`; pass `include_source_data=False` for pure conceptual Mode 1 figures) so a separate writing AI can draft accurate Results and Methods without reading raw code:
   1. `## 1. Scientific Role & Core Claim` — Why this figure exists in the paper and its single governing takeaway.
   2. `## 2. Experimental / Analytical Setup & Sample Sizes` — Cohorts, baselines, assay parameters, exact `n`, and controls.
   3. `## 3. Panel-by-Panel Key Numbers & Extended Data Map` — Structured table (`Panel | Task & Sample Size | Key Values vs Comparators | Takeaway`) plus `Extended_Data` list.
   4. `## 4. Claim Boundaries & Writing Guardrails` — Exact scope limits (correlation vs causation, negative/mixed comparisons, forbidden terminology).

---

## 3. On-Demand AI Writing Handoff Packaging

**Only run this step when the user explicitly asks to package or export figures for a local/downstream writing AI.** Keep routine figure iteration fast without creating extra folders unasked.

When requested:
1. If the paper also introduces released datasets, benchmarks, catalogs, or software resources, document their sizes, formats, split rules, and access URLs in `figures_final/DATA_RESOURCES.md`.
2. Build the compact, laptop-friendly handoff bundle (excluding >15 MB raw `Source_Data` tables while keeping `INDEX.csv` and small summary CSVs):
   ```python
   from cns_figure_kit import build_ai_handoff_package

   summary = build_ai_handoff_package(
       release_dir="figures_final",
       out_dir="outputs/Manuscript_AI_Handoff",
       zip_out="outputs/Manuscript_AI_Handoff.zip",
       max_source_file_mb=15.0,
   )
   ```
   This emits `00_START_HERE_AI_GUIDE.md`, `01_OVERALL_STORY_AND_PLAN.md`, optional `02_DATA_RESOURCES.md`, merged `Main_Figures_All.pdf` & `Extended_Data_All.pdf`, and every `FigX/{Main.pdf, Main.png, README.md, FIGURE_LEGENDS.md, Extended_Data/, Source_Data/INDEX.csv}` ready to hand directly to `cns-writing-skill`.

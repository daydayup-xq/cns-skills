# Canonical `figures_final/FigX/` Directory Schema, Archival & R Fallback

## 1. Single Canonical Output Tree

Never scatter updated figures across ad-hoc `v2/`, `final_new/`, or dated output folders. Keep **one live canonical directory** (`figures_final/`) organized cleanly by figure slot so every collaborator, manuscript script, and reviewer reads the exact latest release:

```text
<project_root>/
├── figures_final/
│   ├── palette.json                     # Locked project palette across Fig1..FigN
│   ├── STORY_OUTLINE.md                 # Optional: high-level triage/story spine across figures
│   ├── DATA_RESOURCES.md                # Optional: released atlas/dataset specs for handoff
│   ├── Main_Figures_All.pdf             # Auto-merged multi-page Main PDF
│   ├── Extended_Data_All.pdf            # Auto-merged multi-page Extended Data PDF
│   ├── Fig1/                            # Mode 1 conceptual / overview figure
│   │   ├── Main.pdf                     # Vector publication deliverable (audit clean)
│   │   ├── Main.svg                     # Editable vector source
│   │   ├── Main.png                     # 300 DPI quick-inspect raster preview
│   │   ├── Fig1_source.html             # Wrapped print HTML/SVG source
│   │   ├── build_fig1.py                # Reproducible builder script
│   │   ├── Fig1_vector.pptx             # Optional: packaged SVG (default PPTX request)
│   │   ├── Fig1_editable.pptx           # Optional: 1:1 native PPTX replication (on request)
│   │   ├── concepts/                    # Gallery refs, icon sheets & exploratory drafts
│   │   ├── README.md                    # Standardized 4-section writer handoff summary
│   │   └── FIGURE_LEGENDS.md            # Telegraphic caption (80-280w)
│   └── Fig2/                            # Mode 2 quantitative results figure
│       ├── Main.{pdf,svg,png}
│       ├── README.md
│       ├── FIGURE_LEGENDS.md            # Telegraphic caption (80-280w): n, SD/SEM/CI, stats
│       ├── Extended_Data/
│       │   └── ED01_controls.{pdf,svg,png}
│       └── Source_Data/
│           ├── INDEX.csv                # Maps panel -> CSV file -> columns -> description
│           └── fig2_a_summary.csv
└── archive/
    └── figures_superseded/
        └── <YYYYMMDD>_Fig1_<tag>/       # Archived superseded structural versions
```

---

## 2. Archival, Stale Cleanup & Untouched-Figure Protection

Follow this exact lifecycle whenever updating an existing figure or replacing a figure's structure:

```python
from cns_figure_kit import (
    archive_superseded_figure,
    cleanup_scratch_files,
    ensure_fig_bundle,
    export_and_audit,
    rebuild_combined_pdfs,
    snapshot_untouched_figures,
    verify_source_data_index,
    verify_untouched_figures,
    write_source_data_index,
)

# 1. Protect sibling figures before touching Fig2
snap = snapshot_untouched_figures("figures_final", exclude_figs=["Fig2"])

# 2. If structurally redesigning Fig2, archive the superseded release first
archive_superseded_figure("figures_final", "Fig2", tag="before_composite_redesign")

# 3. Ensure canonical Fig2 folders exist and render Main + Extended_Data via export_and_audit()
fig_dir = ensure_fig_bundle("figures_final", "Fig2")
export_and_audit(fig, fig_dir / "Main", dpi=300, expected_data_sig=sig)

# 4. Update Source_Data/INDEX.csv and verify every referenced CSV exists
write_source_data_index(fig_dir, [{"panel": "a", "file": "fig2_a_summary.csv", "description": "...", "columns": "..."}])  # "file" is relative to Source_Data/
verify_source_data_index(fig_dir)

# 5. Purge any transient draft/temp artifacts and rebuild multi-page combined PDFs
cleanup_scratch_files(fig_dir)  # Only the current slot, never its siblings
rebuild_combined_pdfs("figures_final")

# 6. Guarantee zero unintended edits to Fig1, Fig3, ...
verify_untouched_figures("figures_final", snap)
```

### Cleanup & On-Demand AI Handoff Packaging
- Delete scratch scripts, intermediate test PNGs, `*_draft*`, `*_old*`, `*_v[0-9]*`, and `*.tmp` files from the current figure slot after verifying outputs. `cleanup_scratch_files()` skips `concepts/` and `Source_Data/`. `build_ai_handoff_package()` excludes `concepts/`.
- Use `archive/figures_superseded/<YYYYMMDD>_FigX_<tag>/` only for structurally superseded figure milestones worth keeping recoverable—never as a parallel live output directory.
- Keep every `FigX/README.md` current in standardized 4-section format (`format_fig_readme`). When (and only when) the user asks to package deliverables for a local/downstream writing AI, call `build_ai_handoff_package("figures_final", out_dir, zip_out=...)` to emit a lightweight self-contained bundle with `00_START_HERE_AI_GUIDE.md`, `01_OVERALL_STORY_AND_PLAN.md`, and optional `02_DATA_RESOURCES.md`.

---

## 3. Optional R (`ggplot2` + `patchwork`) Equivalence Template

Use Python (`cns_figure_kit.py`) by default. If a project explicitly requires R (`ggplot2` / `patchwork` / `ComplexHeatmap`), preserve the same fixed millimeter canvas, selected print family, `cairo_pdf`/`svglite` vector devices, and `figures_final/FigX/` bundle schema:

```r
library(ggplot2)
library(patchwork)
library(svglite)

theme_cns <- function(base_size = 7.5, family = Sys.getenv("CNS_FIGURE_FONT", "Arial")) {
  # Pass the same installed family as the Python renderer.
  theme_classic(base_size = base_size, base_family = family) +
    theme(
      axis.line = element_line(linewidth = 0.30, colour = "#303A40"),
      axis.ticks = element_line(linewidth = 0.25, colour = "#303A40"),
      legend.text = element_text(size = 6.5),
      axis.text = element_text(size = 6.5, colour = "#303A40"),
      axis.title = element_text(size = 7.5, colour = "#1F2429"),
      plot.title = element_text(size = 8.0, face = "bold", colour = "#1F2429"),
      legend.background = element_blank(),
      legend.key = element_blank(),
      plot.background = element_rect(fill = "#FFFFFF", colour = NA)
    )
}

# Exact target width in mm (e.g. W_MM = 183 Nature, 174 Cell, 180 Science, 170 Conference)
W_MM <- 183; H_MM <- 140
ggsave("figures_final/Fig2/Main.pdf", plot = final_patchwork,
       device = cairo_pdf, width = W_MM, height = H_MM, units = "mm")
svglite("figures_final/Fig2/Main.svg", width = W_MM / 25.4, height = H_MM / 25.4)
print(final_patchwork); dev.off()
```

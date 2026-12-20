# Text Economy, Mathtext & Zero-Fallback Typography Rules

## 1. Canvas Word & Character Budgets

A results figure is a visual instrument, not an abstract. Keep canvas text crisp so readers parse trends within `2–3` seconds and move explanations to `FIGURE_LEGENDS.md`.

| Canvas element | Target budget | Hard rule |
|---|---|---|
| Panel title | `2–5` words (`<= 34` chars) | State variable or contrast cleanly; cut `"Comparison of..."`, `"Analysis of..."`, `"Results showing..."` |
| Axis label | `2–4` words + short unit | Avoid parenthetical prose clauses; target `<= 42` chars total (`verbose_labels` audit warns above `42` chars) |
| Panel micro-callouts | `1–2` callouts per panel | Concise stats only (`r = 0.84, P < 10^-4`, `+38%`, `n = 6 pairs`) |
| Difference/delta panels | Always tag `Δ` explicitly | E.g., `Δ AUC`, `Δ Score (treated − ctrl)` — never leave positive/negative sign convention ambiguous |
| Small-sample summaries (`n <= 15`) | Show data + exact `n` | Overlay individual observations on the summary and annotate `n` on canvas or in legend |
| Multi-panel footnotes | **Zero on canvas** | Put sample sizes, statistical test names, and abbreviations into `FIGURE_LEGENDS.md` |

### Before -> After De-Cluttering Examples

| Verbose draft text (Avoid) | Concise CNS replacement (Use) |
|---|---|
| `Comparison of Prediction Accuracy Across Five Downstream Benchmarks (Mean +/- SEM)` | `Benchmark accuracy` |
| `Log10-Transformed False Discovery Rate (-log10 FDR)` | `r"$-\log_{10}(\mathrm{FDR})$"` |
| `Difference in Relative Signal Between Treated Group and Matched Control` | `Δ Signal (Treated − Ctrl)` |
| `Measured Thermal Conductivity Across Operating Temperatures (W m^-1 K^-1)` | `r"Thermal conductivity ($\mathrm{W\,m^{-1}\,K^{-1}}$)"` |

---

## 2. Bundled Nimbus Sans Typography & Zero DejaVu Policy

Headless Linux servers often lack licensed `Helvetica` and `Arial`, causing `matplotlib` to fall back silently to wide `DejaVu Sans`—inflating axis widths and shifting line wraps inconsistently across machines.

`cns_figure_kit.install_cns_style()` bundles `NimbusSans-{Regular,Bold,Italic,BoldItalic}.otf` directly inside `assets/fonts/` and registers them via `matplotlib.font_manager.fontManager.addfont(...)`, setting:
- `pdf.fonttype = 42` (embedded TrueType/OpenType searchable fonts, never broken Type 3 bitmaps)
- `svg.fonttype = "none"` (real editable text in Inkscape / Illustrator)
- `mathtext.fontset = "custom"` with `Nimbus Sans` for roman, italic, bold, and sans math glyphs

### Forbidden Unicode Subscripts & Superscripts (`DejaVuSans` Traps)

Even with `Nimbus Sans` registered globally, **raw Unicode sub/superscript glyphs** (`₁`, `₂`, `₀`, `⁺`, `⁻`, `ₙ`) do **not** exist in `NimbusSans-Regular.otf`. A single `₁` anywhere in a title silently forces Matplotlib to embed `DejaVuSans` into the PDF!

| Never write raw Unicode | Always write Nimbus mathtext / supported glyphs |
|---|---|
| `log₁₀(P)` / `log₂FC` | `r"$\log_{10}(P)$"` / `r"$\log_{2}\mathrm{FC}$"` |
| `10⁻³` / `Ca²⁺` / `R²` | `r"$10^{-3}$"` / `r"$\mathrm{Ca}^{2+}$"` / `r"$R^{2}$"` (use mathtext even for supported `²` and `³`) |
| `-0.4` (ASCII hyphen for minus) | `"−0.4"` (true minus `\u2212` is present in Nimbus Sans) |
| Inline `"△"` glyphs causing glyph fallback | `plot(..., marker="^", fillstyle="none")` or automatic `export_and_audit()` vector triangle replacement |

With PyMuPDF, `check_pdf_fonts_and_bounds()` reports non-whitelisted fonts (including `DejaVuSans`) in `fallback_fonts` and sets `ok=False`. `export_and_audit(strict=True)` raises on failure. If `pymupdf_available=False`, the compiled-PDF checks were skipped.

---

## 3. Numeric Alignment & Clean Vector Formatting

- Align any tabular or summary numeric text columns (`ha="right"`) cleanly against companion plot rows so decimals line up vertically, and keep all rotated/tick labels clear of adjacent headers (`crowded_labels` audit flags gaps `< 1.8 pt`).

---

## 4. Legend & Statistical Reporting Audit (`check_legend_completeness`)

Keep every `FigX/FIGURE_LEGENDS.md` concise and telegraphic (`80–280` words) rather than duplicating Methods or dense numbers visible on plots, and validate statistical completeness automatically:

```python
from cns_figure_kit import check_legend_completeness

leg_audit = check_legend_completeness(fig_dir / "FIGURE_LEGENDS.md")
print(leg_audit["warnings"])  # Flags missing n, SD/SEM/CI/IQR, or statistical test wording
```

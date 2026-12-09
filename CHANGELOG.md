# Changelog

All notable releases of `cns-skills` are documented here.

## v2.3.0 (2026-12-09) — Open-Source Cross-Disciplinary Release

### Added
- Standalone open-source repository structure with `install.py` (auto-detecting Claude Code, Codex CLI, Antigravity, Cursor, and workspace `.agents/skills/` targets), deterministic `build.py` release packager, bilingual English/Chinese documentation (`README.md`, `README.zh-CN.md`), synthetic Nature-width showcase figure, unit & purity test suite (`tests/`), and dual-matrix GitHub Actions CI (`test-full` + `test-without-pymupdf`).

### Changed & Refined (`cns-results-figure-skill`)
- Pruned non-universal single-domain plotting helpers and lab/model-specific paradigm guides so every rule generalizes across physical, life, earth, and computational sciences.
- Formalized the **Visual-Anchor Fork** (`Anchor A: Dominant Hero Panel` vs `Anchor B: Homogeneous Small-Multiple Grid` when no single dramatic case dominates).
- Kept bundled Helvetica-metric `NimbusSans-*.otf` (`pdf.fonttype=42`, `svg.fonttype="none"`), graceful lazy `PyMuPDF` fallback (`_get_fitz()`), `< 1.8 pt` horizontal header collision warnings, `> 16 mm` outer blank-margin detection, deuteranopia CVD palette warnings, per-block `check_legend_completeness()`, `embed_raster_plate()` pixel-coordinate preservation, SHA-256 sibling figure protection, and on-demand `build_ai_handoff_package()`.

### Changed & Refined (`cns-writing-skill`)
- Generalised all narrative habit briefs, blueprint templates, and writing principles across all scientific and engineering domains while keeping strict `Phase 0–4` stage gating, `Express Surgical Mode`, user-override priority, `manuscript_hygiene.py` (`--scan-handoff`, `--bib`, `--verify-doi`, `--strict-order`), and host-agnostic zero-context Dual-Lens Blind Review.

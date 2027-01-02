# Changelog

All notable releases of `cns-skills` are documented here.

## Unreleased (2027-01-02) — Per-run split discipline, single-source sync & silent weekly updates

- Isolate `train` (fitting), `validation` (checkpoint selection and tuning), and `test` **per run** rather than hiding `test` across a project: evaluate fixed candidates on `test` during development, support optional `--split` metadata and `non_goals` phase-transition reminders in `cns_lab.py`, and report `test` results for `L2` and paper benchmarks.
- Add single-source symlink installation (`install.py --link`, with automatic atomic-copy fallback for git-tracked workspace skill directories), silent weekly GitHub ETag auto-updates (`install.py --update`, protecting dirty or ahead-of-remote local edits and `"pin_skills": true` workspaces), and automatic in-place refresh of stale managed `<!-- cns-research:start -->` blocks in `AGENTS.md`.
- Harden CLI and handoff integrity across `cns_lab.py`, `cns_figure_kit.py`, `cns_fig1_kit.py`, and `cns_evolve.py`: exclude failed/stale runs from rankings and verified exports, ignore multi-seed repeats in `PLATEAU DETECTED` and pending/crashed/`engineer` runs in `OVER-PATCHED`, resolve nested Git worktree `code_root` before shared `.cns` ledgers, purge stale handoff artifacts, cover error bars/masks/data-space patches in `plotted_data_signature`, preserve scalar image dynamic range and SVG T-bar inhibition markers in PPTX export, and scrub titles before GitHub duplicate checks.

## Unreleased (2026-12-27) — Research handoffs and evidence retrieval

- Read current options with `status --brief --track NAME` and retrieve a single finding with `knowledge LINE`. Earlier projects can keep their notes read-only or [opt in to managed findings](skills/cns-research-skill/README.md#keep-decisions-recoverable).
- Preserve earlier answers in searchable history and review new evidence in pages before replacing a study decision. Keep shared goals separate from short-term actions.
- Check evaluation scope, run ownership and live process state before comparisons or finalization. See the [workspace rules](skills/cns-research-skill/README.md#workspace-rules) for existing runs and new protocols.

## Unreleased (2026-12-26) — MIT License, First-Screen Quick Start & Research Skill Hardening

- **Licensing**: switched the entire `cns-skills` suite back to the **MIT License** (personal, academic, teaching, and commercial use all permitted). Bundled `Nimbus Sans` fonts continue under GNU AGPL v3.0 with the Font Embedding Exception (`THIRD_PARTY.md`).
- **Research Skill (`cns-research-skill`)**: broadened scope to research in any field, kept `.cns/KNOWLEDGE.md` focused with explicit sibling archives (`<!-- cns:archive ... -->`) and independent drift rechecks before reinvesting, and tracked post-note research lessons cleanly.
- **Documentation & Onboarding**: promoted the one-sentence agent install and copy-paste prompt table to the top of `README.md` and `README.zh-CN.md`, added companion links to [CNS Paper Figure Gallery](https://daydayup-xq.github.io/cns-paper-figure-gallery/), video tutorial / community channels, and Star History charts, and added an optional 1-minute demo / before-after proof guideline to `CONTRIBUTING.md`.
- **Site Dev Ergonomics**: updated `site/vite.config.ts` to auto-detect sibling `../../cns-paper-figure-gallery` for local `/companion/` previews (retaining legacy fallback).

## v2.5.0-beta (2026-12-20) — Unified Fig. 1 & Results Figure Suite (`cns-figure-skill`)

- Renamed `cns-results-figure-skill` to **`cns-figure-skill`** (`v2.5.0-beta`) and unified **Mode 1 (Fig. 1 / Conceptual, Mechanism & Architecture Main Figure)** and **Mode 2 (Data-Driven Results Figures)** under one clear Step 0 decision table (`install.py` automatically removes legacy `cns-results-figure-skill` directories on upgrade):
  - Added strict Step 0 routing (`Mode 1: HTML/CSS/SVG` vs. `Mode 2: exact-mm Matplotlib` vs. `Hybrid` vs. `Mode 0: Evidence Triage`) so each workflow stays isolated and zero-bloat while sharing `figures_final/palette.json` and canonical `figures_final/FigX/` handoff bundles.
  - Added [references/fig1-overview-and-pptx.md](skills/cns-figure-skill/references/fig1-overview-and-pptx.md) codifying Mode 1: zero-fabrication evidence boundary, target-venue reference routing (3 CNS flagships by default, auto-matching CNS portfolio journals in the live CNS Paper Figure Gallery, and web-search fallback for external conferences/journals), orthogonal Visual Language (`V1–V3`) × Compositional Topology routing, optional text-free transparent icons, multi-artist divergent exploration, TrueType Helvetica-metric `@font-face` embedding (`0` Type 3 glyph programs in Chromium PDFs), decoupled Fact-Only Proofreading, and zero-popup `svgBlip` `.pptx` packaging plus 1:1 frontier-model native `.pptx` replication.
  - Added `scripts/cns_fig1_kit.py` (`resolve_gallery_venue`, `search_gallery_inspiration` across `hero` and `results` with flagship default & venue routing, `download_gallery_refs`, `extract_transparent_icon`, `slice_icon_sheet`, `build_nimbus_font_face_css`, `wrap_cns_svg_html`, `svg_arrow_marker_def`, `extract_standalone_svg`, `audit_svg_html`, `audit_pdf_print` with ink-box text collisions and Liang-Barsky line/curve-through-text checks, `render_html_to_pdf_png`, silent cross-platform `package_svg_as_pptx` with materialized arrowheads, plus lightweight `make_cns_pptx` / `add_mm_*` / `audit_pptx_figure` / `make_side_by_side_diff` helpers) and unit tests in `tests/test_fig1_kit.py`.
  - Refined **Mode 2 (Results Figures)** without altering existing principles: added optional `section="results"` Gallery layout grounding, optional high-density composite chart repertoire bounded by a 3-rule Composite Density Budget, flood-fill `crop_white_bg_icon(..., remove_bg=True)` + exact-mm `add_rgba_icon()` for subtle semantic logos, discipline-agnostic task-native mini-schematics (explicitly avoiding generic boxed flowcharts), and encoding honesty guardrails.
- The research agent asks before separating an independent question. Optional research tracks follow hypothesis ancestry and can be queried without switching the whole project's phase.
- Group comparisons by track, dataset, evidence tier and evaluation hash to avoid false plateaus. Simplify experiment planning around the intended claim and its smallest informative test.

## v2.4.0-beta (2026-12-11) — Long-Horizon Research Skill (`cns-research-skill`)

### Changed
- **Licensing**: relicensed the entire suite from MIT to the **PolyForm Noncommercial License 1.0.0**. Personal, academic, teaching, and other noncommercial use remains free; commercial use now requires a separate license from the copyright holder. Bundled `Nimbus Sans` fonts keep their own AGPL-3.0 + font-embedding exception.
- **Documentation**: rewrote `README.md` and `README.zh-CN.md` around the suite's design philosophy, disk-truth architecture, and beta status; all four skills are now explicitly marked `beta` in badges, version metadata, and per-skill READMEs. Added a **Why We Built This** section explaining the reaction to overweight research skills, a **Learn from Great Figures** section linking the [CNS Paper Figure Gallery](https://daydayup-xq.github.io/cns-paper-figure-gallery/) as a companion inspiration library, and a Quick Start that installs by simply asking the agent, recommends retiring overlapping research-management skills, and shows one-prompt first runs for both greenfield and brownfield projects.

### Added
- **`cns-research-skill`** (`skills/cns-research-skill/`): a lean, Python 3.9+ stdlib-only research harness patch designed to sit upstream of `cns-results-figure-skill` and `cns-writing-skill`:
  - Shared single-source-of-truth workspace (`.cns/NOW.md`, `.cns/KNOWLEDGE.md`, `.cns/TRUTH_MAP.json`, `.cns/HARNESS_NOTES.md`, immutable `ledger/*.jsonl`, and per-run `.cns/runs/<run_id>/` snapshots) anchored across Codex, Antigravity, Claude Code, Cursor, and T3Code via managed `AGENTS.md` + one-line `@AGENTS.md` bridges.
  - North Star Thesis & Current Phase Focus pinning (`cns_lab.py phase`) with observable exit criteria and out-of-scope non-goals to prevent long-horizon goal drift.
  - Clean anti-entropy layout (`cns_lab.py init --scaffold`): `src/`, `base_src/` (isolated third-party models/baselines), frozen shared `eval/`, `configs/`, `data/`, `outputs/`, ephemeral `scratch/` (`--attach` + `cns_lab.py gc`), gitignored `.cns/` (survives `git reset` & worktrees), and `_archive/`.
  - Default `uv` environment management (`env_cmd: "uv run python"`, overridable via `register env`), quiet-by-default `run` with `--timeout` process-tree kills, launch-time async snapshots (`start` + `verdict` finalization with live PID liveness checks), comparative pre-accept leakage/runtime diffing (`compare`), and optional PreToolUse frozen-file `guard`.
  - Brownfield onboarding (`cns_lab.py adopt`) for messy multi-version repositories with duplicate-version detection, orphan result flagging, `.rgignore` physical quarantine shielding, and optional reversible `--tidy` archiving.
  - Crazy-scientist ideation & anti-stacking discipline: 4-slot high-school-readable hypothesis contract, sequential orthogonal seeding + pairwise shootout, pre-validation jargon warnings, `OVER-PATCHED` complexity circuit breaker, ScientistTwo-inspired full-trajectory evolution (`cns_lab.py lineage`), mechanistic probes, Minimal Core reverse method refinement, and zero-context triple-lens review.
  - Bounded active code snapshot pool (`refs/cns/runs/<run_id>`, default `20`, auto-evicting lowest-ranked runs while protecting Champion/Baseline/Running/Top-3 Frontier), 1-second `restore <run_id>`, automatic `PLATEAU DETECTED` alerts, multi-parent `--parent H04,H09` cross-pollination, and compact `lineage` folding.
  - Verified downstream handoff (`cns_lab.py export-figure`) generating `Source_Data/INDEX.csv`, `experiment_summary.csv`, `PROVENANCE.md`, and `EXPERIMENT_STORY_HANDOFF.md` for `cns-results-figure-skill`.
- **`cns-evolve-skill`** (`skills/cns-evolve-skill/`): a Python 3.9+ stdlib-only meta-skill for low-friction Harness RSI (Google Research *RRSI* + offline **Dream Consolidation** + Anthropic simplification + *Darwin* tie-to-shorter ratchet) plus scrubbed upstream GitHub issue/PR drafting:
  - 3-layer Scope Firewall (`project` vs `personal` vs `universal`) with strict per-module cross-project recurrence (`cns_evolve.py signal`) to stop single-request overfitting.
  - Zero-token structural/budget/link/privacy linter (`cns_evolve.py check`), RRSI edit ledger (`history` / `record-edit`), `Prune Set B_t` auditor (`prune-audit`), **14-day passive `shadow` trials** (zero heavy re-runs), and offline **`dream` consolidation** (`--check` / `--stage` / `--snooze` / `--complete`).
  - Evidence-backed, privacy-scrubbed upstream issue drafter (`draft-issue` + `scrub`) with duplicate search and strict human approval gates.
- Extended `install.py` (`--skill research|evolve`, `--target agents`), `build.py` (`EXPECTED_FILE_COUNTS`), and added comprehensive unit tests in `tests/test_cns_lab.py` and `tests/test_cns_evolve.py`.

## v2.3.0 (2026-12-09) — Open-Source Cross-Disciplinary Release

### Added
- Standalone open-source repository structure with `install.py` (auto-detecting Claude Code, Codex CLI, Antigravity, Cursor, and workspace `.agents/skills/` targets), deterministic `build.py` release packager, bilingual English/Chinese documentation (`README.md`, `README.zh-CN.md`), synthetic Nature-width showcase figure, unit & purity test suite (`tests/`), and dual-matrix GitHub Actions CI (`test-full` + `test-without-pymupdf`).

### Changed & Refined (`cns-results-figure-skill`)
- Pruned non-universal single-domain plotting helpers and lab/model-specific paradigm guides so every rule generalizes across physical, life, earth, and computational sciences.
- Formalized the **Visual-Anchor Fork** (`Anchor A: Dominant Hero Panel` vs `Anchor B: Homogeneous Small-Multiple Grid` when no single dramatic case dominates).
- Kept bundled Helvetica-metric `NimbusSans-*.otf` (`pdf.fonttype=42`, `svg.fonttype="none"`), graceful lazy `PyMuPDF` fallback (`_get_fitz()`), `< 1.8 pt` horizontal header collision warnings, `> 16 mm` outer blank-margin detection, deuteranopia CVD palette warnings, per-block `check_legend_completeness()`, `embed_raster_plate()` pixel-coordinate preservation, SHA-256 sibling figure protection, and on-demand `build_ai_handoff_package()`.

### Changed & Refined (`cns-writing-skill`)
- Generalised all narrative habit briefs, blueprint templates, and writing principles across all scientific and engineering domains while keeping strict `Phase 0–4` stage gating, `Express Surgical Mode`, user-override priority, `manuscript_hygiene.py` (`--scan-handoff`, `--bib`, `--verify-doi`, `--strict-order`), and host-agnostic zero-context Dual-Lens Blind Review.

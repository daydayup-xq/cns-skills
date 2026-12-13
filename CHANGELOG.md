# Changelog

All notable releases of `cns-skills` are documented here.

## Unreleased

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

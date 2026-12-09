# `cns-writing-skill` (v2.3)

A standalone, domain-agnostic, stage-gated skill for planning, drafting, reviewing, and polishing flagship **Cell**, **Nature**, **Science**, and domain-top academic manuscripts—designed to pair natively with **`cns-results-figure-skill`** figure-handoff bundles.

## Key Capabilities

1. **Adaptive Entry Modes & User Override**:
   - **Stage-Gated Flagship Workflow (`Phase 0 -> Phase 4`)**: Empirical calibration of 5 journal narrative habits (audience horizon, Results opening move, method-to-insight split, evidence pacing, benchmark balance) from recent 1–2 year benchmark papers, `MANUSCRIPT_BLUEPRINT.md` compass tracking, feedback triage into reusable Global Rules, and hard section checkpoints.
   - **Express Surgical Bypass & Batch Override**: Instant direct editing for targeted paragraph polishing or local fixes, plus direct compliance when the user requests multi-section batching or fast drafts without subagent pauses.
2. **Co-Elevated Narrative Framing**: Never fabricates numbers, facts, or citations, while proactively pitching 1–2 higher-elevation CNS narrative arcs when given raw `Fig*/README.md` outputs without a settled thesis.
3. **Native Figure-Handoff Ingestion (`manuscript_hygiene.py --scan-handoff`)**: Automatically discovers `00_START_HERE_AI_GUIDE.md`, `01_OVERALL_STORY_AND_PLAN.md`, `02_DATA_RESOURCES.md`, and per-figure 4-section `Fig*/README.md` + `FIGURE_LEGENDS.md` files to pre-populate exact quantitative facts and claim-boundary guardrails while keeping the author's stated story arc in command.
4. **Deterministic Hygiene & BibTeX Checker (`scripts/manuscript_hygiene.py`)**: Stdlib-only Python verifier separating blocking `errors` (`[VERIFY]`/`TODO`, LaTeX stray backticks, compiler `.log` errors, missing `.bib` citation keys, invalid DOIs with `--verify-doi`, `--strict-order` whole-paper checks) from advisory `warnings` (em-dash density, mid-paper citation jumps, uncited `.bib` keys).
5. **Portable Zero-Context Dual-Lens Blind Review**: Evaluates each drafted stage across **Lens A (Broad-Peer / High-School Readability)** and **Lens B (Target-Journal Rigor, Narrative Habit Fit & Defensibility)** using cross-provider reviewers where supported or native isolated subagents locally (`>= 8.0 / 10`, `0` blockers).

## Package Structure

```text
cns-writing-skill/
├── SKILL.md
├── README.md
├── agents/openai.yaml
├── scripts/
│   └── manuscript_hygiene.py
└── references/
    ├── blueprint-template.md
    ├── writing-principles.md
    └── dual-lens-review-prompt.md
```

## Installation Across Agents

Recommended (from the repository root):

```bash
python3 install.py --skill writing
```

Or copy `cns-writing-skill/` manually into your skill folder:
- **Codex CLI**: `~/.codex/skills/cns-writing-skill/`
- **Antigravity**: `~/.gemini/config/skills/cns-writing-skill/`
- **Claude Code**: `~/.claude/skills/cns-writing-skill/`
- **Cursor**: `~/.cursor/skills/cns-writing-skill/`

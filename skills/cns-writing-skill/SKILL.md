---
name: cns-writing-skill
description: "End-to-end, stage-gated workflow for planning, drafting, and revising flagship academic manuscripts (Cell, Nature, Science, and domain venues). Supports Chinese and English prompts (写论文, 学术论文, 论文改写, manuscript writing), automatic ingestion of figure-handoff READMEs and data resource docs, express surgical edits for local revisions, deterministic BibTeX and hygiene checks, empirical venue-habit calibration, and zero-context dual-lens blind review."
license: "MIT"
metadata:
  version: "2.3.0-beta"
  runtime: "Python 3.9+ stdlib (manuscript_hygiene.py)"
---

# CNS Writing Skill (v2.3)

A lean, domain-agnostic workflow for co-authoring publication-grade manuscripts. Match the user's language in conversation and in `MANUSCRIPT_BLUEPRINT.md`; write the manuscript in the target journal's language.

**Running the bundled hygiene script from any working directory**: Invoke using the `<skill_dir>` directory containing this `SKILL.md` and `python3` (for example `python3 ~/.codex/skills/cns-writing-skill/scripts/manuscript_hygiene.py`).

## Core Principles

1. **Facts are sacred; narrative framing is co-elevated**: Never fabricate data, numbers, citations, or unproven experiments. Yet do not stay passive when given raw `Fig*/README.md` summaries without a polished thesis: proactively pitch 1–2 higher-elevation CNS narrative arcs if needed, while letting the user hold final sign-off at Gate 0. (Raw pre-experiment ideation belongs upstream of this skill.)
2. **One living blueprint per paper**: Maintain `MANUSCRIPT_BLUEPRINT.md` inside the manuscript project directory to track the story spine, venue narrative habits, ingested figure facts, progress, and distilled global writing rules.
3. **Empirical venue & narrative-habit calibration**: Ground not just formatting/word limits, but how recent (1–2 year) target-venue papers pitch significance, open Results subsections, allocate method detail, and balance discovery vs benchmarks.
4. **Stage gating & fast overrides**: Draft full sections one stage at a time (`Stage k -> check -> review -> user approval`), while respecting **User Override**: stage gates and blind reviews are default quality rails, never cages—comply immediately when a user explicitly asks to batch sections, run a fast draft without subagents, or override a house convention.
5. **Companion Skill Handshake**: Works 100% standalone, and pairs seamlessly with `cns-figure-skill` by reading its `STORY_OUTLINE.md` / `01_OVERALL_STORY_AND_PLAN.md`, 4-section `Fig*/README.md`, `FIGURE_LEGENDS.md`, and `02_DATA_RESOURCES.md`.
6. **Progressive disclosure**: Open reference files only when needed:
   - [references/blueprint-template.md](./references/blueprint-template.md) — Phase 0 blueprint setup.
   - [references/writing-principles.md](./references/writing-principles.md) — Before drafting or revising prose.
   - [references/dual-lens-review-prompt.md](./references/dual-lens-review-prompt.md) — Phase 2 independent review.

---

## Entry Mode Router (Fast vs Full)

- **Express Surgical Mode** *(User asks to polish a paragraph, tighten an abstract snippet, fix specific sentences, or adjust wording without drafting a full section)*: Read existing `MANUSCRIPT_BLUEPRINT.md` (if present) and [references/writing-principles.md](./references/writing-principles.md), apply clean edits directly, run `manuscript_hygiene.py`, and report concisely without Gate 0 or multi-round subagents (unless the user explicitly asks for blind review).
- **Stage-Gated Manuscript Workflow** *(Default when starting a paper, structuring Results/Discussion, or drafting complete sections)*: Execute **Phases 0 to 4** below.

---

## Phase 0: Handoff Ingestion, Empirical Narrative Calibration & Blueprint Lock

### Step 0.1 — Auto-Ingest Workspace & Propose Narrative Options When Helpful
1. If a workspace or figure-handoff directory exists, run first:
   ```bash
   python3 <skill_dir>/scripts/manuscript_hygiene.py --scan-handoff <project_or_handoff_dir> --json
   ```
   Read any discovered `00_START_HERE_AI_GUIDE.md`, `01_OVERALL_STORY_AND_PLAN.md` (`STORY_OUTLINE.md`), `02_DATA_RESOURCES.md` (`DATA_RESOURCES.md`), and `Fig*/README.md` + `FIGURE_LEGENDS.md` to pre-populate exact headline numbers, sample sizes (`n`), Extended Data maps, resource descriptions, and Claim-Boundary Guardrails. For benchmarks with a test split, confirm headline results use test rather than validation.
2. If the user provides rich figures/READMEs without a tight narrative arc, synthesize 1–2 concise CNS narrative framing candidates upfront so the user only picks or tweaks rather than writing an outline from blank paper.
3. Ask concisely **only** for genuinely missing decisions not already answered on disk or in chat: target journal, paper type/pillars, format (`LaTeX` vs `Markdown`/`Word`), spelling variant (`UK Oxford -ize` vs `US`), read-only baselines, and Rebuttal Reserve items.

### Step 0.2 — Empirical Calibration of Venue Narrative Habits (Last 1–2 Years)
Search **3–5 representative papers published within the last 1–2 years** in the target journal (or journal class) on related topics, plus official author guidelines. Distill a compact **Venue Style & Narrative Habit Brief** covering BOTH format rules AND 5 editorial/narrative habits:
1. **Audience Horizon & Pitch Radius**: Does this venue frame significance for broad non-specialist readers (universal scientific principles) or deep specialized method/benchmark breakthroughs?
2. **Results Subsection Opening Move**: Do Results subsections open with overarching conceptual significance (`Why it matters -> Test -> Evidence`), or open immediately with experimental/analytical execution?
3. **Method-to-Insight Ratio & Detail Placement**: How rapidly do paragraphs pivot from mechanism/computation to insight, and what technical detail moves to *Methods* / *Supplement*?
4. **Evidence Pacing & Subsection Landings**: Headline number selectivity in prose; declarative synthesis endings vs dry numerical recaps or preview questions.
5. **Benchmark & Resource Positioning**: Relative narrative space given to quantitative benchmarking vs substantive discovery or resource utility.
Plus per-section caps, figure-legend conventions, and house rules (`UK/US`, statistics/`P`-value notation).

### Step 0.3 — Initialize `MANUSCRIPT_BLUEPRINT.md` & Lock Stage Plan
Using [references/blueprint-template.md](./references/blueprint-template.md), create or update `MANUSCRIPT_BLUEPRINT.md` containing the Venue Style & Narrative Habit Brief, user-approved story spine, **Section 2.5 Figure & Data Resource Handoff Map**, stage plan, word budgets, and initial guardrails.

**Gate 0**: Present the Venue Style Brief, narrative habit takeaways, and stage plan to the user. Wait for explicit approval before drafting Stage 1 prose (unless user asks to proceed directly).

---

## Phase 1: Draft One Section / Stage

1. Re-read `MANUSCRIPT_BLUEPRINT.md` (Narrative Habits, Guardrails, Global Rules) and [references/writing-principles.md](./references/writing-principles.md).
2. Draft **only** Stage `k` (prose file, synced `FigX/FIGURE_LEGENDS.md` refinements if needed, and paired Methods/Supplement notes if in scope).
3. Treat the story outline as a **compass**, not a checklist to cram into single sentences.
4. Ground every number, result, and citation in verified `Fig*/README.md`, `Source_Data`, or verified literature. Never fabricate data or BibTeX entries; mark uncertain items `[VERIFY]`.

---

## Phase 2: Automated Hygiene & Portable Dual-Lens Review

Run both checks **before** presenting Stage `k` to the user (unless user explicitly requested a fast unreviewed draft):

### Step 2.1 — Deterministic Hygiene, BibTeX & Build Verification
Run the bundled stdlib script across active section files in reading order (plus `.bib` / TeX build log if compiling LaTeX):
```bash
python3 <skill_dir>/scripts/manuscript_hygiene.py <stage_files_in_order...> [--bib references.bib] [--verify-doi] [--tex-log build.log]
```
Blocking errors (`exit 1`): missing files, `[VERIFY]`/`TODO`/`FIXME`/`TBD`, stray Markdown backticks in `.tex` prose, missing cited BibTeX keys, invalid CrossRef DOIs (`404` when `--verify-doi` is online), and TeX undefined citations/errors. Advisory warnings (`exit 0`): high em-dash density, mid-paper citation jumps, uncited `.bib` keys, and Overfull hboxes.

### Step 2.2 — Zero-Context Dual-Lens Blind Review
Open [references/dual-lens-review-prompt.md](./references/dual-lens-review-prompt.md) and dispatch a **zero-context** reviewer (providing ONLY the Venue Style & Narrative Habit Brief, active Global Rules, a 2-sentence prior summary, and the Stage `k` draft — never drafting history):
- Prefer a cross-provider reviewer model where host tooling offers multi-provider delegation; otherwise launch a fresh isolated read-only subagent on the local CLI/IDE (falling back to an explicit single-agent adversarial review pass if subagents are unavailable, and disclosing which reviewer ran).
- **Two mandatory lenses**: **Lens A (Broad-Peer / High-School Readability)** and **Lens B (Target-Journal Rigor, Narrative Habit Fit & Defensibility)** — pass target `>= 8.0 / 10` and `0` CRITICAL/MAJOR blockers (max 2–3 revision rounds; escalate missing data or structural trade-offs to the user).

---

## Phase 3: User Checkpoint, Blueprint Sync & Feedback Triage

1. **Report Stage `k` concisely**: Key edits, actual word count vs budget, hygiene status, and Dual-Lens scores (plus reviewer identity and fixes applied).
2. **Triage user feedback cleanly**: Promote generalizable rules (style, terminology locks, anti-defensive guardrails, venue norms) to Global Writing Rules in `MANUSCRIPT_BLUEPRINT.md`; apply sentence-level tweaks locally without bloating global rules.
3. **Update `MANUSCRIPT_BLUEPRINT.md`** and pause before Stage `k+1` (unless the user already authorized multi-stage batching).

---

## Phase 4: Final Whole-Manuscript Pass (After Last Stage)

1. **Reverse-outline check**: Read paragraph topic sentences in order to verify seamless narrative momentum.
2. **Strict whole-paper integrity**: Run `python3 <skill_dir>/scripts/manuscript_hygiene.py --strict-order --bib references.bib [--verify-doi] <all_sections_in_order...> [--tex-log build.log]` to verify `100%` monotonic figure/panel/supplement coverage, zero `[VERIFY]`/`TODO` markers, clean LaTeX log, synchronized Main vs Supplement titles, pruned uncited BibTeX entries, and untouched read-only baselines.

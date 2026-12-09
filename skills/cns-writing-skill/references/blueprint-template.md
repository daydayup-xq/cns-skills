# Manuscript Blueprint Template

Copy this structure into `<project_dir>/MANUSCRIPT_BLUEPRINT.md` during Phase 0.
Keep it concise: it is a working compass and tracker, not a prose dump.

---

# <Working Title> — Manuscript Blueprint

> **Status**: Phase 0 / In Progress (Stage X of N) / Complete  
> **Project Dir**: `<path>` | **Figure Handoff Dir**: `<path or none>` | **Read-Only Baseline**: `<path or none>`

## 1. Target Venue & Empirical Style / Narrative Habit Brief

- **Target Journal / Class**: `<e.g., Cell main journal / Nature flagship / ICLR>`
- **Paper Type & Pillars**: `<Discovery / Methods / Resource / Hybrid (specify equal pillars)>`
- **Spelling & Mechanics**: `<Oxford British (-ize) / US English | Occasional or no em dashes | P-value format>`
- **Distilled Narrative Habits (from Recent 1–2 Year Benchmarks)**:
  - **Audience Horizon & Pitch Radius**: `<Broad universal discovery stakes vs specialized method/benchmark framing>`
  - **Results Opening Move**: `<Conceptual/significance-first opener vs experimental setup-first opener>`
  - **Method-to-Insight Split**: `<Where technical mechanics live; speed of transition to substantive scientific insight>`
  - **Evidence Pacing & Landings**: `<Prose number selectivity; synthesis takeaway vs recap ending>`
  - **Benchmark & Resource Weight**: `<Fraction of story devoted to calibration vs discovery or resource utility>`
- **Recent Benchmark Papers Examined (Last 1–2 Years)**:
  1. `<Author/Short Name (Journal, Year)>` — `<1-line structural takeaway>`
  2. `<Author/Short Name (Journal, Year)>` — `<1-line structural takeaway>`
  3. `<Author/Short Name (Journal, Year)>` — `<1-line structural takeaway>`

### Per-Section Venue Rules (Distilled)
| Section | Length / Cap | Structural & Tone Rules |
|---|---|---|
| Title | `<e.g., <= 75 chars>` | `<rules>` |
| Abstract / Summary | `<e.g., <= 150 words>` | `<opening move, balance, resource mention>` |
| Introduction | `<e.g., ~500–600 words>` | `<arc, prior-work framing, gap>` |
| Results | `<e.g., ~3,500–4,500 words>` | `<opening move, number density, endings>` |
| Figure Legends | `<e.g., ~150–200 words/fig>` | `<telegraphic: subject, n, error-bar, stats>` |
| Discussion & Limitations | `<e.g., ~500–700 words>` | `<conceptual synthesis, high-level limits>` |
| Methods / Supplement | `<self-contained vs. split>` | `<reproducibility, required tables/modules>` |

## 2. Story Spine (User-Owned)

- **Governing Narrative Arc** *(2–4 sentences; user's stated narrative compass wins over any raw README summary)*:
  `<User-approved story arc>`
- **Narrative Weighting / Pacing**:
  `<e.g., Setup/Calibration ~30% vs. Core Discovery & Applications ~70%>`

## 2.5 Figure & Data Resource Handoff Map *(Pre-populated from `Fig*/README.md` & `02_DATA_RESOURCES.md`)*

| Unit | Handoff Doc | Core Quantitative Anchor & Sample Sizes (`n`) | Scope / Guardrail Locked | Status |
|---|---|---|---|---|
| `Fig. 1` | `Fig1/README.md` | `<headline summary>` | `<boundary note>` | `Supported` |
| `Resource 1` | `02_DATA_RESOURCES.md` | `<counts / access / exclusions>` | `<provenance note>` | `Verified` |

## 3. Section Plan & Progress Tracker

| Stage | Section & File | Figures / Supp | Word Budget | Actual Words | Review (A / B) | Status |
|---|---|---|---:|---:|---|---|
| Stage 1 | `<Front matter / Intro>` (`sections/01_...`) | — | `<target>` | — | — | Pending |
| Stage 2 | `<...>` | `<Fig. 1–2, S1–S4>` | `<target>` | — | — | Pending |

## 4. Global Writing Rules & Guardrails

### 4.1 Terminology & Claim-Boundary Locks
- `<Standard term A -> avoid coined/colliding term B>`
- `<Scope boundary: e.g., correlation/attribution vs. causal proof>`

### 4.2 Rebuttal Reserve (Valid Checks Kept Out of Main Text)
- `<Control/audit item stored in separate reserve notes; do not volunteer defensively in prose>`

### 4.3 Distilled Cross-Section Writing Rules
*(Append ONLY generalizable rules abstracted from user feedback; merge duplicates; exclude one-off paragraph edits.)*
1. `<Rule distilled from user feedback>`

<div align="center">

# CNS Skills

**Four lean skills that keep frontier models honest across the full scientific pipeline — from long-horizon experiment loops, to journal-grade figures, to flagship manuscripts.**

[English](./README.md) · [简体中文](./README.zh-CN.md)

[![Status: Beta](https://img.shields.io/badge/Status-Beta-orange.svg)](#project-status)
[![License: PolyForm Noncommercial](https://img.shields.io/badge/License-PolyForm%20Noncommercial-8A2BE2.svg)](./LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Agents](https://img.shields.io/badge/Agents-Claude%20Code%20%7C%20Codex%20%7C%20Antigravity%20%7C%20Cursor-2A8C6E.svg)](#quick-start)

</div>

> **Beta software.** All four skills are pre-1.0 and under active hardening. Interfaces, CLI flags, and file layouts may still change between releases; pin a commit if you depend on them in production.

---

## The Problem

Frontier agents already write experiment scripts, plotting code, and academic prose well. What they still get wrong is *continuity and discipline over long horizons*: large repos hide canonical scripts behind stale `train_v2` copies and orphan CSVs; ideas devolve into stacked auxiliary losses wrapped in coined jargon; tiny fonts break on headless servers; numbers silently mutate between code, figures, and prose; and drafts drift into generic AI cadence.

**CNS Skills** is a small, opinionated patch set for those failure modes — named after *Cell*, *Nature*, and *Science*, but built for any scientific or engineering field. It does not teach models things they already know. It locks the handful of invariants that quietly break, and leaves scientific judgment where it belongs: with the model and the author.

---

## Why We Built This

Most research-oriented agent skills we tried were **heavy**. A one-paragraph edit triggered a multi-phase ceremony. Dozens of mandatory rules, state files, and checklists consumed context before any real work began. Handoffs were formalized into rituals, and the scaffolding often got in the way more than the research did. The stronger the model, the more the framework felt like something to *operate* rather than something to *use*.

This suite is a deliberate reaction to that weight. A skill should be almost invisible in normal use and only make itself felt at the moment it prevents a specific mistake. That is why every design choice here favors subtraction: patch the failure instead of teaching the model, keep continuity on disk instead of in ceremony, gate only fragile invariants, and delete rules that no longer earn their keep.

We would rather ship four small skills that disappear into your workflow than one grand framework you have to manage.

---

## Design Philosophy

### 1. Patch the failure, not the researcher
Real research is not a linear pipeline. If you already know which figure you want, or only need one paragraph tightened, the skills get straight to work — no interrogation, no ceremony. Structure appears only when it earns its keep: a scattered experiment archive, a major pivot, a manuscript built from scratch.

### 2. Disk is the truth, not the chat window
Experiments run on GPU servers across sessions and agents; figures and manuscripts are finished later on a laptop. Every skill works 100% standalone, and each writes a small, durable artifact to disk. `cns-research-skill` exports verified `Source_Data/` and provenance to `cns-results-figure-skill`; the figure skill emits a concise 4-section `FigX/README.md` for `cns-writing-skill`. Continuity survives context resets, model swaps, and different agents — with no mandatory handoff ritual.

### 3. Constraints where machines are weak, freedom where models are strong
Rigid templates make strong models worse and fail outside narrow subfields. These skills are precision patches, not tutorials: creative ideation, experiment design, and prose stay with the model, while fragile invariants sit under deterministic tools — ground-truth indexing, frozen eval hashes, complexity budgets, physical figure dimensions, font embedding, citation integrity, and number traceability.

### 4. Complexity must earn its keep
Every added loss, module, rule, or figure panel has to justify itself against a simpler alternative. The research skill enforces an `OVER-PATCHED` circuit breaker and requires hypotheses to be explainable to a high-school student before they are allowed to accumulate jargon. The evolve skill applies the same logic to the harness itself: **delete > merge > move > add**, and anything added must survive a real-usage shadow trial.

### 5. Fresh eyes before yours
Major research pivots, composite figures, and drafted sections pass through isolated, zero-context reviews — high-school clarity, Occam-style anti-stacking, three-second visual legibility, and journal-editor rigor. Problems surface before you have to find them yourself.

---

## Architecture

```
 cns-research-skill            cns-results-figure-skill            cns-writing-skill
 ──────────────────            ────────────────────────            ─────────────────
 experiments, lineage   ──▶    figures, Source_Data/       ──▶     manuscripts, citations
 .cns/ truth & runs            FigX/README.md handoff              living blueprint
          ▲
          │  audits, prunes, evolves installed skills
 ┌────────┴─────────┐
 │ cns-evolve-skill │
 └──────────────────┘
```

Each arrow is a plain file on disk, never a hidden conversation state. Use one skill or all four; the suite degrades gracefully to whatever you actually need.

---

## The Four Skills

| Skill | What it does | Status |
|---|---|---|
| **`cns-research-skill`** | Long-horizon AI/ML research harness: canonical allowlist indexing (`.cns/TRUTH_MAP.json` + `.rgignore`), `src/`/`base_src/`/`scratch/` layout, default `uv` env, North Star thesis & phase alignment, messy-repo adoption, crazy-scientist anti-stacking ideation with high-school clarity, async launch-time snapshots, leakage `compare`, bounded snapshot pool + `restore`, Top-3 frontier, plateau detection, and verified figure handoff. | `v1.1.0-beta` |
| **`cns-results-figure-skill`** | Turns verified data into journal-ready composite figures with optional story triage, automated vector QA, visual clarity checks, and structured writer handoff notes. | `v2.3.0-beta` |
| **`cns-writing-skill`** | Calibrates to recent target-journal narrative habits, maintains a single living manuscript blueprint, verifies citations and numbers cleanly, and runs dual-lens blind review. | `v2.3.0-beta` |
| **`cns-evolve-skill`** | Meta-skill for Regularized Harness RSI (Google *RRSI* + Anthropic simplification + *Darwin* tie-to-shorter ratchet): a 3-layer scope firewall against single-request overfitting, active pruning of useless accumulated modules (`Prune Set B_t`), 14-day passive shadow trials, offline dream consolidation, and scrubbed upstream GitHub issue drafting with a human approval gate. | `v1.1.0-beta` |

---

## Learn from Great Figures

A figure is the first impression of a paper — before anyone reads the abstract, they see the layout, the hierarchy, and the focal point. **[CNS Paper Figure Gallery](https://daydayup-xq.github.io/cns-paper-figure-gallery/)** is a companion, continuously updated library of *Cell*, *Nature*, and *Science* main figures (Fig. 1 / graphical abstracts) and experimental result figures (Fig. 2–6), indexed by visual archetype, palette, discipline, and journal tier, with full DOI provenance and AI-palette export.

Browse it before designing a composite: study how high-impact papers establish hierarchy, choose a hero panel, restrain color, and keep panel economy. Then let `cns-results-figure-skill` reproduce the *discipline* — never the specific paper's content.

---

## Quick Start

### The simplest install is a sentence

You do not need to read any flags. Tell the agent you already use:

> Install the CNS Skills from `https://github.com/daydayup-xq/cns-skills` on this machine, run its self-check, and tell me which skills are available.

The agent clones the repo, runs `python3 install.py`, verifies the four skills, and reports the detected environments. That is the whole setup.

If you prefer to drive it yourself:

```bash
git clone https://github.com/daydayup-xq/cns-skills.git
cd cns-skills
python3 install.py
```

`install.py` auto-detects **Claude Code**, **Codex**, **Antigravity**, **Cursor**, and `~/.agents/skills`. You can also target one environment, one skill, or a single project workspace:

```bash
python3 install.py --target codex              # or claude / antigravity / cursor / agents
python3 install.py --skill research            # or figure / writing / evolve / all
python3 install.py --workspace /path/to/repo   # installs to <repo>/.agents/skills/
```

**Dependencies**

- `cns-research-skill`, `cns-writing-skill`, and `cns-evolve-skill` run on **Python 3.9+ standard library only** (zero installs).
- `cns-results-figure-skill` uses `pip install matplotlib numpy pillow pymupdf` (`pymupdf` is optional and degrades gracefully).

### Keep one research harness

These four skills intentionally cover the whole pipeline, so they overlap with generic "research manager", "experiment tracker", and "paper workflow" skills. If two harnesses both claim `.cns/`, the truth map, phase state, or the run ledger, they will fight: duplicated prompts, conflicting layouts, and an agent that obeys whichever rule it read last.

Before installing, ask your agent to list its installed skills and remove the research-management skills you are not actively using. A simple rule: **one owner per responsibility** — one research harness, one figure workflow, one writing workflow. `python3 install.py --uninstall` cleanly removes CNS skills if you want to compare first.

### First run: small by design, brownfield included

**A fresh project**

> Use `$cns-research-skill` to initialize a clean `.cns/` workspace, pin our thesis and phase focus, and scaffold `src/`, `eval/`, `configs/`, and `outputs/`.

**An existing project**

> Use `$cns-research-skill` to adopt this repo. Scan first, show me duplicate versions and orphan results, and do not modify anything until I approve.

Adoption is read-only by default; `--apply` writes the truth map and `.rgignore`, and `--tidy` archives files only after explicit approval. You do not need to reorganize the repo before starting — migrate in place.

### When the project branches

If a new question has its own success criterion, the research agent asks whether to study it separately. Ordinary variations on the same question stay together. Approved tracks share the project and can rejoin through a combined experiment. See [research tracks](skills/cns-research-skill/README.md#research-tracks).

### Try saying to your agent

- **Adopt an existing messy repo**: `"Use $cns-research-skill to scan this repo, quarantine stale scripts/results, align our thesis and phase focus, and initialize .cns/."`
- **Ideate and run verifiable experiments**: `"Use $cns-research-skill to inspect our lineage, diagnose baseline bottlenecks, propose 3 plain-language hypotheses (including a wildcard), and run the first test."`
- **Evolve, prune, or report upstream**: `"Use $cns-evolve-skill to audit our installed skills for bloat, prune useless accumulated rules, or draft a scrubbed GitHub issue with a minimal fix."`
- **Plot directly**: `"Use $cns-results-figure-skill to build Nature Fig. 2 from analysis/results.csv."`
- **Organize scattered experiments**: `"Use $cns-results-figure-skill to triage all results in outputs/ into a coherent multi-figure story."`
- **Draft or polish a paper**: `"Use $cns-writing-skill on ./figures_final targeting Nature: ingest our figure notes, align on a blueprint first, and draft Results."`

---

## Project Status

All four skills are **Beta**. They are used daily in real research, but they are still being hardened against edge cases, and the CLI surface is not frozen. Expect occasional breaking changes in:

- `cns_lab.py` flags and `.cns/` state formats;
- `cns_evolve.py` shadow/dream state schemas;
- figure directory conventions and handoff note fields.

If you need stability, pin a specific commit or tag.

---

## License

Released under the [**PolyForm Noncommercial License 1.0.0**](./LICENSE).

- **Free** for personal use, academic research, teaching, and other noncommercial purposes.
- **Commercial use** — including paid products, SaaS, paid courses, and internal for-profit workflows — requires a separate commercial license from the copyright holder.
- Bundled `Nimbus Sans` fonts remain under AGPL-3.0 with the Font Embedding Exception; see [THIRD_PARTY.md](./THIRD_PARTY.md).

---

[License](./LICENSE) · [Third-Party Font Notice](./THIRD_PARTY.md) · [Contributing](./CONTRIBUTING.md) · [Changelog](./CHANGELOG.md)

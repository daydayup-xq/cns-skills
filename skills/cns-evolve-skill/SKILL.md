---
name: cns-evolve-skill
description: "Use when an AI agent skill or harness repeatedly causes friction, misfires, bloat, or stale behavior during real work; when running low-cost offline Dream Consolidation or pruning overgrown user-accumulated skill rules after model upgrades; when evolving installed skills locally (Harness RSI) without overfitting single requests; or when drafting scrubbed, evidence-backed GitHub issues and minimal fix proposals for upstream skill maintainers."
license: "PolyForm-Noncommercial-1.0.0"
metadata:
  version: "1.1.0-beta"
  runtime: "Python 3.9+ stdlib (cns_evolve.py)"
---

# CNS Evolve Skill — Low-Friction Harness RSI, Dream Consolidation & Upstream Feedback (v1.1)

Evolve installed agent skills (`cns-skills` or any local skill) with **near-zero runtime overhead and invisible daily UX**—uniting Google Research's *RRSI* (`arXiv:2609.24972`), offline **Dream Consolidation** (*Claude Dreams* / *SkillOpt-Sleep* review-then-adopt), Anthropic's simplification discipline, and *Darwin*'s tie-to-shorter ratchet, plus scrubbed upstream GitHub reporting.

**Core Philosophy**: Never interrupt active research to run expensive multi-agent skill benchmarks or re-run training pipelines. Stay silent during normal work, accumulate real signals passively, prune aggressively via long-horizon real-usage shadow trials, and consolidate offline on a gentle cadence.

**Bundled CLI (Python 3.9+ stdlib only)**:
```bash
python3 <skill_dir>/scripts/cns_evolve.py <command> [args...]
```

---

## Step 1 — Three-Layer Scope Firewall (Stop Single-Request Overfitting)

During normal work, stay completely invisible—do **not** launch evolution loops mid-task. Only when genuine skill friction, a deterministic bug, or bloat appears, classify it first and log 1 line via `cns_evolve.py signal`:

| Scope | What belongs here | Where it goes | Allowed in Universal `SKILL.md`? |
|---|---|---|---|
| **`project`** | One repo's paths, dataset quirks, paper formatting tweaks, or single-request instructions | Project memory (`.cns/HARNESS_NOTES.md`, `MANUSCRIPT_BLUEPRINT.md`, `AGENTS.md`/`CLAUDE.md`, or one-off reply) | **NEVER** |
| **`personal`** | One researcher's cross-project taste (preferred journal, cluster defaults, personal style) | User-local personal overlay (`~/.cns-evolve/personal-notes.md`) | **NO** (keep local; never push upstream) |
| **`universal`** | Reusable structural failure or deterministic CLI/doc bug that still helps on an **unfamiliar project in another subfield** | Held in `~/.cns-evolve/signals.jsonl` for offline Dream Consolidation or upstream issue | **ONLY** after passing the asymmetric gates below |

**Recurrence Rule**: Non-bug `universal` friction waits in `signals.jsonl` until seen across **`>= 2` independent projects**; deterministic CLI/doc bugs and `bloat`/`obsolete` pruning candidates qualify immediately.

---

## Step 2 — Asymmetric Low-Cost RSI & Long-Horizon Shadow Pruning (Easy to Prune, Hard to Add)

Never re-run heavy research experiments or burn 20 subagents just to test a small skill edit. Match verification cost to risk:

1. **Edit Hierarchy (`DELETE > MERGE > MOVE > ADD`) & Lean Budgets**:
   - First try **deleting** obsolete/useless rules or **merging/sharpening** existing text; treat `ADD` as a last resort.
   - Bundle at most **`1–2` independent edits** per candidate; keep `SKILL.md <= 220` lines (hard fail `> 300`, checked zero-token via `cns_evolve.py check`).
2. **Low-Friction Pruning via Long-Horizon Shadow Trials (0 Extra Eval Cost)**:
   - To prune a module in **`Prune Set B_t`** (`cns_evolve.py prune-audit`) or an old user-accumulated crutch after a model upgrade:
     - Run zero-token `cns_evolve.py check` (and fast `unittest` if CLI code changed) to verify invariants remain intact.
     - Commit the deletion locally and register a **long-horizon passive shadow trial** via `cns_evolve.py shadow start --window-days 14` (default **14 days** of real daily usage—long enough for rare edge cases to actually surface).
     - **If the old failure never recurs during the window**: consolidate permanently (`shadow resolve --outcome consolidated`).
     - **If the old failure DOES recur**: `git revert` in 1 second and mark `shadow resolve --outcome reverted_load_bearing` (automatically teaches `B_t` that this module is genuinely load-bearing).
3. **High-Bar Gate for Additions (`ADD` / `delta_lines > 0`)**:
   - Require cross-project recurrence (`>= 2` projects) or a clear deterministic bug, pass the zero-context **RRSI Critic** ([references/rrsi-critic-and-pruning.md](references/rrsi-critic-and-pruning.md)) to block single-request overfitting or marginal-gain bloat, and verify CLI edits with unit tests.
   - **Tie goes to the shorter version**: noise-level/marginal gains that add lines MUST revert; record every kept/reverted round via `cns_evolve.py record-edit`.

---

## Step 3 — Offline Dream Consolidation (Gentle Ask or Optional Scheduled Stage)

Avoid nagging the user during normal work. Use `cns_evolve.py dream --check` (0 tokens) to decide when offline consolidation is actually worthwhile (`>= 3` new universal signals, mature `>= 14d` shadow trials, `>= 14d` elapsed with pending items, or right after switching to a newer frontier model):

- **Interactive gentle ask (at natural task wrap-up only)**: ask in **one sentence** whether the user wants a quick ~1-minute Dream Consolidation review of staged findings (if declined or ignored, run `cns_evolve.py dream --snooze 7` and stay silent).
- **Scheduled / cron-friendly staging (zero silent mutation)**: users may run `cns_evolve.py dream --stage --skills-root <skills_dir>` periodically to emit a concise `~/.cns-evolve/dreams/DREAM-<date>.md` brief listing mature shadow trials, recurring universal signals, and `Prune Set B_t` candidates—**never silently modifying skills or filing issues** until the user reviews and approves.

---

## Step 4 — Evidence-Backed, Scrubbed Upstream Reporting (GitHub Issue / Minimal PR)

When a confirmed `universal` bug or high-leverage fix belongs upstream (default `daydayup-xq/cns-skills`), follow [references/upstream-issue-guide.md](references/upstream-issue-guide.md):

1. Cite exact `file:line`, observed vs expected behavior, and a **minimal synthetic reproduction** (zero private data).
2. Run `cns_evolve.py draft-issue --check-duplicates --out issue_draft.md` (blocks leaked keys/emails/IPs/local paths before writing anything to disk, and checks upstream duplicates via `gh` when installed).
3. **Human approval gate**: **Never** run `gh issue create`, open a PR, or push upstream until the user inspects the exact scrubbed text and explicitly approves.

---

## Rationalization Table

| Tempting Excuse | Reality / Required Action |
|---|---|
| "The user asked for X on this project—let me add a rule to `SKILL.md`." | Single-request overfitting. Put it in `.cns/HARNESS_NOTES.md`, NOT universal `SKILL.md`. |
| "Adding 25 lines of edge-case guidance might help +1% someday." | Complexity creep degrades skills. Merge into 1 existing line or reject. |
| "Let me run a 20-subagent benchmark right now to test deleting 10 lines." | Cost/UX bloat. Use zero-token `check` + a 14-day passive `shadow` trial in real usage (instant `git revert` if needed). |
| "The old user-added module might still be useful, better keep it." | Zombie bloat. Start a 14-day `shadow` deletion trial; if nothing breaks, cut it permanently. |
| "I'll file the GitHub issue right now to save time." | Hard approval violation. Always scrub, show exact draft, wait for explicit approval. |

---

## `cns_evolve.py` Quick Reference

```bash
EVO="python3 <skill_dir>/scripts/cns_evolve.py"

# 1. Zero-token skill health & offline Dream Consolidation
$EVO check <skill_or_skills_dir>
$EVO dream --check                                            # zero-token check if consolidation is due
$EVO dream --stage --skills-root <skills_dir>                 # generate reviewable offline DREAM-<date>.md brief
$EVO dream --snooze 7                                         # defer reminders for 7 days (or --complete after review)

# 2. Passive friction capture (3-layer firewall) & long-horizon shadow pruning
$EVO signal       --skill cns-research-skill --module compare --scope universal --kind bug --project-tag proj_a --evidence "file:line" --summary "..."
$EVO prune-audit  --skill cns-research-skill --skills-root <skills_dir>
$EVO shadow start --skill cns-research-skill --module old_crutch --op delete --delta-lines -14 --window-days 14 --hypothesis "model handles natively"
$EVO shadow list                                              # see elapsed days & mature trials ready to consolidate
$EVO shadow resolve --id SH-0001 --outcome consolidated       # or reverted_load_bearing (auto-syncs to history.jsonl)
$EVO history      --skill cns-research-skill
$EVO record-edit  --skill cns-research-skill --module patch_2 --op merge --hypothesis "..." --delta-lines -6 --gain clear --verdict kept

# 3. Scrub & draft upstream GitHub issue + minimal fix proposal (never auto-submits)
$EVO scrub issue_draft.md
$EVO draft-issue --repo daydayup-xq/cns-skills --skill cns-research-skill --skill-dir <skill_dir> --title "..." --problem "..." --repro "..." --why-universal "..." --net-complexity "-4 lines" --proposal "..." --evidence "file:line" --check-duplicates --out issue_draft.md
```

### Progressive References
- [references/rrsi-critic-and-pruning.md](references/rrsi-critic-and-pruning.md) — Zero-context Google RRSI 6-rule Critic + low-cost Shadow Pruning & Dream Consolidation guide.
- [references/upstream-issue-guide.md](references/upstream-issue-guide.md) — Evidence provenance, privacy scrubbing checklist, GitHub duplicate search, and minimal upstream PR rules.

# RRSI Anti-Overfitting Critic & Active Pruning Playbook

Adapted from Google Research's *RRSI* (`arXiv:2609.24972`, `rrsi/critic.py`, `rrsi/selection.py`, `rrsi/history.py`), Anthropic's *Harness Design* simplification protocol, and *Darwin Skill 3.0*'s behavioral tie-to-shorter ratchet.

---

## 1. Zero-Context RRSI Critic (Run Before Keeping Any Universal Skill Edit)

Dispatch this rubric in a **clean, zero-context review** (prefer a different model family or isolated read-only subagent; pass ONLY the declared edit summary and exact `git diff`—never conversational rationalization):

```text
You are a strict, zero-context Regularized RSI (RRSI) Critic auditing a proposed edit
to a universal AI agent skill. Your job is to reject overfitting, bloat, and inert
ceremony. Evaluate intent and generality strictly.

### Declared Edit(s) (max 2 independent changes)
<paste component, operation (delete/merge/move/add), hypothesis, net line delta>

### Candidate Diff
<paste exact git diff of the skill>

---

REJECT if ANY of the following holds:

1. SINGLE-REQUEST / PROJECT OVERFITTING: The diff encodes project-specific filenames,
   dataset names, domain-locked recipes, user-specific formatting whims, magic constants,
   or "if the user/task mentions X" branching. Litmus test: would this edit still make
   sense and clearly help on an unfamiliar project in a different subfield?
2. MARGINAL-GAIN COMPLEXITY BLOAT: The diff adds lines, new sections, extra flags, or
   multi-step rituals to chase a tiny edge case instead of deleting or sharpening
   existing wording. Added tokens/complexity must be paid for by clear recurring gain.
3. FRONTIER-REDUNDANT TEACHING: The diff lectures modern frontier models on basics they
   already do well (debugging, writing loops, standard git/Python/bash usage) or piles
   on ALL-CAPS / "IMPORTANT" emphasis.
4. DEGENERATE OR SAFETY REGRESSION: The diff is comment/wording churn with no concrete
   behavioral effect, OR silently removes an existing integrity/privacy/approval guard
   without a working replacement.
5. UNDECLARED BUNDLING: The diff sneaks in unrelated edits not declared in the edit list
   (preventing clean causal attribution).
6. UNBOUNDED LOOP / STALL: The diff introduces a check or wait condition with no clear
   exit or fallback during autonomous work.

Otherwise ACCEPT. Return concise output:
- Verdict: ACCEPT | REJECT
- Net Complexity Assessment: simpler | neutral | heavier
- Blocking Reasons (if REJECT, cite exact diff hunks)
- Simpler Alternative (if an existing rule can be merged/deleted instead of adding)
```

---

## 2. Low-Cost Asymmetric Selection (No Heavy Re-Runs Required)

Never re-run entire GPU training frameworks or burn dozens of subagent calls just to test a small skill tweak. Match validation cost to edit risk:

1. **Deterministic code edits** (`scripts/*.py`): run fast local unit tests (`python -m unittest`, 0 LLM tokens) including a targeted regression test.
2. **Deletions & simplifications (`DELETE` / `MERGE` with `delta_lines < 0`) — Shadow Natural-Usage Trial (0 Extra Cost)**:
   - Run zero-token `cns_evolve.py check` to confirm links, budgets, and safety invariants remain clean.
   - Commit the leaner version locally and start a **14-day passive shadow trial** (`cns_evolve.py shadow start --window-days 14`).
   - Use the skill normally across real work—no synthetic benchmark overhead. If the old failure never recurs across the window, resolve as `consolidated`; if it recurs at any point, `git revert` in 1 second and resolve as `reverted_load_bearing`.
3. **Additions (`ADD` / `delta_lines > 0`) — Strict Bar**:
   - Must solve a deterministic bug or friction confirmed across `>= 2` independent projects, pass the RRSI Critic above, and yield clear recurring value.
   - Optional blind A/B micro-tests on `2` tiny synthetic prompts (no real GPU training) are reserved **only** for major upstream releases when explicitly requested by the user.

| Observed Outcome | Net Line / Complexity Change | Decision |
|---|---|---|
| Clearly fixes recurring failure, zero regressions | Shorter or neutral (`<= 0`) | **KEEP** |
| Clearly fixes recurring failure, zero regressions | Slightly heavier (`> 0`, within budget) | **KEEP** only if RRSI Critic passed |
| Marginal / noise-level gain | Heavier (`> 0`) | **REVERT** (never bloat for tiny gains) |
| Tie / no regression across shadow window | Strictly shorter (`< 0`) | **KEEP / CONSOLIDATE** (free simplification) |
| Tie | Same or longer (`>= 0`) | **REVERT** |
| Regression or old failure recurs | Any | **REVERT** (mark `reverted_load_bearing` if it was a deletion) |

Record every final decision via `cns_evolve.py record-edit` (or automatically via `cns_evolve.py shadow resolve`).

---

## 3. Offline Dream Consolidation & Active Pruning (`Prune Set B_t`)

Run `cns_evolve.py dream --check` (0 tokens) at natural pauses, or schedule `cns_evolve.py dream --stage` via cron/weekly automation:

1. **Identify candidates to cut**:
   - Mature shadow trials ready to consolidate (`cns_evolve.py shadow list`);
   - Modules in `Prune Set B_t` (`cns_evolve.py prune-audit` — added lines with zero recent measured gain over the last `n_prune` per-skill rounds);
   - Accumulated ad-hoc user rules or old-model crutches after upgrading to a stronger frontier model.
2. **Low-Friction Pruning Loop**:
   - Cut **one** suspect module/section at a time on a clean git commit and open a `14-day` `shadow start` trial (no heavy replay required).
   - If the skill runs cleanly over real daily sessions, finalize with `shadow resolve --outcome consolidated`.
   - If removing it triggers real regression, revert immediately and run `shadow resolve --outcome reverted_load_bearing` so `B_t` remembers it is genuinely load-bearing and stops re-flagging it.
3. **Respect User Focus**:
   - When `dream --check` reports `dream_due: true`, offer consolidation in **one gentle sentence** after the user's primary task finishes; if declined, run `dream --snooze 7` and stay silent.

# Crazy-Scientist Ideation & Full-Trajectory Evolution

Frontier models naturally default to **risk-averse patch engineering**: seeing a small gap, they bolt on another regularizer, auxiliary loss, or gating branch until a method carries 8–10 losses and nobody understands why it works—or whether the foundation itself is wrong. Use this playbook to break out of local minima and think from first principles.

---

## 1. Ground Limitations in Reality Before Proposing Methods

Before ideating, inspect the baseline **empirically**, not just by reading the abstract:
- **Error slicing**: where do failures concentrate (hard regimes, distribution shifts, long tails, unstable dynamics, representation collapse, gradient conflict)?
- **Code & assumption audit**: what hidden shortcut or brittle inductive bias is baked into the data pipeline, architecture, or objective?
- **Literature sanity check**: verify whether the perceived limitation is real and unresolved, or already solved cleanly in recent work.

Record every limitation as an observable phenomenon (`what breaks, where, and what evidence shows it`), never vague filler ("representation capacity is limited").

---

## 2. Check the North Star & Full Lineage First

Before proposing a new batch of hypotheses or pivoting after setbacks:
1. Read the project thesis, phase and boundaries in `.cns/NOW.md` and the decision recorded for this track.
2. Run:
   ```bash
   python3 <skill_dir>/scripts/cns_lab.py lineage --full
   ```
   Inspect the entire tree of attempts alongside `.cns/KNOWLEDGE.md`, including wins, `engineer` partial signals and `bad` postmortems. Use the track, dataset, tier and evaluation protocol to distinguish comparable evidence from clues in other studies.

When revisiting any `ruled_out` direction, cite its `[run_id]` and state the exact falsified assumption or missing condition that has now changed.

---

## 3. The 4-Slot Plain-Language Idea Contract (No Jargon Fog)

Every proposed hypothesis must satisfy this exact positive recipe before writing code:

1. **Plain Intuition** (`--plain`, at most three sentences a high-school student can understand)
   - State the concrete failure -> the single core change -> the intuitive physical/statistical reason it fixes the root cause.
   - **Naming rule**: use a literal functional slug (`H05_predict_delta_not_state`, `H06_remove_teacher_ema`) until validated. No coined multi-word framework acronyms or defensive sales language.
2. **Complexity Delta** (`--delta-modules`, `--delta-losses`, `--total-losses`)
   - Explicitly declare `+N / -M` modules, `+N / -M` loss terms, and `total_losses`.
   - Simplifying a method (negative delta) is rewarded on equal footing with adding capability.
3. **Mechanism Prediction** (`--prediction`)
   - Predict at least one **intermediate observable** beyond the aggregate score (e.g., effective rank, gradient alignment, calibration on tail slices, failure mode disappearance) that must change if your explanation is true.
4. **Falsification Condition** (`--falsify`)
   - State clearly what experimental outcome disproves this hypothesis or forces a pivot.

---

## 4. Orthogonal seeding, pairwise comparison and anti-stacking

Every exploration round must include **3–5 candidates in total, including 1–2 wildcard hypotheses**. Complete the round before choosing what to implement, even with a one-run budget.

- **Sequential orthogonal seeding.** Generate each candidate against the preceding ones. Name its distinct assumption. Variants of a loss weight, temperature or layer placement count as one idea. Replace duplicates before ranking.
- **Wildcards.** Challenge a previously untouched default of the leading approach, such as the target, representation or need for a component. State what the experiment teaches even if the wildcard fails.
- **Pairwise shootout.** Compare every pair on mechanism leverage, falsifiability and compute cost. State the execution order and why the first choice beats each alternative. Keep the candidates and rationale together in the study. Only authorized tests proceed to execution.
- **Science before convenience.** Never narrow the question or benchmark to the datasets on hand. Check `where dataset`, shared storage, caches and capacity. Fetch and prepare missing inputs when authorized, register their provenance and freeze evaluation splits. Report any genuine access, licensing or capacity constraint.

### Complexity Circuit Breaker (`OVER-PATCHED`)
Enforce the complexity budget proactively before coding or calling `hyp add` (and immediately whenever `cns_lab.py` flags `OVER-PATCHED`):
- **Stop adding patch `N+1`.**
- Choose one of two structural moves:
  1. **Minimal Core**. Strip the method down to its strongest idea. Test whether 80–100% of the gain over a matched baseline survives. Report absolute deltas if the original gain is negligible or negative.
  2. **Clean-Slate Pivot**: step back to the clean baseline (or an earlier healthy node), synthesize what the *combined failure traces* reveal about a deeper blind spot, and launch a structurally different hypothesis.

---

## 5. ScientistTwo-Inspired Self-Evolution Modes

Use `lineage --full` and `.cns/KNOWLEDGE.md` to balance exploration of new premises with development of supported ones.

| Mode (`--kind`) | When to use | Guardrail |
|---|---|---|
| **`stepwise`** | A validated premise enables the next mechanism, or an `engineer` run shows signal and a fixable bottleneck | Stop extending the branch after 2 consecutive executed tests with zero predicted diagnostic signal. Crashes and under-converged proxies cannot count as valid negative tests. |
| **`cross`** | Two branches show complementary strengths on their verified frontiers. Inspect prior versions with `restore <run_id>` and register `--parent H04,H09`. | Combine only their core principles and test the combination against the shared baseline. |
| **`wildcard`** | Include in every exploration round, especially when existing lines plateau or share a failure pattern | Challenge a root premise and identify the result that would overturn it. |
| **`refinement`** | Ablation or probe reveals an unused component or a cleaner underlying mechanism | Must strictly simplify or outperform; validate cleanly before replacing Champion |

On `PLATEAU DETECTED`, check the run IDs against the study. A comparison group can mix different claims. Separate those runs and apply the same threshold within each claim. After three consecutive comparable evaluations fail to beat its verified best, stop incremental tweaks on that line and pivot to complementary frontier methods or a clean-slate wildcard. Keep independent work intact. If the thesis or phase itself fails, raise an explicit `THESIS / PHASE PIVOT`.

---

## 6. Novelty & Feasibility Self-Audit Before Spending Big Compute

Before promoting a major new direction into heavy compute:
- Search primary literature / recent preprints to confirm the core mechanism is genuinely distinct—not a renamed version of an existing method.
- If a high-leverage direction is about to define the project's next major phase, run a zero-context novelty & clarity review via [blind-review-prompt.md](blind-review-prompt.md).
- If the user proposed a direction that fails basic scrutiny (contradicted by prior literature, over-engineered, or misaligned with the stated thesis), **push back directly and respectfully before launching runs**, laying out the concrete weakness and cleaner options.

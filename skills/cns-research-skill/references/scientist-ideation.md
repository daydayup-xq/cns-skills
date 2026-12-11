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
1. Read `.cns/NOW.md` top block (**North Star Thesis**, **Current Phase Focus**, **Out-of-Scope Non-Goals**).
2. Run:
   ```bash
   python3 <skill_dir>/scripts/cns_lab.py lineage
   ```
   Inspect the **entire tree of past attempts** (wins, `engineer` partial signals, and `bad` postmortems) alongside `.cns/KNOWLEDGE.md`.

When revisiting any `ruled_out` direction, cite its `[run_id]` and state the exact falsified assumption or missing condition that has now changed.

---

## 3. The 4-Slot Plain-Language Idea Contract (No Jargon Fog)

Every proposed hypothesis must satisfy this exact positive recipe before writing code:

1. **Plain Intuition (`<= 3` sentences, high-school readable)**:
   - State the concrete failure -> the single core change -> the intuitive physical/statistical reason it fixes the root cause.
   - **Naming rule**: use a literal functional slug (`H05_predict_delta_not_state`, `H06_remove_teacher_ema`) until validated. No coined multi-word framework acronyms or defensive sales language.
2. **Complexity Delta**:
   - Explicitly declare `+N / -M` modules, `+N / -M` loss terms, and `total_losses`.
   - Simplifying a method (negative delta) is rewarded on equal footing with adding capability.
3. **Mechanism Prediction**:
   - Predict at least one **intermediate observable** beyond the aggregate score (e.g., effective rank, gradient alignment, calibration on tail slices, failure mode disappearance) that must change if your explanation is true.
4. **Falsification Condition**:
   - State clearly what experimental outcome disproves this hypothesis or forces a pivot.

---

## 4. Generating Breakthroughs: Orthogonal Seeding, Shootout & Anti-Stacking

When generating a candidate batch (`3–5` ideas) or seeding parallel GPU branches:
- **Sequential Orthogonal Seeding (Zero Cosmetic Clones)**: generate candidates sequentially—each candidate must name the *distinct* underlying assumption it challenges relative to earlier candidates in the batch. Do not generate three variants differing only in loss weights, temperature, or attention placement.
- **Wildcard Quota**: include at least **`1–2` Wildcard hypotheses** that question an untouched default premise of the current SOTA (e.g., training target, data representation, removing a universally assumed component). State *what scientific fact we learn even if the wildcard fails*.
- **Pre-Compute Pairwise Shootout**: avoid inflated standalone scores (everything rated 8/10). Run a quick head-to-head comparison across the batch on *(mechanism leverage x falsifiability / compute cost)* to decide exact GPU launch order, naming explicitly why #1 beats each runner-up.
- **Science Over Convenient Data**: if a genuinely stronger direction requires evaluating on or training with a dataset/regime not yet on the server, fetch and build it directly (pausing only if gated credentials, licenses, or disk quota block you)—always checking `cns_lab.py where dataset` and server data roots/caches first so nothing is duplicated.

### Complexity Circuit Breaker (`OVER-PATCHED`)
Enforce the complexity budget proactively before coding or calling `hyp add` (and immediately whenever `cns_lab.py` flags `OVER-PATCHED`):
- **Stop adding patch `N+1`.**
- Choose one of two structural moves:
  1. **Subtraction Surgery (Minimal Core)**: strip the method down to its single strongest idea and test whether 80–100% of the gain survives without the auxiliary clutter.
  2. **Clean-Slate Pivot**: step back to the clean baseline (or an earlier healthy node), synthesize what the *combined failure traces* reveal about a deeper blind spot, and launch a structurally different hypothesis.

---

## 5. ScientistTwo-Inspired Self-Evolution Modes

Drawing from the whole trajectory (`cns_lab.py lineage` + `.cns/KNOWLEDGE.md`), explicitly balance **Exploit** and **Explore** across four evolution operators:

| Mode (`--kind`) | When to use | Guardrail |
|---|---|---|
| **`stepwise`** | Validated premise A opens the door to building mechanism B, or an `engineer` run showed clear mechanism signal with a fixable bottleneck | Stop extending a branch after 2 consecutive executed runs with zero predicted diagnostic signal |
| **`cross`** | Two distinct branches show complementary strengths on the Top Frontier (use `cns_lab.py restore <run_id>` to inspect an earlier pooled version and register `--parent H04,H09`) | Combine the **core principles**, not two bloated loss stacks; keep complexity tight |
| **`wildcard`** | Existing lines plateau (`PLATEAU DETECTED`) or share a common failure pattern in `KNOWLEDGE.md` | Must challenge a root premise, not tweak a knob |
| **`refinement`** | Ablation or probe reveals an unused component or a cleaner underlying mechanism | Must strictly simplify or outperform; validate cleanly before replacing Champion |

---

## 6. Novelty & Feasibility Self-Audit Before Spending Big Compute

Before promoting a major new direction into heavy compute:
- Search primary literature / recent preprints to confirm the core mechanism is genuinely distinct—not a renamed version of an existing method.
- If a high-leverage direction is about to define the project's next major phase, run a zero-context novelty & clarity review via [blind-review-prompt.md](blind-review-prompt.md).
- If the user proposed a direction that fails basic scrutiny (contradicted by prior literature, over-engineered, or misaligned with the stated thesis), **push back directly and respectfully before launching runs**, laying out the concrete weakness and cleaner options.

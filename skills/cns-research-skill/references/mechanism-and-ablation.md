# Adaptive Experimental Rigor, Mechanistic Probes & Reverse Method Refinement

Real AI/ML research does not fit a one-size-fits-all stopwatch. Some diagnostic checks finish in minutes; other early explorations legitimately require hours to converge, or advance stepwise (**verify premise A -> verify mechanism B -> integrate**). This guide keeps experimental rigor proportional, attributable, and tightly coupled to method improvement—without wasting compute on unrealistic rituals.

---

## 1. Evidence Strength Tiers (Descriptive Tags, Never Rigid Cages)

Tag every recorded run (`--tier`) by the strength of evidence it provides, matching verification cost to current uncertainty:

| Tier | Role | Typical Scope | What Claims It Supports |
|---|---|---|---|
| **`L0`** | Diagnostic / Sanity / Sub-step | Minimal decisive test for a single premise, sub-step A, or mechanism probe (may take minutes or hours depending on task scale) | Directional signal, premise validation, decisive falsification — judged on its stated premise criterion even before mechanism B exists |
| **`L1`** | Standard Pilot | Clean single-run / representative benchmark run plus key diagnostic probes | Credible comparison against baseline, promotion candidate, cross-trajectory evolution input |
| **`L2`** | Confirmation & Attribution | Full target benchmarks, multi-metric breakdown (exposing any regressions), ablations, and multi-seed checks where variance matters | Champion certification and publication-grade figure handoff |

Choose the smallest test that preserves the mechanism. For example, a frozen representation can screen a readout cheaply, but a training objective may also change that representation. Before recommending the objective, train a matched baseline and candidate end to end on one representative model. Hold the evaluation population, initialization policy and budget fixed where possible. State which settings remain untested.


---

## 2. Clean Execution, Async Snapshots & Anti-Rot Discipline

- **Environment & Isolation**: default to `uv` (`uv run python`) for new projects or the registered `--env-cmd` on adopted projects. Keep third-party baselines/models inside `base_src/` sharing the same frozen `eval/` harness as `src/`; record any baseline reproduction gap honestly in `.cns/KNOWLEDGE.md`.
- **1-Step Smoke Before Multi-Hour Burn**: before launching a long run (or after resuming with major code changes), pass a minimal end-to-end smoke check (train step + eval + checkpoint save/load + metric output, zero NaN).
- **You own execution mechanics & maximize free GPUs**: choose direct `cns_lab.py run` (quiet-by-default to prevent `tqdm`/warning context rot; pass `--timeout` to kill deadlocks) or background `tmux`/multi-GPU jobs. Utilize any GPU with adequate free VRAM/compute (leave modest headroom; never kill unrelated processes).
- **Lock Code at Launch Time for Async Jobs**: for background/tmux/multi-GPU runs, call `cns_lab.py start --hyp ... --gpu ... --pid ... --log ...` **at launch** so the exact starting `git commit` + `code.patch` is frozen before you edit code for parallel work; finalize later with `cns_lab.py verdict --run-id ... --verdict ... --metric ...`.
- **Git Ratchet & Dead-Code Cleanup**: Isolate parallel edits and use distinct output paths. Before retiring a variant, check which tracks still depend on its code and artifacts.
- **Prevent Script Pile-Up**: keep one-off probes in `scratch/`, bind them into immutable snapshots with `--attach scratch/foo.py`, promote genuinely reusable probes to `eval/`/`src/`, and sweep stale scratch files with `cns_lab.py gc`.
- **Prevent silent drift**: lock canonical evals/splits with `cns_lab.py freeze`, keep raw logs on disk in `.cns/runs/<run_id>/`, and inspect selectively via `cns_lab.py query --run-id ... --tail-log 80`. If the exact same crash resists 2–3 fix attempts, flush state to `NOW.md`/`HARNESS_NOTES.md` and reset context cleanly.

---

## 3. Pre-Accept Leakage Audit, Tri-State Verdicts & Causal Distillation

**Before grading any winning run `good`** (especially an unexpectedly huge jump — *too-good-to-be-true tripwire*):
1. Choose a comparable reference with `query --track NAME`, run `cns_lab.py compare <candidate> --against <matched_run_id>` and inspect metric deltas, runtime ratio, eval-hash match, and `code.patch`.
2. Verify zero data leakage, target/test-stat bleed, or evaluation shortcuts (run a quick label-shuffle or leak sanity check if the jump looks suspicious), and confirm gains are not hidden compute/step inflation.

After each substantive run or batch, grade the run (`cns_lab.py verdict --run-id <R-...> --verdict ...`) and update its hypothesis (`cns_lab.py hyp update --id <Hxx> --verdict ...`):

- **`good`**: clear empirical win or confirmed premise supporting advancement to the next stage or Champion contention.
- **`engineer`**: the underlying mechanism or intermediate probe shows genuine promise, but a specific, diagnosable implementation, optimization, or coupling issue holds back the aggregate score. Fix the root cause and **re-run under the same `hyp_id` (new `run_id`)** so bug/OOM fixes do not bloat the hypothesis tree; only spawn a child hypothesis (`--parent Hxx`) for a structural mechanism change.
- **`bad`**: the core hypothesis is falsified, gains vanish under fair evaluation, or complexity outweighs value. Preserve the failure trace and retire only code owned by this experiment.

**Mandatory Causal Distillation Loop (After Every Experimental Batch)**:
1. Record concrete takeaways via `cns_lab.py lesson --kind confirmed|ruled_out|anomaly|harness --evidence R-... --summary "<isolated change> -> <metric + probe + runtime delta> -> <transferable rule>"`.
2. Update only the relevant study in `.cns/KNOWLEDGE.md` (the CLI never overwrites `KNOWLEDGE.md` body, and `status` flags graded runs missing from `KNOWLEDGE.md`) using that comparative causal format so the next session immediately sees:
   - What mechanisms are confirmed (and any trade-offs across datasets/metrics);
   - Which directions are ruled out and *why* (hypothesis failure vs missing condition);
   - Any unexpected slice gains, probe anomalies, or clues worth exploiting next;
   - The updated lineage frontier.

---

## 4. Mechanistic Verification & Ablation as Reverse Method Refinement

Ablation is **not** a passive appendix table—it is the mechanism that turns a working hack into a clean scientific discovery.

**Do NOT waste compute running full hyperparameter grid searches on heavy baselines.** Instead, focus attribution on three high-signal checks:

1. **Mechanistic Probes (Does it work for the reason we claim?)**:
   - Measure the intermediate quantity predicted in the hypothesis card (e.g., representation rank, gradient cosine alignment, error-slice breakdown, sparsity, attention/routing behavior).
   - If the headline score rises **while the predicted mechanism does NOT move**, do not rationalize it—update your explanation honestly and investigate what actually caused the gain.
2. **Component Attribution**:
   - Remove or replace each core component of your proposed method one at a time under aligned evaluation.
   - Expose regressions on secondary metrics or datasets instead of burying them in one average.
3. **Minimal Core Subtraction -> Reverse Method Refinement**:
   - Explicitly test stripping the method down to its single highest-leverage mechanism.
   - If removing secondary losses or auxiliary modules keeps virtually all of the gain (or improves generalization), **reverse-refine the method**:
     - Create a clean `refinement` hypothesis (`--kind refinement`) removing the dead weight.
     - **Keep the previous Champion intact** until the simplified revision empirically proves itself on all affected evaluations (any structural change invalidates prior numbers—never mix pre- and post-change metrics).
     - For a confirmed project-wide win, promote the cleaner revision to `champion` (`cns_lab.py hyp update --id ... --status champion`), which automatically marks the older version `superseded`.

---

## 5. Seamless Handoff to `cns-results-figure-skill`

When a phase or study reaches verified `L2` results ready for plotting:
1. Run `python3 <skill_dir>/scripts/cns_lab.py verify` and ensure `VERIFY PASS`.
2. Export a clean, provenance-verified bundle (note: valid ablation controls whose scores drop as expected should stay `good`/`pending` rather than `bad`—or be passed explicitly via `--runs`—so they are included in ablation figures):
   ```bash
   python3 <skill_dir>/scripts/cns_lab.py export-figure --tier L2 --verdict good --out figures_handoff
   ```
3. This emits `figures_handoff/Source_Data/INDEX.csv`, `Source_Data/experiment_summary.csv`, `PROVENANCE.md`, and `EXPERIMENT_STORY_HANDOFF.md`—ready to feed directly into `cns-results-figure-skill` without hunting through raw logs.

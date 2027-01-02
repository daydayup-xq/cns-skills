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

Verify core premises at L0/L1 before spending full-scale multi-seed L2 compute. Never reject an idea on an under-converged proxy. Allow the scale and training horizon needed for its predicted signal to emerge. Within each run, fit on train and select checkpoints or tune on validation; keep test out of training and tuning, evaluate fixed candidates on test during development, and report test results for L2 and papers.

Choose the smallest test that preserves the mechanism. A frozen representation can screen a readout cheaply, but a training objective may also change that representation. Before recommending a training change, train the candidate and the simplest matched baseline end to end on a representative model in the intended regime. Report disagreements with proxies. Hold the evaluation population, initialization policy and budget fixed where possible. State which settings remain untested.

---

## 2. Clean Execution, Async Snapshots & Anti-Rot Discipline

- **Environment & Isolation**: default to `uv` (`uv run python`) for new projects or the registered `--env-cmd` on adopted projects. Keep third-party baselines/models inside `base_src/` sharing the same frozen `eval/` harness as `src/`; record any baseline reproduction gap honestly in `.cns/KNOWLEDGE.md`.
- **1-Step Smoke Before Multi-Hour Burn**: before launching a long run (or after resuming with major code changes), pass a minimal end-to-end smoke check (train step + eval + checkpoint save/load + metric output, zero NaN).
- **You own execution mechanics & maximize free GPUs**: choose direct `cns_lab.py run` (quiet-by-default to prevent `tqdm`/warning context rot; pass `--timeout` to kill deadlocks) or background `tmux`/multi-GPU jobs. Utilize any GPU with adequate free VRAM/compute (leave modest headroom; never kill unrelated processes).
- For external jobs use `start` at launch. The Git snapshot records the commit and tracked diff. Use `--attach` for reviewed untracked scripts and non-sensitive configs only. Preserve important versions separately because the shared Git reference pool is bounded (default 20). Use `restore ID --out EMPTY_DIR` to inspect a retained version.
- **Git Ratchet & Dead-Code Cleanup**: Isolate parallel edits and use distinct output paths. Before retiring a variant, check which tracks still depend on its code and artifacts.
- Start one-off probes in `scratch/`. Move reusable logic into `src/` or unfrozen `eval/` modules. Preview `gc --dry-run`. It lists eligible files regardless of age or ownership. Run `gc` only when all candidates are safe to archive, including for other sessions.
- **Prevent silent drift**. Lock canonical evals and splits with `freeze`, keep raw run logs and inspect them via `query --run-id ID --tail-log 80`. If the same crash persists after 2–3 fixes, stop retrying that path. Record the blocker and next check on the track, leave the scientific verdict open and continue independent work.

---

## 3. Pre-Accept Leakage Audit, Tri-State Verdicts & Causal Distillation

**Before grading any winning run `good`** (especially an unexpectedly huge jump — *too-good-to-be-true tripwire*):
1. Choose a comparable reference with `query --track NAME`, run `cns_lab.py compare <candidate> --against <matched_run_id>` and check the actual protocol, data, budget and selected reference before interpreting metric deltas, runtime ratio and `code.patch`. A shared freeze digest alone cannot establish comparability.
2. Inspect the actual split, steps and trade-offs even within a comparison group. Verify zero data leakage, target/test-stat bleed, or evaluation shortcuts (run a quick label-shuffle or leak sanity check if the jump looks suspicious), and confirm gains are not hidden compute/step inflation.

Execution failures leave the scientific question open. Check artifacts, then grade each substantive run or batch (`cns_lab.py verdict --run-id <R-...> --verdict ...`) and update its hypothesis (`cns_lab.py hyp update --id <Hxx> --verdict ...`).

- **`good`**: clear empirical win or confirmed premise supporting advancement to the next stage or Champion contention.
- **`engineer`**: the underlying mechanism or intermediate probe shows genuine promise, but a specific, diagnosable implementation, optimization, or coupling issue holds back the aggregate score. Fix the root cause and **re-run under the same `hyp_id` (new `run_id`)** so bug/OOM fixes do not bloat the hypothesis tree; only spawn a child hypothesis (`--parent Hxx`) for a structural mechanism change.
- **`bad`**: the core hypothesis is falsified, gains vanish under fair evaluation, or complexity outweighs value. Preserve the failure trace and retire only code owned by this experiment.

Record each batch in a `lesson` with run IDs. Keep the comparison in the study. Update the current answer only for a change in conclusion, scope, decisive evidence or strongest exception.

> Isolated change → metric, probe and runtime deltas → transferable rule and its limits

Distinguish failed execution, missing conditions and evidence against the hypothesis. Include trade-offs, ruled-out explanations, anomalies and the updated frontier. Keep full tables and chronology in the study. Use `lesson --kind harness` for reusable operational fixes.

---

## 4. Mechanistic Verification & Ablation as Reverse Method Refinement

At L0/L1, a matched comparison can support a narrow claim about a whole method. Record exactly what a `good` verdict covers and which effects remain unresolved. Run controls now if they could change the next decision, invalidate the result or establish the mechanism being claimed.

**Do NOT waste compute running full hyperparameter grid searches on heavy baselines.** Instead, focus attribution on three high-signal checks:

1. **Mechanistic Probes (Does it work for the reason we claim?)**:
   - Measure the intermediate quantity predicted in the hypothesis card (e.g., representation rank, gradient cosine alignment, error-slice breakdown, sparsity, attention/routing behavior).
   - If the headline score rises **while the predicted mechanism does NOT move**, do not rationalize it—update your explanation honestly and investigate what actually caused the gain.
2. **Component Attribution**:
   - At any tier, isolate a component before crediting it with a gain. For multi-component methods, remove or replace each core component individually under matched evaluation before endorsing L2 evidence, promoting a Champion or making a final attribution.
   - Expose regressions on secondary metrics or datasets instead of burying them in one average.
3. **Minimal Core Subtraction -> Reverse Method Refinement**:
   - When testing simplification, strip the method down to its strongest mechanism and check whether 80–100% of the gain survives against the same baseline. The `OVER-PATCHED` subtraction or pivot rule still applies.
   - If removing secondary losses or auxiliary modules keeps virtually all of the gain (or improves generalization), **reverse-refine the method**:
     - Create a clean `refinement` hypothesis (`--kind refinement`) removing the dead weight.
     - **Keep the previous Champion intact** until the simplified revision empirically proves itself on all affected evaluations (any structural change invalidates prior numbers—never mix pre- and post-change metrics).
     - For a confirmed project-wide win, promote the cleaner revision to `champion` (`cns_lab.py hyp update --id ... --status champion`), which automatically marks the older version `superseded`.

---

## 5. Seamless Handoff to `cns-figure-skill`

When a phase or study reaches verified `L2` results ready for plotting:
1. Run `python3 <skill_dir>/scripts/cns_lab.py verify` and ensure `VERIFY PASS`.
2. Grade controls on the evidence, including negative results. Select finalized, comparable runs explicitly. A `--verdict good` filter would exclude other grades. Pending results cannot enter verified figures.
   ```bash
   python3 <skill_dir>/scripts/cns_lab.py export-figure --tier L2 --runs R-20260101-001,R-20260101-002 --out figures_handoff
   ```
3. This emits `figures_handoff/Source_Data/INDEX.csv`, `Source_Data/experiment_summary.csv`, `PROVENANCE.md`, and `EXPERIMENT_STORY_HANDOFF.md`—ready to feed directly into `cns-figure-skill` without hunting through raw logs.

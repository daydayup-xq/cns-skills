---
name: cns-research-skill
description: "Use when starting, resuming, or changing direction in AI/ML research, especially when a new question may warrant a separate research track within a larger project. Covers project adoption, hypothesis design, staged experiments, evaluation, ablation, and continuity across agents and sessions."
license: "PolyForm-Noncommercial-1.0.0"
metadata:
  version: "1.1.0-beta"
  runtime: "Python 3.9+ stdlib (cns_lab.py)"
---

# CNS Research Skill (v1.1)

Keep the research question, decisions and evidence recoverable across sessions. Use the smallest experiment that can genuinely change the decision.

The bundled CLI uses Python 3.9+ and the standard library. Run it from the project root.

```bash
python3 <skill_dir>/scripts/cns_lab.py <command> [args...]
```

---

## Adaptive Entry — Branch on Disk State First

1. **Check whether `.cns/TRUTH_MAP.json` exists**:
   - **Present (resuming or switched agent)**: run `cns_lab.py status` **and** read `.cns/NOW.md`, `.cns/KNOWLEDGE.md`, and `.cns/HARNESS_NOTES.md` (do not re-init). Reconcile relevant pending runs with actual jobs and logs. Respect other sessions' ownership and paused work.
   - **Absent in an existing repository**: open [references/adopt-existing-project.md](references/adopt-existing-project.md) and run read-only `cns_lab.py adopt` first.
   - **Absent in a new project**: align once on **North Star Thesis**, **Current Phase Focus**, **Environment** (default `uv` unless user specifies an existing conda/venv), and **WandB**, then run `cns_lab.py init --scaffold` (installs the clean 8-folder layout, `.gitignore`, and managed `AGENTS.md` + `CLAUDE.md`/`GEMINI.md` bridges).
2. **Task-specific deep playbooks (lazy-load only when needed)**:
   - Brownfield adoption & layout hygiene -> [references/adopt-existing-project.md](references/adopt-existing-project.md).
   - Ideation, orthogonal seeding, failure synthesis, or pivot -> [references/scientist-ideation.md](references/scientist-ideation.md) + `cns_lab.py lineage`.
   - Staged runs, probes, ablations, & reverse refinement -> [references/mechanism-and-ablation.md](references/mechanism-and-ablation.md).
   - Independent novelty, promotion, or attribution review -> [references/blind-review-prompt.md](references/blind-review-prompt.md).

---

## Research decisions

### 1. Recognize a new research question
Keep the shared thesis, phase, exit criterion, non-goals and environment in `.cns/TRUTH_MAP.json`. At intake and as the conversation evolves, compare the user's question with the current study and existing tracks.

- **Same decision** — continue in place. Changing the method, dataset or scale to test the same claim usually belongs in the same study. Reuse a matching track and honor earlier choices.
- **Independent question** — when the user starts exploring a distinct goal with its own success criterion and no matching track, proactively ask once in their language. Explain what changed and offer a choice. “We're testing prediction accuracy. Should we study measurement reliability as a separate track, or keep it as a check within this study?”
- **Respect the choice** — explicit instructions settle it. Without agreement, keep the structure unchanged and continue authorized work independent of the split. Note the answer in existing study notes or the preserved part of `.cns/NOW.md` for future sessions.

For an agreed track, note its question, next decisive test and how the result feeds back. Tag its first hypothesis with `hyp add --track NAME`. Runs follow `--hyp`. Use `query --track NAME` to find them. Keep the project phase and Champion intact unless explicitly redirected. When combining tracks, link parents with `--kind cross --parent H04,H09` and retest the combination against the shared baseline.

### 2. Keep one source of truth
Check `status` or `where <query>` first. Treat `.cns/TRUTH_MAP.json` as an allowlist. Run registered active, baseline or champion methods and cite verified runs in `.cns/ledger/runs.jsonl`. Triage unknown files before use. Quarantine in `.rgignore` affects search only. Hosts may use `guard --pre-edit <path>` to protect frozen files.

Respect existing layouts. For new projects use `--scaffold`. Keep shared implementations in `src/`, third-party methods in `base_src/`, frozen evaluation in `eval/` and variants in configs. Put one-off probes in `scratch/`, preserve them with `--attach` or promote reusable logic, and use `gc` for stale scratch files. Log recurring operational issues once via `lesson --kind harness`.

### 3. Exercise judgment
Challenge a weak premise once with evidence and a sharper test. Clarify material ambiguity and unconfigured WandB at setup. Once aligned, resolve routine choices independently. Use available resources within the user's limits, leaving headroom and other jobs intact. Diagnose failures, preserve useful traces, and continue independent work if one track is blocked.

### 4. Start from the scientific target
Distinguish the quantity of interest, what is actually measured, and the decision made from it. Explain the path from model output to that decision with a small example, including assumptions or information still needed. Check whether a proposed change affects what the model learns or only how it is scored.

If a data convention gets in the way, check whether you can recompute comparable inputs or labels. Look up registered and cached data before acquiring missing inputs. Respect access and storage limits, register new assets and freeze evaluation splits.

### 5. Choose an informative experiment
Use `hyp add` to describe the failure, one proposed change and why it might help in plain language. Record what it adds or removes (modules and losses), a measurable prediction beyond the headline score and what would refute the idea.

If one comparison settles the question, start there. Otherwise consider distinct explanations, including a challenge to a basic premise. When `OVER-PATCHED` flags complexity, isolate the simplest mechanism or reconsider an assumption before adding components.

### 6. Match the evidence to the claim
Retain conditions that could reverse the conclusion. A proxy can screen a mechanism. For claims about training, compare against the simplest matched alternative in the intended training regime. Report the scope tested and whether the proxy agreed.

- Before a long run or after major changes, smoke-test a batch through training, evaluation, checkpoint reload and metric output. Use `run` for wrapped jobs or `start` at launch for external jobs to capture the original commit and patch. Finalize with `verdict`.
- Isolate concurrent edits. Linked worktrees can share the ledger. The snapshot pool is bounded (default 20). Inspect prior code with `restore <run_id> --out <empty_dir>`. Preserve other tracks' work and evidence when retiring failed variants.
- `status` and `lineage` group scores and plateau alerts by track, dataset, evidence tier and evaluation hash. Missing IDs can group unrelated runs. Before grading a win `good`, use `compare <candidate> --against <matched_run_id>`, verify the actual split and training conditions, and check for leakage or extra compute.
- Update the relevant study in `.cns/KNOWLEDGE.md` with the change, evidence, trade-offs and limits. Keep fixes under the same hypothesis. Link structural changes with `--parent`. Test whether a simpler version retains the benefit before replacing a working method.

### 7. Verify before making claims
- **Iron Law**: Never claim reproduction, improvement, or completion without fresh disk evidence (`.cns/runs/<run_id>/metrics.json`) and passing `cns_lab.py verify`.
- Freeze canonical eval scripts/splits via `cns_lab.py freeze`.
- Run zero-context triple-lens review ([references/blind-review-prompt.md](references/blind-review-prompt.md)) at three inflection points—major novelty check, promotion to Champion/`L2`, and final ablation attribution—passing ONLY artifacts. Skip on explicit user override; during unattended/overnight runs, auto-fallback to Tier 2/3 instead of pausing.

---

## `cns_lab.py` Quick Reference

```bash
LAB="python3 <skill_dir>/scripts/cns_lab.py"

# 1. Initialize (default uv + clean scaffold) or adopt an existing repo
$LAB init --scaffold --thesis "<plain north star>" --phase "<stage 1>" --phase-exit "<exit test>" --non-goal "<boundary>" --roadmap "<stage 1>, <stage 2>" --primary-metric "acc:higher" --wandb-mode online --wandb-entity "<team>" --wandb-project "<proj>"
$LAB adopt                                                    # read-only archaeological scan + env auto-detection
$LAB adopt --apply --env-cmd "conda run -n proj python" --quarantine old.py results_v1/

# 2. Stay aligned & query allowlist truth
$LAB status                                                   # live scoreboard, running jobs, git status, scratch count
$LAB where champion                                           # dataset / method / eval / all / <keyword>
$LAB phase --activate "<next stage>" --phase-exit "<exit test>" --non-goal "<boundary>"

# 3. Register allowlist truth & freeze eval integrity
$LAB register dataset    --id <id> --path <path> --source "<url>" --prep-script "src/data/prep.py"
$LAB register method     --id <id> --cmd "uv run python src/train.py" --files "src/train.py,src/model.py" --status baseline
$LAB register eval       --id <id> --cmd "uv run python eval/run.py" --files "eval/" --freeze
$LAB register quarantine stale_v2.py old_results/ --reason "superseded"
$LAB register env        --cmd "uv run python"
$LAB freeze eval/run.py splits/val.json

# 4. Evolve, launch/run, compare, grade, clean, verify & export
$LAB hyp add    --title "<slug>" --parent baseline --kind wildcard --limitation "..." --plain "..." --delta-modules 0 --delta-losses 0 --total-losses 1 --prediction "..." --falsify "..."
# For an agreed subquestion add --track NAME to hyp add. Children inherit a shared track.
$LAB query --track NAME                                       # untagged and mixed-parent work defaults to main
$LAB run        --hyp H01 --method m1 --data d1 --tier L1 --gpu 0 --timeout 7200 --attach scratch/probe.py -- uv run python src/train.py
$LAB start      --hyp H02 --method m2 --data d1 --tier L1 --gpu 0,1 --pid 12345 --log outputs/h02.log --cmd "uv run python src/train.py"
$LAB compare    R-20261211-002 --against R-20261211-001       # inspect metrics (live log or finalized), runtime ratio & git commit/patch diff BEFORE grading good
$LAB verdict    R-20261211-002 --verdict good --metric acc=0.861 --wandb-url "https://..." --notes "verified clean"
$LAB record     --hyp H01 --method m1 --data d1 --tier L1 --verdict pending --cmd "..." --metric acc=0.842 --log logs/h01.log
$LAB lesson     --kind confirmed --hyp H01 --evidence R-20261211-002 --summary "<change> -> <delta> -> <rule>"
$LAB lineage                                                  # Top Frontier (<=3), Plateau alert, compact tree + KNOWLEDGE.md (--full to expand dead branches)
$LAB restore    R-20261211-002 --branch exp/cross-h02         # restore any active-pool (<=20) version's exact code for cross-pollination
$LAB query      --run-id R-20261211-002 --tail-log 80 --show-patch
$LAB gc                                                       # archive ephemeral scratch/ clutter cleanly
$LAB verify                                                   # frozen hashes + manifest/metrics/allowlist audit
$LAB export-figure --tier L2 --verdict good --out figures_handoff   # verified handoff for `cns-results-figure-skill`
```

### Progressive Reference Library (Open Only When Needed)
- [references/adopt-existing-project.md](references/adopt-existing-project.md) — Brownfield triage, `base_src/` & `scratch/` lifecycle layout, Overlay vs Tidy cleanup.
- [references/scientist-ideation.md](references/scientist-ideation.md) — Compare explanations, test assumptions and simplify.
- [references/mechanism-and-ablation.md](references/mechanism-and-ablation.md) — Evidence tiers, execution, leakage checks, ablation and figure handoff.
- [references/blind-review-prompt.md](references/blind-review-prompt.md) — Zero-context triple-lens review rubric with overnight auto-fallback.
- **Skill feedback, pruning & upstream issues**: when this skill itself causes recurring friction or needs pruning/upstream reporting, invoke `cns-evolve-skill` (keep single-project tweaks in `.cns/HARNESS_NOTES.md`, never in universal rules).

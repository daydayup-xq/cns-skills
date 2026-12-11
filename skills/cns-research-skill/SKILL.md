---
name: cns-research-skill
description: "Use when starting, resuming, or taking over an AI/ML research project; auditing messy multi-version codebases (train_v2 scripts, orphan result files); diagnosing baseline limitations; breaking out of loss stacking or experiment plateaus; generating, reviewing, or evolving research hypotheses; running staged or full-scale experiments, mechanistic probes, and ablations; or keeping long-horizon multi-session and cross-agent research aligned without losing track of datasets, methods, or evidence."
license: "PolyForm-Noncommercial-1.0.0"
metadata:
  version: "1.1.0-beta"
  runtime: "Python 3.9+ stdlib (cns_lab.py)"
---

# CNS Research Skill (v1.1)

A lean, model-respecting harness patch for long-horizon AI/ML research across sessions and agents (Codex, Antigravity, Claude Code, Cursor, T3Code). Works 100% standalone, and hands verified experiment tables cleanly to `cns-results-figure-skill`.

Assume frontier coding, debugging, and ML engineering competence; this skill patches recurring long-horizon research failure modes (context rot, wrong data/methods, script pile-up, loss stacking, jargon fog, leakage, sycophancy, and goal drift).

**Bundled CLI (Python 3.9+ stdlib only)**: invoke through `python3` using `<skill_dir>` (the directory containing this `SKILL.md`):
```bash
python3 <skill_dir>/scripts/cns_lab.py <command> [args...]
```

---

## Adaptive Entry — Branch on Disk State First

1. **Check whether `.cns/TRUTH_MAP.json` exists**:
   - **Present (resuming or switched agent)**: run `cns_lab.py status` **and** read `.cns/NOW.md`, `.cns/KNOWLEDGE.md`, and `.cns/HARNESS_NOTES.md` (do not re-init). Shared files on disk ARE cross-agent continuity. Check `status` for exited async jobs, dirty git debris, `pending` runs, or undistilled runs missing from `KNOWLEDGE.md`—settle and distill them before launching new work.
   - **Absent in an existing repository**: open [references/adopt-existing-project.md](references/adopt-existing-project.md) and run read-only `cns_lab.py adopt` first.
   - **Absent in a new project**: align once on **North Star Thesis**, **Current Phase Focus**, **Environment** (default `uv` unless user specifies an existing conda/venv), and **WandB**, then run `cns_lab.py init --scaffold` (installs the clean 8-folder layout, `.gitignore`, and managed `AGENTS.md` + `CLAUDE.md`/`GEMINI.md` bridges).
2. **Task-specific deep playbooks (lazy-load only when needed)**:
   - Brownfield adoption & layout hygiene -> [references/adopt-existing-project.md](references/adopt-existing-project.md).
   - Ideation, orthogonal seeding, failure synthesis, or pivot -> [references/scientist-ideation.md](references/scientist-ideation.md) + `cns_lab.py lineage`.
   - Staged runs, probes, ablations, & reverse refinement -> [references/mechanism-and-ablation.md](references/mechanism-and-ablation.md).
   - Independent novelty, promotion, or attribution review -> [references/blind-review-prompt.md](references/blind-review-prompt.md).

---

## The Seven Patches

### 1. Lock North Star Thesis, Phase Focus & Environment (Anti-Drift)
- Pin in `.cns/TRUTH_MAP.json` (rendered at the top of `.cns/NOW.md`): **North Star Thesis**, **Current Phase Focus** + **Phase Exit Criterion**, **Out-of-Scope Non-Goals**, and **`env_cmd`** (default `uv run python` on new projects; preserve and register existing conda/venv commands on adopted repos so no session picks the wrong Python).
- Check every new hypothesis or major run against the current phase and thesis. If evidence shows the thesis or phase itself is wrong, raise an explicit **`THESIS / PHASE PIVOT`** instead of silently drifting.

### 2. Ground Truth Allowlist & Anti-Entropy Workspace Hygiene
- **Allowlist Iron Law**: Treat `.cns/TRUTH_MAP.json` as an **allowlist**. Check `cns_lab.py status` / `where <query>` before touching data, scripts, or metrics. Execute only registered canonical/active methods and cite only verified runs in `.cns/ledger/runs.jsonl`. Any unregistered file (even `train_final_best.py` or `results_best.csv` seen via `ls`/`glob`) is untrusted until triaged. `.rgignore` hides quarantined paths from `rg` only (not `ls`/`glob`/`read`); optional PreToolUse hosts may wire `cns_lab.py guard --pre-edit <path>` to block edits to frozen files.
- **Canonical Layout & Lifecycle Separation (Stop Script Pile-Up)**:
  - New projects use `--scaffold`: `src/` (our clean core method, `src/data/` for canonical prep), `base_src/` (isolated third-party models, official repos & external baselines—kept clean of our edits), `eval/` (frozen shared evaluator & reusable diagnostic probes used by both `src/` and `base_src/`), `configs/` (config/flag variants—**never clone `train_v2.py` or `probe_h02.py`**), `data/`, `outputs/`, `scratch/` (ephemeral one-off scripts), `.cns/` (gitignored so experiment traces survive `git reset` & branch switches), `_archive/` (`.rgignore`-shielded).
  - Existing repos keep their original tree untouched, but place any **new** third-party baselines in `base_src/` and any **new** one-off probe/check scripts in `scratch/`.
  - **Lifecycle rule for `scratch/`**: after an ephemeral script runs, either archive it into the run via `--attach scratch/foo.py` and delete it, or promote reusable logic into `src/`/`eval/`; run `cns_lab.py gc` whenever `scratch/` accumulates clutter.
- Log real codebase/server traps once via `cns_lab.py lesson --kind harness ...` into `.cns/HARNESS_NOTES.md`.

### 3. Push Back Early, Execute Autonomously After Launch
- **Pre-Launch (scoping, init, or ANY time the user proposes a new method or heavy run—even mid-project)**:
  - **Never be sycophantic.** Critique weak premises, prior-work overlap, loss stacking, or premature multi-seed runs **once** in direct peer-to-peer plain scientific terms (never lecture or quote internal rule names), offering a sharper test. If the user explicitly overrides, log it in run notes and execute cleanly.
  - Clarify genuinely ambiguous scope and **ask about WandB config by default** if unconfigured, in one concise message.
- **In-Flight (once direction and phase focus are aligned)**:
  - **Do not stall progress with repeated micro-questions** (hyperparameters, tmux/nohup mechanics, checkpoint cadence, script layout)—drive continuously while the researcher is away.
  - **Pause only on real hard blockers**: missing credentials/licenses, disk/hardware exhaustion, destructive `--tidy`, or thesis falsification. Handle OOMs, `engineer` fixes, and plumbing autonomously. If the exact same crash resists 2–3 fix attempts, flush state to `NOW.md`/`HARNESS_NOTES.md` and reset context cleanly instead of spiraling.
  - **Maximize compute**: choose the best server execution mode and use any GPU with enough free VRAM/compute to parallelize work (leave modest headroom; never kill unrelated processes; do not hold back over unrelated jobs).

### 4. Science-First Over Convenient-Data-First
- **Iron Law**: Never shrink a scientific question or benchmark to fit datasets already sitting on the server.
- Fetch and prepare new datasets directly whenever the science needs them (pausing only on gated credentials/licenses/disk quota):
  1. Check `cns_lab.py where dataset` **and** server data roots/caches (`/data`, sibling dirs, HF/torch caches) so nothing is duplicated.
  2. Check `df -h`, store under the canonical/shared data root (gitignored if inside repo), place canonical prep in `src/data/`, register via `cns_lab.py register dataset`, and `freeze` any new canonical eval split.

### 5. Crazy Scientist + High-School Clarity (Anti-Stacking & Anti-Jargon)
Every hypothesis MUST follow this **4-slot positive contract** (`cns_lab.py hyp add`):
1. **Plain Intuition (`--plain`)**: `<= 3` plain sentences a high-school student immediately grasps: *concrete failure -> single core shift -> intuitive root-cause fix*. Use a literal functional slug (`H04_replace_ce_with_margin`); **no coined framework acronyms or defensive hedging before validation**.
2. **Complexity Delta (`--delta-modules`, `--delta-losses`, `--total-losses`)**: explicit count of added/removed components and custom losses (negative complexity is rewarded).
3. **Mechanism Prediction (`--prediction`)**: at least one intermediate diagnostic signal beyond aggregate score that must move if your mechanism—not luck—explains the result.
4. **Falsification Condition (`--falsify`)**: the observable outcome that disproves or forces a rethink of this hypothesis.

**Proactive Constraints**:
- **Complexity Circuit Breaker**: Enforce the complexity budget *before* coding or running (`>3` custom losses, excessive cumulative added modules, or consecutive executed tweaks without a clean win flags `OVER-PATCHED`). Stop adding tweak `N+1`; run **Minimal Core Subtraction** or a **Clean-Slate Pivot** questioning an untouched baseline premise.
- **Orthogonal Seeding & Shootout**: Generate `3–5` candidates sequentially with explicit orthogonality (including `1–2` Wildcards challenging default SOTA assumptions), then run a quick head-to-head pairwise shootout to pick GPU execution order.

### 6. Adaptive Rigor, Clean Execution & Trace-Driven Self-Evolution
- **Match verification cost to uncertainty (no stopwatch dogma)**: Support multi-hour exploratory runs and stepwise `A -> B` validation chains. Prove core premises on the smallest realistic horizon (`L0`/`L1`) before spending full-scale multi-seed `L2` compute, and allow realistic convergence before calling a mechanism `bad`.
- **Fail-Fast Execution, Async Snapshots & Git Ratchet**:
  - Before launching a multi-hour run (or after major edits/resume), run a minimal 1-batch end-to-end smoke check (train step + eval + checkpoint I/O + metric output, no NaN).
  - Use `cns_lab.py run` (quiet-by-default to protect context, with `--timeout` to kill hangs) for wrapped runs, or **`cns_lab.py start` AT LAUNCH TIME** for background/tmux/multi-GPU jobs so the exact launch `git commit` + `code.patch` is locked before you edit code for the next experiment; finalize later via `cns_lab.py verdict --run-id ... --metric ...`.
  - **Git Ratchet, Bounded Pool (<=20) & Anti-Code-Rot**: Work on an experiment branch (or linked `git worktree` with data symlinks—`cns_lab.py` automatically shares the main `.cns/` while snapshotting each worktree). Advance on `good`; on `bad`/`killed`, revert or clean dead switches from `src/`. Every run pins `refs/cns/runs/<run_id>` up to `max_active_snapshots` (**20** by default), auto-evicting worst-ranked runs while protecting Champion, Baseline, running jobs, and Top Frontier leaders (capped at **<= 3** key metrics). Pull any pooled version via `cns_lab.py restore <run_id>` for cross-pollination (`--parent H04,H09`), and pivot whenever **`PLATEAU DETECTED`** fires.
- **Pre-Accept Leakage & Cost Audit + Causal Distillation**:
  - Before grading a winning run `good` (especially a too-good-to-be-true jump), run `cns_lab.py compare <run_id>` to verify **(1)** zero data leakage/shortcutting in the code diff, **(2)** no hidden compute/step inflation, and **(3)** distill `.cns/KNOWLEDGE.md` in causal delta form: **`<isolated change> -> <metric + probe + runtime delta> -> <transferable rule>`**.
  - `.cns/NOW.md` top block is CLI-rendered; bottom strategy queue is agent-rewritten. `.cns/KNOWLEDGE.md` is agent-rewritten after every batch (`cns_lab.py lineage` pulls the full evolution tree before next ideation). Bug/OOM fixes re-run the **same** `hyp_id`; structural changes spawn a child (`--parent Hxx`).
- **Ablation Drives Reverse Refinement**: Do **not** run unrealistic baseline hyperparameter grid searches. Focus on component attribution, mechanistic probes, and **Minimal Core subtraction**; if simplifying retains or improves gains, promote a cleaner `--kind refinement` after fresh verification on all affected evaluations (record any baseline reproduction gap honestly in `KNOWLEDGE.md`).

### 7. Cold-Context Independent Review & Evidence Before Claims
- **Iron Law**: Never claim reproduction, improvement, or completion without fresh disk evidence (`.cns/runs/<run_id>/metrics.json`) and passing `cns_lab.py verify`.
- Freeze canonical eval scripts/splits via `cns_lab.py freeze`.
- Run zero-context triple-lens review ([references/blind-review-prompt.md](references/blind-review-prompt.md)) at three inflection points—major novelty check, promotion to Champion/`L2`, and final ablation attribution—passing ONLY artifacts. Skip on explicit user override; during unattended/overnight runs, auto-fallback to Tier 2/3 instead of pausing.

---

## Rationalization Table

| Tempting Excuse | Reality / Required Action |
|---|---|
| "Adding one more auxiliary loss might squeeze out +0.3%." | Patch-stacking trap. Enforce complexity budget; subtract or clean-slate pivot. |
| "User asked for 5 seeds on the full set right now, just run it." | Push back once objectively; propose a sharper premise test first (execute if overridden). |
| "Dataset X is already on disk, let's just test there." | Convenience bias. Check `where dataset` + server caches; fetch, organize, and register Y if science needs it. |
| "Let's name it Adaptive Unified Cross-Scale Framework (AUCSF)." | Jargon fog. Use a plain functional slug until validated; pass high-school intuition first. |
| "Just copy `train.py` to `train_h3.py` or drop a probe in root." | Entropy trap. Use `configs/` or flags for variants; put one-off scripts in `scratch/` and `--attach` + `gc`. |
| "I'll record the tmux run after it finishes 6 hours later." | Provenance drift. Call `cns_lab.py start` at launch to lock the exact code snapshot, then `verdict` on completion. |
| "Accuracy jumped +12% overnight—promote Champion now!" | Leakage tripwire. Run `cns_lab.py compare` and audit diff/splits/label-shuffle sanity before calling `good`. |
| "I saw `train_final_best.py` / `results_best.csv` via ls/glob/grep." | Context poisoning. Treat `TRUTH_MAP.json` and `runs.jsonl` as an allowlist; triage unregistered files first. |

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
$LAB hyp update --id H01 --status champion --verdict good --note "clean mechanism win"
$LAB run        --hyp H01 --method m1 --data d1 --tier L1 --gpu 0 --timeout 7200 --attach scratch/probe.py -- uv run python src/train.py
$LAB start      --hyp H02 --method m2 --data d1 --tier L1 --gpu 0,1 --pid 12345 --log outputs/h02.log --cmd "uv run python src/train.py"
$LAB compare    R-20261211-002 --against champion             # inspect metrics (live log or finalized), runtime ratio & git commit/patch diff BEFORE grading good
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
- [references/scientist-ideation.md](references/scientist-ideation.md) — Limitation diagnosis, sequential orthogonal seeding, pairwise shootout, anti-stacking & full-trajectory evolution.
- [references/mechanism-and-ablation.md](references/mechanism-and-ablation.md) — Adaptive rigor, smoke-first launch, Git ratchet, leakage/cost audit, mechanistic probes, Minimal Core refinement, & figure handoff.
- [references/blind-review-prompt.md](references/blind-review-prompt.md) — Zero-context triple-lens review rubric with overnight auto-fallback.
- **Skill feedback, pruning & upstream issues**: when this skill itself causes recurring friction or needs pruning/upstream reporting, invoke `cns-evolve-skill` (keep single-project tweaks in `.cns/HARNESS_NOTES.md`, never in universal rules).

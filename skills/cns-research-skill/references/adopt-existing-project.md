# Adopting an Existing Messy Research Project (Brownfield Protocol)

When installed into an already-running research repository (accumulated scripts like `train_v2_final.py`, scattered `results_*.csv`, stale README claims, duplicated datasets), your **#1 job** is preventing any agent from ever reading stale data or executing the wrong code path—**without breaking working scripts**.

---

## Step 1 — Read-Only Archaeological Scan

Never move or delete files blindly. Start with a read-only scan:

```bash
python3 <skill_dir>/scripts/cns_lab.py adopt
```

Inspect the scan output and verify directly against the repository to classify every asset into one of five tiers:

| Tier | Meaning | Action |
|---|---|---|
| **`CANONICAL`** | The true active entrypoint, model code, dataset path, or evaluation script | Register in `TRUTH_MAP.json` (`register dataset/method/eval`) |
| **`FROZEN`** | Canonical evaluation script, metric computation, or data split definition | Register and lock SHA-256 via `cns_lab.py freeze` |
| **`UNVERIFIED_ORPHAN`** | Pre-existing result tables, CSVs, logs, or README numbers lacking code/commit provenance | **Never treat as verified baseline and never inject via `cns_lab.py record`.** Summarize claimed numbers solely in `.cns/KNOWLEDGE.md` tagged `[UNVERIFIED-LEGACY]`, or quarantine if superseded |
| **`QUARANTINE`** | Superseded scripts (`train_old.py`, `model_v1.py`), stale result dumps, broken forks | Register via `cns_lab.py register quarantine <paths...> --reason "..."` -> auto-added to `.rgignore` (hides from `rg`; `TRUTH_MAP.json` allowlist blocks execution) |
| **`SHARED_DATA`** | Large datasets / checkpoints on local disk or shared server storage | Record exact path, source, and preprocessing script so no future session re-downloads or re-processes |

### Clarify Only Real Ambiguities Once
If two scripts or two dataset copies look plausibly active (e.g., `train.py` vs `train_v3.py`, or two preprocessed folders) and git history / timestamps / WandB logs cannot unambiguously decide which is live:
- Present a concise 1-screen triage table listing the exact candidates, what differs, and your recommended canonical pick;
- Ask the researcher to confirm the canonical truth, the **North Star Thesis**, the **Current Phase Focus**, and **WandB** settings in **one single message**.

---

## Step 2 — Choose Cleanup Depth (Overlay vs Tidy)

### Mode A: Non-Invasive Overlay (Default — Zero Breakage)
Use when existing paths, symlinks, or external launch commands must keep working untouched:

```bash
python3 <skill_dir>/scripts/cns_lab.py adopt --apply \
  --thesis "<overarching innovation in plain language>" \
  --phase "<current phase focus>" \
  --phase-exit "<observable exit criterion>" \
  --primary-metric "<metric:higher|lower>" \
  --env-cmd "<existing conda/venv python, or leave omitted to auto-detect>" \
  --wandb-mode online --wandb-entity "<team>" --wandb-project "<proj>" \
  --quarantine train_old.py results_v1/ draft_eval.py
```

What this guarantees immediately:
1. Installs managed blocks in `AGENTS.md` (plus one-line `@AGENTS.md` bridges in `CLAUDE.md` and `GEMINI.md` without overwriting existing project instructions).
2. Writes all quarantined paths into `.rgignore` (git tracking stays untouched, while `rg`/agent search physically skips stale clutter).
3. Creates `.cns/NOW.md`, `.cns/KNOWLEDGE.md`, `.cns/TRUTH_MAP.json`, and `.cns/HARNESS_NOTES.md`.

### Mode B: Tidy Archive (Only After Explicit User Confirmation)
Use when the researcher wants the directory itself cleaned up:
1. Ensure git status is clean or create a safety backup tag/branch first (`git tag pre-cns-tidy-<date>`).
2. Re-run with `--tidy`:
   ```bash
   python3 <skill_dir>/scripts/cns_lab.py adopt --apply --tidy --quarantine <confirmed_obsolete_paths...>
   ```
3. Quarantined files move cleanly into `_archive/legacy_<YYYYMMDD>/` with a reversible `ARCHIVE_MAP.json`, and `_archive/` is automatically shielded in `.rgignore`.

- **Canonical Layout for New Assets (Zero Disruption to Legacy Trees)**:
  - Keep existing code paths untouched under Overlay mode, but place any **newly added** third-party repos/baselines in `base_src/`, reusable prep/probes in canonical data/eval modules (config- or flag-driven—never clone `train_v2.py`), and one-off inspection scripts in `scratch/` (attached via `--attach` when relevant and periodically swept with `cns_lab.py gc`).
  - Record the existing Python/conda environment via `--env-cmd` (or default to `uv` for brand-new environments) so future sessions never launch the wrong interpreter.

---

## Step 3 — Anchor the Baseline & Distill Existing History

1. Register all canonical datasets, active/baseline methods, and frozen evaluation files via `cns_lab.py register ...`.
2. Only if prior runs have **verifiable logs/WandB artifacts tied to a known code state**, record them via `cns_lab.py record`. Never put unverified legacy numbers into `runs.jsonl`; document them in `.cns/KNOWLEDGE.md` explicitly tagged `[UNVERIFIED-LEGACY]`.
3. Distill what the project has **already learned** (confirmed signals, ruled-out paths, known anomalies) into `.cns/KNOWLEDGE.md`, and record any known server/environment traps in `.cns/HARNESS_NOTES.md`.
4. Run `cns_lab.py verify` and `cns_lab.py status`. From this point onward, any fresh session or switched agent enters a crystal-clear workspace and cannot trip over legacy versions.

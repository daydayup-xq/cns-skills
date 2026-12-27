# Adopting an Existing Messy Research Project (Brownfield Protocol)

When installed into an already-running research repository (accumulated scripts like `train_v2_final.py`, scattered `results_*.csv`, stale README claims, duplicated datasets), your **#1 job** is preventing any agent from ever reading stale data or executing the wrong code path—**without breaking working scripts**.

---

## Step 1 — Read-Only Archaeological Scan

Resume an initialized workspace with `status --brief`. For first adoption, only inspect with the bare command below. Adding `--apply`, `--quarantine` or `--tidy` can write to the workspace.

```bash
python3 <skill_dir>/scripts/cns_lab.py adopt
```

Inspect the scan output and verify directly against the repository to classify every asset into one of five tiers:

| Tier | Meaning | Action |
|---|---|---|
| **`CANONICAL`** | The true active entrypoint, model code, dataset path, or evaluation script | Register in `TRUTH_MAP.json` (`register dataset/method/eval`) |
| **`FROZEN`** | Canonical evaluation script, metric computation, or data split definition | Register and lock SHA-256 via `cns_lab.py freeze` |
| **`UNVERIFIED_ORPHAN`** | Results without verifiable provenance | Preserve the source and uncertainty in the study as `[UNVERIFIED-LEGACY]`. Keep these out of the verified ledger. |
| **`QUARANTINE`** | Confirmed stale paths | `register quarantine <paths...> --reason "..."` excludes matches from standard ripgrep searches. The CLI checks supplied references. Inspect indirect dependencies too. |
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
2. Writes search exclusions into `.rgignore` without changing Git tracking.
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
  - Preserve existing paths. Follow the [registry and layout guidance](../README.md#register-and-reuse-data) for new assets. Keep one-off probes in `scratch/` and attach reviewed scripts at launch.
  - Record the existing Python/conda environment via `--env-cmd` (or default to `uv` for brand-new environments) so future sessions never launch the wrong interpreter.

---

## Step 3 — Anchor the Baseline & Distill Existing History

1. Check existing registrations and shared data first. Register canonical inputs, active methods, and evaluation files including splits.
2. `record` captures the current checkout, environment and evaluation. Use it for a prior result only if these match the original evidence and the result is verifiable. Otherwise retain the source in the study.
3. Keep decisions in `track`, supported answers and exceptions in `knowledge`, and recurring operational issues in `lesson --kind harness`.
4. Use `verify` and `status --track NAME` to check the adopted state. Resolve gaps before relying on the records.

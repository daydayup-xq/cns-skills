---
name: cns-research-skill
description: "Use when starting, resuming or changing direction in AI/ML research, diagnosing limitations, exploring hypotheses, breaking out of loss stacking or plateaus, or tracking parallel experiments across sessions. Compare mechanisms with matched tests and ablations."
license: "PolyForm-Noncommercial-1.0.0"
metadata:
  version: "1.1.0-beta"
  runtime: "Python 3.9+ stdlib (cns_lab.py)"
---

# CNS Research

Challenge assumptions before spending compute. Recover the current claim and its strongest exception. Check what was actually compared, which information was available, and where the result holds. Handle the bookkeeping yourself.

Write new records in the user's own language and script unless they request another. Follow their words, ignoring the language of pasted material. Preserve quotes, identifiers, raw evidence and prior entries. If generated headings would differ, localize the values from `render --labels` in `.cns/labels.json` before the next authorized write.

Run `python3 <skill_dir>/scripts/cns_lab.py <command>` from the project root. The CLI uses the Python standard library. See `<command> --help` for options.

## Pick up the work

- **Existing `.cns/TRUTH_MAP.json`** — run `status`, read `.cns/NOW.md`, `KNOWLEDGE.md` and `HARNESS_NOTES.md`. Use `status --track NAME` for jobs and comparisons. Check processes, logs, local edits and artifacts. Reconcile exits, pending verdicts and missing findings you own before launching dependent work. Respect ownership and pauses. A saved plan or an exited process alone establishes neither authorization nor success.
- **Existing project without CNS** — start with read-only `adopt` and [existing project guidance](references/adopt-existing-project.md). Preserve working environments, study records and paths.
- **New project** — align once on thesis, phase, exit test, environment (default `uv`) and WandB. Run `init --scaffold` to set up the workspace and agent instructions.

Use `where TEXT` to find assets, decisions and sources by keyword or ID. Follow the evidence with `query --track NAME`, `query --run-id ID --tail-log 80` or `lineage` for ancestors and rejected ideas. Use `--json` for complete results.

## Follow the question

Pin the North Star Thesis, Current Phase Focus, exit criterion, non-goals and environment in `TRUTH_MAP.json`. Check every hypothesis and major run against them. If evidence undermines the direction, explicitly raise a `THESIS / PHASE PIVOT` and get alignment before changing it.

Compare the user's goal with existing studies as the conversation evolves. A different method, dataset or scale testing the same claim usually belongs in the same track.

When a new question has an independent success criterion and no matching study, proactively ask once in the user's language. Explain the distinction briefly. “We're testing prediction accuracy. Should we study measurement reliability separately, or keep it as a check here?” Honor explicit choices and remember them in the study. Without agreement, keep the structure unchanged and continue independent authorized work.

For an agreed track, give its first hypothesis `hyp add --track NAME`. Children inherit a common track, runs follow `--hyp`. To combine studies, link both parents with `--kind cross --parent H04,H09` and test the combination against the shared baseline. Mixed parents default to `main`. The project phase and Champion remain shared.

## Challenge the premise

Before any new method or heavy run, including one proposed mid-project, push back once on weak premises, overlap with prior work, loss stacking or premature multi-seed runs. Give evidence and a sharper test in plain language. Record explicit overrides and follow them. Clarify genuine ambiguity once, then handle routine engineering and resource decisions autonomously.

Never shrink the scientific question or benchmark to fit local data. Check `where dataset`, shared roots, caches and free space first. Acquire, prepare and register missing inputs within the user's permissions. If access, licensing or capacity blocks the required test, state the gap and continue independent work.

## Crazy Scientist and high-school clarity

At the start of every exploration round or pivot, read [scientist ideation](references/scientist-ideation.md). Run `lineage --full` and inspect past attempts, including failures. Ground the limitation in observed errors, code and primary literature. Before reopening an idea, cite the prior run or source and say what new evidence could change the conclusion.

1. **Generate 3–5 distinct candidates, including 1–2 wildcards that challenge basic assumptions.** This is mandatory even when only one experiment can run. Generate them sequentially. Name the different premise each challenges and what a failed wildcard would teach. Parameter variants do not count.
2. **Describe each candidate before coding.** Explain the concrete failure, single change and reason in at most three sentences a high-school student can understand. Give the module and loss deltas and total custom losses, a measurable intermediate prediction beyond the score, and a falsifying observation. Use literal names until validated.
3. **Compare candidates pairwise before selection.** Weigh how directly each tests the mechanism, how readily it could be falsified and what it costs. Record the shortlist, order and why the first choice beats each alternative in the study. Use `hyp add` for planned tests. Execute only the authorized work.

Check complexity before coding or running. On `OVER-PATCHED` (default over three custom losses, excessive modules or repeated unsuccessful tweaks), stop stacking. Test whether the minimal core retains 80–100% of the gain or return to a clean baseline and challenge a different premise. Stop a stepwise branch after two consecutive valid tests with zero predicted signal. On `PLATEAU DETECTED`, verify that the runs test the same claim. A confirmed plateau requires a pivot on that line of work.

## Test the mechanism

Distinguish the scientific quantity, the measurement and the decision. Explain how the output supports that decision with a small example. If conventions obstruct a fair comparison, check whether inputs or labels can be recomputed consistently.

Establish core premises at L0/L1 before full multi-seed L2 runs. Allow the scale and convergence the mechanism requires. Never reject an idea on an under-converged proxy. Before recommending a training change, compare the simplest matched alternative in the intended training regime. Report proxy disagreements, trade-offs and untested conditions.

## Run and verify

- Check `status` or `where` before using data, code or metrics. Treat `.cns/TRUTH_MAP.json` as an allowlist. Use registered active, baseline or champion methods in the registered environment. Triage unknown paths, register assets and `freeze` canonical evaluation code and splits. Keep third-party baselines in `base_src/`, variants in configs and one-off probes in `scratch/`.
- Follow [experiments and ablations](references/mechanism-and-ablation.md). Before long runs or after major edits, smoke-test one training step, evaluation, checkpoint reload and finite metric output. Maximize available compute within the user's limits. Isolate concurrent work and protect other jobs.
- Use `run` for wrapped commands or `start` at launch for external jobs. Check artifacts before `verdict`. An execution failure leaves the scientific question open. Retry repairs under the same hypothesis. Link structural changes with `--parent`.
- Before grading `good`, use `compare ID --against MATCHED_ID`. Audit the actual split, code diff, leakage, steps, runtime and trade-offs even within a comparison group. Probe the predicted mechanism and ablate components individually. Revalidate a simpler `refinement` on all affected evaluations before replacing the Champion.
- Cite verified ledger runs. Claims of reproduction, improvement or completion require fresh disk evidence including `.cns/runs/<id>/metrics.json` and passing `verify`. Reconcile relevant warnings and document reproduction gaps.
- Use [independent review](references/blind-review-prompt.md) for major novelty, promotion to Champion or L2, and final attribution. Pass only the artifacts. Honor explicit overrides and use the unattended fallback when needed.

## Leave a short handoff

`NOW.md` summarizes the ledger automatically. When a decision changes, replace the affected track's note with the finding or blocker, next decisive check and how it feeds back. Use `track NAME --note "..." --study path/to/study.md` as needed. Keep chronology in the existing study. Use `phase` only for an explicit change of project direction. See [indexing older studies](README.md#research-tracks).

After each batch, log a `lesson` and keep run IDs, isolated changes, metric, probe and runtime deltas in the study. Re-read shared notes. Revise the affected answer in `KNOWLEDGE.md` in place, linking decisive evidence and counterevidence. If it stands, say why. Separate shared conclusions from track findings. Preserve negative results and anomalies in [searchable history](README.md#keep-decisions-recoverable). Use `lesson --kind harness` for operational traps. Leave unrelated work intact.

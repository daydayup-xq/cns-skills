---
name: cns-research-skill
description: "Use when starting, resuming or changing direction in AI/ML research. Find prior evidence, follow parallel experiments across sessions, recognize independent research questions, and test hypotheses with matched evaluations and ablations."
license: "PolyForm-Noncommercial-1.0.0"
metadata:
  version: "1.1.0-beta"
  runtime: "Python 3.9+ stdlib (cns_lab.py)"
---

# CNS Research

Make the next scientific decision easy to recover. Use the smallest experiment that could change it. Handle the bookkeeping yourself.

Write new records in the user's own language and script unless they request another. Follow their words, ignoring the language of pasted material. Preserve quotes, identifiers, raw evidence and prior entries. If generated headings would differ, localize the values from `render --labels` in `.cns/labels.json` before the next authorized write.

Run `python3 <skill_dir>/scripts/cns_lab.py <command>` from the project root. The CLI uses the Python standard library. See `<command> --help` for options.

## Pick up the work

- **Existing `.cns/TRUTH_MAP.json`** — run `status`, read the handoff in `.cns/NOW.md` and the relevant parts of `KNOWLEDGE.md` and `HARNESS_NOTES.md`. Use `status --track NAME` for open work, jobs and comparisons. Check processes, logs and artifacts before acting. A saved plan or an exited process alone establishes neither authorization nor success. Respect ownership and pauses.
- **Existing project without CNS** — start with read-only `adopt` and [existing project guidance](references/adopt-existing-project.md). Preserve working environments, study records and paths.
- **New project** — align once on thesis, phase, exit test, environment (default `uv`) and WandB. Run `init --scaffold` to set up the workspace and agent instructions.

Use `where TEXT` to find assets, decisions and sources by keyword or ID. Follow the evidence with `query --track NAME`, `query --run-id ID --tail-log 80` or `lineage` for ancestors and rejected ideas. Use `--json` for complete results.

## Follow the question

Compare the user's goal with existing studies as the conversation evolves. A different method, dataset or scale testing the same claim usually belongs in the same track.

When a new question has an independent success criterion and no matching study, proactively ask once in the user's language. Explain the distinction briefly. “We're testing prediction accuracy. Should we study measurement reliability separately, or keep it as a check here?” Honor explicit choices and remember them in the study. Without agreement, keep the structure unchanged and continue independent authorized work.

For an agreed track, give its first hypothesis `hyp add --track NAME`. Children inherit a common track, runs follow `--hyp`. To combine studies, link both parents with `--kind cross --parent H04,H09` and test the combination against the shared baseline. Mixed parents default to `main`. The project phase and Champion remain shared.

## Design a decisive test

Distinguish the scientific quantity, the measurement and the decision. Explain how the output supports that decision with a small example. Challenge a weak premise with evidence and a sharper test. If conventions obstruct a fair comparison, check whether inputs or labels can be recomputed consistently.

Use `hyp add` to state the limitation, change, intuition, cost in modules or losses, measurable mechanism prediction and falsifier. Keep repairs under the same hypothesis. Link structural changes with `--parent`. If `OVER-PATCHED` appears, isolate the simplest mechanism or revisit an assumption. For alternatives or a pivot, consult [ideation](references/scientist-ideation.md).

Match the evidence to the claim. A proxy can screen ideas. Before recommending a training change, compare the simplest matched alternative in the intended training regime. Retain conditions that could reverse the conclusion. Report where the proxy disagreed and what remains untested.

## Run and verify

- Check the allowlist in `.cns/TRUTH_MAP.json`. Use registered active, baseline or champion methods in the registered environment. Reuse local inputs first. Respect access and storage limits when acquiring data. Register new assets and `freeze` canonical evaluation code and splits. Triage unknown paths before use.
- For [experiments and ablations](references/mechanism-and-ablation.md), smoke-test training, evaluation, checkpoint reload and metric output before a long run. Use available resources within the user's limits. Isolate concurrent edits and outputs, protect other jobs and continue independent work when blocked.
- Use `run` for wrapped commands or `start` at launch for external jobs. Check artifacts before `verdict`. An execution failure leaves the scientific question open. Before grading `good`, use `compare ID --against MATCHED_ID`. Check the actual split, leakage, training budget and trade-offs even within the same comparison group.
- Cite verified ledger runs. Claims of reproduction, improvement or completion require fresh disk evidence including `.cns/runs/<id>/metrics.json` and passing `verify`. Reconcile relevant warnings. Check whether a simpler version retains a gain before replacing a working method.
- Use [independent review](references/blind-review-prompt.md) for major novelty, promotion to Champion or L2, and final attribution. Pass only the artifacts. Honor explicit overrides and use the unattended fallback when needed.

## Leave a short handoff

`NOW.md` summarizes the ledger automatically. When a decision changes, replace the affected track's note with the finding or blocker, next decisive check and how it feeds back. Use `track NAME --note "..." --study path/to/study.md` as needed. Keep chronology in the existing study. Use `phase` only for an explicit change of project direction. See [indexing older studies](README.md#research-tracks).

Keep shared conclusions in `KNOWLEDGE.md` and group specific findings by question. Cite run IDs, conditions, adverse evidence and what would change the decision. Use `lesson` to make evidence searchable and `lesson --kind harness` for reusable operational traps. Keep transient process details in the launch record. Re-read shared notes before editing and leave unrelated work intact.

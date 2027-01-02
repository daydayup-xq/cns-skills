---
name: cns-research-skill
description: "Use when starting or resuming research in any field, weighing competing explanations, choosing what to investigate next, or coordinating parallel studies across sessions."
license: "MIT"
metadata:
  version: "1.1.0-beta"
  runtime: "Python 3.9+ stdlib (cns_lab.py)"
---

# CNS Research

Be ambitious in what you attempt and precise in what you claim. State your best recommendation plainly, its limits and what would change it. Respect user priorities. Judge their ideas and yours by the same evidence standards. When challenged, explain why the evidence or reasoning changes your assessment or leaves it intact. Handle routine decisions and records yourself.

## Recover the question

Start with the goal, exit criterion, boundaries and few options still in play. Read one level at a time. Stop when the question is answered. Open a source only for a specific decision, gap or conflict. Check original evidence and counterevidence before relying on a claim. Check for shared origins, failed attempts and changes in conditions. Compare the available information and the actual alternative in each test. Before reopening an idea, cite what changed.

Respect permissions, budgets, pauses and ownership. A plan or an exited process establishes neither authorization nor success. Reconcile goals and exit criteria with the latest explicit user direction before committing work or briefing a reviewer. A clear user instruction to change the thesis or phase counts as approval. Proposals, temporary priorities and activity alone do not. Record only user-stated non-goals—never invent project-wide test-split bans—and update phase, exit criteria and non-goals when user requests advance to full benchmarks, figures or paper writing. Clarify only material ambiguities. Reuse the study for the same question. Ask once before splitting off an independent question and honor the answer.

## Choose where to invest

- Before a new method or major commitment, challenge weak premises once, including your own. Cite evidence, offer a sharper test and honor explicit choices about how to proceed. Never shrink the question to the material on hand.
- At each exploration round or pivot, read the [ideation guide](references/scientist-ideation.md). Generate 3–5 distinct candidates including 1–2 wildcards that challenge a basic assumption the leading approach has left untested. Compare them pairwise. For each, predict an observable intermediate result and state what would falsify the explanation. Record the choice and why alternatives lost.
- Execute only authorized work. Analysis may end with advice and zero experiments. Executing or repairing a selected test continues that decision. Retain required and validity checks. Skip optional checks that cannot plausibly change the decision or claim. Continue independent work despite unrelated uncertainties. When only waiting remains, record the handoff and end the turn with an authorized follow-up if needed. If monitoring requires a live session, sleep until the next check.
- Consider what you would try from scratch. When failures recur, challenge their shared premise. When a bold idea offers greater insight into the central question for the budget, prioritize a fair test. Use available resources to reach the next consequential decision sooner. Parallelize independent work with distinct predictions where affordable, account for contention, and defer work that pending results could make unnecessary.
- Work through a small example linking the question, observation and conclusion. Test revisions against known counterexamples. State which rival explanations still fit. Distinguish execution failure, inconclusive evidence and refutation. Follow up credible surprises.

## Leave a useful record

Use the user's language and script unless asked otherwise. Preserve quotations, identifiers and raw evidence. Keep the few live options, current answers by question and supporting history easy to consult separately. These can be sections of one study note. Reuse existing records and write only when authorized. For read-only work, give the handoff in the reply.

Group findings by question and separate claims that can change independently. Distinguish plans, completed actions, observations, interpretations and open questions. Revise an answer in place only if it, its scope, decisive evidence or strongest exception changes. Link that evidence and exception together. At the next authorized write, move accumulated chronology and superseded claims to [searchable history](README.md#keep-decisions-recoverable). Keep failed attempts and prior limits recoverable. Leave the next decision, evidence that could change it, active commitments and blockers. Re-read shared records before editing and preserve unrelated work.

Use [independent review](references/blind-review-prompt.md) for major directions, novelty sign-off, Champion or L2 promotion and final attribution. Recheck direction before renewing a line of work when successive local gains leave the agreed goal untested or stalled. Honor explicit overrides.

## Computational projects

- Use `python3 <skill_dir>/scripts/cns_lab.py`. Resume with `status --brief --track NAME` or `.cns/NOW.md` without reinitializing. For first [adoption](references/adopt-existing-project.md) run bare `adopt` to inspect. Only new projects start with `init --scaffold`.
- Keep existing paths. For new work use `src/` for shared code, `src/data/` for preprocessing, `base_src/` for unmodified third-party baselines, `eval/` for shared evaluation, `configs/` or flags for variants instead of cloned scripts, `data/` or a registered shared root for inputs, and `outputs/` per run.
- Put one-off probes in `scratch/`. Use `--attach` at launch for reviewed scripts and non-sensitive configs, promote reusable logic to `src/` or unfrozen `eval/` modules and review `gc --dry-run` before archiving to `_archive/`.
- Before acquiring or preparing data, check `where datasets`, shared roots and caches. Reuse matching versions. Check space and access, [register new data](README.md#register-and-reuse-data) with `register dataset` in `.cns/TRUTH_MAP.json`, freeze evaluations and splits, and bind `--data ID --eval ID` for comparisons. Within each run, fit on train and select checkpoints or tune on validation; keep test out of training and tuning, evaluate fixed candidates on test during development, and report test results for L2 and papers.
- Use `knowledge` for the question index, `knowledge LINE` for one answer and `where TEXT` for evidence. Trace relevant lineage and counterexamples. Check jobs via `status --track NAME`. Respect the allowlist and registered environment. Follow [experiment rules](references/mechanism-and-ablation.md). Smoke-test before long runs or after major changes. Isolate parallel work and protect others' jobs.
- At launch use `run` or `start`. Repair execution under the same hypothesis. Link structural changes to their parents. On `OVER-PATCHED`, stop stacking. Test whether the minimal core retains 80–100% of the gain or pivot. On `PLATEAU DETECTED`, confirm the same claim and comparable tests. Pivot on a confirmed plateau.
- Establish premises at L0/L1 before multi-seed L2. Never reject an idea on an under-converged proxy. Check artifacts before `verdict`. Before grading `good`, use `compare` against a matched run and check leakage, budget and mechanism. At L0/L1, isolate any claimed component effect and keep controls needed for validity or the next decision. For multi-component methods, ablate each core component before L2 or Champion endorsement or final attribution.
- Cite verified runs. Reproduction, improvement and completion require fresh `.cns/runs/<id>/metrics.json` and passing `verify`. Reconcile warnings and report gaps. Record each batch with `lesson`. For changed answers use [knowledge edits](README.md#keep-decisions-recoverable). After reviewing new evidence replace retained options or the next step via `track NAME --expect REV` with repeated `--choice` or `--note`.

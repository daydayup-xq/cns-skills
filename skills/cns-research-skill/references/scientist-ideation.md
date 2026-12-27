# Choosing a research direction

## Learn from prior attempts

Find a specific observation, counterexample or unresolved case that the current account handles poorly. Show what fails, under which conditions and on what evidence. Compare failures with successes. Check assumptions, possible errors and primary sources. Use a small example to connect the question, evidence and decision. Tie each explanation to observable differences.

In CNS start with `lineage --track NAME`. Trace relevant parents with `lineage --hyp ID`, use `where TEXT` for older failures and partial signals, and inspect their evidence. Search `--full` output locally when coverage is uncertain. Separate comparable results by question, data, tier and evaluation protocol. Before reopening a rejected idea, cite the earlier evidence (run ID for recorded experiments) and explain which premise, evidence or condition changed.

## Explore widely, commit selectively

Every exploration round and pivot requires 3–5 distinct candidates including 1–2 wildcards. This governs the ideas considered, even when no experiment is authorized. Implementing an already selected test or fixing its execution continues that decision.

- Generate candidates sequentially. Name distinct premises and compare predictions across rounds. Replace duplicates. Setting changes alone leave the premise intact. Say what each wildcard teaches even in failure.
- Before acting on an idea, explain the limitation, one change and why it might work in at most three sentences a high-school student could understand. Use literal names. For each candidate state which assumptions or requirements change, a distinguishing observation beyond the headline result and what would falsify it.
- Compare candidates pairwise on potential impact, ability to distinguish explanations, falsifiability and cost. Give simplification equal credit with added capability. Record the shortlist, order and why the first choice beats the others. Protect a fair test of an idea with large potential when a cheap proxy cannot reveal its effect. Only pursue authorized work.
- Check primary literature for overlap before heavy investment or novelty claims. Explain material weaknesses, including excessive complexity or premature replication, and offer a stronger test. Record explicit overrides and follow them. Clarify genuine ambiguity once. Locate missing material and establish its provenance within permissions. Report access, licensing or capacity blocks and continue independent work.

Use [independent review](blind-review-prompt.md) before committing to a major new direction or signing off on novelty.

## Computational experiments

Inspect baseline errors by relevant subsets, check the implementation for shortcuts and consider reconstructing inputs or labels consistently. Check shared storage, caches and capacity. Prepare and register missing inputs within permissions.

Before coding, give each candidate's module and loss deltas, total custom losses and measurable intermediate mechanism prediction. Register planned tests with `hyp add`. Check complexity before registration, coding and execution. On `OVER-PATCHED`, stop stacking. Test whether the simplest core retains 80–100% of the gain over the matched baseline, or return to a clean baseline and challenge a different premise. Use absolute differences when the original gain is negligible or negative.

- `stepwise` develops a supported premise or repairs an identified bottleneck. Stop after 2 consecutive valid tests with zero predicted diagnostic signal. Crashes and under-converged proxies cannot count.
- `wildcard` challenges a root assumption. State how a result could overturn it.
- `cross` combines only the core principles of complementary verified ideas. Inspect earlier versions with `restore`, link both parents and test against the shared baseline.
- `refinement` must simplify or outperform. Recheck every affected evaluation before replacing the Champion.

On `PLATEAU DETECTED`, verify that the run IDs tested the same claim under comparable conditions. After three consecutive comparable evaluations fail to beat its verified best, stop tweaking that branch and pivot to a complementary approach or a wildcard. Protect independent work.

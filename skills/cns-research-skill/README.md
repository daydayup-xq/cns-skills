# `cns-research-skill`

> **Status: Beta** (`v1.1.0-beta`) — interfaces may still change between releases.

Keep one shared project and follow each research question from decision to evidence. Start with [the skill](SKILL.md). The CLI needs Python 3.9+ and no extra packages.

Every [Crazy Scientist exploration round](references/scientist-ideation.md) requires 3–5 distinct candidates including 1–2 wildcards that challenge a basic assumption. The agent compares them pairwise before committing compute, even if the budget covers only one experiment. Record the rationale in the study so another researcher can challenge the selection.

For texts, observations and proofs, link the exact source, field record, derivation or counterexample in the existing study. For new work without records, use one study note in the project's normal format when writing is authorized. A read-only analysis can hand off in the reply. Apply the following workspace rules to computational work, including the computational part of a mixed study.

## Workspace rules

Run `python3 <skill_dir>/scripts/cns_lab.py <command>` from the project root. Use `--help` for options and `--json` for complete results.

- For new computational workspaces, agree once on thesis, phase, exit test, environment (default `uv`) and WandB. Use `init --scaffold`. Preserve existing environments, paths and study records when adopting a project.
- Pin the thesis, phase, exit criterion, non-goals and environment in `TRUTH_MAP.json`. Check each hypothesis and major run against them. Raise a `THESIS / PHASE PIVOT` before a change. Use `phase` only with explicit agreement.
- Consult `status` or `where` before using data, code or metrics. Check live jobs with `status --track NAME`. Before dependent work, reconcile exits, pending verdicts and missing findings you own. Triage unknown paths, register assets, keep variants in configs and use only registered active, baseline or champion methods.
- Follow the user's own language and script unless asked otherwise, regardless of pasted material. Preserve prior entries. If headings would differ, localize values from `render --labels` in `.cns/labels.json` before the next authorized write.
- Distinguish shared findings from track findings. Use `lesson --kind harness` for reusable operational issues. When a decision changes, replace the track note with the finding or blocker, next decisive check and its implications. Keep chronology in the study.

## Research tracks

Single-study work uses `main` automatically. A different method, dataset or scale testing the same claim stays in place. When a question has an independent success criterion and no matching study, explain the distinction briefly and ask once in the user's language whether to open a new track. Record and honor the choice. Without agreement, keep the structure unchanged and continue independent authorized work.

Use `hyp add --track quality` on the first hypothesis of an agreed study. Children inherit a common track. Runs follow `--hyp`. A joint test with `--kind cross --parent H04,H09` records both parents. Mixed tracks default to `main`.

```bash
LAB="python3 <skill_dir>/scripts/cns_lab.py"
$LAB status                              # Fresh observations across all studies
$LAB status --track quality              # Open work, job logs, findings and matched groups
$LAB where "sensor drift"                # Registered assets, notes, studies and evidence
$LAB query --track quality --limit 0     # Every non-archived run in this study
$LAB query --run-id R-20260101-001 --tail-log 40
```

An optional note gives meaning to a study even before its first run. Update only what changed. To index older work, use explicit hypothesis IDs or standalone run IDs. Check ownership first. Separate studies may have interleaved runs.

```bash
$LAB track quality --study docs/calibration.md --note "Paused until an independent sensor is available."
$LAB track quality --include H02,H07
```

These pointers live in `TRUTH_MAP.json`. Launch manifests and ledger entries retain their original values. Queries show the effective track alongside the original manifest. Untagged records default to `main`.

`status` checks local processes on demand. `NOW.md` is the last saved snapshot. `run` registers the wrapper PID at launch and completes the same record on exit. Use `start` for external jobs. Check the owning host for remote or unconfirmed jobs and verify logs and metrics before finalizing exited jobs. The CLI never resumes a queue.

In `status --json`, `track_summary` separates observed activity from unresolved exits and ungraded results. The legacy `running_jobs` array includes every open launch with its observed state. Scores and plateaus in `comparison_groups` are grouped by track, dataset, tier and evaluation hash. The top-level frontier and plateau summarize a single unambiguous main comparison. Automatic comparisons stay within a group. Explicit comparisons may cross groups for inspection. The phase, Champion and snapshot budget remain shared.

## Keep decisions recoverable

Use one current answer per question. When evidence conflicts, identify which comparison changed and keep the exception next to the claim. For example, a cheaper process per unit at full load might cost more per day under intermittent use. Both observations belong in the study. The decision depends on the intended workload.

`status --track NAME` shows the latest confirmation, exclusion and anomaly separately. After a `track NAME --note` write, `lessons_since_note` counts subsequent research lessons on that track, even when all runs are cited. Existing notes without this checkpoint have no count. This is a reminder to read the evidence. The CLI cannot decide whether a conclusion still holds. Use the same principle for sources or arguments without a run ledger.

Keep the current answer, scope and decisive references in `.cns/KNOWLEDGE.md`. When an answer becomes a running log, consolidate it during the next authorized update. Replace repeated support with a link. Retain conflicting evidence beside the claim. Preserve displaced detail in the study or a sibling file such as `KNOWLEDGE.survey.md` and register each sibling in the index:

```markdown
<!-- cns:archive KNOWLEDGE.survey.md -->
```

Only declare curated history. Use one marker per plain local `KNOWLEDGE.<name>.md` file (letters, digits, dots, dashes or underscores). Keep the original until you verify the copy, references and `where` results. The CLI never moves files or follows nested markers. Historical run IDs count toward citation coverage in `status` and `verify`. `where` interleaves sources and labels historical hits `[archive]` (`archived: true` in JSON). History stays out of the current handoff. A citation establishes traceability, so check the original source before relying on it.

## Installation

Recommended (from the repository root):

```bash
python3 install.py --skill research
```

Or copy this directory directly into your agent's skill folder (`~/.claude/skills/`, `~/.codex/skills/`, `~/.gemini/config/skills/`, `~/.cursor/skills/`, or `~/.agents/skills/`).

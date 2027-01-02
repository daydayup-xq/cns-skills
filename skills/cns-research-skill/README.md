# `cns-research-skill`

> **Status: Beta** (`v1.1.0-beta`) — interfaces may still change between releases.

Keep one shared project and follow each research question from decision to evidence. Start with [the skill](SKILL.md). The CLI needs Python 3.9+ and no extra packages.

Every [Crazy Scientist exploration round](references/scientist-ideation.md) requires 3–5 distinct candidates including 1–2 wildcards that challenge a basic assumption. The agent compares them pairwise before committing compute, even if the budget covers only one experiment. Record the rationale in the study so another researcher can challenge the selection.

For texts, observations and proofs, link the exact source, field record, derivation or counterexample in the existing study. For new work without records, use one study note in the project's normal format when writing is authorized. A read-only analysis can hand off in the reply. Apply the following workspace rules to computational work, including the computational part of a mixed study.

## Workspace rules

Run `python3 <skill_dir>/scripts/cns_lab.py <command>` from the project root. Use `--help` for options. Filter large JSON or full histories locally before returning results to the model.

- Resume existing workspaces from `status --brief`, including linked worktrees that share the main registry. Do not reinitialize. For [first adoption](references/adopt-existing-project.md), inspect with bare `adopt` and preserve existing paths. For a new project agree once on thesis, phase, exit test, environment (default `uv`) and WandB, then use `init --scaffold`.
- Pin the thesis, phase, exit criterion, user-stated non-goals (never unrequested project-wide test bans) and environment in `TRUTH_MAP.json`. Check each hypothesis and major run against them. Flag a `THESIS / PHASE PIVOT` and update `phase`, `--phase-exit` and `--non-goal` together when user direction advances from early probes to full benchmarks, figures or papers. Keep only study-specific goals and criteria at the top of the linked study. Link shared decisions to their source. Retire conflicting copies, preserving dated history.
- Consult `status` or `where` before using data, code or metrics. Check live jobs with `status --track NAME`. Before dependent work, reconcile exits, pending verdicts and missing findings you own. Triage unknown paths, register assets, keep variants in configs and use only registered active, baseline or champion methods.
- Follow the user's own language and script unless asked otherwise, regardless of pasted material. Preserve prior entries. If headings would differ, localize values from `render --labels` in `.cns/labels.json` before the next authorized write.
- Distinguish shared findings from track findings. Use `lesson --kind harness` for reusable operational issues. When a decision changes, replace the track note with the finding or blocker, next decisive check and its implications. Keep chronology in the study.

## Register and reuse data

`.cns/TRUTH_MAP.json` indexes datasets, methods and evaluations in `datasets`, `methods` and `evals`. Each workspace has its own registry. The data stay at the registered path. Search by ID, path or source and check shared storage and caches before downloading. Confirm version, preprocessing, access and available space. Inspect paths flagged as missing or quarantined before use.

```bash
LAB="python3 <skill_dir>/scripts/cns_lab.py"
$LAB where datasets                     # Short list. Add --json for the full registry.
$LAB where "station-v1"                 # Look for an existing copy and related evidence.
$LAB register dataset --id station-v1 --path data/station/v1 --source "station-release@v1" --prep-script src/data/prepare.py
$LAB where station-v1                   # Check the actual ID and path after registration.
$LAB register method --id median --files src/median.py,configs/median.toml --status baseline
$LAB register eval --id by_site --files eval/score.py,configs/sites.csv --freeze
```

Use paths from the project root or an absolute shared data path. Record a stable versioned source without credentials. A duplicate-path or duplicate-source warning leaves the new ID unregistered. Use a fresh ID for changed data or preprocessing. An ID alone cannot detect changes to bytes in place. Pin the input version or freeze its manifest. After use, `--overwrite` may update notes but cannot redirect an ID to a different path, source or prep script.

Bind `--method median --data station-v1 --eval by_site` when recording this comparison. Once datasets are registered, new runs missing `--data` stay in the ledger for diagnosis and are excluded from automatic ranking and verified export.

Keep reusable preprocessing in `src/data/` and inputs under `data/` or the shared root. Check that Git can see the code. An older `data/` ignore pattern can hide it. Preserve the project's own exclusions when correcting that pattern. Keep configurations in `configs/`, third-party sources separate in `base_src/` and run artifacts under distinct `outputs/` paths. Run records live in `.cns/ledger/runs.jsonl` and `.cns/runs/<id>/`.

## Research tracks

Single-study work uses `main` automatically. A different method, dataset or scale testing the same claim stays in place. When a question has an independent success criterion and no matching study, explain the distinction briefly and ask once in the user's language whether to open a new track. Record and honor the choice. Without agreement, keep the structure unchanged and continue independent authorized work.

Use `hyp add --track quality` on the first hypothesis of an agreed study. Children inherit a common track. Runs follow `--hyp`. A joint test with `--kind cross --parent H04,H09` records both parents. Mixed tracks default to `main`.

```bash
LAB="python3 <skill_dir>/scripts/cns_lab.py"
$LAB status --brief --track quality      # Current decisions and manual handoff, no job checks
$LAB status --track quality              # Open work, job logs, findings and matched groups
$LAB where "sensor drift"                # Registered assets, notes, studies and evidence
$LAB lineage --track quality             # Bounded preview with recent exceptions
$LAB lineage --hyp H07                   # Relevant ancestry, including cross-study parents
$LAB query --run-id R-20260101-001 --tail-log 40
```

Start with the preview. Trace earlier failures and competing approaches via `where TEXT` and inspect the relevant study and primary evidence. For exhaustive work, filter `lineage --full --all-lessons` locally or use `--json`. A preview is never proof of absence. `query --track NAME --limit 0` retrieves the entire non-archived run list.

`NOW.md` is a saved view. Focused `status` checks the owning host when local, lists open jobs and samples long backlogs. Check logs and artifacts before finalizing. `run` tracks its wrapper through exit. `start` records an external job. Use `verdict ID --exit-code CODE` to import final metrics after exit, then compare before grading. Notes and logs alone keep jobs open. Live local jobs cannot be closed early. Confirm remote or unknown jobs on their owner.

Register supplied hypothesis, method and data IDs before use. For `run`, `start` or `record`, declare the actual frozen protocol with `--eval ID`. Register and freeze all dependencies, including shared splits, in its file list. Only that list and command determine its protocol fingerprint. A newly unbound run in a registered project remains searchable and skips automatic ranking. A shared project freeze does not identify the selected evaluation. Check the actual commands, splits, track, dataset and tier. Use `compare ID --against RUN_ID` to preserve a particular reference. The default discloses any fallback from project Champion to baseline.

## Keep decisions recoverable

Prefer the smallest sufficient view. `status --brief [--track NAME]` builds decisions directly from the current records, including the shared handoff. It skips process checks, studies and archives. The saved `NOW.md` shows up to three options per study. Use `status --brief` after an upgrade to bypass stale snapshots. Reserve manual text for shared constraints or missing external work. Use focused live status before acting.

Maintain the shortlist once through `track`. `NOW.md`, `status` and `where best` share it. Include the use, evidence pointer and decisive limit. Allow ties, controls or no winner. The latest run and the project Champion need not be the local preference. Repeat `--choice` to **replace the set** (300 characters per option, 900 total, 400 for the next action). Omit it to preserve the set. Use `--choice ""` to clear. For example:

```bash
$LAB track quality --expect REV --choice "Use paired calibration outdoors (study §3). Cold sites untested." --choice "Keep the lab fit as a control (§2)."
```

Keep the temporary next action separate. A new study can start with `track quality --study docs/calibration.md --note "Check temperature drift"`. Use `--include H02,H07` to index earlier hypotheses or standalone runs after checking ownership. Original manifests remain intact. Newly indexed history requires review.

Review `status --track NAME` and all pages of `status --track NAME --since-note` before acknowledging changes. Use the printed `--page` token to continue. Restart after a revision conflict. Use that revision for `track NAME --expect REV --note "…"` or shortlist changes. Both acknowledge reviewed findings. The final page supplies the revision for a decision update. A first entry without a revision leaves earlier evidence unread. Reconcile conflicts before writing. Use `--pause "reason"` to block new `run` and `start` entries on a track. Only an authorized `--resume` clears the pause. It does not stop existing jobs or control external queues.

Use `knowledge` to list numbered questions and the index revision, then `knowledge LINE` to read one answer or `knowledge TEXT` to search current findings. Follow the printed `--page` token for more. Reuse the question. Keep the answer, scope, strongest exception and source together. Read truncated text at its exact source. A missing match proves nothing.

```bash
$LAB knowledge --replace 9 --expect REV "**Outdoor calibration** Paired readings work above 5 °C. Frost biased the estimate (study §3, E2)."
```

Use `--add HEADING_LINE` instead for a distinct question under an existing heading. Explicit `--retire LINE --expect REV` preserves a superseded answer. New projects include an editable block. For earlier projects, enclose only the editable headings and single-line `- **question** answer` entries (600 characters) between `<!-- cns:findings:start -->` and `<!-- cns:findings:end -->` on separate lines. Keep prose and examples outside. Keep the current index within 16 KiB. Merge related findings before adding more. The CLI reserves space for the archive declaration. An already oversized legacy page accepts only decreases in active content, even when it needs its first archive marker. Treat shared rules, quotes and custom layouts as authored material. Never use direct appends to bypass the index limit. Keep full batch history in the ledger and study. At 16 KiB, HARNESS_NOTES.md stops duplicating new harness lessons. All lessons remain searchable through `where`.

The CLI archives replaced lines in `KNOWLEDGE.revisions.md`. Preserve existing markers. For manual migrations, verify displaced text and citations before shortening the index. Declare each local sibling once, e.g. `<!-- cns:archive KNOWLEDGE.survey.md -->`. Only plain local files are read. Nested markers are ignored. `where TEXT` marks historical matches `[archive]`. Trace them to the original before relying on them.

## Installation

Recommended (from the repository root):

```bash
python3 install.py --skill research
```

Or copy this directory directly into your agent's skill folder (`~/.claude/skills/`, `~/.codex/skills/`, `~/.gemini/config/skills/`, `~/.cursor/skills/`, or `~/.agents/skills/`).

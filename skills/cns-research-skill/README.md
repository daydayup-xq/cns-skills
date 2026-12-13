# `cns-research-skill`

> **Status: Beta** (`v1.1.0-beta`) — interfaces may still change between releases.

A lean, high-leverage AI agent skill for long-horizon AI/ML algorithm research—combining canonical ground-truth indexing (anti-wrong-data / anti-wrong-method), North Star thesis & phase alignment, crazy-scientist anti-stacking ideation with high-school readability, ScientistTwo-inspired full-trajectory evolution and reverse method refinement, stdlib-only provenance verification, and zero-context triple-lens review.

Full agent instructions live in [`SKILL.md`](./SKILL.md) and [`references/`](./references/).

## Research tracks

The agent checks the question against existing studies. If an independent goal emerges, it asks once before splitting. For example, validating the measuring instrument may warrant its own study while testing another model on the same measurements may fit the current one. The CLI stays noninteractive.

After agreement, use `hyp add --track quality` with the usual hypothesis fields. A child inherits its parents' shared track. Attach jobs with `--hyp` as usual and list them with `query --track quality`. A joint hypothesis such as `--kind cross --parent H04,H09` keeps both parents. Mixed tracks rejoin `main` unless you specify another track. Older records count as `main` without migration.

`status` and `lineage` report leaders and plateaus separately by track, dataset ID, evidence tier and evaluation hash. In JSON, use `comparison_groups`. The top-level `frontier` and `plateau` summarize the main track only when it has one scoring group. Automatic comparisons stay within a group. An explicit `--against RUN_ID` can cross groups for inspection. The project phase, Champion and snapshot budget remain shared.

## Installation

Recommended (from the repository root):

```bash
python3 install.py --skill research
```

Or copy this directory directly into your agent's skill folder (`~/.claude/skills/`, `~/.codex/skills/`, `~/.gemini/config/skills/`, `~/.cursor/skills/`, or `~/.agents/skills/`).

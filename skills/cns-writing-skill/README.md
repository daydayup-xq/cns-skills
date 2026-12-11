# `cns-writing-skill`

> **Status: Beta** (`v2.3.0-beta`) — handoff fields may still change.

A discipline-agnostic AI agent skill for planning, drafting, revising, and reviewing academic manuscripts—combining empirical journal-habit calibration, zero-fabrication grounding from figure handoff notes, stdlib-only citation/hygiene checks, and zero-context blind review.

Full agent instructions live in [`SKILL.md`](./SKILL.md) and [`references/`](./references/).

## Installation

Recommended (from the repository root):

```bash
python3 install.py --skill writing
```

Or copy this directory directly into your agent's skill folder (`~/.claude/skills/`, `~/.codex/skills/`, `~/.gemini/config/skills/`, or `~/.cursor/skills/`).

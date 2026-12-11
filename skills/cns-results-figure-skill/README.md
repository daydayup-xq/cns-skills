# `cns-results-figure-skill`

> **Status: Beta** (`v2.3.0-beta`) — figure conventions may still change.

A discipline-agnostic AI agent skill for turning verified data into publication-ready *Cell*, *Nature*, and *Science* figures—balancing flexible workflows with reliable physical layout, typography, palette consistency, and structured notes for downstream writing.

Full agent instructions live in [`SKILL.md`](./SKILL.md) and [`references/`](./references/).

## Figure Inspiration

Before designing a composite, browse **[CNS Paper Figure Gallery](https://daydayup-xq.github.io/cns-paper-figure-gallery/)** — a continuously updated library of *Cell*, *Nature*, and *Science* main figures and experimental result figures, indexed by visual archetype, palette, and discipline with DOI provenance. Study the hierarchy, hero-panel choice, and panel economy of high-impact figures; reproduce the method, never another paper's content.

## Installation

Recommended (from the repository root):

```bash
python3 install.py --skill figure
```

Or copy this directory directly into your agent's skill folder (`~/.claude/skills/`, `~/.codex/skills/`, `~/.gemini/config/skills/`, or `~/.cursor/skills/`).

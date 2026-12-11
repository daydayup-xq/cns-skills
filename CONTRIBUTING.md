# Contributing to `cns-skills`

Thank you for helping make **CNS Skills** cleaner, sharper, and universally useful across scientific and engineering disciplines.

## Core Design Principles (Read Before Opening a PR)

1. **Cross-Disciplinary Universality Over Single-Paper Recipes**:
   - Rules, docstrings, and helpers in `cns_lab.py`, `cns_evolve.py`, `cns_figure_kit.py`, and `manuscript_hygiene.py` must apply broadly across physics, chemistry, materials science, biology, medicine, earth science, and machine learning.
   - **Do not** add domain-locked plotting recipes, lab/model brand templates, or stylistic micro-quirks tuned to one paper.
2. **Zero Private Data or Workspace Leakage**:
   - All examples, tests, and fixtures must use synthetic or standard textbook dummy values. Never commit real unpublished datasets, gene/patient tables, credentials, or local machine paths.
3. **Minimal Dependencies**:
   - `cns-research-skill` (`scripts/cns_lab.py`), `cns-evolve-skill` (`scripts/cns_evolve.py`), `cns-writing-skill` (`scripts/manuscript_hygiene.py`), `install.py`, and `build.py` must run on **Python 3.9+ standard library only**.
   - `cns_figure_kit.py` may require `matplotlib`, `numpy`, and `pillow`, while treating `pymupdf` (`fitz`) strictly as an optional enhancement with clean fallback.
4. **Skill Frontmatter Compatibility**:
   - Keep YAML frontmatter keys inside `SKILL.md` restricted to standard fields (`name`, `description`, `license`, `metadata`), with `description <= 1024` characters and **zero `<` or `>` characters**.

## Running Checks Locally

```bash
python3 -m unittest discover -s tests -v
python3 examples/synthetic_showcase/generate_showcase.py --check
python3 build.py
```

When reporting or submitting a PR, verify that CI passes both **with** and **without** `pymupdf` installed.

# Universal Academic Writing Principles

Load before drafting or revising prose. Defer to the project's Venue Style Brief
if a journal-specific rule overrides a default below.

## 1. Architecture & Section Jobs

- **Match paper type and venue tier**:
  - *Discovery / flagship article*: Scientific question and insight lead; method is the enabling lens.
  - *Methods paper*: Reliability, fairness of comparison, efficiency, and reproducibility lead.
  - *Hybrid (method + discovery)*: Give both pillars explicit, balanced weight in Abstract, Intro, and Discussion.
- **Hourglass progression (`Broad -> Narrow -> Broad`)**:
  - *Title*: Specific, searchable, restrained, defensible ("curiosity with credibility").
  - *Abstract*: Mini-paper (`context -> gap -> approach -> key findings -> significance/resources`). Lead with broad, readable stakes; do not crowd with minor case lists.
  - *Introduction*: `Why it matters -> what is known & concrete limitations -> open-ended gap -> how this study addresses it`. Never frame the gap solely around your exact downstream task list; motivate open-ended field needs. Never make a computational or theoretical study read like a new physical measurement protocol.
  - *Results*: Report `what was observed` (mostly past tense). Open each subsection with motivation (`problem/question -> design/test -> controlled evidence`). Keep prose number density low (1–2 decisive headline values per point; leave dense scores to figures/tables). State *why* each control or filter matters in half a plain-language clause.
  - *Figure Legends*: Concise/telegraphic (panel subject, key `n`, error-bar definition, stats, symbol key). Never repeat numbers already printed in the figure or restate Results conclusions.
  - *Discussion*: `What it means -> how it relates to prior work -> community utility of outputs/resources`. Do not replay every figure number or numerical result.
  - *Limitations*: Frame at field/paradigm height as concrete future directions — never as defensive apologies for experimental quirks, thresholds, or sample sizes.
  - *Methods*: Specific and reproducible (eliminate vague fillers like "under standard conditions" or "data were analyzed statistically"). Prefer concise prose comparisons over bloated tables unless the venue expects tables.

## 2. Clarity for Broad-Peer & First-Pass Reading (Lens A)

- **One proposition per sentence**: Break apart overloaded sentences with stacked clauses; explicitly check paragraph-ending sentences (often longest and weakest) to keep readability crisp.
- **Explicit subject bridging**: Never pile citations into Sentence 1 and follow with ambiguous pronouns or nameless methods in Sentence 2. Explain the intuitive mechanism first, then link representative works clearly to their specific limitations.
- **Plain intuition before jargon & math**: Every specialized term, metric, or mathematical symbol must get an immediate plain-language anchor on first use (defining subject, baseline, and direction of change).
- **Use standard terminology**: Avoid coining awkward hyphenated noun stacks (prefer natural English phrases) and avoid inventing names that collide with established terms in adjacent fields.
- **Sound causality & semantic category match**:
  - Avoid false-dichotomy leaps ("not small marker set X -> therefore full system Y"); establish the positive mechanistic premise before `therefore`.
  - Match subject and predicate ontological categories (e.g., *principles* "remain unresolved"; *resolving/predicting X* "is a central challenge").
- **No premature spoilers & clean endings**: Never tease undefined downstream concepts before their section. Close Results subsections with varied declarative takeaways — avoid repetitive rhetorical preview questions ("We next asked whether...").
- **Monotonic referencing**: Cite main panels (`a -> b -> c`) and supplementary items (`S1 -> S2 -> ...`) in strict order with 100% coverage.
- **Tighten syntax, never meaning**: Cut throat-clearing transitions ("Crucially,", "It is worth noting that...") and redundant modifiers while keeping scientific intuition and control rationales intact.

## 3. Rigor, Defensibility & Anti-Defensive Discipline (Lens B)

- **Claim–Evidence–Boundary triad**: Every major claim must pair with direct evidence and an explicit scope boundary.
- **Calibrate verb strength**:
  - *Strong* (direct proof/design): `show`, `demonstrate`, `establish`, `identify`.
  - *Moderate* (supported inference): `suggest`, `indicate`, `support`, `are consistent with`.
  - *Speculative* (Discussion interpretation): `may reflect`, `could arise from`, `appears to`.
- **Overclaim watchlist**: Flag and soften `prove`, `conclusively`, `unprecedented`, `best`, `superior`, unqualified `first`, and correlation rewritten as causation.
- **Fairness to prior work**: Acknowledge intellectual debt; position gaps precisely without flattening strong baselines into strawmen.
- **Zero fabrication**: Never invent data, numbers, citations, or mechanisms. Cite primary sources actually verified.
- **Anti-defensive restraint & Rebuttal Reserve**:
  - Do not volunteer unasked caveats, dataset-overlap excuses, or minor metric disclaimers in main prose — they draw attacks instead of preventing them. Park valid defensive checks in a separate Rebuttal Reserve file.
  - Strip all internal codebase/pipeline/audit phrasing from prose and Methods (e.g., floating-point diagnostic bounds, internal config keys, internal cluster IDs).
  - Do not spotlight unflattering minor secondary metrics in prose while remaining truthful about real scope limits.

## 4. De-AI Polish & Prose Hygiene

- **Natural academic voice**: Avoid robotic formulaic templates ("Decoding how...", `"cannot be reduced to... Rather, they emerge..."`, `"Together,"` at every ending, `delve`, `tapestry`, `pivotal`, `landscape`, `underscore`).
- **Punctuation hygiene**: Use em dashes (`—` / `---`) sparingly—avoid repetitive AI-style dash splices across consecutive paragraphs—and strip stray Markdown backticks from formal manuscript prose.
- **Chinese-to-English drafting**: Extract core propositions first; never translate clause-by-clause. Rebuild explicit English logical connectors, terminology stability, and hedging.

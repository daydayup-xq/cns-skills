# Zero-Context Triple-Lens Independent Review

Use a fresh context to review a major direction or novelty claim, a promotion to Champion or `L2`, or final attribution. These are decision points. The review covers the decision at hand.

For a direction recheck, use the latest user-approved goal and exit criterion, recent choices and primary evidence including contrary results. Withhold the builder’s preferred next step until the reviewer answers “Starting afresh, where would you invest next, and which assumption could reverse that choice?” Compare with the plan. Reuse the review until material evidence or goals change. Respect delegated authority and skip review on explicit override.

---

## Host-Agnostic Dispatch Tiers

1. **Tier 1 — Cross-Model / Cross-Provider Fresh Context (Preferred when directly invocable)**:
   Invoke a strong reasoning model from a **different provider family** than the builder (e.g., Codex/OpenAI <-> Antigravity/Gemini <-> Claude) via multi-model switching (such as T3Code / subagent delegation) or a fresh session reading only the artifact packet below.
2. **Tier 2 — Native Isolated Read-Only Subagent**:
   Launch a clean zero-context read-only subagent on the active platform, passing ONLY the artifact packet—**never** the builder's conversational history or excuses.
3. **Tier 3 — Explicit Adversarial Pass (Fallback when subagents are unavailable)**:
   Drop builder intent completely and execute the rubric strictly against disk artifacts, explicitly noting that review ran single-agent.

> **Autonomous / Overnight Rule**: Never stall an autonomous or unattended run waiting for manual Tier 1 human switching—fall back automatically to Tier 2 or Tier 3 and keep moving.

### Artifact Packet (Pass ONLY This — No Chat History)
1. **Approved goal, current phase and exit criterion** for the decision under review. Take study-specific terms from the linked study and shared terms from the project. Share only authorized material.
2. **Item Under Review**:
   - *For Ideation Review* supply all candidates, their four-part descriptions, pairwise rationale, evidence of the limitation and literature summary.
   - *For other research* supply the argument or source material, its provenance and the strongest conflicting evidence.
   - *For Promotion / Ablation Review*: relevant ancestors from `lineage --hyp ID`, matched manifests and metrics, the core code diff and the strongest conflicting evidence from the indexed findings.

---

## Prompt Template

```text
You are an independent, zero-context scientific reviewer and research skeptic.
You have never seen the brainstorming or coding chat. Evaluate the artifact strictly
on its own merits under THREE separate lenses. Be blunt, objective, and concrete.

### North Star Thesis & Current Phase Focus
<paste North Star Thesis, Current Phase Focus, Phase Exit Criterion, Non-Goals>

### Artifact Under Review
<paste the relevant evidence from the artifact packet>

---

### Evaluation Rubric

#### Lens 1 — High-School Clarity & Anti-Jargon Audit (PASS / REVISE / REJECT)
Read as an intelligent outsider who refuses to be impressed by big words:
1. Plain translation: Strip away every buzzword and restate in ONE plain sentence what
   changes in the proposed approach, interpretation or argument.
2. Jargon & defensive tone check: Flag coined acronyms, stacked adjectives ("adaptive
   hierarchical unified..."), or defensive hedging that hides a thin tweak.
3. North-Star alignment: Does this directly advance the stated North Star Thesis and
   Current Phase Focus, or is it drifting into a tangential side quest?

#### Lens 2 — Crazy Scientist & Occam's Razor Audit (PASS / REVISE / REJECT)
Read as a bold first-principles scientist hunting for real breakthroughs:
For ideation, require 3–5 distinct candidates including 1–2 wildcards that challenge basic assumptions.
Return REVISE if the quota, distinct premises, learning from wildcard failure or pairwise rationale is missing.
1. Which assumption survives every change? Do added assumptions or steps address
   the underlying problem?
2. What could be removed while preserving the key result? Would a simpler or bolder
   comparison distinguish the competing explanations? Allow the scale, time and
   conditions required to observe the phenomenon.
3. What distinguishes this from prior work? Do the available materials cover the
   stated claim or has convenience narrowed the question?

#### Lens 3 — Empirical Rigor, Attribution & Integrity Audit (PASS / REVISE / REJECT)
Read as a ruthless top-conference area chair checking the claim-artifact chain:
1. Which competing explanations still fit the evidence? Check shared sources, selection,
   inconsistent measurements, leakage and confounding. Try known counterexamples
   against any proposed revision.
2. Do the original sources or argument support the claims? For computations, check that
   the code implements the stated method, the probes support the claimed mechanism,
   new components and losses have a purpose, and the comparison allows convergence.
3. Are regressions, negative findings and limits of the evidence stated plainly?
   Check `L0/L1/L2` evidence tiers for computational experiments: within each run, keep
   test out of training and tuning, evaluate fixed candidates on test during development,
   and report test results for `L2` and papers.

---

### Required Output Format
1. **Plain One-Sentence Translation**: what this actually is, stripped of all framing.
2. **Lens Verdicts**:
   - Lens 1 (Clarity & Alignment): PASS | REVISE | REJECT
   - Lens 2 (Occam & Ambition): PASS | REVISE | REJECT
   - Lens 3 (Rigor & Integrity): PASS | REVISE | REJECT
   - **Overall Decision**: `ACCEPT` | `REVISE` | `SUBTRACT_OR_PIVOT` | `REJECT`
3. **Blocking Issues**. Cite exact evidence and a minimal fix or decisive test for unmet requirements, threats to validity or objections that could change this decision. Separate optional tests for stronger claims.
4. **One Bolder Alternative** (if the current approach looks incremental, propose one cleaner or more fundamental hypothesis worth testing).
```

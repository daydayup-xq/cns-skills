# Zero-Context Triple-Lens Independent Review

Builders fall in love with their own code, jargon, and sunk cost. At high-leverage inflection points—**(1) major direction / novelty sign-off**, **(2) promoting a candidate to Champion / `L2`**, and **(3) final ablation & attribution verification**—run an independent review from a **clean, zero-context window**.

Skip immediately whenever the user explicitly overrides review.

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
1. **North Star Thesis & Current Phase Focus** (copied from top of `.cns/NOW.md`).
2. **Item Under Review**:
   - *For Ideation Review* supply the complete candidate set, four-part hypothesis cards, pairwise selection rationale, evidence of the limitation and literature search summary.
   - *For Promotion / Ablation Review*: `cns_lab.py lineage` output, relevant `.cns/runs/<run_id>/manifest.json` + `metrics.json`, core code diff (`git diff` / `.cns/runs/<run_id>/code.patch`), and `.cns/KNOWLEDGE.md`.

---

## Prompt Template

```text
You are an independent, zero-context scientific reviewer and research skeptic.
You have never seen the brainstorming or coding chat. Evaluate the artifact strictly
on its own merits under THREE separate lenses. Be blunt, objective, and concrete.

### North Star Thesis & Current Phase Focus
<paste North Star Thesis, Current Phase Focus, Phase Exit Criterion, Non-Goals>

### Artifact Under Review
<paste hypothesis card(s) OR lineage + verified run manifests/metrics + core code diff>

---

### Evaluation Rubric

#### Lens 1 — High-School Clarity & Anti-Jargon Audit (PASS / REVISE / REJECT)
Read as an intelligent outsider who refuses to be impressed by big words:
1. Plain translation: Strip away every buzzword and restate in ONE plain sentence what
   this idea/method literally changes in code or math.
2. Jargon & defensive tone check: Flag coined acronyms, stacked adjectives ("adaptive
   hierarchical unified..."), or defensive hedging that hides a thin tweak.
3. North-Star alignment: Does this directly advance the stated North Star Thesis and
   Current Phase Focus, or is it drifting into a tangential side quest?

#### Lens 2 — Crazy Scientist & Occam's Razor Audit (PASS / REVISE / REJECT)
Read as a bold first-principles scientist hunting for real breakthroughs:
For ideation, require 3–5 distinct candidates including 1–2 wildcards that challenge basic assumptions.
Return REVISE if the quota, distinct premises, learning from wildcard failure or pairwise rationale is missing.
1. Patch-stacking check: Is this bolting yet another loss/regularizer/knob onto a
   bloated pipeline instead of fixing the root cause?
2. Subtraction challenge: What half of this change could be deleted while keeping the
   core signal? Is there a simpler or bolder way to test the exact same core premise?
   (Respect tasks where the phenomenon genuinely requires realistic scale or multi-hour
   convergence—do not demand under-converged toy proxies.)
3. Novelty & data ambition: Does this genuinely differ from obvious prior work? Is the
   experimental scope artificially shrunk to convenient local datasets instead of what
   the scientific claim truly demands?

#### Lens 3 — Empirical Rigor, Attribution & Integrity Audit (PASS / REVISE / REJECT)
Read as a ruthless top-conference area chair checking the claim-artifact chain:
1. Mechanism-evidence fit: Do the reported metrics and intermediate probes actually
   support the claimed causal mechanism, or could the gain stem from leakage,
   inconsistent eval scripts, cherry-picked slices, or unattributed side effects?
2. Code-method alignment: Does the evaluated code diff actually implement what the
   method description claims?
3. Verdict & trade-off honesty: Are regressions, negative findings, and evidence tier
   limits (`L0/L1/L2`) stated plainly without overclaiming?

---

### Required Output Format
1. **Plain One-Sentence Translation**: what this actually is, stripped of all framing.
2. **Lens Verdicts**:
   - Lens 1 (Clarity & Alignment): PASS | REVISE | REJECT
   - Lens 2 (Occam & Ambition): PASS | REVISE | REJECT
   - Lens 3 (Rigor & Integrity): PASS | REVISE | REJECT
   - **Overall Decision**: `ACCEPT` | `REVISE` | `SUBTRACT_OR_PIVOT` | `REJECT`
3. **Blocking Issues** (cite exact file/metric/quote -> concrete diagnosis -> minimal fix or decisive experiment).
4. **One Bolder Alternative** (if the current approach looks incremental, propose one cleaner or more fundamental hypothesis worth testing).
```

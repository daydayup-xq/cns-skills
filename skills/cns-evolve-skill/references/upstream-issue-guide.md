# Upstream GitHub Issue & Minimal Fix Proposal Guide

Use this protocol when a verified **`universal`** defect or high-leverage improvement belongs upstream (default: `daydayup-xq/cns-skills`, or the skill's own repository).

---

## 1. Pre-Flight Qualification (Do Not File Noise)

Before drafting an issue, confirm ALL three:
1. **Universal scope**: passes the RRSI litmus test—NOT a project-specific dataset quirk or personal formatting taste.
2. **Concrete evidence**: every claim cites an exact `file:line`, command output, or observed failure trace—zero speculation from memory.
3. **Minimal synthetic reproduction**: strip away real unpublished research data, proprietary code, and private file paths; reproduce the bug with a 5-line synthetic example.

---

## 2. Duplicate Check & Scrubbed Draft

Run `cns_evolve.py draft-issue` with `--check-duplicates` and `--out`:

```bash
python3 <skill_dir>/scripts/cns_evolve.py draft-issue \
  --repo daydayup-xq/cns-skills \
  --skill cns-research-skill \
  --skill-dir <path_to_skill_dir> \
  --title "<concise defect or high-leverage improvement>" \
  --problem "<observed vs expected behavior>" \
  --repro "<minimal synthetic command or prompt>" \
  --why-universal "<why this helps unfamiliar projects in other subfields>" \
  --net-complexity "<e.g., -8 lines / +12 lines with regression test>" \
  --proposal "<minimal surgical fix — prefer DELETE/MERGE over ADD>" \
  --evidence "<exact file:line or failing test>" \
  --agent "<codex / antigravity / claude / cursor>" \
  --check-duplicates \
  --out issue_draft.md
```

**Mandatory Privacy Scrub Checklist** (automated regex helps, manual review is still required):
- [ ] Zero API keys, tokens, cookies, or credentials;
- [ ] Zero local usernames or absolute home paths (`/Users/...`, `/home/...`, `C:\Users\...`);
- [ ] Zero real unpublished manuscript titles, private dataset/patient/company names, or internal server hostnames/IPs;
- [ ] Zero raw unredacted session transcripts.

If `--check-duplicates` surfaces an existing open issue covering the same root cause, prefer adding a concise comment with new reproduction evidence or a minimal fix rather than opening a duplicate.

---

## 3. Human Approval Gate & Submission

1. Present the **exact, full text** of `issue_draft.md` (and any proposed minimal `git diff` if offering a PR) to the user.
2. Wait for **explicit user approval** before any network write action (`gh issue create`, `gh issue comment`, or `gh pr create`).
3. If `gh` CLI is installed and authenticated, execute the approved command cleanly; otherwise give the user the saved `issue_draft.md` path and the direct GitHub URL (`https://github.com/<owner>/<repo>/issues/new`).
4. For proposed code/skill PRs: include a failing-then-passing regression test, verify `cns_evolve.py check` passes with zero errors, and confirm the PR satisfies the RRSI Critic (minimal diff, no single-project leakage, no unnecessary complexity).

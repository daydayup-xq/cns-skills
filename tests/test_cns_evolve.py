#!/usr/bin/env python3
"""Unit and regression tests for cns-evolve-skill (cns_evolve.py)."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = REPO_ROOT / "skills" / "cns-evolve-skill" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
import cns_evolve  # noqa: E402


def _run_evo(state_dir: Path, *argv: str) -> tuple[int, str, str]:
    out_buf = io.StringIO()
    err_buf = io.StringIO()
    with redirect_stdout(out_buf), redirect_stderr(err_buf):
        rc = cns_evolve.main(["--state-dir", str(state_dir), *argv])
    return rc, out_buf.getvalue(), err_buf.getvalue()


class TestCnsEvolve(unittest.TestCase):
    def test_check_all_bundled_cns_skills_pass_cleanly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "state"
            rc, out, err = _run_evo(state, "check", str(REPO_ROOT / "skills"), "--json")
            self.assertEqual(rc, 0, err + "\n" + out)
            data = json.loads(out)
            self.assertTrue(data["ok"])
            names = {r["skill"] for r in data["reports"]}
            self.assertEqual(
                names,
                {"cns-research-skill", "cns-figure-skill", "cns-writing-skill", "cns-evolve-skill"},
            )

    def test_check_yaml_multiline_comments_empty_frontmatter_links_and_leaks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            state = tmp_p / "state"

            # 1. Valid third-party skill with YAML `>` multiline description, `# comment`, code-block pseudo-link, and anchored valid link
            good_skill = tmp_p / "third-party-skill"
            (good_skill / "references").mkdir(parents=True)
            (good_skill / "references" / "guide.md").write_text("# Guide\n## Sec\n", encoding="utf-8")
            (good_skill / "SKILL.md").write_text(
                "---\n"
                "# YAML comment should be accepted\n"
                "name: third-party-skill\n"
                "description: >\n"
                "  Use when testing multiline folded YAML descriptions\n"
                "  across third-party skills.\n"
                "metadata:\n"
                '  version: "1.2.3"\n'
                "---\n\n"
                "See [guide](references/guide.md#sec \"Title\").\n\n"
                "```python\n"
                'version: "9.9.9"\n'
                "x = fn[int](not_a_link.md)\n"
                "```\n",
                encoding="utf-8",
            )
            rc, out, err = _run_evo(state, "check", str(good_skill), "--json")
            self.assertEqual(rc, 0, err + "\n" + out)
            rep = json.loads(out)["reports"][0]
            self.assertEqual(rep["version"], "1.2.3")  # did NOT read 9.9.9 from body
            self.assertEqual(rep["errors"], [])

            # 2. Empty frontmatter MUST fail
            empty_fm = tmp_p / "empty-fm"
            empty_fm.mkdir()
            (empty_fm / "SKILL.md").write_text("---\n\n---\nBody only\n", encoding="utf-8")
            rc, out, _ = _run_evo(state, "check", str(empty_fm), "--json")
            self.assertNotEqual(rc, 0)

            # 3. Bloat, anchored broken link, ../ traversal, and privacy leaks (incl. uppercase credential & user-alice)
            bad_skill = tmp_p / "leaky-skill"
            bad_skill.mkdir()
            body = "\n".join([f"line {i}" for i in range(320)])
            fake_key = "API_KEY=" + '"SuperSecretValue12345"'
            fake_path = "/" + "home" + "/user-alice/private_data"
            fake_win = "c:/" + "users" + "/bob/secret"
            (bad_skill / "SKILL.md").write_text(
                "---\n"
                "name: leaky-skill\n"
                "description: Use when testing bloat and leaks.\n"
                "---\n\n"
                f"See [missing](references/nope.md#anchor), [escape](../outside.md), {fake_path}, {fake_win}, {fake_key}.\n"
                + body,
                encoding="utf-8",
            )
            rc, out, _ = _run_evo(state, "check", str(bad_skill), "--json")
            self.assertNotEqual(rc, 0)
            rep_bad = json.loads(out)["reports"][0]
            errs = "\n".join(rep_bad["errors"])
            self.assertIn("bloat", errs)
            self.assertIn("Broken local link", errs)
            self.assertIn("escape skill directory", errs)
            self.assertIn("hardcoded credential", errs)
            self.assertIn("POSIX local user path", errs)
            self.assertIn("Windows local user path", errs)

    def test_scope_firewall_isolation_rrsi_violations_history_and_prune_lifecycle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "state"

            # 1. `project` signal on proj_1 MUST NOT leak into `universal` recurrence on proj_2
            rc, out, err = _run_evo(
                state,
                "signal",
                "--skill",
                "cns-research-skill",
                "--module",
                "compare",
                "--scope",
                "project",
                "--kind",
                "friction",
                "--project-tag",
                "proj_1",
                "--summary",
                "Project 1 quirk",
                "--json",
            )
            self.assertEqual(rc, 0, err)
            self.assertIn("DO NOT add to universal SKILL.md", json.loads(out)["guidance"])

            rc, out_u1, _ = _run_evo(
                state,
                "signal",
                "--skill",
                "cns-research-skill",
                "--module",
                "compare",
                "--scope",
                "universal",
                "--kind",
                "friction",
                "--project-tag",
                "proj_2",
                "--summary",
                "Need runtime delta",
                "--json",
            )
            self.assertEqual(rc, 0)
            d_u1 = json.loads(out_u1)
            self.assertEqual(d_u1["distinct_projects"], ["proj_2"])  # proj_1 did NOT leak!
            self.assertIn("(<2)", d_u1["guidance"])

            # Empty --module does NOT merge unrelated modules; bloat/obsolete goes straight to pruning
            rc, out_ob, _ = _run_evo(
                state,
                "signal",
                "--skill",
                "cns-research-skill",
                "--module",
                "legacy_crutch",
                "--scope",
                "universal",
                "--kind",
                "obsolete",
                "--summary",
                "Model handles natively",
                "--json",
            )
            self.assertEqual(rc, 0)
            self.assertIn("eligible immediately for deletion-ablation", json.loads(out_ob)["guidance"])

            # 2. `record-edit` flags tie with delta_lines==0, kept negative regression, and marginal merge bloat
            rc, e1, _ = _run_evo(
                state, "record-edit", "--skill", "cns-research-skill", "--module", "mod_tie",
                "--op", "merge", "--hypothesis", "reword", "--delta-lines", "0", "--gain", "tie", "--verdict", "kept", "--json",
            )
            self.assertEqual(rc, 0)
            self.assertTrue(any("RRSI/Darwin violation" in w for w in json.loads(e1)["rrsi_warnings"]))

            rc, e2, _ = _run_evo(
                state, "record-edit", "--skill", "cns-research-skill", "--module", "mod_reg",
                "--op", "delete", "--hypothesis", "cut core", "--delta-lines", "-5", "--gain", "negative", "--verdict", "kept", "--json",
            )
            self.assertEqual(rc, 0)
            self.assertTrue(any("negative" in w for w in json.loads(e2)["rrsi_warnings"]))

            rc, e3, _ = _run_evo(
                state, "record-edit", "--skill", "cns-research-skill", "--module", "mod_bloat",
                "--op", "merge", "--hypothesis", "marginal merge", "--delta-lines", "10", "--gain", "marginal", "--verdict", "kept", "--json",
            )
            self.assertEqual(rc, 0)
            self.assertTrue(any("Complexity-creep violation" in w for w in json.loads(e3)["rrsi_warnings"]))

            # 3. Prune Set B_t lifecycle:
            #    (a) Add bloated zero-gain module -> enters B_t
            self.assertEqual(
                _run_evo(state, "record-edit", "--skill", "s1", "--module", "zombie_mod", "--op", "add", "--hypothesis", "add", "--delta-lines", "15", "--gain", "tie", "--verdict", "kept")[0],
                0,
            )
            #    (b) Reverted gain='clear' edit MUST NOT hide zombie_mod from B_t
            self.assertEqual(
                _run_evo(state, "record-edit", "--skill", "s1", "--module", "zombie_mod", "--op", "merge", "--hypothesis", "reverted", "--delta-lines", "2", "--gain", "clear", "--verdict", "reverted")[0],
                0,
            )
            #    (c) Load-bearing module whose deletion failed (op=delete, gain=negative, verdict=reverted) is EXCLUDED from B_t
            self.assertEqual(
                _run_evo(state, "record-edit", "--skill", "s1", "--module", "load_bearing", "--op", "add", "--hypothesis", "add", "--delta-lines", "8", "--gain", "tie", "--verdict", "kept")[0],
                0,
            )
            self.assertEqual(
                _run_evo(state, "record-edit", "--skill", "s1", "--module", "load_bearing", "--op", "delete", "--hypothesis", "ablation", "--delta-lines", "-8", "--gain", "negative", "--verdict", "reverted")[0],
                0,
            )
            #    (d) Unrelated skill edits must NOT push s1 out of its per-skill window
            for i in range(12):
                _run_evo(state, "record-edit", "--skill", "other_skill", "--module", f"m{i}", "--op", "delete", "--hypothesis", "trim", "--delta-lines", "-1", "--gain", "clear", "--verdict", "kept")

            rc, p_out, err = _run_evo(state, "prune-audit", "--skill", "s1", "--window", "5", "--json")
            self.assertEqual(rc, 0, err)
            bt = json.loads(p_out)["prune_set_B_t"]
            bt_mods = [x["module"] for x in bt]
            self.assertIn("zombie_mod", bt_mods)
            self.assertNotIn("load_bearing", bt_mods)
            for item in bt:
                self.assertNotEqual(item["recent_kept_gain"], -99)

            #    (e) Once zombie_mod is permanently deleted (`op=delete, verdict=kept`), it disappears from B_t!
            self.assertEqual(
                _run_evo(state, "record-edit", "--skill", "s1", "--module", "zombie_mod", "--op", "delete", "--hypothesis", "prune", "--delta-lines", "-15", "--gain", "tie", "--verdict", "kept")[0],
                0,
            )
            rc, p_after, _ = _run_evo(state, "prune-audit", "--skill", "s1", "--json")
            self.assertEqual(rc, 0)
            self.assertNotIn("zombie_mod", [x["module"] for x in json.loads(p_after)["prune_set_B_t"]])

            # 4. `history` command supports `--state-dir` AFTER subcommand too
            out_buf = io.StringIO()
            with redirect_stdout(out_buf):
                rc = cns_evolve.main(["history", "--state-dir", str(state), "--skill", "s1", "--json"])
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(out_buf.getvalue())["total_edits"], 5)

    def test_scrub_redaction_and_draft_issue_safety(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            state = tmp_p / "state"
            out_file = tmp_p / "should_not_exist.md"

            # Leaky draft MUST NOT write --out, MUST set submit cmd to None, and MUST redact secret preview!
            secret_tok = "github_pat_" + "AbCdEfGhIjKlMnOpQrStUvWxYz1234"
            rc, out, _ = _run_evo(
                state,
                "draft-issue",
                "--skill",
                "cns-research-skill",
                "--title",
                "Leaky title",
                "--problem",
                f"Token leaked: {secret_tok}",
                "--repro",
                "python cns_lab.py status",
                "--why-universal",
                "All repos",
                "--proposal",
                "Fix",
                "--out",
                str(out_file),
                "--json",
            )
            self.assertNotEqual(rc, 0)
            payload = json.loads(out)
            self.assertFalse(payload["scrub_clean"])
            self.assertFalse(out_file.exists())  # NEVER wrote leaky draft to disk!
            self.assertIsNone(payload["submit_command_after_user_approval"])
            self.assertNotIn("AbCdEfGh", json.dumps(payload))  # secret value redacted!
            self.assertIn("[REDACTED]", payload["scrub_findings"][0]["match_preview"])

            # Clean draft with shell metacharacters in title + triple backticks in repro
            clean_out = tmp_p / "clean_body.md"
            tricky_title = 'Fix `compare` when $(flag) has "quotes"\nnewline'
            rc, out, err = _run_evo(
                state,
                "draft-issue",
                "--skill",
                "cns-research-skill",
                "--skill-dir",
                str(REPO_ROOT / "skills" / "cns-research-skill"),
                "--title",
                tricky_title,
                "--problem",
                "Compare omits git commit diff.",
                "--repro",
                "```bash\npython3 cns_lab.py compare R-001\n```",
                "--why-universal",
                "Applies to every git-based research repo.",
                "--net-complexity",
                "+12 lines",
                "--proposal",
                "Run git diff between ref and candidate commits.",
                "--evidence",
                "scripts/cns_lab.py:3140",
                "--agent",
                "codex",
                "--out",
                str(clean_out),
                "--json",
            )
            self.assertEqual(rc, 0, err)
            p_ok = json.loads(out)
            self.assertTrue(p_ok["scrub_clean"])
            self.assertTrue(clean_out.is_file())
            body_txt = clean_out.read_text(encoding="utf-8")
            # No duplicate H1 title inside body-file, and dynamic 4-backtick fence wraps 3-backtick repro!
            self.assertFalse(body_txt.startswith("# "))
            self.assertIn("````text", body_txt)
            # Safely single-quoted via shlex.quote (no unquoted $(flag) or backtick execution)
            self.assertNotIn("\n", p_ok["title"])
            self.assertEqual(p_ok["submit_argv_after_user_approval"][0:3], ["gh", "issue", "create"])
            self.assertEqual(_run_evo(state, "scrub", str(clean_out))[0], 0)

    def test_duplicate_lookup_waits_for_clean_title_and_body(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmp, patch.object(
            cns_evolve, "_search_upstream_issues", return_value=("ok", [])
        ) as search:
            args = ("draft-issue", "--skill", "demo", "--check-duplicates", "--repro", "example",
                    "--why-universal", "shared", "--net-complexity", "0", "--proposal", "fix")
            secret = "API_KEY=" + '"SuperSecretValue12345"'
            for title, problem in [(secret, "issue"), ("issue", secret)]:
                rc, _, _ = _run_evo(Path(tmp), *args, "--title", title, "--problem", problem)
                self.assertEqual(rc, 1)
                search.assert_not_called()
            rc, _, _ = _run_evo(Path(tmp), *args, "--title", "clean", "--problem", "issue")
            self.assertEqual(rc, 0)
            search.assert_called_once()

    def test_shadow_early_consolidation_requires_force(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            rc, output, err = _run_evo(state, "shadow", "start", "--skill", "demo", "--module", "mod",
                                       "--op", "delete", "--hypothesis", "obsolete", "--delta-lines", "-1", "--json")
            self.assertEqual(rc, 0, err)
            resolve = ("shadow", "resolve", "--id", json.loads(output)["id"], "--outcome", "consolidated")
            rc, _, err = _run_evo(state, *resolve)
            self.assertEqual(rc, 1)
            self.assertIn("--force", err)
            self.assertFalse((state / "history.jsonl").exists())
            self.assertEqual(_run_evo(state, *resolve, "--force")[0], 0)

    def test_long_horizon_shadow_trials_and_offline_dream_consolidation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "state"

            # 1. Start a 14-day passive shadow deletion trial (zero heavy re-run cost)
            rc, s_out, err = _run_evo(
                state,
                "shadow",
                "start",
                "--skill",
                "cns-research-skill",
                "--module",
                "old_reminder_block",
                "--op",
                "delete",
                "--delta-lines",
                "-12",
                "--window-days",
                "14",
                "--hypothesis",
                "Frontier models follow this natively without reminder",
                "--json",
            )
            self.assertEqual(rc, 0, err)
            sh_id = json.loads(s_out)["id"]

            # Also seed an additive edit on that module so we can verify reverting the shadow deletion marks it load-bearing
            self.assertEqual(
                _run_evo(
                    state, "record-edit", "--skill", "cns-research-skill", "--module", "old_reminder_block",
                    "--op", "add", "--hypothesis", "initial add", "--delta-lines", "12", "--gain", "tie", "--verdict", "kept",
                )[0],
                0,
            )

            rc, l_out, _ = _run_evo(state, "shadow", "list", "--json")
            self.assertEqual(rc, 0)
            self.assertEqual(len(json.loads(l_out)["shadows"]), 1)
            self.assertFalse(json.loads(l_out)["shadows"][0]["mature"])

            # Shadow start rejects positive --delta-lines (must be pruning/simplification < 0)
            rc_pos, _, err_pos = _run_evo(
                state, "shadow", "start", "--skill", "cns-research-skill", "--module", "bad_add",
                "--op", "merge", "--delta-lines", "5", "--hypothesis", "bloat",
            )
            self.assertNotEqual(rc_pos, 0)
            self.assertIn("negative --delta-lines", err_pos)

            # Resolving as reverted_load_bearing syncs into history.jsonl and protects the module from Prune Set B_t
            rc, r_out, err = _run_evo(
                state, "shadow", "resolve", "--id", sh_id, "--outcome", "reverted_load_bearing", "--notes", "Issue recurred on Day 9", "--json"
            )
            self.assertEqual(rc, 0, err)
            self.assertEqual(json.loads(r_out)["outcome"], "reverted_load_bearing")

            # Double-resolving the same shadow ID MUST be rejected
            rc_dup, _, err_dup = _run_evo(state, "shadow", "resolve", "--id", sh_id, "--outcome", "consolidated")
            self.assertNotEqual(rc_dup, 0)
            self.assertIn("already resolved", err_dup)

            # Non-delete negative-line `merge` shadow reverted as load-bearing ALSO protects module from B_t
            self.assertEqual(
                _run_evo(state, "record-edit", "--skill", "cns-research-skill", "--module", "merged_mod", "--op", "add", "--hypothesis", "add", "--delta-lines", "10", "--gain", "tie", "--verdict", "kept")[0],
                0,
            )
            rc_m, m_out, _ = _run_evo(
                state, "shadow", "start", "--skill", "cns-research-skill", "--module", "merged_mod",
                "--op", "merge", "--delta-lines", "-6", "--hypothesis", "compress block", "--json",
            )
            self.assertEqual(rc_m, 0)
            self.assertEqual(
                _run_evo(state, "shadow", "resolve", "--id", json.loads(m_out)["id"], "--outcome", "reverted_load_bearing")[0],
                0,
            )

            rc, p_out, _ = _run_evo(state, "prune-audit", "--skill", "cns-research-skill", "--json")
            self.assertEqual(rc, 0)
            bt_mods = [x["module"] for x in json.loads(p_out)["prune_set_B_t"]]
            self.assertNotIn("old_reminder_block", bt_mods)
            self.assertNotIn("merged_mod", bt_mods)

            # 2. Dream check is false initially, then triggers `dream_due=True` when B_t has a candidate OR 3 universal signals accumulate
            rc, d0, _ = _run_evo(state, "dream", "--check", "--json")
            self.assertEqual(rc, 0)
            self.assertFalse(json.loads(d0)["dream_due"])

            # Add one bloated module -> B_t alone triggers dream_due and appears inside DREAM-<date>.md!
            self.assertEqual(
                _run_evo(state, "record-edit", "--skill", "cns-research-skill", "--module", "bloat_bt_mod", "--op", "add", "--hypothesis", "bloat", "--delta-lines", "14", "--gain", "tie", "--verdict", "kept")[0],
                0,
            )
            rc, d_bt, _ = _run_evo(state, "dream", "--check", "--json")
            self.assertEqual(rc, 0)
            self.assertTrue(json.loads(d_bt)["dream_due"])
            self.assertEqual(json.loads(d_bt)["prune_set_B_t_count"], 1)

            for i in range(3):
                self.assertEqual(
                    _run_evo(
                        state, "signal", "--skill", "cns-research-skill", "--module", f"m{i}",
                        "--scope", "universal", "--kind", "friction", "--project-tag", f"p{i}", "--summary", f"sig {i}",
                    )[0],
                    0,
                )

            # Stage offline review brief (zero mutation of live skills; includes Prune Set B_t section!)
            rc, ds, err = _run_evo(state, "dream", "--stage", "--skills-root", str(REPO_ROOT / "skills"), "--json")
            self.assertEqual(rc, 0, err)
            brief_path = Path(json.loads(ds)["staged_brief"])
            self.assertTrue(brief_path.is_file())
            brief_txt = brief_path.read_text(encoding="utf-8")
            self.assertIn("Offline Dream Consolidation Brief", brief_txt)
            self.assertIn("RRSI Prune Set B_t Candidates", brief_txt)
            self.assertIn("bloat_bt_mod", brief_txt)
            self.assertIn("cns-research-skill", brief_txt)

            # Reject invalid negative --snooze and conflicting flags
            self.assertNotEqual(_run_evo(state, "dream", "--snooze", "-3")[0], 0)
            self.assertNotEqual(_run_evo(state, "dream", "--stage", "--complete")[0], 0)

            # Snooze defers reminders cleanly; complete resets signal counters
            self.assertEqual(_run_evo(state, "dream", "--snooze", "7")[0], 0)
            rc, d_snz, _ = _run_evo(state, "dream", "--check", "--json")
            self.assertFalse(json.loads(d_snz)["dream_due"])
            self.assertTrue(json.loads(d_snz)["in_snooze"])

            self.assertEqual(_run_evo(state, "dream", "--complete")[0], 0)
            rc, d_done, _ = _run_evo(state, "dream", "--check", "--json")
            self.assertEqual(json.loads(d_done)["new_universal_signals"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)

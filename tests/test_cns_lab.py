#!/usr/bin/env python3
"""Comprehensive unit, regression, and handshake tests for cns-research-skill (cns_lab.py)."""

from __future__ import annotations

import csv
import io
import json
import subprocess
import sys
import tempfile
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = REPO_ROOT / "skills" / "cns-research-skill" / "scripts"
FIG_SCRIPT_DIR = REPO_ROOT / "skills" / "cns-figure-skill" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
import cns_lab  # noqa: E402


def _run_cli(root: Path, *argv: str) -> tuple[int, str, str]:
    out_buf = io.StringIO()
    err_buf = io.StringIO()
    with redirect_stdout(out_buf), redirect_stderr(err_buf):
        rc = cns_lab.main(["--root", str(root), *argv])
    return rc, out_buf.getvalue(), err_buf.getvalue()


class TestCnsLab(unittest.TestCase):
    def test_curated_history_keeps_coverage_without_polluting_current_claims(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def cli(*args: str) -> str:
                rc, out, err = _run_cli(root, *args)
                self.assertEqual(rc, 0, err)
                return out

            cli("init", "--phase", "Survey", "--primary-metric", "bias:lower")
            def record() -> str:
                return json.loads(cli("record", "--metric", "bias=1", "--verdict", "good", "--json"))["run_id"]

            moved, incidental = record(), record()
            index = root / ".cns/KNOWLEDGE.md"
            history = index.with_name(f"KNOWLEDGE.測定-{incidental}.md")
            history.write_text(f"drift was negligible 依据{moved}测得\n", encoding="utf-8")
            (root / "study.md").write_text(f"drift plan {incidental}\n", encoding="utf-8")
            cli("track", "main", "--study", "study.md", "--note", "Check drift again")
            for i in range(15):
                cli("lesson", "--kind", "confirmed", "--summary", f"drift trial {i}")
            cli("lesson", "--kind", "ruled_out", "--summary", "drift under load")
            def status() -> list[str]:
                return json.loads(cli("status", "--json"))["undistilled_runs"]

            self.assertEqual(status(), [moved, incidental])
            index.write_text("drift depends on load\n" + f"<!-- cns:archive {history.name} -->\n" * 2, encoding="utf-8")
            saved = {p: p.read_bytes() for p in (index, history)}
            self.assertEqual(status(), [incidental])
            # A run ID in the archive filename is metadata, even when the file is missing.
            for hit in json.loads(cli("where", incidental, "--json"))["evidence"]:
                self.assertNotIn("cns:archive", hit["text"])
            verification = cli("verify")
            self.assertIn(incidental, verification)
            self.assertNotIn(moved, verification)
            out = cli("where", "drift")
            for snippet in ("drift depends on load", "drift trial 14", "drift under load", "drift plan",
                            "[archive]", "drift was negligible"):
                self.assertIn(snippet, out)
            self.assertLess(out.index("drift depends on load"), out.index("drift was negligible"))
            hits = json.loads(cli("where", "drift", "--json"))["evidence"]
            archived = [e for e in hits if e.get("archived")]
            self.assertEqual([e["source"] for e in archived], [f".cns/{history.name}:1"])
            self.assertEqual(len(hits), 20)
            self.assertNotIn("drift was negligible", cli("lineage", "--full"))
            self.assertEqual(saved, {p: p.read_bytes() for p in saved})
            history.unlink()
            self.assertEqual(status(), [moved, incidental])

    def test_history_is_explicit_local_and_non_recursive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(_run_cli(root, "init")[0], 0)
            cns = root / ".cns"
            secret = root / "KNOWLEDGE.unlisted.md"
            secret.write_text("unlisted material", encoding="utf-8")
            (cns / secret.name).write_bytes(secret.read_bytes())
            history = cns / "KNOWLEDGE.old.md"
            history.write_text(f"<!-- cns:archive {secret.name} -->\n", encoding="utf-8")
            alias = cns / "KNOWLEDGE.alias.md"
            try:
                alias.symlink_to(secret)
            except OSError:
                pass  # Unprivileged Windows can still test traversal and nested links.
            (cns / "KNOWLEDGE.md").write_text(
                f"<!-- cns:archive {history.name} -->\n<!-- cns:archive ../{secret.name} -->\n"
                f"<!-- cns:archive {alias.name} -->\n<!-- cns:archive {secret} -->\n", encoding="utf-8")
            rc, out, err = _run_cli(root, "where", "unlisted material", "--json")
            self.assertEqual(rc, 0, err)
            self.assertEqual(json.loads(out)["evidence"], [])

    def test_track_note_and_citation_coverage_are_independent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def cli(*args: str) -> str:
                rc, out, err = _run_cli(root, *args)
                self.assertEqual(rc, 0, err)
                return out

            cli("init", "--phase", "Review", "--primary-metric", "cost:lower")
            cli("track", "main", "--note", "Assume constant costs")
            cli("track", "other", "--note", "Independent study")
            run = json.loads(cli("record", "--metric", "cost=3", "--verdict", "bad", "--json"))
            cli("lesson", "--kind", "ruled_out", "--summary", "Variable fees", "--evidence", run["run_id"])
            cli("lesson", "--kind", "anomaly", "--summary", "Weekend closure")
            cli("lesson", "--kind", "confirmed", "--summary", "Base fee stable")
            cli("lesson", "--kind", "harness", "--summary", "Cache miss")
            cli("track", "main", "--study", ".cns/KNOWLEDGE.md")
            view = json.loads(cli("status", "--json"))
            self.assertEqual(view["undistilled_runs"], [])
            self.assertEqual(view["track_summary"]["main"]["lessons_since_note"], 3)
            self.assertEqual(view["track_summary"]["other"]["lessons_since_note"], 0)
            details = cli("status", "--track", "main")
            for snippet in ("Variable fees", "Weekend closure", "Base fee stable", "Assume constant costs"):
                self.assertIn(snippet, details)
            self.assertNotIn("Cache miss", details)
            self.assertNotIn("Weekend closure", cli("status", "--track", "other"))
            cli("track", "main", "--expect", view["track_summary"]["main"]["revision"], "--note", "Separate fees from closures")
            self.assertEqual(json.loads(cli("status", "--json"))["track_summary"]["main"]["lessons_since_note"], 0)

    def test_record_language_is_local_and_does_not_translate_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            cns = ws / ".cns"

            def call(*args: str) -> str:
                rc, out, err = _run_cli(ws, *args)
                self.assertEqual(rc, 0, err)
                return out

            defaults = json.loads(call("render", "--labels"))
            self.assertFalse(cns.exists())
            cns.mkdir()
            labels = cns / "labels.json"
            labels.write_text(json.dumps(dict(defaults, now="État", phase="Étape", knowledge="Résultats",
                                               harness="Outils", handoff="Relève", tracks="Questions")), encoding="utf-8")
            call("init", "--phase", "Pilot", "--primary-metric", "acc:higher")
            call("track", "pilot", "--note", "Conserver la citation «Latest hypothesis».")
            now = cns / "NOW.md"
            knowledge = cns / "KNOWLEDGE.md"
            self.assertIn("# État", now.read_text(encoding="utf-8"))
            self.assertIn("## Questions", call("status"))
            self.assertIn("# Résultats", knowledge.read_text(encoding="utf-8"))
            self.assertIn("# Outils", (cns / "HARNESS_NOTES.md").read_text(encoding="utf-8"))
            self.assertIn("> Étape: Pilot", knowledge.read_text(encoding="utf-8"))
            with now.open("a", encoding="utf-8") as fh:
                fh.write("Texte manuel.\n")
            manual = now.read_bytes().split(cns_lab.AUTO_NOW_END.encode())[1]
            self.assertIn("## Relève".encode(), manual)
            evidence = [cns / "TRUTH_MAP.json", knowledge, *(cns / "ledger").glob("*.jsonl")]
            saved = [p.read_bytes() for p in evidence]
            labels.write_text(json.dumps({"now": "研究進度", "phase": "階段"}), encoding="utf-8")
            call("render")
            self.assertIn("# 研究進度", now.read_text(encoding="utf-8"))
            self.assertIn("Conserver la citation «Latest hypothesis».", call("status"))
            self.assertEqual(manual, now.read_bytes().split(cns_lab.AUTO_NOW_END.encode())[1])
            self.assertEqual(saved, [p.read_bytes() for p in evidence])
            self.assertEqual(json.loads(call("status", "--json"))["project"]["current_phase"], "Pilot")
            call("phase", "--phase", "驗證")
            self.assertIn("> 階段: 驗證", knowledge.read_text(encoding="utf-8"))
            self.assertNotIn("Étape: Pilot", knowledge.read_text(encoding="utf-8"))
            for broken in ('{', '[]', '{"now":42}', r'{"now":"bad\n"}', r'{"now":"\ud800"}',
                           '{"now":"<!-- cns:auto:start -->"}'):
                labels.write_text(broken, encoding="utf-8")
                rc, _, err = _run_cli(ws, "render")
                self.assertEqual(rc, 0, err)
                self.assertIn("labels.json", err)
                self.assertIn(defaults["now"], now.read_text(encoding="utf-8"))
                self.assertEqual(manual, now.read_bytes().split(cns_lab.AUTO_NOW_END.encode())[1])

    def test_approved_tracks_inherit_without_switching_the_project(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)

            def call(*args: str) -> str:
                rc, out, err = _run_cli(ws, *args)
                self.assertEqual(rc, 0, err)
                return out

            call("init", "--phase", "Shared decision", "--primary-metric", "acc:higher")
            self.assertIn("ask once", (ws / "AGENTS.md").read_text(encoding="utf-8"))
            now = ws / ".cns" / "NOW.md"
            with now.open("a", encoding="utf-8") as f:
                f.write("\nKeep the error check in the original study.\n")
            original = (ws / ".cns" / "TRUTH_MAP.json").read_bytes()

            def add(title: str, *args: str) -> dict:
                return json.loads(call("hyp", "add", "--title", title, "--limitation", "l",
                                       "--plain", "A test.", "--prediction", "p", "--falsify", "f",
                                       *args, "--json"))["hypothesis"]

            a = add("quality", "--track", "quality")
            child = add("retest", "--parent", a["id"])
            self.assertEqual(child["track"], "quality")
            b = add("cost", "--track", "cost")
            parents = [child["id"], b["id"]]
            joint = add("joint", "--kind", "cross", "--parent", ",".join(parents))
            self.assertEqual(joint["parents"], parents)
            self.assertEqual(joint["track"], "main")
            self.assertEqual(add("other")["track"], "main")
            for h in (a, child, b, joint):
                call("record", "--hyp", h["id"], "--metric", "acc=0.6", "--verdict", "good")
            rows = json.loads(call("query", "--track", "quality", "--json"))
            self.assertEqual([r["hyp_id"] for r in rows], [a["id"], child["id"]])
            self.assertEqual(json.loads(call("query", "--run-id", rows[0]["run_id"]))["manifest"]["track"], "quality")
            other = json.loads(call("query", "--track", "cost", "--json"))[0]
            comparison = call("compare", other["run_id"], "--against", rows[0]["run_id"], "--json")
            self.assertFalse(json.loads(comparison)["same_scope"])
            self.assertEqual(json.loads(call("status", "--json"))["tracks"], ["cost", "quality"])
            self.assertEqual((ws / ".cns" / "TRUTH_MAP.json").read_bytes(), original)
            self.assertIn("Keep the error check", now.read_text(encoding="utf-8"))
            self.assertIn("quality", call("status"))
            self.assertIn("track=cost", call("lineage"))
            call("verify")

    def test_handoff_resolves_history_without_rewriting_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            cns = ws / ".cns"

            def call(*args: str) -> str:
                rc, out, err = _run_cli(ws, *args)
                self.assertEqual(rc, 0, err)
                return out

            call("init", "--phase", "Shared", "--primary-metric", "err:lower")
            call("hyp", "add", "--title", "sensor", "--limitation", "noise", "--plain", "Match clocks.",
                 "--prediction", "less error", "--falsify", "no change")
            a = json.loads(call("record", "--hyp", "H01", "--metric", "err=1", "--verdict", "good", "--json"))
            b = json.loads(call("record", "--metric", "err=2", "--verdict", "good", "--json"))
            call("lesson", "--kind", "ruled_out", "--evidence", a["run_id"], "--summary", "时钟偏移 only at night")
            call("lesson", "--kind", "harness", "--summary", "UTC conversion")
            with (cns / "KNOWLEDGE.md").open("a", encoding="utf-8") as f:
                f.write("Night sensor exception [" + a["run_id"] + "]\n")
            (ws / "study.md").write_text("# Sensor", encoding="utf-8")
            # Simulate records that predate track support.
            for f in (cns / "ledger").glob("*.jsonl"):
                rows = [json.loads(line) for line in f.read_text(encoding="utf-8").splitlines()]
                for row in rows:
                    row.pop("track", None)
                cns_lab._write_jsonl(f, rows)
            saved = {f: f.read_bytes() for f in cns.rglob("*.json*")}
            call("track", "timing", "--include", "H01", "--study", "study.md", "--note", "Paused until July")
            revision = json.loads(call("status", "--track", "timing", "--json"))["track_summary"]["timing"]["revision"]
            call("track", "timing", "--expect", revision, "--note", "Test drift at dawn")
            call("track", "design", "--note", "Design only")
            for f, data in saved.items():
                if f.name != "TRUTH_MAP.json":
                    self.assertEqual(f.read_bytes(), data)
            view = json.loads(call("status", "--track", "timing", "--json"))
            self.assertEqual(view["runs_count"], 1)
            self.assertEqual(view["comparison_groups"][0]["track"], "timing")
            self.assertEqual(view["project"]["current_phase"], "Shared")
            self.assertIn("时钟偏移", call("status", "--track", "timing"))
            self.assertNotIn(a["run_id"], call("status", "--track", "main"))
            self.assertIn("Design only", call("status"))
            self.assertIn("study.md", call("status"))
            self.assertNotIn("until July", call("status"))
            self.assertIn(a["run_id"], call("query", "--track", "timing"))
            self.assertIn("track=timing", call("lineage"))
            comparison = json.loads(call("compare", a["run_id"], "--against", b["run_id"], "--json"))
            self.assertFalse(comparison["same_scope"])
            self.assertIsNone(comparison["same_eval_hash"])
            self.assertIn("timing", call("where", "时钟偏移"))
            self.assertIn("KNOWLEDGE.md:", call("where", a["run_id"]))
            self.assertIn("HARNESS_NOTES.md:", call("where", "utc conversion"))
            self.assertIn("study.md", call("where", "dawn"))
            for args in [("--include", "H01"), ("--include", "H99"), ("--study", "missing.md")]:
                self.assertNotEqual(_run_cli(ws, "track", "other", *args)[0], 0)
            self.assertNotIn("other", json.loads(call("status", "--json"))["tracks"])
            child = json.loads(call("hyp", "add", "--parent", "H01", "--title", "child",
                                     "--limitation", "l", "--plain", "Try again.", "--prediction", "p",
                                     "--falsify", "f", "--json"))
            self.assertEqual(child["hypothesis"]["track"], "timing")
            call("verify")

    def test_wrapped_run_visible_while_alive_and_finalized_once(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            self.assertEqual(_run_cli(ws, "init")[0], 0)
            # A second session reads the real CLI while the child is still running.
            inner = ("import subprocess,sys,json,pathlib; "
                     "data=subprocess.check_output([sys.executable,sys.argv[1],'status','--json']); "
                     "pathlib.Path('mid.json').write_bytes(data); print('CNS_METRIC: err=0.23')")
            rc, out, err = _run_cli(ws, "run", "--json", "--", sys.executable, "-c", inner, cns_lab.__file__)
            self.assertEqual(rc, 0, err)
            manifest = json.loads(out)
            during = json.loads((ws / "mid.json").read_bytes())
            self.assertEqual([r["run_id"] for r in during["running_jobs"]], [manifest["run_id"]])
            self.assertEqual(during["running_jobs"][0]["state"], "RUNNING")
            self.assertEqual(during["pending_verdict_runs"], [])
            after = json.loads(_run_cli(ws, "status", "--json")[1])
            self.assertEqual(after["runs_count"], 1)
            self.assertEqual(after["running_jobs"], [])
            self.assertEqual(after["pending_verdict_runs"], [manifest["run_id"]])
            self.assertEqual(_run_cli(ws, "verify")[0], 0)

    def test_open_jobs_and_early_evidence_survive_a_busy_track(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            _run_cli(ws, "init")
            first = json.loads(_run_cli(ws, "record", "--verdict", "good", "--json")[1])["run_id"]
            unknown = json.loads(_run_cli(ws, "start", "--json")[1])["run_id"]
            rc, _, err = _run_cli(ws, "track", "quiet", "--include", f"{first},{unknown}")
            self.assertEqual(rc, 0, err)
            self.assertIn(unknown, _run_cli(ws, "verify")[1])
            ledger = ws / ".cns" / "ledger" / "runs.jsonl"
            for i in range(30):
                cns_lab._append_jsonl(ledger, dict(run_id=f"busy-{i}", status="active", verdict="pending"))
            view = json.loads(_run_cli(ws, "status", "--json")[1])
            quiet = view["track_summary"]["quiet"]
            self.assertEqual(quiet["unknown"], [unknown])
            self.assertEqual(quiet["uncited"], [first])
            self.assertEqual(quiet["running"], [])
            self.assertEqual(len(view["track_summary"]["main"]["pending"]), 30)
            self.assertNotIn("busy-0", _run_cli(ws, "status")[1])
            self.assertIn("busy-0", _run_cli(ws, "status", "--track", "main")[1])
            self.assertEqual(json.loads(_run_cli(ws, "query", "--run-id", unknown)[1])["track"], "quiet")
            self.assertNotEqual(_run_cli(ws, "query", "--track", "main", "--run-id", unknown)[0], 0)

    def test_execution_failure_is_not_a_scientific_verdict(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            _run_cli(ws, "init", "--primary-metric", "err:lower")
            for cmd in ([str(ws / "no-such-executable")],
                        [sys.executable, "-c", "print('CNS_METRIC: err=0');raise SystemExit(3)"]):
                rc, _, _ = _run_cli(ws, "run", "--verdict", "good", "--", *cmd)
                self.assertNotEqual(rc, 0)
            st = json.loads(_run_cli(ws, "status", "--json")[1])
            self.assertEqual(st["frontier"], [])
            self.assertEqual(st["running_jobs"], [])
            self.assertEqual(len(st["track_summary"]["main"]["pending"]), 2)
            self.assertNotIn("latest_graded", st["track_summary"]["main"])
            rid = st["pending_verdict_runs"][0]
            self.assertNotEqual(_run_cli(ws, "export-figure", "--runs", rid, "--out", "figure")[0], 0)
            self.assertEqual(_run_cli(ws, "verify")[0], 0)

    def test_exploration_requirements_reach_the_agent_and_reviewer(self) -> None:
        # Shortening the entry point once made the mandatory exploration round optional.
        skill = SCRIPT_DIR.parent
        for text in ((skill / "SKILL.md").read_text(encoding="utf-8"),
                     (skill / "references/scientist-ideation.md").read_text(encoding="utf-8"),
                     (skill / "references/blind-review-prompt.md").read_text(encoding="utf-8"),
                     cns_lab._agents_anchor_body()):
            with self.subTest(source=text[:60]):
                self.assertRegex(text, r"3[–-]5[^\n]*1[–-]2[^\n]*(?i:wildcard)")
                self.assertIn("pairwise", text.lower())
        ideation = (skill / "references/scientist-ideation.md").read_text(encoding="utf-8")
        self.assertRegex(ideation, r"80[–-]100%")
        self.assertRegex(ideation, r"2 consecutive [^\n]*diagnostic signal")

    def test_split_discipline_reaches_the_agent_and_reviewer(self) -> None:
        skills_root = SCRIPT_DIR.parents[1]
        research = skills_root / "cns-research-skill"
        writing = skills_root / "cns-writing-skill"
        for text in (
            (research / "SKILL.md").read_text(encoding="utf-8"),
            (research / "references/mechanism-and-ablation.md").read_text(encoding="utf-8"),
            (research / "references/blind-review-prompt.md").read_text(encoding="utf-8"),
            cns_lab._agents_anchor_body(),
        ):
            with self.subTest(source=text[:60]):
                lowered = text.lower()
                self.assertIn("training and tuning", lowered)
                self.assertIn("fixed candidates on test", lowered)
        for text in (
            (writing / "SKILL.md").read_text(encoding="utf-8"),
        ):
            with self.subTest(source=text[:60]):
                lowered = text.lower()
                self.assertIn("test", lowered)
                self.assertIn("validation", lowered)

    def test_phase_change_reminds_only_for_implicit_exclusions(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            _run_cli(ws, "init", "--phase", "Pilot", "--non-goal", "Speed")
            rc, _, err = _run_cli(ws, "phase", "--phase", "Full")
            self.assertEqual(rc, 0)
            self.assertIn("--non-goal", err)
            self.assertNotIn("--non-goal", _run_cli(ws, "phase", "--phase", "Final", "--non-goal", "")[2])

    def test_metrics_json_over_log_and_stale_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            _run_cli(ws, "init")
            (ws / "job.log").write_text("CNS_METRIC: score=1 n=4\n")
            emit = """print("CNS_METRIC: score=1 n=4"); open("out.json", "w").write('{"score":2}')"""
            rid = json.loads(_run_cli(ws, "start", "--log", "job.log", "--json")[1])["run_id"]
            for command in [
                ("run", "--metrics-out", "out.json", "--json", "--", sys.executable, "-c", emit),
                ("record", "--metrics-json", "out.json", "--log", "job.log", "--json"),
                ("verdict", rid, "--verdict", "good", "--metrics-json", "out.json", "--json"),
            ]:
                rc, out, err = _run_cli(ws, *command)
                self.assertEqual(rc, 0, err)
                self.assertIn("conflicting metric 'score'", err)
                self.assertEqual(json.loads(out)["metrics"], {"score": 2, "n": 4})
            rc, out, err = _run_cli(ws, "run", "--metrics-json", "out.json", "--json", "--",
                                    sys.executable, "-c", "print('CNS_METRIC: n=3')")
            self.assertEqual(rc, 0, err)
            self.assertIn("stale", err)
            self.assertEqual(json.loads(out)["metrics"], {"n": 3})

    def test_repeats_and_unsuccessful_executions_are_not_distinct_attempts(self):
        truth = {"project": {"primary_metric": "err:lower"}}
        runs = [dict(run_id=str(i), hyp_id="H01", method_id="m", status="active", verdict="good",
                     metrics={"err": i}) for i in range(5)]
        runs += [dict(runs[0], run_id="crash", exit_code=1, metrics={"err": -1})]
        self.assertFalse(cns_lab._detect_plateau(truth, runs)[0])
        self.assertEqual(cns_lab._compute_key_frontier(truth, runs)[0]["run_id"], "0")
        for i in range(3):
            runs.append(dict(runs[1], method_id=f"m{i}", run_id=f"try{i}"))
        self.assertTrue(cns_lab._detect_plateau(truth, runs)[0])

    def test_only_completed_bad_steps_trigger_consecutive_failures(self):
        hyps = [dict(id="a", kind="stepwise"), dict(id="b", parent="a", kind="stepwise")]
        bad = dict(status="active", verdict="bad", exit_code=0)
        for step in [bad, dict(bad, exit_code=2), dict(bad, verdict="pending"),
                     dict(bad, status="running"), dict(bad, verdict="engineer")]:
            flagged, _, _ = cns_lab._compute_over_patched_for_node(
                hyps, {"a": [bad], "b": [step]}, parent_id="b", kind="stepwise",
                delta_modules=0, delta_losses=0, total_losses=1, max_losses=3)
            self.assertEqual(flagged, step == bad)

    def test_scientific_warnings_belong_to_the_affected_track(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)

            def call(*args: str) -> str:
                rc, out, err = _run_cli(ws, *args)
                self.assertEqual(rc, 0, err)
                return out

            call("init", "--primary-metric", "acc:higher")
            call("hyp", "add", "--track", "alpha", "--title", "add_gate", "--total-losses", "4",
                 "--limitation", "l", "--plain", "a", "--prediction", "p", "--falsify", "f")
            call("track", "zeta", "--note", "An independent question")
            for method, score in enumerate(("0.8", "0.7", "0.6", "0.5")):
                call("register", "method", "--id", f"m{method}")
                call("record", "--hyp", "H01", "--method", f"m{method}", "--tier", "L1",
                     "--verdict", "good", "--metric", f"acc={score}")
            page = (ws / ".cns/NOW.md").read_text(encoding="utf-8")
            affected, other = page.split("### alpha")[1].split("### zeta")
            for warning in ("OVER-PATCHED", "PLATEAU DETECTED"):
                self.assertIn(warning, affected)
                self.assertNotIn(warning, other)
                self.assertNotIn(warning, call("status", "--track", "zeta"))
            self.assertIn("H01", affected)
            self.assertIn("L1", affected)
            self.assertIn("same claim", affected)
            self.assertIn("wildcard", affected.lower())
            st = json.loads(call("status", "--track", "alpha", "--json"))
            self.assertEqual(st["over_patched_alerts"], ["H01"])
            signal = st["comparison_groups"][0]["plateau"]["message"]
            self.assertIn("same claim", signal)
            self.assertIn("wildcard", signal.lower())
            for run in st["recent_runs"]:
                self.assertIn(run["run_id"], signal)

    def test_a_proxy_or_another_track_cannot_create_a_plateau(self) -> None:
        truth = {"project": {"primary_metric": "acc:higher"}}

        def row(i: int, **changes: str) -> dict:
            r = dict(run_id=str(i), tier="L1", data_id="set", eval_hash="v1", verdict="good",
                     status="active", metrics={"acc": 1 / i})
            return {**r, **changes}

        # Legacy rows have no track field. Interleaving work must not count as failed attempts.
        runs = [row(1), row(2, track="cost"), row(3, tier="L0"), row(4, data_id="new"), row(5, eval_hash="v2")]
        report = cns_lab._progress(truth, runs)
        self.assertEqual(len(report["comparison_groups"]), 5)
        self.assertFalse(any(g["plateau"]["detected"] for g in report["comparison_groups"]))
        self.assertIsNone(cns_lab._pick_best_ref_run(runs[1:], runs[0]))
        self.assertEqual(cns_lab._pick_best_ref_run(runs, row(9, track="main")), runs[0])
        runs.extend(row(i, track="cost") for i in (6, 7, 8))
        groups = cns_lab._progress(truth, runs)["comparison_groups"]
        self.assertEqual([g["track"] for g in groups if g["plateau"]["detected"]], ["cost"])
        self.assertEqual(next(g for g in groups if g["track"] == "cost")["frontier"][0]["run_id"], "2")

    def test_init_phase_anchors_backslashes_and_clean_uninstall(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "proj"
            ws.mkdir()
            (ws / "AGENTS.md").write_text("# Existing Repo Rules\nKeep tests green.\n", encoding="utf-8")

            # Include LaTeX backslashes (\nabla, \alpha, \1) and Windows-style path to guard against re.sub bugs (C1)
            thesis = r"Minimize \nabla_\theta \alpha_1 loss without \1 backreference crashes on D:\datasets\new"
            rc, out, err = _run_cli(
                ws,
                "init",
                "--name",
                "custom-demo",
                "--thesis",
                thesis,
                "--phase",
                "Stage 1: Premise A",
                "--phase-exit",
                "Premise A holds with positive probe correlation",
                "--non-goal",
                "Do not tune classifier head hyperparameters in Stage 1",
                "--roadmap",
                "Stage 1: Premise A, Stage 2: Mechanism B, Stage 3: Full Validation",
                "--primary-metric",
                "acc:higher",
                "--max-losses",
                "2",
                "--wandb-mode",
                "online",
                "--wandb-project",
                "demo-wandb",
            )
            self.assertEqual(rc, 0, err)
            self.assertIn("Initialized CNS research workspace", out)

            # Re-running init without --name/--max-losses must NOT clobber custom values (M6)
            rc, _, err = _run_cli(ws, "init", "--wandb-entity", "lab-team")
            self.assertEqual(rc, 0, err)
            truth = json.loads((ws / ".cns" / "TRUTH_MAP.json").read_text(encoding="utf-8"))
            self.assertEqual(truth["project"]["name"], "custom-demo")
            self.assertEqual(truth["policy"]["max_custom_losses"], 2)
            self.assertEqual(truth["wandb"]["entity"], "lab-team")

            # Preserves pre-existing AGENTS.md content while adding managed block & bridges (incl. HARNESS_NOTES.md)
            agents_txt = (ws / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("Keep tests green.", agents_txt)
            self.assertIn("HARNESS_NOTES.md", agents_txt)
            self.assertIn("North Star Thesis", agents_txt)
            self.assertIn("@AGENTS.md", (ws / "CLAUDE.md").read_text(encoding="utf-8"))
            self.assertIn("@./AGENTS.md", (ws / "GEMINI.md").read_text(encoding="utf-8"))

            now_txt = (ws / ".cns" / "NOW.md").read_text(encoding="utf-8")
            self.assertIn(r"\nabla_\theta", now_txt)
            self.assertIn(r"D:\datasets\new", now_txt)

            # Typo in `phase --activate` must fail cleanly without marking Stage 1 done (M5)
            rc, _, err = _run_cli(ws, "phase", "--activate", "Stage 2", "--phase-exit", "oops")
            self.assertNotEqual(rc, 0)
            self.assertIn("not found", err)
            truth_after_typo = json.loads((ws / ".cns" / "TRUTH_MAP.json").read_text(encoding="utf-8"))
            self.assertEqual(truth_after_typo["project"]["roadmap"][0]["status"], "active")

            # Valid phase transition preserves manual NOW.md section AND syncs KNOWLEDGE.md header (M5)
            (ws / ".cns" / "NOW.md").write_text(
                now_txt + "\n- **Custom manual note**: keep me intact.\n",
                encoding="utf-8",
            )
            rc, out, err = _run_cli(
                ws,
                "phase",
                "--activate",
                "Stage 2: Mechanism B",
                "--phase-exit",
                "Mechanism B improves OOD accuracy over baseline",
                "--reason",
                "Stage 1 premise A confirmed",
            )
            self.assertEqual(rc, 0, err)
            now_after = (ws / ".cns" / "NOW.md").read_text(encoding="utf-8")
            self.assertIn("Stage 1: Premise A[done] -> Stage 2: Mechanism B[active]", now_after)
            self.assertIn("keep me intact", now_after)
            kn_after = (ws / ".cns" / "KNOWLEDGE.md").read_text(encoding="utf-8")
            self.assertIn("> Current Phase Focus: Stage 2: Mechanism B", kn_after)

            # Running init inside a child directory must NOT hijack the parent .cns/ (M6)
            sub_dir = ws / "sub_project"
            sub_dir.mkdir()
            rc, _, err = _run_cli(sub_dir, "init", "--name", "child-proj")
            self.assertEqual(rc, 0, err)
            self.assertTrue((sub_dir / ".cns" / "TRUTH_MAP.json").is_file())
            parent_truth = json.loads((ws / ".cns" / "TRUTH_MAP.json").read_text(encoding="utf-8"))
            self.assertEqual(parent_truth["project"]["name"], "custom-demo")

            # Cleanly uninstall managed anchor blocks without damaging pre-existing rules
            rc, _, err = _run_cli(ws, "init", "--uninstall-anchors")
            self.assertEqual(rc, 0, err)
            self.assertIn("Keep tests green.", (ws / "AGENTS.md").read_text(encoding="utf-8"))
            self.assertNotIn(cns_lab.ANCHOR_START, (ws / "AGENTS.md").read_text(encoding="utf-8"))
            self.assertFalse((ws / "CLAUDE.md").exists())
            self.assertFalse((ws / "GEMINI.md").exists())

    def test_adopt_messy_brownfield_repo_overlay_rgignore_anchors_and_safe_tidy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "messy_lab"
            ws.mkdir()
            (ws / "train.py").write_text("print('canonical')\n", encoding="utf-8")
            (ws / "src").mkdir()
            (ws / "src" / "train.py").write_text("print('subdir canonical')\n", encoding="utf-8")
            (ws / "train_v2_final.py").write_text("print('stale')\n", encoding="utf-8")
            (ws / "train_old.py").write_text("print('older')\n", encoding="utf-8")
            (ws / "model_test.py").write_text("print('unit test')\n", encoding="utf-8")
            (ws / "CHANGELOG.md").write_text("# Changelog\n", encoding="utf-8")
            (ws / "config.yaml").write_text("lr: 0.001\n", encoding="utf-8")
            (ws / ".old_cache").mkdir()
            (ws / ".old_cache" / "junk.txt").write_text("junk\n", encoding="utf-8")
            (ws / "eval_metrics.py").write_text("print('eval')\n", encoding="utf-8")
            (ws / "data").mkdir()
            (ws / "data" / "bench.parquet").write_bytes(b"fake")
            (ws / "results_best.csv").write_text("acc\n0.99\n", encoding="utf-8")
            (ws / "results_old.csv").write_text("acc\n0.70\n", encoding="utf-8")

            # Read-only archaeological scan: must NOT false-positive CHANGELOG.md or model_test.py (M7)
            rc, out, err = _run_cli(ws, "adopt", "--json")
            self.assertEqual(rc, 0, err)
            scan = json.loads(out)["scan"]
            self.assertIn("eval_metrics.py", scan["eval_candidates"])
            self.assertIn("results_best.csv", scan["unverified_result_orphans"])
            self.assertNotIn("CHANGELOG.md", scan["unverified_result_orphans"])
            self.assertNotIn("model_test.py", scan["suspected_stale_variants"])
            self.assertIn("config.yaml", scan["notebooks_and_configs"])
            self.assertIn("train_v2_final.py", scan["suspected_stale_variants"])
            self.assertFalse((ws / ".cns").exists())

            # Overlay mode: quarantine root files + dotdir, verify leading `/` anchor in .rgignore (M1)
            rc, _, err = _run_cli(
                ws,
                "adopt",
                "--apply",
                "--name",
                "messy-custom",
                "--thesis",
                "Clean up baseline and improve robustness",
                "--phase",
                "Baseline anchor",
                "--quarantine",
                "train_v2_final.py",
                "train_old.py",
                "results_old.csv",
                ".old_cache",
            )
            self.assertEqual(rc, 0, err)
            self.assertTrue((ws / "train_v2_final.py").is_file())
            rg_txt = (ws / ".rgignore").read_text(encoding="utf-8")
            self.assertIn("/train_v2_final.py", rg_txt)
            self.assertIn("/.old_cache/", rg_txt)

            # Freeze eval_metrics.py and even if accidentally quarantined, --tidy must NOT move frozen paths (M7)
            self.assertEqual(_run_cli(ws, "freeze", "eval_metrics.py")[0], 0)
            self.assertEqual(_run_cli(ws, "register", "quarantine", "eval_metrics.py", "--reason", "accidental")[0], 0)

            rc, out, err = _run_cli(ws, "adopt", "--apply", "--tidy", "--json")
            self.assertEqual(rc, 0, err)
            applied = json.loads(out)["applied"]
            self.assertFalse((ws / "train_v2_final.py").exists())
            self.assertTrue((ws / "eval_metrics.py").is_file())  # protected!
            self.assertTrue(any("eval_metrics.py" in s for s in applied["skipped_tidy"]))
            # Custom project name preserved across second adopt call (M6)
            self.assertEqual(
                json.loads((ws / ".cns" / "TRUTH_MAP.json").read_text(encoding="utf-8"))["project"]["name"],
                "messy-custom",
            )
            self.assertIn("/_archive/", (ws / ".rgignore").read_text(encoding="utf-8"))
            self.assertEqual(len(list((ws / "_archive").rglob("ARCHIVE_MAP.json"))), 1)

    def test_guards_duplicate_external_data_quarantined_cmd_verdict_and_verify(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            ws = base / "exp"
            ext_data = base / "shared_data" / "bench_v1"
            ws.mkdir()
            ext_data.mkdir(parents=True)

            (ws / "eval.py").write_text("score = 1.0\n", encoding="utf-8")
            (ws / "train_old.py").write_text("print('CNS_METRIC: acc=0.1')\n", encoding="utf-8")
            # Include a non-anchored print string that should NOT false-match CNS_METRIC (m3)
            (ws / "train.py").write_text(
                "print(\"debug: print('CNS_METRIC: acc=999')\")\n"
                "print('CNS_METRIC: acc=0.845 loss=0.312')\n",
                encoding="utf-8",
            )

            self.assertEqual(_run_cli(ws, "init", "--primary-metric", "acc:higher")[0], 0)

            # External dataset deduplication normalizes trailing slash / relative '..' AND source URL (M10)
            rc, out, _ = _run_cli(ws, "register", "dataset", "--id", "ext_v1", "--path", str(ext_data) + "/", "--source", "hf://org/ds")
            self.assertEqual(rc, 0)
            rc, out, _ = _run_cli(ws, "register", "dataset", "--id", "ext_dup_path", "--path", "../shared_data/bench_v1")
            self.assertEqual(rc, 0)
            self.assertIn("DUPLICATE PATH WARNING", out)
            rc, out, _ = _run_cli(ws, "register", "dataset", "--id", "ext_dup_src", "--path", str(base / "other"), "--source", "hf://org/ds")
            self.assertEqual(rc, 0)
            self.assertIn("DUPLICATE SOURCE WARNING", out)

            self.assertEqual(
                _run_cli(ws, "register", "method", "--id", "base", "--cmd", "python train.py", "--files", "train.py", "--status", "baseline")[0],
                0,
            )
            self.assertEqual(
                _run_cli(ws, "register", "eval", "--id", "std_eval", "--cmd", "python eval.py", "--files", "eval.py", "--freeze")[0],
                0,
            )
            self.assertEqual(_run_cli(ws, "register", "quarantine", "train_old.py", "--reason", "obsolete")[0], 0)

            # Direct quarantined script in cmd_parts MUST be blocked (M8)
            rc, _, err = _run_cli(ws, "run", "--quiet", "--", sys.executable, "train_old.py")
            self.assertNotEqual(rc, 0)
            self.assertIn("BLOCKED", err)

            # Real streaming run defaults to `pending` then graded via `verdict` (C2, M8, m3)
            rc, out, err = _run_cli(
                ws,
                "run",
                "--quiet",
                "--method",
                "base",
                "--data",
                "ext_v1",
                "--tier",
                "L1",
                "--json",
                "--",
                sys.executable,
                "train.py",
            )
            self.assertEqual(rc, 0, err)
            manifest = json.loads(out)
            run_id = manifest["run_id"]
            self.assertEqual(manifest["metrics"]["acc"], 0.845)  # ignored non-anchored 999
            self.assertEqual(manifest["verdict"], "pending")

            # Grade the run using `verdict` subcommand and check manifest + ledger + NOW.md stay synced (C2)
            rc, out, err = _run_cli(
                ws,
                "verdict",
                "--run-id",
                run_id,
                "--verdict",
                "good",
                "--wandb-url",
                "https://wandb.ai/demo/run/1",
                "--notes",
                "clean baseline",
            )
            self.assertEqual(rc, 0, err)
            updated_manifest = json.loads((ws / ".cns" / "runs" / run_id / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(updated_manifest["verdict"], "good")
            self.assertEqual(updated_manifest["wandb_url"], "https://wandb.ai/demo/run/1")

            # NaN metric safely stored as string (valid JSON, no allow_nan violation) (m3)
            rc, _, err = _run_cli(ws, "record", "--method", "base", "--data", "ext_v1", "--metric", "loss=nan", "--verdict", "bad")
            self.assertEqual(rc, 0, err)

            # Missing explicit --log fails loudly instead of silently recording fake path (M8)
            rc, _, err = _run_cli(ws, "record", "--method", "base", "--data", "ext_v1", "--log", "no_such.log")
            self.assertNotEqual(rc, 0)
            self.assertIn("not found", err)

            # Tampering with frozen eval.py blocks subsequent runs AND fails verify
            (ws / "eval.py").write_text("score = 999.0\n", encoding="utf-8")
            rc, _, err = _run_cli(ws, "record", "--method", "base", "--data", "ext_v1", "--metric", "acc=0.9")
            self.assertNotEqual(rc, 0)
            self.assertIn("Frozen evaluation integrity check failed", err)
            self.assertNotEqual(_run_cli(ws, "verify")[0], 0)

    def test_concurrent_run_id_allocation_and_over_patched_and_figure_handshake(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "sci"
            ws.mkdir()
            subprocess.run(["git", "init"], cwd=str(ws), capture_output=True, check=False)
            (ws / "eval.py").write_text("x = 1\n", encoding="utf-8")
            (ws / "data_main").mkdir()

            self.assertEqual(
                _run_cli(
                    ws,
                    "init",
                    "--name",
                    "sci-demo",
                    "--thesis",
                    "Eliminate representation collapse with one direct geometric constraint",
                    "--phase",
                    "Stage 1: mechanism discovery",
                    "--primary-metric",
                    "f1:higher",
                    "--max-losses",
                    "3",
                )[0],
                0,
            )
            self.assertEqual(_run_cli(ws, "freeze", "eval.py")[0], 0)
            self.assertEqual(_run_cli(ws, "register", "dataset", "--id", "d1", "--path", "data_main", "--source", "local")[0], 0)

            # Standard acronym CLIP should NOT trigger buzzword warning (m5)
            rc, out, err = _run_cli(
                ws,
                "hyp",
                "add",
                "--title",
                "replace_CLIP_aux_losses_with_variance_floor",
                "--kind",
                "wildcard",
                "--limitation",
                "Effective rank drops 70% after epoch 20 on hard slice",
                "--plain",
                "Features collapse onto a narrow line during training. We enforce a direct minimum spread across feature axes instead of extra regularizers.",
                "--delta-modules",
                "0",
                "--delta-losses",
                "-2",
                "--total-losses",
                "1",
                "--prediction",
                "Effective rank stays above 60% of dim",
                "--falsify",
                "Rank still collapses",
                "--json",
            )
            self.assertEqual(rc, 0, err)
            res_h1 = json.loads(out)
            self.assertEqual(res_h1["clarity_warnings"], [])
            self.assertFalse(res_h1["hypothesis"]["over_patched"])

            # Pre-planning stepwise H02 -> H03 before running should NOT falsely trigger OVER-PATCHED (M11)
            rc, out, err = _run_cli(
                ws,
                "hyp",
                "add",
                "--title",
                "step_a_probe",
                "--parent",
                "H01",
                "--kind",
                "stepwise",
                "--limitation",
                "Need to verify A",
                "--plain",
                "Check premise A first.",
                "--delta-losses",
                "1",
                "--prediction",
                "A moves",
                "--falsify",
                "A flat",
                "--json",
            )
            self.assertEqual(rc, 0, err)
            h2 = json.loads(out)["hypothesis"]
            # Inferred total_losses = parent(1) + delta(1) = 2 (M11)
            self.assertEqual(h2["complexity"]["total_losses"], 2)
            self.assertFalse(h2["over_patched"])

            # Over-patched + buzzword-heavy hypothesis triggers BOTH clarity warning and circuit breaker
            rc, out, err = _run_cli(
                ws,
                "hyp",
                "add",
                "--title",
                "Adaptive Hierarchical Synergistic AHSAF Framework",
                "--kind",
                "stepwise",
                "--parent",
                "H02",
                "--limitation",
                "Tiny residual gap",
                "--plain",
                "Add three more losses on top.",
                "--delta-modules",
                "3",
                "--delta-losses",
                "2",
                "--prediction",
                "Loss slightly lower",
                "--falsify",
                "No gain",
                "--json",
            )
            self.assertEqual(rc, 0, err)
            res_h3 = json.loads(out)
            self.assertTrue(res_h3["clarity_warnings"])
            self.assertTrue(res_h3["hypothesis"]["over_patched"])
            # Inferred total_losses = 2 + 2 = 4 > 3 (M11)
            self.assertEqual(res_h3["hypothesis"]["complexity"]["total_losses"], 4)

            # Concurrent atomic run_id allocation produces distinct IDs with zero overwrite (M2)
            allocated: list[str] = []
            lock = threading.Lock()

            def _alloc() -> None:
                with cns_lab._workspace_lock(ws):
                    rid, _rdir = cns_lab._allocate_run_id_and_dir(ws)
                    with lock:
                        allocated.append(rid)

            threads = [threading.Thread(target=_alloc) for _ in range(6)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
            self.assertEqual(len(set(allocated)), 6)

            self.assertEqual(_run_cli(ws, "register", "method", "--id", "m_h01")[0], 0)
            # Record real L2 run including a metric named `tier` to verify CSV column collision guard (M4)
            rc, out, err = _run_cli(
                ws,
                "record",
                "--hyp",
                "H01",
                "--method",
                "m_h01",
                "--data",
                "d1",
                "--tier",
                "L2",
                "--verdict",
                "good",
                "--metric",
                "f1=0.892",
                "--metric",
                "tier=99",
                "--json",
            )
            self.assertEqual(rc, 0, err)
            run_id = json.loads(out)["run_id"]

            self.assertEqual(
                _run_cli(ws, "hyp", "update", "--id", "H01", "--status", "champion", "--verdict", "good", "--note", "Clean win on hard slice")[0],
                0,
            )
            self.assertEqual(
                _run_cli(ws, "lesson", "--kind", "confirmed", "--hyp", "H01", "--evidence", run_id, "--summary", "Variance floor prevents rank collapse")[0],
                0,
            )
            self.assertEqual(
                _run_cli(ws, "lesson", "--kind", "harness", "--summary", "Set NCCL_P2P_DISABLE=1 on dual-PCIe node")[0],
                0,
            )

            # `where all` covers all buckets, `where champion` matches strictly on status (m4)
            rc, w_all, _ = _run_cli(ws, "where", "all", "--json")
            self.assertEqual(rc, 0)
            self.assertEqual(len(json.loads(w_all)["hypotheses"]), 3)
            rc, w_champ, _ = _run_cli(ws, "where", "champion", "--json")
            self.assertEqual(rc, 0)
            self.assertEqual([h["id"] for h in json.loads(w_champ)["hypotheses"]], ["H01"])

            # Lineage displays notes + limitation + prediction + thesis (M9)
            rc, lin_out, err = _run_cli(ws, "lineage")
            self.assertEqual(rc, 0, err)
            self.assertIn("Clean win on hard slice", lin_out)
            self.assertIn("Effective rank stays above 60%", lin_out)

            # Export verified figure handoff + verify compatibility with cns_figure_kit.verify_source_data_index (M4)
            rc, exp_out, err = _run_cli(ws, "export-figure", "--tier", "L2", "--verdict", "good", "--out", "figures_handoff")
            self.assertEqual(rc, 0, err)
            csv_file = ws / "figures_handoff" / "Source_Data" / "experiment_summary.csv"
            with csv_file.open("r", encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["tier"], "L2")
            self.assertEqual(rows[0]["metric_tier"], "99")  # collision safely prefixed!
            self.assertEqual(rows[0]["f1"], "0.892")
            self.assertIn("Features collapse onto a narrow line", (ws / "figures_handoff" / "PROVENANCE.md").read_text(encoding="utf-8"))

            sys.path.insert(0, str(FIG_SCRIPT_DIR))
            try:
                import cns_figure_kit  # type: ignore

                cns_figure_kit.verify_source_data_index(ws / "figures_handoff")
            except ImportError:
                pass  # matplotlib optional in minimal stdlib-only env

            # Archiving a run via `verdict --status archived` removes it from default query/export (C2)
            rc, _, err = _run_cli(ws, "verdict", "--run-id", run_id, "--status", "archived")
            self.assertEqual(rc, 0, err)
            rc, q_out, _ = _run_cli(ws, "query", "--json")
            self.assertEqual(json.loads(q_out), [])

            # Un-archive and verify manifest/metrics tamper detection (M3)
            self.assertEqual(_run_cli(ws, "verdict", "--run-id", run_id, "--status", "active")[0], 0)
            met_path = ws / ".cns" / "runs" / run_id / "metrics.json"
            met_path.write_text('{"f1": 0.999}\n', encoding="utf-8")
            rc, v_out, _ = _run_cli(ws, "verify")
            self.assertNotEqual(rc, 0)
            self.assertIn("metric mismatch", v_out)
            rc, _, exp_err = _run_cli(ws, "export-figure", "--out", "figures_bad")
            self.assertNotEqual(rc, 0)
            self.assertIn("BLOCKED", exp_err)

    def test_scaffold_uv_async_start_timeout_attach_gc_compare_and_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "modern_lab"
            ws.mkdir()
            subprocess.run(["git", "init"], cwd=str(ws), capture_output=True, check=False)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(ws), capture_output=True, check=False)
            subprocess.run(["git", "config", "user.name", "Tester"], cwd=str(ws), capture_output=True, check=False)

            rc, out, err = _run_cli(
                ws,
                "init",
                "--scaffold",
                "--thesis",
                "Test clean scaffold, uv default, async snapshots, timeout, gc, compare, guard",
                "--phase",
                "Stage 1",
                "--primary-metric",
                "acc:higher",
            )
            self.assertEqual(rc, 0, err)
            for dname in ("src", "base_src", "eval", "configs", "data", "outputs", "scratch", "_archive"):
                self.assertTrue((ws / dname).is_dir(), f"Missing scaffold dir: {dname}")
            gi_txt = (ws / ".gitignore").read_text(encoding="utf-8")
            self.assertIn(".cns/", gi_txt)
            self.assertIn("scratch/", gi_txt)

            # Default env_cmd is uv run python; can override via register env
            truth = json.loads((ws / ".cns" / "TRUTH_MAP.json").read_text(encoding="utf-8"))
            self.assertEqual(truth["project"]["env_cmd"], "uv run python")
            self.assertEqual(_run_cli(ws, "register", "env", "--cmd", "conda run -n ml python")[0], 0)
            self.assertIn("conda run -n ml python", (ws / ".cns" / "NOW.md").read_text(encoding="utf-8"))

            # Commit baseline code + freeze eval/score.py
            (ws / "eval" / "score.py").write_text("SCORE = 1\n", encoding="utf-8")
            (ws / "src" / "train.py").write_text("MODE = 'v1'\n", encoding="utf-8")
            subprocess.run(["git", "add", "eval/score.py", "src/train.py"], cwd=str(ws), capture_output=True, check=False)
            subprocess.run(["git", "commit", "-m", "baseline"], cwd=str(ws), capture_output=True, check=False)
            self.assertEqual(_run_cli(ws, "freeze", "eval/score.py")[0], 0)

            # Guard blocks frozen eval edit (exit 2) and allows src/ edit (exit 0)
            self.assertEqual(_run_cli(ws, "guard", "--pre-edit", "eval/score.py")[0], 2)
            self.assertEqual(_run_cli(ws, "guard", "--pre-edit", "src/train.py")[0], 0)

            # Baseline run + async `start` capturing launch-time patch before subsequent edits
            self.assertEqual(_run_cli(ws, "register", "method", "--id", "base", "--status", "baseline")[0], 0)
            rc, b_out, err = _run_cli(ws, "record", "--method", "base", "--tier", "L1", "--verdict", "good", "--duration", "100", "--metric", "acc=0.80", "--json")
            self.assertEqual(rc, 0, err)
            base_rid = json.loads(b_out)["run_id"]

            (ws / "src" / "train.py").write_text("MODE = 'v2_at_launch'\n", encoding="utf-8")
            (ws / "scratch" / "probe_once.py").write_text("print('probe')\n", encoding="utf-8")
            self.assertEqual(_run_cli(ws, "register", "method", "--id", "m2")[0], 0)
            async_log = ws / "outputs" / "async.log"
            async_log.write_text("epoch 1\nCNS_METRIC: acc=0.86\n", encoding="utf-8")

            rc, s_out, err = _run_cli(
                ws,
                "start",
                "--method",
                "m2",
                "--tier",
                "L1",
                "--gpu",
                "0,1",
                "--pid",
                "999999",
                "--log",
                "outputs/async.log",
                "--attach",
                "scratch/probe_once.py",
                "--json",
            )
            self.assertEqual(rc, 0, err)
            s_manifest = json.loads(s_out)
            async_rid = s_manifest["run_id"]
            self.assertEqual(s_manifest["status"], "running")
            self.assertTrue((ws / ".cns" / "runs" / async_rid / "attached" / "probe_once.py").is_file())

            # Mutate src/train.py AFTER launch — launch-time code.patch must remain untouched!
            (ws / "src" / "train.py").write_text("MODE = 'v3_edited_later'\n", encoding="utf-8")
            patch_txt = (ws / ".cns" / "runs" / async_rid / "code.patch").read_text(encoding="utf-8")
            self.assertIn("v2_at_launch", patch_txt)
            self.assertNotIn("v3_edited_later", patch_txt)

            # Status reports exited async job needing verdict
            rc, st_out, _ = _run_cli(ws, "status", "--json")
            self.assertEqual(rc, 0)
            st_data = json.loads(st_out)
            self.assertEqual(len(st_data["running_jobs"]), 1)
            self.assertIn("EXITED", st_data["running_jobs"][0]["state"])

            # Finalize async run via `verdict` (auto-reads recorded log CNS_METRIC + transitions to active)
            rc, v_out, err = _run_cli(ws, "verdict", "--run-id", async_rid, "--verdict", "good", "--duration", "120", "--json")
            self.assertEqual(rc, 0, err)
            v_data = json.loads(v_out)
            self.assertEqual(v_data["status"], "active")
            self.assertEqual(v_data["metrics"]["acc"], 0.86)

            # Attempting to overwrite finalized metrics without --update-metrics is blocked
            rc, _, err = _run_cli(ws, "verdict", "--run-id", async_rid, "--metric", "acc=0.99")
            self.assertNotEqual(rc, 0)
            self.assertIn("BLOCKED", err)

            # Compare candidate vs baseline shows metric delta (+0.06), runtime ratio (1.2x), and patch preview
            rc, cmp_out, err = _run_cli(ws, "compare", async_rid, "--against", base_rid, "--json")
            self.assertEqual(rc, 0, err)
            cmp_data = json.loads(cmp_out)
            self.assertTrue(cmp_data["same_eval_hash"])
            self.assertAlmostEqual(cmp_data["metric_deltas"]["acc"]["delta"], 0.06, places=5)
            self.assertAlmostEqual(cmp_data["duration_sec"]["ratio"], 1.2, places=3)
            self.assertIn("v2_at_launch", cmp_data["candidate_patch_preview"])

            # Quiet-by-default run + hard --timeout kills hung job cleanly with exit 124 and [TIMEOUT]
            rc, t_out, err = _run_cli(
                ws,
                "run",
                "--timeout",
                "0.5",
                "--",
                sys.executable,
                "-c",
                "import time; print('working...', flush=True); time.sleep(5)",
            )
            self.assertEqual(rc, 124)
            self.assertIn("TIMEOUT", t_out)
            timeout = json.loads(_run_cli(ws, "query", "--limit", "1", "--json")[1])[0]
            self.assertEqual((timeout["exit_code"], timeout["verdict"]), (124, "pending"))

            # Scratch hygiene alert (>5 files) + `gc` archives cleanly into _archive/scratch_*/
            for i in range(6):
                (ws / "scratch" / f"tmp_{i}.py").write_text(f"x = {i}\n", encoding="utf-8")
            self.assertEqual(_run_cli(ws, "render")[0], 0)
            self.assertIn("Scratch Hygiene", _run_cli(ws, "status")[1])
            self.assertNotIn("Scratch Hygiene", (ws / ".cns" / "NOW.md").read_text(encoding="utf-8"))
            rc, gc_dry, _ = _run_cli(ws, "gc", "--dry-run", "--json")
            self.assertEqual(rc, 0)
            self.assertGreaterEqual(len(json.loads(gc_dry)["would_archive"]), 6)
            rc, gc_out, err = _run_cli(ws, "gc", "--json")
            self.assertEqual(rc, 0, err)
            self.assertEqual(cns_lab._count_scratch_files(ws), [])
            self.assertIn("/_archive/", (ws / ".rgignore").read_text(encoding="utf-8"))
            # Second gc on empty scratch/ still emits valid JSON
            rc, gc_empty, err = _run_cli(ws, "gc", "--json")
            self.assertEqual(rc, 0, err)
            self.assertEqual(json.loads(gc_empty)["archived_count"], 0)

    def test_ux_regression_fixes_worktree_compare_commits_merge_register_and_gpu_env(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            ws = base / "repo"
            ws.mkdir()
            subprocess.run(["git", "init"], cwd=str(ws), capture_output=True, check=False)
            subprocess.run(["git", "config", "user.email", "t@example.com"], cwd=str(ws), capture_output=True, check=False)
            subprocess.run(["git", "config", "user.name", "Tester"], cwd=str(ws), capture_output=True, check=False)
            (ws / "src.py").write_text("VAL = 1\n", encoding="utf-8")
            (ws / "eval.py").write_text("E = 1\n", encoding="utf-8")
            subprocess.run(["git", "add", "src.py", "eval.py"], cwd=str(ws), capture_output=True, check=False)
            subprocess.run(["git", "commit", "-m", "init"], cwd=str(ws), capture_output=True, check=False)

            # 1. Non-scaffold adopt --apply protects .cns/ via .git/info/exclude (zero git status pollution) and does NOT force uv
            rc, _, err = _run_cli(ws, "adopt", "--apply", "--thesis", "Test UX fixes", "--primary-metric", "acc:higher")
            self.assertEqual(rc, 0, err)
            self.assertIn(".cns/", (ws / ".git" / "info" / "exclude").read_text(encoding="utf-8"))
            truth = json.loads((ws / ".cns" / "TRUTH_MAP.json").read_text(encoding="utf-8"))
            self.assertNotEqual(truth["project"]["env_cmd"], "uv run python")

            # 2. `phase --activate` works cleanly even when roadmap starts empty
            rc, out, err = _run_cli(ws, "phase", "--activate", "Stage 1: Verify A")
            self.assertEqual(rc, 0, err)
            self.assertIn("Stage 1: Verify A", out)

            # 3. `register method` promotion merges instead of wiping cmd/files
            self.assertEqual(
                _run_cli(ws, "register", "method", "--id", "m1", "--cmd", "python src.py", "--files", "src.py", "--status", "baseline")[0],
                0,
            )
            self.assertEqual(_run_cli(ws, "register", "method", "--id", "m1", "--status", "champion")[0], 0)
            m1 = json.loads((ws / ".cns" / "TRUTH_MAP.json").read_text(encoding="utf-8"))["methods"]["m1"]
            self.assertEqual(m1["status"], "champion")
            self.assertEqual(m1["cmd"], "python src.py")
            self.assertEqual(m1["files"], ["src.py"])

            # 4. Signed module subtraction (+2 -> -2 -> +2 = net 2) must NOT falsely trigger OVER-PATCHED,
            #    and decimals/abbreviations (0.85, e.g.) must NOT falsely trigger >4 sentence warnings
            rc, h1_out, err = _run_cli(
                ws, "hyp", "add", "--title", "h1_add", "--limitation", "gap",
                "--plain", "Accuracy drops to 0.72 (e.g. class 4) at lr 1e-3. We change target scaling to 0.85. This fixes drift.",
                "--delta-modules", "2", "--prediction", "p", "--falsify", "f", "--json",
            )
            self.assertEqual(rc, 0, err)
            self.assertEqual(json.loads(h1_out)["clarity_warnings"], [])
            self.assertEqual(
                _run_cli(ws, "hyp", "add", "--title", "h2_sub", "--parent", "H01", "--limitation", "prune", "--plain", "Remove 2 modules.", "--delta-modules", "-2", "--prediction", "p", "--falsify", "f")[0],
                0,
            )
            rc, h3_out, err = _run_cli(
                ws, "hyp", "add", "--title", "h3_net2", "--parent", "H02", "--limitation", "net", "--plain", "Add 2 clean modules.", "--delta-modules", "2", "--prediction", "p", "--falsify", "f", "--json",
            )
            self.assertEqual(rc, 0, err)
            self.assertFalse(json.loads(h3_out)["hypothesis"]["over_patched"])

            # 5. `cmd_run` injects CUDA_VISIBLE_DEVICES from --gpu, parses leading ENV=VAL, and preserves run even if --metrics-json is missing
            rc, r_out, err = _run_cli(
                ws,
                "run",
                "--method",
                "m1",
                "--gpu",
                "2,3",
                "--metrics-json",
                "does_not_exist.json",
                "--json",
                "--",
                "MY_FLAG=hello",
                sys.executable,
                "-c",
                "import os; print('CNS_METRIC: acc=0.80 gpu_env=' + os.environ.get('CUDA_VISIBLE_DEVICES','') + ' flag=' + os.environ.get('MY_FLAG',''))",
            )
            self.assertEqual(rc, 0, err)
            self.assertIn("missing --metrics-json", err)
            base_run = json.loads(r_out)
            self.assertEqual(base_run["metrics"]["gpu_env"], "2,3")
            self.assertEqual(base_run["metrics"]["flag"], "hello")
            base_rid = base_run["run_id"]
            # Positional run_id works in `verdict`
            self.assertEqual(_run_cli(ws, "verdict", base_rid, "--verdict", "good")[0], 0)

            # 6. Linked `git worktree` shares main .cns/ automatically while snapshotting worktree branch + committed diff in `compare`
            wt = base / "wt_h02"
            wt_res = subprocess.run(["git", "worktree", "add", str(wt), "-b", "exp/h02"], cwd=str(ws), capture_output=True, text=True, check=False)
            self.assertEqual(wt_res.returncode, 0, wt_res.stderr)
            (wt / "src.py").write_text("VAL = 42  # committed in worktree\n", encoding="utf-8")
            subprocess.run(["git", "add", "src.py"], cwd=str(wt), capture_output=True, check=False)
            subprocess.run(["git", "commit", "-m", "worktree change"], cwd=str(wt), capture_output=True, check=False)
            wt_log = wt / "run.log"
            wt_log.write_text("CNS_METRIC: acc=0.88\n", encoding="utf-8")

            # Run `start` from inside wt without passing --root (uses cwd discovery)
            import os as _os

            old_cwd = _os.getcwd()
            try:
                _os.chdir(wt)
                out_buf, err_buf = io.StringIO(), io.StringIO()
                with redirect_stdout(out_buf), redirect_stderr(err_buf):
                    rc = cns_lab.main(["start", "--hyp", "H01", "--method", "m1", "--log", "run.log", "--json"])
                self.assertEqual(rc, 0, err_buf.getvalue())
                wt_manifest = json.loads(out_buf.getvalue())
                wt_rid = wt_manifest["run_id"]
                self.assertEqual(wt_manifest["git"]["branch"], "exp/h02")

                # `compare` on still-running async job parses live log AND shows git commit diff (ref..cand)!
                cmp_out, cmp_err = io.StringIO(), io.StringIO()
                with redirect_stdout(cmp_out), redirect_stderr(cmp_err):
                    rc = cns_lab.main(["compare", wt_rid, "--against", base_rid, "--json"])
                self.assertEqual(rc, 0, cmp_err.getvalue())
                cmp_data = json.loads(cmp_out.getvalue())
                self.assertTrue(cmp_data["live_log_parsed"])
                self.assertAlmostEqual(cmp_data["metric_deltas"]["acc"]["delta"], 0.08, places=5)
                self.assertIn("VAL = 42", cmp_data["commit_diff_preview"])

                # Finalize without explicit --duration -> auto-estimates duration_sec
                v_out, v_err = io.StringIO(), io.StringIO()
                with redirect_stdout(v_out), redirect_stderr(v_err):
                    rc = cns_lab.main(["verdict", wt_rid, "--verdict", "good", "--json"])
                self.assertEqual(rc, 0, v_err.getvalue())
                self.assertIsNotNone(json.loads(v_out.getvalue())["duration_sec"])
            finally:
                _os.chdir(old_cwd)
                subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=str(ws), capture_output=True, check=False)

            # 7. Exported figure CSV includes duration_sec column
            self.assertEqual(_run_cli(ws, "export-figure", "--runs", f"{base_rid},{wt_rid}", "--out", "fig_out")[0], 0)
            with (ws / "fig_out" / "Source_Data" / "experiment_summary.csv").open("r", encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), 2)
            self.assertIn("duration_sec", rows[0])
            self.assertTrue(rows[1]["duration_sec"])

    def test_bounded_snapshot_pool_eviction_restore_frontier_cap_plateau_and_cross_parents(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "rsi_pool"
            ws.mkdir()
            subprocess.run(["git", "init"], cwd=str(ws), capture_output=True, check=False)
            subprocess.run(["git", "config", "user.email", "t@example.com"], cwd=str(ws), capture_output=True, check=False)
            subprocess.run(["git", "config", "user.name", "Tester"], cwd=str(ws), capture_output=True, check=False)
            (ws / "model.py").write_text("VER = 'v0'\n", encoding="utf-8")
            subprocess.run(["git", "add", "model.py"], cwd=str(ws), capture_output=True, check=False)
            subprocess.run(["git", "commit", "-m", "v0"], cwd=str(ws), capture_output=True, check=False)

            # Cap pool at 3 snapshots and pass 4 key metrics -> Frontier MUST stay capped at <= 3
            rc, _, err = _run_cli(
                ws,
                "init",
                "--thesis",
                "Test bounded snapshot eviction, restore, frontier cap <= 3, plateau, and multi-parent cross",
                "--primary-metric",
                "acc:higher",
                "--key-metric",
                "ood:higher",
                "--key-metric",
                "lat:lower",
                "--key-metric",
                "extra1:higher",
                "--key-metric",
                "extra2:higher",
                "--max-snapshots",
                "3",
            )
            self.assertEqual(rc, 0, err)

            # Register H01, H02, and multi-parent cross H03 (--parent H01,H02) + killed dead branch H04
            self.assertEqual(_run_cli(ws, "hyp", "add", "--title", "h1_acc", "--limitation", "l", "--plain", "Boost acc.", "--prediction", "p", "--falsify", "f")[0], 0)
            self.assertEqual(_run_cli(ws, "hyp", "add", "--title", "h2_ood", "--limitation", "l", "--plain", "Boost ood.", "--prediction", "p", "--falsify", "f")[0], 0)
            rc, h3_out, err = _run_cli(
                ws, "hyp", "add", "--title", "h3_cross", "--kind", "cross", "--parent", "H01,H02",
                "--limitation", "combine", "--plain", "Combine H01 and H02 core ideas.", "--prediction", "p", "--falsify", "f", "--json",
            )
            self.assertEqual(rc, 0, err)
            self.assertEqual(json.loads(h3_out)["hypothesis"]["parents"], ["H01", "H02"])
            self.assertEqual(_run_cli(ws, "hyp", "add", "--title", "h4_dead", "--limitation", "dead", "--plain", "Dead branch detail text.", "--prediction", "p", "--falsify", "f")[0], 0)
            self.assertEqual(_run_cli(ws, "hyp", "update", "--id", "H04", "--status", "killed", "--verdict", "bad", "--note", "Dead root cause")[0], 0)

            def _commit_and_record(tag: str, hyp: str, verdict: str, acc: float, ood: float, lat: float) -> str:
                (ws / "model.py").write_text(f"VER = '{tag}'\n", encoding="utf-8")
                subprocess.run(["git", "add", "model.py"], cwd=str(ws), capture_output=True, check=False)
                subprocess.run(["git", "commit", "-m", tag], cwd=str(ws), capture_output=True, check=False)
                rc_r, out_r, err_r = _run_cli(
                    ws, "record", "--hyp", hyp, "--tier", "L1", "--verdict", verdict,
                    "--metric", f"acc={acc}", "--metric", f"ood={ood}", "--metric", f"lat={lat}",
                    "--metric", "extra1=1", "--metric", "extra2=2", "--json",
                )
                self.assertEqual(rc_r, 0, err_r)
                return json.loads(out_r)["run_id"]

            r_acc_best = _commit_and_record("v1_acc_champ", "H01", "good", 0.91, 0.70, 50.0)
            r_ood_best = _commit_and_record("v2_ood_hero", "H02", "good", 0.85, 0.88, 40.0)
            r_bad_worst = _commit_and_record("v3_bad_low", "H04", "bad", 0.50, 0.40, 99.0)
            r_eng_mid = _commit_and_record("v4_eng_mid", "H03", "engineer", 0.82, 0.75, 35.0)
            r_lat_best = _commit_and_record("v5_fast_good", "H03", "good", 0.87, 0.76, 12.0)

            # Pool capped at 3: r_bad_worst MUST be evicted while top frontier winners stay pinned!
            rc, st_out, _ = _run_cli(ws, "status", "--json")
            self.assertEqual(rc, 0)
            st = json.loads(st_out)
            self.assertEqual(st["active_snapshots"]["count"], 3)
            self.assertLessEqual(len(st["frontier"]), 3)
            # Last 4 runs did not beat r_acc_best (0.91) -> PLATEAU DETECTED!
            self.assertTrue(st["plateau"]["detected"])

            # Restoring top frontier run succeeds and exports its exact historical code; evicted run cleanly errors
            export_dir = ws / "scratch" / "ref_v1"
            rc, res_out, err = _run_cli(ws, "restore", r_acc_best, "--out", str(export_dir), "--json")
            self.assertEqual(rc, 0, err)
            self.assertIn("v1_acc_champ", (export_dir / "model.py").read_text(encoding="utf-8"))

            # Brand-new pending run with dirty code.patch must NOT be self-evicted on birth, and `restore --out` MUST apply code.patch!
            (ws / "model.py").write_text("VER = 'v6_uncommitted_patch'\n", encoding="utf-8")
            rc_p, out_p, err_p = _run_cli(
                ws, "record", "--hyp", "H03", "--tier", "L1", "--verdict", "pending",
                "--metric", "acc=0.80", "--metric", "ood=0.60", "--metric", "lat=60.0", "--json",
            )
            self.assertEqual(rc_p, 0, err_p)
            p_man = json.loads(out_p)
            self.assertFalse(p_man["snapshot_evicted"])
            # Dirty cwd must block `restore --branch`, while `restore --out` applies the captured code.patch!
            rc_b, _, err_b = _run_cli(ws, "restore", p_man["run_id"], "--branch", "exp/dirty-test")
            self.assertNotEqual(rc_b, 0)
            self.assertIn("BLOCKED", err_b)
            export_patched = ws / "scratch" / "ref_v6"
            rc_ep, ep_out, err_ep = _run_cli(ws, "restore", p_man["run_id"], "--out", str(export_patched), "--json")
            self.assertEqual(rc_ep, 0, err_ep)
            self.assertTrue(json.loads(ep_out)["patch_applied"])
            self.assertIn("v6_uncommitted_patch", (export_patched / "model.py").read_text(encoding="utf-8"))

            # A leaky bad run (acc=0.99, verdict=bad) MUST NOT poison S* in plateau detection or hijack Frontier
            rc_bad_leak, _, _ = _run_cli(
                ws, "record", "--hyp", "H04", "--tier", "L1", "--verdict", "bad",
                "--metric", "acc=0.99", "--metric", "ood=0.99", "--metric", "lat=1.0",
            )
            self.assertEqual(rc_bad_leak, 0)
            rc_win, _, _ = _run_cli(
                ws, "record", "--hyp", "H03", "--tier", "L1", "--verdict", "good",
                "--metric", "acc=0.93", "--metric", "ood=0.80", "--metric", "lat=20.0",
            )
            self.assertEqual(rc_win, 0)
            st_after_win = json.loads(_run_cli(ws, "status", "--json")[1])
            self.assertFalse(st_after_win["plateau"]["detected"])  # 0.93 beat true S*=0.91 despite bad 0.99!

            rc_ev, _, err_ev = _run_cli(ws, "restore", r_bad_worst, "--out", str(ws / "scratch" / "nope"))
            self.assertNotEqual(rc_ev, 0)
            self.assertIn("evicted", err_ev)

            # Compact lineage folds H04 dead branch and shows merged_from=['H02']; --full expands H04
            rc, lin_compact, _ = _run_cli(ws, "lineage")
            self.assertEqual(rc, 0)
            self.assertIn("merged_from=['H02']", lin_compact)
            self.assertIn("[killed summary]", lin_compact)
            self.assertNotIn("Dead branch detail text.", lin_compact)

            rc, lin_full, _ = _run_cli(ws, "lineage", "--full")
            self.assertEqual(rc, 0)
            self.assertIn("Dead branch detail text.", lin_full)


if __name__ == "__main__":
    unittest.main(verbosity=2)

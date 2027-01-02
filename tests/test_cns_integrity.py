"""Protocol comparability, run ownership and asynchronous completion in temporary projects."""

import io
import json
import os
import signal
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

SCRIPT_DIR = Path(__file__).resolve().parents[1] / "skills" / "cns-research-skill" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
import cns_lab as lab  # noqa: E402


class TestCompare(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cli("init", "--no-bridges", "--no-anchors", "--primary-metric", "score:higher")
        self.cli("register", "method", "--id", "base", "--status", "baseline")
        self.freeze("A")

    def cli(self, *args, expected=0):
        out, err = io.StringIO(), io.StringIO()
        with (
            patch.dict(os.environ, {"PATH": "", "HOME": str(self.root)}),
            redirect_stdout(out),
            redirect_stderr(err),
        ):
            rc = lab.main(["--root", str(self.root), *args])
        self.assertEqual(rc, expected, (args, out.getvalue(), err.getvalue()))
        return err.getvalue() + out.getvalue() if expected else out.getvalue()

    def data(self, *args):
        return json.loads(self.cli(*args, "--json"))

    def freeze(self, name):
        (self.root / name).write_text("frozen " + name, encoding="utf-8")
        self.cli("register", "eval", "--id", name, "--files", name, "--cmd", "echo " + name, "--freeze")

    def record(self, *args):
        return self.data("record", "--metric", "score=1", "--verdict", "good", *args)["run_id"]

    def add_hyp(self):
        self.cli("hyp", "add", "--title", "Gate", "--limitation", "Noise", "--plain", "Remove noise",
                 "--prediction", "Lower variance", "--falsify", "No change")

    def test_split_binding_promotion_and_figure_handoff(self):
        self.add_hyp()
        self.cli("register", "dataset", "--id", "dev", "--path", "data", "--split", "validation")
        dev = ("--data", "dev", "--eval", "A", "--hyp", "H01")
        old = self.record(*dev, "--tier", "L2")
        self.freeze("server")
        self.cli("register", "eval", "--id", "server", "--split", "TEST")
        self.cli("register", "dataset", "--id", "training", "--path", "data", "--split", "train")
        self.cli("record", *dev, "--tier", "L2", expected=1)
        self.cli("export-figure", "--tier", "L2", expected=1)
        self.cli("export-figure", "--runs", old, "--allow-unverified")
        diagnostic = self.record(*dev, "--tier", "L1")
        self.cli("verdict", diagnostic, "--tier", "L2", expected=1)
        promote = ("hyp", "update", "--id", "H01", "--status", "champion")
        self.assertIn("test", self.cli(*promote, expected=1))
        self.cli("export-figure", "--runs", diagnostic)
        folder = self.root / "figures_handoff"
        for path in ("PROVENANCE.md", "EXPERIMENT_STORY_HANDOFF.md", "Source_Data/INDEX.csv",
                     "Source_Data/experiment_summary.csv"):
            self.assertIn("validation", (folder / path).read_text())
        row = self.data("record", "--data", "training", "--eval", "server", "--tier", "L2",
                        "--hyp", "H01", "--verdict", "good", "--metric", "score=2")
        self.assertEqual(row["split"], "test")
        self.cli(*promote)
        self.cli("export-figure", "--runs", row["run_id"])
        self.assertIn("PASS", (folder / "PROVENANCE.md").read_text())

    def test_failed_or_live_run_cannot_certify_results(self):
        self.add_hyp()
        flags = ("--hyp", "H01", "--eval", "A", "--metric", "score=99", "--exit-code", "3")
        self.cli("record", *flags, "--verdict", "good", expected=1)
        failed = self.data("record", *flags, "--verdict", "engineer")["run_id"]
        live = self.data("start", "--hyp", "H01", "--eval", "A", "--pid", str(os.getpid()))["run_id"]
        for rid in (failed, live):
            self.cli("verdict", rid, "--verdict", "good", expected=1)
            self.cli("export-figure", "--runs", rid, expected=1)
        self.assertFalse(self.data("status")["frontier"])
        self.cli("hyp", "update", "--id", "H01", "--status", "champion", expected=1)

    def test_negative_controls_selection_and_override_labels(self):
        bad = self.record("--verdict", "bad", "--eval", "A")
        good = self.record("--eval", "A")
        folder = self.root / "figures_handoff"
        for flags in [("--runs", bad), ("--verdict", "bad")]:
            self.cli("export-figure", *flags)
            csv = (folder / "Source_Data/experiment_summary.csv").read_text()
            self.assertIn(bad, csv)
            self.assertNotIn(good, csv)
        for flags in [("--runs", ""), ("--runs", f"{good},{good}"), ("--runs", f"{good},unknown"), ("--tier", "L2"),
                      ("--runs", f"{good},{bad}", "--verdict", "good")]:
            self.cli("export-figure", *flags, expected=1)
        out = self.cli("export-figure", "--runs", bad, "--allow-unverified")
        for text in [out, *((folder / p).read_text() for p in
                            ("PROVENANCE.md", "EXPERIMENT_STORY_HANDOFF.md", "Source_Data/INDEX.csv"))]:
            self.assertIn("UNVERIFIED_OVERRIDE", text)
            self.assertNotIn("PASS", text)
            self.assertNotIn("Verified", text)
        self.cli("register", "eval", "--id", "A", "--cmd", "changed")
        self.assertIn("digest", self.cli("export-figure", "--runs", good, expected=1))

    def test_best_matched_baseline_and_champion(self):
        self.cli("register", "method", "--id", "strong", "--status", "baseline")
        self.record("--method", "base", "--eval", "A")
        strong = self.record("--method", "strong", "--eval", "A", "--metric", "score=3")
        self.record("--method", "strong", "--eval", "A")
        cand = self.record("--eval", "A")
        report = self.data("compare", cand)
        self.assertEqual(report["reference"], strong)
        self.assertIn(strong, report["reference_reason"])
        self.add_hyp()
        best = self.record("--hyp", "H01", "--eval", "A", "--metric", "score=4")
        self.record("--hyp", "H01", "--eval", "A")
        self.record("--hyp", "H01", "--eval", "A", "--metric", "score=5", "--verdict", "engineer")
        self.cli("hyp", "update", "--id", "H01", "--status", "champion")
        self.assertEqual(self.data("compare", cand)["reference"], best)

    def test_data_binding_and_selected_export(self):
        for ds in ("used", "unrelated"):
            (self.root / ds).mkdir()
            self.cli("register", "dataset", "--id", ds, "--path", ds)
        ref = self.record("--eval", "A", "--method", "base")
        cand = self.record("--eval", "A")
        result = self.data("compare", cand, "--against", ref)
        self.assertIsNone(result["same_scope"])
        self.assertIn("--data", result["scope_warning"])
        self.cli("compare", cand, expected=1)
        self.cli("export-figure", "--runs", cand, "--out", "bad", expected=1)
        a = self.record("--eval", "A", "--data", "used", "--method", "base")
        b = self.record("--eval", "A", "--data", "used")
        self.assertEqual(self.data("compare", b)["reference"], a)
        self.cli("export-figure", "--runs", b, "--out", "fig")
        text = (self.root / "fig/PROVENANCE.md").read_text()
        self.assertIn("`used`", text)
        self.assertNotIn("unrelated", text)
        registry = self.root / ".cns/TRUTH_MAP.json"
        truth = json.loads(registry.read_text())
        del truth["datasets"]["used"]
        registry.write_text(json.dumps(truth))
        self.assertIn("unknown dataset", self.cli("verify", expected=1))
        self.assertIsNone(self.data("compare", b, "--against", a)["same_scope"])

    def test_implicit_fallback_and_pinned_reference(self):
        base = self.record("--method", "base", "--eval", "A")
        self.cli("register", "method", "--id", "first", "--status", "champion")
        first = self.record("--method", "first", "--eval", "A")
        cand = self.record("--eval", "A")
        self.assertEqual(self.data("compare", cand)["reference_source"], "project_champion")
        self.cli("register", "method", "--id", "other", "--status", "champion")
        self.record("--method", "other", "--tier", "L2")
        report = self.data("compare", cand)
        self.assertEqual((report["reference"], report["reference_source"]), (base, "baseline_fallback"))
        self.assertIn("champion", report["reference_reason"])
        self.assertIn("fallback", self.cli("compare", cand))
        self.assertEqual(self.data("compare", cand, "--against", "baseline")["reference_source"], "baseline")
        self.assertEqual(self.data("compare", cand, "--against", first)["reference_source"], "explicit_run")

    def test_frozen_set_independent_of_protocol(self):
        old = self.record("--method", "base", "--eval", "A")
        self.freeze("B")
        self.assertEqual(self.data("status")["comparison_groups"][0]["eval_id"], "A")
        a = self.record("--eval", "A")
        b = self.record("--eval", "B")
        self.assertEqual({g["eval_id"] for g in self.data("status")["comparison_groups"]}, {"A", "B"})
        same = self.data("compare", a)
        self.assertEqual(same["reference"], old)
        self.assertIs(same["same_scope"], True)
        self.assertIs(same["same_eval_hash"], False)
        self.cli("compare", b, expected=1)
        report = self.data("compare", b, "--against", a)
        self.assertIs(report["same_scope"], False)
        self.assertIs(report["same_eval_hash"], True)
        self.assertIs(report["same_eval_protocol"], False)
        self.assertIn("[DIFFERENT SCOPES]", self.cli("compare", b, "--against", a))
        self.assertNotIn("[MATCH]", self.cli("compare", b, "--against", a))
        self.cli("register", "eval", "--id", "A", "--cmd", "echo new")
        new = self.record("--eval", "A")
        self.assertIs(self.data("compare", a, "--against", new)["same_scope"], False)
        (self.root / "split").write_text("shared", encoding="utf-8")
        self.cli("freeze", "split")
        self.assertIs(self.data("compare", b, "--against", self.record("--eval", "B"))["same_scope"], True)
        self.cli("register", "eval", "--id", "B", "--files", "B,split", "--freeze")
        b2 = self.record("--eval", "B")
        self.assertIs(self.data("compare", b, "--against", b2)["same_scope"], False)
        (self.root / "split").write_text("new partition")
        self.cli("freeze", "split")
        self.assertIs(self.data("compare", b2, "--against", self.record("--eval", "B"))["same_scope"], False)

    def test_named_unfrozen_protocol_fails_before_allocating_or_launching(self):
        self.cli("register", "eval", "--id", "C", "--files", "missing")
        for op in ("record", "start", "run"):
            cmd = ("--", sys.executable, "-c", "raise SystemExit(3)") if op == "run" else ()
            self.assertIn("freeze", self.cli(op, "--eval", "C", *cmd, expected=1))
        self.assertFalse(self.data("query"))

    def test_live_process_cannot_be_graded_early(self):
        rid = self.data("start", "--eval", "A", "--pid", str(os.getpid()))["run_id"]
        self.assertIn("still running", self.cli("verdict", rid, "--verdict", "bad", expected=1))
        self.assertEqual(self.data("verdict", rid, "--notes", "Interim")["status"], "running")
        self.assertIn("still running", self.cli("verdict", rid, "--metric", "score=1", expected=1))

    def test_legacy_candidate_does_not_auto_pick_new_unbound_reference(self):
        cand = self.record()
        ledger = self.root / ".cns/ledger/runs.jsonl"
        rows = lab._read_jsonl(ledger)
        for field in ("eval_id", "eval_protocol_hash", "eval_source"):
            rows[-1].pop(field, None)
        lab._write_jsonl(ledger, rows)
        base = self.record("--method", "base")
        self.cli("compare", cand, expected=1)
        self.assertIn("UNVERIFIED", self.cli("compare", cand, "--against", base))

    def test_ambiguous_and_legacy_not_certified(self):
        self.freeze("B")
        unknown = self.record("--method", "base")
        other = self.record()
        report = self.data("compare", other, "--against", unknown)
        self.assertIsNone(report["same_scope"])
        self.assertIsNone(report["same_eval_protocol"])
        self.assertIn("UNVERIFIED", self.cli("compare", other, "--against", unknown))
        self.assertNotIn("[MATCH]", self.cli("compare", other, "--against", unknown))
        self.cli("compare", other, expected=1)
        self.assertEqual(self.data("status")["unbound_eval_runs"], 2)
        self.assertFalse(self.data("status")["comparison_groups"])
        self.assertIn("--eval", self.cli("status", "--track", "main"))
        ledger = self.root / ".cns/ledger/runs.jsonl"
        rows = lab._read_jsonl(ledger)
        for row in rows:
            for field in ("eval_id", "eval_protocol_hash", "eval_source"):
                row.pop(field, None)
        lab._write_jsonl(ledger, rows)
        self.assertIsNone(self.data("compare", other, "--against", unknown)["same_scope"])

    def test_registry_shrink_does_not_certify_a_missing_binding(self):
        self.freeze("B")
        unbound = self.record()
        truth = lab._load_truth(self.root)
        del truth["evals"]["B"]
        lab._save_truth(self.root, truth)
        self.assertEqual(self.data("status")["unbound_eval_runs"], 1)
        self.cli("compare", unbound, expected=1)

    def test_binding_and_unknown_id_validation(self):
        for args in [("record",), ("start",), ("run",)]:
            cmd = ("--", sys.executable, "-c", "raise SystemExit(3)") if args[0] == "run" else ()
            self.assertIn("unknown", self.cli(*args, "--eval", "unknown", *cmd, expected=1))
        self.assertFalse(self.data("query"))
        automatic = self.data("record", "--eval", "A")
        self.freeze("B")
        explicit = self.data("start", "--eval", "B", "--pid", str(os.getpid()))
        wrapped = json.loads(self.cli("run", "--eval", "B", "--json", "--", sys.executable, "-c", "pass"))
        self.assertEqual([automatic["eval_id"], explicit["eval_id"], wrapped["eval_id"]], ["A", "B", "B"])
        self.assertEqual([r["eval_id"] for r in self.data("query")], ["A", "B", "B"])
        self.cli("verify")
        path = self.root / ".cns/runs" / explicit["run_id"] / "manifest.json"
        explicit["eval_id"] = "A"
        path.write_text(json.dumps(explicit), encoding="utf-8")
        self.assertIn("eval_id mismatch", self.cli("verify", expected=1))


class TestIntegrity(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "main"
        self.root.mkdir()
        self.cns = self.root / ".cns"
        env = patch.object(lab, "_env_fingerprint", return_value={"host": "test"})
        env.start()
        self.addCleanup(env.stop)
        self.cli("init", "--no-anchors")

    def cli(self, *args, root=None, rc=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            result = lab.main(["--root", str(root or self.root), *args])
        self.assertEqual(result, rc, (args, out.getvalue(), err.getvalue()))
        return out.getvalue() or err.getvalue()

    def test_scaffold_keeps_preparation_code_visible_and_guides_resume(self):
        dst = self.root.parent / "new"
        subprocess.run(["git", "init", "-q", str(dst)], check=True)
        (dst / ".gitignore").write_text("private/\n")
        self.cli("init", "--scaffold", root=dst)
        for path in ("src/data/prep.py", "data/raw.csv"):
            (dst / path).touch()
        for path, expected in (("data/raw.csv", 0), ("private/a", 0), ("site/data/a", 0), ("src/data/prep.py", 1)):
            self.assertEqual(subprocess.run(["git", "check-ignore", "--no-index", "-q", path], cwd=dst).returncode, expected)
        custom = "!*/\nprivate/\n/src/data/\n"
        (dst / ".gitignore").write_text(custom)
        lab._create_scaffold(dst)
        lab._create_scaffold(dst)
        self.assertEqual((dst / ".gitignore").read_text().count(lab.GITIGNORE_START), 1)
        self.assertTrue((dst / ".gitignore").read_text().startswith(custom))
        for name in ("src/data/prep.py", ".cns/TRUTH_MAP.json", "outputs/x", "data/raw.csv", "scratch/y", "_archive/z"):
            subprocess.run(["git", "check-ignore", "--no-index", "-q", name], check=True, cwd=dst)
        (dst / ".gitignore").write_text("")
        (dst / ".git/info/exclude").write_text("/src/data/\n")
        with patch.object(lab.subprocess, "run", side_effect=OSError("Git unavailable")):
            lab._create_scaffold(dst)
        subprocess.run(["git", "check-ignore", "--no-index", "-q", "src/data/private.csv"], check=True, cwd=dst)
        for file in (dst / "AGENTS.md", SCRIPT_DIR.parent / "SKILL.md"):
            text = file.read_text()
            for token in (*lab.SCAFFOLD_DIRS, "where datasets", "register dataset", "TRUTH_MAP.json", "--attach", "gc --dry-run"):
                self.assertIn(token, text)

    def test_dataset_identity_survives_note_correction_and_run(self):
        op = ("register", "dataset", "--id", "v1", "--path")
        self.cli(*op, "  ", rc=1)
        self.cli(*op, "data/v1", "--source", "release1", "--prep-script", "src/data/prep.py")
        self.assertIn("DUPLICATE PATH", self.cli("register", "dataset", "--id", "alias", "--path", " data/v1/ "))
        self.cli(*op, "data/v2", rc=1)
        rid = json.loads(self.cli("record", "--data", "v1", "--json"))["run_id"]
        registry = self.cns / "TRUTH_MAP.json"
        truth = json.loads(registry.read_text())
        prior = truth["datasets"]["v1"]
        prior.update(registered_at="2020-01-01T00:00:00Z", checksums={"part": "original"})
        registry.write_text(json.dumps(truth))
        self.cli(*op, "data/v1", "--notes", "units", "--overwrite")
        row, = json.loads(self.cli("where", "datasets", "--json"))["datasets"]
        self.assertEqual(row, {**prior, "notes": "units"})
        for change in (("data/v2",), ("data/v1", "--source", "v2"), ("data/v1", "--prep-script", "different")):
            self.cli(*op, *change, "--overwrite", rc=1)
        self.assertIn("prep_script", self.cli("verify"))
        path = self.cns / "runs" / rid / "manifest.json"
        path.write_text(json.dumps(dict(json.loads(path.read_text()), data_id="other")))
        self.assertIn("data_id mismatch", self.cli("verify", rc=1))

    def test_dataset_index_exact_match_light_listing_and_quarantine(self):
        for key in [f"lake{i}" for i in range(7)] + ["lake"]:
            self.cli("register", "dataset", "--id", key, "--path", "input/" + key,
                     "--prep-script", "legacy/prep.py" if key == "lake" else "")
        self.cli("register", "quarantine", "legacy")
        self.assertIn("lake: input/lake", self.cli("where", "lake"))
        self.assertIn("[QUARANTINE]", self.cli("where", "lake"))
        self.cli("record", "--data", "lake", rc=1)
        with patch.object(lab, "_history", side_effect=AssertionError("loaded experiment history")):
            self.assertEqual(len(json.loads(self.cli("where", "datasets", "--json"))["datasets"]), 8)

    def test_archiving_preserves_registered_preparation_and_inputs(self):
        (self.root / "scratch/raw").mkdir(parents=True)
        (self.root / "scratch/raw/empty").mkdir()
        (self.root / "scratch/probe").mkdir()
        for name in ("scratch/raw/part", "scratch/x.py", "scratch/probe/throwaway"):
            (self.root / name).touch()
        self.cli("register", "dataset", "--id", "a", "--path", "scratch/raw", "--prep-script", "scratch/x.py")
        self.assertEqual(json.loads(self.cli("gc", "--dry-run", "--json"))["would_archive"], ["scratch/probe/throwaway"])
        self.cli("gc")
        self.assertFalse((self.root / "scratch/probe").exists())
        self.assertTrue((self.root / "scratch/raw/empty").is_dir())
        self.cli("adopt", "--apply", "--tidy", "--quarantine", "scratch/raw/part", "scratch/x.py")
        for name in ("scratch/raw/part", "scratch/x.py"):
            self.assertTrue((self.root / name).is_file())

    def test_notes_do_not_import_partial_log_or_close_launch(self):
        log = self.root / "job.log"
        log.write_text("CNS_METRIC: score=1\n")
        rid = json.loads(self.cli("start", "--log", log.name, "--json"))["run_id"]
        folder = self.cns / "runs" / rid
        with patch.object(lab, "_extract_metrics_from_log", wraps=lab._extract_metrics_from_log) as parse:
            row = json.loads(self.cli("verdict", rid, "--notes", "observed", "--tier", "L1", "--json"))
            parse.assert_not_called()
        for record in (
            row,
            json.loads((folder / "manifest.json").read_text()),
            json.loads((self.cns / "ledger/runs.jsonl").read_text()),
        ):
            self.assertEqual(record["notes"], "observed")
            self.assertEqual(record["status"], "running")
            self.assertEqual(record["metrics"], {})
            self.assertIsNone(record["duration_sec"])
        self.assertEqual(json.loads((folder / "metrics.json").read_text()), {})
        row = json.loads(self.cli("verdict", rid, "--notes", "Partial", "--log", log.name, "--json"))
        self.assertEqual((row["status"], row["metrics"]), ("running", {}))
        log.write_text("CNS_METRIC: score=2\n")
        done = json.loads(self.cli("verdict", rid, "--exit-code", "0", "--json"))
        self.assertEqual(done["status"], "active")
        self.assertEqual(done["metrics"], {"score": 2})
        self.assertIsNotNone(done["duration_sec"])

    def test_unknown_supplied_ids_are_rejected_before_allocation(self):
        command = ("--", sys.executable, "-c", "open('executed', 'w').close()")
        for op in ("run", "start", "record"):
            for flag in ("--hyp", "--method", "--data"):
                with self.subTest(op=op, flag=flag):
                    err = self.cli(op, flag, "typo", *(command if op == "run" else ()), rc=1)
                    self.assertIn("typo", err)
        self.assertFalse((self.root / "executed").exists())
        self.assertFalse(list((self.cns / "runs").iterdir()))
        self.assertEqual(json.loads(self.cli("status", "--json"))["runs_count"], 0)
        self.cli("record")
        self.cli(
            "hyp",
            "add",
            "--title",
            "shift",
            "--limitation",
            "noise",
            "--plain",
            "Align.",
            "--prediction",
            "less drift",
            "--falsify",
            "same drift",
        )
        self.cli("register", "method", "--id", "ref", "--status", "baseline")
        self.cli("register", "dataset", "--id", "test", "--path", "data")
        self.cli("record", "--hyp", "H01", "--method", "ref", "--data", "test")

    @unittest.skipUnless(os.name == "posix", "process group forwarding")
    def test_owned_wrapper_forwards_termination_and_keeps_record(self):
        child = (
            "import os,signal,time; time.sleep(.2); "
            "print('CNS_METRIC: score=2', flush=True); "
            "os.kill(os.getppid(), signal.SIGTERM); time.sleep(2)"
        )
        cmd = [
            sys.executable,
            "-B",
            str(SCRIPT_DIR / "cns_lab.py"),
            "--root",
            str(self.root),
            "run",
            "--json",
            "--",
            sys.executable,
            "-c",
            child,
        ]
        result = subprocess.run(cmd, text=True, capture_output=True, timeout=12)
        self.assertNotEqual(result.returncode, 0)
        row = json.loads(result.stdout)
        self.assertEqual(
            (row["exit_code"], row["verdict"], row["metrics"]), (-signal.SIGTERM, "pending", {"score": 2})
        )
        self.assertIn("interrupted", row["notes"])

    def test_nested_linked_checkout_preserves_code_root(self):
        worktree = self.root / ".worktrees" / "exp"
        subdir = worktree / "src"
        subdir.mkdir(parents=True)
        with patch.object(lab, "_git_common_main_root", return_value=(self.root, worktree)):
            for start in (worktree, subdir):
                self.assertEqual(lab._resolve_workspace(str(start)), (self.root, worktree))

    def test_owning_code_tree_freezes(self):
        code = self.root.parent / "linked"
        code.mkdir()
        (code / "only_here").write_text("B")
        (code / "split").write_text("B")
        with patch.object(lab, "_git_common_main_root", return_value=(self.root, code)):
            self.cli("register", "eval", "--id", "B", "--files", "only_here", "--freeze", root=code)
            self.cli("freeze", "split", root=code)
            self.cli("record", "--eval", "B", root=code)
            self.assertFalse((code / ".cns").exists())
            self.assertEqual(set(lab._load_truth(self.root)["frozen_hashes"]), {"only_here", "split"})

    def test_linked_checkout_checks_local_files_and_shared_absolute_paths(self):
        code = self.root.parent / "linked"
        code.mkdir()
        external = self.root.parent / "split"
        external.write_text("shared")
        (self.root / "eval.py").write_text("original")
        self.cli("freeze", "eval.py", str(external))
        (code / "eval.py").write_text("changed")
        with patch.object(lab, "_git_common_main_root", return_value=(self.root, code)):
            with self.subTest(op="status"):
                self.assertFalse(json.loads(self.cli("status", "--json", root=code))["frozen_ok"])
                self.assertIn("BROKEN", self.cli("status", root=code))
            with self.subTest(op="verify"):
                self.assertIn("eval.py", self.cli("verify", root=code, rc=1))
            for op in ("start", "record", "run"):
                cmd = ("--", sys.executable, "-c", "pass") if op == "run" else ()
                with self.subTest(op=op):
                    self.assertIn("eval.py", self.cli(op, *cmd, root=code, rc=1))
            (code / "eval.py").write_text("original")
            self.cli("verify", root=code)
            self.cli("record", root=code)
            self.assertFalse((code / ".cns").exists())
            self.assertEqual(json.loads(self.cli("status", "--json"))["runs_count"], 1)
            external.write_text("changed")
            self.assertIn(str(external), self.cli("verify", root=code, rc=1))


if __name__ == "__main__":
    unittest.main()

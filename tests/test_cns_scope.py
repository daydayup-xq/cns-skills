"""Approved project changes and study scope across sessions."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parents[1] / "skills" / "cns-research-skill" / "scripts"
SCRIPT = SCRIPT_DIR / "cns_lab.py"


class Scope(unittest.TestCase):
    def invoke(self, *args, check=True):
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPT), "--root", str(self.ws), *args],
            check=check,
            capture_output=True,
            text=True,
            cwd=self.ws,
        )

    def cli(self, *args):
        return self.invoke(*args).stdout

    def data(self):
        return json.loads((self.c / "TRUTH_MAP.json").read_text())

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws = Path(tmp.name)
        self.c = self.ws / ".cns"
        self.cli(
            "init",
            "--thesis",
            "Calibrate",
            "--phase",
            "Lab",
            "--phase-exit",
            "Bench",
            "--no-bridges",
            "--no-anchors",
        )
        self.study = self.ws / "rain.md"
        self.study.write_text("Three cities within 5%")
        self.cli("track", "rain", "--study", "rain.md", "--note", "Compute index")

    def hyp(self, *more):
        self.cli(
            "hyp",
            "add",
            "--track",
            "rain",
            "--title",
            "bound",
            "--limitation",
            "a",
            "--plain",
            "b",
            "--prediction",
            "c",
            "--falsify",
            "d",
            *more,
        )
        return json.loads((self.c / "ledger/hypotheses.jsonl").read_text().splitlines()[-1])

    def test_note_replaces_task_not_study(self):
        original = self.data()["project"]
        rev = json.loads(self.cli("status", "--track", "rain", "--json"))["track_summary"]["rain"]["revision"]
        self.cli("track", "rain", "--expect", rev, "--note", "Check dates")
        d = self.data()
        self.assertEqual(d["project"], original)
        self.assertEqual(d["tracks"]["rain"]["note"], "Check dates")
        self.assertEqual((self.ws / d["tracks"]["rain"]["study"]).read_text(), "Three cities within 5%")

    def test_phase_only_retains_previous_exit(self):
        r = self.invoke("phase", "--phase", "Field", "--json")
        self.assertIn("--phase-exit", r.stderr)
        self.assertTrue(json.loads(r.stdout)["updated"])
        self.assertEqual(self.data()["project"]["phase_exit"], "Bench")

    def test_clear_and_no_previous_exit(self):
        r = self.invoke("phase", "--phase", "Field", "--phase-exit", "")
        self.assertEqual(r.stderr, "")
        self.assertEqual(self.data()["project"]["phase_exit"], "")
        self.assertEqual(self.invoke("phase", "--phase", "Lab").stderr, "")

    def test_update_only_exit_and_return(self):
        n = len(self.data()["project"]["phase_history"])
        for args in [
            ("--phase-exit", "Other"),
            ("--phase", "Field", "--phase-exit", "Trip"),
            ("--phase", "Lab", "--phase-exit", "Bench"),
        ]:
            self.assertEqual(self.invoke("phase", *args).stderr, "")
        h = self.data()["project"]["phase_history"][n:]
        self.assertEqual(
            [(x["phase"], x["exit"]) for x in h], [("Lab", "Other"), ("Field", "Trip"), ("Lab", "Bench")]
        )

    def test_pair_preserves_history_and_manual_notes(self):
        h = self.hyp()
        p = self.c / "NOW.md"
        with p.open("a") as f:
            f.write("\nManual section test\n")
        self.cli("phase", "--phase", "Field", "--phase-exit", "Replicate", "--reason", "Approved shift")
        self.assertIn("Manual section test", p.read_text())
        self.assertIn("Replicate", p.read_text())
        self.assertEqual(self.data()["project"]["phase_history"][-1]["reason"], "Approved shift")
        self.assertEqual(h["phase"], "Lab")
        self.assertEqual(self.hyp()["phase"], "Field")
        self.assertEqual(json.loads((self.c / "ledger/hypotheses.jsonl").read_text().splitlines()[0]), h)

    def test_scope_is_explicit_per_hypothesis(self):
        h = self.hyp("--phase", "Stations")
        self.assertEqual(h["phase"], "Stations")
        self.assertEqual(self.hyp("--parent", h["id"])["phase"], "Lab")
        self.assertEqual(self.data()["project"]["current_phase"], "Lab")

    def test_repeat_preserves_original_history_and_files(self):
        n = len(self.data()["project"]["phase_history"])
        cmd = ("phase", "--phase", "Field", "--phase-exit", "Replicate", "--json")
        self.assertTrue(json.loads(self.cli(*cmd, "--reason", "Approved"))["updated"])
        paths = [self.c / p for p in ["TRUTH_MAP.json", "NOW.md", "KNOWLEDGE.md"]]
        original = [p.read_bytes() for p in paths]
        self.assertFalse(json.loads(self.cli(*cmd, "--reason", "Retry"))["updated"])
        self.assertEqual([p.read_bytes() for p in paths], original)
        self.assertEqual(len(self.data()["project"]["phase_history"]), n + 1)
        self.assertEqual(self.data()["project"]["phase_history"][-1]["reason"], "Approved")

    def test_status_links_without_inlining(self):
        r = self.cli("status", "--track", "rain")
        self.assertIn("rain.md", r)
        self.assertIn("**Project Phase**: Lab", r)
        self.assertIn("Bench", r)
        self.assertNotIn("Three cities within 5%", r)

    def test_localized_status_preserves_label(self):
        (self.c / "labels.json").write_text(json.dumps({"phase": "项目阶段"}))
        self.assertIn("**项目阶段**: Lab", self.cli("status", "--track", "rain"))

    def test_roadmap_and_exclusions(self):
        self.cli("phase", "--roadmap", "Lab:active,Field:upcoming")
        self.cli("phase", "--mark-done", "Field")
        self.assertEqual(self.data()["project"]["roadmap"][1]["status"], "done")
        self.cli("phase", "--non-goal", "Archive")
        self.assertEqual(self.data()["project"]["non_goals"], ["Archive"])
        before = self.data()
        r = self.invoke("phase", "--mark-done", "Lab", "--activate", "Missing", check=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(self.data(), before)

    def test_activation_overridden_by_phase(self):
        self.cli("phase", "--roadmap", "Lab:active,Field:upcoming")
        r = self.invoke("phase", "--activate", "Field", "--phase", "Lab", "--json")
        self.assertTrue(json.loads(r.stdout)["updated"])
        self.assertEqual(r.stderr, "")
        self.assertEqual(self.data()["project"]["current_phase"], "Lab")

    def test_activation_marks_previous_done(self):
        self.cli("phase", "--roadmap", "Lab:active,Field:upcoming")
        self.assertIn("--phase-exit", self.invoke("phase", "--activate", "Field").stderr)
        self.assertEqual(self.data()["project"]["roadmap"][0]["status"], "done")
        retry = self.invoke("phase", "--activate", "Field", "--json")
        self.assertEqual(retry.stderr, "")
        self.assertFalse(json.loads(retry.stdout)["updated"])


if __name__ == "__main__":
    unittest.main()

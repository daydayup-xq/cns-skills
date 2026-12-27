"""Current decisions, bounded summaries and searchable findings on temporary projects."""

import io
import json
import os
import re
import sys
import tempfile
import unittest
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

SCRIPT_DIR = Path(__file__).resolve().parents[1] / "skills" / "cns-research-skill" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
import cns_lab as lab  # noqa: E402


class TestSession(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.c = self.root / ".cns"
        self.cli("init", "--no-anchors", "--no-bridges")
        self.cli("track", "rain", "--note", "Check dates")
        self.cli("track", "wind", "--note", "Wait for speed data")
        self.add_hyp("H01", "rain")
        self.add_hyp("H02", "wind")

    def cli(self, *args, rc=0):
        out, err = io.StringIO(), io.StringIO()
        with (
            patch.dict(os.environ, {"PATH": "", "HOME": str(self.root)}),
            redirect_stdout(out),
            redirect_stderr(err),
        ):
            actual = lab.main(["--root", str(self.root), *args])
        self.assertEqual(actual, rc, (args, err.getvalue()))
        return err.getvalue() if rc else out.getvalue()

    def add_hyp(self, h, track, *extra):
        self.cli(
            "hyp",
            "add",
            "--id",
            h,
            "--track",
            track,
            "--title",
            track + " method",
            "--plain",
            "Fit.",
            "--limitation",
            "bias",
            "--prediction",
            "lower",
            "--falsify",
            "no change",
            *extra,
        )

    def view(self, track="rain"):
        return json.loads(self.cli("status", "--track", track, "--json"))["track_summary"][track]

    def test_choices_keep_scope_and_do_not_award_champion(self):
        index = self.c / "KNOWLEDGE.md"
        old = self.c / "KNOWLEDGE.old.md"
        old.write_text("- Expired <!-- cns:choice rain -->\n")
        index.write_text("Fair weather only.\n<!-- cns:archive KNOWLEDGE.old.md -->\n")
        self.cli(
            "track",
            "rain",
            "--choice",
            "Prefer A (H01). Cold data missing.",
            "--choice",
            "Control B",
            "--expect",
            self.view()["revision"],
        )
        self.cli("track", "wind", "--choice", "Use C", "--expect", self.view("wind")["revision"])
        self.cli("track", "rain", "--note", "Change of task", "--expect", self.view()["revision"])
        for report in (self.cli("where", "best"), self.cli("status"), (self.c / "NOW.md").read_text()):
            for key in ("Prefer A", "Cold data missing", "Control B", "Use C"):
                self.assertIn(key, report)
            self.assertNotIn("Expired", report)
        self.assertNotIn("Use C", self.cli("status", "--track", "rain"))
        self.assertIsNone(json.loads(self.cli("status", "--json"))["champion_hyp"])
        self.assertIn("[archive]", self.cli("where", "Expired"))
        rev = self.view()["revision"]
        self.cli("track", "rain", "--choice", "Control D", "--expect", rev)
        self.cli("track", "rain", "--expect", rev, "--note", "Missed change", rc=1)

    def test_history_reads_never_probe_processes(self):
        self.cli(
            "track",
            "rain",
            "--choice",
            "Hold for review",
            "--pause",
            "Manual hold",
            "--expect",
            self.view()["revision"],
        )
        self.cli("lesson", "--kind", "ruled_out", "--hyp", "H01", "--summary", "Frozen gauge")
        view = self.view()
        with patch.object(
            lab, "_running_jobs_status", side_effect=AssertionError("unexpected job inspection")
        ):
            self.assertIn("Manual hold", self.cli("where", "best"))
            self.assertIn("Frozen gauge", self.cli("where", "gauge"))
            self.assertIn(view["revision"], self.cli("status", "--track", "rain", "--since-note"))
            self.assertEqual(
                view["new_lessons"],
                json.loads(self.cli("status", "--track", "rain", "--since-note", "--json")),
            )

    def test_conflict_and_aba(self):
        with patch.object(lab, "_utc_now", return_value="2026-01-01T00:00:00Z"):
            old = self.view()["revision"]
            self.cli("track", "rain", "--pause", "No access", "--expect", old)
            self.cli("track", "rain", "--note", "Unsafe", rc=1)
            self.cli("track", "rain", "--note", "Unsafe", "--expect", old, rc=1)
            self.cli("track", "rain", "--note", "Collect notes", "--expect", self.view()["revision"])
            self.assertEqual(self.view()["paused"], "No access")
            self.cli("track", "rain", "--resume", "--expect", self.view()["revision"])
            self.cli("track", "rain", "--note", "Check dates", "--expect", self.view()["revision"])
            self.cli("track", "rain", "--note", "Stale", "--expect", old, rc=1)
            self.assertEqual(self.view()["note"], "Check dates")

    def test_pause_blocks_new_work_only(self):
        self.cli("register", "method", "--id", "m", "--hyp", "H01")
        launch = ("--", sys.executable, "-c", "pass")
        before = json.loads(self.cli("start", "--hyp", "H01", "--json"))["run_id"]
        self.cli("track", "rain", "--pause", "Manual hold", "--expect", self.view()["revision"])
        for flags in [("--hyp", "H01"), ("--method", "m")]:
            self.assertIn("paused", self.cli("run", *flags, *launch, rc=1))
        self.assertIn("paused", self.cli("start", "--hyp", "H01", rc=1))
        self.cli("run", "--hyp", "H02", "--method", "m", *launch)
        self.cli("verdict", before, "--exit-code", "0")
        self.cli("run", "--hyp", "H02", *launch)
        self.assertIn("Manual hold", self.cli("status", "--track", "rain"))
        self.cli("track", "rain", "--resume", "--expect", self.view()["revision"])
        self.cli("run", "--hyp", "H01", *launch)

    def test_method_only_cannot_launch_standalone_run_on_paused_main(self):
        self.cli("register", "method", "--id", "m", "--hyp", "H01")
        self.cli("track", "main", "--pause", "Hold standalone work")
        launch = ("--", sys.executable, "-c", "pass")
        self.assertIn("paused", self.cli("run", "--method", "m", *launch, rc=1))
        self.cli("run", "--hyp", "H01", "--method", "m", *launch)

    def test_new_evidence_own_track_only(self):
        rev = self.view()["revision"]
        self.cli("lesson", "--kind", "anomaly", "--summary", "Gusts", "--hyp", "H02")
        self.assertEqual(rev, self.view()["revision"])
        for i in range(9):
            self.cli(
                "lesson",
                "--kind",
                "ruled_out" if not i else "confirmed",
                "--hyp",
                "H01",
                "--summary",
                "Field " + str(i),
            )
        self.cli("track", "rain", "--expect", rev, "--note", "Stale", rc=1)
        self.assertEqual(self.view()["lessons_since_note"], 9)
        recent = self.cli("status", "--track", "rain", "--since-note")
        self.assertNotIn("Gusts", recent)
        self.assertEqual(recent.count("Field "), 9)
        self.assertIn("Field 0", self.cli("status", "--track", "rain"))
        self.cli("track", "rain", "--note", "Check cold", "--expect", self.view()["revision"])
        self.assertEqual(self.view()["lessons_since_note"], 0)

    def test_shortlist_checkpoint_cross_baseline_and_full_focused_read(self):
        first = json.loads(self.cli("record", "--hyp", "H01", "--json"))["run_id"]
        second = json.loads(self.cli("record", "--json"))["run_id"]
        prior = self.view()["revision"]
        self.cli(
            "lesson", "--kind", "anomaly", "--summary", "Baseline shift", "--evidence", first + "," + second
        )
        self.assertNotEqual(prior, self.view()["revision"])
        self.assertIn("Baseline shift", self.cli("status", "--track", "rain", "--since-note"))
        self.cli(
            "track",
            "rain",
            "--choice",
            "A",
            "--choice",
            "B",
            "--choice",
            "C",
            "--choice",
            "Fourth choice",
            "--expect",
            self.view()["revision"],
        )
        self.assertEqual(self.view()["lessons_since_note"], 0)
        self.assertNotIn("Fourth choice", (self.c / "NOW.md").read_text())
        self.assertIn("Fourth choice", self.cli("status", "--track", "rain"))
        self.cli("lesson", "--kind", "anomaly", "--summary", "Old main finding")
        self.cli("track", "main", "--choice", "Initial")
        self.assertIn("Old main finding", self.cli("status", "--track", "main", "--since-note"))

    def test_current_finding_and_rejected_child(self):
        text = "A finding " + ("x" * 270) + " except cold sites"
        (self.c / "KNOWLEDGE.md").write_text(text)
        self.assertIn("except cold sites", self.cli("where", "A finding"))
        self.add_hyp("H03", "rain", "--parent", "H01")
        self.cli("hyp", "update", "--id", "H03", "--status", "killed")
        self.assertIn("H03", self.cli("lineage", "--hyp", "H01"))
        self.assertIn("no change", self.cli("lineage", "--hyp", "H03"))

    def test_reindexed_history_needs_review(self):
        self.cli("lesson", "--kind", "ruled_out", "--summary", "Cracked gauge")
        run = json.loads(self.cli("record", "--json"))["run_id"]
        self.cli("lesson", "--kind", "ruled_out", "--summary", "Broken device", "--evidence", run)
        self.cli("track", "rain", "--note", "New date", "--expect", self.view()["revision"])
        self.cli(
            "track", "rain", "--include", run, "--note", "New evidence", "--expect", self.view()["revision"]
        )
        self.assertEqual(self.view()["lessons_since_note"], 1)

    def test_first_unreviewed_note_preserves_history(self):
        self.cli("lesson", "--kind", "anomaly", "--summary", "Old limit")
        self.cli("track", "main", "--note", "New first note")
        self.assertEqual(self.view("main")["lessons_since_note"], 1)

    def test_cross_ancestors_and_bounded_default(self):
        self.add_hyp("H03", "rain", "--kind", "cross", "--parent", "H01,H02")
        self.add_hyp("H04", "rain")
        rows = [
            dict(
                run_id=f"bulk-{i}",
                hyp_id="H01",
                metrics={"blob": "x" * 9000},
                status="active",
                verdict="pending",
                track="rain",
                tier="L1",
            )
            for i in range(500)
        ]
        lab._write_jsonl(self.c / "ledger/runs.jsonl", rows)
        default = self.cli("lineage")
        self.assertLess(len(default), 6000)
        self.assertNotIn("blob", default)
        self.assertIn("blob", self.cli("lineage", "--full"))
        self.assertNotIn("track=wind", self.cli("lineage", "--track", "rain"))
        branch = self.cli("lineage", "--hyp", "H03")
        for key in ("H01", "H02", "H03"):
            self.assertIn(key, branch)
        self.assertNotIn("H04", branch)
        self.assertIn("H02", self.cli("lineage", "--track", "rain", "--hyp", "H03"))
        self.cli("lineage", "--track", "rain", "--hyp", "H02", rc=1)
        self.cli("lineage", "--track", "unknown", rc=1)
        self.cli("lineage", "--hyp", "H99", rc=1)
        self.assertEqual(len(self.view()["pending"]), 500)
        self.assertLess(len(self.cli("status", "--track", "rain")), 3000)

    def test_no_cross_protocol_export(self):
        ids = []
        for name in ("A", "B"):
            (self.root / name).write_text(name)
            self.cli("register", "eval", "--id", name, "--files", name, "--freeze")
        for name in ("A", "B"):
            row = json.loads(
                self.cli("record", "--eval", name, "--verdict", "good", "--metric", "hit=1", "--json")
            )
            ids.append(row["run_id"])
        self.assertIn("Mixed", self.cli("export-figure", "--runs", ",".join(ids), rc=1))
        self.cli("export-figure", "--runs", ids[0])


class TestBoundedViews(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.c = self.root / ".cns"
        self.now = self.c / "NOW.md"
        self.cli("init", "--no-anchors", "--no-bridges")
        self.cli(
            "track",
            "rain",
            "--note",
            "Review gauges",
            "--pause",
            "No access",
            "--choice",
            "Primary gauge",
            "--choice",
            "Spare gauge",
        )
        self.cli("track", "wind", "--note", "Check anemometer", "--choice", "Wind option")

    def cli(self, *args, rc=0):
        out, err = io.StringIO(), io.StringIO()
        with (
            patch.dict(os.environ, {"PATH": "", "HOME": str(self.root)}),
            redirect_stdout(out),
            redirect_stderr(err),
        ):
            actual = lab.main(["--root", str(self.root), *args])
        self.assertEqual(actual, rc, (args, err.getvalue()))
        return err.getvalue() if rc else out.getvalue()

    def test_brief_focus_avoids_live_checks_and_archives(self):
        (self.c / "KNOWLEDGE.md").write_text("<!-- cns:archive KNOWLEDGE.old.md -->\n")
        (self.c / "KNOWLEDGE.old.md").write_text("Archived answer\n" * 2000)
        lab._write_jsonl(
            self.c / "ledger/runs.jsonl",
            [dict(run_id="local-job", track="rain", status="running", pid=12345)],
        )
        with self.now.open("a") as f:
            f.write("\nManual handoff " + "x" * 5000 + " manual tail\n")
        prior = self.now.read_bytes()
        with ExitStack() as stack:
            for name in (
                "_running_jobs_status",
                "_git_short_status",
                "_knowledge_lines",
                "_check_frozen_hashes",
                "_count_scratch_files",
            ):
                stack.enter_context(patch.object(lab, name, side_effect=AssertionError(name)))
            stack.enter_context(patch.object(lab.subprocess, "run", side_effect=AssertionError("subprocess")))
            report = self.cli("status", "--brief", "--track", "rain")
        self.assertEqual(self.now.read_bytes(), prior)
        for key in ("Review gauges", "No access", "Primary gauge", "Spare gauge", "Manual handoff", "NOW.md"):
            self.assertIn(key, report)
        for key in ("Check anemometer", "Wind option", "Archived answer", "manual tail", "local-job"):
            self.assertNotIn(key, report)
        self.assertLess(len(report), 3000)

    def test_long_history_pages_and_complete_json(self):
        lab._write_jsonl(
            self.c / "ledger/hypotheses.jsonl",
            [dict(id="H01", track="rain", title="Gauges"), dict(id="H02", track="wind", title="Wind")],
        )
        rows = [
            dict(
                hyp_id="H01",
                kind="ruled_out" if i in (0, 192) else "confirmed",
                summary=f"Item{i:03} " + "detail\n" * 90 + "original ending",
                evidence=[f"ref-{i}"],
            )
            for i in range(241)
        ]
        other = [
            dict(rows[0], hyp_id="H02", summary="Other track"),
            dict(rows[0], kind="harness", summary="Local tooling"),
        ]
        lab._write_jsonl(self.c / "ledger/lessons.jsonl", rows[:11] + other + rows[11:])
        args = ("status", "--track", "rain", "--since-note")
        expected = [dict(row, track="rain") for row in rows]
        self.assertEqual(json.loads(self.cli(*args, "--json")), expected)
        full = json.loads(self.cli("status", "--track", "rain", "--json"))["track_summary"]["rain"]
        self.assertEqual(full["new_lessons"], expected)

        seen = []
        page, cursor = 1, ""
        while True:
            report = self.cli(*args, *(("--page", cursor) if page > 1 else ()))
            keys = re.findall(r"Item(\d{3})", report)
            self.assertTrue(keys)
            self.assertLessEqual(len(keys), 12)
            self.assertLess(len(report), 5200)
            self.assertNotIn("Other track", report)
            self.assertNotIn("Local tooling", report)
            if "000" in keys:
                self.assertRegex(report, r"ruled_out[^\n]*Item000")
            seen.extend(map(int, keys))
            next_page = re.search(r"--page (\d+)\.([a-f0-9]+)", report)
            if not next_page:
                self.assertIn("--expect " + full["revision"], report)
                break
            self.assertNotIn("--expect", report)
            cursor = next_page[1] + "." + next_page[2]
            self.assertEqual(next_page[2], full["revision"])
            self.assertEqual(report.count("original ending"), len(keys))
            page += 1
            self.assertEqual(int(next_page[1]), page)
            self.assertLessEqual(page, len(rows))
        self.assertEqual(sorted(seen), list(range(len(rows))))
        self.cli(*args, "--page", str(page + 1), rc=1)

    def test_old_writer_preserves_manual_text_and_current_decisions(self):
        manual = "\n\n## 人工交接  \n  - 保留排版和路径 C:\\tmp\\a\n\n最后一行  "
        self.now.write_text(f"{lab.LEGACY_NOW_START}\nOld snapshot\n{lab.LEGACY_NOW_END}\n{manual}")
        self.cli("lesson", "--kind", "anomaly", "--summary", "Refresh handoff")
        current = self.now.read_text()
        self.assertNotIn("Old snapshot", current)
        self.assertEqual(
            lab._upsert_managed_block(self.now, lab.LEGACY_NOW_START, lab.LEGACY_NOW_END, "Stale job report"),
            "updated",
        )
        legacy = self.now.read_text()
        self.assertIn("Stale job report", legacy)
        brief = self.cli("status", "--brief", "--track", "rain")
        self.assertNotIn("Stale job report", brief)
        self.assertIn("人工交接", brief)
        self.cli("lesson", "--kind", "anomaly", "--summary", "Refresh again")
        restored = self.now.read_text()
        self.assertEqual(restored, current)
        for text in (current, legacy, restored):
            self.assertTrue(text.endswith(manual))
            self.assertEqual(text.count("人工交接"), 1)
            for key in ("No access", "Primary gauge", "Spare gauge", "Review gauges"):
                self.assertEqual(text.count(key), 1)


class TestQuestionIndex(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.c = self.root / ".cns"
        self.index = self.c / "KNOWLEDGE.md"
        self.archive = self.c / "KNOWLEDGE.revisions.md"
        self.cli("init", "--no-anchors", "--no-bridges")
        self.section = self.number("## Shared findings")
        self.add("**Origin** Frost damage except coast (F1).")
        self.first = self.number("- **Origin**")

    def cli(self, *args, rc=0):
        out, err = io.StringIO(), io.StringIO()
        with (
            patch.dict(os.environ, {"PATH": "", "HOME": str(self.root)}),
            redirect_stdout(out),
            redirect_stderr(err),
        ):
            actual = lab.main(["--root", str(self.root), *args])
        self.assertEqual(actual, rc, (args, err.getvalue()))
        return (err if rc else out).getvalue()

    def number(self, prefix):
        return str(
            next(i for i, row in enumerate(self.index.read_text().splitlines(), 1) if row.startswith(prefix))
        )

    def rev(self):
        return re.search(r"--expect (\w+)", self.cli("knowledge"))[1]

    def add(self, text, rc=0):
        return self.cli("knowledge", "--expect", self.rev(), "--add", self.section, text, rc=rc)

    def test_separate_textual_evidence_without_experiments(self):
        self.cli(
            "track",
            "dating",
            "--choice",
            "Check folio 12",
            "--choice",
            "Trace the printer",
            "--note",
            "Resolve the date",
        )
        self.add("**Date** 1632 from the 1952 transcription.")
        self.cli(
            "knowledge",
            "--expect",
            self.rev(),
            "--replace",
            self.number("- **Date**"),
            "**Date** Unresolved. F12 conflicts with the transcription. Catalog uncertain.",
        )
        self.assertIn("Catalog uncertain", self.cli("knowledge", "Date"))
        self.assertIn("[archive]", self.cli("where", "1632"))
        self.assertNotIn("1632", self.cli("knowledge"))
        now = (self.c / "NOW.md").read_text()
        self.assertNotIn(lab.LEGACY_NOW_START, now)
        self.assertEqual(now.count(lab.AUTO_NOW_START), 1)
        self.assertNotIn("transcription", now)
        for term in ("Check folio 12", "Trace the printer", "Resolve the date"):
            self.assertIn(term, self.cli("status", "--brief", "--track", "dating"))
        self.assertFalse(any(lab._history(self.root, lab._load_truth(self.root))))

    def test_replace_retrieve_retire(self):
        prior = self.rev()
        self.add("**Sea** Different at line " + self.first + " (F2).")
        self.cli("knowledge", "--expect", prior, "--replace", self.first, "**Origin** bad data", rc=1)
        self.add("**ORIGIN** Some disagreement (F3).", rc=1)
        self.assertFalse(self.archive.exists())
        self.assertNotIn("Frost", self.cli("knowledge"))
        self.assertNotIn("Sea", self.cli("knowledge", self.first))
        self.assertIn("except coast", self.cli("knowledge", self.first))
        self.cli(
            "knowledge", "--expect", self.rev(), "--replace", self.first, "**Origin** Salt except frost (F4)."
        )
        self.assertIn("[archive]", self.cli("where", "frost damage"))
        self.assertIn("Salt except frost", self.cli("knowledge", "Origin"))
        self.cli("knowledge", "--expect", self.rev(), "--retire", self.first)
        self.assertNotIn("Origin", self.cli("knowledge"))
        self.assertIn("F4", self.archive.read_text())
        self.assertIn("F1", self.archive.read_text())
        self.assertEqual(self.index.read_text().count("cns:archive"), 1)
        self.assertIn("F2", self.index.read_text())

    def test_long_stream(self):
        for i in range(120):
            line = "**Origin** Salt except coast (obs-%04d)." % i
            self.cli("knowledge", "--expect", self.rev(), "--replace", self.first, line)
        original = self.archive.read_bytes()
        self.cli("knowledge", "--expect", self.rev(), "--replace", self.first, line)
        self.assertEqual(original, self.archive.read_bytes())
        self.assertEqual(self.index.read_text().count("**Origin**"), 1)
        self.assertEqual(len(self.archive.read_text().split("**Origin**")) - 1, 120)
        self.assertNotIn("obs-0000", self.cli("knowledge", "Origin"))
        self.assertIn("[archive]", self.cli("where", "obs-0000"))
        self.assertLess(self.index.stat().st_size, 1024)

    def test_fenced_examples_and_custom_layout(self):
        with self.index.open("a") as f:
            f.write("\n```md\n- **Example** Keep this.\n```\n")
        example = self.number("- **Example**")
        self.cli("knowledge", "--retire", example, "--expect", self.rev(), rc=1)
        self.index.write_text(self.index.read_text().replace("(F1).", "(F1).\n\n    Continuation text"))
        before = self.index.read_bytes()
        self.cli("knowledge", "--retire", self.first, "--expect", self.rev(), rc=1)
        self.assertEqual(before, self.index.read_bytes())
        self.assertFalse(self.archive.exists())

    def test_full_index_with_marker_cost(self):
        self.add("**Q** A")
        with self.index.open("a") as f:
            f.write("z" * (lab.INDEX_BYTES - self.index.stat().st_size))
        prior = self.index.read_bytes()
        self.assertIn("full", self.add("**New** Evidence", rc=1))
        self.assertEqual(prior, self.index.read_bytes())
        self.assertFalse(self.archive.exists())
        self.cli("knowledge", "--retire", self.number("- **Q**"), "--expect", self.rev())
        self.assertNotIn("**Q**", self.index.read_text())
        self.assertIn("**Q**", self.archive.read_text())
        self.add("**Q** B", rc=1)
        self.cli("knowledge", "--retire", self.first, "--expect", self.rev())
        self.assertLessEqual(self.index.stat().st_size, lab.INDEX_BYTES)

    def test_refuse_stale_record_or_page(self):
        self.cli("track", "rain", "--note", "Check X")
        args = ("status", "--track", "main", "--since-note")
        for i in range(13):
            self.cli("lesson", "--kind", "anomaly", "--summary", "Anomaly " + str(i))
        first = self.cli(*args)
        page = re.search(r"--page (\S+)", first)[1]
        self.cli("lesson", "--kind", "ruled_out", "--summary", "First answer withdrawn")
        self.assertIn("Stale", self.cli(*args, "--page", page, rc=1))

    def test_harness_limit(self):
        note = self.c / "HARNESS_NOTES.md"
        note.write_bytes(b"x" * lab.INDEX_BYTES)
        self.cli("lesson", "--kind", "harness", "--summary", "Wind instrument unplugged")
        self.assertEqual(note.stat().st_size, lab.INDEX_BYTES)
        self.assertIn("Wind instrument unplugged", self.cli("where", "instrument unplugged"))

    def test_unbounded_options_rejected_without_commit(self):
        old = (self.c / "TRUTH_MAP.json").read_bytes()
        self.cli("track", "rain", "--choice", "x" * 301, rc=1)
        self.cli("track", "rain", "--note", "x" * 401, rc=1)
        self.assertEqual(old, (self.c / "TRUTH_MAP.json").read_bytes())

    def test_examples_do_not_block_actual_questions(self):
        with self.index.open("a") as f:
            f.write(
                "\n```md\n" + lab.FINDINGS_START + "\n- **Separate** Demo\n" + lab.FINDINGS_END + "\n```\n"
            )
        self.assertNotIn("Separate", self.cli("knowledge"))
        self.add("**Separate** Real evidence [E4]")
        self.assertNotIn("Demo", self.cli("knowledge", "Separate"))
        self.assertIn("Real evidence", self.cli("knowledge", "Separate"))

    def test_mixed_markers_preserve_free_text(self):
        manual = "\nSample " + lab.AUTO_NOW_START + " more " + lab.AUTO_NOW_END + "\r\n"
        self.assertEqual(lab._manual_now(manual), manual)
        nested = "\n".join((lab.LEGACY_NOW_START, lab.AUTO_NOW_START, lab.LEGACY_NOW_END, lab.AUTO_NOW_END))
        with self.assertRaises(ValueError):
            lab._manual_now(nested)
        broken = self.c / "NOW.md"
        broken.write_text(nested)
        with redirect_stderr(io.StringIO()):
            lab._sync_now_md(self.root, lab._load_truth(self.root))
        self.assertEqual(broken.read_text(), nested)

    def test_legacy_never_edited(self):
        self.index.write_text("## Working definition\n- **Origin** Authored text.\n")
        self.assertIn("read only", self.cli("knowledge"))
        self.cli("knowledge", "--retire", "2", rc=1)
        self.assertIn("Authored text", self.index.read_text())

    def test_capacity_reserved_and_concurrent_manual_edit(self):
        with self.index.open("a") as f:
            f.write("x" * (lab.INDEX_BYTES - self.index.stat().st_size - 20))
        self.assertIn("full", self.add("**Q** A", rc=1))
        self.cli("knowledge", "--retire", self.first, "--expect", self.rev())
        self.assertLessEqual(self.index.stat().st_size, lab.INDEX_BYTES)
        path = self.c / "NOW.md"

        def render(*args, **kwargs):
            with path.open("a") as f:
                f.write("Late manual update.\n")
            return "Rendered."

        with patch.object(lab, "_render_now_auto_section", side_effect=render):
            lab._sync_now_md(self.root, lab._load_truth(self.root))
        self.assertIn("Late manual update.", path.read_text())

    def test_inline_code_before_fenced_markers(self):
        example = "\n".join(
            ("```inline```", "```md", lab.LEGACY_NOW_START, "Keep.", lab.LEGACY_NOW_END, "```")
        )
        self.assertEqual(lab._manual_now(example), example)
        page = self.c / "NOW.md"
        page.write_text(example)
        for _ in range(2):
            lab._sync_now_md(self.root, lab._load_truth(self.root))
            self.assertEqual(lab._manual_now(page.read_text()), example)


if __name__ == "__main__":
    unittest.main()

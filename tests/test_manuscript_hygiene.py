#!/usr/bin/env python3
"""Unit and CLI tests for cns-writing-skill / manuscript_hygiene.py (stdlib only)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
HYGIENE_PY = REPO_ROOT / "skills" / "cns-writing-skill" / "scripts" / "manuscript_hygiene.py"


class TestManuscriptHygiene(unittest.TestCase):
    def test_scan_handoff_discovery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "handoff"
            fig1 = root / "Fig1"
            (fig1 / "Extended_Data").mkdir(parents=True)
            (fig1 / "Source_Data").mkdir(parents=True)
            (root / "00_START_HERE_AI_GUIDE.md").write_text("# Guide\n", encoding="utf-8")
            (root / "01_OVERALL_STORY_AND_PLAN.md").write_text("# Story\n", encoding="utf-8")
            (root / "02_DATA_RESOURCES.md").write_text("# Resources\n", encoding="utf-8")
            (fig1 / "README.md").write_text("# Fig1 | Hero\n\n## 1. Scientific Role & Core Claim\nCore claim.\n", encoding="utf-8")
            (fig1 / "FIGURE_LEGENDS.md").write_text("# Fig. 1\n", encoding="utf-8")
            (fig1 / "Source_Data" / "INDEX.csv").write_text("panel,file,description,columns\n", encoding="utf-8")

            out = subprocess.check_output(
                [sys.executable, str(HYGIENE_PY), "--scan-handoff", str(root), "--json"],
                text=True,
            )
            data = json.loads(out)
            self.assertEqual(data["figure_count"], 1)
            self.assertIsNotNone(data["guide_doc"])
            self.assertIsNotNone(data["story_doc"])
            self.assertIsNotNone(data["data_resources_doc"])
            self.assertTrue(data["figures"][0]["has_readme"])
            self.assertTrue(data["figures"][0]["has_source_index"])

    def test_single_section_backref_tolerance_and_strict_whole_paper_checks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            sec1 = tdir / "sec1.md"
            sec2 = tdir / "sec2.md"
            bad_sec = tdir / "bad.tex"
            bib = tdir / "refs.bib"

            bib.write_text(
                '@article{smith2024,\n  title={Scaling Regimes},\n  author={Smith, A.},\n  year={2024},\n  doi={10.1000/test}\n}\n'
                '@article{unused2025,\n  title={Unused Work},\n  author={Lee, B.},\n  year={2025}\n}\n',
                encoding="utf-8",
            )
            sec1.write_text("As shown in Fig. 1a and Extended Data Fig. S1, devices scale cleanly [@smith2024].\n", encoding="utf-8")
            sec2.write_text("Returning to Fig. 1a, Fig. 2 demonstrates consistency across regimes.\n", encoding="utf-8")
            bad_sec.write_text("Results improve [VERIFY] using `inline code` in TeX with \\cite{missingKey}.\n", encoding="utf-8")

            # Single mid-paper draft should NOT fail on valid back-reference to Fig. 1a
            res_single = subprocess.run(
                [sys.executable, str(HYGIENE_PY), str(sec2), "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res_single.returncode, 0, res_single.stdout + res_single.stderr)
            self.assertTrue(json.loads(res_single.stdout)["ok"])

            # Whole-paper strict order + BibTeX check passes when clean (unused entry is advisory warning)
            res_strict = subprocess.run(
                [sys.executable, str(HYGIENE_PY), str(sec1), str(sec2), "--strict-order", "--bib", str(bib), "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res_strict.returncode, 0, res_strict.stdout + res_strict.stderr)
            sdata = json.loads(res_strict.stdout)
            self.assertTrue(sdata["ok"])
            self.assertEqual(sdata["bib_summary"]["cited_unique"], 1)
            self.assertEqual(sdata["bib_summary"]["uncited_count"], 1)

            # Out-of-order whole-paper check under --strict-order blocks with exit 1
            ooo_sec = tdir / "ooo.md"
            ooo_sec.write_text("Starting directly with Fig. 3a before introducing Fig. 1a violates order.\n", encoding="utf-8")
            res_ooo = subprocess.run(
                [sys.executable, str(HYGIENE_PY), str(ooo_sec), "--strict-order", "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res_ooo.returncode, 1)

            # Blocking placeholders, TeX backticks, and missing BibTeX keys fail cleanly
            res_bad = subprocess.run(
                [sys.executable, str(HYGIENE_PY), str(bad_sec), "--bib", str(bib), "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res_bad.returncode, 1)
            bdata = json.loads(res_bad.stdout)
            kinds = {err["kind"] for err in bdata["errors"]}
            self.assertEqual(kinds, {"placeholder", "stray_backtick", "missing_bib_key"})


if __name__ == "__main__":
    unittest.main(verbosity=2)

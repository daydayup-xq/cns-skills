#!/usr/bin/env python3
"""Unit and lifecycle tests for cns-results-figure-skill / cns_figure_kit.py."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "skills" / "cns-results-figure-skill" / "scripts"))
import cns_figure_kit as cns  # noqa: E402


class TestCNSFigureKit(unittest.TestCase):
    def tearDown(self) -> None:
        plt.close("all")

    def test_pruned_non_universal_helpers_absent(self) -> None:
        removed = (
            "panel_heading",
            "highlight_hero_row",
            "plot_box_jitter",
            "plot_paired_lines",
            "draw_score_table",
            "plot_mirrored_tracks",
            "draw_aligned_sequence",
            "TABLE_CMAP",
        )
        for name in removed:
            self.assertFalse(hasattr(cns, name), f"Non-universal helper '{name}' should not exist")

    def test_palette_continuity_cvd_and_rank_tiers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            pal = cns.ensure_project_palette(tpath, default_preset="coral_slate")
            pfile = tpath / "figures_final" / "palette.json"
            self.assertTrue(pfile.is_file())
            self.assertEqual(pal["name"], "coral_slate")

            # Custom colliding red-green pair triggers deuteranopia warning
            warn_path = cns.save_project_palette(
                tpath,
                {"name": "rg_check", "primary": "#B83B3A", "secondary": "#4B7E3A"},
            )
            warn_data = json.loads(warn_path.read_text(encoding="utf-8"))
            self.assertIn("contrast_warning", warn_data)

            # All 5 built-in presets pass deuteranopia separation checks cleanly
            for pname in cns.CNS_PALETTES:
                pf = cns.save_project_palette(tpath, pname)
                pdata = json.loads(pf.read_text(encoding="utf-8"))
                self.assertNotIn("contrast_warning", pdata, f"Preset {pname} raised unexpected CVD warning")

        cols = cns.rank_tier_colors(8, focal_idx=0, comparator_indices=(1,), palette="sapphire_amber")
        self.assertEqual(len(cols), 8)
        self.assertEqual(cols[0].upper(), cns.CNS_PALETTES["sapphire_amber"]["primary"].upper())
        self.assertEqual(cols[1].upper(), cns.CNS_PALETTES["sapphire_amber"]["secondary"].upper())
        self.assertEqual(len(set(cols[2:])), 6)

        self.assertEqual(cns.get_orthogonal_cmap("coral_slate", kind="sequential").N, 256)
        self.assertEqual(cns.get_orthogonal_cmap("emerald_teal", kind="diverging").N, 256)

    def test_raster_extent_preservation_and_qa_audits(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            arr = np.full((1800, 2400, 3), 90, dtype=np.uint8)
            img_path = tdir / "plate.png"
            Image.fromarray(arr).save(img_path)

            fig = cns.make_mm_figure(183.0, 96.0, journal="nature")
            ax_p = cns.ax_mm(fig, 12.0, 12.0, 60.0, 45.0, spines=())
            artist = cns.embed_raster_plate(ax_p, img_path, width_mm=60.0, height_mm=45.0, max_dpi=450)
            self.assertEqual(list(artist.get_extent()), [-0.5, 2399.5, 1799.5, -0.5])
            cns.add_roi_box(ax_p, xy=(1200, 800), width=400, height=300, label="ROI")
            cns.add_scale_bar(ax_p, length_data=400, label="50 µm", loc="lower right")

            ax_d = cns.ax_mm(fig, 86.0, 14.0, 74.0, 42.0)
            cns.panel_label(fig, "a", 6.0, 61.0)
            cns.panel_label(fig, "b", 80.0, 61.0)
            mesh = ax_d.pcolormesh(np.linspace(-1.0, 1.0, 16).reshape(4, 4), cmap=cns.get_orthogonal_cmap("coral_slate", "diverging"))
            cns.add_reference_line(ax_d, value=2.0, orientation="horizontal")
            cns.add_slim_colorbar(fig, mesh, 164.0, 14.0, 2.2, 42.0, label=r"$\log_{10}(\mathrm{Signal})$")

            sig = cns.plotted_data_signature(fig)
            audit = cns.export_and_audit(fig, tdir / "Fig1" / "Main", expected_data_sig=sig, strict=True)
            self.assertTrue(audit["ok"])
            self.assertTrue(Path(audit["outputs"]["pdf"]).is_file())
            self.assertTrue(Path(audit["outputs"]["svg"]).is_file())
            self.assertTrue(Path(audit["outputs"]["png"]).is_file())

            if cns._get_fitz() is not None:
                self.assertTrue(audit["pymupdf_available"])
                self.assertEqual(audit["fallback_fonts"], [])
                self.assertEqual(audit["outside_text"], [])
                self.assertEqual(audit["unicode_issues"], [])

                fig_cr = cns.make_mm_figure(100.0, 40.0, journal="nature")
                ax_c = cns.ax_mm(fig_cr, 10.0, 10.0, 80.0, 20.0)
                ax_c.plot([0, 1], [0, 1])
                ax_c.text(0.50, 1.04, "AlphaBeta", transform=ax_c.transAxes, ha="right", va="bottom", fontsize=7.0)
                ax_c.text(0.503, 1.04, "GammaDelta", transform=ax_c.transAxes, ha="left", va="bottom", fontsize=7.0)
                audit_cr = cns.export_and_audit(fig_cr, tdir / "Crowded" / "Main")
                self.assertTrue(len(audit_cr["crowded_labels"]) >= 1)

            # Outer blank > 16 mm hint works independently of PyMuPDF
            fig_sparse = cns.make_mm_figure(183.0, 100.0, journal="nature")
            ax_s = cns.ax_mm(fig_sparse, 26.0, 26.0, 100.0, 40.0)
            ax_s.plot([0, 1], [0, 1])
            audit_sparse = cns.export_and_audit(fig_sparse, tdir / "Sparse" / "Main")
            self.assertTrue(any("Outer blank margin >16 mm" in w for w in audit_sparse["warnings"]))

            # Graceful fallback when pymupdf is absent
            with mock.patch.object(cns, "_get_fitz", return_value=None):
                fb = cns.export_and_audit(fig, tdir / "Fallback" / "Main")
                self.assertTrue(fb["ok"])
                self.assertFalse(fb["pymupdf_available"])

    def test_cross_disciplinary_legend_completeness(self) -> None:
        legend_md = """# Fig. 1 | Physical Device & Clinical Cohort Validation

## Main Figure
Photothermal response across graphene resonators (n = 24 devices per geometry). Points show mean ± SD across three fabrication batches; significance between groups was evaluated using a two-sided Mann-Whitney U test with Benjamini-Hochberg FDR control (P = 0.0012). Error bars represent 95% CI across independent fabricated batches, measurements, and trials under uniform calibration conditions.

## Extended Data Fig. ED01 | Cohort Replication
Replication across subjects (n = 120 subjects across three independent validation cohorts assayed under identical calibration protocols). Boxplots show median and IQR with 1.5x IQR whiskers; all panels are descriptive with individual subject measurements overlaid cleanly across all three independent validation cohorts and runs.
"""
        res = cns.check_legend_completeness(legend_md, min_words=45, max_words=280)
        self.assertEqual(res["block_count"], 2)
        self.assertTrue(res["has_sample_size"])
        self.assertTrue(res["has_dispersion"])
        self.assertEqual(res["warnings"], [])

    def test_lifecycle_archival_cleanup_and_handoff(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            rel = tdir / "figures_final"
            f1 = cns.ensure_fig_bundle(rel, "Fig1")
            f2 = cns.ensure_fig_bundle(rel, "Fig2")
            readme_txt = cns.format_fig_readme(
                fig_id="Fig1",
                title="Resonator Scaling",
                question_and_claim="Resonator quality factor increases monotonically with perimeter-to-area ratio.",
                setup_and_samples="24 fabricated devices measured across 3 independent batches.",
                panel_rows=[{"panel": "a", "task": "Q vs P/A (n = 24)", "values": "+38%, R2 = 0.91", "takeaway": "Geometric scaling holds."}],
                claim_guardrails=["Scope limited to ambient vacuum calibration."],
            )
            (f1 / "README.md").write_text(readme_txt, encoding="utf-8")

            fig = cns.make_mm_figure(89.0, 60.0)
            ax = cns.ax_mm(fig, 12.0, 12.0, 68.0, 40.0)
            ax.plot([0, 1], [1, 2])
            cns.export_and_audit(fig, f1 / "Main")
            cns.export_and_audit(fig, f2 / "Main")

            (f1 / "Source_Data" / "panel_a.csv").write_text("x,y\n0,1\n1,2\n", encoding="utf-8")
            cns.write_source_data_index(f1, [{"panel": "a", "file": "panel_a.csv", "description": "Scaling data", "columns": "x,y"}])
            self.assertEqual(len(cns.verify_source_data_index(f1)), 1)

            snap = cns.snapshot_untouched_figures(rel, exclude_figs=["Fig2"])
            archived = cns.archive_superseded_figure(rel, "Fig2", tag="v1")
            self.assertIsNotNone(archived)
            cns.verify_untouched_figures(rel, snap)

            (rel / "Fig2" / "Main_draft.png").write_bytes(b"tmp")
            removed = cns.cleanup_scratch_files(rel)
            self.assertIn("Fig2/Main_draft.png", removed)

            handoff = cns.build_ai_handoff_package(rel, tdir / "handoff_pkg", zip_out=tdir / "handoff_pkg.zip")
            self.assertEqual(handoff["figure_count"], 2)
            self.assertTrue((tdir / "handoff_pkg" / "00_START_HERE_AI_GUIDE.md").is_file())
            self.assertTrue((tdir / "handoff_pkg.zip").is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)

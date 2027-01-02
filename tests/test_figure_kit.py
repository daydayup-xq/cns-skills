#!/usr/bin/env python3
"""Unit and lifecycle tests for cns-figure-skill / cns_figure_kit.py."""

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
sys.path.insert(0, str(REPO_ROOT / "skills" / "cns-figure-skill" / "scripts"))
import cns_figure_kit as cns  # noqa: E402


class TestCNSFigureKit(unittest.TestCase):
    def tearDown(self) -> None:
        plt.close("all")

    def test_print_family_selection_and_readable_sizes(self) -> None:
        import cns_fig1_kit as fig1
        from types import SimpleNamespace

        with mock.patch.dict("os.environ", CNS_FIGURE_FONT=""):
            faces = [SimpleNamespace(name=n) for n in ("Times New Roman", "Arial")]
            with mock.patch.object(cns.font_manager.fontManager, "ttflist", faces):
                self.assertEqual(cns.figure_font(), "Arial")
                faces.pop()
                self.assertEqual(cns.figure_font(), "Times New Roman")
                faces.clear()
                with self.assertWarns(UserWarning):
                    self.assertEqual(cns.figure_font(), "Nimbus Sans")
        with mock.patch.dict("os.environ", CNS_FIGURE_FONT="Missing font XYZ"):
            with self.assertRaises(ValueError):
                cns.figure_font()
        with mock.patch.dict("os.environ", CNS_FIGURE_FONT="DejaVu Sans"), tempfile.TemporaryDirectory() as tmp:
            fig = cns.make_mm_figure(89, 66)
            ax = cns.ax_mm(fig, 15, 14, 65, 42)
            ax.plot([0, 1], [1, 2], label="Reference")
            ax.set_xlabel("Time")
            ax.set_title("Response")
            legend = ax.legend()
            fig.canvas.draw()
            self.assertEqual(ax.xaxis.label.get_fontfamily(), ["DejaVu Sans"])
            self.assertEqual([a.get_fontsize() for a in (ax.title, ax.xaxis.label,
                             ax.get_xticklabels()[0], legend.get_texts()[0])], [8, 7.5, 6.5, 6.5])
            path = Path(tmp) / "test.html"
            path.write_text(fig1.wrap_cns_svg_html('<svg viewBox="0 0 400 200"></svg>'))
            svg = fig1.extract_standalone_svg(path, path.with_suffix(".svg"))
            self.assertIn("font-family: 'DejaVu Sans'", svg.read_text())
            self.assertNotIn("data:font/ttf", svg.read_text())
        cns.install_cns_style()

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

            # All 28 built-in presets pass deuteranopia separation checks cleanly
            for pname in cns.CNS_PALETTES:
                pf = cns.save_project_palette(tpath, pname)
                pdata = json.loads(pf.read_text(encoding="utf-8"))
                self.assertNotIn("contrast_warning", pdata, f"Preset {pname} raised unexpected CVD warning")

        cols = cns.rank_tier_colors(8, focal_idx=0, comparator_indices=(1,), palette="cobalt_flame")
        self.assertEqual(len(cols), 8)
        self.assertEqual(cols[0].upper(), cns.CNS_PALETTES["cobalt_flame"]["primary"].upper())
        self.assertEqual(cols[1].upper(), cns.CNS_PALETTES["cobalt_flame"]["secondary"].upper())
        self.assertEqual(len(set(cols[2:])), 6)

        self.assertEqual(cns.get_orthogonal_cmap("coral_slate", kind="sequential").N, 256)
        self.assertEqual(cns.get_orthogonal_cmap("abyssal_teal", kind="diverging").N, 256)
        for pure_blue in ("sapphire_amber", "okabe_ito_cns", {"name": "cu_ag", "primary": "#235B8C"}):
            self.assertEqual(cns.get_orthogonal_cmap(pure_blue, kind="sequential").name, "cns_ortho_seq_teal")
        for true_teal in ("emerald_teal", "phylogeny_jewel", "abyssal_teal"):
            self.assertEqual(cns.get_orthogonal_cmap(true_teal, kind="sequential").name, "cns_ortho_seq_indigo")

    def test_curated_palette_library_and_random_lock(self) -> None:
        import re

        hex_re = re.compile(r"^#[0-9A-Fa-f]{6}$")
        required_keys = (
            "name",
            "style",
            "disciplines",
            "primary",
            "secondary",
            "accent",
            "positive",
            "negative",
            "neutral",
            "muted",
            "ink",
            "line",
            "grid",
            "categorical",
        )
        color_keys = ("primary", "secondary", "accent", "positive", "negative", "neutral", "muted", "ink", "line", "grid")

        self.assertEqual(len(cns.CNS_PALETTES), 28)
        for legacy in ("coral_slate", "sapphire_amber", "emerald_teal", "iris_rose", "okabe_ito_cns"):
            self.assertIn(legacy, cns.CNS_PALETTES)
        for added in ("mint_sea_salt", "coral_sunset", "glacier_blues", "iris_garden", "lime_oolong", "twilight_bay"):
            self.assertIn(added, cns.CNS_PALETTES)
        for pname, pal in cns.CNS_PALETTES.items():
            for rk in required_keys:
                self.assertIn(rk, pal, f"{pname} missing key '{rk}'")
            self.assertEqual(pal["name"], pname)
            self.assertTrue(pal["disciplines"], f"{pname} has empty disciplines")
            for ck in color_keys:
                self.assertRegex(pal[ck], hex_re, f"{pname}.{ck} invalid HEX: {pal[ck]!r}")
            self.assertGreaterEqual(len(pal["categorical"]), 5, f"{pname} needs >=5 categorical hues")
            for hx in pal["categorical"]:
                self.assertRegex(hx, hex_re, f"{pname}.categorical invalid HEX: {hx!r}")
            self.assertEqual(cns.get_orthogonal_cmap(pname, kind="sequential").N, 256)
            self.assertEqual(cns.get_orthogonal_cmap(pname, kind="diverging").N, 256)
            self.assertEqual(cns.make_palette_diverging_cmap(pname).N, 256)

        # Constrained random picker honors discipline & seed deterministically
        picked = cns.pick_curated_palette(discipline="energy-env", seed=42)
        self.assertIn("energy-env", picked["disciplines"])
        self.assertEqual(picked["name"], cns.pick_curated_palette(discipline="energy-env", seed=42)["name"])

        # sample_distinct_palettes spreads across distinct style families
        sampled = cns.sample_distinct_palettes(n=3, seed=7)
        self.assertEqual(len(sampled), 3)
        self.assertEqual(len({p["name"] for p in sampled}), 3)
        self.assertEqual(len({p["style"] for p in sampled}), 3)

        # ensure_project_palette(default_preset="auto") picks once and stays immutable
        with tempfile.TemporaryDirectory() as tmp_auto:
            tpath = Path(tmp_auto)
            first = cns.ensure_project_palette(tpath, default_preset="auto", discipline="bio-med", seed=123)
            self.assertIn(first["name"], cns.CNS_PALETTES)
            self.assertTrue((tpath / "figures_final" / "palette.json").is_file())
            second = cns.ensure_project_palette(tpath, default_preset="auto", discipline="phys-eng", seed=999)
            self.assertEqual(second["name"], first["name"])
            self.assertEqual(second["primary"], first["primary"])
            self.assertEqual(second, first)

        # Custom subject-native palette mapping locks once on unlocked workspace and stays immutable
        with tempfile.TemporaryDirectory() as tmp_custom:
            tpath = Path(tmp_custom)
            custom = {"name": "anatomy_natural", "primary": "#B54A4A", "secondary": "#3A6EA5"}
            locked = cns.ensure_project_palette(tpath, default_preset=custom)
            self.assertEqual(locked["name"], "anatomy_natural")
            self.assertEqual(locked["primary"], "#B54A4A")
            self.assertTrue((tpath / "figures_final" / "palette.json").is_file())
            reloaded = cns.ensure_project_palette(tpath, default_preset="coral_slate")
            self.assertEqual(reloaded, locked)

        # Self-scraping guard: executing builder script inside figures_final/Fig1/ must not override default_preset
        with tempfile.TemporaryDirectory() as tmp_self:
            tpath = Path(tmp_self)
            self_script = tpath / "figures_final" / "Fig1" / "build_fig1.py"
            self_script.parent.mkdir(parents=True, exist_ok=True)
            self_script.write_text('STROKE = "#7B3926"\nFILL = "#9A6412"\n', encoding="utf-8")
            custom = {"name": "anatomy_native", "primary": "#9C4A42", "secondary": "#1F7A73"}
            with mock.patch.object(sys, "argv", [str(self_script)]):
                locked = cns.ensure_project_palette(tpath, default_preset=custom)
            self.assertEqual(locked["name"], "anatomy_native")
            self.assertEqual(locked["primary"], "#9C4A42")

        # Conference journal preset works cleanly in Mode 2
        self.assertIn("conference", cns.JOURNAL_PRESETS)
        try:
            cns.install_cns_style("conference")
            fig_conf = cns.make_mm_figure(170.0, 80.0, journal="conference")
            self.assertEqual(fig_conf.get_figwidth() * 25.4, 170.0)
            plt.close(fig_conf)
        finally:
            cns.install_cns_style("nature")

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

        # Nature house style lowercase s.d. and s.e.m. are recognized as dispersion cues
        for cue in ("mean ± 1 s.d.", "mean ± s.e.m."):
            nat_leg = (
                f"## Figure 2 | Scaling\n"
                f"Values across independent runs (n = 12 folds) are plotted as {cue}. All panels are descriptive."
            )
            nat_res = cns.check_legend_completeness(nat_leg, min_words=10, max_words=280)
            self.assertTrue(nat_res["has_dispersion"], f"Failed to detect dispersion cue in: {cue}")
            self.assertEqual(nat_res["warnings"], [])

    def test_signature_tracks_geometry_and_masks_without_display_layout(self):
        fig, ax = plt.subplots()
        bars = ax.bar([1, 2], [2, 3])
        lines = ax.errorbar([1], [2], yerr=[1])[2][0]
        band = ax.fill_between([1, 2], [0, 1], [2, 3])
        image = ax.imshow(np.zeros((2, 2)))
        sig = cns.plotted_data_signature(fig)
        fig.set_size_inches(7, 3)
        ax.set_xlim(-2, 5)
        fig.canvas.draw()
        self.assertEqual(sig, cns.plotted_data_signature(fig))
        for change in (
            lambda: bars[0].set_height(4),
            lambda: lines.set_segments([[(1, 0), (1, 4)]]),
            lambda: band.set_verts([[(1, 0), (2, 1), (2, 5), (1, 2)]]),
            lambda: image.set_data(np.ma.array(np.zeros((2, 2)), mask=[[1, 0], [0, 0]])),
        ):
            change()
            new = cns.plotted_data_signature(fig)
            self.assertNotEqual(sig, new)
            sig = new

    def test_scalar_raster_preserves_range_and_aspect(self):
        for dtype in (np.float32, np.uint16):
            _, ax = plt.subplots()
            data = np.array([[0, 300], [1000, 4000]], dtype=dtype)
            plate = cns.embed_raster_plate(ax, data, 40, 15)
            np.testing.assert_array_equal(plate.get_array(), data)
            self.assertEqual(ax.get_aspect(), 1)
            large = np.repeat(np.repeat(data, 100, axis=0), 100, axis=1)
            plate = cns.embed_raster_plate(ax, large, 2, 2, aspect="auto")
            self.assertEqual(ax.get_aspect(), "auto")
            self.assertLess(plate.get_array().shape[0], 200)
            self.assertGreater(plate.get_array().max(), 1000)

    def test_handoff_rebuild_excludes_retracted_and_stale_files(self):
        import zipfile

        with tempfile.TemporaryDirectory() as tmp:
            release, out, archive = (Path(tmp) / name for name in ("release", "handoff", "handoff.zip"))
            fig = cns.ensure_fig_bundle(release, "Fig1")
            withdrawn = cns.ensure_fig_bundle(release, "Fig2")
            (withdrawn / "Main.png").write_bytes(b"png")
            csv = fig / "Source_Data/values.csv"
            csv.write_text("value\n3\n")
            cns.build_ai_handoff_package(release, out, archive)
            self.assertTrue((out / "Fig2/Main.png").is_file())
            self.assertTrue((out / "Fig1/Source_Data/values.csv").is_file())
            with mock.patch.object(cns.shutil, "copy2", side_effect=OSError("copy failed")):
                with self.assertRaises(OSError):
                    cns.build_ai_handoff_package(release, out)
            self.assertTrue((out / "Fig1/Source_Data/values.csv").is_file())
            withdrawn.rename(release / "withdrawn")
            (release / "Main_Figures_All.pdf").write_bytes(b"old")
            cns.build_ai_handoff_package(release, out, archive, max_source_file_mb=0)
            with zipfile.ZipFile(archive) as zf:
                for stale in ("Fig2/Main.png", "Fig1/Source_Data/values.csv", "Main_Figures_All.pdf"):
                    self.assertFalse((out / stale).exists())
                    self.assertNotIn("handoff/" + stale, zf.namelist())
            for target in (release, fig, release / "withdrawn", Path(tmp)):
                with self.assertRaises(ValueError):
                    cns.build_ai_handoff_package(release, target)
            self.assertTrue(csv.is_file())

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
            self.assertIn("Source_Data/INDEX.csv", readme_txt)
            mode1_readme = cns.format_fig_readme(
                fig_id="Fig1",
                title="Conceptual Overview",
                question_and_claim="Overview schematic.",
                setup_and_samples="Pure conceptual figure.",
                panel_rows=[{"panel": "a", "task": "Overview", "values": "Conceptual", "takeaway": "Shows mechanism."}],
                include_source_data=False,
            )
            self.assertNotIn("Source_Data/INDEX.csv", mode1_readme)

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

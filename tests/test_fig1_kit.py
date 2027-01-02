#!/usr/bin/env python3
"""Unit tests for cns-figure-skill Mode 1 / cns_fig1_kit.py."""

from __future__ import annotations

import http.client
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "skills" / "cns-figure-skill" / "scripts"))
import cns_fig1_kit as fig1  # noqa: E402


class TestCNSFig1Kit(unittest.TestCase):
    def test_gallery_search_mock_and_offline_fallback(self) -> None:
        fake_payload = {
            "items": [
                {
                    "doc": 72,
                    "title": "Structure-guided sequence model",
                    "journal": "Nature",
                    "family": "nature",
                    "tier": "flagship",
                    "img": "https://example.org/fig1.png",
                }
            ]
        }
        with mock.patch.object(fig1, "_fetch_json", return_value=fake_payload) as mf:
            res = fig1.search_gallery_inspiration(discipline="bio-med", pattern="pipeline", limit=3)
            self.assertTrue(res["ok"])
            self.assertEqual(res["count"], 1)
            self.assertIn("hero-disc-bio-med-pat-pipeline.json", res["endpoint"])
            mf.assert_called_once()

        with mock.patch.object(fig1, "_fetch_json", side_effect=urllib.error.URLError("offline")):
            off = fig1.search_gallery_inspiration(discipline="ai-comp", pattern="mechanism")
            self.assertFalse(off["ok"])
            self.assertEqual(off["items"], [])

        with mock.patch.object(fig1, "_fetch_json", return_value=fake_payload) as mf_topic:
            topic_res = fig1.search_gallery_inspiration(topic="Carbon Capture", limit=3)
            self.assertTrue(topic_res["ok"])
            self.assertIn("api/v1/search/topics/carbon-capture.json", topic_res["endpoint"])
            mf_topic.assert_called_once()

        with mock.patch.object(fig1, "_fetch_json", side_effect=http.client.InvalidURL("bad url")):
            bad_url = fig1.search_gallery_inspiration(topic="Carbon Capture")
            self.assertFalse(bad_url["ok"])
            self.assertEqual(bad_url["items"], [])

        # Domain-preserving fallback: keep energy-env items when Science shard is absent (do not fetch hero-fam-science.json)
        nature_energy_payload = {
            "items": [
                {
                    "id": "nature-2026-env-1",
                    "title": "Arctic sea-ice retreat feedback",
                    "j": "Nature",
                    "fam": "nature",
                    "tier": "flagship",
                    "disc": "energy-env",
                    "pat": "mechanism",
                    "img": "https://example.org/arctic.png",
                }
            ]
        }
        with mock.patch.object(fig1, "_fetch_json", return_value=nature_energy_payload) as mf_fb:
            fb_res = fig1.search_gallery_inspiration(
                discipline="energy-env", pattern="mechanism", target_venue="Science", limit=3
            )
            self.assertTrue(fb_res["ok"])
            self.assertTrue(fb_res["fallback_used"])
            self.assertEqual(fb_res["items"][0]["discipline"], "energy-env")
            self.assertNotIn("hero-fam-science.json", fb_res["endpoint"])
            mf_fb.assert_called_once()

        # Magic-byte format detection saves WebP bytes with .webp suffix even when URL lacks .webp
        class _FakeResp:
            def __init__(self, data: bytes) -> None:
                self._data = data

            def read(self) -> bytes:
                return self._data

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        webp_bytes = b"RIFF\x10\x00\x00\x00WEBPVP8 " + b"\x00" * 16
        with tempfile.TemporaryDirectory() as tmp_dl:
            with mock.patch.object(fig1.urllib.request, "urlopen", return_value=_FakeResp(webp_bytes)):
                saved = fig1.download_gallery_refs(
                    [{"id": "env_webp", "img": "https://example.org/figure_no_ext"}],
                    Path(tmp_dl),
                    limit=1,
                )
            self.assertEqual(len(saved), 1)
            self.assertTrue(saved[0]["path"].endswith(".webp"), f"Expected .webp path, got {saved[0]['path']}")
            self.assertTrue(Path(saved[0]["path"]).is_file())

        # Target-venue routing: CNS flagship default, CNS sub-journal match, external venue -> web-search
        self.assertEqual(fig1.resolve_gallery_venue(None)["tier"], "flagship")
        self.assertTrue(fig1.resolve_gallery_venue("Nature Methods")["in_gallery"])
        self.assertEqual(fig1.resolve_gallery_venue("Nature Methods")["family"], "nature")
        self.assertTrue(fig1.resolve_gallery_venue("Immunity")["in_gallery"])
        self.assertEqual(fig1.resolve_gallery_venue("Immunity")["family"], "cell")
        ext = fig1.search_gallery_inspiration(discipline="ai-comp", pattern="pipeline", target_venue="ICLR 2026")
        self.assertTrue(ext["ok"])
        self.assertFalse(ext["venue_in_gallery"])
        self.assertEqual(ext["reference_source"], "web-search")
        self.assertEqual(ext["items"], [])

    def test_flood_fill_icon_slicing_preserves_internal_white(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            # Horizontal 2-icon sheet on pure white; left icon is a dark hollow ring enclosing pure white center
            sheet = np.full((200, 400, 3), 255, dtype=np.uint8)
            sheet[40:160, 40:160] = (46, 100, 149)
            sheet[70:130, 70:130] = (255, 255, 255)  # interior white lumen MUST stay opaque!
            sheet[50:150, 240:340] = (201, 91, 72)
            sheet_path = tdir / "icons_sheet.png"
            Image.fromarray(sheet).save(sheet_path)

            sliced = fig1.slice_icon_sheet(sheet_path, tdir / "icons", names=["hollow_cell", "solid_block"])
            self.assertEqual(set(sliced.keys()), {"hollow_cell", "solid_block"})
            self.assertTrue(sliced["hollow_cell"]["data_uri"].startswith("data:image/png;base64,"))

            with Image.open(sliced["hollow_cell"]["out_path"]) as im:
                self.assertEqual(im.mode, "RGBA")
                arr = np.asarray(im)
                # Exterior corner transparent, interior white center opaque!
                self.assertEqual(int(arr[0, 0, 3]), 0)
                cy, cx = arr.shape[0] // 2, arr.shape[1] // 2
                self.assertEqual(int(arr[cy, cx, 3]), 255)

    def test_nimbus_font_embedding_wrapper_svg_extract_and_audit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            css = fig1.build_nimbus_font_face_css(inline_base64=True)
            self.assertIn("font-family: 'Nimbus Sans'", css)
            self.assertTrue("data:font/ttf;base64," in css or "data:font/otf;base64," in css)

            scale = fig1.compute_svg_font_scale(width_mm=183.0, viewbox_width=1120.0)
            self.assertAlmostEqual(scale["width_pt"], 518.74, places=1)
            self.assertGreater(scale["recommended_body_px_6_5pt"], 12.0)

            clean_svg = (
                '<svg viewBox="0 0 1120 760" xmlns="http://www.w3.org/2000/svg">'
                '<rect x="20" y="20" width="200" height="80" rx="8" fill="#F5F8FB"/>'
                '<text x="24" y="34" font-size="17" font-weight="700" fill="#111827">a</text>'
                '<text x="48" y="64" font-size="14" fill="#111827">Unified encoder</text>'
                '<image x="300" y="40" width="80" height="80" preserveAspectRatio="xMidYMid meet" href="data:image/png;base64,AA=="/>'
                "</svg>"
            )
            html_str = fig1.wrap_cns_svg_html(clean_svg, width_mm=183.0, journal="nature", embed_fonts=True)
            self.assertIn("@page { size: 183.00mm", html_str)
            html_path = tdir / "clean.html"
            html_path.write_text(html_str, encoding="utf-8")

            audit = fig1.audit_svg_html(html_path, journal="nature", width_mm=183.0)
            self.assertTrue(audit["ok"], f"Unexpected errors: {audit['errors']}")
            self.assertTrue(audit["has_nimbus_font"])
            self.assertTrue(audit["has_embedded_font_face"])
            self.assertEqual(audit["warnings"], [], f"Unexpected warnings: {audit['warnings']}")

            svg_out = fig1.extract_standalone_svg(html_path, tdir / "Main.svg", embed_fonts=True)
            self.assertTrue(svg_out.is_file())
            self.assertIn("@font-face", svg_out.read_text(encoding="utf-8"))

            # Audit must catch tiny fonts, oversized banners, raw Unicode subscripts, missing preserveAspectRatio, and outside text
            bad_svg = (
                '<svg viewBox="0 0 1120 760" xmlns="http://www.w3.org/2000/svg">'
                '<text x="40" y="30" font-size="32">Figure 1 Overview</text>'
                '<text x="40" y="100" font-size="7">H₂O · tiny</text>'
                '<text x="40" y="130" font-size="14">Step 1 · Step 2</text>'
                '<text x="1200" y="100" font-size="14">Out of bounds</text>'
                '<image x="50" y="150" width="60" height="60" href="data:image/png;base64,AA=="/>'
                "</svg>"
            )
            bad_path = tdir / "bad.svg"
            bad_path.write_text(bad_svg, encoding="utf-8")
            bad_audit = fig1.audit_svg_html(bad_path, journal="nature", width_mm=183.0)
            self.assertFalse(bad_audit["ok"])
            self.assertTrue(len(bad_audit["tiny_fonts"]) >= 1)
            self.assertTrue(len(bad_audit["oversized_fonts"]) >= 1)
            self.assertTrue(len(bad_audit["unicode_issues"]) >= 1)
            self.assertTrue(len(bad_audit["banner_leaks"]) >= 1)
            self.assertTrue(len(bad_audit["outside_text"]) >= 1)
            self.assertEqual(len(bad_audit["middle_dot_labels"]), 2)

            # Headless render graceful fallback when browser absent
            with mock.patch.object(fig1, "_find_headless_browser", return_value=None):
                ren = fig1.render_html_to_pdf_png(html_path, tdir / "out", stem="Main")
                self.assertFalse(ren["rendered"])
                self.assertTrue(Path(ren["svg"]).is_file())

            # Real headless Chrome + PyMuPDF print audit (zero Type 3, exact width, collision detection)
            if fig1._find_headless_browser() is not None and fig1._get_fitz() is not None:
                ren_real = fig1.render_html_to_pdf_png(html_path, tdir / "real_out", stem="Main", dpi=150)
                self.assertTrue(ren_real["rendered"])
                pdf_audit = fig1.audit_pdf_print(ren_real["pdf"], expected_width_mm=183.0, journal="nature")
                self.assertTrue(pdf_audit["ok"], f"PDF audit errors: {pdf_audit['errors']}")
                self.assertEqual(pdf_audit["type3_count"], 0, f"Unexpected Type 3 fonts: {pdf_audit}")
                self.assertEqual(pdf_audit["text_collisions"], [])

                # Intentionally colliding labels must be caught by audit_pdf_print
                col_svg = (
                    '<svg viewBox="0 0 1120 400" xmlns="http://www.w3.org/2000/svg">'
                    '<text x="100" y="100" font-size="14" fill="#111827">Alpha Label</text>'
                    '<text x="108" y="102" font-size="14" fill="#111827">Beta Overlap</text>'
                    "</svg>"
                )
                col_html = tdir / "col.html"
                col_html.write_text(fig1.wrap_cns_svg_html(col_svg, width_mm=183.0, journal="nature"), encoding="utf-8")
                col_ren = fig1.render_html_to_pdf_png(col_html, tdir / "col_out", stem="Col", dpi=100)
                self.assertTrue(col_ren["rendered"])
                col_audit = fig1.audit_pdf_print(col_ren["pdf"], expected_width_mm=183.0, journal="nature")
                self.assertFalse(col_audit["ok"])
                self.assertTrue(len(col_audit["text_collisions"]) >= 1)

    def test_contact_sheet_and_side_by_side_diff(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            a = np.full((300, 400, 3), 255, dtype=np.uint8)
            a[60:220, 80:260] = (46, 100, 149)
            p_a = tdir / "opt_a.png"
            Image.fromarray(a).save(p_a)

            b = np.full((300, 400, 3), 255, dtype=np.uint8)
            b[80:240, 120:300] = (201, 91, 72)
            p_b = tdir / "opt_b.png"
            Image.fromarray(b).save(p_b)

            sheet = fig1.make_concept_contact_sheet([p_a, p_b], tdir / "sheet.png", labels=["A", "B"], cols=2, tile_width=320)
            self.assertTrue(sheet.is_file())
            long_lbl = "Variant 1 — V1 Open Technical Linework x Multi-Panel | Palette: arctic_amazon_editorial (#1F5F8B / #C96A2E / #3D8B6E) — Extended Description"
            self.assertGreaterEqual(len(long_lbl), 140)
            long_sheet = fig1.make_concept_contact_sheet([p_a, p_b], tdir / "sheet_long.png", labels=[long_lbl, long_lbl], cols=2, tile_width=320)
            self.assertTrue(long_sheet.is_file())
            diff_path = fig1.make_side_by_side_diff(p_a, p_b, tdir / "diff.png")
            self.assertTrue(diff_path.is_file())

    def test_optional_pptx_builders_and_anti_cheat_audit(self) -> None:
        with mock.patch.object(fig1, "_get_pptx", return_value=None):
            self.assertFalse(fig1.pptx_available())
            with self.assertRaises(ImportError):
                fig1.make_cns_pptx(183.0, 130.0)

        if not fig1.pptx_available():
            self.skipTest("python-pptx not installed in this environment")

        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            prs, slide = fig1.make_cns_pptx(width_mm=183.0, height_mm=130.0, canvas_scale=1.0)
            fig1.add_mm_shape(slide, 4.0, 4.0, 80.0, 50.0, shape_type="rounded", fill_hex="#F3F6F9", line_hex=None)
            fig1.add_mm_textbox(slide, 5.0, 5.0, 10.0, 6.0, "a", font_pt=8.0, bold=True)
            fig1.add_mm_textbox(slide, 16.0, 10.0, 50.0, 10.0, "Multimodal encoder", font_pt=6.5)
            fig1.add_mm_arrow(slide, 68.0, 20.0, 90.0, 20.0, color_hex="#2E6495", line_pt=0.75)

            motif = np.full((120, 120, 3), 200, dtype=np.uint8)
            motif_path = tdir / "small_motif.png"
            Image.fromarray(motif).save(motif_path)
            fig1.add_mm_picture(slide, motif_path, x_mm=100.0, y_mm=12.0, w_mm=28.0, h_mm=28.0)

            clean_pptx = tdir / "clean.pptx"
            prs.save(clean_pptx)
            audit = fig1.audit_pptx_figure(clean_pptx, expected_width_mm=183.0)
            self.assertTrue(audit["ok"], f"Unexpected errors: {audit['errors']}")
            self.assertFalse(audit["full_image_paste_detected"])

            prs_bad, slide_bad = fig1.make_cns_pptx(width_mm=183.0, height_mm=130.0)
            fig1.add_mm_picture(slide_bad, motif_path, x_mm=0.0, y_mm=0.0, w_mm=180.0, h_mm=128.0)
            bad_pptx = tdir / "bad.pptx"
            prs_bad.save(bad_pptx)
            audit_bad = fig1.audit_pptx_figure(bad_pptx, expected_width_mm=183.0)
            self.assertFalse(audit_bad["ok"])
            self.assertTrue(audit_bad["full_image_paste_detected"])

    def test_track_a_flood_fill_icon_and_add_rgba_icon_exact_mm(self) -> None:
        import matplotlib.pyplot as plt
        import cns_figure_kit as cns

        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            # Dark ring with bright white interior highlight on #FFFFFF background
            arr = np.full((120, 120, 3), 255, dtype=np.uint8)
            arr[20:100, 20:100] = (46, 100, 149)
            arr[45:75, 45:75] = (255, 255, 255)
            raw_p = tdir / "ring_icon.png"
            Image.fromarray(arr).save(raw_p)

            cropped, _ = cns.crop_white_bg_icon(raw_p, remove_bg=True)
            self.assertEqual(cropped[0, 0, 3], 0)
            ch, cw = cropped.shape[:2]
            self.assertGreater(cropped[ch // 2, cw // 2, 3], 240)

            cns.install_cns_style()
            fig = cns.make_mm_figure(89.0, 50.0)
            ax = cns.ax_mm(fig, 10.0, 10.0, 68.0, 32.0)
            ax.set_xlim(0, 10)
            ax.set_ylim(0, 10)
            cns.add_rgba_icon(ax, cropped, xy=(5.0, 5.0), width_mm=8.0)
            pdf_p = tdir / "icon_test.pdf"
            fig.savefig(pdf_p, dpi=300)
            plt.close(fig)
            self.assertTrue(pdf_p.is_file())
            fitz = cns._get_fitz()
            if fitz is not None:
                doc = fitz.open(str(pdf_p))
                imgs = doc[0].get_image_info(xrefs=True)
                doc.close()
                self.assertGreaterEqual(len(imgs), 1)
                bbox = imgs[0]["bbox"]
                w_mm = (bbox[2] - bbox[0]) * 25.4 / 72.0
                self.assertAlmostEqual(w_mm, 8.0, delta=0.4)

    def test_wrap_prefer_truetype_and_descriptive_legend_zero_warnings(self) -> None:
        import cns_figure_kit as cns

        scale = fig1.compute_svg_font_scale(width_mm=170.0, viewbox_width=1000.0)
        self.assertIn("recommended_min_stroke_px_0_4pt", scale)
        self.assertGreater(scale["recommended_min_stroke_px_0_4pt"], 0.0)

        svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 500"><text x="20" y="40" font-size="16">Hello</text></svg>'
        wrapped = fig1.wrap_cns_svg_html(svg, width_mm=170.0, journal="conference", embed_fonts=True, prefer_truetype=True)
        self.assertIn("@font-face", wrapped)

        legend_md = (
            "# Figure Legends\n\n"
            "## Figure 1 | Conceptual overview of deep ocean carbon pump\n\n"
            + " ".join(["Conceptual mechanistic pathway showing euphotic carbon fixation, mineral ballast protection, mesopelagic attenuation, oxycline transit, and bathypelagic sequestration under ocean warming."] * 7)
            + " All panels are descriptive."
        )
        leg = cns.check_legend_completeness(legend_md, descriptive_only=True)
        self.assertEqual(leg["block_count"], 1)
        self.assertEqual(leg["warnings"], [], f"Unexpected descriptive Mode 1 legend warnings: {leg['warnings']}")

    def test_office_materializes_only_arrowheads(self):
        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50"><defs>'
            '<marker id="stop"><path d="M 5 0 L 5 8" stroke="black"/></marker>'
            '<marker id="dot"><circle cx="5" cy="5" r="3"/></marker>'
            '<marker id="arr"><polygon points="0,0 9,4 0,8"/></marker>'
            + fig1.svg_arrow_marker_def("kit") + '</defs>'
            '<line x2="50" marker-start="url(#stop)" marker-end="url(#arr)"/>'
            '<line x2="75" marker-start="url(#kit)" marker-end="url(#dot)"/></svg>'
        )
        office = fig1._prepare_svg_for_office(svg).decode()
        self.assertIn('marker-start="url(#stop)"', office)
        self.assertIn('marker-end="url(#dot)"', office)
        self.assertNotIn('url(#arr)', office)
        self.assertNotIn('url(#kit)', office)
        self.assertEqual(office.count("<polygon"), 3)

    def test_svg_arrow_marker_def_and_refx_protrusion_audit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            bad_svg = (
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 500">'
                '<defs><marker id="arr-bad" viewBox="0 0 10 8" refX="8.5" refY="4" markerWidth="6" markerHeight="5" orient="auto">'
                '<path d="M 0 0.8 L 9 4 L 0 7.2 Z" fill="#1D5FD6"/></marker></defs>'
                '<line x1="20" y1="40" x2="200" y2="40" stroke="#1D5FD6" stroke-width="2" marker-end="url(#arr-bad)"/>'
                '<text x="20" y="90" font-family="Nimbus Sans" font-size="14">Clean label</text></svg>'
            )
            bad_p = tdir / "bad.svg"
            bad_p.write_text(bad_svg, encoding="utf-8")
            aud_bad = fig1.audit_svg_html(bad_p, width_mm=170.0, journal="conference")
            self.assertTrue(aud_bad["marker_refx_issues"], "Expected refX protrusion warning on tip-anchored marker")

            good_marker = fig1.svg_arrow_marker_def("arr-good", "#1D5FD6", size=6.5)
            good_svg = (
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 500">'
                f"<defs>{good_marker}</defs>"
                '<line x1="20" y1="40" x2="200" y2="40" stroke="#1D5FD6" stroke-width="2" stroke-linecap="butt" marker-end="url(#arr-good)"/>'
                '<text x="20" y="90" font-family="Nimbus Sans" font-size="14">Clean label</text></svg>'
            )
            good_p = tdir / "good.svg"
            good_p.write_text(good_svg, encoding="utf-8")
            aud_good = fig1.audit_svg_html(good_p, width_mm=170.0, journal="conference")
            self.assertEqual(aud_good["marker_refx_issues"], [])

    def test_package_svg_as_pptx_silent_svgblip_and_materialized_arrowheads(self) -> None:
        if not fig1.pptx_available():
            self.skipTest("python-pptx not installed in this environment")
        import zipfile

        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            marker = fig1.svg_arrow_marker_def("arr", "#2E6495", size=6.0)
            svg = (
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 500">'
                f"<defs>{marker}</defs>"
                '<rect x="10" y="10" width="200" height="80" fill="rgba(46, 100, 149, 0.12)"/>'
                '<line x1="220" y1="50" x2="340" y2="50" stroke="#2E6495" stroke-width="2" marker-end="url(#arr)"/>'
                '<image href="data:image/png;base64,AA==" x="400" y="20" width="40" height="40" preserveAspectRatio="xMidYMid meet"/>'
                "</svg>"
            )
            svg_p = tdir / "Main.svg"
            svg_p.write_text(svg, encoding="utf-8")
            out_pptx = tdir / "Fig1_vector.pptx"
            res = fig1.package_svg_as_pptx(svg_p, out_pptx, width_mm=170.0, journal="conference")
            self.assertTrue(res["ok"])
            self.assertTrue(out_pptx.is_file())
            with zipfile.ZipFile(out_pptx) as zf:
                ct = zf.read("[Content_Types].xml").decode("utf-8")
                sxml = zf.read("ppt/slides/slide1.xml").decode("utf-8")
                esvg = zf.read("ppt/media/image_vector.svg").decode("utf-8")
                self.assertIn("image/svg+xml", ct)
                self.assertIn("svgBlip", sxml)
                self.assertIn("<polygon", esvg)  # arrowhead materialized
                self.assertIn("xlink:href=", esvg)
                self.assertIn('fill-opacity="0.12"', esvg)


if __name__ == "__main__":
    unittest.main()

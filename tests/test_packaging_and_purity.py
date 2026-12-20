#!/usr/bin/env python3
"""Packaging, YAML frontmatter, installer, and cross-disciplinary purity tests."""

from __future__ import annotations

import re
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
import build as pkg_build  # noqa: E402
import install as pkg_install  # noqa: E402

ALLOWED_FRONTMATTER_KEYS = {"name", "description", "license", "allowed-tools", "metadata"}


def _parse_frontmatter(skill_md: Path) -> dict[str, str]:
    text = skill_md.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if not m:
        raise AssertionError(f"Missing YAML frontmatter in {skill_md}")
    top_fields: dict[str, str] = {}
    for line in m.group(1).splitlines():
        if not line.strip() or line.startswith(" ") or line.startswith("\t"):
            continue
        if ":" not in line:
            raise AssertionError(f"Malformed frontmatter line in {skill_md}: {line}")
        k, v = line.split(":", 1)
        top_fields[k.strip()] = v.strip().strip('"').strip("'")
    return top_fields


class TestPackagingAndPurity(unittest.TestCase):
    def test_skill_frontmatter_contract(self) -> None:
        for skill_dir in (
            REPO_ROOT / "skills" / "cns-research-skill",
            REPO_ROOT / "skills" / "cns-figure-skill",
            REPO_ROOT / "skills" / "cns-writing-skill",
            REPO_ROOT / "skills" / "cns-evolve-skill",
        ):
            sm = skill_dir / "SKILL.md"
            self.assertTrue(sm.is_file())
            fm = _parse_frontmatter(sm)
            self.assertEqual(fm.get("name"), skill_dir.name)
            self.assertTrue(set(fm.keys()).issubset(ALLOWED_FRONTMATTER_KEYS))
            desc = fm.get("description", "")
            self.assertTrue(desc, f"Empty description in {sm}")
            self.assertLessEqual(len(desc), 1024)
            self.assertNotIn("<", desc)
            self.assertNotIn(">", desc)

    def test_cross_disciplinary_universality_and_no_local_paths(self) -> None:
        # Constructed at runtime so this test file stays self-clean
        forbidden_ci = [
            "Deep" + "Mind",
            "Arc\\s+" + "Institute",
            "Alpha" + "Fold",
            "Alpha" + "Missense",
            "En" + "former",
            "Alpha" + "Genome",
            "Evo\\s*" + "2",
            "draw_score_" + "table",
            "plot_mirrored_" + "tracks",
            "highlight_hero_" + "row",
            "draw_aligned_" + "sequence",
            "panel_" + "heading",
            "plot_box_" + "jitter",
            "plot_paired_" + "lines",
            "TABLE_" + "CMAP",
            "/" + "caoyun" + "kang",
            "/" + "root/" + ".gemini",
            "/" + "root/" + ".codex",
        ]
        exts = {".md", ".py", ".yaml", ".yml", ".json", ".txt"}
        scan_roots = [
            REPO_ROOT / "skills",
            REPO_ROOT / "examples",
            REPO_ROOT / ".github",
            REPO_ROOT / "README.md",
            REPO_ROOT / "README.zh-CN.md",
            REPO_ROOT / "CONTRIBUTING.md",
            REPO_ROOT / "CHANGELOG.md",
            REPO_ROOT / "install.py",
            REPO_ROOT / "build.py",
        ]
        files: list[Path] = []
        for entry in scan_roots:
            if entry.is_file():
                files.append(entry)
            elif entry.is_dir():
                files.extend(p for p in entry.rglob("*") if p.is_file() and p.suffix.lower() in exts and "__pycache__" not in p.parts)

        hits: list[str] = []
        for path in sorted(files):
            txt = path.read_text(encoding="utf-8", errors="ignore")
            for pat in forbidden_ci:
                m = re.search(pat, txt, re.IGNORECASE)
                if m:
                    hits.append(f"{path.relative_to(REPO_ROOT)}: matched /{pat}/i -> {m.group(0)!r}")
        self.assertEqual(hits, [], "\n".join(hits))

    def test_workspace_install_and_uninstall(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "project"
            ws.mkdir()
            legacy_dir = ws / ".agents" / "skills" / "cns-results-figure-skill"
            legacy_dir.mkdir(parents=True)
            (legacy_dir / "SKILL.md").write_text("legacy", encoding="utf-8")

            installed = pkg_install.install_skills(skill_choice="all", workspace=ws, uninstall=False)
            self.assertEqual(sum(1 for a, _, _ in installed if a == "installed"), 4)
            self.assertFalse(legacy_dir.exists())
            self.assertTrue((ws / ".agents" / "skills" / "cns-research-skill" / "SKILL.md").is_file())
            self.assertTrue((ws / ".agents" / "skills" / "cns-figure-skill" / "SKILL.md").is_file())
            self.assertTrue((ws / ".agents" / "skills" / "cns-writing-skill" / "SKILL.md").is_file())
            self.assertTrue((ws / ".agents" / "skills" / "cns-evolve-skill" / "SKILL.md").is_file())

            removed = pkg_install.install_skills(skill_choice="all", workspace=ws, uninstall=True)
            self.assertEqual(len(removed), 4)
            self.assertFalse((ws / ".agents" / "skills" / "cns-research-skill").exists())
            self.assertFalse((ws / ".agents" / "skills" / "cns-figure-skill").exists())
            self.assertFalse((ws / ".agents" / "skills" / "cns-evolve-skill").exists())

    def test_deterministic_release_build(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp) / "dist"
            built = pkg_build.build_release(dist_dir=dist, verify_counts=True)
            for key in ("cns-research-skill", "cns-figure-skill", "cns-writing-skill", "cns-evolve-skill"):
                zp = built[key]
                self.assertTrue(zp.is_file())
                with zipfile.ZipFile(zp, "r") as zf:
                    self.assertIsNone(zf.testzip())
            self.assertTrue(built["SHA256SUMS.txt"].is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)

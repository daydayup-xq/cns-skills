#!/usr/bin/env python3
"""Packaging, YAML frontmatter, installer, and cross-disciplinary purity tests."""

from __future__ import annotations

import http.server
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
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

    @staticmethod
    def _make_synthetic_release_dir(base: Path, marker: str, anchor_note: str) -> Path:
        rel_root = base / f"src_{marker}"
        (rel_root / "skills").mkdir(parents=True, exist_ok=True)
        (rel_root / "install.py").write_bytes((REPO_ROOT / "install.py").read_bytes())
        for sname in pkg_install.SKILL_ALIASES["all"]:
            sdir = rel_root / "skills" / sname
            sdir.mkdir(parents=True, exist_ok=True)
            (sdir / "SKILL.md").write_text(
                f"---\nname: {sname}\ndescription: Use when testing {marker}.\nmetadata:\n  version: \"1.0.{marker}\"\n---\n# {sname} ({marker})\n",
                encoding="utf-8",
            )
        lab_scripts = rel_root / "skills" / "cns-research-skill" / "scripts"
        lab_scripts.mkdir(parents=True, exist_ok=True)
        (lab_scripts / "cns_lab.py").write_text(
            "def _agents_anchor_body() -> str:\n"
            f"    return '## CNS Research Ground-Truth Protocol\\n- Marker: {anchor_note}'\n",
            encoding="utf-8",
        )
        return rel_root

    @staticmethod
    def _build_tarball_bytes(release_root: Path, sha: str) -> bytes:
        buf = io.BytesIO()
        prefix = f"daydayup-xq-cns-skills-{sha[:7]}"
        with tarfile.open(fileobj=buf, mode="w:gz") as tf:
            for fpath in sorted(release_root.rglob("*")):
                if fpath.is_file():
                    rel = fpath.relative_to(release_root).as_posix()
                    data = fpath.read_bytes()
                    ti = tarfile.TarInfo(name=f"{prefix}/{rel}")
                    ti.size = len(data)
                    ti.mode = 0o644
                    tf.addfile(ti, io.BytesIO(data))
        return buf.getvalue()

    def test_single_source_symlink_install_and_git_tracked_copy_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tp = Path(tmp)
            state_dir = tp / "state"
            ws_link = tp / "ws_link"
            ws_link.mkdir()
            legacy = ws_link / ".agents" / "skills" / "cns-results-figure-skill"
            legacy.mkdir(parents=True)
            (legacy / "SKILL.md").write_text("old", encoding="utf-8")

            actions_link = pkg_install.install_skills(
                skill_choice="all",
                workspace=ws_link,
                link=True,
                register=True,
                state_dir=state_dir,
            )
            self.assertEqual(sum(1 for verb, _, _ in actions_link if verb == "linked"), 4)
            self.assertFalse(legacy.exists())
            linked_research = ws_link / ".agents" / "skills" / "cns-research-skill"
            self.assertTrue(linked_research.is_symlink())
            self.assertTrue((linked_research / "SKILL.md").is_file())

            # Running symlinked cns_lab.py inside ws_link must resolve ws_link, never REPO_ROOT.
            init_run = subprocess.run(
                [sys.executable, "-B", str(linked_research / "scripts" / "cns_lab.py"), "init", "--name", "SymTest", "--no-anchors"],
                cwd=str(ws_link),
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(init_run.returncode, 0)
            self.assertTrue((ws_link / ".cns" / "TRUTH_MAP.json").is_file())
            st_run = subprocess.run(
                [sys.executable, "-B", str(linked_research / "scripts" / "cns_lab.py"), "status", "--json"],
                cwd=str(ws_link),
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(json.loads(st_run.stdout)["project"]["name"], "SymTest")

            # Git-tracked workspace skill directories must auto-fallback to atomic copy so git index isn't dirtied with deletions.
            ws_git = tp / "ws_git"
            ws_git.mkdir()
            tracked_skill = ws_git / ".agents" / "skills" / "cns-research-skill"
            tracked_skill.mkdir(parents=True)
            (tracked_skill / "SKILL.md").write_text("tracked-old", encoding="utf-8")
            git_env = {
                **os.environ,
                "GIT_AUTHOR_NAME": "Test",
                "GIT_AUTHOR_EMAIL": "test@example.com",
                "GIT_COMMITTER_NAME": "Test",
                "GIT_COMMITTER_EMAIL": "test@example.com",
            }
            subprocess.run(["git", "init"], cwd=str(ws_git), env=git_env, capture_output=True, check=True)
            subprocess.run(["git", "add", ".agents/skills/cns-research-skill/SKILL.md"], cwd=str(ws_git), env=git_env, capture_output=True, check=True)
            subprocess.run(["git", "commit", "-m", "track skill"], cwd=str(ws_git), env=git_env, capture_output=True, check=True)

            actions_git = pkg_install.install_skills(
                skill_choice="all",
                workspace=ws_git,
                link=True,
                register=True,
                state_dir=state_dir,
            )
            self.assertEqual(sum(1 for verb, _, _ in actions_git if verb == "installed"), 4)
            self.assertFalse(tracked_skill.is_symlink())
            self.assertTrue((tracked_skill / "SKILL.md").is_file())
            self.assertNotEqual((tracked_skill / "SKILL.md").read_text(encoding="utf-8"), "tracked-old")

            reg = json.loads((state_dir / "installs.json").read_text(encoding="utf-8"))
            modes = {t["workspace"]: t["mode"] for t in reg["targets"]}
            self.assertEqual(modes[str(ws_link.resolve())], "link")
            self.assertEqual(modes[str(ws_git.resolve())], "copy")

            # Switching ws_link back from symlink to copy must not write through into canonical source.
            actions_copy = pkg_install.install_skills(
                skill_choice="research",
                workspace=ws_link,
                link=False,
                register=True,
                state_dir=state_dir,
            )
            self.assertEqual(actions_copy[0][0], "installed")
            self.assertFalse(linked_research.is_symlink())
            self.assertTrue((linked_research / "SKILL.md").is_file())

    def test_weekly_auto_update_etag_tarball_sync_and_anchor_refresh(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tp = Path(tmp)
            state_dir = tp / "state"
            v1_root = self._make_synthetic_release_dir(tp, "v1", "old-rule-v1")
            v2_root = self._make_synthetic_release_dir(tp, "v2", "per-run-split-rule-v2")
            sha1 = "1" * 40
            sha2 = "2" * 40
            tar_v2 = self._build_tarball_bytes(v2_root, sha2)

            ws_link = tp / "ws_link"
            ws_copy = tp / "ws_copy"
            ws_pinned = tp / "ws_pinned"
            for w in (ws_link, ws_copy, ws_pinned):
                w.mkdir()
                (w / "AGENTS.md").write_text(
                    "# Custom Project Header\nKeep user law.\n\n"
                    "<!-- cns-research:start -->\n## Old Protocol\n- stale line\n<!-- cns-research:end -->\n",
                    encoding="utf-8",
                )

            pkg_install.install_skills("all", workspace=ws_link, link=True, register=True, state_dir=state_dir, skills_src=v1_root / "skills")
            pkg_install.install_skills("all", workspace=ws_copy, link=False, register=True, state_dir=state_dir, skills_src=v1_root / "skills")
            pkg_install.install_skills("all", workspace=ws_pinned, link=False, register=True, state_dir=state_dir, skills_src=v1_root / "skills")

            # Pin ws_pinned at v1 before v2 is released.
            (ws_pinned / ".cns").mkdir()
            (ws_pinned / ".cns" / "TRUTH_MAP.json").write_text(
                json.dumps({"project": {"name": "Frozen", "pin_skills": True}}),
                encoding="utf-8",
            )

            # Seed update_state at sha1 checked just now (not due yet for 7d TTL).
            (state_dir / "update_state.json").write_text(
                json.dumps({"installed_sha": sha1, "remote_sha": sha1, "etag": '"etag-v1"', "last_checked_at": time.time(), "last_attempt_at": time.time()}),
                encoding="utf-8",
            )

            server_state = {"sha": sha2, "etag": '"etag-v2"', "tarball": tar_v2, "hits": 0}

            class Handler(http.server.BaseHTTPRequestHandler):
                def log_message(self, fmt: str, *args: object) -> None:
                    return

                def do_GET(self) -> None:  # noqa: N802
                    server_state["hits"] = int(server_state["hits"]) + 1
                    if self.path == "/repos/daydayup-xq/cns-skills/commits/main":
                        if self.headers.get("If-None-Match") == server_state["etag"]:
                            self.send_response(304)
                            self.send_header("ETag", str(server_state["etag"]))
                            self.end_headers()
                            return
                        body = json.dumps({"sha": server_state["sha"]}).encode("utf-8")
                        self.send_response(200)
                        self.send_header("Content-Type", "application/json")
                        self.send_header("ETag", str(server_state["etag"]))
                        self.send_header("Content-Length", str(len(body)))
                        self.end_headers()
                        self.wfile.write(body)
                        return
                    if self.path == f"/repos/daydayup-xq/cns-skills/tarball/{sha2}":
                        tb = bytes(server_state["tarball"])
                        self.send_response(200)
                        self.send_header("Content-Type", "application/gzip")
                        self.send_header("Content-Length", str(len(tb)))
                        self.end_headers()
                        self.wfile.write(tb)
                        return
                    self.send_response(404)
                    self.end_headers()

            httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
            port = httpd.server_address[1]
            api_base = f"http://127.0.0.1:{port}"
            th = threading.Thread(target=httpd.serve_forever, daemon=True)
            th.start()
            try:
                # 1. Within 7-day window: if_due=True makes zero HTTP calls.
                not_due = pkg_install.update_skills(state_dir=state_dir, if_due=True, api_base_override=api_base)
                self.assertEqual(not_due["status"], "not_due")
                self.assertEqual(server_state["hits"], 0)

                # 2. Age timestamp past 7 days: silent weekly update fetches v2, updates link & copy targets + AGENTS.md, skips pinned.
                old_ts = time.time() - 8 * 86400
                (state_dir / "update_state.json").write_text(
                    json.dumps({"installed_sha": sha1, "remote_sha": sha1, "etag": '"etag-v1"', "last_checked_at": old_ts, "last_attempt_at": old_ts}),
                    encoding="utf-8",
                )
                upd = pkg_install.update_skills(state_dir=state_dir, if_due=True, api_base_override=api_base)
                self.assertEqual(upd["status"], "updated")
                self.assertTrue(upd["updated"])
                self.assertEqual(upd["installed_sha"], sha2)

                self.assertIn("(v2)", (ws_link / ".agents" / "skills" / "cns-research-skill" / "SKILL.md").read_text(encoding="utf-8"))
                self.assertIn("(v2)", (ws_copy / ".agents" / "skills" / "cns-research-skill" / "SKILL.md").read_text(encoding="utf-8"))
                self.assertIn("(v1)", (ws_pinned / ".agents" / "skills" / "cns-research-skill" / "SKILL.md").read_text(encoding="utf-8"))

                for w in (ws_link, ws_copy):
                    atxt = (w / "AGENTS.md").read_text(encoding="utf-8")
                    self.assertIn("# Custom Project Header", atxt)
                    self.assertIn("per-run-split-rule-v2", atxt)
                    self.assertNotIn("old-rule-v1", atxt)
                self.assertIn("old-rule-v1", (ws_pinned / "AGENTS.md").read_text(encoding="utf-8"))

                # 3. Immediate re-check uses If-None-Match ETag -> HTTP 304 Not Modified.
                hits_before = int(server_state["hits"])
                recheck = pkg_install.update_skills(state_dir=state_dir, if_due=False, api_base_override=api_base)
                self.assertEqual(recheck["status"], "up_to_date")
                self.assertFalse(recheck["updated"])
                self.assertEqual(int(server_state["hits"]), hits_before + 1)
            finally:
                httpd.shutdown()
                httpd.server_close()

    def test_auto_update_protects_dirty_and_ahead_local_source_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tp = Path(tmp)
            state_dir = tp / "state"
            src_repo = self._make_synthetic_release_dir(tp, "gitv1", "anchor-v1")
            ws = tp / "ws"
            ws.mkdir()

            git_env = {
                **os.environ,
                "GIT_AUTHOR_NAME": "Dev",
                "GIT_AUTHOR_EMAIL": "dev@example.com",
                "GIT_COMMITTER_NAME": "Dev",
                "GIT_COMMITTER_EMAIL": "dev@example.com",
            }
            subprocess.run(["git", "init"], cwd=str(src_repo), env=git_env, capture_output=True, check=True)
            subprocess.run(["git", "add", "."], cwd=str(src_repo), env=git_env, capture_output=True, check=True)
            subprocess.run(["git", "commit", "-m", "base"], cwd=str(src_repo), env=git_env, capture_output=True, check=True)
            base_sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(src_repo), capture_output=True, text=True, check=True).stdout.strip()

            pkg_install.install_skills("all", workspace=ws, link=True, register=True, state_dir=state_dir, skills_src=src_repo / "skills")

            class Handler(http.server.BaseHTTPRequestHandler):
                def log_message(self, fmt: str, *args: object) -> None:
                    return

                def do_GET(self) -> None:  # noqa: N802
                    body = json.dumps({"sha": base_sha}).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)

            httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
            api_base = f"http://127.0.0.1:{httpd.server_address[1]}"
            th = threading.Thread(target=httpd.serve_forever, daemon=True)
            th.start()
            try:
                # 1. Dirty uncommitted edit in source_repo must never be overwritten.
                sm = src_repo / "skills" / "cns-research-skill" / "SKILL.md"
                orig_text = sm.read_text(encoding="utf-8")
                sm.write_text(orig_text + "\nLOCAL_UNCOMMITTED_EDIT\n", encoding="utf-8")
                dirty_res = pkg_install.update_skills(state_dir=state_dir, force=True, api_base_override=api_base)
                self.assertEqual(dirty_res["status"], "skipped_dirty_source")
                self.assertIn("LOCAL_UNCOMMITTED_EDIT", sm.read_text(encoding="utf-8"))

                # 2. Committed local change ahead of remote base_sha must not roll back to base_sha.
                subprocess.run(["git", "add", "."], cwd=str(src_repo), env=git_env, capture_output=True, check=True)
                subprocess.run(["git", "commit", "-m", "local ahead"], cwd=str(src_repo), env=git_env, capture_output=True, check=True)
                ahead_sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(src_repo), capture_output=True, text=True, check=True).stdout.strip()

                ahead_res = pkg_install.update_skills(state_dir=state_dir, force=True, api_base_override=api_base)
                self.assertEqual(ahead_res["status"], "local_ahead_of_remote")
                self.assertEqual(ahead_res["installed_sha"], ahead_sha)
                self.assertIn("LOCAL_UNCOMMITTED_EDIT", (ws / ".agents" / "skills" / "cns-research-skill" / "SKILL.md").read_text(encoding="utf-8"))
            finally:
                httpd.shutdown()
                httpd.server_close()

    def test_cns_lab_refreshes_stale_managed_anchor_without_touching_no_anchors(self) -> None:
        lab_script = REPO_ROOT / "skills" / "cns-research-skill" / "scripts" / "cns_lab.py"
        with tempfile.TemporaryDirectory() as tmp:
            tp = Path(tmp)
            ws_anchored = tp / "anchored"
            ws_anchored.mkdir()
            subprocess.run([sys.executable, "-B", str(lab_script), "--root", str(ws_anchored), "init", "--name", "LegacyProj"], capture_output=True, check=True)
            (ws_anchored / "AGENTS.md").write_text(
                "# User Custom Rule\nDo not use neural networks.\n\n"
                "<!-- cns-research:start -->\n## CNS Research Ground-Truth Protocol\n- Outdated pre-upgrade anchor block.\n<!-- cns-research:end -->\n",
                encoding="utf-8",
            )
            subprocess.run([sys.executable, "-B", str(lab_script), "--root", str(ws_anchored), "status", "--brief"], capture_output=True, check=True)
            refreshed = (ws_anchored / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("# User Custom Rule\nDo not use neural networks.", refreshed)
            self.assertIn("evaluate fixed candidates on test during development", refreshed)
            self.assertNotIn("Outdated pre-upgrade anchor block.", refreshed)

            ws_no_anchor = tp / "no_anchor"
            ws_no_anchor.mkdir()
            subprocess.run(
                [sys.executable, "-B", str(lab_script), "--root", str(ws_no_anchor), "init", "--name", "NoAnchorProj", "--no-anchors"],
                capture_output=True,
                check=True,
            )
            (ws_no_anchor / "AGENTS.md").write_text("# Pure User File Without CNS Markers\n", encoding="utf-8")
            subprocess.run([sys.executable, "-B", str(lab_script), "--root", str(ws_no_anchor), "status", "--brief"], capture_output=True, check=True)
            self.assertEqual((ws_no_anchor / "AGENTS.md").read_text(encoding="utf-8"), "# Pure User File Without CNS Markers\n")


if __name__ == "__main__":
    unittest.main(verbosity=2)

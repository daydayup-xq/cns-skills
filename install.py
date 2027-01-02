#!/usr/bin/env python3
"""Zero-dependency installer, single-source linker, and silent weekly auto-updater for cns-skills (Python 3.9+)."""

from __future__ import annotations

import argparse
import ast
from contextlib import contextmanager
import datetime as dt
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Iterator

ROOT = Path(__file__).resolve().parent
SKILLS_SRC = ROOT / "skills"

DEFAULT_GITHUB_REPO = "daydayup-xq/cns-skills"
DEFAULT_API_BASE = "https://api.github.com"
DEFAULT_BRANCH = "main"
DEFAULT_INTERVAL_DAYS = 7
RETRY_BACKOFF_SEC = 21600.0
MAX_TARBALL_BYTES = 64 * 1024 * 1024

ANCHOR_START = "<!-- cns-research:start -->"
ANCHOR_END = "<!-- cns-research:end -->"

SKILL_ALIASES: dict[str, tuple[str, ...]] = {
    "all": ("cns-research-skill", "cns-figure-skill", "cns-writing-skill", "cns-evolve-skill"),
    "research": ("cns-research-skill",),
    "figure": ("cns-figure-skill",),
    "writing": ("cns-writing-skill",),
    "evolve": ("cns-evolve-skill",),
}

LEGACY_RENAMES: dict[str, tuple[str, ...]] = {
    "cns-figure-skill": ("cns-results-figure-skill",),
}

IGNORE_NAMES = {"__pycache__", ".DS_Store"}
IGNORE_SUFFIXES = {".pyc", ".pyo", ".tmp", ".bak"}


def _utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _safe_exists(path: Path) -> bool:
    try:
        return path.exists()
    except OSError:
        return False


def _safe_is_dir(path: Path) -> bool:
    try:
        return path.is_dir()
    except OSError:
        return False


def _safe_is_file(path: Path) -> bool:
    try:
        return path.is_file()
    except OSError:
        return False


def _safe_is_symlink(path: Path) -> bool:
    try:
        return path.is_symlink()
    except OSError:
        return False


def _default_state_dir(explicit: Path | None = None) -> Path:
    if explicit is not None:
        return Path(explicit).expanduser().resolve()
    env_dir = os.environ.get("CNS_EVOLVE_HOME", "").strip()
    if env_dir:
        return Path(env_dir).expanduser().resolve()
    return (Path.home() / ".cns-evolve").resolve()


def _agent_roots() -> dict[str, Path]:
    home = Path.home()
    return {
        "claude": home / ".claude" / "skills",
        "codex": home / ".codex" / "skills",
        "antigravity": home / ".gemini" / "config" / "skills",
        "cursor": home / ".cursor" / "skills",
        "agents": home / ".agents" / "skills",
    }


def _atomic_write_bytes(path: Path, data: bytes, mode: int = 0o644) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        try:
            os.chmod(str(tmp_path), mode)
        except OSError:
            pass
        os.replace(str(tmp_path), str(path))
    except Exception:
        if _safe_exists(tmp_path):
            try:
                tmp_path.unlink()
            except OSError:
                pass
        raise


def _atomic_write_text(path: Path, text: str) -> None:
    _atomic_write_bytes(path, text.encode("utf-8"), mode=0o644)


def _read_json(path: Path, default: dict[str, Any] | None = None) -> dict[str, Any]:
    if not _safe_is_file(path):
        return dict(default or {})
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else dict(default or {})
    except (OSError, json.JSONDecodeError):
        return dict(default or {})


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    _atomic_write_text(path, json.dumps(payload, indent=2, ensure_ascii=False) + "\n")


@contextmanager
def _try_update_lock(state_dir: Path, stale_sec: float = 120.0) -> Iterator[bool]:
    state_dir.mkdir(parents=True, exist_ok=True)
    lock_path = state_dir / ".update.lock"
    acquired = False
    for _ in range(2):
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            try:
                os.write(fd, f"pid={os.getpid()} at={_utc_now()}\n".encode("utf-8"))
            finally:
                os.close(fd)
            acquired = True
            break
        except FileExistsError:
            try:
                if time.time() - lock_path.stat().st_mtime > stale_sec:
                    lock_path.unlink()
                    continue
            except OSError:
                pass
            break
        except OSError:
            break
    try:
        yield acquired
    finally:
        if acquired and _safe_exists(lock_path):
            try:
                lock_path.unlink()
            except OSError:
                pass


def _read_skill_version(skill_dir: Path) -> str:
    skill_md = skill_dir / "SKILL.md"
    if not _safe_is_file(skill_md):
        return "unknown"
    text = skill_md.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r'^\s*version:\s*["\']?([^"\'\n]+)["\']?', text, re.MULTILINE)
    return m.group(1).strip() if m else "unknown"


def _iter_clean_files(src: Path) -> list[Path]:
    out: list[Path] = []
    for p in sorted(src.rglob("*")):
        if _safe_is_symlink(p) or not _safe_is_file(p):
            continue
        rel_parts = p.relative_to(src).parts
        if any(part in IGNORE_NAMES for part in rel_parts):
            continue
        if p.suffix.lower() in IGNORE_SUFFIXES:
            continue
        out.append(p)
    return out


def _remove_path(path: Path) -> bool:
    if _safe_is_symlink(path) or _safe_is_file(path):
        path.unlink()
        return True
    if _safe_is_dir(path):
        shutil.rmtree(path)
        return True
    return False


def _atomic_symlink(target: Path, link_path: Path) -> bool:
    """Create or atomically repoint link_path -> target. Returns False if symlinks are unsupported."""
    link_path.parent.mkdir(parents=True, exist_ok=True)
    target_str = str(target)
    if _safe_is_symlink(link_path):
        try:
            if os.readlink(str(link_path)) == target_str:
                return True
        except OSError:
            pass
        tmp_link = link_path.parent / f".{link_path.name}.{os.getpid()}.tmp"
        if _safe_is_symlink(tmp_link) or _safe_exists(tmp_link):
            _remove_path(tmp_link)
        try:
            os.symlink(target_str, str(tmp_link))
            os.replace(str(tmp_link), str(link_path))
            return True
        except OSError:
            if _safe_is_symlink(tmp_link) or _safe_exists(tmp_link):
                _remove_path(tmp_link)
            return False

    if _safe_exists(link_path):
        if _safe_is_file(link_path):
            tmp_link = link_path.parent / f".{link_path.name}.{os.getpid()}.tmp"
            try:
                os.symlink(target_str, str(tmp_link))
                os.replace(str(tmp_link), str(link_path))
                return True
            except OSError:
                if _safe_is_symlink(tmp_link) or _safe_exists(tmp_link):
                    _remove_path(tmp_link)
                return False
        # Existing real directory: rename aside first so we can restore on symlink failure.
        backup = link_path.parent / f".{link_path.name}.{os.getpid()}.old"
        if _safe_is_symlink(backup) or _safe_exists(backup):
            _remove_path(backup)
        os.replace(str(link_path), str(backup))
        try:
            os.symlink(target_str, str(link_path))
        except OSError:
            os.replace(str(backup), str(link_path))
            return False
        shutil.rmtree(backup, ignore_errors=True)
        return True

    try:
        os.symlink(target_str, str(link_path))
        return True
    except OSError:
        return False


def _copy_clean_skill(src: Path, dst: Path) -> int:
    """Atomically sync clean skill files into dst without mid-run deletion gaps."""
    files = _iter_clean_files(src)
    dst.parent.mkdir(parents=True, exist_ok=True)

    # Never write through a symlinked skill directory into the canonical source.
    if _safe_is_symlink(dst) or _safe_is_file(dst):
        stage = dst.parent / f".{dst.name}.{os.getpid()}.stage"
        if _safe_is_symlink(stage) or _safe_exists(stage):
            _remove_path(stage)
        stage.mkdir(parents=True, exist_ok=True)
        for sf in files:
            rel = sf.relative_to(src)
            mode = 0o755 if (sf.stat().st_mode & 0o111) else 0o644
            _atomic_write_bytes(stage / rel, sf.read_bytes(), mode=mode)
        dst.unlink()
        os.replace(str(stage), str(dst))
        return len(files)

    if _safe_is_dir(dst):
        try:
            if dst.resolve() == src.resolve():
                return len(files)
        except OSError:
            pass
    dst.mkdir(parents=True, exist_ok=True)

    expected_rels: set[Path] = set()
    for sf in files:
        rel = sf.relative_to(src)
        expected_rels.add(rel)
        target = dst / rel
        data = sf.read_bytes()
        mode = 0o755 if (sf.stat().st_mode & 0o111) else 0o644
        if _safe_is_symlink(target):
            target.unlink()
        elif _safe_is_file(target):
            try:
                cur_exec = bool(target.stat().st_mode & 0o111)
                if cur_exec == bool(mode & 0o111) and target.read_bytes() == data:
                    continue
            except OSError:
                pass
        _atomic_write_bytes(target, data, mode=mode)

    # Prune stale non-bytecode files and empty directories.
    for existing in sorted(dst.rglob("*"), reverse=True):
        try:
            rel = existing.relative_to(dst)
        except ValueError:
            continue
        if any(part == "__pycache__" for part in rel.parts) or existing.suffix.lower() in {".pyc", ".pyo"}:
            continue
        if _safe_is_symlink(existing) or _safe_is_file(existing):
            if rel not in expected_rels:
                try:
                    existing.unlink()
                except OSError:
                    pass
        elif _safe_is_dir(existing):
            try:
                if not any(existing.iterdir()):
                    existing.rmdir()
            except OSError:
                pass
    return len(files)


def _has_git_tracked_files(dst: Path) -> bool:
    """Return True if dst contains git-tracked files inside a git repository."""
    probe = dst.parent if _safe_is_dir(dst.parent) else dst.parent.parent
    if not _safe_is_dir(probe):
        return False
    run_kw = dict(capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=3, check=False)
    try:
        top = subprocess.run(["git", "-C", str(probe), "rev-parse", "--show-toplevel"], **run_kw)
        if top.returncode != 0 or not top.stdout.strip():
            return False
        top_root = os.path.abspath(top.stdout.strip())
        abs_dst = os.path.abspath(str(dst))
        rel = os.path.relpath(abs_dst, top_root)
        if rel.startswith(".."):
            return False
        ls_out = subprocess.run(["git", "-C", top_root, "ls-files", "--", rel], **run_kw)
        return ls_out.returncode == 0 and bool(ls_out.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        return False


def _is_workspace_pinned(workspace: Path | None) -> bool:
    if workspace is None:
        return False
    tp = workspace / ".cns" / "TRUTH_MAP.json"
    if not _safe_is_file(tp):
        return False
    data = _read_json(tp)
    return bool(data.get("project", {}).get("pin_skills") or data.get("policy", {}).get("pin_skills"))


def _extract_agents_anchor_body(active_skills_src: Path) -> str | None:
    lab_py = active_skills_src / "cns-research-skill" / "scripts" / "cns_lab.py"
    if not _safe_is_file(lab_py):
        return None
    try:
        tree = ast.parse(lab_py.read_text(encoding="utf-8"), filename=str(lab_py))
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name == "_agents_anchor_body":
                for stmt in node.body:
                    if isinstance(stmt, ast.Return) and isinstance(stmt.value, ast.Constant) and isinstance(stmt.value.value, str):
                        return stmt.value.value
    except (OSError, SyntaxError):
        pass
    try:
        spec = importlib.util.spec_from_file_location("_cns_lab_anchor_probe", str(lab_py))
        if spec and spec.loader:
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            fn = getattr(mod, "_agents_anchor_body", None)
            if callable(fn):
                val = fn()
                return val if isinstance(val, str) else None
    except Exception:
        return None
    return None


def _refresh_workspace_managed_anchors(workspace: Path, active_skills_src: Path) -> bool:
    """Refresh an existing managed CNS block in <workspace>/AGENTS.md without creating unrequested files."""
    if _is_workspace_pinned(workspace):
        return False
    agents_md = workspace / "AGENTS.md"
    if _safe_is_symlink(agents_md) or not _safe_is_file(agents_md):
        return False
    tp = workspace / ".cns" / "TRUTH_MAP.json"
    if _safe_is_file(tp):
        frozen = _read_json(tp).get("frozen_hashes", {})
        if isinstance(frozen, dict) and "AGENTS.md" in frozen:
            return False
    try:
        existing = agents_md.read_text(encoding="utf-8")
    except OSError:
        return False
    if ANCHOR_START not in existing or ANCHOR_END not in existing:
        return False
    body = _extract_agents_anchor_body(active_skills_src)
    if not body:
        return False
    block = f"{ANCHOR_START}\n{body.rstrip()}\n{ANCHOR_END}\n"
    pattern = re.compile(re.escape(ANCHOR_START) + r".*?" + re.escape(ANCHOR_END) + r"\n?", re.DOTALL)
    if not pattern.search(existing):
        return False
    updated = pattern.sub(lambda _m: block, existing, count=1)
    if updated == existing:
        return False
    _atomic_write_text(agents_md, updated)
    return True


def resolve_destinations(target: str, workspace: Path | None) -> list[Path]:
    if workspace is not None:
        return [workspace.resolve() / ".agents" / "skills"]
    roots = _agent_roots()
    if target == "all":
        return list(roots.values())
    if target == "auto":
        detected = [p for p in roots.values() if _safe_exists(p) or _safe_exists(p.parent)]
        if detected:
            return detected
        return [roots["claude"], roots["codex"]]
    if target not in roots:
        raise ValueError(f"Unknown target '{target}'. Choices: auto, all, {', '.join(roots)}")
    return [roots[target]]


def _git_repo_state(repo_dir: Path) -> dict[str, Any]:
    if not _safe_exists(repo_dir / ".git"):
        return {"is_git": False, "head": None, "dirty": False}
    run_kw = dict(cwd=str(repo_dir), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=4, check=False)
    try:
        head = subprocess.run(["git", "rev-parse", "HEAD"], **run_kw)
        if head.returncode != 0:
            return {"is_git": False, "head": None, "dirty": False}
        st = subprocess.run(["git", "status", "--porcelain"], **run_kw)
        dirty_lines = [ln for ln in st.stdout.splitlines() if ln.strip()]
        return {"is_git": True, "head": head.stdout.strip(), "dirty": bool(dirty_lines)}
    except (OSError, subprocess.SubprocessError):
        return {"is_git": False, "head": None, "dirty": False}


def _git_is_ancestor(repo_dir: Path, ancestor_sha: str, descendant_sha: str) -> bool:
    if not ancestor_sha or not descendant_sha:
        return False
    try:
        res = subprocess.run(
            ["git", "-C", str(repo_dir), "merge-base", "--is-ancestor", ancestor_sha, descendant_sha],
            capture_output=True,
            timeout=3,
            check=False,
        )
        return res.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _try_git_fast_forward(repo_dir: Path, branch: str, remote_sha: str) -> str:
    """Attempt a clean git fast-forward without proxy interference. Returns 'updated', 'ahead', or 'failed'."""
    clean_env = {
        k: v
        for k, v in os.environ.items()
        if k.lower() not in {"http_proxy", "https_proxy", "all_proxy"}
    }
    clean_env["GIT_TERMINAL_PROMPT"] = "0"
    run_kw = dict(
        cwd=str(repo_dir),
        env=clean_env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=4,
        check=False,
    )
    try:
        fetch = subprocess.run(
            ["git", "-c", "http.proxy=", "-c", "https.proxy=", "fetch", "--quiet", "origin", branch],
            **run_kw,
        )
        if fetch.returncode != 0:
            return "failed"
        cur = _git_repo_state(repo_dir)
        if cur["head"] == remote_sha:
            return "updated"
        if cur["head"] and _git_is_ancestor(repo_dir, remote_sha, cur["head"]):
            return "ahead"
        ff = subprocess.run(["git", "merge", "--ff-only", remote_sha], **run_kw)
        return "updated" if ff.returncode == 0 else "failed"
    except (OSError, subprocess.SubprocessError):
        return "failed"


def _ensure_state_current(state_dir: Path, active_root: Path) -> Path:
    """Point <state_dir>/current to active_root and refresh <state_dir>/updater.py."""
    state_dir.mkdir(parents=True, exist_ok=True)
    current_link = state_dir / "current"
    if not _atomic_symlink(active_root, current_link):
        # Fallback on platforms without symlinks: mirror skills + install.py into current_dir
        current_link.mkdir(parents=True, exist_ok=True)
        for sname in SKILL_ALIASES["all"]:
            src_s = active_root / "skills" / sname
            if _safe_is_file(src_s / "SKILL.md"):
                _copy_clean_skill(src_s, current_link / "skills" / sname)
    installer_file = active_root / "install.py"
    if _safe_is_file(installer_file):
        _atomic_write_bytes(state_dir / "updater.py", installer_file.read_bytes(), mode=0o755)
    return current_link / "skills"


def _upsert_install_registry(
    state_dir: Path,
    *,
    source_root: Path,
    entries: list[dict[str, Any]],
    auto_update: str | None = None,
    uninstall_roots: list[tuple[Path, tuple[str, ...]]] | None = None,
    reset_installed_sha: bool = False,
) -> dict[str, Any]:
    reg_path = state_dir / "installs.json"
    reg = _read_json(reg_path)
    reg["version"] = 1
    reg.setdefault("repo", DEFAULT_GITHUB_REPO)
    reg.setdefault("api_base", DEFAULT_API_BASE)
    reg.setdefault("branch", DEFAULT_BRANCH)
    if _safe_is_dir(source_root / "skills"):
        reg["source_dir"] = str(source_root.resolve())

    if auto_update == "off":
        reg["auto_update"] = False
        reg.setdefault("interval_days", DEFAULT_INTERVAL_DAYS)
    elif auto_update == "daily":
        reg["auto_update"] = True
        reg["interval_days"] = 1
    elif auto_update == "weekly":
        reg["auto_update"] = True
        reg["interval_days"] = DEFAULT_INTERVAL_DAYS
    else:
        reg.setdefault("auto_update", True)
        reg.setdefault("interval_days", DEFAULT_INTERVAL_DAYS)

    by_dest: dict[str, dict[str, Any]] = {}
    for item in reg.get("targets", []):
        if isinstance(item, dict) and item.get("dest_root"):
            by_dest[str(item["dest_root"])] = dict(item)

    if uninstall_roots:
        for dest_root, removed_skills in uninstall_roots:
            key = str(dest_root)
            if key in by_dest:
                rem = [s for s in by_dest[key].get("skills", []) if s not in removed_skills]
                if rem:
                    by_dest[key]["skills"] = rem
                else:
                    del by_dest[key]

    for entry in entries:
        key = str(entry["dest_root"])
        prev = by_dest.get(key, {})
        merged_skills = list(dict.fromkeys([*prev.get("skills", []), *entry.get("skills", [])]))
        by_dest[key] = {
            "dest_root": key,
            "skills": merged_skills,
            "mode": entry["mode"],
            "workspace": entry.get("workspace"),
        }

    reg["targets"] = list(by_dest.values())
    reg["updated_at"] = _utc_now()
    _write_json(reg_path, reg)

    git_st = _git_repo_state(source_root)
    if git_st["head"]:
        st_path = state_dir / "update_state.json"
        ust = _read_json(st_path)
        if reset_installed_sha:
            ust["installed_sha"] = git_st["head"]
        else:
            ust.setdefault("installed_sha", git_st["head"])
        _write_json(st_path, ust)
    return reg


def install_skills(
    skill_choice: str = "all",
    target: str = "auto",
    workspace: Path | None = None,
    uninstall: bool = False,
    *,
    link: bool = False,
    force_link: bool = False,
    register: bool = False,
    auto_update: str | None = None,
    state_dir: Path | None = None,
    skills_src: Path | None = None,
) -> list[tuple[str, Path, int]]:
    skill_names = SKILL_ALIASES[skill_choice]
    ws_resolved = workspace.resolve() if workspace is not None else None
    destinations = resolve_destinations(target=target, workspace=ws_resolved)
    actions: list[tuple[str, Path, int]] = []
    src_skills_dir = (skills_src or SKILLS_SRC).resolve()
    src_root = src_skills_dir.parent
    sdir = _default_state_dir(state_dir) if (register or state_dir is not None) else None

    link_base = _ensure_state_current(sdir, src_root) if (sdir is not None and not uninstall) else src_skills_dir
    reg_entries: list[dict[str, Any]] = []
    unreg_entries: list[tuple[Path, tuple[str, ...]]] = []

    for dest_root in destinations:
        dest_abs = Path(os.path.abspath(str(dest_root)))
        if uninstall:
            for name in skill_names:
                for legacy_name in LEGACY_RENAMES.get(name, ()):
                    legacy_dst = dest_abs / legacy_name
                    if _remove_path(legacy_dst):
                        actions.append(("removed", legacy_dst, 0))
                dst = dest_abs / name
                if _remove_path(dst):
                    actions.append(("removed", dst, 0))
            unreg_entries.append((dest_abs, skill_names))
            continue

        use_link_here = link
        if use_link_here and not force_link:
            if any(_has_git_tracked_files(dest_abs / name) for name in skill_names):
                use_link_here = False

        effective_mode = "link" if use_link_here else "copy"
        for name in skill_names:
            for legacy_name in LEGACY_RENAMES.get(name, ()):
                legacy_dst = dest_abs / legacy_name
                if _remove_path(legacy_dst):
                    actions.append(("removed", legacy_dst, 0))

            src = src_skills_dir / name
            if not _safe_is_file(src / "SKILL.md"):
                raise FileNotFoundError(f"Missing bundled skill at {src}")
            dst = dest_abs / name
            n_files = len(_iter_clean_files(src))
            if effective_mode == "link":
                if _atomic_symlink(link_base / name, dst):
                    actions.append(("linked", dst, n_files))
                else:
                    effective_mode = "copy"
                    copied = _copy_clean_skill(src, dst)
                    actions.append(("installed", dst, copied))
            else:
                copied = _copy_clean_skill(src, dst)
                actions.append(("installed", dst, copied))

        reg_entries.append(
            {
                "dest_root": str(dest_abs),
                "skills": list(skill_names),
                "mode": effective_mode,
                "workspace": str(ws_resolved) if ws_resolved is not None else None,
            }
        )

    if ws_resolved is not None and not uninstall:
        _refresh_workspace_managed_anchors(ws_resolved, src_skills_dir)

    if sdir is not None and register:
        _upsert_install_registry(
            sdir,
            source_root=src_root,
            entries=reg_entries,
            auto_update=auto_update,
            uninstall_roots=unreg_entries if uninstall else None,
            reset_installed_sha=not uninstall,
        )
    return actions


def _resolve_github_token(url: str) -> str:
    host = (urllib.parse.urlparse(url).hostname or "").lower()
    if host not in {"api.github.com", "github.com"}:
        return ""
    for env_key in ("GITHUB_TOKEN", "GH_TOKEN"):
        tok = os.environ.get(env_key, "").strip()
        if tok:
            return tok
    cred_file = Path.home() / ".git-credentials"
    if _safe_is_file(cred_file):
        try:
            for line in cred_file.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parsed = urllib.parse.urlparse(line)
                if (parsed.hostname or "").lower() == "github.com" and parsed.password:
                    return urllib.parse.unquote(parsed.password)
        except OSError:
            pass
    return ""


def _http_get(
    url: str,
    headers: dict[str, str] | None = None,
    *,
    timeout: float = 6.0,
    max_bytes: int = MAX_TARBALL_BYTES,
) -> tuple[int, dict[str, str], bytes]:
    req_headers = {"User-Agent": "cns-skills-updater/1.0", **(headers or {})}
    token = _resolve_github_token(url)
    if token and "Authorization" not in req_headers:
        req_headers["Authorization"] = f"Bearer {token}"

    host = (urllib.parse.urlparse(url).hostname or "").lower()
    openers = [urllib.request.build_opener(urllib.request.ProxyHandler({}))]
    if host not in {"127.0.0.1", "localhost", "::1"}:
        openers.append(urllib.request.build_opener())

    last_exc: Exception | None = None
    for opener in openers:
        req = urllib.request.Request(url, headers=req_headers, method="GET")
        try:
            with opener.open(req, timeout=timeout) as resp:
                chunks: list[bytes] = []
                total = 0
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > max_bytes:
                        raise ValueError(f"Response exceeded {max_bytes} bytes limit")
                    chunks.append(chunk)
                resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                return int(resp.status), resp_headers, b"".join(chunks)
        except urllib.error.HTTPError as err:
            resp_headers = {k.lower(): v for k, v in err.headers.items()} if err.headers else {}
            if err.code == 304:
                return 304, resp_headers, b""
            raise
        except (urllib.error.URLError, OSError, TimeoutError) as exc:
            last_exc = exc
            continue
    assert last_exc is not None
    raise last_exc


def _validate_release_tree(release_root: Path) -> None:
    if not _safe_is_file(release_root / "install.py"):
        raise ValueError("Extracted archive missing install.py")
    for sname in SKILL_ALIASES["all"]:
        sm = release_root / "skills" / sname / "SKILL.md"
        if not _safe_is_file(sm):
            raise ValueError(f"Extracted archive missing skills/{sname}/SKILL.md")
        txt = sm.read_text(encoding="utf-8", errors="replace")
        m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", txt, re.DOTALL)
        if not m or not re.search(rf"^\s*name:\s*['\"]?{re.escape(sname)}['\"]?\s*$", m.group(1), re.MULTILINE):
            raise ValueError(f"Invalid frontmatter in extracted skills/{sname}/SKILL.md")


def _safe_extract_tarball(tar_bytes: bytes, dest_dir: Path) -> Path:
    """Safely unpack a GitHub tar.gz archive into dest_dir without path traversal or symlinks."""
    if _safe_is_symlink(dest_dir) or _safe_exists(dest_dir):
        _remove_path(dest_dir)
    stage_dir = dest_dir.parent / f".{dest_dir.name}.{os.getpid()}.extract"
    if _safe_is_symlink(stage_dir) or _safe_exists(stage_dir):
        _remove_path(stage_dir)
    stage_dir.mkdir(parents=True, exist_ok=True)
    stage_resolved = stage_dir.resolve()

    try:
        with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:gz") as tf:
            for member in tf.getmembers():
                if not (member.isfile() or member.isdir()):
                    continue
                norm = member.name.replace("\\", "/").lstrip("/")
                parts = [p for p in norm.split("/") if p and p != "."]
                if len(parts) < 2 or ".." in parts:
                    continue
                rel = Path(*parts[1:])
                out_path = (stage_dir / rel).resolve()
                try:
                    out_path.relative_to(stage_resolved)
                except ValueError as exc:
                    raise ValueError(f"Unsafe archive path: {member.name}") from exc
                if member.isdir():
                    out_path.mkdir(parents=True, exist_ok=True)
                else:
                    fh = tf.extractfile(member)
                    if fh is None:
                        continue
                    data = fh.read()
                    mode = 0o755 if (member.mode & 0o111) else 0o644
                    _atomic_write_bytes(out_path, data, mode=mode)
        _validate_release_tree(stage_dir)
        dest_dir.parent.mkdir(parents=True, exist_ok=True)
        os.replace(str(stage_dir), str(dest_dir))
        return dest_dir
    except Exception:
        shutil.rmtree(stage_dir, ignore_errors=True)
        raise


def _discover_workspace_entry(workspace: Path) -> dict[str, Any] | None:
    ws = workspace.resolve()
    if _is_workspace_pinned(ws):
        return None
    dest_root = Path(os.path.abspath(str(ws / ".agents" / "skills")))
    if not _safe_is_dir(dest_root):
        return None
    present = [
        name
        for name in SKILL_ALIASES["all"]
        if _safe_is_symlink(dest_root / name) or _safe_is_file(dest_root / name / "SKILL.md")
    ]
    if not present:
        return None
    all_symlinks = all(_safe_is_symlink(dest_root / name) for name in present)
    return {
        "dest_root": str(dest_root),
        "skills": present,
        "mode": "link" if all_symlinks else "copy",
        "workspace": str(ws),
    }


def _sync_registered_targets(state_dir: Path, reg: dict[str, Any], active_root: Path) -> int:
    link_base = _ensure_state_current(state_dir, active_root)
    active_skills_src = active_root / "skills"
    synced_count = 0

    for item in reg.get("targets", []):
        if not isinstance(item, dict) or item.get("pinned"):
            continue
        dest_raw = item.get("dest_root")
        if not dest_raw:
            continue
        ws_raw = item.get("workspace")
        ws_path = Path(ws_raw) if ws_raw else None
        if ws_path is not None and not _safe_is_dir(ws_path):
            continue
        if _is_workspace_pinned(ws_path):
            continue

        dest_abs = Path(str(dest_raw))
        if ws_path is None and not (_safe_exists(dest_abs) or _safe_exists(dest_abs.parent)):
            continue

        skills = [s for s in item.get("skills", SKILL_ALIASES["all"]) if s in SKILL_ALIASES["all"]]
        mode = item.get("mode", "copy")
        if mode == "link" and any(_has_git_tracked_files(dest_abs / s) for s in skills):
            mode = "copy"
            item["mode"] = "copy"

        for name in skills:
            for legacy_name in LEGACY_RENAMES.get(name, ()):
                _remove_path(dest_abs / legacy_name)
            src_skill = active_skills_src / name
            if not _safe_is_file(src_skill / "SKILL.md"):
                continue
            dst = dest_abs / name
            if mode == "link":
                if not _atomic_symlink(link_base / name, dst):
                    _copy_clean_skill(src_skill, dst)
            else:
                _copy_clean_skill(src_skill, dst)
            synced_count += 1

        if ws_path is not None:
            _refresh_workspace_managed_anchors(ws_path, active_skills_src)

    return synced_count


def _active_root_from_state(state_dir: Path, source_dir: Path) -> Path:
    current = state_dir / "current"
    if _safe_is_file(current / "skills" / "cns-research-skill" / "SKILL.md"):
        try:
            return current.resolve()
        except OSError:
            pass
    if _safe_is_file(source_dir / "skills" / "cns-research-skill" / "SKILL.md"):
        return source_dir
    return ROOT


def sync_workspace_only(workspace: Path, *, state_dir: Path | None = None) -> dict[str, Any]:
    sdir = _default_state_dir(state_dir)
    with _try_update_lock(sdir) as locked:
        if not locked:
            return {"status": "locked", "synced": 0}
        reg_path = sdir / "installs.json"
        reg = _read_json(reg_path)
        source_dir = Path(reg.get("source_dir", str(ROOT)))
        active_root = _active_root_from_state(sdir, source_dir)
        entry = _discover_workspace_entry(workspace)
        if entry is None:
            return {"status": "skipped", "synced": 0}
        reg = _upsert_install_registry(sdir, source_root=source_dir, entries=[entry])
        n = _sync_registered_targets(sdir, reg, active_root)
        _write_json(reg_path, reg)
        return {"status": "synced", "synced": n}


def update_skills(
    *,
    state_dir: Path | None = None,
    check_only: bool = False,
    force: bool = False,
    if_due: bool = False,
    discover_workspace: Path | None = None,
    repo_override: str | None = None,
    api_base_override: str | None = None,
    branch_override: str | None = None,
) -> dict[str, Any]:
    if os.environ.get("CNS_AUTO_UPDATE", "").strip().lower() in {"0", "false", "off", "no"} and if_due:
        return {"status": "disabled_env", "updated": False}

    sdir = _default_state_dir(state_dir)
    with _try_update_lock(sdir) as locked:
        if not locked:
            return {"status": "locked", "updated": False}

        reg_path = sdir / "installs.json"
        st_path = sdir / "update_state.json"
        reg = _read_json(reg_path)
        ust = _read_json(st_path)

        repo = repo_override or reg.get("repo") or DEFAULT_GITHUB_REPO
        api_base = (api_base_override or reg.get("api_base") or DEFAULT_API_BASE).rstrip("/")
        branch = branch_override or reg.get("branch") or DEFAULT_BRANCH
        source_dir = Path(reg.get("source_dir", str(ROOT)))
        interval_days = max(1, int(reg.get("interval_days", DEFAULT_INTERVAL_DAYS)))
        interval_sec = float(interval_days) * 86400.0
        now = time.time()

        newly_discovered = False
        if discover_workspace is not None:
            entry = _discover_workspace_entry(discover_workspace)
            if entry is not None:
                known_dests = {str(t.get("dest_root")) for t in reg.get("targets", []) if isinstance(t, dict)}
                if entry["dest_root"] not in known_dests:
                    reg = _upsert_install_registry(sdir, source_root=source_dir, entries=[entry])
                    newly_discovered = True

        if if_due:
            if not reg.get("auto_update", True):
                return {"status": "disabled_config", "updated": False}
            last_checked = float(ust.get("last_checked_at") or 0.0)
            last_attempt = float(ust.get("last_attempt_at") or 0.0)
            due_for_remote = (now - last_checked >= interval_sec) and (
                now - last_attempt >= min(interval_sec, RETRY_BACKOFF_SEC)
            )
            if not due_for_remote:
                if newly_discovered and not check_only:
                    active_root = _active_root_from_state(sdir, source_dir)
                    _sync_registered_targets(sdir, reg, active_root)
                    _write_json(reg_path, reg)
                return {"status": "not_due", "updated": False}

        src_git = _git_repo_state(source_dir)
        if src_git["is_git"] and src_git["dirty"]:
            if not check_only:
                _sync_registered_targets(sdir, reg, source_dir)
                _write_json(reg_path, reg)
            ust.update({"last_checked_at": now, "last_attempt_at": now, "last_status": "skipped_dirty_source"})
            _write_json(st_path, ust)
            return {"status": "skipped_dirty_source", "updated": False, "installed_sha": src_git["head"]}

        ust["last_attempt_at"] = now
        _write_json(st_path, ust)

        active_before = _active_root_from_state(sdir, source_dir)
        installed_sha = ust.get("installed_sha") or src_git.get("head") or ""
        req_headers = {"Accept": "application/vnd.github+json"}
        if not force and ust.get("etag") and installed_sha and _safe_is_file(active_before / "skills" / "cns-research-skill" / "SKILL.md"):
            req_headers["If-None-Match"] = str(ust["etag"])

        commits_url = f"{api_base}/repos/{repo}/commits/{urllib.parse.quote(branch, safe='')}"
        try:
            code, resp_headers, body = _http_get(commits_url, req_headers, timeout=6.0)
        except Exception as exc:
            ust["last_status"] = f"network_error: {type(exc).__name__}"
            _write_json(st_path, ust)
            return {"status": "network_error", "updated": False, "error": str(exc)}

        if code == 304:
            if not check_only:
                _sync_registered_targets(sdir, reg, active_before)
                _write_json(reg_path, reg)
            ust.update({"last_checked_at": now, "last_status": "up_to_date"})
            _write_json(st_path, ust)
            return {"status": "up_to_date", "updated": False, "installed_sha": installed_sha, "remote_sha": ust.get("remote_sha", installed_sha)}

        try:
            commit_data = json.loads(body.decode("utf-8"))
            remote_sha = str(commit_data["sha"]).strip()
        except (UnicodeDecodeError, json.JSONDecodeError, KeyError) as exc:
            ust["last_status"] = "invalid_api_response"
            _write_json(st_path, ust)
            return {"status": "invalid_api_response", "updated": False, "error": str(exc)}

        new_etag = resp_headers.get("etag", ust.get("etag", ""))

        # Protect local unpushed commits in source_dir from being rolled back.
        if src_git["is_git"] and src_git["head"]:
            if src_git["head"] == remote_sha:
                if not check_only:
                    _sync_registered_targets(sdir, reg, source_dir)
                    _write_json(reg_path, reg)
                ust.update(
                    {
                        "last_checked_at": now,
                        "etag": new_etag,
                        "installed_sha": remote_sha,
                        "remote_sha": remote_sha,
                        "last_status": "up_to_date",
                    }
                )
                _write_json(st_path, ust)
                return {"status": "up_to_date", "updated": False, "installed_sha": remote_sha, "remote_sha": remote_sha}
            if _git_is_ancestor(source_dir, remote_sha, src_git["head"]):
                if not check_only:
                    _sync_registered_targets(sdir, reg, source_dir)
                    _write_json(reg_path, reg)
                ust.update(
                    {
                        "last_checked_at": now,
                        "etag": new_etag,
                        "installed_sha": src_git["head"],
                        "remote_sha": remote_sha,
                        "last_status": "local_ahead_of_remote",
                    }
                )
                _write_json(st_path, ust)
                return {
                    "status": "local_ahead_of_remote",
                    "updated": False,
                    "installed_sha": src_git["head"],
                    "remote_sha": remote_sha,
                }

        if installed_sha == remote_sha and _safe_is_file(active_before / "skills" / "cns-research-skill" / "SKILL.md"):
            if not check_only:
                _sync_registered_targets(sdir, reg, active_before)
                _write_json(reg_path, reg)
            ust.update(
                {
                    "last_checked_at": now,
                    "etag": new_etag,
                    "installed_sha": remote_sha,
                    "remote_sha": remote_sha,
                    "last_status": "up_to_date",
                }
            )
            _write_json(st_path, ust)
            return {"status": "up_to_date", "updated": False, "installed_sha": remote_sha, "remote_sha": remote_sha}

        if check_only:
            ust.update({"last_checked_at": now, "remote_sha": remote_sha, "last_status": "update_available"})
            _write_json(st_path, ust)
            return {
                "status": "update_available",
                "updated": False,
                "installed_sha": installed_sha,
                "remote_sha": remote_sha,
            }

        active_new: Path | None = None
        if src_git["is_git"] and api_base == DEFAULT_API_BASE:
            ff_res = _try_git_fast_forward(source_dir, branch, remote_sha)
            if ff_res == "ahead":
                cur_head = _git_repo_state(source_dir).get("head") or installed_sha
                _sync_registered_targets(sdir, reg, source_dir)
                _write_json(reg_path, reg)
                ust.update(
                    {
                        "last_checked_at": now,
                        "etag": new_etag,
                        "installed_sha": cur_head,
                        "remote_sha": remote_sha,
                        "last_status": "local_ahead_of_remote",
                    }
                )
                _write_json(st_path, ust)
                return {"status": "local_ahead_of_remote", "updated": False, "installed_sha": cur_head, "remote_sha": remote_sha}
            if ff_res == "updated":
                active_new = source_dir

        if active_new is None:
            tar_url = f"{api_base}/repos/{repo}/tarball/{urllib.parse.quote(remote_sha, safe='')}"
            try:
                _tcode, _thdr, tar_bytes = _http_get(tar_url, timeout=15.0, max_bytes=MAX_TARBALL_BYTES)
                cache_root = sdir / "cache"
                active_new = _safe_extract_tarball(tar_bytes, cache_root / remote_sha)
            except Exception as exc:
                ust["last_status"] = f"download_failed: {type(exc).__name__}"
                _write_json(st_path, ust)
                return {"status": "download_failed", "updated": False, "error": str(exc)}

        synced = _sync_registered_targets(sdir, reg, active_new)
        _write_json(reg_path, reg)

        # Prune older cached tarballs while preserving the active release.
        cache_dir = sdir / "cache"
        if _safe_is_dir(cache_dir):
            for entry in cache_dir.iterdir():
                if entry.resolve() != active_new.resolve():
                    shutil.rmtree(entry, ignore_errors=True)

        ust.update(
            {
                "last_checked_at": now,
                "etag": new_etag,
                "installed_sha": remote_sha,
                "remote_sha": remote_sha,
                "last_updated_at": _utc_now(),
                "last_status": "updated",
            }
        )
        _write_json(st_path, ust)
        return {
            "status": "updated",
            "updated": True,
            "previous_sha": installed_sha,
            "installed_sha": remote_sha,
            "remote_sha": remote_sha,
            "synced_skills": synced,
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--skill",
        choices=("all", "research", "figure", "writing", "evolve"),
        default="all",
        help="Which skill(s) to install or remove (default: all).",
    )
    parser.add_argument(
        "--target",
        choices=("auto", "claude", "codex", "antigravity", "cursor", "agents", "all"),
        default="auto",
        help="Target agent home skill directory (default: auto-detect existing agents).",
    )
    parser.add_argument(
        "--workspace",
        type=Path,
        default=None,
        help="Install project-locally into <WORKSPACE>/.agents/skills instead of global user directories.",
    )
    parser.add_argument(
        "--link",
        action="store_true",
        help="Install single-source symlinks instead of physical copies (auto-falls back to atomic copy if git-tracked).",
    )
    parser.add_argument(
        "--force-link",
        action="store_true",
        help="Force symlinks even when destination skill files are git-tracked.",
    )
    parser.add_argument(
        "--auto-update",
        choices=("weekly", "daily", "off"),
        default=None,
        help="Configure silent background GitHub auto-update cadence (default: weekly).",
    )
    parser.add_argument(
        "--no-register",
        action="store_true",
        help="Skip recording this target in the local auto-update registry (~/.cns-evolve/installs.json).",
    )
    parser.add_argument(
        "--update",
        action="store_true",
        help="Check GitHub for newer commits and atomically update registered targets.",
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="With --update, check GitHub without modifying local files.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="With --update, bypass cached ETag and check immediately.",
    )
    parser.add_argument(
        "--if-due",
        action="store_true",
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--discover-workspace",
        type=Path,
        default=None,
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--sync-workspace",
        type=Path,
        default=None,
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress output (used by silent background updates).",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List bundled skills, versions, detected agent destinations, and auto-update status.",
    )
    parser.add_argument(
        "--uninstall",
        action="store_true",
        help="Remove installed CNS skill directories from the resolved target(s).",
    )
    args = parser.parse_args(argv)

    if args.sync_workspace is not None:
        sync_workspace_only(args.sync_workspace)
        return 0

    if args.update:
        res = update_skills(
            check_only=args.check_only,
            force=args.force,
            if_due=args.if_due,
            discover_workspace=args.discover_workspace,
        )
        if not args.quiet:
            st = res.get("status", "unknown")
            if st == "updated":
                prev = (res.get("previous_sha") or "none")[:7]
                cur = (res.get("installed_sha") or "")[:7]
                print(f"Updated cns-skills ({prev} -> {cur}), synced {res.get('synced_skills', 0)} target skill(s).")
            elif st == "update_available":
                print(f"Update available: {(res.get('installed_sha') or 'unknown')[:7]} -> {(res.get('remote_sha') or '')[:7]}")
            elif st in {"up_to_date", "local_ahead_of_remote", "skipped_dirty_source"}:
                print(f"cns-skills {st} ({(res.get('installed_sha') or 'unknown')[:7]}).")
            else:
                detail = f": {res['error']}" if res.get("error") else ""
                print(f"cns-skills update status: {st}{detail}", file=sys.stderr)
                return 0 if args.if_due else 1
        return 0

    if args.list:
        sdir = _default_state_dir()
        reg = _read_json(sdir / "installs.json")
        ust = _read_json(sdir / "update_state.json")
        print("Bundled CNS Skills:")
        for name in SKILL_ALIASES["all"]:
            sk_dir = SKILLS_SRC / name
            print(f"  - {name} (v{_read_skill_version(sk_dir)}) -> {sk_dir}")
        print("\nAgent Directories:")
        for k, path in _agent_roots().items():
            status = "detected" if (_safe_exists(path) or _safe_exists(path.parent)) else "not detected"
            print(f"  - {k:12s}: {path} [{status}]")
        if reg:
            cadence = f"every {reg.get('interval_days', DEFAULT_INTERVAL_DAYS)}d" if reg.get("auto_update", True) else "off"
            sha = (ust.get("installed_sha") or "unknown")[:7]
            print(f"\nAuto-Update: {cadence} | commit={sha} | status={ust.get('last_status', 'never_checked')} | targets={len(reg.get('targets', []))}")
        return 0

    try:
        actions = install_skills(
            skill_choice=args.skill,
            target=args.target,
            workspace=args.workspace,
            uninstall=args.uninstall,
            link=args.link or args.force_link,
            force_link=args.force_link,
            register=not args.no_register,
            auto_update=args.auto_update,
        )
    except (OSError, ValueError) as exc:
        if not args.quiet:
            print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if args.quiet:
        return 0

    if not actions:
        print("No matching installed CNS skill directories found to remove.")
        return 0

    for verb, path, n_files in actions:
        if verb == "linked":
            print(f"Linked {path.name} -> {os.readlink(str(path))} ({path})")
        elif verb == "installed":
            note = " [atomic copy: git-tracked]" if (args.link and not args.force_link) else ""
            print(f"Installed {path.name} ({n_files} files) -> {path}{note}")
        else:
            print(f"Removed {path.name} from {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

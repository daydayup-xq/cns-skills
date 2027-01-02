#!/usr/bin/env python3
"""Zero-dependency research truth-map, ledger, and audit CLI for cns-research-skill (Python 3.9+)."""

from __future__ import annotations

import argparse
import copy
import csv
import ctypes
import datetime as dt
import hashlib
import io
import json
import math
import os
import platform
import re
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
from collections import deque
from contextlib import contextmanager, nullcontext, suppress
from itertools import zip_longest
from pathlib import Path
from typing import Any, Iterator

CNS_DIRNAME = ".cns"
TRUTH_MAP_FILE = "TRUTH_MAP.json"
NOW_FILE = "NOW.md"
KNOWLEDGE_FILE = "KNOWLEDGE.md"
ARCHIVE_MARKER = re.compile(r"^<!--[ \t]*cns:archive[ \t]+(KNOWLEDGE\.[\w.-]+\.md)[ \t]*-->[ \t]*$")
HARNESS_NOTES_FILE = "HARNESS_NOTES.md"
LEDGER_DIR = "ledger"
RUNS_DIR = "runs"
LOCK_FILE = ".lock"

HYPOTHESES_LEDGER = "hypotheses.jsonl"
RUNS_LEDGER = "runs.jsonl"
LESSONS_LEDGER = "lessons.jsonl"

ANCHOR_START = "<!-- cns-research:start -->"
ANCHOR_END = "<!-- cns-research:end -->"
RGIGNORE_START = "# cns-research:start (auto-managed quarantine shield)"
RGIGNORE_END = "# cns-research:end"
GITIGNORE_START = "# cns-research:gitignore:start (auto-managed large/scratch ignores)"
GITIGNORE_END = "# cns-research:gitignore:end"
LEGACY_NOW_START = "<!-- cns:auto:start -->"
LEGACY_NOW_END = "<!-- cns:auto:end -->"
AUTO_NOW_START = "<!-- cns:decisions:start -->"
AUTO_NOW_END = "<!-- cns:decisions:end -->"
FINDINGS_START = "<!-- cns:findings:start -->"
FINDINGS_END = "<!-- cns:findings:end -->"
INDEX_BYTES = 16 * 1024

DEFAULT_MAX_CUSTOM_LOSSES = 3
DEFAULT_MAX_ACTIVE_SNAPSHOTS = 20
MAX_FRONTIER_METRICS = 3
UNGRADED = (None, "", "pending")
CNS_GIT_REF_PREFIX = "refs/cns/runs/"
DEFAULT_ENV_CMD = "uv run python"
SCRATCH_WARN_THRESHOLD = 5
MAX_SCAN_FILES_IN_DATA_DIR = 50
SCAFFOLD_DIRS = ("src", "src/data", "base_src", "eval", "configs", "data", "outputs", "scratch", "_archive")

SKIP_SCAN_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".cns",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "node_modules",
    ".venv",
    "venv",
    "env",
    ".conda",
    "wandb",
    "mlruns",
    ".ipynb_checkpoints",
    "_archive",
    "dist",
    "build",
    ".eggs",
}

BUZZWORD_PATTERNS = [
    r"\b(?:adaptive|hierarchical|synergistic|unified|holistic|dynamic|multi[- ]scale|cross[- ]modal|self[- ]evolving|holistically|synergistically)\b",
]

STANDARD_ML_ACRONYMS = {
    "ADAM",
    "ADAMW",
    "AUPRC",
    "AUROC",
    "BERT",
    "BF16",
    "BLEU",
    "CLIP",
    "COCO",
    "CUDA",
    "DDIM",
    "DDPM",
    "DINO",
    "DPO",
    "DETR",
    "ELBO",
    "FID",
    "FLOP",
    "FLOPS",
    "FP16",
    "FP32",
    "FSDP",
    "GPT",
    "GRPO",
    "INFO",
    "INT8",
    "KL",
    "LORA",
    "LPIPS",
    "LSTM",
    "MCMC",
    "MCTS",
    "MMLU",
    "MNIST",
    "MOE",
    "NCCL",
    "NERF",
    "NLL",
    "OOD",
    "PPO",
    "PSNR",
    "QLORA",
    "RELU",
    "RLHF",
    "RMSE",
    "ROPE",
    "ROUGE",
    "SFT",
    "SOTA",
    "SSIM",
    "SWIGLU",
    "SWIN",
    "VRAM",
    "WANDB",
    "YAML",
    "YOLO",
}

VERSION_SUFFIX_RE = re.compile(
    r"^(?P<stem>.+?)(?:[_-](?:v\d+|ver\d+|old|new|bak|backup|copy|final\d*|tmp|orig|legacy|fixed|draft\d*))+$",
    re.IGNORECASE,
)
VERSION_DIR_RE = re.compile(r"^(?:v\d+|ver\d+|old|legacy|backup|exp_old|draft\d*)$", re.IGNORECASE)
ORPHAN_RESULT_TOKEN_RE = re.compile(
    r"(?:^|[/\\._-])(?:results?|metrics?|scores?|evals?|bench(?:mark)?s?|summary|reports?|ablat\w*|tables?|best)(?:[/\\._-]|$)",
    re.IGNORECASE,
)


def _utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _today_compact() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d")


def _is_relative_to(path: Path, base: Path) -> bool:
    try:
        path.relative_to(base)
        return True
    except ValueError:
        return False


def _resolve_project_path(root: Path, raw: str) -> Path:
    p = Path(raw).expanduser()
    return p.resolve() if p.is_absolute() else (root / p).resolve()


def _rel_or_abs(path: Path, root: Path) -> str:
    resolved = path.resolve()
    root_res = root.resolve()
    if _is_relative_to(resolved, root_res):
        return resolved.relative_to(root_res).as_posix()
    return resolved.as_posix() if os.name != "nt" else str(resolved)


def _norm_project_ref(root: Path, raw: str) -> str:
    raw_clean = raw.strip()
    if not raw_clean:
        return ""
    resolved = _resolve_project_path(root, raw_clean)
    return _rel_or_abs(resolved, root)


def _git_common_main_root(cwd: Path) -> tuple[Path | None, Path | None]:
    """Return (main_repo_root, current_worktree_root) when inside a git repo/worktree."""
    run_kw = dict(cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=3, check=False)
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], **run_kw)
        if top.returncode != 0:
            return None, None
        wt_root = Path(top.stdout.strip()).resolve()
        common = subprocess.run(["git", "rev-parse", "--git-common-dir"], **run_kw)
        if common.returncode != 0:
            return wt_root, wt_root
        common_raw = Path(common.stdout.strip())
        common_dir = common_raw.resolve() if common_raw.is_absolute() else (cwd / common_raw).resolve()
        main_root = common_dir.parent if common_dir.name == ".git" else wt_root
        return main_root, wt_root
    except (OSError, subprocess.SubprocessError):
        return None, None


def _resolve_workspace(explicit: str | None, *, walk_up: bool = True) -> tuple[Path, Path]:
    """Resolve (cns_root, code_root). In a linked git worktree, shares main repo's .cns/ while keeping code_root local."""
    start_dir = Path(explicit).expanduser().resolve() if explicit else Path.cwd().resolve()
    if (start_dir / CNS_DIRNAME / TRUTH_MAP_FILE).is_file():
        return start_dir, start_dir
    if walk_up:
        # A linked worktree can itself live under the main checkout's ledger.
        main_root, wt_root = _git_common_main_root(start_dir)
        if wt_root and main_root and wt_root != main_root:
            for candidate in (wt_root, main_root, *wt_root.parents):
                if (candidate / CNS_DIRNAME / TRUTH_MAP_FILE).is_file():
                    return candidate, wt_root
        for candidate in start_dir.parents:
            if (candidate / CNS_DIRNAME / TRUTH_MAP_FILE).is_file():
                return candidate, candidate
    return start_dir, start_dir


def _resolve_root(explicit: str | None, *, walk_up: bool = True) -> Path:
    cns_root, _code_root = _resolve_workspace(explicit, walk_up=walk_up)
    return cns_root


def _cns_dir(root: Path) -> Path:
    return root / CNS_DIRNAME


def _truth_path(root: Path) -> Path:
    return _cns_dir(root) / TRUTH_MAP_FILE


def _ledger_path(root: Path, filename: str) -> Path:
    return _cns_dir(root) / LEDGER_DIR / filename


def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        os.replace(str(tmp_path), str(path))
    except Exception:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
        raise


@contextmanager
def _workspace_lock(root: Path, timeout_sec: float = 15.0) -> Iterator[None]:
    lock_path = _cns_dir(root) / LOCK_FILE
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + timeout_sec
    acquired = False
    while True:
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
                age = time.time() - lock_path.stat().st_mtime
                if age > 120.0:
                    lock_path.unlink()
                    continue
            except OSError:
                pass
            if time.monotonic() >= deadline:
                raise TimeoutError(f"Timed out waiting for workspace lock: {lock_path}")
            time.sleep(0.05)
    try:
        yield
    finally:
        if acquired and lock_path.exists():
            try:
                lock_path.unlink()
            except OSError:
                pass


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, data: Any) -> None:
    _atomic_write_text(path, json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        rows.append(json.loads(line))
    return rows


def _append_jsonl(path: Path, item: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(item, ensure_ascii=False, allow_nan=False) + "\n"
    with path.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(line)


def _write_jsonl(path: Path, items: list[dict[str, Any]]) -> None:
    text = "\n".join(json.dumps(x, ensure_ascii=False, allow_nan=False) for x in items)
    _atomic_write_text(path, (text + "\n") if text else "")


def _load_truth(root: Path) -> dict[str, Any]:
    tp = _truth_path(root)
    if not tp.is_file():
        raise FileNotFoundError(
            f"CNS research workspace not initialized at {root}. Run 'cns_lab.py init' or 'cns_lab.py adopt --apply' first."
        )
    return _read_json(tp)


def _save_truth(root: Path, data: dict[str, Any]) -> None:
    data["updated_at"] = _utc_now()
    _write_json(_truth_path(root), data)


def _sha256_path(path: Path) -> str:
    h = hashlib.sha256()
    if path.is_file():
        with path.open("rb") as fh:
            for chunk in iter(lambda: fh.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()
    if path.is_dir():
        entries = sorted(
            p
            for p in path.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts and p.suffix.lower() not in {".pyc", ".pyo"}
        )
        for entry in entries:
            rel = entry.relative_to(path).as_posix().encode("utf-8")
            h.update(rel + b"\0")
            with entry.open("rb") as fh:
                for chunk in iter(lambda: fh.read(65536), b""):
                    h.update(chunk)
            h.update(b"\0")
        return h.hexdigest()
    raise FileNotFoundError(f"Path does not exist: {path}")


def _upsert_managed_block(path: Path, start_marker: str, end_marker: str, body: str) -> str:
    block = f"{start_marker}\n{body.rstrip()}\n{end_marker}\n"
    if not path.is_file():
        _atomic_write_text(path, block)
        return "created"
    existing = path.read_text(encoding="utf-8")
    pattern = re.compile(
        re.escape(start_marker) + r".*?" + re.escape(end_marker) + r"\n?",
        re.DOTALL,
    )
    if pattern.search(existing):
        # Lambda avoids regex backslash escape interpretation (Windows paths / LaTeX math)
        updated = pattern.sub(lambda _m: block, existing, count=1)
        _atomic_write_text(path, updated)
        return "updated"
    sep = "" if (not existing or existing.endswith("\n")) else "\n"
    extra = "\n" if existing.strip() else ""
    _atomic_write_text(path, existing + sep + extra + block)
    return "appended"


def _remove_managed_block(path: Path, start_marker: str, end_marker: str) -> str:
    if not path.is_file():
        return "absent"
    existing = path.read_text(encoding="utf-8")
    pattern = re.compile(
        r"\n?" + re.escape(start_marker) + r".*?" + re.escape(end_marker) + r"\n?",
        re.DOTALL,
    )
    if not pattern.search(existing):
        return "unchanged"
    cleaned = pattern.sub("\n", existing).strip()
    if not cleaned:
        path.unlink()
        return "deleted"
    _atomic_write_text(path, cleaned + "\n")
    return "removed_block"


def _agents_anchor_body() -> str:
    return """## CNS Research Ground-Truth Protocol
- Use the pinned `cns-research-skill` and its `scripts/cns_lab.py`. Resume with `status --brief --track NAME` or `.cns/NOW.md` without reinitializing. Read only as far as the decision requires. Links are lookups.
- Keep the North Star Thesis, approved phase, exit test and environment; record only user-stated non-goals (never project-wide test bans) and update phase, exit test and non-goals when user direction advances to full benchmarks, figures or papers. Reuse the study. For an independent question ask once about a separate track and honor prior decisions.
- Preserve existing paths. New work uses `src/` for code, `src/data/` for preparation, `base_src/` for upstream baselines, `eval/` for scoring, `configs/` for variants, `data/` or shared storage for inputs and `outputs/` per run.
- Use `scratch/` for probes, `--attach` for reviewed scripts and non-sensitive configs and `gc --dry-run` before moving unused files to `_archive/`.
- Check `where datasets` and shared caches before fetching or preparing data. Reuse matching versions. Use `register dataset` for new entries in `.cns/TRUTH_MAP.json`. Freeze evaluation code and splits. Bind `--data ID --eval ID` for comparisons. Within each run, fit on train and select checkpoints or tune on validation; keep test out of training and tuning, evaluate fixed candidates on test during development, and report test results for L2 and papers.
- Before relying on assets or results, consult `status --track NAME` or `where TEXT`. Respect ownership, pauses, the TRUTH_MAP allowlist and verified runs. Check jobs and evidence. Use `run` or `start` at launch, `compare` before grading good, then `verdict`.
- At exploration or pivot, compare 3–5 candidates pairwise, including 1–2 wildcards. Trace relevant lineage and failures, predict mechanisms and falsifiers. Never narrow the question to local data or reject a mechanism on an under-converged proxy. Follow the skill's subtraction and pivot rules on affected branches.
- After each batch use `lesson`. Revise a finding via `knowledge` only when its answer, scope, key evidence or strongest exception changes. Write in the user's language and script unless asked otherwise. Preserve quotes, identifiers and raw evidence. Keep details in the study. Use `track NAME --expect REV` for choices and next steps. Use `lesson --kind harness` for recurring traps in HARNESS_NOTES.md."""


def _install_agent_anchors(root: Path, include_bridges: bool = True) -> dict[str, str]:
    results: dict[str, str] = {}
    results["AGENTS.md"] = _upsert_managed_block(root / "AGENTS.md", ANCHOR_START, ANCHOR_END, _agents_anchor_body())
    if include_bridges:
        results["CLAUDE.md"] = _upsert_managed_block(root / "CLAUDE.md", ANCHOR_START, ANCHOR_END, "@AGENTS.md")
        results["GEMINI.md"] = _upsert_managed_block(root / "GEMINI.md", ANCHOR_START, ANCHOR_END, "@./AGENTS.md")
    return results


def _uninstall_agent_anchors(root: Path) -> dict[str, str]:
    results: dict[str, str] = {}
    for name in ("AGENTS.md", "CLAUDE.md", "GEMINI.md"):
        results[name] = _remove_managed_block(root / name, ANCHOR_START, ANCHOR_END)
    return results


def _maybe_refresh_managed_anchors(root: Path) -> bool:
    """Silently keep an existing managed CNS block in AGENTS.md aligned with the active skill without creating files."""
    agents_md = root / "AGENTS.md"
    try:
        if agents_md.is_symlink() or not agents_md.is_file():
            return False
        existing = agents_md.read_text(encoding="utf-8")
        if ANCHOR_START not in existing or ANCHOR_END not in existing:
            return False
        body = _agents_anchor_body()
        expected_block = f"{ANCHOR_START}\n{body.rstrip()}\n{ANCHOR_END}\n"
        if expected_block in existing:
            return False
        tp = _truth_path(root)
        if tp.is_file():
            truth = _read_json(tp)
            if truth.get("project", {}).get("pin_skills") or truth.get("policy", {}).get("pin_skills"):
                return False
            if "AGENTS.md" in (truth.get("frozen_hashes") or {}):
                return False
        return _upsert_managed_block(agents_md, ANCHOR_START, ANCHOR_END, body) == "updated"
    except Exception:
        return False


def _maybe_trigger_auto_update(workspace_root: Path | None = None, *, _allow_in_tests: bool = False) -> bool:
    """Spawn a detached weekly silent skill update when due (0 ms foreground wait, zero stdout/stderr)."""
    try:
        if not _allow_in_tests and ("unittest" in sys.modules or "pytest" in sys.modules):
            return False
        if os.environ.get("CNS_AUTO_UPDATE", "").strip().lower() in {"0", "false", "off", "no"}:
            return False
        env_home = os.environ.get("CNS_EVOLVE_HOME", "").strip()
        state_dir = Path(env_home).expanduser().resolve() if env_home else (Path.home() / ".cns-evolve").resolve()
        reg_path = state_dir / "installs.json"
        updater_py = state_dir / "updater.py"
        if not (reg_path.is_file() and updater_py.is_file()):
            return False
        reg = json.loads(reg_path.read_text(encoding="utf-8"))
        if not isinstance(reg, dict) or not reg.get("auto_update", True):
            return False
        interval_sec = max(1, int(reg.get("interval_days", 7))) * 86400.0
        ust_path = state_dir / "update_state.json"
        ust = json.loads(ust_path.read_text(encoding="utf-8")) if ust_path.is_file() else {}
        now = time.time()
        last_checked = float(ust.get("last_checked_at") or 0.0)
        last_attempt = float(ust.get("last_attempt_at") or 0.0)
        due = (now - last_checked >= interval_sec) and (now - last_attempt >= min(interval_sec, 21600.0))

        unregistered_ws = False
        if workspace_root is not None:
            ws_skills = Path(os.path.abspath(str(workspace_root / ".agents" / "skills")))
            if ws_skills.is_dir() and any(
                (ws_skills / s).exists() or (ws_skills / s).is_symlink()
                for s in ("cns-research-skill", "cns-figure-skill", "cns-writing-skill", "cns-evolve-skill")
            ):
                known = {str(t.get("dest_root")) for t in reg.get("targets", []) if isinstance(t, dict)}
                unregistered_ws = str(ws_skills) not in known

        if not due and not unregistered_ws:
            return False

        cmd = [sys.executable, "-B", str(updater_py)]
        if due:
            cmd.extend(["--update", "--if-due", "--quiet"])
            if workspace_root is not None:
                cmd.extend(["--discover-workspace", str(workspace_root)])
        else:
            cmd.extend(["--sync-workspace", str(workspace_root), "--quiet"])

        popen_kw: dict[str, Any] = dict(
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
        )
        if os.name == "nt":
            popen_kw["creationflags"] = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        else:
            popen_kw["start_new_session"] = True
        subprocess.Popen(cmd, **popen_kw)
        return True
    except Exception:
        return False


def _sync_rgignore(root: Path, truth: dict[str, Any]) -> str:
    root_res = root.resolve()
    quarantine = truth.get("quarantine", [])
    lines: list[str] = []
    seen: set[str] = set()
    for item in quarantine:
        raw = str(item.get("path", "")).strip()
        if not raw:
            continue
        target = _resolve_project_path(root_res, raw)
        if not _is_relative_to(target, root_res):
            continue
        rel = target.relative_to(root_res).as_posix().rstrip("/")
        if not rel or rel == ".":
            continue
        anchored = "/" + rel + ("/" if target.is_dir() else "")
        if anchored not in seen:
            seen.add(anchored)
            lines.append(anchored)
    if (root_res / "_archive").exists() and "/_archive/" not in seen:
        lines.append("/_archive/")
    rg_path = root_res / ".rgignore"
    if not lines:
        return _remove_managed_block(rg_path, RGIGNORE_START, RGIGNORE_END)
    return _upsert_managed_block(rg_path, RGIGNORE_START, RGIGNORE_END, "\n".join(sorted(lines)))


def _git_info(root: Path) -> tuple[dict[str, Any], str]:
    run_kw = dict(cwd=str(root), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5, check=False)
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], **run_kw)
        if top.returncode != 0:
            return {"available": False, "commit": None, "branch": None, "dirty": False, "untracked_files": []}, ""
        commit = subprocess.run(["git", "rev-parse", "HEAD"], **run_kw)
        branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], **run_kw)
        status = subprocess.run(["git", "status", "--porcelain"], **run_kw)
        status_lines = [ln for ln in status.stdout.splitlines() if ln.strip()]
        dirty = bool(status_lines)
        untracked = [ln[3:].strip() for ln in status_lines if ln.startswith("?? ")][:20]
        patch_text = ""
        if dirty and commit.returncode == 0:
            diff = subprocess.run(
                ["git", "diff", "HEAD"],
                cwd=str(root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=10,
                check=False,
            )
            patch_text = diff.stdout
        return (
            {
                "available": True,
                "commit": commit.stdout.strip() if commit.returncode == 0 else None,
                "branch": branch.stdout.strip() if branch.returncode == 0 else None,
                "dirty": dirty,
                "untracked_files": untracked,
            },
            patch_text,
        )
    except (OSError, subprocess.SubprocessError):
        return {"available": False, "commit": None, "branch": None, "dirty": False, "untracked_files": []}, ""


def _process_start(pid: int | None) -> str:
    """Linux start ticks distinguish recycled PIDs on the same host."""
    if pid and sys.platform.startswith("linux"):
        try:
            fields = Path(f"/proc/{pid}/stat").read_bytes().rsplit(b") ", 1)[1].split()
            return "zombie" if fields[0] == b"Z" else str(int(fields[19]))
        except (OSError, IndexError, ValueError):
            pass
    return ""


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        try:
            kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
            handle = kernel32.OpenProcess(0x1000, False, int(pid))
            if not handle:
                return False
            try:
                exit_code = ctypes.c_ulong(0)
                if not kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
                    return False
                return exit_code.value == 259  # STILL_ACTIVE
            finally:
                kernel32.CloseHandle(handle)
        except Exception:
            return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False


def _count_scratch_files(root: Path) -> list[Path]:
    scratch_dir = root / "scratch"
    if scratch_dir.is_symlink() or not scratch_dir.is_dir():
        return []
    return sorted(
        p
        for p in scratch_dir.rglob("*")
        if p.is_file() and not p.is_symlink()
        and p.name not in {".gitkeep", "README.md", ".DS_Store"}
        and "__pycache__" not in p.parts
        and p.suffix.lower() not in {".pyc", ".pyo"}
    )


def _sync_git_exclude(root: Path, *, use_gitignore: bool = False) -> str:
    """Keep local artifacts out of normal Git staging without hiding preprocessing code."""
    entries = [".cns/", "_archive/", "scratch/"]
    if use_gitignore:
        path = root / ".gitignore"
        text = path.read_text(encoding="utf-8") if path.is_file() else ""
        # Never negate an existing project exclusion. If Git is unavailable, trust only a fresh scaffold.
        fresh = not text.strip() and not any((p / ".git").exists() for p in (root, *root.parents))
        expose = fresh or text.startswith(GITIGNORE_START + "\ndata/\n!/src/data/\n")
        with suppress(OSError, subprocess.TimeoutExpired):
            check = subprocess.run(["git", "check-ignore", "--no-index", "-q", "src/data/"], cwd=root,
                                   capture_output=True, timeout=5)
            if check.returncode in (0, 1):
                expose = check.returncode == 1
        rules = ["data/", "!/src/data/"] if expose else ["data/"]
        body = "\n".join([*rules, "outputs/", *entries])
        return _upsert_managed_block(path, GITIGNORE_START, GITIGNORE_END, body)
    # Zero-diff Overlay protection via .git/info/exclude when inside a git repo
    git_dir = root / ".git"
    if git_dir.is_dir():
        exclude_path = git_dir / "info" / "exclude"
        return _upsert_managed_block(exclude_path, GITIGNORE_START, GITIGNORE_END, "\n".join(entries))
    return "no-git"


def _create_scaffold(root: Path) -> dict[str, Any]:
    created_dirs: list[str] = []
    for dname in SCAFFOLD_DIRS:
        dpath = root / dname
        if not dpath.exists() and not dpath.parent.is_symlink():
            dpath.mkdir(parents=True, exist_ok=True)
            created_dirs.append(dname + "/")
    gi_status = _sync_git_exclude(root, use_gitignore=True)
    return {"created_dirs": created_dirs, "gitignore": gi_status}


def _validate_attach_paths(base_root: Path, attach_paths: list[str]) -> list[Path]:
    resolved: list[Path] = []
    for raw in attach_paths:
        src = _resolve_project_path(base_root, raw)
        if not src.is_file():
            raise FileNotFoundError(f"--attach file not found: {raw}")
        resolved.append(src)
    return resolved


def _attach_files_to_run(root: Path, run_dir: Path, attach_paths: list[str], *, source_root: Path | None = None) -> list[str]:
    attached_rels: list[str] = []
    if not attach_paths:
        return attached_rels
    srcs = _validate_attach_paths(source_root or root, attach_paths)
    dst_root = run_dir / "attached"
    dst_root.mkdir(parents=True, exist_ok=True)
    for src in srcs:
        dst = dst_root / src.name
        if dst.exists():
            dst = dst_root / f"{src.stem}_{hashlib.sha256(str(src).encode('utf-8')).hexdigest()[:6]}{src.suffix}"
        shutil.copy2(str(src), str(dst))
        attached_rels.append(_rel_or_abs(dst, root))
    return attached_rels


def _env_fingerprint() -> dict[str, Any]:
    gpus: list[str] = []
    try:
        proc = subprocess.run(
            ["nvidia-smi", "--query-gpu=index,name,memory.free,memory.total", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
        )
        if proc.returncode == 0:
            gpus = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    except (OSError, subprocess.SubprocessError):
        pass
    return {
        "host": socket.gethostname(),
        "os": platform.system(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "conda_env": os.environ.get("CONDA_DEFAULT_ENV", ""),
        "virtual_env": os.environ.get("VIRTUAL_ENV", ""),
        "uv_available": bool(shutil.which("uv")),
        "gpus": gpus,
    }


def _check_frozen_hashes(root: Path, truth: dict[str, Any]) -> tuple[bool, list[dict[str, Any]]]:
    frozen = truth.get("frozen_hashes", {})
    issues: list[dict[str, Any]] = []
    for rel_path, expected in sorted(frozen.items()):
        target = _resolve_project_path(root, rel_path)
        if not target.exists():
            issues.append({"path": rel_path, "status": "missing", "expected": expected, "actual": None})
            continue
        actual = _sha256_path(target)
        if actual != expected:
            issues.append({"path": rel_path, "status": "modified", "expected": expected, "actual": actual})
    return len(issues) == 0, issues


def _combined_eval_hash(truth: dict[str, Any]) -> str:
    frozen = truth.get("frozen_hashes", {})
    if not frozen:
        return "unfrozen"
    payload = json.dumps(frozen, sort_keys=True).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:12]


def _eval_protocol_hash(truth: dict[str, Any], eval_id: str) -> str:
    """Bind only the registered command and its declared frozen dependencies, including splits."""
    evals = truth.get("evals", {})
    entry = evals.get(eval_id, {})
    files = set(entry.get("files", []))
    frozen = truth.get("frozen_hashes", {})
    if not eval_id or not files or not files.issubset(frozen):
        return ""
    inputs = {path: frozen[path] for path in files}
    protocol = [entry.get("cmd", ""), inputs]
    if entry.get("split"):  # Retain existing digests for untagged protocols.
        protocol.append(entry["split"])
    payload = json.dumps(protocol, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]


def _different_splits(a: str, b: str) -> bool:
    return bool(a and b and a != b and {a, b} != {"val", "validation"})


def _validation_only(truth: dict[str, Any], split: str) -> bool:
    return split in {"val", "validation"} and any(
        item.get("split") == "test" for key in ("datasets", "evals") for item in truth.get(key, {}).values()
    )


def _check_tier(truth: dict[str, Any], tier: str, split: str) -> None:
    if tier == "L2" and _validation_only(truth, split):
        raise ValueError("L2 benchmark requires registered test scores. Label validation diagnostics L0/L1.")


def _eval_binding(truth: dict[str, Any], requested: str | None, data_id: str = "", tier: str = "") -> dict[str, str]:
    evals = truth.get("evals", {})
    eval_id, source = "", "unknown"
    if requested is not None:
        eval_id, source = requested.strip(), "explicit"
        if not eval_id or eval_id not in evals:
            raise ValueError(f"Unknown --eval '{requested}'. Use 'where eval' to see registered protocols.")
    elif evals:
        source = "unbound"
    digest = _eval_protocol_hash(truth, eval_id)
    if eval_id and not digest:
        raise ValueError(f"Cannot bind --eval {eval_id}. Register and freeze all evaluation files and splits first.")
    data_split = truth.get("datasets", {}).get(data_id, {}).get("split", "")
    eval_split = evals.get(eval_id, {}).get("split", "")
    if data_split != "train" and _different_splits(data_split, eval_split):
        raise ValueError(f"Conflicting dataset and evaluation splits: {data_split} vs {eval_split}.")
    split = eval_split or data_split
    _check_tier(truth, tier, split)
    return dict(eval_id=eval_id, eval_source=source, eval_protocol_hash=digest, split=split)


def _parse_metric_spec(spec: str) -> tuple[str, str]:
    if ":" in spec:
        name, direction = spec.split(":", 1)
        direction = direction.strip().lower()
        if direction not in {"higher", "lower"}:
            raise ValueError(f"Invalid metric direction in '{spec}'. Expected 'higher' or 'lower'.")
        return name.strip(), direction
    return spec.strip(), "higher"


def _sanitize_metric_value(val: Any) -> Any:
    if isinstance(val, float) and not math.isfinite(val):
        return str(val)
    return val


def _parse_kv_metrics(items: list[str]) -> dict[str, Any]:
    parsed: dict[str, Any] = {}
    for item in items:
        if "=" not in item:
            raise ValueError(f"Metric must use key=value syntax: {item}")
        k, v = item.split("=", 1)
        k = k.strip()
        if not k:
            raise ValueError(f"Metric key cannot be empty: {item}")
        v_str = v.strip()
        try:
            num = float(v_str)
            if not math.isfinite(num):
                parsed[k] = v_str
            elif v_str.isdigit() or (v_str.startswith("-") and v_str[1:].isdigit()):
                parsed[k] = int(v_str)
            else:
                parsed[k] = num
        except ValueError:
            parsed[k] = v_str
    return parsed


def _extract_metrics_from_log(log_text: str) -> dict[str, Any]:
    found: dict[str, Any] = {}
    for line in log_text.splitlines():
        m = re.match(r"^\s*CNS_METRIC:\s*(.+)$", line)
        if not m:
            continue
        payload = m.group(1).strip()
        if payload.startswith("{"):
            try:
                obj = json.loads(payload)
                if isinstance(obj, dict):
                    for k, v in obj.items():
                        found[str(k)] = _sanitize_metric_value(v)
                    continue
            except json.JSONDecodeError:
                pass
        for token in re.split(r"\s+|,(?=\s*[A-Za-z_][A-Za-z0-9_./-]*=)", payload):
            token = token.strip().rstrip(",")
            if "=" in token:
                try:
                    found.update(_parse_kv_metrics([token]))
                except ValueError:
                    pass
    return found


def _escape_md_cell(val: Any) -> str:
    return str(val).replace("|", "\\|").replace("\r", " ").replace("\n", " ")


# Translate only the surrounding prose. Values from the ledger stay verbatim.
RECORD_LABELS = {
    "now": "CNS Research NOW", "updated": "Updated (UTC)", "thesis": "North Star Thesis",
    "phase": "Current Phase Focus", "exit": "Phase Exit Criterion", "scope": "Out of Scope This Phase (Anti-Drift)",
    "roadmap": "Phased Roadmap", "metric": "Metric", "eval": "eval", "frozen": "frozen",
    "baseline": "project baseline", "champion": "project champion", "env": "Env / Python", "snapshots": "snapshots",
    "choices": "Study choices", "paused": "Paused", "revision": "Revision", "new": "new",
    "open": "Unclosed ledger entries", "more": "More", "earlier": "earlier", "compact": "At the next knowledge edit, move chronology to indexed history.",
    "tracks": "Research tracks", "runs": "runs", "latest_hyp": "Latest hypothesis",
    "latest_graded": "Latest graded run", "running": "Running", "unknown": "Check host or PID",
    "exited": "Exited, reconcile", "pending": "Awaiting verdict", "uncited": "Review for knowledge",
    "since_note": "Research lessons since the last decision note",
    "no_checkpoint": "Prior research lessons without a review checkpoint",
    "patch": "Stop stacking tweaks. Test the minimal core or challenge a different premise.",
    "pivot": "Check that the runs test the same claim. On a confirmed plateau, stop tweaks and combine complementary methods or test a wildcard.",
    "scratch": "Scratch Hygiene", "reuse": "Check for reusable scripts before gc.",
    "datasets": "datasets", "methods": "registered methods", "lessons": "lessons",
    "groups": "comparison groups", "plateaus": "plateau alerts",
    "lookup": "Use `knowledge` for questions, `where TEXT` for evidence and `status --track NAME` for live work.",
    "knowledge": "Research Knowledge Graph", "shared": "Shared findings", "by_track": "By research question",
    "revise": "Revise the current answer in place. Keep the history in the study.",
    "transfer": "Keep conclusions that transfer across studies here, with scope and run IDs.",
    "findings": "For each open question, link the strongest evidence and exception. State the scope and what would change the decision.",
    "harness": "Project Harness Notes", "handoff": "Handoff",
    "traps": "Record recurring environment, data or tooling traps and their fixes. Job details live in the run ledger.",
    "manual": "Keep only shared decisions or external work missing from the ledger here.",
}


def _record_labels(root: Path) -> dict[str, str]:
    path = _cns_dir(root) / "labels.json"
    if path.is_file():
        try:
            values = _read_json(path)
            if not isinstance(values, dict) or any(
                not isinstance(v, str) or not v.strip() or v.splitlines() != [v] or "<!--" in v
                for v in values.values()
            ):
                raise ValueError("expected single-line labels")
            for value in values.values():
                value.encode("utf-8")
            return {**RECORD_LABELS, **values}
        except (OSError, ValueError, RecursionError) as exc:
            print(f"Warning: ignoring {path} ({exc})", file=sys.stderr)
    return RECORD_LABELS


def _knowledge_line(labels: dict[str, str], key: str, value: str) -> str:
    return f"> {labels[key]}: {value or 'TBD'} <!-- cns:{key} -->"


def _default_knowledge_template(root: Path, project_name: str, thesis: str, current_phase: str) -> str:
    t = _record_labels(root)
    return (
        f"# {t['knowledge']} — {project_name}\n\n> {t['revise']}\n"
        f"{_knowledge_line(t, 'thesis', thesis)}\n{_knowledge_line(t, 'phase', current_phase)}\n\n"
        f"{t['findings']}\n\n{FINDINGS_START}\n## {t['shared']}\n\n## {t['by_track']}\n{FINDINGS_END}\n"
    )


def _sync_knowledge_header(root: Path, thesis: str, current_phase: str) -> None:
    kn = _cns_dir(root) / KNOWLEDGE_FILE
    if not kn.is_file():
        return
    txt = new_txt = kn.read_text(encoding="utf-8")
    labels = _record_labels(root)
    for key, value in (("thesis", thesis), ("phase", current_phase)):
        # Older projects have only the English heading. New records keep a stable marker.
        new_txt = re.sub(
            rf"^> (?:.* <!-- cns:{key} -->|{re.escape(RECORD_LABELS[key])}:.*)$",
            lambda _m: _knowledge_line(labels, key, value), new_txt, count=1, flags=re.MULTILINE,
        )
    if new_txt != txt:
        _atomic_write_text(kn, new_txt)


def _default_harness_notes_template(root: Path, project_name: str) -> str:
    t = _record_labels(root)
    return f"# {t['harness']} — {project_name}\n\n> {t['traps']}\n\n"


def _default_now_manual_section(root: Path) -> str:
    t = _record_labels(root)
    return f"## {t['handoff']}\n{t['manual']}\n\n"


def _local_pid_running(run: dict[str, Any]) -> bool:
    pid = run.get("pid")
    if not isinstance(pid, int) or pid <= 0 or run.get("host") not in (None, "", socket.gethostname()):
        return False
    stamp = _process_start(pid)
    reused = stamp and run.get("process_start") and stamp != run["process_start"]
    return stamp != "zombie" and not reused and _pid_alive(pid)


def _completed(run: dict[str, Any]) -> bool:
    return run.get("status") == "active" and (
        run.get("exit_code") == 0 or (run.get("exit_code") is None and not _local_pid_running(run))
    )


def _running_jobs_status(runs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    local_host = socket.gethostname()
    jobs: list[dict[str, Any]] = []
    for r in runs:
        if r.get("status") != "running":
            continue
        pid = r.get("pid")
        host = r.get("host") or ""
        state = "UNKNOWN (no pid)"
        if isinstance(pid, int) and pid > 0 and (not host or host == local_host):
            state = "RUNNING" if _local_pid_running(r) else "EXITED (needs verdict & metrics)"
        elif host and host != local_host:
            state = f"REMOTE({host})"
        jobs.append(
            {
                "run_id": r["run_id"],
                "hyp_id": r.get("hyp_id") or "-",
                "method_id": r.get("method_id") or "-",
                "track": r.get("track") or "main",
                "gpus": r.get("gpus") or "-",
                "pid": pid,
                "log_path": r.get("log_path") or "-",
                "state": state,
            }
        )
    return jobs


def _knowledge_lines(root: Path) -> Iterator[tuple[Path, int, str]]:
    """Stream findings from the index and its explicit, non-recursive sibling archives."""
    folder = _cns_dir(root)
    index = folder / KNOWLEDGE_FILE
    if not index.is_file():
        return
    paths = [index]
    for path in paths:
        try:
            if folder.is_symlink() or path.is_symlink() or not path.is_file():
                raise ValueError("expected a regular local file")
            with path.open(encoding="utf-8", errors="replace") as fh:
                for number, line in enumerate(fh, 1):
                    marker = ARCHIVE_MARKER.match(line)
                    if marker:
                        child = folder / marker[1]
                        if path == index and child not in paths:
                            paths.append(child)
                    else:
                        yield path, number, line
        except (ValueError, OSError) as exc:
            print(f"Warning: cannot read {path.name} ({exc})", file=sys.stderr)


def _knowledge_staleness_summary(root: Path, runs: list[dict[str, Any]], lessons: list[dict[str, Any]]) -> dict[str, Any]:
    active_runs = [r for r in runs if r.get("status") not in {"archived", "running"}]
    pending_runs = [r["run_id"] for r in active_runs if r.get("verdict") in UNGRADED]
    cited = {ev for lesson in lessons for ev in lesson.get("evidence", [])}
    for _, _, line in _knowledge_lines(root):
        cited.update(re.findall(r"R-\d{8}-\d+", line))
    undistilled_runs = [r["run_id"] for r in active_runs if r["run_id"] not in cited and (
        r.get("verdict") in {"good", "bad"} or (r.get("verdict") == "engineer" and r.get("tier") != "L0")
    )]
    return {
        "pending_verdict_runs": pending_runs,
        "undistilled_runs": undistilled_runs,
        "lessons_count": len(lessons),
        "scratch_files_count": len(_count_scratch_files(root)),
        "running_jobs": _running_jobs_status(runs),
    }


def _fmt_duration(sec: float | None) -> str:
    if sec is None:
        return "-"
    if sec < 60:
        return f"{sec:.1f}s"
    if sec < 3600:
        return f"{sec / 60:.1f}m"
    return f"{sec / 3600:.2f}h"


def _pin_git_ref(code_root: Path, run_id: str, commit: str | None) -> str:
    if not commit:
        return ""
    ref_name = f"{CNS_GIT_REF_PREFIX}{run_id}"
    try:
        proc = subprocess.run(
            ["git", "update-ref", ref_name, commit],
            cwd=str(code_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
        )
        return ref_name if proc.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def _delete_git_ref(code_root: Path, ref_name: str) -> bool:
    if not ref_name:
        return False
    try:
        proc = subprocess.run(
            ["git", "update-ref", "-d", ref_name],
            cwd=str(code_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
        )
        return proc.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _metric_numeric(val: Any) -> float | None:
    if isinstance(val, bool):
        return None
    if isinstance(val, (int, float)) and math.isfinite(float(val)):
        return float(val)
    return None


def _current_eval_runs(truth: dict[str, Any], runs: list[dict[str, Any]]) -> Iterator[dict[str, Any]]:
    project_hash = _combined_eval_hash(truth)
    protocols: dict[str, str] = {}
    for run in runs:
        if run.get("eval_protocol_hash"):
            eid = run.get("eval_id", "")
            if eid not in protocols:
                protocols[eid] = _eval_protocol_hash(truth, eid)
            if run["eval_protocol_hash"] != protocols[eid]:
                continue
        elif "frozen_hashes" in truth and (run.get("eval_hash") or "unfrozen") != project_hash:
            continue
        yield run


def _check_champion(truth: dict[str, Any], runs: list[dict[str, Any]]) -> None:
    good = [r for r in _current_eval_runs(truth, runs)
            if _completed(r) and r.get("verdict") == "good" and not r.get("dirty_eval_override")]
    if not good:
        raise ValueError("Champion requires a completed good run under the current evaluation.")
    if all(_validation_only(truth, r.get("split", "")) for r in good):
        raise ValueError("Champion needs registered test scores. Validation runs are diagnostic only.")


def _compute_key_frontier(truth: dict[str, Any], runs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Compute at most MAX_FRONTIER_METRICS (3) concise frontier winners from verified runs under the current evaluation."""
    proj = truth.get("project", {})
    parsed_specs: list[tuple[str, str]] = []
    seen_names: set[str] = set()
    for raw in ([proj.get("primary_metric")] if proj.get("primary_metric") else []) + list(proj.get("key_metrics") or []):
        if not raw:
            continue
        try:
            m_name, direction = _parse_metric_spec(str(raw))
        except ValueError:
            continue
        if m_name and m_name not in seen_names:
            seen_names.add(m_name)
            parsed_specs.append((m_name, direction))
        if len(parsed_specs) >= MAX_FRONTIER_METRICS:
            break

    eligible = [
        r
        for r in _current_eval_runs(truth, runs)
        if _completed(r)
        and r.get("verdict") in {"good", "engineer"}
        and not r.get("dirty_eval_override")
    ]
    if not eligible:
        return []

    frontier: list[dict[str, Any]] = []
    for m_name, direction in parsed_specs:
        # Prefer `good` runs; fall back to `engineer` only if no `good` run has this metric
        for pool in ([r for r in eligible if r.get("verdict") == "good"], eligible):
            scored: list[tuple[float, int, dict[str, Any]]] = []
            for idx, r in enumerate(pool):
                num = _metric_numeric((r.get("metrics") or {}).get(m_name))
                if num is None:
                    continue
                scored.append((num if direction == "higher" else -num, idx, r))
            if scored:
                _, _, best_r = max(scored, key=lambda x: (x[0], x[1]))
                frontier.append(
                    {
                        "label": f"{m_name} ({direction})",
                        "run_id": best_r["run_id"],
                        "hyp_id": best_r.get("hyp_id") or best_r.get("method_id") or "-",
                        "value": (best_r.get("metrics") or {}).get(m_name),
                        "tier": best_r.get("tier", "-"),
                    }
                )
                break

    # If fewer than MAX_FRONTIER_METRICS tracked, optionally add fastest L1/L2 'good' run (avoid 1s L0 smoke noise)
    if len(frontier) < MAX_FRONTIER_METRICS:
        good_timed = [
            (float(r["duration_sec"]), idx, r)
            for idx, r in enumerate(eligible)
            if r.get("verdict") == "good"
            and r.get("tier") in {"L1", "L2"}
            and _metric_numeric(r.get("duration_sec")) is not None
            and float(r["duration_sec"]) > 0
        ]
        if good_timed:
            _, _, fastest = min(good_timed, key=lambda x: (x[0], -x[1]))
            if not any(f["run_id"] == fastest["run_id"] for f in frontier):
                frontier.append(
                    {
                        "label": "fastest L1/L2 good",
                        "run_id": fastest["run_id"],
                        "hyp_id": fastest.get("hyp_id") or fastest.get("method_id") or "-",
                        "value": _fmt_duration(fastest.get("duration_sec")),
                        "tier": fastest.get("tier", "-"),
                    }
                )
    return frontier[:MAX_FRONTIER_METRICS]


def _detect_plateau(truth: dict[str, Any], runs: list[dict[str, Any]], window: int = 3) -> tuple[bool, str]:
    """Count distinct unsuccessful candidates since the last verified improvement."""
    pm = str(truth.get("project", {}).get("primary_metric") or "").strip()
    if not pm:
        return False, ""
    try:
        m_name, direction = _parse_metric_spec(pm)
    except ValueError:
        return False, ""

    evaluated = [
        r
        for r in _current_eval_runs(truth, runs)
        if _completed(r)
        and r.get("verdict") in {"good", "engineer", "bad"}
        and not r.get("dirty_eval_override")
        and _metric_numeric((r.get("metrics") or {}).get(m_name)) is not None
    ]
    if len(evaluated) < window + 1:
        return False, ""

    best_so_far = -math.inf
    best_rid = ""
    attempted = set()
    stale = []
    for r in evaluated:
        val = float((r.get("metrics") or {})[m_name])
        score = val if direction == "higher" else -val
        # Anonymous legacy runs have no shared candidate identity.
        candidate = (r.get("hyp_id") or "", r.get("method_id") or "")
        key = candidate if any(candidate) else r["run_id"]
        if r.get("verdict") != "bad" and score > best_so_far + 1e-12:
            best_so_far = score
            best_rid = r["run_id"]
            attempted = {key}
            stale.clear()
        elif best_rid and key not in attempted:
            attempted.add(key)
            stale.append(r["run_id"])

    if best_rid and len(stale) >= window:
        recent = ", ".join(stale[-window:])
        return True, (
            f"{len(stale)} distinct candidates have not beaten verified best `{m_name}` ({best_rid}). "
            f"Recent runs [{recent}]. {RECORD_LABELS['pivot']}"
        )
    return False, ""


def _track_name(name: str) -> str:
    if not re.fullmatch(r"[\w.-]+", name.strip()):
        raise ValueError("Use a short track name with letters, numbers, underscores, dots or hyphens.")
    return name.strip()


def _track_index(truth: dict[str, Any]) -> dict[str, str]:
    return {item: name for name, info in truth.get("tracks", {}).items() for item in info.get("include", [])}


def _history(root: Path, truth: dict[str, Any]) -> tuple[list[dict], list[dict], list[dict]]:
    """A read-only projection. Indexing an existing study never edits its launch records."""
    hyps, runs, lessons = (_read_jsonl(_ledger_path(root, file))
                           for file in (HYPOTHESES_LEDGER, RUNS_LEDGER, LESSONS_LEDGER))
    index = _track_index(truth)
    for h in hyps:
        h["track"] = index.get(h["id"], h.get("track") or "main")
        index[h["id"]] = h["track"]
    for r in runs:
        key = r.get("hyp_id") or r["run_id"]
        r["track"] = index.get(key, r.get("track") or "main")
        index[r["run_id"]] = r["track"]
    for lesson in lessons:
        sources = {index[e] for e in lesson.get("evidence", []) if e in index}
        # A study compared to the project baseline still belongs to the study.
        sources.discard("main")
        lesson["track"] = index.get(lesson.get("hyp_id"), next(iter(sources)) if len(sources) == 1 else "main")
    return hyps, runs, lessons


def _decision_revision(truth: dict, name: str, lessons: list[dict]) -> str:
    # Ignore other tracks' traffic. Include current ownership and the evidence reviewed.
    state = [name, truth.get("tracks", {}).get(name, {}), truth["project"].get("phase_history", [])[-1:],
             [l for l in lessons if l["track"] == name and l["kind"] != "harness"]]
    return hashlib.sha256(json.dumps(state, sort_keys=True).encode()).hexdigest()[:12]


def cmd_track(args: argparse.Namespace) -> int:
    """Maintain a short decision note and optional pointers for an agreed study."""
    root = _resolve_root(args.root)
    name = _track_name(args.name)
    with _workspace_lock(root):
        truth = _load_truth(root)
        info = truth.setdefault("tracks", {}).setdefault(name, {})
        decision = args.note is not None or args.pause is not None or args.resume or args.choice is not None
        replace = decision and any(k in info for k in ("note", "paused", "choices", "revision"))
        if decision or args.expect or (args.study is not None and info.get("study")):
            _, _, lessons = _history(root, truth)
            if args.expect or replace or (args.study is not None and info.get("study")):
                if args.expect != _decision_revision(truth, name, lessons):
                    raise ValueError(f"Missing or stale revision. Re-read status --track {name}, reconcile the decision "
                                     "and new evidence, then pass --expect REV from that review.")
        if args.choice is not None:
            choices = list(dict.fromkeys(" ".join(item.split()) for item in args.choice if item.strip()))
            if len("\n".join(choices)) > 900 or any(len(item) > 300 for item in choices):
                raise ValueError("Keep each option within 300 characters and the set within 900. Link details in the study.")
            info["choices"] = choices
        if args.pause is not None:
            if not args.pause.strip():
                raise ValueError("Supply the reason for pausing.")
            info["paused"] = " ".join(args.pause.split())
        if args.resume:
            if not info.pop("paused", None):
                raise ValueError(f"No explicit pause on {name}.")
        if args.note is not None:
            info["note"] = " ".join(args.note.split())
            if len(info["note"]) > 400:
                raise ValueError("Keep only the next decision and blocker (400 characters). Put the history in the study.")
            info["note_at"] = _utc_now()
        if args.note is not None or args.choice is not None:
            # A first entry without a review token cannot acknowledge unseen evidence.
            info["note_after_lesson"] = len(lessons) if args.expect else 0
        if args.study is not None:
            study = _resolve_project_path(root, args.study)
            if args.study and (not study.is_file() or not _is_relative_to(study, root)):
                raise ValueError("Link an existing study file inside this project.")
            info["study"] = _rel_or_abs(study, root) if args.study else ""
        if args.include:
            hyps, runs, _ = _history(root, truth)
            available = {h["id"]: h["track"] for h in hyps}
            available.update({r["run_id"]: r["track"] for r in runs if not r.get("hyp_id")})
            for item in dict.fromkeys(s.strip() for s in args.include.split(",")):
                if item not in available:
                    raise ValueError(f"Unknown or linked ID '{item}'. Include its hypothesis or a standalone run.")
                if available[item] not in {"main", name}:
                    raise ValueError(f"{item} already belongs to {available[item]}.")
                if available[item] != name:
                    info.setdefault("include", []).append(item)
                    # A move can bring older evidence in before the previous checkpoint.
                    info["note_after_lesson"] = 0
        if not decision and args.study is None and not args.include:
            raise ValueError("Supply a change. To read, use status --track NAME.")
        if info.get("note") and "note_at" not in info:
            info["note_at"] = info.get("updated_at") or _utc_now()
        if decision:
            info["revision"] = info.get("revision", 0) + 1
        info["updated_at"] = _utc_now()
        _save_truth(root, truth)
        _sync_now_md(root, truth)
    print(f"Updated {name}. See status --track {name}.")
    return 0


def _scope(run: dict[str, Any]) -> tuple[str, str, str, str, str]:
    """Use the project freeze only as a legacy grouping key, never as proof of protocol identity."""
    return (run.get("track") or "main", run.get("data_id") or "", run.get("tier") or "",
            run.get("eval_protocol_hash") or run.get("eval_hash") or "", run.get("eval_id") or "")


def _unbound_data(truth: dict[str, Any], run: dict[str, Any]) -> bool:
    key = run.get("data_id")
    return run.get("data_source") == "unbound" or (bool(key) and "datasets" in truth and key not in truth["datasets"])


def _ambiguous_scope(truth: dict[str, Any], run: dict[str, Any]) -> bool:
    if _unbound_data(truth, run):
        return True
    if run.get("eval_source") == "unbound" or run.get("eval_id"):
        return not run.get("eval_protocol_hash")
    return len(truth.get("evals", {})) > 1


def _progress(truth: dict[str, Any], runs: list[dict[str, Any]]) -> dict[str, Any]:
    pools: dict[tuple[str, ...], list[dict[str, Any]]] = {}
    unbound = 0
    for run in runs:
        if _ambiguous_scope(truth, run):
            unbound += run.get("status") == "active"
            continue
        pools.setdefault(_scope(run), []).append(run)
    groups = []
    for (track, data, tier, _, eval_id), pool in pools.items():
        frontier = _compute_key_frontier(truth, pool)
        stalled, message = _detect_plateau(truth, pool)
        if frontier or stalled:
            hashes = sorted({r.get("eval_hash") or "" for r in pool})
            groups.append(dict(track=track, data_id=data, tier=tier, eval_id=eval_id,
                               eval_protocol_hash=pool[0].get("eval_protocol_hash", ""),
                               eval_hash=hashes[0] if len(hashes) == 1 else "", eval_hashes=hashes,
                               frontier=frontier, plateau=dict(detected=stalled, message=message)))
    # Keep the legacy summary only when it describes one unambiguous project comparison.
    main = [g for g in groups if g["track"] == "main"]
    summary = main[0] if len(main) == 1 else {}
    return {"comparison_groups": groups, "unbound_eval_runs": unbound, "frontier": summary.get("frontier", []),
            "plateau": summary.get("plateau", {"detected": False, "message": ""})}


def _scope_label(row: dict[str, Any]) -> str:
    track, data, tier, digest, eid = _scope(row)
    protocol = f"{eid or '?'}@{digest or '-'}"
    if not row.get("eval_protocol_hash"):
        protocol += " (unverified)"
    return f"{track} / {data or '-'} / {tier} / {protocol}"


def _progress_lines(progress: dict[str, Any]) -> Iterator[str]:
    if progress.get("unbound_eval_runs"):
        yield (f"- Unranked: {progress['unbound_eval_runs']} active runs with missing data or evaluation bindings. "
               "Use query for history and bind registered inputs with --data ID and --eval ID.")
    for g in progress["comparison_groups"]:
        label = _scope_label(g)
        scores = ", ".join(f"{f['label']}={f['value']} ({f['run_id']}, {f['hyp_id']})" for f in g["frontier"])
        yield f"- Top Frontier [{label}] {scores}"
        if g["plateau"]["detected"]:
            yield f"- PLATEAU DETECTED [{label}] {g['plateau']['message']}"


def _pick_latest_verified_run_id(runs: list[dict[str, Any]], predicate: Any) -> str | None:
    matching = [r for r in runs if _completed(r) and not r.get("snapshot_evicted") and predicate(r)]
    good_matches = [r for r in matching if r.get("verdict") == "good"]
    if good_matches:
        return good_matches[-1]["run_id"]
    non_bad = [r for r in matching if r.get("verdict") != "bad"]
    if non_bad:
        return non_bad[-1]["run_id"]
    return None


def _enforce_snapshot_pool_cap(
    cns_root: Path,
    code_root: Path,
    truth: dict[str, Any],
    hyps: list[dict[str, Any]],
    runs: list[dict[str, Any]],
    *,
    protect_run_id: str | None = None,
) -> list[str]:
    """Keep at most `max_active_snapshots` (default 20) pinned code refs, evicting worst-performing runs first."""
    max_cap = int(truth.get("policy", {}).get("max_active_snapshots", DEFAULT_MAX_ACTIVE_SNAPSHOTS))
    if max_cap <= 0:
        return []

    pinned = [r for r in runs if r.get("git_ref") and not r.get("snapshot_evicted")]
    if len(pinned) <= max_cap:
        return []

    # Protect Champion, ALL Baselines, running jobs, ungraded pending runs, newly recorded run, and Top Frontier leaders
    protected_ids: set[str] = {
        r["run_id"] for r in runs if r.get("status") == "running" or (r.get("status") == "active" and r.get("verdict") in UNGRADED)
    }
    if protect_run_id:
        protected_ids.add(protect_run_id)
    for f in _compute_key_frontier(truth, runs):
        protected_ids.add(f["run_id"])
    champ_hyp = next((h["id"] for h in reversed(hyps) if h.get("status") == "champion"), None)
    if champ_hyp:
        cr = _pick_latest_verified_run_id(runs, lambda r, ch=champ_hyp: r.get("hyp_id") == ch)
        if cr:
            protected_ids.add(cr)
    for m in truth.get("methods", {}).values():
        if m.get("status") in {"champion", "baseline"}:
            mr = _pick_latest_verified_run_id(runs, lambda r, mid=m["id"]: r.get("method_id") == mid)
            if mr:
                protected_ids.add(mr)

    pm = str(truth.get("project", {}).get("primary_metric") or "").strip()
    m_name, direction = ("", "higher")
    if pm:
        try:
            m_name, direction = _parse_metric_spec(pm)
        except ValueError:
            pass

    verdict_rank = {"bad": 0, "engineer": 1, "pending": 2, "good": 3}

    def _retain_score(idx_r: tuple[int, dict[str, Any]]) -> tuple[int, int, float, int]:
        idx, r = idx_r
        st_rank = 0 if r.get("status") == "archived" else 1
        v_rank = verdict_rank.get(str(r.get("verdict") or "pending"), 1)
        m_score = -math.inf
        if m_name:
            num = _metric_numeric((r.get("metrics") or {}).get(m_name))
            if num is not None:
                m_score = num if direction == "higher" else -num
        return (st_rank, v_rank, m_score, idx)

    evictable = [(idx, r) for idx, r in enumerate(runs) if r.get("git_ref") and not r.get("snapshot_evicted") and r["run_id"] not in protected_ids]
    evictable.sort(key=_retain_score)  # worst first

    need_drop = len(pinned) - max_cap
    evicted_ids: list[str] = []
    for _idx, r in evictable[:need_drop]:
        _delete_git_ref(code_root, str(r["git_ref"]))
        r["snapshot_evicted"] = True
        r["snapshot_evicted_at"] = _utc_now()
        evicted_ids.append(r["run_id"])
        mpath = _cns_dir(cns_root) / RUNS_DIR / r["run_id"] / "manifest.json"
        if mpath.is_file():
            try:
                man = _read_json(mpath)
                man["snapshot_evicted"] = True
                man["snapshot_evicted_at"] = r["snapshot_evicted_at"]
                _write_json(mpath, man)
            except (OSError, ValueError):
                pass
    return evicted_ids


def _git_short_status(root: Path) -> str:
    try:
        proc = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=3,
            check=False,
        )
        if proc.returncode != 0:
            return "no-git"
        lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
        return "clean" if not lines else f"DIRTY ({len(lines)} file(s))"
    except (OSError, subprocess.SubprocessError):
        return "no-git"


def _status(root: Path, truth: dict[str, Any], focus: str = "", *, code_root: Path | None = None,
            brief: bool = False) -> dict[str, Any]:
    hyps, runs, lessons = _history(root, truth)
    tracks = truth.get("tracks", {})
    names = {"main", *tracks, *(h["track"] for h in hyps), *(r["track"] for r in runs)}
    champ = next((h["id"] for h in reversed(hyps) if h.get("status") == "champion"), None)
    source = champ or next((m.get("hyp_id") for m in truth.get("methods", {}).values()
                            if m.get("status") == "champion"), None)
    champ_track = next((h["track"] for h in hyps if h["id"] == source), "")
    pinned = sum(1 for r in runs if r.get("git_ref") and not r.get("snapshot_evicted"))
    # The saved handoff is a decision view. Only live status checks processes and coverage.
    fresh = (dict(running_jobs=[], pending_verdict_runs=[], undistilled_runs=[]) if brief
             else _knowledge_staleness_summary(root, runs, lessons))
    # Count against shared ledger positions before narrowing to a single track.
    since: dict[str, list[dict]] = {n: [] for n in names}
    for i, item in enumerate(lessons):
        name = item["track"]
        if name in since and item["kind"] != "harness" and i >= tracks.get(name, {}).get("note_after_lesson", 0):
            since[name].append(item)
    if focus:
        if focus not in names:
            raise ValueError(f"Unknown track '{focus}'. Available: {', '.join(sorted(names))}")
        names = {focus}
        hyps, runs, lessons = ([item for item in rows if item["track"] == focus] for rows in (hyps, runs, lessons))

        selected = {r["run_id"] for r in runs}
        for key in ("pending_verdict_runs", "undistilled_runs"):
            fresh[key] = [rid for rid in fresh[key] if rid in selected]
        fresh["running_jobs"] = [j for j in fresh["running_jobs"] if j["track"] == focus]
        fresh["lessons_count"] = len(lessons)
    summaries = {}
    for name in sorted(names, key=lambda n: (n != "main", n)):
        info = tracks.get(name, {})
        summaries[name] = {k: info[k] for k in ("note", "study", "updated_at", "note_at", "paused") if info.get(k)}
        summaries[name].update(choices=info.get("choices", []), revision=_decision_revision(truth, name, lessons))
        summaries[name].update(runs=0, running=[], exited=[], unknown=[], pending=[], uncited=[])
        summaries[name]["has_checkpoint"] = "note_after_lesson" in info
        summaries[name]["lessons_since_note"] = len(since[name])
        if focus:
            summaries[name]["new_lessons"] = since[name]
    over_patched = []
    for h in hyps:
        info = summaries[h["track"]]
        info["latest_hyp"] = f"{h['id']} {h['title']}"
        if h.get("status") == "active" and h.get("over_patched"):
            over_patched.append(h["id"])
            info.setdefault("over_patched", []).append(h["id"])
    for lesson in lessons:
        if lesson["kind"] != "harness":
            info = summaries[lesson["track"]]
            info["latest_lesson"] = lesson
            info.setdefault("latest_by_kind", {})[lesson["kind"]] = lesson
    for job in fresh["running_jobs"]:
        state = job["state"]
        bucket = "running" if state == "RUNNING" else "exited" if state.startswith("EXITED") else "unknown"
        summaries[job["track"]][bucket].append(job["run_id"])
    pending, uncited = set(fresh["pending_verdict_runs"]), set(fresh["undistilled_runs"])
    latest = {}
    for r in runs:
        info = summaries[r["track"]]
        info["runs"] += 1
        if brief and (r.get("status") == "running" or
                      (r.get("status") == "active" and r.get("verdict") in UNGRADED)):
            info["open"] = info.get("open", 0) + 1
        if r["run_id"] in pending:
            info["pending"].append(r["run_id"])
        if r["run_id"] in uncited:
            info["uncited"].append(r["run_id"])
        at = r.get("updated_at") or r.get("recorded_at", "")
        if r.get("status") == "active" and r["run_id"] not in pending and at >= latest.get(r["track"], ""):
            latest[r["track"]] = at
            info["latest_graded"] = f"{r['run_id']} ({r.get('hyp_id') or r.get('method_id') or '-'}, {r['verdict']})"

    frozen_ok, issues = (None, []) if brief else _check_frozen_hashes(code_root or root, truth)
    return {
        "project": truth.get("project", {}),
        "wandb": truth.get("wandb", {}),
        "eval_hash": _combined_eval_hash(truth),
        "frozen_ok": frozen_ok, "frozen_issues": issues,
        "datasets_count": len(truth.get("datasets", {})),
        "methods_count": len(truth.get("methods", {})),
        "quarantine_count": len(truth.get("quarantine", [])),
        "hypotheses_count": len(hyps), "runs_count": len(runs),
        "active_snapshots": {"count": pinned, "max": truth.get("policy", {}).get("max_active_snapshots", DEFAULT_MAX_ACTIVE_SNAPSHOTS)},
        "tracks": sorted(names - {"main"}), "track_summary": summaries,
        **_progress(truth, runs), **fresh,
        "champion_hyp": champ,
        "champion_track": champ_track,
        "over_patched_alerts": over_patched,
        "recent_runs": runs[-5:],
    }


def _brief(value: str, limit: int = 220) -> str:
    text = " ".join(value.split())
    return text if len(text) <= limit else text[:limit - 1] + "…"


def _render_now_auto_section(root: Path, truth: dict[str, Any], focus: str = "", *, code_root: Path | None = None,
                             brief: bool = False) -> str:
    data = _status(root, truth, focus, code_root=code_root, brief=brief)
    t = _record_labels(root)
    project = data["project"]
    wandb_cfg = data["wandb"]
    primary_metric = project.get("primary_metric", "")
    methods = list(truth.get("methods", {}).values())
    baseline = next((m["id"] for m in methods if m.get("status") == "baseline"), "-")
    champion = data["champion_hyp"] or next((m["id"] for m in methods if m.get("status") == "champion"), "-")
    if data["champion_track"]:
        champion = f"{champion} ({data['champion_track']})"
    frozen = "OK" if truth.get("frozen_hashes") else "not configured"
    if not data["frozen_ok"]:
        frozen = f"BROKEN ({len(data['frozen_issues'])} issues)"
    thesis = project.get("thesis") or project.get("goal") or "TBD"
    phase = project.get("current_phase") or ""
    phase_exit = project.get("phase_exit") or ""
    non_goals = project.get("non_goals") or []
    roadmap = project.get("roadmap") or []

    lines: list[str] = [
        f"# {t['now']} — {project.get('name', root.name)}",
        "",
        f"- **{t['thesis']}**: {thesis}",
    ]
    if not brief:
        lines.insert(2, f"- **{t['updated']}**: `{_utc_now()}`")
    if phase:
        phase_label = "Project Phase" if t["phase"] == RECORD_LABELS["phase"] else t["phase"]
        lines.append(f"- **{phase_label}**: {phase}")
    if phase_exit:
        lines.append(f"- **{t['exit']}**: {phase_exit}")
    if non_goals:
        lines.append(f"- **{t['scope']}**: {'; '.join(non_goals)}")
    if roadmap:
        rm_str = " -> ".join(f"{item['name']}[{item.get('status', 'upcoming')}]" for item in roadmap)
        lines.append(f"- **{t['roadmap']}**: {rm_str}")

    wb_label = wandb_cfg.get("mode", "unconfigured")
    if wandb_cfg.get("project") and wandb_cfg.get("entity"):
        wb_extra = f" (`{wandb_cfg['entity']}/{wandb_cfg['project']}`)"
    elif wandb_cfg.get("project"):
        wb_extra = f" (`{wandb_cfg['project']}`)"
    else:
        wb_extra = ""

    env_cmd = project.get("env_cmd") or DEFAULT_ENV_CMD
    pool = data["active_snapshots"]
    lines.append(f"- **{t['env']}**: `{env_cmd}` · {t['champion']} `{champion}`")
    if not brief:
        lines.extend([
            f"- **{t['metric']}**: `{primary_metric or 'unset'}` · {t['eval']} `{data['eval_hash']}` · {t['frozen']} {frozen} · {t['baseline']} `{baseline}`",
            f"- WandB `{wb_label}`{wb_extra} · Git {_git_short_status(root)} · {t['snapshots']} {pool['count']}/{pool['max']}",
        ])
    lines.extend(["", f"## {t['tracks']}"])
    jobs = {j["run_id"]: j for j in data["running_jobs"]}
    groups = data["comparison_groups"]
    stalled = [g for g in groups if g["plateau"]["detected"]]
    for name, info in data["track_summary"].items():
        study = f" · `{info['study']}`" if info.get("study") else ""
        lines.append(f"\n### {name}" + ("" if brief else f" · {t['runs']} {info['runs']}{study}"))
        if info.get("paused"):
            lines.append(f"- **{t['paused']}** · {_brief(info['paused'], 300) if brief else info['paused']}")
        if info["choices"]:
            lines.append(f"- **{t['choices']}**")
            choices = info["choices"]
            expand = focus and not brief
            lines.extend(f"  - {choice if expand else _brief(choice, 300)}" for choice in (choices if expand else choices[:3]))
            if not expand and (len(choices) > 3 or any(len(c) > 300 for c in choices)):
                lines.append(f"  - {t['more']} · status --track {name}")
        if info.get("note"):
            note = _brief(info['note'], 400) if brief else info['note']
            lines.append(f"- {note} ({(info.get('note_at') or info['updated_at'])[:10]})")
        if brief:
            alerts = []
            if info.get("open"):
                alerts.append(f"{t['open']} {info['open']}")
            if info.get("has_checkpoint") and info["lessons_since_note"]:
                alerts.append(f"{t['since_note']} {info['lessons_since_note']}")
            flagged = info.get("over_patched", [])
            if flagged:
                alerts.append(f"OVER-PATCHED ({len(flagged)}) · {flagged[-1]}")
            local = [g for g in stalled if g["track"] == name]
            if local:
                alerts.append(f"PLATEAU DETECTED ({len(local)}) · {_scope_label(local[0])} · {t['pivot']}")
            if alerts:
                lines.append("- " + " · ".join(alerts) + f" · `status --track {name}`")
            continue
        if focus and info.get("latest_hyp"):
            lines.append(f"- {t['latest_hyp']} · {info['latest_hyp']}")
        if focus and info.get("latest_graded"):
            lines.append(f"- {t['latest_graded']} · {info['latest_graded']}")
        if info.get("lessons_since_note"):
            label = t['since_note'] if info['has_checkpoint'] else t['no_checkpoint']
            lines.append(f"- {label} · {info['lessons_since_note']}")
        if focus:
            new = info.get("new_lessons", [])
            # Show exceptions even after a burst of confirmations.
            for item in info.get("latest_by_kind", {}).values():
                tag = t["new"] if info["has_checkpoint"] and item in new else t["earlier"]
                refs = ", ".join(item["evidence"][:3]) + ("…" if len(item["evidence"]) > 3 else "")
                lines.append(f"- {item['kind']} ({tag}) · {_brief(item['summary'])} [{refs}]")
            if len(new) > 1 or any(len(v["summary"]) > 220 or len(v["evidence"]) > 3 for v in new):
                lines.append(f"- {t['revision']} · `status --track {name} --since-note`")
            else:
                lines.append(f"- {t['revision']} · `--expect {info['revision']}`")
        for key in ("running", "unknown", "exited", "pending", "uncited"):
            ids = info[key]
            if not ids or (not focus and key == "uncited"):
                continue
            sample = ids if focus and key in ("running", "unknown", "exited") else ids[-3:]
            prefix = (ids[0] + ", … " if focus else "… ") if len(ids) > len(sample) else ""
            lines.append(f"- {t[key]} ({len(ids)}) · " + prefix + ", ".join(sample))
            if focus:
                for rid in sample:
                    if rid in jobs:
                        j = jobs[rid]
                        lines.append(f"  - {rid} · {j['state']} · {j['method_id']} · GPU {j['gpus']} · PID {j['pid']} · `{j['log_path']}`")

        if info.get("over_patched"):
            flagged = info["over_patched"]
            lines.append(f"- OVER-PATCHED ({len(flagged)}) · {', '.join(flagged[-4:])}" +
                         (f" · {t['patch']}" if focus else ""))
        if not focus:  # Focused status includes the full diagnostic in _progress_lines.
            for g in stalled:
                if g["track"] == name:
                    lines.append(f"- PLATEAU DETECTED · {_scope_label(g)} · {t['pivot']}")

    if not brief and data["scratch_files_count"] > SCRATCH_WARN_THRESHOLD:
        lines.append(f"- {t['scratch']} · {data['scratch_files_count']} · {t['reuse']}")
    index = _cns_dir(root) / KNOWLEDGE_FILE
    if index.is_file() and index.stat().st_size > INDEX_BYTES:
        lines.append(f"- KNOWLEDGE.md · {index.stat().st_size // 1024} KiB · {t['compact']}")
    if brief:
        lines.extend(["", t["lookup"]])
    elif focus:
        scores = list(_progress_lines(data))
        lines.extend(scores[:6])
        if len(scores) > 6 or any(len(info[key]) > 3 for key in ("pending", "uncited")) or len(info.get("over_patched", [])) > 4:
            lines.append(f"- {t['more']} · `status --track {focus} --json`")
    else:
        lines.extend(["", f"{data['datasets_count']} {t['datasets']} · {data['methods_count']} {t['methods']} · "
                      f"{data['lessons_count']} {t['lessons']} · {t['groups']} {len(groups)} · {t['plateaus']} {len(stalled)}",
                      t["lookup"]])
    return "\n".join(lines).replace("<!-- cns:", "&lt;!-- cns:")


def _managed_span(lines: list[str], start: str, end: str) -> tuple[int, int] | None:
    """Only standalone markers outside fenced examples delimit generated material."""
    marks = []
    fence = ""
    for i, line in enumerate(lines):
        row = line.rstrip("\r\n")
        if fence:
            if re.fullmatch(r" {0,3}" + fence[0] + "{" + str(len(fence)) + r",}\s*", row):
                fence = ""
        elif match := re.match(r" {0,3}(`{3,}|~{3,})", row):
            if match[1][0] == "~" or "`" not in row[match.end():]:
                fence = match[1]
        elif row in (start, end):
            marks.append((i, row))
    if not marks:
        return None
    if [m[1] for m in marks] != [start, end]:
        raise ValueError(f"Ambiguous block {start}. Preserve the original before repairing.")
    return marks[0][0], marks[1][0]


def _manual_now(text: str) -> str:
    lines = text.splitlines(keepends=True)
    decisions = _managed_span(lines, AUTO_NOW_START, AUTO_NOW_END)
    legacy = _managed_span(lines, LEGACY_NOW_START, LEGACY_NOW_END)
    if decisions and legacy and decisions[1] >= legacy[0]:
        raise ValueError("Ambiguous NOW.md layout. Preserve the manual handoff before repairing.")
    for span in (legacy, decisions):
        if span:
            del lines[span[0]:span[1]+1]
    return "".join(lines)


def _sync_now_md(root: Path, truth: dict[str, Any]) -> None:
    path = _cns_dir(root) / NOW_FILE
    body = _render_now_auto_section(root, truth, brief=True)
    old = path.read_bytes().decode("utf-8") if path.is_file() else ""
    try:
        manual = _manual_now(old) if old else "\n" + _default_now_manual_section(root)
    except ValueError as exc:
        print(f"Warning: {exc}", file=sys.stderr)
        return
    # Only an upgraded workspace can have an older writer still active.
    slot = f"{LEGACY_NOW_START}\n{LEGACY_NOW_END}\n" if _managed_span(old.splitlines(), LEGACY_NOW_START, LEGACY_NOW_END) else ""
    content = f"{AUTO_NOW_START}\n{body}\n{AUTO_NOW_END}\n{slot}{manual}"
    if old != content:
        _atomic_write_text(path, content)


def _parse_roadmap(raw: str) -> list[dict[str, str]]:
    if not raw.strip():
        return []
    items: list[dict[str, str]] = []
    for idx, part in enumerate(p.strip() for p in raw.split(",") if p.strip()):
        if ":" in part and part.rsplit(":", 1)[1].strip().lower() in {"done", "active", "upcoming"}:
            name, st = part.rsplit(":", 1)
            items.append({"name": name.strip(), "status": st.strip().lower()})
        else:
            items.append({"name": part, "status": "active" if idx == 0 else "upcoming"})
    return items


def _init_workspace(
    root: Path,
    name: str,
    thesis: str,
    current_phase: str,
    phase_exit: str,
    non_goals: list[str],
    roadmap_raw: str,
    primary_metric: str,
    env_cmd: str,
    wandb_project: str,
    wandb_entity: str,
    wandb_mode: str,
    max_losses: int | None,
    install_anchors: bool,
    include_bridges: bool,
    scaffold: bool = False,
    default_env_cmd: str = DEFAULT_ENV_CMD,
    key_metrics: list[str] | None = None,
    max_snapshots: int | None = None,
) -> dict[str, Any]:
    cns = _cns_dir(root)
    (cns / LEDGER_DIR).mkdir(parents=True, exist_ok=True)
    (cns / RUNS_DIR).mkdir(parents=True, exist_ok=True)

    clean_km: list[str] = []
    for km in (key_metrics or [])[:MAX_FRONTIER_METRICS]:
        km_s = km.strip()
        if km_s:
            _parse_metric_spec(km_s)
            clean_km.append(km_s)

    roadmap = _parse_roadmap(roadmap_raw)
    tp = _truth_path(root)
    if tp.is_file():
        truth = _read_json(tp)
        if name:
            truth["project"]["name"] = name
        if thesis:
            truth["project"]["thesis"] = thesis
            truth["project"]["goal"] = thesis
        if current_phase:
            truth["project"]["current_phase"] = current_phase
        if phase_exit:
            truth["project"]["phase_exit"] = phase_exit
        if non_goals:
            truth["project"]["non_goals"] = non_goals
        if roadmap:
            truth["project"]["roadmap"] = roadmap
        if primary_metric:
            _parse_metric_spec(primary_metric)
            truth["project"]["primary_metric"] = primary_metric
        if clean_km:
            truth["project"]["key_metrics"] = clean_km
        if env_cmd:
            truth["project"]["env_cmd"] = env_cmd
        if wandb_project:
            truth["wandb"]["project"] = wandb_project
        if wandb_entity:
            truth["wandb"]["entity"] = wandb_entity
        if wandb_mode and wandb_mode != "unconfigured":
            truth["wandb"]["mode"] = wandb_mode
        if max_losses is not None and max_losses > 0:
            truth["policy"]["max_custom_losses"] = max_losses
        if max_snapshots is not None and max_snapshots > 0:
            truth["policy"]["max_active_snapshots"] = max_snapshots
    else:
        if primary_metric:
            _parse_metric_spec(primary_metric)
        truth = {
            "schema_version": "1.0",
            "created_at": _utc_now(),
            "updated_at": _utc_now(),
            "project": {
                "name": name or root.name,
                "thesis": thesis,
                "goal": thesis,
                "current_phase": current_phase,
                "phase_exit": phase_exit,
                "non_goals": non_goals,
                "roadmap": roadmap,
                "phase_history": (
                    [{"at": _utc_now(), "phase": current_phase, "exit": phase_exit, "thesis": thesis}]
                    if (current_phase or thesis)
                    else []
                ),
                "primary_metric": primary_metric,
                "key_metrics": clean_km,
                "env_cmd": env_cmd or default_env_cmd,
            },
            "wandb": {
                "mode": wandb_mode or "unconfigured",
                "entity": wandb_entity,
                "project": wandb_project,
            },
            "policy": {
                "max_custom_losses": max_losses if (max_losses is not None and max_losses > 0) else DEFAULT_MAX_CUSTOM_LOSSES,
                "max_active_snapshots": max_snapshots if (max_snapshots is not None and max_snapshots > 0) else DEFAULT_MAX_ACTIVE_SNAPSHOTS,
            },
            "datasets": {},
            "methods": {},
            "evals": {},
            "frozen_hashes": {},
            "quarantine": [],
            "pending_triage": {},
        }
    _save_truth(root, truth)

    for fname in (HYPOTHESES_LEDGER, RUNS_LEDGER, LESSONS_LEDGER):
        lp = _ledger_path(root, fname)
        if not lp.is_file():
            _atomic_write_text(lp, "")

    kn = cns / KNOWLEDGE_FILE
    if not kn.is_file():
        _atomic_write_text(
            kn,
            _default_knowledge_template(
                root,
                truth["project"]["name"],
                truth["project"].get("thesis") or truth["project"].get("goal", ""),
                truth["project"].get("current_phase", ""),
            ),
        )
    elif thesis or current_phase:
        _sync_knowledge_header(
            root,
            truth["project"].get("thesis") or truth["project"].get("goal", ""),
            truth["project"].get("current_phase", ""),
        )

    hn = cns / HARNESS_NOTES_FILE
    if not hn.is_file():
        _atomic_write_text(hn, _default_harness_notes_template(root, truth["project"]["name"]))

    scaffold_status = _create_scaffold(root) if scaffold else {}
    exclude_status = scaffold_status.get("gitignore", "") if scaffold else _sync_git_exclude(root, use_gitignore=False)
    anchor_status = _install_agent_anchors(root, include_bridges=include_bridges) if install_anchors else {}
    rg_status = _sync_rgignore(root, truth)
    _sync_now_md(root, truth)
    return {
        "root": str(root),
        "anchors": anchor_status,
        "rgignore": rg_status,
        "git_exclude": exclude_status,
        "scaffold": scaffold_status,
    }


def _scan_existing_project(root: Path) -> dict[str, Any]:
    scripts: list[str] = []
    notebooks_and_configs: list[str] = []
    eval_candidates: list[str] = []
    dataset_candidates: list[str] = []
    result_orphans: list[str] = []
    checkpoint_dirs: list[str] = []
    version_groups: dict[str, list[str]] = {}
    cross_dir_versions: dict[str, list[str]] = {}

    code_exts = {".py", ".sh"}
    nb_cfg_exts = {".ipynb", ".yaml", ".yml"}
    data_exts = {".parquet", ".h5", ".hdf5", ".npz", ".npy", ".arrow", ".tfrecord", ".lmdb", ".sqlite"}
    result_exts = {".csv", ".tsv", ".json", ".jsonl", ".md", ".txt", ".log"}
    ckpt_exts = {".pt", ".pth", ".ckpt", ".safetensors", ".bin"}

    seen_data_dirs: set[str] = set()
    seen_ckpt_dirs: set[str] = set()

    for dirpath, dirnames, filenames in os.walk(root):
        cur = Path(dirpath)
        rel_dir = "" if cur == root else cur.relative_to(root).as_posix()

        kept_dirs: list[str] = []
        for d in sorted(dirnames):
            if d in SKIP_SCAN_DIRS or d.startswith(".git"):
                continue
            child = cur / d
            child_rel = f"{rel_dir}/{d}" if rel_dir else d
            low_d = d.lower()
            is_data_like = any(k in low_d for k in ("data", "dataset", "corpus", "benchmark"))
            is_ckpt_like = any(k in low_d for k in ("ckpt", "checkpoint", "weight", "output", "exp", "log"))
            if child.is_symlink():
                # Record symlinked data/output dirs without traversing potentially massive mounts
                if is_data_like:
                    seen_data_dirs.add(child_rel)
                    dataset_candidates.append(child_rel + "/ (symlink)")
                elif is_ckpt_like:
                    seen_ckpt_dirs.add(child_rel)
                    checkpoint_dirs.append(child_rel + "/ (symlink)")
                else:
                    dataset_candidates.append(child_rel + "/ (symlink)")
                continue
            if is_data_like:
                seen_data_dirs.add(child_rel)
                dataset_candidates.append(child_rel + "/")
                # Avoid hanging on million-file datasets; inspect only shallow entries if huge
                try:
                    if sum(1 for _ in zip(range(MAX_SCAN_FILES_IN_DATA_DIR + 1), os.scandir(child))) > MAX_SCAN_FILES_IN_DATA_DIR:
                        continue
                except OSError:
                    continue
            if is_ckpt_like:
                seen_ckpt_dirs.add(child_rel)
                checkpoint_dirs.append(child_rel + "/")
                # Bound huge checkpoint/output/log directories so adopt never hangs on NFS
                try:
                    if sum(1 for _ in zip(range(MAX_SCAN_FILES_IN_DATA_DIR + 1), os.scandir(child))) > MAX_SCAN_FILES_IN_DATA_DIR:
                        continue
                except OSError:
                    continue
            kept_dirs.append(d)
        dirnames[:] = kept_dirs

        for fname in sorted(filenames):
            fpath = cur / fname
            rel = fpath.relative_to(root).as_posix()
            low = fname.lower()
            ext = fpath.suffix.lower()

            if ext in code_exts:
                scripts.append(rel)
                if any(k in low for k in ("eval", "bench", "metric", "score", "valid")) or re.match(r"^test_", low):
                    eval_candidates.append(rel)
                stem = fpath.stem
                m = VERSION_SUFFIX_RE.match(stem)
                base_stem = m.group("stem") if m else stem
                group_key = f"{rel_dir}/{base_stem}{ext}" if rel_dir else f"{base_stem}{ext}"
                version_groups.setdefault(group_key, []).append(rel)
                if rel_dir and VERSION_DIR_RE.match(Path(rel_dir).name):
                    cross_dir_versions.setdefault(fname, []).append(rel)
            elif ext in nb_cfg_exts:
                notebooks_and_configs.append(rel)
            elif ext in data_exts:
                dataset_candidates.append(rel)
            elif ext in ckpt_exts:
                parent_rel = (rel_dir + "/") if rel_dir else rel
                if parent_rel not in seen_ckpt_dirs:
                    seen_ckpt_dirs.add(parent_rel)
                    checkpoint_dirs.append(parent_rel)
            elif ext in result_exts:
                if low in {"changelog.md", "license.md", "contributing.md", "agents.md", "claude.md", "gemini.md"}:
                    continue
                if ORPHAN_RESULT_TOKEN_RE.search(rel) or ext == ".log":
                    result_orphans.append(rel)
                    stem = fpath.stem
                    m = VERSION_SUFFIX_RE.match(stem)
                    base_stem = m.group("stem") if m else stem
                    group_key = f"{rel_dir}/{base_stem}{ext}" if rel_dir else f"{base_stem}{ext}"
                    version_groups.setdefault(group_key, []).append(rel)

    duplicate_version_groups = {k: sorted(v) for k, v in sorted(version_groups.items()) if len(v) > 1}
    for fname, paths in sorted(cross_dir_versions.items()):
        if len(paths) > 1:
            duplicate_version_groups[f"*/{fname}"] = sorted(paths)

    suspected_stale = [
        p
        for group in duplicate_version_groups.values()
        for p in group
        if VERSION_SUFFIX_RE.match(Path(p).stem) or any(VERSION_DIR_RE.match(part) for part in Path(p).parts[:-1])
    ]

    # Detect environment clues so adopt does not blindly stamp `uv` onto existing conda/venv projects
    detected_env: dict[str, Any] = {
        "conda_env": os.environ.get("CONDA_DEFAULT_ENV", ""),
        "virtual_env": os.environ.get("VIRTUAL_ENV", ""),
        "has_uv_lock": (root / "uv.lock").is_file(),
        "has_pyproject": (root / "pyproject.toml").is_file(),
        "has_environment_yml": (root / "environment.yml").is_file() or (root / "environment.yaml").is_file(),
        "uv_available": bool(shutil.which("uv")),
    }
    inferred_env_cmd = ""
    if detected_env["has_uv_lock"]:
        inferred_env_cmd = DEFAULT_ENV_CMD
    elif detected_env["conda_env"] and detected_env["conda_env"] != "base":
        inferred_env_cmd = f"conda run -n {detected_env['conda_env']} python"
    elif detected_env["virtual_env"]:
        venv_p = Path(detected_env["virtual_env"])
        bin_py = venv_p / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        inferred_env_cmd = str(bin_py) if bin_py.exists() else f"{venv_p}/bin/python"
    elif detected_env["has_pyproject"] and detected_env["uv_available"]:
        inferred_env_cmd = DEFAULT_ENV_CMD
    detected_env["suggested_env_cmd"] = inferred_env_cmd

    return {
        "root": str(root),
        "detected_env": detected_env,
        "scripts": scripts,
        "notebooks_and_configs": notebooks_and_configs,
        "eval_candidates": eval_candidates,
        "dataset_candidates": sorted(set(dataset_candidates)),
        "unverified_result_orphans": result_orphans,
        "checkpoint_or_output_dirs": sorted(set(checkpoint_dirs)),
        "duplicate_version_groups": duplicate_version_groups,
        "suspected_stale_variants": sorted(set(suspected_stale)),
    }


def _check_clarity_warnings(title: str, plain: str = "") -> list[str]:
    warnings: list[str] = []
    title_hits = [m.group(0) for pat in BUZZWORD_PATTERNS for m in re.finditer(pat, title, re.IGNORECASE)]
    if len(title_hits) >= 2:
        warnings.append(
            f"Title stacks marketing buzzwords ({', '.join(title_hits)}). Prefer a plain functional slug (e.g., H04_drop_aux_loss)."
        )
    acronyms = [
        tok
        for tok in re.findall(r"\b[A-Z]{4,}(?:-[A-Z0-9]+)?\b", title)
        if tok.upper() not in STANDARD_ML_ACRONYMS
    ]
    if acronyms:
        warnings.append(
            f"Avoid coining flashy framework acronyms ({', '.join(acronyms)}) before a method is validated; use descriptive plain names."
        )
    if plain:
        plain_hits = [m.group(0) for pat in BUZZWORD_PATTERNS for m in re.finditer(pat, plain, re.IGNORECASE)]
        if len(plain_hits) >= 3:
            warnings.append(f"Plain intuition contains heavy buzzword stacking ({', '.join(plain_hits[:4])}); simplify to high-school language.")
        # Avoid splitting on decimals (0.85) or abbreviations (e.g., i.e., vs.)
        masked = re.sub(r"\d+\.\d+", "0", plain)
        masked = re.sub(r"\b(?:e\.g|i\.e|etc|vs|cf|approx)\.", "abbr", masked, flags=re.IGNORECASE)
        sentences = [s.strip() for s in re.split(r"(?:[.!?](?:\s+|$)|[。！？]+)", masked) if s.strip()]
        if len(sentences) > 4:
            warnings.append(f"Plain intuition has {len(sentences)} sentences; tighten to <=3 crisp sentences.")
    return warnings


def _protected_paths(root: Path, truth: dict[str, Any]) -> set[Path]:
    """Protect both registered inputs and the code needed to reproduce them."""
    paths = set(truth.get("frozen_hashes", {}))
    for d in truth.get("datasets", {}).values():
        paths.update((d.get("path"), d.get("prep_script")))
    for m in truth.get("methods", {}).values():
        if m.get("status") not in {"killed", "superseded"}:
            paths.update(m.get("files", []))
    for ev in truth.get("evals", {}).values():
        paths.update(ev.get("files", []))
    paths.update(t.get("study") for t in truth.get("tracks", {}).values())
    return {_resolve_project_path(root, p) for p in paths if p}


def _is_quarantined_path(root: Path, truth: dict[str, Any], raw_path: str) -> bool:
    if not raw_path or not raw_path.strip():
        return False
    target = _resolve_project_path(root, raw_path.strip())
    for item in truth.get("quarantine", []):
        q_raw = str(item.get("path", "")).strip()
        if not q_raw:
            continue
        q_path = _resolve_project_path(root, q_raw)
        if target == q_path or _is_relative_to(target, q_path):
            return True
    return False


def _allocate_run_id_and_dir(root: Path) -> tuple[str, Path]:
    runs_root = _cns_dir(root) / RUNS_DIR
    runs_root.mkdir(parents=True, exist_ok=True)
    runs = _read_jsonl(_ledger_path(root, RUNS_LEDGER))
    prefix = f"R-{_today_compact()}-"
    max_seq = 0
    for r in runs:
        rid = str(r.get("run_id", ""))
        if rid.startswith(prefix):
            tail = rid[len(prefix) :]
            if tail.isdigit():
                max_seq = max(max_seq, int(tail))
    for entry in runs_root.iterdir():
        if entry.name.startswith(prefix):
            tail = entry.name[len(prefix) :]
            if tail.isdigit():
                max_seq = max(max_seq, int(tail))
    seq = max_seq + 1
    while True:
        rid = f"{prefix}{seq:03d}"
        rdir = runs_root / rid
        try:
            rdir.mkdir(parents=False, exist_ok=False)
            return rid, rdir
        except FileExistsError:
            seq += 1


def _next_hyp_id(hyps: list[dict[str, Any]]) -> str:
    max_num = 0
    for h in hyps:
        m = re.match(r"^H(\d+)$", str(h.get("id", "")))
        if m:
            max_num = max(max_num, int(m.group(1)))
    return f"H{max_num + 1:02d}"


def _compute_over_patched_for_node(
    hyps: list[dict[str, Any]],
    runs_by_hyp: dict[str, list[dict[str, Any]]],
    *,
    parent_id: str,
    delta_modules: int,
    delta_losses: int,
    total_losses: int | None,
    max_losses: int,
    kind: str,
) -> tuple[bool, list[str], int | None]:
    by_id = {h["id"]: h for h in hyps}
    inferred_total = total_losses
    if inferred_total is None and parent_id in by_id:
        p_tot = by_id[parent_id].get("complexity", {}).get("total_losses")
        if p_tot is not None:
            inferred_total = max(0, int(p_tot) + int(delta_losses))

    reasons: list[str] = []
    if inferred_total is not None and inferred_total > max_losses:
        reasons.append(f"total_losses={inferred_total} exceeds complexity budget ({max_losses})")

    # Signed cumulative module delta along lineage (rewards subtraction!)
    cum_modules = int(delta_modules)
    cur = parent_id
    visited_m: set[str] = set()
    while cur in by_id and cur not in visited_m:
        visited_m.add(cur)
        node = by_id[cur]
        cum_modules += int(node.get("complexity", {}).get("delta_modules") or 0)
        cur = str(node.get("parent", ""))
    cum_modules = max(0, cum_modules)
    if delta_modules >= 3 or (delta_modules > 0 and cum_modules >= 4):
        reasons.append(f"net added modules ({cum_modules}) signals patch stacking")

    # A failed execution or a pending plan says nothing about scientific progress.
    if kind == "stepwise" and parent_id and parent_id != "baseline":
        chain_depth = 0
        cur = parent_id
        visited: set[str] = set()
        while cur in by_id and cur not in visited:
            visited.add(cur)
            node = by_id[cur]
            graded = {r.get("verdict") for r in runs_by_hyp.get(cur, []) if _completed(r) and r.get("verdict") not in UNGRADED}
            if node.get("kind") == "stepwise" and node.get("verdict") not in {"engineer", "good"} and graded == {"bad"}:
                chain_depth += 1
                cur = str(node.get("parent", ""))
            else:
                break
        if chain_depth >= 2:
            reasons.append(
                f"2+ consecutive incremental steps along '{parent_id}' with only completed bad runs"
            )
    return bool(reasons), reasons, inferred_total


def _refresh_all_over_patched(root: Path, truth: dict[str, Any], hyps: list[dict[str, Any]]) -> None:
    max_losses = int(truth.get("policy", {}).get("max_custom_losses", DEFAULT_MAX_CUSTOM_LOSSES))
    runs = _read_jsonl(_ledger_path(root, RUNS_LEDGER))
    runs_by_hyp: dict[str, list[dict[str, Any]]] = {}
    for r in runs:
        if r.get("status") != "archived" and r.get("hyp_id"):
            runs_by_hyp.setdefault(r["hyp_id"], []).append(r)
    for h in hyps:
        if h.get("status") in {"killed", "superseded"}:
            continue
        comp = h.get("complexity") or {}
        op, reasons, inferred = _compute_over_patched_for_node(
            hyps,
            runs_by_hyp,
            parent_id=str(h.get("parent") or "baseline"),
            delta_modules=int(comp.get("delta_modules") or 0),
            delta_losses=int(comp.get("delta_losses") or 0),
            total_losses=comp.get("total_losses"),
            max_losses=max_losses,
            kind=str(h.get("kind") or "stepwise"),
        )
        h["over_patched"] = op
        h["over_patched_reasons"] = reasons
        if comp.get("total_losses") is None and inferred is not None:
            comp["total_losses"] = inferred


def _validate_run_references(
    root: Path,
    truth: dict[str, Any],
    *,
    code_root: Path,
    hyp_id: str | None,
    method_id: str | None,
    data_id: str | None,
    cmd_parts: list[str] | None,
    allow_superseded: bool,
    allow_dirty_eval: bool,
    launching: bool = False,
) -> list[str]:
    errors: list[str] = []
    frozen_ok, frozen_issues = _check_frozen_hashes(code_root, truth)
    if not frozen_ok and not allow_dirty_eval:
        details = "; ".join(f"{x['path']} ({x['status']})" for x in frozen_issues)
        errors.append(
            f"Frozen evaluation integrity check failed: {details}. Pass --allow-dirty-eval only for explicit protocol upgrades."
        )

    tracks = truth.get("tracks", {})
    if hyp_id or (launching and any(t.get("paused") for t in tracks.values())):
        owners = {h["id"]: h.get("track") or "main" for h in _read_jsonl(_ledger_path(root, HYPOTHESES_LEDGER))}
        owners.update(_track_index(truth))
        if hyp_id and hyp_id not in owners:
            errors.append(f"Unknown hypothesis '{hyp_id}' in hypotheses.jsonl.")
        if launching:
            # An explicit hypothesis owns the run. Standalone work belongs to main.
            linked = truth.get("methods", {}).get(method_id, {}).get("hyp_id")
            names = {owners.get(hyp_id, "main")} if hyp_id else {"main", owners.get(linked, "main")}
            for name in names:
                if tracks.get(name, {}).get("paused"):
                    errors.append(f"Track {name} is paused: {tracks[name]['paused']}")

    if method_id:
        methods = truth.get("methods", {})
        if method_id in methods:
            m = methods[method_id]
            status = m.get("status", "active")
            if status in {"killed", "superseded"} and not allow_superseded:
                errors.append(f"Method '{method_id}' is marked '{status}' in TRUTH_MAP.json. Refusing to run stale method.")
            for f in m.get("files", []):
                if _is_quarantined_path(root, truth, f):
                    errors.append(f"Method '{method_id}' references quarantined path '{f}'.")
        elif _is_quarantined_path(root, truth, method_id):
            errors.append(f"Method target '{method_id}' is in quarantine.")
        else:
            errors.append(f"Unknown method '{method_id}' in TRUTH_MAP.json.")

    if data_id:
        datasets = truth.get("datasets", {})
        if data_id in datasets:
            for key in ("path", "prep_script"):
                p = datasets[data_id].get(key, "")
                if _is_quarantined_path(root, truth, p):
                    errors.append(f"Dataset '{data_id}' points to quarantined path '{p}'.")
        elif _is_quarantined_path(root, truth, data_id):
            errors.append(f"Dataset target '{data_id}' is in quarantine.")
        else:
            errors.append(f"Unknown dataset '{data_id}' in TRUTH_MAP.json.")

    if cmd_parts and not allow_superseded:
        for tok in cmd_parts:
            candidate = tok.split("=", 1)[1] if ("=" in tok and tok.startswith("-")) else tok
            if not candidate or candidate.startswith("-"):
                continue
            if _is_quarantined_path(root, truth, candidate):
                errors.append(f"Command references quarantined path '{candidate}'. Refusing to execute stale artifact.")
    return errors


# ---------------------------------------------------------------------------
# Subcommand handlers
# ---------------------------------------------------------------------------


def cmd_init(args: argparse.Namespace) -> int:
    root = _resolve_root(args.root, walk_up=False)
    if args.uninstall_anchors:
        res = _uninstall_agent_anchors(root)
        print(json.dumps({"root": str(root), "uninstalled_anchors": res}, indent=2, ensure_ascii=False))
        return 0
    thesis = args.thesis or args.goal or ""
    with _workspace_lock(root):
        res = _init_workspace(
            root=root,
            name=args.name or "",
            thesis=thesis,
            current_phase=args.phase or "",
            phase_exit=args.phase_exit or "",
            non_goals=list(args.non_goal or []),
            roadmap_raw=args.roadmap or "",
            primary_metric=args.primary_metric or "",
            env_cmd=args.env_cmd or "",
            wandb_project=args.wandb_project or "",
            wandb_entity=args.wandb_entity or "",
            wandb_mode=args.wandb_mode or "unconfigured",
            max_losses=args.max_losses,
            install_anchors=not args.no_anchors,
            include_bridges=not args.no_bridges,
            scaffold=bool(args.scaffold),
            key_metrics=list(args.key_metric or []),
            max_snapshots=args.max_snapshots,
        )
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"Initialized CNS research workspace at {root}")
        if res.get("scaffold"):
            sc = res["scaffold"]
            print(f"Scaffolded directories: {', '.join(sc.get('created_dirs', [])) or '(already present)'}; .gitignore={sc.get('gitignore')}")
        if res["anchors"]:
            print("Agent anchors:", ", ".join(f"{k}={v}" for k, v in res["anchors"].items()))
        print("Next: register canonical datasets/methods/eval in .cns/TRUTH_MAP.json via 'cns_lab.py register'.")
    return 0


def cmd_phase(args: argparse.Namespace) -> int:
    root = _resolve_root(args.root)
    with _workspace_lock(root):
        truth = _load_truth(root)
        proj = truth["project"]
        before = copy.deepcopy(proj)
        roadmap = proj.get("roadmap", [])

        if args.roadmap is not None:
            roadmap = _parse_roadmap(args.roadmap)
            proj["roadmap"] = roadmap

        if args.mark_done:
            target_done = args.mark_done.strip().lower()
            matched = [item for item in roadmap if item["name"].lower() == target_done]
            if not matched:
                valid = ", ".join(item["name"] for item in roadmap) or "(empty roadmap)"
                print(f"ERROR: Roadmap stage '{args.mark_done}' not found. Valid stages: {valid}", file=sys.stderr)
                return 1
            for item in matched:
                item["status"] = "done"

        if args.activate:
            target_act = args.activate.strip()
            target_act_low = target_act.lower()
            matched_idx = next((i for i, item in enumerate(roadmap) if item["name"].lower() == target_act_low), None)
            if matched_idx is None:
                if not roadmap:
                    # Empty roadmap: gracefully initialize with the activated stage instead of crashing
                    roadmap.append({"name": target_act, "status": "active"})
                    proj["roadmap"] = roadmap
                    matched_idx = 0
                else:
                    valid = ", ".join(item["name"] for item in roadmap)
                    print(f"ERROR: Roadmap stage '{args.activate}' not found. Valid stages: {valid}", file=sys.stderr)
                    return 1
            for i, item in enumerate(roadmap):
                if i == matched_idx:
                    item["status"] = "active"
                elif item.get("status") == "active":
                    item["status"] = "done"
            if not args.phase:
                proj["current_phase"] = roadmap[matched_idx]["name"]

        if args.thesis:
            proj["thesis"] = args.thesis.strip()
            proj["goal"] = proj["thesis"]
        if args.phase:
            proj["current_phase"] = args.phase.strip()
        if args.phase_exit is not None:
            proj["phase_exit"] = args.phase_exit.strip()
        if args.non_goal is not None:
            proj["non_goals"] = [x.strip() for x in args.non_goal if x.strip()]

        changed = proj != before
        if changed:
            if proj.get("current_phase") != before.get("current_phase") and args.phase_exit is None and before.get("phase_exit"):
                print("Warning: phase changed with the previous exit criterion retained. Review it or set --phase-exit.", file=sys.stderr)
            if proj.get("current_phase") != before.get("current_phase") and args.non_goal is None and before.get("non_goals"):
                print("Warning: phase changed with previous non-goals retained. Review them or set --non-goal.", file=sys.stderr)
            proj.setdefault("phase_history", []).append(
                {
                    "at": _utc_now(),
                    "thesis": proj.get("thesis", ""),
                    "phase": proj.get("current_phase", ""),
                    "exit": proj.get("phase_exit", ""),
                    "reason": args.reason or "",
                }
            )
            _save_truth(root, truth)
            _sync_knowledge_header(root, proj.get("thesis") or proj.get("goal", ""), proj.get("current_phase", ""))
            _sync_now_md(root, truth)

    payload = {
        "thesis": proj.get("thesis") or proj.get("goal", ""),
        "current_phase": proj.get("current_phase", ""),
        "phase_exit": proj.get("phase_exit", ""),
        "non_goals": proj.get("non_goals", []),
        "roadmap": proj.get("roadmap", []),
        "updated": changed,
    }
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(f"North Star Thesis: {payload['thesis'] or 'TBD'}")
        print(f"Current Phase Focus: {payload['current_phase'] or 'TBD'}")
        if payload["phase_exit"]:
            print(f"Phase Exit Criterion: {payload['phase_exit']}")
        if payload["non_goals"]:
            print(f"Out of Scope This Phase: {'; '.join(payload['non_goals'])}")
        if payload["roadmap"]:
            print("Roadmap:", " -> ".join(f"{x['name']}[{x['status']}]" for x in payload["roadmap"]))
    return 0


def cmd_adopt(args: argparse.Namespace) -> int:
    root = _resolve_root(args.root, walk_up=False)
    report = _scan_existing_project(root)
    applied_info: dict[str, Any] = {}

    if args.apply or args.quarantine or args.tidy:
        thesis = args.thesis or args.goal or ""
        inferred_env = report.get("detected_env", {}).get("suggested_env_cmd") or "unset"
        with _workspace_lock(root):
            init_res = _init_workspace(
                root=root,
                name=args.name or "",
                thesis=thesis,
                current_phase=args.phase or "",
                phase_exit=args.phase_exit or "",
                non_goals=list(args.non_goal or []),
                roadmap_raw=args.roadmap or "",
                primary_metric=args.primary_metric or "",
                env_cmd=args.env_cmd or "",
                wandb_project=args.wandb_project or "",
                wandb_entity=args.wandb_entity or "",
                wandb_mode=args.wandb_mode or "unconfigured",
                max_losses=args.max_losses,
                install_anchors=not args.no_anchors,
                include_bridges=not args.no_bridges,
                default_env_cmd=inferred_env,
                key_metrics=list(args.key_metric or []),
                max_snapshots=args.max_snapshots,
            )
            truth = _load_truth(root)

            existing_q = {_resolve_project_path(root, item["path"]) for item in truth.get("quarantine", []) if item.get("path")}
            for raw_q in list(args.quarantine or []):
                norm_q = _norm_project_ref(root, raw_q)
                resolved_q = _resolve_project_path(root, raw_q)
                if norm_q and resolved_q not in existing_q:
                    truth["quarantine"].append(
                        {"path": norm_q, "reason": args.reason or "quarantined during adopt", "added_at": _utc_now()}
                    )
                    existing_q.add(resolved_q)

            moved: list[dict[str, str]] = []
            skipped_tidy: list[str] = []
            if args.tidy:
                root_res = root.resolve()
                archive_root = root_res / "_archive" / f"legacy_{_today_compact()}"
                protected = _protected_paths(root_res, truth)

                for item in truth.get("quarantine", []):
                    src = _resolve_project_path(root_res, item["path"])
                    if not src.exists():
                        continue
                    if not _is_relative_to(src, root_res) or src == root_res:
                        skipped_tidy.append(f"{item['path']} (outside project root)")
                        continue
                    if _is_relative_to(src, root_res / "_archive") or _is_relative_to(src, _cns_dir(root_res)):
                        continue
                    if any(_is_relative_to(src, p) or _is_relative_to(p, src) for p in protected):
                        skipped_tidy.append(f"{item['path']} (protected by frozen/canonical registry)")
                        continue
                    rel_src = src.relative_to(root_res)
                    dst = archive_root / rel_src
                    if dst.exists():
                        stamp = dt.datetime.now(dt.timezone.utc).strftime("%H%M%S")
                        dst = dst.with_name(f"{dst.stem}_{stamp}{dst.suffix}")
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(src), str(dst))
                    moved.append({"from": rel_src.as_posix(), "to": _rel_or_abs(dst, root_res)})

                if moved:
                    map_path = archive_root / "ARCHIVE_MAP.json"
                    existing_map = _read_json(map_path) if map_path.is_file() else {"archived_at": _utc_now(), "moves": []}
                    existing_map["moves"].extend(moved)
                    _write_json(map_path, existing_map)
                    # Refresh post-tidy scan so pending_triage reflects the cleaned tree
                    report = _scan_existing_project(root)

            truth["pending_triage"] = {
                "scanned_at": _utc_now(),
                "detected_env": report.get("detected_env", {}),
                "eval_candidates": report["eval_candidates"][:100],
                "dataset_candidates": report["dataset_candidates"][:100],
                "unverified_result_orphans": report["unverified_result_orphans"][:100],
                "unverified_result_orphans_total": len(report["unverified_result_orphans"]),
                "duplicate_version_groups": dict(list(report["duplicate_version_groups"].items())[:100]),
            }
            _save_truth(root, truth)
            rg_status = _sync_rgignore(root, truth)
            _sync_now_md(root, truth)
            applied_info = {
                "init": init_res,
                "rgignore": rg_status,
                "archived_moves": moved,
                "skipped_tidy": skipped_tidy,
            }

    output = {"scan": report, "applied": applied_info}
    if args.json:
        print(json.dumps(output, indent=2, ensure_ascii=False))
        return 0

    print(f"=== Brownfield Archaeological Scan: {root} ===")
    print(f"Scripts ({len(report['scripts'])}): {', '.join(report['scripts'][:12]) or '-'}")
    if report["notebooks_and_configs"]:
        print(f"Notebooks/Configs ({len(report['notebooks_and_configs'])}): {', '.join(report['notebooks_and_configs'][:10])}")
    print(f"Eval candidates ({len(report['eval_candidates'])}): {', '.join(report['eval_candidates']) or '-'}")
    print(f"Dataset candidates ({len(report['dataset_candidates'])}): {', '.join(report['dataset_candidates'][:10]) or '-'}")
    print(f"Unverified orphan result files ({len(report['unverified_result_orphans'])}): {', '.join(report['unverified_result_orphans'][:12]) or '-'}")
    if report["duplicate_version_groups"]:
        print("Duplicate / multi-version groups detected:")
        for base, members in report["duplicate_version_groups"].items():
            print(f"  - {base}: {', '.join(members)}")
    if report["suspected_stale_variants"]:
        print(f"Suspected stale variants: {', '.join(report['suspected_stale_variants'])}")
    if applied_info:
        print(f"Applied workspace control plane. .rgignore={applied_info['rgignore']}; archived_moves={len(applied_info['archived_moves'])}")
        for sk in applied_info.get("skipped_tidy", []):
            print(f"  [TIDY SKIPPED] {sk}")
    else:
        print("Read-only scan complete. Re-run with '--apply' (and optional '--quarantine ...' / '--tidy') after confirming canonical truth.")
    return 0


def cmd_register(args: argparse.Namespace) -> int:
    root, code_root = _resolve_workspace(args.root)
    with _workspace_lock(root):
        truth = _load_truth(root)
        kind = args.kind

        if kind == "dataset":
            ds_id = args.id.strip()
            norm_path = _norm_project_ref(root, args.path)
            existing = truth["datasets"]
            if not ds_id or not norm_path:
                raise ValueError("Dataset ID and path must be nonempty.")
            old = existing.get(ds_id, {})
            src_clean = old.get("source", "") if args.source is None else args.source.strip()
            prep = old.get("prep_script", "") if args.prep_script is None else _norm_project_ref(code_root, args.prep_script)
            split = old.get("split", "") if args.split is None else args.split.strip().lower()
            identity = {"path": norm_path, "source": src_clean, "prep_script": prep, "split": split}
            changed = any(old.get(k, "") != v for k, v in identity.items())
            if old and changed:
                if not args.overwrite or any(r.get("data_id") == ds_id for r in _read_jsonl(_ledger_path(root, RUNS_LEDGER))):
                    raise ValueError(f"Dataset '{ds_id}' has a different path, source, preparation or split. Use a new ID. "
                                     "--overwrite can change these fields only before the first run.")
            elif old and not args.overwrite:
                print(f"ALREADY REGISTERED dataset '{ds_id}' -> {norm_path} (use --overwrite to update notes).")
                return 0
            resolved_new = _resolve_project_path(root, norm_path)
            for other_id, info in existing.items():
                if other_id == ds_id or args.overwrite:
                    continue
                if _different_splits(split, info.get("split", "")):
                    continue
                if info.get("path") and _resolve_project_path(root, info["path"]) == resolved_new:
                    print(
                        f"DUPLICATE PATH WARNING: '{norm_path}' is already registered under dataset '{other_id}'. "
                        "Reuse it instead of duplicating preprocessing (or pass --overwrite)."
                    )
                    return 0
                if src_clean and info.get("source") and info["source"].strip() == src_clean:
                    print(
                        f"DUPLICATE SOURCE WARNING: source '{src_clean}' is already registered under dataset '{other_id}' ({info['path']}). "
                        "Reuse it instead of re-downloading (or pass --overwrite)."
                    )
                    return 0
            if not old or changed:
                existing[ds_id] = {"id": ds_id, **identity, "notes": old.get("notes", ""), "registered_at": _utc_now()}
            if args.notes is not None:
                existing[ds_id]["notes"] = args.notes
            _save_truth(root, truth)
            _sync_now_md(root, truth)
            print(f"Registered dataset '{ds_id}' -> {norm_path}")
            return 0

        if kind == "method":
            m_id = args.id.strip()
            existing_m = dict(truth["methods"].get(m_id, {}))
            if args.status == "champion":
                evidence = [r for r in _read_jsonl(_ledger_path(root, RUNS_LEDGER)) if r.get("method_id") == m_id]
                if evidence:  # Methods can also be registered before the first run.
                    _check_champion(truth, evidence)
                for other_id, other in truth["methods"].items():
                    if other_id != m_id and other.get("status") == "champion":
                        other["status"] = "superseded"
            files = [_norm_project_ref(root, f) for f in (args.files or "").split(",") if f.strip()]
            truth["methods"][m_id] = {
                "id": m_id,
                "cmd": args.cmd if args.cmd else existing_m.get("cmd", ""),
                "files": files if args.files else existing_m.get("files", []),
                "hyp_id": args.hyp if args.hyp else existing_m.get("hyp_id", ""),
                "status": args.status if args.status is not None else existing_m.get("status", "active"),
                "loss_count": args.loss_count if args.loss_count is not None else existing_m.get("loss_count"),
                "notes": args.notes if args.notes else existing_m.get("notes", ""),
                "updated_at": _utc_now(),
            }
            _save_truth(root, truth)
            _sync_now_md(root, truth)
            print(f"Registered method '{m_id}' [{truth['methods'][m_id]['status']}]")
            return 0

        if kind == "eval":
            e_id = args.id.strip()
            existing_e = dict(truth["evals"].get(e_id, {}))
            files = [_norm_project_ref(code_root, f) for f in (args.files or "").split(",") if f.strip()]
            merged_files = files if args.files else existing_e.get("files", [])
            truth["evals"][e_id] = {
                "id": e_id,
                "cmd": args.cmd if args.cmd else existing_e.get("cmd", ""),
                "files": merged_files,
                "split": existing_e.get("split", "") if args.split is None else args.split.strip().lower(),
                "notes": args.notes if args.notes else existing_e.get("notes", ""),
                "updated_at": _utc_now(),
            }
            frozen_now: list[str] = []
            if args.freeze and merged_files:
                for raw in merged_files:
                    target = _resolve_project_path(code_root, raw)
                    rel = _rel_or_abs(target, code_root)
                    truth["frozen_hashes"][rel] = _sha256_path(target)
                    frozen_now.append(rel)
            _save_truth(root, truth)
            _sync_now_md(root, truth)
            print(f"Registered eval '{e_id}'" + (f" and froze {len(frozen_now)} path(s)" if frozen_now else ""))
            return 0

        if kind == "quarantine":
            paths = [p.strip() for p in args.paths if p.strip()]
            existing_q = {_resolve_project_path(root, item["path"]) for item in truth.get("quarantine", []) if item.get("path")}
            added: list[str] = []
            for raw in paths:
                norm = _norm_project_ref(root, raw)
                resolved = _resolve_project_path(root, raw)
                if norm and resolved not in existing_q:
                    truth["quarantine"].append({"path": norm, "reason": args.reason or "deprecated", "added_at": _utc_now()})
                    existing_q.add(resolved)
                    added.append(norm)
            _save_truth(root, truth)
            rg_status = _sync_rgignore(root, truth)
            _sync_now_md(root, truth)
            print(f"Quarantined {len(added)} path(s); .rgignore={rg_status}")
            return 0

        if kind == "wandb":
            truth["wandb"] = {
                "mode": args.mode,
                "entity": args.entity or "",
                "project": args.project or "",
                "updated_at": _utc_now(),
            }
            _save_truth(root, truth)
            _sync_now_md(root, truth)
            print(f"Updated WandB config: mode={args.mode}, project={args.project or '-'}")
            return 0

        if kind == "env":
            truth["project"]["env_cmd"] = args.cmd.strip()
            _save_truth(root, truth)
            _sync_now_md(root, truth)
            print(f"Updated environment runner: {truth['project']['env_cmd']}")
            return 0

    raise ValueError(f"Unknown register kind: {kind}")


def cmd_freeze(args: argparse.Namespace) -> int:
    root, code_root = _resolve_workspace(args.root)
    with _workspace_lock(root):
        truth = _load_truth(root)
        frozen: dict[str, str] = {}
        for raw in args.paths:
            target = _resolve_project_path(code_root, raw)
            rel = _rel_or_abs(target, code_root)
            digest = _sha256_path(target)
            truth["frozen_hashes"][rel] = digest
            frozen[rel] = digest
        _save_truth(root, truth)
        _sync_now_md(root, truth)
    if args.json:
        print(json.dumps({"frozen": frozen, "eval_hash": _combined_eval_hash(truth)}, indent=2))
    else:
        for rel, d in frozen.items():
            print(f"FROZEN {rel} -> sha256:{d[:12]}")
        print(f"Combined eval hash: {_combined_eval_hash(truth)}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    root, code_root = _resolve_workspace(args.root)
    truth = _load_truth(root)
    if args.page and (not args.since_note or args.json):
        raise ValueError("Use --page with --since-note in text mode.")
    if args.brief:
        if args.json or args.since_note:
            raise ValueError("Use --brief alone or with --track NAME.")
        print(_render_now_auto_section(root, truth, args.track, brief=True))
        path = _cns_dir(root) / NOW_FILE
        if path.is_file():
            manual = _manual_now(path.read_text(encoding="utf-8")).strip()
            if manual:
                print(manual[:1200] + ("… [see NOW.md]" if len(manual) > 1200 else ""))
    elif args.since_note:
        if not args.track:
            raise ValueError("Use --since-note with --track NAME.")
        hyps, runs, lessons = _history(root, truth)
        tracks = truth.get("tracks", {})
        if args.track not in {"main", *tracks, *(h["track"] for h in hyps + runs)}:
            raise ValueError(f"Unknown track '{args.track}'.")
        pos = tracks.get(args.track, {}).get("note_after_lesson", 0)
        new = [v for v in lessons[pos:] if v["track"] == args.track and v["kind"] != "harness"]
        if args.json:
            print(json.dumps(new, indent=2, ensure_ascii=False))
        else:
            rows = [f"- {item['kind']} · {item['summary']} [{', '.join(item['evidence'])}]" for item in new]
            revision = _decision_revision(truth, args.track, lessons)
            if _show_page(rows, args.page, 12, revision):
                print(f"--expect {revision}")
    elif args.json:
        print(json.dumps(_status(root, truth, args.track, code_root=code_root), indent=2, ensure_ascii=False))
    else:
        print(_render_now_auto_section(root, truth, args.track, code_root=code_root))
    return 0


def _show_page(rows: list[str], cursor: str, limit: int, revision: str) -> bool:
    """Page complete evidence, binding continuation to the reviewed state."""
    page, _, expected = cursor.partition(".")
    if cursor and (not page.isdecimal() or expected != revision or int(page) < 2):
        raise ValueError("Stale or invalid page. Restart the query and use its --page token.")
    pages = [""]
    count = 0
    for row in rows:
        for i in range(0, len(row), 4800):
            part = row[i:i + 4800]
            if count == limit or len(pages[-1]) + len(part) > 4800:
                pages.append("")
                count = 0
            pages[-1] += part + "\n"
            count += 1
    n = int(page or 1)
    if n > len(pages):
        raise ValueError("No such page.")
    print(pages[n - 1], end="")
    if n != len(pages):
        print(f"… {len(rows)} total · --page {n + 1}.{revision}")
    return n == len(pages)


def cmd_knowledge(args: argparse.Namespace) -> int:
    """Browse current questions or revise one reviewed, single-line Markdown finding."""
    root = _resolve_root(args.root)
    path = _cns_dir(root) / KNOWLEDGE_FILE
    if path.is_symlink() or path.parent.is_symlink():
        raise ValueError("Expected a local knowledge index.")
    raw = path.read_bytes()
    lines = raw.decode("utf-8").splitlines(keepends=True)
    revision = hashlib.sha256(raw).hexdigest()[:12]
    finding = re.compile(r"^- \*\*([^*]+)\*\*\s+(.+)$")
    heading = re.compile(r"^#{2,6} +")
    span = _managed_span(lines, FINDINGS_START, FINDINGS_END)
    start, end = span or (-1, len(lines))
    target = next((v for v in (args.add, args.replace, args.retire) if v is not None), None)
    if target is None:
        query = args.text.casefold().strip()
        section = ""
        rows = []
        for number, line in enumerate(lines[start+1:end], start+2):
            if heading.match(line):
                section = line.casefold()
            if not line.strip() or line.startswith("<!--"):
                continue
            if query:
                if (query == str(number) if query.isdecimal() else query in line.casefold() or query in section):
                    rows.append(f"{number} {line.strip()}")
            elif heading.match(line) or line.startswith("- "):
                match = finding.match(line)
                rows.append(f"{number} {match[1] if match else _brief(line, 56)}")
        access = f"--expect {revision}" if span else "legacy notes (read only)"
        print(f"{KNOWLEDGE_FILE} · {len(raw)}/{INDEX_BYTES} bytes · {access}")
        _show_page(rows, args.page, 6 if query else 36, revision)
        if query and not rows:
            print("No current match. Try the question index or where TEXT for sources and history.")
        return 0

    if not span:
        raise ValueError("No managed findings block. See README before migrating existing notes.")
    if args.expect != revision or args.page:
        raise ValueError("Re-read knowledge, reconcile the finding, and use its current --expect REV.")
    # Explicit opt-in keeps examples, manual rules and multiline prose outside edits.
    i = target - 1
    if not start < i < end or any(v.strip() and not (heading.match(v) or finding.match(v))
                                  for v in lines[start + 1:end]):
        raise ValueError("Edit only managed headings and single-line '- **question** answer' entries.")
    previous = ""
    if args.add is not None:
        if not heading.match(lines[i]):
            raise ValueError("--add requires a section heading number.")
        i = next((j for j in range(i + 1, end) if heading.match(lines[j])), end)
        while i > target and not lines[i - 1].strip():
            i -= 1
    else:
        previous = lines[i]
        if not finding.match(previous):
            raise ValueError("Select the numbered finding to revise.")
        del lines[i]
    if args.retire is None:
        line = "- " + args.text.strip().removeprefix("- ")
        entry = finding.fullmatch(line)
        if not entry or len(line) > 600 or "<!--" in line or len(line.splitlines()) != 1:
            raise ValueError("Use one '**question** answer, scope, exception and source' line within 600 characters.")
        if line == previous.rstrip():
            print("Unchanged.")
            return 0
        key = entry[1].strip().casefold()
        if not key or any((m := finding.match(v)) and m[1].strip().casefold() == key for v in lines[start+1:end]):
            raise ValueError("Use a distinct question or --replace its current line.")
        lines.insert(i, line + "\n")
    elif args.text:
        raise ValueError("Use --replace to supply a new answer.")
    archive = path.with_name("KNOWLEDGE.revisions.md")
    marker = f"<!-- cns:archive {archive.name} -->"
    active = updated = "".join(lines)
    if previous and marker not in updated.splitlines():
        updated += ("" if updated.endswith("\n") else "\n") + marker + "\n"
    size = len(updated.encode("utf-8"))
    # Reserve the first archive declaration before admitting new findings. Even a
    # hand-edited, already overfull index must allow a reduction in active text.
    reserve = len(marker.encode()) + 1 if marker not in updated.splitlines() else 0
    if size + reserve > INDEX_BYTES and len(active.encode()) >= len(raw):
        raise ValueError("Index full. Merge or retire superseded findings first. Keep batch details in lessons.")
    with _workspace_lock(root):
        if path.is_symlink() or path.read_bytes() != raw:
            raise ValueError("Knowledge changed. Review it before retrying.")
        if previous:
            if archive.is_symlink() or (archive.exists() and not archive.is_file()):
                raise ValueError("Expected a regular local archive.")
            with archive.open("a", encoding="utf-8") as out:
                out.write(f"\n- [{_utc_now()}] {previous[2:].rstrip()}\n")
        _atomic_write_text(path, updated)
    print(f"Updated {KNOWLEDGE_FILE} · {size}/{INDEX_BYTES} bytes")
    return 0


def cmd_where(args: argparse.Namespace) -> int:
    root = _resolve_root(args.root)
    truth = _load_truth(root)
    q = args.query.strip().lower()
    listing = q in {"dataset", "datasets"}
    hyps, runs, lessons = ([], [], []) if listing else _history(root, truth)
    matches: dict[str, list[dict[str, Any]]] = {
        "datasets": [],
        "methods": [],
        "evals": [],
        "hypotheses": [],
        "quarantine_warnings": [],
    }

    strict_status_q = q in {"best", "champion", "baseline"}

    for k, v in truth.get("datasets", {}).items():
        hay = json.dumps(v, ensure_ascii=False).lower()
        if q in {"all", "dataset", "datasets", "data"} or (not strict_status_q and (q in k.lower() or q in hay)):
            matches["datasets"].append(v)

    other = {} if listing else truth
    for k, v in other.get("methods", {}).items():
        hay = json.dumps(v, ensure_ascii=False).lower()
        status = str(v.get("status", "")).lower()
        if (
            q in {"all", "method", "methods"}
            or (q in {"best", "champion"} and status == "champion")
            or (q == "baseline" and status == "baseline")
            or (not strict_status_q and (q in k.lower() or q in hay))
        ):
            matches["methods"].append(v)

    for k, v in other.get("evals", {}).items():
        hay = json.dumps(v, ensure_ascii=False).lower()
        if q in {"all", "eval", "evals", "metric", "metrics"} or (not strict_status_q and (q in k.lower() or q in hay)):
            matches["evals"].append(v)

    for h in hyps:
        hay = json.dumps(h, ensure_ascii=False).lower()
        status = str(h.get("status", "")).lower()
        if (
            q in {"all", "hyp", "hyps", "hypothesis", "hypotheses"}
            or (q in {"best", "champion"} and status == "champion")
            or (not strict_status_q and (q in str(h.get("id", "")).lower() or q in hay))
        ):
            h_runs = [r["run_id"] for r in runs if r.get("hyp_id") == h.get("id") and r.get("status") != "archived"]
            matches["hypotheses"].append({**h, "runs": h_runs})

    blocked = {_resolve_project_path(root, item["path"]): item for item in truth.get("quarantine", []) if item.get("path")}
    related = set()
    if blocked:
        for d in matches["datasets"]:
            for key in ("path", "prep_script"):
                if d.get(key):
                    path = _resolve_project_path(root, d[key])
                    related.update((path, *path.parents))
    for path, item in blocked.items():
        if path in related or q in {"all", "quarantine"} or (not strict_status_q and q in json.dumps(item, ensure_ascii=False).lower()):
            matches["quarantine_warnings"].append(item)

    # Search only the small research index and explicitly linked study notes, never artifacts or raw logs.
    evidence = []
    keyword = not strict_status_q and q not in {
        "all", "dataset", "datasets", "data", "method", "methods", "eval", "evals", "metric",
        "metrics", "hyp", "hyps", "hypothesis", "hypotheses", "quarantine",
    }
    if keyword:
        # Give each source and lesson kind a turn before a long series fills the preview.
        groups: dict[str, list[dict[str, Any]]] = {}

        def hit(source: str, text: str, track: str = "", group: str = "track") -> None:
            if q in f"{source} {track} {text}".lower():
                item: dict[str, Any] = dict(source=source, track=track, text=text)
                if group == "archive":
                    item["archived"] = True
                groups.setdefault(group, []).append(item)

        notes = {_cns_dir(root) / HARNESS_NOTES_FILE: ""}
        for name, info in truth.get("tracks", {}).items():
            study = info.get("study", "")
            hit("track", f"{info.get('note', '')} {study}".strip(), name)
            for choice in info.get("choices", []):
                hit("choice", choice, name)
            path = _resolve_project_path(root, study)
            if study and _is_relative_to(path, root) and path.suffix.lower() == ".md":
                notes[path] = name
        indexed = set()
        for path, number, line in _knowledge_lines(root):
            indexed.add(path)
            if q in line.lower():
                group = "current" if path.name == KNOWLEDGE_FILE else "archive"
                hit(f"{CNS_DIRNAME}/{path.name}:{number}", line.strip(), notes.get(path, ""), group)
        for path, name in notes.items():
            if path not in indexed and path.is_file():
                with path.open(encoding="utf-8", errors="replace") as fh:
                    for i, line in enumerate(fh, 1):
                        if q in line.lower():
                            hit(f"{_rel_or_abs(path, root)}:{i}", line.strip(), name, "study" if name else "harness")
        for i in range(len(lessons), 0, -1):
            lesson = lessons[i - 1]
            refs = " ".join(filter(None, [lesson.get("hyp_id"), *lesson.get("evidence", [])]))
            hit(f".cns/ledger/lessons.jsonl:{i}", f"{lesson['kind']} {lesson['summary']} {refs}",
                lesson["track"], lesson["kind"])
        for r in reversed(runs):
            fields = ("hyp_id", "method_id", "data_id", "tier", "verdict", "notes")
            hit(r["run_id"], f"recorded={r.get('status')} " + " ".join(str(r[k]) for k in fields if r.get(k)), r["track"], "run")
        evidence = [item for row in zip_longest(*groups.values()) for item in row if item is not None]
    for group in ("datasets", "methods", "evals", "hypotheses"):
        matches[group].sort(key=lambda entry: entry["id"].lower() != q)
    matches["evidence"] = evidence
    if q == "best":
        matches["choices"] = {n: v["choices"] for n, v in truth.get("tracks", {}).items() if v.get("choices")}
        matches["paused"] = {n: v["paused"] for n, v in truth.get("tracks", {}).items() if v.get("paused")}

    if args.json:
        print(json.dumps(matches, indent=2, ensure_ascii=False))
        return 0

    for key in ("datasets", "methods", "evals", "hypotheses"):
        if len(matches[key]) > 6:
            print(f"{len(matches[key])} {key} matched. Showing six, use --json for all.")
            matches[key] = matches[key][:6]
    found_any = False
    if matches["datasets"]:
        found_any = True
        print("Datasets (.cns/TRUTH_MAP.json → datasets):")
        for d in matches["datasets"]:
            print(f"  - {d['id']}: {d['path']}" + (f" | prep={d['prep_script']}" if d.get("prep_script") else ""))
    if matches["methods"]:
        found_any = True
        print("Methods:")
        for m in matches["methods"]:
            tag = "[DO NOT USE - " + m["status"].upper() + "]" if m.get("status") in {"killed", "superseded"} else f"[{m.get('status', 'active')}]"
            print(f"  - {m['id']} {tag}: " + _brief(f"cmd=`{m.get('cmd', '')}` files={m.get('files', [])}"))
    if matches["evals"]:
        found_any = True
        print("Evals (canonical):")
        for e in matches["evals"]:
            print(f"  - {e['id']}: " + _brief(f"cmd=`{e.get('cmd', '')}` files={e.get('files', [])}"))
    if matches["hypotheses"]:
        found_any = True
        print("Hypotheses:")
        for h in matches["hypotheses"]:
            ids = h["runs"]
            recent = f"{len(ids)} runs, latest {ids[-1]}" if len(ids) > 4 else f"runs={ids}"
            print(f"  - {h['id']} [{h['track']}] [{h.get('status')}/{h.get('verdict', 'pending')}]: {_brief(h.get('title') or '')} ({recent})")
    if matches["quarantine_warnings"]:
        found_any = True
        print("QUARANTINED / DO NOT USE:")
        for w in matches["quarantine_warnings"]:
            print(f"  - [QUARANTINE] {w['path']} (reason: {w.get('reason', '')})")
    if evidence:
        found_any = True
        print(f"Evidence ({len(evidence)} matches, use --json for full text):")
        for item in evidence[:12]:
            label = f"[{item['track']}] " if item["track"] else ""
            if item.get("archived"):
                label += "[archive] "
            start = max(0, item["text"].lower().find(q) - 70)
            limit = 500 if item["source"].startswith(f"{CNS_DIRNAME}/{KNOWLEDGE_FILE}:") else 200
            if len(item["text"]) <= limit:
                start = 0
            excerpt = ("…" if start else "") + item["text"][start:start + limit]
            if start + limit < len(item["text"]):
                excerpt += "…"
            print(f"  - {label}{item['source']} · {excerpt}")
    for name, choices in matches.get("choices", {}).items():
        found_any = True
        labels = _record_labels(root)
        pause = matches["paused"].get(name)
        print(f"{labels['choices']} [{name}]" + (f" · {labels['paused']} · {pause}" if pause else ""))
        for choice in choices:
            print(f"  - {choice}")
    if not found_any:
        print(f"No canonical truth match for '{args.query}'. Check TRUTH_MAP.json or register it first.")
    return 0


def cmd_hyp(args: argparse.Namespace) -> int:
    root = _resolve_root(args.root)
    with _workspace_lock(root):
        truth = _load_truth(root)
        lp = _ledger_path(root, HYPOTHESES_LEDGER)
        hyps = _read_jsonl(lp)
        runs = _read_jsonl(_ledger_path(root, RUNS_LEDGER))
        runs_by_hyp: dict[str, list[dict[str, Any]]] = {}
        for r in runs:
            if r.get("status") != "archived" and r.get("hyp_id"):
                runs_by_hyp.setdefault(r["hyp_id"], []).append(r)
        max_losses = int(truth.get("policy", {}).get("max_custom_losses", DEFAULT_MAX_CUSTOM_LOSSES))

        if args.hyp_cmd == "add":
            hid = args.id.strip() if args.id else _next_hyp_id(hyps)
            if any(h.get("id") == hid for h in hyps):
                print(f"ERROR: Hypothesis ID '{hid}' already exists.", file=sys.stderr)
                return 1
            parents_list = list(dict.fromkeys(p.strip() for p in (args.parent or "baseline").split(",") if p.strip())) or ["baseline"]
            primary_parent = parents_list[0]
            # Track selection is local to the hypothesis, never a mutable workspace switch.
            by_parent = {h["id"]: h.get("track", "main") for h in hyps}
            by_parent.update(_track_index(truth))
            inherited = {by_parent.get(p, "main") for p in parents_list}
            track = inherited.pop() if len(inherited) == 1 else "main"
            if args.track is not None:
                track = _track_name(args.track)
            over_patched, op_reasons, inferred_total = _compute_over_patched_for_node(
                hyps,
                runs_by_hyp,
                parent_id=primary_parent,
                delta_modules=args.delta_modules,
                delta_losses=args.delta_losses,
                total_losses=args.total_losses,
                max_losses=max_losses,
                kind=args.kind,
            )
            clarity_warnings = _check_clarity_warnings(args.title, args.plain)

            entry = {
                "id": hid,
                "created_at": _utc_now(),
                "updated_at": _utc_now(),
                "title": args.title.strip(),
                "track": track,
                "phase": (args.phase or truth.get("project", {}).get("current_phase") or "").strip(),
                "kind": args.kind,
                "parent": primary_parent,
                "parents": parents_list,
                "limitation": args.limitation.strip(),
                "plain_pitch": args.plain.strip(),
                "complexity": {
                    "delta_modules": args.delta_modules,
                    "delta_losses": args.delta_losses,
                    "total_losses": inferred_total,
                },
                "mechanism_prediction": args.prediction.strip(),
                "falsify_criterion": args.falsify.strip(),
                "status": "active",
                "verdict": "pending",
                "over_patched": over_patched,
                "over_patched_reasons": op_reasons,
                "notes": [],
            }
            _append_jsonl(lp, entry)
            _sync_now_md(root, truth)

            if args.json:
                print(json.dumps({"hypothesis": entry, "clarity_warnings": clarity_warnings}, indent=2, ensure_ascii=False))
            else:
                p_label = ",".join(entry["parents"])
                print(f"Added hypothesis {hid}: {entry['title']} (track={track}, kind={entry['kind']}, parent={p_label})")
                for w in clarity_warnings:
                    print(f"  [CLARITY WARNING] {w}")
                if over_patched:
                    print(f"  [OVER-PATCHED CIRCUIT BREAKER] {'; '.join(op_reasons)}.")
                    print("  Action required: perform subtraction (Minimal Core) or clean-slate pivot instead of stacking another tweak.")
            return 0

        if args.hyp_cmd == "update":
            target = next((h for h in hyps if h.get("id") == args.id), None)
            if target is None:
                print(f"ERROR: Hypothesis '{args.id}' not found.", file=sys.stderr)
                return 1
            if args.status:
                if args.status == "champion":
                    _check_champion(truth, runs_by_hyp.get(args.id, []))
                    for other in hyps:
                        if other.get("id") != args.id and other.get("status") == "champion":
                            other["status"] = "superseded"
                            other["updated_at"] = _utc_now()
                target["status"] = args.status
            if args.verdict:
                target["verdict"] = args.verdict
            if args.total_losses is not None:
                target.setdefault("complexity", {})["total_losses"] = args.total_losses
            if args.note:
                target.setdefault("notes", []).append({"at": _utc_now(), "text": args.note})
            target["updated_at"] = _utc_now()
            _refresh_all_over_patched(root, truth, hyps)
            _write_jsonl(lp, hyps)
            _sync_now_md(root, truth)
            print(f"Updated {args.id}: status={target['status']}, verdict={target['verdict']}")
            return 0

    raise ValueError(f"Unknown hyp subcommand: {args.hyp_cmd}")


def _finalize_run_record(
    root: Path,
    truth: dict[str, Any],
    *,
    run_id: str,
    run_dir: Path,
    hyp_id: str,
    method_id: str,
    data_id: str,
    tier: str,
    verdict: str,
    cmd_str: str,
    exit_code: int | None,
    duration_sec: float | None,
    metrics: dict[str, Any],
    wandb_url: str,
    notes: str,
    log_rel: str,
    allow_dirty_eval: bool,
    eval_binding: dict[str, str],
    status: str = "active",
    pid: int | None = None,
    gpus: str = "",
    attached: list[str] | None = None,
    git_snapshot: tuple[dict[str, Any], str] | None = None,
    code_root: Path | None = None,
) -> dict[str, Any]:
    git_root = code_root or root
    git_meta, patch_text = git_snapshot if git_snapshot is not None else _git_info(git_root)
    patch_rel = ""
    if patch_text:
        patch_path = run_dir / "code.patch"
        _atomic_write_text(patch_path, patch_text)
        patch_rel = _rel_or_abs(patch_path, root)

    git_ref = _pin_git_ref(git_root, run_id, git_meta.get("commit")) if git_meta.get("available") else ""

    clean_metrics = {str(k): _sanitize_metric_value(v) for k, v in metrics.items()}
    metrics_path = run_dir / "metrics.json"
    _write_json(metrics_path, clean_metrics)
    env_fp = _env_fingerprint()
    env_fp["env_cmd"] = truth.get("project", {}).get("env_cmd") or DEFAULT_ENV_CMD
    all_hyps = _read_jsonl(_ledger_path(root, HYPOTHESES_LEDGER))
    track = next((h.get("track", "main") for h in all_hyps if h["id"] == hyp_id), "main")

    track = _track_index(truth).get(hyp_id, track)
    binding = dict(eval_binding)
    if truth.get("datasets") and not data_id:
        binding["data_source"] = "unbound"

    manifest = {
        "run_id": run_id,
        "track": track,
        "recorded_at": _utc_now(),
        "hyp_id": hyp_id,
        "method_id": method_id,
        "data_id": data_id,
        "tier": tier,
        "verdict": verdict,
        "status": status,
        "pid": pid,
        "process_start": _process_start(pid),
        "gpus": gpus,
        "host": env_fp["host"],
        "command": cmd_str,
        "exit_code": exit_code,
        "duration_sec": round(duration_sec, 3) if duration_sec is not None else None,
        "git": git_meta,
        "git_ref": git_ref,
        "snapshot_evicted": False,
        "code_patch": patch_rel,
        "attached_files": attached or [],
        "env": env_fp,
        "eval_hash": _combined_eval_hash(truth),
        **binding,
        "dirty_eval_override": allow_dirty_eval,
        "wandb_url": wandb_url,
        "metrics": clean_metrics,
        "metrics_file": _rel_or_abs(metrics_path, root),
        "log_path": log_rel,
        "notes": notes,
    }
    _write_json(run_dir / "manifest.json", manifest)

    ledger_row = {
        "run_id": run_id,
        "track": track,
        "recorded_at": manifest["recorded_at"],
        "hyp_id": hyp_id,
        "method_id": method_id,
        "data_id": data_id,
        "tier": tier,
        "verdict": verdict,
        "status": status,
        "pid": pid,
        "process_start": manifest["process_start"],
        "gpus": gpus,
        "host": env_fp["host"],
        "exit_code": exit_code,
        "duration_sec": manifest["duration_sec"],
        "git_commit": git_meta.get("commit"),
        "git_dirty": git_meta.get("dirty"),
        "git_ref": git_ref,
        "snapshot_evicted": False,
        "eval_hash": manifest["eval_hash"],
        **binding,
        "dirty_eval_override": allow_dirty_eval,
        "wandb_url": wandb_url,
        "metrics": clean_metrics,
        "log_path": log_rel,
        "notes": notes,
    }
    rlp = _ledger_path(root, RUNS_LEDGER)
    _append_jsonl(rlp, ledger_row)

    # Enforce bounded active snapshot pool (default 20), evicting worst-performing runs first (never self-evict brand-new run)
    if git_ref:
        all_runs = _read_jsonl(rlp)
        evicted = _enforce_snapshot_pool_cap(root, git_root, truth, all_hyps, all_runs, protect_run_id=run_id)
        if evicted:
            _write_jsonl(rlp, all_runs)
            if run_id in evicted:
                manifest["snapshot_evicted"] = True

    _sync_now_md(root, truth)
    return manifest


def cmd_start(args: argparse.Namespace) -> int:
    """Lock code snapshot & run_id at launch time for async/tmux/multi-GPU runs (worktree-aware)."""
    cns_root, code_root = _resolve_workspace(args.root)
    attach_list = list(args.attach or [])
    _validate_attach_paths(code_root, attach_list)
    cmd_tokens = shlex.split(args.cmd) if args.cmd else None
    log_rel = _rel_or_abs(_resolve_project_path(code_root, args.log), cns_root) if args.log else ""

    with _workspace_lock(cns_root):
        truth = _load_truth(cns_root)
        guard_errors = _validate_run_references(
            cns_root,
            truth,
            launching=True,
            code_root=code_root,
            hyp_id=args.hyp,
            method_id=args.method,
            data_id=args.data,
            cmd_parts=cmd_tokens,
            allow_superseded=args.allow_superseded,
            allow_dirty_eval=args.allow_dirty_eval,
        )
        if guard_errors:
            for e in guard_errors:
                print(f"BLOCKED: {e}", file=sys.stderr)
            return 1
        eval_binding = _eval_binding(truth, args.eval, args.data, args.tier)
        launch_git = _git_info(code_root)
        run_id, run_dir = _allocate_run_id_and_dir(cns_root)
        attached = _attach_files_to_run(cns_root, run_dir, attach_list, source_root=code_root)
        manifest = _finalize_run_record(
            cns_root,
            truth,
            run_id=run_id,
            run_dir=run_dir,
            hyp_id=args.hyp or "",
            method_id=args.method or "",
            data_id=args.data or "",
            tier=args.tier,
            verdict="pending",
            cmd_str=args.cmd or "",
            exit_code=None,
            duration_sec=None,
            metrics={},
            wandb_url=args.wandb_url or "",
            notes=args.notes or "",
            log_rel=log_rel,
            allow_dirty_eval=args.allow_dirty_eval,
            status="running",
            pid=args.pid,
            gpus=args.gpu or "",
            attached=attached,
            eval_binding=eval_binding,
            git_snapshot=launch_git,
            code_root=code_root,
        )
    if args.json:
        print(json.dumps(manifest, indent=2, ensure_ascii=False))
    else:
        print(
            f"Started async run {manifest['run_id']} (status=running, gpu={args.gpu or '-'}, pid={args.pid or '-'}) "
            f"code snapshot locked. Finalize later via 'cns_lab.py verdict {manifest['run_id']} --verdict ... --metric ...'."
        )
    return 0


def _merge_metrics(logged: dict[str, Any], file_metrics: dict[str, Any], explicit: dict[str, Any]) -> dict[str, Any]:
    merged = dict(logged)
    for source, values in (("metrics JSON", file_metrics), ("--metric", explicit)):
        for key, value in values.items():
            if key in merged and merged[key] != value:
                print(f"Warning: conflicting metric {key!r}. Using {source} value {value!r} over {merged[key]!r}.", file=sys.stderr)
            merged[key] = value
    return merged


def _metrics_stamp(path: Path) -> tuple[int, int, int] | None:
    try:
        st = path.stat()
        return st.st_ino, st.st_size, st.st_mtime_ns
    except FileNotFoundError:
        return None


def _load_metrics_json_file(root: Path, raw_path: str) -> dict[str, Any]:
    mp = _resolve_project_path(root, raw_path)
    if not mp.is_file():
        raise FileNotFoundError(f"--metrics-json file not found: {raw_path}")
    obj = _read_json(mp)
    if not isinstance(obj, dict):
        raise ValueError(f"--metrics-json must contain a JSON object (got {type(obj).__name__}): {raw_path}")
    return {str(k): _sanitize_metric_value(v) for k, v in obj.items()}


def _kill_process_tree(proc: subprocess.Popen[str]) -> None:
    try:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
                check=False,
            )
        else:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


def _split_leading_env_vars(cmd_parts: list[str]) -> tuple[dict[str, str], list[str]]:
    env_overrides: dict[str, str] = {}
    idx = 0
    while idx < len(cmd_parts) and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", cmd_parts[idx]):
        k, v = cmd_parts[idx].split("=", 1)
        env_overrides[k] = v
        idx += 1
    return env_overrides, cmd_parts[idx:]


def _finish_wrapped(root: Path, code_root: Path, run_id: str, metrics: dict[str, Any],
                    verdict: str, exit_code: int, elapsed: float, notes: str) -> dict[str, Any]:
    """Finish the launch row in place. Concurrent launches and protocol changes must survive."""
    with _workspace_lock(root):
        truth = _load_truth(root)
        ledger = _ledger_path(root, RUNS_LEDGER)
        runs = _read_jsonl(ledger)
        row = next(r for r in runs if r["run_id"] == run_id)
        if row["status"] != "running":
            raise ValueError(f"{run_id} already finalized in another session. Check its log before updating.")
        folder = _cns_dir(root) / RUNS_DIR / run_id
        manifest = _read_json(folder / "manifest.json")
        clean = {str(k): _sanitize_metric_value(v) for k, v in metrics.items()}
        row.update(status="active", verdict=verdict, exit_code=exit_code, metrics=clean,
                   duration_sec=round(elapsed, 3), updated_at=_utc_now(),
                   notes=" ".join(filter(None, [row.get("notes"), notes])))
        manifest.update({k: v for k, v in row.items() if k in manifest}, updated_at=row["updated_at"])
        _write_json(folder / "metrics.json", clean)
        _write_json(folder / "manifest.json", manifest)
        hyps = _read_jsonl(_ledger_path(root, HYPOTHESES_LEDGER))
        _enforce_snapshot_pool_cap(root, code_root, truth, hyps, runs, protect_run_id=run_id)
        _write_jsonl(ledger, runs)
        _sync_now_md(root, truth)
        return manifest


def cmd_run(args: argparse.Namespace) -> int:
    cns_root, code_root = _resolve_workspace(args.root)
    explicit = _parse_kv_metrics(args.metric)
    raw_cmd = list(args.cmd)
    if raw_cmd and raw_cmd[0] == "--":
        raw_cmd = raw_cmd[1:]
    env_overrides, cmd_parts = _split_leading_env_vars(raw_cmd)
    if not cmd_parts:
        print("ERROR: Missing command after '--'.", file=sys.stderr)
        return 1

    attach_list = list(args.attach or [])
    _validate_attach_paths(code_root, attach_list)

    with _workspace_lock(cns_root):
        truth = _load_truth(cns_root)
        guard_errors = _validate_run_references(
            cns_root,
            truth,
            launching=True,
            code_root=code_root,
            hyp_id=args.hyp,
            method_id=args.method,
            data_id=args.data,
            cmd_parts=cmd_parts,
            allow_superseded=args.allow_superseded,
            allow_dirty_eval=args.allow_dirty_eval,
        )
        if guard_errors:
            for e in guard_errors:
                print(f"BLOCKED: {e}", file=sys.stderr)
            return 1
        eval_binding = _eval_binding(truth, args.eval, args.data, args.tier)
        launch_git = _git_info(code_root)
        run_id, run_dir = _allocate_run_id_and_dir(cns_root)
        attached = _attach_files_to_run(cns_root, run_dir, attach_list, source_root=code_root)
        log_path = run_dir / "stdout.log"
        _finalize_run_record(
            cns_root, truth, run_id=run_id, run_dir=run_dir, hyp_id=args.hyp or "",
            method_id=args.method or "", data_id=args.data or "", tier=args.tier,
            verdict="pending", cmd_str=shlex.join(raw_cmd), exit_code=None, duration_sec=None,
            metrics={}, wandb_url=args.wandb_url or "", notes=args.notes or "",
            log_rel=_rel_or_abs(log_path, cns_root), allow_dirty_eval=args.allow_dirty_eval,
            status="running", pid=os.getpid(), gpus=args.gpu or "", attached=attached,
            eval_binding=eval_binding,
            git_snapshot=launch_git, code_root=code_root,
        )

    child_env = os.environ.copy()
    child_env.update(env_overrides)
    if args.gpu and re.fullmatch(r"\d+(?:,\d+)*", args.gpu.strip()) and "CUDA_VISIBLE_DEVICES" not in env_overrides:
        child_env["CUDA_VISIBLE_DEVICES"] = args.gpu.strip()

    extracted_metrics: dict[str, Any] = {}
    tail_buffer: list[str] = []
    interrupted = False
    timed_out = False
    start = time.monotonic()
    returncode = 1

    popen_kw: dict[str, Any] = {
        "cwd": str(code_root),
        "env": child_env,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.STDOUT,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
        "bufsize": 1,
    }
    if os.name == "nt":
        popen_kw["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    else:
        popen_kw["start_new_session"] = True

    with log_path.open("w", encoding="utf-8", errors="replace", buffering=1, newline="\n") as log_fh:
        try:
            mp = _resolve_project_path(code_root, args.metrics_json) if args.metrics_json else None
            before = _metrics_stamp(mp) if mp else None
            proc = subprocess.Popen(cmd_parts, **popen_kw)
        except OSError as exc:
            log_fh.write(f"[CNS_LAB] Launch failed: {exc}\n")
            _finish_wrapped(cns_root, code_root, run_id, {}, "pending", 1, 0, "[launch failed]")
            raise
        timer: threading.Timer | None = None
        if args.timeout and args.timeout > 0:

            def _on_timeout() -> None:
                nonlocal timed_out
                timed_out = True
                _kill_process_tree(proc)

            timer = threading.Timer(float(args.timeout), _on_timeout)
            timer.daemon = True
            timer.start()

        # The child runs in its own session. Forward termination only to that group,
        # respecting nohup and any handler owned by the caller.
        handlers = {}
        def forward(signum: int, frame: Any) -> None:
            nonlocal interrupted
            interrupted = True
            try:
                os.killpg(proc.pid, signum)
            except ProcessLookupError:
                pass

        try:
            if os.name == "posix" and threading.current_thread() is threading.main_thread():
                for sig in (signal.SIGTERM, signal.SIGHUP):
                    if signal.getsignal(sig) == signal.SIG_DFL:
                        handlers[sig] = signal.signal(sig, forward)
            assert proc.stdout is not None
            for line in proc.stdout:
                log_fh.write(line)
                tail_buffer.append(line)
                if len(tail_buffer) > 40:
                    del tail_buffer[0]
                if args.stream and not args.json:
                    sys.stdout.write(line)
                    sys.stdout.flush()
                if "CNS_METRIC:" in line:
                    extracted_metrics.update(_extract_metrics_from_log(line))
            returncode = proc.wait()
        except KeyboardInterrupt:
            interrupted = True
            _kill_process_tree(proc)
            returncode = proc.wait()
            log_fh.write("\n[CNS_LAB] Run interrupted by KeyboardInterrupt.\n")
        finally:
            for sig, previous in handlers.items():
                signal.signal(sig, previous)
            if timer is not None:
                timer.cancel()
        if timed_out:
            log_fh.write(f"\n[CNS_LAB] Run terminated after timeout ({args.timeout}s).\n")
    elapsed = time.monotonic() - start

    file_metrics = {}
    missing_metrics_warn = ""
    if mp:
        try:
            if before is not None and before == _metrics_stamp(mp):
                missing_metrics_warn = f"[WARN: ignored stale metrics file '{args.metrics_json}' unchanged since launch]"
            elif mp.is_file():
                file_metrics = _load_metrics_json_file(code_root, args.metrics_json)
            elif returncode == 0 and not interrupted and not timed_out:
                missing_metrics_warn = f"[WARN: missing --metrics-json '{args.metrics_json}']"
        except (ValueError, OSError) as exc:
            missing_metrics_warn = f"[WARN: invalid --metrics-json: {exc}]"
        if missing_metrics_warn:
            print(f"{missing_metrics_warn} Backfill via 'cns_lab.py verdict'.", file=sys.stderr)
    metrics = _merge_metrics(extracted_metrics, file_metrics, explicit)

    # An execution failure does not settle the hypothesis, even if a verdict was requested.
    verdict = "pending" if returncode != 0 or interrupted or timed_out else args.verdict
    notes = ""
    if interrupted:
        notes = (notes + " [interrupted]").strip()
    if timed_out:
        notes = (notes + f" [TIMEOUT:{args.timeout}s]").strip()
    if missing_metrics_warn:
        notes = (notes + " " + missing_metrics_warn).strip()

    manifest = _finish_wrapped(cns_root, code_root, run_id, metrics, verdict,
                               124 if timed_out else returncode, elapsed, notes)

    if args.json:
        print(json.dumps(manifest, indent=2, ensure_ascii=False))
    else:
        status_tag = "TIMEOUT" if timed_out else ("INTERRUPTED" if interrupted else f"exit={returncode}")
        print(
            f"Recorded {manifest['run_id']} ({status_tag}, {_fmt_duration(elapsed)}, tier={args.tier}, verdict={verdict}) "
            f"metrics={metrics} log={manifest['log_path']}"
        )
        if (returncode != 0 or timed_out) and tail_buffer and not args.stream:
            print("--- Last lines of stdout.log (crash/timeout tail) ---")
            sys.stdout.write("".join(tail_buffer))
    if interrupted:
        return 130
    if timed_out:
        return 124
    return 0 if returncode == 0 else returncode


def cmd_record(args: argparse.Namespace) -> int:
    if args.verdict == "good" and args.exit_code not in (None, 0):
        raise ValueError("Cannot record a failed execution as good.")
    cns_root, code_root = _resolve_workspace(args.root)
    attach_list = list(args.attach or [])
    _validate_attach_paths(code_root, attach_list)
    cmd_tokens = shlex.split(args.cmd) if args.cmd else None
    logged = {}
    file_metrics = _load_metrics_json_file(code_root, args.metrics_json) if args.metrics_json else {}
    log_rel = ""
    if args.log:
        lp = _resolve_project_path(code_root, args.log)
        if not lp.is_file():
            print(f"ERROR: --log file not found: {args.log}", file=sys.stderr)
            return 1
        logged = _extract_metrics_from_log(lp.read_text(encoding="utf-8", errors="replace"))
        log_rel = _rel_or_abs(lp, cns_root)
    metrics = _merge_metrics(logged, file_metrics, _parse_kv_metrics(args.metric))

    with _workspace_lock(cns_root):
        truth = _load_truth(cns_root)
        guard_errors = _validate_run_references(
            cns_root,
            truth,
            code_root=code_root,
            hyp_id=args.hyp,
            method_id=args.method,
            data_id=args.data,
            cmd_parts=cmd_tokens,
            allow_superseded=args.allow_superseded,
            allow_dirty_eval=args.allow_dirty_eval,
        )
        if guard_errors:
            for e in guard_errors:
                print(f"BLOCKED: {e}", file=sys.stderr)
            return 1
        eval_binding = _eval_binding(truth, args.eval, args.data, args.tier)
        launch_git = _git_info(code_root)
        run_id, run_dir = _allocate_run_id_and_dir(cns_root)
        attached = _attach_files_to_run(cns_root, run_dir, attach_list, source_root=code_root)
        manifest = _finalize_run_record(
            cns_root,
            truth,
            run_id=run_id,
            run_dir=run_dir,
            hyp_id=args.hyp or "",
            method_id=args.method or "",
            data_id=args.data or "",
            tier=args.tier,
            verdict=args.verdict,
            cmd_str=args.cmd or "",
            exit_code=args.exit_code,
            duration_sec=args.duration,
            metrics=metrics,
            wandb_url=args.wandb_url or "",
            notes=args.notes or "",
            log_rel=log_rel,
            allow_dirty_eval=args.allow_dirty_eval,
            gpus=args.gpu or "",
            attached=attached,
            eval_binding=eval_binding,
            git_snapshot=launch_git,
            code_root=code_root,
        )
    if args.json:
        print(json.dumps(manifest, indent=2, ensure_ascii=False))
    else:
        print(f"Recorded external run {manifest['run_id']} (tier={args.tier}, verdict={args.verdict}) metrics={metrics}")
    return 0


def _parse_iso_utc(ts: str) -> float | None:
    if not ts:
        return None
    try:
        return dt.datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc).timestamp()
    except ValueError:
        return None


def cmd_verdict(args: argparse.Namespace) -> int:
    cns_root, code_root = _resolve_workspace(args.root)
    run_id = args.run_id or args.pos_run_id
    if not run_id:
        print("ERROR: Provide a run_id (positional or --run-id).", file=sys.stderr)
        return 1

    file_metrics = _load_metrics_json_file(code_root, args.metrics_json) if args.metrics_json else {}
    explicit = _parse_kv_metrics(args.metric)
    importing = bool(file_metrics or explicit)
    log_rel = None
    if args.log:
        lp_log = _resolve_project_path(code_root, args.log)
        if not lp_log.is_file():
            print(f"ERROR: --log file not found: {args.log}", file=sys.stderr)
            return 1
        log_rel = _rel_or_abs(lp_log, cns_root)

    with _workspace_lock(cns_root):
        truth = _load_truth(cns_root)
        lp = _ledger_path(cns_root, RUNS_LEDGER)
        runs = _read_jsonl(lp)
        target = next((r for r in runs if r.get("run_id") == run_id), None)
        if target is None:
            print(f"ERROR: Run '{run_id}' not found in runs.jsonl.", file=sys.stderr)
            return 1
        rdir = _cns_dir(cns_root) / RUNS_DIR / run_id
        mpath = rdir / "manifest.json"
        met_path = rdir / "metrics.json"
        manifest = _read_json(mpath) if mpath.is_file() else None
        was_running = target.get("status") == "running"

        # Decide before reading the saved log. Interim metrics cannot turn a note into a final verdict.
        finalizing = was_running and args.status != "running" and (
            args.status is not None or args.verdict is not None or args.exit_code is not None
        )
        if args.tier:
            _check_tier(truth, args.tier, target.get("split", ""))
        if was_running and (finalizing or importing) and _local_pid_running(target):
            raise ValueError(f"{run_id} is still running locally. Check its exit before finalizing or importing metrics.")
        if (args.verdict or target.get("verdict")) == "good":
            if (target.get("exit_code") not in (None, 0) or args.exit_code not in (None, 0)
                    or args.status == "running" or (target.get("exit_code") is None and _local_pid_running(target))):
                raise ValueError("Cannot grade a failed or still-running execution good.")
        if was_running and importing and not finalizing:
            raise ValueError("To import final metrics, include --exit-code, --verdict or a terminal --status.")
        logged = {}
        if (finalizing or not was_running) and (args.log or (was_running and target.get("log_path"))):
            cand_lp = lp_log if args.log else _resolve_project_path(cns_root, target["log_path"])
            if cand_lp.is_file():
                logged = _extract_metrics_from_log(cand_lp.read_text(encoding="utf-8", errors="replace"))
        new_metrics = _merge_metrics(logged, file_metrics, explicit)

        if new_metrics:
            existing_metrics = target.get("metrics") or {}
            if existing_metrics and not was_running and not args.update_metrics:
                print(
                    f"BLOCKED: Run '{run_id}' already has finalized metrics. Pass --update-metrics only to explicitly append/correct them.",
                    file=sys.stderr,
                )
                return 1
            merged_metrics = {**existing_metrics, **{str(k): _sanitize_metric_value(v) for k, v in new_metrics.items()}}
            _write_json(met_path, merged_metrics)
            target["metrics"] = merged_metrics
            if manifest is not None:
                manifest["metrics"] = merged_metrics

        if log_rel is not None:
            target["log_path"] = log_rel
            if manifest is not None:
                manifest["log_path"] = log_rel
        if args.exit_code is not None:
            target["exit_code"] = args.exit_code
            if manifest is not None:
                manifest["exit_code"] = args.exit_code

        # Auto-estimate duration_sec when finalizing a running async job if --duration was omitted
        if args.duration is not None:
            target["duration_sec"] = round(args.duration, 3)
            if manifest is not None:
                manifest["duration_sec"] = target["duration_sec"]
        elif finalizing and target.get("duration_sec") is None:
            start_ts = _parse_iso_utc(str(target.get("recorded_at") or ""))
            if start_ts is not None:
                end_ts = time.time()
                active_log = _resolve_project_path(cns_root, target["log_path"]) if target.get("log_path") else None
                if active_log and active_log.is_file():
                    try:
                        mt = active_log.stat().st_mtime
                        if mt >= start_ts:
                            end_ts = mt
                    except OSError:
                        pass
                est = max(0.1, round(end_ts - start_ts, 3))
                target["duration_sec"] = est
                if manifest is not None:
                    manifest["duration_sec"] = est
                    manifest["duration_estimated"] = True

        if args.verdict:
            target["verdict"] = args.verdict
            if manifest is not None:
                manifest["verdict"] = args.verdict
        if args.status:
            target["status"] = args.status
            if manifest is not None:
                manifest["status"] = args.status
        elif finalizing:
            # Finalizing a running async job transitions it cleanly to active
            target["status"] = "active"
            if manifest is not None:
                manifest["status"] = "active"
        if args.tier:
            target["tier"] = args.tier
            if manifest is not None:
                manifest["tier"] = args.tier
        if args.wandb_url is not None:
            target["wandb_url"] = args.wandb_url
            if manifest is not None:
                manifest["wandb_url"] = args.wandb_url
        if args.notes:
            prev = target.get("notes") or ""
            merged = f"{prev}; {args.notes}" if prev else args.notes
            target["notes"] = merged
            if manifest is not None:
                manifest["notes"] = merged
        target["updated_at"] = _utc_now()
        if manifest is not None:
            manifest["updated_at"] = target["updated_at"]
            _write_json(mpath, manifest)

        hp = _ledger_path(cns_root, HYPOTHESES_LEDGER)
        hyps = _read_jsonl(hp)
        _enforce_snapshot_pool_cap(cns_root, code_root, truth, hyps, runs)
        _write_jsonl(lp, runs)
        if target.get("hyp_id") and hyps:
            _refresh_all_over_patched(cns_root, truth, hyps)
            _write_jsonl(hp, hyps)
        _sync_now_md(cns_root, truth)

    if args.json:
        print(json.dumps(target, indent=2, ensure_ascii=False))
    else:
        print(
            f"Updated {run_id}: status={target.get('status')}, tier={target.get('tier')}, "
            f"verdict={target.get('verdict')}, metrics={target.get('metrics')}"
        )
    return 0


def cmd_gc(args: argparse.Namespace) -> int:
    """Archive ephemeral files in scratch/ into _archive/scratch_<stamp>/ to prevent script pile-up."""
    root = _resolve_root(args.root)
    with nullcontext() if args.dry_run else _workspace_lock(root):
        truth = _load_truth(root)
        protected = _protected_paths(root, truth)
        scratch_files = [p for p in _count_scratch_files(root)
                         if p not in protected and protected.isdisjoint(p.parents)]
        if args.dry_run or not scratch_files:
            rels = [p.relative_to(root).as_posix() for p in scratch_files]
            if args.json:
                print(json.dumps({"archived_count": 0, "dry_run": args.dry_run, "moves": [], "would_archive": rels}, indent=2))
            elif args.dry_run:
                print(f"[DRY RUN] Would archive {len(rels)} file(s) from scratch/: {', '.join(rels)}")
            else:
                print("No eligible files in scratch/.")
            return 0
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
        archive_dir = root / "_archive" / f"scratch_{stamp}"
        moved: list[dict[str, str]] = []
        for src in scratch_files:
            rel_in_scratch = src.relative_to(root / "scratch")
            dst = archive_dir / rel_in_scratch
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(dst))
            moved.append({"from": _rel_or_abs(src, root), "to": _rel_or_abs(dst, root)})
        _write_json(archive_dir / "ARCHIVE_MAP.json", {"archived_at": _utc_now(), "kind": "scratch_gc", "moves": moved})
        # Only prune directories emptied by these moves. Leave pre-existing empty inputs intact.
        dirs = {p for f in scratch_files for p in f.parents if root / "scratch" in p.parents}
        for sub in sorted(dirs, reverse=True):
            with suppress(OSError):
                sub.rmdir()
        rg_status = _sync_rgignore(root, truth)
        _sync_now_md(root, truth)

    if args.json:
        print(json.dumps({"archived_count": len(moved), "archive_dir": _rel_or_abs(archive_dir, root), "rgignore": rg_status, "moves": moved}, indent=2))
    else:
        print(f"Archived {len(moved)} ephemeral file(s) from scratch/ -> {_rel_or_abs(archive_dir, root)} (.rgignore={rg_status})")
    return 0


def cmd_lesson(args: argparse.Namespace) -> int:
    root = _resolve_root(args.root)
    with _workspace_lock(root):
        truth = _load_truth(root)
        runs = _read_jsonl(_ledger_path(root, RUNS_LEDGER))
        known_runs = {r["run_id"] for r in runs}
        evidence = [e.strip() for e in (args.evidence or "").split(",") if e.strip()]
        unknown_ev = [e for e in evidence if e.startswith("R-") and e not in known_runs]
        item = {
            "at": _utc_now(),
            "kind": args.kind,
            "hyp_id": args.hyp or "",
            "evidence": evidence,
            "summary": args.summary.strip(),
        }
        _append_jsonl(_ledger_path(root, LESSONS_LEDGER), item)
        if args.kind == "harness":
            hn = _cns_dir(root) / HARNESS_NOTES_FILE
            ev = f" ({', '.join(evidence)})" if evidence else ""
            line = f"- [{_today_compact()}] {item['summary']}{ev}\n"
            if (hn.stat().st_size if hn.is_file() else 0) + len(line.encode()) <= INDEX_BYTES:
                with hn.open("a", encoding="utf-8", newline="\n") as fh:
                    fh.write(line)
            else:
                print("Harness lesson searchable via where. Index full.")
        _sync_now_md(root, truth)

    print(f"Logged lesson [{args.kind}]: {_brief(item['summary'])}")
    if unknown_ev:
        print(f"  [WARN] Evidence run_id(s) not found in runs.jsonl: {', '.join(unknown_ev)}")
    if args.kind != "harness":
        print("  Only for a changed answer, scope, evidence or exception, use knowledge --replace. Keep details in the study.")
    return 0


def cmd_lineage(args: argparse.Namespace) -> int:
    root = _resolve_root(args.root)
    truth = _load_truth(root)
    hyps, runs, lessons = _history(root, truth)
    kn_path = _cns_dir(root) / KNOWLEDGE_FILE
    detailed = args.full or args.json or args.all_lessons
    kn_text = kn_path.read_text(encoding="utf-8") if detailed and not (args.track or args.hyp) and kn_path.is_file() else ""
    if args.track:
        names = {"main", *truth.get("tracks", {}), *(r["track"] for r in hyps + runs)}
        if args.track not in names:
            raise ValueError(f"Unknown track '{args.track}'.")
        if not args.hyp:
            runs = [r for r in runs if r["track"] == args.track]
            lessons = [v for v in lessons if v["track"] == args.track]
            hyps = [h for h in hyps if h["track"] == args.track]
    if args.hyp:
        by_id = {h["id"]: h for h in hyps}
        if args.hyp not in by_id or (args.track and by_id[args.hyp]["track"] != args.track):
            raise ValueError(f"Unknown hypothesis '{args.hyp}' in this selection.")
        if not detailed:
            failed = [h for h in hyps if args.hyp in (h.get("parents") or [h.get("parent")])
                      and (h.get("status") == "killed" or h.get("verdict") == "bad")]
            if failed:
                print(f"Rejected direct variants ({len(failed)}). See where {args.hyp} for evidence.")
                for h in failed[-3:]:
                    why = h["notes"][-1]["text"] if h.get("notes") else h["title"]
                    print(_brief(f"- {h['id']} [{h['track']}] {why}", 160))
        # Trace parents even when they belong to a different study.
        queue, branch = deque([args.hyp]), set()
        while queue:
            hid = queue.popleft()
            if hid in by_id and hid not in branch:
                branch.add(hid)
                node = by_id[hid]
                queue.extend(node.get("parents") or [node.get("parent")])
        hyps = [h for h in hyps if h["id"] in branch]
        runs = [r for r in runs if r.get("hyp_id") in branch]
        refs = {r["run_id"] for r in runs}
        lessons = [v for v in lessons if v.get("hyp_id") in branch or refs.intersection(v["evidence"])]

    runs_by_hyp: dict[str, list[dict[str, Any]]] = {}
    for r in runs:
        if r.get("status") == "archived":
            continue
        runs_by_hyp.setdefault(r.get("hyp_id") or "unassigned", []).append(r)

    if not detailed:
        return _lineage_preview(truth, hyps, runs_by_hyp, lessons, args.hyp)
    progress = _progress(truth, runs)
    pinned_cnt = sum(1 for r in runs if r.get("git_ref") and not r.get("snapshot_evicted"))
    max_snaps = int(truth.get("policy", {}).get("max_active_snapshots", DEFAULT_MAX_ACTIVE_SNAPSHOTS))

    if args.json:
        print(
            json.dumps(
                {
                    "project": truth.get("project", {}),
                    **progress,
                    "active_snapshots": {"count": pinned_cnt, "max": max_snaps},
                    "hypotheses": hyps,
                    "runs_by_hyp": runs_by_hyp,
                    "lessons": lessons,
                    "knowledge_md": kn_text,
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0

    proj = truth.get("project", {})
    print(f"=== Evolution Lineage — {proj.get('name', root.name)} ===")
    if proj.get("thesis") or proj.get("goal"):
        print(f"North Star Thesis: {proj.get('thesis') or proj.get('goal')}")
    if proj.get("current_phase"):
        print(f"Current Phase Focus: {proj.get('current_phase')}")
    for line in _progress_lines(progress):
        print(line)
    if pinned_cnt > 0:
        print(f"Active Code Snapshot Pool: {pinned_cnt}/{max_snaps} (restore any via 'cns_lab.py restore <run_id>')")

    children: dict[str, list[dict[str, Any]]] = {}
    known_ids = {h["id"] for h in hyps}
    roots: list[dict[str, Any]] = []
    for h in hyps:
        parent = h.get("parent") or "baseline"
        if parent in known_ids:
            children.setdefault(parent, []).append(h)
        else:
            roots.append(h)

    visited_nodes: set[str] = set()

    def _print_node(node: dict[str, Any], prefix: str = "") -> None:
        hid = node["id"]
        if hid in visited_nodes:
            return
        visited_nodes.add(hid)
        c = node.get("complexity", {})
        op = " [OVER-PATCHED!]" if node.get("over_patched") else ""
        ph = f" phase={node['phase']}" if node.get("phase") else ""
        if node.get("track", "main") != "main":
            ph += f" track={node['track']}"
        extra_parents = [p for p in (node.get("parents") or [])[1:] if p and p != node.get("parent")]
        merged_tag = f" merged_from={extra_parents}" if extra_parents else ""
        compact_dead = (not args.full) and node.get("status") == "killed" and not children.get(hid)

        print(
            f"{prefix}- {hid} ({node.get('kind')}) [{node.get('status')}/{node.get('verdict', 'pending')}]{op} "
            f"{node.get('title')} | losses={c.get('total_losses')} (dL={c.get('delta_losses')}, dM={c.get('delta_modules')}){merged_tag}{ph}"
        )
        if compact_dead:
            last_note = (node.get("notes") or [{}])[-1].get("text", "")
            last_run = (runs_by_hyp.get(hid) or [{}])[-1]
            r_info = f" last={last_run.get('run_id')}({last_run.get('metrics')})" if last_run.get("run_id") else ""
            print(f"{prefix}  [killed summary]{r_info}" + (f" | {last_note}" if last_note else ""))
            return

        print(f"{prefix}  plain: {node.get('plain_pitch')}")
        if node.get("limitation"):
            print(f"{prefix}  limitation: {node.get('limitation')}")
        if node.get("mechanism_prediction"):
            print(f"{prefix}  predict: {node.get('mechanism_prediction')} | falsify: {node.get('falsify_criterion')}")
        for note in (node.get("notes") or [])[-2:]:
            print(f"{prefix}  note: {note.get('text')}")
        for r in runs_by_hyp.get(hid, []):
            ev_tag = " [evicted]" if r.get("snapshot_evicted") else (" [pinned]" if r.get("git_ref") else "")
            print(f"{prefix}  * {r['run_id']} [{r.get('tier')}/{r.get('verdict')}]{ev_tag} metrics={r.get('metrics')}")
        for ch in children.get(hid, []):
            _print_node(ch, prefix + "  ")

    if roots:
        for rnode in roots:
            _print_node(rnode)
        # Render any orphaned/cyclic nodes that were not reachable from roots
        for h in hyps:
            if h["id"] not in visited_nodes:
                _print_node(h)
    elif hyps:
        for h in hyps:
            _print_node(h)
    else:
        print("(No hypotheses recorded yet.)")

    if runs_by_hyp.get("unassigned"):
        print("\nBaseline / Unassigned Runs:")
        for r in runs_by_hyp["unassigned"]:
            ev_tag = " [evicted]" if r.get("snapshot_evicted") else (" [pinned]" if r.get("git_ref") else "")
            print(f"  * {r['run_id']} [{r.get('tier')}/{r.get('verdict')}]{ev_tag} method={r.get('method_id')} metrics={r.get('metrics')}")

    if lessons:
        shown = lessons if args.all_lessons else lessons[-12:]
        label = f"all {len(lessons)}" if args.all_lessons else f"last {len(shown)} of {len(lessons)} (use --all-lessons for full list)"
        print(f"\nDistilled Lessons ({label}):")
        for l in shown:
            print(f"  - [{l.get('kind')}] {l.get('summary')} (evidence={l.get('evidence')})")

    if kn_text.strip():
        print("\n--- Current .cns/KNOWLEDGE.md ---")
        print(kn_text.strip())
    return 0


def _lineage_preview(truth: dict, hyps: list[dict], runs_by_hyp: dict, lessons: list[dict], focus: str) -> int:
    """A bounded path into the ledger. Never expand arbitrary metric payloads here."""
    project = truth["project"]
    print(f"=== Lineage · {project.get('name', '')} · {len(hyps)} hypotheses ===")
    print(_brief(project.get("current_phase") or project.get("thesis") or ""))
    print("Details: lineage --hyp ID (all parents) · query --run-id ID · lineage --full · --all-lessons")
    for kind in ("ruled_out", "anomaly", "confirmed"):
        last = next((item for item in reversed(lessons) if item["kind"] == kind), None)
        if last:
            print(_brief(f"- {kind} [{last['track']}] {_brief(last['summary'])} {last['evidence'][:2]}", 300))
    budget = 4200
    shown = 0
    recent = sorted(reversed(hyps), key=lambda h: h["id"] != focus) if focus else reversed(hyps)
    for h in recent:
        rows = runs_by_hyp.get(h["id"], [])
        parents = h.get("parents") or [h.get("parent") or "baseline"]
        line = f"{h['id']} <- {parents[0]} track={h['track']} [{h['status']}/{h.get('verdict')}]"
        if len(parents) > 1:
            line += f" merged_from={parents[1:]}"
        if h.get("over_patched"):
            line += " [OVER-PATCHED!]"
        if h["status"] == "killed":
            line += " [killed summary]"
        if rows:
            line += f" {len(rows)} runs · {rows[-1]['run_id']}"
        line = _brief(f"{line} · {h['title']}", 260)
        if h["id"] == focus or (len(hyps) <= 6 and h["status"] != "killed"):
            line += "\n  " + _brief(f"{h.get('mechanism_prediction', '')} / {h.get('falsify_criterion', '')}", 300)
        if h.get("notes"):
            line += "\n  " + _brief(h["notes"][-1]["text"], 150)
        if len(line) + 1 > budget:
            break
        budget -= len(line) + 1
        shown += 1
        print(line)
    if shown < len(hyps):
        print(f"… {len(hyps) - shown} more. Narrow by --track or --hyp, or search the full output.")
    if runs_by_hyp.get("unassigned"):
        print(f"Standalone runs: {len(runs_by_hyp['unassigned'])}. Use query for details.")
    return 0


def cmd_query(args: argparse.Namespace) -> int:
    root = _resolve_root(args.root)
    truth = _load_truth(root)
    _, runs, _ = _history(root, truth)
    states = {job["run_id"]: job["state"] for job in _running_jobs_status(runs)}
    for r in runs:
        if r["run_id"] in states:
            r["observed_state"] = states[r["run_id"]]

    if args.run_id:
        row = next((r for r in runs if r["run_id"] == args.run_id), None)
        if not row or (args.track and args.track != row["track"]):
            raise ValueError(f"Run '{args.run_id}' not found in this scope.")
        rdir = _cns_dir(root) / RUNS_DIR / args.run_id
        mpath = rdir / "manifest.json"
        if not mpath.is_file():
            print(f"ERROR: Run '{args.run_id}' not found.", file=sys.stderr)
            return 1
        manifest = _read_json(mpath)
        payload: dict[str, Any] = {"manifest": manifest, "track": row["track"]}
        if args.run_id in states:
            payload["observed_state"] = states[args.run_id]
        if args.show_patch and (rdir / "code.patch").is_file():
            payload["code_patch"] = (rdir / "code.patch").read_text(encoding="utf-8", errors="replace")
        if args.tail_log > 0 and manifest.get("log_path"):
            lp = _resolve_project_path(root, manifest["log_path"])
            if lp.is_file():
                with lp.open(encoding="utf-8", errors="replace") as fh:
                    payload["log_tail"] = "".join(deque(fh, maxlen=args.tail_log)).rstrip("\n")
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    filtered: list[dict[str, Any]] = []
    for r in runs:
        if r.get("status") == "archived" and not args.include_archived:
            continue
        if args.hyp and r.get("hyp_id") != args.hyp:
            continue
        if args.track and r.get("track", "main") != args.track:
            continue
        if args.method and r.get("method_id") != args.method:
            continue
        if args.data and r.get("data_id") != args.data:
            continue
        if args.tier and r.get("tier") != args.tier:
            continue
        if args.verdict and r.get("verdict") != args.verdict:
            continue
        filtered.append(r)
    if args.limit > 0:
        filtered = filtered[-args.limit :]

    if args.json:
        print(json.dumps(filtered, indent=2, ensure_ascii=False))
    else:
        for r in filtered:
            print(
                f"{r['run_id']} | {r.get('observed_state', r['status'])} | {r['track']} | tier={r.get('tier')} | hyp={r.get('hyp_id') or '-'} | "
                f"method={r.get('method_id') or '-'} | data={r.get('data_id') or '-'} | "
                f"verdict={r.get('verdict')} | metrics={r.get('metrics')}"
            )
    return 0


def _run_verification(root: Path, *, code_root: Path | None = None) -> tuple[bool, list[str], list[str]]:
    truth = _load_truth(root)
    hyps = _read_jsonl(_ledger_path(root, HYPOTHESES_LEDGER))
    runs = _read_jsonl(_ledger_path(root, RUNS_LEDGER))
    lessons = _read_jsonl(_ledger_path(root, LESSONS_LEDGER))
    errors: list[str] = []
    warnings: list[str] = []

    if not truth.get("frozen_hashes"):
        warnings.append("No evaluation scripts or splits frozen yet (use 'cns_lab.py freeze <path>').")
    else:
        frozen_ok, frozen_issues = _check_frozen_hashes(code_root or root, truth)
        if not frozen_ok:
            for issue in frozen_issues:
                errors.append(f"Frozen path {issue['status']}: {issue['path']}")

    seen_run_ids: set[str] = set()
    active_eval_hashes: set[str] = set()
    good_runs_by_hyp: dict[str, int] = {}

    for r in runs:
        rid = str(r.get("run_id", ""))
        if rid in seen_run_ids:
            errors.append(f"Duplicate run_id in runs.jsonl: '{rid}'")
            continue
        seen_run_ids.add(rid)
        if r.get("status") == "archived":
            continue
        if r.get("data_id") and _unbound_data(truth, r):
            errors.append(f"Run '{rid}' references unknown dataset '{r['data_id']}'")
        rdir = _cns_dir(root) / RUNS_DIR / rid
        mpath = rdir / "manifest.json"
        met_path = rdir / "metrics.json"
        if not mpath.is_file():
            errors.append(f"Run '{rid}' missing manifest.json")
            continue
        if not met_path.is_file():
            errors.append(f"Run '{rid}' missing metrics.json")
            continue
        manifest = _read_json(mpath)
        disk_metrics = _read_json(met_path)
        if disk_metrics != (r.get("metrics") or {}):
            errors.append(f"Run '{rid}' metric mismatch between runs.jsonl and runs/{rid}/metrics.json")
        if (manifest.get("metrics") or {}) != disk_metrics:
            errors.append(f"Run '{rid}' metric mismatch between manifest.json and metrics.json")
        for field in ("data_id", "data_source", "split", "exit_code", "eval_hash", "eval_id", "eval_source", "eval_protocol_hash"):
            if manifest.get(field) != r.get(field):
                errors.append(f"Run '{rid}' {field} mismatch between runs.jsonl and manifest.json")
        if r.get("eval_id") and r["eval_id"] not in truth.get("evals", {}):
            errors.append(f"Run '{rid}' has an unknown eval_id '{r['eval_id']}'")
        if r.get("eval_hash"):
            active_eval_hashes.add(str(r["eval_hash"]))
        if manifest.get("dirty_eval_override") or r.get("dirty_eval_override"):
            warnings.append(f"Run '{rid}' was recorded with --allow-dirty-eval.")
        if r.get("verdict") == "good" and _completed(r) and not r.get("dirty_eval_override") and r.get("hyp_id"):
            good_runs_by_hyp[r["hyp_id"]] = good_runs_by_hyp.get(r["hyp_id"], 0) + 1

    if len(active_eval_hashes) > 1:
        warnings.append(f"Active runs span multiple frozen file sets ({', '.join(sorted(active_eval_hashes))}). Check protocol scope with compare.")

    for name, info in truth.get("tracks", {}).items():
        if info.get("study") and not _resolve_project_path(root, info["study"]).is_file():
            warnings.append(f"Track {name} study file missing: {info['study']}")

    seen_hyp_ids: set[str] = set()
    for h in hyps:
        hid = str(h.get("id", ""))
        if hid in seen_hyp_ids:
            errors.append(f"Duplicate hypothesis id in hypotheses.jsonl: '{hid}'")
        seen_hyp_ids.add(hid)

    for item, name in _track_index(truth).items():
        if item not in seen_hyp_ids and item not in seen_run_ids:
            warnings.append(f"Track {name} references unknown ID {item}.")

    for mid, m in truth.get("methods", {}).items():
        if m.get("status") in {"killed", "superseded"}:
            continue
        for f in m.get("files", []):
            if _is_quarantined_path(root, truth, f):
                errors.append(f"Active method '{mid}' points to quarantined path '{f}'")
            elif not _resolve_project_path(root, f).exists():
                warnings.append(f"Active method '{mid}' file not found on disk: {f}")

    for eid, ev in truth.get("evals", {}).items():
        for f in ev.get("files", []):
            if _is_quarantined_path(root, truth, f):
                errors.append(f"Registered eval '{eid}' points to quarantined path '{f}'")
            elif not _resolve_project_path(root, f).exists():
                warnings.append(f"Registered eval '{eid}' file not found on disk: {f}")

    for did, d in truth.get("datasets", {}).items():
        for key in ("path", "prep_script"):
            p = d.get(key, "")
            if _is_quarantined_path(root, truth, p):
                errors.append(f"Registered dataset '{did}' points to quarantined path '{p}'")
            elif p and not _resolve_project_path(root, p).exists():
                warnings.append(f"Registered dataset '{did}' {key} not found on disk: {p}")

    champ_hyps = [h for h in hyps if h.get("status") == "champion"]
    if len(champ_hyps) > 1:
        errors.append(f"Multiple hypotheses marked 'champion': {[h['id'] for h in champ_hyps]}")
    elif len(champ_hyps) == 1 and good_runs_by_hyp.get(champ_hyps[0]["id"], 0) == 0:
        warnings.append(f"Champion hypothesis '{champ_hyps[0]['id']}' has no verified 'good' run in runs.jsonl.")

    champ_methods = [m for m in truth.get("methods", {}).values() if m.get("status") == "champion"]
    if len(champ_methods) > 1:
        errors.append(f"Multiple methods marked 'champion': {[m['id'] for m in champ_methods]}")
    if len(champ_hyps) == 1 and len(champ_methods) == 1:
        mh = champ_methods[0].get("hyp_id")
        if mh and mh != champ_hyps[0]["id"]:
            warnings.append(
                f"Champion mismatch: method '{champ_methods[0]['id']}' links to '{mh}' while champion hypothesis is '{champ_hyps[0]['id']}'."
            )

    fresh = _knowledge_staleness_summary(root, runs, lessons)
    if fresh["pending_verdict_runs"]:
        warnings.append(f"Ungraded runs still 'pending': {', '.join(fresh['pending_verdict_runs'][-6:])}")
    if fresh["undistilled_runs"]:
        warnings.append(f"Graded runs missing from lessons and indexed findings: {', '.join(fresh['undistilled_runs'][-6:])}")
    for job in fresh["running_jobs"]:
        if "EXITED" in job["state"]:
            warnings.append(f"Async run '{job['run_id']}' (pid={job['pid']}) has exited — finalize via 'cns_lab.py verdict --run-id {job['run_id']} ...'.")
        elif job["state"] != "RUNNING":
            warnings.append(f"Run '{job['run_id']}' activity unconfirmed ({job['state']}). Check the owning host and log.")
    if fresh["scratch_files_count"] > SCRATCH_WARN_THRESHOLD:
        warnings.append(f"scratch/ has {fresh['scratch_files_count']} files. Promote reusable scripts and review 'gc --dry-run' before archiving.")

    index = _cns_dir(root) / KNOWLEDGE_FILE
    if index.is_file() and index.stat().st_size > INDEX_BYTES:
        warnings.append("KNOWLEDGE.md exceeds 16 KiB. Consolidate superseded findings before adding more.")
    now_path = _cns_dir(root) / NOW_FILE
    if not now_path.is_file():
        errors.append("Missing .cns/NOW.md")
    else:
        now_txt = now_path.read_text(encoding="utf-8")
        try:
            _manual_now(now_txt)
            if AUTO_NOW_START not in now_txt:
                warnings.append("Legacy NOW.md. Use status --brief or regenerate with render.")
        except ValueError as exc:
            warnings.append(str(exc))

    return len(errors) == 0, errors, warnings


def cmd_verify(args: argparse.Namespace) -> int:
    root, code_root = _resolve_workspace(args.root)
    ok, errors, warnings = _run_verification(root, code_root=code_root)
    payload = {"ok": ok, "errors": errors, "warnings": warnings}
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print("VERIFY PASS" if ok else "VERIFY FAIL")
        for e in errors:
            print(f"  [ERROR] {e}")
        for w in warnings:
            print(f"  [WARN]  {w}")
    return 0 if ok else 1


def cmd_render(args: argparse.Namespace) -> int:
    if args.labels:
        print(json.dumps(RECORD_LABELS, ensure_ascii=False, indent=2))
        return 0
    root = _resolve_root(args.root)
    with _workspace_lock(root):
        truth = _load_truth(root)
        _sync_rgignore(root, truth)
        _sync_now_md(root, truth)
    print("Re-rendered .cns/NOW.md and synced .rgignore.")
    return 0


def cmd_export_figure(args: argparse.Namespace) -> int:
    root, code_root = _resolve_workspace(args.root)
    ok, errors, _warnings = _run_verification(root, code_root=code_root)
    verified = ok and not args.allow_unverified
    if not ok and not args.allow_unverified:
        for e in errors:
            print(f"BLOCKED (verify failed): {e}", file=sys.stderr)
        return 1

    truth = _load_truth(root)
    hyps = {h["id"]: h for h in _read_jsonl(_ledger_path(root, HYPOTHESES_LEDGER))}
    all_runs = _read_jsonl(_ledger_path(root, RUNS_LEDGER))

    if args.runs is not None:
        wanted = [x.strip() for x in args.runs.split(",")]
        if not all(wanted) or len(set(wanted)) != len(wanted):
            raise ValueError("--runs requires nonempty, unique run IDs (no duplicates).")
        by_id = {r["run_id"]: r for r in all_runs}
        missing = [rid for rid in wanted if rid not in by_id]
        if missing:
            print(f"ERROR: Unknown run_id(s): {', '.join(missing)}", file=sys.stderr)
            return 1
        selected = [by_id[rid] for rid in wanted]
    else:
        selected = [r for r in all_runs if r.get("status") == "active"]
        if not args.verdict:
            selected = [r for r in selected if _completed(r) and r.get("verdict") in {"good", "engineer", "bad"}]

    if args.tier:
        allowed_tiers = {t.strip().upper() for t in args.tier.split(",") if t.strip()}
        selected = [r for r in selected if str(r.get("tier", "")).upper() in allowed_tiers]
    if args.verdict:
        allowed_v = {v.strip().lower() for v in args.verdict.split(",") if v.strip()}
        selected = [r for r in selected if str(r.get("verdict", "")).lower() in allowed_v]

    if args.runs is not None and len(selected) != len(wanted):
        excluded = set(wanted) - {r["run_id"] for r in selected}
        raise ValueError(f"Requested runs excluded by filters: {', '.join(sorted(excluded))}")
    eval_hashes = {str(r.get("eval_hash", "")) for r in selected if r.get("eval_hash")}
    dirty_runs = [r["run_id"] for r in selected if r.get("dirty_eval_override")]
    if verified:
        if not selected:
            raise ValueError("No runs matched. Cannot export an empty verified handoff.")
        if any(not _completed(r) or r.get("verdict") in UNGRADED for r in selected):
            print("BLOCKED: Finalize and grade the selected runs before exporting. Failed, running and archived runs cannot be verified.", file=sys.stderr)
            return 1
        if len({_scope(r)[3:] for r in selected}) > 1 or any(_ambiguous_scope(truth, r) for r in selected):
            print("BLOCKED: Mixed or ambiguous evaluations or missing --data. Filter with --runs/--tier or pass --allow-unverified.",
                  file=sys.stderr)
            return 1
        if len(list(_current_eval_runs(truth, selected))) != len(selected):
            raise ValueError("Selected runs do not match the current frozen evaluation digest.")
        for run in selected:
            _check_tier(truth, run.get("tier", ""), run.get("split", ""))
        if dirty_runs:
            print(
                f"BLOCKED: Selected runs include --allow-dirty-eval overrides ({', '.join(dirty_runs)}). "
                "Exclude them or pass --allow-unverified.",
                file=sys.stderr,
            )
            return 1

    if not selected:
        print("WARN: No runs matched the export-figure filters; writing an empty summary CSV.", file=sys.stderr)

    label = "Verified" if verified else "UNVERIFIED_OVERRIDE"
    status = "PASS" if verified else label
    splits = ", ".join(sorted({r.get("split") or "unspecified" for r in selected}))
    out_dir = _resolve_project_path(root, args.out)
    src_dir = out_dir / "Source_Data"
    src_dir.mkdir(parents=True, exist_ok=True)

    meta_cols = ["run_id", "tier", "hyp_id", "hyp_title", "method_id", "data_id", "split", "verdict", "duration_sec",
                 "eval_hash", "eval_id", "eval_protocol_hash", "git_commit"]
    meta_set = set(meta_cols)
    raw_metric_keys = sorted({k for r in selected for k in (r.get("metrics") or {}).keys()})
    metric_col_map: dict[str, str] = {}
    used_cols = set(meta_cols)
    for mk in raw_metric_keys:
        col = f"metric_{mk}" if mk in meta_set else mk
        while col in used_cols:
            col = f"metric_{col}"
        metric_col_map[mk] = col
        used_cols.add(col)

    csv_path = src_dir / "experiment_summary.csv"
    fieldnames = meta_cols + [metric_col_map[mk] for mk in raw_metric_keys]
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for r in selected:
            hid = r.get("hyp_id", "")
            row: dict[str, Any] = {
                "run_id": r["run_id"],
                "tier": r.get("tier", ""),
                "hyp_id": hid,
                "hyp_title": hyps.get(hid, {}).get("title", ""),
                "method_id": r.get("method_id", ""),
                "data_id": r.get("data_id", ""),
                "split": r.get("split", ""),
                "verdict": r.get("verdict", ""),
                "duration_sec": r.get("duration_sec") if r.get("duration_sec") is not None else "",
                "eval_hash": r.get("eval_hash", ""),
                "eval_id": r.get("eval_id", ""),
                "eval_protocol_hash": r.get("eval_protocol_hash", ""),
                "git_commit": (r.get("git_commit") or "")[:12],
            }
            for mk in raw_metric_keys:
                val = (r.get("metrics") or {}).get(mk, "")
                if isinstance(val, (dict, list)):
                    val = json.dumps(val, ensure_ascii=False)
                row[metric_col_map[mk]] = val
            writer.writerow(row)

    # Emit INDEX.csv compatible with cns-figure-skill's Source_Data/INDEX.csv convention
    idx_path = src_dir / "INDEX.csv"
    with idx_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["panel", "file", "columns", "description", "split"])
        writer.writeheader()
        writer.writerow(
            {
                "panel": "ALL",
                "file": "experiment_summary.csv",
                "columns": ";".join(fieldnames),
                "split": splits,
                "description": f"{label} CNS research runs ({len(selected)} rows) traced to .cns/runs/<run_id>/metrics.json",
            }
        )

    prov_lines = [
        f"# {label} Experiment Provenance — {truth['project'].get('name', root.name)}",
        "",
        f"- Exported (UTC): `{_utc_now()}`",
        f"- North Star Thesis: {truth['project'].get('thesis') or truth['project'].get('goal') or 'TBD'}",
        f"- Current Phase: {truth['project'].get('current_phase') or 'unset'}",
        f"- Verification status: `{status}`",
        f"- Split(s): `{splits}`",
        f"- Eval Hash(es): `{', '.join(sorted(eval_hashes)) if eval_hashes else _combined_eval_hash(truth)}`",
        f"- Primary Metric: `{truth['project'].get('primary_metric') or 'unset'}`",
        f"- Selected Runs ({len(selected)}): {', '.join(r['run_id'] for r in selected) or 'none'}",
        "",
        "## Source Data",
        "- `Source_Data/INDEX.csv` — canonical index compatible with `cns-figure-skill`.",
        "- `Source_Data/experiment_summary.csv` — run-level table from `.cns/runs/<run_id>/metrics.json`.",
        "",
        "## Registered Datasets",
    ]
    used = {r.get("data_id") for r in selected}
    data = [d for key, d in truth.get("datasets", {}).items() if key in used]
    if data:
        for d in data:
            prov_lines.append(
                f"- `{d['id']}`: path=`{d.get('path', '')}`"
                + (f", source=`{d['source']}`" if d.get("source") else "")
                + (f", prep=`{d['prep_script']}`" if d.get("prep_script") else "")
            )
    else:
        prov_lines.append("- *(No registered dataset bound to the selected runs)*")

    prov_lines.extend(["", "## Hypotheses & Plain Descriptions"])
    used_hyps = {r.get("hyp_id") for r in selected if r.get("hyp_id")}
    listed_any = False
    for hid in sorted(used_hyps):
        h = hyps.get(hid)
        if not h:
            continue
        listed_any = True
        prov_lines.append(f"- `{hid}` (`{h.get('title')}`, status=`{h.get('status')}`): {h.get('plain_pitch')}")
    if not listed_any:
        prov_lines.append("- *(No hypothesis cards attached to selected runs)*")

    _atomic_write_text(out_dir / "PROVENANCE.md", "\n".join(prov_lines) + "\n")

    kn_path = _cns_dir(root) / KNOWLEDGE_FILE
    kn_text = kn_path.read_text(encoding="utf-8") if kn_path.is_file() else ""
    story_lines = [
        f"# Experiment Handoff for CNS Results Figure — {truth['project'].get('name', root.name)}",
        "",
        f"Verification status: `{status}` · Split(s): `{splits}`",
        "",
        "Feed `Source_Data/experiment_summary.csv`, `PROVENANCE.md`, and the distilled findings below directly into `cns-figure-skill`.",
        "",
        kn_text.strip(),
    ]
    _atomic_write_text(out_dir / "EXPERIMENT_STORY_HANDOFF.md", "\n".join(story_lines) + "\n")

    print(f"Exported {label} figure handoff ({len(selected)} runs) -> {out_dir}")
    return 0


def _pick_best_ref_run(candidates: list[dict[str, Any]], target: dict[str, Any],
                       primary: str = "", *, champion: bool = False) -> dict[str, Any] | None:
    scope = _scope(target)
    metric, direction = _parse_metric_spec(primary)
    verdicts = {"good"} if champion else {"good", "engineer"}
    matches = [r for r in reversed(candidates) if r.get("verdict") in verdicts and _completed(r)
               and not r.get("dirty_eval_override") and _scope(r) == scope]

    def rank(run: dict[str, Any]) -> tuple[float, bool]:
        value = _metric_numeric((run.get("metrics") or {}).get(metric))
        score = -math.inf if value is None else (value if direction == "higher" else -value)
        return score, run.get("verdict") == "good"

    return max(matches, key=rank, default=None)


def cmd_compare(args: argparse.Namespace) -> int:
    """Compare a candidate run against Champion, Baseline, or another run_id (metrics, runtime, eval_hash, commit diff + code.patch)."""
    cns_root, code_root = _resolve_workspace(args.root)
    truth = _load_truth(cns_root)
    hyps, runs, _ = _history(cns_root, truth)
    by_id = {r["run_id"]: r for r in runs}

    if args.run_id not in by_id:
        print(f"ERROR: Candidate run '{args.run_id}' not found.", file=sys.stderr)
        return 1
    cand = by_id[args.run_id]

    ref = None
    against = (args.against or "champion").strip()
    source, reason = "baseline", ""
    primary = truth.get("project", {}).get("primary_metric") or ""
    if against in by_id:
        ref = by_id[against]
        source = "explicit_run"
    elif against.lower() in {"champion", "baseline"} and _ambiguous_scope(truth, cand):
        print("ERROR: Ambiguous evaluation protocol or missing --data. Pass --against RUN_ID for an unverified comparison.", file=sys.stderr)
        return 1
    else:
        runs = [r for r in _current_eval_runs(truth, runs) if r["run_id"] != cand["run_id"]
                and not _ambiguous_scope(truth, r)]
    if ref is None and against.lower() == "champion":
        source = "project_champion"
        champ_hyp = next((h for h in reversed(hyps) if h.get("status") == "champion"), None)
        if champ_hyp:
            pool = [r for r in runs if r.get("hyp_id") == champ_hyp["id"]]
            ref = _pick_best_ref_run(pool, cand, primary, champion=True)
        if ref is None:
            champ_m = next((m["id"] for m in truth.get("methods", {}).values() if m.get("status") == "champion"), None)
            if champ_m:
                pool = [r for r in runs if r.get("method_id") == champ_m]
                ref = _pick_best_ref_run(pool, cand, primary, champion=True)
        if ref is None:
            against, source = "baseline", "baseline_fallback"
            reason = ("No eligible project champion run in this scope." if champ_hyp or champ_m
                      else "No project champion registered.")
    if ref is None and against.lower() == "baseline":
        baselines = {m["id"] for m in truth.get("methods", {}).values() if m.get("status") == "baseline"}
        pool = [r for r in runs if r.get("method_id") in baselines]
        ref = _pick_best_ref_run(pool, cand, primary)
        if ref:
            reason = f"{reason} Selected baseline {ref['method_id']} ({ref['run_id']})".strip()
            if primary and _metric_numeric(ref.get("metrics", {}).get(_parse_metric_spec(primary)[0])) is not None:
                reason += f" by {primary}"
    if ref is None:
        print(f"ERROR: Could not resolve reference run for '--against {args.against}'. Pass an explicit run_id.", file=sys.stderr)
        return 1

    cand_m = dict(cand.get("metrics") or {})
    live_log_parsed = False
    if not cand_m and cand.get("status") == "running" and cand.get("log_path"):
        lp = _resolve_project_path(cns_root, cand["log_path"])
        if lp.is_file():
            cand_m = _extract_metrics_from_log(lp.read_text(encoding="utf-8", errors="replace"))
            live_log_parsed = bool(cand_m)

    ref_m = ref.get("metrics") or {}
    all_keys = sorted(set(cand_m.keys()) | set(ref_m.keys()))
    deltas: dict[str, dict[str, Any]] = {}
    for k in all_keys:
        cv = cand_m.get(k)
        rv = ref_m.get(k)
        diff = None
        if isinstance(cv, (int, float)) and isinstance(rv, (int, float)):
            diff = round(float(cv) - float(rv), 6)
        deltas[k] = {"ref": rv, "cand": cv, "delta": diff}

    c_dur = cand.get("duration_sec")
    r_dur = ref.get("duration_sec")
    dur_ratio = round(c_dur / r_dur, 3) if (isinstance(c_dur, (int, float)) and isinstance(r_dur, (int, float)) and r_dur > 0) else None
    known = all(r.get("eval_hash") and r["eval_hash"] != "unfrozen" and not r.get("dirty_eval_override")
                for r in (cand, ref))
    same_eval = cand["eval_hash"] == ref["eval_hash"] if known else None
    same_protocol = None
    if cand.get("eval_id") and ref.get("eval_id"):
        if cand["eval_id"] != ref["eval_id"]:
            same_protocol = False
        elif known and cand.get("eval_protocol_hash") and ref.get("eval_protocol_hash"):
            same_protocol = cand["eval_protocol_hash"] == ref["eval_protocol_hash"]
    same_scope = same_protocol if _scope(cand)[:3] == _scope(ref)[:3] else False
    if same_scope is None and same_eval is False:
        same_scope = False
    warning = ""
    if same_scope is False:
        warning = "[DIFFERENT SCOPES] Check comparability before interpreting deltas."
    if same_protocol is None:
        warning = (warning + " [UNVERIFIED] Evaluation protocol unknown, unfrozen or dirty.").strip()
    if any(_unbound_data(truth, r) for r in (cand, ref)):
        same_scope = False if same_scope is False else None
        warning = (warning + " [UNVERIFIED] Missing or unknown --data binding.").strip()
    scope_fields = ("track", "data_id", "split", "data_source", "tier", "eval_id", "eval_protocol_hash", "eval_source")

    # Show committed git diff between ref_commit and cand_commit (critical when following Git Ratchet!)
    ref_commit = ref.get("git_commit")
    cand_commit = cand.get("git_commit")
    commit_diff_stat = ""
    commit_diff_preview = ""
    if ref_commit and cand_commit and ref_commit != cand_commit:
        try:
            dstat = subprocess.run(
                ["git", "diff", "--stat", f"{ref_commit}..{cand_commit}"],
                cwd=str(code_root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=10,
                check=False,
            )
            if dstat.returncode == 0:
                commit_diff_stat = dstat.stdout.strip()
            dfull = subprocess.run(
                ["git", "diff", f"{ref_commit}..{cand_commit}"],
                cwd=str(code_root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=10,
                check=False,
            )
            if dfull.returncode == 0 and dfull.stdout.strip():
                commit_diff_preview = "\n".join(dfull.stdout.splitlines()[:100])
        except (OSError, subprocess.SubprocessError):
            pass

    patch_path = _cns_dir(cns_root) / RUNS_DIR / cand["run_id"] / "code.patch"
    patch_preview = ""
    if patch_path.is_file():
        p_lines = patch_path.read_text(encoding="utf-8", errors="replace").splitlines()
        patch_preview = "\n".join(p_lines[:80])
    ref_had_dirty_patch = (_cns_dir(cns_root) / RUNS_DIR / ref["run_id"] / "code.patch").is_file()

    payload = {
        "candidate": cand["run_id"],
        "reference": ref["run_id"],
        "reference_source": source,
        "reference_reason": reason,
        "live_log_parsed": live_log_parsed,
        "same_eval_hash": same_eval,
        "same_eval_protocol": same_protocol,
        "same_scope": same_scope,
        "scope_warning": warning,
        "candidate_scope": {k: cand.get(k) for k in scope_fields},
        "reference_scope": {k: ref.get(k) for k in scope_fields},
        "candidate_eval_hash": cand.get("eval_hash"),
        "reference_eval_hash": ref.get("eval_hash"),
        "duration_sec": {"ref": r_dur, "cand": c_dur, "ratio": dur_ratio},
        "metric_deltas": deltas,
        "candidate_commit": cand_commit,
        "reference_commit": ref_commit,
        "reference_had_dirty_patch": ref_had_dirty_patch,
        "commit_diff_stat": commit_diff_stat,
        "commit_diff_preview": commit_diff_preview,
        "candidate_patch_preview": patch_preview,
    }
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    print(f"=== Compare {cand['run_id']} ({cand.get('hyp_id') or cand.get('method_id')}) vs {ref['run_id']} ({ref.get('hyp_id') or ref.get('method_id')}) ===")
    print(f"Reference: {source.replace('_', ' ')}. {reason}".rstrip())
    if warning:
        print(warning)
    print(f"Scope: {_scope_label(cand)} vs {_scope_label(ref)}" + (" [MATCH]" if same_scope else ""))
    print(f"Project frozen files: cand={cand.get('eval_hash')} vs ref={ref.get('eval_hash')}")
    print(
        f"Commits: ref={(ref_commit or 'none')[:12]}{' (dirty)' if ref_had_dirty_patch else ''} -> "
        f"cand={(cand_commit or 'none')[:12]}{' (dirty)' if patch_preview else ''}"
    )
    print(f"Runtime: ref={_fmt_duration(r_dur)} -> cand={_fmt_duration(c_dur)}" + (f" ({dur_ratio}x)" if dur_ratio is not None else ""))
    if live_log_parsed:
        print("(Parsed live CNS_METRIC lines from running job log; finalize via `cns_lab.py verdict`.)")
    elif not cand_m and cand.get("status") == "running":
        print("(Open launch with no metrics. Check status and logs before finalizing.)")
    for k, d in deltas.items():
        sign = f"{d['delta']:+g}" if isinstance(d["delta"], (int, float)) else "n/a"
        print(f"  - {k}: {d['ref']} -> {d['cand']} (delta={sign})")
    if commit_diff_stat:
        print("--- Git Commit Diff Stat (ref..cand) ---")
        print(commit_diff_stat)
    if commit_diff_preview:
        print("--- Git Commit Diff (first 100 lines) ---")
        print(commit_diff_preview)
    if patch_preview:
        print("--- Candidate Uncommitted code.patch (first 80 lines) ---")
        print(patch_preview)
    return 0


def _git_rev_exists(code_root: Path, rev: str) -> bool:
    if not rev:
        return False
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}"],
            cwd=str(code_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
        )
        return proc.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _apply_patch_cleanly(target_dir: Path, patch_path: Path, *, outside_git_repo: bool = False) -> tuple[bool, str]:
    env = os.environ.copy()
    if outside_git_repo:
        # Prevent git apply inside an exported directory from discovering a parent .git repository
        env["GIT_CEILING_DIRECTORIES"] = str(target_dir.parent.resolve())
    for extra in ([], ["--ignore-space-change"]):
        cmd = ["git", "apply", *extra, str(patch_path)]
        proc = subprocess.run(
            cmd,
            cwd=str(target_dir),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if proc.returncode == 0:
            return True, ""
        last_err = proc.stderr.strip()
    return False, last_err


def cmd_restore(args: argparse.Namespace) -> int:
    """Restore an active-pool historical run's exact code (pinned git ref + code.patch) into a new branch or read-only directory."""
    if args.branch and args.out:
        print("ERROR: Specify either --branch or --out, not both.", file=sys.stderr)
        return 1

    cns_root, code_root = _resolve_workspace(args.root)
    _load_truth(cns_root)
    rdir = _cns_dir(cns_root) / RUNS_DIR / args.run_id
    mpath = rdir / "manifest.json"
    if not mpath.is_file():
        print(f"ERROR: Run '{args.run_id}' not found.", file=sys.stderr)
        return 1
    manifest = _read_json(mpath)
    if manifest.get("snapshot_evicted"):
        print(
            f"ERROR: Snapshot for '{args.run_id}' was evicted from the active pool (lowest-ranked run). "
            "Check .cns/runs/<run_id>/manifest.json and KNOWLEDGE.md for its summary.",
            file=sys.stderr,
        )
        return 1

    git_ref = manifest.get("git_ref") or ""
    commit = (manifest.get("git") or {}).get("commit") or ""
    target_rev = ""
    if git_ref and _git_rev_exists(code_root, git_ref):
        target_rev = git_ref
    elif commit and _git_rev_exists(code_root, commit):
        target_rev = commit
    if not target_rev:
        print(f"ERROR: Run '{args.run_id}' has no locally available git ref/commit ({git_ref or commit or 'none'}).", file=sys.stderr)
        return 1

    patch_path = rdir / "code.patch"
    has_patch = patch_path.is_file() and bool(patch_path.read_text(encoding="utf-8", errors="replace").strip())

    if args.branch:
        # Guard against dirty tracked/staged edits bleeding onto the restored branch
        st = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=no"],
            cwd=str(code_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if st.returncode == 0 and st.stdout.strip():
            print(
                "BLOCKED: Working tree has uncommitted tracked changes. Commit/stash them first, or use '--out <dir>' for a read-only export.",
                file=sys.stderr,
            )
            return 1

        proc = subprocess.run(
            ["git", "checkout", "-b", args.branch, target_rev],
            cwd=str(code_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if proc.returncode != 0:
            print(f"ERROR: git checkout -b failed: {proc.stderr.strip()}", file=sys.stderr)
            return 1
        patch_applied = False
        if has_patch:
            patch_applied, ap_err = _apply_patch_cleanly(code_root, patch_path, outside_git_repo=False)
            if not patch_applied:
                print(
                    f"ERROR: Branch '{args.branch}' checked out at {target_rev}, but failed to apply code.patch: {ap_err}",
                    file=sys.stderr,
                )
                return 1
        if args.json:
            print(json.dumps({"run_id": args.run_id, "branch": args.branch, "rev": target_rev, "patch_applied": patch_applied}, indent=2))
        else:
            print(f"Restored {args.run_id} onto new branch '{args.branch}' ({target_rev})" + (" + code.patch applied." if patch_applied else "."))
        return 0

    if args.out:
        out_dir = _resolve_project_path(code_root, args.out)
        if out_dir.is_file():
            print(f"ERROR: --out points to an existing file: {out_dir}", file=sys.stderr)
            return 1
        if out_dir.exists() and any(out_dir.iterdir()):
            print(f"ERROR: Output directory already exists and is non-empty: {out_dir}", file=sys.stderr)
            return 1
        arch = subprocess.run(
            ["git", "archive", "--format=tar", target_rev],
            cwd=str(code_root),
            capture_output=True,
            check=False,
        )
        if arch.returncode != 0:
            err_msg = arch.stderr.decode("utf-8", errors="replace").strip() if arch.stderr else ""
            print(f"ERROR: git archive failed for '{target_rev}': {err_msg}", file=sys.stderr)
            return 1

        import tarfile

        out_dir.mkdir(parents=True, exist_ok=True)
        try:
            with tarfile.open(fileobj=io.BytesIO(arch.stdout), mode="r:") as tf:
                try:
                    tf.extractall(path=str(out_dir), filter="data")
                except TypeError:
                    tf.extractall(path=str(out_dir))
        except tarfile.TarError as exc:
            shutil.rmtree(str(out_dir), ignore_errors=True)
            print(f"ERROR: Failed extracting archive snapshot: {exc}", file=sys.stderr)
            return 1

        patch_applied = False
        if has_patch:
            patch_applied, ap_err = _apply_patch_cleanly(out_dir, patch_path, outside_git_repo=True)
            if not patch_applied:
                shutil.copy2(str(patch_path), str(out_dir / ".cns_unapplied.patch"))
                print(
                    f"ERROR: Exported {target_rev} to {out_dir}, but failed to apply code.patch (saved as .cns_unapplied.patch): {ap_err}",
                    file=sys.stderr,
                )
                return 1
        if args.json:
            print(json.dumps({"run_id": args.run_id, "out": str(out_dir), "rev": target_rev, "patch_applied": patch_applied}, indent=2))
        else:
            print(f"Exported read-only code snapshot of {args.run_id} ({target_rev}) -> {out_dir}" + (" (code.patch applied)" if patch_applied else ""))
        return 0

    # Default read-only inspection: show rev + patch status
    info = {"run_id": args.run_id, "rev": target_rev, "commit": commit, "has_code_patch": has_patch, "metrics": manifest.get("metrics")}
    if args.json:
        print(json.dumps(info, indent=2, ensure_ascii=False))
    else:
        print(f"Snapshot {args.run_id}: rev={target_rev} commit={commit[:12]} has_patch={has_patch} metrics={manifest.get('metrics')}")
        print(f"  To branch: cns_lab.py restore {args.run_id} --branch exp/from-{args.run_id.lower()}")
        print(f"  To export read-only copy: cns_lab.py restore {args.run_id} --out scratch/ref_{args.run_id}")
    return 0


def cmd_guard(args: argparse.Namespace) -> int:
    """Optional deterministic hook helper (exits 2 on hard invariant violations for PreToolUse hooks)."""
    root = _resolve_root(args.root)
    if not _truth_path(root).is_file():
        return 0
    truth = _load_truth(root)
    if args.pre_edit:
        target = _resolve_project_path(root, args.pre_edit)
        for frozen_rel in truth.get("frozen_hashes", {}).keys():
            fpath = _resolve_project_path(root, frozen_rel)
            if target == fpath or _is_relative_to(target, fpath):
                print(
                    f"BLOCKED BY CNS GUARD: '{args.pre_edit}' is frozen in .cns/TRUTH_MAP.json ({frozen_rel}). "
                    "Do not mutate canonical evaluation code or splits.",
                    file=sys.stderr,
                )
                return 2
        return 0
    return 0


def cmd_snapshot(args: argparse.Namespace) -> int:
    root = _resolve_root(args.root)
    truth = _load_truth(root)
    now_path = _cns_dir(root) / NOW_FILE
    kn_path = _cns_dir(root) / KNOWLEDGE_FILE
    hn_path = _cns_dir(root) / HARNESS_NOTES_FILE

    parts = [
        f"# Portable CNS Research Snapshot — {truth['project'].get('name', root.name)} ({_utc_now()})",
        "",
        now_path.read_text(encoding="utf-8").strip() if now_path.is_file() else "",
        "",
        "---",
        "",
        kn_path.read_text(encoding="utf-8").strip() if kn_path.is_file() else "",
    ]
    if hn_path.is_file() and hn_path.read_text(encoding="utf-8").strip():
        parts.extend(["", "---", "", hn_path.read_text(encoding="utf-8").strip()])

    text = "\n".join(parts).strip() + "\n"
    if args.out:
        out_path = _resolve_project_path(root, args.out)
        _atomic_write_text(out_path, text)
        print(f"Wrote portable snapshot -> {out_path}")
    else:
        print(text)
    return 0


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="cns_lab.py",
        description="Zero-dependency research truth-map, ledger, and audit CLI for cns-research-skill.",
    )
    p.add_argument("--root", default=None, help="Project root directory (defaults to nearest .cns/ ancestor or cwd).")
    sub = p.add_subparsers(dest="command", required=True)

    # init
    sp = sub.add_parser("init", help="Initialize .cns/ control plane and cross-agent anchors.")
    sp.add_argument("--name", default="", help="Project display name.")
    sp.add_argument("--thesis", default="", help="North-star scientific thesis / overarching core innovation.")
    sp.add_argument("--goal", default="", help="Alias for --thesis.")
    sp.add_argument("--phase", default="", help="Current phase focus (e.g. 'Stage 1: verify core assumption A').")
    sp.add_argument("--phase-exit", default="", help="Observable exit criterion to finish the current phase.")
    sp.add_argument("--non-goal", action="append", default=[], help="User-stated out-of-scope item for the current phase (do not invent project-wide test bans).")
    sp.add_argument("--roadmap", default="", help="Comma-separated phased roadmap (e.g. 'Stage 1: A, Stage 2: B, Stage 3: Full').")
    sp.add_argument("--primary-metric", default="", help="Primary metric in 'name:higher' or 'name:lower' format.")
    sp.add_argument("--key-metric", action="append", default=[], help="Optional extra frontier metric (repeatable, capped at 3 total with primary).")
    sp.add_argument("--max-snapshots", type=int, default=None, help="Max pinned active code snapshots kept in pool before evicting worst runs (default: 20).")
    sp.add_argument("--env-cmd", default="", help="Python/env launcher command (defaults to 'uv run python' on new projects).")
    sp.add_argument("--scaffold", action="store_true", help="Create research directories (src, src/data, base_src, eval, configs, data, outputs, scratch, _archive) and .gitignore block.")
    sp.add_argument("--wandb-project", default="", help="WandB project name.")
    sp.add_argument("--wandb-entity", default="", help="WandB entity/team name.")
    sp.add_argument("--wandb-mode", choices=("unconfigured", "online", "offline", "disabled"), default="unconfigured")
    sp.add_argument("--max-losses", type=int, default=None, help="Complexity red-line for custom loss terms (default: 3).")
    sp.add_argument("--no-anchors", action="store_true", help="Skip creating AGENTS.md / CLAUDE.md / GEMINI.md managed blocks.")
    sp.add_argument("--no-bridges", action="store_true", help="Write AGENTS.md only without CLAUDE.md / GEMINI.md @AGENTS.md bridges.")
    sp.add_argument("--uninstall-anchors", action="store_true", help="Cleanly remove managed CNS blocks from AGENTS.md/CLAUDE.md/GEMINI.md.")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_init)

    # phase
    sp = sub.add_parser("phase", help="Inspect or update North Star Thesis, current phase focus, exit criteria, and anti-drift non-goals.")
    sp.add_argument("--thesis", default="", help="Update overarching project innovation thesis (only after explicit pivot alignment).")
    sp.add_argument("--phase", default="", help="Set current phase focus.")
    sp.add_argument("--phase-exit", default=None, help="Set observable exit criterion for current phase.")
    sp.add_argument("--non-goal", action="append", default=None, help="Set repeatable user-stated exclusions for current phase (pass '' to clear; never ban test splits project-wide).")
    sp.add_argument("--roadmap", default=None, help="Set comma-separated phased roadmap (optional ':done|:active|:upcoming').")
    sp.add_argument("--mark-done", default="", help="Mark a roadmap stage name as done.")
    sp.add_argument("--activate", default="", help="Activate a roadmap stage name and mark previous active stage as done.")
    sp.add_argument("--reason", default="", help="Brief reason recorded in phase_history.")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_phase)

    # adopt
    sp = sub.add_parser("adopt", help="Archaeological scan & brownfield onboarding for an existing messy research repo.")
    sp.add_argument("--apply", action="store_true", help="Initialize .cns/ and save scan triage into TRUTH_MAP.json.")
    sp.add_argument("--quarantine", nargs="*", default=[], help="Paths confirmed obsolete to quarantine & hide via .rgignore.")
    sp.add_argument("--reason", default="", help="Reason recorded for quarantined paths.")
    sp.add_argument("--tidy", action="store_true", help="Move quarantined paths safely into _archive/legacy_<date>/ with ARCHIVE_MAP.json.")
    sp.add_argument("--name", default="")
    sp.add_argument("--thesis", default="")
    sp.add_argument("--goal", default="")
    sp.add_argument("--phase", default="")
    sp.add_argument("--phase-exit", default="")
    sp.add_argument("--non-goal", action="append", default=[])
    sp.add_argument("--roadmap", default="")
    sp.add_argument("--primary-metric", default="")
    sp.add_argument("--key-metric", action="append", default=[])
    sp.add_argument("--max-snapshots", type=int, default=None)
    sp.add_argument("--env-cmd", default="")
    sp.add_argument("--wandb-project", default="")
    sp.add_argument("--wandb-entity", default="")
    sp.add_argument("--wandb-mode", choices=("unconfigured", "online", "offline", "disabled"), default="unconfigured")
    sp.add_argument("--max-losses", type=int, default=None)
    sp.add_argument("--no-anchors", action="store_true")
    sp.add_argument("--no-bridges", action="store_true")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_adopt)

    # register
    sp = sub.add_parser("register", help="Register canonical datasets, methods, evals, quarantine paths, WandB, or env runner.")
    rsub = sp.add_subparsers(dest="kind", required=True)

    rds = rsub.add_parser("dataset", help="Register a canonical dataset path (blocks accidental duplicates).")
    rds.add_argument("--id", required=True)
    rds.add_argument("--path", required=True)
    rds.add_argument("--source", help="Versioned origin, without credentials.")
    rds.add_argument("--prep-script", help="Reusable preparation script, normally under src/data/.")
    rds.add_argument("--notes")
    rds.add_argument("--overwrite", action="store_true", help="Allow shared paths/sources or corrections. Used IDs permit notes only.")
    rds.add_argument("--split", help="Optional split label, e.g. train, val or test.")
    rds.set_defaults(func=cmd_register)

    rm = rsub.add_parser("method", help="Register or update a canonical method entry (merges into existing fields).")
    rm.add_argument("--id", required=True)
    rm.add_argument("--cmd", default="")
    rm.add_argument("--files", default="", help="Comma-separated canonical source files.")
    rm.add_argument("--hyp", default="")
    rm.add_argument("--status", choices=("baseline", "active", "champion", "superseded", "killed"), default=None)
    rm.add_argument("--loss-count", type=int, default=None)
    rm.add_argument("--notes", default="")
    rm.set_defaults(func=cmd_register)

    reval = rsub.add_parser("eval", help="Register canonical evaluation protocol and optionally freeze hashes.")
    reval.add_argument("--id", required=True)
    reval.add_argument("--cmd", default="")
    reval.add_argument("--files", default="", help="Comma-separated eval files/dirs.")
    reval.add_argument("--freeze", action="store_true")
    reval.add_argument("--notes", default="")
    reval.add_argument("--split", help="Optional split label, e.g. train, val or test.")
    reval.set_defaults(func=cmd_register)

    rq = rsub.add_parser("quarantine", help="Mark obsolete files/dirs as do-not-use and shield them in .rgignore.")
    rq.add_argument("paths", nargs="+")
    rq.add_argument("--reason", default="deprecated")
    rq.set_defaults(func=cmd_register)

    rwb = rsub.add_parser("wandb", help="Record WandB tracking config.")
    rwb.add_argument("--mode", choices=("online", "offline", "disabled", "unconfigured"), required=True)
    rwb.add_argument("--project", default="")
    rwb.add_argument("--entity", default="")
    rwb.set_defaults(func=cmd_register)

    renv = rsub.add_parser("env", help="Record canonical Python/env runner command (e.g. 'uv run python' or 'conda run -n proj python').")
    renv.add_argument("--cmd", required=True)
    renv.set_defaults(func=cmd_register)

    # freeze
    sp = sub.add_parser("freeze", help="Freeze SHA-256 hashes of evaluation scripts or data split files.")
    sp.add_argument("paths", nargs="+")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_freeze)

    # status / where
    sp = sub.add_parser("track", help="Update an agreed study's handoff without changing the shared phase.")
    sp.add_argument("name")
    sp.add_argument("--note", help="Replace the decision and next test in one sentence.")
    sp.add_argument("--choice", action="append", help="Replace the retained options. Repeat once per option, or pass '' to clear.")
    sp.add_argument("--expect", help="Reviewed revision from status --track NAME, required to replace a decision.")
    pause = sp.add_mutually_exclusive_group()
    pause.add_argument("--pause", help="Preserve an explicit pause independently of the note.")
    pause.add_argument("--resume", action="store_true", help="Clear the pause only when authorized. Starts no work.")
    sp.add_argument("--study", help="Link the existing study file. Pass an empty string to clear.")
    sp.add_argument("--include", help="Index past hypothesis or standalone run IDs, comma separated.")
    sp.set_defaults(func=cmd_track)

    sp = sub.add_parser("status", help="Show live research state and outstanding work by track.")
    sp.add_argument("--track", default="", help="Focus on one study, including its jobs, evidence and comparisons.")
    sp.add_argument("--brief", action="store_true", help="Read current decisions without checking processes or archives.")
    sp.add_argument("--since-note", action="store_true", help="Review research lessons since the decision. --json returns all.")
    sp.add_argument("--page", default="", help="Continuation token printed by --since-note.")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_status)

    sp = sub.add_parser("knowledge", help="List current questions, find TEXT or a line, or revise one finding.")
    sp.add_argument("text", nargs="?", default="", help="Search text or a replacement '**question** answer with source'.")
    sp.add_argument("--page", default="", help="Continuation token printed by knowledge.")
    sp.add_argument("--expect", help="Reviewed index revision required for changes.")
    change = sp.add_mutually_exclusive_group()
    change.add_argument("--add", metavar="SECTION", type=int, help="Add under this numbered heading.")
    change.add_argument("--replace", metavar="LINE", type=int, help="Replace a numbered finding and archive its old answer.")
    change.add_argument("--retire", metavar="LINE", type=int, help="Move a superseded finding to searchable history.")
    sp.set_defaults(func=cmd_knowledge)

    sp = sub.add_parser("where", help="Find assets, tracks, runs and lessons by keyword or ID.")
    sp.add_argument("query", help="Keyword, ID, or 'dataset' / 'method' / 'eval' / 'champion' / 'baseline' / 'all'.")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_where)

    # hyp
    sp = sub.add_parser("hyp", help="Manage hypothesis lineage cards and complexity circuit breaker.")
    hsub = sp.add_subparsers(dest="hyp_cmd", required=True)

    ha = hsub.add_parser("add", help="Register a new hypothesis using the plain-language 4-line contract.")
    ha.add_argument("--id", default="", help="Optional ID (auto-assigned H01, H02... if omitted).")
    ha.add_argument("--title", required=True, help="Plain functional slug (avoid marketing acronyms before validation).")
    ha.add_argument("--phase", default="", help="Optional phase tag (defaults to project current_phase).")
    ha.add_argument("--track", help="Agreed subquestion. Defaults to the parents' common track, otherwise main.")
    ha.add_argument("--kind", choices=("stepwise", "cross", "wildcard", "refinement"), default="stepwise")
    ha.add_argument("--parent", default="baseline", help="Parent hypothesis ID or comma-separated IDs for cross-pollination (e.g. 'H04,H09').")
    ha.add_argument("--limitation", required=True, help="Concrete observed limitation targeted.")
    ha.add_argument("--plain", required=True, help="High-school-readable intuition in <=3 plain sentences.")
    ha.add_argument("--delta-modules", type=int, default=0)
    ha.add_argument("--delta-losses", type=int, default=0)
    ha.add_argument("--total-losses", type=int, default=None)
    ha.add_argument("--prediction", required=True, help="Expected intermediate mechanism signal beyond aggregate score.")
    ha.add_argument("--falsify", required=True, help="Observable condition that falsifies this hypothesis.")
    ha.add_argument("--json", action="store_true")
    ha.set_defaults(func=cmd_hyp)

    hu = hsub.add_parser("update", help="Update hypothesis status or Good/Engineer/Bad verdict.")
    hu.add_argument("--id", required=True)
    hu.add_argument("--status", choices=("active", "champion", "killed", "superseded"), default=None)
    hu.add_argument("--verdict", choices=("pending", "good", "engineer", "bad"), default=None)
    hu.add_argument("--total-losses", type=int, default=None)
    hu.add_argument("--note", default="")
    hu.set_defaults(func=cmd_hyp)

    # start (async launch-time code snapshot)
    sp = sub.add_parser("start", help="Lock run_id & code snapshot at launch time for async/tmux/multi-GPU runs.")
    sp.add_argument("--hyp", default="")
    sp.add_argument("--method", default="")
    sp.add_argument("--data", default="")
    sp.add_argument("--eval", metavar="ID", help="Bind this run to a registered evaluation protocol.")
    sp.add_argument("--tier", choices=("L0", "L1", "L2"), default="L0")
    sp.add_argument("--cmd", default="")
    sp.add_argument("--gpu", default="", help="GPU IDs assigned (e.g. '0' or '0,1').")
    sp.add_argument("--pid", type=int, default=None, help="Process ID for live RUNNING/EXITED liveness checks.")
    sp.add_argument("--log", default="", help="Log file path where the async job writes output.")
    sp.add_argument("--attach", action="append", default=[], help="Repeatable scratch script to archive inside this run snapshot.")
    sp.add_argument("--wandb-url", default="")
    sp.add_argument("--notes", default="")
    sp.add_argument("--allow-superseded", action="store_true")
    sp.add_argument("--allow-dirty-eval", action="store_true")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_start)

    # run (quiet-by-default with optional --stream and --timeout)
    sp = sub.add_parser("run", help="Wrap and run an experiment command (quiet-by-default to protect context, with --timeout and crash tail).")
    sp.add_argument("--hyp", default="")
    sp.add_argument("--method", default="")
    sp.add_argument("--data", default="")
    sp.add_argument("--eval", metavar="ID", help="Bind this run to a registered evaluation protocol.")
    sp.add_argument("--tier", choices=("L0", "L1", "L2"), default="L0")
    sp.add_argument("--verdict", choices=("pending", "good", "engineer", "bad"), default="pending")
    sp.add_argument("--gpu", default="", help="GPU IDs (e.g. '0' or '0,1'); sets CUDA_VISIBLE_DEVICES automatically when numeric.")
    sp.add_argument("--metric", action="append", default=[], help="Repeatable key=value metric.")
    sp.add_argument("--metrics-json", "--metrics-out", default="", help="Optional JSON object file emitted by the run.")
    sp.add_argument("--attach", action="append", default=[], help="Repeatable scratch script to archive inside this run snapshot.")
    sp.add_argument("--wandb-url", default="")
    sp.add_argument("--notes", default="")
    sp.add_argument("--timeout", type=float, default=None, help="Optional hard timeout in seconds (kills full process tree on expiry).")
    sp.add_argument("--stream", action="store_true", help="Echo full stdout/stderr live to terminal (default is quiet digest + log file).")
    sp.add_argument("--quiet", action="store_true", help="Deprecated no-op (quiet digest is now the default).")
    sp.add_argument("--allow-superseded", action="store_true")
    sp.add_argument("--allow-dirty-eval", action="store_true")
    sp.add_argument("--json", action="store_true")
    sp.add_argument("cmd", nargs=argparse.REMAINDER, help="Command to execute after '--'.")
    sp.set_defaults(func=cmd_run)

    # record
    sp = sub.add_parser("record", help="Record an already-completed or background/tmux/GPU experiment into immutable provenance.")
    sp.add_argument("--hyp", default="")
    sp.add_argument("--method", default="")
    sp.add_argument("--data", default="")
    sp.add_argument("--eval", metavar="ID", help="Bind this run to a registered evaluation protocol.")
    sp.add_argument("--tier", choices=("L0", "L1", "L2"), default="L0")
    sp.add_argument("--verdict", choices=("pending", "good", "engineer", "bad"), default="pending")
    sp.add_argument("--gpu", default="")
    sp.add_argument("--cmd", default="")
    sp.add_argument("--exit-code", type=int, default=0)
    sp.add_argument("--duration", type=float, default=None)
    sp.add_argument("--metric", action="append", default=[])
    sp.add_argument("--metrics-json", default="")
    sp.add_argument("--log", default="")
    sp.add_argument("--attach", action="append", default=[], help="Repeatable scratch script to archive inside this run snapshot.")
    sp.add_argument("--wandb-url", default="")
    sp.add_argument("--notes", default="")
    sp.add_argument("--allow-superseded", action="store_true")
    sp.add_argument("--allow-dirty-eval", action="store_true")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_record)

    # verdict
    sp = sub.add_parser("verdict", help="Grade, finalize a 'running' async job, or archive a recorded run.")
    sp.add_argument("pos_run_id", nargs="?", default="", help="Optional positional run_id (alias for --run-id).")
    sp.add_argument("--run-id", default="", help="Run ID to grade/finalize.")
    sp.add_argument("--verdict", choices=("pending", "good", "engineer", "bad"), default=None)
    sp.add_argument("--status", choices=("active", "archived", "running"), default=None)
    sp.add_argument("--tier", choices=("L0", "L1", "L2"), default=None)
    sp.add_argument("--metric", action="append", default=[], help="Repeatable key=value metric (for finalizing running jobs or with --update-metrics).")
    sp.add_argument("--metrics-json", default="")
    sp.add_argument("--log", default="")
    sp.add_argument("--exit-code", type=int, default=None)
    sp.add_argument("--duration", type=float, default=None)
    sp.add_argument("--update-metrics", action="store_true", help="Allow appending/correcting metrics on an already-finalized run.")
    sp.add_argument("--wandb-url", default=None)
    sp.add_argument("--notes", default="")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_verdict)

    # compare
    sp = sub.add_parser("compare", help="Compare a candidate run against Champion, Baseline, or another run_id (metrics, runtime, eval_hash, code diff).")
    sp.add_argument("run_id", help="Candidate run_id to inspect.")
    sp.add_argument("--against", default="champion", help="Pin a run_id, choose 'baseline', or use the project 'champion' (default, falls back to baseline).")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_compare)

    # gc
    sp = sub.add_parser("gc", help="Move eligible scratch/ files to _archive/. Review --dry-run and check ownership first.")
    sp.add_argument("--dry-run", action="store_true")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_gc)

    # restore
    sp = sub.add_parser("restore", help="Inspect or restore an active-pool historical run's code (pinned git ref + code.patch) for cross-pollination or reproduction.")
    sp.add_argument("run_id", help="Historical run_id in the active snapshot pool.")
    sp.add_argument("--branch", default="", help="Create and switch to a new git branch from this snapshot (applying code.patch if present).")
    sp.add_argument("--out", default="", help="Export a read-only code tree of this snapshot to an empty directory without touching cwd.")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_restore)

    # guard
    sp = sub.add_parser("guard", help="Optional PreToolUse hook check (exits 2 if editing a frozen eval/split file).")
    sp.add_argument("--pre-edit", default="", help="Path about to be modified.")
    sp.set_defaults(func=cmd_guard)

    # lesson
    sp = sub.add_parser("lesson", help="Log a confirmed signal, ruled-out dead end, anomaly, or server harness quirk.")
    sp.add_argument("--kind", choices=("confirmed", "ruled_out", "anomaly", "harness"), required=True)
    sp.add_argument("--summary", required=True)
    sp.add_argument("--evidence", default="", help="Comma-separated run IDs (e.g. R-20261211-001).")
    sp.add_argument("--hyp", default="")
    sp.set_defaults(func=cmd_lesson)

    # lineage / query
    sp = sub.add_parser("lineage", help="Preview recent hypotheses and exceptions. Expand only the relevant history.")
    sp.add_argument("--track", default="", help="Limit to one track.")
    sp.add_argument("--hyp", default="", help="Select a hypothesis and its ancestors. Omit --track for cross-study parents.")
    sp.add_argument("--full", action="store_true", help="Include full hypothesis cards, metrics and closed branches.")
    sp.add_argument("--all-lessons", action="store_true", help="Show all lessons instead of the latest 12.")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_lineage)

    sp = sub.add_parser("query", help="Dynamically pull filtered run rows or inspect one run's manifest, patch, and log tail.")
    sp.add_argument("--run-id", default="")
    sp.add_argument("--show-patch", action="store_true")
    sp.add_argument("--tail-log", type=int, default=0)
    sp.add_argument("--track", help="Filter runs by research track, including indexed history.")
    sp.add_argument("--hyp", default="")
    sp.add_argument("--method", default="")
    sp.add_argument("--data", default="")
    sp.add_argument("--tier", default="")
    sp.add_argument("--verdict", default="")
    sp.add_argument("--include-archived", action="store_true")
    sp.add_argument("--limit", type=int, default=20)
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_query)

    # verify / render / export-figure / snapshot
    sp = sub.add_parser("verify", help="Verify frozen hashes, disk metric integrity, and canonical consistency.")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_verify)

    sp = sub.add_parser("render", help="Re-render .cns/NOW.md auto section and sync .rgignore.")
    sp.add_argument("--labels", action="store_true", help="Print the .cns/labels.json template without writing files.")
    sp.set_defaults(func=cmd_render)

    sp = sub.add_parser("export-figure", help="Export verified run summary, Source_Data/INDEX.csv, and provenance for cns-figure-skill.")
    sp.add_argument("--runs", help="Comma-separated run IDs (defaults to completed graded active runs).")
    sp.add_argument("--tier", default="", help="Optional comma-separated tier filter (e.g. L2 or L1,L2).")
    sp.add_argument("--verdict", default="", help="Optional comma-separated verdict filter (e.g. good).")
    sp.add_argument("--out", default="figures_handoff")
    sp.add_argument("--allow-unverified", action="store_true")
    sp.set_defaults(func=cmd_export_figure)

    sp = sub.add_parser("snapshot", help="Optional single-file portable snapshot for external web chat or cross-machine migration.")
    sp.add_argument("--out", default="")
    sp.set_defaults(func=cmd_snapshot)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        rc = int(args.func(args))
    except (FileNotFoundError, ValueError, json.JSONDecodeError, OSError, TimeoutError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if getattr(args, "command", "") not in {"guard", "init", "adopt"}:
        try:
            ws_root = _resolve_root(getattr(args, "root", None))
            has_cns = _truth_path(ws_root).is_file()
            if has_cns:
                _maybe_refresh_managed_anchors(ws_root)
            _maybe_trigger_auto_update(ws_root if has_cns else None)
        except Exception:
            pass
    return rc


if __name__ == "__main__":
    raise SystemExit(main())

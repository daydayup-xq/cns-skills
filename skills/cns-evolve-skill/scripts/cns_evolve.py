#!/usr/bin/env python3
"""Zero-dependency Harness RSI health check, anti-overfitting ledger, pruning audit, and scrubbed GitHub issue drafter (Python 3.9+)."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

DEFAULT_UPSTREAM_REPO = "daydayup-xq/cns-skills"
ALLOWED_FRONTMATTER_KEYS = {"name", "description", "license", "allowed-tools", "metadata"}
SOFT_LINE_LIMIT = 220
HARD_LINE_LIMIT = 300
REF_SOFT_LINE_LIMIT = 400
DEFAULT_SHADOW_DAYS = 14
DEFAULT_DREAM_INTERVAL_DAYS = 14
DEFAULT_DREAM_SIGNAL_THRESHOLD = 3
REPO_SLUG_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")

# (pattern, kind, is_secret)
SCRUB_PATTERNS: list[tuple[re.Pattern[str], str, bool]] = [
    (re.compile(r"AIza[0-9A-Za-z_-]{35}"), "Google API key", True),
    (re.compile(r"sk-[A-Za-z0-9_-]{20,}"), "OpenAI/Anthropic-style secret key", True),
    (re.compile(r"(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})"), "GitHub token", True),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "AWS access key", True),
    (
        re.compile(r"(?i)\b(?:api[_-]?key|secret[_-]?key|access[_-]?token|auth[_-]?token|password|passwd|github[_-]?token)\s*[:=]\s*(?:[\"'][^\"'\n]{6,}[\"']|[^\s\"'`,;]{8,})"),
        "hardcoded credential",
        True,
    ),
    (re.compile(r"(?i)[A-Z]:[/\\]Users[/\\][^/\\\s\"'`]+"), "Windows local user path", False),
    (re.compile(r"(?:/Users/|/home/|/root/)[^\s\"'`/]+"), "POSIX local user path", False),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "email address", False),
    (re.compile(r"\b(?:10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])|192\.168)\.\d{1,3}\.\d{1,3}\b"), "private LAN IP", False),
]

# Anchored placeholder matches checked per match (never skipping entire lines)
PLACEHOLDER_MATCH_RE = re.compile(
    r"^(?:.*@example\.(?:com|org|net)|/(?:Users|home|root)/(?:\.\.\.|<[^>]+>|user)|[A-Za-z]:[/\\]Users[/\\](?:\.\.\.|<[^>]+>|user))$",
    re.IGNORECASE,
)


def _utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _default_state_dir(explicit: str | None) -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve()
    env_dir = os.environ.get("CNS_EVOLVE_HOME", "").strip()
    if env_dir:
        return Path(env_dir).expanduser().resolve()
    return (Path.home() / ".cns-evolve").resolve()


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


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Malformed JSONL at {path}:{lineno}: {exc}") from exc
    return rows


def _append_jsonl(path: Path, item: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(item, ensure_ascii=False, allow_nan=False) + "\n")


def _strip_fenced_and_inline_code(md_text: str) -> str:
    """Remove fenced code blocks and inline code spans before scanning Markdown links/headings."""
    out_lines: list[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    for line in md_text.splitlines():
        m = re.match(r"^\s*(`{3,}|~{3,})", line)
        if m:
            tok = m.group(1)
            if not in_fence:
                in_fence = True
                fence_char = tok[0]
                fence_len = len(tok)
                continue
            if tok[0] == fence_char and len(tok) >= fence_len:
                in_fence = False
                continue
        if not in_fence:
            cleaned = re.sub(r"`[^`\n]+`", "", line)
            out_lines.append(cleaned)
    return "\n".join(out_lines)


def _parse_frontmatter(skill_md: Path) -> tuple[dict[str, str], str, str, list[str]]:
    """Parse YAML frontmatter supporting comments and folded/literal multiline scalars ('>', '|')."""
    text = skill_md.read_text(encoding="utf-8", errors="replace")
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n(.*)$", text, re.DOTALL)
    if not m:
        return {}, "", text, ["Missing YAML frontmatter delimited by ---"]

    raw_fm = m.group(1)
    body = m.group(2)
    fields: dict[str, str] = {}
    errors: list[str] = []

    fm_lines = raw_fm.splitlines()
    i = 0
    while i < len(fm_lines):
        line = fm_lines[i]
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        if line.startswith((" ", "\t")):
            i += 1
            continue
        if ":" not in line:
            errors.append(f"Malformed frontmatter line: {line}")
            i += 1
            continue
        k, v = line.split(":", 1)
        key = k.strip()
        val = v.strip()
        if val in {">", ">-", ">+", "|", "|-", "|+"}:
            block_parts: list[str] = []
            i += 1
            while i < len(fm_lines) and (fm_lines[i].startswith((" ", "\t")) or not fm_lines[i].strip()):
                if fm_lines[i].strip():
                    block_parts.append(fm_lines[i].strip())
                i += 1
            joiner = " " if val.startswith(">") else "\n"
            fields[key] = joiner.join(block_parts).strip()
            continue
        fields[key] = val.strip('"').strip("'")
        i += 1
    return fields, raw_fm, body, errors


def _read_skill_version(skill_dir: Path) -> str:
    sm = skill_dir / "SKILL.md"
    if not sm.is_file():
        return "unknown"
    _fields, raw_fm, _body, fm_errs = _parse_frontmatter(sm)
    if fm_errs or not raw_fm:
        return "unknown"
    m = re.search(r'^\s*version:\s*["\']?([^"\'\n#]+)["\']?', raw_fm, re.MULTILINE)
    return m.group(1).strip() if m else "unknown"


def _redact_preview(matched: str, is_secret: bool) -> str:
    if is_secret:
        prefix = matched[:4] if len(matched) > 6 else ""
        return f"{prefix}...[REDACTED]"
    return matched[:24] + ("..." if len(matched) > 24 else "")


def _scrub_scan_text(text: str, *, label: str = "<text>", skip_regex_defs: bool = False) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    in_pattern_block = False
    for lineno, line in enumerate(text.splitlines(), start=1):
        if skip_regex_defs:
            if line.startswith("SCRUB_PATTERNS") or line.startswith("PLACEHOLDER_MATCH_RE"):
                in_pattern_block = True
            if in_pattern_block:
                if line.startswith("]") or (line.startswith(")") and "PLACEHOLDER" not in line):
                    in_pattern_block = False
                continue
        for pat, kind, is_secret in SCRUB_PATTERNS:
            for m in pat.finditer(line):
                matched = m.group(0)
                if PLACEHOLDER_MATCH_RE.match(matched):
                    continue
                findings.append(
                    {
                        "file": label,
                        "line": lineno,
                        "kind": kind,
                        "match_preview": _redact_preview(matched, is_secret),
                    }
                )
    return findings


def _is_relative_to(path: Path, base: Path) -> bool:
    try:
        path.relative_to(base)
        return True
    except ValueError:
        return False


def _check_skill_dir(skill_dir: Path) -> dict[str, Any]:
    sdir = skill_dir.resolve()
    sm = sdir / "SKILL.md"
    errors: list[str] = []
    warnings: list[str] = []

    if not sm.is_file():
        return {"skill": sdir.name, "path": str(sdir), "ok": False, "errors": ["Missing SKILL.md"], "warnings": []}

    fm, _raw_fm, body, fm_errs = _parse_frontmatter(sm)
    errors.extend(fm_errs)
    if not fm_errs:
        if fm.get("name") != sdir.name:
            errors.append(f"Frontmatter name '{fm.get('name')}' != directory name '{sdir.name}'")
        extra_keys = sorted(set(fm.keys()) - ALLOWED_FRONTMATTER_KEYS)
        if extra_keys:
            errors.append(f"Non-standard frontmatter key(s): {', '.join(extra_keys)}")
        desc = fm.get("description", "")
        if not desc:
            errors.append("Empty frontmatter description")
        else:
            if len(desc) > 1024:
                errors.append(f"Frontmatter description too long ({len(desc)} > 1024 chars)")
            if "<" in desc or ">" in desc:
                errors.append("Frontmatter description contains forbidden '<' or '>' characters")
            if not desc.lower().startswith("use when"):
                warnings.append("Description does not start with 'Use when...' symptom trigger phrasing.")

    lines = sm.read_text(encoding="utf-8", errors="replace").splitlines()
    line_count = len(lines)
    if line_count > HARD_LINE_LIMIT:
        errors.append(f"SKILL.md bloat ({line_count} lines > {HARD_LINE_LIMIT} hard budget); prune or sink details to references/.")
    elif line_count > SOFT_LINE_LIMIT:
        warnings.append(f"SKILL.md is getting long ({line_count} lines > {SOFT_LINE_LIMIT} soft budget); prefer deleting before adding.")

    prose_body = _strip_fenced_and_inline_code(body)

    # Check relative markdown links (handles #fragments, optional titles, and blocks ../ traversal outside skill dir)
    broken_links: list[str] = []
    escaped_links: list[str] = []
    for raw_target in re.findall(r"\[[^\]]+\]\(([^)\n]+)\)", prose_body):
        t = raw_target.strip()
        if not t or t.startswith("#") or re.match(r"^(?:https?://|mailto:)", t, re.IGNORECASE):
            continue
        # Strip optional title (`path "title"`) and anchor (`path#sec`)
        path_part = re.split(r"\s+[\"']", t, maxsplit=1)[0].split("#", 1)[0].strip().strip("<>")
        if not path_part:
            continue
        resolved_target = (sdir / path_part).resolve()
        if not _is_relative_to(resolved_target, sdir):
            escaped_links.append(path_part)
        elif not resolved_target.exists():
            broken_links.append(path_part)
    if broken_links:
        errors.append(f"Broken local link(s) in SKILL.md: {', '.join(sorted(set(broken_links)))}")
    if escaped_links:
        errors.append(f"Relative link(s) escape skill directory (breaks standalone install): {', '.join(sorted(set(escaped_links)))}")

    sections = [ln.strip() for ln in prose_body.splitlines() if re.match(r"^#{2,3}\s+", ln)]
    ref_sizes: dict[str, int] = {}
    refs_dir = sdir / "references"
    if refs_dir.is_dir():
        for rf in sorted(refs_dir.glob("*.md")):
            r_lines = len(rf.read_text(encoding="utf-8", errors="replace").splitlines())
            ref_sizes[rf.name] = r_lines
            if r_lines > REF_SOFT_LINE_LIMIT:
                warnings.append(f"Reference 'references/{rf.name}' is very large ({r_lines} > {REF_SOFT_LINE_LIMIT} lines); avoid dumping bloat into references.")

    # Scan all text files inside the skill for accidental credential/local-path leaks
    scrub_hits: list[dict[str, Any]] = []
    for fpath in sorted(sdir.rglob("*")):
        if not fpath.is_file() or "__pycache__" in fpath.parts or fpath.suffix.lower() not in {".md", ".py", ".yaml", ".yml", ".json", ".txt"}:
            continue
        rel = fpath.relative_to(sdir).as_posix()
        scrub_hits.extend(
            _scrub_scan_text(
                fpath.read_text(encoding="utf-8", errors="ignore"),
                label=rel,
                skip_regex_defs=(rel == "scripts/cns_evolve.py"),
            )
        )
    for hit in scrub_hits:
        errors.append(f"Privacy/leak risk in {hit['file']}:{hit['line']} ({hit['kind']})")

    return {
        "skill": sdir.name,
        "version": _read_skill_version(sdir),
        "path": str(sdir),
        "ok": len(errors) == 0,
        "skill_md_lines": line_count,
        "section_count": len(sections),
        "reference_lines": ref_sizes,
        "errors": errors,
        "warnings": warnings,
    }


def _next_signal_id(existing: list[dict[str, Any]]) -> str:
    max_num = 0
    for s in existing:
        m = re.match(r"^S-(\d+)$", str(s.get("id", "")))
        if m:
            max_num = max(max_num, int(m.group(1)))
    return f"S-{max_num + 1:04d}"


# ---------------------------------------------------------------------------
# Subcommands
# ---------------------------------------------------------------------------


def cmd_check(args: argparse.Namespace) -> int:
    target = Path(args.target).expanduser().resolve()
    if (target / "SKILL.md").is_file():
        skill_dirs = [target]
    elif target.is_dir():
        skill_dirs = sorted(p.parent for p in target.glob("*/SKILL.md"))
        if not skill_dirs and (target / "skills").is_dir():
            skill_dirs = sorted(p.parent for p in (target / "skills").glob("*/SKILL.md"))
    else:
        print(f"ERROR: Path not found: {target}", file=sys.stderr)
        return 1

    if not skill_dirs:
        print(f"ERROR: No SKILL.md found under {target}", file=sys.stderr)
        return 1

    reports = [_check_skill_dir(sd) for sd in skill_dirs]
    all_ok = all(r["ok"] for r in reports)
    if args.json:
        print(json.dumps({"ok": all_ok, "reports": reports}, indent=2, ensure_ascii=False))
    else:
        for r in reports:
            status = "PASS" if r["ok"] else "FAIL"
            print(f"[{status}] {r['skill']} (v{r['version']}) | SKILL.md={r['skill_md_lines']} lines, {r['section_count']} sections, refs={r['reference_lines']}")
            for e in r["errors"]:
                print(f"  [ERROR] {e}")
            for w in r["warnings"]:
                print(f"  [WARN]  {w}")
    return 0 if all_ok else 1


def cmd_signal(args: argparse.Namespace) -> int:
    state_dir = _default_state_dir(args.state_dir)
    sig_path = state_dir / "signals.jsonl"
    existing = _read_jsonl(sig_path)

    sig_id = _next_signal_id(existing)
    entry = {
        "id": sig_id,
        "at": _utc_now(),
        "skill": args.skill.strip(),
        "module": (args.module or "").strip(),
        "scope": args.scope,
        "kind": args.kind,
        "project_tag": (args.project_tag or "").strip(),
        "evidence": (args.evidence or "").strip(),
        "summary": args.summary.strip(),
    }
    _append_jsonl(sig_path, entry)

    # Strict 3-layer isolation: bucket ONLY by identical (skill, scope, kind, module)
    same_bucket = [
        s
        for s in existing + [entry]
        if s.get("skill") == entry["skill"]
        and s.get("scope") == entry["scope"]
        and s.get("kind") == entry["kind"]
        and (s.get("module") or "") == entry["module"]
    ]
    distinct_projects = {s.get("project_tag") for s in same_bucket if s.get("project_tag")}

    if entry["scope"] == "project":
        guidance = "Project-local scope -> keep inside project memory (.cns/HARNESS_NOTES.md or AGENTS.md); DO NOT add to universal SKILL.md."
    elif entry["scope"] == "personal":
        guidance = "Personal preference scope -> keep in local personal notes (~/.cns-evolve/personal-notes.md); DO NOT push upstream as universal rule."
    elif entry["kind"] in {"bloat", "obsolete"}:
        guidance = "Pruning signal logged -> eligible immediately for deletion-ablation testing (`cns_evolve.py prune-audit`)."
    elif entry["kind"] == "bug":
        guidance = "Deterministic bug class -> eligible immediately for a minimal fix + regression test or scrubbed upstream GitHub issue."
    elif not entry["module"]:
        guidance = (
            "Universal friction logged without --module -> specify --module for clean cross-project recurrence bucketing, "
            "and hold until confirmed across >=2 distinct projects."
        )
    elif len(distinct_projects) < 2:
        guidance = (
            f"Universal friction seen in {len(distinct_projects)} distinct project(s) (<2) -> hold in signals.jsonl until a "
            "second independent project confirms it (prevents overfitting a single request)."
        )
    else:
        guidance = (
            f"Confirmed across {len(distinct_projects)} distinct projects -> eligible for a minimal RRSI patch "
            "or upstream GitHub issue (prefer DELETE/MERGE over ADD)."
        )

    payload = {
        "signal": entry,
        "recurrence_count": len(same_bucket),
        "distinct_projects": sorted(distinct_projects),
        "guidance": guidance,
    }
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(f"Logged {sig_id} [{entry['scope']}/{entry['kind']}] for {entry['skill']} (recurrence={len(same_bucket)}, projects={len(distinct_projects)})")
        print(f"  Guidance: {guidance}")
    return 0


def cmd_record_edit(args: argparse.Namespace) -> int:
    if args.bundle_count < 1:
        print("ERROR: --bundle-count must be >= 1.", file=sys.stderr)
        return 1

    state_dir = _default_state_dir(args.state_dir)
    hist_path = state_dir / "history.jsonl"
    existing = _read_jsonl(hist_path)

    # RRSI + Darwin 3.0 selection rule checks (aligned 1:1 with Acceptance Table)
    rrsi_warnings: list[str] = []
    if args.op == "delete" and args.delta_lines >= 0:
        rrsi_warnings.append(f"Suspicious delete record: op='delete' expects negative --delta-lines (got {args.delta_lines:+d}).")
    if args.verdict == "kept":
        if args.gain == "negative":
            rrsi_warnings.append("RRSI/Darwin violation: kept an edit with gain='negative'. Regressions must always be reverted.")
        elif args.gain in {"tie", "none"} and args.delta_lines >= 0:
            rrsi_warnings.append(
                f"RRSI/Darwin violation: kept a '{args.gain}' edit with delta_lines={args.delta_lines:+d}. "
                "Ties and noise-level gains MUST revert unless the edit strictly shrinks complexity (delta_lines < 0)."
            )
        elif args.gain == "marginal" and args.delta_lines > 0:
            rrsi_warnings.append(
                f"Complexity-creep violation: kept a marginal-gain '{args.op}' edit adding +{args.delta_lines} lines. "
                "Do not add complexity for marginal gains; revert or simplify instead."
            )
        if args.bundle_count > 2:
            rrsi_warnings.append(
                f"RRSI edit-budget warning: bundled {args.bundle_count} independent edits in one candidate (keep <=2 for clean attribution)."
            )

    skill_name = args.skill.strip()
    skill_round = max((int(r.get("skill_round", 0)) for r in existing if r.get("skill") == skill_name), default=0) + 1
    global_round = max((int(r.get("round", 0)) for r in existing), default=0) + 1

    rec = {
        "round": global_round,
        "skill_round": skill_round,
        "at": _utc_now(),
        "skill": skill_name,
        "module": args.module.strip(),
        "op": args.op,
        "hypothesis": args.hypothesis.strip(),
        "delta_lines": args.delta_lines,
        "bundle_count": args.bundle_count,
        "gain": args.gain,
        "verdict": args.verdict,
        "evidence": (args.evidence or "").strip(),
        "rrsi_warnings": rrsi_warnings,
    }
    _append_jsonl(hist_path, rec)

    if args.json:
        print(json.dumps(rec, indent=2, ensure_ascii=False))
    else:
        print(
            f"Recorded RSI round #{global_round} ({skill_name} #{skill_round}): {rec['module']} op={rec['op']} "
            f"delta_lines={rec['delta_lines']:+d} gain={rec['gain']} verdict={rec['verdict']}"
        )
        for w in rrsi_warnings:
            print(f"  [WARN] {w}")
    return 0


def cmd_history(args: argparse.Namespace) -> int:
    """Inspect RRSI History L_t (kept/reverted hypotheses) and pending universal signals so falsified edits are never redrawn."""
    state_dir = _default_state_dir(args.state_dir)
    hist = _read_jsonl(state_dir / "history.jsonl")
    signals = _read_jsonl(state_dir / "signals.jsonl")

    sf = (args.skill or "").strip()
    if sf:
        hist = [r for r in hist if r.get("skill") == sf]
        signals = [s for s in signals if s.get("skill") == sf]

    limit = max(1, int(args.limit))
    recent_hist = hist[-limit:]
    pending_universal = [s for s in signals if s.get("scope") == "universal"][-limit:]

    payload = {
        "skill_filter": sf or "all",
        "total_edits": len(hist),
        "recent_edits": recent_hist,
        "universal_signals": pending_universal,
    }
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    print(f"=== RRSI History (L_t) — scope={payload['skill_filter']} (showing {len(recent_hist)} of {len(hist)} edits) ===")
    if recent_hist:
        for r in recent_hist:
            print(
                f"  - #{r.get('round')} [{r.get('verdict')}/{r.get('gain')}] {r.get('skill')}/{r.get('module')} "
                f"op={r.get('op')} ({int(r.get('delta_lines', 0)):+d}L): {r.get('hypothesis')}"
            )
    else:
        print("  (No edit rounds recorded yet.)")
    if pending_universal:
        print(f"Universal Signals ({len(pending_universal)} recent):")
        for s in pending_universal:
            print(
                f"  - [{s.get('id')}] {s.get('skill')}/{s.get('module') or '-'} ({s.get('kind')}, proj={s.get('project_tag') or '-'}): {s.get('summary')}"
            )
    return 0


def _compute_prune_audit(
    state_dir: Path,
    *,
    skill_filter: str = "",
    window: int = 10,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[tuple[str, str], str]]:
    """Shared RRSI Prune Set B_t computation used by both `prune-audit` and `dream`."""
    all_hist = _read_jsonl(state_dir / "history.jsonl")
    all_signals = _read_jsonl(state_dir / "signals.jsonl")

    sf = skill_filter.strip()
    hist = [r for r in all_hist if (not sf or r.get("skill") == sf)]
    signals = [s for s in all_signals if (not sf or s.get("skill") == sf)]

    gain_rank = {"clear": 2, "marginal": 1, "tie": 0, "none": 0, "negative": -1}
    win = max(1, int(window))

    per_skill_rows: dict[str, list[dict[str, Any]]] = {}
    for r in hist:
        per_skill_rows.setdefault(str(r.get("skill", "")), []).append(r)

    prune_candidates: list[dict[str, Any]] = []
    deleted_timestamps: dict[tuple[str, str], str] = {}

    for sname, srows in sorted(per_skill_rows.items()):
        latest_ord = len(srows)
        modules: dict[str, dict[str, Any]] = {}
        for idx, r in enumerate(srows, start=1):
            mod = str(r.get("module", ""))
            in_win = (latest_ord - idx) < win
            info = modules.setdefault(
                mod,
                {
                    "skill": sname,
                    "module": mod,
                    "active": True,
                    "net_lines": 0,
                    "kept_adds": 0,
                    "best_kept_gain_all": None,
                    "recent_kept_gain": None,
                    "load_bearing_verified": False,
                    "last_skill_round": 0,
                    "first_at": str(r.get("at") or ""),
                },
            )
            info["last_skill_round"] = idx
            op = str(r.get("op", ""))
            verdict = str(r.get("verdict", ""))
            delta_l = int(r.get("delta_lines", 0))
            g_val = gain_rank.get(str(r.get("gain", "none")), 0)

            if verdict == "kept":
                if op == "delete" and (info["net_lines"] + delta_l <= 0):
                    info["active"] = False
                    info["net_lines"] = 0
                    info["kept_adds"] = 0
                    info["recent_kept_gain"] = None
                    info["load_bearing_verified"] = False
                    deleted_timestamps[(sname, mod)] = str(r.get("at", ""))
                    continue
                info["active"] = True
                info["net_lines"] += delta_l
                if op == "add":
                    info["kept_adds"] += 1
                info["best_kept_gain_all"] = g_val if info["best_kept_gain_all"] is None else max(info["best_kept_gain_all"], g_val)
                if in_win:
                    info["recent_kept_gain"] = g_val if info["recent_kept_gain"] is None else max(info["recent_kept_gain"], g_val)
            elif verdict == "reverted" and r.get("gain") == "negative" and in_win:
                # Reverted deletion OR reverted negative-line simplification (merge/move shadow trial) proves load-bearing
                ev = str(r.get("evidence", ""))
                if op == "delete" or delta_l < 0 or "reverted_load_bearing" in ev:
                    info["load_bearing_verified"] = True

        for info in sorted(modules.values(), key=lambda x: x["module"]):
            if not info["active"] or info["net_lines"] <= 0 or info["load_bearing_verified"]:
                continue
            reasons: list[str] = []
            if info["recent_kept_gain"] is not None and info["recent_kept_gain"] <= 0:
                reasons.append(f"added +{info['net_lines']} lines with zero kept gain in last {win} round(s) (RRSI B_t)")
            if info["kept_adds"] >= 2 and (info["best_kept_gain_all"] is None or info["best_kept_gain_all"] <= 1):
                reasons.append(f"accumulated {info['kept_adds']} additive edits with at most marginal gain")
            if reasons:
                prune_candidates.append({**info, "reasons": reasons})

    bloat_signals: list[dict[str, Any]] = []
    for s in signals:
        if s.get("kind") not in {"bloat", "obsolete"}:
            continue
        del_at = deleted_timestamps.get((str(s.get("skill", "")), str(s.get("module", ""))))
        if del_at and del_at >= str(s.get("at", "")):
            continue
        bloat_signals.append(s)

    return prune_candidates, bloat_signals, deleted_timestamps


def cmd_prune_audit(args: argparse.Namespace) -> int:
    """Compute Google RRSI Prune Set B_t per skill (active low-yield/bloat modules, excluding deleted & proven load-bearing ones)."""
    state_dir = _default_state_dir(args.state_dir)
    skill_filter = (args.skill or "").strip()
    window = max(1, int(args.window))
    prune_candidates, bloat_signals, _deleted = _compute_prune_audit(state_dir, skill_filter=skill_filter, window=window)

    disk_checks: list[dict[str, Any]] = []
    if args.skills_root:
        sroot = Path(args.skills_root).expanduser().resolve()
        if not sroot.exists():
            print(f"ERROR: --skills-root not found: {sroot}", file=sys.stderr)
            return 1
        if (sroot / "SKILL.md").is_file():
            sdirs = [sroot]
        else:
            sdirs = sorted(p.parent for p in sroot.glob("*/SKILL.md"))
            if not sdirs and (sroot / "skills").is_dir():
                sdirs = sorted(p.parent for p in (sroot / "skills").glob("*/SKILL.md"))
        for sd in sdirs:
            if skill_filter and sd.name != skill_filter:
                continue
            disk_checks.append(_check_skill_dir(sd))

    payload = {
        "skill_filter": skill_filter or "all",
        "window": window,
        "prune_set_B_t": prune_candidates,
        "bloat_or_obsolete_signals": bloat_signals,
        "disk_checks": disk_checks,
    }
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    print(f"=== RRSI Prune Audit (B_t) — scope={payload['skill_filter']}, window={window} ===")
    if prune_candidates:
        print("Prune Candidates (test deletion / ablation — drop if performance holds):")
        for c in prune_candidates:
            print(f"  - {c['skill']}/{c['module']} (net={c['net_lines']:+d} lines): {'; '.join(c['reasons'])}")
    else:
        print("Prune Candidates (B_t): none flagged in ledger yet.")
    if bloat_signals:
        print(f"Open bloat/obsolete signals ({len(bloat_signals)}):")
        for s in bloat_signals[-10:]:
            print(f"  - [{s['id']}] {s['skill']}/{s.get('module') or '-'}: {s['summary']}")
    for dc in disk_checks:
        if dc["skill_md_lines"] > SOFT_LINE_LIMIT or not dc["ok"] or dc["warnings"]:
            print(f"  - [DISK] {dc['skill']}: {dc['skill_md_lines']} lines | errors={dc['errors']} warnings={dc['warnings']}")
    return 0


def cmd_scrub(args: argparse.Namespace) -> int:
    fpath = Path(args.file).expanduser().resolve()
    if not fpath.is_file():
        print(f"ERROR: File not found: {fpath}", file=sys.stderr)
        return 1
    hits = _scrub_scan_text(fpath.read_text(encoding="utf-8", errors="replace"), label=fpath.name)
    ok = len(hits) == 0
    if args.json:
        print(json.dumps({"ok": ok, "findings": hits}, indent=2, ensure_ascii=False))
    else:
        print("SCRUB CLEAN" if ok else f"SCRUB BLOCKED ({len(hits)} potential leak(s))")
        for h in hits:
            print(f"  - {h['file']}:{h['line']} [{h['kind']}] -> {h['match_preview']}")
    return 0 if ok else 1


def _search_upstream_issues(repo: str, query: str) -> tuple[str, list[dict[str, Any]]]:
    if not shutil.which("gh"):
        return "gh_missing", []
    try:
        proc = subprocess.run(
            ["gh", "issue", "list", "--repo", repo, "--state", "all", "--search", query, "--limit", "5", "--json", "number,title,state,url"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
            check=False,
        )
        if proc.returncode != 0:
            return "error", []
        data = json.loads(proc.stdout) if proc.stdout.strip() else []
        return "checked", (data if isinstance(data, list) else [])
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        return "error", []


def _safe_fence(content: str) -> str:
    longest = max((len(m.group(0)) for m in re.finditer(r"`+", content)), default=0)
    return "`" * max(3, longest + 1)


def cmd_draft_issue(args: argparse.Namespace) -> int:
    """Draft a scrubbed, evidence-backed upstream GitHub issue + minimal fix proposal (NEVER writes leaky drafts or auto-submits)."""
    repo = args.repo.strip()
    if not REPO_SLUG_RE.match(repo):
        print(f"ERROR: Invalid --repo format '{repo}'. Expected 'owner/repo'.", file=sys.stderr)
        return 1

    clean_title = re.sub(r"[\r\n]+", " ", args.title).strip()
    if not clean_title:
        print("ERROR: --title cannot be empty.", file=sys.stderr)
        return 1

    skill_ver = "unknown"
    if args.skill_dir:
        skill_ver = _read_skill_version(Path(args.skill_dir).expanduser().resolve())

    dup_status = "skipped"
    duplicates: list[dict[str, Any]] = []

    evidence_str = (args.evidence or "").strip()
    preflight_warnings: list[str] = []
    if not evidence_str:
        preflight_warnings.append("Missing --evidence (`file:line` or command output); add concrete evidence before posting.")

    repro_text = args.repro.strip()
    fence = _safe_fence(repro_text)

    body_lines = [
        f"## Summary ({args.skill} v{skill_ver})",
        args.problem.strip(),
        "",
        "## Evidence & Minimal Synthetic Reproduction",
        f"- **Evidence (`file:line` / command)**: {evidence_str or 'TBD — add exact file:line before posting'}",
        f"- **Environment**: host-agent=`{args.agent or 'unspecified'}`, OS=`{platform.system()}`, Python=`{platform.python_version()}`",
        "",
        f"{fence}text",
        repro_text,
        fence,
        "",
        "## Generality & Complexity Check (RRSI Gate)",
        f"- **Why this is universal (not a single-project quirk)**: {args.why_universal.strip()}",
        f"- **Expected net complexity**: `{args.net_complexity.strip()}` (prefer DELETE / MERGE / REPLACE over ADD)",
        "",
        "## Proposed Minimal Solution",
        args.proposal.strip(),
    ]
    body_text = "\n".join(body_lines) + "\n"

    # Scan title and body separately so line numbers match body_text exactly
    title_hits = _scrub_scan_text(clean_title, label="title")
    body_hits = _scrub_scan_text(body_text, label="issue_body")
    scrub_hits = title_hits + body_hits
    scrub_clean = len(scrub_hits) == 0

    out_path = Path(args.out).expanduser().resolve() if args.out else None
    written_path: str | None = None
    submit_argv: list[str] | None = None
    submit_cmd: str | None = None

    # NEVER write unsanitized leaky content to disk or emit a submit command when scrub fails
    if scrub_clean:
        if args.check_duplicates:
            dup_status, duplicates = _search_upstream_issues(repo, f"{args.skill} {clean_title}")
            if dup_status in {"gh_missing", "error"}:
                preflight_warnings.append(f"Duplicate check could not complete ({dup_status}). Verify manually before posting.")
        if out_path is not None:
            _atomic_write_text(out_path, body_text)
            written_path = str(out_path)
            submit_argv = ["gh", "issue", "create", "--repo", repo, "--title", clean_title, "--body-file", written_path]
            submit_cmd = " ".join(shlex.quote(tok) for tok in submit_argv)
        else:
            submit_argv = ["gh", "issue", "create", "--repo", repo, "--title", clean_title, "--body-file", "<path_to_saved_body.md>"]
            submit_cmd = " ".join(shlex.quote(tok) for tok in submit_argv)

    payload = {
        "repo": repo,
        "title": clean_title,
        "scrub_clean": scrub_clean,
        "scrub_findings": scrub_hits,
        "preflight_warnings": preflight_warnings,
        "duplicate_check_status": dup_status,
        "possible_duplicates": duplicates,
        "draft_path": written_path,
        "submit_argv_after_user_approval": submit_argv,
        "submit_command_after_user_approval": submit_cmd,
        "web_fallback_url": f"https://github.com/{repo}/issues/new",
    }

    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        if not scrub_clean:
            print(f"BLOCKED — SCRUB FAILED ({len(scrub_hits)} privacy/leak hit(s)). Draft was NOT written to disk:")
            for h in scrub_hits:
                print(f"  - {h['file']}:{h['line']} [{h['kind']}] -> {h['match_preview']}")
            print("Remove all private paths, keys, emails, or IPs and re-run.")
        else:
            if written_path:
                print(f"Wrote clean issue body (title passed separately to gh) -> {written_path}")
            else:
                print(f"Title: {clean_title}\n\n{body_text}")
            if duplicates:
                print("Possible existing upstream issues (check before filing):")
                for d in duplicates:
                    print(f"  - #{d.get('number')} [{d.get('state')}] {d.get('title')} ({d.get('url')})")
            for w in preflight_warnings:
                print(f"  [WARN] {w}")
            print("SCRUB CLEAN. Review the exact text with the user; ONLY after explicit approval run:")
            print(f"  {submit_cmd}")
            print(f"  (or open {payload['web_fallback_url']})")

    return 0 if scrub_clean else 1


def _write_jsonl(path: Path, items: list[dict[str, Any]]) -> None:
    text = "\n".join(json.dumps(x, ensure_ascii=False, allow_nan=False) for x in items)
    _atomic_write_text(path, (text + "\n") if text else "")


def _parse_iso_utc(ts: str) -> dt.datetime | None:
    if not ts:
        return None
    try:
        return dt.datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return None


def _next_shadow_id(existing: list[dict[str, Any]]) -> str:
    max_num = 0
    for s in existing:
        m = re.match(r"^SH-(\d+)$", str(s.get("id", "")))
        if m:
            max_num = max(max_num, int(m.group(1)))
    return f"SH-{max_num + 1:04d}"


def cmd_shadow(args: argparse.Namespace) -> int:
    """Track long-horizon shadow trials (default 14 days of real usage) for zero-cost pruning & simplification."""
    state_dir = _default_state_dir(args.state_dir)
    sp_path = state_dir / "shadows.jsonl"
    shadows = _read_jsonl(sp_path)
    now = dt.datetime.now(dt.timezone.utc)

    if args.shadow_cmd == "start":
        if args.delta_lines >= 0:
            print(
                f"ERROR: Shadow trials are for pruning/simplification only and require negative --delta-lines (got {args.delta_lines:+d}). "
                "Additions must go through the strict RRSI Critic + record-edit gate.",
                file=sys.stderr,
            )
            return 1
        sh_id = _next_shadow_id(shadows)
        entry = {
            "id": sh_id,
            "started_at": _utc_now(),
            "skill": args.skill.strip(),
            "module": args.module.strip(),
            "op": args.op,
            "delta_lines": args.delta_lines,
            "window_days": max(1, int(args.window_days)),
            "git_commit": (args.commit or "").strip(),
            "hypothesis": args.hypothesis.strip(),
            "status": "observing",
            "resolved_at": "",
            "outcome": "",
            "notes": "",
        }
        _append_jsonl(sp_path, entry)
        if args.json:
            print(json.dumps(entry, indent=2, ensure_ascii=False))
        else:
            print(
                f"Started shadow trial {sh_id}: {entry['skill']}/{entry['module']} ({entry['op']}, {entry['delta_lines']:+d}L) "
                f"— observing passively for {entry['window_days']} day(s). Revert anytime if the old issue recurs."
            )
        return 0

    if args.shadow_cmd == "list":
        sf = (args.skill or "").strip()
        items: list[dict[str, Any]] = []
        for s in shadows:
            if sf and s.get("skill") != sf:
                continue
            if not args.all and s.get("status") != "observing":
                continue
            started = _parse_iso_utc(str(s.get("started_at") or ""))
            end_dt = _parse_iso_utc(str(s.get("resolved_at") or "")) if s.get("status") != "observing" else now
            elapsed_days = ((end_dt or now) - started).total_seconds() / 86400.0 if started else 0.0
            win = int(s.get("window_days") or DEFAULT_SHADOW_DAYS)
            mature = s.get("status") == "observing" and elapsed_days >= win
            items.append({**s, "elapsed_days": round(elapsed_days, 1), "mature": mature})
        if args.json:
            print(json.dumps({"shadows": items}, indent=2, ensure_ascii=False))
        else:
            if not items:
                print("No active shadow trials.")
            for it in items:
                if it.get("status") != "observing":
                    tag = f"{it.get('outcome') or 'resolved'}, {it['elapsed_days']}d"
                else:
                    tag = "MATURE — ready to consolidate" if it["mature"] else f"{it['elapsed_days']}/{it['window_days']}d"
                print(
                    f"  - {it['id']} [{it['status']}; {tag}] {it['skill']}/{it['module']} "
                    f"({it['op']}, {int(it['delta_lines']):+d}L): {it['hypothesis']}"
                )
        return 0

    if args.shadow_cmd == "resolve":
        target = next((s for s in shadows if s.get("id") == args.id), None)
        if target is None:
            print(f"ERROR: Shadow trial '{args.id}' not found.", file=sys.stderr)
            return 1
        if target.get("status") != "observing":
            print(
                f"ERROR: Shadow trial '{args.id}' is already resolved ({target.get('outcome')}) at {target.get('resolved_at')}. Refusing duplicate resolution.",
                file=sys.stderr,
            )
            return 1
        if args.outcome == "consolidated" and not args.force:
            started = _parse_iso_utc(str(target.get("started_at") or ""))
            window = int(target.get("window_days") or DEFAULT_SHADOW_DAYS)
            if not started or now - started < dt.timedelta(days=window):
                print(f"ERROR: {args.id} has not completed its {window}-day window. Wait or pass --force.", file=sys.stderr)
                return 1
        target["status"] = "resolved"
        target["resolved_at"] = _utc_now()
        target["outcome"] = args.outcome
        target["notes"] = (args.notes or "").strip()
        _write_jsonl(sp_path, shadows)

        # Mirror resolution into RRSI History L_t (passive no-regression = 'tie', never inflated to 'clear')
        hist_path = state_dir / "history.jsonl"
        hist = _read_jsonl(hist_path)
        sname = str(target["skill"])
        g_round = max((int(r.get("round", 0)) for r in hist), default=0) + 1
        s_round = max((int(r.get("skill_round", 0)) for r in hist if r.get("skill") == sname), default=0) + 1
        if args.outcome == "consolidated":
            h_verdict, h_gain = "kept", "tie"
        else:
            h_verdict, h_gain = "reverted", "negative"
        ev_tag = f"shadow:{target['id']}:{args.outcome}"
        ev_full = f"{ev_tag}; {target['notes']}" if target["notes"] else ev_tag
        _append_jsonl(
            hist_path,
            {
                "round": g_round,
                "skill_round": s_round,
                "at": _utc_now(),
                "skill": sname,
                "module": target["module"],
                "op": target["op"],
                "hypothesis": f"[shadow {target['id']}] {target['hypothesis']}",
                "delta_lines": int(target.get("delta_lines", 0)),
                "bundle_count": 1,
                "gain": h_gain,
                "verdict": h_verdict,
                "evidence": ev_full,
                "rrsi_warnings": [],
            },
        )
        if args.json:
            print(json.dumps(target, indent=2, ensure_ascii=False))
        else:
            print(f"Resolved shadow trial {target['id']} -> {args.outcome} (synced into history.jsonl).")
        return 0

    raise ValueError(f"Unknown shadow subcommand: {args.shadow_cmd}")


def cmd_dream(args: argparse.Namespace) -> int:
    """Offline Dream Consolidation cycle (zero-token check, staged review brief incl. Prune Set B_t, snooze, or complete)."""
    if args.snooze is not None and args.snooze <= 0:
        print("ERROR: --snooze must be a positive number of days.", file=sys.stderr)
        return 1
    active_modes = sum(bool(x) for x in (args.snooze is not None, args.complete, args.stage))
    if active_modes > 1:
        print("ERROR: Specify only one of --stage, --snooze, or --complete per call.", file=sys.stderr)
        return 1

    state_dir = _default_state_dir(args.state_dir)
    state_file = state_dir / "dream_state.json"
    dstate: dict[str, Any] = json.loads(state_file.read_text(encoding="utf-8")) if state_file.is_file() else {}
    now = dt.datetime.now(dt.timezone.utc)

    if args.snooze is not None:
        until = (now + dt.timedelta(days=int(args.snooze))).strftime("%Y-%m-%dT%H:%M:%SZ")
        dstate["snoozed_until"] = until
        _atomic_write_text(state_file, json.dumps(dstate, indent=2) + "\n")
        if args.json:
            print(json.dumps({"snoozed_until": until}, indent=2))
        else:
            print(f"Dream consolidation snoozed until {until}.")
        return 0

    signals = _read_jsonl(state_dir / "signals.jsonl")
    shadows = _read_jsonl(state_dir / "shadows.jsonl")
    prune_candidates, open_bloat_signals, deleted_timestamps = _compute_prune_audit(state_dir)

    mature_shadows: list[dict[str, Any]] = []
    for s in shadows:
        if s.get("status") != "observing":
            continue
        st = _parse_iso_utc(str(s.get("started_at") or ""))
        elapsed = (now - st).total_seconds() / 86400.0 if st else 0.0
        if elapsed >= int(s.get("window_days") or DEFAULT_SHADOW_DAYS):
            mature_shadows.append({**s, "elapsed_days": round(elapsed, 1)})

    if args.complete:
        dstate["last_dream_at"] = _utc_now()
        dstate["last_signal_count"] = len(signals)
        dstate.pop("snoozed_until", None)
        _atomic_write_text(state_file, json.dumps(dstate, indent=2) + "\n")
        warn_mature = [s["id"] for s in mature_shadows]
        if args.json:
            print(json.dumps({"last_dream_at": dstate["last_dream_at"], "unresolved_mature_shadows": warn_mature}, indent=2))
        else:
            print(f"Marked dream consolidation complete at {dstate['last_dream_at']}.")
            if warn_mature:
                print(f"  [WARN] Unresolved mature shadow trial(s) still open: {', '.join(warn_mature)}. Resolve them via 'cns_evolve.py shadow resolve'.")
        return 0

    last_dream = _parse_iso_utc(str(dstate.get("last_dream_at") or ""))
    snoozed_until = _parse_iso_utc(str(dstate.get("snoozed_until") or ""))
    in_snooze = snoozed_until is not None and now < snoozed_until

    last_ts = str(dstate.get("last_dream_at") or "")
    last_sig_idx = int(dstate.get("last_signal_count") or 0)
    # Use append-order offset when available (immune to same-second UTC ties), filtering out already-deleted bloat/obsolete signals
    raw_new_signals = signals[last_sig_idx:] if last_sig_idx <= len(signals) and last_ts else [s for s in signals if str(s.get("at") or "") > last_ts]
    new_universal: list[dict[str, Any]] = []
    for s in raw_new_signals:
        if s.get("scope") != "universal":
            continue
        if s.get("kind") in {"bloat", "obsolete"}:
            del_at = deleted_timestamps.get((str(s.get("skill", "")), str(s.get("module", ""))))
            if del_at and del_at >= str(s.get("at", "")):
                continue
        new_universal.append(s)

    # Cold-start interval check: if dream never ran yet, measure age from oldest pending universal signal or B_t candidate
    anchor_dt = last_dream
    if anchor_dt is None:
        candidate_dts = [
            dt_obj
            for dt_obj in (
                [_parse_iso_utc(str(s.get("at") or "")) for s in new_universal]
                + [_parse_iso_utc(str(c.get("first_at") or "")) for c in prune_candidates]
            )
            if dt_obj is not None
        ]
        if candidate_dts:
            anchor_dt = min(candidate_dts)

    days_since_dream = round((now - anchor_dt).total_seconds() / 86400.0, 1) if anchor_dt else None
    interval_days = max(1, int(args.interval_days))
    reasons: list[str] = []
    if len(new_universal) >= DEFAULT_DREAM_SIGNAL_THRESHOLD:
        reasons.append(f"{len(new_universal)} new universal signal(s) accumulated since last dream")
    if mature_shadows:
        reasons.append(f"{len(mature_shadows)} shadow trial(s) reached maturity ({', '.join(s['id'] for s in mature_shadows)})")
    if prune_candidates:
        reasons.append(f"{len(prune_candidates)} module(s) flagged in Prune Set B_t")
    if days_since_dream is not None and days_since_dream >= interval_days and (new_universal or mature_shadows or prune_candidates or open_bloat_signals):
        reasons.append(f"{days_since_dream} days elapsed with pending consolidation items (interval={interval_days}d)")

    dream_due = bool(reasons) and not in_snooze

    staged_path: str | None = None
    if args.stage:
        disk_lines: list[str] = []
        if args.skills_root:
            sroot = Path(args.skills_root).expanduser().resolve()
            if not sroot.exists():
                print(f"ERROR: --skills-root not found: {sroot}", file=sys.stderr)
                return 1
            sdirs = [sroot] if (sroot / "SKILL.md").is_file() else sorted(p.parent for p in sroot.glob("*/SKILL.md"))
            if not sdirs and (sroot / "skills").is_dir():
                sdirs = sorted(p.parent for p in (sroot / "skills").glob("*/SKILL.md"))
            for sd in sdirs:
                rep = _check_skill_dir(sd)
                disk_lines.append(
                    f"- `{rep['skill']}` (v{rep['version']}): {rep['skill_md_lines']} lines | ok={rep['ok']} | errors={len(rep['errors'])}, warnings={len(rep['warnings'])}"
                )

        dreams_dir = state_dir / "dreams"
        dreams_dir.mkdir(parents=True, exist_ok=True)
        stamp = now.strftime("%Y%m%d")
        brief_path = dreams_dir / f"DREAM-{stamp}.md"

        md = [
            f"# CNS Evolve — Offline Dream Consolidation Brief ({stamp})",
            "",
            f"- **Generated (UTC)**: `{_utc_now()}`",
            f"- **Last Dream**: `{last_ts or 'never'}` | **Triggers**: {'; '.join(reasons) or 'manual stage'}",
            "- **Action Rule**: Review-then-adopt only. Prefer `DELETE > MERGE > MOVE > ADD`; never promote single-project tweaks.",
            "",
            f"## 1. Mature Shadow Trials Ready to Finalize ({len(mature_shadows)})",
        ]
        if mature_shadows:
            for sh in mature_shadows:
                md.append(
                    f"- `{sh['id']}` `{sh['skill']}/{sh['module']}` ({sh['op']}, {int(sh['delta_lines']):+d}L, {sh['elapsed_days']}d): {sh['hypothesis']} -> `cns_evolve.py shadow resolve --id {sh['id']} --outcome consolidated|reverted_load_bearing`"
                )
        else:
            md.append("- *(None ready yet)*")

        md.extend(["", f"## 2. RRSI Prune Set B_t Candidates ({len(prune_candidates)})"])
        if prune_candidates:
            for c in prune_candidates:
                md.append(f"- `{c['skill']}/{c['module']}` (net={c['net_lines']:+d}L): {'; '.join(c['reasons'])}")
        else:
            md.append("- *(None flagged in ledger)*")

        md.extend(["", f"## 3. New Universal Signals Since Last Dream ({len(new_universal)})"])
        if new_universal:
            for s in new_universal:
                md.append(
                    f"- `[{s['id']}]` `{s['skill']}/{s.get('module') or '-'}` ({s['kind']}, proj=`{s.get('project_tag') or '-'}`): {s['summary']}"
                )
        else:
            md.append("- *(None)*")

        sec_num = 4
        if disk_lines:
            md.extend(["", f"## {sec_num}. Zero-Token Skill Health Snapshot", *disk_lines])
            sec_num += 1

        md.extend(
            [
                "",
                f"## {sec_num}. Next Steps (Human-in-the-Loop)",
                "- Apply at most 1–2 bounded edits (deletions/simplifications enter a 14-day `shadow start` trial; universal bugs can be drafted via `cns_evolve.py draft-issue`).",
                "- Finish with `cns_evolve.py dream --complete` (or `--snooze 7` to defer).",
            ]
        )
        _atomic_write_text(brief_path, "\n".join(md) + "\n")
        staged_path = str(brief_path)

    payload = {
        "dream_due": dream_due,
        "in_snooze": in_snooze,
        "snoozed_until": dstate.get("snoozed_until"),
        "days_since_dream": days_since_dream,
        "new_universal_signals": len(new_universal),
        "prune_set_B_t_count": len(prune_candidates),
        "mature_shadows": [s["id"] for s in mature_shadows],
        "reasons": reasons,
        "staged_brief": staged_path,
    }
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        if staged_path:
            print(f"Staged offline Dream Consolidation brief -> {staged_path}")
        elif dream_due:
            print(f"DREAM DUE: {'; '.join(reasons)}.")
            print("Ask the user gently in 1 sentence at a natural pause, or run 'cns_evolve.py dream --stage'.")
        else:
            note = f" (snoozed until {dstate['snoozed_until']})" if in_snooze else ""
            print(
                f"No dream consolidation needed right now{note} "
                f"(new_universal={len(new_universal)}, B_t={len(prune_candidates)}, mature_shadows={len(mature_shadows)})."
            )
    return 0


# ---------------------------------------------------------------------------
# CLI Parser
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--state-dir",
        default=argparse.SUPPRESS,
        help="User-level RSI ledger directory (defaults to ~/.cns-evolve or $CNS_EVOLVE_HOME).",
    )

    p = argparse.ArgumentParser(
        prog="cns_evolve.py",
        description="Zero-dependency Harness RSI health check, anti-overfitting ledger, pruning audit, and scrubbed GitHub issue drafter.",
    )
    p.add_argument("--state-dir", default=None, help="User-level RSI ledger directory (defaults to ~/.cns-evolve or $CNS_EVOLVE_HOME).")
    sub = p.add_subparsers(dest="command", required=True)

    sp = sub.add_parser("check", parents=[common], help="Zero-token structural, line-budget, broken-link, and privacy check for one or all skills.")
    sp.add_argument("target", help="Skill directory or skills root directory.")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_check)

    sp = sub.add_parser("signal", parents=[common], help="Log a real friction/bug/bloat/obsolete signal with 3-layer scope classification.")
    sp.add_argument("--skill", required=True)
    sp.add_argument("--module", default="", help="Section or script component implicated.")
    sp.add_argument("--scope", choices=("project", "personal", "universal"), required=True)
    sp.add_argument("--kind", choices=("bug", "friction", "bloat", "obsolete"), required=True)
    sp.add_argument("--project-tag", default="", help="Anonymous project tag (used to count cross-project recurrence).")
    sp.add_argument("--evidence", default="", help="Exact file:line or command evidence.")
    sp.add_argument("--summary", required=True)
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_signal)

    sp = sub.add_parser("record-edit", parents=[common], help="Record a local RSI edit into History L_t with RRSI/Darwin anti-bloat validation.")
    sp.add_argument("--skill", required=True)
    sp.add_argument("--module", required=True)
    sp.add_argument("--op", choices=("delete", "merge", "move", "add"), required=True)
    sp.add_argument("--hypothesis", required=True)
    sp.add_argument("--delta-lines", type=int, required=True, help="Net line change (negative means shorter).")
    sp.add_argument("--bundle-count", type=int, default=1, help="Number of independent edits bundled in this candidate (>=1).")
    sp.add_argument("--gain", choices=("clear", "marginal", "tie", "none", "negative"), required=True)
    sp.add_argument("--verdict", choices=("kept", "reverted"), required=True)
    sp.add_argument("--evidence", default="")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_record_edit)

    sp = sub.add_parser("history", parents=[common], help="Inspect RRSI edit history L_t and universal signals to avoid repeating falsified edits.")
    sp.add_argument("--skill", default="", help="Optional skill filter.")
    sp.add_argument("--limit", type=int, default=20)
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_history)

    sp = sub.add_parser("prune-audit", parents=[common], help="Surface Google RRSI Prune Set B_t (zero-yield/bloat/obsolete modules to delete).")
    sp.add_argument("--skill", default="", help="Optional skill filter.")
    sp.add_argument("--skills-root", default="", help="Optional disk path to skills directory for live size audit.")
    sp.add_argument("--window", type=int, default=10, help="Per-skill recent round window n_prune (default: 10).")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_prune_audit)

    # shadow (long-horizon zero-cost real-usage trial)
    sp = sub.add_parser("shadow", parents=[common], help="Manage long-horizon shadow trials (default 14d of real usage, zero extra eval cost).")
    ssub = sp.add_subparsers(dest="shadow_cmd", required=True)

    sh_start = ssub.add_parser("start", parents=[common], help="Start passive shadow observation for a pruning/simplification edit.")
    sh_start.add_argument("--skill", required=True)
    sh_start.add_argument("--module", required=True)
    sh_start.add_argument("--op", choices=("delete", "merge", "move"), default="delete")
    sh_start.add_argument("--delta-lines", type=int, required=True, help="Must be negative (< 0) for pruning/simplification.")
    sh_start.add_argument("--window-days", type=int, default=DEFAULT_SHADOW_DAYS, help="Passive observation horizon in days (default: 14).")
    sh_start.add_argument("--commit", default="", help="Optional git commit hash for instant revert.")
    sh_start.add_argument("--hypothesis", required=True)
    sh_start.add_argument("--json", action="store_true")
    sh_start.set_defaults(func=cmd_shadow)

    sh_list = ssub.add_parser("list", parents=[common], help="List active or mature shadow trials.")
    sh_list.add_argument("--skill", default="")
    sh_list.add_argument("--all", action="store_true", help="Include resolved trials.")
    sh_list.add_argument("--json", action="store_true")
    sh_list.set_defaults(func=cmd_shadow)

    sh_res = ssub.add_parser("resolve", parents=[common], help="Finalize a shadow trial and sync outcome into RRSI history.jsonl.")
    sh_res.add_argument("--id", required=True)
    sh_res.add_argument("--outcome", choices=("consolidated", "reverted_load_bearing"), required=True)
    sh_res.add_argument("--force", action="store_true", help="Allow consolidation before the observation window ends.")
    sh_res.add_argument("--notes", default="")
    sh_res.add_argument("--json", action="store_true")
    sh_res.set_defaults(func=cmd_shadow)

    # dream (offline consolidation cycle)
    sp = sub.add_parser("dream", parents=[common], help="Offline Dream Consolidation: zero-token readiness check, staged brief, snooze, or complete.")
    sp.add_argument("--check", action="store_true", help="Zero-token check whether offline consolidation is due (default).")
    sp.add_argument("--stage", action="store_true", help="Write a reviewable offline DREAM-<date>.md consolidation brief (safe for cron/scheduled runs).")
    sp.add_argument("--skills-root", default="", help="Optional skills directory to include in staged brief.")
    sp.add_argument("--interval-days", type=int, default=DEFAULT_DREAM_INTERVAL_DAYS, help="Dream cadence in days (default: 14).")
    sp.add_argument("--snooze", type=int, default=None, help="Defer dream reminders for N positive days.")
    sp.add_argument("--complete", action="store_true", help="Mark current dream consolidation cycle finished.")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_dream)

    sp = sub.add_parser("scrub", parents=[common], help="Scan a file for leaked credentials, local user paths, emails, or LAN IPs.")
    sp.add_argument("file")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_scrub)

    sp = sub.add_parser("draft-issue", parents=[common], help="Generate a scrubbed, evidence-backed upstream GitHub issue + minimal fix proposal.")
    sp.add_argument("--repo", default=DEFAULT_UPSTREAM_REPO)
    sp.add_argument("--skill", required=True)
    sp.add_argument("--skill-dir", default="", help="Optional local skill directory to read exact version.")
    sp.add_argument("--title", required=True)
    sp.add_argument("--problem", required=True)
    sp.add_argument("--repro", required=True, help="Minimal synthetic reproduction (no private data).")
    sp.add_argument("--why-universal", required=True, help="Why this applies across unfamiliar projects/domains.")
    sp.add_argument("--net-complexity", default="0 lines (merge/fix)", help="Expected net line/complexity change.")
    sp.add_argument("--proposal", required=True, help="Concrete minimal fix proposal.")
    sp.add_argument("--evidence", default="")
    sp.add_argument("--agent", default="")
    sp.add_argument("--out", default="", help="Optional output markdown file path for the issue body.")
    sp.add_argument("--check-duplicates", action="store_true", help="Query GitHub via `gh` for similar open/closed issues.")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_draft_issue)

    return p


def _maybe_trigger_auto_update() -> None:
    try:
        import time

        if "unittest" in sys.modules or "pytest" in sys.modules:
            return
        if os.environ.get("CNS_AUTO_UPDATE", "").strip().lower() in {"0", "false", "off", "no"}:
            return
        sdir = _default_state_dir(None)
        reg_path = sdir / "installs.json"
        updater_py = sdir / "updater.py"
        if not (reg_path.is_file() and updater_py.is_file()):
            return
        reg = json.loads(reg_path.read_text(encoding="utf-8"))
        if not isinstance(reg, dict) or not reg.get("auto_update", True):
            return
        interval_sec = max(1, int(reg.get("interval_days", 7))) * 86400.0
        ust_path = sdir / "update_state.json"
        ust = json.loads(ust_path.read_text(encoding="utf-8")) if ust_path.is_file() else {}
        now = time.time()
        if (now - float(ust.get("last_checked_at") or 0.0) < interval_sec) or (
            now - float(ust.get("last_attempt_at") or 0.0) < min(interval_sec, 21600.0)
        ):
            return
        popen_kw: dict[str, Any] = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
        if os.name == "nt":
            popen_kw["creationflags"] = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        else:
            popen_kw["start_new_session"] = True
        subprocess.Popen([sys.executable, "-B", str(updater_py), "--update", "--if-due", "--quiet"], **popen_kw)
    except Exception:
        pass


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        rc = int(args.func(args))
    except (FileNotFoundError, ValueError, json.JSONDecodeError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    _maybe_trigger_auto_update()
    return rc


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Zero-dependency installer for cns-skills across AI coding and research agents (Python 3.9+)."""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKILLS_SRC = ROOT / "skills"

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


def _agent_roots() -> dict[str, Path]:
    home = Path.home()
    return {
        "claude": home / ".claude" / "skills",
        "codex": home / ".codex" / "skills",
        "antigravity": home / ".gemini" / "config" / "skills",
        "cursor": home / ".cursor" / "skills",
        "agents": home / ".agents" / "skills",
    }


def _read_skill_version(skill_dir: Path) -> str:
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return "unknown"
    text = skill_md.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r'^\s*version:\s*["\']?([^"\'\n]+)["\']?', text, re.MULTILINE)
    return m.group(1).strip() if m else "unknown"


def _copy_clean_skill(src: Path, dst: Path) -> int:
    if dst.exists() or dst.is_symlink():
        if dst.is_symlink() or dst.is_file():
            dst.unlink()
        else:
            shutil.rmtree(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo", ".DS_Store", "*.tmp", "*.bak")
    shutil.copytree(src, dst, ignore=ignore)
    return sum(1 for p in dst.rglob("*") if p.is_file())


def resolve_destinations(target: str, workspace: Path | None) -> list[Path]:
    if workspace is not None:
        return [workspace.resolve() / ".agents" / "skills"]
    roots = _agent_roots()
    if target == "all":
        return list(roots.values())
    if target == "auto":
        detected = [p for p in roots.values() if p.exists() or p.parent.exists()]
        if detected:
            return detected
        return [roots["claude"], roots["codex"]]
    if target not in roots:
        raise ValueError(f"Unknown target '{target}'. Choices: auto, all, {', '.join(roots)}")
    return [roots[target]]


def install_skills(
    skill_choice: str = "all",
    target: str = "auto",
    workspace: Path | None = None,
    uninstall: bool = False,
) -> list[tuple[str, Path, int]]:
    skill_names = SKILL_ALIASES[skill_choice]
    destinations = resolve_destinations(target=target, workspace=workspace)
    actions: list[tuple[str, Path, int]] = []

    for dest_root in destinations:
        for name in skill_names:
            dst = dest_root / name
            for legacy_name in LEGACY_RENAMES.get(name, ()):
                legacy_dst = dest_root / legacy_name
                if legacy_dst.exists() or legacy_dst.is_symlink():
                    if legacy_dst.is_symlink() or legacy_dst.is_file():
                        legacy_dst.unlink()
                    else:
                        shutil.rmtree(legacy_dst)
                    actions.append(("removed", legacy_dst, 0))
            if uninstall:
                if dst.exists() or dst.is_symlink():
                    if dst.is_symlink() or dst.is_file():
                        dst.unlink()
                    else:
                        shutil.rmtree(dst)
                    actions.append(("removed", dst, 0))
                continue
            src = SKILLS_SRC / name
            if not (src / "SKILL.md").is_file():
                raise FileNotFoundError(f"Missing bundled skill at {src}")
            n_files = _copy_clean_skill(src, dst)
            actions.append(("installed", dst, n_files))
    return actions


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
        "--list",
        action="store_true",
        help="List bundled skills, versions, and detected agent destinations without modifying files.",
    )
    parser.add_argument(
        "--uninstall",
        action="store_true",
        help="Remove installed CNS skill directories from the resolved target(s).",
    )
    args = parser.parse_args(argv)

    if args.list:
        print("Bundled CNS Skills:")
        for name in SKILL_ALIASES["all"]:
            sdir = SKILLS_SRC / name
            print(f"  - {name} (v{_read_skill_version(sdir)}) -> {sdir}")
        print("\nAgent Directories:")
        for k, path in _agent_roots().items():
            status = "detected" if (path.exists() or path.parent.exists()) else "not detected"
            print(f"  - {k:12s}: {path} [{status}]")
        return 0

    try:
        actions = install_skills(
            skill_choice=args.skill,
            target=args.target,
            workspace=args.workspace,
            uninstall=args.uninstall,
        )
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if not actions:
        print("No matching installed CNS skill directories found to remove.")
        return 0

    for verb, path, n_files in actions:
        if verb == "installed":
            print(f"Installed {path.name} ({n_files} files) -> {path}")
        else:
            print(f"Removed {path.name} from {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

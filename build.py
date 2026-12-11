#!/usr/bin/env python3
"""Deterministic release packager creating ZIP bundles and SHA256SUMS.txt in dist/ (Python 3.9+)."""

from __future__ import annotations

import argparse
import hashlib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKILLS_DIR = ROOT / "skills"
EXPECTED_FILE_COUNTS = {
    "cns-research-skill": 8,
    "cns-results-figure-skill": 16,
    "cns-writing-skill": 7,
    "cns-evolve-skill": 6,
}
FIXED_ZIP_DT = (2026, 1, 1, 0, 0, 0)


def _iter_clean_files(skill_dir: Path) -> list[Path]:
    return sorted(
        p
        for p in skill_dir.rglob("*")
        if p.is_file()
        and "__pycache__" not in p.parts
        and p.suffix.lower() not in {".pyc", ".pyo"}
        and p.name != ".DS_Store"
    )


def build_release(dist_dir: Path | None = None, verify_counts: bool = True) -> dict[str, Path]:
    out_dir = (dist_dir or (ROOT / "dist")).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    built: dict[str, Path] = {}
    checksum_lines: list[str] = []

    for skill_name, expected_count in EXPECTED_FILE_COUNTS.items():
        src_dir = SKILLS_DIR / skill_name
        if not (src_dir / "SKILL.md").is_file():
            raise FileNotFoundError(f"Missing skill directory: {src_dir}")
        files = _iter_clean_files(src_dir)
        if verify_counts and len(files) != expected_count:
            raise AssertionError(
                f"{skill_name}: expected {expected_count} files, found {len(files)}: "
                f"{[p.relative_to(src_dir).as_posix() for p in files]}"
            )

        zip_path = out_dir / f"{skill_name}.zip"
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for fpath in files:
                arcname = f"{skill_name}/{fpath.relative_to(src_dir).as_posix()}"
                zinfo = zipfile.ZipInfo(filename=arcname, date_time=FIXED_ZIP_DT)
                zinfo.compress_type = zipfile.ZIP_DEFLATED
                zinfo.external_attr = 0o644 << 16
                zf.writestr(zinfo, fpath.read_bytes())

        with zipfile.ZipFile(zip_path, "r") as zf:
            bad = zf.testzip()
            if bad is not None:
                raise AssertionError(f"Corrupted ZIP member '{bad}' in {zip_path}")

        digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
        checksum_lines.append(f"{digest}  {zip_path.name}")
        built[skill_name] = zip_path
        print(f"Built {zip_path.name}: {len(files)} files, {zip_path.stat().st_size} bytes, sha256={digest[:12]}...")

    sha_path = out_dir / "SHA256SUMS.txt"
    sha_path.write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")
    built["SHA256SUMS.txt"] = sha_path
    return built


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist-dir", type=Path, default=ROOT / "dist", help="Destination directory for built release archives.")
    args = parser.parse_args(argv)
    build_release(dist_dir=args.dist_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

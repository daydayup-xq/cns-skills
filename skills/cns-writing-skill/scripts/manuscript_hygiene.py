#!/usr/bin/env python3
"""
Stdlib-only manuscript hygiene and figure-handoff ingestion utility for cns-writing-skill.

Modes:
1. --scan-handoff <dir>:
   Discover figure-handoff packages (`00_START_HERE_AI_GUIDE.md`, `01_OVERALL_STORY_AND_PLAN.md`,
   `STORY_OUTLINE.md`, `02_DATA_RESOURCES.md`, `DATA_RESOURCES.md`, `Fig*/README.md`,
   `Fig*/FIGURE_LEGENDS.md`, `Fig*/Extended_Data/`, `Fig*/Source_Data/INDEX.csv`).
2. <draft_files...> [--tex-log <log_path>] [--allow-em-dash] [--allow-backticks] [--json]:
   Audit manuscript prose for word counts, em-dashes, stray Markdown backticks in LaTeX,
   unresolved placeholders ([VERIFY], TODO, FIXME, TBD), monotonic Fig/Panel/Supp citation
   order across files, and optional LaTeX compiler log errors/warnings.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


def _fig_num_key(name: str) -> tuple[int, str]:
    m = re.search(r"(\d+)", name)
    return (int(m.group(1)) if m else 999999, name)


def scan_handoff(root_dir: str | Path) -> dict[str, Any]:
    """Scan a handoff package or project directory for structured figure & story docs."""
    root = Path(root_dir).resolve()
    candidates = [root]
    if (root / "figures_final").is_dir():
        candidates.append(root / "figures_final")

    # Prefer the directory that directly contains Fig* folders or 00_START_HERE_AI_GUIDE.md
    base = root
    for cand in candidates:
        if any(cand.glob("Fig[0-9]*")) or (cand / "00_START_HERE_AI_GUIDE.md").is_file():
            base = cand
            break

    def _find_first(names: list[str]) -> str | None:
        for d in (base, root):
            for n in names:
                p = d / n
                if p.is_file():
                    return str(p)
        return None

    guide_doc = _find_first(["00_START_HERE_AI_GUIDE.md"])
    story_doc = _find_first(["01_OVERALL_STORY_AND_PLAN.md", "STORY_OUTLINE.md"])
    resource_doc = _find_first(["02_DATA_RESOURCES.md", "DATA_RESOURCES.md"])
    blueprint_doc = _find_first(["MANUSCRIPT_BLUEPRINT.md"])

    fig_dirs = sorted(
        [p for p in base.iterdir() if p.is_dir() and re.match(r"^Fig\d+$", p.name)],
        key=lambda p: _fig_num_key(p.name),
    )

    figures: list[dict[str, Any]] = []
    for fd in fig_dirs:
        readme_p = fd / "README.md"
        legend_p = fd / "FIGURE_LEGENDS.md"
        ed_dir = fd / "Extended_Data"
        ed_pdfs = sorted([p.name for p in ed_dir.glob("*.pdf")]) if ed_dir.is_dir() else []

        title = fd.name
        sections: list[str] = []
        if readme_p.is_file():
            rtxt = readme_p.read_text(encoding="utf-8", errors="ignore")
            m = re.search(r"^#\s+(.+)$", rtxt, re.MULTILINE)
            if m:
                title = m.group(1).strip()
            sections = [h.strip() for h in re.findall(r"^##\s+(.+)$", rtxt, re.MULTILINE)]

        figures.append(
            {
                "fig_id": fd.name,
                "path": str(fd),
                "has_main_pdf": (fd / "Main.pdf").is_file(),
                "has_main_png": (fd / "Main.png").is_file(),
                "has_readme": readme_p.is_file(),
                "readme_path": str(readme_p) if readme_p.is_file() else None,
                "readme_title": title,
                "readme_sections": sections,
                "has_legend": legend_p.is_file(),
                "legend_path": str(legend_p) if legend_p.is_file() else None,
                "extended_data_pdfs": ed_pdfs,
                "has_source_index": (fd / "Source_Data" / "INDEX.csv").is_file(),
            }
        )

    return {
        "scanned_root": str(root),
        "active_handoff_dir": str(base),
        "guide_doc": guide_doc,
        "story_doc": story_doc,
        "data_resources_doc": resource_doc,
        "blueprint_doc": blueprint_doc,
        "figure_count": len(figures),
        "figures": figures,
    }


def _strip_tex_non_prose(text: str) -> tuple[str, list[tuple[int, str]]]:
    """Extract document body if present and strip comments/verbatim for clean line checks."""
    lines = text.splitlines()
    in_doc = not any(r"\begin{document}" in ln for ln in lines)
    in_verbatim = False
    clean_lines: list[tuple[int, str]] = []
    prose_parts: list[str] = []

    for idx, ln in enumerate(lines, start=1):
        if not in_doc:
            if r"\begin{document}" in ln:
                in_doc = True
            continue
        if r"\end{document}" in ln:
            break
        if re.search(r"\\begin\{(verbatim|lstlisting|minted)\}", ln):
            in_verbatim = True
            continue
        if re.search(r"\\end\{(verbatim|lstlisting|minted)\}", ln):
            in_verbatim = False
            continue
        if in_verbatim:
            continue

        # Strip unescaped % comments
        no_comment = re.sub(r"(?<!\\)%.*$", "", ln)
        if not no_comment.strip():
            continue
        clean_lines.append((idx, no_comment))
        # For word counting, strip common LaTeX control sequences without dropping text args
        stripped_cmd = re.sub(r"\\[A-Za-z@]+\*?(?:\[[^\]]*\])?", " ", no_comment)
        prose_parts.append(stripped_cmd)

    return "\n".join(prose_parts), clean_lines


def _strip_md_non_prose(text: str) -> tuple[str, list[tuple[int, str]]]:
    """Strip YAML frontmatter and fenced code blocks from Markdown/plain text."""
    lines = text.splitlines()
    start_idx = 0
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                start_idx = i + 1
                break

    in_fence = False
    clean_lines: list[tuple[int, str]] = []
    prose_parts: list[str] = []
    for idx in range(start_idx, len(lines)):
        ln = lines[idx]
        line_no = idx + 1
        if re.match(r"^\s*(```|~~~)", ln):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        clean_lines.append((line_no, ln))
        prose_parts.append(ln)

    return "\n".join(prose_parts), clean_lines


# Single-pass citation matcher: distinguishes Supp/ED figures from Main figures accurately
CITATION_RE = re.compile(
    r"(?P<prefix>(?:Supplementary|Extended\s+Data|Supp\.?)\s+Fig(?:ures?|s?\.?)?|Fig(?:ures?|s?\.?)?)\s*"
    r"(?P<supp_s>S)?(?P<num>\d+)(?P<p1>[a-z])?(?:\s*[-–]\s*(?P<p2>[a-z]))?",
    re.IGNORECASE,
)

PLACEHOLDER_RE = re.compile(r"(\[VERIFY\]|\b(?:TODO|FIXME|TBD)\b)")
LATEX_CITE_RE = re.compile(r"\\cite[A-Za-z*]*\*?(?:\[[^\]]*\])*\{([^}]+)\}")
MD_CITE_BRACKET_RE = re.compile(r"\[([^\]\n]*@[A-Za-z0-9_.:-]+[^\]\n]*)\]")


def _parse_bibtex(bib_text: str) -> dict[str, dict[str, str]]:
    """Lightweight stdlib BibTeX parser tracking brace depth safely across nested braces."""
    entries: dict[str, dict[str, str]] = {}
    i, n = 0, len(bib_text)
    while i < n:
        at = bib_text.find("@", i)
        if at == -1:
            break
        m = re.match(r"@([A-Za-z]+)\s*([{(])", bib_text[at:])
        if not m:
            i = at + 1
            continue
        etype = m.group(1).lower()
        open_ch = m.group(2)
        close_ch = "}" if open_ch == "{" else ")"
        pos = at + m.end()
        depth = 1
        while pos < n and depth > 0:
            ch = bib_text[pos]
            if ch == open_ch:
                depth += 1
            elif ch == close_ch:
                depth -= 1
            pos += 1
        block = bib_text[at + m.end() : max(at + m.end(), pos - 1)]
        i = pos
        if etype in {"comment", "preamble", "string"} or "," not in block:
            continue
        key, body = block.split(",", 1)
        cite_key = key.strip()
        if not cite_key:
            continue
        rec: dict[str, str] = {"type": etype}
        for field in ("title", "year", "doi", "author"):
            fm = re.search(
                rf"\b{field}\s*=\s*(?:\{{((?:[^{{}}]|\{{[^{{}}]*\}})*)\}}|\"([^\"]*)\"|(\d{{4}}))",
                body,
                re.IGNORECASE | re.DOTALL,
            )
            if fm:
                raw_val = fm.group(1) or fm.group(2) or fm.group(3) or ""
                rec[field] = re.sub(r"\s+", " ", raw_val.replace("{", "").replace("}", "")).strip()
        entries[cite_key] = rec
    return entries


def _extract_line_citations(line: str, is_tex: bool) -> list[str]:
    keys: list[str] = []
    for m in LATEX_CITE_RE.finditer(line):
        for k in m.group(1).split(","):
            ck = k.strip()
            if ck:
                keys.append(ck)
    if not is_tex:
        for bm in MD_CITE_BRACKET_RE.finditer(line):
            for km in re.finditer(r"(?<![A-Za-z0-9._%+-])@([A-Za-z0-9_.:-]+)", bm.group(1)):
                keys.append(km.group(1))
    return keys


def _verify_doi_year_crossref(doi: str, timeout: float = 4.0) -> tuple[str, int | None]:
    """Query CrossRef public metadata API using stdlib urllib. Returns (status, pub_year)."""
    clean_doi = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", doi.strip(), flags=re.IGNORECASE)
    url = f"https://api.crossref.org/works/{urllib.parse.quote(clean_doi, safe='')}"
    req = urllib.request.Request(url, headers={"User-Agent": "cns-writing-skill/2.3 (mailto:anonymous@example.org)"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            msg = data.get("message", {})
            for field in ("published-print", "published-online", "published", "issued", "created"):
                parts = msg.get(field, {}).get("date-parts", [])
                if parts and parts[0]:
                    return ("ok", int(parts[0][0]))
            return ("ok", None)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return ("not_found", None)
        return ("offline", None)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return ("offline", None)


def check_drafts(
    file_paths: list[str | Path],
    tex_log: str | Path | None = None,
    bib_path: str | Path | None = None,
    verify_doi: bool = False,
    disallow_em_dash: bool = False,
    strict_order: bool = False,
    allow_backticks: bool = False,
) -> dict[str, Any]:
    """
    Run mechanical hygiene, monotonic reference checks, and optional TeX log audits.

    Separates blocking `errors` (exit 1) from advisory `warnings` (exit 0):
    - Hard errors: missing files, unresolved [VERIFY]/TODO/FIXME/TBD, stray Markdown
      backticks inside LaTeX prose, TeX undefined citations/errors, em-dashes when
      `--disallow-em-dash` is passed, and numbering violations when `--strict-order` is passed.
    - Advisory warnings: excessive em-dash density (>3 per 1,000 words), figure/panel
      order jumps during single-section checks, and TeX Overfull \\hbox warnings.
    """
    per_file: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    total_words = 0

    em_dash_hits: list[tuple[str, int, str]] = []
    seen_main_figs: list[int] = []
    seen_supp_figs: list[int] = []
    seen_panels_by_fig: dict[int, list[str]] = {}
    cited_keys_ordered: list[tuple[str, int, str]] = []

    for raw_path in file_paths:
        p = Path(raw_path).resolve()
        if not p.is_file():
            errors.append({"file": str(raw_path), "line": 0, "kind": "missing_file", "detail": f"File not found: {p}"})
            continue

        content = p.read_text(encoding="utf-8", errors="ignore")
        is_tex = p.suffix.lower() in {".tex", ".ltx"}
        if is_tex:
            prose_for_words, clean_lines = _strip_tex_non_prose(content)
        else:
            prose_for_words, clean_lines = _strip_md_non_prose(content)

        words = re.findall(r"\b[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*\b", prose_for_words)
        wcount = len(words)
        total_words += wcount
        per_file.append({"file": str(p), "words": wcount})

        for line_no, ln in clean_lines:
            # Em-dash tracking
            if "\u2014" in ln:
                em_dash_hits.append((str(p), line_no, "Unicode em-dash (—) found."))
            elif is_tex and "---" in ln:
                em_dash_hits.append((str(p), line_no, "LaTeX triple-hyphen em-dash (---) found."))
            elif not is_tex and not re.match(r"^\s*\|[\s:\-\|]+\|\s*$", ln) and not re.match(r"^\s*---\s*$", ln):
                if re.search(r"\S\s*---\s*\S", ln):
                    em_dash_hits.append((str(p), line_no, "Triple-hyphen em-dash (---) found in prose."))

            # Stray Markdown backticks inside LaTeX prose (safe for TeX quote pairs `quote' / ``quote'')
            if not allow_backticks and re.search(r"`[^`\n']{1,80}`", ln):
                if is_tex:
                    errors.append({"file": str(p), "line": line_no, "kind": "stray_backtick", "detail": "Markdown backtick span (`...`) inside LaTeX prose."})

            # Unresolved placeholders
            pm = PLACEHOLDER_RE.search(ln)
            if pm:
                errors.append({"file": str(p), "line": line_no, "kind": "placeholder", "detail": f"Unresolved marker '{pm.group(1)}'."})

            for ck in _extract_line_citations(ln, is_tex=is_tex):
                cited_keys_ordered.append((str(p), line_no, ck))

            # Monotonic figure, panel, and supplementary citation check
            order_bucket = errors if strict_order else warnings
            for m in CITATION_RE.finditer(ln):
                prefix = m.group("prefix").lower()
                is_supp = bool(m.group("supp_s")) or ("supp" in prefix) or ("extended" in prefix)
                num = int(m.group("num"))

                if is_supp:
                    if seen_supp_figs and num not in seen_supp_figs:
                        first_supp = seen_supp_figs[0]
                        max_prev = max(seen_supp_figs)
                        # In mid-paper single-section mode, back-referencing an earlier S1..S(k-1) figure is normal
                        if strict_order or num >= first_supp:
                            if num < max_prev:
                                order_bucket.append(
                                    {
                                        "file": str(p),
                                        "line": line_no,
                                        "kind": "non_monotonic_supp",
                                        "detail": f"Supplementary Fig. S{num} first introduced after S{max_prev}.",
                                    }
                                )
                            elif num > max_prev + 1:
                                order_bucket.append(
                                    {
                                        "file": str(p),
                                        "line": line_no,
                                        "kind": "skipped_supp_fig",
                                        "detail": f"Supplementary Fig. S{num} first introduced before S{max_prev + 1}.",
                                    }
                                )
                    if num not in seen_supp_figs:
                        seen_supp_figs.append(num)
                else:
                    if seen_main_figs and num not in seen_main_figs:
                        first_main = seen_main_figs[0]
                        max_prev = max(seen_main_figs)
                        # In mid-paper single-section mode, back-referencing an earlier Fig. 1..(k-1) is normal
                        if strict_order or num >= first_main:
                            if num < max_prev:
                                order_bucket.append(
                                    {
                                        "file": str(p),
                                        "line": line_no,
                                        "kind": "non_monotonic_fig",
                                        "detail": f"Fig. {num} first introduced after Fig. {max_prev}.",
                                    }
                                )
                            elif num > max_prev + 1:
                                order_bucket.append(
                                    {
                                        "file": str(p),
                                        "line": line_no,
                                        "kind": "skipped_main_fig",
                                        "detail": f"Fig. {num} first introduced before Fig. {max_prev + 1}.",
                                    }
                                )
                    if num not in seen_main_figs:
                        seen_main_figs.append(num)

                    p1 = m.group("p1")
                    p2 = m.group("p2")
                    if p1 and p1.islower():
                        panel_list = seen_panels_by_fig.setdefault(num, [])
                        if panel_list and p1 not in panel_list and p1 < max(panel_list):
                            order_bucket.append(
                                {
                                    "file": str(p),
                                    "line": line_no,
                                    "kind": "non_monotonic_panel",
                                    "detail": f"Fig. {num}{p1} first introduced after Fig. {num}{max(panel_list)}.",
                                }
                            )
                        for ch_ord in range(ord(p1), ord(p2) + 1 if (p2 and p2.islower() and p2 >= p1) else ord(p1) + 1):
                            ch = chr(ch_ord)
                            if ch not in panel_list:
                                panel_list.append(ch)

    if disallow_em_dash:
        for fstr, lno, det in em_dash_hits:
            errors.append({"file": fstr, "line": lno, "kind": "em_dash", "detail": det})
    else:
        density_cap = max(2, int(total_words * 3 / 1000))
        if len(em_dash_hits) > density_cap:
            f0, l0, _ = em_dash_hits[0]
            warnings.append(
                {
                    "file": f0,
                    "line": l0,
                    "kind": "high_em_dash_density",
                    "detail": f"Found {len(em_dash_hits)} em-dashes across {total_words} words (advisory threshold <= {density_cap}).",
                }
            )

    tex_warnings: list[str] = []
    if tex_log is not None:
        lp = Path(tex_log).resolve()
        if not lp.is_file():
            errors.append({"file": str(tex_log), "line": 0, "kind": "missing_tex_log", "detail": f"TeX log not found: {lp}"})
        else:
            log_txt = lp.read_text(encoding="utf-8", errors="ignore")
            for ln in log_txt.splitlines():
                if re.search(r"(LaTeX Warning: (Citation|Reference) .* undefined|^!\s+)", ln):
                    errors.append({"file": str(lp), "line": 0, "kind": "tex_log_error", "detail": ln.strip()})
                elif "Overfull \\hbox" in ln:
                    tex_warnings.append(ln.strip())
                    warnings.append({"file": str(lp), "line": 0, "kind": "tex_overfull_hbox", "detail": ln.strip()})

    bib_summary: dict[str, Any] | None = None
    if bib_path is not None:
        bp = Path(bib_path).resolve()
        if not bp.is_file():
            errors.append({"file": str(bib_path), "line": 0, "kind": "missing_bib_file", "detail": f"BibTeX file not found: {bp}"})
        else:
            bib_entries = _parse_bibtex(bp.read_text(encoding="utf-8", errors="ignore"))
            cited_set: set[str] = set()
            seen_missing: set[str] = set()
            for fstr, lno, ck in cited_keys_ordered:
                cited_set.add(ck)
                if ck not in bib_entries and ck not in seen_missing:
                    seen_missing.add(ck)
                    errors.append({"file": fstr, "line": lno, "kind": "missing_bib_key", "detail": f"Citation key '{ck}' not found in {bp.name}."})

            uncited = sorted(k for k in bib_entries if k not in cited_set)
            for k in uncited:
                warnings.append({"file": str(bp), "line": 0, "kind": "uncited_bib_key", "detail": f"BibTeX key '{k}' is uncited in audited drafts."})

            for k, rec in sorted(bib_entries.items()):
                if not rec.get("title") or not rec.get("year"):
                    warnings.append({"file": str(bp), "line": 0, "kind": "incomplete_bib_entry", "detail": f"BibTeX key '{k}' lacks title or year."})

            doi_checked = 0
            if verify_doi:
                for k, rec in sorted(bib_entries.items()):
                    if k not in cited_set:
                        continue
                    doi_val = rec.get("doi", "").strip()
                    if not doi_val or doi_checked >= 50:
                        continue
                    doi_checked += 1
                    st, cr_year = _verify_doi_year_crossref(doi_val)
                    if st == "not_found":
                        errors.append({"file": str(bp), "line": 0, "kind": "invalid_doi", "detail": f"DOI not found on CrossRef for '{k}': {doi_val}"})
                    elif st == "offline":
                        warnings.append({"file": str(bp), "line": 0, "kind": "doi_check_offline_skipped", "detail": "CrossRef API unreachable; skipped online DOI verification."})
                        break
                    elif cr_year is not None and rec.get("year", "").isdigit():
                        byear = int(rec["year"])
                        if abs(cr_year - byear) > 1:
                            warnings.append({"file": str(bp), "line": 0, "kind": "doi_metadata_mismatch", "detail": f"BibTeX year {byear} differs from CrossRef year {cr_year} for '{k}'."})

            bib_summary = {
                "bib_file": str(bp),
                "total_entries": len(bib_entries),
                "cited_unique": len(cited_set),
                "uncited_count": len(uncited),
                "doi_checked": doi_checked,
            }

    combined_issues = errors + warnings
    return {
        "ok": len(errors) == 0,
        "total_words": total_words,
        "files": per_file,
        "main_figures_order": seen_main_figs,
        "supp_figures_order": seen_supp_figs,
        "panels_order": {f"Fig{k}": v for k, v in sorted(seen_panels_by_fig.items())},
        "bib_summary": bib_summary,
        "errors": errors,
        "warnings": warnings,
        "issues": combined_issues,
        "tex_warnings": tex_warnings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Manuscript hygiene & handoff-scanner helper.")
    parser.add_argument("files", nargs="*", help="Manuscript draft files (.tex, .md, .txt) in section order.")
    parser.add_argument("--scan-handoff", metavar="DIR", help="Scan figure-handoff directory for READMEs, story, and resources.")
    parser.add_argument("--tex-log", metavar="LOG", help="Optional LaTeX build log to check for undefined citations/errors.")
    parser.add_argument("--bib", metavar="BIB", help="Optional BibTeX file to cross-check cited vs uncited keys.")
    parser.add_argument("--verify-doi", action="store_true", help="Optionally verify cited DOIs against CrossRef (graceful offline fallback).")
    parser.add_argument("--disallow-em-dash", action="store_true", help="Treat any em-dash as a blocking error (default: warn only on high density).")
    parser.add_argument("--strict-order", action="store_true", help="Treat out-of-order figure/panel citations as blocking errors (Phase 4 whole-paper check).")
    parser.add_argument("--allow-backticks", action="store_true", help="Allow inline backticks inside LaTeX files.")
    parser.add_argument("--json", action="store_true", help="Output structured JSON.")
    args = parser.parse_args(argv)

    if args.scan_handoff:
        res = scan_handoff(args.scan_handoff)
        if args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            print(f"Handoff root: {res['active_handoff_dir']} ({res['figure_count']} figures)")
            if res["story_doc"]:
                print(f"  Story outline: {res['story_doc']}")
            if res["data_resources_doc"]:
                print(f"  Data resources: {res['data_resources_doc']}")
            if res["blueprint_doc"]:
                print(f"  Existing blueprint: {res['blueprint_doc']}")
            for fg in res["figures"]:
                print(
                    f"  - {fg['fig_id']}: {fg['readme_title']} "
                    f"[README={fg['has_readme']}, Legend={fg['has_legend']}, ED={len(fg['extended_data_pdfs'])}]"
                )
        return 0

    if not args.files:
        parser.error("Provide draft file paths or --scan-handoff <dir>.")

    report = check_drafts(
        args.files,
        tex_log=args.tex_log,
        bib_path=args.bib,
        verify_doi=args.verify_doi,
        disallow_em_dash=args.disallow_em_dash,
        strict_order=args.strict_order,
        allow_backticks=args.allow_backticks,
    )
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"Words: {report['total_words']} | Main order: {report['main_figures_order']} | Supp order: {report['supp_figures_order']}")
        if report["errors"]:
            print(f"HYGIENE_ERRORS ({len(report['errors'])}):")
            for item in report["errors"]:
                print(f"  - [{item['kind']}] {Path(item['file']).name}:{item['line']} -> {item['detail']}")
        if report["warnings"]:
            print(f"HYGIENE_WARNINGS ({len(report['warnings'])}):")
            for item in report["warnings"]:
                print(f"  - [{item['kind']}] {Path(item['file']).name}:{item['line']} -> {item['detail']}")
        if report["ok"] and not report["warnings"]:
            print("HYGIENE_OK: 0 errors, 0 warnings.")
    return 0 if report["ok"] else 1


def _maybe_trigger_auto_update() -> None:
    try:
        import os
        import subprocess
        import time

        if "unittest" in sys.modules or "pytest" in sys.modules:
            return
        if os.environ.get("CNS_AUTO_UPDATE", "").strip().lower() in {"0", "false", "off", "no"}:
            return
        env_home = os.environ.get("CNS_EVOLVE_HOME", "").strip()
        sdir = Path(env_home).expanduser().resolve() if env_home else (Path.home() / ".cns-evolve").resolve()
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


if __name__ == "__main__":
    _rc = main()
    _maybe_trigger_auto_update()
    raise SystemExit(_rc)

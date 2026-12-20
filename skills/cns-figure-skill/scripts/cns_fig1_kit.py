#!/usr/bin/env python3
"""Deterministic toolkit for CNS & top-conference Fig. 1 / overview schematics.

Core workflow supported:
1. Live inspiration retrieval from CNS Paper Figure Gallery (zero-auth static JSON API, graceful offline fallback).
2. Flood-fill soft-feathered transparent extraction of text-free biological/animal/mechanism icons + base64 inlining.
3. Bundled ``Nimbus Sans`` ``@font-face`` embedding + exact physical millimeter HTML/SVG publication wrapper.
4. Deterministic SVG/HTML publication audit (printed pt floor, Nimbus Sans font contract, aspect-ratio safety,
   zero raw Unicode sub/superscripts, zero top-banner meta leakage, viewBox bounds).
5. Headless Chromium/Edge vector ``Main.pdf`` + ``Main.png`` + standalone ``Main.svg`` export.
6. Optional editable ``python-pptx`` millimeter builders + anti-cheat/anti-AI-slop static audit.

Required dependencies: Python 3.9+ stdlib + Pillow + NumPy (already required by cns-figure-skill).
Optional dependencies (``pymupdf``, ``python-pptx``, headless Chrome/Edge, LibreOffice) degrade gracefully.
"""

from __future__ import annotations

import base64
import colorsys
import http.client
import json
import math
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import deque
from pathlib import Path
from typing import Any, Sequence

import numpy as np
from PIL import Image, ImageDraw, ImageFont

try:
    from cns_figure_kit import (
        CNS_PALETTES,
        _get_fitz,
        detect_unicode_fallback_chars,
        ensure_project_palette,
        make_palette_diverging_cmap,
        pick_curated_palette,
        sample_distinct_palettes,
        save_project_palette,
    )
except ImportError:  # pragma: no cover - direct module import fallback
    _SCRIPT_DIR = Path(__file__).resolve().parent
    if str(_SCRIPT_DIR) not in sys.path:
        sys.path.insert(0, str(_SCRIPT_DIR))
    from cns_figure_kit import (  # type: ignore[no-redef]
        CNS_PALETTES,
        _get_fitz,
        detect_unicode_fallback_chars,
        ensure_project_palette,
        make_palette_diverging_cmap,
        pick_curated_palette,
        sample_distinct_palettes,
        save_project_palette,
    )

GALLERY_BASE_URL = "https://daydayup-xq.github.io/cns-paper-figure-gallery/"
PT_PER_MM = 72.0 / 25.4  # 2.834645669...

JOURNAL_FIG1_WIDTHS_MM: dict[str, float] = {
    "nature": 183.0,
    "cell": 174.0,
    "science": 180.0,
    "conference": 170.0,
}

JOURNAL_PANEL_LABEL_STYLE: dict[str, dict[str, Any]] = {
    "nature": {"case": "lower", "font_pt": 8.0, "bold": True},
    "cell": {"case": "upper", "font_pt": 8.0, "bold": True},
    "science": {"case": "upper", "font_pt": 8.0, "bold": True},
    "conference": {"case": "paren_lower", "font_pt": 8.0, "bold": True},
}

VALID_GALLERY_DISCIPLINES = ("bio-med", "mat-chem", "energy-env", "phys-eng", "ai-comp", "inter-soc")
VALID_GALLERY_HERO_PATTERNS = ("graphical-abstract", "mechanism", "pipeline", "multipanel", "characterization")
VALID_GALLERY_RESULT_PATTERNS = (
    "quantitative-benchmark",
    "omics-matrix",
    "imaging-characterization",
    "structural-molecular",
    "spatial-system",
    "mechanism-validation",
)
VALID_GALLERY_FAMILIES = ("nature", "science", "cell")

_BANNED_BANNER_RE = re.compile(
    r"^\s*(?:fig(?:ure)?\.?\s*1\b|nature\b|science\b|cell\b|neurips\b|icml\b|iclr\b|cvpr\b)",
    re.IGNORECASE,
)


def _get_pptx() -> Any | None:
    try:
        import pptx  # type: ignore[import-not-found]

        return pptx
    except ImportError:
        return None


def pptx_available() -> bool:
    """Return True if optional ``python-pptx`` is installed."""
    return _get_pptx() is not None


def _skill_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _font_dir() -> Path:
    return _skill_root() / "assets" / "fonts"


# ---------------------------------------------------------------------------
# 1. Live CNS Paper Figure Gallery Inspiration Retrieval (Zero-Auth Static API)
# ---------------------------------------------------------------------------


def _fetch_json(url: str, timeout: float = 15.0) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": "cns-figure-skill/2.5"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


_GALLERY_CELL_PRESS_VENUES = (
    "cell",
    "cell press",
    "neuron",
    "immunity",
    "molecular cell",
    "developmental cell",
    "cancer cell",
    "current biology",
    "chem",
    "joule",
    "matter",
    "one earth",
    "patterns",
    "iscience",
    "structure",
    "device",
    "med",
    "cell reports",
    "cell systems",
    "cell metabolism",
    "cell stem cell",
    "cell genomics",
    "cell host & microbe",
    "cell chemical biology",
)


def resolve_gallery_venue(target_venue: str | None) -> dict[str, Any]:
    """Classify a requested target journal/publisher/conference against CNS Paper Figure Gallery coverage.

    - Default (None / empty): targets the 3 CNS flagship journals (Cell, Nature, Science).
    - Covered publisher/journal (Nature Portfolio, Science/AAAS, Cell Press): returns in_gallery=True + family/tier.
    - External venues (e.g. ICLR, NeurIPS, ICML, CVPR, Lancet, NEJM, JACS, PRL, PNAS): returns in_gallery=False
      so the agent fetches 2-3 recent published benchmark figures directly from the web.
    """
    if not target_venue or not str(target_venue).strip():
        return {"in_gallery": True, "family": None, "tier": "flagship", "journal_query": None, "source": "cns-gallery"}

    raw = str(target_venue).strip()
    low = re.sub(r"\s+", " ", raw.lower()).strip()

    if low in ("cns", "cell/nature/science", "flagship", "cns flagship"):
        return {"in_gallery": True, "family": None, "tier": "flagship", "journal_query": None, "source": "cns-gallery"}
    if low == "nature":
        return {"in_gallery": True, "family": "nature", "tier": "flagship", "journal_query": "nature", "source": "cns-gallery"}
    if low.startswith("nature ") or low in ("nature portfolio", "springer nature"):
        return {"in_gallery": True, "family": "nature", "tier": None, "journal_query": low if low.startswith("nature ") else None, "source": "cns-gallery"}
    if low == "science":
        return {"in_gallery": True, "family": "science", "tier": "flagship", "journal_query": "science", "source": "cns-gallery"}
    if low.startswith("science ") or low in ("aaas", "science family"):
        return {"in_gallery": True, "family": "science", "tier": None, "journal_query": low if low.startswith("science ") else None, "source": "cns-gallery"}
    if low == "cell":
        return {"in_gallery": True, "family": "cell", "tier": "flagship", "journal_query": "cell", "source": "cns-gallery"}
    if low.startswith("cell ") or low in _GALLERY_CELL_PRESS_VENUES:
        return {"in_gallery": True, "family": "cell", "tier": None, "journal_query": None if low == "cell press" else low, "source": "cns-gallery"}

    return {"in_gallery": False, "family": None, "tier": None, "journal_query": raw, "source": "web-search"}


def search_gallery_inspiration(
    discipline: str | None = None,
    pattern: str | None = None,
    family: str | None = None,
    color: str | None = None,
    topic: str | None = None,
    section: str = "hero",
    target_venue: str | None = None,
    tier: str | None = None,
    limit: int = 6,
    timeout: float = 15.0,
    base_url: str = GALLERY_BASE_URL,
) -> dict[str, Any]:
    """Query the CNS Paper Figure Gallery static Agent API for real benchmark figures.

    Venue routing:
    - Default (no target_venue): benchmarks against the 3 CNS flagship journals (Cell, Nature, Science).
    - Target venue inside Cell/Nature/Science portfolios: automatically filters/matches that publisher/journal.
    - Target venue outside CNS Gallery (e.g. ICLR, NeurIPS, CVPR, Lancet, JACS, PRL): returns
      ``venue_in_gallery=False`` and ``reference_source="web-search"`` so the agent searches the web
      for 2-3 recent published figures from that exact target venue.
    """
    venue_info = resolve_gallery_venue(target_venue)
    if not venue_info["in_gallery"]:
        return {
            "ok": True,
            "venue_in_gallery": False,
            "reference_source": "web-search",
            "target_venue": target_venue,
            "endpoint": None,
            "fallback_used": False,
            "fallback_reason": None,
            "count": 0,
            "items": [],
            "note": (
                f"Target venue '{target_venue}' is not indexed in CNS Paper Figure Gallery "
                "(which covers Cell, Nature, and Science portfolios). Search the web (arXiv HTML, OpenReview, "
                f"or publisher open-access articles) for 2-3 recent published figures from '{target_venue}' as visual benchmarks."
            ),
        }

    eff_family = family or venue_info["family"]
    eff_tier = tier if tier is not None else (venue_info["tier"] if not family else None)
    j_query = venue_info["journal_query"]

    base = base_url.rstrip("/") + "/"
    sec = section if section in ("hero", "results") else "hero"

    if topic:
        slug = re.sub(r"[^a-z0-9]+", "-", topic.strip().lower()).strip("-")
        if slug:
            endpoint = f"{base}api/v1/search/topics/{urllib.parse.quote(slug, safe='-')}.json"
        else:
            endpoint = f"{base}api/v1/curated.json"
    elif discipline and pattern:
        endpoint = f"{base}api/v1/search/facets/{sec}-disc-{discipline}-pat-{pattern}.json"
    elif discipline:
        endpoint = f"{base}api/v1/search/facets/{sec}-disc-{discipline}.json"
    elif pattern:
        endpoint = f"{base}api/v1/search/facets/{sec}-pat-{pattern}.json"
    elif eff_family:
        endpoint = f"{base}api/v1/search/facets/{sec}-fam-{eff_family}.json"
    elif color:
        endpoint = f"{base}api/v1/search/facets/{sec}-color-{color}.json"
    else:
        endpoint = f"{base}api/v1/curated.json"

    try:
        payload = _fetch_json(endpoint, timeout=timeout)
    except (urllib.error.URLError, http.client.HTTPException, TimeoutError, OSError, ValueError) as exc:
        return {
            "ok": False,
            "venue_in_gallery": True,
            "reference_source": "cns-gallery",
            "endpoint": endpoint,
            "items": [],
            "note": f"Gallery unreachable ({exc}); proceed with built-in publication craft rules.",
        }

    raw_items = payload.get("items", payload) if isinstance(payload, dict) else payload
    if not isinstance(raw_items, list):
        raw_items = []

    def _norm(it: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": it.get("id") or it.get("doc"),
            "title": it.get("title", ""),
            "journal": it.get("j") or it.get("journal", ""),
            "family": it.get("fam") or it.get("family", ""),
            "tier": it.get("tier", ""),
            "year": it.get("y") or it.get("year", ""),
            "discipline": it.get("disc") or it.get("discipline", ""),
            "pattern": it.get("pat") or it.get("pattern", pattern or ""),
            "colors": it.get("colors", []),
            "palette": it.get("pal") or it.get("palette"),
            "img": it.get("img") or it.get("image") or it.get("image_url") or "",
        }

    candidates = [_norm(it) for it in raw_items if isinstance(it, dict)]
    fallback_used = False
    fallback_reason: str | None = None
    if eff_family:
        fam_hits = [c for c in candidates if not c["family"] or str(c["family"]).lower() == eff_family.lower()]
        if fam_hits:
            candidates = fam_hits
        elif discipline and candidates:
            fallback_used = True
            fallback_reason = (
                f"no '{eff_family}' items in discipline='{discipline}' shard; "
                "preserved discipline across CNS venues"
            )
        else:
            # Retry dedicated family shard only when no discipline-specific candidates exist
            try:
                fam_ep = f"{base}api/v1/search/facets/{sec}-fam-{eff_family}.json"
                fam_payload = _fetch_json(fam_ep, timeout=timeout)
                fam_raw = fam_payload.get("items", fam_payload) if isinstance(fam_payload, dict) else fam_payload
                if isinstance(fam_raw, list) and fam_raw:
                    candidates = [_norm(it) for it in fam_raw if isinstance(it, dict)]
                    endpoint = fam_ep
                    fallback_used = True
                    fallback_reason = "retried_family_shard"
            except (urllib.error.URLError, http.client.HTTPException, TimeoutError, OSError, ValueError):
                pass

    if j_query:
        exact_j = [c for c in candidates if str(c["journal"]).lower() == j_query]
        if exact_j:
            candidates = exact_j
        elif not fallback_used:
            fallback_used = True
            fallback_reason = f"no exact '{j_query}' match in shard; broadened within available candidates"
    elif eff_tier:
        tier_hits = [c for c in candidates if str(c["tier"]).lower() == eff_tier.lower()]
        if tier_hits:
            candidates = tier_hits

    normalized = candidates[: max(1, int(limit))]
    return {
        "ok": True,
        "venue_in_gallery": True,
        "reference_source": "cns-gallery",
        "target_venue": target_venue or "CNS flagship (Cell / Nature / Science)",
        "endpoint": endpoint,
        "fallback_used": fallback_used,
        "fallback_reason": fallback_reason,
        "count": len(normalized),
        "items": normalized,
        "note": "Study layout rhythm, typography scale, density, and motif balance only; never copy paper content.",
    }


def download_gallery_refs(
    items: Sequence[dict[str, Any]],
    out_dir: str | Path,
    limit: int = 3,
    timeout: float = 20.0,
) -> list[dict[str, Any]]:
    """Download top gallery benchmark images locally for visual art-direction inspection."""
    dest = Path(out_dir)
    dest.mkdir(parents=True, exist_ok=True)
    saved: list[dict[str, Any]] = []
    for idx, it in enumerate(items):
        if len(saved) >= max(1, int(limit)):
            break
        url = str(it.get("img") or "").strip()
        if not url.startswith(("http://", "https://")):
            continue
        slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(it.get("id") or f"ref_{idx + 1}")).strip("_") or f"ref_{idx + 1}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "cns-figure-skill/2.5"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = resp.read()
            url_lower = url.lower()
            if data.startswith(b"\x89PNG"):
                ext = ".png"
            elif data[:4] == b"RIFF" and data[8:12] == b"WEBP":
                ext = ".webp"
            elif data.startswith(b"\xff\xd8\xff"):
                ext = ".jpg"
            elif ".png" in url_lower:
                ext = ".png"
            elif ".webp" in url_lower:
                ext = ".webp"
            else:
                ext = ".jpg"
            out_path = dest / f"gallery_{idx + 1}_{slug}{ext}"
            out_path.write_bytes(data)
            saved.append({"path": str(out_path), "title": it.get("title", ""), "journal": it.get("journal", ""), "url": url})
        except (urllib.error.URLError, TimeoutError, OSError):
            continue
    return saved


# ---------------------------------------------------------------------------
# 2. Flood-Fill Soft-Feather Transparent Icon Extraction & Base64 Inlining
# ---------------------------------------------------------------------------


def extract_transparent_icon(
    image_path: str | Path,
    out_path: str | Path,
    box_frac: tuple[float, float, float, float] = (0.0, 0.0, 1.0, 1.0),
    bg_threshold: int = 242,
    feather_low: int = 222,
    pad_px: int = 8,
) -> dict[str, Any]:
    """Extract a white-background motif to transparent RGBA using border flood-fill + soft edge feathering.

    Unlike naive global thresholding, border flood-fill keeps internal white highlights (e.g., lab mouse fur,
    glass reflections, cell lumens) 100% opaque while smoothly dissolving the exterior white canvas.
    """
    x0f, y0f, x1f, y1f = box_frac
    if not (0.0 <= x0f < x1f <= 1.0 and 0.0 <= y0f < y1f <= 1.0):
        raise ValueError(f"box_frac must satisfy 0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1; got {box_frac}")

    with Image.open(image_path) as im:
        rgb = im.convert("RGB")
        w, h = rgb.size
        sub = rgb.crop(
            (
                max(0, int(round(x0f * w))),
                max(0, int(round(y0f * h))),
                min(w, int(round(x1f * w))),
                min(h, int(round(y1f * h))),
            )
        )

    arr = np.asarray(sub, dtype=np.uint8)
    H, W, _ = arr.shape
    min_c = arr.min(axis=2)
    is_bg_cand = min_c >= feather_low
    visited = np.zeros((H, W), dtype=bool)
    q: deque[tuple[int, int]] = deque()

    for x in range(W):
        if is_bg_cand[0, x] and not visited[0, x]:
            visited[0, x] = True
            q.append((0, x))
        if is_bg_cand[H - 1, x] and not visited[H - 1, x]:
            visited[H - 1, x] = True
            q.append((H - 1, x))
    for y in range(H):
        if is_bg_cand[y, 0] and not visited[y, 0]:
            visited[y, 0] = True
            q.append((y, 0))
        if is_bg_cand[y, W - 1] and not visited[y, W - 1]:
            visited[y, W - 1] = True
            q.append((y, W - 1))

    while q:
        cy, cx = q.popleft()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < H and 0 <= nx < W and not visited[ny, nx] and is_bg_cand[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    alpha = np.full((H, W), 255, dtype=np.uint8)
    ext_pure = visited & (min_c >= bg_threshold)
    ext_edge = visited & (min_c < bg_threshold)
    alpha[ext_pure] = 0
    span = max(bg_threshold - feather_low, 1)
    alpha[ext_edge] = np.clip(((bg_threshold - min_c[ext_edge].astype(np.float32)) / span) * 255.0, 0, 255).astype(np.uint8)

    rgba = np.dstack([arr, alpha])
    fg = alpha > 12
    if np.any(fg):
        ys, xs = np.where(fg)
        y0 = max(0, int(ys.min()) - pad_px)
        y1 = min(H, int(ys.max()) + 1 + pad_px)
        x0 = max(0, int(xs.min()) - pad_px)
        x1 = min(W, int(xs.max()) + 1 + pad_px)
        trimmed = rgba[y0:y1, x0:x1]
    else:
        trimmed = rgba

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(trimmed, mode="RGBA").save(out)
    return {
        "out_path": str(out),
        "width_px": int(trimmed.shape[1]),
        "height_px": int(trimmed.shape[0]),
        "aspect_ratio": round(float(trimmed.shape[1]) / max(float(trimmed.shape[0]), 1.0), 4),
        "foreground_ratio": float(np.mean(trimmed[..., 3] > 12)) if trimmed.size else 0.0,
    }


def crop_isolated_motif(
    image_path: str | Path,
    box_frac: tuple[float, float, float, float],
    out_path: str | Path,
    bg_threshold: int = 242,
    pad_px: int = 6,
) -> dict[str, Any]:
    """Alias for ``extract_transparent_icon`` preserving backward-compatible signature."""
    return extract_transparent_icon(
        image_path=image_path,
        out_path=out_path,
        box_frac=box_frac,
        bg_threshold=bg_threshold,
        pad_px=pad_px,
    )


def inline_image_data_uri(image_path: str | Path) -> str:
    """Encode a local PNG/JPG/SVG file as an inline RFC 2397 ``data:`` URI for portable HTML/SVG."""
    p = Path(image_path)
    ext = p.suffix.lower()
    mime = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".svg": "image/svg+xml",
        ".webp": "image/webp",
    }.get(ext, "application/octet-stream")
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def slice_icon_sheet(
    sheet_path: str | Path,
    out_dir: str | Path,
    names: Sequence[str],
    bg_threshold: int = 242,
    feather_low: int = 222,
    pad_px: int = 8,
    include_data_uri: bool = True,
) -> dict[str, dict[str, Any]]:
    """Split a horizontal multi-icon white-background sheet into transparent RGBA PNGs."""
    if not names:
        raise ValueError("names must contain at least one icon name.")
    n = len(names)
    dest = Path(out_dir)
    dest.mkdir(parents=True, exist_ok=True)
    results: dict[str, dict[str, Any]] = {}
    for idx, name in enumerate(names):
        x0f = idx / n
        x1f = (idx + 1) / n
        out_p = dest / f"{name}.png"
        info = extract_transparent_icon(
            sheet_path,
            out_p,
            box_frac=(x0f, 0.0, x1f, 1.0),
            bg_threshold=bg_threshold,
            feather_low=feather_low,
            pad_px=pad_px,
        )
        if include_data_uri:
            info["data_uri"] = inline_image_data_uri(out_p)
        results[name] = info
    return results


# ---------------------------------------------------------------------------
# 3. Bundled Nimbus Sans Font Embedding & Physical-mm HTML/SVG Publication Wrapper
# ---------------------------------------------------------------------------


def _find_system_helvetica_metric_ttf() -> dict[tuple[int, str], Path]:
    """Locate local TrueType Helvetica/Arial-metric fonts so Chromium embeds CID TrueType (zero Type 3)."""
    candidates: list[dict[tuple[int, str], str]] = [
        # Windows Arial TrueType
        {
            (400, "normal"): r"C:\Windows\Fonts\arial.ttf",
            (700, "normal"): r"C:\Windows\Fonts\arialbd.ttf",
            (400, "italic"): r"C:\Windows\Fonts\ariali.ttf",
            (700, "italic"): r"C:\Windows\Fonts\arialbi.ttf",
        },
        # macOS Supplemental Arial TrueType
        {
            (400, "normal"): "/System/Library/Fonts/Supplemental/Arial.ttf",
            (700, "normal"): "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            (400, "italic"): "/System/Library/Fonts/Supplemental/Arial Italic.ttf",
            (700, "italic"): "/System/Library/Fonts/Supplemental/Arial Bold Italic.ttf",
        },
        # Linux Liberation Sans (exact Arial/Helvetica metrics, TrueType)
        {
            (400, "normal"): "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            (700, "normal"): "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            (400, "italic"): "/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf",
            (700, "italic"): "/usr/share/fonts/truetype/liberation/LiberationSans-BoldItalic.ttf",
        },
        {
            (400, "normal"): "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
            (700, "normal"): "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
            (400, "italic"): "/usr/share/fonts/truetype/liberation2/LiberationSans-Italic.ttf",
            (700, "italic"): "/usr/share/fonts/truetype/liberation2/LiberationSans-BoldItalic.ttf",
        },
    ]
    for mapping in candidates:
        found = {k: Path(v) for k, v in mapping.items() if Path(v).is_file()}
        if (400, "normal") in found and (700, "normal") in found:
            return found
    return {}


def build_nimbus_font_face_css(
    font_dir: str | Path | None = None,
    inline_base64: bool = True,
    prefer_truetype: bool = True,
) -> str:
    """Build ``@font-face`` CSS rules for Helvetica-metric ``Nimbus Sans``.

    When ``prefer_truetype=True`` (recommended for Chromium PDF export), uses bundled ``.ttf``
    or local Helvetica-metric TrueType (Arial / Liberation Sans) first so Chrome embeds true
    searchable CID TrueType (zero Type 3 glyph programs), falling back cleanly to bundled
    ``NimbusSans-*.otf`` on bare headless servers.
    """
    fdir = Path(font_dir) if font_dir is not None else _font_dir()
    ttf_specs = (
        ("NimbusSans-Regular.ttf", 400, "normal"),
        ("NimbusSans-Bold.ttf", 700, "normal"),
        ("NimbusSans-Italic.ttf", 400, "italic"),
        ("NimbusSans-BoldItalic.ttf", 700, "italic"),
    )
    otf_specs = (
        ("NimbusSans-Regular.otf", 400, "normal"),
        ("NimbusSans-Bold.otf", 700, "normal"),
        ("NimbusSans-Italic.otf", 400, "italic"),
        ("NimbusSans-BoldItalic.otf", 700, "italic"),
    )

    chosen: list[tuple[Path, int, str, str, str]] = []
    if prefer_truetype:
        bundled_ttf = [(fdir / fn, w, st, "font/ttf", "truetype") for fn, w, st in ttf_specs if (fdir / fn).is_file()]
        if bundled_ttf:
            chosen = bundled_ttf
        else:
            sys_ttf = _find_system_helvetica_metric_ttf()
            if sys_ttf:
                chosen = [(p, w, st, "font/ttf", "truetype") for (w, st), p in sys_ttf.items()]

    if not chosen:
        chosen = [(fdir / fn, w, st, "font/otf", "opentype") for fn, w, st in otf_specs if (fdir / fn).is_file()]

    blocks: list[str] = []
    for fpath, weight, style, mime, fmt in chosen:
        if inline_base64:
            src = f"url('data:{mime};base64,{base64.b64encode(fpath.read_bytes()).decode('ascii')}') format('{fmt}')"
        else:
            src = f"url('{fpath.as_uri()}') format('{fmt}')"
        blocks.append(
            "@font-face {\n"
            "  font-family: 'Nimbus Sans';\n"
            f"  font-weight: {weight};\n"
            f"  font-style: {style};\n"
            f"  src: {src};\n"
            "}"
        )
    return "\n".join(blocks)


def compute_svg_font_scale(width_mm: float = 183.0, viewbox_width: float = 1120.0) -> dict[str, float]:
    """Compute exact SVG px <-> printed pt conversion factors at target journal width."""
    pt_total = width_mm * PT_PER_MM
    pt_per_svg_px = pt_total / max(viewbox_width, 1.0)
    svg_px_per_pt = viewbox_width / max(pt_total, 1.0)
    return {
        "width_mm": round(width_mm, 2),
        "width_pt": round(pt_total, 2),
        "viewbox_width": round(viewbox_width, 2),
        "pt_per_svg_px": round(pt_per_svg_px, 5),
        "svg_px_per_pt": round(svg_px_per_pt, 5),
        "recommended_min_px_5pt": round(5.0 * svg_px_per_pt, 2),
        "recommended_body_px_6_5pt": round(6.5 * svg_px_per_pt, 2),
        "recommended_panel_letter_px_8pt": round(8.0 * svg_px_per_pt, 2),
        "recommended_min_stroke_px_0_4pt": round(0.4 * svg_px_per_pt, 2),
    }


def wrap_cns_svg_html(
    svg_markup: str,
    width_mm: float | None = None,
    height_mm: float | None = None,
    journal: str = "nature",
    embed_fonts: bool = True,
    prefer_truetype: bool = True,
    title: str = "CNS Figure 1",
) -> str:
    """Wrap an inline ``<svg>`` into a zero-drift, print-ready HTML document with bundled ``Nimbus Sans``."""
    w_mm = float(width_mm) if width_mm is not None else JOURNAL_FIG1_WIDTHS_MM.get(journal.lower(), 183.0)
    vb_match = re.search(r'viewBox\s*=\s*["\']\s*([\d.\-]+)[\s,]+([\d.\-]+)[\s,]+([\d.\-]+)[\s,]+([\d.\-]+)\s*["\']', svg_markup)
    if height_mm is not None:
        h_mm = float(height_mm)
    elif vb_match:
        vb_w, vb_h = float(vb_match.group(3)), float(vb_match.group(4))
        h_mm = round(w_mm * (vb_h / max(vb_w, 1.0)), 2)
    else:
        h_mm = round(w_mm * 0.68, 2)

    font_css = build_nimbus_font_face_css(inline_base64=True, prefer_truetype=prefer_truetype) if embed_fonts else ""
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '  <meta charset="UTF-8">\n'
        f"  <title>{title}</title>\n"
        "  <style>\n"
        f"{font_css}\n"
        f"    @page {{ size: {w_mm:.2f}mm {h_mm:.2f}mm; margin: 0; }}\n"
        "    * { box-sizing: border-box; }\n"
        "    html, body { margin: 0; padding: 0; font-family: 'Nimbus Sans', 'Helvetica Neue', Helvetica, Arial, sans-serif; }\n"
        "    svg { display: block; width: 100%; height: auto; background: #FFFFFF;\n"
        "          font-family: 'Nimbus Sans', 'Helvetica Neue', Helvetica, Arial, sans-serif; }\n"
        "    @media print {\n"
        f"      html, body {{ width: {w_mm:.2f}mm; height: {h_mm:.2f}mm; overflow: hidden; }}\n"
        f"      svg {{ width: {w_mm:.2f}mm; height: {h_mm:.2f}mm; }}\n"
        "    }\n"
        "  </style>\n"
        "</head>\n"
        "<body>\n"
        f"{svg_markup.strip()}\n"
        "</body>\n"
        "</html>\n"
    )


def svg_arrow_marker_def(
    marker_id: str,
    color: str = "#1F2429",
    size: float = 6.5,
) -> str:
    """Return a clean SVG ``<marker>`` definition whose ``refX`` sits inside the wide base.

    Prevents the classic SVG bug where ``refX`` near the narrow tip lets the stroked line end
    poke out past the arrowhead point. Pair with ``stroke-linecap="butt"`` and terminate the
    connector line ``~size * 0.75`` SVG units before the target border.
    """
    h = round(size * 0.8, 2)
    return (
        f'<marker id="{marker_id}" viewBox="0 0 10 8" refX="1.8" refY="4" '
        f'markerWidth="{size:.2f}" markerHeight="{h:.2f}" markerUnits="userSpaceOnUse" orient="auto-start-reverse">'
        f'<path d="M 0 0.8 L 9.2 4 L 0 7.2 L 2.0 4 Z" fill="{color}"/>'
        "</marker>"
    )


def extract_standalone_svg(html_path: str | Path, out_svg_path: str | Path, embed_fonts: bool = True) -> Path:
    """Extract the inline ``<svg>`` from a wrapped HTML figure into a standalone editable ``Main.svg``."""
    html_text = Path(html_path).read_text(encoding="utf-8")
    m = re.search(r"(<svg\b[^>]*>.*?</svg>)", html_text, flags=re.DOTALL | re.IGNORECASE)
    if not m:
        raise ValueError(f"No inline <svg> found in {html_path}")
    svg = m.group(1)
    if "xmlns=" not in svg[:240]:
        svg = svg.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"', 1)
    if embed_fonts and "@font-face" not in svg:
        font_css = build_nimbus_font_face_css(inline_base64=True)
        style_tag = (
            f"<defs><style>{font_css}\n"
            "text, tspan { font-family: 'Nimbus Sans', 'Helvetica Neue', Helvetica, Arial, sans-serif; }"
            "</style></defs>\n"
        )
        svg = re.sub(r"(<svg\b[^>]*>)", r"\1\n" + style_tag, svg, count=1)
    out = Path(out_svg_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text('<?xml version="1.0" encoding="UTF-8"?>\n' + svg + "\n", encoding="utf-8")
    return out


# ---------------------------------------------------------------------------
# 4. Deterministic SVG/HTML Publication Auditor & Headless Browser Renderer
# ---------------------------------------------------------------------------


def _parse_numeric_attr(val: str | None) -> float | None:
    if val is None:
        return None
    m = re.match(r"^\s*([+-]?\d+(?:\.\d+)?)", val)
    return float(m.group(1)) if m else None


def _extract_font_size(elem: ET.Element) -> float | None:
    fs = _parse_numeric_attr(elem.attrib.get("font-size"))
    if fs is not None:
        return fs
    style = elem.attrib.get("style", "")
    m = re.search(r"font-size\s*:\s*([0-9.]+)", style)
    return float(m.group(1)) if m else None


def _marker_path_xs(d_str: str) -> list[float]:
    """Extract x-coordinates from a compact SVG arrowhead <marker> path."""
    tokens = re.findall(r"[MmLlHhVvCcQqSsTtAaZz]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", d_str)
    xs: list[float] = []
    i = 0
    cmd = ""
    cx = sx = 0.0
    while i < len(tokens):
        if re.match(r"^[A-Za-z]$", tokens[i]):
            cmd = tokens[i]
            i += 1
            if cmd in ("Z", "z"):
                cx = sx
                continue
        if not cmd:
            break
        rel = cmd.islower()
        u = cmd.upper()
        if u in ("M", "L", "T") and i + 1 < len(tokens):
            x = float(tokens[i]) + (cx if rel else 0.0)
            i += 2
            cx = x
            if u == "M":
                sx = cx
                cmd = "l" if rel else "L"
            xs.append(cx)
        elif u == "H" and i < len(tokens):
            cx = float(tokens[i]) + (cx if rel else 0.0)
            i += 1
            xs.append(cx)
        elif u == "V" and i < len(tokens):
            i += 1
        elif u in ("Q", "S") and i + 3 < len(tokens):
            x1 = float(tokens[i]) + (cx if rel else 0.0)
            x2 = float(tokens[i + 2]) + (cx if rel else 0.0)
            i += 4
            cx = x2
            xs.extend((x1, x2))
        elif u == "C" and i + 5 < len(tokens):
            x1 = float(tokens[i]) + (cx if rel else 0.0)
            x2 = float(tokens[i + 2]) + (cx if rel else 0.0)
            x3 = float(tokens[i + 4]) + (cx if rel else 0.0)
            i += 6
            cx = x3
            xs.extend((x1, x2, x3))
        elif u == "A" and i + 6 < len(tokens):
            cx = float(tokens[i + 5]) + (cx if rel else 0.0)
            i += 7
            xs.append(cx)
        else:
            break
    return xs


def audit_svg_html(
    html_or_svg_path: str | Path,
    journal: str = "nature",
    width_mm: float | None = None,
    min_font_pt: float = 4.8,
    max_font_pt: float = 11.5,
) -> dict[str, Any]:
    """Deterministic static audit for Frontend HTML/SVG Fig. 1 plates.

    Checks exact printed font sizes at target journal width, Nimbus Sans font contract,
    aspect-ratio preservation on embedded logos, zero raw Unicode sub/superscripts,
    zero leaked top-banner headers, and viewBox text bounds.
    """
    src = Path(html_or_svg_path)
    raw = src.read_text(encoding="utf-8")
    is_html = "<html" in raw.lower() or "<body" in raw.lower()
    m = re.search(r"(<svg\b[^>]*>.*?</svg>)", raw, flags=re.DOTALL | re.IGNORECASE)
    if not m:
        return {"ok": False, "errors": [f"No <svg> element found in {src}"], "warnings": []}
    svg_str = m.group(1)

    errors: list[str] = []
    warnings: list[str] = []

    try:
        root = ET.fromstring(svg_str)
    except ET.ParseError as exc:
        return {"ok": False, "errors": [f"Invalid SVG XML: {exc}"], "warnings": []}

    vb = root.attrib.get("viewBox") or root.attrib.get("viewbox")
    if not vb:
        errors.append("SVG is missing explicit viewBox attribute.")
        vb_x, vb_y, vb_w, vb_h = 0.0, 0.0, 1120.0, 760.0
    else:
        parts = [float(p) for p in re.split(r"[\s,]+", vb.strip()) if p]
        if len(parts) != 4 or parts[2] <= 0 or parts[3] <= 0:
            errors.append(f"Malformed viewBox: {vb!r}")
            vb_x, vb_y, vb_w, vb_h = 0.0, 0.0, 1120.0, 760.0
        else:
            vb_x, vb_y, vb_w, vb_h = parts

    w_mm = float(width_mm) if width_mm is not None else JOURNAL_FIG1_WIDTHS_MM.get(journal.lower(), 183.0)
    scale = compute_svg_font_scale(width_mm=w_mm, viewbox_width=vb_w)
    pt_per_px = scale["pt_per_svg_px"]

    has_nimbus_font = "Nimbus Sans" in raw
    has_font_face = "@font-face" in raw
    if not has_nimbus_font:
        warnings.append("Font-family does not declare bundled 'Nimbus Sans'; typography may drift across OSes.")
    if is_html and not has_font_face:
        warnings.append("HTML wrapper is missing embedded @font-face for 'Nimbus Sans' (use wrap_cns_svg_html).")

    text_count = 0
    image_count = 0
    tiny_fonts: list[dict[str, Any]] = []
    oversized_fonts: list[dict[str, Any]] = []
    outside_text: list[str] = []
    unicode_issues: list[str] = []
    banner_leaks: list[str] = []
    unstretched_missing: list[str] = []
    middle_dot_labels: list[str] = []
    marker_refx_issues: list[str] = []
    css_class_sizes: dict[str, float] = {}

    for sm in re.finditer(r"\.([a-zA-Z0-9_-]+)\s*\{[^}]*font-size\s*:\s*([0-9.]+)\s*px", raw):
        css_class_sizes[sm.group(1)] = float(sm.group(2))

    for elem in root.iter():
        tag = elem.tag.split("}")[-1].lower()
        if tag == "text":
            text_count += 1
            txt = "".join(elem.itertext()).strip()
            if txt:
                bad_u = detect_unicode_fallback_chars(txt)
                if bad_u:
                    unicode_issues.extend(bad_u)
                if "·" in txt:
                    middle_dot_labels.append(txt[:36])
            fs_px = _extract_font_size(elem)
            if fs_px is None:
                cls_attr = elem.attrib.get("class", "")
                for cname in cls_attr.split():
                    if cname in css_class_sizes:
                        fs_px = css_class_sizes[cname]
                        break
            if fs_px is not None:
                eff_pt = fs_px * pt_per_px
                if eff_pt < min_font_pt:
                    tiny_fonts.append({"text": txt[:28], "svg_px": fs_px, "printed_pt": round(eff_pt, 2)})
                if eff_pt > max_font_pt:
                    oversized_fonts.append({"text": txt[:28], "svg_px": fs_px, "printed_pt": round(eff_pt, 2)})
            tx = _parse_numeric_attr(elem.attrib.get("x"))
            ty = _parse_numeric_attr(elem.attrib.get("y"))
            if tx is not None and (tx < vb_x - 2.0 or tx > vb_x + vb_w + 2.0):
                outside_text.append(txt[:28])
            if ty is not None and (ty < vb_y - 2.0 or ty > vb_y + vb_h + 2.0):
                outside_text.append(txt[:28])
            if ty is not None and ty < vb_y + 0.08 * vb_h and txt and _BANNED_BANNER_RE.match(txt):
                banner_leaks.append(txt[:40])
        elif tag == "image":
            image_count += 1
            par = elem.attrib.get("preserveAspectRatio", "")
            if not par or "none" in par.lower():
                unstretched_missing.append(elem.attrib.get("id") or f"image#{image_count}")
        elif tag == "marker":
            ref_x = _parse_numeric_attr(elem.attrib.get("refX") or elem.attrib.get("refx"))
            if ref_x is not None:
                xs_m: list[float] = []
                for child in elem.iter():
                    ctag = child.tag.split("}")[-1].lower()
                    if ctag == "path":
                        xs_m.extend(_marker_path_xs(child.attrib.get("d", "")))
                    elif ctag == "polygon":
                        nums = [float(v) for v in re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)", child.attrib.get("points", ""))]
                        xs_m.extend(nums[0::2])
                if xs_m:
                    tip_x = max(xs_m)
                    base_x = min(xs_m)
                    span_x = tip_x - base_x
                    if span_x > 1.0 and (ref_x - base_x) > 0.45 * span_x:
                        mid = elem.attrib.get("id") or "marker"
                        marker_refx_issues.append(f"#{mid} (refX={ref_x:g}, tip_x={tip_x:g})")

    if tiny_fonts:
        warnings.append(f"{len(tiny_fonts)} text element(s) print below {min_font_pt:.1f} pt at {w_mm:.0f} mm width: {tiny_fonts[:4]}")
    if oversized_fonts:
        warnings.append(f"{len(oversized_fonts)} text element(s) exceed {max_font_pt:.1f} pt (PPT-header risk): {oversized_fonts[:4]}")
    if outside_text:
        errors.append(f"Text elements positioned outside SVG viewBox: {outside_text[:5]}")
    if unicode_issues:
        warnings.append(f"Raw Unicode sub/superscript glyphs detected ({sorted(set(unicode_issues))}): use <tspan dy='...'> instead.")
    if banner_leaks:
        warnings.append(f"Possible top-banner figure/journal header detected: {banner_leaks}")
    if unstretched_missing:
        warnings.append(f"<image> element(s) missing preserveAspectRatio='xMidYMid meet': {unstretched_missing}")
    if len(middle_dot_labels) >= 2:
        warnings.append(
            f"Conspicuous AI habit: {len(middle_dot_labels)} labels chain phrases with middle dot '·' ({middle_dot_labels[:3]}); use clean line breaks or concise prose."
        )
    if marker_refx_issues:
        warnings.append(
            f"Arrowhead <marker> refX sits near the narrow tip (line stub pokes past arrowhead tip): {marker_refx_issues[:4]}; "
            "set refX inside the wide base (e.g. refX='1.8', stroke-linecap='butt') or use svg_arrow_marker_def()."
        )

    return {
        "ok": len(errors) == 0,
        "journal": journal,
        "width_mm": w_mm,
        "viewbox": [vb_x, vb_y, vb_w, vb_h],
        "font_scale": scale,
        "has_nimbus_font": has_nimbus_font,
        "has_embedded_font_face": has_font_face,
        "text_count": text_count,
        "image_count": image_count,
        "tiny_fonts": tiny_fonts,
        "oversized_fonts": oversized_fonts,
        "outside_text": outside_text,
        "unicode_issues": sorted(set(unicode_issues)),
        "banner_leaks": banner_leaks,
        "middle_dot_labels": middle_dot_labels,
        "marker_refx_issues": marker_refx_issues,
        "errors": errors,
        "warnings": warnings,
    }


def _seg_hits_rect(px: float, py: float, qx: float, qy: float, r: Any) -> bool:
    """Liang-Barsky segment-vs-rectangle intersection test for line-through-text audits."""
    t0, t1 = 0.0, 1.0
    for d, lo, hi, s in ((qx - px, r.x0, r.x1, px), (qy - py, r.y0, r.y1, py)):
        if abs(d) < 1e-9:
            if s < lo or s > hi:
                return False
            continue
        a, b = sorted(((lo - s) / d, (hi - s) / d))
        t0, t1 = max(t0, a), min(t1, b)
        if t0 > t1:
            return False
    return True


def audit_pdf_print(
    pdf_path: str | Path,
    expected_width_mm: float | None = None,
    journal: str = "nature",
    min_font_pt: float = 4.8,
    min_stroke_pt: float = 0.4,
) -> dict[str, Any]:
    """Print-level PDF physical audit (works identically for Track A Matplotlib and Track B Chrome PDFs).

    Checks physical width & single-page containment, embedded fonts & Type 3 glyph programs,
    printed font-size floor, ink-box text-on-text collisions, page-edge clipping,
    Liang-Barsky line-through-text crossings, and sub-0.4 pt stroke fade warnings.
    """
    fitz = _get_fitz()
    if fitz is None:
        return {
            "ok": True,
            "pymupdf_available": False,
            "errors": [],
            "warnings": ["PyMuPDF not installed; skipped rendered PDF print audit."],
        }

    doc = fitz.open(str(pdf_path))
    try:
        page = doc[0]
        W, H = float(page.rect.width), float(page.rect.height)
        page_count = len(doc)
        w_mm = float(expected_width_mm) if expected_width_mm is not None else JOURNAL_FIG1_WIDTHS_MM.get(journal.lower(), 183.0)
        target_w_pt = w_mm * PT_PER_MM

        errors: list[str] = []
        warnings: list[str] = []

        if page_count > 1:
            errors.append(f"PDF overflows onto {page_count} pages (must fit on 1 page).")
        if expected_width_mm is not None and abs(W - target_w_pt) > 1.5:
            errors.append(f"PDF width {W:.1f} pt ({W / PT_PER_MM:.1f} mm) differs from target {target_w_pt:.1f} pt ({w_mm:.1f} mm).")

        type3_count = 0
        unembedded_fonts: list[str] = []
        embedded_fonts: list[str] = []
        for _, ext, kind, base, *_ in page.get_fonts(full=True):
            if kind == "Type3":
                type3_count += 1
                continue
            if ext == "n/a":
                unembedded_fonts.append(str(base))
            else:
                embedded_fonts.append(f"{base} ({kind}/{ext})")
        if unembedded_fonts:
            errors.append(f"Unembedded PDF font(s): {sorted(set(unembedded_fonts))}")
        if type3_count > 0:
            warnings.append(f"Detected {type3_count} Type 3 glyph program(s); prefer TrueType (.ttf) fonts for journal print.")

        spans: list[dict[str, Any]] = []
        for block in page.get_text("dict").get("blocks", []):
            for line_idx, line in enumerate(block.get("lines", [])):
                direction = line.get("dir", (1.0, 0.0))
                for sp in line.get("spans", []):
                    if sp.get("text", "").strip():
                        item = dict(sp)
                        item["dir"] = direction
                        item["line"] = (block.get("number", 0), line_idx)
                        spans.append(item)

        def _ink_box(sp: dict[str, Any]) -> Any:
            x0, y0, x1, y1 = sp["bbox"]
            dx, dy = sp["dir"]
            if abs(dx) >= abs(dy):
                h = y1 - y0
                return fitz.Rect(x0 + 0.3, y0 + 0.22 * h, x1 - 0.3, y1 - 0.20 * h)
            w = x1 - x0
            return fitz.Rect(x0 + 0.21 * w, y0 + 0.3, x1 - 0.21 * w, y1 - 0.3)

        tiny_spans: list[str] = []
        clipped_text: list[str] = []
        text_collisions: list[str] = []
        boxes = [(_ink_box(sp), sp) for sp in spans]

        line_max_size: dict[tuple[int, int], float] = {}
        for _, sp in boxes:
            ln = sp["line"]
            line_max_size[ln] = max(line_max_size.get(ln, 0.0), float(sp["size"]))

        for i, (a, sa) in enumerate(boxes):
            txt_a = sa["text"].strip()
            sz_a = float(sa["size"])
            is_sub_super = len(txt_a) <= 4 and sz_a >= 3.6 and line_max_size.get(sa["line"], sz_a) >= min_font_pt
            if sz_a < min_font_pt - 0.05 and not is_sub_super:
                tiny_spans.append(f"{sz_a:.1f}pt:'{txt_a[:24]}'")
            if a.x0 < -0.5 or a.y0 < -0.5 or a.x1 > W + 0.5 or a.y1 > H + 0.5:
                clipped_text.append(txt_a[:32])
            for b, sb in boxes[i + 1 :]:
                txt_b = sb["text"].strip()
                if sa["line"] != sb["line"] and txt_a not in txt_b and txt_b not in txt_a:
                    inter = a & b
                    if not inter.is_empty and inter.get_area() > 0.6:
                        text_collisions.append(f"'{txt_a[:22]}' / '{txt_b[:22]}'")

        segs: list[tuple[Any, Any]] = []
        stroke_widths: list[float] = []
        for d in page.get_drawings():
            if d.get("color") is not None and d.get("width"):
                sw = float(d["width"])
                if sw > 0:
                    stroke_widths.append(sw)
                for item in d.get("items", []):
                    if not item:
                        continue
                    if item[0] == "l":
                        segs.append((item[1], item[2]))
                    elif item[0] == "c" and len(item) >= 5:
                        p0, p1, p2, p3 = item[1], item[2], item[3], item[4]
                        prev = p0
                        for step in range(1, 6):
                            t = step / 5.0
                            mt = 1.0 - t
                            qx = mt**3 * p0.x + 3 * mt**2 * t * p1.x + 3 * mt * t**2 * p2.x + t**3 * p3.x
                            qy = mt**3 * p0.y + 3 * mt**2 * t * p1.y + 3 * mt * t**2 * p2.y + t**3 * p3.y
                            cur = fitz.Point(qx, qy)
                            segs.append((prev, cur))
                            prev = cur

        line_through_text: list[str] = []
        for a, sa in boxes:
            txt_a = sa["text"].strip()
            if len(txt_a) < 2:
                continue
            for p, q in segs:
                if abs(p.x - q.x) + abs(p.y - q.y) < 3.0:
                    continue
                if _seg_hits_rect(p.x, p.y, q.x, q.y, a):
                    line_through_text.append(txt_a[:28])
                    break

        if tiny_spans:
            errors.append(f"Rendered text below {min_font_pt:.1f} pt: {tiny_spans[:5]}")
        if clipped_text:
            errors.append(f"Text clipped by page edge: {clipped_text[:5]}")
        if text_collisions:
            errors.append(f"Text-on-text collision(s): {text_collisions[:5]}")
        if line_through_text:
            warnings.append(f"Line/arrow may pass through text ({len(line_through_text)}): {line_through_text[:5]}")
        thinnest = min(stroke_widths) if stroke_widths else None
        if thinnest is not None and thinnest < min_stroke_pt:
            warnings.append(f"Thinnest stroked line is {thinnest:.2f} pt (< {min_stroke_pt:.1f} pt may fade in print).")

        return {
            "ok": len(errors) == 0,
            "pymupdf_available": True,
            "page_count": page_count,
            "width_pt": round(W, 2),
            "height_pt": round(H, 2),
            "width_mm": round(W / PT_PER_MM, 2),
            "height_mm": round(H / PT_PER_MM, 2),
            "embedded_fonts": sorted(set(embedded_fonts)),
            "type3_count": type3_count,
            "span_count": len(spans),
            "thinnest_stroke_pt": round(thinnest, 3) if thinnest is not None else None,
            "text_collisions": text_collisions,
            "line_through_text": line_through_text,
            "errors": errors,
            "warnings": warnings,
        }
    finally:
        doc.close()


def _find_headless_browser() -> str | None:
    candidates = [
        "chrome",
        "google-chrome",
        "chromium",
        "chromium-browser",
        "msedge",
    ]
    for cmd in candidates:
        found = shutil.which(cmd)
        if found:
            return found
    if os.name == "nt":
        win_paths = (
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        )
        for p in win_paths:
            if Path(p).is_file():
                return p
    return None


def render_html_to_pdf_png(
    html_path: str | Path,
    out_dir: str | Path,
    stem: str = "Main",
    dpi: int = 300,
    also_extract_svg: bool = True,
) -> dict[str, Any]:
    """Export a wrapped HTML/SVG figure to vector ``Main.pdf``, ``Main.png``, and standalone ``Main.svg``."""
    src = Path(html_path).resolve()
    dest = Path(out_dir).resolve()
    dest.mkdir(parents=True, exist_ok=True)
    pdf_out = dest / f"{stem}.pdf"
    png_out = dest / f"{stem}.png"
    svg_out = dest / f"{stem}.svg"

    svg_written: str | None = None
    if also_extract_svg:
        try:
            extract_standalone_svg(src, svg_out, embed_fonts=True)
            svg_written = str(svg_out)
        except ValueError:
            svg_written = None

    browser = _find_headless_browser()
    if not browser:
        return {
            "rendered": False,
            "pdf": None,
            "png": None,
            "svg": svg_written,
            "note": "No headless Chrome/Edge/Chromium binary found on PATH; use browser Print-to-PDF or html_preview.",
        }

    file_uri = src.as_uri()
    cmd_pdf = [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_out}",
        file_uri,
    ]
    proc = subprocess.run(cmd_pdf, capture_output=True, text=True, check=False, timeout=45)
    if proc.returncode != 0 or not pdf_out.is_file():
        # Retry with legacy --headless flag for older Chromium builds
        cmd_pdf[1] = "--headless"
        proc = subprocess.run(cmd_pdf, capture_output=True, text=True, check=False, timeout=45)

    if proc.returncode != 0 or not pdf_out.is_file():
        return {
            "rendered": False,
            "pdf": None,
            "png": None,
            "svg": svg_written,
            "note": f"Headless browser PDF export failed (rc={proc.returncode}): {proc.stderr.strip()[:240]}",
        }

    fitz = _get_fitz()
    if fitz is not None:
        doc = fitz.open(pdf_out)
        try:
            page = doc[0]
            pix = page.get_pixmap(dpi=dpi, alpha=False)
            pix.save(str(png_out))
            embedded_fonts = sorted({f[3] for f in page.get_fonts(full=True) if len(f) > 3})
        finally:
            doc.close()
        return {
            "rendered": True,
            "pdf": str(pdf_out),
            "png": str(png_out),
            "svg": svg_written,
            "pdf_fonts": embedded_fonts,
            "note": f"Rendered vector PDF via {Path(browser).name} and rasterized {dpi} DPI PNG via PyMuPDF.",
        }

    return {
        "rendered": True,
        "pdf": str(pdf_out),
        "png": None,
        "svg": svg_written,
        "pdf_fonts": [],
        "note": f"Rendered vector PDF via {Path(browser).name}; install pymupdf to rasterize {stem}.png automatically.",
    }


# ---------------------------------------------------------------------------
# 5. Concept Contact Sheets & Side-by-Side Visual Diff Plates
# ---------------------------------------------------------------------------


def _load_badge_font(size_px: int = 26) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    fdir = _font_dir()
    for cand in (fdir / "NimbusSans-Bold.otf", fdir / "NimbusSans-Regular.otf"):
        if cand.is_file():
            try:
                return ImageFont.truetype(str(cand), size=size_px)
            except OSError:
                pass
    return ImageFont.load_default()


def make_concept_contact_sheet(
    image_paths: Sequence[str | Path],
    out_path: str | Path,
    labels: Sequence[str] | None = None,
    cols: int = 2,
    tile_width: int = 1000,
    pad: int = 24,
    bg_color: tuple[int, int, int] = (255, 255, 255),
) -> Path:
    """Stitch 2-4 Fig. 1 drafts or gallery references into a clean labeled contact sheet."""
    paths = [Path(p) for p in image_paths]
    if not paths:
        raise ValueError("image_paths must contain at least one image.")
    cols = max(1, min(cols, len(paths)))
    lbls = list(labels) if labels is not None else [chr(ord("A") + i) for i in range(len(paths))]
    if len(lbls) < len(paths):
        lbls.extend(chr(ord("A") + i) for i in range(len(lbls), len(paths)))

    resized: list[Image.Image] = []
    for p in paths:
        with Image.open(p) as im:
            rgb = im.convert("RGB")
            scale = tile_width / max(rgb.width, 1)
            new_h = max(1, int(round(rgb.height * scale)))
            resized.append(rgb.resize((tile_width, new_h), Image.Resampling.LANCZOS))

    rows = math.ceil(len(resized) / cols)
    row_heights = [
        max(resized[r * cols + c].height for c in range(cols) if r * cols + c < len(resized))
        for r in range(rows)
    ]
    header_h = 40
    canvas_w = pad + cols * (tile_width + pad)
    canvas_h = pad + sum(rh + header_h + pad for rh in row_heights)

    sheet = Image.new("RGB", (canvas_w, canvas_h), bg_color)
    draw = ImageDraw.Draw(sheet)
    max_lbl_w = max(80, tile_width - 12)

    y_cursor = pad
    for r in range(rows):
        rh = row_heights[r]
        for c in range(cols):
            idx = r * cols + c
            if idx >= len(resized):
                continue
            x0 = pad + c * (tile_width + pad)
            lbl_txt = str(lbls[idx])
            fitted_font = _load_badge_font(13)
            fitted_sz = 13
            for sz in (26, 22, 18, 15, 13):
                cand_font = _load_badge_font(sz)
                if draw.textlength(lbl_txt, font=cand_font) <= max_lbl_w:
                    fitted_font = cand_font
                    fitted_sz = sz
                    break
            else:
                trimmed = lbl_txt
                while trimmed and draw.textlength(trimmed + "...", font=fitted_font) > max_lbl_w:
                    trimmed = trimmed[:-1]
                lbl_txt = (trimmed.rstrip() + "...") if trimmed else "..."
            y_text = y_cursor + max(2, (header_h - fitted_sz) // 2 - 2)
            draw.text((x0 + 4, y_text), lbl_txt, fill=(31, 36, 41), font=fitted_font)
            tile = resized[idx]
            y_img = y_cursor + header_h
            sheet.paste(tile, (x0, y_img))
            draw.rectangle(
                [x0, y_img, x0 + tile.width - 1, y_img + tile.height - 1],
                outline=(218, 224, 230),
                width=1,
            )
        y_cursor += header_h + rh + pad

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out


def make_side_by_side_diff(
    ref_image_path: str | Path,
    rendered_image_path: str | Path,
    out_path: str | Path,
    labels: tuple[str, str] = ("Target Reference", "Rendered Deliverable"),
    gap: int = 28,
) -> Path:
    """Build a height-matched side-by-side comparison plate for 1:1 visual fidelity audits."""
    with Image.open(ref_image_path) as im_ref, Image.open(rendered_image_path) as im_ren:
        ref = im_ref.convert("RGB")
        ren = im_ren.convert("RGB")

    target_h = max(ref.height, ren.height)
    if ref.height != target_h:
        ref = ref.resize((max(1, int(round(ref.width * target_h / ref.height))), target_h), Image.Resampling.LANCZOS)
    if ren.height != target_h:
        ren = ren.resize((max(1, int(round(ren.width * target_h / ren.height))), target_h), Image.Resampling.LANCZOS)

    pad = 24
    header_h = 42
    canvas_w = pad * 2 + ref.width + gap + ren.width
    canvas_h = pad * 2 + header_h + target_h
    plate = Image.new("RGB", (canvas_w, canvas_h), (255, 255, 255))
    draw = ImageDraw.Draw(plate)
    font = _load_badge_font(24)

    x_left = pad
    x_right = pad + ref.width + gap
    y_img = pad + header_h
    draw.text((x_left, pad + 6), labels[0], fill=(31, 36, 41), font=font)
    draw.text((x_right, pad + 6), labels[1], fill=(31, 36, 41), font=font)
    plate.paste(ref, (x_left, y_img))
    plate.paste(ren, (x_right, y_img))
    draw.rectangle([x_left, y_img, x_left + ref.width - 1, y_img + ref.height - 1], outline=(210, 216, 222), width=1)
    draw.rectangle([x_right, y_img, x_right + ren.width - 1, y_img + ren.height - 1], outline=(210, 216, 222), width=1)

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    plate.save(out)
    return out


# ---------------------------------------------------------------------------
# 6. Optional Editable python-pptx Millimeter Builders & Anti-Cheat Auditor
# ---------------------------------------------------------------------------


def _require_pptx() -> Any:
    mod = _get_pptx()
    if mod is None:
        raise ImportError("python-pptx is required for editable PPTX Fig. 1 builds. Install: pip install python-pptx")
    return mod


def _parse_hex_rgb(hex_color: str) -> tuple[int, int, int]:
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) != 6:
        raise ValueError(f"Expected 6-digit hex color, got {hex_color!r}")
    return int(cleaned[0:2], 16), int(cleaned[2:4], 16), int(cleaned[4:6], 16)


def make_cns_pptx(
    width_mm: float | None = None,
    height_mm: float = 130.0,
    journal: str = "nature",
    canvas_scale: float = 1.0,
) -> tuple[Any, Any]:
    """Create a blank Presentation + Slide sized in exact physical journal millimeters."""
    pptx = _require_pptx()
    w_mm = float(width_mm) if width_mm is not None else JOURNAL_FIG1_WIDTHS_MM.get(journal.lower(), 183.0)
    prs = pptx.Presentation()
    prs.slide_width = pptx.util.Mm(w_mm * canvas_scale)
    prs.slide_height = pptx.util.Mm(height_mm * canvas_scale)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = pptx.dml.color.RGBColor(255, 255, 255)
    return prs, slide


def add_mm_shape(
    slide: Any,
    x_mm: float,
    y_mm: float,
    w_mm: float,
    h_mm: float,
    shape_type: str = "rect",
    fill_hex: str | None = None,
    line_hex: str | None = None,
    line_pt: float = 0.5,
    corner_radius: float = 0.06,
    canvas_scale: float = 1.0,
) -> Any:
    """Add a clean vector shape at exact millimeter coordinates."""
    pptx = _require_pptx()
    from pptx.enum.shapes import MSO_SHAPE  # type: ignore[import-not-found]

    shape_map = {
        "rect": MSO_SHAPE.RECTANGLE,
        "rounded": MSO_SHAPE.ROUNDED_RECTANGLE,
        "oval": MSO_SHAPE.OVAL,
        "trapezoid": MSO_SHAPE.TRAPEZOID,
    }
    mso = shape_map.get(shape_type.lower(), MSO_SHAPE.RECTANGLE)
    shp = slide.shapes.add_shape(
        mso,
        pptx.util.Mm(x_mm * canvas_scale),
        pptx.util.Mm(y_mm * canvas_scale),
        pptx.util.Mm(w_mm * canvas_scale),
        pptx.util.Mm(h_mm * canvas_scale),
    )
    shp.shadow.inherit = False
    if shape_type.lower() == "rounded" and shp.adjustments:
        shp.adjustments[0] = float(corner_radius)
    if fill_hex:
        r, g, b = _parse_hex_rgb(fill_hex)
        shp.fill.solid()
        shp.fill.fore_color.rgb = pptx.dml.color.RGBColor(r, g, b)
    else:
        shp.fill.background()
    if line_hex:
        r, g, b = _parse_hex_rgb(line_hex)
        shp.line.color.rgb = pptx.dml.color.RGBColor(r, g, b)
        shp.line.width = pptx.util.Pt(line_pt * canvas_scale)
    else:
        shp.line.fill.background()
    return shp


def add_mm_textbox(
    slide: Any,
    x_mm: float,
    y_mm: float,
    w_mm: float,
    h_mm: float,
    text: str,
    font_pt: float = 6.5,
    bold: bool = False,
    italic: bool = False,
    color_hex: str = "#1F2429",
    font_name: str = "Arial",
    align: str = "left",
    valign: str = "top",
    canvas_scale: float = 1.0,
) -> Any:
    """Add a native editable sans-serif textbox at exact millimeter coordinates."""
    pptx = _require_pptx()
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN  # type: ignore[import-not-found]

    tb = slide.shapes.add_textbox(
        pptx.util.Mm(x_mm * canvas_scale),
        pptx.util.Mm(y_mm * canvas_scale),
        pptx.util.Mm(w_mm * canvas_scale),
        pptx.util.Mm(h_mm * canvas_scale),
    )
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = pptx.util.Mm(0.4 * canvas_scale)
    tf.margin_right = pptx.util.Mm(0.4 * canvas_scale)
    tf.margin_top = pptx.util.Mm(0.2 * canvas_scale)
    tf.margin_bottom = pptx.util.Mm(0.2 * canvas_scale)
    valign_map = {"top": MSO_ANCHOR.TOP, "middle": MSO_ANCHOR.MIDDLE, "bottom": MSO_ANCHOR.BOTTOM}
    tf.vertical_anchor = valign_map.get(valign.lower(), MSO_ANCHOR.TOP)

    align_map = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}
    pp_align = align_map.get(align.lower(), PP_ALIGN.LEFT)
    r, g, b = _parse_hex_rgb(color_hex)

    for idx, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = pp_align
        run = p.add_run()
        run.text = line
        run.font.name = font_name
        run.font.size = pptx.util.Pt(font_pt * canvas_scale)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = pptx.dml.color.RGBColor(r, g, b)
    return tb


def add_mm_arrow(
    slide: Any,
    x1_mm: float,
    y1_mm: float,
    x2_mm: float,
    y2_mm: float,
    color_hex: str = "#303A40",
    line_pt: float = 0.75,
    dashed: bool = False,
    head_end: bool = True,
    head_start: bool = False,
    canvas_scale: float = 1.0,
) -> Any:
    """Add a straight vector connector arrow at exact millimeter coordinates."""
    pptx = _require_pptx()
    from pptx.enum.dml import MSO_LINE  # type: ignore[import-not-found]
    from pptx.enum.shapes import MSO_CONNECTOR  # type: ignore[import-not-found]
    from pptx.oxml.xmlchemy import OxmlElement  # type: ignore[import-not-found]

    conn = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT,
        pptx.util.Mm(x1_mm * canvas_scale),
        pptx.util.Mm(y1_mm * canvas_scale),
        pptx.util.Mm(x2_mm * canvas_scale),
        pptx.util.Mm(y2_mm * canvas_scale),
    )
    r, g, b = _parse_hex_rgb(color_hex)
    conn.line.color.rgb = pptx.dml.color.RGBColor(r, g, b)
    conn.line.width = pptx.util.Pt(line_pt * canvas_scale)
    if dashed:
        conn.line.dash_style = MSO_LINE.DASH

    ln = conn.line._get_or_add_ln()
    if head_end:
        tail = OxmlElement("a:tailEnd")
        tail.set("type", "triangle")
        tail.set("w", "med")
        tail.set("len", "med")
        ln.append(tail)
    if head_start:
        head = OxmlElement("a:headEnd")
        head.set("type", "triangle")
        head.set("w", "med")
        head.set("len", "med")
        ln.append(head)
    return conn


def add_mm_picture(
    slide: Any,
    image_path: str | Path,
    x_mm: float,
    y_mm: float,
    w_mm: float | None = None,
    h_mm: float | None = None,
    canvas_scale: float = 1.0,
) -> Any:
    """Embed a cropped transparent motif or verified data inset at exact millimeter coordinates."""
    pptx = _require_pptx()
    kwargs: dict[str, Any] = {}
    if w_mm is not None:
        kwargs["width"] = pptx.util.Mm(w_mm * canvas_scale)
    if h_mm is not None:
        kwargs["height"] = pptx.util.Mm(h_mm * canvas_scale)
    return slide.shapes.add_picture(
        str(image_path),
        pptx.util.Mm(x_mm * canvas_scale),
        pptx.util.Mm(y_mm * canvas_scale),
        **kwargs,
    )


def render_pptx_to_images(
    pptx_path: str | Path,
    out_dir: str | Path,
    stem: str = "Main",
    dpi: int = 300,
) -> dict[str, Any]:
    """Render a PPTX slide to PDF and PNG via LibreOffice (cross-platform) if installed."""
    src = Path(pptx_path).resolve()
    dest = Path(out_dir).resolve()
    dest.mkdir(parents=True, exist_ok=True)
    pdf_out = dest / f"{stem}.pdf"
    png_out = dest / f"{stem}.png"

    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        return {
            "rendered": False,
            "pdf": None,
            "png": None,
            "note": "LibreOffice (soffice) not found on PATH; export Main.pdf / Main.png via PowerPoint or LibreOffice.",
        }

    proc = subprocess.run(
        [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(dest), str(src)],
        capture_output=True,
        text=True,
        check=False,
    )
    converted_pdf = dest / f"{src.stem}.pdf"
    if proc.returncode != 0 or not converted_pdf.is_file():
        return {
            "rendered": False,
            "pdf": None,
            "png": None,
            "note": f"LibreOffice PDF export failed (rc={proc.returncode}): {proc.stderr.strip() or proc.stdout.strip()}",
        }
    if converted_pdf != pdf_out:
        shutil.move(str(converted_pdf), str(pdf_out))

    fitz = _get_fitz()
    if fitz is not None:
        doc = fitz.open(pdf_out)
        try:
            pix = doc[0].get_pixmap(dpi=dpi, alpha=False)
            pix.save(str(png_out))
        finally:
            doc.close()
        return {"rendered": True, "pdf": str(pdf_out), "png": str(png_out), "note": "Rendered via LibreOffice + PyMuPDF."}

    return {"rendered": False, "pdf": str(pdf_out), "png": None, "note": "PDF exported; install pymupdf for PNG rasterization."}


def _is_chromatic_rgb(rgb: tuple[int, int, int]) -> bool:
    r, g, b = rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0
    _, s, v = colorsys.rgb_to_hsv(r, g, b)
    return s >= 0.16 and 0.12 <= v <= 0.96


def _hue_bucket(rgb: tuple[int, int, int]) -> int:
    r, g, b = rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0
    h, _, _ = colorsys.rgb_to_hsv(r, g, b)
    return int(round(h * 12)) % 12


def audit_pptx_figure(
    pptx_path: str | Path,
    expected_width_mm: float | None = None,
    canvas_scale: float = 1.0,
    max_single_image_coverage: float = 0.60,
    max_bordered_boxes: int = 28,
    max_words: int = 180,
    min_font_pt: float = 5.0,
) -> dict[str, Any]:
    """Run deterministic anti-cheat, anti-AI-slop, and physical layout checks on an editable Fig. 1 PPTX."""
    pptx = _require_pptx()
    from pptx.enum.dml import MSO_FILL  # type: ignore[import-not-found]
    from pptx.enum.shapes import MSO_SHAPE_TYPE  # type: ignore[import-not-found]

    prs = pptx.Presentation(str(pptx_path))
    if not prs.slides:
        return {"ok": False, "errors": ["Presentation contains zero slides."], "warnings": []}

    slide = prs.slides[0]
    emu_per_mm = 36000.0
    slide_w_mm = prs.slide_width / emu_per_mm / canvas_scale
    slide_h_mm = prs.slide_height / emu_per_mm / canvas_scale
    slide_area = max(float(prs.slide_width * prs.slide_height), 1.0)

    errors: list[str] = []
    warnings: list[str] = []

    if expected_width_mm is not None and abs(slide_w_mm - expected_width_mm) > 1.5:
        warnings.append(
            f"Slide physical width {slide_w_mm:.1f} mm differs from target {expected_width_mm:.1f} mm (scale={canvas_scale})."
        )

    full_image_paste = False
    max_img_cov = 0.0
    bordered_boxes: list[tuple[int, int, int, int]] = []
    outside_shapes: list[str] = []
    tiny_fonts: list[dict[str, Any]] = []
    unicode_issues: list[str] = []
    chromatic_buckets: set[int] = set()
    word_count = 0

    for shp in slide.shapes:
        left, top, width, height = int(shp.left), int(shp.top), int(shp.width), int(shp.height)
        right, bottom = left + width, top + height
        tol = int(1.0 * emu_per_mm * canvas_scale)
        if left < -tol or top < -tol or right > prs.slide_width + tol or bottom > prs.slide_height + tol:
            outside_shapes.append(shp.name)

        if shp.shape_type == MSO_SHAPE_TYPE.PICTURE:
            cov = float(width * height) / slide_area
            max_img_cov = max(max_img_cov, cov)
            if cov > max_single_image_coverage:
                full_image_paste = True
                errors.append(
                    f"Single image '{shp.name}' covers {cov * 100:.1f}% of slide (>{max_single_image_coverage * 100:.0f}%): "
                    "reconstruct vectors/text natively instead of pasting a full background image."
                )

        if shp.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE:
            has_visible_line = False
            try:
                if shp.line.fill.type not in (None, MSO_FILL.BACKGROUND):
                    has_visible_line = True
                    rgb = tuple(shp.line.color.rgb)
                    if _is_chromatic_rgb(rgb):
                        chromatic_buckets.add(_hue_bucket(rgb))
            except Exception:
                pass
            try:
                if shp.fill.type not in (None, MSO_FILL.BACKGROUND) and shp.fill.fore_color.rgb is not None:
                    rgb = tuple(shp.fill.fore_color.rgb)
                    if _is_chromatic_rgb(rgb):
                        chromatic_buckets.add(_hue_bucket(rgb))
            except Exception:
                pass
            if has_visible_line and width > int(4 * emu_per_mm * canvas_scale) and height > int(4 * emu_per_mm * canvas_scale):
                bordered_boxes.append((left, top, right, bottom))

        if shp.has_text_frame:
            txt = shp.text_frame.text.strip()
            if txt:
                word_count += len(txt.split())
                bad_uni = detect_unicode_fallback_chars(txt)
                if bad_uni:
                    unicode_issues.extend(bad_uni)
            for p in shp.text_frame.paragraphs:
                for run in p.runs:
                    if run.font.size is not None:
                        eff_pt = float(run.font.size.pt) / canvas_scale
                        if eff_pt < min_font_pt:
                            tiny_fonts.append({"shape": shp.name, "pt": round(eff_pt, 2), "text": run.text[:24]})
                    try:
                        if run.font.color is not None and run.font.color.rgb is not None:
                            rgb = tuple(run.font.color.rgb)
                            if _is_chromatic_rgb(rgb):
                                chromatic_buckets.add(_hue_bucket(rgb))
                    except Exception:
                        pass

    nested_pairs = 0
    for i, a in enumerate(bordered_boxes):
        for j, b in enumerate(bordered_boxes):
            if i == j:
                continue
            if b[0] >= a[0] and b[1] >= a[1] and b[2] <= a[2] and b[3] <= a[3]:
                if (b[2] - b[0]) * (b[3] - b[1]) < 0.92 * (a[2] - a[0]) * (a[3] - a[1]):
                    nested_pairs += 1

    if len(bordered_boxes) > max_bordered_boxes:
        warnings.append(f"High bordered-box count ({len(bordered_boxes)} > {max_bordered_boxes}): prefer borderless soft washes.")
    if nested_pairs > 2:
        warnings.append(f"Detected {nested_pairs} nested bordered box-in-box pairs: flatten container nesting.")
    if len(chromatic_buckets) > 5:
        warnings.append(f"Palette uses {len(chromatic_buckets)} distinct chromatic hue families (>5): keep 2 dominant + 1-2 accents.")
    if word_count > max_words:
        warnings.append(f"Canvas word count ({word_count}) exceeds budget ({max_words}).")
    if outside_shapes:
        errors.append(f"Shapes extend outside slide bounds: {outside_shapes}")
    if tiny_fonts:
        warnings.append(f"Printed font size below {min_font_pt:.1f} pt: {tiny_fonts[:5]}")
    if unicode_issues:
        warnings.append(f"Raw Unicode sub/superscript glyphs detected ({sorted(set(unicode_issues))}).")

    return {
        "ok": len(errors) == 0,
        "slide_width_mm": round(slide_w_mm, 2),
        "slide_height_mm": round(slide_h_mm, 2),
        "max_single_image_coverage": round(max_img_cov, 4),
        "full_image_paste_detected": full_image_paste,
        "bordered_box_count": len(bordered_boxes),
        "nested_box_pairs": nested_pairs,
        "chromatic_hue_families": len(chromatic_buckets),
        "word_count": word_count,
        "outside_shapes": outside_shapes,
        "tiny_fonts": tiny_fonts,
        "unicode_issues": sorted(set(unicode_issues)),
        "errors": errors,
        "warnings": warnings,
    }


# ---------------------------------------------------------------------------
# 6b. Silent Cross-Platform Native SVG Packaging into .pptx (OOXML svgBlip)
# ---------------------------------------------------------------------------

_SVG_NS_URI = "http://www.w3.org/2000/svg"
_XLINK_NS_URI = "http://www.w3.org/1999/xlink"


def _path_endpoints_and_tangents(
    d_str: str,
) -> tuple[tuple[float, float, float, float] | None, tuple[float, float, float, float] | None]:
    """Return start/end (x, y, dx, dy) tangents for materializing SVG <marker> arrowheads."""
    tokens = re.findall(r"[MmLlHhVvCcQqSsTtAaZz]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", d_str)
    i, cmd = 0, ""
    cx = cy = sx = sy = 0.0
    first_seg: tuple[float, float, float, float] | None = None
    last_seg: tuple[float, float, float, float] | None = None
    last_ctrl: tuple[float, float] | None = None

    def _rec(px: float, py: float, nx: float, ny: float, tx: float | None = None, ty: float | None = None) -> None:
        nonlocal first_seg, last_seg
        sdx = (tx if tx is not None else nx) - px
        sdy = (ty if ty is not None else ny) - py
        edx = nx - (tx if tx is not None else px)
        edy = ny - (ty if ty is not None else py)
        if first_seg is None and (abs(sdx) + abs(sdy)) > 1e-6:
            first_seg = (px, py, sdx, sdy)
        if (abs(edx) + abs(edy)) > 1e-6:
            last_seg = (nx, ny, edx, edy)

    while i < len(tokens):
        if re.match(r"^[A-Za-z]$", tokens[i]):
            cmd = tokens[i]
            i += 1
            if cmd in ("Z", "z"):
                _rec(cx, cy, sx, sy)
                cx, cy, last_ctrl = sx, sy, None
                continue
        if not cmd:
            break
        rel, u = cmd.islower(), cmd.upper()
        if u == "M" and i + 1 < len(tokens):
            cx, cy = float(tokens[i]) + (cx if rel else 0.0), float(tokens[i + 1]) + (cy if rel else 0.0)
            sx, sy, last_ctrl, i, cmd = cx, cy, None, i + 2, ("l" if rel else "L")
        elif u == "L" and i + 1 < len(tokens):
            nx, ny = float(tokens[i]) + (cx if rel else 0.0), float(tokens[i + 1]) + (cy if rel else 0.0)
            _rec(cx, cy, nx, ny)
            cx, cy, last_ctrl, i = nx, ny, None, i + 2
        elif u == "H" and i < len(tokens):
            nx = float(tokens[i]) + (cx if rel else 0.0)
            _rec(cx, cy, nx, cy)
            cx, last_ctrl, i = nx, None, i + 1
        elif u == "V" and i < len(tokens):
            ny = float(tokens[i]) + (cy if rel else 0.0)
            _rec(cx, cy, cx, ny)
            cy, last_ctrl, i = ny, None, i + 1
        elif u == "Q" and i + 3 < len(tokens):
            x1, y1 = float(tokens[i]) + (cx if rel else 0.0), float(tokens[i + 1]) + (cy if rel else 0.0)
            nx, ny = float(tokens[i + 2]) + (cx if rel else 0.0), float(tokens[i + 3]) + (cy if rel else 0.0)
            _rec(cx, cy, nx, ny, x1, y1)
            cx, cy, last_ctrl, i = nx, ny, (x1, y1), i + 4
        elif u == "C" and i + 5 < len(tokens):
            x1, y1 = float(tokens[i]) + (cx if rel else 0.0), float(tokens[i + 1]) + (cy if rel else 0.0)
            x2, y2 = float(tokens[i + 2]) + (cx if rel else 0.0), float(tokens[i + 3]) + (cy if rel else 0.0)
            nx, ny = float(tokens[i + 4]) + (cx if rel else 0.0), float(tokens[i + 5]) + (cy if rel else 0.0)
            if first_seg is None and (abs(x1 - cx) + abs(y1 - cy)) > 1e-6:
                first_seg = (cx, cy, x1 - cx, y1 - cy)
            tx = x2 if (abs(nx - x2) + abs(ny - y2)) > 1e-6 else x1
            ty = y2 if (abs(nx - x2) + abs(ny - y2)) > 1e-6 else y1
            last_seg = (nx, ny, nx - tx, ny - ty)
            cx, cy, last_ctrl, i = nx, ny, (x2, y2), i + 6
        elif u == "S" and i + 3 < len(tokens):
            x2, y2 = float(tokens[i]) + (cx if rel else 0.0), float(tokens[i + 1]) + (cy if rel else 0.0)
            nx, ny = float(tokens[i + 2]) + (cx if rel else 0.0), float(tokens[i + 3]) + (cy if rel else 0.0)
            x1 = (2 * cx - last_ctrl[0]) if last_ctrl else cx
            y1 = (2 * cy - last_ctrl[1]) if last_ctrl else cy
            if first_seg is None:
                first_seg = (cx, cy, x1 - cx, y1 - cy)
            last_seg = (nx, ny, nx - x2, ny - y2)
            cx, cy, last_ctrl, i = nx, ny, (x2, y2), i + 4
        elif u == "T" and i + 1 < len(tokens):
            nx, ny = float(tokens[i]) + (cx if rel else 0.0), float(tokens[i + 1]) + (cy if rel else 0.0)
            x1 = (2 * cx - last_ctrl[0]) if last_ctrl else cx
            y1 = (2 * cy - last_ctrl[1]) if last_ctrl else cy
            _rec(cx, cy, nx, ny, x1, y1)
            cx, cy, last_ctrl, i = nx, ny, (x1, y1), i + 2
        elif u == "A" and i + 6 < len(tokens):
            nx, ny = float(tokens[i + 5]) + (cx if rel else 0.0), float(tokens[i + 6]) + (cy if rel else 0.0)
            _rec(cx, cy, nx, ny)
            cx, cy, last_ctrl, i = nx, ny, None, i + 7
        else:
            break
    return first_seg, last_seg


def _materialize_svg_markers(svg_text: str) -> str:
    """Replace SVG <marker> arrowheads with explicit <polygon> triangles for Office compatibility."""
    ET.register_namespace("", _SVG_NS_URI)
    ET.register_namespace("xlink", _XLINK_NS_URI)
    try:
        root = ET.fromstring(svg_text)
    except ET.ParseError:
        return svg_text

    markers: dict[str, tuple[str, float, float, float, str]] = {}
    for elem in root.iter():
        if elem.tag.split("}")[-1].lower() == "marker":
            mid = elem.attrib.get("id")
            if not mid:
                continue
            mw = float(re.sub(r"[^0-9.]", "", elem.attrib.get("markerWidth", "6")) or 6.0)
            mh = float(re.sub(r"[^0-9.]", "", elem.attrib.get("markerHeight", "5")) or 5.0)
            mu = elem.attrib.get("markerUnits", "strokeWidth")
            vb_parts = [float(v) for v in re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)", elem.attrib.get("viewBox", ""))]
            refx = float(re.sub(r"[^0-9.]", "", elem.attrib.get("refX", elem.attrib.get("refx", "2"))) or 2.0)
            ref_frac = (refx / vb_parts[2]) if len(vb_parts) == 4 and vb_parts[2] > 0 else 0.25
            mfill = ""
            for ch in elem.iter():
                f = ch.attrib.get("fill")
                if f and f.lower() != "none":
                    mfill = f
                    break
            markers[mid] = (mfill, mw, mh, ref_frac, mu)

    if not markers:
        return svg_text

    parent_map = {child: parent for parent in root.iter() for child in parent}
    to_insert: list[tuple[ET.Element, int, ET.Element]] = []
    for elem in list(root.iter()):
        tag = elem.tag.split("}")[-1].lower()
        if tag not in ("line", "path", "polyline"):
            continue
        m_end, m_start = elem.attrib.get("marker-end", ""), elem.attrib.get("marker-start", "")
        if not m_end and not m_start:
            continue
        start_seg = end_seg = None
        if tag == "line":
            x1, y1 = float(elem.attrib.get("x1", "0")), float(elem.attrib.get("y1", "0"))
            x2, y2 = float(elem.attrib.get("x2", "0")), float(elem.attrib.get("y2", "0"))
            start_seg, end_seg = (x1, y1, x2 - x1, y2 - y1), (x2, y2, x2 - x1, y2 - y1)
        elif tag == "polyline":
            nums = [float(v) for v in re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)", elem.attrib.get("points", ""))]
            if len(nums) >= 4:
                start_seg = (nums[0], nums[1], nums[2] - nums[0], nums[3] - nums[1])
                end_seg = (nums[-2], nums[-1], nums[-2] - nums[-4], nums[-1] - nums[-3])
        elif tag == "path":
            start_seg, end_seg = _path_endpoints_and_tangents(elem.attrib.get("d", ""))

        sw = float(re.sub(r"[^0-9.]", "", elem.attrib.get("stroke-width", "1.5")) or 1.5)
        stroke_col = elem.attrib.get("stroke", "#1F2429")
        parent = parent_map.get(elem)
        if parent is None:
            continue
        idx = list(parent).index(elem) + 1
        for attr_name, raw_ref, seg, flip in (
            ("marker-end", m_end, end_seg, False),
            ("marker-start", m_start, start_seg, True),
        ):
            if not raw_ref or seg is None:
                continue
            mm = re.search(r"url\(\s*#([^)\s]+)\s*\)", raw_ref)
            if not mm or mm.group(1) not in markers:
                continue
            mfill, mw, mh, ref_frac, mu = markers[mm.group(1)]
            scale = sw if mu.lower() == "strokewidth" else 1.0
            length = max(4.5, min(14.0, mw * scale))
            half_w = max(2.4, min(7.5, 0.5 * mh * scale))
            px, py, dx, dy = seg
            if flip:
                dx, dy = -dx, -dy
            mag = math.hypot(dx, dy)
            if mag < 1e-6:
                continue
            ux, uy = dx / mag, dy / mag
            nx, ny = -uy, ux
            back = length * max(0.15, min(0.85, ref_frac))
            fwd = length - back
            tip_x, tip_y = px + ux * fwd, py + uy * fwd
            base_x, base_y = px - ux * back, py - uy * back
            p1, p2 = (base_x + nx * half_w, base_y + ny * half_w), (base_x - nx * half_w, base_y - ny * half_w)
            poly = ET.Element(
                f"{{{_SVG_NS_URI}}}polygon",
                {
                    "points": f"{tip_x:.2f},{tip_y:.2f} {p1[0]:.2f},{p1[1]:.2f} {p2[0]:.2f},{p2[1]:.2f}",
                    "fill": mfill or stroke_col,
                    "stroke": "none",
                },
            )
            if "opacity" in elem.attrib:
                poly.set("opacity", elem.attrib["opacity"])
            if "transform" in elem.attrib:
                poly.set("transform", elem.attrib["transform"])
            to_insert.append((parent, idx, poly))
            del elem.attrib[attr_name]

    for parent, idx, poly in reversed(to_insert):
        parent.insert(idx, poly)
    return ET.tostring(root, encoding="unicode")


def _prepare_svg_for_office(svg_text: str) -> bytes:
    """Clean SVG for PowerPoint/WPS native svgBlip fidelity (zero base64 font bloat, SVG 1.1 compat)."""
    svg = re.sub(r"@font-face\s*\{[^}]*\}", "", svg_text, flags=re.S)
    svg = _materialize_svg_markers(svg)
    m = re.search(r"<svg\b([^>]*)>", svg, flags=re.I | re.S)
    if m:
        attrs = m.group(1)
        vb = re.search(
            r"""viewBox\s*=\s*["']\s*[-0-9.]+\s+[-0-9.]+\s+([0-9.]+)\s+([0-9.]+)\s*["']""",
            attrs,
            flags=re.I,
        )
        extra = ""
        if vb:
            if not re.search(r"\bwidth\s*=", attrs, flags=re.I):
                extra += f' width="{vb.group(1)}"'
            if not re.search(r"\bheight\s*=", attrs, flags=re.I):
                extra += f' height="{vb.group(2)}"'
        if "xmlns:xlink" not in attrs:
            extra += ' xmlns:xlink="http://www.w3.org/1999/xlink"'
        if extra:
            svg = svg[: m.start()] + "<svg" + attrs + extra + ">" + svg[m.end() :]
    svg = re.sub(r"(<image\b[^>]*?)(?<!xlink:)\bhref=", r"\1xlink:href=", svg, flags=re.I | re.S)
    svg = re.sub(
        r"""\b(fill|stroke)\s*=\s*["']rgba\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*([0-9.]+)\s*\)["']""",
        r'\1="rgb(\2,\3,\4)" \1-opacity="\5"',
        svg,
        flags=re.I,
    )
    return svg.encode("utf-8")


def package_svg_as_pptx(
    svg_or_html_path: str | Path,
    out_pptx_path: str | Path,
    png_fallback_path: str | Path | None = None,
    width_mm: float | None = None,
    journal: str = "nature",
    canvas_scale: float = 2.0,
) -> dict[str, Any]:
    """Package Main.svg (or Fig1_source.html) into a lossless Office svgBlip .pptx silently.

    Zero GUI windows, cross-platform, preserves gradients/opacity/icons/arrowheads with ~99% fidelity.
    In PowerPoint 2019+/365 or modern WPS, right-click -> 'Convert to Shape' ungroups into editable shapes.
    """
    pptx = _require_pptx()
    from pptx.opc.constants import RELATIONSHIP_TYPE as RT
    from pptx.opc.package import Part
    from pptx.opc.packuri import PackURI
    from pptx.oxml import parse_xml

    src = Path(svg_or_html_path)
    raw = src.read_text(encoding="utf-8")
    m_svg = re.search(r"(<svg\b[^>]*>.*?</svg>)", raw, flags=re.DOTALL | re.IGNORECASE)
    if not m_svg:
        raise ValueError(f"No <svg> element found in {src}")
    svg_bytes = _prepare_svg_for_office(m_svg.group(1))

    w_mm = float(width_mm) if width_mm is not None else None
    if w_mm is None:
        mp = re.search(r"@page\s*\{\s*size:\s*([0-9.]+)\s*mm", raw)
        w_mm = float(mp.group(1)) if mp else JOURNAL_FIG1_WIDTHS_MM.get(journal.lower(), 183.0)

    vb = re.search(
        rb"""viewBox\s*=\s*["']\s*[-0-9.]+\s+[-0-9.]+\s+([0-9.]+)\s+([0-9.]+)\s*["']""",
        svg_bytes,
        flags=re.I,
    )
    vb_w, vb_h = (float(vb.group(1)), float(vb.group(2))) if vb else (1120.0, 700.0)
    h_mm = w_mm * (vb_h / vb_w)

    fb_path = Path(png_fallback_path) if png_fallback_path else (src.parent / "Main.png")
    temp_fb: Path | None = None
    if not fb_path.is_file():
        temp_fb = Path(out_pptx_path).with_suffix(".fallback_tmp.png")
        temp_fb.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (max(64, int(round(vb_w))), max(64, int(round(vb_h)))), (255, 255, 255)).save(temp_fb)
        fb_path = temp_fb

    try:
        prs, slide = make_cns_pptx(width_mm=w_mm, height_mm=h_mm, journal=journal, canvas_scale=canvas_scale)
        pic = slide.shapes.add_picture(str(fb_path), 0, 0, prs.slide_width, prs.slide_height)
        svg_part = Part(PackURI("/ppt/media/image_vector.svg"), "image/svg+xml", prs.part.package, svg_bytes)
        r_id_svg = slide.part.relate_to(svg_part, RT.IMAGE)
        ext_lst = parse_xml(
            '<a:extLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<a:ext uri="{96DAC541-7B7A-43D3-8B79-37D633B846F1}">'
            f'<asvg:svgBlip xmlns:asvg="http://schemas.microsoft.com/office/drawing/2016/SVG/main" r:embed="{r_id_svg}"/>'
            "</a:ext></a:extLst>"
        )
        pic._element.blipFill.blip.append(ext_lst)
        out = Path(out_pptx_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        prs.save(str(out))
    finally:
        if temp_fb is not None and temp_fb.exists():
            temp_fb.unlink(missing_ok=True)

    return {
        "ok": True,
        "pptx": str(Path(out_pptx_path)),
        "width_mm": round(w_mm, 2),
        "height_mm": round(h_mm, 2),
        "canvas_scale": canvas_scale,
        "svg_bytes": len(svg_bytes),
        "note": "Embedded native Office svgBlip vector; in PowerPoint 2019+/365 or modern WPS, right-click -> 'Convert to Shape' to edit shapes.",
    }


__all__ = [
    "CNS_PALETTES",
    "GALLERY_BASE_URL",
    "JOURNAL_FIG1_WIDTHS_MM",
    "JOURNAL_PANEL_LABEL_STYLE",
    "PT_PER_MM",
    "VALID_GALLERY_DISCIPLINES",
    "VALID_GALLERY_FAMILIES",
    "VALID_GALLERY_HERO_PATTERNS",
    "VALID_GALLERY_RESULT_PATTERNS",
    "add_mm_arrow",
    "add_mm_picture",
    "add_mm_shape",
    "add_mm_textbox",
    "audit_pdf_print",
    "audit_pptx_figure",
    "audit_svg_html",
    "build_nimbus_font_face_css",
    "compute_svg_font_scale",
    "crop_isolated_motif",
    "download_gallery_refs",
    "ensure_project_palette",
    "extract_standalone_svg",
    "extract_transparent_icon",
    "inline_image_data_uri",
    "make_cns_pptx",
    "make_concept_contact_sheet",
    "make_palette_diverging_cmap",
    "make_side_by_side_diff",
    "package_svg_as_pptx",
    "pick_curated_palette",
    "pptx_available",
    "render_html_to_pdf_png",
    "render_pptx_to_images",
    "resolve_gallery_venue",
    "sample_distinct_palettes",
    "save_project_palette",
    "search_gallery_inspiration",
    "slice_icon_sheet",
    "svg_arrow_marker_def",
    "wrap_cns_svg_html",
]


def _cli_main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="CNS Figure 1 SVG/HTML & PDF print-audit CLI.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_aud = sub.add_parser("audit", help="Run SVG/HTML and/or PDF print audit.")
    p_aud.add_argument("input", type=Path, help="Path to Fig1_source.html, Main.svg, or Main.pdf")
    p_aud.add_argument("--width-mm", type=float, default=None)
    p_aud.add_argument("--journal", default="nature", choices=("nature", "cell", "science", "conference"))

    p_pkg = sub.add_parser("package-pptx", help="Silently package Main.svg/Fig1_source.html into native svgBlip .pptx.")
    p_pkg.add_argument("input", type=Path, help="Path to Main.svg or Fig1_source.html")
    p_pkg.add_argument("-o", "--output", type=Path, default=None)
    p_pkg.add_argument("--width-mm", type=float, default=None)
    p_pkg.add_argument("--journal", default="nature", choices=("nature", "cell", "science", "conference"))
    p_pkg.add_argument("--scale", type=float, default=2.0)

    args = parser.parse_args(argv)
    if args.cmd == "package-pptx":
        src = args.input.resolve()
        out = args.output.resolve() if args.output else (src.parent / "Fig1_vector.pptx")
        res = package_svg_as_pptx(src, out, width_mm=args.width_mm, journal=args.journal, canvas_scale=args.scale)
        print(json.dumps(res, indent=2))
        return 0 if res.get("ok") else 1

    if args.cmd == "audit":
        src = args.input.resolve()
        if src.suffix.lower() == ".pdf":
            res = audit_pdf_print(src, expected_width_mm=args.width_mm, journal=args.journal)
        else:
            res = audit_svg_html(src, journal=args.journal, width_mm=args.width_mm)
        print(json.dumps(res, indent=2))
        return 0 if res.get("ok") else 1

    return 0


if __name__ == "__main__":
    raise SystemExit(_cli_main())

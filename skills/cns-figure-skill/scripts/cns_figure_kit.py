#!/usr/bin/env python3
"""
Self-contained CNS (Cell / Nature / Science) results-figure toolkit.

Provides:
- Shared print typography with explicit font selection
- Workspace palette discovery, persistence, and 28 curated CNS palettes with constrained random selection
- Physical-millimeter layout geometry (never bbox_inches="tight")
- Compact experimental/analytical workflow micro-schematic & cropped text-free icon helpers
- Plotted-data SHA-256 invariance verification & PyMuPDF QA audit
- Canonical figures_final/FigX/ lifecycle, archival, cleanup, and PDF merging
"""

from __future__ import annotations

import os
import warnings
import csv
import datetime as _dt
import hashlib
import json
import random
import re
import shutil
import sys
import tempfile
import zipfile
from collections import deque
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap, to_hex, to_rgb
from matplotlib.lines import Line2D
from matplotlib.offsetbox import AnnotationBbox, OffsetImage
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle
from matplotlib.text import Text
from PIL import Image


def _get_fitz() -> Any | None:
    """Import PyMuPDF lazily so core plotting works cleanly even if pymupdf is absent."""
    try:
        import pymupdf as fitz  # type: ignore

        return fitz
    except ImportError:
        try:
            import fitz  # type: ignore

            return fitz
        except ImportError:
            return None

SKILL_DIR = Path(__file__).resolve().parent.parent
FONT_DIR = SKILL_DIR / "assets" / "fonts"

FONT_WHITELIST = ("NimbusSans", "Helvetica", "Arial", "TimesNewRoman")


def figure_font() -> str:
    """Resolve one family for plots, schematics and editable slides."""
    requested = os.getenv("CNS_FIGURE_FONT", "").strip()
    names = {f.name.casefold(): f.name for f in font_manager.fontManager.ttflist}
    if requested:
        if requested.casefold() not in names and requested != "Nimbus Sans":
            raise ValueError(f"Install {requested!r} before drawing, then refresh the Matplotlib font cache.")
        return names.get(requested.casefold(), requested)
    for family in ("Arial", "Times New Roman"):
        if family.casefold() in names:
            return family
    warnings.warn("Install Arial or Times New Roman for final figures. Preview uses bundled Nimbus Sans.", stacklevel=2)
    return "Nimbus Sans"


def font_postscript_names(family: str) -> set[str]:
    """Return actual PDF face identifiers, including bold and italic variants."""
    paths = {f.fname for f in font_manager.fontManager.ttflist if f.name == family}
    if family == "Nimbus Sans":
        paths.update(str(p) for p in FONT_DIR.glob("NimbusSans-*.otf"))
    return {font_manager.get_font(path).postscript_name for path in paths}


# Raw Unicode subscripts/superscripts & glyphs missing from NimbusSans-Regular
FORBIDDEN_UNICODE_PATTERN = re.compile(r"[₁₂₃₄₅₆₇₈₉₀⁺⁻⁼⁽⁾ₐₑₒₓₕₖₗₘₙₚₛₜ]")

PRINT_TYPE = dict(panel_label_size_pt=8.0, title_size_pt=8.0, axis_label_size_pt=7.5,
                  tick_size_pt=6.5, annotation_size_pt=6.5)

JOURNAL_PRESETS: dict[str, dict[str, Any]] = {
    "nature": {
        "name": "Nature",
        "double_col_mm": 183.0,
        "one_half_col_mm": 120.0,
        "single_col_mm": 89.0,
        "max_height_mm": 247.0,
        "panel_label_case": "lower",
        **PRINT_TYPE,
    },
    "cell": {
        "name": "Cell",
        "double_col_mm": 174.0,
        "one_half_col_mm": 114.0,
        "single_col_mm": 85.0,
        "max_height_mm": 234.0,
        "panel_label_case": "upper",
        **PRINT_TYPE,
    },
    "science": {
        "name": "Science",
        "double_col_mm": 180.0,
        "one_half_col_mm": 120.0,
        "single_col_mm": 57.0,
        "max_height_mm": 240.0,
        "panel_label_case": "upper",
        **PRINT_TYPE,
    },
    "conference": {
        "name": "Conference",
        "double_col_mm": 170.0,
        "one_half_col_mm": 120.0,
        "single_col_mm": 82.0,
        "max_height_mm": 230.0,
        "panel_label_case": "lower",
        **PRINT_TYPE,
    },
}

CNS_PALETTES: dict[str, dict[str, Any]] = {
    "coral_slate": {
        "name": "coral_slate",
        "style": "balanced-cns",
        "disciplines": ("bio-med", "ai-comp", "mat-chem", "phys-eng", "energy-env", "inter-soc"),
        "description": "High-clarity flagship default: coral focal accent paired with steel-blue comparator and charcoal ink.",
        "primary": "#D84A3A",
        "secondary": "#3B75A9",
        "accent": "#E69F00",
        "positive": "#2A8C6E",
        "negative": "#B83B3A",
        "neutral": "#8D96A0",
        "muted": "#C9D0D8",
        "ink": "#1F2429",
        "line": "#303A40",
        "grid": "#E7ECEF",
        "categorical": ["#D84A3A", "#3B75A9", "#2A8C6E", "#E69F00", "#7E649E", "#7B8794"],
    },
    "sapphire_amber": {
        "name": "sapphire_amber",
        "style": "balanced-cns",
        "disciplines": ("ai-comp", "phys-eng", "mat-chem", "energy-env", "inter-soc"),
        "description": "Crisp sapphire hero contrast with warm amber highlight and cool slate controls.",
        "primary": "#1F629D",
        "secondary": "#D97B1D",
        "accent": "#2E8B57",
        "positive": "#217A62",
        "negative": "#B63A3A",
        "neutral": "#8B95A1",
        "muted": "#CBD3DC",
        "ink": "#1D242B",
        "line": "#2F3A44",
        "grid": "#E8EDF2",
        "categorical": ["#1F629D", "#D97B1D", "#2E8B57", "#A23E6F", "#5F7D95", "#8B95A1"],
    },
    "emerald_teal": {
        "name": "emerald_teal",
        "style": "balanced-cns",
        "disciplines": ("bio-med", "energy-env", "phys-eng", "mat-chem"),
        "description": "Spatial, physical, and biological harmony: rich teal focal signal paired with terracotta contrast.",
        "primary": "#1E847F",
        "secondary": "#C95D3F",
        "accent": "#446D9C",
        "positive": "#1E847F",
        "negative": "#B93F3A",
        "neutral": "#8A969C",
        "muted": "#C8D3D6",
        "ink": "#1B2528",
        "line": "#2E3B3E",
        "grid": "#E6EEEE",
        "categorical": ["#1E847F", "#C95D3F", "#446D9C", "#D49B2A", "#7A6096", "#8A969C"],
    },
    "iris_rose": {
        "name": "iris_rose",
        "style": "balanced-cns",
        "disciplines": ("bio-med", "phys-eng", "mat-chem", "ai-comp"),
        "description": "Editorial magenta-indigo contrast suited for multi-state transitions, spectroscopy, and mechanistic comparisons.",
        "primary": "#A9366E",
        "secondary": "#3D5D9B",
        "accent": "#2C8A78",
        "positive": "#2C8A78",
        "negative": "#A9366E",
        "neutral": "#8E939E",
        "muted": "#CECEDA",
        "ink": "#20212B",
        "line": "#343746",
        "grid": "#EBEBF0",
        "categorical": ["#A9366E", "#3D5D9B", "#2C8A78", "#D9822B", "#6D7482", "#5989B8"],
    },
    "okabe_ito_cns": {
        "name": "okabe_ito_cns",
        "style": "vivid-qualitative",
        "disciplines": ("bio-med", "ai-comp", "mat-chem", "phys-eng", "energy-env", "inter-soc"),
        "description": "Colorblind-safe Okabe-Ito publication adaptation tuned for bright white print contrast.",
        "primary": "#0072B2",
        "secondary": "#D55E00",
        "accent": "#009E73",
        "positive": "#009E73",
        "negative": "#D55E00",
        "neutral": "#8C969E",
        "muted": "#CBD2D9",
        "ink": "#1C2127",
        "line": "#2E353B",
        "grid": "#E9ECEF",
        "categorical": ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9"],
    },
    "ocean_mist": {
        "name": "ocean_mist",
        "style": "pastel-wash",
        "disciplines": ("energy-env", "mat-chem", "bio-med", "ai-comp"),
        "description": "Clean airy coastal pastels: muted slate-blue primary paired with soft rose and mint washes.",
        "primary": "#5878A6",
        "secondary": "#F4A7AE",
        "accent": "#A6D0C6",
        "positive": "#A6D0C6",
        "negative": "#F4A7AE",
        "neutral": "#9AA4B2",
        "muted": "#DADDE3",
        "surface_tint": "#F7FAFC",
        "ink": "#1F2630",
        "line": "#323D4B",
        "grid": "#E9EEF3",
        "categorical": ["#5878A6", "#F4A7AE", "#A6D0C6", "#A7C7E7", "#FBD9C9", "#CFEAF6", "#DADDE3"],
    },
    "twilight_terracotta": {
        "name": "twilight_terracotta",
        "style": "diverging-editorial",
        "disciplines": ("ai-comp", "phys-eng", "energy-env", "inter-soc"),
        "description": "Indigo-to-terracotta editorial scheme suited for model comparisons, uncertainty bands, and diverging maps.",
        "primary": "#645AA0",
        "secondary": "#DF8F79",
        "accent": "#4973A8",
        "positive": "#4973A8",
        "negative": "#DF8F79",
        "neutral": "#8C97A8",
        "muted": "#AFC0D6",
        "surface_tint": "#E7EDF4",
        "ink": "#1E2330",
        "line": "#32384A",
        "grid": "#E7EDF4",
        "categorical": ["#645AA0", "#DF8F79", "#4973A8", "#EDC0A0", "#7F9DBF", "#AFC0D6", "#FAEFD9", "#E7EDF4"],
        "diverging_stops": ["#4973A8", "#E7EDF4", "#DF8F79"],
    },
    "nature_vivid": {
        "name": "nature_vivid",
        "style": "vivid-qualitative",
        "disciplines": ("bio-med", "ai-comp", "phys-eng", "mat-chem", "inter-soc"),
        "description": "High-differentiation 8-hue qualitative set for multi-cluster embeddings, categorical benchmarks, and tracks.",
        "primary": "#3182BD",
        "secondary": "#D95F02",
        "accent": "#984EA3",
        "positive": "#4DAFAF",
        "negative": "#E84A48",
        "neutral": "#8B949E",
        "muted": "#CBD2D9",
        "ink": "#1D232A",
        "line": "#2E3640",
        "grid": "#E8EDF2",
        "categorical": ["#3182BD", "#D95F02", "#984EA3", "#4DAFAF", "#8DC63F", "#E84A48", "#9C9EDE", "#FEE066"],
    },
    "phylogeny_jewel": {
        "name": "phylogeny_jewel",
        "style": "vivid-qualitative",
        "disciplines": ("bio-med", "energy-env", "inter-soc"),
        "description": "Jewel-toned teal-plum taxonomic palette built for phylogenies, multi-clade trees, and rich ecological breakdowns.",
        "primary": "#0E998A",
        "secondary": "#810F7C",
        "accent": "#ED7D31",
        "positive": "#22A65A",
        "negative": "#D93025",
        "neutral": "#8A949C",
        "muted": "#CAD2D8",
        "ink": "#1B2428",
        "line": "#2D393F",
        "grid": "#E7EEEE",
        "categorical": ["#0E998A", "#810F7C", "#3273DC", "#22A65A", "#ED7D31", "#6AC1DD", "#D93025", "#8B5A2B"],
    },
    "harbor_olive": {
        "name": "harbor_olive",
        "style": "balanced-cns",
        "disciplines": ("energy-env", "bio-med", "mat-chem", "inter-soc"),
        "description": "Composed harbor-blue and coral-salmon pair accented with crisp olive green and warm butter yellow.",
        "primary": "#466F87",
        "secondary": "#E48578",
        "accent": "#98AF1E",
        "positive": "#98AF1E",
        "negative": "#E48578",
        "neutral": "#89959E",
        "muted": "#C9D3D9",
        "ink": "#1D252C",
        "line": "#303C46",
        "grid": "#E8EEF1",
        "categorical": ["#466F87", "#E48578", "#78B6C8", "#98AF1E", "#F2D98E"],
    },
    "abyssal_teal": {
        "name": "abyssal_teal",
        "style": "editorial-monochrome",
        "disciplines": ("bio-med", "ai-comp", "mat-chem", "phys-eng"),
        "description": "Restrained monochrome charcoal and deep teal plate palette echoing flagship genomic language-model figures.",
        "primary": "#008B82",
        "secondary": "#3D3539",
        "accent": "#0F9EA8",
        "positive": "#008B82",
        "negative": "#3D3539",
        "neutral": "#8B84A3",
        "muted": "#C9D4D3",
        "ink": "#252124",
        "line": "#3D3539",
        "grid": "#E7EEED",
        "categorical": ["#008B82", "#45728F", "#0F9EA8", "#8CD1B2", "#8B84A3", "#3D3539"],
    },
    "cobalt_flame": {
        "name": "cobalt_flame",
        "style": "diverging-editorial",
        "disciplines": ("phys-eng", "energy-env", "ai-comp", "bio-med"),
        "description": "Ordered cool-blue to warm-flame diverging gradient ideal for trend ladders, grouped bars, and expression heatmaps.",
        "primary": "#497AB7",
        "secondary": "#F27144",
        "accent": "#FCB567",
        "positive": "#497AB7",
        "negative": "#F27144",
        "neutral": "#8A96A2",
        "muted": "#BDE2ED",
        "ink": "#1D242E",
        "line": "#303B48",
        "grid": "#E8EEF4",
        "categorical": ["#497AB7", "#F27144", "#7EB6D5", "#FCB567", "#BDE2ED", "#FEEAA1", "#F0FAD9"],
        "diverging_stops": ["#497AB7", "#F0FAD9", "#F27144"],
    },
    "dusk_plum_peach": {
        "name": "dusk_plum_peach",
        "style": "morandi-editorial",
        "disciplines": ("bio-med", "inter-soc", "mat-chem", "ai-comp"),
        "description": "Muted dusk-plum and velvet-peach Morandi tones suited for soft multi-panel bio-microfluidics and PCA ellipses.",
        "primary": "#57576C",
        "secondary": "#E7C082",
        "accent": "#C0989F",
        "positive": "#767F9F",
        "negative": "#C0989F",
        "neutral": "#9897B4",
        "muted": "#BFD8EB",
        "ink": "#242430",
        "line": "#3A3A4B",
        "grid": "#ECECF1",
        "categorical": ["#57576C", "#E7C082", "#767F9F", "#C0989F", "#BFD8EB", "#CDAAC5", "#D3AAA3", "#9897B4"],
    },
    "misty_slate_sand": {
        "name": "misty_slate_sand",
        "style": "morandi-editorial",
        "disciplines": ("mat-chem", "phys-eng", "energy-env", "bio-med"),
        "description": "Cool misty-indigo and warm apricot-sand balance tailored for dose curves, hexbin densities, and correlation grids.",
        "primary": "#4C5587",
        "secondary": "#D9BEB4",
        "accent": "#986D76",
        "positive": "#95AFC5",
        "negative": "#986D76",
        "neutral": "#8594AD",
        "muted": "#B1D0D6",
        "surface_tint": "#CBE7FC",
        "ink": "#1F2436",
        "line": "#353C54",
        "grid": "#EAEFF4",
        "categorical": ["#4C5587", "#986D76", "#95AFC5", "#D9BEB4", "#B1D0D6", "#8594AD", "#CBE7FC", "#E6DCC8"],
    },
    "jade_peach_silk": {
        "name": "jade_peach_silk",
        "style": "pastel-wash",
        "disciplines": ("bio-med", "mat-chem", "energy-env"),
        "description": "Translucent jade-cyan and soft peach silk hues ideal for clean bar arrays, membrane sketches, and regressions.",
        "primary": "#4B8380",
        "secondary": "#E1BCA9",
        "accent": "#67A6BC",
        "positive": "#4B8380",
        "negative": "#FBC0D1",
        "neutral": "#95A6C7",
        "muted": "#B4E2DA",
        "ink": "#1E2A2B",
        "line": "#314445",
        "grid": "#E8F0F0",
        "categorical": ["#4B8380", "#E1BCA9", "#67A6BC", "#FBC0D1", "#95A6C7", "#CDE8C2", "#B4E2DA", "#A0DFE8"],
    },
    "mist_blue_rose": {
        "name": "mist_blue_rose",
        "style": "morandi-editorial",
        "disciplines": ("bio-med", "ai-comp", "inter-soc"),
        "description": "Dusty sky-blue and muted berry-rose palette for lipid/carrier illustrations, violins, and diverging z-score heatmaps.",
        "primary": "#6C94C6",
        "secondary": "#CD6566",
        "accent": "#6B536C",
        "positive": "#8FBED5",
        "negative": "#CD6566",
        "neutral": "#8C95A2",
        "muted": "#B9D8ED",
        "ink": "#23222B",
        "line": "#383644",
        "grid": "#ECEEF3",
        "categorical": ["#6C94C6", "#CD6566", "#6B536C", "#ED889D", "#8FBED5", "#F9E19B", "#B9D8ED", "#F3B7C1"],
    },
    "apricot_bay": {
        "name": "apricot_bay",
        "style": "earth-organic",
        "disciplines": ("energy-env", "bio-med", "inter-soc"),
        "description": "Warm chestnut-brick, sage-green, and honey-apricot organic tones for ecological, clinical, and raincloud figures.",
        "primary": "#914B43",
        "secondary": "#89B7AA",
        "accent": "#ECB35A",
        "positive": "#6F9557",
        "negative": "#914B43",
        "neutral": "#8F8D86",
        "muted": "#F9B3A8",
        "surface_tint": "#FCF5D8",
        "ink": "#29211F",
        "line": "#423632",
        "grid": "#F0ECE4",
        "categorical": ["#914B43", "#89B7AA", "#ECB35A", "#6F9557", "#BC6F67", "#F9B3A8", "#FFE37E", "#FCF5D8"],
    },
    "moss_star_islet": {
        "name": "moss_star_islet",
        "style": "morandi-editorial",
        "disciplines": ("bio-med", "energy-env", "mat-chem"),
        "description": "Deep plum, moss-teal, and muted coral balanced with pale sage tints for calm multi-group editorial plates.",
        "primary": "#5B425F",
        "secondary": "#CB746D",
        "accent": "#6595A1",
        "positive": "#6595A1",
        "negative": "#CB746D",
        "neutral": "#B49895",
        "muted": "#A2C0BE",
        "ink": "#262028",
        "line": "#3D3440",
        "grid": "#EEECEB",
        "categorical": ["#5B425F", "#CB746D", "#6595A1", "#D1E1BD", "#EBAB9F", "#B6D0E7", "#A2C0BE", "#B49895"],
    },
    "peach_morning_mist": {
        "name": "peach_morning_mist",
        "style": "morandi-editorial",
        "disciplines": ("bio-med", "phys-eng", "mat-chem", "ai-comp"),
        "description": "Wine-terracotta and dusty denim-blue pair tailored for spectral peaks, barrier transport diagrams, and stacked traces.",
        "primary": "#964651",
        "secondary": "#6987B5",
        "accent": "#D77262",
        "positive": "#6987B5",
        "negative": "#964651",
        "neutral": "#A1B4C3",
        "muted": "#D3E3EF",
        "ink": "#232530",
        "line": "#50566B",
        "grid": "#ECEEF2",
        "categorical": ["#964651", "#6987B5", "#D77262", "#50566B", "#E1A09A", "#A1B4C3", "#F5DBAD", "#D3E3EF"],
    },
    "blush_creek": {
        "name": "blush_creek",
        "style": "editorial-monochrome",
        "disciplines": ("bio-med", "mat-chem", "phys-eng", "ai-comp"),
        "description": "Ink-navy anchor paired with soft blush-coral accents and crisp ice-blue contours for high-authority contrast.",
        "primary": "#0F3C5A",
        "secondary": "#ED9393",
        "accent": "#6095AA",
        "positive": "#386471",
        "negative": "#BD8383",
        "neutral": "#7E8E98",
        "muted": "#9CC5E0",
        "ink": "#132533",
        "line": "#243E52",
        "grid": "#E8EEF2",
        "categorical": ["#0F3C5A", "#ED9393", "#6095AA", "#EFA6C3", "#386471", "#F3E3AD", "#BD8383", "#9CC5E0"],
    },
    "peach_dawn_shore": {
        "name": "peach_dawn_shore",
        "style": "morandi-editorial",
        "disciplines": ("bio-med", "inter-soc", "mat-chem"),
        "description": "Slate-charcoal and blush-dawn tints ideal for radar plots, stacked compositions, densities, and paired rainclouds.",
        "primary": "#4F4D67",
        "secondary": "#F5B9B8",
        "accent": "#547A93",
        "positive": "#7FA3BD",
        "negative": "#B97387",
        "neutral": "#9A96A8",
        "muted": "#AECBE1",
        "surface_tint": "#DCF7FD",
        "ink": "#22212E",
        "line": "#39384D",
        "grid": "#ECECF2",
        "categorical": ["#4F4D67", "#F5B9B8", "#547A93", "#B97387", "#7FA3BD", "#BFA4B6", "#AECBE1", "#DCF7FD"],
    },
    "apricot_lotus_breeze": {
        "name": "apricot_lotus_breeze",
        "style": "morandi-editorial",
        "disciplines": ("bio-med", "ai-comp", "inter-soc", "energy-env"),
        "description": "Deep Prussian-navy paired with dusty rose-mauve and soft apricot cream for understated scholarly hierarchy.",
        "primary": "#354B74",
        "secondary": "#C86B76",
        "accent": "#739DCF",
        "positive": "#739DCF",
        "negative": "#C86B76",
        "neutral": "#74849E",
        "muted": "#AFCCDA",
        "surface_tint": "#FAE6CD",
        "ink": "#1E2534",
        "line": "#323C52",
        "grid": "#EAEFF4",
        "categorical": ["#354B74", "#C86B76", "#739DCF", "#DDA7A7", "#73626C", "#AFCCDA", "#74849E", "#FAE6CD"],
    },
    "mint_sea_salt": {
        "name": "mint_sea_salt",
        "style": "balanced-cns",
        "disciplines": ("bio-med", "energy-env", "ai-comp", "mat-chem"),
        "description": "Crisp marine-blue, seafoam-mint, and fresh citron palette suited for UMAP clouds, stacked bars, and clean proportion rings.",
        "primary": "#18679B",
        "secondary": "#4BAAC7",
        "accent": "#34AC89",
        "positive": "#34AC89",
        "negative": "#18679B",
        "neutral": "#8297A3",
        "muted": "#C5DCE2",
        "surface_tint": "#F2F9FA",
        "ink": "#182630",
        "line": "#2C4250",
        "grid": "#E6EFF2",
        "categorical": ["#18679B", "#4BAAC7", "#87D9C5", "#34AC89", "#B5D86A"],
    },
    "coral_sunset": {
        "name": "coral_sunset",
        "style": "earth-organic",
        "disciplines": ("bio-med", "energy-env", "inter-soc", "mat-chem"),
        "description": "Warm berry-plum to coral-apricot and butter-gold progression tailored for violins, boxplots, and beeswarm distributions.",
        "primary": "#913857",
        "secondary": "#F38164",
        "accent": "#F6AB69",
        "positive": "#D95561",
        "negative": "#913857",
        "neutral": "#96868A",
        "muted": "#EBD3C8",
        "surface_tint": "#FDF5F3",
        "ink": "#2A1E23",
        "line": "#47333B",
        "grid": "#F2EAE8",
        "categorical": ["#913857", "#D95561", "#F38164", "#F6AB69", "#F9D88B"],
    },
    "glacier_blues": {
        "name": "glacier_blues",
        "style": "editorial-monochrome",
        "disciplines": ("phys-eng", "ai-comp", "energy-env", "bio-med"),
        "description": "Ordered deep-indigo to glacier-cyan and frost-mint gradient ideal for clustered heatmaps, bubble matrices, and 2D density contours.",
        "primary": "#263C80",
        "secondary": "#57A5D4",
        "accent": "#8AD1DE",
        "positive": "#366FB0",
        "negative": "#263C80",
        "neutral": "#8496A8",
        "muted": "#C4DCE6",
        "surface_tint": "#F3F9FB",
        "ink": "#182233",
        "line": "#2C3C55",
        "grid": "#E7EFF4",
        "categorical": ["#263C80", "#366FB0", "#57A5D4", "#8AD1DE", "#D2F0E9"],
    },
    "iris_garden": {
        "name": "iris_garden",
        "style": "morandi-editorial",
        "disciplines": ("bio-med", "inter-soc", "ai-comp", "mat-chem"),
        "description": "Botanical iris-violet to wisteria-lavender and rose-coral sequence suited for ridge plots, overlapping densities, and rose diagrams.",
        "primary": "#574482",
        "secondary": "#EE677B",
        "accent": "#8470C5",
        "positive": "#8470C5",
        "negative": "#EE677B",
        "neutral": "#948FA6",
        "muted": "#D5CEEB",
        "surface_tint": "#F7F5FB",
        "ink": "#241F31",
        "line": "#3C3550",
        "grid": "#ECEAF3",
        "categorical": ["#574482", "#8470C5", "#A9A6ED", "#D995BF", "#EE677B"],
        "diverging_stops": ["#574482", "#F7F5FB", "#EE677B"],
    },
    "lime_oolong": {
        "name": "lime_oolong",
        "style": "earth-organic",
        "disciplines": ("energy-env", "bio-med", "mat-chem", "inter-soc"),
        "description": "Deep oolong-teal through forest-jade and matcha-lime to warm amber-tea tones for grouped bars, lollipops, and treemaps.",
        "primary": "#205B51",
        "secondary": "#F2AA47",
        "accent": "#90B957",
        "positive": "#438A67",
        "negative": "#F2AA47",
        "neutral": "#88968D",
        "muted": "#D2DEC8",
        "surface_tint": "#F5F8F4",
        "ink": "#1B2925",
        "line": "#2E443D",
        "grid": "#E9EFEA",
        "categorical": ["#205B51", "#438A67", "#90B957", "#D5D96B", "#F2AA47"],
    },
    "twilight_bay": {
        "name": "twilight_bay",
        "style": "diverging-editorial",
        "disciplines": ("energy-env", "ai-comp", "phys-eng", "bio-med", "inter-soc"),
        "description": "Coastal twilight-navy and harbor-teal contrasted with warm ochre and terracotta for multi-series trends, streamgraphs, and dumbbells.",
        "primary": "#2F477F",
        "secondary": "#DA6155",
        "accent": "#368D9B",
        "positive": "#368D9B",
        "negative": "#DA6155",
        "neutral": "#8694A1",
        "muted": "#C5D9DC",
        "surface_tint": "#F4F7FA",
        "ink": "#1D2636",
        "line": "#313F57",
        "grid": "#E8EEF3",
        "categorical": ["#2F477F", "#368D9B", "#69C5B0", "#E9AD53", "#DA6155"],
        "diverging_stops": ["#2F477F", "#F4F7FA", "#DA6155"],
    },
}


def make_diverging_cmap(neg: str = "#3B75A9", mid: str = "#F7F8FA", pos: str = "#D84A3A") -> LinearSegmentedColormap:
    return LinearSegmentedColormap.from_list("cns_diverging", [neg, mid, pos], N=256)


def make_sequential_cmap(low: str = "#F4F6F8", mid: str = "#6B9AC4", high: str = "#1B436B") -> LinearSegmentedColormap:
    return LinearSegmentedColormap.from_list("cns_sequential", [low, mid, high], N=256)


DIVERGING_CMAP = make_diverging_cmap()
SEQUENTIAL_CMAP = make_sequential_cmap()


def make_palette_diverging_cmap(
    palette_or_name: str | Mapping[str, Any] = "coral_slate",
) -> LinearSegmentedColormap:
    """Return a diverging colormap anchored to the palette's curated stops or secondary->white->primary."""
    if isinstance(palette_or_name, str):
        pal = CNS_PALETTES.get(palette_or_name, CNS_PALETTES["coral_slate"])
    else:
        pal = palette_or_name
    stops = pal.get("diverging_stops")
    if stops and len(stops) >= 3:
        return LinearSegmentedColormap.from_list(f"cns_div_{pal.get('name', 'custom')}", list(stops[:3]), N=256)
    neg = str(pal.get("secondary", "#3B75A9"))
    pos = str(pal.get("primary", "#D84A3A"))
    return LinearSegmentedColormap.from_list(f"cns_div_{pal.get('name', 'custom')}", [neg, "#F7F8FA", pos], N=256)


def get_orthogonal_cmap(
    palette_or_name: str | Mapping[str, Any] = "coral_slate",
    kind: str = "sequential",
) -> LinearSegmentedColormap:
    """
    Return a continuous colormap whose hues stay visually orthogonal to the active
    categorical group colors, preventing identity-vs-metric confusion on the same canvas.
    """
    if isinstance(palette_or_name, str):
        pname = palette_or_name
        primary = CNS_PALETTES.get(pname, CNS_PALETTES["coral_slate"])["primary"]
    else:
        pname = str(palette_or_name.get("name", "custom"))
        primary = str(palette_or_name.get("primary", "#D84A3A"))

    # Check if categorical focal color already lives in the teal/green-cyan family
    r, g, b = to_rgb(primary)
    teal_dominant = pname in {"emerald_teal", "phylogeny_jewel", "abyssal_teal", "jade_peach_silk", "lime_oolong"} or (
        g > r + 0.08 and g >= b * 0.88
    )

    if kind == "diverging":
        if teal_dominant:
            return LinearSegmentedColormap.from_list("cns_ortho_div_indigo_ochre", ["#3D5D9B", "#F7F8FA", "#C48B1C"], N=256)
        return LinearSegmentedColormap.from_list("cns_ortho_div_plum_emerald", ["#6A4C93", "#F7F8FA", "#2A8C6E"], N=256)
    if kind == "sequential":
        if teal_dominant:
            return LinearSegmentedColormap.from_list("cns_ortho_seq_indigo", ["#F5F6F9", "#5C6BC0", "#222B63"], N=256)
        return LinearSegmentedColormap.from_list("cns_ortho_seq_teal", ["#F5F7F6", "#4C9085", "#163E42"], N=256)
    raise KeyError(f"Unknown colormap kind '{kind}'. Expected 'sequential' or 'diverging'.")


def lighten(hex_color: str, amount: float = 0.72) -> str:
    """Blend hex_color toward white by `amount` in [0, 1]."""
    rgb = np.array(to_rgb(hex_color), dtype=float)
    mixed = rgb + (1.0 - rgb) * float(np.clip(amount, 0.0, 1.0))
    return to_hex(mixed)


def _clone_palette(pal: Mapping[str, Any]) -> dict[str, Any]:
    """Return a shallow copy of a palette with sequence fields normalized to fresh lists."""
    cloned = dict(pal)
    for key in ("disciplines", "categorical", "diverging_stops"):
        val = cloned.get(key)
        if val is not None:
            cloned[key] = list(val)
    return cloned


def _match_known_palette(hex_codes: Sequence[str]) -> str | None:
    upper_set = {c.upper() for c in hex_codes}
    best_name: str | None = None
    best_hits = 0
    for name, pal in CNS_PALETTES.items():
        targets = {pal["primary"].upper(), pal["secondary"].upper(), pal["accent"].upper(), *(c.upper() for c in pal["categorical"])}
        hits = len(upper_set & targets)
        if hits >= 2 and hits > best_hits:
            best_hits = hits
            best_name = name
    return best_name


def discover_or_load_palette(
    project_root: str | Path,
    release_dir_name: str = "figures_final",
) -> dict[str, Any]:
    """
    Check workspace for an already-locked palette or existing figure palette clues.

    Priority:
    1. `<project_root>/<release_dir_name>/palette.json`
    2. Hex color patterns in existing figure scripts/SVGs under `<project_root>/<release_dir_name>` or `<project_root>/scripts`
    3. Status='unset' (auto-select for a single draft, defer locking during exploration).
    """
    root = Path(project_root).resolve()
    release_dir = root / release_dir_name
    palette_file = release_dir / "palette.json"

    if palette_file.exists():
        data = json.loads(palette_file.read_text(encoding="utf-8"))
        return {
            "status": "locked",
            "source": str(palette_file),
            "palette_name": data.get("palette_name", data.get("name", "custom")),
            "palette": _clone_palette(data.get("palette", data)),
        }

    # Inspect existing figure artifacts or plotting scripts for consistent hex tokens
    current_script: Path | None = None
    if sys.argv and sys.argv[0]:
        try:
            cand = Path(sys.argv[0]).resolve()
            if cand.is_file():
                current_script = cand
        except OSError:
            current_script = None

    hex_counts: dict[str, int] = {}
    hex_re = re.compile(r"#[0-9A-Fa-f]{6}\b")
    skip_colors = {"#FFFFFF", "#000000", "#1F2429", "#303A40", "#F7F8FA"}
    scan_roots = [p for p in (release_dir, root / "scripts", root / "figures") if p.exists()]
    for base in scan_roots:
        for ext in ("*.svg", "*.py"):
            for path in sorted(base.rglob(ext))[:40]:
                if current_script is not None:
                    try:
                        if path.resolve() == current_script:
                            continue
                    except OSError:
                        pass
                try:
                    txt = path.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    continue
                for h in hex_re.findall(txt):
                    hu = h.upper()
                    if hu not in skip_colors:
                        hex_counts[hu] = hex_counts.get(hu, 0) + 1

    if hex_counts:
        ranked_hex = [k for k, _ in sorted(hex_counts.items(), key=lambda kv: -kv[1])[:8]]
        matched = _match_known_palette(ranked_hex)
        if matched is not None:
            return {
                "status": "inferred",
                "source": str(scan_roots[0]),
                "palette_name": matched,
                "palette": _clone_palette(CNS_PALETTES[matched]),
                "observed_hex": ranked_hex,
            }
        if len(ranked_hex) >= 2:
            inferred = _clone_palette(CNS_PALETTES["coral_slate"])
            inferred["name"] = "workspace_inferred"
            inferred["description"] = "Workspace-inferred palette extracted from existing figure artifacts."
            inferred["primary"] = ranked_hex[0]
            inferred["secondary"] = ranked_hex[1]
            inferred["categorical"] = ranked_hex[:6]
            return {
                "status": "inferred",
                "source": str(scan_roots[0]),
                "palette_name": "workspace_inferred",
                "palette": inferred,
                "observed_hex": ranked_hex,
            }

    return {
        "status": "unset",
        "source": None,
        "palette_name": None,
        "palette": None,
        "available_presets": {k: v["description"] for k, v in CNS_PALETTES.items()},
    }


def save_project_palette(
    project_root: str | Path,
    palette_or_name: str | Mapping[str, Any] = "coral_slate",
    release_dir_name: str = "figures_final",
    custom_overrides: Mapping[str, Any] | None = None,
) -> Path:
    """Persist the chosen palette cleanly to `<project_root>/<release_dir_name>/palette.json`."""
    root = Path(project_root).resolve()
    release_dir = root / release_dir_name
    release_dir.mkdir(parents=True, exist_ok=True)

    if isinstance(palette_or_name, str):
        if palette_or_name not in CNS_PALETTES:
            raise KeyError(f"Unknown preset palette '{palette_or_name}'. Options: {sorted(CNS_PALETTES)}")
        pal = _clone_palette(CNS_PALETTES[palette_or_name])
        pal_name = palette_or_name
    else:
        pal = _clone_palette(CNS_PALETTES["coral_slate"])
        pal.update(dict(palette_or_name))
        pal = _clone_palette(pal)
        pal_name = str(pal.get("name", "custom"))

    if custom_overrides:
        pal.update(dict(custom_overrides))
        pal = _clone_palette(pal)

    # Check deuteranopia/grayscale separation between primary and secondary hues
    r1, g1, b1 = to_rgb(pal["primary"])
    r2, g2, b2 = to_rgb(pal["secondary"])
    d1 = np.array([0.625 * r1 + 0.375 * g1, 0.7 * g1 + 0.3 * r1, b1])
    d2 = np.array([0.625 * r2 + 0.375 * g2, 0.7 * g2 + 0.3 * r2, b2])
    lum_diff = abs((0.2126 * r1 + 0.7152 * g1 + 0.0722 * b1) - (0.2126 * r2 + 0.7152 * g2 + 0.0722 * b2))
    cvd_dist = float(np.linalg.norm(d1 - d2))

    payload: dict[str, Any] = {
        "palette_name": pal_name,
        "locked_at_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "palette": pal,
    }
    if cvd_dist < 0.22:
        payload["contrast_warning"] = (
            f"Low deuteranopia separation between primary ({pal['primary']}) and secondary "
            f"({pal['secondary']}) (CVD dist={cvd_dist:.2f}, lum diff={lum_diff:.2f}); verify colorblind clarity."
        )
    out_path = release_dir / "palette.json"
    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return out_path


def pick_curated_palette(
    discipline: str | None = None,
    style: str | None = None,
    exclude: Sequence[str] = (),
    seed: int | None = None,
) -> dict[str, Any]:
    """
    Constrained random picker over the 28 curated CNS palettes.
    Filters by optional `style`, `discipline`, and `exclude`, falling back gracefully
    (dropping `style`, then `discipline`, then `exclude`) if no preset matches.
    """
    excluded = set(exclude)
    all_items = list(CNS_PALETTES.values())

    def _filter(use_style: bool, use_disc: bool, use_excl: bool) -> list[dict[str, Any]]:
        out = []
        for pal in all_items:
            if use_excl and pal["name"] in excluded:
                continue
            if use_style and style and pal.get("style") != style:
                continue
            if use_disc and discipline and discipline not in pal.get("disciplines", ()):
                continue
            out.append(pal)
        return out

    pool = (
        _filter(True, True, True)
        or _filter(False, True, True)
        or _filter(False, False, True)
        or all_items
    )
    rng = random.Random(seed) if seed is not None else random.SystemRandom()
    return _clone_palette(rng.choice(pool))


def sample_distinct_palettes(
    n: int = 3,
    discipline: str | None = None,
    exclude: Sequence[str] = (),
    seed: int | None = None,
) -> list[dict[str, Any]]:
    """
    Sample `n` distinct curated palettes without replacement, maximizing visual contrast
    by drawing round-robin across distinct `style` families first.
    """
    if n <= 0:
        return []
    excluded = set(exclude)
    pool = [p for p in CNS_PALETTES.values() if p["name"] not in excluded]
    if discipline:
        disc_pool = [p for p in pool if discipline in p.get("disciplines", ())]
        if len(disc_pool) >= n:
            pool = disc_pool
    if not pool:
        pool = list(CNS_PALETTES.values())

    rng = random.Random(seed) if seed is not None else random.SystemRandom()
    buckets: dict[str, list[dict[str, Any]]] = {}
    for pal in pool:
        buckets.setdefault(str(pal.get("style", "other")), []).append(pal)
    style_keys = list(buckets.keys())
    rng.shuffle(style_keys)
    for key in style_keys:
        rng.shuffle(buckets[key])

    picked: list[dict[str, Any]] = []
    while len(picked) < n:
        progressed = False
        for key in style_keys:
            if buckets[key]:
                picked.append(_clone_palette(buckets[key].pop(0)))
                progressed = True
                if len(picked) >= n:
                    break
        if not progressed:
            break
    return picked


def ensure_project_palette(
    project_root: str | Path,
    default_preset: str | Mapping[str, Any] | None = "auto",
    release_dir_name: str = "figures_final",
    discipline: str | None = None,
    style: str | None = None,
    seed: int | None = None,
) -> dict[str, Any]:
    """
    Immutable-once-locked workspace palette resolver:
    - Reuse locked `figures_final/palette.json` unchanged whenever it exists.
    - Infer and lock palette clues found in existing workspace `.svg`/`.py` files.
    - Otherwise, when `default_preset` is None or `"auto"`, randomly select a
      discipline-appropriate preset from the 28 curated CNS palettes and lock it;
      when an explicit preset name or bespoke palette mapping (e.g., for subjects
      with inherent natural/canonical colors such as anatomy or Earth) is given,
      persist that palette directly only when no lock or inferred workspace palette exists.
    """
    info = discover_or_load_palette(project_root, release_dir_name=release_dir_name)
    if info["status"] in {"locked", "inferred"} and info.get("palette"):
        if info["status"] == "inferred":
            save_project_palette(project_root, info["palette"], release_dir_name=release_dir_name)
        return _clone_palette(info["palette"])
    if default_preset is None or default_preset == "auto":
        chosen = pick_curated_palette(discipline=discipline, style=style, seed=seed)
        save_project_palette(project_root, chosen, release_dir_name=release_dir_name)
        return _clone_palette(chosen)
    if isinstance(default_preset, Mapping):
        out_path = save_project_palette(project_root, default_preset, release_dir_name=release_dir_name)
        return _clone_palette(json.loads(out_path.read_text(encoding="utf-8"))["palette"])
    save_project_palette(project_root, default_preset, release_dir_name=release_dir_name)
    return _clone_palette(CNS_PALETTES[default_preset])


_ORIG_FIG_DRAW = None
_STYLE_INSTALLED = False


def _enforce_fig_fonts_and_markers(fig: mpl.figure.Figure) -> None:
    """Apply the figure family on all text artists and convert empty-triangle glyphs on final export."""
    final_export = bool(getattr(fig, "_cns_final_export", False))
    for txt in fig.findobj(match=Text):
        try:
            txt.set_fontfamily(getattr(fig, "_cns_font", mpl.rcParams["font.family"]))
        except Exception:
            pass
        if not final_export or not txt.get_visible():
            continue
        raw = txt.get_text()
        if "\u25b3" not in raw:
            continue
        # Convert standalone/inline '△' glyph to a crisp vector triangle marker so NimbusSans embeds zero fallback glyphs
        stripped = raw.strip()
        if stripped == "\u25b3":
            x, y = txt.get_position()
            ax = getattr(txt, "axes", None)
            transform = txt.get_transform() if ax is not None else fig.transFigure
            ms = max(4.2, float(txt.get_fontsize()) * 0.72)
            color = txt.get_color()
            marker = Line2D(
                [x],
                [y],
                marker="^",
                markersize=ms,
                linestyle="none",
                fillstyle="none",
                markeredgecolor=color,
                markeredgewidth=0.95,
                transform=transform,
                zorder=txt.get_zorder(),
                clip_on=txt.get_clip_on(),
            )
            marker._cns_generated_marker = True  # type: ignore[attr-defined]
            if ax is not None:
                ax.add_artist(marker)
            else:
                fig.add_artist(marker)
            txt.set_visible(False)
        else:
            txt.set_text(raw.replace("\u25b3", "\u0394"))


def install_cns_style(journal: str = "nature", font_dir: str | Path | None = None) -> dict[str, Any]:
    """Resolve print fonts and configure flagship journal Matplotlib rcParams."""
    global _ORIG_FIG_DRAW, _STYLE_INSTALLED
    if journal not in JOURNAL_PRESETS:
        raise KeyError(f"Unknown journal preset '{journal}'. Options: {sorted(JOURNAL_PRESETS)}")
    preset = JOURNAL_PRESETS[journal]
    fdir = Path(font_dir) if font_dir else FONT_DIR
    loaded_fonts: list[str] = []
    for path in sorted(fdir.glob("NimbusSans-*.otf")):
        font_manager.fontManager.addfont(str(path))
        loaded_fonts.append(path.name)
    if not loaded_fonts:
        raise FileNotFoundError(f"No bundled NimbusSans-*.otf fonts found in {fdir}")

    family = figure_font()
    mpl.rcParams.update(
        {
            "text.usetex": False,
            "font.family": [family],
            "font.sans-serif": [family],
            "font.size": preset["axis_label_size_pt"],
            "axes.titlesize": preset["title_size_pt"],
            "axes.titleweight": "bold",
            "axes.labelsize": preset["axis_label_size_pt"],
            "xtick.labelsize": preset["tick_size_pt"],
            "ytick.labelsize": preset["tick_size_pt"],
            "legend.fontsize": preset["annotation_size_pt"],
            "legend.frameon": False,
            "axes.linewidth": 0.65,
            "xtick.major.width": 0.55,
            "ytick.major.width": 0.55,
            "xtick.major.size": 2.4,
            "ytick.major.size": 2.4,
            "axes.edgecolor": "#303A40",
            "axes.labelcolor": "#1F2429",
            "text.color": "#1F2429",
            "xtick.color": "#303A40",
            "ytick.color": "#303A40",
            "figure.facecolor": "#FFFFFF",
            "axes.facecolor": "#FFFFFF",
            "savefig.facecolor": "#FFFFFF",
            "savefig.transparent": False,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
            "mathtext.fontset": "custom",
            "mathtext.rm": family,
            "mathtext.it": family + ":italic",
            "mathtext.bf": family + ":bold",
            "mathtext.sf": family,
            "mathtext.cal": family + ":italic",
        }
    )

    if not _STYLE_INSTALLED:
        _ORIG_FIG_DRAW = mpl.figure.Figure.draw

        def _cns_draw(self: mpl.figure.Figure, renderer: Any) -> Any:
            _enforce_fig_fonts_and_markers(self)
            return _ORIG_FIG_DRAW(self, renderer)

        mpl.figure.Figure.draw = _cns_draw  # type: ignore[method-assign]
        _STYLE_INSTALLED = True

    return preset


def mm_to_in(mm: float) -> float:
    return float(mm) / 25.4


def make_mm_figure(
    width_mm: float | None = None,
    height_mm: float = 135.0,
    journal: str = "nature",
) -> mpl.figure.Figure:
    """Create a Matplotlib Figure sized to exact physical millimeters."""
    preset = install_cns_style(journal=journal)
    w_mm = float(width_mm) if width_mm is not None else float(preset["double_col_mm"])
    h_mm = float(height_mm)
    fig = plt.figure(figsize=(mm_to_in(w_mm), mm_to_in(h_mm)), facecolor="#FFFFFF")
    fig._cns_font = mpl.rcParams["font.family"][0]
    fig._cns_journal = journal  # type: ignore[attr-defined]
    fig._width_mm = w_mm  # type: ignore[attr-defined]
    fig._height_mm = h_mm  # type: ignore[attr-defined]
    return fig


def ax_mm(
    fig: mpl.figure.Figure,
    left_mm: float,
    bottom_mm: float,
    width_mm: float,
    height_mm: float,
    spines: Sequence[str] = ("bottom", "left"),
) -> mpl.axes.Axes:
    """Place an Axes on `fig` using exact millimeter offsets from bottom-left."""
    w_mm = float(getattr(fig, "_width_mm", fig.get_figwidth() * 25.4))
    h_mm = float(getattr(fig, "_height_mm", fig.get_figheight() * 25.4))
    ax = fig.add_axes([left_mm / w_mm, bottom_mm / h_mm, width_mm / w_mm, height_mm / h_mm])
    ax.set_facecolor("#FFFFFF")
    for sp in ("top", "right", "bottom", "left"):
        ax.spines[sp].set_visible(sp in spines)
        if sp in spines:
            ax.spines[sp].set_linewidth(0.65)
            ax.spines[sp].set_color("#303A40")
    ax.tick_params(direction="out", length=2.4, width=0.55, pad=2.0, colors="#303A40")
    return ax


def text_mm(
    fig: mpl.figure.Figure,
    x_mm: float,
    y_mm: float,
    s: str,
    size: float = 7.5,
    weight: str = "normal",
    color: str = "#1F2429",
    ha: str = "left",
    va: str = "baseline",
    **kwargs: Any,
) -> Text:
    """Place figure-level text using physical millimeters from bottom-left."""
    w_mm = float(getattr(fig, "_width_mm", fig.get_figwidth() * 25.4))
    h_mm = float(getattr(fig, "_height_mm", fig.get_figheight() * 25.4))
    return fig.text(
        x_mm / w_mm,
        y_mm / h_mm,
        s,
        fontsize=size,
        fontweight=weight,
        color=color,
        ha=ha,
        va=va,
        fontfamily=mpl.rcParams["font.family"],
        **kwargs,
    )


def panel_label(
    fig: mpl.figure.Figure,
    label: str,
    x_mm: float,
    y_mm: float,
    journal: str | None = None,
    size: float | None = None,
) -> Text:
    """Place a journal-formatted panel identifier (`a` for Nature, `A` for Cell/Science)."""
    j = journal or str(getattr(fig, "_cns_journal", "nature"))
    preset = JOURNAL_PRESETS.get(j, JOURNAL_PRESETS["nature"])
    formatted = label.lower() if preset["panel_label_case"] == "lower" else label.upper()
    pt = size if size is not None else float(preset["panel_label_size_pt"])
    return text_mm(fig, x_mm, y_mm, formatted, size=pt, weight="bold", color="#1F2429", ha="left", va="top")


def rank_tier_colors(
    n_items: int,
    focal_idx: int = 0,
    comparator_indices: Sequence[int] = (1,),
    palette: Mapping[str, Any] | str = "coral_slate",
) -> list[str]:
    """
    Assign tiered multi-series colors for >=5 comparisons:
    1 vivid primary hue for the focal series, secondary/accent for key comparator(s),
    and an ordered neutral slate ladder for background baselines (avoiding rainbow clutter).
    """
    pal = CNS_PALETTES[palette] if isinstance(palette, str) else palette
    colors = ["#8D96A0"] * int(n_items)
    runners = [idx for idx in comparator_indices if 0 <= idx < n_items and idx != focal_idx]
    other_indices = [i for i in range(n_items) if i != focal_idx and i not in runners]
    if other_indices:
        slate_stops = np.linspace(0.0, 0.72, len(other_indices))
        for k, idx in enumerate(other_indices):
            colors[idx] = lighten("#6E7882", float(slate_stops[k]))
    if runners:
        colors[runners[0]] = str(pal.get("secondary", "#3B75A9"))
        for r_idx in runners[1:]:
            colors[r_idx] = str(pal.get("accent", pal.get("positive", "#2A8C6E")))
    if 0 <= focal_idx < n_items:
        colors[focal_idx] = str(pal.get("primary", "#D84A3A"))
    return colors


def add_reference_line(
    ax: mpl.axes.Axes,
    value: float = 0.0,
    orientation: str = "horizontal",
    diagonal: bool = False,
    color: str = "#8D96A0",
    lw: float = 0.6,
    ls: Any = (0, (3, 2)),
    zorder: int = 1,
) -> Line2D:
    """Draw a subtle dashed zero, threshold, or identity-diagonal anchor line."""
    if diagonal:
        x0, x1 = ax.get_xlim()
        y0, y1 = ax.get_ylim()
        lo, hi = min(x0, y0), max(x1, y1)
        return ax.plot([lo, hi], [lo, hi], color=color, linewidth=lw, linestyle=ls, zorder=zorder)[0]
    if orientation == "vertical":
        return ax.axvline(value, color=color, linewidth=lw, linestyle=ls, zorder=zorder)
    return ax.axhline(value, color=color, linewidth=lw, linestyle=ls, zorder=zorder)


def add_slim_colorbar(
    fig: mpl.figure.Figure,
    mappable: Any,
    left_mm: float,
    bottom_mm: float,
    width_mm: float = 2.2,
    height_mm: float = 24.0,
    label: str = "",
    ticks: Sequence[float] | None = None,
    orientation: str = "vertical",
    label_size: float = 7.5,
    tick_size: float = 6.5,
) -> mpl.colorbar.Colorbar:
    """Add a compact, low-chrome CNS colorbar at exact millimeter coordinates."""
    cax = ax_mm(fig, left_mm, bottom_mm, width_mm, height_mm, spines=("top", "right", "bottom", "left"))
    for sp in cax.spines.values():
        sp.set_linewidth(0.45)
        sp.set_color("#5C6670")
    cb = fig.colorbar(mappable, cax=cax, orientation=orientation)
    cb.outline.set_linewidth(0.45)
    cb.outline.set_edgecolor("#5C6670")
    if ticks is not None:
        cb.set_ticks(ticks)
    cb.ax.tick_params(labelsize=tick_size, length=1.8, width=0.45, pad=1.5, colors="#303A40")
    if label:
        if orientation == "vertical":
            cb.set_label(label, fontsize=label_size, color="#1F2429", labelpad=3.0)
        else:
            cb.set_label(label, fontsize=label_size, color="#1F2429", labelpad=2.0)
    return cb


def draw_workflow_node(
    ax: mpl.axes.Axes,
    xy: tuple[float, float],
    width: float,
    height: float,
    text: str,
    facecolor: str = "#F5F7FA",
    edgecolor: str = "#303A40",
    textcolor: str = "#1F2429",
    fontsize: float = 6.5,
    fontweight: str = "bold",
    lw: float = 0.7,
    rounding: float = 0.08,
) -> FancyBboxPatch:
    """Draw a rounded vector box for a concise 3-4 step experimental/analytical workflow strip."""
    patch = FancyBboxPatch(
        xy,
        width,
        height,
        boxstyle=f"round,pad=0.0,rounding_size={rounding}",
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=lw,
        clip_on=False,
    )
    ax.add_patch(patch)
    cx = xy[0] + width / 2.0
    cy = xy[1] + height / 2.0
    ax.text(
        cx,
        cy,
        text,
        ha="center",
        va="center",
        fontsize=fontsize,
        fontweight=fontweight,
        fontfamily=mpl.rcParams["font.family"],
        color=textcolor,
        linespacing=1.15,
    )
    return patch


def draw_workflow_arrow(
    ax: mpl.axes.Axes,
    xy_start: tuple[float, float],
    xy_end: tuple[float, float],
    color: str = "#303A40",
    lw: float = 0.8,
    mutation_scale: float = 7.5,
) -> FancyArrowPatch:
    """Connect adjacent micro-schematic workflow nodes cleanly."""
    arr = FancyArrowPatch(
        xy_start,
        xy_end,
        arrowstyle="-|>",
        mutation_scale=mutation_scale,
        linewidth=lw,
        color=color,
        shrinkA=0.0,
        shrinkB=0.0,
        clip_on=False,
    )
    ax.add_patch(arr)
    return arr


def crop_white_bg_icon(
    image_path: str | Path,
    threshold: int = 244,
    pad_px: int = 4,
    out_path: str | Path | None = None,
    remove_bg: bool = True,
    feather_low: int = 222,
) -> tuple[np.ndarray, tuple[int, int, int, int]]:
    """
    Trim near-white margins from a text-free `#FFFFFF` generated icon/logo PNG
    and return `(cropped_rgba_array, (x0, y0, x1, y1))`.

    When ``remove_bg=True`` (default), exterior near-white background connected to the
    border is flood-filled to transparent with soft alpha feathering while interior
    white highlights inside the icon remain opaque.
    """
    img = Image.open(image_path).convert("RGBA")
    arr = np.asarray(img).copy()
    rgb = arr[..., :3]
    alpha = arr[..., 3]
    non_bg = (alpha > 10) & ((rgb < threshold).any(axis=-1))
    ys, xs = np.where(non_bg)
    if len(xs) == 0 or len(ys) == 0:
        bbox = (0, 0, arr.shape[1], arr.shape[0])
        cropped = arr
    else:
        x0 = max(0, int(xs.min()) - pad_px)
        y0 = max(0, int(ys.min()) - pad_px)
        x1 = min(arr.shape[1], int(xs.max()) + 1 + pad_px)
        y1 = min(arr.shape[0], int(ys.max()) + 1 + pad_px)
        bbox = (x0, y0, x1, y1)
        cropped = arr[y0:y1, x0:x1].copy()

    if remove_bg and cropped.size > 0:
        h, w = cropped.shape[:2]
        c_rgb = cropped[..., :3].astype(np.int16)
        min_ch = c_rgb.min(axis=-1)
        near_white = (min_ch >= feather_low) & ((c_rgb.max(axis=-1) - min_ch) <= 22)
        bg = np.zeros((h, w), dtype=bool)
        q: deque[tuple[int, int]] = deque()
        for x in range(w):
            for y in (0, h - 1):
                if near_white[y, x] and not bg[y, x]:
                    bg[y, x] = True
                    q.append((y, x))
        for y in range(h):
            for x in (0, w - 1):
                if near_white[y, x] and not bg[y, x]:
                    bg[y, x] = True
                    q.append((y, x))
        while q:
            cy, cx = q.popleft()
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < h and 0 <= nx < w and near_white[ny, nx] and not bg[ny, nx]:
                    bg[ny, nx] = True
                    q.append((ny, nx))
        a = cropped[..., 3].astype(np.float32)
        pure_bg = bg & (min_ch >= threshold)
        a[pure_bg] = 0.0
        soft_edge = bg & (~pure_bg)
        if np.any(soft_edge):
            denom = max(float(threshold - feather_low), 1.0)
            frac = np.clip((float(threshold) - min_ch[soft_edge].astype(np.float32)) / denom, 0.0, 1.0)
            a[soft_edge] = np.minimum(a[soft_edge], frac * 255.0)
        cropped[..., 3] = np.clip(np.round(a), 0, 255).astype(np.uint8)

    if out_path is not None:
        Image.fromarray(cropped).save(out_path)
    return cropped, bbox


def add_rgba_icon(
    ax: mpl.axes.Axes,
    image_or_path: str | Path | Image.Image | np.ndarray,
    xy: tuple[float, float],
    width_mm: float = 5.5,
    xycoords: str | Any = "data",
    box_alignment: tuple[float, float] = (0.5, 0.5),
    max_dpi: int = 450,
    zorder: float = 6.0,
) -> AnnotationBbox:
    """Place a transparent RGBA semantic icon (species, organ, modality, assay) at exact ``width_mm``."""
    if isinstance(image_or_path, (str, Path)):
        im = Image.open(image_or_path).convert("RGBA")
    elif isinstance(image_or_path, Image.Image):
        im = image_or_path.convert("RGBA")
    else:
        arr = np.asarray(image_or_path)
        if np.issubdtype(arr.dtype, np.floating):
            arr = np.clip(arr * (255.0 if arr.max() <= 1.0 else 1.0), 0, 255).astype(np.uint8)
        im = Image.fromarray(arr).convert("RGBA")

    src_w, src_h = im.size
    target_px = max(32, int(round((float(width_mm) / 25.4) * max_dpi)))
    if src_w > int(target_px * 1.4):
        new_h = max(16, int(round(src_h * (target_px / float(src_w)))))
        resampling = getattr(getattr(Image, "Resampling", Image), "LANCZOS")
        im = im.resize((target_px, new_h), resampling)

    arr_out = np.asarray(im)
    zoom = (float(width_mm) * 72.0 / 25.4) / max(float(arr_out.shape[1]), 1.0)
    oi = OffsetImage(arr_out, zoom=zoom)
    ab = AnnotationBbox(
        oi,
        xy,
        xycoords=xycoords,
        box_alignment=box_alignment,
        frameon=False,
        pad=0.0,
        zorder=zorder,
    )
    ab.set_clip_on(False)
    ax.add_artist(ab)
    return ab


def embed_raster_plate(
    ax: mpl.axes.Axes,
    image_or_path: str | Path | Image.Image | np.ndarray,
    width_mm: float,
    height_mm: float,
    max_dpi: int = 450,
    crop_box: tuple[int, int, int, int] | None = None,
    aspect: str = "equal",
) -> Any:
    """
    Embed a high-resolution imaging/spatial plate into `ax`, downsampling cleanly via
    Lanczos only when source resolution exceeds `(width_mm, height_mm)` at `max_dpi`
    so exported vector+raster PDFs remain compact and sharp.
    """
    if isinstance(image_or_path, (str, Path)):
        im = Image.open(image_or_path)
    elif isinstance(image_or_path, Image.Image):
        im = image_or_path.copy()
    else:
        arr = np.asarray(image_or_path)
        if arr.ndim == 3 and np.issubdtype(arr.dtype, np.floating):
            arr = np.clip(arr * (255.0 if arr.max() <= 1.0 else 1.0), 0, 255).astype(np.uint8)
        im = Image.fromarray(arr)

    if crop_box is not None:
        im = im.crop(crop_box)

    src_w, src_h = im.size
    max_w = max(64, int(round((float(width_mm) / 25.4) * max_dpi)))
    max_h = max(64, int(round((float(height_mm) / 25.4) * max_dpi)))
    if src_w > max_w or src_h > max_h:
        resampling = getattr(getattr(Image, "Resampling", Image), "LANCZOS")
        if im.mode.startswith("I"):
            im = im.convert("F")  # Lanczos without truncating high-bit-depth scalar data.
        im.thumbnail((max_w, max_h), resampling)

    artist = ax.imshow(
        np.asarray(im),
        extent=(-0.5, src_w - 0.5, src_h - 0.5, -0.5),
        aspect=aspect,
        interpolation="bilinear",
    )
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    return artist


def add_scale_bar(
    ax: mpl.axes.Axes,
    length_data: float,
    label: str,
    loc: str = "lower right",
    pad_frac: float = 0.06,
    color: str = "#FFFFFF",
    lw: float = 1.8,
    fontsize: float = 6.5,
    backdrop_alpha: float = 0.35,
) -> tuple[Line2D, Text]:
    """Draw a pure-vector physical scale bar and Nimbus Sans vector label inside `ax`."""
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    x_span = abs(x1 - x0)
    y_span = abs(y1 - y0)
    x_dir = 1.0 if x1 > x0 else -1.0
    y_dir = 1.0 if y1 > y0 else -1.0  # +1 for standard y, -1 for inverted image y-axis

    px = pad_frac * x_span
    py = pad_frac * y_span
    if "right" in loc:
        bx1 = x1 - px * x_dir
        bx0 = bx1 - float(length_data) * x_dir
    else:
        bx0 = x0 + px * x_dir
        bx1 = bx0 + float(length_data) * x_dir

    if "upper" in loc:
        by = y1 - py * y_dir
        ly = by - (0.045 * y_span) * y_dir
        va = "top"
    else:
        by = y0 + py * y_dir
        ly = by + (0.045 * y_span) * y_dir
        va = "bottom"

    bar = ax.plot([bx0, bx1], [by, by], color=color, linewidth=lw, solid_capstyle="butt", zorder=12)[0]
    bar._cns_generated_marker = True  # type: ignore[attr-defined]
    bbox_kw = None
    if backdrop_alpha > 0:
        bg = "#1F2429" if color.upper() == "#FFFFFF" else "#FFFFFF"
        bbox_kw = {"boxstyle": "round,pad=0.14", "facecolor": bg, "alpha": backdrop_alpha, "edgecolor": "none"}
    txt = ax.text(
        0.5 * (bx0 + bx1),
        ly,
        label,
        ha="center",
        va=va,
        fontsize=fontsize,
        fontweight="bold",
        fontfamily=mpl.rcParams["font.family"],
        color=color,
        bbox=bbox_kw,
        zorder=13,
    )
    return bar, txt


def add_roi_box(
    ax: mpl.axes.Axes,
    xy: tuple[float, float],
    width: float,
    height: float,
    color: str = "#FFFFFF",
    lw: float = 0.9,
    ls: str = "--",
    label: str | None = None,
    fontsize: float = 6.5,
) -> Rectangle:
    """Draw a vector region-of-interest box and optional top-left Nimbus Sans label."""
    rect = Rectangle(xy, width, height, fill=False, edgecolor=color, linewidth=lw, linestyle=ls, zorder=11)
    ax.add_patch(rect)
    if label:
        y0, y1 = ax.get_ylim()
        y_dir = 1.0 if y1 > y0 else -1.0
        offset = 0.02 * abs(y1 - y0)
        ly = (xy[1] + height + offset) if y_dir > 0 else (xy[1] - offset)
        ax.text(
            xy[0],
            ly,
            label,
            ha="left",
            va="bottom",
            fontsize=fontsize,
            fontweight="bold",
            fontfamily=mpl.rcParams["font.family"],
            color=color,
            zorder=12,
        )
    return rect


def plotted_data_signature(fig: mpl.figure.Figure) -> str:
    """
    Compute a deterministic SHA-256 digest of all quantitative plotted artists
    (lines, scatter/quadmesh collections, patches/bars, images) so cosmetic/layout edits
    cannot silently mutate plotted data.
    """
    h = hashlib.sha256()

    def add(values: Any) -> None:
        if values is None:
            return
        data = np.ma.asarray(values, dtype=float)
        h.update(str(data.shape).encode())
        h.update(np.round(data.filled(0), 8).tobytes())
        if np.ma.is_masked(data):
            h.update(np.ma.getmaskarray(data).tobytes())

    def add_path(path: Any) -> None:
        add(path.vertices)
        add(path.codes)

    for ax_idx, ax in enumerate(fig.axes):
        h.update(f"AX:{ax_idx}".encode())
        for line in ax.lines:
            if not getattr(line, "_cns_generated_marker", False):
                add(line.get_xydata())
        for col in ax.collections:
            add(col.get_offsets())
            add(col.get_array())
            if hasattr(col, "get_coordinates"):
                add(col.get_coordinates())  # Avoid materializing a path per mesh cell.
            else:
                for path in col.get_paths():  # Includes LineCollection segments and filled bands.
                    add_path(path)
        for p in ax.patches:
            if not isinstance(p, (FancyBboxPatch, FancyArrowPatch)):
                add_path(p.get_path().transformed(p.get_patch_transform()))
        for im in ax.images:
            add(im.get_array())
    return h.hexdigest()


def detect_unicode_fallback_chars(text: str) -> list[str]:
    """Return any raw Unicode sub/superscript glyphs that would trigger DejaVuSans fallback."""
    return sorted(set(FORBIDDEN_UNICODE_PATTERN.findall(text)))


def check_pdf_fonts_and_bounds(
    pdf_path: str | Path,
    max_canvas_chars: int = 42,
    font_whitelist: Sequence[str] = FONT_WHITELIST,
    margin_tol_pt: float = 0.5,
    check_overlaps: bool = True,
    strict_overlaps: bool = False,
) -> dict[str, Any]:
    """
    Audit a compiled vector PDF using PyMuPDF:
    - Font whitelist & zero DejaVu fallbacks (blocking)
    - All text spans strictly inside page bounds (blocking)
    - Forbidden Unicode sub/superscript scan (blocking)
    - Pairwise line-block overlap detection skipping diagonal/rotated labels & math adjacency
      (advisory warning unless `strict_overlaps=True`)
    - Concise canvas text advisory (`verbose_labels > max_canvas_chars`)
    """
    fonts_used: set[str] = set()
    fallback_fonts: set[str] = set()
    outside_text: list[dict[str, Any]] = []
    overlaps: list[dict[str, Any]] = []
    crowded_labels: list[dict[str, Any]] = []
    verbose_labels: list[dict[str, Any]] = []
    unicode_issues: list[dict[str, Any]] = []

    def _is_axis_aligned(dvec: tuple[float, float]) -> bool:
        dx, dy = abs(dvec[0]), abs(dvec[1])
        return (dx > 0.98 and dy < 0.2) or (dy > 0.98 and dx < 0.2)

    def _is_horizontal(dvec: tuple[float, float]) -> bool:
        return abs(dvec[0]) > 0.98 and abs(dvec[1]) < 0.2

    fitz = _get_fitz()
    if fitz is None:
        return {
            "pdf_path": str(pdf_path),
            "fonts_used": [],
            "fallback_fonts": [],
            "outside_text": [],
            "overlaps": [],
            "crowded_labels": [],
            "verbose_labels": [],
            "unicode_issues": [],
            "warnings": ["PyMuPDF (fitz) not installed; skipped compiled-PDF vector audit. Run `pip install pymupdf` for full font/bounds checks."],
            "ok": True,
            "pymupdf_available": False,
        }

    doc = fitz.open(str(pdf_path))
    for page_idx, page in enumerate(doc):
        rect = page.rect
        for f in page.get_fonts(full=True):
            fname = str(f[3] or f[4] or "unknown")
            fonts_used.add(fname)
            if not any(w.lower() in fname.lower() for w in font_whitelist):
                fallback_fonts.add(fname)

        td = page.get_text("dict")
        line_boxes: list[tuple[fitz.Rect, str, tuple[float, float]]] = []
        for block in td.get("blocks", []):
            if block.get("type", 0) != 0:
                continue
            for line in block.get("lines", []):
                spans = [sp for sp in line.get("spans", []) if str(sp.get("text", "")).strip()]
                if not spans:
                    continue
                line_text = "".join(sp["text"] for sp in spans).strip()
                lbox = fitz.Rect(line["bbox"])
                dir_vec = tuple(float(v) for v in line.get("dir", (1.0, 0.0)))

                if (
                    lbox.x0 < rect.x0 - margin_tol_pt
                    or lbox.y0 < rect.y0 - margin_tol_pt
                    or lbox.x1 > rect.x1 + margin_tol_pt
                    or lbox.y1 > rect.y1 + margin_tol_pt
                ):
                    outside_text.append({"page": page_idx + 1, "text": line_text, "bbox": tuple(round(v, 2) for v in lbox)})

                bad_u = detect_unicode_fallback_chars(line_text)
                if bad_u:
                    unicode_issues.append({"page": page_idx + 1, "text": line_text, "chars": bad_u})

                if len(line_text) > max_canvas_chars:
                    verbose_labels.append({"page": page_idx + 1, "len": len(line_text), "text": line_text})

                line_boxes.append((lbox, line_text, dir_vec))

        if check_overlaps:
            for i in range(len(line_boxes)):
                b1, t1, d1 = line_boxes[i]
                if not _is_axis_aligned(d1):
                    continue
                for j in range(i + 1, len(line_boxes)):
                    b2, t2, d2 = line_boxes[j]
                    if not _is_axis_aligned(d2):
                        continue

                    if _is_horizontal(d1) and _is_horizontal(d2) and len(t1) >= 2 and len(t2) >= 2:
                        y_ov = min(b1.y1, b2.y1) - max(b1.y0, b2.y0)
                        if y_ov > 0.5 * min(b1.height, b2.height):
                            gap = max(b1.x0, b2.x0) - min(b1.x1, b2.x1)
                            if gap < -0.3:
                                overlaps.append(
                                    {
                                        "page": page_idx + 1,
                                        "a": t1,
                                        "b": t2,
                                        "inter_w": round(-gap, 2),
                                        "inter_h": round(y_ov, 2),
                                    }
                                )
                            elif -0.3 <= gap < 1.8:
                                crowded_labels.append(
                                    {
                                        "page": page_idx + 1,
                                        "a": t1,
                                        "b": t2,
                                        "gap_pt": round(gap, 2),
                                    }
                                )
                            continue

                    inter = b1 & b2
                    if inter.is_empty:
                        continue
                    same_row = abs(b1.y0 - b2.y0) < 2.2 and abs(d1[0] - d2[0]) < 0.2
                    if same_row and inter.width < 2.0:
                        continue
                    if inter.width > 1.5 and inter.height > 1.5:
                        overlaps.append(
                            {
                                "page": page_idx + 1,
                                "a": t1,
                                "b": t2,
                                "inter_w": round(inter.width, 2),
                                "inter_h": round(inter.height, 2),
                            }
                        )

            # Also detect adjacent labels placed < ~1.2 pt apart that PyMuPDF merged into one span
            rdict = page.get_text("rawdict")
            for block in rdict.get("blocks", []):
                if block.get("type", 0) != 0:
                    continue
                for line in block.get("lines", []):
                    dvec = tuple(float(v) for v in line.get("dir", (1.0, 0.0)))
                    if not _is_horizontal(dvec):
                        continue
                    for sp in line.get("spans", []):
                        cs = sp.get("chars", [])
                        if len(cs) < 4:
                            continue
                        span_txt = "".join(c.get("c", "") for c in cs).strip()
                        for k in range(len(cs) - 1):
                            c1, c2 = cs[k], cs[k + 1]
                            ch1, ch2 = c1.get("c", ""), c2.get("c", "")
                            if not ch1 or not ch2 or ch1.isspace() or ch2.isspace():
                                continue
                            if (ch1.isalnum() or ch1 in ".)]%") and (ch2.isalnum() or ch2 in "(["):
                                cgap = float(c2["bbox"][0]) - float(c1["bbox"][2])
                                if 0.35 <= cgap < 1.8:
                                    crowded_labels.append(
                                        {
                                            "page": page_idx + 1,
                                            "a": span_txt[: k + 1],
                                            "b": span_txt[k + 1 :],
                                            "gap_pt": round(cgap, 2),
                                            "merged_span": True,
                                        }
                                    )

    doc.close()
    warnings: list[str] = []
    if overlaps and not strict_overlaps:
        warnings.append(f"{len(overlaps)} potential text AABB overlaps detected; inspect PNG visually.")
    if crowded_labels:
        warnings.append(f"{len(crowded_labels)} adjacent horizontal label pairs have <1.8 pt clearance; inspect PNG for touching headers.")
    if verbose_labels:
        warnings.append(f"{len(verbose_labels)} canvas text labels exceed {max_canvas_chars} chars.")

    ok = (
        len(fallback_fonts) == 0
        and len(outside_text) == 0
        and len(unicode_issues) == 0
        and ((not strict_overlaps) or len(overlaps) == 0)
    )
    return {
        "pdf_path": str(pdf_path),
        "fonts_used": sorted(fonts_used),
        "fallback_fonts": sorted(fallback_fonts),
        "outside_text": outside_text,
        "overlaps": overlaps,
        "crowded_labels": crowded_labels,
        "verbose_labels": verbose_labels,
        "unicode_issues": unicode_issues,
        "warnings": warnings,
        "ok": ok,
        "pymupdf_available": True,
    }


def _measure_outer_dead_margins_mm(png_path: Path, width_mm: float, height_mm: float) -> dict[str, float]:
    im = Image.open(png_path).convert("RGB")
    rgb = np.asarray(im)
    H, W = rgb.shape[:2]
    non_white = (rgb < 248).any(axis=-1)
    ys, xs = np.where(non_white)
    if len(xs) == 0 or len(ys) == 0:
        return {"left": width_mm, "right": 0.0, "top": height_mm, "bottom": 0.0}
    mm_per_px_x = float(width_mm) / float(W)
    mm_per_px_y = float(height_mm) / float(H)
    return {
        "left": round(float(xs.min()) * mm_per_px_x, 1),
        "right": round(float(W - 1 - xs.max()) * mm_per_px_x, 1),
        "top": round(float(ys.min()) * mm_per_px_y, 1),
        "bottom": round(float(H - 1 - ys.max()) * mm_per_px_y, 1),
    }


def export_and_audit(
    fig: mpl.figure.Figure,
    out_prefix: str | Path,
    dpi: int = 300,
    expected_data_sig: str | None = None,
    strict: bool = True,
    max_canvas_chars: int = 42,
    strict_overlaps: bool = False,
) -> dict[str, Any]:
    """
    Export fixed-mm figure to `<out_prefix>.{pdf,svg,png}` without `bbox_inches="tight"`,
    verify plotted-data signature invariance, and run PyMuPDF + outer-density audits.
    """
    prefix = Path(out_prefix)
    prefix.parent.mkdir(parents=True, exist_ok=True)
    fig._cns_final_export = True  # type: ignore[attr-defined]

    actual_sig = plotted_data_signature(fig)
    if expected_data_sig is not None and actual_sig != expected_data_sig:
        raise AssertionError(f"Plotted data signature drifted ({actual_sig[:12]} != {expected_data_sig[:12]})")

    pdf_path = prefix.with_suffix(".pdf")
    svg_path = prefix.with_suffix(".svg")
    png_path = prefix.with_suffix(".png")

    fig.savefig(pdf_path, dpi=dpi)
    fig.savefig(svg_path, dpi=dpi)
    fig.savefig(png_path, dpi=dpi)

    family = getattr(fig, "_cns_font", mpl.rcParams["font.family"][0])
    allowed = font_postscript_names(family)
    audit = check_pdf_fonts_and_bounds(pdf_path, font_whitelist=tuple(allowed),
                                       max_canvas_chars=max_canvas_chars, strict_overlaps=strict_overlaps)
    audit["font_family"] = family
    w_mm = float(getattr(fig, "_width_mm", fig.get_figwidth() * 25.4))
    h_mm = float(getattr(fig, "_height_mm", fig.get_figheight() * 25.4))
    dead_mm = _measure_outer_dead_margins_mm(png_path, w_mm, h_mm)
    audit["dead_margins_mm"] = dead_mm
    big_sides = [
        f"{side}={val}mm"
        for side, val in dead_mm.items()
        if val > 16.0 and ((side in ("left", "right") and w_mm >= 70.0) or (side in ("top", "bottom") and h_mm >= 70.0))
    ]
    if big_sides:
        audit.setdefault("warnings", []).append(
            f"Outer blank margin >16 mm ({', '.join(big_sides)}); consider tightening canvas size or expanding panels for fuller layout."
        )

    audit["data_signature"] = actual_sig
    audit["outputs"] = {"pdf": str(pdf_path), "svg": str(svg_path), "png": str(png_path)}

    if strict and not audit["ok"]:
        raise AssertionError(
            "CNS PDF QA failed:\n"
            + json.dumps(
                {k: audit[k] for k in ("fallback_fonts", "outside_text", "overlaps", "unicode_issues")},
                indent=2,
            )
        )
    _maybe_trigger_auto_update()
    return audit


def _maybe_trigger_auto_update() -> None:
    try:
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


# ---------------------------------------------------------------------------
# Canonical directory, untouched-figure protection, archival & cleanup helpers
# ---------------------------------------------------------------------------


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def format_fig_readme(
    fig_id: str,
    title: str,
    question_and_claim: str,
    setup_and_samples: str,
    panel_rows: Sequence[Mapping[str, str]],
    claim_guardrails: Sequence[str] = (),
    extended_data_items: Sequence[str] = (),
    include_source_data: bool = True,
) -> str:
    """
    Generate the standardized 4-section per-figure README.md for seamless handoff
    from figure generation to manuscript drafting.
    """
    deliverables = (
        "Deliverables: `Main.pdf` | `Main.svg` | `Main.png` | `FIGURE_LEGENDS.md` | `Extended_Data/` | `Source_Data/INDEX.csv`"
        if include_source_data
        else "Deliverables: `Main.pdf` | `Main.svg` | `Main.png` | `FIGURE_LEGENDS.md`"
    )
    lines = [
        f"# {fig_id} | {title}",
        "",
        deliverables,
        "",
        "## 1. Scientific Role & Core Claim",
        question_and_claim.strip(),
        "",
        "## 2. Experimental / Analytical Setup & Sample Sizes",
        setup_and_samples.strip(),
        "",
        "## 3. Panel-by-Panel Key Numbers & Extended Data Map",
        "",
        "| Panel | Task & Sample Size | Key Values vs Comparators | Takeaway |",
        "|---|---|---|---|",
    ]
    for row in panel_rows:
        p = str(row.get("panel", "")).replace("|", "/")
        task = str(row.get("task", "")).replace("|", "/")
        vals = str(row.get("values", "")).replace("|", "/")
        take = str(row.get("takeaway", "")).replace("|", "/")
        lines.append(f"| **{p}** | {task} | {vals} | {take} |")

    if extended_data_items:
        lines.extend(["", "### Paired Extended Data / Supplementary Figures"])
        for item in extended_data_items:
            lines.append(f"- {item.strip()}")

    lines.extend(["", "## 4. Claim Boundaries & Writing Guardrails"])
    if claim_guardrails:
        for g in claim_guardrails:
            lines.append(f"- {g.strip()}")
    else:
        lines.append("- State exact scope, comparison baseline, and correlation-vs-causation boundaries explicitly when drafting Results.")

    return "\n".join(lines).rstrip() + "\n"


def _audit_single_legend_block(
    label: str,
    text: str,
    min_words: int,
    max_words: int,
    descriptive_only: bool,
) -> dict[str, Any]:
    word_count = len(re.findall(r"\b[\w'-]+\b", text))
    has_sample_size = bool(
        re.search(
            r"\b(n\s*=|samples?|replicates?|trials?|runs?|observations?|measurements?|specimens?|devices?|subjects?|sites?|events?|batches?|seeds?|folds?|cohorts?|patients?|donors?|cells?|animals?|mice)\b",
            text,
            re.IGNORECASE,
        )
    )
    has_dispersion = bool(
        re.search(
            r"(?:\b(?:SD|SEM|CI|confidence interval|IQR|interquartile|quantile|boxplot|violin|error bars?)\b|\b(?:s\.d\.|s\.e\.m\.)(?=\W|$))",
            text,
            re.IGNORECASE,
        )
    )
    has_stat_test = bool(
        re.search(
            r"(\bP\s*[<=>]|\bFDR\b|\bpadj\b|\btwo-sided\b|\bone-sided\b|\bWilcoxon\b|\bMann[-\s]Whitney\b|\bt-test\b|\bANOVA\b|\bpermutation\b|\blog-rank\b|\bSpearman\b|\bPearson\b|\bFisher\b|\bCox\b|\bWald\b|hazard ratio|\bHR\b|Benjamini|\bBH\b|\bq\s*[<=>]|\bKruskal\b|chi-square|\bchi2\b|mixed-effects|\bGLM\b|\bLMM\b|\bDeLong\b|hypergeometric|exact test|log-normal)",
            text,
            re.IGNORECASE,
        )
    )
    is_descriptive = descriptive_only or bool(
        re.search(r"(all\s+panels\s+are\s+descriptive|no\s+statistical\s+tests?)", text, re.IGNORECASE)
    )
    warnings: list[str] = []
    if word_count < min_words:
        warnings.append(f"Legend is brief ({word_count} words < {min_words}); ensure panels and abbreviations are self-contained.")
    elif word_count > max_words:
        warnings.append(f"Legend is verbose ({word_count} words > {max_words}); move detailed protocol or prose to README/Methods.")
    if not has_sample_size and not descriptive_only:
        warnings.append("No explicit sample-size cue detected (e.g., n = ..., samples, replicates, trials, devices).")
    if not has_dispersion and not descriptive_only:
        warnings.append("No dispersion / center-and-spread cue detected (e.g., mean +/- SD, SEM, 95% CI, IQR/boxplot).")
    if not has_stat_test and not is_descriptive:
        warnings.append("No statistical test / P-value cue detected (e.g., two-sided Wilcoxon test, P < 0.05, FDR).")
    return {
        "label": label,
        "word_count": word_count,
        "has_sample_size": has_sample_size,
        "has_dispersion": has_dispersion,
        "has_stat_test": has_stat_test,
        "warnings": warnings,
    }


def check_legend_completeness(
    legend_path_or_text: str | Path,
    min_words: int = 80,
    max_words: int = 280,
    descriptive_only: bool = False,
) -> dict[str, Any]:
    """
    Check FIGURE_LEGENDS.md per figure heading block so multi-figure files (e.g., Main + Extended Data)
    never false-trigger single-figure length caps.
    """
    candidate = Path(legend_path_or_text) if isinstance(legend_path_or_text, Path) or (
        isinstance(legend_path_or_text, str) and "\n" not in legend_path_or_text and Path(legend_path_or_text).exists()
    ) else None
    text = candidate.read_text(encoding="utf-8") if candidate is not None else str(legend_path_or_text)

    heading_re = re.compile(
        r"^(#{1,3}\s+(?:Fig(?:ure|\.)?|Extended\s+Data\s+Fig|Supplementary\s+Fig|ED\d+|S\d+)\b.*)$",
        re.MULTILINE | re.IGNORECASE,
    )
    matches = list(heading_re.finditer(text))
    # Ignore a bare H1 document title (e.g. "# Figure Legends") when figure-level blocks follow
    if len(matches) >= 2:
        filtered = []
        for idx, m in enumerate(matches):
            nxt = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
            body_words = re.findall(r"[A-Za-z0-9]+", text[m.end() : nxt])
            if m.group(1).startswith("# ") and not body_words:
                continue
            filtered.append(m)
        if filtered:
            matches = filtered
    if len(matches) <= 1:
        single = _audit_single_legend_block("Legend", text, min_words, max_words, descriptive_only)
        return {
            "block_count": 1,
            "blocks": [single],
            "word_count": single["word_count"],
            "has_sample_size": single["has_sample_size"],
            "has_dispersion": single["has_dispersion"],
            "has_stat_test": single["has_stat_test"],
            "warnings": single["warnings"],
        }

    blocks: list[dict[str, Any]] = []
    combined_warnings: list[str] = []
    for idx, m in enumerate(matches):
        start = m.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        blk_txt = text[start:end].strip()
        lbl = m.group(1).lstrip("#").strip()
        res = _audit_single_legend_block(lbl, blk_txt, min_words, max_words, descriptive_only)
        blocks.append(res)
        for w in res["warnings"]:
            combined_warnings.append(f"[{lbl}] {w}")

    return {
        "block_count": len(blocks),
        "blocks": blocks,
        "word_count": sum(b["word_count"] for b in blocks),
        "has_sample_size": all(b["has_sample_size"] for b in blocks),
        "has_dispersion": all(b["has_dispersion"] for b in blocks),
        "has_stat_test": any(b["has_stat_test"] for b in blocks),
        "warnings": combined_warnings,
    }


def ensure_fig_bundle(
    release_dir: str | Path,
    fig_id: str,
    legend_text: str | None = None,
    readme_text: str | None = None,
) -> Path:
    """Create canonical `<release_dir>/<fig_id>/{Extended_Data, Source_Data}` and optional docs."""
    fig_dir = Path(release_dir).resolve() / fig_id
    (fig_dir / "Extended_Data").mkdir(parents=True, exist_ok=True)
    (fig_dir / "Source_Data").mkdir(parents=True, exist_ok=True)
    if legend_text is not None:
        (fig_dir / "FIGURE_LEGENDS.md").write_text(legend_text.rstrip() + "\n", encoding="utf-8")
    elif not (fig_dir / "FIGURE_LEGENDS.md").exists():
        (fig_dir / "FIGURE_LEGENDS.md").write_text(
            f"# {fig_id} Legend\n\n- Telegraphic caption (80-280 words): state panel subject, sample sizes (`n`), error-bar definition (SD/SEM/CI/IQR), statistical test with sidedness/FDR, and symbol key.\n",
            encoding="utf-8",
        )

    if readme_text is not None:
        (fig_dir / "README.md").write_text(readme_text.rstrip() + "\n", encoding="utf-8")
    elif not (fig_dir / "README.md").exists():
        default_readme = format_fig_readme(
            fig_id=fig_id,
            title="Figure Handoff Notes",
            question_and_claim="Summarize the central scientific question and hero takeaway here.",
            setup_and_samples="Summarize cohorts, baselines, assays/benchmarks, and sample sizes (`n`) here.",
            panel_rows=[{"panel": "a", "task": "Describe task", "values": "Key metrics vs baseline", "takeaway": "1-line conclusion"}],
            claim_guardrails=["Keep causal/predictive scope aligned strictly with the tested design."],
        )
        (fig_dir / "README.md").write_text(default_readme, encoding="utf-8")
    return fig_dir


def snapshot_untouched_figures(
    release_dir: str | Path,
    exclude_figs: Sequence[str] = (),
) -> dict[str, str]:
    """Capture SHA-256 digests of every file inside sibling `Fig*` folders not in `exclude_figs`."""
    rdir = Path(release_dir).resolve()
    excl = set(exclude_figs)
    snap: dict[str, str] = {}
    if not rdir.exists():
        return snap
    for sub in sorted(rdir.iterdir()):
        if not sub.is_dir() or not re.match(r"^Fig\d+$", sub.name) or sub.name in excl:
            continue
        for fpath in sorted(sub.rglob("*")):
            if fpath.is_file():
                snap[str(fpath.relative_to(rdir))] = _sha256_file(fpath)
    return snap


def verify_untouched_figures(release_dir: str | Path, snapshot: Mapping[str, str]) -> None:
    """Raise AssertionError if any snapshotted sibling figure file changed or went missing."""
    rdir = Path(release_dir).resolve()
    drifted: list[str] = []
    for rel, expected_hash in snapshot.items():
        fpath = rdir / rel
        if not fpath.exists():
            drifted.append(f"MISSING:{rel}")
        elif _sha256_file(fpath) != expected_hash:
            drifted.append(f"CHANGED:{rel}")
    if drifted:
        raise AssertionError("Untouched figure files drifted: " + ", ".join(drifted))


def archive_superseded_figure(
    release_dir: str | Path,
    fig_id: str,
    tag: str,
    archive_root: str | Path | None = None,
    files_to_archive: Sequence[str] | None = None,
) -> Path | None:
    """
    Archive superseded structural figure outputs into
    `<archive_root>/<YYYYMMDD>_<fig_id>_<tag>/` before overwriting the canonical slot.
    """
    rdir = Path(release_dir).resolve()
    fig_dir = rdir / fig_id
    if not fig_dir.exists():
        return None
    stamp = _dt.datetime.now().strftime("%Y%m%d")
    safe_tag = re.sub(r"[^A-Za-z0-9_-]+", "_", tag).strip("_") or "superseded"
    aroot = Path(archive_root).resolve() if archive_root else rdir.parent / "archive" / "figures_superseded"
    dest = aroot / f"{stamp}_{fig_id}_{safe_tag}"
    copied = 0
    if files_to_archive is None:
        targets = [p for p in fig_dir.rglob("*") if p.is_file()]
    else:
        targets = [fig_dir / rel for rel in files_to_archive if (fig_dir / rel).is_file()]
    if not targets:
        return None
    dest.mkdir(parents=True, exist_ok=True)
    for src in targets:
        rel = src.relative_to(fig_dir)
        out = dest / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, out)
        copied += 1
    return dest if copied > 0 else None


def cleanup_scratch_files(
    target_dir: str | Path,
    patterns: Sequence[str] = ("*.tmp", "*.bak", "*_draft*", "*_old*", "*_v[0-9]*", "._*"),
) -> list[str]:
    """Remove scratch files, preserving concepts and source data. Return relative POSIX paths."""
    tdir = Path(target_dir).resolve()
    removed: list[str] = []
    if not tdir.exists():
        return removed
    for pat in patterns:
        for p in sorted(tdir.rglob(pat)):
            rel = p.relative_to(tdir)
            if any(part in {"concepts", "Source_Data"} for part in rel.parts[:-1]):
                continue
            if p.is_file():
                p.unlink()
                removed.append(rel.as_posix())
    return removed


def write_source_data_index(fig_dir: str | Path, entries: Sequence[Mapping[str, str]]) -> Path:
    """Write `Source_Data/INDEX.csv` listing panel, file, description, and columns."""
    fdir = Path(fig_dir).resolve()
    sdir = fdir / "Source_Data"
    sdir.mkdir(parents=True, exist_ok=True)
    index_path = sdir / "INDEX.csv"
    fieldnames = ["panel", "file", "description", "columns"]
    with index_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in entries:
            writer.writerow({k: row.get(k, "") for k in fieldnames})
    return index_path


def verify_source_data_index(fig_dir: str | Path) -> list[dict[str, str]]:
    """Verify `Source_Data/INDEX.csv` exists and every listed file is present and non-empty."""
    fdir = Path(fig_dir).resolve()
    sdir = fdir / "Source_Data"
    index_path = sdir / "INDEX.csv"
    if not index_path.exists():
        raise FileNotFoundError(f"Missing {index_path}")
    rows: list[dict[str, str]] = []
    with index_path.open("r", newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            rel = row.get("file", "").strip()
            if not rel:
                raise ValueError(f"Blank file entry in {index_path}: {row}")
            fpath = sdir / rel
            if not fpath.exists() or fpath.stat().st_size == 0:
                raise FileNotFoundError(f"Missing or empty Source_Data file referenced by INDEX.csv: {fpath}")
            rows.append(row)
    return rows


def _fig_sort_key(path: Path) -> tuple[int, str]:
    m = re.search(r"(\d+)", path.name)
    return (int(m.group(1)) if m else 999999, path.name)


def rebuild_combined_pdfs(
    release_dir: str | Path,
    main_out: str = "Main_Figures_All.pdf",
    ed_out: str = "Extended_Data_All.pdf",
) -> dict[str, Any]:
    """Assemble sorted multi-page Main and Extended Data PDFs at `<release_dir>` root."""
    fitz = _get_fitz()
    if fitz is None:
        return {
            "main_pdf": None,
            "extended_data_pdf": None,
            "warning": "PyMuPDF (fitz) not installed; skipped multi-page PDF merge.",
        }
    rdir = Path(release_dir).resolve()
    fig_dirs = sorted([d for d in rdir.iterdir() if d.is_dir() and re.match(r"^Fig\d+$", d.name)], key=_fig_sort_key)

    main_doc = fitz.open()
    for d in fig_dirs:
        mp = d / "Main.pdf"
        if mp.exists():
            with fitz.open(str(mp)) as src:
                main_doc.insert_pdf(src)
    main_path = rdir / main_out
    has_main = len(main_doc) > 0
    if has_main:
        main_doc.save(str(main_path))
    main_doc.close()

    ed_doc = fitz.open()
    for d in fig_dirs:
        ed_dir = d / "Extended_Data"
        if not ed_dir.exists():
            continue
        for ep in sorted(ed_dir.glob("*.pdf")):
            with fitz.open(str(ep)) as src:
                ed_doc.insert_pdf(src)
    ed_path = rdir / ed_out
    has_ed = len(ed_doc) > 0
    if has_ed:
        ed_doc.save(str(ed_path))
    ed_doc.close()

    return {
        "main_pdf": str(main_path) if has_main else None,
        "extended_data_pdf": str(ed_path) if has_ed else None,
    }


def _extract_first_section(md_text: str, heading_prefix: str) -> str:
    m = re.search(rf"^##\s*{re.escape(heading_prefix)}[^\n]*\n(.*?)(?=\n##\s|\Z)", md_text, re.DOTALL | re.MULTILINE)
    if not m:
        return ""
    body = re.sub(r"\s+", " ", m.group(1)).strip()
    return body[:260] + ("..." if len(body) > 260 else "")


def build_ai_handoff_package(
    release_dir: str | Path,
    out_dir: str | Path,
    zip_out: str | Path | None = None,
    story_outline_path: str | Path | None = None,
    data_resources_path: str | Path | None = None,
    max_source_file_mb: float = 15.0,
) -> dict[str, Any]:
    """
    On-demand only: Assemble a self-contained, lightweight manuscript-writing handoff
    folder (and optional ZIP) from `release_dir`, excluding oversized Source_Data binaries.
    """
    rdir = Path(release_dir).resolve()
    odir = Path(out_dir).resolve()
    if Path(out_dir).is_symlink() or odir in (rdir, *rdir.parents, Path.cwd(), *Path.cwd().parents):
        raise ValueError("Choose a dedicated handoff output directory.")
    if rdir in odir.parents and re.fullmatch(r"Fig\d+", odir.relative_to(rdir).parts[0]):
        raise ValueError("Cannot build a handoff inside a source figure.")
    if odir.exists() and any(odir.iterdir()):
        guide = odir / "00_START_HERE_AI_GUIDE.md"
        if guide.is_symlink() or not guide.is_file() or not guide.read_bytes().startswith(b"# Manuscript Writing Handoff Guide"):
            raise ValueError("Refusing to clear a nonempty directory without a generated handoff guide.")
    odir.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=odir.parent) as tmp:
        staged = Path(tmp) / "handoff"
        staged.mkdir()
        result = _write_ai_handoff(rdir, staged, story_outline_path, data_resources_path, max_source_file_mb)
        if odir.exists():
            shutil.rmtree(odir)
        staged.rename(odir)

    zip_result = None
    if zip_out is not None:
        zp = Path(zip_out).resolve()
        zp.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for f in sorted(odir.rglob("*")):
                if f.is_file() and f != zp:
                    zf.write(f, arcname=str(Path(odir.name) / f.relative_to(odir)))
        zip_result = str(zp)
    return {"handoff_dir": str(odir), "zip_path": zip_result, **result}


def _write_ai_handoff(rdir: Path, odir: Path, story_outline_path: str | Path | None,
                      data_resources_path: str | Path | None, max_source_file_mb: float) -> dict[str, Any]:
    combined = rebuild_combined_pdfs(rdir)
    copied_files: list[str] = []
    skipped_large_source: list[dict[str, Any]] = []
    max_bytes = float(max_source_file_mb) * 1024.0 * 1024.0

    pdfs = [Path(combined[key]) for key in ("main_pdf", "extended_data_pdf") if combined.get(key)]
    for src in [*pdfs, rdir / "palette.json"]:
        if src.is_file():
            shutil.copy2(src, odir / src.name)
            copied_files.append(src.name)

    fig_dirs = sorted([d for d in rdir.iterdir() if d.is_dir() and re.match(r"^Fig\d+$", d.name)], key=_fig_sort_key)
    fig_summaries: list[dict[str, str]] = []

    for d in fig_dirs:
        dst_fig = odir / d.name
        dst_fig.mkdir(parents=True, exist_ok=True)

        for fname in ("Main.pdf", "Main.png", "README.md", "FIGURE_LEGENDS.md"):
            src = d / fname
            if src.is_file():
                shutil.copy2(src, dst_fig / fname)
                copied_files.append(f"{d.name}/{fname}")

        ed_src = d / "Extended_Data"
        ed_count = 0
        if ed_src.is_dir():
            ed_dst = dst_fig / "Extended_Data"
            ed_dst.mkdir(parents=True, exist_ok=True)
            for ep in sorted(ed_src.iterdir()):
                if ep.is_file() and ep.suffix.lower() in {".pdf", ".png"}:
                    shutil.copy2(ep, ed_dst / ep.name)
                    copied_files.append(f"{d.name}/Extended_Data/{ep.name}")
                    if ep.suffix.lower() == ".pdf":
                        ed_count += 1

        sd_src = d / "Source_Data"
        if sd_src.is_dir():
            sd_dst = dst_fig / "Source_Data"
            sd_dst.mkdir(parents=True, exist_ok=True)
            for sp in sorted(sd_src.rglob("*")):
                if not sp.is_file():
                    continue
                rel_sd = sp.relative_to(sd_src)
                if sp.name == "INDEX.csv" or sp.stat().st_size <= max_bytes:
                    target = sd_dst / rel_sd
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(sp, target)
                    copied_files.append(f"{d.name}/Source_Data/{rel_sd}")
                else:
                    skipped_large_source.append(
                        {"file": f"{d.name}/Source_Data/{rel_sd}", "size_mb": round(sp.stat().st_size / (1024.0 * 1024.0), 2)}
                    )

        readme_p = d / "README.md"
        title_line = d.name
        claim_snippet = "See per-figure README.md"
        if readme_p.is_file():
            rtxt = readme_p.read_text(encoding="utf-8", errors="ignore")
            hm = re.search(r"^#\s+(.+)$", rtxt, re.MULTILINE)
            if hm:
                title_line = hm.group(1).strip()
            extracted = _extract_first_section(rtxt, "1.")
            if extracted:
                claim_snippet = extracted
        fig_summaries.append({"fig_id": d.name, "title": title_line, "claim": claim_snippet, "ed_count": str(ed_count)})

    # 01_OVERALL_STORY_AND_PLAN.md
    story_src = Path(story_outline_path).resolve() if story_outline_path else (rdir / "STORY_OUTLINE.md")
    story_dst = odir / "01_OVERALL_STORY_AND_PLAN.md"
    if story_src.is_file():
        shutil.copy2(story_src, story_dst)
    else:
        slines = ["# Overall Story & Figure Plan", "", "> Auto-distilled from per-figure READMEs. Let the author's stated narrative spine govern prose structure.", ""]
        for fs in fig_summaries:
            slines.append(f"- **{fs['title']}** (`{fs['fig_id']}`, ED={fs['ed_count']}): {fs['claim']}")
        story_dst.write_text("\n".join(slines).rstrip() + "\n", encoding="utf-8")
    copied_files.append("01_OVERALL_STORY_AND_PLAN.md")

    # 02_DATA_RESOURCES.md (optional)
    res_src = Path(data_resources_path).resolve() if data_resources_path else (rdir / "DATA_RESOURCES.md")
    has_data_resources = False
    if res_src.is_file():
        shutil.copy2(res_src, odir / "02_DATA_RESOURCES.md")
        copied_files.append("02_DATA_RESOURCES.md")
        has_data_resources = True

    # 00_START_HERE_AI_GUIDE.md
    guide_lines = [
        "# Manuscript Writing Handoff Guide",
        "",
        "Self-contained figure, legend, and structured per-figure specification package exported for manuscript writing.",
        "",
        "## Reading Order",
        "1. `01_OVERALL_STORY_AND_PLAN.md` — High-level narrative spine & figure progression.",
    ]
    if has_data_resources:
        guide_lines.append("2. `02_DATA_RESOURCES.md` — Released dataset/atlas specifications & access details.")
        guide_lines.append("3. `Fig*/README.md` & `Fig*/FIGURE_LEGENDS.md` — Verified panel metrics, sample sizes, and claim guardrails.")
    else:
        guide_lines.append("2. `Fig*/README.md` & `Fig*/FIGURE_LEGENDS.md` — Verified panel metrics, sample sizes, and claim guardrails.")
    if pdfs:
        names = " & ".join(f"`{path.name}`" for path in pdfs)
        guide_lines.append(f"{4 if has_data_resources else 3}. {names} — Compiled vector figures.")

    guide_lines.extend(["", "## Figure Inventory", "", "| Figure | Title | Extended Data PDFs |", "|---|---|---:|"])
    for fs in fig_summaries:
        guide_lines.append(f"| `{fs['fig_id']}` | {fs['title']} | {fs['ed_count']} |")

    if skipped_large_source:
        guide_lines.extend(
            [
                "",
                f"## Omitted Oversized Source Files (> {max_source_file_mb:.1f} MB)",
                "Summary `Source_Data/INDEX.csv` files are preserved; large raw tables stay on the compute server:",
            ]
        )
        for item in skipped_large_source:
            guide_lines.append(f"- `{item['file']}` ({item['size_mb']} MB)")

    (odir / "00_START_HERE_AI_GUIDE.md").write_text("\n".join(guide_lines).rstrip() + "\n", encoding="utf-8")
    copied_files.append("00_START_HERE_AI_GUIDE.md")

    return {
        "combined_pdfs": combined,
        "figure_count": len(fig_summaries),
        "copied_count": len(copied_files),
        "skipped_large_source": skipped_large_source,
        "has_data_resources": has_data_resources,
    }

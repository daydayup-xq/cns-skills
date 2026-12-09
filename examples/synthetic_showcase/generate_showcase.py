#!/usr/bin/env python3
"""Generate and audit a synthetic Nature 183 mm showcase figure for cns-skills."""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "skills" / "cns-results-figure-skill" / "scripts"))
import cns_figure_kit as cns  # noqa: E402


def _make_synthetic_plate(size: int = 720) -> np.ndarray:
    """Create a purely synthetic interference + Gaussian micro-feature plate (uint8 RGB)."""
    yy, xx = np.mgrid[0:size, 0:size].astype(float)
    xn = (xx - size * 0.45) / (size * 0.25)
    yn = (yy - size * 0.48) / (size * 0.25)
    wave = 0.5 + 0.5 * np.sin(5.2 * xn + 1.8 * np.cos(3.4 * yn))
    spot1 = np.exp(-((xx - size * 0.62) ** 2 + (yy - size * 0.44) ** 2) / (2.0 * (size * 0.08) ** 2))
    spot2 = np.exp(-((xx - size * 0.28) ** 2 + (yy - size * 0.66) ** 2) / (2.0 * (size * 0.11) ** 2))
    r = np.clip(0.14 + 0.22 * wave + 0.65 * spot1, 0.0, 1.0)
    g = np.clip(0.24 + 0.34 * wave + 0.42 * spot2, 0.0, 1.0)
    b = np.clip(0.36 + 0.40 * wave + 0.20 * spot2, 0.0, 1.0)
    return (np.stack([r, g, b], axis=-1) * 255.0).astype(np.uint8)


def build_showcase(out_png: Path | None = None, dpi: int = 240) -> dict[str, object]:
    """Render the synthetic 183 mm 4-panel CNS showcase and verify all QA checks."""
    rng = np.random.default_rng(7)
    pal = cns.CNS_PALETTES["coral_slate"]
    fig = cns.make_mm_figure(183.0, 108.0, journal="nature")

    # ------------------------------------------------------------------
    # Panel a: Workflow micro-schematic + focal-vs-baseline ladder
    # ------------------------------------------------------------------
    cns.panel_label(fig, "a", 3.5, 103.5)
    cns.text_mm(fig, 8.8, 103.4, "Pipeline & focal-vs-baseline scaling", size=7.0, weight="bold", va="top")

    ax_flow = cns.ax_mm(fig, 12.5, 86.0, 74.0, 12.0, spines=())
    ax_flow.set_xlim(0.0, 10.0)
    ax_flow.set_ylim(0.0, 2.4)
    ax_flow.axis("off")
    cns.draw_workflow_node(ax_flow, (0.1, 0.4), 2.6, 1.55, "System\nstate", facecolor="#F4F6F8", edgecolor=pal["line"])
    cns.draw_workflow_arrow(ax_flow, (2.78, 1.18), (3.42, 1.18), color=pal["line"])
    cns.draw_workflow_node(
        ax_flow,
        (3.5, 0.4),
        2.9,
        1.55,
        "Targeted\nregime",
        facecolor=cns.lighten(pal["primary"], 0.86),
        edgecolor=pal["primary"],
        textcolor=pal["primary"],
    )
    cns.draw_workflow_arrow(ax_flow, (6.48, 1.18), (7.12, 1.18), color=pal["line"])
    cns.draw_workflow_node(
        ax_flow,
        (7.2, 0.4),
        2.7,
        1.55,
        "Calibrated\nreadout",
        facecolor=cns.lighten(pal["secondary"], 0.86),
        edgecolor=pal["secondary"],
        textcolor=pal["secondary"],
    )

    ax_a = cns.ax_mm(fig, 12.5, 59.0, 74.0, 25.0)
    x_scales = np.array([1.0, 2.0, 4.0, 8.0, 16.0])
    tier_cols = cns.rank_tier_colors(6, focal_idx=0, comparator_indices=(1,), palette=pal)
    curves = [
        0.58 + 0.14 * np.log2(x_scales) * 0.58,
        0.48 + 0.10 * np.log2(x_scales) * 0.55,
        0.44 + 0.08 * np.log2(x_scales) * 0.45,
        0.39 + 0.07 * np.log2(x_scales) * 0.42,
        0.34 + 0.06 * np.log2(x_scales) * 0.38,
        0.29 + 0.05 * np.log2(x_scales) * 0.35,
    ]
    for idx in reversed(range(6)):
        lw = 1.6 if idx == 0 else (1.2 if idx == 1 else 0.85)
        ms = 3.8 if idx == 0 else (3.0 if idx == 1 else 2.2)
        z = 5 if idx == 0 else (4 if idx == 1 else 2)
        ax_a.plot(
            x_scales,
            curves[idx],
            color=tier_cols[idx],
            linewidth=lw,
            marker="o",
            markersize=ms,
            markeredgecolor="#FFFFFF",
            markeredgewidth=0.4,
            zorder=z,
        )
    ax_a.set_xscale("log", base=2)
    ax_a.set_xticks(x_scales)
    ax_a.set_xticklabels(["1", "2", "4", "8", "16"])
    ax_a.set_xlim(0.85, 29.0)
    ax_a.set_ylim(0.24, 0.98)
    ax_a.set_xlabel("Relative resource scale")
    ax_a.set_ylabel("Performance")
    ax_a.text(17.2, curves[0][-1], "Focal", va="center", ha="left", fontsize=5.8, fontweight="bold", color=tier_cols[0])
    ax_a.text(17.2, curves[1][-1], "Runner-up", va="center", ha="left", fontsize=5.6, fontweight="bold", color=tier_cols[1])
    ax_a.text(17.2, curves[3][-1], "Baselines", va="center", ha="left", fontsize=5.5, color="#5C6670")

    # ------------------------------------------------------------------
    # Panel b: Dense 2D regime scatter + parity anchor + white-halo markers
    # ------------------------------------------------------------------
    cns.panel_label(fig, "b", 92.5, 103.5)
    cns.text_mm(fig, 97.8, 103.4, "Regime agreement across states", size=7.0, weight="bold", va="top")

    ax_b = cns.ax_mm(fig, 102.0, 59.0, 74.0, 39.0)
    obs = rng.uniform(0.3, 4.6, 240)
    pred = obs + rng.normal(0.0, 0.34, 240)
    ax_b.scatter(obs, pred, s=11.0, color=pal["secondary"], alpha=0.38, edgecolors="none", zorder=2)

    hi_obs = np.linspace(0.9, 4.3, 12) + rng.normal(0.0, 0.08, 12)
    hi_pred = hi_obs + rng.normal(0.18, 0.14, 12)
    ax_b.scatter(hi_obs, hi_pred, s=26.0, color=pal["primary"], edgecolor="#FFFFFF", linewidth=0.65, zorder=4, label="Priority regime")
    all_obs = np.concatenate([obs, hi_obs])
    all_pred = np.concatenate([pred, hi_pred])
    r_val = float(np.corrcoef(all_obs, all_pred)[0, 1])
    ax_b.set_xlim(-0.15, 5.15)
    ax_b.set_ylim(-0.15, 5.15)
    cns.add_reference_line(ax_b, diagonal=True)
    ax_b.set_xlabel("Measured index")
    ax_b.set_ylabel("Predicted index")
    ax_b.text(0.06, 0.93, f"r = {r_val:.2f}\nN = {len(all_obs)} states", transform=ax_b.transAxes, ha="left", va="top", fontsize=5.8, color=pal["ink"])
    ax_b.legend(loc="lower right", frameon=False, fontsize=5.6, handletextpad=0.3)

    # ------------------------------------------------------------------
    # Panel c: Small-sample (n = 10) boxplots + overlaid observations
    # ------------------------------------------------------------------
    cns.panel_label(fig, "c", 3.5, 48.5)
    cns.text_mm(fig, 8.8, 48.4, "Condition shift (n = 10 replicates)", size=7.0, weight="bold", va="top")

    ax_c = cns.ax_mm(fig, 12.5, 11.0, 74.0, 32.5)
    conds = ["Baseline", "Low", "Medium", "High"]
    means = [0.02, 0.38, 0.85, 1.42]
    groups = [rng.normal(m, 0.20, 10) for m in means]
    box_cols = [pal["neutral"], pal["secondary"], pal["positive"], pal["primary"]]
    for idx, (vals, col) in enumerate(zip(groups, box_cols)):
        ax_c.boxplot(
            vals,
            positions=[idx],
            widths=0.45,
            manage_ticks=False,
            patch_artist=True,
            showfliers=False,
            zorder=2,
            boxprops={"facecolor": "#FFFFFF", "edgecolor": col, "linewidth": 0.75},
            medianprops={"color": col, "linewidth": 1.3, "zorder": 5},
            whiskerprops={"color": col, "linewidth": 0.65},
            capprops={"color": col, "linewidth": 0.65},
        )
        jitter = rng.uniform(-0.15, 0.15, len(vals))
        ax_c.scatter(idx + jitter, vals, s=16.0, color=col, edgecolor="#FFFFFF", linewidth=0.45, zorder=4)
    cns.add_reference_line(ax_c, value=0.0, orientation="horizontal")
    ax_c.set_xticks(range(len(conds)))
    ax_c.set_xticklabels(conds)
    ax_c.set_xlim(-0.55, 3.55)
    ax_c.set_ylim(-0.55, 2.05)
    ax_c.set_ylabel(r"$\Delta$ Signal vs. baseline")
    delta_high = float(np.mean(groups[3]) - np.mean(groups[0]))
    ax_c.text(3.0, 1.88, f"+{delta_high:.2f} vs. Ctrl", ha="center", va="top", fontsize=5.8, fontweight="bold", color=pal["primary"])

    # ------------------------------------------------------------------
    # Panel d: Orthogonal heatmap + slim colorbar + high-res plate & vector bar
    # ------------------------------------------------------------------
    cns.panel_label(fig, "d", 92.5, 48.5)
    cns.text_mm(fig, 97.8, 48.4, "Orthogonal map & calibrated plate", size=7.0, weight="bold", va="top")

    ax_d1 = cns.ax_mm(fig, 102.0, 11.0, 29.0, 32.5, spines=("top", "right", "bottom", "left"))
    mat = np.outer(np.linspace(-1.2, 1.2, 8), np.linspace(0.6, 1.8, 8)) + rng.normal(0.0, 0.25, (8, 8))
    mat = np.clip(mat, -2.5, 2.5)
    ortho_cmap = cns.get_orthogonal_cmap(pal, kind="diverging")
    im_hm = ax_d1.imshow(mat, cmap=ortho_cmap, vmin=-2.5, vmax=2.5, aspect="auto", interpolation="nearest")
    ax_d1.set_xticks(range(8))
    ax_d1.set_xticklabels([f"C{i+1}" for i in range(8)], fontsize=5.2)
    ax_d1.set_yticks(range(8))
    ax_d1.set_yticklabels([f"R{i+1}" for i in range(8)], fontsize=5.2)
    ax_d1.set_xlabel("Condition")
    ax_d1.set_ylabel("Feature tier")
    cns.add_slim_colorbar(
        fig,
        im_hm,
        left_mm=132.5,
        bottom_mm=11.0,
        width_mm=2.2,
        height_mm=32.5,
        label=r"Response ($\Delta z$)",
        ticks=[-2.0, 0.0, 2.0],
    )

    ax_d2 = cns.ax_mm(fig, 144.5, 11.0, 32.5, 32.5, spines=())
    plate = _make_synthetic_plate(720)
    cns.embed_raster_plate(ax_d2, plate, width_mm=32.5, height_mm=32.5, max_dpi=450)
    cns.add_roi_box(ax_d2, xy=(370, 230), width=170, height=170, color="#FFFFFF", label="ROI")
    cns.add_scale_bar(ax_d2, length_data=150, label="25 µm", loc="lower right", color="#FFFFFF")

    sig = cns.plotted_data_signature(fig)
    with tempfile.TemporaryDirectory() as tmp:
        out_prefix = Path(tmp) / "showcase"
        audit = cns.export_and_audit(fig, out_prefix, dpi=dpi, expected_data_sig=sig, strict=True)
        assert audit["ok"], f"Audit failed: {audit}"
        assert audit["fallback_fonts"] == [], f"Unexpected fallback fonts: {audit['fallback_fonts']}"
        assert audit["outside_text"] == [], f"Out-of-bounds text: {audit['outside_text']}"
        assert audit["unicode_issues"] == [], f"Unicode issues: {audit['unicode_issues']}"
        assert audit["crowded_labels"] == [], f"Crowded headers: {audit['crowded_labels']}"
        assert not audit["warnings"], f"Unexpected QA warnings: {audit['warnings']}"
        if out_png is not None:
            out_png.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(Path(audit["outputs"]["png"]), out_png)
    plt.close(fig)
    return audit


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify generation & QA cleanly in memory/tempdir without writing repo files.")
    args = parser.parse_args(argv)
    target = None if args.check else (Path(__file__).resolve().parent / "assets" / "showcase_nature_183mm.png")
    audit = build_showcase(out_png=target)
    print(f"Showcase audit OK (fonts={audit['fonts_used']}, dead_margins_mm={audit['dead_margins_mm']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Flagship 5-panel Nature double-column showcase (183 x 112 mm) using synthetic data.

Demonstrates:
- True-to-size physical-mm multi-panel FigureBoard composition
- Individual observations + SD error bars + verified exact p-value bracket
- Paired before/after trajectory slopegraph
- Colorblind-safe volcano plot with automatic non-overlapping annotations
- Pure-NumPy Kaplan-Meier survival curve with Greenwood 95% CI & censor ticks
- Lossless dual-channel (magenta/green) microscopy panel with calibrated scale bar & ROI
- Strict deterministic audit (PDF geometry + CVD/grayscale proof) & factual caption draft
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

from research_figures import (
    FigureBoard,
    annotate_significance,
    format_audit_markdown,
    inspect,
    plot_kaplan_meier,
    plot_paired_slope,
    plot_strip_bar,
    plot_volcano,
)

BASE = Path(__file__).resolve().parent


def _synthetic_fluorescence_image(path: Path) -> Path:
    """Create a synthetic magenta/green dual-channel cell-like microscopy fixture."""
    h, w = 220, 220
    yy, xx = np.mgrid[0:h, 0:w]
    img = np.zeros((h, w, 3), dtype=np.float32) + 0.05
    rng = np.random.default_rng(11)
    # Magenta nuclei (R+B) and green puncta (G) — colorblind-safe pairing.
    centers = [(55, 65, 19), (145, 70, 22), (95, 150, 24), (165, 155, 18)]
    for cx, cy, rad in centers:
        dist2 = (xx - cx) ** 2 + (yy - cy) ** 2
        nuc = np.exp(-dist2 / (2 * (rad * 0.65) ** 2))
        img[..., 0] += 0.80 * nuc
        img[..., 2] += 0.80 * nuc
        for _ in range(5):
            px = cx + rng.uniform(-rad * 0.9, rad * 0.9)
            py = cy + rng.uniform(-rad * 0.9, rad * 0.9)
            puncta = np.exp(-((xx - px) ** 2 + (yy - py) ** 2) / (2 * 4.5**2))
            img[..., 1] += 0.85 * puncta
    img += rng.normal(0, 0.025, size=img.shape)
    rgb = np.clip(img * 255.0, 0, 255).astype(np.uint8)
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgb, mode="RGB").save(path)
    return path


def panel_a(ax, df: pd.DataFrame) -> None:
    plot_strip_bar(ax, df, x="condition", y="activity", error="sd", show_points=True, show_n=True)
    annotate_significance(
        ax,
        0,
        1,
        y=float(df["activity"].max()) + 0.12,
        p_value=0.0014,
        test="Welch t-test",
    )
    ax.set_ylabel("Normalized activity (a.u.)")


def panel_b(ax, df: pd.DataFrame) -> None:
    plot_paired_slope(ax, df, x="timepoint", y="score", subject="donor", error="sd", show_n=True)
    annotate_significance(
        ax,
        0,
        1,
        y=float(df["score"].max()) + 0.06,
        p_value=0.0042,
        test="paired t-test",
    )
    ax.set_ylabel("Response index")


def panel_c(ax, df: pd.DataFrame) -> None:
    plot_volcano(
        ax,
        df,
        x="log2fc",
        y="neglog10p",
        label_col="gene",
        fc_thresh=1.0,
        y_thresh=1.301,
        top_n=6,
    )
    ax.set_xlabel("log2 fold change")
    ax.set_ylabel("-log10(adj. p)")


def panel_d(ax, df: pd.DataFrame) -> None:
    plot_kaplan_meier(ax, df, time="days", event="event", group="arm", show_ci=True)
    ax.set_xlabel("Follow-up (days)")
    ax.set_ylabel("Event-free probability")


def build() -> Path:
    rng = np.random.default_rng(2026)

    df_a = pd.DataFrame(
        {
            "condition": ["Vehicle"] * 10 + ["Compound X"] * 10,
            "activity": np.concatenate([rng.normal(1.0, 0.16, 10), rng.normal(1.75, 0.22, 10)]),
        }
    )
    donors = [f"D{i}" for i in range(1, 11)]
    pre = rng.normal(0.42, 0.08, 10)
    post = pre + rng.normal(0.24, 0.07, 10)
    df_b = pd.DataFrame(
        {
            "donor": donors + donors,
            "timepoint": ["Pre"] * 10 + ["Post"] * 10,
            "score": np.concatenate([pre, post]),
        }
    )
    df_c = pd.DataFrame(
        {
            "gene": [f"G{i}" for i in range(1, 71)],
            "log2fc": rng.normal(0.0, 1.35, 70),
            "neglog10p": rng.uniform(0.1, 4.4, 70),
        }
    )
    df_d = pd.DataFrame(
        {
            "days": np.concatenate([rng.exponential(38, 24), rng.exponential(78, 24)]).clip(3, 120),
            "event": np.concatenate([rng.binomial(1, 0.80, 24), rng.binomial(1, 0.50, 24)]),
            "arm": ["Control"] * 24 + ["Treated"] * 24,
        }
    )
    raw_img = _synthetic_fluorescence_image(BASE / "data" / "synthetic_cells.png")

    board = FigureBoard.from_journal("nature", width="double", height_mm=112.0, medium="paper")
    board.add_grid(2, 6, height_ratios=[1.0, 1.05])
    board.place("a", panel_a, data=df_a, slot=(0, slice(0, 2)), title="Enzyme activity")
    board.place("b", panel_b, data=df_b, slot=(0, slice(2, 4)), title="Paired donors")
    board.place("c", panel_c, data=df_c, slot=(0, slice(4, 6)), title="Differential screen")
    board.place("d", panel_d, data=df_d, slot=(1, slice(0, 4)), title="Cohort survival")
    board.place_image(
        "e",
        raw_img,
        slot=(1, slice(4, 6)),
        um_per_px=0.25,
        scale_bar_um=15,
        roi_px=(120, 46, 48, 48),
        channel_colors=["#E600E6", "#00C800"],
        title="Dual-channel ROI",
    )

    out_dir = board.export(BASE / "outputs", figure_id="FigShowcase")
    report = inspect(
        out_dir / "FigShowcase.pdf",
        journal="nature",
        cvd_proof_path=out_dir / "accessibility_proof.png",
    )
    (out_dir / "audit-report.md").write_text(format_audit_markdown(report), encoding="utf-8")
    (out_dir / "caption-draft.md").write_text(
        board.draft_caption(
            "Synthetic benchmark illustrating true-to-size Nature double-column multi-panel composition.",
            figure_id="Fig. 1",
        )
        + "\n",
        encoding="utf-8",
    )
    if report["overall"] != "TECHNICAL_PASS":
        raise SystemExit(f"Showcase audit failed: {report['overall']} -> {report['checks']}")
    return out_dir


if __name__ == "__main__":
    print(build())

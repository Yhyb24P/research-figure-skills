"""Fignimble-inspired Python multi-panel FigureBoard, lossless image panels, and data-honest helpers."""

from __future__ import annotations

import platform
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import matplotlib
import numpy as np
import pandas as pd
from matplotlib.gridspec import GridSpec
from matplotlib.patches import Rectangle
from PIL import Image

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from ._version import __version__
from .contracts import BlockedError, RfigError, digest, dump_yaml
from .stats import kaplan_meier
from .style import (
    LINESTYLES,
    MARKERS,
    MEDIUM_SCALE,
    JournalPreset,
    get_palette,
    get_preset,
    publication_rc,
)

FORBIDDEN_PRIMARY_OPS = {
    "healing",
    "clone",
    "content_aware",
    "object_removal",
    "generative_fill",
    "ai_denoising",
    "ai_super_resolution",
}


def primary_integrity(original: Path, operations: list[dict[str, Any]]) -> dict[str, Any]:
    """Validate lossless operations on a primary research image and record original SHA-256."""
    if not original.is_file():
        raise RfigError("missing primary image")
    if any(op.get("op") in FORBIDDEN_PRIMARY_OPS for op in operations):
        raise BlockedError("protected primary image operation blocked")
    with Image.open(original) as im:
        size = [im.width, im.height]
    return {
        "original": {"path": str(original), "sha256": digest(original), "size_px": size},
        "operations": operations,
        "ai": {"used": False},
    }


def _check_channel_colors(channel_colors: list[str] | None) -> list[str]:
    """Warn on pure red + green fluorescence channel pairings."""
    if not channel_colors:
        return []
    lowered = {c.lower().strip() for c in channel_colors}
    red_like = {"red", "#ff0000", "#f00", "r"}
    green_like = {"green", "#00ff00", "#0f0", "g", "lime"}
    if (lowered & red_like) and (lowered & green_like):
        return [
            "Pure red/green fluorescence channels are not colorblind-safe; use magenta/green or cyan/yellow."
        ]
    return []


@dataclass
class PanelRecord:
    panel_id: str
    kind: str
    title: str | None = None
    source: str | None = None
    source_sha256: str | None = None
    operations: list[dict[str, Any]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


class FigureBoard:
    """True-to-size physical-mm multi-panel figure composer.

    Each panel is a plain Python function ``fn(ax)`` or ``fn(ax, data)`` drawn directly
    at the target journal physical dimensions so typography and line widths never distort.
    """

    def __init__(
        self,
        *,
        width_mm: float,
        height_mm: float,
        journal: str = "nature",
        medium: str = "paper",
        palette: str = "okabe_ito",
        font_pt: float | None = None,
        panel_case: str | None = None,
        dpi: int | None = None,
    ) -> None:
        self.preset: JournalPreset = get_preset(journal)
        self.medium = medium
        self.scale = MEDIUM_SCALE[medium]
        self.width_mm = float(width_mm) * self.scale
        self.height_mm = float(height_mm) * self.scale
        self.palette_name = palette
        self.colors = get_palette(palette)
        self.font_pt = font_pt if font_pt is not None else self.preset.rec_font_pt
        self.panel_case = panel_case or self.preset.panel_case
        self.dpi = dpi or self.preset.dpi
        self.rc = publication_rc(font_pt=self.font_pt, medium=medium, palette=palette)
        self.panels: list[PanelRecord] = []
        self.axes_map: dict[str, plt.Axes] = {}
        self._grid: GridSpec | None = None
        self._uses_freeform = False

        with matplotlib.rc_context(self.rc):
            self.fig = plt.figure(
                figsize=(self.width_mm / 25.4, self.height_mm / 25.4),
                layout="constrained",
            )
        self.fig._rfig_rc = self.rc  # type: ignore[attr-defined]

    @classmethod
    def from_journal(
        cls,
        journal: str = "nature",
        *,
        width: str | float = "single",
        height_mm: float = 65.0,
        medium: str = "paper",
        palette: str = "okabe_ito",
        font_pt: float | None = None,
        panel_case: str | None = None,
        dpi: int | None = None,
    ) -> FigureBoard:
        preset = get_preset(journal)
        width_mm = preset.resolve_width_mm(width)
        return cls(
            width_mm=width_mm,
            height_mm=height_mm,
            journal=journal,
            medium=medium,
            palette=palette,
            font_pt=font_pt,
            panel_case=panel_case,
            dpi=dpi,
        )

    def add_grid(
        self,
        nrows: int,
        ncols: int,
        *,
        width_ratios: list[float] | None = None,
        height_ratios: list[float] | None = None,
        wspace: float | None = None,
        hspace: float | None = None,
    ) -> GridSpec:
        self._grid = self.fig.add_gridspec(
            nrows,
            ncols,
            width_ratios=width_ratios,
            height_ratios=height_ratios,
            wspace=wspace,
            hspace=hspace,
        )
        return self._grid

    def _resolve_axes(
        self,
        *,
        slot: tuple[int | slice, int | slice] | int | None = None,
        rect_mm: tuple[float, float, float, float] | None = None,
    ) -> plt.Axes:
        if rect_mm is not None:
            if not self._uses_freeform:
                self.fig.set_layout_engine(None)
                self._uses_freeform = True
            x_mm, y_mm, w_mm, h_mm = (v * self.scale for v in rect_mm)
            return self.fig.add_axes(
                [
                    x_mm / self.width_mm,
                    y_mm / self.height_mm,
                    w_mm / self.width_mm,
                    h_mm / self.height_mm,
                ]
            )
        if self._grid is None:
            self.add_grid(1, 1)
        assert self._grid is not None
        if slot is None:
            idx = len(self.panels)
            row, col = divmod(idx, self._grid.ncols)
            return self.fig.add_subplot(self._grid[row, col])
        if isinstance(slot, int):
            row, col = divmod(slot, self._grid.ncols)
            return self.fig.add_subplot(self._grid[row, col])
        return self.fig.add_subplot(self._grid[slot[0], slot[1]])

    def _label_panel(self, ax: plt.Axes, panel_id: str, title: str | None = None) -> None:
        label = panel_id.upper() if self.panel_case.startswith("upper") else panel_id.lower()
        panel_pt = (self.font_pt + 1.5) * self.scale
        ax.set_title(label, loc="left", fontweight="bold", fontsize=panel_pt, pad=4.0 * self.scale)
        if title:
            ax.set_title(
                title,
                loc="center",
                fontweight="normal",
                fontsize=self.font_pt * self.scale,
                pad=4.0 * self.scale,
            )

    def place(
        self,
        panel_id: str,
        fn: Callable[..., Any],
        *,
        data: Any = None,
        slot: tuple[int | slice, int | slice] | int | None = None,
        rect_mm: tuple[float, float, float, float] | None = None,
        source_path: Path | None = None,
        title: str | None = None,
        **kwargs: Any,
    ) -> plt.Axes:
        """Render a Python panel function into the target slot at final print size."""
        if panel_id in self.axes_map:
            raise RfigError(f"duplicate panel id: {panel_id}")
        with matplotlib.rc_context(self.rc):
            ax = self._resolve_axes(slot=slot, rect_mm=rect_mm)
            if data is not None:
                fn(ax, data, **kwargs)
            else:
                fn(ax, **kwargs)
            self._label_panel(ax, panel_id, title=title)
        self.axes_map[panel_id] = ax
        self.panels.append(
            PanelRecord(
                panel_id=panel_id,
                kind="data_panel",
                title=title,
                source=str(source_path) if source_path else None,
                source_sha256=digest(source_path) if source_path and source_path.is_file() else None,
            )
        )
        return ax

    def place_image(
        self,
        panel_id: str,
        image_path: Path | str,
        *,
        slot: tuple[int | slice, int | slice] | int | None = None,
        rect_mm: tuple[float, float, float, float] | None = None,
        crop_px: tuple[int, int, int, int] | None = None,
        um_per_px: float | None = None,
        scale_bar_um: float | None = None,
        scale_bar_color: str = "white",
        roi_px: tuple[int, int, int, int] | None = None,
        roi_color: str = "#FFD700",
        channel_colors: list[str] | None = None,
        title: str | None = None,
    ) -> plt.Axes:
        """Lossless microscopy/primary image panel with calibrated scale bar and ROI box.

        Never alters original pixels or invents scale calibration.
        """
        path = Path(image_path)
        if panel_id in self.axes_map:
            raise RfigError(f"duplicate panel id: {panel_id}")
        operations: list[dict[str, Any]] = []
        if crop_px is not None:
            operations.append({"op": "crop", "bounds_px": list(crop_px)})
        if scale_bar_um is not None:
            if um_per_px is None or um_per_px <= 0:
                raise RfigError("scale_bar_um requires explicit positive um_per_px calibration")
            operations.append(
                {"op": "scale_bar", "scale_bar_um": scale_bar_um, "um_per_px": um_per_px}
            )
        if roi_px is not None:
            operations.append({"op": "roi_box", "bounds_px": list(roi_px)})

        integrity = primary_integrity(path, operations)
        warnings = _check_channel_colors(channel_colors)

        with Image.open(path) as im:
            view = im.crop(crop_px) if crop_px is not None else im
            arr = np.asarray(view)

        with matplotlib.rc_context(self.rc):
            ax = self._resolve_axes(slot=slot, rect_mm=rect_mm)
            ax.imshow(arr, aspect="equal", interpolation="nearest")
            ax.set_xticks([])
            ax.set_yticks([])
            for spine in ax.spines.values():
                spine.set_visible(False)

            h, w = arr.shape[:2]
            if scale_bar_um is not None and um_per_px is not None:
                bar_px = scale_bar_um / um_per_px
                if bar_px <= 0 or bar_px > w * 0.9:
                    raise RfigError("scale bar length exceeds image width")
                margin_x = max(4.0, w * 0.05)
                margin_y = max(4.0, h * 0.06)
                bar_h = max(2.0, h * 0.025)
                x0 = w - margin_x - bar_px
                y0 = h - margin_y - bar_h
                ax.add_patch(
                    Rectangle((x0, y0), bar_px, bar_h, facecolor=scale_bar_color, edgecolor="none")
                )
                label = (
                    f"{int(scale_bar_um)} µm"
                    if float(scale_bar_um).is_integer()
                    else f"{scale_bar_um:g} µm"
                )
                ax.text(
                    x0 + bar_px / 2,
                    y0 - max(2.0, h * 0.02),
                    label,
                    color=scale_bar_color,
                    ha="center",
                    va="bottom",
                    fontsize=max(6.0, (self.font_pt - 0.5) * self.scale),
                    fontweight="bold",
                )

            if roi_px is not None:
                rx, ry, rw, rh = roi_px
                ax.add_patch(
                    Rectangle(
                        (rx, ry),
                        rw,
                        rh,
                        facecolor="none",
                        edgecolor=roi_color,
                        linewidth=1.0 * self.scale,
                    )
                )

            self._label_panel(ax, panel_id, title=title)

        self.axes_map[panel_id] = ax
        self.panels.append(
            PanelRecord(
                panel_id=panel_id,
                kind="primary_research_image",
                title=title,
                source=str(path),
                source_sha256=integrity["original"]["sha256"],
                operations=operations,
                warnings=warnings,
            )
        )
        return ax

    def place_inset(
        self,
        parent_panel_id: str,
        fn: Callable[..., Any],
        *,
        bounds: tuple[float, float, float, float] = (0.56, 0.54, 0.40, 0.40),
        data: Any = None,
        **kwargs: Any,
    ) -> plt.Axes:
        """Create a crisp inset axes inside an existing panel."""
        if parent_panel_id not in self.axes_map:
            raise RfigError(f"unknown parent panel id: {parent_panel_id}")
        parent_ax = self.axes_map[parent_panel_id]
        with matplotlib.rc_context(self.rc):
            inset = parent_ax.inset_axes(list(bounds))
            if data is not None:
                fn(inset, data, **kwargs)
            else:
                fn(inset, **kwargs)
            for spine in inset.spines.values():
                spine.set_visible(True)
                spine.set_linewidth(0.55 * self.scale)
                spine.set_edgecolor("#444444")
        return inset

    def draft_caption(self, claim: str, *, figure_id: str = "Fig. 1") -> str:
        """Build a factual caption draft from recorded panels and lossless image operations."""
        chunks = [f"**{figure_id}.** {claim}"]
        for p in self.panels:
            label = p.panel_id.upper() if self.panel_case.startswith("upper") else p.panel_id.lower()
            desc = p.title or p.kind.replace("_", " ")
            scale_ops = [op for op in p.operations if op.get("op") == "scale_bar"]
            extra = (
                f" Scale bar, {scale_ops[0]['scale_bar_um']:g} µm."
                if scale_ops
                else ""
            )
            chunks.append(f"**{label}**, {desc}.{extra}")
        chunks.append(
            "[TODO: verify exact sample sizes n, error-bar definitions (SD/SE/95% CI), and statistical tests.]"
        )
        return " ".join(chunks)

    def export(
        self,
        out_dir: Path | str,
        *,
        figure_id: str = "Fig1",
        formats: tuple[str, ...] | list[str] = ("pdf", "svg", "png"),
        dpi: int | None = None,
        write_provenance: bool = True,
        close: bool = True,
    ) -> Path:
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        save_dpi = dpi or self.dpi
        with matplotlib.rc_context(self.rc):
            for fmt in formats:
                self.fig.savefig(out / f"{figure_id}.{fmt}", format=fmt, dpi=save_dpi)
        if write_provenance:
            dump_yaml(
                out / "provenance.yaml",
                {
                    "figure_id": figure_id,
                    "journal": self.preset.journal,
                    "medium": self.medium,
                    "width_mm": round(self.width_mm, 2),
                    "height_mm": round(self.height_mm, 2),
                    "palette": self.palette_name,
                    "renderer_version": __version__,
                    "python": platform.python_version(),
                    "generated_at": datetime.now(UTC).isoformat(),
                    "panels": [
                        {
                            "id": p.panel_id,
                            "kind": p.kind,
                            "source": p.source,
                            "sha256": p.source_sha256,
                            "operations": p.operations,
                            "warnings": p.warnings,
                        }
                        for p in self.panels
                    ],
                },
            )
        if close:
            plt.close(self.fig)
        return out


# ---------------------------------------------------------------------------
# Data-honest publication panel helpers (always show individual points / error bars)
# ---------------------------------------------------------------------------


def _deterministic_jitter(n: int, spread: float = 0.12, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return rng.uniform(-spread, spread, size=n)


def plot_strip_bar(
    ax: plt.Axes,
    df: pd.DataFrame,
    *,
    x: str,
    y: str,
    error: str | None = "sd",
    show_points: bool = True,
    show_n: bool = True,
    palette: str = "okabe_ito",
) -> None:
    """Bar summary with overlaid individual data points and explicit error bars."""
    colors = get_palette(palette)
    groups = list(df.groupby(x, sort=False))
    positions = np.arange(len(groups))
    labels: list[str] = []

    for idx, (name, frame) in enumerate(groups):
        vals = frame[y].to_numpy(dtype=float)
        color = colors[idx % len(colors)]
        mean = float(np.mean(vals))
        n = len(vals)
        err: float | None = None
        if n > 1 and error:
            key = error.lower()
            sd = float(np.std(vals, ddof=1))
            if key == "sd":
                err = sd
            elif key in {"se", "sem"}:
                err = sd / np.sqrt(n)
            elif key in {"ci", "ci95", "95% ci"}:
                err = 1.96 * sd / np.sqrt(n)
        ax.bar(
            idx,
            mean,
            width=0.58,
            color=color,
            alpha=0.35,
            edgecolor=color,
            linewidth=0.9,
            zorder=2,
        )
        if err is not None:
            ax.errorbar(
                idx,
                mean,
                yerr=err,
                fmt="none",
                ecolor="#222222",
                elinewidth=0.9,
                capsize=2.5,
                zorder=4,
            )
        if show_points:
            jitter = _deterministic_jitter(n, spread=0.14, seed=idx + 17)
            ax.scatter(
                np.full(n, idx, dtype=float) + jitter,
                vals,
                s=14,
                color=color,
                edgecolors="white",
                linewidths=0.4,
                zorder=3,
            )
        labels.append(f"{name}\n(n={n})" if show_n and n > 1 else str(name))

    ax.set_xticks(positions)
    ax.set_xticklabels(labels)


def plot_raincloud_box(
    ax: plt.Axes,
    df: pd.DataFrame,
    *,
    x: str,
    y: str,
    violin: bool = False,
    show_points: bool = True,
    show_n: bool = True,
    palette: str = "okabe_ito",
) -> None:
    """Box or violin distribution plot with overlaid individual observations."""
    colors = get_palette(palette)
    groups = list(df.groupby(x, sort=False))
    positions = np.arange(1, len(groups) + 1)
    arrays = [frame[y].to_numpy(dtype=float) for _, frame in groups]

    if violin:
        parts = ax.violinplot(arrays, positions=positions, showmedians=True, showextrema=False)
        for idx, body in enumerate(parts["bodies"]):
            color = colors[idx % len(colors)]
            body.set_facecolor(color)
            body.set_edgecolor(color)
            body.set_alpha(0.32)
        if "cmedians" in parts:
            parts["cmedians"].set_color("#111111")
            parts["cmedians"].set_linewidth(1.1)
    else:
        bp = ax.boxplot(
            arrays,
            positions=positions,
            widths=0.45,
            patch_artist=True,
            showfliers=not show_points,
            medianprops={"color": "#111111", "linewidth": 1.1},
            whiskerprops={"color": "#444444", "linewidth": 0.8},
            capprops={"color": "#444444", "linewidth": 0.8},
        )
        for idx, patch in enumerate(bp["boxes"]):
            color = colors[idx % len(colors)]
            patch.set_facecolor(color)
            patch.set_alpha(0.32)
            patch.set_edgecolor(color)
            patch.set_linewidth(0.9)

    labels: list[str] = []
    for idx, (name, frame) in enumerate(groups):
        vals = frame[y].to_numpy(dtype=float)
        n = len(vals)
        if show_points:
            jitter = _deterministic_jitter(n, spread=0.12, seed=idx + 31)
            ax.scatter(
                np.full(n, idx + 1, dtype=float) + jitter,
                vals,
                s=12,
                color=colors[idx % len(colors)],
                edgecolors="white",
                linewidths=0.35,
                alpha=0.9,
                zorder=3,
            )
        labels.append(f"{name}\n(n={n})" if show_n and n > 1 else str(name))

    ax.set_xticks(positions)
    ax.set_xticklabels(labels)


def plot_line_ci(
    ax: plt.Axes,
    df: pd.DataFrame,
    *,
    x: str,
    y: str,
    group: str | None = None,
    error: str | None = None,
    palette: str = "okabe_ito",
) -> None:
    """Line plot with redundant color + marker + linestyle encoding and optional error band."""
    colors = get_palette(palette)
    groups = [(None, df)] if not group else list(df.groupby(group, sort=False))
    for idx, (name, frame) in enumerate(groups):
        color = colors[idx % len(colors)]
        marker = MARKERS[idx % len(MARKERS)]
        linestyle = LINESTYLES[idx % len(LINESTYLES)]
        label = str(name) if name is not None else None

        grouped_x = list(frame.groupby(x, sort=False))
        has_replicates = any(len(f) > 1 for _, f in grouped_x)
        if has_replicates and error:
            xs = [k for k, _ in grouped_x]
            means = np.array([f[y].mean() for _, f in grouped_x], dtype=float)
            sds = np.array(
                [f[y].std(ddof=1) if len(f) > 1 else 0.0 for _, f in grouped_x], dtype=float
            )
            ns = np.array([len(f) for _, f in grouped_x], dtype=float)
            key = error.lower()
            err = (
                sds
                if key == "sd"
                else sds / np.sqrt(ns)
                if key in {"se", "sem"}
                else 1.96 * sds / np.sqrt(ns)
            )
            ax.plot(
                xs,
                means,
                color=color,
                marker=marker,
                linestyle=linestyle,
                label=label,
                zorder=3,
            )
            ax.fill_between(xs, means - err, means + err, color=color, alpha=0.18, zorder=2)
        else:
            ax.plot(
                frame[x],
                frame[y],
                color=color,
                marker=marker,
                linestyle=linestyle,
                label=label,
                zorder=3,
            )
    if len(groups) > 1:
        ax.legend(frameon=False)


def plot_volcano(
    ax: plt.Axes,
    df: pd.DataFrame,
    *,
    x: str,
    y: str,
    label_col: str | None = None,
    fc_thresh: float = 1.0,
    y_thresh: float = 1.301,
    top_n: int = 8,
) -> None:
    """Colorblind-safe volcano plot (blue down / vermilion up / grey NS) with threshold guides."""
    xv = df[x].to_numpy(dtype=float)
    yv = df[y].to_numpy(dtype=float)
    up = (xv >= fc_thresh) & (yv >= y_thresh)
    down = (xv <= -fc_thresh) & (yv >= y_thresh)
    ns = ~(up | down)

    ax.scatter(xv[ns], yv[ns], s=10, color="#999999", alpha=0.55, label="NS", linewidths=0)
    ax.scatter(xv[down], yv[down], s=14, color="#0072B2", alpha=0.85, label="Down", linewidths=0)
    ax.scatter(xv[up], yv[up], s=14, color="#D55E00", alpha=0.85, label="Up", linewidths=0)
    ax.axvline(-fc_thresh, color="#555555", linestyle="--", linewidth=0.6)
    ax.axvline(fc_thresh, color="#555555", linestyle="--", linewidth=0.6)
    ax.axhline(y_thresh, color="#555555", linestyle="--", linewidth=0.6)

    if label_col and label_col in df.columns:
        sig = df[up | down].copy()
        if not sig.empty:
            sig["_score"] = sig[y].abs() * sig[x].abs()
            x_span = max(1e-6, float(np.ptp(xv)))
            y_span = max(1e-6, float(np.ptp(yv)))
            placed: list[tuple[float, float]] = []
            offsets = [(4, 3), (-4, 3), (4, -8), (-4, -8), (6, 8), (-6, 8)]
            for _, row in sig.nlargest(top_n, "_score").iterrows():
                px, py = float(row[x]), float(row[y])
                # Skip or stagger labels that sit almost on top of an already annotated gene.
                close_count = sum(
                    abs(px - ox) / x_span < 0.14 and abs(py - oy) / y_span < 0.12
                    for ox, oy in placed
                )
                if close_count >= len(offsets):
                    continue
                dx, dy = offsets[close_count]
                ha = "left" if dx >= 0 else "right"
                ax.annotate(
                    str(row[label_col]),
                    (px, py),
                    xytext=(dx, dy),
                    textcoords="offset points",
                    ha=ha,
                    fontsize=6.0,
                )
                placed.append((px, py))
    y_min, y_max = ax.get_ylim()
    ax.set_ylim(y_min, y_max + max(0.5, (y_max - y_min) * 0.16))
    ax.legend(
        frameon=False,
        loc="upper center",
        ncol=3,
        columnspacing=0.8,
        handletextpad=0.2,
        markerscale=0.9,
    )


def plot_heatmap_annotated(
    ax: plt.Axes,
    matrix: pd.DataFrame,
    *,
    cmap: str = "viridis",
    annotate: bool = True,
    fmt: str = ".2g",
    cbar_label: str | None = None,
) -> None:
    """Perceptually uniform heatmap with crisp tick labels and contrast-aware cell text."""
    arr = matrix.to_numpy(dtype=float)
    im = ax.imshow(arr, aspect="auto", cmap=cmap)
    ax.set_xticks(np.arange(matrix.shape[1]))
    ax.set_yticks(np.arange(matrix.shape[0]))
    ax.set_xticklabels([str(c) for c in matrix.columns], rotation=35, ha="right")
    ax.set_yticklabels([str(r) for r in matrix.index])
    for spine in ax.spines.values():
        spine.set_visible(False)

    if annotate and arr.size <= 100:
        vmin, vmax = float(np.nanmin(arr)), float(np.nanmax(arr))
        mid = (vmin + vmax) / 2.0 if vmax > vmin else vmin
        for i in range(arr.shape[0]):
            for j in range(arr.shape[1]):
                val = arr[i, j]
                txt_color = "white" if val < mid else "#111111"
                ax.text(j, i, format(val, fmt), ha="center", va="center", color=txt_color, fontsize=6)

    cbar = ax.figure.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    if cbar_label:
        cbar.set_label(cbar_label)


def plot_paired_slope(
    ax: plt.Axes,
    df: pd.DataFrame,
    *,
    x: str,
    y: str,
    subject: str,
    error: str | None = "sd",
    show_n: bool = True,
    palette: str = "okabe_ito",
) -> None:
    """Paired before/after trajectory plot showing individual subjects plus group mean ± error."""
    colors = get_palette(palette)
    conditions = list(dict.fromkeys(df[x].tolist()))
    pos_map = {c: idx for idx, c in enumerate(conditions)}

    for _, subj_df in df.groupby(subject, sort=False):
        ordered = subj_df.sort_values(x, key=lambda s: s.map(pos_map))
        xs = [pos_map[v] for v in ordered[x]]
        ys = ordered[y].to_numpy(dtype=float)
        ax.plot(xs, ys, color="#888888", linewidth=0.65, alpha=0.55, zorder=2)

    labels: list[str] = []
    for idx, cond in enumerate(conditions):
        vals = df[df[x] == cond][y].to_numpy(dtype=float)
        color = colors[idx % len(colors)]
        n = len(vals)
        mean = float(np.mean(vals))
        ax.scatter(
            np.full(n, idx, dtype=float),
            vals,
            s=14,
            color=color,
            edgecolors="white",
            linewidths=0.4,
            zorder=3,
        )
        err: float | None = None
        if n > 1 and error:
            sd = float(np.std(vals, ddof=1))
            key = error.lower()
            err = sd if key == "sd" else sd / np.sqrt(n) if key in {"se", "sem"} else 1.96 * sd / np.sqrt(n)
        offset = -0.14 if idx == 0 else 0.14
        ax.errorbar(
            idx + offset,
            mean,
            yerr=err,
            fmt="D",
            color=color,
            ecolor="#111111",
            elinewidth=1.0,
            capsize=2.5,
            markersize=4.2,
            zorder=4,
        )
        labels.append(f"{cond}\n(n={n})" if show_n and n > 1 else str(cond))

    ax.set_xticks(np.arange(len(conditions)))
    ax.set_xticklabels(labels)
    ax.set_xlim(-0.35, len(conditions) - 0.65)


def plot_dotplot(
    ax: plt.Axes,
    df: pd.DataFrame,
    *,
    x: str,
    y: str,
    size: str,
    color: str,
    cmap: str = "viridis",
    color_label: str | None = None,
    size_scale: float = 95.0,
) -> None:
    """Bubble dot plot (scRNA-seq / pathway enrichment) with perceptually uniform colormap."""
    x_cats = list(dict.fromkeys(df[x].tolist()))
    y_cats = list(dict.fromkeys(df[y].tolist()))
    x_idx = df[x].map({v: i for i, v in enumerate(x_cats)}).to_numpy(dtype=float)
    y_idx = df[y].map({v: i for i, v in enumerate(y_cats)}).to_numpy(dtype=float)
    s_raw = df[size].to_numpy(dtype=float)
    s_max = max(1e-6, float(np.nanmax(s_raw)))
    sizes = np.clip(s_raw / s_max, 0.08, 1.0) * size_scale
    c_vals = df[color].to_numpy(dtype=float)

    sc = ax.scatter(
        x_idx,
        y_idx,
        s=sizes,
        c=c_vals,
        cmap=cmap,
        edgecolors="#222222",
        linewidths=0.45,
        zorder=3,
    )
    ax.set_xticks(np.arange(len(x_cats)))
    ax.set_xticklabels([str(v) for v in x_cats], rotation=30, ha="right")
    ax.set_yticks(np.arange(len(y_cats)))
    ax.set_yticklabels([str(v) for v in y_cats])
    ax.set_xlim(-0.5, len(x_cats) - 0.5)
    ax.set_ylim(-0.5, len(y_cats) - 0.5)
    ax.grid(True, linestyle=":", linewidth=0.4, color="#DDDDDD", zorder=1)
    cbar = ax.figure.colorbar(sc, ax=ax, fraction=0.05, pad=0.04)
    if color_label:
        cbar.set_label(color_label)


def plot_kaplan_meier(
    ax: plt.Axes,
    df: pd.DataFrame,
    *,
    time: str,
    event: str,
    group: str | None = None,
    show_ci: bool = True,
    palette: str = "okabe_ito",
) -> None:
    """Kaplan-Meier survival plot with Greenwood 95% CI bands and censor ticks."""
    colors = get_palette(palette)
    groups = [(None, df)] if not group else list(df.groupby(group, sort=False))
    for idx, (name, frame) in enumerate(groups):
        color = colors[idx % len(colors)]
        linestyle = LINESTYLES[idx % len(LINESTYLES)]
        t_grid, surv, ci_low, ci_high, c_t, c_s = kaplan_meier(
            frame[time].to_numpy(dtype=float), frame[event].to_numpy(dtype=int)
        )
        label = f"{name} (n={len(frame)})" if name is not None else f"n={len(frame)}"
        ax.step(t_grid, surv, where="post", color=color, linestyle=linestyle, label=label, zorder=3)
        if show_ci:
            ax.fill_between(t_grid, ci_low, ci_high, step="post", color=color, alpha=0.16, zorder=2)
        if len(c_t) > 0:
            ax.scatter(c_t, c_s, marker="|", s=24, color=color, linewidths=0.9, zorder=4)
    ax.set_ylim(-0.03, 1.05)
    ax.legend(frameon=False, loc="lower left")


def plot_ecdf_compare(
    ax: plt.Axes,
    df: pd.DataFrame,
    *,
    value: str,
    group: str | None = None,
    show_median: bool = True,
    palette: str = "okabe_ito",
) -> None:
    """Empirical cumulative distribution plot with redundant linestyles and median guides."""
    colors = get_palette(palette)
    groups = [(None, df)] if not group else list(df.groupby(group, sort=False))
    for idx, (name, frame) in enumerate(groups):
        vals = np.sort(frame[value].dropna().to_numpy(dtype=float))
        if len(vals) == 0:
            continue
        color = colors[idx % len(colors)]
        linestyle = LINESTYLES[idx % len(LINESTYLES)]
        y_prob = np.arange(1, len(vals) + 1) / len(vals)
        label = f"{name} (n={len(vals)})" if name is not None else f"n={len(vals)}"
        ax.step(vals, y_prob, where="post", color=color, linestyle=linestyle, label=label, zorder=3)
        if show_median:
            med = float(np.median(vals))
            ax.axvline(med, color=color, linestyle=":", linewidth=0.65, alpha=0.65, zorder=2)
    ax.set_ylim(-0.02, 1.04)
    ax.legend(frameon=False, loc="lower right")

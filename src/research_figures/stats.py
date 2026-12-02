"""Verified statistical annotation, survival estimation, and factual caption drafting."""

from __future__ import annotations

from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .contracts import FigureContract, RfigError


def format_p_value(p_value: float) -> str:
    """Format an exact p-value for publication axes and captions."""
    if not np.isfinite(p_value) or p_value < 0.0 or p_value > 1.0:
        raise RfigError(f"p_value must be within [0, 1], got {p_value}")
    if p_value < 1e-4:
        return "p < 1e-4"
    if p_value < 0.01:
        return f"p = {p_value:.4f}"
    return f"p = {p_value:.2g}"


def annotate_significance(
    ax: plt.Axes,
    x1: float,
    x2: float,
    y: float,
    *,
    p_value: float,
    test: str,
    height: float | None = None,
    show_test: bool = False,
    fontsize: float = 6.2,
    color: str = "#222222",
) -> None:
    """Draw a publication significance bracket backed by an explicit test and exact p-value.

    Refuses bare stars without an explicit statistical test name and finite p-value.
    """
    if not test or not test.strip():
        raise RfigError("annotate_significance requires an explicit statistical test name")
    label = format_p_value(float(p_value))
    if show_test:
        label = f"{label} ({test.strip()})"

    y_min, y_max = ax.get_ylim()
    span = max(1e-6, y_max - y_min)
    tip = height if height is not None else span * 0.035
    top = y + tip
    ax.plot(
        [x1, x1, x2, x2],
        [y, top, top, y],
        color=color,
        linewidth=0.75,
        clip_on=False,
    )
    ax.text(
        (x1 + x2) / 2.0,
        top + span * 0.015,
        label,
        ha="center",
        va="bottom",
        fontsize=fontsize,
        color=color,
    )
    needed_top = top + span * 0.14
    if needed_top > y_max:
        ax.set_ylim(y_min, needed_top)


def kaplan_meier(
    time: np.ndarray, event: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Pure-NumPy Kaplan-Meier survival estimator with Greenwood 95% CI.

    Returns ``(t_grid, survival, ci_low, ci_high, censor_t, censor_s)``.
    """
    t = np.asarray(time, dtype=float)
    e = np.asarray(event, dtype=int)
    if len(t) == 0 or len(t) != len(e):
        raise RfigError("kaplan_meier requires non-empty equal-length time and event arrays")
    if np.any(t < 0) or not np.all(np.isin(e, [0, 1])):
        raise RfigError("kaplan_meier requires non-negative time and binary event (0/1)")

    order = np.argsort(t, kind="mergesort")
    t = t[order]
    e = e[order]

    unique_times = np.unique(t)
    t_grid = [0.0]
    surv = [1.0]
    ci_low = [1.0]
    ci_high = [1.0]
    censor_t: list[float] = []
    censor_s: list[float] = []

    s_cur = 1.0
    greenwood_sum = 0.0
    n_total = len(t)

    for ut in unique_times:
        at_risk = int(np.sum(t >= ut))
        mask = t == ut
        events = int(np.sum(e[mask] == 1))
        censored = int(np.sum(e[mask] == 0))
        if events > 0 and at_risk > 0:
            s_cur *= 1.0 - events / at_risk
            if at_risk > events:
                greenwood_sum += events / (at_risk * (at_risk - events))
            se = s_cur * np.sqrt(greenwood_sum)
            t_grid.append(float(ut))
            surv.append(s_cur)
            ci_low.append(float(np.clip(s_cur - 1.96 * se, 0.0, 1.0)))
            ci_high.append(float(np.clip(s_cur + 1.96 * se, 0.0, 1.0)))
        if censored > 0:
            censor_t.append(float(ut))
            censor_s.append(s_cur)

    if t_grid[-1] < float(t[-1]) and n_total > 0:
        t_grid.append(float(t[-1]))
        surv.append(surv[-1])
        ci_low.append(ci_low[-1])
        ci_high.append(ci_high[-1])

    return (
        np.asarray(t_grid),
        np.asarray(surv),
        np.asarray(ci_low),
        np.asarray(ci_high),
        np.asarray(censor_t),
        np.asarray(censor_s),
    )


def draft_caption_from_contract(contract: FigureContract, base: Path) -> str:
    """Draft a strictly factual caption skeleton from a FigureContract and its data sources."""
    sources_map = {s.source_id: s for s in contract.sources}
    parts = [f"**{contract.figure_id}.** {contract.claim.statement}"]

    for panel in contract.panels:
        src = sources_map.get(panel.plot.source)
        n_note = ""
        if src is not None:
            path = base / src.path
            if path.is_file() and src.kind in {"csv", "tsv", "json"}:
                df = (
                    pd.read_json(path)
                    if src.kind == "json"
                    else pd.read_csv(path, sep="\t" if src.kind == "tsv" else ",")
                )
                grp = panel.plot.group or (
                    panel.plot.x
                    if panel.plot.type in {"bar", "box", "violin", "point_range", "paired_slope"}
                    else None
                )
                if grp and grp in df.columns:
                    counts = df.groupby(grp, sort=False).size().to_dict()
                    joined = ", ".join(f"{k}: n={v}" for k, v in counts.items())
                    n_note = f" ({joined})."
                else:
                    n_note = f" (n={len(df)} observations)."
        unc_note = ""
        if panel.plot.uncertainty:
            spec = contract.statistics.get("uncertainty", {}).get(panel.plot.uncertainty)
            unc_note = f" Uncertainty: {spec}." if spec else f" Uncertainty: {panel.plot.uncertainty}."
        x_lbl = panel.axes.get("x_label", panel.plot.x or "x")
        y_lbl = panel.axes.get("y_label", panel.plot.y or "y")
        parts.append(f"**{panel.id}**, {panel.purpose} ({y_lbl} vs. {x_lbl}){n_note}{unc_note}")

    if contract.transformations:
        t_names = ", ".join(
            str(t.get("kind") or t.get("name") or "transform") for t in contract.transformations
        )
        parts.append(f"Declared preprocessing: {t_names}.")
    parts.append(
        "[TODO: add experimental conditions, baseline controls, statistical test details, and exact n definitions.]"
    )
    return " ".join(parts)

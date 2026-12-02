"""Deterministic contract renderer, topological SVG schematic renderer, and submission packager."""

from __future__ import annotations

import json
import math
import platform
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

import matplotlib
import networkx as nx
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from ._version import __version__
from .audit import inspect
from .board import (
    plot_dotplot,
    plot_ecdf_compare,
    plot_heatmap_annotated,
    plot_kaplan_meier,
    plot_line_ci,
    plot_paired_slope,
    plot_raincloud_box,
    plot_strip_bar,
    plot_volcano,
)
from .contracts import (
    BlockedError,
    FigureContract,
    Panel,
    RfigError,
    contract_from,
    digest,
    dump_yaml,
    graph_from,
    validate_contract,
    validate_graph,
)
from .rules import policy_check, resolve_profile
from .style import HATCHES, MARKERS, get_palette, get_preset, publication_rc


def load_table(path: Path, kind: str) -> pd.DataFrame:
    """Load CSV, TSV, or JSON tabular source deterministically."""
    if kind == "csv":
        return pd.read_csv(path)
    if kind == "tsv":
        return pd.read_csv(path, sep="\t")
    if kind == "json":
        return pd.read_json(path)
    raise RfigError(f"unsupported tabular source kind: {kind} (supported: csv, tsv, json)")


def apply_transformations(
    df: pd.DataFrame, transformations: list[dict[str, Any]], source_id: str
) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    """Execute explicitly declared tabular transformations and return an audit trail."""
    out = df.copy()
    records: list[dict[str, Any]] = []
    for step in transformations:
        if not isinstance(step, dict):
            continue
        target_src = step.get("source")
        if target_src and target_src != source_id:
            continue
        kind = str(step.get("kind") or step.get("name") or "").lower().strip()
        rows_before = len(out)
        if kind == "dropna":
            cols = step.get("columns")
            out = out.dropna(subset=cols) if cols else out.dropna()
            records.append(
                {
                    "source": source_id,
                    "kind": "dropna",
                    "columns": cols,
                    "rows_before": rows_before,
                    "rows_after": len(out),
                    "rows_dropped": rows_before - len(out),
                }
            )
        elif kind == "filter":
            col = step.get("column")
            op = str(step.get("op", "eq")).lower()
            val = step.get("value")
            if not col or col not in out.columns:
                raise RfigError(f"filter transformation references missing column: {col}")
            s = out[col]
            if op == "eq":
                mask = s == val
            elif op == "ne":
                mask = s != val
            elif op == "gt":
                mask = s > val
            elif op == "ge":
                mask = s >= val
            elif op == "lt":
                mask = s < val
            elif op == "le":
                mask = s <= val
            elif op == "in":
                mask = s.isin(val)
            else:
                raise RfigError(f"unsupported filter operator: {op}")
            out = out[mask]
            records.append(
                {
                    "source": source_id,
                    "kind": "filter",
                    "column": col,
                    "op": op,
                    "value": val,
                    "rows_before": rows_before,
                    "rows_after": len(out),
                }
            )
        elif kind in {"log10", "log2"}:
            col = step.get("column")
            dest = str(step.get("output_column") or col)
            pseudo = float(step.get("pseudocount", 0.0))
            if not col or col not in out.columns:
                raise RfigError(f"{kind} transformation references missing column: {col}")
            vals = out[col].to_numpy(dtype=float) + pseudo
            if np.any(vals <= 0):
                raise RfigError(f"{kind} requires strictly positive values (or positive pseudocount)")
            out[dest] = np.log10(vals) if kind == "log10" else np.log2(vals)
            records.append(
                {
                    "source": source_id,
                    "kind": kind,
                    "column": col,
                    "output_column": dest,
                    "pseudocount": pseudo,
                }
            )
    return out, records


def _data(
    contract: FigureContract, base: Path, source_id: str
) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    source = next(s for s in contract.sources if s.source_id == source_id)
    raw = load_table(base / source.path, source.kind)
    return apply_transformations(raw, contract.transformations, source_id)


def _panel_error_mode(contract: FigureContract, panel: Panel) -> str | None:
    if not panel.plot.uncertainty:
        return None
    spec = contract.statistics.get("uncertainty", {}).get(panel.plot.uncertainty)
    if isinstance(spec, dict):
        return str(spec.get("kind") or spec.get("metric") or "sd")
    if isinstance(spec, str):
        return spec
    return "sd"


def _resolve_grid(contract: FigureContract) -> tuple[int, int, dict[str, Any]]:
    layout = contract.layout or {}
    grid = layout.get("grid", {})
    n = len(contract.panels)
    if isinstance(grid, dict) and grid.get("nrows") and grid.get("ncols"):
        return int(grid["nrows"]), int(grid["ncols"]), grid
    if n <= 3:
        return 1, n, grid if isinstance(grid, dict) else {}
    ncols = 2
    nrows = math.ceil(n / ncols)
    return nrows, ncols, grid if isinstance(grid, dict) else {}


def _parse_slot(spec: Any, default_idx: int, ncols: int) -> tuple[int | slice, int | slice]:
    if spec is None:
        return divmod(default_idx, ncols)
    if isinstance(spec, list) and len(spec) == 2:
        row, col = spec
        r = slice(row[0], row[1]) if isinstance(row, list) else int(row)
        c = slice(col[0], col[1]) if isinstance(col, list) else int(col)
        return r, c
    return divmod(default_idx, ncols)


def _render_panel(
    ax: plt.Axes,
    panel: Panel,
    data: pd.DataFrame,
    contract: FigureContract,
    palette_name: str,
) -> None:
    colors = get_palette(palette_name)
    x, y = panel.plot.x, panel.plot.y
    if not x or not y or x not in data or y not in data:
        raise RfigError("panel variable missing")
    if data[[x, y]].isna().any().any():
        raise RfigError("missing values require an explicit declared transformation")

    err_mode = _panel_error_mode(contract, panel)
    ptype = panel.plot.type
    enc = panel.encoding if isinstance(panel.encoding, dict) else {}

    if ptype in {"line", "roc", "pr", "calibration"}:
        plot_line_ci(ax, data, x=x, y=y, group=panel.plot.group, error=err_mode, palette=palette_name)
        if ptype in {"roc", "calibration"}:
            ax.plot([0, 1], [0, 1], color="#888888", linestyle=":", linewidth=0.7, zorder=1)
    elif ptype == "bar":
        if panel.plot.group and panel.plot.group in data:
            groups = list(data.groupby(panel.plot.group, sort=False))
            categories = list(dict.fromkeys(data[x].tolist()))
            pos = np.arange(len(categories), dtype=float)
            width = 0.72 / max(1, len(groups))
            for idx, (name, frame) in enumerate(groups):
                color = colors[idx % len(colors)]
                offset = (idx - (len(groups) - 1) / 2.0) * width
                means = [
                    float(frame[frame[x] == c][y].mean()) if (frame[x] == c).any() else 0.0
                    for c in categories
                ]
                ax.bar(
                    pos + offset,
                    means,
                    width=width * 0.9,
                    color=color,
                    alpha=0.45,
                    edgecolor=color,
                    hatch=HATCHES[idx % len(HATCHES)],
                    label=str(name),
                )
            ax.set_xticks(pos)
            ax.set_xticklabels([str(c) for c in categories])
            ax.legend(frameon=False)
        else:
            plot_strip_bar(ax, data, x=x, y=y, error=err_mode, palette=palette_name)
    elif ptype in {"box", "violin"}:
        plot_raincloud_box(ax, data, x=x, y=y, violin=(ptype == "violin"), palette=palette_name)
    elif ptype == "paired_slope":
        subject_col = enc.get("subject")
        if not subject_col or subject_col not in data.columns:
            raise RfigError("paired_slope requires encoding.subject column")
        plot_paired_slope(ax, data, x=x, y=y, subject=str(subject_col), error=err_mode, palette=palette_name)
    elif ptype == "dotplot":
        size_col = enc.get("size")
        color_col = enc.get("color")
        if not size_col or not color_col or size_col not in data.columns or color_col not in data.columns:
            raise RfigError("dotplot requires encoding.size and encoding.color columns")
        plot_dotplot(ax, data, x=x, y=y, size=str(size_col), color=str(color_col))
    elif ptype == "kaplan_meier":
        plot_kaplan_meier(ax, data, time=x, event=y, group=panel.plot.group, palette=palette_name)
    elif ptype == "point_range":
        groups = list(data.groupby(x, sort=False))
        pos = np.arange(len(groups))
        for idx, (name, frame) in enumerate(groups):
            vals = frame[y].to_numpy(dtype=float)
            color = colors[idx % len(colors)]
            mean = float(np.mean(vals))
            err = float(np.std(vals, ddof=1)) if (len(vals) > 1 and err_mode) else 0.0
            ax.errorbar(
                idx,
                mean,
                yerr=err if err > 0 else None,
                fmt=MARKERS[idx % len(MARKERS)],
                color=color,
                capsize=2.5,
                markersize=4.5,
            )
        ax.set_xticks(pos)
        ax.set_xticklabels([str(name) for name, _ in groups])
    elif ptype == "forest":
        groups = list(data.groupby(x, sort=False))
        pos = np.arange(len(groups))
        for idx, (name, frame) in enumerate(groups):
            vals = frame[y].to_numpy(dtype=float)
            color = colors[idx % len(colors)]
            mean = float(np.mean(vals))
            err = float(np.std(vals, ddof=1)) if (len(vals) > 1 and err_mode) else 0.0
            ax.errorbar(
                mean,
                idx,
                xerr=err if err > 0 else None,
                fmt=MARKERS[idx % len(MARKERS)],
                color=color,
                capsize=2.5,
                markersize=4.5,
            )
        ax.axvline(0.0, color="#666666", linestyle="--", linewidth=0.6)
        ax.set_yticks(pos)
        ax.set_yticklabels([str(name) for name, _ in groups])
    elif ptype == "ecdf":
        plot_ecdf_compare(ax, data, value=y, group=panel.plot.group, palette=palette_name)
    elif ptype == "histogram":
        groups = [(None, data)] if not panel.plot.group else list(data.groupby(panel.plot.group, sort=False))
        for idx, (name, frame) in enumerate(groups):
            color = colors[idx % len(colors)]
            ax.hist(
                frame[y],
                alpha=0.45,
                color=color,
                edgecolor=color,
                hatch=HATCHES[idx % len(HATCHES)],
                label=str(name) if name is not None else None,
            )
        if len(groups) > 1:
            ax.legend(frameon=False)
    elif ptype in {"heatmap", "confusion_matrix"}:
        matrix = data.pivot_table(index=y, columns=x, aggfunc="size", fill_value=0)
        plot_heatmap_annotated(ax, matrix, cmap="viridis")
    elif ptype == "volcano":
        plot_volcano(ax, data, x=x, y=y, label_col=enc.get("label"))
    else:
        groups = [(None, data)] if not panel.plot.group else list(data.groupby(panel.plot.group, sort=False))
        for idx, (name, frame) in enumerate(groups):
            ax.scatter(
                frame[x],
                frame[y],
                s=18,
                color=colors[idx % len(colors)],
                marker=MARKERS[idx % len(MARKERS)],
                edgecolors="white",
                linewidths=0.35,
                label=str(name) if name is not None else None,
            )
        if len(groups) > 1:
            ax.legend(frameon=False)

    if panel.legend.get("show") is False and ax.get_legend() is not None:
        ax.get_legend().remove()
    elif panel.legend.get("loc") and ax.get_legend() is not None:
        ax.legend(frameon=False, loc=panel.legend["loc"])
    ax.set_xlabel(panel.axes["x_label"])
    ax.set_ylabel(panel.axes["y_label"])
    if panel.axes.get("x_lim"):
        ax.set_xlim(panel.axes["x_lim"])
    if panel.axes.get("y_lim"):
        ax.set_ylim(panel.axes["y_lim"])
    if panel.axes.get("x_scale"):
        ax.set_xscale(panel.axes["x_scale"])
    if panel.axes.get("y_scale"):
        ax.set_yscale(panel.axes["y_scale"])
    if panel.axes.get("grid"):
        ax.grid(True, linestyle=":", linewidth=0.45, color="#DDDDDD", zorder=0)


def render(contract_path: Path, root: Path) -> Path:
    """Validate, policy-gate, render at exact journal mm size, and emit provenance manifests."""
    contract = contract_from(contract_path)
    base = contract_path.parent
    validate_contract(contract, base)
    results = policy_check(root, contract)
    if any(r.status == "BLOCKED" for r in results):
        raise BlockedError("policy gate blocked requested backend")

    out = base / contract.export.output_dir
    out.mkdir(parents=True, exist_ok=True)
    profile = resolve_profile(root, contract.journal_context, contract.artifact_class)
    preset = get_preset(contract.journal_context.journal)

    uppercase = any(
        rule["property"] == "typography.panel_labels"
        and isinstance(rule["value"], dict)
        and rule["value"].get("case") == "uppercase"
        for rule in profile["rules"]
    )
    if contract.layout.get("panel_label_case") == "uppercase":
        uppercase = True
    elif contract.layout.get("panel_label_case") == "lowercase":
        uppercase = False

    palette_name = str(contract.accessibility.get("palette", "okabe_ito"))
    medium = str(contract.layout.get("medium", "paper"))
    font_pt = float(contract.layout.get("font_pt", preset.rec_font_pt))
    rc = publication_rc(font_pt=font_pt, medium=medium, palette=palette_name)

    nrows, ncols, grid_cfg = _resolve_grid(contract)
    slots_cfg = contract.layout.get("slots", {}) if isinstance(contract.layout, dict) else {}
    applied_transforms: list[dict[str, Any]] = []

    with matplotlib.rc_context(rc):
        fig = plt.figure(
            figsize=(contract.export.width_mm / 25.4, contract.export.height_mm / 25.4),
            layout="constrained",
        )
        gs = fig.add_gridspec(
            nrows,
            ncols,
            width_ratios=grid_cfg.get("width_ratios"),
            height_ratios=grid_cfg.get("height_ratios"),
        )
        for idx, panel in enumerate(contract.panels):
            r_slot, c_slot = _parse_slot(slots_cfg.get(panel.id), idx, ncols)
            ax = fig.add_subplot(gs[r_slot, c_slot])
            data, tx_log = _data(contract, base, panel.plot.source)
            applied_transforms.extend(tx_log)
            _render_panel(ax, panel, data, contract, palette_name)
            label = panel.id.upper() if uppercase else panel.id.lower()
            ax.set_title(label, loc="left", fontweight="bold", fontsize=font_pt + 1.5, pad=4.0)
            if panel.axes.get("title"):
                ax.set_title(
                    str(panel.axes["title"]),
                    loc="center",
                    fontweight="normal",
                    fontsize=font_pt,
                    pad=4.0,
                )
        if contract.title:
            fig.suptitle(contract.title, fontsize=font_pt + 1.0, fontweight="bold")
        for fmt in contract.export.formats:
            fig.savefig(out / f"{contract.figure_id}.{fmt}", format=fmt, dpi=contract.export.dpi)
        plt.close(fig)

    shutil.copy2(contract_path, out / "figure.contract.yaml")
    lineage = {
        "nodes": [
            {"id": s.source_id, "type": "source", "path": s.path, "sha256": digest(base / s.path)}
            for s in contract.sources
        ],
        "transformations": contract.transformations,
        "executed_transformations": applied_transforms,
        "panel_sources": {p.id: p.plot.source for p in contract.panels},
    }
    dump_yaml(out / "data-lineage.yaml", lineage)
    dump_yaml(out / "ai-usage.yaml", {"ai_usage": contract.ai_usage})
    dump_yaml(out / "asset-manifest.yaml", {"assets": contract.assets})
    dump_yaml(
        out / "provenance.yaml",
        {
            "contract_sha256": digest(contract_path),
            "sources": lineage["nodes"],
            "renderer_version": __version__,
            "python": platform.python_version(),
            "generated_at": datetime.now(UTC).isoformat(),
            "profile_id": profile["profile_id"],
            "palette": palette_name,
        },
    )
    return out


_NODE_KIND_STYLES: dict[str, tuple[str, str]] = {
    "input": ("#E8F2FA", "#0072B2"),
    "data": ("#E8F2FA", "#0072B2"),
    "process": ("#FEF3E2", "#E69F00"),
    "method": ("#FEF3E2", "#E69F00"),
    "model": ("#E6F5F0", "#009E73"),
    "output": ("#F9EBF2", "#CC79A7"),
    "result": ("#F9EBF2", "#CC79A7"),
}


def schematic(graph_path: Path) -> Path:
    """Render an evidence-bound SemanticGraph to clean, layered editable SVG."""
    graph = graph_from(graph_path)
    validate_graph(graph)
    out = graph_path.parent / f"{graph.graph_id}.svg"

    g = nx.DiGraph()
    for n in graph.nodes:
        g.add_node(n.id)
    for e in graph.edges:
        g.add_edge(e.source, e.target)

    if nx.is_directed_acyclic_graph(g):
        layers = list(nx.topological_generations(g))
    else:
        layers = [[n.id for n in graph.nodes[i : i + 4]] for i in range(0, len(graph.nodes), 4)]

    box_w, box_h = 148, 52
    col_gap, row_gap = 220, 100
    margin_x, margin_y = 100, 70
    positions: dict[str, tuple[int, int]] = {}
    max_rows = max((len(layer) for layer in layers), default=1)
    total_h = max(220, margin_y * 2 + (max_rows - 1) * row_gap + box_h)
    total_w = max(360, margin_x * 2 + max(0, len(layers) - 1) * col_gap + box_w)

    for col_idx, layer in enumerate(layers):
        layer_h = (len(layer) - 1) * row_gap
        start_y = (total_h - layer_h) // 2
        cx = margin_x + box_w // 2 + col_idx * col_gap
        for row_idx, node_id in enumerate(layer):
            positions[node_id] = (cx, start_y + row_idx * row_gap)

    parts = [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{total_h}" '
            f'viewBox="0 0 {total_w} {total_h}" style="background:#ffffff">'
            "<defs>"
            '<marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="3.5" orient="auto">'
            '<path d="M0,0.5 L0,6.5 L7.5,3.5 z" fill="#333333"/>'
            "</marker>"
            "</defs>"
            '<style>text{font-family:Arial,Helvetica,DejaVu Sans,sans-serif;fill:#111111;}</style>'
        )
    ]
    for e in graph.edges:
        ax, ay = positions[e.source]
        bx, by = positions[e.target]
        x1 = ax + box_w // 2 if bx >= ax else ax - box_w // 2
        x2 = bx - box_w // 2 - 2 if bx >= ax else bx + box_w // 2 + 2
        mx = (x1 + x2) / 2
        my = (ay + by) / 2
        parts.append(
            f'<path d="M {x1} {ay} C {mx} {ay}, {mx} {by}, {x2} {by}" '
            f'fill="none" stroke="#333333" stroke-width="1.3" marker-end="url(#arrow)"/>'
            f'<text x="{mx:.1f}" y="{my - 7:.1f}" text-anchor="middle" font-size="9.5" fill="#333333">'
            f"{escape(e.relation)}</text>"
        )
    for n in graph.nodes:
        x, y = positions[n.id]
        fill, stroke = _NODE_KIND_STYLES.get(n.kind.lower(), ("#F7F7F7", "#333333"))
        parts.append(
            f'<rect x="{x - box_w // 2}" y="{y - box_h // 2}" width="{box_w}" height="{box_h}" '
            f'rx="6" fill="{fill}" stroke="{stroke}" stroke-width="1.3"/>'
            f'<text x="{x}" y="{y + 4}" text-anchor="middle" font-size="11" font-weight="600">'
            f"{escape(n.label)}</text>"
        )
    out.write_text("".join(parts) + "</svg>", encoding="utf-8")
    return out


def package(contract_path: Path, root: Path) -> Path:
    """Assemble submission-oriented technical bundle with preflight and CVD proof."""
    contract = contract_from(contract_path)
    out = contract_path.parent / contract.export.output_dir
    target = contract_path.parent / "submission" / contract.figure_id
    if not out.is_dir():
        raise RfigError("render before package")
    for folder in ["artwork", "source-data", "manifests", "audit", "source-code"]:
        (target / folder).mkdir(parents=True, exist_ok=True)
    for f in out.glob(f"{contract.figure_id}.*"):
        shutil.copy2(f, target / "artwork" / f.name)
    for s in contract.sources:
        shutil.copy2(contract_path.parent / s.path, target / "source-data" / Path(s.path).name)
    for name in ["provenance.yaml", "data-lineage.yaml", "ai-usage.yaml", "asset-manifest.yaml"]:
        shutil.copy2(out / name, target / "manifests" / name)
    if any(not a.get("publication_rights_verified", True) for a in contract.assets):
        raise RfigError("asset license evidence incomplete")
    report = inspect(
        out / f"{contract.figure_id}.pdf",
        contract,
        cvd_proof_path=target / "audit" / "accessibility_proof.png",
        base_dir=contract_path.parent,
    )
    (target / "audit" / "preflight.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (target / "README.md").write_text(
        "Submission-oriented technical bundle; not a journal certification.\n", encoding="utf-8"
    )
    return target

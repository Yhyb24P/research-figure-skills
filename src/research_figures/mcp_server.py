"""Lightweight zero-dependency JSON-RPC 2.0 stdio MCP server for Research Figure."""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any, TextIO

from ._version import __version__
from .audit import inspect, screen_image_duplication, summarize_dataset
from .board import _check_channel_colors, primary_integrity
from .contracts import JournalContext, RfigError, contract_from, dump_yaml
from .render import package, render
from .resources import iter_bundled_skill_files
from .rules import fresh, resolve_profile
from .stats import draft_caption_from_contract
from .style import JOURNAL_PRESETS, PALETTES, get_preset

PROTOCOL_VERSION = "2024-11-05"

TOOLS: list[dict[str, Any]] = [
    {
        "name": "rfig_inspect_dataset",
        "description": (
            "Inspect a CSV, TSV, or JSON dataset deterministically (columns, types, missing values, "
            "sample sizes, min/median/mean/std/max) before designing or writing figure code."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Path to CSV, TSV, or JSON file."}},
            "required": ["path"],
        },
    },
    {
        "name": "rfig_resolve_journal_policy",
        "description": (
            "Resolve physical width/height presets (mm), font floor, panel lettering case, "
            "AI policy, and profile freshness for a target journal."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "journal": {"type": "string", "default": "nature"},
                "publisher": {"type": "string"},
                "submission_phase": {"type": "string", "default": "final"},
                "artifact_class": {"type": "string", "default": "data_visualization"},
            },
            "required": ["journal"],
        },
    },
    {
        "name": "rfig_scaffold_figure",
        "description": (
            "Generate a true-to-size Python FigureBoard script and paired figure.contract.yaml "
            "at exact journal mm dimensions."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "figure_id": {"type": "string"},
                "out_dir": {"type": "string", "default": "."},
                "journal": {"type": "string", "default": "nature"},
                "width": {"type": "string", "default": "single"},
                "height_mm": {"type": "number", "default": 65.0},
                "source_csv": {"type": "string", "default": "data.csv"},
            },
            "required": ["figure_id"],
        },
    },
    {
        "name": "rfig_render_contract",
        "description": (
            "Validate, policy-check, render a figure.contract.yaml to vector PDF/SVG and PNG, "
            "and immediately run geometric + CVD/grayscale preflight."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "contract_path": {"type": "string"},
                "cvd_proof": {"type": "boolean", "default": True},
            },
            "required": ["contract_path"],
        },
    },
    {
        "name": "rfig_audit_artifact",
        "description": (
            "Audit any PDF, SVG, or raster figure (including external Matplotlib/Seaborn outputs) "
            "for text clipping, overlapping labels, minimum font size, physical mm size, "
            "effective DPI, CVD/grayscale separation, and optional claim-vs-data checks."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "artifact_path": {"type": "string"},
                "contract_path": {"type": "string"},
                "journal": {"type": "string"},
                "cvd_proof": {"type": "boolean", "default": False},
                "screen_duplication": {"type": "boolean", "default": False},
            },
            "required": ["artifact_path"],
        },
    },
    {
        "name": "rfig_check_primary_image",
        "description": (
            "Inspect a raw microscopy, gel, or blot image read-only: record SHA-256, validate "
            "lossless operations (blocking healing/clone/AI edits), screen duplicate tiles, "
            "and check fluorescence channel color safety."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "image_path": {"type": "string"},
                "operations": {"type": "array", "items": {"type": "object"}, "default": []},
                "channel_colors": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["image_path"],
        },
    },
    {
        "name": "rfig_draft_caption",
        "description": (
            "Generate a strictly factual figure caption draft from a FigureContract and its "
            "underlying source data without inventing scientific claims."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"contract_path": {"type": "string"}},
            "required": ["contract_path"],
        },
    },
    {
        "name": "rfig_package_submission",
        "description": (
            "Build a submission-oriented technical bundle (artwork, source-data, manifests, "
            "preflight JSON, accessibility proof) from a rendered FigureContract."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"contract_path": {"type": "string"}},
            "required": ["contract_path"],
        },
    },
]


def _list_resources() -> list[dict[str, str]]:
    items = [
        {
            "uri": "rfig://presets",
            "name": "Journal Presets & CVD Palettes",
            "mimeType": "application/json",
            "description": "Physical mm column widths, font floors, and Okabe-Ito/Tol palettes.",
        }
    ]
    for skill_name, rel_path, _ in iter_bundled_skill_files():
        if skill_name == "research-figure" and rel_path.startswith("rules/"):
            slug = Path(rel_path).stem
            items.append(
                {
                    "uri": f"rfig://rules/{slug}",
                    "name": f"Rule: {slug}",
                    "mimeType": "text/markdown",
                    "description": f"Authoritative research-figure rule document ({rel_path}).",
                }
            )
    return items


def _read_resource(uri: str) -> dict[str, str]:
    if uri == "rfig://presets":
        payload = {
            "journals": {k: asdict(v) for k, v in JOURNAL_PRESETS.items()},
            "palettes": PALETTES,
        }
        return {"uri": uri, "mimeType": "application/json", "text": json.dumps(payload, indent=2)}
    if uri.startswith("rfig://rules/"):
        slug = uri.removeprefix("rfig://rules/")
        for skill_name, rel_path, raw in iter_bundled_skill_files():
            if skill_name == "research-figure" and rel_path == f"rules/{slug}.md":
                return {"uri": uri, "mimeType": "text/markdown", "text": raw.decode("utf-8")}
    raise KeyError(f"unknown resource URI: {uri}")


def scaffold_figure_files(
    *,
    figure_id: str,
    out_dir: Path,
    journal: str = "nature",
    width: str | float = "single",
    height_mm: float = 65.0,
    source_csv: str = "data.csv",
) -> dict[str, str]:
    """Create a runnable Python FigureBoard script and paired figure.contract.yaml."""
    preset = get_preset(journal)
    width_mm = preset.resolve_width_mm(width)
    out_dir.mkdir(parents=True, exist_ok=True)
    script_path = out_dir / f"plot_{figure_id.lower()}.py"
    contract_path = out_dir / f"{figure_id.lower()}.contract.yaml"

    script_source = f'''"""Reproducible publication figure script for {figure_id} ({preset.journal}, {width_mm:g}x{height_mm:g} mm)."""

from pathlib import Path
import pandas as pd
from research_figures import FigureBoard, check_figure, plot_strip_bar

BASE = Path(__file__).resolve().parent
DATA_PATH = BASE / "{source_csv}"


def panel_a(ax, df: pd.DataFrame) -> None:
    """Replace x/y column names and error definition with your verified dataset columns."""
    plot_strip_bar(ax, df, x=df.columns[0], y=df.columns[1], error="sd", show_points=True, show_n=True)
    ax.set_xlabel(str(df.columns[0]))
    ax.set_ylabel(str(df.columns[1]))


def main() -> None:
    df = pd.read_csv(DATA_PATH)
    board = FigureBoard.from_journal(
        "{preset.journal}",
        width={width_mm!r},
        height_mm={float(height_mm)!r},
        palette="okabe_ito",
    )
    board.add_grid(1, 1)
    board.place("a", panel_a, data=df, source_path=DATA_PATH)
    out_dir = board.export(BASE / "outputs" / "{figure_id}", figure_id="{figure_id}", close=False)
    report = check_figure(board.fig, journal="{preset.journal}", out_dir=out_dir, cvd_proof=True)
    print(f"Exported to {{out_dir}} | audit={{report['overall']}}")


if __name__ == "__main__":
    main()
'''
    script_path.write_text(script_source, encoding="utf-8")
    dump_yaml(
        contract_path,
        {
            "schema_version": "2.0",
            "figure_id": figure_id,
            "claim": {
                "statement": "TODO: state the single core claim supported by the declared data.",
                "scope": "result",
                "evidence_panel_ids": ["a"],
            },
            "journal_context": {
                "publisher": preset.publisher,
                "journal": preset.journal,
                "article_type": "primary_research",
                "submission_phase": "final",
            },
            "artifact_class": "data_visualization",
            "sources": [
                {
                    "source_id": "primary_data",
                    "kind": "csv",
                    "path": source_csv,
                    "scientific_role": "primary",
                }
            ],
            "transformations": [],
            "statistics": {"units": {"experimental_unit": "TODO"}, "uncertainty": {}},
            "panels": [
                {
                    "id": "a",
                    "purpose": "TODO: describe panel a.",
                    "plot": {
                        "type": "bar",
                        "source": "primary_data",
                        "x": "group",
                        "y": "value",
                    },
                    "axes": {"x_label": "Group", "y_label": "Value (unit)"},
                }
            ],
            "layout": {"preset": str(width), "medium": "paper"},
            "accessibility": {"palette": "okabe_ito", "redundant_group_encoding": True},
            "ai_usage": [
                {
                    "stage": "rendering",
                    "capability": "deterministic_plot",
                    "tool": "matplotlib",
                    "affects_pixels": True,
                    "affects_data": False,
                }
            ],
            "export": {
                "formats": ["pdf", "svg", "png"],
                "output_dir": f"outputs/{figure_id}",
                "width_mm": width_mm,
                "height_mm": float(height_mm),
                "dpi": preset.dpi,
            },
        },
    )
    return {"script": str(script_path), "contract": str(contract_path)}


def call_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Execute one MCP tool call and return a JSON-serializable payload."""
    if name == "rfig_inspect_dataset":
        return summarize_dataset(Path(arguments["path"]))

    if name == "rfig_resolve_journal_policy":
        journal = str(arguments["journal"]).lower().strip()
        preset = get_preset(journal)
        publisher = str(arguments.get("publisher") or preset.publisher)
        phase = str(arguments.get("submission_phase") or "final")
        artifact_class = str(arguments.get("artifact_class") or "data_visualization")
        payload: dict[str, Any] = {
            "preset": asdict(preset),
            "available_presets": sorted(JOURNAL_PRESETS),
        }
        try:
            profile = resolve_profile(
                None,
                JournalContext(
                    publisher=publisher,
                    journal=journal,
                    submission_phase=phase,
                    article_type="primary_research",
                ),
                artifact_class,
            )
            payload["profile"] = profile
            payload["freshness"] = fresh(profile)
        except RfigError:
            payload["profile"] = None
            payload["freshness"] = "NO_SCOPED_PROFILE"
        return payload

    if name == "rfig_scaffold_figure":
        return scaffold_figure_files(
            figure_id=str(arguments["figure_id"]),
            out_dir=Path(arguments.get("out_dir") or "."),
            journal=str(arguments.get("journal") or "nature"),
            width=arguments.get("width") or "single",
            height_mm=float(arguments.get("height_mm", 65.0)),
            source_csv=str(arguments.get("source_csv") or "data.csv"),
        )

    if name == "rfig_render_contract":
        contract_path = Path(arguments["contract_path"])
        out_dir = render(contract_path, Path.cwd())
        contract = contract_from(contract_path)
        proof_path = (
            out_dir / "accessibility_proof.png" if arguments.get("cvd_proof", True) else None
        )
        report = inspect(
            out_dir / f"{contract.figure_id}.pdf",
            contract,
            cvd_proof_path=proof_path,
            base_dir=contract_path.parent,
        )
        return {"output_dir": str(out_dir), "audit": report}

    if name == "rfig_audit_artifact":
        artifact = Path(arguments["artifact_path"])
        contract_path = arguments.get("contract_path")
        contract = contract_from(Path(contract_path)) if contract_path else None
        proof_path = (
            artifact.parent / f"{artifact.stem}_accessibility_proof.png"
            if arguments.get("cvd_proof", False)
            else None
        )
        return inspect(
            artifact,
            contract,
            journal=arguments.get("journal"),
            cvd_proof_path=proof_path,
            base_dir=Path(contract_path).parent if contract_path else None,
            screen_duplication=bool(arguments.get("screen_duplication", False)),
        )

    if name == "rfig_check_primary_image":
        img_path = Path(arguments["image_path"])
        ops = list(arguments.get("operations") or [])
        manifest = primary_integrity(img_path, ops)
        dup = screen_image_duplication(img_path)
        channel_warnings = _check_channel_colors(arguments.get("channel_colors"))
        return {
            "integrity": manifest,
            "duplication_screening": dup,
            "channel_warnings": channel_warnings,
        }

    if name == "rfig_draft_caption":
        contract_path = Path(arguments["contract_path"])
        return {"caption": draft_caption_from_contract(contract_from(contract_path), contract_path.parent)}

    if name == "rfig_package_submission":
        target = package(Path(arguments["contract_path"]), Path.cwd())
        return {"submission_dir": str(target)}

    raise KeyError(f"unknown tool: {name}")


def handle_request(request: dict[str, Any]) -> dict[str, Any] | None:
    """Handle one JSON-RPC 2.0 MCP message; returns None for notifications."""
    req_id = request.get("id")
    method = request.get("method", "")
    params = request.get("params") or {}

    if method == "notifications/initialized" or req_id is None:
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": params.get("protocolVersion", PROTOCOL_VERSION),
                "capabilities": {"tools": {}, "resources": {}},
                "serverInfo": {"name": "research-figure", "version": __version__},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"resources": _list_resources()}}
    if method == "resources/read":
        uri = str(params.get("uri", ""))
        try:
            content = _read_resource(uri)
            return {"jsonrpc": "2.0", "id": req_id, "result": {"contents": [content]}}
        except KeyError as exc:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": str(exc)}}
    if method == "tools/call":
        tool_name = params.get("name", "")
        arguments = params.get("arguments") or {}
        try:
            payload = call_tool(tool_name, arguments)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(payload, indent=2)}],
                    "isError": False,
                },
            }
        except KeyError as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": str(exc)},
            }
        except (RfigError, ValueError, OSError, TypeError) as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps({"error": str(exc)})}],
                    "isError": True,
                },
            }
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def serve_stdio(stdin: TextIO = sys.stdin, stdout: TextIO = sys.stdout) -> None:
    """Run newline-delimited JSON-RPC 2.0 MCP loop over stdio."""
    for raw_line in stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError as exc:
            response = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
        else:
            response = handle_request(message)
        if response is not None:
            stdout.write(json.dumps(response) + "\n")
            stdout.flush()

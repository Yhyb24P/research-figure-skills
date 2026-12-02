"""Comprehensive tests for 3.0.0 publication plotting, stats, audit, MCP, CLI, and multi-agent skills."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import pytest
from PIL import Image
from typer.testing import CliRunner

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from research_figures import (
    FigureBoard,
    annotate_significance,
    check_figure,
    format_audit_markdown,
    format_p_value,
    inspect,
    kaplan_meier,
    plot_dotplot,
    plot_ecdf_compare,
    plot_kaplan_meier,
    plot_paired_slope,
    plot_raincloud_box,
    plot_strip_bar,
    plot_volcano,
    save_cvd_proof,
    screen_image_duplication,
    summarize_dataset,
)
from research_figures.agent import install as install_skill
from research_figures.agent import uninstall as uninstall_skill
from research_figures.cli import app
from research_figures.contracts import RfigError, contract_from, dump_yaml
from research_figures.mcp_server import handle_request
from research_figures.render import apply_transformations, package, render
from research_figures.rules import policy_check, resolve_profile

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples/basic_contract"


def test_policy_operators_work_across_all_journals():
    base_contract = contract_from(EX / "figure.contract.yaml")

    cell = base_contract.model_copy(deep=True)
    cell.journal_context.publisher = "elsevier"
    cell.journal_context.journal = "cell"
    cell.export.width_mm = 85.0
    assert all(r.status == "PASS" for r in policy_check(ROOT, cell))

    gen = base_contract.model_copy(deep=True)
    gen.journal_context.publisher = "generic"
    gen.journal_context.journal = "generic"
    assert all(r.status == "PASS" for r in policy_check(ROOT, gen))

    sci = base_contract.model_copy(deep=True)
    sci.journal_context.publisher = "aaas"
    sci.journal_context.journal = "science"
    sci.journal_context.submission_phase = "initial"
    sci_results = policy_check(ROOT, sci)
    assert any(r.status == "MANUAL_CHECK" for r in sci_results)
    assert not any(r.status == "FAIL" for r in sci_results)

    pnas = base_contract.model_copy(deep=True)
    pnas.journal_context.publisher = "pnas"
    pnas.journal_context.journal = "pnas"
    pnas.export.width_mm = 87.0
    assert resolve_profile(ROOT, pnas.journal_context)["journal"] == "pnas"
    assert all(r.status == "PASS" for r in policy_check(ROOT, pnas))

    ieee = base_contract.model_copy(deep=True)
    ieee.journal_context.publisher = "ieee"
    ieee.journal_context.journal = "ieee"
    ieee.export.width_mm = 88.9
    assert resolve_profile(ROOT, ieee.journal_context)["journal"] == "ieee"
    assert all(r.status == "PASS" for r in policy_check(ROOT, ieee))


def test_figure_board_multipanel_stats_and_microscopy(tmp_path: Path):
    rng = np.random.default_rng(42)
    df_bar = pd.DataFrame(
        {
            "group": ["Ctrl"] * 8 + ["Treat"] * 8,
            "val": np.concatenate([rng.normal(1.0, 0.15, 8), rng.normal(1.8, 0.2, 8)]),
        }
    )
    df_vol = pd.DataFrame(
        {
            "log2fc": rng.normal(0.0, 1.5, 40),
            "neglog10p": rng.uniform(0.1, 4.0, 40),
            "gene": [f"G{i}" for i in range(40)],
        }
    )
    df_paired = pd.DataFrame(
        {
            "subject": ["S1", "S2", "S3", "S4"] * 2,
            "cond": ["Pre"] * 4 + ["Post"] * 4,
            "score": [0.4, 0.5, 0.3, 0.45, 0.7, 0.75, 0.65, 0.8],
        }
    )
    df_km = pd.DataFrame(
        {
            "days": [5, 12, 18, 25, 30, 10, 22, 35, 48, 60],
            "event": [1, 1, 0, 1, 1, 0, 1, 0, 1, 0],
            "arm": ["Ctrl"] * 5 + ["Drug"] * 5,
        }
    )
    raw_img = tmp_path / "cell_raw.png"
    arr = rng.integers(20, 220, size=(128, 128, 3), dtype=np.uint8)
    Image.fromarray(arr).save(raw_img)

    board = FigureBoard.from_journal("nature", width="double", height_mm=115.0, medium="paper")
    board.add_grid(2, 3, height_ratios=[1.0, 1.05])
    ax_a = board.place(
        "a",
        plot_strip_bar,
        data=df_bar,
        slot=(0, 0),
        x="group",
        y="val",
        error="sd",
        title="Expression",
    )
    annotate_significance(ax_a, 0, 1, y=2.2, p_value=0.0014, test="Welch t-test")
    board.place("b", plot_raincloud_box, data=df_bar, slot=(0, 1), x="group", y="val", violin=True)
    board.place(
        "c", plot_volcano, data=df_vol, slot=(0, 2), x="log2fc", y="neglog10p", label_col="gene"
    )
    board.place("d", plot_paired_slope, data=df_paired, slot=(1, 0), x="cond", y="score", subject="subject")
    board.place("e", plot_kaplan_meier, data=df_km, slot=(1, 1), time="days", event="event", group="arm")
    board.place_image(
        "f",
        raw_img,
        slot=(1, 2),
        um_per_px=0.5,
        scale_bar_um=20,
        roi_px=(20, 20, 32, 32),
        channel_colors=["#E600E6", "#00C800"],
    )

    caption_text = board.draft_caption("Synthetic multi-panel benchmark.", figure_id="Fig. 1")
    assert "Scale bar, 20 µm." in caption_text

    out = board.export(tmp_path / "out", figure_id="FigMulti", close=False)
    report = check_figure(board.fig, journal="nature", out_dir=out, cvd_proof=True)
    plt.close(board.fig)

    assert (out / "FigMulti.pdf").is_file()
    assert (out / "FigMulti.svg").is_file()
    assert (out / "provenance.yaml").is_file()
    assert (out / "accessibility_proof.png").is_file()
    assert report["overall"] == "TECHNICAL_PASS", report["checks"]
    assert "# Figure Audit Report" in format_audit_markdown(report)


def test_dotplot_ecdf_inset_and_stats_guards(tmp_path: Path):
    assert format_p_value(0.00005) == "p < 1e-4"
    assert format_p_value(0.0014) == "p = 0.0014"
    with pytest.raises(RfigError):
        format_p_value(1.5)

    t, s, lo, hi, ct, cs = kaplan_meier(np.array([2, 4, 6, 8]), np.array([1, 0, 1, 0]))
    assert s[0] == 1.0 and s[-1] < 1.0 and len(ct) == 2 and np.all(lo <= s) and np.all(s <= hi)

    df_dot = pd.DataFrame(
        {
            "cell": ["T", "T", "B", "B"],
            "gene": ["CD3D", "MS4A1", "CD3D", "MS4A1"],
            "pct": [0.9, 0.1, 0.05, 0.85],
            "expr": [2.4, 0.2, 0.1, 2.8],
        }
    )
    df_ecdf = pd.DataFrame({"val": [1.0, 2.0, 3.0, 2.5, 3.5, 4.5], "grp": ["A"] * 3 + ["B"] * 3})
    board = FigureBoard.from_journal("nature", width="double", height_mm=70.0)
    board.add_grid(1, 2)
    board.place("a", plot_dotplot, data=df_dot, slot=(0, 0), x="cell", y="gene", size="pct", color="expr")
    board.place("b", plot_ecdf_compare, data=df_ecdf, slot=(0, 1), value="val", group="grp")
    inset = board.place_inset("b", lambda ax: ax.plot([0, 1], [0, 1]))
    assert inset is not None
    with pytest.raises(RfigError, match="explicit statistical test name"):
        annotate_significance(board.axes_map["b"], 0, 1, 0.5, p_value=0.01, test="  ")
    out = board.export(tmp_path / "dot", figure_id="FigDot", close=True)
    assert (out / "FigDot.pdf").is_file()


def test_declared_transformations_and_tsv_json_sources(tmp_path: Path):
    tsv_path = tmp_path / "data.tsv"
    tsv_path.write_text("group\tval\nA\t10\nA\t\nB\t100\nB\t200\n", encoding="utf-8")
    summary = summarize_dataset(tsv_path)
    assert summary["rows"] == 4 and summary["columns"]["val"]["missing"] == 1

    df_raw = pd.read_csv(tsv_path, sep="\t")
    cleaned, log = apply_transformations(
        df_raw,
        [
            {"kind": "dropna", "columns": ["val"]},
            {"kind": "log10", "column": "val", "output_column": "log_val"},
        ],
        "s1",
    )
    assert len(cleaned) == 3
    assert log[0]["rows_dropped"] == 1
    assert np.isclose(cleaned["log_val"].iloc[0], 1.0)

    contract = {
        "schema_version": "2.0",
        "figure_id": "FigTx",
        "claim": {"statement": "Group B has higher log_val.", "evidence_panel_ids": ["a"]},
        "journal_context": {
            "publisher": "springer_nature",
            "journal": "nature",
            "article_type": "primary_research",
            "submission_phase": "final",
        },
        "artifact_class": "data_visualization",
        "sources": [{"source_id": "s1", "kind": "tsv", "path": "data.tsv"}],
        "transformations": [
            {"kind": "dropna", "columns": ["val"]},
            {"kind": "log10", "column": "val", "output_column": "log_val"},
        ],
        "panels": [
            {
                "id": "a",
                "purpose": "Compare log values.",
                "plot": {"type": "bar", "source": "s1", "x": "group", "y": "log_val"},
                "axes": {"x_label": "Group", "y_label": "log10(val)"},
            }
        ],
        "accessibility": {"redundant_group_encoding": True},
        "export": {
            "formats": ["pdf", "svg", "png"],
            "output_dir": "out",
            "width_mm": 89,
            "height_mm": 65,
            "dpi": 450,
        },
    }
    cpath = tmp_path / "contract.yaml"
    dump_yaml(cpath, contract)
    out = render(cpath, ROOT)
    assert (out / "FigTx.pdf").is_file()
    assert "rows_dropped: 1" in (out / "data-lineage.yaml").read_text(encoding="utf-8")


def test_place_image_requires_explicit_calibration(tmp_path: Path):
    raw_img = tmp_path / "raw.png"
    Image.new("RGB", (64, 64), "black").save(raw_img)
    board = FigureBoard.from_journal("nature", width="single", height_mm=60.0)
    with pytest.raises(RfigError, match="um_per_px"):
        board.place_image("a", raw_img, scale_bar_um=10)
    plt.close(board.fig)


def test_medium_scaling_switches_physical_size():
    paper = FigureBoard.from_journal("nature", width="single", height_mm=60.0, medium="paper")
    poster = FigureBoard.from_journal("nature", width="single", height_mm=60.0, medium="poster")
    assert poster.width_mm == pytest.approx(paper.width_mm * 2.2)
    assert poster.height_mm == pytest.approx(paper.height_mm * 2.2)
    plt.close(paper.fig)
    plt.close(poster.fig)


def test_audit_catches_clipping_overlap_cvd_and_claim_mismatch(tmp_path: Path):
    fig, ax = plt.subplots(figsize=(89 / 25.4, 65 / 25.4))
    ax.plot([0, 1], [0, 1])
    ax.text(-0.35, 0.5, "CLIPPED_Y_LABEL", transform=ax.transAxes, fontsize=9)
    clipped_pdf = tmp_path / "clipped.pdf"
    fig.savefig(clipped_pdf)
    plt.close(fig)
    rep_clip = inspect(clipped_pdf, journal="nature")
    assert rep_clip["overall"] == "INCOMPLETE"
    assert any("clipped" in c["message"] and c["status"] == "FAIL" for c in rep_clip["checks"])

    fig, ax = plt.subplots(figsize=(89 / 25.4, 65 / 25.4), layout="constrained")
    ax.text(0.5, 0.5, "LabelAlpha", fontsize=9, ha="center", va="center")
    ax.text(0.5, 0.5, "LabelBeta", fontsize=9, ha="center", va="center")
    overlap_pdf = tmp_path / "overlap.pdf"
    fig.savefig(overlap_pdf)
    plt.close(fig)
    rep_ov = inspect(overlap_pdf, journal="nature")
    assert any("overlapping" in c["message"] and c["status"] == "WARN" for c in rep_ov["checks"])

    fig, ax = plt.subplots(figsize=(89 / 25.4, 65 / 25.4), layout="constrained")
    ax.bar([0, 1], [5, 7], color=["#FF0000", "#00AA00"])
    rg_png = tmp_path / "redgreen.png"
    fig.savefig(rg_png, dpi=300)
    plt.close(fig)
    proof = tmp_path / "proof.png"
    rep_rg = inspect(rg_png, cvd_proof_path=proof)
    assert proof.is_file()
    assert any("red-green CVD" in c["message"] for c in rep_rg["checks"])

    c = contract_from(EX / "figure.contract.yaml")
    c.claim.statement = "Model B has higher PCC in this fixture."
    out = render(EX / "figure.contract.yaml", ROOT)
    rep_claim = inspect(out / "Fig1.pdf", c, base_dir=EX)
    assert rep_claim["overall"] == "INCOMPLETE"
    assert any("claim asserts B is higher" in x["message"] for x in rep_claim["checks"])

    # Bidirectional check: "lower" assertion matches B
    c_low = contract_from(EX / "figure.contract.yaml")
    c_low.claim.statement = "Model B has lower PCC in this fixture."
    rep_low = inspect(out / "Fig1.pdf", c_low, base_dir=EX)
    assert rep_low["overall"] == "TECHNICAL_PASS"


def test_duplication_screening_catches_cloned_patch(tmp_path: Path):
    rng = np.random.default_rng(7)
    img = rng.integers(10, 240, size=(128, 128), dtype=np.uint8)
    clean_path = tmp_path / "clean.png"
    Image.fromarray(img).save(clean_path)
    assert screen_image_duplication(clean_path)["status"] == "PASS"

    cloned = img.copy()
    cloned[64:96, 64:96] = cloned[0:32, 0:32]
    cloned_path = tmp_path / "cloned.png"
    Image.fromarray(cloned).save(cloned_path)
    assert screen_image_duplication(cloned_path)["status"] == "WARN"


def test_multi_agent_skill_install_includes_rules_and_uninstalls(tmp_path: Path):
    manifest = install_skill("claude", global_=False, project=tmp_path)
    assert "research-figure" in manifest["skills"]
    files = manifest["skills"]["research-figure"]["files"]
    assert "SKILL.md" in files
    assert any(f.startswith("rules/") for f in files)
    assert (tmp_path / ".agents/skills/research-figure/rules/design-and-layout.md").is_file()

    removed = uninstall_skill("claude", global_=False, project=tmp_path)
    assert removed["status"] == "PASS"
    assert not (tmp_path / ".agents/skills/research-figure").exists()


def test_mcp_server_tools_and_resources_roundtrip(tmp_path: Path):
    init_resp = handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert init_resp is not None and init_resp["result"]["serverInfo"]["name"] == "research-figure"

    tools_resp = handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert tools_resp is not None
    names = {t["name"] for t in tools_resp["result"]["tools"]}
    assert {
        "rfig_inspect_dataset",
        "rfig_resolve_journal_policy",
        "rfig_audit_artifact",
        "rfig_check_primary_image",
        "rfig_draft_caption",
    } <= names

    res_list = handle_request({"jsonrpc": "2.0", "id": 3, "method": "resources/list"})
    assert res_list is not None
    uris = {r["uri"] for r in res_list["result"]["resources"]}
    assert "rfig://presets" in uris and "rfig://rules/design-and-layout" in uris

    res_read = handle_request(
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "resources/read",
            "params": {"uri": "rfig://rules/design-and-layout"},
        }
    )
    assert res_read is not None and "FigureBoard" in res_read["result"]["contents"][0]["text"]

    cap_resp = handle_request(
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {
                "name": "rfig_draft_caption",
                "arguments": {"contract_path": str(EX / "figure.contract.yaml")},
            },
        }
    )
    assert cap_resp is not None and cap_resp["result"]["isError"] is False
    assert "Fig1" in json.loads(cap_resp["result"]["content"][0]["text"])["caption"]

    raw_img = tmp_path / "img.png"
    Image.new("RGB", (64, 64), "black").save(raw_img)
    img_resp = handle_request(
        {
            "jsonrpc": "2.0",
            "id": 6,
            "method": "tools/call",
            "params": {
                "name": "rfig_check_primary_image",
                "arguments": {
                    "image_path": str(raw_img),
                    "channel_colors": ["#FF0000", "#00FF00"],
                },
            },
        }
    )
    assert img_resp is not None and img_resp["result"]["isError"] is False
    img_payload = json.loads(img_resp["result"]["content"][0]["text"])
    assert len(img_payload["channel_warnings"]) == 1


def test_new_cli_commands_and_submission_proof(tmp_path: Path):
    runner = CliRunner()
    assert runner.invoke(app, ["presets"]).exit_code == 0
    assert "claude" in runner.invoke(app, ["agent", "list"]).stdout
    assert runner.invoke(app, ["inspect-data", str(EX / "metrics.csv")]).exit_code == 0
    assert runner.invoke(app, ["caption", str(EX / "figure.contract.yaml")]).exit_code == 0

    scaff = runner.invoke(
        app,
        ["scaffold", "Fig2", "--journal", "cell", "--width", "single", "--out-dir", str(tmp_path)],
    )
    assert scaff.exit_code == 0
    assert (tmp_path / "plot_fig2.py").is_file()

    render(EX / "figure.contract.yaml", ROOT)
    target = package(EX / "figure.contract.yaml", ROOT)
    assert (target / "audit/accessibility_proof.png").is_file()

    md_out = tmp_path / "audit.md"
    chk = runner.invoke(
        app,
        [
            "check",
            str(EX / "outputs/Fig1/Fig1.pdf"),
            "--contract",
            str(EX / "figure.contract.yaml"),
            "--no-cvd-proof",
            "--strict",
            "--format",
            "md",
            "--out",
            str(md_out),
        ],
    )
    assert chk.exit_code == 0
    assert md_out.is_file() and "TECHNICAL_PASS" in md_out.read_text(encoding="utf-8")

    summary = summarize_dataset(EX / "metrics.csv")
    assert summary["rows"] == 4
    assert save_cvd_proof(EX / "outputs/Fig1/Fig1.png", tmp_path / "cvd.png").is_file()

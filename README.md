# Research Figure (`rfig`)

**Formal scientific figure specification, true-to-size Python multi-panel composer (`FigureBoard`), journal policy engine, standalone geometric/CVD/claim-data auditor (`rfig check`), and zero-dependency local MCP server (`rfig mcp`).**

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Release: v3.0.0](https://img.shields.io/badge/Release-v3.0.0-0072B2.svg)](CHANGELOG.md)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg)](pyproject.toml)

Research Figure runs entirely locally with no telemetry, preserves raw data and primary-image hashes, enforces no-fabrication gates, and never claims publisher endorsement or editorial acceptance.

![Flagship 5-panel Nature double-column showcase (183 x 112 mm)](examples/nature_multipanel/outputs/FigShowcase.png)

*Generated at exact Nature double-column dimensions (`183 × 112 mm`) by [examples/nature_multipanel/build_figure.py](examples/nature_multipanel/build_figure.py) and passed `rfig check --journal nature --strict`. See also its 4-way color-vision deficiency and grayscale proof sheet ([accessibility_proof.png](examples/nature_multipanel/outputs/accessibility_proof.png)).*

---

## Why Research Figure

Most scientific plotting workflows break down between exploratory scripts and submission: figures are drawn at arbitrary sizes and scaled down later, panels are manually dragged in Illustrator (breaking reproducibility), bars hide raw sample distributions, color palettes fail in grayscale or red-green CVD, and AI coding agents lack deterministic guardrails.

Research Figure solves this as a single self-contained specification and Python/CLI/MCP toolkit:

1. **Authoritative Agent Specification** ([SKILL.md](SKILL.md), [AGENTS.md](AGENTS.md), [skills/research-figure/rules/](skills/research-figure/rules/)): One unified `research-figure` Skill with 5 modular on-demand rule documents covering message-first design (*Nature Human Behaviour*, 2026), quantitative plot honesty, colorblind-safe typography, lossless microscopy/structure assembly, and audit/submission.
2. **True-to-Size Python Multi-Panel Composer (`FigureBoard`)**: Every panel is a plain Python function `def panel_a(ax, data)` drawn directly at exact journal physical width (mm), with `GridSpec` or freeform mm slots, automatic bold panel lettering, one-parameter `paper` / `slides` / `poster` scaling, inset axes, factual caption drafting, and lossless microscopy panels (`place_image` with explicit `um_per_px` scale bars and ROI boxes).
3. **Standalone Publication Auditor (`rfig check` / `check_figure`)**: Works on **any** PDF, SVG, PNG, or live Matplotlib/Seaborn `Figure` (even without using `FigureBoard`). Checks off-page text clipping (`INFINITE_RECT`), cross-line label overlap, outline font embedding (Type 3 warning), rasterized-PDF detection, minimum print font size, physical mm dimensions, effective DPI, Machado (2009) deuteranopia/protanopia + grayscale proof sheets, duplicate raster tile screening, and bidirectional claim-vs-data consistency.
4. **Scoped Journal Policy & Evidence Compiler (`rfig render` / `rfig package`)**: Evaluates rules keyed by `(publisher, journal, article_type, submission_phase, artifact_class)`, tracks snapshot freshness, blocks forbidden primary-image edits and disallowed generative AI backends, supports audited CSV/TSV/JSON transformations (`dropna`, `filter`, `log10`, `log2`), renders topological evidence-bound SVG schematics (`rfig schematic`), and builds submission bundles.
5. **Zero-Dependency Local MCP Server (`rfig mcp`)**: Standard stdio JSON-RPC 2.0 server exposing 8 atomic tools and `rfig://` specification resources directly to Claude Code, Codex, Antigravity, Cursor, or OpenCode.

### Scope Boundary

- **Owned by `research-figure`**: Quantitative experimental/statistical plots, multi-panel manuscript figures, lossless microscopy/gel/blot assembly, molecular structure render layouts (PyMOL/ChimeraX outputs + vector overlays), evidence-bound scientific schematics (`SemanticGraph`), and submission preflight/packaging.
- **Out of scope**: General software architecture diagrams, UML, cloud topologies, product flowcharts, or commercial infographics (keep a dedicated engineering diagram skill such as `fireworks-tech-graph` for those).

---

## Repository Structure

| Path | Responsibility |
|---|---|
| [SKILL.md](SKILL.md) | Root Agent Skill entry point (direct symlink compatible with `~/.agents/skills`, `~/.codex/skills`, `~/.claude/skills`) |
| [AGENTS.md](AGENTS.md) | Agent operating workflow, dual-track strategy, non-negotiable integrity red lines, and on-demand rule routing |
| [skills/research-figure/](skills/research-figure/) | Synced public Skill bundle (`SKILL.md` + 5 modular `rules/*.md`) mirrored from packaged wheel resources |
| [src/research_figures/](src/research_figures/) | Modular Python package: `style`, `stats`, `board`, `contracts`, `rules`, `render`, `audit`, `agent`, `mcp_server`, `cli`, and `core` compatibility facade |
| [src/research_figures/resources/](src/research_figures/resources/) | Canonical wheel-bundled profiles, source registry, JSON schema, Skill rules, templates, and self-test fixtures |
| [profiles/](profiles/) & [references/sources.yaml](references/sources.yaml) | Synced journal policy profiles (Nature, Science, Cell, PNAS, IEEE, generic) and dated source registry |
| [examples/nature_multipanel/](examples/nature_multipanel/) | Flagship 5-panel `183 × 112 mm` Nature double-column showcase + strict audit report + CVD proof |
| [examples/basic_contract/](examples/basic_contract/) | End-to-end declarative `FigureContract`, `SemanticGraph`, rendered outputs, and submission bundle |
| [packages/npm/](packages/npm/) | Thin cross-platform npm CLI wrapper (`@yhyb24p/research-figure`) and Linux x64 PyApp native launcher package |
| [tests/](tests/) | Unit and integration suite (`test_core_pipeline.py`, `test_productization.py`, `test_publication_suite.py`) |

---

## Installation

### Python (recommended, Linux / macOS / Windows, Python 3.11+)

```bash
uv tool install research-figure-skills
rfig doctor
rfig self-test
```

From a local clone:

```bash
uv sync --all-groups
uv run rfig doctor
```

### npm (Linux x64 native launcher)

```bash
npm install -g @yhyb24p/research-figure
rfig setup
```

### Mount as an Agent Skill

```bash
# Option A: Direct symlink from a local clone (updates take effect immediately)
ln -s /path/to/research-figure-skills ~/.agents/skills/research-figure
ln -s /path/to/research-figure-skills ~/.codex/skills/research-figure
ln -s /path/to/research-figure-skills ~/.claude/skills/research-figure

# Option B: Copy-based install from the installed wheel (supports codex, claude, antigravity, opencode, generic)
rfig agent detect
rfig agent install --agent claude --project .
rfig agent status --agent claude --project .
```

---

## Quick Start

### 1. Python Multi-Panel Workflow (`FigureBoard`)

Scaffold a journal-sized script and contract, or compose panels directly in Python:

```bash
rfig presets
rfig inspect-data results/metrics.csv
rfig scaffold Fig1 --journal nature --width double --height-mm 112 --source results/metrics.csv
```

```python
from research_figures import (
    FigureBoard,
    annotate_significance,
    inspect,
    plot_kaplan_meier,
    plot_paired_slope,
    plot_strip_bar,
    plot_volcano,
)

board = FigureBoard.from_journal("nature", width="double", height_mm=112.0, medium="paper")
board.add_grid(2, 6, height_ratios=[1.0, 1.05])

ax_a = board.place("a", plot_strip_bar, data=df_a, slot=(0, slice(0, 2)), x="condition", y="activity", error="sd", title="Enzyme activity")
annotate_significance(ax_a, 0, 1, y=2.1, p_value=0.0014, test="Welch t-test")

board.place("b", plot_paired_slope, data=df_b, slot=(0, slice(2, 4)), x="timepoint", y="score", subject="donor", title="Paired donors")
board.place("c", plot_volcano, data=df_c, slot=(0, slice(4, 6)), x="log2fc", y="neglog10p", label_col="gene", title="Differential screen")
board.place("d", plot_kaplan_meier, data=df_d, slot=(1, slice(0, 4)), time="days", event="event", group="arm", title="Cohort survival")
board.place_image("e", "raw/cells.tif", slot=(1, slice(4, 6)), um_per_px=0.25, scale_bar_um=15, roi_px=(120, 46, 48, 48), channel_colors=["#E600E6", "#00C800"], title="Dual-channel ROI")

out = board.export("outputs/Fig1", figure_id="Fig1")
report = inspect(out / "Fig1.pdf", journal="nature", cvd_proof_path=out / "accessibility_proof.png")
print(report["overall"])
```

Switch `medium="slides"` or `medium="poster"` to rescale physical dimensions, typography, and line widths proportionally from the exact same panel code.

### 2. Standalone Audit for Any Matplotlib / Seaborn / PDF Figure

```python
from research_figures import check_figure

# Works on any existing Matplotlib or Seaborn Figure
report = check_figure(fig, journal="nature", out_dir="outputs/Fig1", cvd_proof=True)
```

```bash
# Audit any external PDF/SVG/PNG and write a Markdown report + 4-way CVD proof
rfig check outputs/Fig1/Fig1.pdf --journal nature --cvd-proof --strict --format md --out outputs/Fig1/audit-report.md

# Screen raw microscopy/blot images for non-background tile duplication
rfig check raw/western_blot.png --screen-duplication --cvd-proof
```

### 3. Declarative Contract & Submission Packaging

```bash
rfig validate examples/basic_contract/figure.contract.yaml
rfig render examples/basic_contract/figure.contract.yaml
rfig check examples/basic_contract/outputs/Fig1/Fig1.pdf --contract examples/basic_contract/figure.contract.yaml --cvd-proof --strict
rfig caption examples/basic_contract/figure.contract.yaml
rfig package examples/basic_contract/figure.contract.yaml --submission
```

---

## Journal Presets & Palettes

| Journal | Single (mm) | 1.5-Col (mm) | Double (mm) | Max Height (mm) | Panel Case | Font Floor / Rec | Snapshot Status |
|---|---:|---:|---:|---:|---|---|---|
| Nature | 89 | 120 | 183 | 170 | lowercase (`a, b`) | 5 pt / 7 pt | `VERIFIED` (2026-09-11) |
| Science | 55 | 120 | 175 | 225 | uppercase (`A, B`) | 6 pt / 7 pt | `PROVISIONAL` |
| Cell | 85 | 114 | 174 | 230 | uppercase (`A, B`) | 6 pt / 8 pt | `PROVISIONAL` |
| PNAS | 87 | 114 | 178 | 225 | uppercase (`A, B`) | 6 pt / 8 pt | `PROVISIONAL` |
| IEEE | 88.9 | — | 181.6 | 230 | lowercase (`a, b`) | 6 pt / 8 pt | `PROVISIONAL` |
| Generic | 89 | 120 | 180 | 220 | lowercase (`a, b`) | 6 pt / 7.5 pt | `UNVERIFIED` |

Built-in colorblind-safe palettes: `okabe_ito` (default), `tol_bright`, `tol_muted`; continuous defaults: `viridis`, `cividis`, `RdBu_r`, `PuOr`; fluorescence defaults: `magenta_green`, `cyan_yellow`.

---

## CLI Command Reference

| Command | Purpose |
|---|---|
| `rfig presets [--json]` | Print built-in journal physical dimensions (mm) and colorblind-safe palettes |
| `rfig inspect-data <file> [--json]` | Inspect CSV/TSV/JSON schema, missing counts, sample sizes `n`, and summary stats |
| `rfig scaffold <FigID>` | Generate a true-to-size Python `FigureBoard` script + paired `figure.contract.yaml` |
| `rfig check <artifact>` | Standalone geometric, font, CVD/grayscale, duplication, and claim-data audit (`--strict`, `--format md\|json\|text`) |
| `rfig caption <contract>` | Draft a strictly factual figure caption skeleton from a contract and its source tables |
| `rfig validate` / `render` / `package` | Contract validation, deterministic rendering, and submission bundle assembly |
| `rfig schematic <graph.yaml>` | Render an evidence-bound `SemanticGraph` to layered editable SVG |
| `rfig policy list\|explain\|check\|freshness\|sources` | Query dated journal policy rules, freshness status, and official source registry |
| `rfig agent detect\|list\|install\|status\|uninstall` | Manage bundled Skill installation across `codex`, `claude`, `antigravity`, `opencode`, `generic` |
| `rfig mcp` | Start the local stdio MCP server |
| `rfig doctor` / `self-test` / `setup` | Verify packaged resources, fonts, profile freshness, and end-to-end rendering |

Stable exit codes: `0` success, `2` invalid contract/input, `3` policy/integrity blocked, `4` preflight/audit failure, `5` runtime environment failure, `6` unexpected internal failure.

---

## MCP Server Integration (`rfig mcp`)

Register `rfig mcp` in any MCP-compatible agent client (Claude Code, Codex, Antigravity, Cursor, OpenCode):

```json
{
  "mcpServers": {
    "research-figure": {
      "command": "rfig",
      "args": ["mcp"]
    }
  }
}
```

- **Tools (8)**: `rfig_inspect_dataset`, `rfig_resolve_journal_policy`, `rfig_scaffold_figure`, `rfig_render_contract`, `rfig_audit_artifact`, `rfig_check_primary_image`, `rfig_draft_caption`, `rfig_package_submission`.
- **Resources (6)**: `rfig://presets`, `rfig://rules/design-and-layout`, `rfig://rules/quantitative-plots`, `rfig://rules/color-and-typography`, `rfig://rules/microscopy-and-structure`, `rfig://rules/schematics-and-audit`.

---

## Integrity & Compliance Boundary

- **No fabrication**: Refuses undeclared smoothing/interpolation, silent missing-value drops, bare significance stars without an explicit test & $p$-value, or uncalibrated scale bars (`um_per_px` required).
- **Primary research images**: Raw microscopy, histology, blot, and gel images are treated as read-only evidence (`SHA-256` preserved). Destructive or generative edits (`healing`, `clone`, `content_aware`, `object_removal`, `generative_fill`, `ai_denoising`, `ai_super_resolution`) fail closed with exit code `3`.
- **No false certification**: Automated checks report technical pass/conditional/incomplete status, policy snapshot dates, and verification levels (`VERIFIED` / `PROVISIONAL` / `UNVERIFIED`). Always review current publisher guidelines before manuscript submission.

---

## Development & Verification

See [CONTRIBUTING.md](CONTRIBUTING.md) and [IMPLEMENTATION_REPORT.md](IMPLEMENTATION_REPORT.md) for development commands and release verification evidence.

```bash
uv sync --all-groups
uv run ruff check .
uv run pytest -q
uv run python scripts/check_versions.py
uv run python scripts/check_case_collisions.py
uv run python scripts/sync_skills.py --check
uv run python scripts/sync_licenses.py --check
npm test --workspace @yhyb24p/research-figure
```

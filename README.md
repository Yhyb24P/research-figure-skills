# Research Figure

Formal scientific figure specification, true-to-size Python multi-panel composer (`FigureBoard`), journal policy engine, standalone preflight/CVD auditor (`rfig check`), and local stdio MCP server (`rfig mcp`).

It renders locally, preserves raw data and primary-image hashes, enforces no-fabrication gates, has no telemetry by default, and never claims publisher endorsement or editorial acceptance.

Licensed under [Apache-2.0](LICENSE).

## Core Capabilities

- **Authoritative Agent Specification ([SKILL.md](SKILL.md), [AGENTS.md](AGENTS.md))**: One unified `research-figure` Skill with modular on-demand rules ([skills/research-figure/rules/](skills/research-figure/rules/)) covering message-first design, quantitative plot honesty, colorblind-safe typography, lossless microscopy/structure composition, and audit/submission.
- **Python Multi-Panel Composer (`FigureBoard`)**: Design every panel as a clean Python function at exact target journal physical dimensions (mm), with `GridSpec` or freeform mm slots, automatic bold panel lettering, `paper` / `slides` / `poster` medium scaling, Okabe-Ito & Paul Tol colorblind-safe styling, and lossless microscopy panels (`place_image` with explicit `um_per_px` scale bars and ROI boxes).
- **Standalone Audit Engine (`rfig check` / `check_figure`)**: Audit any PDF, SVG, PNG, or live Matplotlib/Seaborn `Figure` for text clipping, cross-line label overlaps, print-size font floors, exact mm page dimensions, effective DPI, Machado deuteranopia/protanopia + grayscale proof sheets, duplicate raster tile screening, and contract claim-vs-data consistency.
- **Evidence-Constrained Policy Compiler (`rfig render` / `rfig package`)**: Scoped journal profiles (Nature, Science, Cell, PNAS, IEEE, generic), rule freshness tracking, AI capability blocking, topological editable SVG schematics (`rfig schematic`), and submission bundles (`artwork/`, `source-data/`, `manifests/`, `audit/`).
- **Zero-Dependency Local MCP Server (`rfig mcp`)**: Exposes 8 stdio tools (`rfig_inspect_dataset`, `rfig_resolve_journal_policy`, `rfig_scaffold_figure`, `rfig_render_contract`, `rfig_audit_artifact`, `rfig_check_primary_image`, `rfig_draft_caption`, `rfig_package_submission`) plus `rfig://` specification resources.

## Install

Python-native install:

```bash
uv tool install research-figure-skills
rfig doctor
```

Or via npm (Linux x64 native launcher):

```bash
npm install -g @yhyb24p/research-figure
rfig setup
```

## Quick Start

### 1. Python multi-panel workflow (recommended for real papers)

```bash
rfig presets
rfig scaffold Fig1 --journal nature --width double --height-mm 105 --source results/metrics.csv
python plot_fig1.py
rfig check outputs/Fig1/Fig1.pdf --journal nature --cvd-proof
```

Or audit any existing Matplotlib/Seaborn figure directly in Python:

```python
from research_figures import check_figure
report = check_figure(fig, journal="nature", out_dir="outputs/Fig1", cvd_proof=True)
```

### 2. Declarative contract & submission workflow

```bash
rfig inspect-data examples/basic_contract/metrics.csv
rfig validate examples/basic_contract/figure.contract.yaml
rfig render examples/basic_contract/figure.contract.yaml
rfig check examples/basic_contract/outputs/Fig1/Fig1.pdf --contract examples/basic_contract/figure.contract.yaml --cvd-proof --strict
rfig caption examples/basic_contract/figure.contract.yaml
rfig package examples/basic_contract/figure.contract.yaml --submission
```

### 3. Multi-panel Nature showcase

```bash
python examples/nature_multipanel/build_figure.py
rfig check examples/nature_multipanel/outputs/FigShowcase.pdf --journal nature --strict --format md
```

### 4. Install the Agent Skill or register MCP

```bash
# Supports codex, claude, antigravity, opencode, generic
rfig agent detect
rfig agent install --agent codex --project .
rfig agent status --agent codex --project .

# Or start local stdio MCP server in your agent config:
rfig mcp
```

For direct symlink installation (e.g., `~/.agents/skills/research-figure -> <repo>`), the repository root ships [SKILL.md](SKILL.md) and [AGENTS.md](AGENTS.md), while `skills/research-figure/` stays synced with the packaged wheel resource via `scripts/sync_skills.py`.

## Safety Boundary

Research Figure preserves data lineage, requires explicit uncertainty and transformation contracts, blocks forbidden primary-image operations (`healing`, `clone`, `content_aware`, `object_removal`, `generative_fill`, `ai_denoising`, `ai_super_resolution`), and records policy profiles in provenance. Nature main-figure profiles are dated snapshots; Science, Cell, PNAS, and IEEE profiles are provisional. Technical checks never replace scientific, rights, or current-journal-instruction review.

## Development

```bash
uv run ruff check .
uv run pytest -q
uv run python scripts/sync_skills.py --check
uv run python scripts/check_case_collisions.py
```

Exit codes are stable: `0` success, `2` invalid contract/input, `3` policy blocked, `4` artifact preflight failure, `5` runtime environment failure, and `6` unexpected internal failure.

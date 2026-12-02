# Research Figure v3.0.0 Release Report

## Status

Formal `3.0.0` release build verified locally across Python wheel, Linux x64 PyApp native launcher, npm wrapper, multi-agent Skill installation, MCP stdio protocol, and visual audit fixtures.

## Highlights

- **Unified Authoritative Specification**: Root [SKILL.md](SKILL.md) and [AGENTS.md](AGENTS.md) paired with one bundled `research-figure` Skill and 5 modular on-demand rule documents (`skills/research-figure/rules/`), replacing 8 fragmented stub skills and legacy v1 directories.
- **Modular Python Package (`src/research_figures/`)**: Cleanly separated `contracts`, `rules`, `style`, `stats`, `board`, `render`, `audit`, `agent`, `mcp_server`, and `cli` modules with `core.py` compatibility facade.
- **Publication Quality & Standalone Audit**: `FigureBoard` multi-panel composer with Okabe-Ito/Paul Tol palettes, verified `annotate_significance`, paired slopegraph, dot plot, Kaplan-Meier (Greenwood 95% CI), lossless microscopy panels, and `rfig check` / `check_figure` geometric + CVD/grayscale + claim-data auditing.
- **MCP & Multi-Agent Surface**: Zero-dependency stdio MCP server (`rfig mcp`, 8 tools + `rfig://` resources) and recursive multi-agent Skill installer (`codex`, `claude`, `antigravity`, `opencode`, `generic`).
- **Release Parity**: Synchronized `3.0.0` version across `release.toml`, `pyproject.toml`, `package.json`, npm workspaces, `_version.py`, `CITATION.cff`, and GitHub Actions workflows.

## Scientific and Policy Limitations

Nature main-figure profiles are dated verified snapshots (`2026-09-11`); Science, Cell, PNAS, and IEEE snapshots remain provisional. Technical preflight never certifies scientific validity, asset rights, or editorial acceptance; verify current target-journal instructions prior to upload.

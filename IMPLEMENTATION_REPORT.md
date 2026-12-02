# Research Figure v3.0.0 Release Report

## Status

Formal `3.0.0` release verified locally and on GitHub Actions across Linux, macOS, and Windows (Python 3.11 & 3.12), Linux x64 PyApp native launcher, npm wrapper external smoke, multi-agent Skill installation, MCP stdio protocol, and visual audit fixtures.

## Verified CI & Release Dry-Run Evidence

| Workflow | Ref | Status | Run |
|---|---|---|---|
| `ci` (quality, multi-OS wheel smoke, npm Linux launcher) | `main` (`f8dc46a`) | PASS | [Run 46822532824](https://github.com/Yhyb24P/research-figure-skills/actions/runs/46822532824) |
| `ci` (quality, multi-OS wheel smoke, npm Linux launcher) | `v3.0.0` | PASS | [Run 46822533122](https://github.com/Yhyb24P/research-figure-skills/actions/runs/46822533122) |
| `release-dry-run` (wheel, PyApp native, npm tarballs, external smoke, SBOM, provenance attestation) | `v3.0.0` | PASS | [Run 46822533070](https://github.com/Yhyb24P/research-figure-skills/actions/runs/46822533070) |

## Architecture & Highlights

- **Unified Authoritative Specification**: Root [SKILL.md](SKILL.md) and [AGENTS.md](AGENTS.md) paired with one bundled `research-figure` Skill and 5 modular on-demand rule documents (`skills/research-figure/rules/`), replacing 8 fragmented stub skills and legacy v1 directories.
- **Modular Python Package (`src/research_figures/`)**: Separated into `contracts`, `rules`, `style`, `stats`, `board`, `render`, `audit`, `agent`, `mcp_server`, and `cli` modules with `core.py` compatibility facade.
- **Publication Quality & Standalone Audit**: `FigureBoard` multi-panel composer with Okabe-Ito/Paul Tol palettes, verified `annotate_significance`, paired slopegraph, dot plot, Kaplan-Meier (Greenwood 95% CI), lossless microscopy panels, and `rfig check` / `check_figure` geometric + CVD/grayscale + claim-data auditing.
- **MCP & Multi-Agent Surface**: Zero-dependency stdio MCP server (`rfig mcp`, 8 tools + 6 `rfig://` resources) and recursive multi-agent Skill installer (`codex`, `claude`, `antigravity`, `opencode`, `generic`).
- **Release Parity**: Synchronized `3.0.0` version across `release.toml`, `pyproject.toml`, `package.json`, npm workspaces, `_version.py`, `CITATION.cff`, `uv.lock`, Linux x64 launcher manifest, and GitHub Actions workflows.

## Scientific and Policy Limitations

Nature main-figure profiles are dated verified snapshots (`2026-09-11`); Science, Cell, PNAS, and IEEE snapshots remain provisional. Technical preflight never certifies scientific validity, asset rights, or editorial acceptance; verify current target-journal instructions prior to upload.

# Changelog

## 3.0.0 (2026-12-02)

### Breaking Changes

- Removed legacy v1 non-runtime directories (`nature-figure/`, `figure-preflight/`, `scientific-schematic/`, `shared/`) and legacy v1 schemas/tests.
- Consolidated 8 fragmented 5-line stub skills into one authoritative `research-figure` Skill (`SKILL.md`, `AGENTS.md`, and 5 modular on-demand rule documents under `skills/research-figure/rules/`).

### Added

- **Python Multi-Panel Composer (`FigureBoard`)**: True-to-size physical-mm figure board with `GridSpec` / freeform mm slots, automatic bold panel lettering, `paper` / `slides` / `poster` scaling, inset axes (`place_inset`), factual caption drafting (`draft_caption`), and lossless microscopy panels (`place_image` with explicit `um_per_px` scale bars and ROI boxes).
- **Publication Style & Statistical Helpers**: Curated colorblind-safe palettes (Okabe-Ito, Paul Tol, `viridis`, `cividis`, `RdBu_r`, magenta/green & cyan/yellow fluorescence), journal dimension presets (Nature, Science, Cell, PNAS, IEEE, generic), `plot_strip_bar`, `plot_raincloud_box`, `plot_paired_slope`, `plot_line_ci`, `plot_volcano` (auto-staggered labels), `plot_dotplot`, `plot_kaplan_meier` (pure-NumPy Greenwood 95% CI), `plot_ecdf_compare`, `plot_heatmap_annotated`, and verified `annotate_significance`.
- **Standalone Audit Engine (`rfig check` / `check_figure`)**: PyMuPDF off-page text clipping detection (`INFINITE_RECT`), cross-line label overlap detection, Type 3 bitmap font and rasterized-PDF warnings, Machado (2009) deuteranopia/protanopia + grayscale proof sheets, duplicate raster tile screening, bidirectional claim-vs-data verification, `--strict` mode, and Markdown audit reports.
- **Zero-Dependency Local MCP Server (`rfig mcp`)**: 8 stdio tools (`rfig_inspect_dataset`, `rfig_resolve_journal_policy`, `rfig_scaffold_figure`, `rfig_render_contract`, `rfig_audit_artifact`, `rfig_check_primary_image`, `rfig_draft_caption`, `rfig_package_submission`) plus `rfig://` specification resources.
- **Data & CLI Upgrades**: CSV/TSV/JSON ingestion, audited declared transformations (`dropna`, `filter`, `log10`, `log2`), `rfig presets`, `rfig scaffold`, `rfig inspect-data`, `rfig caption`, and multi-agent recursive Skill installation (`codex`, `claude`, `antigravity`, `opencode`, `generic`).
- **Flagship Showcase**: Added `examples/nature_multipanel/` demonstrating a strict-audit-passing 5-panel 183×112 mm Nature double-column figure.

### Fixed

- Fixed `rc_context` ordering in contract rendering so exact print typography and `layout="constrained"` apply cleanly without clipping axis labels.
- Fixed journal rule evaluation for `eq`, `require`, `manual`, and `forbid` operators across Cell, Science, PNAS, IEEE, and generic profiles.
- Upgraded SVG schematic rendering to topological layered layout via `networkx`.

## 2.1.0-rc.1

- Installed package resources, `doctor`, `self-test`, and initial Codex Skill installation.
- Wheel clean-install and npm wrapper smoke paths.

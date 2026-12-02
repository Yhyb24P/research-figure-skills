# 更新日志

## 3.0.0（2026-12-02）

### 破坏性变更

- 移除旧版 v1 非运行时目录（`nature-figure/`、`figure-preflight/`、`scientific-schematic/`、`shared/`）及遗留 v1 Schema 与旧测试。
- 将原有 8 个 5 行碎片化空壳 Skill 合并为单一权威 `research-figure` Skill（根目录 `SKILL.md`、`AGENTS.md` 及 `skills/research-figure/rules/` 下 5 份按需规则）。

### 新增功能

- **Python 多面板拼版引擎（`FigureBoard`）**：按期刊精确物理尺寸（mm）构建多面板图，支持 `GridSpec` 与自由 mm 槽位、自动加粗面板字母、`paper` / `slides` / `poster` 等比缩放、内嵌子图（`place_inset`）、事实性图注起草（`draft_caption`）以及无损显微面板（`place_image`，显式 `um_per_px` 标定比例尺与 ROI 框）。
- **出版级样式与统计绘图辅助**：内置色盲安全调色板（Okabe-Ito、Paul Tol、`viridis`、`cividis`、`RdBu_r`、荧光紫红/绿与青/黄）、6 大期刊预设（Nature、Science、Cell、PNAS、IEEE、generic），以及 `plot_strip_bar`、`plot_raincloud_box`、`plot_paired_slope`、`plot_line_ci`、`plot_volcano`（自动错位防重叠标注）、`plot_dotplot`、`plot_kaplan_meier`（纯 NumPy Greenwood 95% CI）、`plot_ecdf_compare`、`plot_heatmap_annotated` 与强制精确 $p$ 值的 `annotate_significance`。
- **独立审计引擎（`rfig check` / `check_figure`）**：支持 PyMuPDF 页面外文字裁切检测（`INFINITE_RECT`）、跨行文本重叠检测、Type 3 点阵字体与假矢量栅格 PDF 预警、Machado (2009) 红绿色盲 + 灰度四联证明图、非背景重复区块筛查、双向主张-数据核对、`--strict` 模式与 Markdown 审计报告。
- **零外部依赖本地 MCP 服务（`rfig mcp`）**：暴露 8 个原子工具与 6 份 `rfig://` 规范资源。
- **数据与 CLI 升级**：支持 CSV/TSV/JSON 数据源与可审计显式变换（`dropna`、`filter`、`log10`、`log2`），新增 `rfig presets`、`rfig scaffold`、`rfig inspect-data`、`rfig caption`，并扩展多 Agent 递归 Skill 安装器（`codex`、`claude`、`antigravity`、`opencode`、`generic`）。
- **旗舰示例**：新增 `examples/nature_multipanel/`（通过 `--strict` 审计的 183×112 mm 5 面板 Nature 双栏综合图）。

### 问题修复

- 修复契约渲染中 `rc_context` 晚于 `plt.subplots` 生效导致的字号失衡与坐标轴标签裁切问题。
- 修复期刊策略规则求值器缺失 `eq`、`require`、`manual`、`forbid` 运算符导致 Cell、Science、PNAS、IEEE 与 generic 误报失败的缺陷。
- 升级 SVG 示意图渲染为基于 `networkx` 的拓扑分层布局。

## 2.1.0-rc.1

- 完成 wheel 内置资源打包、`doctor`、`self-test` 与初始 Codex Skill 安装器。
- 打通 wheel 干净安装与 npm 包装器冒烟路径。

# Research Figure（`rfig`）

**简体中文** | [English](README.en.md)

**面向学术论文与科研展示的正式绘图规范、精确印刷尺寸（mm）Python 多面板拼版引擎（`FigureBoard`）、期刊策略引擎、独立预检与色盲审计工具（`rfig check`），以及零外部依赖的本地 MCP 服务（`rfig mcp`）。**

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Release: v3.0.0](https://img.shields.io/badge/Release-v3.0.0-0072B2.svg)](CHANGELOG.md)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg)](pyproject.toml)

全流程本地运行、默认零遥测、保留原始数据与原始研究图像哈希、强制执行防编造门禁，且绝不宣称“期刊认证”或“保证录用”。

![Nature 双栏 5 面板旗舰示例（183 x 112 mm）](examples/nature_multipanel/outputs/FigShowcase.png)

*上图由 [examples/nature_multipanel/build_figure.py](examples/nature_multipanel/build_figure.py) 按 Nature 双栏精确物理尺寸（`183 × 112 mm`）一次脚本生成，并通过 `rfig check --journal nature --strict` 全部核查；配套四联色盲与灰度校验图见 [accessibility_proof.png](examples/nature_multipanel/outputs/accessibility_proof.png)。*

---

## 为什么做 Research Figure

科研绘图从分析脚本到论文投稿之间常见五个断点：先按默认大图画完再缩小导致字号与线宽失真、子图导出后再进 Illustrator 手动拖拽拼装破坏可复现性、柱状图掩盖个体样本分布、配色在红绿色盲或黑白打印下无法区分、以及 AI Agent 缺乏可执行的约束与审图闭环。

Research Figure 将这些环节收拢为一套自包含的正式规范与 Python / CLI / MCP 工具链：

1. **单一权威 Agent 规范**（[SKILL.md](SKILL.md)、[AGENTS.md](AGENTS.md)、[skills/research-figure/rules/](skills/research-figure/rules/)）：统一 `research-figure` 技能与 5 份按需加载的领域规则，覆盖五秒核心主张设计（*Nature Human Behaviour*, 2026）、定量统计诚信、色盲安全配色与印刷字号、显微/结构无损拼版，以及审计与投稿打包。
2. **真毫米尺寸 Python 多面板拼版（`FigureBoard`）**：每个子图写成独立 Python 函数 `def panel_a(ax, data)`，从画布创建起即按目标期刊物理宽度（mm）渲染；支持 `GridSpec` 与自由 mm 槽位、自动加粗面板字母、一键切换 `paper` / `slides` / `poster` 等比缩放、内嵌放大子图（`place_inset`）、事实性图注起草（`draft_caption`），以及无损显微面板（`place_image`，强制显式 `um_per_px` 标定比例尺与 ROI 框）。
3. **独立出版审计引擎（`rfig check` / `check_figure`）**：可脱离自家渲染器，直接审计**任意**外部 Matplotlib/Seaborn 图表或 PDF/SVG/PNG。覆盖页面外裁切文字检测（PyMuPDF `INFINITE_RECT`）、跨行标签重叠检测、轮廓字体嵌入（Type 3 点阵字体警告）、假矢量栅格 PDF 识别、印刷字号下限、精确 mm 尺寸、真实有效 DPI、Machado (2009) 红绿色盲 + 灰度四联校验图、显微非背景重复区块筛查，以及双向主张-数据一致性核对。
4. **期刊策略与证据契约编译器（`rfig render` / `rfig package`）**：按 `(publisher, journal, article_type, submission_phase, artifact_class)` 路由规则并跟踪快照时效，阻断禁止的原始图像修图与生成式 AI 能力；支持 CSV/TSV/JSON 与显式可审计预处理变换（`dropna`、`filter`、`log10`、`log2`）；内置拓扑分层证据绑定 SVG 示意图（`rfig schematic`）与投稿打包目录生成。
5. **零外部依赖本地 MCP 服务（`rfig mcp`）**：基于标准库实现 stdio JSON-RPC 2.0 MCP 服务，向 Claude Code、Codex、Antigravity、Cursor、OpenCode 直接提供 8 个原子工具与 6 份 `rfig://` 规范资源。

### 职责边界

- **本技能专管**：定量统计与实验数据图、多面板期刊论文图、显微/凝胶/免疫印迹原始图无损拼版、分子/蛋白结构外源渲染图整合（PyMOL/ChimeraX 导出 + 矢量注释）、证据绑定科研机制示意图（`SemanticGraph`），以及投稿预检与溯源打包。
- **不在本技能范围**：通用软件架构图、UML、云基础设施拓扑、产品流程图与商业信息图（建议交由专门的工程绘图技能如 `fireworks-tech-graph` 处理）。

---

## 仓库结构

| 路径 | 职责 |
|---|---|
| [SKILL.md](SKILL.md) | 根目录 Agent Skill 入口（可直接软链挂载至 `~/.agents/skills`、`~/.codex/skills`、`~/.claude/skills`） |
| [AGENTS.md](AGENTS.md) | Agent 工作顺序、双轨构建策略、不可突破的数据诚信红线与按需规则路由 |
| [skills/research-figure/](skills/research-figure/) | 与 wheel 内置资源同步的公开 Skill 目录（`SKILL.md` + 5 份模块化 `rules/*.md`） |
| [src/research_figures/](src/research_figures/) | 模块化 Python 包：`style`、`stats`、`board`、`contracts`、`rules`、`render`、`audit`、`agent`、`mcp_server`、`cli` 及 `core` 兼容层 |
| [src/research_figures/resources/](src/research_figures/resources/) | 单一真相源（随 wheel 打包）：期刊配置、官方来源表、JSON Schema、Skill 规则、项目模板与自检样例 |
| [profiles/](profiles/) 与 [references/sources.yaml](references/sources.yaml) | 同步镜像的期刊策略配置（Nature、Science、Cell、PNAS、IEEE、generic）与带日期的来源登记表 |
| [examples/nature_multipanel/](examples/nature_multipanel/) | 183×112 mm Nature 双栏 5 面板旗舰示例、严格审计报告与色盲校验图 |
| [examples/basic_contract/](examples/basic_contract/) | 声明式 `FigureContract`、`SemanticGraph`、渲染产物与投稿打包完整示例 |
| [packages/npm/](packages/npm/) | 跨平台薄包装 npm CLI（`@yhyb24p/research-figure`）与 Linux x64 PyApp 原生启动器包 |
| [tests/](tests/) | 单元与集成测试套件（`test_core_pipeline.py`、`test_productization.py`、`test_publication_suite.py`） |

---

## 安装方式

### Python 安装（推荐，支持 Linux / macOS / Windows，Python 3.11+）

```bash
uv tool install research-figure-skills
rfig doctor
rfig self-test
```

从本地克隆运行：

```bash
uv sync --all-groups
uv run rfig doctor
```

### npm 安装（Linux x64 原生启动器）

```bash
npm install -g @yhyb24p/research-figure
rfig setup
```

### 挂载为 Agent Skill

```bash
# 方式 A：直接软链本地仓库（推荐，仓内规范更新即时生效）
ln -s /path/to/research-figure-skills ~/.agents/skills/research-figure
ln -s /path/to/research-figure-skills ~/.codex/skills/research-figure
ln -s /path/to/research-figure-skills ~/.claude/skills/research-figure

# 方式 B：从已安装的 wheel 复制安装（支持 codex / claude / antigravity / opencode / generic）
rfig agent detect
rfig agent install --agent claude --project .
rfig agent status --agent claude --project .
```

---

## 快速上手

### 1. Python 多面板工作流（`FigureBoard`，真实论文主推）

先查期刊预设与数据表结构，再生成脚手架或直接编写子图函数：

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

将 `medium="paper"` 改为 `"slides"` 或 `"poster"`，即可在零修改子图代码的前提下等比缩放画布、字号与线宽。

### 2. 独立审计任意 Matplotlib / Seaborn / PDF 图表

```python
from research_figures import check_figure

# 适用于任意外部 Matplotlib 或 Seaborn Figure
report = check_figure(fig, journal="nature", out_dir="outputs/Fig1", cvd_proof=True)
```

```bash
# 审计任意 PDF/SVG/PNG，输出 Markdown 报告与四联色盲校验图
rfig check outputs/Fig1/Fig1.pdf --journal nature --cvd-proof --strict --format md --out outputs/Fig1/audit-report.md

# 筛查原始显微/免疫印迹图像的非背景区块重复
rfig check raw/western_blot.png --screen-duplication --cvd-proof
```

### 3. 声明式契约编译与投稿打包

```bash
rfig validate examples/basic_contract/figure.contract.yaml
rfig render examples/basic_contract/figure.contract.yaml
rfig check examples/basic_contract/outputs/Fig1/Fig1.pdf --contract examples/basic_contract/figure.contract.yaml --cvd-proof --strict
rfig caption examples/basic_contract/figure.contract.yaml
rfig package examples/basic_contract/figure.contract.yaml --submission
```

---

## 内置期刊预设与色盲安全调色板

| 期刊 | 单栏 (mm) | 1.5 栏 (mm) | 双栏 (mm) | 最大高度 (mm) | Panel 字母 | 最小 / 推荐字号 | 快照状态 |
|---|---:|---:|---:|---:|---|---|---|
| Nature | 89 | 120 | 183 | 170 | 小写 (`a, b`) | 5 pt / 7 pt | `VERIFIED` (2026-09-11) |
| Science | 55 | 120 | 175 | 225 | 大写 (`A, B`) | 6 pt / 7 pt | `PROVISIONAL` |
| Cell | 85 | 114 | 174 | 230 | 大写 (`A, B`) | 6 pt / 8 pt | `PROVISIONAL` |
| PNAS | 87 | 114 | 178 | 225 | 大写 (`A, B`) | 6 pt / 8 pt | `PROVISIONAL` |
| IEEE | 88.9 | — | 181.6 | 230 | 小写 (`a, b`) | 6 pt / 8 pt | `PROVISIONAL` |
| Generic | 89 | 120 | 180 | 220 | 小写 (`a, b`) | 6 pt / 7.5 pt | `UNVERIFIED` |

内置色盲友好调色板：定性 `okabe_ito`（默认）、`tol_bright`、`tol_muted`；连续 `viridis`、`cividis`、`RdBu_r`、`PuOr`；荧光双通道 `magenta_green`、`cyan_yellow`。

---

## CLI 命令速查

| 命令 | 说明 |
|---|---|
| `rfig presets [--json]` | 列出内置期刊物理尺寸（mm）与色盲安全调色板 |
| `rfig inspect-data <文件> [--json]` | 检查 CSV/TSV/JSON 列结构、缺失值、样本量 `n` 与统计摘要 |
| `rfig scaffold <FigID>` | 生成精确期刊尺寸的 `FigureBoard` Python 脚本与配套契约 |
| `rfig check <产物>` | 独立审计 PDF/SVG/栅格图（支持 `--strict`、`--cvd-proof`、`--screen-duplication`、`--format md\|json\|text`） |
| `rfig caption <契约>` | 基于契约与真实源数据生成事实性图注骨架 |
| `rfig validate` / `render` / `package` | 契约校验、确定性渲染与投稿级交付目录打包 |
| `rfig schematic <graph.yaml>` | 将证据绑定 `SemanticGraph` 渲染为拓扑分层可编辑 SVG |
| `rfig policy list\|explain\|check\|freshness\|sources` | 查询期刊策略规则、验证状态、时效与官方来源表 |
| `rfig agent detect\|list\|install\|status\|uninstall` | 管理多 Agent 技能安装（`codex`、`claude`、`antigravity`、`opencode`、`generic`） |
| `rfig mcp` | 启动本地 stdio MCP 服务 |
| `rfig doctor` / `self-test` / `setup` | 诊断内置资源、字体、策略时效并运行端到端自检 |

稳定退出码：`0` 成功，`2` 契约或输入无效，`3` 策略或图像完整性阻断，`4` 预检/审计失败，`5` 运行环境异常，`6` 未预期内部错误。

---

## MCP 服务接入（`rfig mcp`）

在支持 MCP 的客户端（Claude Code、Codex、Antigravity、Cursor、OpenCode）中配置：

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

- **8 个原子工具**：`rfig_inspect_dataset`、`rfig_resolve_journal_policy`、`rfig_scaffold_figure`、`rfig_render_contract`、`rfig_audit_artifact`、`rfig_check_primary_image`、`rfig_draft_caption`、`rfig_package_submission`。
- **6 份规范资源**：`rfig://presets`、`rfig://rules/design-and-layout`、`rfig://rules/quantitative-plots`、`rfig://rules/color-and-typography`、`rfig://rules/microscopy-and-structure`、`rfig://rules/schematics-and-audit`。

---

## 数据诚信与合规边界

- **拒绝编造**：未声明的平滑/插值、静默丢弃缺失值、无统计检验名与精确 $p$ 值的裸显著性星号、无 `um_per_px` 标定的比例尺均直接报错拦截。
- **原始研究图像保护**：显微、切片、免疫印迹与凝胶原始图只读保存 `SHA-256`，对 `healing`、`clone`、`content_aware`、`object_removal`、`generative_fill`、`ai_denoising`、`ai_super_resolution` 强制阻断（退出码 `3`）。
- **不做虚假认证**：自动化检查只报告技术状态（`TECHNICAL_PASS` / `CONDITIONAL` / `INCOMPLETE`）、策略快照日期与验证级别（`VERIFIED` / `PROVISIONAL` / `UNVERIFIED`），投稿前仍需对照目标期刊最新作者指南做人工复核。

---

## 开发与校验

详见 [CONTRIBUTING.md](CONTRIBUTING.md) 与 [IMPLEMENTATION_REPORT.md](IMPLEMENTATION_REPORT.md)。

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

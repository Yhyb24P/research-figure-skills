# Research Figure v3.0.0 发布与验证报告

## 当前状态

正式版本 `3.0.0` 已在本地与 GitHub Actions 完成全链路验证，覆盖 Linux / macOS / Windows（Python 3.11 与 3.12）wheel 干净安装、Linux x64 PyApp 原生启动器、npm 包装器外部烟测、多 Agent Skill 安装、本地 stdio MCP 协议与实图视觉复查。

## 远端 CI 与 Release Dry-Run 验证证据

| 工作流 | 引用 | 结果 | 运行记录 |
|---|---|---|---|
| `ci`（质量门禁、多平台 wheel 烟测、npm Linux 启动器） | `main` (`f8dc46a`) | PASS | [Run 46822532824](https://github.com/Yhyb24P/research-figure-skills/actions/runs/46822532824) |
| `ci`（质量门禁、多平台 wheel 烟测、npm Linux 启动器） | `v3.0.0` | PASS | [Run 46822533122](https://github.com/Yhyb24P/research-figure-skills/actions/runs/46822533122) |
| `release-dry-run`（wheel、PyApp 原生包、npm 压缩包、外部安装烟测、SBOM 与 provenance 证明） | `v3.0.0` | PASS | [Run 46822533070](https://github.com/Yhyb24P/research-figure-skills/actions/runs/46822533070) |

## 核心架构与交付内容

- **单一权威规范**：根目录 [SKILL.md](SKILL.md) 与 [AGENTS.md](AGENTS.md) 配合内置单一 `research-figure` Skill 及 5 份模块化按需规则（`skills/research-figure/rules/`），替代原先 8 个碎片化空壳 Skill 与旧版遗留目录。
- **模块化 Python 包（`src/research_figures/`）**：清晰拆分为 `contracts`、`rules`、`style`、`stats`、`board`、`render`、`audit`、`agent`、`mcp_server`、`cli`，保留 `core.py` 向后兼容导出。
- **出版级绘制与独立审计**：`FigureBoard` 多面板拼版（Okabe-Ito / Paul Tol 色盲安全调色板、精确 $p$ 值括号 `annotate_significance`、配对斜率图、气泡点图、Kaplan-Meier 生存曲线与 Greenwood 95% CI、无损显微比例尺/ROI 面板）及 `rfig check` / `check_figure` 独立几何、色盲/灰度与主张-数据审计。
- **MCP 与多 Agent 能力**：零外部依赖 stdio MCP 服务（`rfig mcp`，8 工具 + 6 份 `rfig://` 规范资源）与支持 `codex` / `claude` / `antigravity` / `opencode` / `generic` 的递归 Skill 安装器。
- **版本一致性**：`3.0.0` 已同步至 `release.toml`、`pyproject.toml`、`package.json`、npm workspaces、`_version.py`、`CITATION.cff`、`uv.lock`、Linux x64 启动器清单及 GitHub Actions 工作流。

## 科学性与策略边界说明

Nature 主图策略为带日期的已核验快照（`2026-09-11`）；Science、Cell、PNAS 与 IEEE 快照当前为 `PROVISIONAL` 状态。技术预检不代表科学正确性、素材版权合规或期刊编辑部录用保证，投稿前仍须对照目标期刊最新说明人工复核。

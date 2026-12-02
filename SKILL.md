---
name: research-figure
description: Formal publication-grade scientific figure specification, Python multi-panel composer (FigureBoard), journal policy engine, CVD/geometry/claim-data auditor, and MCP toolkit. Use when designing, scripting, revising, auditing, or packaging scientific plots, multi-panel manuscript figures, microscopy panels, molecular structure layouts, or evidence-bound schematics.
---

# Research Figure Skill

正式、自包含的科研绘图规范、期刊策略真相源、Python 多面板拼版引擎（`FigureBoard`）与独立预检审计工具（`rfig`）。

## 执行入口

1. **先核数据与期刊**：运行 `rfig presets` / `rfig policy list`，或通过 MCP `rfig_inspect_dataset` / `rfig_resolve_journal_policy` 获取真实字段、样本量 $n$ 与目标期刊物理栏宽（mm）。
2. **遵循工作规范**：读取 [AGENTS.md](AGENTS.md) 掌握双轨构建流程（Python `FigureBoard` 主轨 vs. YAML 契约快轨）、数据诚信红线、与通用工程图技能的职责边界及交付要求。
3. **按任务加载规则**：从 [skills/research-figure/rules/](skills/research-figure/rules/) 仅按需读取对应领域文档，不一次性加载无关规则。
4. **强制审计与实图复查**：出图后运行 `rfig check <figure.pdf> --journal <journal> --cvd-proof`（或 Python `check_figure(fig)`），并实际查看产物 PNG 与 `*_accessibility_proof.png` 确认无裁切、无重叠且色盲/灰度可读。

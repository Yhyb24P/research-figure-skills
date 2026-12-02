# 证据绑定示意图、独立审计（`rfig check`）、MCP 与投稿打包

## 1. 证据绑定科研示意图（`SemanticGraph`）
用于论文中的**机制通路图、实验流程与方法架构图**：
- 每个 `semantic: true` 的节点与有向边都必须声明 `evidence`（`source` + `locator`，如论文小节、代码路径或实验编号）。
- **排版期间严禁增删语义节点或捏造因果箭头**；由 `rfig schematic semantic-graph.yaml` 确定性生成可编辑 SVG（基于拓扑分层布局与 Okabe-Ito 分类描边）。
- 若需绘制与科学证据无关的通用工程架构/UML/云拓扑图，请路由至通用技术图技能，不要混用 `SemanticGraph`。

## 2. 独立审计与视觉自检闭环（借鉴 `mint.check`）
所有科研图——无论用 `FigureBoard`、YAML 契约，还是独立 Matplotlib/Seaborn/R 脚本生成——在交付前都必须过审：

### CLI 审计与数据工具
```bash
# 画图前先核查原始表结构、缺失值、样本量与统计摘要（支持 CSV/TSV/JSON）
rfig inspect-data data/metrics.csv

# 独立审计任意 PDF/SVG/PNG（支持 --strict 将 WARN 也视为失败，支持 Markdown 报告输出）
rfig check outputs/Fig1/Fig1.pdf --journal nature --cvd-proof --strict --format md --out outputs/Fig1/audit-report.md

# 绑定契约核查主张-数据一致性并起草事实性图注骨架
rfig check outputs/Fig1/Fig1.pdf --contract figure.contract.yaml --cvd-proof
rfig caption figure.contract.yaml
```

### Python 内联审计（适用于任意 Matplotlib/Seaborn `Figure`）
```python
from research_figures import check_figure
report = check_figure(fig, journal="nature", out_dir="outputs/Fig1", cvd_proof=True)
```

### 确定性审计覆盖项
1. **PDF 几何与排版**：单页检查、嵌入字体、印刷最小字号分级（低于期刊底线 `FAIL`）、**文本越界裁切检测**（捕获被挤出画布的坐标轴/图例文字）、**跨行文本重叠检测**、与期刊物理 mm 尺寸核对。
2. **SVG 完整性**：XML 可解析、存在可编辑 `<text>`、无 `http(s)://` 外链资源、无 `NaN`/`inf` 坐标。
3. **栅格与成像安全**：最终印刷尺寸下的真实有效 DPI、RGB/RGBA 色彩模式、可选非背景重复区块筛查（`--screen-duplication`）。
4. **色盲与灰度证明**：生成 `*_accessibility_proof.png` 四联图（原图 / 绿色盲 Deuteranopia / 红色盲 Protanopia / 灰度），并定量筛查红绿混淆。
5. **主张-数据核对**：绑定 `FigureContract` 时自动核算各组样本量 `n`、均值与标准差，拦截柱状图未声明不确定度，并核对 `claim.statement` 的方向性及 `n=` 声明。

> **视觉自检强制步骤**：运行 `rfig check --cvd-proof` 后，**必须实际查看渲染出的 PNG 与 `accessibility_proof.png`**，确认无视觉拥挤、图例不遮挡数据、色盲/灰度下分组仍清晰可辨；发现问题立刻修改代码重出并复检。

## 3. MCP 工具与规范资源闭环（`rfig mcp`）
本地 stdio MCP 服务（零外部依赖）暴露 **8 个原子工具**与 **`rfig://` 规范资源**：
- `rfig_inspect_dataset`：读 CSV/TSV/JSON 结构与统计摘要（画图前必调）
- `rfig_resolve_journal_policy`：查目标期刊物理尺寸、字号与 AI 策略
- `rfig_scaffold_figure`：生成 `FigureBoard` Python 脚本与配套契约
- `rfig_render_contract`：校验 + 策略门控 + 渲染 + 自动预检与 CVD 证明
- `rfig_audit_artifact`：独立审计任意 PDF/SVG/PNG（含越界裁切、跨行重叠、Type3 字体、栅格化检测与 CVD 筛查）
- `rfig_check_primary_image`：原始显微/印迹图只读哈希、操作门禁、区块重复筛查与通道伪彩校验
- `rfig_draft_caption`：基于契约与真实源数据起草事实性图注骨架
- `rfig_package_submission`：生成投稿级交付目录
- MCP Resources：`rfig://presets`、`rfig://rules/design-and-layout`、`rfig://rules/quantitative-plots`、`rfig://rules/color-and-typography`、`rfig://rules/microscopy-and-structure`、`rfig://rules/schematics-and-audit`

## 4. 投稿打包与合规表述边界
运行 `rfig package figure.contract.yaml --submission`（或 `rfig submit Fig1`）输出：
`artwork/`（PDF/SVG/PNG）、`source-data/`（原始 CSV）、`manifests/`（`provenance.yaml`、`data-lineage.yaml`、`ai-usage.yaml`、`asset-manifest.yaml`）、`audit/`（`preflight.json` + `accessibility_proof.png`）。

**交付表述纪律**：
- 只陈述“技术预检状态（`TECHNICAL_PASS` / `CONDITIONAL`）”、“策略快照日期与验证级别（`VERIFIED` / `PROVISIONAL`）”及“仍需人工核查项”。
- **绝不输出**“已获期刊认证”、“完全符合 Nature/Cell/Science 要求”或“保证录用”。

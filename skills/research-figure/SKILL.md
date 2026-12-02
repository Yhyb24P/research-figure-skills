---
name: research-figure
description: Formal publication-grade scientific figure specification, Python multi-panel composer (FigureBoard), journal policy engine, CVD/geometry/claim-data auditor, and MCP toolkit. Use when designing, scripting, revising, auditing, or packaging scientific plots, multi-panel manuscript figures, microscopy panels, molecular structure layouts, or evidence-bound schematics.
---

# Research Figure — 科研绘图正式规范与工具

面向学术论文、基金申请、学术海报与汇报的**单一权威科研绘图规范与确定性工具链**。统一替代碎片化的绘图/审图/配色提示词，并与通用工程架构图技能（如 `diagram-design`、`fireworks-tech-graph`）明确分工：

- **本技能负责**：定量统计/实验数据图、多面板期刊论文图、原始显微/电泳/成像无损拼版、蛋白/分子结构外源渲染拼版、以及**证据绑定**的科研机制/方法示意图与投稿预检打包。
- **不负责**：通用软件架构图、UML、云拓扑、产品流程图、商业信息图（交由工程图技能处理）。

## 标准工作流（先核事实，再真尺寸绘图，最后实图审计）

1. **先读数据与期刊约束，绝不凭空猜数**：
   - 运行 `rfig presets` / `rfig policy list`，或通过 MCP 调用 `rfig_inspect_dataset` 与 `rfig_resolve_journal_policy`，拿到真实列名、缺失值、样本量 $n$ 与目标期刊物理栏宽（mm）。
2. **先定唯一核心主张（Message-First）**：
   - 明确整图 5 秒内要传达的单一科学结论；如果文字或附表更清晰，不要硬画图。
3. **选轨道并在最终印刷物理尺寸（mm）下直接构建**：
   - **主轨（Python 多面板，推荐，借鉴 Fignimble）**：用 `rfig scaffold Fig1 --journal nature --width double --height-mm 110` 生成脚手架，每个 panel 写为独立 Python 函数 `def panel_a(ax, data)`，由 `FigureBoard` 统一接管 mm 尺寸、`GridSpec` 排版、自动 panel 字母与色盲安全主题。
   - **快轨（声明式契约 YAML）**：适用于标准统计图与严格 CI 回归，通过 `rfig validate` → `rfig render` → `rfig package --submission` 执行。
4. **强制实图审计与视觉自检**：
   - 无论图是否由 `rfig` 生成，完成后都运行 `rfig check <fig.pdf> --journal <journal> --cvd-proof`（或 Python 内联 `check_figure(fig)`），核查文本裁切、标签重叠、最小印刷字号、色盲/灰度对比证明图（`*_accessibility_proof.png`）及数据一致性；**必须实际打开/读取渲染 PNG 与色盲证明图复查**，不得仅看脚本无报错就宣称完成。

## 红线（不可妥协）

- **严禁编造科学事实**：不得捏造观测值、样本量 $n$、误差棒、显著性星号、拟合平滑曲线、缺失值剔除、比例尺标定（`um_per_px`）或机制因果边。
- **严禁先画大图再缩小**：从创建 `Figure` 起即按期刊物理毫米宽度绘制，禁止靠后期缩放或 Illustrator 手动拼装破坏字号一致性与可复现性。
- **严禁对原始研究图像做生成式修饰**：显微、凝胶、免疫印迹、组织切片等原始图像只读保留 SHA-256，禁止 healing/clone/content-aware/AI 去噪/AI 超分；禁止使用通用生图模型生成数据图或蛋白结构。
- **严禁仅用柱状图隐藏分布或未标注误差棒含义**：连续型数据优先展示个体点（strip/swarm/raincloud），误差棒必须写清 `SD`、`SE` 或 `95% CI` 及各组 `n`。
- **严禁使用纯红绿配色与单通道语义**：默认使用 Okabe-Ito / Paul Tol 与感知均匀色图（`viridis`/`cividis`/`RdBu_r`），并辅以线型、点形或纹理冗余编码；荧光双通道用紫红/绿（Magenta/Green）或青/黄（Cyan/Yellow）。
- **严禁宣称“期刊认证/保证录用”**：预检只输出技术通过状态、策略快照日期与待人工复核项。

## 按需加载领域规则（Task Routing）

仅按当前任务加载对应规则文件，不要一次全量载入无关领域：

| 任务类型 | 查阅规则 |
|---|---|
| 构图策略、期刊物理尺寸（mm）、多面板 `FigureBoard`、论文/海报/幻灯片切换 | [rules/design-and-layout.md](rules/design-and-layout.md) |
| 图型选择决策树、个体点/误差棒/样本量规范、统计与生信常见图写法 | [rules/quantitative-plots.md](rules/quantitative-plots.md) |
| 色盲安全调色板、荧光伪彩、印刷字号阶梯、线宽与矢量字体嵌入 | [rules/color-and-typography.md](rules/color-and-typography.md) |
| 显微/原图无损拼版（比例尺、ROI、防篡改）与蛋白结构工具路由 | [rules/microscopy-and-structure.md](rules/microscopy-and-structure.md) |
| 证据绑定示意图（`SemanticGraph`）、`rfig check` 审计、MCP 工具与投稿打包 | [rules/schematics-and-audit.md](rules/schematics-and-audit.md) |

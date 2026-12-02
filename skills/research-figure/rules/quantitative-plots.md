# 定量数据图选择与统计诚信规范

## 1. 图型选择决策树

| 数据关系 | 样本量 / 特征 | 推荐图型 | 禁用或慎用 |
|---|---|---|---|
| 分组连续变量对比 | $n \le 30$ / 组 | Strip / Swarm + 均值±误差棒，或 Box + 个体点（`plot_strip_bar` / `plot_raincloud_box`） | 禁止仅画实心 bar 掩盖样本分布 |
| 分组连续变量对比 | $n > 30$ / 组 | Violin / Raincloud + 中位数与四分位距 + 半透明点 | 避免过度拥挤的实心散点 |
| 序列 / 剂量 / 超参变化 | 含重复测量 | 折线 + 显式误差带 + 冗余点形/线型（`plot_line_ci`） | 避免未声明的样条平滑或插值 |
| 两连续变量相关性 | 任意 | 散点图 + 仅在统计契约声明时绘制回归线与置信带 | 禁止不报告 $n$ 与拟合模型 |
| 差异表达 / 筛选 | 效应量 vs 显著性 | 火山图（`plot_volcano`，蓝/朱红/灰 + 阈值虚线 + Top 标注） | 禁止红绿配色 |
| 分类 / 矩阵结构 | 相关性 / 混淆矩阵 | 感知均匀热图（`plot_heatmap_annotated`）+ 数值标注 + 带单位 colorbar | 禁止 `jet`/`rainbow` |
| 模型评估 | 二分类 / 概率 | ROC / PR + 校准曲线 + 参考对角线 | 禁止不展示基线 |
| 效应量汇总 | 多实验/亚组 | Forest / Point-range 图 + 零效应参考线 | 避免用竖条替代效应区间 |

## 2. 数据诚信硬性清单
1. **先检验原始表**：绘图前调用 `rfig_inspect_dataset`（或读取 CSV）确认总行数、每组 `n`、缺失值数量与量纲。
2. **缺失值零静默**：存在 `NaN` 时不得静默 `dropna()`；必须在变换记录（`transformations`）或图注中显式交代过滤条件及前后样本量。
3. **误差棒必须定义明确**：每次画误差棒，必须在图例或图注标明是 `SD`、`SE` 还是 `95% CI` 以及每组 `n`（`plot_strip_bar` / `plot_raincloud_box` 默认在 X 轴刻标自动显示 `n=...`）。
4. **显著性标注零捏造**：只有在输入数据或统计契约（`statistics.tests`）中明确给出了检验方法、多重校正与确切 $p$ 值时，才能标注显著性括号或星号。
5. **坐标轴诚实**：
   - 柱状图（面积/长度编码）必须从 0 起轴；若需关注小范围波动，改用点图/折线图（`point_range` / `line`），不要截断柱子。
   - 每个坐标轴必须写清**物理量名称与单位**（如 `Concentration (µM)`、`Runtime (s)`）。
6. **避免双 Y 轴**：优先拆成上下共享 X 轴的两个对齐子图，除非物理量有严格一对一换算关系（如 °C 与 K）。

## 3. 内置数据诚实辅助函数
直接复用 `research_figures` 的出版级函数，减少样板代码：
- `plot_strip_bar(ax, df, x, y, error="sd", show_points=True, show_n=True)`
- `plot_raincloud_box(ax, df, x, y, violin=False, show_points=True, show_n=True)`
- `plot_paired_slope(ax, df, x, y, subject, error="sd", show_n=True)`（配对前后变化轨迹）
- `plot_line_ci(ax, df, x, y, group=None, error=None)`
- `plot_volcano(ax, df, x, y, label_col=None, fc_thresh=1.0, y_thresh=1.301)`（带自动错位防重叠标注）
- `plot_dotplot(ax, df, x, y, size, color, cmap="viridis")`（单细胞/通路富集气泡点图）
- `plot_kaplan_meier(ax, df, time, event, group=None, show_ci=True)`（纯 NumPy KM 生存曲线 + Greenwood 95% CI + 删失刻线）
- `plot_ecdf_compare(ax, df, value, group=None, show_median=True)`
- `plot_heatmap_annotated(ax, matrix, cmap="viridis", annotate=True, cbar_label=None)`
- `annotate_significance(ax, x1, x2, y, p_value=..., test=...)`（强制显式 `p_value` 与统计检验名，拒绝无依据裸星号）

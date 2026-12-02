# 设计原则、物理尺寸与多面板排版

## 1. 先定核心信息（Message-First，Nature Human Behaviour 2026）
动笔前先回答三个问题：
1. **五秒结论**：读者看 5 秒后最该记住哪一个结论？把该结论设为视觉焦点，削弱次要背景元素。
2. **必要性判断**：只有 2–4 个标量指标时，优先写进正文或表格，不强行画图。
3. **读者与载体**：主文图（密集精炼）、幻灯片（大字高对比）、海报（远距可读）使用不同 `medium` 缩放，而非复制三套散落脚本。

## 2. 始终在最终印刷物理尺寸（mm）下设计
不要按 Matplotlib 默认 `(6.4, 4.8)` 英寸画完再缩进论文栏宽。使用 `rfig presets` 查看内置尺寸：

| 期刊 | 单栏 (mm) | 1.5 栏 (mm) | 双栏 (mm) | 最大高度 (mm) | Panel 字母 | 推荐字号 (pt) | 状态 |
|---|---:|---:|---:|---:|---|---:|---|
| Nature | 89 | 120 | 183 | 170 | 小写加粗 `a, b` | 7–8 (底线 5) | VERIFIED (2026-09-11) |
| Science | 55 | 120 | 175 | 225 | 大写加粗 `A, B` | 7–8 (底线 6) | PROVISIONAL |
| Cell | 85 | 114 | 174 | 230 | 大写加粗 `A, B` | 8 (底线 6) | PROVISIONAL |
| PNAS | 87 | 114 | 178 | 225 | 大写加粗 `A, B` | 8 (底线 6) | PROVISIONAL |
| IEEE | 88.9 | — | 181.6 | 230 | 小写 `(a), (b)` | 8 (底线 6) | PROVISIONAL |

> **关键细节**：保持 `layout="constrained"` 并在 `rc_context` **内部**创建 `Figure`，导出时**不要随意加 `bbox_inches="tight"`**——否则输出 PDF 的实际物理宽度会偏离 89/183 mm，导致期刊排版二次缩放字号崩坏。

## 3. 双轨工作流选型

### 主轨：Python Panel 函数 + `FigureBoard`（推荐用于真实论文多面板图）
每个子图是纯 Python 函数 `def panel_a(ax, data)`，整图布局、字母编号、物理 mm 尺寸与溯源由 `FigureBoard` 统一控制，彻底告别“子图导出 PDF 再进 Illustrator 手动拼装”：

```python
from research_figures import FigureBoard, check_figure, plot_strip_bar, plot_volcano

board = FigureBoard.from_journal("nature", width="double", height_mm=105, medium="paper")
board.add_grid(2, 2, height_ratios=[1.0, 1.15])
board.place("a", plot_strip_bar, data=df_expr, slot=(0, slice(0, 2)), x="group", y="expr", error="sd")
board.place("b", plot_volcano, data=df_deg, slot=(1, 0), x="log2fc", y="neglog10p", label_col="gene")
board.place_image("c", "raw/cell_gfp.tif", slot=(1, 1), um_per_px=0.25, scale_bar_um=20)
out = board.export("outputs/Fig1", figure_id="Fig1", formats=("pdf", "svg", "png"), close=False)
report = check_figure(board.fig, journal="nature", out_dir=out, cvd_proof=True)
```

需要投海报或做组会 PPT 时，仅改 `medium="poster"` 或 `medium="slides"` 即可等比放大画布、字号与线宽，数据与子图函数零改动。

### 快轨：声明式 `figure.contract.yaml`
适用于标准统计图与需要强制策略门禁 / CI 回归的投稿场景：
- 支持 `layout.grid`（`nrows`、`ncols`、`width_ratios`、`height_ratios`）与 `layout.slots`（跨行跨列）。
- 命令链：`rfig validate figure.contract.yaml` → `rfig render figure.contract.yaml` → `rfig check outputs/Fig1/Fig1.pdf --contract figure.contract.yaml` → `rfig package figure.contract.yaml --submission`。

## 4. 导出格式规范
- **数据图与矢量示意图**：必须输出可编辑矢量 **PDF**（`pdf.fonttype = 42`，TrueType 嵌入）与 **SVG**（`svg.fonttype = "none"`，保留可编辑 `<text>`），同时导出 450 DPI **PNG** 供视觉自检与审阅预览。
- **显微/组合栅格图**：最终印刷尺寸下有效分辨率 **≥300 DPI**（线图+照片组合图建议 **450–600 DPI**）。

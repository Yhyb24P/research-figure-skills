# 色彩可访问性与印刷排版规范

## 1. 色彩语义与色盲友好（CVD-Safe）策略
禁止默认使用纯红 `#FF0000` 与纯绿 `#00FF00` 同框表达对比；禁止使用 `jet`、`rainbow`、`hsv` 等非感知均匀色图。

### 内置调色板（`research_figures.style.PALETTES`）
- **定性分组（默认）**：`okabe_ito`（最多 8 类：`#0072B2` 蓝、`#E69F00` 橙、`#009E73` 蓝绿、`#D55E00` 朱红、`#CC79A7` 紫红、`#56B4E9` 天蓝、`#F0E442` 黄、`#000000` 黑）。
- **定性分组（备选）**：`tol_bright`（7 类）、`tol_muted`（9 类，低饱和度适合高密度多面板）。
- **顺序连续数据**：`viridis`（默认）或 `cividis`（全色盲与灰度单调安全）。
- **发散数据（有自然中心零点）**：`RdBu_r` 或 `PuOr`（严禁中心偏移却不对称设 `vmin/vmax`）。
- **多通道荧光成像**：优先 `magenta_green`（`#E600E6` + `#00C800`）或 `cyan_yellow`（`#00BFFF` + `#FFD700`）。

### 全文语义一致与冗余编码
- 同一论文中，同一模型/条件/基因型在所有 Figure 与 Extended Data 中必须固定同一颜色。
- 分组折线/散点/柱图必须采用**双通道以上编码**（颜色 + 线型 `LINESTYLES` / 点形 `MARKERS` / 填充纹理 `HATCHES`），确保黑白打印和红绿色盲读图无歧义。

## 2. 最终印刷尺寸下的字体与线宽阶梯
所有字号按 **100% 最终印刷尺寸**计算（`publication_rc` 已自动配置）：

| 元素 | 印刷推荐字号 | 绝对底线 | 样式 |
|---|---:|---:|---|
| Panel 标识字母 (`a`/`A`) | 8–9 pt | 7 pt | Bold，左对齐于子图左上角 |
| 坐标轴标题 (`xlabel`/`ylabel`) | 7–8 pt | 6 pt | Regular，含单位 |
| 刻度数字与图例 (`tick`/`legend`) | 6.5–7 pt | 5 pt (Nature) / 6 pt (Cell/Science) | Regular，图例去外框 `frameon=False` |
| 图内注释 / 基因标签 | 5.5–6.5 pt | 5 pt | 避免重叠与越界 |

- **字体族**：无衬线优先（`Arial` → `Helvetica` → `DejaVu Sans`）；数学符号统一 `mathtext.default = "regular"`，变量与单位风格一致。
- **矢量字体嵌入**：必须设置 `pdf.fonttype = 42`、`ps.fonttype = 42`、`svg.fonttype = "none"`，禁止把文字转成不可编辑路径轮廓。
- **边框与线宽**：
  - 数据图默认隐藏 `top` 与 `right` spine（`despine(ax)`）；热图/显微图隐藏四边 spine。
  - 坐标轴与刻度线宽 `0.6–0.7 pt`（刻度朝外 `direction="out"`），主数据曲线 `1.0–1.3 pt`，参考虚线 `0.6–0.7 pt` 灰色。
  - 禁止滥用重网格线、3D 柱状图、阴影背景和装饰性图例边框。

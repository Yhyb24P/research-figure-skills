# 原始研究图像（显微/印迹）与分子结构图规范

## 1. 原始研究图像是“科学证据”，不是设计素材
适用范围：光学/荧光/电子显微镜图像、组织切片、Western blot、凝胶电泳、医学影像与实验照片。

### 强制防篡改边界（由 `primary_integrity` 硬阻断）
- **默认模式**：`READ_ONLY + SHA-256 + MANIFEST`，绝不覆写原始采集文件。
- **严格禁止的操作**（`BlockedError`，退出码 3）：
  - `healing`（修复画笔）、`clone`（仿制图章）、`content_aware`（内容识别填充）
  - `object_removal`（局部擦除/去除杂点）、`generative_fill`（生成式补全）
  - `ai_denoising`（AI 去噪）、`ai_super_resolution`（AI 超分）
- **允许的无损记录操作**：全图等比裁切（记录 `crop_px`）、全图线性亮度/对比度调整（不截断背景/饱和信号且声明）、基于显式像素标定的物理比例尺（`um_per_px` + `scale_bar_um`）、ROI 放大框标注（`roi_px`）。

### 无损拼版写法（`FigureBoard.place_image`，借鉴 PyFigures）
```python
board.place_image(
    "c",
    "raw/confocal_merged.tif",
    slot=(1, 1),
    crop_px=(40, 40, 552, 552),
    um_per_px=0.25,          # 必须来自显微镜元数据，严禁目测编造
    scale_bar_um=20,
    roi_px=(180, 160, 120, 120),
    channel_colors=["#E600E6", "#00C800"],  # 紫红/绿，拒绝纯红绿
)
```
- 保持原始像素宽高比（`aspect="equal"`），绝不做非等比拉伸。
- 完成后运行 `rfig check <image_or_fig.png> --screen-duplication --cvd-proof` 做非背景区块重复筛查与色盲复查。
- 若存在 Western blot 拼接泳道，必须在拼接处显式留白或画清晰分隔线，并在投稿材料中随附未裁切原胶图。

## 2. 蛋白与分子结构图规范
- **严禁使用通用文生图/图生图模型绘制蛋白、配体、核酸或复合物结构**。
- **正确路径（外部结构工具渲染 + 矢量标注拼版）**：
  1. 用 **PyMOL**、**UCSF ChimeraX** 或 **Mol\*** 编写可复现渲染脚本（`.pml` / `.cxc`），固定相机视角矩阵、PDB/mmCIF 来源、颜色映射（如 pLDDT 或 Okabe-Ito 链色）、白底或透明底高分辨率（≥300 DPI）射线追踪导出 PNG。
  2. 通过 `FigureBoard.place_image` 将渲染好的高分辨率 PNG 嵌入目标期刊 mm 画布，与 RMSD/亲和力/突变效应等定量数据子图同板排版。
  3. 用矢量文字添加残基编号、氢键距离（来自真实结构计算，不手编）、domain 标签与面板字母，导出 PDF/SVG，并在 `provenance.yaml` 中记录 PDB ID 与 `.pml`/`.cxc` 脚本路径。

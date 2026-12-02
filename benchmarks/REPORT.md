# 基准测试说明

仓内自有合成样例（`examples/basic_contract/` 与 `examples/nature_multipanel/`）覆盖以下确定性验证项：

- 契约校验、数据源 `SHA-256` 哈希与显式预处理变换记录（`dropna`、`filter`、`log10`、`log2`）
- 精确物理毫米尺寸多面板渲染（`FigureBoard` 与声明式 YAML）
- Nature、Science、Cell、PNAS、IEEE 与 generic 期刊策略规则路由与运算符求值
- AI 能力阻断与原始研究图像只读完整性保护（禁止修图/生成式操作、强制 `um_per_px` 标定、非背景重复区块筛查）
- 拓扑分层证据绑定 SVG 示意图（`SemanticGraph`）
- 独立产物审计（页面外文本裁切、跨行重叠、轮廓字体嵌入、Machado 色盲与灰度证明图、双向主张-数据核对）
- 本地 stdio MCP 工具/资源往返、多 Agent Skill 递归安装卸载与投稿目录打包

本基准仅验证技术与溯源不变量，不对审稿录用或科研结论本身打分。

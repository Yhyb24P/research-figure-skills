# 安全策略

## 漏洞报告

如发现疑似安全漏洞，请通过 GitHub 仓库的 Security Advisories 通道（`Yhyb24P/research-figure-skills`）私密报告。请勿在公开 Issue 中披露未修复的安全问题，也不要在报告中附带未发表的科研原始数据或可识别患者/受试者信息的影像。

## 本地运行与完整性保障

- 核心绘图编译、审计预检与 MCP 服务均在本地运行，默认零遥测、不发起外部网络上传。
- 原始研究图像模块默认只读并记录 `SHA-256` 摘要，对禁止的修图/生成式操作（`healing`、`clone`、`content_aware`、`object_removal`、`generative_fill`、`ai_denoising`、`ai_super_resolution`）强制阻断（退出码 `3`）。
- 本地 MCP 服务（`rfig mcp`）仅通过标准输入输出（stdio）通信，且仅操作调用方显式传入的本地路径。

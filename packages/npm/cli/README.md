# `@yhyb24p/research-figure`

**Research Figure（`rfig` v3.0.0）** 的跨平台薄包装 npm 启动器。

本包仅负责解析对应平台的原生启动器子包（当前提供 Linux x64 平台包 `@yhyb24p/research-figure-linux-x64`）并透明转发全部命令行参数、stdio（含 `rfig mcp`）与稳定退出码（`0`/`2`/`3`/`4`/`5`/`6`），自身不包含科研绘图逻辑。

## 用法

```bash
npm install -g @yhyb24p/research-figure
rfig doctor
rfig presets
rfig check Fig1.pdf --journal nature --cvd-proof
rfig mcp
```

macOS、Windows 或 Python 原生环境可直接安装规范 Python 包：

```bash
uv tool install research-figure-skills
```

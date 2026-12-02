# `@yhyb24p/research-figure`

Thin cross-platform npm launcher for **Research Figure (`rfig` v3.0.0)**.

This package resolves the matching platform native launcher package (`@yhyb24p/research-figure-linux-x64` on Linux x64) and forwards all arguments, stdio (including `rfig mcp`), and stable exit codes (`0`, `2`, `3`, `4`, `5`, `6`). It implements no scientific logic of its own.

## Usage

```bash
npm install -g @yhyb24p/research-figure
rfig doctor
rfig presets
rfig check Fig1.pdf --journal nature --cvd-proof
rfig mcp
```

For macOS, Windows, or Python-native environments, install the canonical wheel directly:

```bash
uv tool install research-figure-skills
```

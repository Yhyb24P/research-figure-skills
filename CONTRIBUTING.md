# 贡献指南

## 本地开发环境

```bash
uv sync --all-groups
```

普通用户通过 `uv tool install research-figure-skills` 或 `npm install -g @yhyb24p/research-figure` 安装，无需克隆仓库。

## 单一真相源约定

所有随包分发的 Skill 规则、期刊策略与来源表均以 `src/research_figures/resources/`（`skills/`、`profiles/`、`references/`）为唯一真相源。修改后执行以下命令同步仓库根目录镜像：

```bash
uv run python scripts/sync_skills.py
```

## 提交与发布前必跑检查

```bash
uv run ruff check .
uv run pytest -q
uv run python scripts/check_versions.py
uv run python scripts/check_case_collisions.py
uv run python scripts/sync_skills.py --check
uv run python scripts/sync_licenses.py --check
npm test --workspace @yhyb24p/research-figure
```

## 不可破坏的不变量

- 不得削弱证据校验、策略门控、防编造拦截或原始研究图像的 fail-closed 保护。
- 涉及渲染样式或绘图辅助函数的任何改动，除通过 `rfig check --strict` 与单元测试外，必须实际打开渲染后的 PNG 与 `accessibility_proof.png` 完成视觉复查。

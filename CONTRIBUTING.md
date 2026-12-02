# Contributing

## Setup

```bash
uv sync --all-groups
```

Consumer installation (`uv tool install research-figure-skills` or `npm install -g @yhyb24p/research-figure`) does not require a repository clone.

## Single Source of Truth

Edit canonical bundled resources under `src/research_figures/resources/` (`skills/`, `profiles/`, `references/`) and synchronize root mirrors with:

```bash
uv run python scripts/sync_skills.py
```

## Verification Before Opening a PR or Release

```bash
uv run ruff check .
uv run pytest -q
uv run python scripts/check_versions.py
uv run python scripts/check_case_collisions.py
uv run python scripts/sync_skills.py --check
uv run python scripts/sync_licenses.py --check
npm test --workspace @yhyb24p/research-figure
```

## Invariants

- Do not weaken evidence validation, policy gating, no-fabrication checks, or primary-image integrity fail-closed behavior.
- Any visual change to figure rendering or helpers must be verified by inspecting rendered PNGs and `accessibility_proof.png` alongside automated `rfig check --strict` gates.

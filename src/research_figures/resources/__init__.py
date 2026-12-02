"""Installed, immutable runtime resources shipped in wheels."""

from __future__ import annotations

from collections.abc import Iterator
from importlib.resources import as_file, files
from pathlib import Path
from typing import Any

import yaml

ROOT = files(__name__)


def resource_path(kind: str, relative_path: str = "") -> Path:
    target = ROOT.joinpath(kind, relative_path)
    with as_file(target) as path:
        return Path(path)


def iter_profiles() -> Iterator[dict[str, Any]]:
    for node in sorted(ROOT.joinpath("profiles").rglob("*.yaml"), key=lambda p: str(p)):
        yield yaml.safe_load(node.read_text(encoding="utf-8"))


def read_source_registry() -> dict[str, Any]:
    return yaml.safe_load(ROOT.joinpath("references", "sources.yaml").read_text(encoding="utf-8"))


def iter_bundled_skills() -> Iterator[tuple[str, str]]:
    """Yield ``(skill_name, skill_md_text)`` for each bundled skill."""
    skills_root = ROOT.joinpath("skills")
    for node in sorted(skills_root.rglob("SKILL.md"), key=lambda p: str(p)):
        yield node.parent.name, node.read_text(encoding="utf-8")


def iter_bundled_skill_files() -> Iterator[tuple[str, str, bytes]]:
    """Yield ``(skill_name, relative_posix_path, raw_bytes)`` for all files in bundled skills."""
    skills_root = ROOT.joinpath("skills")
    for skill_dir in sorted(skills_root.iterdir(), key=lambda p: p.name):
        if not skill_dir.is_dir():
            continue
        for node in sorted(skill_dir.rglob("*"), key=lambda p: str(p)):
            if node.is_file():
                rel = Path(str(node)).relative_to(Path(str(skill_dir))).as_posix()
                yield skill_dir.name, rel, node.read_bytes()


def selftest_fixture() -> dict[str, Any]:
    return yaml.safe_load(
        ROOT.joinpath("selftest", "figure.contract.yaml").read_text(encoding="utf-8")
    )

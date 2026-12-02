"""Copy-based multi-agent Skill installation from bundled package resources."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from ._version import __version__
from .resources import iter_bundled_skill_files

SUPPORTED_AGENTS: tuple[str, ...] = ("codex", "claude", "antigravity", "opencode", "generic")


def detect_agents() -> dict[str, list[str]]:
    home = Path.home()
    probes = {
        "codex": home / ".codex",
        "claude": home / ".claude",
        "antigravity": home / ".agents",
        "opencode": home / ".config" / "opencode",
    }
    return {
        "supported": list(SUPPORTED_AGENTS),
        "detected": [name for name, path in probes.items() if path.exists()],
    }


def target(agent: str, global_: bool, project: Path | None) -> Path:
    key = agent.lower().strip()
    if key not in SUPPORTED_AGENTS:
        raise ValueError(f"RF-INSTALL-001 unsupported agent: {agent}")
    if not global_:
        return (project or Path.cwd()) / ".agents" / "skills"
    home = Path.home()
    global_targets = {
        "codex": home / ".codex" / "skills",
        "claude": home / ".claude" / "skills",
        "antigravity": home / ".agents" / "skills",
        "generic": home / ".agents" / "skills",
        "opencode": home / ".config" / "opencode" / "skills",
    }
    return global_targets[key]


def install(agent: str, global_: bool, project: Path | None, force: bool = False) -> dict[str, Any]:
    dest = target(agent, global_, project)
    dest.mkdir(parents=True, exist_ok=True)
    grouped: dict[str, list[tuple[str, bytes]]] = {}
    for skill_name, rel_path, content in iter_bundled_skill_files():
        grouped.setdefault(skill_name, []).append((rel_path, content))

    skills: dict[str, Any] = {}
    for name, file_list in sorted(grouped.items()):
        file_hashes: dict[str, str] = {}
        skill_md_hash = ""
        for rel_path, raw in file_list:
            out_path = dest / name / rel_path
            digest_hex = hashlib.sha256(raw).hexdigest()
            if out_path.exists() and out_path.read_bytes() != raw and not force:
                raise ValueError(f"RF-INSTALL-002 local skill modified: {name}/{rel_path}")
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_bytes(raw)
            file_hashes[rel_path] = digest_hex
            if rel_path == "SKILL.md":
                skill_md_hash = digest_hex
        skills[name] = {"sha256": skill_md_hash, "files": file_hashes, "source": "bundled"}

    manifest = {
        "schema_version": "2",
        "product": "research-figure-skills",
        "product_version": __version__,
        "agent": agent,
        "scope": "global" if global_ else "project",
        "skills": skills,
    }
    (dest / "research-figure-install.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    return manifest


def status(agent: str, global_: bool, project: Path | None) -> dict[str, Any]:
    path = target(agent, global_, project) / "research-figure-install.json"
    return {
        "installed": path.exists(),
        "path": str(path.parent),
        "manifest": json.loads(path.read_text(encoding="utf-8")) if path.exists() else None,
    }


def _prune_empty_dirs(root: Path, stop_at: Path) -> None:
    cur = root
    while cur != stop_at and cur.is_dir():
        try:
            cur.rmdir()
        except OSError:
            break
        cur = cur.parent


def uninstall(agent: str, global_: bool, project: Path | None) -> dict[str, Any]:
    """Remove only Skills recorded by this product's installation manifest."""
    dest = target(agent, global_, project)
    manifest_path = dest / "research-figure-install.json"
    if not manifest_path.is_file():
        return {"removed": [], "status": "NOT_INSTALLED"}
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    removed: list[str] = []
    for name, entry in manifest.get("skills", {}).items():
        files_map: dict[str, str] = entry.get("files") or {"SKILL.md": entry.get("sha256", "")}
        for rel_path, expected in files_map.items():
            file_path = dest / name / rel_path
            if file_path.is_file():
                actual = hashlib.sha256(file_path.read_bytes()).hexdigest()
                if expected and actual != expected:
                    raise ValueError(f"RF-INSTALL-002 local skill modified: {name}/{rel_path}")
        for rel_path in files_map:
            file_path = dest / name / rel_path
            if file_path.is_file():
                file_path.unlink()
                _prune_empty_dirs(file_path.parent, dest)
        _prune_empty_dirs(dest / name, dest)
        removed.append(name)
    manifest_path.unlink()
    return {"removed": removed, "status": "PASS"}

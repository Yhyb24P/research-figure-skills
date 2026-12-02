#!/usr/bin/env python3
"""Synchronize public Skills and Profiles from canonical packaged resources."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SYNC_PAIRS = [
    (ROOT / "src/research_figures/resources/skills", ROOT / "skills"),
    (ROOT / "src/research_figures/resources/profiles", ROOT / "profiles"),
    (ROOT / "src/research_figures/resources/references", ROOT / "references"),
]


def _file_map(base: Path) -> dict[str, Path]:
    return {
        p.relative_to(base).as_posix(): p
        for p in sorted(base.rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    mismatches: list[str] = []
    for source_root, dest_root in SYNC_PAIRS:
        src_files = _file_map(source_root)
        dst_files = _file_map(dest_root) if dest_root.is_dir() else {}

        for rel, src_path in src_files.items():
            dst_path = dest_root / rel
            if not dst_path.is_file() or dst_path.read_bytes() != src_path.read_bytes():
                mismatches.append(f"out-of-sync: {dst_path.relative_to(ROOT)}")
                if not args.check:
                    dst_path.parent.mkdir(parents=True, exist_ok=True)
                    dst_path.write_bytes(src_path.read_bytes())

        for rel, dst_path in dst_files.items():
            if rel not in src_files:
                mismatches.append(f"stale: {dst_path.relative_to(ROOT)}")
                if not args.check:
                    dst_path.unlink()

        if not args.check and dest_root.is_dir():
            for directory in sorted(dest_root.rglob("*"), reverse=True):
                if directory.is_dir() and not any(directory.iterdir()):
                    shutil.rmtree(directory)

    if mismatches and args.check:
        print("Resource copies are out of sync:", *mismatches, sep="\n", file=sys.stderr)
        raise SystemExit(1)
    print("PASS skill and profile sync")


if __name__ == "__main__":
    main()

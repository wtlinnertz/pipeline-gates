"""Reads tools/gates.toml, the one per-project config file for the gates."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

DEFAULT_PATH = "tools/gates.toml"


@dataclass(frozen=True)
class GatesConfig:
    spec_roots: list[str]
    test_command: str
    junit: list[str]
    design_dirs: list[str]


def load_config(path: str = DEFAULT_PATH) -> GatesConfig:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"{path} not found. Run from the repo root, or pass --config.")
    data = tomllib.loads(p.read_text(encoding="utf-8"))
    specs = data.get("specs", {})
    tests = data.get("tests", {})
    mermaid = data.get("mermaid", {})
    junit = tests.get("junit", ["test-results/*.xml"])
    return GatesConfig(
        spec_roots=list(specs.get("roots", [])),
        test_command=str(tests.get("command", "")).strip(),
        junit=[junit] if isinstance(junit, str) else list(junit),
        design_dirs=list(mermaid.get("design_dirs", ["docs/designs"])),
    )

"""Reads tools/gates.toml, the one per-project config file for the gates."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

DEFAULT_PATH = "tools/gates.toml"

_TEXT, _LIST, _EITHER = "a text", "a list of texts", "a text or a list of texts"
_SETTINGS = {
    "specs": {"roots": _LIST},
    "tests": {"command": _TEXT, "junit": _EITHER},
    "mermaid": {"design_dirs": _LIST},
}


@dataclass(frozen=True)
class GatesConfig:
    spec_roots: list[str]
    test_command: str
    junit: list[str]
    design_dirs: list[str]


def _check(data: dict, path: str) -> None:
    """ValueError for a section or key the gates don't know, or a value of the wrong type."""
    for section, keys in data.items():
        if section not in _SETTINGS:
            raise ValueError(f"{path}: unknown section or key '{section}'. Known sections: {', '.join(_SETTINGS)}.")
        if not isinstance(keys, dict):
            raise ValueError(f"{path}: [{section}] must be a section.")
        for key, value in keys.items():
            wanted = _SETTINGS[section].get(key)
            if not wanted:
                raise ValueError(f"{path}: unknown key '{key}' in [{section}]. "
                                 f"Known keys: {', '.join(_SETTINGS[section])}.")
            is_list = isinstance(value, list) and all(isinstance(v, str) for v in value)
            if not (isinstance(value, str) and wanted != _LIST or is_list and wanted != _TEXT):
                raise ValueError(f"{path}: [{section}] {key} must be {wanted}.")


def base_roots(data: bytes, where: str) -> list[str]:
    """The spec roots in the base's settings file. The rest is not checked: it may be for another release."""
    try:
        specs = tomllib.loads(data.decode("utf-8")).get("specs", {})
    except ValueError as e:
        raise ValueError(f"{where}: {e}") from e
    if isinstance(specs, dict):
        specs = {"roots": specs.get("roots", [])}
    _check({"specs": specs}, where)
    return specs["roots"]


def load_config(path: str = DEFAULT_PATH) -> GatesConfig:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"{path} not found. Run from the repo root, or pass --config.")
    data = tomllib.loads(p.read_text(encoding="utf-8"))
    _check(data, path)
    specs = data.get("specs", {})
    tests = data.get("tests", {})
    mermaid = data.get("mermaid", {})
    junit = tests.get("junit", ["test-results/*.xml"])
    return GatesConfig(
        spec_roots=list(specs.get("roots", [])),
        test_command=tests.get("command", "").strip(),
        junit=[junit] if isinstance(junit, str) else list(junit),
        design_dirs=list(mermaid.get("design_dirs", ["docs/designs"])),
    )

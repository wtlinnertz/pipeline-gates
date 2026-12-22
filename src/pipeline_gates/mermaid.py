"""Mermaid gate: every design doc's diagrams must parse."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


def design_docs(dirs: list[str]) -> list[Path]:
    """Markdown files under the design folders (recursive) that contain a mermaid block."""
    found = []
    for d in dirs:
        base = Path(d)
        if base.is_dir():
            found += [p for p in sorted(base.rglob("*.md"))
                      if "```mermaid" in p.read_text(encoding="utf-8")]
    return found


_ERROR_START = re.compile(r"(Parse error|Lexical error|Syntax error|UnknownDiagramError|Error:)")
# A stack frame: "    at fn (file:1:2)" or "Parser.parse (https://...:1793:16)"
_FRAME = re.compile(r"^\s*(at\s|[\w$.<>]+\s\(\S+:\d+:\d+\)\s*$)")


def summarize_error(output: str, max_lines: int = 8) -> str:
    """The useful part of mmdc's output: the Mermaid error and its pointer lines,
    not the Node stack trace that follows it."""
    lines = output.splitlines()
    for i, line in enumerate(lines):
        if _ERROR_START.search(line):
            picked = []
            for ln in lines[i:]:
                if _FRAME.match(ln) or len(picked) >= max_lines:
                    break
                picked.append(ln.rstrip())
            return "\n".join(picked).strip()
    return output.strip()[:800]


def puppeteer_config() -> str | None:
    """CI uses .github/puppeteer-ci.json; locally puppeteer-local.json if it exists."""
    if os.environ.get("CI") and Path(".github/puppeteer-ci.json").exists():
        return ".github/puppeteer-ci.json"
    if Path("puppeteer-local.json").exists():
        return "puppeteer-local.json"
    return None


def find_node() -> str | None:
    """Node itself. On Windows only an .exe counts: a .cmd or .bat file would run in a command shell."""
    windows = os.name == "nt"
    node = shutil.which("node.exe" if windows else "node")
    if node and windows and not node.lower().endswith(".exe"):
        return None
    return node


def renderer_script() -> Path | None:
    """The mmdc script of the repo's own mermaid-cli, or None if it isn't installed."""
    package = Path("node_modules/@mermaid-js/mermaid-cli")
    try:
        manifest = json.loads((package / "package.json").read_text(encoding="utf-8"))
        script = package / manifest["bin"]["mmdc"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return script if script.is_file() else None


def check(dirs: list[str]) -> list[str]:
    docs = design_docs(dirs)
    if not docs:
        return []
    node = find_node()
    if not node:
        return ["Node.js not found. Install Node.js 22 (22.13 or later), then run 'npm ci'."]
    script = renderer_script()
    if not script:
        return ["mermaid-cli is not installed in this repo's node_modules. Run 'npm ci'. "
                "If package.json does not list @mermaid-js/mermaid-cli, add it first."]
    errors = []
    cfg = puppeteer_config()
    with tempfile.TemporaryDirectory() as tmp:
        for i, doc in enumerate(docs):
            cmd = [node, str(script), "-i", str(doc), "-o", str(Path(tmp) / f"out{i}.md")]
            if cfg:
                cmd += ["-p", cfg]
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode != 0:
                errors.append(f"{doc}: Mermaid failed to render.\n{summarize_error((r.stderr or '') + (r.stdout or ''))}")
    return errors

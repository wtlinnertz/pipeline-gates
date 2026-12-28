"""Mermaid gate: every diagram in the design docs must be drawn."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from .programs import find_program

_MAY_BE_MISSING = "docs/designs"  # the project template names it before a project has one
_MARKDOWN = (".md", ".markdown", ".mdx")
# The start of a block. Keep it at least as wide as mermaid-cli's own pattern, [`:]{3}mermaid with only blanks
# after it: then mermaid-cli never draws more than this counts, and equal counts mean that it passed over no block.
_BLOCK = re.compile(r"[`~:]{3}[^\w\n]*mermaid\b[^`\n]*$", re.IGNORECASE | re.MULTILINE)


def design_docs(dirs: list[str]) -> dict[Path, list[int]]:
    """The files with a diagram under the design folders (recursive), each with the lines where its diagrams start."""
    found = {}
    for d in dirs:
        base = Path(d)
        for p in sorted(base.rglob("*")) if base.is_dir() else []:
            name = p.name.lower()
            if p.is_dir():
                continue
            if name.endswith((".mmd", ".mermaid")):  # one whole diagram
                found[p] = [1]
            elif name.endswith(_MARKDOWN):
                try:
                    text = p.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    raise ValueError(f"{p} is not UTF-8. Save it as UTF-8.") from None
                if lines := [text.count("\n", 0, m.start()) + 1 for m in _BLOCK.finditer(text)]:
                    found[p] = lines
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


def renderer_script() -> Path | None:
    """The mmdc script of the repo's own mermaid-cli, or None if it isn't installed."""
    package = Path("node_modules/@mermaid-js/mermaid-cli")
    try:
        manifest = json.loads((package / "package.json").read_text(encoding="utf-8"))
        script = package / manifest["bin"]["mmdc"]
        return script if script.is_file() else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def check(dirs: list[str]) -> tuple[list[str], int]:
    """The errors, and the number of diagrams drawn."""
    missing = [d for d in dirs if not Path(d).is_dir()
               and (Path(d).as_posix() != _MAY_BE_MISSING or os.path.lexists(d))]
    if missing:
        return [f"design folder '{d}' is not a folder in this repo. Check [mermaid] design_dirs in tools/gates.toml."
                for d in missing], 0
    docs = design_docs(dirs)
    if not docs:
        return [], 0
    node = find_program("node")
    if not node:
        return ["Node.js not found in a PATH folder outside this repo. "
                "Install Node.js 22 (22.13 or later), then run 'npm ci'."], 0
    script = renderer_script()
    if not script:
        return ["mermaid-cli is not installed in this repo's node_modules. Run 'npm ci'. "
                "If package.json does not list @mermaid-js/mermaid-cli, add it first."], 0
    errors, total = [], 0
    cfg = puppeteer_config()
    # Windows then keeps the current folder out when the renderer starts a program by name.
    # os.environ upper-cases names on Windows; match it, so the variable has one spelling.
    lookup = "NoDefaultCurrentDirectoryInExePath"
    env = {**os.environ, lookup.upper() if os.name == "nt" else lookup: "1"}
    for doc, lines in docs.items():
        with tempfile.TemporaryDirectory() as tmp:
            source, markdown = doc, doc.name.lower().endswith(_MARKDOWN)
            if markdown and not doc.name.endswith((".md", ".markdown")):  # the only names mermaid-cli reads as Markdown
                source = Path(tmp, "in.md")
                shutil.copyfile(doc, source)
            cmd = [node, str(script), "-i", str(source), "-o", str(Path(tmp, "out.md" if markdown else "out.svg"))]
            if cfg:
                cmd += ["-p", cfg]
            r = subprocess.run(cmd, env=env, capture_output=True, text=True)
            drawn = len(list(Path(tmp).glob("*.svg")))
        total += drawn
        if r.returncode != 0:
            errors.append(f"{doc}: Mermaid failed to render.\n{summarize_error((r.stderr or '') + (r.stdout or ''))}")
        elif drawn != len(lines):
            errors.append(f"{doc}: {drawn} of {len(lines)} diagrams drawn. Start of each: line {', '.join(map(str, lines))}. "
                          "Open a diagram with ```mermaid alone on its line and close it with ``` alone on its line, "
                          "not in a quote.")
    return errors, total

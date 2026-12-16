"""Mermaid gate: every design doc's diagrams must parse."""

from __future__ import annotations

import os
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


def puppeteer_config() -> str | None:
    """CI uses .github/puppeteer-ci.json; locally puppeteer-local.json if it exists."""
    if os.environ.get("CI") and Path(".github/puppeteer-ci.json").exists():
        return ".github/puppeteer-ci.json"
    if Path("puppeteer-local.json").exists():
        return "puppeteer-local.json"
    return None


def check(dirs: list[str]) -> list[str]:
    docs = design_docs(dirs)
    if not docs:
        return []
    npx = shutil.which("npx")
    if not npx:
        return ["npx not found. Install Node.js 22 and run 'npm ci' so mermaid-cli is available."]
    errors = []
    cfg = puppeteer_config()
    with tempfile.TemporaryDirectory() as tmp:
        for i, doc in enumerate(docs):
            cmd = [npx, "--no-install", "mmdc", "-i", str(doc), "-o", str(Path(tmp) / f"out{i}.md")]
            if cfg:
                cmd += ["-p", cfg]
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode != 0:
                errors.append(f"{doc}: Mermaid failed to render.\n{(r.stderr or r.stdout).strip()[-800:]}")
    return errors

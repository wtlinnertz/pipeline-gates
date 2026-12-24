"""Requirement parsing shared by every gate.

Two spec layouts are supported.

Spec Kit (up to v1), one requirement per list item, ID first. A statement may wrap
onto following lines until a blank line, a new list item or a heading:
    - **REQ-001**: WHEN a user submits an order, THE system SHALL return a
      confirmation number.

OpenSpec (after v1), ID in the heading, statement is the paragraph under it:
    ### Requirement: REQ-001 Order submission
    WHEN a user submits an order, THE system SHALL return a confirmation number.

IDs are exactly REQ-ddd or REQ-SEC-ddd. Anything else that starts with REQ- or
REQ_ (REQ-01, REQ-1000, REQ-PERF-001) is reported as malformed, so it can't slip
past the gates unnoticed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

ID_RE = re.compile(r"\bREQ-(?:SEC-)?\d{3}\b")
# Any REQ-like token, used to catch malformed IDs. Underscores allowed so
# test-style names (REQ_001) are recognised too.
CANDIDATE_RE = re.compile(r"\bREQ[-_][A-Za-z0-9]+(?:[-_][A-Za-z0-9]+)*")
_VALID_TOKEN = re.compile(r"^REQ[-_](?:SEC[-_])?\d{3}$")

_ITEM_START = re.compile(r"^\s*(?:[-*+]|\d+\.)\s")
_HEADING = re.compile(r"^#{1,6}\s")
_LINE_REQ = re.compile(
    r"^\s*(?:[-*+]|\d+\.)?\s*\**(?P<id>REQ-(?:SEC-)?\d{3})\**\s*[:\-–—]\s*\**\s*(?P<text>.+?)\s*$"
)
_OPENSPEC_HEADING = re.compile(r"^#{2,6}\s*Requirement:\s*(?P<id>REQ-(?:SEC-)?\d{3})\b")

_SECTION = re.compile(r"^##+[ \t]+(.+)$", re.MULTILINE)

# EARS: optional WHILE/WHEN/WHERE preconditions (which may contain commas),
# optional IF ... THEN, then THE <system> SHALL <response>.
EARS = re.compile(
    r"^(?:(?:WHILE|WHEN|WHERE)\s+.+?,\s*)*"
    r"(?:IF\s+.+?,\s*THEN\s+)?"
    r"THE\s+\S.*?\s+SHALL\s+\S.*$",
    re.IGNORECASE | re.DOTALL,
)


def normalize_id(token: str) -> str:
    """REQ_SEC_001 -> REQ-SEC-001."""
    return token.replace("_", "-")


def token_is_valid(token: str) -> bool:
    return bool(_VALID_TOKEN.match(token))


@dataclass(frozen=True)
class Requirement:
    id: str
    text: str
    path: str
    line: int


@dataclass(frozen=True)
class Malformed:
    token: str
    path: str
    line: int


def _continuation(lines: list[str], start: int) -> tuple[list[str], int]:
    """Lines that continue a statement, from `start` until a stop line."""
    parts, j = [], start
    while j < len(lines):
        raw = lines[j]
        if not raw.strip() or _ITEM_START.match(raw) or _HEADING.match(raw):
            break
        parts.append(raw.strip())
        j += 1
    return parts, j


def parse_file(path: Path) -> tuple[list[Requirement], list[Malformed]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    reqs: list[Requirement] = []
    bad: list[Malformed] = []

    for n, line in enumerate(lines, 1):
        for tok in CANDIDATE_RE.findall(line):
            if not token_is_valid(tok):
                bad.append(Malformed(tok, str(path), n))

    i = 0
    while i < len(lines):
        heading = _OPENSPEC_HEADING.match(lines[i])
        if heading:
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            parts, _ = _continuation(lines, j) if j < len(lines) and not _HEADING.match(lines[j]) else ([], j)
            reqs.append(Requirement(heading["id"], " ".join(parts), str(path), i + 1))
            i += 1
            continue
        match = _LINE_REQ.match(lines[i])
        if match:
            parts, j = _continuation(lines, i + 1)
            text = " ".join([match["text"]] + parts).strip().strip("*").strip()
            reqs.append(Requirement(match["id"], text, str(path), i + 1))
            i = j
            continue
        i += 1
    return reqs, bad


def spec_files(roots: list[str]) -> list[Path]:
    files: list[Path] = []
    for root in roots:
        base = Path(root)
        if not base.exists():
            raise FileNotFoundError(f"Spec root '{root}' does not exist. Check [specs] roots in tools/gates.toml.")
        files.extend(sorted(p for p in base.rglob("*") if p.name.lower() == "spec.md" and not p.is_dir())
                     if base.is_dir() else [base])
    return files


def _only_renames(path: Path) -> bool:
    """An OpenSpec delta that only renames requirements has no statement to read.

    Like OpenSpec, it takes the heading in any letter case. Any other heading may hold something unread.
    """
    titles = _SECTION.findall(path.read_text(encoding="utf-8-sig"))
    return {" ".join(title.upper().rstrip("# \t").split()) for title in titles} == {"RENAMED REQUIREMENTS"}


def load(roots: list[str]) -> tuple[list[Requirement], list[Malformed]]:
    reqs: list[Requirement] = []
    bad: list[Malformed] = []
    unread: list[str] = []
    for root in roots:
        files = spec_files([root])
        if not files:
            unread.append(root)
        for f in files:
            r, b = parse_file(f)
            if not r and not b and not _only_renames(f):
                unread.append(str(f))
            reqs.extend(r)
            bad.extend(b)
    if unread:
        raise ValueError(f"no requirements found in {', '.join(unread)}. "
                         "Expected spec.md files with '- **REQ-001**: WHEN ..., THE system SHALL ...'")
    return reqs, bad

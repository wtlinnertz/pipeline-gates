"""Requirement parsing shared by every gate.

Two spec layouts are supported.

Spec Kit (up to v1), one requirement per list item, ID first. A statement may wrap
onto following lines until a blank line, a new list item or a heading:
    - **REQ-001**: WHEN a user submits an order, THE system SHALL return a
      confirmation number.

OpenSpec (after v1), ID in the heading, statement is the paragraph under it:
    ### Requirement: REQ-001 Order submission
    WHEN a user submits an order, THE system SHALL return a confirmation number.

IDs are exactly REQ-ddd or REQ-SEC-ddd. A word that is meant as one but has another
number of digits or another family (REQ-01, req1000, REQ-PERF-001) is reported as
malformed, however it is typed, so it can't slip past the gates unnoticed.

Lint also reports an ID that a spec names and no spec defines, however it is typed, and a
"Requirement:" heading without a requirement. So one in any other layout is reported, not skipped.

A fenced code block is an example. Nothing in it is a requirement, but its IDs count as named.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

ID_RE = re.compile(r"\bREQ-(?:SEC-)?\d{3}\b")

# An ID however it is typed: any letter case, with dashes, spaces or Markdown between its parts.
# An underscore beside it is Markdown too, unless it joins the ID to a longer word (test_REQ_001_x).
_GAP = r"[\s_*`~\\\-\u00ad\u200b-\u2015\u2060\u2212\ufe58\ufe63\uff0d]*"
_START = r"(?<![^\W_])(?<![^\W_]_)(?<![^\W_]__)"
_NAMED_ID = re.compile(rf"{_START}REQ{_GAP}(SEC{_GAP})?(\d{{3}})(?!_*[^\W_])", re.IGNORECASE)
# A word meant as an ID that isn't one: a wrong number, another family with a digit, or in capitals anything else.
_MALFORMED = re.compile(
    rf"{_START}(?:(?i:REQ{_GAP}(?:SEC{_GAP})?(?!\d{{3}}(?![A-Za-z0-9]))\d|REQ[-_](?!SEC[-_]*\d)[A-Z][-\w]*?\d)"
    r"|REQ[-_](?!(?:SEC[-_])?\d{3}(?![-_]?[A-Za-z0-9]))[A-Za-z0-9])[A-Za-z0-9]*(?:[-_][A-Za-z0-9]+)*"
)

_FENCE = re.compile(r"\s*(?:(?:[-*+]|\d+[.)])\s+)*(`{3,}(?!.*`)|~{3,})")
_ITEM_START = re.compile(r"^\s*(?:[-*+]|\d+\.)\s")
_HEADING = re.compile(r"^#{1,6}\s")
_LINE_REQ = re.compile(
    r"^\s*(?:[-*+]|\d+\.)?\s*\**(?P<id>REQ-(?:SEC-)?\d{3})\**\s*[:\-–—]\s*\**\s*(?P<text>.+?)\s*$"
)
_OPENSPEC_HEADING = re.compile(r"^#{2,6}\s*Requirement:\s*(?P<id>REQ-(?:SEC-)?\d{3})\b")
_ANY_HEADING = re.compile(r"[\s>]*(?:(?:[-*+]|\d+[.)])\s+)*#{1,6}[\s*_]*Requirement[\s*_]*:", re.IGNORECASE)

_SECTION = re.compile(r"^##+[ \t]+(.+)$", re.MULTILINE)

# EARS: optional WHILE/WHEN/WHERE preconditions (which may contain commas),
# optional IF ... THEN, then THE <system> SHALL <response>.
EARS = re.compile(
    r"^(?:(?:WHILE|WHEN|WHERE)\s+.+?,\s*)*"
    r"(?:IF\s+.+?,\s*THEN\s+)?"
    r"THE\s+(?P<system>\S.*?)\s+SHALL\s+(?P<response>\S.*)$",
    re.IGNORECASE | re.DOTALL,
)

_PLACEHOLDER = r"(?:<[^<>]*>|\[[^\[\]]*\](?!\())"  # [text](address) is a link
_NOTHING_YET = re.compile(rf"{_PLACEHOLDER}|\b(?:TBD|TBC|TODO)\b", re.IGNORECASE)
_EMPTY_CLAUSE = re.compile(rf"(?:^|,\s*)(?:WHILE|WHEN|WHERE|IF)[\s*]+{_PLACEHOLDER}[\s*]*,\s*(?:WHILE|WHEN|WHERE|IF|THEN|THE)\b",
                           re.IGNORECASE)
_OPEN_POINT = re.compile(r"\b(?:TBD|TBC|NEEDS\s+CLARIFICATION)\b")
_CODE_SPAN = re.compile(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)", re.DOTALL)


def normalize_id(token: str) -> str:
    """REQ_SEC_001 -> REQ-SEC-001."""
    return token.replace("_", "-")


def not_filled_in(ears: re.Match) -> bool:
    """Whether a match of EARS has a part that is still a placeholder, or an open point."""
    text = ears.string.replace("_", " ")  # Markdown's italics would hide a word's end
    system, response = (text[slice(*ears.span(part))] for part in ("system", "response"))
    system = re.split(r",\s*THE\s", system, flags=re.IGNORECASE)[-1]  # a clause may hold a comma and "the"
    return (any(not re.search(r"\w", _NOTHING_YET.sub("", part)) for part in (system, response))
            or bool(_EMPTY_CLAUSE.search(text[:ears.end("system")]) or _OPEN_POINT.search(_CODE_SPAN.sub("", text))))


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


def _read(path: Path) -> tuple[list[str], list[str]]:
    """The file's lines, and the same lines with those of its code blocks left empty."""
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    prose, fence = [], ""
    for line in lines:
        if fence:
            prose.append("")
            if line.strip().startswith(fence) and not line.strip().strip(fence[0]):
                fence = ""
        else:
            opening = _FENCE.match(line)
            fence = opening[1] if opening else ""
            prose.append("" if opening else line)
    return lines, prose


def named_ids(path: Path) -> list[tuple[str, int]]:
    """Each ID in the file, in its usual form, and its line. A malformed word is reported already."""
    return [(f"REQ-{'SEC-' if m[1] else ''}{m[2]}", n) for n, line in enumerate(_read(path)[0], 1)
            for m in _NAMED_ID.finditer(_MALFORMED.sub(".", line))]


def requirement_headings(path: Path) -> list[int]:
    return [n for n, line in enumerate(_read(path)[1], 1) if _ANY_HEADING.match(line)]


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
    raw, lines = _read(path)
    reqs: list[Requirement] = []
    bad: list[Malformed] = []

    for n, line in enumerate(raw, 1):
        for tok in _MALFORMED.findall(line):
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

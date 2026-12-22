"""Traceability: requirement -> passing tests (from JUnit XML) -> commits.

Coverage comes from test RESULTS, not from text in test files: a requirement counts
as covered only if a test case whose name or class name carries its ID ran and
passed. A comment like "# REQ-001" no longer satisfies the gate.
"""

from __future__ import annotations

import re
import subprocess
import xml.etree.ElementTree as ET
from collections import defaultdict
from dataclasses import dataclass, field

from .programs import find_program
from .reqs import ID_RE, Requirement, normalize_id
from .results import JUNIT_ROOTS, matching_files

_REC, _FLD = "\x1e", "\x1f"


@dataclass
class Coverage:
    passed: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)


# In test names the ID is followed by more name (test_REQ_001_returns_x), so a word
# boundary can't be used; instead: no letter/digit before, no digit after.
_TEST_ID = re.compile(r"(?<![A-Za-z0-9])REQ[-_](?:SEC[-_])?\d{3}(?!\d)")


def _ids_in(text: str) -> set[str]:
    return {normalize_id(t) for t in _TEST_ID.findall(text)}


def read_junit(patterns: list[str]) -> dict[str, Coverage]:
    files = matching_files(patterns)
    if not files:
        raise FileNotFoundError(
            f"No JUnit XML found at {patterns}. Run the tests first (pipeline-gates test), "
            "and check [tests] command writes JUnit XML to [tests] junit."
        )
    cov: dict[str, Coverage] = defaultdict(Coverage)
    for f in files:
        try:
            root = ET.parse(f).getroot()
        except ET.ParseError as e:
            raise ValueError(f"{f} is not valid JUnit XML: {e}") from e
        if root.tag not in JUNIT_ROOTS:
            continue
        for case in root.iter("testcase"):
            name = case.get("name", "")
            label = f"{case.get('classname', '')}::{name}".strip(":")
            ids = _ids_in(name) | _ids_in(case.get("classname", ""))
            if not ids:
                continue
            if case.find("skipped") is not None:
                bucket = "skipped"
            elif case.find("failure") is not None or case.find("error") is not None:
                bucket = "failed"
            else:
                bucket = "passed"
            for rid in ids:
                lst = getattr(cov[rid], bucket)
                if label not in lst:
                    lst.append(label)
    return cov


def parse_git_log(log: str) -> dict[str, list[str]]:
    """REQ ID -> short SHAs, from 'Refs:' lines in commit messages.

    A Refs: line that ends with a comma continues on the next line, because squash
    merges and editors wrap long lists.
    """
    refs: dict[str, list[str]] = defaultdict(list)
    for record in filter(None, (r.strip() for r in log.split(_REC))):
        sha, _, body = record.partition(_FLD)
        continuing = False
        for line in body.splitlines():
            text = line.strip()
            if not (continuing or text.lower().startswith("refs:")):
                continue
            for rid in ID_RE.findall(text):
                if sha[:8] not in refs[rid]:
                    refs[rid].append(sha[:8])
            continuing = text.endswith(",")
    return refs


def read_git_log(repo: str = ".") -> str:
    git = find_program("git")
    if not git:
        raise RuntimeError("git not found in a PATH folder outside this repo. "
                           "Install Git, and check that its folder is on PATH.")
    result = subprocess.run(
        [git, "-C", repo, "log", f"--format=%H{_FLD}%B{_REC}"], capture_output=True, text=True
    )
    if result.returncode != 0:
        raise RuntimeError(f"git log failed in '{repo}': {result.stderr.strip()}")
    return result.stdout


def build(reqs: list[Requirement], cov: dict[str, Coverage], commits: dict[str, list[str]],
          require_commits: bool = False):
    rows, failures = [], []
    for r in sorted(reqs, key=lambda x: x.id):
        c = cov.get(r.id, Coverage())
        sha = commits.get(r.id, [])
        if c.failed:
            status = "FAILING TEST"
            failures.append(f"{r.id}: failing test(s): {', '.join(c.failed)}")
        elif not c.passed:
            status = "SKIPPED ONLY" if c.skipped else "NO TEST"
            failures.append(f"{r.id} has no passing test ({r.path}:{r.line})")
        elif require_commits and not sha:
            status = "NO COMMIT"
            failures.append(f"{r.id} has no commit with 'Refs: {r.id}'")
        else:
            status = "OK"
        rows.append((r.id, r.text, c.passed, sha, status))
    orphans = sorted(set(cov) - {r.id for r in reqs})
    return rows, failures, orphans


def render(rows, orphans) -> str:
    out = ["# Requirements traceability matrix", "",
           "| Requirement | Statement | Passing tests | Commits | Status |",
           "| --- | --- | --- | --- | --- |"]
    for rid, text, tests, sha, status in rows:
        short = (text[:77] + "...") if len(text) > 80 else text
        out.append(f"| {rid} | {short.replace('|', '/')} | {'<br>'.join(tests) or '-'} "
                   f"| {', '.join(sha) or '-'} | {status} |")
    if orphans:
        out += ["", "Tests reference IDs that no spec defines: " + ", ".join(orphans)]
    return "\n".join(out) + "\n"

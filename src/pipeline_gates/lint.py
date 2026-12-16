"""EARS lint: every requirement is valid EARS, IDs are well formed and unique."""

from __future__ import annotations

from collections import defaultdict

from .reqs import EARS, Malformed, Requirement


def lint(reqs: list[Requirement], bad: list[Malformed]) -> list[str]:
    errors: list[str] = []
    for m in bad:
        errors.append(
            f"{m.path}:{m.line}: '{m.token}' is not a valid ID. Use REQ-ddd or REQ-SEC-ddd (three digits)."
        )
    seen: dict[str, list[str]] = defaultdict(list)
    for r in reqs:
        seen[r.id].append(f"{r.path}:{r.line}")
        if not r.text:
            errors.append(f"{r.path}:{r.line}: {r.id} has no requirement text.")
        elif not EARS.match(r.text):
            errors.append(
                f"{r.path}:{r.line}: {r.id} is not EARS. Expected e.g. "
                f"'WHEN <trigger>, THE <system> SHALL <response>'. Got: {r.text[:80]}"
            )
    for rid, places in sorted(seen.items()):
        if len(places) > 1:
            errors.append(f"{rid} is defined more than once: {', '.join(places)}")
    return errors

"""EARS lint: every requirement was read, is valid EARS and filled in, and IDs are well formed and unique."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from .reqs import (EARS, Malformed, Requirement, named_ids, not_filled_in, parse_file, requirement_headings,
                   spec_files)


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
        elif not (ears := EARS.match(r.text)):
            errors.append(
                f"{r.path}:{r.line}: {r.id} is not EARS. Expected e.g. "
                f"'WHEN <trigger>, THE <system> SHALL <response>'. Got: {r.text[:80]}"
            )
        elif not_filled_in(ears):
            errors.append(
                f"{r.path}:{r.line}: {r.id} is not filled in. Replace each part that is only a placeholder, "
                f"and settle what is TBD, TBC or NEEDS CLARIFICATION. Got: {r.text[:80]}"
            )
    for rid, places in sorted(seen.items()):
        if len(places) > 1:
            errors.append(f"{rid} is defined more than once: {', '.join(places)}")
    return errors


def unread(roots: list[str], configured: list[str]) -> list[str]:
    """The IDs and requirement headings in `roots` that no requirement was read from.

    `configured`: the settings file's roots. Their IDs are known too.
    """
    files = spec_files(roots)
    read = {f: parse_file(f)[0] for f in files + spec_files([r for r in configured if Path(r).exists()])}
    known = {r.id for reqs in read.values() for r in reqs}
    errors: list[str] = []
    places: dict[str, dict[str, None]] = defaultdict(dict)  # a dict keeps the order and each place once
    for f in files:
        for n in requirement_headings(f):
            if n not in {r.line for r in read[f]}:
                errors.append(f"{f}:{n}: no requirement was read from this heading. "
                              "Write '### Requirement: ', an ID and a name, with the statement under it.")
        for rid, n in named_ids(f):
            if rid not in known:
                places[rid][f"{f}:{n}"] = None
    for rid, where in sorted(places.items()):
        errors.append(f"{rid} is named, but no requirement with that ID was read: {', '.join(where)}. Write it as "
                      f"'- **{rid}**: <statement>' or '### Requirement: {rid} <name>', or take the ID out.")
    return errors

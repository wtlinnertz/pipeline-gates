"""The JUnit result files that [tests] junit matches."""

from __future__ import annotations

import glob
import os
import stat
import xml.etree.ElementTree as ET
from pathlib import Path

from .programs import _repo_root

JUNIT_ROOTS = ("testsuite", "testsuites")


def matching_files(patterns: list[str]) -> list[str]:
    return sorted({f for p in patterns for f in glob.glob(p, recursive=True)})


def _is_result(path: str) -> bool:
    """A regular file that is XML with a JUnit root. OSError when that cannot be checked."""
    if not stat.S_ISREG(os.stat(path).st_mode):  # never open a folder, pipe or device
        return False
    try:
        return ET.parse(path).getroot().tag in JUNIT_ROOTS
    except (ET.ParseError, ValueError, LookupError):  # the last two: an encoding Python does not support
        return False


def _link_before_dot_dot(here: str, match: str) -> bool:
    """Elsewhere than Windows `..` applies after links, so the text of `link/..` alone hides the link."""
    parts = Path(match).parts
    last = max((i for i, part in enumerate(parts) if part == ".."), default=0)
    return os.name != "nt" and any(os.path.islink(os.path.join(here, *parts[:i])) for i in range(1, last + 1))


def clear_results(patterns: list[str]) -> int:
    """Delete the result files that match, and return how many. All are checked before any is deleted."""
    repo = os.path.join(os.path.realpath(_repo_root()), "")  # ends in a separator
    here = os.path.realpath(os.getcwd())
    targets: dict[str, str] = {}
    for match in matching_files(patterns):
        try:
            target = os.path.realpath(match, strict=True)
            if not _is_result(target):
                continue
        except OSError as e:
            raise RuntimeError(f"{match} could not be checked: {e}. "
                               "Nothing was deleted and the test command did not run.") from e
        # Where the pattern says the file is, had no part of the way there been a link.
        written = os.path.normcase(os.path.normpath(os.path.join(here, match)))
        # startswith on the real paths, not is_relative_to: two folders can differ in letter case only.
        if os.path.normcase(target) != written or not target.startswith(repo) or _link_before_dot_dot(here, match):
            raise RuntimeError(
                f"{match} is a JUnit result file that is outside this repo or is reached through a link. "
                "Nothing was deleted and the test command did not run. Remove it, or make [tests] junit match "
                "only result files in this repo, by their real path.")
        targets[target] = match

    removed = 0
    for target, match in targets.items():
        try:
            os.remove(target)
        except FileNotFoundError:
            continue
        except OSError as e:
            raise RuntimeError(
                f"{match} could not be deleted: {e}. {removed} old result file(s) were already deleted. "
                "The test command did not run. Close any program that uses the file, check its permissions, "
                "then run the gate again.") from e
        removed += 1
    return removed


def has_results(patterns: list[str]) -> bool:
    return any(_is_result(match) for match in matching_files(patterns))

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


def clear_results(patterns: list[str]) -> int:
    """Delete the result files that match, and return how many. All are checked before any is deleted."""
    repo = os.path.normcase(os.path.realpath(_repo_root()))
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
        if os.path.normcase(target) != written or not Path(written).is_relative_to(repo):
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

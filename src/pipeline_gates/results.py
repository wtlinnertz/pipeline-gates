"""The JUnit result files that [tests] junit matches, and what their test cases prove."""

from __future__ import annotations

import glob
import os
import stat
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from pathlib import Path

from .programs import _repo_root

JUNIT_ROOTS = ("testsuite", "testsuites")
# NUnit 3, NUnit 2 (Pester writes it too), xUnit.net, TestNG and Visual Studio's TRX
_OTHER_RESULT_ROOTS = ("test-run", "test-results", "assemblies", "testng-results", "TestRun")
_NOT_RUN = ("notrun", "disabled")  # GoogleTest and CTest write only this status for a disabled test
_FAILED = ("fail", "failed")


def matching_files(patterns: list[str]) -> list[str]:
    return sorted({f for p in patterns for f in glob.glob(p, recursive=True)})


def is_regular(path: str) -> bool:
    return stat.S_ISREG(os.stat(path).st_mode)


def read_result(path: str) -> ET.Element | None:
    """The root of a JUnit result file, or None for a match that holds no test results.

    ValueError if a regular file cannot be read as XML or holds results in another format, OSError if it cannot be
    opened.
    """
    if not is_regular(path):  # never open a folder, pipe or device
        return None
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, ValueError, LookupError) as e:  # the last two: an encoding Python does not support
        raise ValueError(f"{path} can't be read as XML: {e}. If it is an old result, delete it. "
                         "If the test command wrote it, look for a crash there. "
                         "If it is something else, make [tests] junit match only result files.") from e
    name = root.tag.rpartition("}")[2]  # without the XML namespace, which TRX has
    if name in _OTHER_RESULT_ROOTS:
        raise ValueError(f"{path} holds test results in another format (its XML root is <{name}>), and the gates read "
                         "only JUnit XML. Make the test command write JUnit XML there. If the same tests are in a JUnit "
                         "file too, make [tests] junit leave it out. If it is an old result, delete it.")
    return root if root.tag in JUNIT_ROOTS else None


def _is_result(path: str) -> bool:
    try:
        return read_result(path) is not None
    except ValueError:
        return False


def _outcome(case: ET.Element) -> str:
    if case.find("skipped") is not None:
        return "skipped"
    if case.find("failure") is not None or case.find("error") is not None or case.get("status") in _FAILED:
        return "failed"
    if case.get("status") in _NOT_RUN or case.find("properties/property[@name='fail']") is not None:
        return "skipped"  # the property: Playwright's mark on a test that is expected to fail, and did
    return "passed"


def _has_jest_todo(suite: ET.Element) -> bool:
    """jest-junit writes a test.todo like a passed test, with the time "0", but leaves it out of the suite's count.

    The time is needed too, because a low count alone doesn't say that a test did not run.
    """
    cases = suite.findall("testcase")
    count = suite.get("tests", "")
    return (count.isdecimal() and int(count) < len(cases)
            and any(c.get("time") == "0" and _outcome(c) == "passed" for c in cases))


def read_cases(root: ET.Element, path: str) -> Iterator[tuple[str, str, str]]:
    """(class name, name, outcome) of each test case; the outcome is passed, failed or skipped.

    After the last one, ValueError if the file shows a failure outside any test case, or a test that did not run
    and has no mark.
    """
    for case in root.iter("testcase"):
        yield case.get("classname", ""), case.get("name", ""), _outcome(case)
    for suite in (e for e in root.iter() if e.tag in JUNIT_ROOTS):
        if suite.find("failure") is not None or suite.find("error") is not None:
            raise ValueError(f"{path} shows a failure outside any test case. Look for a test suite that crashed.")
        # Surefire's count is too low as well when it reruns failing tests, but its root is one testsuite.
        if root.tag == "testsuites" and _has_jest_todo(suite):
            raise ValueError(f"{path} lists more tests than it says were run, as jest-junit does for test.todo. "
                             "The gates can't tell which one did not run. "
                             "Use test.skip in place of test.todo: it is marked in the file.")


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

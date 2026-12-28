"""Tests for pipeline-gates. Synthetic data only.

Run: python -m pytest
"""

import glob
import io
import itertools
import json
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import textwrap
import unittest
import xml.etree.ElementTree as ET
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

# Git sets these for its hooks. A test's own git must not follow them into the repo that runs the tests.
for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR"):
    os.environ.pop(name, None)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pipeline_gates import __version__, cli, mermaid, programs  # noqa: E402
from pipeline_gates.config import load_config  # noqa: E402
from pipeline_gates.lint import lint  # noqa: E402
from pipeline_gates.reqs import load, parse_file  # noqa: E402
from pipeline_gates.rtm import build, parse_git_log, read_junit  # noqa: E402

SPECKIT = """# Feature spec
- **REQ-001**: WHEN a user submits an order, THE system SHALL return a confirmation number.
- REQ-SEC-001: IF a session token is expired, THEN THE system SHALL reject the request.
- **REQ-002**: WHILE maintenance mode is on, WHEN a user logs in, THE system SHALL show a banner.
"""

OPENSPEC = """# Orders
### Requirement: REQ-001 Order submission
WHEN a user submits an order, THE system SHALL return a confirmation
number within two seconds.

#### Scenario: Valid order
- WHEN a valid order is submitted
- THEN a confirmation number is returned
"""


def write(base: Path, rel: str, text: str) -> Path:
    p = base / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def junit(cases: list[tuple[str, str]]) -> str:
    """cases: (name, outcome) where outcome is pass | fail | skip | error."""
    body = []
    for name, outcome in cases:
        inner = {"pass": "", "fail": "<failure message='x'/>", "skip": "<skipped/>", "error": "<error message='x'/>"}[outcome]
        body.append(f'<testcase classname="tests.test_orders" name="{name}">{inner}</testcase>')
    return f'<?xml version="1.0"?><testsuites><testsuite name="s">{"".join(body)}</testsuite></testsuites>'


UNREADABLE = {
    "empty": "",
    "broken-off": "<testsuite><testcase",
    "after-the-root": "<testsuite/>killed",
    "not-xml": "1 passed",
    "unknown-encoding": '<?xml version="1.0" encoding="nope"?><testsuite/>',
    "multi-byte": '<?xml version="1.0" encoding="shift_jis"?><testsuite/>',
}
# The least that each format holds for one failed test, by its XML root.
OTHER_FORMATS = {
    "test-run": '<test-run result="Failed" failed="1"><test-case name="REQ-001 a" result="Failed"/></test-run>',
    "test-results": '<test-results failures="1"><test-case name="REQ-001 a" success="False"/></test-results>',
    "assemblies": '<assemblies><assembly failed="1"><collection><test name="REQ-001 a" result="Fail"/></collection></assembly></assemblies>',
    "testng-results": '<testng-results failed="1"><suite><test-method name="REQ-001 a" status="FAIL"/></suite></testng-results>',
    "TestRun": '<TestRun xmlns="http://microsoft.com/schemas/VisualStudio/TeamTest/2010"><ResultSummary outcome="Failed"/></TestRun>',
}
ADVICE = ("If it is an old result, delete it", "If the test command wrote it, look for a crash there",
          "make [tests] junit match only result files")


@contextmanager
def cwd(path: Path):
    old = os.getcwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(old)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def lint_text(self, text: str) -> list[str]:
        reqs, bad = parse_file(write(self.tmp, "spec.md", text))
        return lint(reqs, bad)

    def gates(self, *argv: str, where: Path | None = None) -> tuple[int, str, str]:
        """Run the command line in the temp folder, or in `where`: (exit status, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with cwd(where or self.tmp), redirect_stdout(out), redirect_stderr(err):
            try:
                code = cli.main(list(argv))
            except SystemExit as e:  # argparse: --version and usage errors
                code = e.code
        return code, out.getvalue(), err.getvalue()

    def link(self, at: Path, to: Path) -> None:
        """A folder link: a symlink, or on Windows a junction, which needs no special rights."""
        if os.name == "nt":
            import _winapi
            _winapi.CreateJunction(str(to), str(at))
            self.addCleanup(os.rmdir, at)
        else:
            os.symlink(to, at)
            self.addCleanup(os.unlink, at)

    def symlink(self, at: Path, to: Path) -> None:
        at.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.symlink(to, at)
        except OSError as e:
            self.skipTest(f"no symlinks here: {e}")
        self.addCleanup(os.unlink, at)


def program(folder: Path, name: str) -> Path:
    """An executable file standing in for a program."""
    path = write(folder, name, "")
    path.chmod(0o755)
    return path


GIT = "git.exe" if os.name == "nt" else "git"
NODE = "node.exe" if os.name == "nt" else "node"


class Lookup(Base):
    """find_program. self.tmp is the repo and the current folder; `outside` is not part of it."""

    def setUp(self):
        super().setUp()
        self.outside = Path(tempfile.mkdtemp())
        self.real = program(self.outside / "real", GIT)
        (self.outside / "other").mkdir()

    def find(self, *entries, where: Path | None = None) -> str | None:
        with mock.patch.dict(os.environ, {"PATH": os.pathsep.join(map(str, entries))}), cwd(where or self.tmp):
            return programs.find_program("git")

    def assert_skipped(self, *entries, where: Path | None = None):
        self.assertEqual(self.find(*entries, self.real.parent, where=where), str(self.real))
        self.assertIsNone(self.find(*entries, where=where))

    def test_REQ_SEC_507_a_program_in_the_repo_root_is_not_found(self):
        program(self.tmp, GIT)
        for value in ("1", None):
            with self.subTest(variable=value), mock.patch.dict(os.environ):
                os.environ.pop("NoDefaultCurrentDirectoryInExePath", None)
                if value:
                    os.environ["NoDefaultCurrentDirectoryInExePath"] = value
                self.assert_skipped()

    def test_REQ_SEC_507_empty_dot_and_repo_root_entries_are_skipped(self):
        program(self.tmp, GIT)
        for entry in ("", ".", self.tmp):
            with self.subTest(entry=entry):
                self.assert_skipped(entry)

    def test_REQ_SEC_507_a_repo_subfolder_is_skipped_however_it_is_written(self):
        program(self.tmp / "bin", GIT)
        dotted = self.outside / "other" / ".." / ".." / self.tmp.name / "bin"
        for entry in ("bin", self.tmp / "bin", dotted):
            with self.subTest(entry=entry):
                self.assert_skipped(entry)

    def test_REQ_SEC_507_a_relative_entry_that_leads_outside_is_skipped(self):
        program(self.outside / "other", GIT)
        self.assert_skipped(os.path.relpath(self.outside / "other", self.tmp))

    def test_REQ_SEC_507_a_folder_linked_into_the_repo_is_skipped(self):
        program(self.tmp / "bin", GIT)
        self.link(self.outside / "into", self.tmp / "bin")
        self.assert_skipped(self.outside / "into")

    def test_REQ_SEC_507_a_link_in_the_repo_is_skipped_even_if_it_leads_out(self):
        program(self.outside / "other", GIT)
        self.link(self.tmp / "out", self.outside / "other")
        self.link(self.outside / "chain", self.tmp / "out")
        for entry in (self.tmp / "out", self.outside / "chain"):
            with self.subTest(entry=entry):
                self.assert_skipped(entry)

    def test_REQ_SEC_507_the_whole_repo_counts_from_a_subfolder(self):
        program(self.tmp / "bin", GIT)
        (self.tmp / "sub").mkdir()
        self.link(self.outside / "cwdlink", self.tmp / "sub")
        for marker in ("folder", "file"):
            dot_git = self.tmp / ".git"
            dot_git.mkdir() if marker == "folder" else dot_git.write_text("gitdir: x")
            for where in (self.tmp / "sub", self.outside / "cwdlink"):
                with self.subTest(marker=marker, where=where.name):
                    self.assert_skipped(self.tmp / "bin", where=where)
            dot_git.rmdir() if marker == "folder" else dot_git.unlink()

    def test_REQ_SEC_507_a_program_link_into_the_repo_is_skipped(self):
        program(self.tmp / "t", "tool")
        program(self.outside / "other", "tool")
        self.symlink(self.outside / "plink" / GIT, self.tmp / "t" / "tool")
        self.symlink(self.tmp / "l" / GIT, self.outside / "other" / "tool")
        self.symlink(self.outside / "plink2" / GIT, self.tmp / "l" / GIT)
        self.link(self.outside / "tools", self.tmp / "l")
        for entry in ("plink", "plink2", "tools"):
            with self.subTest(entry=entry):
                self.assert_skipped(self.outside / entry)

    def test_REQ_SEC_507_a_program_link_outside_the_repo_is_returned_as_written(self):
        self.symlink(self.outside / "good" / GIT, self.real)
        self.assertEqual(self.find(self.outside / "good"), str(self.outside / "good" / GIT))

    def test_REQ_SEC_507_a_link_loop_counts_as_not_found(self):
        a, b = self.outside / "a", self.outside / "b"
        if os.name == "nt":  # a junction needs its target to exist when it is made
            a.mkdir()
            self.link(b, a)
            a.rmdir()
            self.link(a, b)
        else:
            self.link(a, b)
            self.link(b, a)
        self.assert_skipped(a)
        isfile, access = os.path.isfile, os.access
        looped = str(a / GIT)
        with mock.patch.object(programs.os.path, "isfile", lambda p: p == looped or isfile(p)), \
                mock.patch.object(programs.os, "access", lambda p, m: p == looped or access(p, m)):
            self.assert_skipped(a)

    def test_REQ_SEC_507_a_candidate_that_cannot_be_resolved_is_skipped(self):
        broken = str(program(self.outside / "other", GIT))
        realpath = os.path.realpath

        def fail_for_one(path, **kwargs):
            if str(path) == broken:
                raise OSError("cannot resolve")
            return realpath(path, **kwargs)

        with mock.patch.object(programs.os.path, "realpath", fail_for_one):
            self.assertEqual(self.find(self.outside / "other", self.real.parent), str(self.real))

    def test_REQ_SEC_507_a_program_whose_resolved_path_is_in_the_repo_is_skipped(self):
        program(self.outside / "other", GIT)
        inside = str(program(self.tmp / "bin", GIT))
        outside = str(self.outside / "other" / GIT)
        realpath = os.path.realpath

        def into_the_repo(path, **kwargs):  # as for a Windows subst drive, which is not a readable link
            return inside if str(path) == outside else realpath(path, **kwargs)

        with mock.patch.object(programs.os.path, "realpath", into_the_repo):
            self.assert_skipped(self.outside / "other")

    def test_REQ_SEC_507_the_current_folder_is_resolved_before_the_repo_is_looked_for(self):
        (self.tmp / ".git").mkdir()
        (self.tmp / "sub").mkdir()
        self.link(self.outside / "cwdlink", self.tmp / "sub")
        with mock.patch.object(programs.os, "getcwd", return_value=str(self.outside / "cwdlink")):
            self.assertEqual(programs._repo_root(), Path(os.path.realpath(self.tmp)))

    def test_REQ_SEC_507_a_folder_windows_cannot_read_as_a_link_does_not_hide_a_program(self):
        folder = str(self.real.parent)
        readlink = os.readlink

        def not_a_link(path):  # what Windows raises for a reparse point of another kind
            if str(path) == folder:
                raise ValueError("not a symbolic link")
            return readlink(path)

        with mock.patch.object(programs.os, "readlink", not_a_link):
            self.assertEqual(self.find(folder), str(self.real))

    def test_REQ_SEC_507_a_folder_or_a_file_that_cannot_run_is_skipped(self):
        (self.outside / "isdir" / GIT).mkdir(parents=True)
        self.assert_skipped(self.outside / "isdir")
        if os.name != "nt":
            write(self.outside / "noexec", GIT, "").chmod(0o644)
            self.assert_skipped(self.outside / "noexec")

    @unittest.skipUnless(os.name == "nt", "Windows file names")
    def test_REQ_SEC_507_only_an_exe_counts_on_windows(self):
        for name in ("git.cmd", "git.bat", "git.exe.cmd", "git"):
            with self.subTest(name):
                self.assert_skipped(program(self.outside / f"only-{name}", name).parent)

    @unittest.skipUnless(os.name == "nt", "Windows drives")
    def test_REQ_SEC_507_an_entry_without_a_drive_is_skipped(self):
        program(self.outside / "other", GIT)
        self.assert_skipped(str(self.outside / "other")[2:])


class ParsingAndLint(Base):
    def test_REQ_510_valid_speckit_spec_passes(self):
        self.assertEqual(self.lint_text(SPECKIT), [])

    def test_REQ_502_openspec_statement_wrapped_over_two_lines_is_joined_and_passes(self):
        reqs, _ = parse_file(write(self.tmp, "spec.md", OPENSPEC))
        self.assertEqual(reqs[0].text.endswith("within two seconds."), True)
        self.assertEqual(self.lint_text(OPENSPEC), [])

    def test_REQ_500_REQ_501_speckit_statement_wrapped_over_two_lines_is_joined_and_passes(self):
        text = "- **REQ-001**: WHEN a user submits an order, THE system SHALL return a\n  confirmation number.\n- REQ-002: THE system SHALL log it.\n"
        reqs, _ = parse_file(write(self.tmp, "spec.md", text))
        self.assertEqual(reqs[0].text, "WHEN a user submits an order, THE system SHALL return a confirmation number.")
        self.assertEqual(len(reqs), 2)

    def test_REQ_510_commas_inside_a_precondition_are_valid_ears(self):
        text = "- REQ-001: WHEN a user submits name, email, and address, THE system SHALL create an account.\n"
        self.assertEqual(self.lint_text(text), [])

    def test_REQ_510_every_clause_type_in_any_letter_case_is_accepted(self):
        text = ("- REQ-001: WHERE exports are on, THE system SHALL do A.\n"
                "- REQ-002: WHILE it is busy, WHEN a user logs in, THE system SHALL do B.\n"
                "- REQ-003: IF a token is old, THEN THE system SHALL do C.\n"
                "- REQ-004: when an order arrives, the system shall do D.\n")
        reqs, bad = parse_file(write(self.tmp, "spec.md", text))
        self.assertEqual((len(reqs), lint(reqs, bad)), (4, []))

    def test_REQ_509_non_ears_statement_fails(self):
        self.assertEqual(len(self.lint_text("- REQ-001: Orders should be fast.\n")), 1)

    def test_REQ_509_shall_without_system_subject_fails(self):
        self.assertEqual(len(self.lint_text("- REQ-001: WHEN an order arrives, SHALL save it.\n")), 1)

    def test_REQ_504_REQ_513_malformed_ids_fail_instead_of_being_skipped(self):
        for bad in ("REQ-01", "REQ-1000", "REQ-PERF-001", "REQ-SEC-01"):
            with self.subTest(bad=bad):
                errors = self.lint_text(f"- REQ-001: THE system SHALL do A.\n- {bad}: THE system SHALL do B.\n")
                self.assertTrue(any(bad in e for e in errors), errors)

    def test_REQ_503_REQ_504_four_digit_id_is_not_read_as_three_digit_id(self):
        reqs, bad = parse_file(write(self.tmp, "spec.md", "- REQ-1000: THE system SHALL do A.\n"))
        self.assertEqual(reqs, [])
        self.assertEqual([b.token for b in bad], ["REQ-1000"])

    def test_REQ_512_duplicate_ids_fail(self):
        errors = self.lint_text("- REQ-001: THE system SHALL do A.\n- REQ-001: THE system SHALL do B.\n")
        self.assertTrue(any("more than once" in e for e in errors))

    def test_REQ_506_missing_spec_root_raises(self):
        with self.assertRaises(FileNotFoundError):
            load([str(self.tmp / "nope")])

    def test_REQ_504_malformed_ids_carry_their_file_and_line(self):
        path = write(self.tmp, "spec.md", "# Spec\n\n- REQ-01: THE system SHALL do A.\nSee REQ_PERF_001.\n")
        _, bad = parse_file(path)
        self.assertEqual([(b.token, b.path, b.line) for b in bad],
                         [("REQ-01", str(path), 3), ("REQ_PERF_001", str(path), 4)])

    def test_REQ_505_folder_roots_are_searched_for_spec_md_and_file_roots_are_read(self):
        for rel, rid in (("root/a/spec.md", "REQ-001"), ("root/b/c/spec.md", "REQ-002"),
                         ("root/notes.md", "REQ-003"), ("other.md", "REQ-004")):
            write(self.tmp, rel, f"- {rid}: THE system SHALL do A.\n")
        reqs, _ = load([str(self.tmp / "root"), str(self.tmp / "other.md")])
        self.assertEqual([r.id for r in reqs], ["REQ-001", "REQ-002", "REQ-004"])


class Traceability(Base):
    def setUp(self):
        super().setUp()
        write(self.tmp, "specs/a/spec.md",
              "- REQ-001: THE system SHALL do A.\n- REQ-SEC-001: THE system SHALL do B.\n")
        self.reqs, _ = load([str(self.tmp / "specs")])

    def cov(self, cases):
        write(self.tmp, "test-results/junit.xml", junit(cases))
        return read_junit([str(self.tmp / "test-results/*.xml")])

    def statuses(self, cases, commits=None, require_commits=False):
        rows, failures, orphans = build(self.reqs, self.cov(cases), commits or {}, require_commits)
        return {r[0]: r[4] for r in rows}, failures, orphans

    def test_REQ_523_REQ_554_passing_tests_cover_both_requirements(self):
        st, failures, _ = self.statuses([("test_REQ_001_does_a", "pass"), ("test_REQ_SEC_001_does_b", "pass")])
        self.assertEqual(st, {"REQ-001": "OK", "REQ-SEC-001": "OK"})
        self.assertEqual(failures, [])

    def test_REQ_524_failing_test_fails_the_gate(self):
        st, failures, _ = self.statuses([("test_REQ_001_does_a", "fail"), ("test_REQ_SEC_001_does_b", "pass")])
        self.assertEqual(st["REQ-001"], "FAILING TEST")
        self.assertEqual(len(failures), 1)

    def test_REQ_525_skipped_only_does_not_count_as_coverage(self):
        st, _, _ = self.statuses([("test_REQ_001_does_a", "skip"), ("test_REQ_SEC_001_does_b", "pass")])
        self.assertEqual(st["REQ-001"], "SKIPPED ONLY")

    def test_REQ_524_errored_test_counts_as_failing(self):
        st, _, _ = self.statuses([("test_REQ_001_does_a", "error"), ("test_REQ_SEC_001_does_b", "pass")])
        self.assertEqual(st["REQ-001"], "FAILING TEST")

    def test_REQ_525_comment_in_a_test_file_no_longer_counts(self):
        write(self.tmp, "tests/test_x.py", "# Covers REQ-001 and REQ-SEC-001\ndef test_something(): pass\n")
        st, _, _ = self.statuses([("test_something", "pass")])
        self.assertEqual(st, {"REQ-001": "NO TEST", "REQ-SEC-001": "NO TEST"})

    def test_REQ_523_four_digit_test_id_is_not_read_as_three_digits(self):
        cov = self.cov([("test_REQ_1000_x", "pass")])
        self.assertNotIn("REQ-100", cov)

    def test_REQ_523_js_style_names_and_class_names_count(self):
        st, _, _ = self.statuses([("REQ-001 returns confirmation", "pass"), ("REQ-SEC-001: rejects expired token", "pass")])
        self.assertEqual(set(st.values()), {"OK"})

    def test_REQ_530_orphan_ids_reported(self):
        _, _, orphans = self.statuses([("test_REQ_001_a", "pass"), ("test_REQ_SEC_001_b", "pass"), ("test_REQ_999_c", "pass")])
        self.assertEqual(orphans, ["REQ-999"])

    def test_REQ_521_missing_junit_raises_with_guidance(self):
        with self.assertRaises(FileNotFoundError) as ctx:
            read_junit([str(self.tmp / "none/*.xml")])
        self.assertIn("Run the tests first", str(ctx.exception))

    def test_REQ_526_refs_lines_including_squash_bullets_map_to_shas(self):
        log = ("aaaaaaaa1111\x1ffeat: add A (#12)\n\n* feat: add A\n\n  Refs: REQ-001\n\nRefs: REQ-SEC-001\n\x1e"
               "bbbbbbbb2222\x1fchore: tidy\n\nRefs: REQ-SEC-001, REQ-1000\n\x1e")
        refs = parse_git_log(log)
        self.assertEqual(refs["REQ-001"], ["aaaaaaaa"])
        self.assertEqual(refs["REQ-SEC-001"], ["aaaaaaaa"])
        self.assertNotIn("REQ-100", refs)

    def test_REQ_526_refs_starts_the_line_in_any_letter_case(self):
        refs = parse_git_log("dddddddd4444\x1ffeat: d\n\n  REFS: REQ-001\nsee Refs: REQ-002\n\x1e")
        self.assertEqual(refs, {"REQ-001": ["dddddddd"]})

    def test_REQ_527_refs_line_ending_in_comma_continues_on_next_lines(self):
        # A squash merge of a PR description wraps long Refs: lines.
        log = ("cccccccc3333\x1ffeat: big (#3)\n\nRefs: REQ-SEC-001, REQ-SEC-002,\nREQ-001, REQ-002,\n"
               "  REQ-003\nREQ-004 is mentioned in prose, not referenced\n\x1e")
        refs = parse_git_log(log)
        for rid in ("REQ-SEC-001", "REQ-SEC-002", "REQ-001", "REQ-002", "REQ-003"):
            with self.subTest(rid=rid):
                self.assertEqual(refs[rid], ["cccccccc"])
        self.assertNotIn("REQ-004", refs)

    def refs(self, *lines: str) -> dict[str, list[str]]:
        return parse_git_log("eeeeeeee5555\x1ffeat: e\n\n" + "\n".join(lines) + "\n\x1e")

    def test_REQ_526_a_refs_line_with_anything_else_does_not_count(self):
        for line in ("Refs: REQ-001 is not done", "Refs: see REQ-001", "Refs: REQ-001.", "Refs: REQ-001, #12",
                     "Refs: REQ-001, REQ-01", "Refs: REQ-001, REQ-1000", "Refs: REQ-001,, REQ-002", "Refs: REQ-001 and REQ-002",
                     "Refs: REQ-001REQ-002", "Refs: , REQ-001", "Refs: REQ_001, REQ-002"):
            with self.subTest(line=line):
                self.assertEqual(self.refs(line, "Refs: REQ-003"), {"REQ-003": ["eeeeeeee"]})

    def test_REQ_526_commas_and_spaces_separate_ids(self):
        for line in ("Refs: REQ-001, REQ-SEC-002", "Refs:REQ-001,REQ-SEC-002", "Refs: REQ-001 REQ-SEC-002",
                     "Refs: REQ-001 , REQ-SEC-002,", "Refs:  REQ-001  REQ-SEC-002 ,"):
            with self.subTest(line=line):
                self.assertEqual(set(self.refs(line)), {"REQ-001", "REQ-SEC-002"})

    def test_REQ_527_a_list_ends_at_the_first_line_that_breaks_the_rule(self):
        for line in ("REQ-003 and more,", "REQ-003.", "", "see REQ-003,"):
            with self.subTest(line=line):
                self.assertEqual(set(self.refs("Refs: REQ-001,", "REQ-002,", line, "REQ-004")), {"REQ-001", "REQ-002"})

    def test_REQ_527_a_line_that_does_not_count_starts_no_list(self):
        self.assertEqual(self.refs("Refs: REQ-001 and more,", "REQ-002"), {})

    def test_REQ_527_a_refs_line_can_follow_a_comma(self):
        self.assertEqual(set(self.refs("Refs: REQ-001,", "Refs: REQ-002,", "REQ-003")), {"REQ-001", "REQ-002", "REQ-003"})

    def test_REQ_528_require_commits_flags_untraced_requirement(self):
        st, failures, _ = self.statuses([("test_REQ_001_a", "pass"), ("test_REQ_SEC_001_b", "pass")],
                                        commits={"REQ-001": ["aaaaaaaa"]}, require_commits=True)
        self.assertEqual(st["REQ-SEC-001"], "NO COMMIT")
        self.assertEqual(len(failures), 1)
        for part in ("REQ-SEC-001 has no commit", "changes a file", "'Refs:' line that holds only IDs"):
            self.assertIn(part, failures[0])

    def test_REQ_523_an_id_only_in_the_class_name_counts(self):
        write(self.tmp, "test-results/junit.xml",
              '<testsuite><testcase classname="Test_REQ_001" name="test_a"/></testsuite>')
        self.assertEqual(read_junit([str(self.tmp / "test-results/*.xml")])["REQ-001"].passed, ["Test_REQ_001::test_a"])

    def test_REQ_523_an_id_in_the_parameters_does_not_count(self):
        for name in ("test_a[REQ-001]", "test_a[REQ_001]", "test_a[x]REQ-001]", "test_a[x[REQ-001]]", "test_a[REQ-001[x]]",
                     "test_a[x REQ-001]", "test_a[x&#10;REQ-001]"):  # &#10;: XML reads a plain line break as a space
            with self.subTest(name=name):
                self.assertNotIn("REQ-001", self.cov([(name, "pass")]))

    def test_REQ_523_an_id_before_the_parameters_or_in_the_class_name_counts(self):
        self.assertEqual(set(self.cov([("test_REQ_001_x[REQ-002]", "pass")])), {"REQ-001"})
        write(self.tmp, "test-results/junit.xml",
              '<testsuite><testcase classname="Test_REQ_001" name="test_a[x]"/></testsuite>')
        self.assertEqual(set(read_junit([str(self.tmp / "test-results/*.xml")])), {"REQ-001"})

    def test_REQ_523_other_brackets_count(self):
        for name in ("[REQ-001] greets", "greets [REQ-001]", "REQ-001[windows]", "test_a[x] REQ-001", "test a[REQ-001]"):
            with self.subTest(name=name):
                self.assertIn("REQ-001", self.cov([(name, "pass")]))

    def test_REQ_523_a_failing_test_does_not_fail_the_requirement_in_its_parameters(self):
        st, _, _ = self.statuses([("test_REQ_001_a", "pass"), ("test_REQ_SEC_001_b", "pass"), ("test_c[REQ-001]", "fail")])
        self.assertEqual(st["REQ-001"], "OK")

    def test_REQ_530_an_undefined_id_in_the_parameters_is_not_reported(self):
        _, _, orphans = self.statuses([("test_REQ_001_a[REQ-999]", "pass")])
        self.assertEqual(orphans, [])

    def test_REQ_523_the_result_file_of_a_real_parametrized_run(self):
        write(self.tmp, "test_p.py", "import pytest\n\n@pytest.mark.parametrize('x', ['REQ-002', 'a]b\\nREQ-003', "
              "pytest.param(1, id='REQ-004')])\ndef test_REQ_001_x(x):\n    pass\n")
        run = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--rootdir", ".",
                              "--junitxml=test-results/junit.xml", "test_p.py"], cwd=self.tmp, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        cov = read_junit([str(self.tmp / "test-results/*.xml")])
        self.assertEqual({rid: len(c.passed) for rid, c in cov.items()}, {"REQ-001": 3})


class CleanStart(Base):
    """The test gate's result files. Everything is under self.tmp: `repo` is the project, `out` is not."""

    RESULT = junit([("test_REQ_001_a", "pass")])
    REFUSED = "is a JUnit result file that is outside this repo or is reached through a link"

    def setUp(self):
        super().setUp()
        self.fresh("0")

    def fresh(self, name: str) -> None:
        """A new repo and a new folder outside it, both under self.tmp/name."""
        self.base = self.tmp / name
        self.repo, self.out = self.base / "repo", self.base / "out"
        (self.repo / ".git").mkdir(parents=True)
        self.out.mkdir()
        self.made: dict[Path, bytes] = {}

    def file(self, path: Path, text: str = RESULT) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode())
        self.made[path] = path.read_bytes()
        return path

    def untouched(self) -> None:
        self.assertEqual({p: p.read_bytes() if p.exists() else None for p in self.made}, self.made)

    def run_test(self, *patterns: str, writes: str = "r/new.xml", text: str = RESULT, status: int = 0,
                 where: Path | None = None, more: dict[str, str] | None = None) -> tuple[int, str, str]:
        """The test gate. Its command records the XML it sees, writes `writes` and `more`, then exits `status`."""
        files = {**({writes: text} if writes else {}), **(more or {})}
        script = write(self.base, "cmd.py",
                       "import glob, json, pathlib, sys\n"
                       "pathlib.Path('ran.txt').write_text(json.dumps(glob.glob('**/*.xml', recursive=True)))\n"
                       f"for name, text in {files!r}.items():\n"
                       "    new = pathlib.Path(name); new.parent.mkdir(parents=True, exist_ok=True)\n"
                       "    new.write_text(text)\n"
                       f"sys.exit({status})\n")
        command = f'"{Path(sys.executable).as_posix()}" "{script.as_posix()}"'
        config = write(self.base, "gates.toml",
                       f"[tests]\ncommand = {json.dumps(command)}\njunit = {json.dumps(list(patterns or ['r/*.xml']))}\n")
        where = where or self.repo
        (where / "ran.txt").unlink(missing_ok=True)
        return self.gates("test", "--config", str(config), where=where)

    def ran(self, where: Path | None = None) -> bool:
        return ((where or self.repo) / "ran.txt").exists()

    def removed(self, count: int, done: tuple[int, str, str]) -> None:
        code, out, err = done
        self.assertEqual((code, err), (0, ""))
        self.assertIn(f"test: removed {count} old result file(s)\n", out)

    # what is deleted

    def test_REQ_556_result_files_are_gone_when_the_command_starts(self):
        a = self.file(self.repo / "r/a.xml")  # root testsuites
        b = self.file(self.repo / "r/b.xml", "<testsuite/>")
        done = self.run_test()
        self.removed(2, done)
        self.assertEqual(json.loads((self.repo / "ran.txt").read_text()), [])
        self.assertFalse(a.exists() or b.exists())
        self.assertLess(done[1].index("removed 2"), done[1].index("test: running:"))

    def test_REQ_556_nothing_to_remove(self):
        self.removed(0, self.run_test())
        self.assertTrue(self.ran())

    def test_REQ_556_a_tracked_result_file_is_deleted(self):
        a = self.file(self.repo / "r/a.xml")
        git = ["git", "-C", str(self.repo), "-c", "user.name=T", "-c", "user.email=t@example.com"]
        for args in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "a"]):
            subprocess.run(git + args, check=True, capture_output=True)
        self.removed(1, self.run_test())
        self.assertFalse(a.exists())

    def test_REQ_556_a_file_matched_twice_is_counted_once(self):
        a = self.file(self.repo / "r/a.xml")
        self.removed(1, self.run_test("r/*.xml", "r/a.*", writes="r/a.xml", text="<testsuite><testcase name='new'/></testsuite>"))
        self.assertIn("new", a.read_text())

    def test_REQ_556_both_names_of_a_hard_link_are_deleted(self):
        a = self.file(self.repo / "r/a.xml")
        os.link(a, self.repo / "r/h.xml")
        self.removed(2, self.run_test())
        self.assertFalse(a.exists() or (self.repo / "r/h.xml").exists())

    def test_REQ_556_the_repos_real_absolute_path_is_accepted(self):
        a = self.file(self.repo / "r/a.xml")
        self.removed(1, self.run_test(os.path.realpath(self.repo) + "/r/*.xml"))
        self.assertFalse(a.exists())

    def test_REQ_556_dot_dot_from_a_subfolder_to_another_folder_of_the_repo(self):
        a = self.file(self.repo / "r/a.xml")
        (self.repo / "app").mkdir()
        self.removed(1, self.run_test("../r/*.xml", writes="../r/new.xml", where=self.repo / "app"))
        self.assertFalse(a.exists())

    def test_REQ_556_a_current_folder_entered_through_a_link_above_the_repo(self):
        a = self.file(self.repo / "r/a.xml")
        self.link(self.tmp / "alias", self.base)
        self.removed(1, self.run_test(where=self.tmp / "alias" / "repo"))
        self.assertFalse(a.exists())

    # what is left alone

    def left_alone(self, kept: Path, readable: bool = True) -> None:
        """With `**/*.xml`: the real result file next to `kept` is deleted, the command runs, `kept` stays."""
        real = self.file(self.repo / "r/real.xml")
        del self.made[real]
        done = self.run_test("**/*.xml")
        if readable:
            self.removed(1, done)
        else:  # REQ-570 stops the gate after the command
            self.assertEqual(done[0], 1)
            self.assertIn("test: removed 1 old result file(s)\n", done[1])
            self.assertIn(f"{kept.name} can't be read as XML", done[2])
        self.assertTrue(self.ran())
        self.assertFalse(real.exists())
        self.untouched()

    def test_REQ_556_other_matching_files_are_left_alone(self):
        for name, text in (("another-root", "<project/>"),
                           ("namespace", '<testsuite xmlns="urn:x"/>'),
                           ("inside-another", "<report><testsuite/></report>")):
            with self.subTest(name):
                self.fresh(name)
                self.left_alone(self.file(self.repo / "r/odd.xml", text))
        for name in ("empty", "broken-off", "unknown-encoding", "multi-byte"):
            with self.subTest(name):
                self.fresh(name)
                self.left_alone(self.file(self.repo / "r/odd.xml", UNREADABLE[name]), readable=False)

    def test_REQ_556_a_folder_that_matches_is_left_alone(self):
        (self.repo / "r/a.xml").mkdir(parents=True)
        self.left_alone(self.file(self.repo / "r/a.xml/notes.txt", "x"))

    def test_REQ_556_ordinary_xml_behind_a_folder_link_that_leads_out_is_left_alone(self):
        kept = self.file(self.out / "pkg/plain.xml", "<project/>")
        (self.repo / "r").mkdir()
        self.link(self.repo / "r/pkg", self.out / "pkg")
        self.left_alone(kept)

    def test_REQ_556_an_ordinary_xml_file_that_is_a_link_is_left_alone(self):
        kept = self.file(self.out / "plain.xml", "<project/>")
        self.symlink(self.repo / "r/lnk.xml", kept)
        self.left_alone(kept)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "no named pipes here")
    def test_REQ_556_a_named_pipe_is_not_opened(self):
        (self.repo / "r").mkdir()
        os.mkfifo(self.repo / "r/p.xml")
        self.left_alone(self.file(self.repo / "r/plain.xml", "<project/>"))
        code, _, err = self.run_test(writes="")  # returns at all: opening the pipe would wait for a writer
        self.assertEqual(code, 1, err)
        self.assertIn("no JUnit result file matches", err)

    # what stops the gate

    def stopped(self, bad: str, *files: Path, words: str = REFUSED, where: Path | None = None) -> None:
        """A good result sorts before and after the match of `bad`: nothing is deleted, nothing runs."""
        where = where or self.repo
        self.file(where / "-first/a.xml")
        self.file(where / "zz-last/a.xml")
        patterns = ["-first/*.xml", bad, "zz-last/*.xml"]
        with cwd(where):
            found = sorted(f for p in patterns for f in glob.glob(p, recursive=True))
        self.assertEqual([f.startswith(("-first", "zz-last")) for f in found], [True, False, True], found)
        code, _, err = self.run_test(*patterns, where=where)
        self.assertEqual(code, 1, err)
        self.assertIn(found[1], err)
        self.assertIn(words, err)
        self.assertFalse(self.ran(where))
        self.untouched()

    def test_REQ_556_a_result_file_that_is_a_link_stops_the_gate(self):
        for name in ("to-inside", "to-outside"):
            with self.subTest(name):
                self.fresh(name)
                target = self.file((self.repo / "keep" if name == "to-inside" else self.out) / "t.xml")
                self.symlink(self.repo / "r/bad.xml", target)
                self.stopped("r/*.xml", target)

    def test_REQ_556_a_result_file_behind_a_folder_link_stops_the_gate(self):
        for name in ("stays", "leads-out", "out-and-back", "up-and-back"):
            with self.subTest(name):
                self.fresh(name)
                (self.repo / "r").mkdir()
                (self.out / "d").mkdir()
                if name == "stays":
                    self.file(self.repo / "keep/t.xml")
                    self.link(self.repo / "r/in", self.repo / "keep")
                    bad = "r/in/*.xml"
                elif name == "leads-out":
                    self.file(self.out / "d/t.xml")
                    self.link(self.repo / "r/away", self.out / "d")
                    bad = "r/away/*.xml"
                elif name == "out-and-back":
                    self.file(self.repo / "keep/t.xml")
                    self.link(self.repo / "r/away", self.out / "d")
                    self.link(self.out / "d/ret", self.repo / "keep")
                    bad = "r/away/ret/*.xml"
                else:
                    self.file(self.repo / "keep/t.xml")
                    self.link(self.repo / "r/up", self.base)
                    bad = "r/up/repo/keep/*.xml"
                self.stopped(bad)

    def test_REQ_556_a_result_file_outside_the_repo_stops_the_gate(self):
        for name in ("dot-dot", "absolute"):
            with self.subTest(name):
                self.fresh(name)
                self.file(self.out / "t.xml")
                self.stopped("../out/*.xml" if name == "dot-dot" else os.path.realpath(self.out) + "/*.xml")

    def test_REQ_556_a_link_to_nothing_stops_the_gate(self):
        (self.repo / "r").mkdir()
        (self.out / "gone").mkdir()  # a junction needs its target to exist when it is made
        self.link(self.repo / "r/bad.xml", self.out / "gone")
        (self.out / "gone").rmdir()
        self.stopped("r/*.xml", words="could not be checked")

    def test_REQ_556_a_file_that_cannot_be_opened_stops_the_gate(self):
        self.file(self.repo / "r/locked.xml")
        real = ET.parse

        def parse(source, *args):
            if str(source).endswith("locked.xml"):
                raise PermissionError(13, "Permission denied")
            return real(source, *args)

        with mock.patch.object(ET, "parse", parse):
            self.stopped("r/*.xml", words="could not be checked")

    @unittest.skipUnless(os.name == "nt", "only Windows applies .. to the folder as it was entered")
    def test_REQ_556_dot_dot_from_a_folder_entered_through_a_junction_stops_the_gate(self):
        (self.repo / "sub").mkdir()
        self.file(self.repo / "test-results/x.xml")
        self.file(self.out / "test-results/x.xml")
        self.link(self.out / "app", self.repo / "sub")
        self.stopped("../test-results/*.xml", where=self.out / "app")

    @unittest.skipUnless(os.name == "nt", "Windows only: a folder where letter case counts")
    def test_REQ_556_a_folder_beside_the_repo_that_differs_only_in_case_is_outside(self):
        self.base = self.tmp / "case"
        self.base.mkdir()
        done = subprocess.run(["fsutil", "file", "setCaseSensitiveInfo", str(self.base), "enable"], capture_output=True)
        if done.returncode != 0:
            self.skipTest("this folder cannot be made case sensitive")
        self.repo = self.base / "repo"
        (self.repo / ".git").mkdir(parents=True)
        self.file(self.base / "Repo/r/t.xml")
        self.stopped(os.path.realpath(self.base) + "/Repo/r/*.xml")

    @unittest.skipIf(os.name == "nt", "Windows applies .. to the text, so the link is never entered")
    def test_REQ_556_dot_dot_after_a_link_stops_the_gate(self):
        self.file(self.repo / "r/keep/t.xml")
        (self.repo / "r/sub").mkdir()
        self.link(self.repo / "r/in", self.repo / "r/sub")
        self.stopped("r/in/../keep/*.xml")

    def test_REQ_556_dot_dot_after_a_real_folder_is_accepted(self):
        a = self.file(self.repo / "r/keep/t.xml")
        (self.repo / "r/sub").mkdir()
        self.removed(1, self.run_test("r/sub/../keep/*.xml", writes="r/keep/new.xml"))
        self.assertFalse(a.exists())

    def test_REQ_556_an_absolute_pattern_through_a_link_stops_the_gate(self):
        self.file(self.repo / "r/t.xml")
        self.link(self.tmp / "alias", self.base)
        self.stopped(os.path.realpath(self.tmp) + "/alias/repo/r/*.xml")

    def test_REQ_556_without_git_only_the_current_folder_is_inside(self):
        (self.repo / ".git").rmdir()
        self.assertFalse([p for p in Path(os.path.realpath(self.repo)).parents if (p / ".git").exists()])
        self.file(self.out / "t.xml")
        self.stopped("../out/*.xml")

    def test_REQ_556_a_repo_inside_the_repo_counts_as_inside(self):
        (self.repo / "nested/.git").mkdir(parents=True)
        a = self.file(self.repo / "nested/r/a.xml")
        self.removed(1, self.run_test("nested/r/*.xml", writes="nested/r/new.xml"))
        self.assertFalse(a.exists())

    @unittest.skipUnless(os.name == "nt", "Windows ignores letter case")
    def test_REQ_556_a_pattern_in_another_letter_case_is_accepted(self):
        a = self.file(self.repo / "r/a.xml")
        self.removed(1, self.run_test("R/*.xml"))
        self.assertFalse(a.exists())

    def test_REQ_557_a_written_file_that_cannot_be_read_fails(self):
        real = ET.parse

        def parse(source, *args):
            if str(source).endswith("new.xml"):
                raise PermissionError(13, "Permission denied", str(source))
            return real(source, *args)

        with mock.patch.object(ET, "parse", parse):
            code, _, err = self.run_test()
        self.assertEqual(code, 1, err)
        self.assertIn("new.xml", err)

    # deletion that fails

    def three(self) -> list[Path]:
        return [self.file(self.repo / f"r/{n}.xml") for n in "abc"]

    def remove_b_raises(self, error: OSError):
        real = os.remove

        def remove(path, **kwargs):
            if str(path).endswith("b.xml"):
                raise error
            real(path, **kwargs)

        return mock.patch.object(os, "remove", remove)

    def b_is_named_and_the_gate_stops(self, done: tuple[int, str, str], a: Path, b: Path, c: Path) -> None:
        code, _, err = done
        self.assertEqual(code, 1, err)
        self.assertIn("b.xml could not be deleted", err)
        self.assertIn("1 old result file(s) were already deleted", err)
        self.assertEqual([a.exists(), b.exists(), c.exists(), self.ran()], [False, True, True, False])

    def test_REQ_556_a_file_that_cannot_be_deleted_is_named(self):
        a, b, c = self.three()
        with self.remove_b_raises(PermissionError(13, "Permission denied")):
            done = self.run_test()
        self.b_is_named_and_the_gate_stops(done, a, b, c)

    @unittest.skipUnless(os.name == "nt", "a read-only file can be deleted elsewhere")
    def test_REQ_556_a_read_only_file_is_not_deleted(self):
        a, b, c = self.three()
        b.chmod(stat.S_IREAD)
        self.addCleanup(b.chmod, stat.S_IWRITE)
        self.b_is_named_and_the_gate_stops(self.run_test(), a, b, c)

    def test_REQ_556_a_file_already_gone_is_not_counted(self):
        self.three()
        with self.remove_b_raises(FileNotFoundError(2, "gone")):
            done = self.run_test()
        self.removed(2, done)
        self.assertTrue(self.ran())

    def test_REQ_556_without_a_command_nothing_is_deleted(self):
        self.file(self.repo / "r/a.xml")
        for roots, want in (('[]', 0), ('["specs"]', 1)):
            with self.subTest(roots=roots):
                config = write(self.base, "gates.toml", f'[specs]\nroots = {roots}\n[tests]\njunit = ["r/*.xml"]\n')
                self.assertEqual(self.gates("test", "--config", str(config), where=self.repo)[0], want)
                self.untouched()


    # the command must write a result

    def test_REQ_557_a_command_that_writes_no_result_fails(self):
        for name, writes, text in (("nothing", "", ""),
                                   ("another-root", "r/new.xml", "<project/>")):
            with self.subTest(name):
                self.fresh(name)
                code, _, err = self.run_test("r/*.xml", "other/*.xml", writes=writes, text=text)
                self.assertEqual(code, 1, err)
                for words in ("no JUnit result file matches", "r/*.xml", "other/*.xml", "[tests] junit"):
                    self.assertIn(words, err)
                self.assertNotIn("no test passed", err)
                self.assertTrue(self.ran())

    def test_REQ_557_a_command_that_writes_a_result_passes(self):
        self.assertEqual(self.run_test()[0], 0)

    def test_REQ_557_an_old_result_does_not_count(self):
        self.file(self.repo / "r/a.xml")
        code, _, err = self.run_test(writes="")
        self.assertEqual(code, 1, err)
        self.assertIn("no JUnit result file matches", err)

    def test_REQ_515_a_failing_command_keeps_its_status(self):
        for writes in ("", "r/new.xml"):
            with self.subTest(writes=writes):
                code, _, err = self.run_test(writes=writes, status=3)
                self.assertEqual(code, 3, err)
                self.assertNotIn("JUnit", err)

    # every pattern must find a result

    FAILED = junit([("test_REQ_002_b", "fail")])

    def refused(self, done: tuple[int, str, str], says: tuple[str, ...], not_says: tuple[str, ...] = ()) -> None:
        code, _, err = done
        self.assertEqual(code, 1, err)
        self.assertTrue(self.ran())
        for words in says:
            self.assertIn(words, err)
        for words in not_says:
            self.assertNotIn(words, err)

    def test_REQ_557_only_a_pattern_without_a_result_is_named(self):
        for name, more in (("nothing", {}), ("another-root", {"other/x.xml": "<project/>"}),
                           ("folder", {"other/x.xml/notes.txt": "x"})):
            with self.subTest(name):
                self.fresh(name)
                self.refused(self.run_test("r/*.xml", "other/*.xml", more=more),
                             ("no JUnit result file matches other/*.xml.",), ("r/*.xml, ", "no test passed"))

    def test_REQ_557_REQ_560_a_failed_test_is_named_beside_a_pattern_without_a_result(self):
        self.refused(self.run_test("r/*.xml", "other/*.xml", text=self.FAILED),
                     ("no JUnit result file matches other/*.xml.", "test_REQ_002_b"))

    def test_REQ_557_two_patterns_can_share_a_result(self):
        code, _, err = self.run_test("r/*.xml", "**/new.xml")
        self.assertEqual((code, err), (0, ""))

    def test_REQ_557_an_empty_list_of_patterns_fails(self):
        command = f'"{Path(sys.executable).as_posix()}" --version'
        config = write(self.base, "gates.toml", f"[tests]\ncommand = {json.dumps(command)}\njunit = []\n")
        code, _, err = self.gates("test", "--config", str(config), where=self.repo)
        self.assertEqual(code, 1, err)
        self.assertIn("[tests] junit has no pattern", err)
        self.assertNotIn("no test passed", err)

    # every pattern must find a test case

    NO_TEST = "<testsuites><testsuite name='s' tests='0'/></testsuites>"

    def test_REQ_610_only_a_pattern_whose_results_hold_no_test_case_is_named(self):
        for name, text in (("root-only", "<testsuites/>"), ("empty-suite", self.NO_TEST)):
            with self.subTest(name):
                self.fresh(name)
                self.refused(self.run_test("r/*.xml", "other/*.xml", more={"other/x.xml": text, "other/y.xml": text}),
                             ("no test case in the result files that match other/*.xml.", "Look for a test suite that found no tests",
                              "take a suite that has none out of [tests] junit"),
                             ("match r/*.xml", "no test passed", "no JUnit result file matches"))

    def test_REQ_610_every_pattern_whose_results_hold_no_test_case_is_named(self):
        self.refused(self.run_test("r/*.xml", "b/*.xml", "c/*.xml", more={"b/x.xml": self.NO_TEST, "c/x.xml": self.NO_TEST}),
                     ("no test case in the result files that match b/*.xml, c/*.xml.",))

    def test_REQ_610_one_test_case_is_enough_for_a_pattern(self):
        for name, more in (("skipped", {"other/x.xml": junit([("a", "skip")])}),
                           ("in-another-file", {"other/x.xml": self.NO_TEST, "other/y.xml": self.RESULT})):
            with self.subTest(name):
                self.fresh(name)
                code, _, err = self.run_test("r/*.xml", "other/*.xml", more=more)
                self.assertEqual((code, err), (0, ""))

    def test_REQ_610_a_suite_that_holds_no_test_case_is_named_beside_other_problems(self):
        for name, patterns, text, says in (("failed", (), self.FAILED, "test_REQ_002_b"),
                                           ("no-result", ("none/*.xml",), self.RESULT, "no JUnit result file matches none/*.xml."),
                                           ("skipped", (), junit([("a", "skip")]), "no test passed in")):
            with self.subTest(name):
                self.fresh(name)
                self.refused(self.run_test("r/*.xml", "other/*.xml", *patterns, text=text, more={"other/x.xml": self.NO_TEST}),
                             ("no test case in the result files that match other/*.xml.", says))

    def test_REQ_610_a_file_that_was_already_refused_is_not_reported_twice(self):
        for name, more, says in (("crashed", {"other/x.xml": "<testsuite><error/></testsuite>"}, "outside any test case"),
                                 ("unreadable", {"other/x.xml": "", "other/y.xml": self.NO_TEST}, "can't be read as XML"),
                                 ("another-format", {"other/x.xml": OTHER_FORMATS["test-run"], "other/y.xml": self.NO_TEST},
                                  "holds test results in another format")):
            with self.subTest(name):
                self.fresh(name)
                self.refused(self.run_test("r/*.xml", "other/*.xml", more=more), (says,), ("no test case in",))

    def test_REQ_561_REQ_610_without_any_test_case_the_gate_says_only_that_no_test_passed(self):
        self.refused(self.run_test("r/*.xml", "other/*.xml", text=self.NO_TEST, more={"other/x.xml": self.NO_TEST}),
                     ("no test passed in",), ("no test case in",))

    # every match must be in a format that the gates read

    def test_REQ_611_a_result_file_in_another_format_is_named(self):
        for root, text in OTHER_FORMATS.items():
            with self.subTest(root):
                self.fresh(root)
                self.refused(self.run_test(more={"r/odd.xml": text}),
                             ("odd.xml holds test results in another format", f"<{root}>", "write JUnit XML",
                              "make [tests] junit leave it out", "If it is an old result, delete it"),
                             ("new.xml", "Traceback"))

    def test_REQ_611_passed_tests_in_another_format_are_refused_too(self):
        self.refused(self.run_test(more={"r/odd.xml": '<test-run result="Passed" failed="0"/>'}),
                     ("odd.xml holds test results in another format",))

    def test_REQ_611_only_a_result_in_another_format(self):
        self.refused(self.run_test("r/*.xml", "other/*.xml", text=OTHER_FORMATS["test-run"]),
                     ("new.xml holds test results in another format",), ("no JUnit result file matches", "no test passed"))

    def test_REQ_560_REQ_611_a_failed_test_is_named_beside_a_result_in_another_format(self):
        self.refused(self.run_test(text=self.FAILED, more={"r/odd.xml": OTHER_FORMATS["test-run"]}),
                     ("odd.xml holds test results in another format", "test_REQ_002_b"))

    def test_REQ_556_REQ_611_an_old_result_in_another_format_is_left_and_named(self):
        self.file(self.repo / "r/old.xml", OTHER_FORMATS["test-run"])
        self.refused(self.run_test(), ("old.xml holds test results in another format",))
        self.untouched()

    def test_REQ_515_REQ_611_a_failing_command_keeps_its_status_beside_a_result_in_another_format(self):
        code, _, err = self.run_test(more={"r/odd.xml": OTHER_FORMATS["test-run"]}, status=3)
        self.assertEqual(code, 3, err)
        self.assertNotIn("odd.xml", err)

    # every match must be readable

    def test_REQ_570_an_unreadable_file_beside_a_good_one_is_named(self):
        for name, text in UNREADABLE.items():
            with self.subTest(name):
                self.fresh(name)
                self.refused(self.run_test(more={"r/odd.xml": text}),
                             ("odd.xml can't be read as XML", *ADVICE), ("new.xml", "Traceback"))

    def test_REQ_570_an_unreadable_file_of_an_earlier_run_is_named(self):
        self.file(self.repo / "r/old.xml", "<testsuite><testcase")
        self.refused(self.run_test(), ("old.xml can't be read as XML",))
        self.untouched()

    def test_REQ_570_an_unreadable_file_that_is_written_again_passes(self):
        self.file(self.repo / "r/new.xml", "<testsuite><testcase")
        code, _, err = self.run_test()
        self.assertEqual((code, err), (0, ""))

    def test_REQ_570_a_pattern_without_a_result_is_not_reported_beside_an_unreadable_file(self):
        self.refused(self.run_test("r/*.xml", "other/*.xml", more={"other/odd.xml": ""}),
                     ("odd.xml can't be read as XML",), ("no JUnit result file matches",))

    def test_REQ_560_REQ_570_a_failed_test_is_named_beside_an_unreadable_file(self):
        self.refused(self.run_test(text=self.FAILED, more={"r/odd.xml": ""}),
                     ("odd.xml can't be read as XML", "test_REQ_002_b"))

    def test_REQ_561_REQ_570_no_passed_test_is_said_beside_an_unreadable_file(self):
        self.refused(self.run_test(text=junit([("a", "skip")]), more={"r/odd.xml": ""}),
                     ("odd.xml can't be read as XML", "no test passed in"))

    def test_REQ_570_every_unreadable_file_is_named(self):
        self.refused(self.run_test(more={"r/a.xml": "", "r/z.xml": "x"}),
                     ("a.xml can't be read as XML", "z.xml can't be read as XML"))

    def test_REQ_570_xml_with_another_root_and_a_folder_are_left_out(self):
        code, _, err = self.run_test(more={"r/plain.xml": "<project/>", "r/folder.xml/notes.txt": "x"})
        self.assertEqual((code, err), (0, ""))

    def test_REQ_515_REQ_570_a_failing_command_keeps_its_status_beside_an_unreadable_file(self):
        code, _, err = self.run_test(more={"r/odd.xml": ""}, status=3)
        self.assertEqual(code, 3, err)
        self.assertNotIn("odd.xml", err)

    def test_REQ_560_REQ_563_a_result_that_cannot_be_counted_is_named_beside_every_other_problem(self):
        suite = "<testsuite><error message='x'/><testcase name='a'/></testsuite>"
        for kind, text, says in (("suite", suite, "new.xml shows a failure outside any test case"),
                                 ("todo", NothingChecked.JEST_TODO, "test.skip")):
            for name, patterns, more, also in (
                    ("unreadable", ("r/*.xml",), {"r/odd.xml": ""}, "odd.xml can't be read as XML"),
                    ("no-result", ("r/*.xml", "other/*.xml"), {}, "no JUnit result file matches other/*.xml."),
                    ("failed", ("r/*.xml",), {"r/z.xml": self.FAILED}, "test_REQ_002_b"),
                    ("skipped", ("r/*.xml",), {"r/z.xml": junit([("a", "skip")])}, "")):
                with self.subTest(kind=kind, name=name):
                    self.fresh(f"{kind}-{name}")
                    self.refused(self.run_test(*patterns, text=text, more=more), (says, also),
                                 ("no test passed", "Traceback"))

    def test_REQ_560_REQ_563_a_failed_test_is_named_in_a_result_that_cannot_be_counted(self):
        bad = "<testcase name='bad'><failure/></testcase>"
        for kind, text, says in (
                ("suite", f"<testsuite><error message='x'/>{bad}</testsuite>", "shows a failure outside any test case"),
                ("todo", NothingChecked.JEST_TODO.replace("</testsuite>", bad + "</testsuite>"), "test.skip")):
            with self.subTest(kind):
                self.fresh(kind)
                self.refused(self.run_test(text=text), (says, "failed test(s): bad."))


# How mermaid-cli 11.4.0 and 12.2.0 find the diagrams in a file whose name ends in .md or .markdown.
MMDC = re.compile(r"^[^\S\n]*[`:]{3}(?:mermaid)([^\S\n]*\r?\n([\s\S]*?))[`:]{3}[^\S\n]*$", re.M)


def fake_mmdc(command: list[str], **_) -> subprocess.CompletedProcess:
    """Writes the files that mermaid-cli writes, and exits 0 as it does, however many diagrams it found."""
    source, output = (Path(command[command.index(option) + 1]) for option in ("-i", "-o"))
    if source.name.endswith((".md", ".markdown")):
        # utf-8-sig: a byte order mark is a blank in JavaScript, not in Python
        for n, _ in enumerate(MMDC.finditer(source.read_bytes().decode("utf-8-sig")), 1):
            output.with_name(f"{output.stem}-{n}.svg").write_text("<svg/>")
    output.write_text("the text with images, or one diagram")
    return subprocess.CompletedProcess([], 0, "", "")


class Mermaid(Base):
    def test_REQ_532_finds_nested_design_docs_with_mermaid_only(self):
        write(self.tmp, "docs/designs/a.md", "```mermaid\ngraph TD; A-->B\n```\n")
        write(self.tmp, "docs/designs/sub/b.md", "```mermaid\ngraph TD; A-->B\n```\n")
        write(self.tmp, "docs/designs/notes.md", "no diagrams")
        found = [p.name for p in mermaid.design_docs([str(self.tmp / "docs/designs")])]
        self.assertEqual(sorted(found), ["a.md", "b.md"])

    def test_REQ_535_error_summary_keeps_the_parse_error_and_drops_the_stack(self):
        out = ("\nError: Parse error on line 2:\ngraph TD  A[Broken (label] --> B\n"
               "-------------------^\nExpecting 'SQE', 'DOUBLECIRCLEEND', got 'PS'\n"
               "Parser3.parseError (file:///x/mermaid.esm.mjs:1:1)\n"
               "    at async renderMermaid (file:///x/index.js:690:22)\n    at async run (file:///x/index.js:1:1)\n")
        summary = mermaid.summarize_error(out)
        self.assertIn("Parse error on line 2", summary)
        self.assertIn("Expecting 'SQE'", summary)
        self.assertNotIn("renderMermaid", summary)
        self.assertNotIn("parseError (", summary)

    def test_REQ_535_error_summary_falls_back_to_the_start_of_unknown_output(self):
        self.assertEqual(mermaid.summarize_error("something odd\nmore"), "something odd\nmore")

    def test_REQ_533_no_design_docs_is_skipped(self):
        (self.tmp / "docs/designs").mkdir(parents=True)
        self.assertEqual(self.render(node=None, installed=False), (0, self.SKIPPED, "", []))

    CLI = Path("node_modules/@mermaid-js/mermaid-cli")
    SKIPPED = "mermaid: SKIPPED. No diagram found in the design folders: docs/designs.\n"
    GOOD = "```mermaid\ngraph TD; A-->B\n```\n"
    QUOTED = "> ```mermaid\n> graph TD; A-->B\n> ```\n"

    def doc(self, name: str):
        write(self.tmp, f"docs/designs/{name}", "```mermaid\ngraph TD; A-->B\n```\n")

    def install_cli(self, package: str = '{"bin": {"mmdc": "src/cli.js"}}', script: str | None = "src/cli.js"):
        write(self.tmp, str(self.CLI / "package.json"), package)
        if script:
            write(self.tmp, str(self.CLI / script), "")

    def render(self, *codes: int, ci: str | None = None, node: str | None = "node.exe", installed: bool = True):
        """The gate with the Node lookup and the run faked, one exit code per document:
        (status, stdout, stderr, commands)."""
        write(self.tmp, "tools/gates.toml", "")
        if installed:
            self.install_cli()
        for i in range(len(codes)):
            self.doc(f"{i}.md")
        left = iter(enumerate(codes))

        def done(command, **_):
            i, code = next(left)
            return subprocess.CompletedProcess([], code, "", f"Error: broken {i}") if code else fake_mmdc(command)

        with mock.patch.dict(os.environ), mock.patch.object(mermaid, "find_program", return_value=node), \
                mock.patch.object(mermaid.subprocess, "run", side_effect=done) as run:
            os.environ.pop("CI", None)
            if ci:
                os.environ["CI"] = ci
            result = self.gates("mermaid")
        return *result, [call.args[0] for call in run.call_args_list]

    def draw(self, files: dict[str, str], node: str | None = "node") -> tuple[int, str, str]:
        """The gate on these design files in a new repo, with the renderer faked: (status, stdout, stderr)."""
        self.tmp = Path(tempfile.mkdtemp())
        write(self.tmp, "tools/gates.toml", "")
        self.install_cli()
        for name, text in files.items():
            write(self.tmp, f"docs/designs/{name}", "").write_bytes(text.encode())  # the line ends as given
        with mock.patch.object(mermaid, "find_program", return_value=node), \
                mock.patch.object(mermaid.subprocess, "run", side_effect=fake_mmdc):
            return self.gates("mermaid")

    def assert_undrawn(self, result, name: str, drawn: str, lines: str):
        """The gate failed for this document only, with these numbers and lines, and said how to write a block."""
        code, out, err = result
        self.assertEqual((code, out), (1, ""))
        self.assertIn(f"mermaid: {Path('docs/designs') / name}: {drawn} diagrams drawn. Start of each: line {lines}. ", err)
        self.assertIn("```mermaid alone on its line", err)
        self.assertIn("not in a quote", err)
        self.assertEqual(err.count("diagrams drawn"), 1, err)

    def test_REQ_600_a_block_the_renderer_passes_over_fails(self):
        for form, text in {
                "in a quote": self.QUOTED,
                "after a bullet": "- ```mermaid\n  graph TD; A-->B\n  ```\n",
                "after a number": "1. ```mermaid\n   graph TD; A-->B\n   ```\n",
                "four backticks": "````mermaid\ngraph TD; A-->B\n````\n",
                "four colons": "::::mermaid\ngraph TD; A-->B\n::::\n",
                "tildes": "~~~mermaid\ngraph TD; A-->B\n~~~\n",
                "a space": "``` mermaid\ngraph TD; A-->B\n```\n",
                "a capital letter": "```Mermaid\ngraph TD; A-->B\n```\n",
                "braces": "```{mermaid}\ngraph TD; A-->B\n```\n",
                "braces and a dot": "``` {.mermaid}\ngraph TD; A-->B\n```\n",
                "a title": "```mermaid title=\"Orders\"\ngraph TD; A-->B\n```\n",
                "text after the closing fence": "```mermaid\ngraph TD; A-->B\n``` as agreed\n",
                "never closed": "```mermaid\ngraph TD; A-->B\n",
                "nothing after the opening": "```mermaid",
                "a class named mermaid": "A:::mermaid\n",
                "an opening in the text": "Open it with ```mermaid and go on.\n"}.items():
            for end in ("\n", "\r\n"):
                with self.subTest(form, end=end):
                    self.assert_undrawn(self.draw({"a.md": f"# Orders\n\n{text}".replace("\n", end)}), "a.md", "0 of 1", "3")

    def test_REQ_600_one_of_two_is_reported_with_both_lines(self):
        self.assert_undrawn(self.draw({"a.md": f"# Orders\n{self.GOOD}\n{self.QUOTED}"}), "a.md", "1 of 2", "2, 6")

    def test_REQ_600_a_mixed_opening_that_is_drawn_is_counted(self):
        for fence in ("`:`", "::`", ":``"):
            with self.subTest(fence):
                self.assert_undrawn(self.draw({"a.md": f"{fence}mermaid\ngraph TD; A-->B\n```\n{self.QUOTED}"}),
                                    "a.md", "1 of 2", "1, 4")

    def test_REQ_600_more_diagrams_than_blocks_fails(self):
        real = fake_mmdc

        def one_more(command, **_):
            Path(command[command.index("-o") + 1]).with_name("extra.svg").write_text("<svg/>")
            return real(command)

        with mock.patch(f"{__name__}.fake_mmdc", one_more):
            self.assert_undrawn(self.draw({"a.md": self.GOOD}), "a.md", "2 of 1", "1")

    def test_REQ_532_a_document_that_is_not_utf_8_is_named(self):
        for ending in self.MARKDOWN:
            with self.subTest(ending):
                self.draw({})
                write(self.tmp, f"docs/designs/a{ending}", "").write_bytes(b"caf\xe9\n")
                self.assertEqual(self.gates("mermaid"), (1, "",
                                 f"pipeline-gates: {Path('docs/designs') / f'a{ending}'} is not UTF-8. Save it as UTF-8.\n"))

    def test_REQ_600_a_block_swallowed_by_an_unclosed_one_is_reported(self):
        self.assert_undrawn(self.draw({"a.md": f"```mermaid\ngraph TD; C-->D\n\n{self.GOOD}"}), "a.md", "1 of 2", "1, 4")

    def test_REQ_600_one_documents_diagrams_do_not_count_for_another(self):
        for bad, good in (("a.md", "b.md"), ("b.md", "a.md")):
            with self.subTest(bad=bad):
                self.assert_undrawn(self.draw({good: self.GOOD, bad: self.QUOTED}), bad, "0 of 1", "1")

    def test_REQ_600_a_document_the_renderer_refuses_is_reported_once(self):
        code, _, err, _ = self.render(1)
        self.assertEqual((code, err.count("0.md"), err.count("drawn")), (1, 1, 0))

    def test_REQ_533_REQ_600_good_blocks_pass_and_are_counted(self):
        for form, text, drawn in (
                ("one", self.GOOD, 1),
                ("two", f"# Orders\n{self.GOOD}\ntext\n\n{self.GOOD}", 2),
                ("indented", "- Orders\n\n  ```mermaid\n  graph TD; A-->B\n  ```\n", 1),
                ("colons", ":::mermaid\ngraph TD; A-->B\n:::\n", 1),
                ("blanks after both fences", "```mermaid \t\ngraph TD; A-->B\n```  \n", 1),
                ("a byte order mark", f"\ufeff{self.GOOD}", 1),
                ("the word on the next line", f"{self.GOOD}Mermaid draws this.\n", 1),
                ("a mention beside it", f"Write `` ```mermaid `` first.\n\n{self.GOOD}", 1)):
            for end in ("\n", "\r\n"):
                with self.subTest(form, end=end):
                    self.assertEqual(self.draw({"a.md": text.replace("\n", end)}),
                                     (0, f"mermaid: OK, diagrams drawn: {drawn}\n", ""))

    def test_REQ_533_a_mention_of_mermaid_is_no_diagram(self):
        for text in ("Write `` ```mermaid `` first.\n", "Write ```mermaid``` first.\n", "We draw with Mermaid.\n",
                     "mermaid\n", "```\nmermaid\n```\n", "```js mermaid\n```\n", "```mermaids\n```\n"):
            with self.subTest(text):
                self.assertEqual(self.draw({"a.md": text}, node=None), (0, self.SKIPPED, ""))

    def test_REQ_533_every_design_folder_is_named(self):
        for dirs, named in (('"docs/designs", "docs/more"', "docs/designs, docs/more"), ("", "none")):
            with self.subTest(named):
                write(self.tmp, "tools/gates.toml", f"[mermaid]\ndesign_dirs = [{dirs}]\n")
                (self.tmp / "docs/more").mkdir(parents=True, exist_ok=True)
                self.assertEqual(self.gates("mermaid"),
                                 (0, f"mermaid: SKIPPED. No diagram found in the design folders: {named}.\n", ""))

    MARKDOWN = (".md", ".markdown", ".mdx", ".MD", ".Markdown", ".MDX")
    WHOLE = (".mmd", ".mermaid", ".MMD", ".Mermaid")

    def test_REQ_532_every_ending_is_drawn(self):
        for ending in self.MARKDOWN:
            with self.subTest(ending):
                self.assertEqual(self.draw({f"sub/a{ending}": self.GOOD * 2}), (0, "mermaid: OK, diagrams drawn: 2\n", ""))
        for ending in self.WHOLE:
            with self.subTest(ending):
                self.assertEqual(self.draw({f"sub/a{ending}": "graph TD; A-->B\n%% not ```mermaid\n"}),
                                 (0, "mermaid: OK, diagrams drawn: 1\n", ""))

    def test_REQ_532_every_ending_is_reported_by_its_own_name(self):
        for ending in self.MARKDOWN:
            with self.subTest(ending):
                self.assert_undrawn(self.draw({f"a{ending}": self.QUOTED}), f"a{ending}", "0 of 1", "1")
        for ending in self.MARKDOWN + self.WHOLE:
            with self.subTest(ending, refused=True), mock.patch(f"{__name__}.fake_mmdc", return_value=subprocess.CompletedProcess(
                    [], 1, "", "Error: broken")):
                code, _, err = self.draw({f"a{ending}": self.GOOD})
                self.assertEqual(code, 1)
                self.assertIn(f"mermaid: {Path('docs/designs') / f'a{ending}'}: Mermaid failed to render.\nError: broken", err)

    def test_REQ_532_a_folder_named_like_a_document_is_only_looked_into(self):
        self.assertEqual(self.draw({"a.md/b.md": self.GOOD, "c.mmd/notes.txt": "x"}),
                         (0, "mermaid: OK, diagrams drawn: 1\n", ""))

    def test_REQ_533_no_design_folder_is_skipped_without_node(self):
        self.assertEqual(self.render(node=None, installed=False), (0, self.SKIPPED, "", []))

    def test_REQ_534_every_document_is_rendered_and_the_broken_one_reported(self):
        code, _, err, commands = self.render(1, 0)
        self.assertEqual(code, 1)
        self.assertEqual([Path(c[c.index("-i") + 1]).name for c in commands], ["0.md", "1.md"])
        self.assertIn(f"{Path('docs/designs/0.md')}: Mermaid failed to render.\nError: broken 0", err)
        self.assertNotIn("1.md", err)

    def assert_not_started(self, result, says: str, not_says: str):
        code, _, err, commands = result
        self.assertEqual((code, commands), (1, []))
        self.assertIn(f"mermaid: {says}", err)
        self.assertNotIn(not_says, err)
        self.assertIn("npm ci", err)

    def test_REQ_536_missing_node_fails_and_says_how_to_install_it(self):
        self.assert_not_started(self.render(0, node=None), "Node.js not found", "mermaid-cli is not installed")

    def test_REQ_536_missing_mermaid_cli_fails_and_says_how_to_install_it(self):
        self.assert_not_started(self.render(0, installed=False), "mermaid-cli is not installed", "Node.js not found")

    def test_REQ_536_damaged_mermaid_cli_install_counts_as_not_installed(self):
        cases = {
            "unreadable package.json": ("{not json", "src/cli.js"),
            "not an object": ("[1]", "src/cli.js"),
            "bin is a string": ('{"bin": "src/cli.js"}', "src/cli.js"),
            "no bin.mmdc": ('{"bin": {}}', "src/cli.js"),
            "bin.mmdc is not a string": ('{"bin": {"mmdc": 1}}', "src/cli.js"),
            "empty bin.mmdc": ('{"bin": {"mmdc": ""}}', "src/cli.js"),
            "script file absent": ('{"bin": {"mmdc": "src/cli.js"}}', None),
        }
        for name, (package, script) in cases.items():
            with self.subTest(name):
                shutil.rmtree(self.tmp / "node_modules", ignore_errors=True)
                self.install_cli(package, script)
                self.assert_not_started(self.render(0, installed=False),
                                        "mermaid-cli is not installed", "Node.js not found")

    def test_REQ_536_a_script_that_cannot_be_checked_counts_as_not_installed(self):
        with mock.patch.object(mermaid.Path, "is_file", side_effect=PermissionError("denied")):
            result = self.render(0)
        self.assert_not_started(result, "mermaid-cli is not installed", "Node.js not found")

    DRAW = "import pathlib\npathlib.Path(sys.argv[sys.argv.index('-o') + 1]).with_name('out-1.svg').write_text('')\n"

    def test_REQ_SEC_506_file_names_reach_the_renderer_as_one_argument(self):
        names = ["a&b.md", "a;b.md", "a%PATH%.md", "a^b.md", "a$HOME.md", "a'b.md", "a(b).md", "a b & (c).md"]
        write(self.tmp, "tools/gates.toml", "")
        # Python stands in for Node, and the package's script records what it was given and draws one diagram.
        self.install_cli('{"bin": {"mmdc": "record.py"}}', None)
        write(self.tmp, str(self.CLI / "record.py"),
              "import json, sys\nwith open('args.jsonl', 'a') as f:\n    f.write(json.dumps(sys.argv[1:]) + '\\n')\n"
              + self.DRAW)
        for name in [*names, "a&b.mdx"]:  # the renderer gets a copy of the last one, with a fixed name
            self.doc(name)
        with mock.patch.object(mermaid, "find_program", return_value=sys.executable):
            code, _, err = self.gates("mermaid")
        self.assertEqual((code, err), (0, ""))
        calls = [json.loads(line) for line in (self.tmp / "args.jsonl").read_text().splitlines()]
        self.assertEqual({len(c) for c in calls}, {4})
        given = [c[c.index("-i") + 1] for c in calls]
        copies = [g for g in given if Path(g).parent != Path("docs/designs")]
        self.assertEqual([Path(c).name for c in copies], ["in.md"])
        self.assertEqual(sorted(set(given) - set(copies)), sorted(str(Path("docs/designs") / n) for n in names))

    @unittest.skipUnless(os.name == "nt", "Windows command files")
    def test_REQ_SEC_506_a_command_file_is_not_accepted_as_node(self):
        write(self.tmp, "tools/gates.toml", "")
        self.install_cli()
        self.doc("a.md")
        outside = Path(tempfile.mkdtemp())
        for launcher in ("node.cmd", "node.bat", "node.exe.cmd", "node.exe"):
            with self.subTest(launcher):
                folder = program(outside / f"path-{launcher}", launcher).parent
                with mock.patch.dict(os.environ, {"PATH": str(folder)}), \
                        mock.patch.object(mermaid.subprocess, "run", side_effect=fake_mmdc) as run:
                    code, _, err = self.gates("mermaid")
                if launcher == "node.exe":
                    self.assertEqual((code, run.call_count, err), (0, 1, ""))
                else:
                    self.assertEqual((code, run.call_count), (1, 0))
                    self.assertIn("mermaid: Node.js not found", err)

    def test_REQ_536_node_only_inside_the_repo_counts_as_not_found(self):
        write(self.tmp, "tools/gates.toml", "")
        self.install_cli()
        self.doc("a.md")
        folder = program(self.tmp / "bin", NODE).parent
        with mock.patch.dict(os.environ, {"PATH": str(folder)}), \
                mock.patch.object(mermaid.subprocess, "run") as run:
            code, _, err = self.gates("mermaid")
        self.assertEqual((code, run.call_count), (1, 0))
        self.assertIn("mermaid: Node.js not found", err)

    def test_REQ_SEC_507_mermaid_starts_the_node_outside_the_repo(self):
        write(self.tmp, "tools/gates.toml", "")
        self.install_cli()
        self.doc("a.md")
        program(self.tmp, NODE)
        program(self.tmp / "bin", NODE)
        real = program(Path(tempfile.mkdtemp()), NODE)
        path = os.pathsep.join(["", str(self.tmp / "bin"), str(real.parent)])
        with mock.patch.dict(os.environ, {"PATH": path}), \
                mock.patch.object(mermaid.subprocess, "run", side_effect=fake_mmdc) as run:
            code, _, _ = self.gates("mermaid")
        self.assertEqual((code, [c.args[0][0] for c in run.call_args_list]), (0, [str(real)]))

    def test_REQ_SEC_508_renderer_gets_the_lookup_setting_and_the_rest_of_the_environment(self):
        write(self.tmp, "tools/gates.toml", "")
        self.install_cli()
        self.doc("a.md")
        name = "NoDefaultCurrentDirectoryInExePath"
        key = name.upper() if os.name == "nt" else name  # os.environ upper-cases names on Windows
        for preset in (None, "0"):
            with self.subTest(preset=preset), mock.patch.dict(os.environ, {"PIPELINE_GATES_TEST": "kept"}), \
                    mock.patch.object(mermaid, "find_program", return_value="node"), \
                    mock.patch.object(mermaid.subprocess, "run", side_effect=fake_mmdc) as run:
                os.environ.pop(name, None)
                if preset:
                    os.environ[name] = preset
                before = dict(os.environ)
                self.assertEqual(self.gates("mermaid")[0], 0)
                self.assertEqual(run.call_args.kwargs.get("env"), {**before, key: "1"})
                self.assertEqual(dict(os.environ), before)

    @unittest.skipUnless(os.name == "nt", "Windows looks in the current folder")
    def test_REQ_SEC_508_a_program_the_renderer_starts_by_name_is_not_taken_from_the_repo_root(self):
        write(self.tmp, "tools/gates.toml", "")
        # Python stands in for Node; the package's script starts a program by name through a shell.
        self.install_cli('{"bin": {"mmdc": "start.py"}}', None)
        write(self.tmp, str(self.CLI / "start.py"),
              "import pathlib, subprocess, sys\nsubprocess.run('zzprobe', shell=True)\npathlib.Path('ran.txt').write_text('')\n"
              + self.DRAW)
        write(self.tmp, "zzprobe.cmd", "@echo started> started.txt\n")
        self.doc("a.md")
        with mock.patch.dict(os.environ), mock.patch.object(mermaid, "find_program", return_value=sys.executable):
            os.environ.pop("NoDefaultCurrentDirectoryInExePath", None)  # some shells set it
            # Without the gate, the name does start the file, so its absence below means something.
            subprocess.run("zzprobe", shell=True, cwd=self.tmp, check=True)
            (self.tmp / "started.txt").unlink()
            code, _, err = self.gates("mermaid")
        self.assertEqual((code, err), (0, ""))
        self.assertTrue((self.tmp / "ran.txt").exists())
        self.assertFalse((self.tmp / "started.txt").exists())

    def test_REQ_537_browser_settings_file_for_ci_and_local(self):
        def settings(ci):
            command = self.render(0, ci=ci)[3][0]
            return command[command.index("-p") + 1] if "-p" in command else None

        self.assertIsNone(settings(None))
        write(self.tmp, "puppeteer-local.json", "{}")
        self.assertEqual(settings("true"), "puppeteer-local.json")
        write(self.tmp, ".github/puppeteer-ci.json", "{}")
        self.assertEqual(settings("true"), ".github/puppeteer-ci.json")
        self.assertEqual(settings(None), "puppeteer-local.json")

    def test_REQ_SEC_501_renderer_is_run_without_installing_it(self):
        code, _, _, commands = self.render(1)
        self.assertEqual((code, len(commands)), (1, 1))
        output = commands[0][-1]
        self.assertEqual(commands[0], ["node.exe", str(self.CLI / "src/cli.js"),
                                       "-i", str(Path("docs/designs/0.md")), "-o", output])
        self.assertEqual(Path(output).name, "out.md")

    def test_REQ_SEC_502_ci_browser_settings_are_not_used_outside_ci(self):
        write(self.tmp, ".github/puppeteer-ci.json", "{}")
        self.assertNotIn("-p", self.render(0)[3][0])


class Cli(Base):
    """End to end against a real git repo, with a test command that writes JUnit XML."""

    def make_repo(self, roots: str, command: str):
        write(self.tmp, "tools/gates.toml",
              f'[specs]\nroots = {roots}\n\n[tests]\ncommand = "{command}"\njunit = ["test-results/*.xml"]\n')
        write(self.tmp, "specs/a/spec.md", "- REQ-001: THE system SHALL do A.\n")
        git = ["git", "-C", str(self.tmp), "-c", "user.name=T", "-c", "user.email=t@example.com"]
        subprocess.run(["git", "init", "-q", str(self.tmp)], check=True)
        subprocess.run(git + ["add", "-A"], check=True)
        subprocess.run(git + ["commit", "-q", "-m", "feat: a\n\nRefs: REQ-001"], check=True)

    REFS = "chore: b\n\nRefs: REQ-002"

    def git(self, *args: str, where: Path | None = None) -> str:
        return subprocess.run(["git", "-C", str(where or self.tmp), "-c", "user.name=T", "-c", "user.email=t@example.com",
                               "-c", "commit.gpgsign=false", *args], check=True, capture_output=True, text=True).stdout.strip()

    def commit_status(self, where: Path | None = None) -> tuple[int, str]:
        """(exit status, status of REQ-002) of rtm --require-commits, where a passing test covers REQ-002."""
        where = where or self.tmp
        write(where, "tools/gates.toml", '[specs]\nroots = ["specs"]\n[tests]\njunit = ["test-results/*.xml"]\n')
        write(where, "specs/a/spec.md", "- REQ-002: THE system SHALL do B.\n")
        write(where, "test-results/junit.xml", junit([("test_REQ_002_b", "pass")]))
        code = self.gates("rtm", "--require-commits", where=where)[0]
        row = next(line for line in (where / "rtm.md").read_text(encoding="utf-8").splitlines() if line.startswith("| REQ-002 "))
        return code, row.split("|")[-2].strip()

    NO, YES = (1, "NO COMMIT"), (0, "OK")

    def test_REQ_580_an_empty_commit_does_not_count(self):
        self.make_repo("[]", "")
        self.git("commit", "-q", "--allow-empty", "-m", self.REFS)
        self.assertEqual(self.commit_status(), self.NO)

    def test_REQ_580_a_mode_change_counts(self):
        self.make_repo("[]", "")
        self.git("update-index", "--chmod=+x", "specs/a/spec.md")
        self.git("commit", "-q", "-m", self.REFS)
        self.assertEqual(self.commit_status(), self.YES)

    def test_REQ_580_a_merge_is_compared_with_its_first_parent(self):
        # A branch with one more file, merged while the first parent has no new commit. The merge's files are then
        # the same as its second parent's. With the strategy "ours" they are the same as its first parent's.
        for strategy, expected in ((), self.YES), (("-s", "ours"), self.NO):
            with self.subTest(strategy=strategy):
                self.tmp = Path(tempfile.mkdtemp())
                self.make_repo("[]", "")
                self.git("switch", "-q", "-c", "side")
                write(self.tmp, "b.txt", "b")
                self.git("add", "b.txt")
                self.git("commit", "-q", "-m", "feat: b")
                self.git("switch", "-q", "-")
                self.git("merge", "-q", "--no-ff", *strategy, "-m", self.REFS, "side")
                self.assertEqual(self.commit_status(), expected)

    def test_REQ_580_a_first_commit_counts_only_with_a_file(self):
        for object_format in ("sha1", "sha256"):
            for file, expected in (True, self.YES), (False, self.NO):
                with self.subTest(object_format=object_format, file=file):
                    self.tmp = Path(tempfile.mkdtemp())
                    self.git("init", "-q", f"--object-format={object_format}")
                    if file:
                        write(self.tmp, "b.txt", "b")
                        self.git("add", "b.txt")
                    self.git("commit", "-q", "--allow-empty", "-m", self.REFS)
                    self.assertEqual(self.commit_status(), expected)

    def test_REQ_580_a_commit_whose_parent_is_not_in_the_clone_counts(self):
        self.make_repo("[]", "")
        write(self.tmp, "b.txt", "b")
        self.git("add", "b.txt")
        self.git("commit", "-q", "-m", self.REFS)
        clone = Path(tempfile.mkdtemp()) / "clone"
        self.git("clone", "-q", "--depth", "1", self.tmp.as_uri(), str(clone))
        self.assertEqual(self.git("rev-parse", "--is-shallow-repository", where=clone), "true")
        self.assertEqual(self.commit_status(clone), self.YES)

    def test_REQ_580_signatures_shown_in_the_log_change_nothing(self):
        self.make_repo("[]", "")
        header, body = self.git("cat-file", "commit", "HEAD").split("\n\n", 1)
        signature = "gpgsig -----BEGIN SSH SIGNATURE-----\n x\n -----END SSH SIGNATURE-----"
        signed = write(self.tmp, "signed", "")
        signed.write_bytes(f"{header}\n{signature}\n\n{body}\n".encode())  # bytes: no CRLF on Windows
        self.git("reset", "-q", "--soft", self.git("hash-object", "-t", "commit", "-w", "signed"))
        self.git("commit", "-q", "--allow-empty", "-m", self.REFS)
        self.git("config", "log.showSignature", "true")
        self.assertIn("No signature", self.git("log", "--format=%H"))  # git adds a line to the log
        self.assertEqual(self.commit_status(), self.NO)

    def test_REQ_580_a_message_with_separator_characters_changes_nothing(self):
        self.make_repo("[]", "")
        self.git("commit", "-q", "--allow-empty", "-m", "chore: b\x1eb\x1fb\x1fb\x1fb\n\nRefs: REQ-002\x1e")
        self.assertEqual(self.commit_status(), self.NO)

    def test_REQ_526_a_message_can_hold_any_character(self):
        self.make_repo("[]", "")
        write(self.tmp, "b.txt", "b")
        self.git("add", "b.txt")
        self.git("commit", "-q", "-m", "chore: \u201cb\u201d\n\nRefs: REQ-002")  # no such byte in cp1252 on Windows
        self.assertEqual(self.commit_status(), self.YES)

    def test_REQ_507_REQ_517_REQ_518_all_skips_cleanly_before_specs_are_switched_on(self):
        self.make_repo("[]", "")
        with cwd(self.tmp):
            self.assertEqual(cli.main(["all"]), 0)

    def test_REQ_515_REQ_529_all_passes_when_tests_pass_and_cover_every_requirement(self):
        # The "test suite" is a script that writes a passing JUnit result. The interpreter path
        # uses forward slashes: a Windows path in a TOML double-quoted string breaks on "\U".
        write(self.tmp, "write_junit.py",
              "import pathlib\np = pathlib.Path('test-results'); p.mkdir(exist_ok=True)\n"
              f"(p / 'junit.xml').write_text({junit([('test_REQ_001_does_a', 'pass')])!r})\n")
        exe = sys.executable.replace("\\", "/")
        self.make_repo('["specs"]', f'\\"{exe}\\" write_junit.py')
        with cwd(self.tmp):
            self.assertEqual(cli.main(["all", "--require-commits"]), 0)
            self.assertIn("| REQ-001 |", Path("rtm.md").read_text())

    def test_REQ_545_roots_flag_lints_a_folder_outside_the_config(self):
        self.make_repo("[]", "")
        write(self.tmp, "openspec/changes/add-x/specs/orders/spec.md", "- REQ-002: Orders should be fast.\n")
        with cwd(self.tmp):
            self.assertEqual(cli.main(["lint"]), 0)
            self.assertEqual(cli.main(["lint", "--roots", "openspec/changes/add-x/specs"]), 1)

    def test_REQ_516_specs_on_but_no_test_command_fails(self):
        self.make_repo('["specs"]', "")
        with cwd(self.tmp):
            self.assertEqual(cli.main(["test"]), 1)

    def test_REQ_538_REQ_540_config_reads_all_sections(self):
        self.make_repo('["specs"]', "pytest --junitxml=test-results/junit.xml")
        cfg = load_config(str(self.tmp / "tools/gates.toml"))
        self.assertEqual(cfg.spec_roots, ["specs"])
        self.assertTrue(cfg.test_command.startswith("pytest"))
        self.assertEqual(cfg.design_dirs, ["docs/designs"])

    SPEC = str(Path("specs/a/spec.md"))

    def spec(self, text: str) -> None:
        """A repo whose spec is `text`."""
        self.make_repo('["specs"]', "")
        write(self.tmp, "specs/a/spec.md", text)

    def results(self, *cases: tuple[str, str]) -> None:
        write(self.tmp, "test-results/junit.xml", junit(list(cases)))

    def matrix(self) -> str:
        return (self.tmp / "rtm.md").read_text(encoding="utf-8")

    def test_REQ_506_missing_root_fails_lint_and_rtm_and_is_named(self):
        self.make_repo('["no/such/root"]', "")
        for gate in ("lint", "rtm"):
            with self.subTest(gate=gate):
                code, _, err = self.gates(gate)
                self.assertEqual(code, 1)
                self.assertIn("'no/such/root' does not exist", err)

    def test_REQ_507_lint_without_roots_prints_skipped(self):
        self.make_repo("[]", "")
        code, out, _ = self.gates("lint")
        self.assertEqual(code, 0)
        self.assertIn("lint: SKIPPED. [specs] roots is empty", out)

    def test_REQ_508_roots_without_requirements_fail_lint(self):
        self.spec("# Nothing here\n")
        code, _, err = self.gates("lint")
        self.assertEqual(code, 1)
        self.assertIn("no requirements found", err)

    def test_REQ_509_non_ears_report_has_file_line_and_id(self):
        self.spec("# Spec\n\n- REQ-001: Orders should be fast.\n")
        code, _, err = self.gates("lint")
        self.assertEqual(code, 1)
        self.assertIn(f"{self.SPEC}:3: REQ-001 is not EARS", err)

    def test_REQ_511_requirement_without_text_fails_lint(self):
        self.spec("### Requirement: REQ-001 Orders\n### Requirement: REQ-002 Log\nTHE system SHALL log it.\n")
        code, _, err = self.gates("lint")
        self.assertEqual(code, 1)
        self.assertIn(f"{self.SPEC}:1: REQ-001 has no requirement text", err)

    def test_REQ_512_every_place_of_a_duplicate_id_is_listed(self):
        self.spec("- REQ-001: THE system SHALL do A.\n- REQ-001: THE system SHALL do B.\n")
        write(self.tmp, "specs/b/spec.md", "- REQ-001: THE system SHALL do C.\n")
        code, _, err = self.gates("lint")
        self.assertEqual(code, 1)
        self.assertIn(f"{self.SPEC}:1, {self.SPEC}:2, {Path('specs/b/spec.md')}:1", err)

    def test_REQ_513_malformed_id_report_has_file_line_and_format(self):
        self.spec("- REQ-001: THE system SHALL do A.\n- REQ-01: THE system SHALL do B.\n")
        code, _, err = self.gates("lint")
        self.assertEqual(code, 1)
        self.assertIn(f"{self.SPEC}:2: 'REQ-01' is not a valid ID. Use REQ-ddd or REQ-SEC-ddd", err)

    def test_REQ_514_clean_lint_prints_the_count(self):
        self.spec("- REQ-001: THE system SHALL do A.\n- REQ-002: THE system SHALL do B.\n")
        self.assertEqual(self.gates("lint"), (0, "lint: 2 requirements OK\n", ""))

    def test_REQ_515_status_of_the_shell_command_is_passed_through(self):
        self.make_repo('["specs"]', "exit 3")  # exit is a shell builtin, so this also needs the shell
        self.assertEqual(self.gates("test")[0], 3)

    def test_REQ_517_no_command_and_no_roots_prints_skipped(self):
        self.make_repo("[]", "")
        code, out, _ = self.gates("test")
        self.assertEqual(code, 0)
        self.assertIn("test: SKIPPED", out)

    def test_REQ_518_rtm_without_roots_prints_skipped_and_writes_nothing(self):
        self.make_repo("[]", "")
        code, out, _ = self.gates("rtm")
        self.assertEqual(code, 0)
        self.assertIn("rtm: SKIPPED", out)
        self.assertFalse((self.tmp / "rtm.md").exists())

    def test_REQ_519_roots_without_requirements_fail_rtm(self):
        self.spec("# Nothing here\n")
        self.results(("test_a", "pass"))
        code, _, err = self.gates("rtm")
        self.assertEqual(code, 1)
        self.assertIn("no requirements found", err)

    def test_REQ_520_every_file_of_every_pattern_is_read(self):
        self.spec("".join(f"- REQ-00{n}: THE system SHALL do {n}.\n" for n in (1, 2, 3)))
        write(self.tmp, "tools/gates.toml",
              '[specs]\nroots = ["specs"]\n[tests]\njunit = ["test-results/*.xml", "build/**/junit.xml"]\n')
        for rel, name in (("test-results/a.xml", "test_REQ_001_a"), ("test-results/b.xml", "test_REQ_002_b"),
                          ("build/x/y/junit.xml", "test_REQ_003_c")):
            write(self.tmp, rel, junit([(name, "pass")]))
        self.assertEqual(self.gates("rtm")[0], 0, self.matrix())

    def test_REQ_520_both_junit_roots_count(self):
        self.spec("- REQ-001: THE system SHALL do A.\n")
        case = '<testcase name="test_REQ_001_a"/>'
        for root, text in (("testsuite", f"<testsuite>{case}</testsuite>"),
                           ("testsuites", f"<testsuites><testsuite>{case}</testsuite></testsuites>")):
            with self.subTest(root=root):
                write(self.tmp, "test-results/junit.xml", text)
                self.assertEqual(self.gates("rtm")[0], 0, self.matrix())

    def test_REQ_520_another_root_does_not_count(self):
        self.spec("- REQ-001: THE system SHALL do A.\n- REQ-002: THE system SHALL do B.\n")
        write(self.tmp, "test-results/b.xml", junit([("test_REQ_002_b", "pass")]))
        case = '<testcase name="test_REQ_001_a"/>'
        for text in (f"<report>{case}</report>", f"<report><testsuite>{case}</testsuite></report>"):
            with self.subTest(text=text):
                write(self.tmp, "test-results/report.xml", text)
                code = self.gates("rtm")[0]
                row = next(line for line in self.matrix().splitlines() if line.startswith("| REQ-001 "))
                self.assertEqual((code, row.split("|")[-2].strip()), (1, "NO TEST"))

    def test_REQ_522_truncated_result_file_is_named(self):
        self.spec("- REQ-001: THE system SHALL do A.\n")
        write(self.tmp, "test-results/cut.xml", '<testsuite><testcase name="test_REQ')
        code, _, err = self.gates("rtm")
        self.assertEqual(code, 1)
        for words in ("cut.xml can't be read as XML", *ADVICE):
            self.assertIn(words, err)

    def test_REQ_522_a_file_in_an_encoding_that_cannot_be_read_is_named(self):
        self.spec("- REQ-001: THE system SHALL do A.\n")
        self.results(("test_REQ_001_a", "pass"))
        for name in ("unknown-encoding", "multi-byte"):
            with self.subTest(name):
                write(self.tmp, "test-results/odd.xml", UNREADABLE[name])
                code, _, err = self.gates("rtm")
                self.assertEqual(code, 1)
                for words in ("odd.xml can't be read as XML", *ADVICE):
                    self.assertIn(words, err)

    def test_REQ_612_a_result_file_in_another_format_is_named(self):
        self.spec("- REQ-001: THE system SHALL do A.\n")
        self.results(("test_REQ_001_a", "pass"))
        for root, text in OTHER_FORMATS.items():
            with self.subTest(root):
                write(self.tmp, "test-results/odd.xml", text)
                code, _, err = self.gates("rtm")
                self.assertEqual(code, 1)
                for words in ("odd.xml holds test results in another format", f"<{root}>", "write JUnit XML",
                              "make [tests] junit leave it out", "If it is an old result, delete it"):
                    self.assertIn(words, err)
                self.assertFalse((self.tmp / "rtm.md").exists())

    def test_REQ_612_passed_tests_in_another_format_are_refused_also_as_the_only_result(self):
        self.spec("- REQ-001: THE system SHALL do A.\n")
        write(self.tmp, "test-results/odd.xml", '<test-run result="Passed" failed="0"/>')
        for name in ("only", "beside"):
            with self.subTest(name):
                if name == "beside":
                    self.results(("test_REQ_001_a", "pass"))
                code, _, err = self.gates("rtm")
                self.assertEqual(code, 1)
                self.assertIn("odd.xml holds test results in another format", err)
                self.assertNotIn("Run the tests first", err)

    def test_REQ_522_a_folder_beside_a_result_file_is_left_out(self):
        self.spec("- REQ-001: THE system SHALL do A.\n")
        self.results(("test_REQ_001_a", "pass"))
        (self.tmp / "test-results/a.xml").mkdir()
        code, _, err = self.gates("rtm")
        self.assertEqual((code, err), (0, ""))

    def test_REQ_521_REQ_522_only_a_folder_matches(self):
        self.spec("- REQ-001: THE system SHALL do A.\n")
        (self.tmp / "test-results/a.xml").mkdir(parents=True)
        code, _, err = self.gates("rtm")
        self.assertEqual(code, 1)
        self.assertIn("Run the tests first", err)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "no named pipes here")
    def test_REQ_522_a_named_pipe_is_not_opened(self):
        self.spec("- REQ-001: THE system SHALL do A.\n")
        self.results(("test_REQ_001_a", "pass"))
        os.mkfifo(self.tmp / "test-results/p.xml")
        env = {**os.environ, "PYTHONPATH": str(Path(cli.__file__).parents[1])}
        # A child process, because opening the pipe would wait for a writer without end.
        done = subprocess.run([sys.executable, "-P", "-m", "pipeline_gates", "rtm"], cwd=self.tmp, env=env,
                              capture_output=True, text=True, timeout=30)
        self.assertEqual((done.returncode, done.stderr), (0, ""))

    def test_REQ_525_skipped_only_and_no_test_fail_the_gate(self):
        self.spec("- REQ-001: THE system SHALL do A.\n")
        for case, status in ((("test_REQ_001_a", "skip"), "SKIPPED ONLY"), (("test_a", "pass"), "NO TEST")):
            with self.subTest(status=status):
                self.results(case)
                self.assertEqual(self.gates("rtm")[0], 1)
                self.assertIn(f"| {status} |", self.matrix())

    def test_REQ_524_a_passing_test_does_not_hide_a_failing_one(self):
        self.spec("- REQ-001: THE system SHALL do A.\n")
        self.results(("test_REQ_001_a", "pass"), ("test_REQ_001_b", "fail"))
        self.assertEqual(self.gates("rtm")[0], 1)
        self.assertIn("| FAILING TEST |", self.matrix())

    def test_REQ_526_older_commits_are_read(self):
        self.spec("- REQ-001: THE system SHALL do A.\n")
        subprocess.run(["git", "-C", str(self.tmp), "-c", "user.name=T", "-c", "user.email=t@example.com",
                        "commit", "-q", "--allow-empty", "-m", "chore: later"], check=True)
        self.results(("test_REQ_001_a", "pass"))
        self.assertEqual(self.gates("rtm", "--require-commits")[0], 0, self.matrix())

    def test_REQ_528_require_commits_flag_decides_whether_a_missing_commit_fails(self):
        self.spec("- REQ-001: THE system SHALL do A.\n- REQ-002: THE system SHALL do B.\n")  # only REQ-001 has a commit
        self.results(("test_REQ_001_a", "pass"), ("test_REQ_002_b", "pass"))
        self.assertEqual(self.gates("rtm")[0], 0)
        self.assertNotIn("NO COMMIT", self.matrix())
        self.assertEqual(self.gates("rtm", "--require-commits")[0], 1)
        self.assertEqual(self.matrix().count("| NO COMMIT |"), 1)

    def test_REQ_529_matrix_is_sorted_and_written_on_a_failing_run(self):
        long = "THE system SHALL " + "x" * 80
        self.spec(f"- REQ-002: {long}\n- REQ-001: THE system SHALL do A.\n")
        self.results(("test_REQ_001_a", "pass"))
        sha = subprocess.run(["git", "-C", str(self.tmp), "rev-parse", "HEAD"], check=True,
                             capture_output=True, text=True).stdout[:8]
        self.assertEqual(self.gates("rtm")[0], 1)
        self.assertEqual(self.matrix().splitlines()[2:], [
            "| Requirement | Statement | Passing tests | Commits | Status |",
            "| --- | --- | --- | --- | --- |",
            f"| REQ-001 | THE system SHALL do A. | tests.test_orders::test_REQ_001_a | {sha} | OK |",
            f"| REQ-002 | {long[:77]}... | - | - | NO TEST |"])

    def test_REQ_530_REQ_554_unknown_id_is_warned_about_and_listed_and_the_gate_passes(self):
        self.spec("- REQ-001: THE system SHALL do A.\n")
        self.results(("test_REQ_001_a", "pass"), ("test_REQ_999_b", "pass"))
        code, _, err = self.gates("rtm")
        self.assertEqual(code, 0)
        self.assertIn("warning: tests reference REQ-999", err)
        self.assertTrue(self.matrix().endswith("| OK |\n\nTests reference IDs that no spec defines: REQ-999\n"))

    def test_REQ_531_history_that_cannot_be_read_fails_with_gits_message(self):
        write(self.tmp, "tools/gates.toml", '[specs]\nroots = ["specs"]\n')
        write(self.tmp, "specs/a/spec.md", "- REQ-001: THE system SHALL do A.\n")
        self.results(("test_REQ_001_a", "pass"))
        with mock.patch.dict(os.environ, {"LC_ALL": "C"}):
            code, _, err = self.gates("rtm")
        self.assertEqual(code, 1)
        self.assertIn("not a git repository", err)

    def test_REQ_555_missing_git_fails_and_says_how_to_fix_it(self):
        self.spec("- REQ-001: THE system SHALL do A.\n")
        self.results(("test_REQ_001_a", "pass"))
        empty = tempfile.mkdtemp()
        folder = program(self.tmp / "bin", GIT).parent
        for case, path in (("no git", empty), ("no PATH", None), ("only in the repo", str(folder))):
            with self.subTest(case), mock.patch.dict(os.environ), \
                    mock.patch.object(subprocess, "run") as run:
                os.environ.pop("PATH", None)
                if path is not None:
                    os.environ["PATH"] = path
                code, _, err = self.gates("rtm")
                self.assertEqual((code, run.call_count), (1, 0))
                for words in ("git not found", "Install Git", "PATH"):
                    self.assertIn(words, err)

    def test_REQ_SEC_507_rtm_starts_the_git_outside_the_repo(self):
        self.spec("- REQ-001: THE system SHALL do A.\n")
        self.results(("test_REQ_001_a", "pass"))
        program(self.tmp, GIT)
        program(self.tmp / "bin", GIT)
        real = program(Path(tempfile.mkdtemp()), GIT)
        path = os.pathsep.join(["", str(self.tmp / "bin"), str(real.parent)])
        with mock.patch.dict(os.environ, {"PATH": path}), \
                mock.patch.object(subprocess, "run",
                                  return_value=subprocess.CompletedProcess([], 0, "", "")) as run:
            code, _, _ = self.gates("rtm")
        self.assertEqual((code, [c.args[0][0] for c in run.call_args_list]), (0, [str(real)]))

    def test_REQ_SEC_500_an_id_in_a_comment_is_not_coverage(self):
        self.spec("- REQ-001: THE system SHALL do A.\n")
        write(self.tmp, "tests/test_a.py", "# REQ-001\ndef test_a(): pass\n")
        self.results(("test_a", "pass"))
        self.assertEqual(self.gates("rtm")[0], 1)
        self.assertIn("| NO TEST |", self.matrix())

    def test_REQ_538_every_setting_is_read_from_the_given_or_default_file(self):
        text = ('[specs]\nroots = ["r"]\n[tests]\ncommand = "c"\njunit = ["j.xml", "k.xml"]\n'
                '[mermaid]\ndesign_dirs = ["d"]\n')
        write(self.tmp, "tools/gates.toml", text)
        write(self.tmp, "other.toml", text.replace('"r"', '"other"'))
        with cwd(self.tmp):
            cfg = load_config()
        self.assertEqual((cfg.spec_roots, cfg.test_command, cfg.junit, cfg.design_dirs),
                         (["r"], "c", ["j.xml", "k.xml"], ["d"]))
        self.assertIn("'other' does not exist", self.gates("lint", "--config", "other.toml")[2])

    def test_REQ_539_missing_config_fails_with_advice(self):
        code, _, err = self.gates("lint")
        self.assertEqual(code, 1)
        self.assertIn("Run from the repo root, or pass --config", err)

    def test_REQ_540_defaults_of_an_empty_file(self):
        cfg = load_config(str(write(self.tmp, "gates.toml", "")))
        self.assertEqual((cfg.spec_roots, cfg.test_command, cfg.junit, cfg.design_dirs),
                         ([], "", ["test-results/*.xml"], ["docs/designs"]))

    def test_REQ_541_a_single_junit_string_is_one_pattern(self):
        cfg = load_config(str(write(self.tmp, "gates.toml", '[tests]\njunit = "out/*.xml"\n')))
        self.assertEqual(cfg.junit, ["out/*.xml"])

    def test_REQ_542_invalid_toml_prints_the_parse_error(self):
        write(self.tmp, "tools/gates.toml", '[tests]\ncommand = "C:\\Users\\x.exe"\n')
        code, _, err = self.gates("lint")
        self.assertEqual(code, 1)
        self.assertRegex(err, r"\Apipeline-gates: .*line 2.*\n\Z")

    def test_REQ_543_one_known_gate_is_required(self):
        write(self.tmp, "tools/gates.toml", "")
        for gate in ("lint", "test", "rtm", "mermaid", "all"):
            with self.subTest(gate=gate):
                self.assertEqual(self.gates(gate)[0], 0)
        code, _, err = self.gates("security")
        self.assertEqual(code, 2)
        self.assertIn("usage:", err)

    def run_all(self, failing: str | None = None) -> tuple[list[str], int, str]:
        """`all` with each gate faked: (gates that ran, exit status, stderr). `failing` exits 5."""
        write(self.tmp, "tools/gates.toml", "")
        ran = []

        def fake(gate):
            return lambda *_: ran.append(gate) or (5 if gate == failing else 0)

        order = ("lint", "test", "rtm", "mermaid")
        with mock.patch.multiple(cli, **{f"run_{g}": fake(g) for g in order}):
            code, _, err = self.gates("all")
        return ran, code, err

    def test_REQ_544_all_runs_in_order_and_stops_at_the_first_failure(self):
        order = ["lint", "test", "rtm", "mermaid"]
        self.assertEqual(self.run_all()[:2], (order, 0))
        for i, gate in enumerate(order):
            with self.subTest(failing=gate):
                self.assertEqual(self.run_all(gate)[:2], (order[:i + 1], 5))

    def test_REQ_546_version(self):
        self.assertEqual(self.gates("--version"), (0, f"pipeline-gates {__version__}\n", ""))

    def test_REQ_547_errors_are_printed_without_a_stack_trace(self):
        write(self.tmp, "tools/gates.toml", "")
        for error in (FileNotFoundError, ValueError, RuntimeError, OSError):
            with self.subTest(error=error.__name__), mock.patch.object(cli, "run_lint", side_effect=error("boom")):
                self.assertEqual(self.gates("lint"), (1, "", "pipeline-gates: boom\n"))

    def test_REQ_548_messages_are_prefixed_and_split_over_the_streams(self):
        self.spec("- REQ-001: Orders should be fast.\n")
        _, out, err = self.gates("lint")
        self.assertEqual(out, "")
        self.assertTrue(err.startswith("lint: "), err)
        self.results(("test_REQ_001_a", "pass"), ("test_REQ_999_b", "pass"))
        _, out, err = self.gates("rtm")
        self.assertRegex(out, r"\Artm: wrote .*\n\Z")
        self.assertRegex(err, r"\Artm: warning: .*\n\Z")

    def test_REQ_553_the_failed_gate_is_named(self):
        for gate in ("lint", "test", "rtm", "mermaid"):
            with self.subTest(gate=gate):
                self.assertEqual(self.run_all(gate)[2], f"{gate}: FAILED\n")


class NothingChecked(Base):
    """A gate must not pass when it checked nothing. The result files are cut-down copies of real output."""

    JEST_TODO = ('<testsuites tests="1" failures="0"><testsuite name="undefined" errors="0" failures="0" skipped="0" '
                 'tests="1"><testcase classname=" REQ-001 greets" name=" REQ-001 greets" time="0"></testcase>'
                 '<testcase classname=" other" name=" other" time="0.001"></testcase></testsuite></testsuites>')
    JEST_QUICK = ('<testsuites tests="2" failures="0"><testsuite name="undefined" errors="0" failures="0" skipped="0" '
                  'tests="2"><testcase classname=" REQ-001 greets" name=" REQ-001 greets" time="0"></testcase>'
                  '<testcase classname=" other" name=" other" time="0"></testcase></testsuite></testsuites>')
    SUREFIRE_RERUN = ('<testsuite name="ATest" tests="1" errors="0" skipped="0" failures="0">'
                      '<testcase name="REQ_001_ok" classname="ATest" time="0.0"/>'
                      '<testcase name="other" classname="ATest" time="0.003"><flakyFailure message="x"/></testcase>'
                      '</testsuite>')
    GOOGLETEST_DISABLED = ('<testsuites tests="1" failures="0" disabled="1"><testsuite name="REQ_001" tests="1" '
                           'failures="0" disabled="1"><testcase name="DISABLED_greets" status="notrun" '
                           'result="suppressed" time="0." classname="REQ_001"/></testsuite></testsuites>')
    CTEST_DISABLED = ('<testsuite name="(empty)" tests="1" failures="0" disabled="1" skipped="0">'
                      '<testcase name="REQ-001_greets" classname="REQ-001_greets" time="0" status="disabled">'
                      '<properties/><system-out>Disabled</system-out></testcase></testsuite>')
    PLAYWRIGHT_FAIL = ('<testsuites tests="1" failures="0"><testsuite name="a.spec.js" tests="1" failures="0">'
                       '<testcase name="REQ-001 greets" classname="a.spec.js" time="0.005"><properties>'
                       '<property name="fail" value=""></property></properties></testcase></testsuite></testsuites>')
    # Surefire 3.0.0 writes the time 0 as "0", later versions as "0.0".
    SUREFIRE_3_0_RERUN = SUREFIRE_RERUN.replace('"0.0"', '"0"')
    PLAYWRIGHT_FAIL_THAT_PASSED = PLAYWRIGHT_FAIL.replace(
        "</testcase>", '<failure message="x">Expected to fail, but passed.</failure></testcase>')
    NODE_FAILING_TODO = ('<testsuites><testcase name="REQ-001 greets" time="0.0006" classname="test" failure="1 == 2">'
                         '<skipped type="todo" message="true"/><failure message="1 == 2"/></testcase></testsuites>')

    def setUp(self):
        super().setUp()
        self.config('[specs]\nroots = ["specs"]\n')
        write(self.tmp, "specs/a/spec.md", "- REQ-001: THE system SHALL do A.\n")
        subprocess.run(["git", "init", "-q", str(self.tmp)], check=True)
        subprocess.run(["git", "-C", str(self.tmp), "-c", "user.name=T", "-c", "user.email=t@example.com",
                        "commit", "-q", "--allow-empty", "-m", "feat: a"], check=True)

    def config(self, text: str) -> None:
        write(self.tmp, "tools/gates.toml", text)

    def refused(self, gate: str, *says: str) -> str:
        """The gate exits 1, says each text on standard error, and shows no stack trace. Returns that text."""
        code, out, err = self.gates(gate)
        self.assertEqual(code, 1, out)
        for words in says:
            self.assertIn(words, err)
        return err

    def rtm(self, xml: str) -> str:
        """The status that rtm gives REQ-001 from this result file."""
        (self.tmp / "rtm.md").unlink(missing_ok=True)
        write(self.tmp, "test-results/r.xml", xml)
        self.gates("rtm")
        row = next(ln for ln in (self.tmp / "rtm.md").read_text(encoding="utf-8").splitlines() if "| REQ-001 |" in ln)
        return row.split("|")[-2].strip()

    def after_command(self, xml: str) -> tuple[int, str, str]:
        """The test gate, with a command that writes this result file and exits 0."""
        write(self.tmp, "cmd.py", "import pathlib\np = pathlib.Path('test-results'); p.mkdir(exist_ok=True)\n"
                                  f"(p / 'r.xml').write_text({xml!r})\n")
        command = f'"{Path(sys.executable).as_posix()}" cmd.py'
        self.config(f"[tests]\ncommand = {json.dumps(command)}\n")
        return self.gates("test")

    # settings

    def test_REQ_558_an_unknown_key_stops_every_gate(self):
        self.config('[specs]\nroot = ["specs"]\n')
        for gate in ("lint", "test", "rtm", "mermaid", "all"):
            with self.subTest(gate):
                self.refused(gate, "tools/gates.toml", "'root'", "[specs]", "roots")

    def test_REQ_558_an_unknown_section_or_a_key_outside_a_section_is_named(self):
        for text, name in (('[spec]\nroots = ["specs"]\n', "spec"), ('roots = ["specs"]\n', "roots")):
            with self.subTest(name):
                self.config(text)
                self.refused("lint", f"'{name}'", "specs, tests, mermaid")

    def test_REQ_559_a_value_of_the_wrong_type_is_named(self):
        for text, setting, wanted in (
                ('[specs]\nroots = "specs"\n', "[specs] roots", "a list of texts"),
                ('[specs]\nroots = [1]\n', "[specs] roots", "a list of texts"),
                ('[mermaid]\ndesign_dirs = "docs/designs"\n', "[mermaid] design_dirs", "a list of texts"),
                ('[tests]\ncommand = ["pytest"]\n', "[tests] command", "a text"),
                ('[tests]\ncommand = false\n', "[tests] command", "a text"),
                ('[tests]\njunit = [1]\n', "[tests] junit", "a text or a list of texts"),
                ("specs = 1\n", "[specs]", "a section")):
            with self.subTest(text):
                self.config(text)
                self.refused("mermaid", f"{setting} must be {wanted}")

    # results, in the test gate

    def test_REQ_560_a_failure_in_the_results_fails_the_gate(self):
        for name, case in (("failure", '<testcase classname="t" name="b"><failure/></testcase>'),
                           ("error", '<testcase classname="t" name="b"><error/></testcase>'),
                           ("status fail", '<testcase classname="t" name="b" status="fail"/>'),
                           ("status failed", '<testcase classname="t" name="b" status="failed"/>')):
            with self.subTest(name):
                code, _, err = self.after_command(f'<testsuite><testcase name="a"/>{case}</testsuite>')
                self.assertEqual(code, 1)
                self.assertIn("t::b", err)

    def test_REQ_560_an_error_outside_a_test_case_fails_the_gate(self):
        for name, xml in (("in a suite", '<testsuites><testsuite><error message="x"/><testcase name="a"/></testsuite></testsuites>'),
                          ("in the root", '<testsuites><failure/><testsuite><testcase name="a"/></testsuite></testsuites>')):
            with self.subTest(name):
                code, _, err = self.after_command(xml)
                self.assertEqual(code, 1)
                self.assertIn("r.xml", err)

    def test_REQ_560_a_failing_todo_is_not_a_failure(self):
        xml = self.NODE_FAILING_TODO.replace("</testsuites>", '<testcase name="a"/></testsuites>')
        self.assertEqual(self.after_command(xml)[0], 0)

    def test_REQ_561_no_passed_test_fails_the_gate(self):
        for name, xml in (("no test", "<testsuites/>"), ("skipped", junit([("a", "skip"), ("b", "skip")])),
                          ("disabled", self.GOOGLETEST_DISABLED)):
            with self.subTest(name):
                code, _, err = self.after_command(xml)
                self.assertEqual(code, 1)
                self.assertIn("no test passed", err)

    # results, in rtm

    def test_REQ_525_REQ_562_a_test_that_proves_nothing_does_not_count(self):
        for name, xml in (("GoogleTest", self.GOOGLETEST_DISABLED), ("CTest", self.CTEST_DISABLED),
                          ("Playwright", self.PLAYWRIGHT_FAIL)):
            with self.subTest(name):
                self.assertEqual(self.rtm(xml), "SKIPPED ONLY")

    def test_REQ_563_a_jest_todo_stops_test_and_rtm(self):
        code, _, err = self.after_command(self.JEST_TODO)
        self.assertEqual(code, 1)
        self.assertIn("r.xml", err)
        self.assertIn("test.skip", err)
        self.config('[specs]\nroots = ["specs"]\n')
        self.refused("rtm", "r.xml", "test.skip")

    def test_REQ_524_REQ_560_an_expected_failure_that_passed_is_a_failure(self):
        self.assertEqual(self.rtm(self.PLAYWRIGHT_FAIL_THAT_PASSED), "FAILING TEST")
        code, _, err = self.after_command(self.PLAYWRIGHT_FAIL_THAT_PASSED)
        self.assertEqual(code, 1)
        self.assertIn("REQ-001 greets", err)

    def test_REQ_563_other_files_with_a_low_count_or_the_time_0_are_read(self):
        marked = self.JEST_TODO.replace('greets" time="0"></testcase>', 'greets" time="0"><skipped/></testcase>')
        self.assertEqual(self.rtm(marked), "SKIPPED ONLY")
        for name, xml in (("Jest", self.JEST_QUICK), ("Surefire", self.SUREFIRE_RERUN),
                          ("Surefire 3.0.0", self.SUREFIRE_3_0_RERUN)):
            with self.subTest(name):
                self.assertEqual(self.rtm(xml), "OK")

    # specs

    def test_REQ_564_a_spec_file_in_which_nothing_was_read_is_named(self):
        write(self.tmp, "specs/b/spec.md", "- **FR-001**: System MUST bill people\n")
        write(self.tmp, "specs/c/spec.md", "")
        write(self.tmp, "test-results/r.xml", junit([("REQ-001", "pass")]))
        for gate in ("lint", "rtm"):
            with self.subTest(gate):
                err = self.refused(gate, str(Path("specs/b/spec.md")), str(Path("specs/c/spec.md")))
                self.assertNotIn(str(Path("specs/a/spec.md")), err)

    def test_REQ_564_every_root_without_a_spec_file_is_named(self):
        self.config('[specs]\nroots = ["specs", "more", "other"]\n')
        write(self.tmp, "more/requirements.md", "- REQ-002: THE system SHALL do B.\n")
        (self.tmp / "other/spec.md").mkdir(parents=True)
        write(self.tmp, "specs/b/spec.md", "")
        write(self.tmp, "test-results/r.xml", junit([("REQ-001", "pass")]))
        for gate in ("lint", "rtm"):
            with self.subTest(gate):
                self.refused(gate, f"found in {Path('specs/b/spec.md')}, more, other.")

    def test_REQ_508_REQ_564_an_openspec_delta_that_only_renames_is_accepted(self):
        renamed = "## RENAMED Requirements\n- FROM: `### Requirement: A`\n- TO: `### Requirement: B`\n"
        write(self.tmp, "specs/b/spec.md", renamed)
        self.assertEqual(self.gates("lint"), (0, "lint: 1 requirements OK\n", ""))
        with self.subTest("REQ-508: nothing else to lint"):
            code, _, err = self.gates("lint", "--roots", "specs/b")
            self.assertEqual(code, 1)
            self.assertIn("no requirements found", err)
        write(self.tmp, "specs/b/spec.md", renamed + "## ADDED Requirements\n### Requirement: No ID\nTHE system SHALL.\n")
        self.refused("lint", str(Path("specs/b/spec.md")))

    def test_REQ_564_a_rename_heading_is_read_as_openspec_reads_it(self):
        pair = "- FROM: `### Requirement: A`\n- TO: `### Requirement: B`\n"
        for heading in ("## Renamed requirements", "##\tRENAMED  Requirements", "## RENAMED Requirements ##",
                        "\ufeff## RENAMED Requirements"):
            with self.subTest(heading):
                write(self.tmp, "specs/b/spec.md", f"{heading}\n{pair}")
                self.assertEqual(self.gates("lint"), (0, "lint: 1 requirements OK\n", ""))

    def test_REQ_564_a_file_with_any_section_beside_the_renames_is_named(self):
        renamed = "## RENAMED Requirements\n- FROM: `### Requirement: A`\n- TO: `### Requirement: B`\n"
        for more in ("## Added requirements\n### Requirement: No ID\nTHE system SHALL x.\n",
                     "##\tADDED Requirements\n### Requirement: No ID\nTHE system SHALL x.\n",
                     "## Requirements\n### Requirement: No ID\nTHE system SHALL x.\n",
                     "### Functional Requirements\n- **FR-001**: System MUST bill people\n"):
            with self.subTest(more):
                write(self.tmp, "specs/b/spec.md", renamed + more)
                self.refused("lint", str(Path("specs/b/spec.md")))

    def test_REQ_519_REQ_564_only_malformed_ids_are_reported_by_lint_and_fail_rtm(self):
        write(self.tmp, "specs/a/spec.md", "- REQ-01: THE system SHALL do A.\n")
        write(self.tmp, "test-results/r.xml", junit([("a", "pass")]))
        self.refused("lint", "'REQ-01' is not a valid ID")
        self.refused("rtm", "no requirements found")

    def test_REQ_505_spec_md_is_found_in_any_letter_case(self):
        write(self.tmp, "specs/b/Spec.md", "- REQ-002: Orders should be fast.\n")
        self.refused("lint", "REQ-002 is not EARS")

    # design folders

    def test_REQ_533_REQ_565_only_docs_designs_may_be_missing(self):
        self.config('[mermaid]\ndesign_dirs = ["docs/designs"]\n')
        self.assertEqual(self.gates("mermaid"), (0, Mermaid.SKIPPED, ""))
        self.config('[mermaid]\ndesign_dirs = ["docs/designs", "docs/desings", "Docs/Designs"]\n')
        err = self.refused("mermaid", "'docs/desings' is not a folder", "'Docs/Designs' is not a folder")
        self.assertNotIn("'docs/designs'", err)
        self.config('[mermaid]\ndesign_dirs = ["docs/designs"]\n')
        write(self.tmp, "docs/designs", "a file")
        self.refused("mermaid", "'docs/designs' is not a folder")
        with self.subTest("a link to nothing"):
            (self.tmp / "docs/designs").unlink()
            (self.tmp / "gone").mkdir()  # a junction needs its target to exist when it is made
            self.link(self.tmp / "docs/designs", self.tmp / "gone")
            (self.tmp / "gone").rmdir()
            self.refused("mermaid", "'docs/designs' is not a folder")


class ReadOrReported(Base):
    """Lint reads every requirement that a spec holds, or says which one it didn't read."""

    A = "- REQ-001: THE system SHALL do A.\n"
    CLEAN = (0, "lint: 1 requirements OK\n", "")
    SPEC = str(Path("specs/a/spec.md"))

    def lint(self, text: str, *argv: str) -> tuple[int, str, str]:
        write(self.tmp, "tools/gates.toml", '[specs]\nroots = ["specs"]\n')
        write(self.tmp, "specs/a/spec.md", text)
        return self.gates("lint", *argv)

    def assert_unread(self, text: str, places: str, rid: str = "REQ-009"):
        code, _, err = self.lint(text)
        self.assertEqual(code, 1, err)
        self.assertEqual(re.findall(r"^lint: (\S+) is named, but .* was read: (.*?)\. ", err, re.M), [(rid, places)], err)

    # code blocks

    def test_REQ_500_REQ_502_REQ_592_nothing_in_a_code_block_is_read(self):
        heading = "### Requirement: REQ-001 A\nTHE system SHALL do A.\n"
        for before, after in (("```", "```"), ("~~~", "~~~"), ("```markdown", "```"), ("  ```", "  ```"), ("\t~~~", "\t~~~"),
                              ("- ```", "  ```"), ("1. ~~~ md", "~~~"), ("```", "`````  "), ("```", ""),
                              ("````\n```\n~~~", "````"), ("~~~\n~~~ md\n```", "~~~")):
            for example in (self.A, heading):
                with self.subTest(before=before, after=after, example=example):
                    self.assertEqual(self.lint(f"{self.A}\n{before}\n{example}{after}\n"), self.CLEAN)

    def test_REQ_592_what_is_read_around_a_code_block(self):
        for text in (f"```\nx\n```\n{self.A}", f"```x``` y\n{self.A}", f"``\n{self.A}", f"````\n```\n````\n{self.A}"):
            with self.subTest(text):
                self.assertEqual(self.lint(text), self.CLEAN)

    def test_REQ_501_REQ_502_REQ_592_a_code_block_ends_a_statement(self):
        block = "```\nTHE system SHALL do B.\n```\n"
        for text in (f"- REQ-001: Do\n  A.\n{block}more\n", f"### Requirement: REQ-001 A\nDo\nA.\n{block}more\n",
                     f"### Requirement: REQ-001 A\n{block}Do A.\n", f"### Requirement: REQ-001 A\n\n{block}\nDo A.\n"):
            with self.subTest(text):
                self.assertIn("REQ-001 is not EARS", err := self.lint(text)[2])
                self.assertIn("Got: Do A.\n", err)

    def test_REQ_592_a_malformed_id_in_a_code_block_is_still_reported(self):
        code, _, err = self.lint(f"{self.A}\n```\nREQ-01\n```\n")
        self.assertEqual(code, 1)
        self.assertIn(f"{self.SPEC}:4: 'REQ-01' is not a valid ID", err)

    def test_REQ_593_a_byte_order_mark_changes_nothing(self):
        write(self.tmp, "test-results/r.xml", junit([("test_REQ_001_a", "pass")]))
        subprocess.run(["git", "init", "-q", str(self.tmp)], check=True)
        subprocess.run(["git", "-C", str(self.tmp), "-c", "user.name=T", "-c", "user.email=t@example.com",
                        "commit", "-q", "--allow-empty", "-m", "a"], check=True)
        for text in (self.A, "### Requirement: REQ-001 A\nTHE system SHALL do A.\n"):
            with self.subTest(text):
                self.assertEqual(self.lint("\ufeff" + text), self.CLEAN)
                self.assertEqual(self.gates("rtm")[0], 0)

    # IDs that were read nowhere

    def test_REQ_590_a_requirement_in_another_layout_is_reported(self):
        for name, line in {
            "no blank line before it": "REQ-009: THE system SHALL do B.",
            "underscores": "- REQ_009: THE system SHALL do B.",
            "lowercase": "- req-009: THE system SHALL do B.",
            "checkbox": "- [ ] REQ-009: THE system SHALL do B.",
            "table row": "| REQ-009 | THE system SHALL do B. |",
            "quote": "> REQ-009: THE system SHALL do B.",
            "no colon": "- REQ-009 THE system SHALL do B.",
            "full stop": "- REQ-009. THE system SHALL do B.",
            "backticks": "- `REQ-009`: THE system SHALL do B.",
            "brackets": "- [REQ-009]: THE system SHALL do B.",
            "italics": "- _REQ-009_: THE system SHALL do B.",
            "bold underscores": "- __REQ-009__: THE system SHALL do B.",
            "no text": "- REQ-009:",
            "text on the next line": "- REQ-009:\n  THE system SHALL do B.",
            "level 1 heading": "# Requirement: REQ-009 B",
            "bold in a heading": "### Requirement: **REQ-009** B",
            "heading of its own": "### REQ-009 B\nTHE system SHALL do B.",
            "non-breaking hyphen": "- REQ\u2011009: THE system SHALL do B.",
            "en dash": "- REQ\u2013009: THE system SHALL do B.",
            "minus sign": "- REQ\u2212009: THE system SHALL do B.",
            "space": "- REQ 009: THE system SHALL do B.",
            "non-breaking space": "- REQ\u00a0009: THE system SHALL do B.",
            "nothing between": "- REQ009: THE system SHALL do B.",
            "zero width space": "- REQ-\u200b009: THE system SHALL do B.",
            "bold number": "- REQ-**009**: THE system SHALL do B.",
            "escaped hyphen": "- REQ\\-009: THE system SHALL do B.",
            "comment": "<!-- REQ-009 -->",
        }.items():
            with self.subTest(name):
                # The first requirement has no bullet, so the next line continues its statement, whatever it holds.
                self.assert_unread(f"REQ-001: THE system SHALL do A.\n{line}\n", f"{self.SPEC}:2")

    def test_REQ_590_a_security_id_is_reported_in_its_usual_form(self):
        for typed in ("REQ_SEC_009", "req-sec-009", "REQ SEC 009", "REQSEC009", "Req\u2013Sec\u2011009"):
            with self.subTest(typed):
                self.assert_unread(f"{self.A}\nSee {typed}.\n", f"{self.SPEC}:3", "REQ-SEC-009")

    def test_REQ_590_each_place_is_listed_once(self):
        write(self.tmp, "specs/b/spec.md", "- REQ-002: THE system SHALL do B, as REQ-009 says.\n")
        self.assert_unread(f"{self.A}\nREQ-009, or `REQ_009`\n\nREQ-009\n",
                           f"{self.SPEC}:3, {self.SPEC}:5, {Path('specs/b/spec.md')}:1")

    def test_REQ_590_a_file_with_nothing_else_in_it(self):
        self.assert_unread("| REQ-009 | THE system SHALL do B. |\n", f"{self.SPEC}:1")
        self.assertIn(f"no requirements found in {self.SPEC}", self.gates("lint")[2])

    def test_REQ_590_REQ_592_a_requirement_cannot_disappear_in_a_code_block(self):
        for end in ("```\n", ""):
            with self.subTest(end=end):
                self.assert_unread(f"{self.A}\n```\n- REQ-009: THE system SHALL do B.\n{end}", f"{self.SPEC}:4")

    def test_REQ_590_every_layout_is_read_or_reported(self):
        bullets = ("", "- ", "* ", "+ ", "1. ", "1) ", "  - ", "\t", "- [ ] ", "- [x] ", "> ", "| ", "# ", "## ", "### ",
                   "### Requirement: ", "### requirement: ", " ### Requirement: ", "Requirement: ")
        wrappers = (("", ""), ("**", "**"), ("__", "__"), ("*", "*"), ("_", "_"), ("`", "`"), ("[", "]"), ("(", ")"),
                    ("<", ">"), ('"', '"'), ("~~", "~~"), ("***", "***"))
        joins = ("-", "_", " ", "", "\u2010", "\u2011", "\u2013", "\u2014", "\u2212", "\u00a0", "\u00ad", "\ufe58",
                 "\ufe63", "\uff0d")
        read = reported = 0
        for (left, right), end in itertools.product(wrappers, (": x", " - x", " x", ". x", ":", ":\n  x", " | x |")):
            lines = {}
            for n, (bullet, join, prefix) in enumerate(itertools.product(bullets, joins, ("REQ", "req", "REQ SEC")), 100):
                rid = f"REQ-SEC-{n}" if "SEC" in prefix else f"REQ-{n}"
                lines[rid] = f"{bullet}{left}{prefix.replace(' ', join)}{join}{n}{right}{end}"
            _, _, err = self.lint("\n\n".join(lines.values()) + "\n")
            is_read = set(re.findall(r": (\S+) (?:is not EARS|has no requirement text)", err))
            is_reported = set(re.findall(r"^lint: (\S+) is named, but", err, re.M))
            for rid, line in lines.items():
                self.assertTrue((rid in is_read) != (rid in is_reported), repr(line))
            read, reported = read + len(is_read), reported + len(is_reported)
        self.assertTrue(read and reported)

    def test_REQ_590_what_is_not_an_unread_id(self):
        for more in ("as `test_REQ_009_x` shows", "test_req_009", "test__REQ_009", "xREQ-009", "a REQ",
                     "see req 001, REQ_001, **REQ001**, [REQ-001](#req-001-a), __REQ-001__ and ___REQ-001___"):
            with self.subTest(more):
                self.assertEqual(self.lint(f"{self.A}\n{more}\n"), self.CLEAN)

    def test_REQ_504_REQ_590_a_malformed_word_is_reported_once(self):
        for word in ("REQ-009-x", "REQ_009_x", "REQ-SEC009", "REQ-0091", "REQ-009-REQ-008"):
            with self.subTest(word):
                code, _, err = self.lint(f"{self.A}\nSee {word}.\n")
                self.assertEqual((code, err.count("lint: ")), (1, 2), err)  # the word, then FAILED
                self.assertIn(f"{self.SPEC}:3: '{word}' is not a valid ID", err)

    def assert_malformed(self, word: str, around: str = "See {}."):
        code, _, err = self.lint(f"{self.A}\n{around.format(word)}\n")
        self.assertEqual((code, err.count("lint: ")), (1, 2), err)  # the word, then FAILED
        self.assertIn(f"{self.SPEC}:3: '{word}' is not a valid ID. Use REQ-ddd or REQ-SEC-ddd", err)

    def test_REQ_504_the_wrong_number_of_digits_is_reported_however_it_is_typed(self):
        for prefix, join, number in itertools.product(
                ("REQ", "req", "Req", "REQ SEC", "req sec"),
                ("-", "_", " ", "", "--", " - ", "\u2011", "\u2013", "\u2212", "\u00a0", "\\-", "-**"),
                ("7", "01", "0022", "0091", "002a", "009x", "01a", "0001a", "7B2", "009\u00e9", "01\u00e9a", "009\u306f")):
            with self.subTest(prefix=prefix, join=join, number=number):
                self.assert_malformed(prefix.replace(" ", join) + join + number)

    def test_REQ_504_another_family_is_reported_in_any_letter_case(self):
        for word in ("req-perf-001", "req_perf_001", "Req-Perf-1", "req-perf001", "req-perf-ui-01", "req_v2", "req-perf-001-a",
                     "req-secret-001", "REQ-PERF-001", "REQ-PERF", "REQ_abc", "REQ-001-x", "REQ-SEC001"):
            with self.subTest(word):
                self.assert_malformed(word)

    def test_REQ_504_a_malformed_id_is_found_whatever_stands_around_it(self):
        for around in ("- {}: THE system SHALL do B.", "- **{}**: x", "- __{}__: x", "_{}_", "`{}`", "[{}]", "| {} | x |",
                       "> {}", "### {} x", "```\n{}".replace("\n", " "), "x/{}/y", "{}, and more"):
            for word in ("req-01", "REQ0022", "req-perf-01"):
                with self.subTest(around, word=word):
                    self.assert_malformed(word, around)

    def test_REQ_504_REQ_590_three_digits_in_another_form_are_not_malformed(self):
        for typed in ("REQ-{}", "req-{}", "REQ{}", "req{}", "REQ_{}", "Req {}", "REQ\u2013{}", "req-{}-order-2", "(#req-{}-a)",
                      "REQ {}, 2 and 3"):
            with self.subTest(typed):
                self.assertEqual(self.lint(f"{self.A}\nSee {typed.format('001')}.\n"), self.CLEAN)
                self.assert_unread(f"{self.A}\nSee {typed.format('009')}.\n", f"{self.SPEC}:3")

    def test_REQ_504_words_that_are_not_ids_are_left_alone(self):
        for more in ("req-id", "req_body", "req-sec", "request", "required", "requests 10", "REQUEST-01", "prereq-01", "a req",
                     "req: 5", "req, 10", "req (10)", "test_REQ_01_x", "test_req_perf_1", "test__REQ_01", "Refs: REQ-", "REQ- x"):
            with self.subTest(more):
                self.assertEqual(self.lint(f"{self.A}\n{more}\n"), self.CLEAN)

    def test_REQ_590_the_configured_roots_count_with_the_roots_option(self):
        self.lint(self.A)
        write(self.tmp, "change/spec.md", "- REQ-002: THE system SHALL do B, as REQ-001 says.\n")
        self.assertEqual(self.gates("lint", "--roots", "change"), self.CLEAN)
        write(self.tmp, "tools/gates.toml", '[specs]\nroots = ["gone", "specs"]\n')
        self.assertEqual(self.gates("lint", "--roots", "change"), self.CLEAN)
        write(self.tmp, "tools/gates.toml", '[specs]\nroots = ["gone"]\n')
        code, _, err = self.gates("lint", "--roots", "change")
        self.assertEqual(code, 1)
        self.assertIn("REQ-001 is named, but", err)

    # headings that nothing was read from

    def test_REQ_591_a_requirement_heading_that_gave_nothing_is_reported(self):
        for heading in ("### Requirement: Order submission", "### requirement: B", "## REQUIREMENT : B", "# Requirement: B",
                        "  ### Requirement: B", "###Requirement: B", "### **Requirement:** B", "### __Requirement: B__",
                        "> ### Requirement: B", "- ### Requirement: B", "1. ### Requirement: B",
                        "### Requirement:", "### requirement: REQ-001 A", "# Requirement: REQ-001 A"):
            for before in ("", "\n"):
                with self.subTest(heading, before=before):
                    code, _, err = self.lint(f"{self.A}{before}{heading}\nTHE system SHALL do B.\n")
                    self.assertEqual(code, 1)
                    self.assertIn(f"lint: {self.SPEC}:{2 + len(before)}: no requirement was read from this heading", err)

    def test_REQ_591_headings_that_are_not_reported(self):
        for text in ("### Requirement: REQ-001 A\nTHE system SHALL do A.\n", f"{self.A}\n```\n### Requirement: B\n```\n",
                     f"{self.A}\n## Requirements\n### Requirements: all\n### A requirement: B\nRequirement: B\n"):
            with self.subTest(text):
                self.assertEqual(self.lint(text), self.CLEAN)

    # statements nobody filled in

    def test_REQ_510_REQ_594_a_statement_nobody_filled_in_is_refused(self):
        for statement in (
            "THE <system> SHALL do A.", "THE [system name] SHALL do A.", "THE **<system>** SHALL do A.", "THE TODO SHALL do A.",
            "THE tbd SHALL do A.", "THE ... SHALL do A.", "THE <a> [b] SHALL do A.", "THE `<system>` SHALL do A.",
            "THE system SHALL <response>", "THE system SHALL <response>.", "THE system SHALL [action] [object].",
            "THE system SHALL todo.", "THE system SHALL tbc", "THE system SHALL ...", "THE system SHALL `TBD`",
            "THE system SHALL _TODO_.", "WHEN <trigger>, THE system SHALL do A.", "when [trigger] , the system shall do A.",
            "WHILE <state>, WHEN x, THE system SHALL do A.", "WHILE x, WHEN <trigger>, THE system SHALL do A.",
            "WHERE <feature>, THE system SHALL do A.", "IF <condition>, THEN THE system SHALL do A.",
            "WHEN x, IF [condition], THEN THE system SHALL do A.", "THE system SHALL answer within TBD seconds.",
            "WHEN a user waits TBC seconds, THE system SHALL do A.", "THE system SHALL do A (_TBD_).",
            "THE system SHALL do A. [NEEDS CLARIFICATION: how fast?]", "THE system SHALL do A. NEEDS\n  CLARIFICATION",
            "THE system SHALL print `x` in TBD and `y`.", "WHEN **<trigger>**, THE system SHALL do A.",
            "WHEN an order comes in, the cart is full, THE <system> SHALL do A.",
            "WHEN an order comes in, the cart is full, WHILE <state>, THE system SHALL do A.",
        ):
            with self.subTest(statement):
                code, _, err = self.lint(f"- REQ-001: {statement}\n")
                self.assertEqual(code, 1)
                self.assertIn(f"lint: {self.SPEC}:1: REQ-001 is not filled in", err)

    def test_REQ_510_REQ_594_what_counts_as_filled_in(self):
        for statement in (
            "THE <name> script SHALL stop at <name>.", "THE `<name>` script SHALL return the `<name>`.",
            "THE system SHALL return the <name>.", "THE system SHALL [show it](a.md).", "THE system SHALL [show it](#).",
            "THE system SHALL add it to the TODO list.", "THE system SHALL refuse `TBD`, `TBC` and ``NEEDS CLARIFICATION``.",
            "THE system SHALL show what is tbd or todo.", "WHEN <name> is given, THE system SHALL do A.",
            "WHEN [the order](a.md), THE system SHALL do A.", "WHEN a user asks if <x>, THE system SHALL do A.",
            "WHEN <name>, <email> and <address> are given, THE system SHALL store them.",
            "WHEN [name], email or phone changes, THE system SHALL store it.",
            "THE system SHALL refuse, if <x>, the order.", "THE part of the <name> SHALL do A.", "THE system SHALL count to 3.", "THE syst\u00e8me SHALL \u00e9crire.",
        ):
            with self.subTest(statement):
                self.assertEqual(self.lint(f"- REQ-001: {statement}\n"), self.CLEAN)


class BaseBranch(Base):
    """rtm with --base. The branch `base` holds the base's files; the folder holds the pull request's.

    Every requirement has a passing test, so only the comparison can fail a run."""

    ONE, TWO = "- REQ-001: THE system SHALL do A.\n", "- REQ-002: THE system SHALL do B.\n"

    def base(self, settings: str | bytes | None, **specs: str) -> None:
        """Commit this settings file and these spec files as the base. Then they are also the pull request's."""
        for folder, text in specs.items():
            write(self.tmp, f"{folder}/a/spec.md", text)
        write(self.tmp, "keep.txt", "")
        if settings is not None:
            write(self.tmp, "tools/gates.toml", "").write_bytes(
                settings if isinstance(settings, bytes) else settings.encode("utf-8"))
        git = ["git", "-C", str(self.tmp), "-c", "user.name=T", "-c", "user.email=t@example.com"]
        subprocess.run(["git", "init", "-q", str(self.tmp)], check=True)
        subprocess.run(git + ["add", "-A"], check=True, capture_output=True)
        subprocess.run(git + ["commit", "-q", "-m", "feat: a"], check=True)
        subprocess.run(git + ["branch", "base"], check=True)
        write(self.tmp, "test-results/r.xml",
              junit([(f"test_REQ_00{n}_a", "pass") for n in (1, 2, 3)] + [("test_REQ_SEC_001_a", "pass")]))

    def roots(self, *names: str) -> str:
        text = f"[specs]\nroots = {json.dumps(names, ensure_ascii=False)}\n"
        write(self.tmp, "tools/gates.toml", text)
        return text

    def refused(self, *says: str, gate: str = "rtm", ref: str = "base") -> str:
        code, out, err = self.gates(gate, "--base", ref)
        self.assertEqual(code, 1, out + err)
        self.assertNotIn("rtm: SKIPPED", out)
        self.assertNotIn("Traceback", err)
        for words in says:
            self.assertIn(words, err)
        return err

    def passes(self, *argv: str) -> str:
        code, out, err = self.gates("rtm", "--base", "base", *argv)
        self.assertEqual(code, 0, err)
        return out

    def test_REQ_518_REQ_566_no_spec_roots_left_fails(self):
        self.base(self.roots("specs", "more"), specs=self.ONE, more=self.TWO)
        for text in ("[specs]\nroots = []\n", "[specs]\n", ""):
            with self.subTest(text=text):
                write(self.tmp, "tools/gates.toml", text)
                for gate in ("rtm", "all"):
                    self.refused("specs, more", "Put the roots back", gate=gate)
        shutil.rmtree(self.tmp / "specs")
        shutil.rmtree(self.tmp / "more")
        self.refused("specs, more")
        self.assertFalse((self.tmp / "rtm.md").exists())

    def test_REQ_566_every_requirement_left_out_is_named(self):
        text = self.ONE + "- REQ-SEC-001: THE system SHALL do S.\n"
        self.base(self.roots("specs", "sp\u00e9c"), specs=self.TWO, **{"sp\u00e9c": text})
        write(self.tmp, "other/spec.md", "- REQ-003: THE system SHALL do C.\n")
        for roots, missing in ((["specs"], "REQ-001, REQ-SEC-001"), (["other"], "REQ-001, REQ-002, REQ-SEC-001"),
                               (["sp\u00e9c/a"], "REQ-002")):
            with self.subTest(roots=roots):
                self.roots(*roots)
                err = self.refused(f": {missing}. ", "Put the roots back", "move the requirements")
                self.assertNotIn("REQ-003", err)

    def test_REQ_566_the_roots_option_is_compared_too(self):
        self.base(self.roots("specs", "more"), specs=self.ONE, more=self.TWO)
        code, _, err = self.gates("rtm", "--base", "base", "--roots", "more")
        self.assertEqual(code, 1)
        self.assertIn("REQ-001", err)

    def test_REQ_566_the_comparison_comes_before_results_and_history(self):
        self.base(self.roots("specs", "more"), specs=self.ONE, more=self.TWO)
        shutil.rmtree(self.tmp / "test-results")
        self.roots("more")
        self.refused("REQ-001", "Put the roots back")

    def test_REQ_566_a_project_in_a_subfolder_is_compared(self):
        write(self.tmp, "app/tools/gates.toml", '[specs]\nroots = ["specs"]\n')
        self.base(self.roots(), **{"app/specs": self.ONE})
        write(self.tmp, "app/tools/gates.toml", "")
        code, _, err = self.gates("rtm", "--base", "base", where=self.tmp / "app")
        self.assertEqual(code, 1)
        self.assertIn("Put the roots back", err)

    def test_REQ_566_the_same_roots_pass(self):
        self.base(self.roots("specs"), specs=self.ONE + self.TWO)
        self.assertIn("2 requirements, 0 failing", self.passes())
        with self.subTest("a requirement is removed from its file"):
            write(self.tmp, "specs/a/spec.md", self.ONE)
            self.assertIn("1 requirements, 0 failing", self.passes())

    def test_REQ_566_specs_moved_with_the_roots_pass(self):
        self.base(self.roots("specs"), specs=self.ONE)
        self.roots("openspec/specs")
        write(self.tmp, "openspec/specs/a/spec.md", self.ONE + self.TWO)
        self.passes()  # the old folder is kept, as in the runbook
        (self.tmp / "specs/a/spec.md").rename(self.tmp / "specs/a/README.md")
        self.passes()  # it holds no spec file any more
        shutil.rmtree(self.tmp / "specs")
        self.passes()

    def test_REQ_518_REQ_566_nothing_to_compare_without_roots_on_the_base(self):
        for name, settings in (("empty", "[specs]\nroots = []\n"), ("no key", "[tests]\n"), ("no file", None)):
            with self.subTest(name):
                self.tmp = Path(tempfile.mkdtemp())
                self.base(settings, specs=self.ONE)
                self.roots()
                self.assertIn("rtm: SKIPPED", self.passes())
                self.assertFalse((self.tmp / "rtm.md").exists())
                self.roots("specs")  # switched on for the first time
                self.assertIn("1 requirements, 0 failing", self.passes())

    def test_REQ_566_the_other_gates_ignore_the_ref(self):
        self.base(self.roots("specs"), specs=self.ONE)
        self.roots()
        for gate in ("lint", "test", "mermaid"):
            with self.subTest(gate=gate):
                self.assertEqual(self.gates(gate, "--base", "gone")[0], 0)

    def test_REQ_567_a_ref_that_is_not_there_fails(self):
        self.base(self.roots("specs"), specs=self.ONE)
        for roots in (["specs"], []):
            for ref in ("origin/gone", ""):
                with self.subTest(roots=roots, ref=ref):
                    self.roots(*roots)
                    self.refused(f"'{ref}'", "fetch-depth: 0", ref=ref)

    def test_REQ_567_missing_git_fails_without_spec_roots_too(self):
        self.base(self.roots(), specs=self.ONE)
        with mock.patch.dict(os.environ, {"PATH": tempfile.mkdtemp()}):
            self.refused("git not found")

    def test_REQ_567_a_damaged_settings_file_on_the_base_fails(self):
        for settings, says in (("[specs\n", "line 1"), (b'[specs]\nroots = ["\xff"]\n', "utf-8"),
                               ('[specs]\nroots = "specs"\n', "[specs] roots must be a list of texts"),
                               ("[specs]\nroots = [1]\n", "[specs] roots must be a list of texts"),
                               ('specs = "specs"\n', "[specs] must be a section")):
            with self.subTest(settings=settings):
                self.tmp = Path(tempfile.mkdtemp())
                self.base(settings, specs=self.ONE)
                self.roots("specs")
                self.refused("tools/gates.toml at base: ", says)

    def test_REQ_567_other_settings_on_the_base_are_not_checked(self):
        text = 'loose = 1\n[specs]\nroots = ["specs"]\nroot = 1\n[tests]\ncommand = 1\n[extra]\nx = 1\n'
        self.base(text, specs=self.ONE)
        self.roots("specs")
        self.passes()
        self.roots()
        self.refused("Put the roots back")


class Action(Base):
    """The command line in action.yml, run from a caller's checkout."""

    ROOT = Path(__file__).resolve().parents[1]

    def python_line(self) -> str:
        lines = (self.ROOT / "action.yml").read_text(encoding="utf-8").splitlines()
        found = [line.strip() for line in lines if line.strip().startswith("python ")]
        self.assertEqual(len(found), 1, found)
        return found[0]

    def test_REQ_551_REQ_SEC_505_run_line_uses_safe_path(self):
        self.assertEqual(self.python_line(), 'python -P -m pipeline_gates "${args[@]}"')

    def test_REQ_SEC_505_package_in_the_callers_repo_does_not_replace_the_gates(self):
        write(self.tmp, "pipeline_gates/__init__.py", "")
        write(self.tmp, "pipeline_gates/__main__.py", "print('CALLER PACKAGE RAN')\n")
        # Same interpreter flags as action.yml; only the gate arguments are swapped for --version.
        flags = shlex.split(self.python_line())[1:-1]
        env = {**os.environ, "PYTHONPATH": str(self.ROOT / "src")}
        env.pop("PYTHONSAFEPATH", None)  # would hide a missing -P
        done = subprocess.run([sys.executable, *flags, "--version"], cwd=self.tmp, env=env,
                              capture_output=True, text=True)
        self.assertEqual(done.stdout.strip(), f"pipeline-gates {__version__}", done.stderr)
        self.assertEqual(done.returncode, 0)

    def bash(self) -> str:
        """Git's bash on Windows, where plain `bash` can be the WSL launcher."""
        if os.name != "nt":
            return "/bin/bash"
        git = subprocess.run(["git", "--exec-path"], check=True, capture_output=True, text=True).stdout.strip()
        return next(str(p / "usr/bin/bash.exe") for p in Path(git).parents if (p / "usr/bin/bash.exe").exists())

    def run_action(self, path: str, **inputs: str) -> subprocess.CompletedProcess:
        """Run action.yml's script in the caller's folder as GitHub does: fill in the expressions, then bash."""
        head, step = (self.ROOT / "action.yml").read_text(encoding="utf-8").split("\nruns:\n")
        values = {"github.action_path": str(self.ROOT), "github.base_ref": inputs.pop("base_ref", "")}
        for name, default in re.findall(r'^  ([\w-]+):\n(?:    .*\n)*?    default: "?([^"\n]*)"?$', head, re.M):
            values[f"inputs.{name}"] = default
        values |= {f"inputs.{name.replace('_', '-')}": value for name, value in inputs.items()}
        step = re.sub(r"\$\{\{ (\S+) \}\}", lambda m: values[m[1]], step)
        settings, script = step.split("run: |\n")
        file = Path(tempfile.mkdtemp()) / "step.sh"
        file.write_text(textwrap.dedent(script), encoding="utf-8", newline="\n")
        env = {**os.environ, "PATH": path, **dict(re.findall(r"^        (\w+): (.*)$", settings, re.M))}
        env.pop("PYTHONSAFEPATH", None)
        return subprocess.run([self.bash(), "--noprofile", "--norc", "-eo", "pipefail", str(file)],
                              cwd=self.tmp, env=env, capture_output=True, text=True)

    def run_real(self, **inputs: str) -> subprocess.CompletedProcess:
        return self.run_action(str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"], **inputs)

    def python_calls(self, **inputs: str) -> list[str]:
        """What the script gives `python`: PYTHONPATH, then each argument. No other program is on PATH."""
        fake = write(self.tmp, "bin/python", '#!/bin/bash\nprintf "%s\\n" "$PYTHONPATH" "$@"\n')
        fake.chmod(0o755)
        done = self.run_action(str(fake.parent), **inputs)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        return done.stdout.splitlines()

    def caller(self, spec: str = "- REQ-001: THE system SHALL do A.\n") -> None:
        """A calling repo with one commit, one spec and one passing result."""
        write(self.tmp, "tools/gates.toml", '[specs]\nroots = ["specs"]\n')
        write(self.tmp, "specs/a/spec.md", spec)
        write(self.tmp, "test-results/junit.xml", junit([("test_REQ_001_a", "pass")]))
        git = ["git", "-C", str(self.tmp), "-c", "user.name=T", "-c", "user.email=t@example.com"]
        subprocess.run(["git", "init", "-q", str(self.tmp)], check=True)
        subprocess.run(git + ["commit", "-q", "--allow-empty", "-m", "feat: a"], check=True)

    def test_REQ_549_gate_runs_in_the_callers_folder_and_writes_the_matrix_to_out(self):
        self.caller()
        (self.tmp / "reports").mkdir()
        for inputs, path in (({}, "rtm.md"), ({"out": "reports/m.md"}, "reports/m.md")):
            with self.subTest(path=path):
                done = self.run_real(gate="rtm", **inputs)
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertIn("| REQ-001 |", (self.tmp / path).read_text(encoding="utf-8"))
        self.assertRegex((self.ROOT / "action.yml").read_text(encoding="utf-8"), r"\n  gate:\n.*\n    required: true\n")

    def test_REQ_550_only_lowercase_true_requires_commits(self):
        self.assertIn("--require-commits", self.python_calls(gate="rtm", require_commits="true"))
        self.assertNotIn("--require-commits", self.python_calls(gate="rtm"))
        for value in ("True", "false", "1", ""):
            with self.subTest(value=value):
                self.assertNotIn("--require-commits", self.python_calls(gate="rtm", require_commits=value))

    def test_REQ_566_a_pull_requests_base_branch_is_passed(self):
        for branch in ("main", "release/1.x", "a;touch${IFS}pwned;$(touch${IFS}pwned)"):
            with self.subTest(branch=branch):
                self.assertEqual(self.python_calls(gate="rtm", base_ref=branch)[-2:],
                                 ["--base", f"refs/remotes/origin/{branch}"])
        self.assertFalse((self.tmp / "pwned").exists())
        self.assertNotIn("--base", self.python_calls(gate="rtm"))

    def test_REQ_566_dropped_specs_fail_the_step_on_a_pull_request(self):
        self.caller()
        git = ["git", "-C", str(self.tmp), "-c", "user.name=T", "-c", "user.email=t@example.com"]
        subprocess.run(git + ["add", "-A"], check=True, capture_output=True)
        subprocess.run(git + ["commit", "-q", "-m", "feat: b"], check=True)
        subprocess.run(git + ["update-ref", "refs/remotes/origin/main", "HEAD"], check=True)
        write(self.tmp, "tools/gates.toml", "[specs]\nroots = []\n")
        done = self.run_real(gate="rtm", base_ref="main")
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("Put the roots back", done.stderr)
        done = self.run_real(gate="rtm")
        self.assertEqual((done.returncode, "rtm: SKIPPED" in done.stdout), (0, True), done.stderr)

    def test_REQ_551_python_on_path_gets_the_actions_source_folder(self):
        self.assertEqual(self.python_calls(gate="lint"),
                         [f"{self.ROOT}/src", "-P", "-m", "pipeline_gates", "lint", "--out", "rtm.md"])

    def test_REQ_552_a_failing_gate_fails_the_step(self):
        self.caller("- REQ-001: Orders should be fast.\n")
        done = self.run_real(gate="lint")
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("lint: FAILED", done.stderr)

    def test_REQ_SEC_503_shell_characters_in_inputs_are_not_run(self):
        script = (self.ROOT / "action.yml").read_text(encoding="utf-8").split("run: |")[1]
        self.assertNotIn("${{", script)
        self.caller()
        name = "m.md; touch pwned; echo $(touch pwned)"
        done = self.run_real(gate="rtm", out=name)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue((self.tmp / name).exists())
        self.run_real(gate="$(touch pwned)")
        self.run_real(gate="rtm", require_commits='" ]; touch pwned; [ "')
        self.assertFalse((self.tmp / "pwned").exists())

    def test_REQ_SEC_504_the_only_program_run_is_the_gates(self):
        text = (self.ROOT / "action.yml").read_text(encoding="utf-8")
        self.assertEqual((text.count("run: "), text.count("uses: ")), (1, 0))
        # python_calls has no other program on PATH, so an install or a download would fail the step.
        self.assertEqual(self.python_calls(gate="lint")[1:4], ["-P", "-m", "pipeline_gates"])


if __name__ == "__main__":
    unittest.main()

"""Tests for pipeline-gates. Synthetic data only.

Run from central/pipeline-gates:  python -m unittest discover -s tests -v
"""

import os
import shlex
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pipeline_gates import __version__, cli, mermaid  # noqa: E402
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
        log = ("aaaaaaaa1111\x1ffeat: add A (#12)\n\n* feat: add A\n\n  Refs: REQ-001\n\nRefs: REQ-SEC-001, REQ-1000\n\x1e"
               "bbbbbbbb2222\x1fchore: tidy\n\x1e")
        refs = parse_git_log(log)
        self.assertEqual(refs["REQ-001"], ["aaaaaaaa"])
        self.assertEqual(refs["REQ-SEC-001"], ["aaaaaaaa"])
        self.assertNotIn("REQ-100", refs)

    def test_REQ_527_refs_line_ending_in_comma_continues_on_next_lines(self):
        # A squash merge of a PR description wraps long Refs: lines.
        log = ("cccccccc3333\x1ffeat: big (#3)\n\nRefs: REQ-SEC-001, REQ-SEC-002,\nREQ-001, REQ-002,\n"
               "  REQ-003\nREQ-004 is mentioned in prose, not referenced\n\x1e")
        refs = parse_git_log(log)
        for rid in ("REQ-SEC-001", "REQ-SEC-002", "REQ-001", "REQ-002", "REQ-003"):
            with self.subTest(rid=rid):
                self.assertEqual(refs[rid], ["cccccccc"])
        self.assertNotIn("REQ-004", refs)

    def test_REQ_528_require_commits_flags_untraced_requirement(self):
        st, failures, _ = self.statuses([("test_REQ_001_a", "pass"), ("test_REQ_SEC_001_b", "pass")],
                                        commits={"REQ-001": ["aaaaaaaa"]}, require_commits=True)
        self.assertEqual(st["REQ-SEC-001"], "NO COMMIT")
        self.assertEqual(len(failures), 1)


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

    def test_REQ_533_no_design_docs_passes(self):
        self.assertEqual(mermaid.check([str(self.tmp / "docs/designs")]), [])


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


if __name__ == "__main__":
    unittest.main()

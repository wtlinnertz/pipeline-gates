"""pipeline-gates: the same checks locally and in CI.

    pipeline-gates lint      EARS lint and ID checks on the active specs
    pipeline-gates test      delete old JUnit results, run [tests] command (must write JUnit XML)
    pipeline-gates rtm       traceability from JUnit results + commit Refs
    pipeline-gates mermaid   every diagram in the design docs is drawn
    pipeline-gates all       lint, test, rtm, mermaid, stopping at the first failure

Security scans are not here: they run in CI with your org's scanners.
"""

from __future__ import annotations

import argparse
from dataclasses import replace
import subprocess
import sys
from pathlib import Path

from . import __version__
from . import mermaid as mermaid_gate
from .config import DEFAULT_PATH, load_config
from .lint import lint, unread
from .reqs import load, parse_file, spec_files
from .results import clear_results, matching_files, read_cases, read_result
from .rtm import build, parse_git_log, read_base_roots, read_git_log, read_junit, render


def _say(gate: str, msg: str, err: bool = False) -> None:
    print(f"{gate}: {msg}", file=sys.stderr if err else sys.stdout)


def run_lint(cfg, configured: list[str]) -> int:
    """`configured`: the settings file's spec roots, also when --roots replaces them."""
    if not cfg.spec_roots:
        _say("lint", "SKIPPED. [specs] roots is empty in tools/gates.toml (switched on at runbook step 4.1).")
        return 0
    missed = unread(cfg.spec_roots, configured)
    for e in missed:  # before load, which stops at a file from which nothing was read
        _say("lint", e, True)
    reqs, bad = load(cfg.spec_roots)
    if not reqs and not bad:
        _say("lint", "no requirements found. Expected '- **REQ-001**: WHEN ..., THE system SHALL ...'", True)
        return 1
    errors = lint(reqs, bad)
    for e in errors:
        _say("lint", e, True)
    if missed or errors:
        return 1
    _say("lint", f"{len(reqs)} requirements OK")
    return 0


def run_test(cfg) -> int:
    if not cfg.test_command:
        if cfg.spec_roots:
            _say("test", "[tests] command is empty in tools/gates.toml, but specs are active. Set it in Phase 5.", True)
            return 1
        _say("test", "SKIPPED. No specs and no test command yet.")
        return 0
    _say("test", f"removed {clear_results(cfg.junit)} old result file(s)")
    _say("test", f"running: {cfg.test_command}")
    code = subprocess.run(cfg.test_command, shell=True).returncode
    if code != 0:
        return code

    problems = 0  # the command passed: name every problem in its results

    def report(msg: str) -> None:
        nonlocal problems
        problems += 1
        _say("test", msg, True)

    results = {}
    not_empty = set()  # files with a test case, or reported already
    for f in matching_files(cfg.junit):
        try:
            root = read_result(f)
        except ValueError as e:
            report(str(e))
            not_empty.add(f)
            continue
        if root is not None:
            results[f] = root
    if not cfg.junit:
        report("The test command passed, but [tests] junit has no pattern. Add one that matches the JUnit XML it writes.")
    elif not problems:  # a file that was refused may be the missing result
        missing = [p for p in cfg.junit if results.keys().isdisjoint(matching_files([p]))]
        if missing:
            report(f"The test command passed, but no JUnit result file matches {', '.join(missing)}. "
                   "Make [tests] command write JUnit XML there, or correct [tests] junit.")
    cases, all_counted = [], True
    for f, root in results.items():
        try:
            for case in read_cases(root, f):
                cases.append(case)
                not_empty.add(f)
        except ValueError as e:
            report(str(e))
            not_empty.add(f)
            all_counted = False
    if cases:  # without any, no test passed either, which is said below
        matches = {p: matching_files([p]) for p in cfg.junit}
        empty = [p for p, files in matches.items()
                 if not results.keys().isdisjoint(files) and not_empty.isdisjoint(files)]
        if empty:
            report(f"The test command passed, but there is no test case in the result files that match {', '.join(empty)}. "
                   "Look for a test suite that found no tests, or take a suite that has none out of [tests] junit.")
    failed = [f"{classname}::{name}".strip(":") for classname, name, outcome in cases if outcome == "failed"]
    if failed:
        report(f"The test command passed, but its results show failed test(s): {', '.join(failed)}. "
               "Make [tests] command exit with an error when a test fails. If it reruns failed tests, "
               "have it write only the last try.")
    elif results and all_counted and not any(outcome == "passed" for _, _, outcome in cases):
        report(f"The test command passed, but no test passed in {', '.join(results)}.")
    return 1 if problems else 0


def run_rtm(cfg, out: str, require_commits: bool, base: list[str]) -> int:
    """`base`: the base branch's spec roots, or none."""
    advice = "Put the roots back in [specs] roots in tools/gates.toml, or move the requirements to this run's roots."
    if base and not cfg.spec_roots:
        _say("rtm", f"the base has spec roots ({', '.join(base)}) and this run has none. {advice}", True)
        return 1
    if not cfg.spec_roots:
        _say("rtm", "SKIPPED. [specs] roots is empty in tools/gates.toml.")
        return 0
    reqs, _ = load(cfg.spec_roots)
    base_files = spec_files([root for root in base if Path(root).exists()])
    left_out = {r.id for f in base_files for r in parse_file(f)[0]} - {r.id for r in reqs}
    if left_out:
        _say("rtm", f"in the base's spec roots ({', '.join(base)}) but not in this run's: "
             f"{', '.join(sorted(left_out))}. {advice}", True)
        return 1
    if not reqs:
        _say("rtm", "no requirements found.", True)
        return 1
    rows, failures, orphans = build(reqs, read_junit(cfg.junit), parse_git_log(read_git_log()), require_commits)
    Path(out).write_text(render(rows, orphans), encoding="utf-8")
    for o in orphans:
        _say("rtm", f"warning: tests reference {o}, which no spec defines", True)
    for f in failures:
        _say("rtm", f, True)
    _say("rtm", f"wrote {out} ({len(rows)} requirements, {len(failures)} failing)")
    return 1 if failures else 0


def run_mermaid(cfg) -> int:
    errors, drawn = mermaid_gate.check(cfg.design_dirs)
    for e in errors:
        _say("mermaid", e, True)
    if not errors:
        _say("mermaid", f"OK, diagrams drawn: {drawn}" if drawn else
             f"SKIPPED. No diagram found in the design folders: {', '.join(cfg.design_dirs) or 'none'}.")
    return 1 if errors else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="pipeline-gates", description=__doc__.splitlines()[0])
    ap.add_argument("--version", action="version", version=f"pipeline-gates {__version__}")
    ap.add_argument("gate", choices=["lint", "test", "rtm", "mermaid", "all"])
    ap.add_argument("--config", default=DEFAULT_PATH)
    ap.add_argument("--out", default="rtm.md", help="rtm: where to write the matrix")
    ap.add_argument("--require-commits", action="store_true", help="rtm: every requirement needs a Refs: commit")
    ap.add_argument("--roots", nargs="+", help="lint/rtm: check these spec folders instead of [specs] roots "
                    "(e.g. one OpenSpec change's specs)")
    ap.add_argument("--base", metavar="REF", help="rtm: fail when a requirement that the spec roots at this git ref "
                    "cover is not checked (e.g. origin/main)")
    args = ap.parse_args(argv)

    try:
        cfg = load_config(args.config)
        configured = cfg.spec_roots
        if args.roots:
            cfg = replace(cfg, spec_roots=args.roots)
        gates = {
            "lint": lambda: run_lint(cfg, configured),
            "test": lambda: run_test(cfg),
            "rtm": lambda: run_rtm(cfg, args.out, args.require_commits,
                                   [] if args.base is None else read_base_roots(args.base, args.config)),
            "mermaid": lambda: run_mermaid(cfg),
        }
        order = ["lint", "test", "rtm", "mermaid"] if args.gate == "all" else [args.gate]
        for g in order:
            code = gates[g]()
            if code != 0:
                _say(g, "FAILED", True)
                return code
        return 0
    except (FileNotFoundError, ValueError, RuntimeError, OSError) as e:
        _say("pipeline-gates", str(e), True)
        return 1


if __name__ == "__main__":
    sys.exit(main())

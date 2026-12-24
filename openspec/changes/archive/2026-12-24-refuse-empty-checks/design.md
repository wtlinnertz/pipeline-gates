# Design

## Context

See `proposal.md` for why and the specs for the rules. Python 3.11 or later, standard library only, on Windows,
Linux and macOS.

The rules on result files come from files that real tools wrote on 2026-12-24 (Linux): Jest 30.5.2 with jest-junit
17.0.0, Vitest 5.1.2, Playwright 1.66.1, Node 22.24.0, GoogleTest 1.17.0, CTest, Surefire 3.5.2 with JUnit 5.11.4,
gotestsum and pytest 9.2.0.

| Tool | A test that did not run, or is expected to fail | Marked in the file by |
| --- | --- | --- |
| most | skipped | `<skipped>`, which already counts as skipped |
| GoogleTest | `DISABLED_` | `status="notrun"` only |
| CTest | `DISABLED` | `status="disabled"` only |
| Playwright | `test.fail` | a property named `fail` |
| jest-junit | `test.todo` | nothing; the suite's `tests` is lower than its number of test cases |
| jest-junit, Vitest | `test.failing`, `test.fails` | nothing at all |

## Goals / Non-Goals

**Goals:** a gate that checked nothing, or whose input says that something failed, does not pass.

**Non-Goals:** tests expected to fail in Jest and Vitest, and CTest's `WILL_FAIL`, because the file has no sign of
them; formats other than JUnit.

## Decisions

- **Settings: one table of known sections, keys and types in `config.py`.** The check runs in `load_config`, so
  before every gate. A value is text, a list of texts, or for `junit` either (REQ-541). Unknown names are a
  `ValueError` that names the setting and the known ones. A warning was rejected: nobody reads it in a green run.
- **Results: one function, `read_cases(root, path)` in `results.py`, decides each test case's outcome.** The test
  gate and `rtm` both use it, so they can't disagree. In this order:
  1. *skipped*: it has `<skipped>`, as today. Node writes both `<skipped>` and `<failure>` for a failing todo, and exits 0.
     Item 164 decides whether that should change.
  2. *failed*: it has `<failure>` or `<error>`, or its `status` is `fail` or `failed`.
  3. *skipped*: its `status` is `notrun` or `disabled`, or it has a property named `fail`. This comes after the
     failures, because Playwright writes both the property and `<failure>` when a `test.fail` passes.
  4. *passed*: anything else.
- **A `<failure>` or `<error>` directly in a suite stops the gate**, because it belongs to no test case.
- **The suites' `failures` and `errors` counts are not used.** From its source, Node's reporter counts a failing todo
  there while the run is green, so the count would fail good runs.
- **Jest's todo: refuse the file.** The sign is a suite whose `tests` is lower than its number of test cases, with a
  test case that has no mark and whose `time` is exactly `0`. Only files with the root
  `testsuites` are looked at. Surefire with `rerunFailingTestsCount` also writes a count that is too low, and version
  3.0.0 writes the time `0`, but its root is one `testsuite`.
  Leaving out only the test cases with time `0` was rejected: Jest also writes `0` for a real test that took less
  than a millisecond, so the same tests would pass one day and fail the next.
- **Nothing read: `load` in `reqs.py` raises.** It already raises for a missing root, and `lint` and `rtm` both use it.
  A file with only malformed IDs does not raise, because `lint` reports each of them. The checks
  for no requirements at all in `run_lint` and `run_rtm` stay, for a root that holds only that file or a delta that
  only renames.
- **An OpenSpec delta with only a RENAMED section is not "nothing read".** It is valid and has no statement.
- **`spec.md` in any letter case** is read, not refused. Windows does this today, so both systems now agree.
- **A missing design folder fails, but not `docs/designs`.** The kit's template names that folder before a project has
  it, and so does this repo. Printing SKIPPED instead was rejected for this change: the kit's onboarding
  steps ask the owner to confirm that no gate printed SKIPPED (item 73).
- **All errors are a `ValueError`**, which the command line prints without a stack trace, exit 1 (REQ-547), except the
  test gate's two new results checks, which print and return 1 like REQ-557.

## Risks / Trade-offs

- [A project has an extra key in `tools/gates.toml`] → Every gate fails and names it. Remove the key.
- [A Jest project uses `test.todo` anywhere] → `test` and `rtm` fail and name the file. Write `test.skip(name, () => {})`.
- [jest-junit changes how it writes a todo] → The sign disappears and a todo counts as passed again. The tests hold a
  copy of today's output, so they would not notice.
- [A project's command hides failures on purpose, such as `-Dmaven.test.failure.ignore`] → The test gate fails. Fix
  or skip those tests.
- [A folder root holds a `spec.md` with no requirements on purpose] → `lint` and `rtm` fail and name it. Rename the
  file, or give the exact files as roots.
- [A tool writes every try of a flaky test, as `gotestsum --rerun-fails` does] → The test gate fails, although the
  run is green. `rtm` already fails such a test if it holds an ID. Taking the last try was rejected: the file doesn't say
  which cases are tries of one test, and two real tests can share a name.
- [A merged Jest file, or another tool that writes `testsuites` with a count that is too low and the time `0`] → It is
  refused like a todo.
- [Another tool has another word for "did not run"] → It counts as passed, as today.

## Migration Plan

Callers pin a commit SHA, so nothing changes until they move to the release that holds this. To roll back, a caller
pins the earlier SHA again.

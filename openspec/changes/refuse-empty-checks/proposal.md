# feat(gates)!: refuse to pass when nothing was checked

## Why

A gate can print a pass after checking nothing: a misspelled setting, a test that never ran, or a spec file it
could not read (roadmap items 191, 198 and 199).

## What Changes

- **BREAKING**: a section or key in `tools/gates.toml` that the gates don't know stops every gate, and so does
  a value of the wrong type.
- **BREAKING**: the test gate fails when its command exits 0 but the results show a failure, or no test passed.
- **BREAKING**: a test case that its result file marks as not run, disabled or expected to fail no longer covers
  a requirement.
- **BREAKING**: a Jest result file that holds a `test.todo` stops `test` and `rtm`. The Jest reporter writes a todo
  exactly like a passed test, so the gates can't tell which one it is. `test.skip` works.
- **BREAKING**: a spec root with no `spec.md`, or a spec file in which nothing was read, fails `lint` and `rtm`, also
  when other files hold requirements.
- `spec.md` is found in any letter case on every system, as on Windows today.
- **BREAKING**: a flaky test that passes on a rerun fails the test gate if the tool also writes its failed try as
  a test case of its own, as gotestsum does. Surefire 3, Playwright, Jest and Vitest don't.
- **BREAKING**: a configured design folder that does not exist fails `mermaid`, unless it is `docs/designs`, which new
  projects name before they create it.

Not in this change: single requirements that are skipped inside a file that holds others (item 163), a test case
marked both skipped and failed (item 164), a mermaid gate that prints OK without drawing (items 73 and 174), an
approval for changes to `tools/gates.toml` (item 166), `--fail-on-skip` (item 8), a version bump, a release.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

New requirements:

- `gates-config`: REQ-558 (unknown settings) and REQ-559 (value types).
- `gate-test`: REQ-560 (a failure in the results) and REQ-561 (no test passed).
- `gate-rtm`: REQ-562 (tests that prove nothing) and REQ-563 (uncounted test cases).
- `requirement-parsing`: REQ-564 (nothing read).
- `gate-mermaid`: REQ-565 (missing design folder).

Existing requirements whose rule changes:

- `gate-rtm`: REQ-525. A test case that REQ-562 leaves out counts as skipped.
- `requirement-parsing`: REQ-505. The letter case of `spec.md` no longer matters.
- `gate-mermaid`: REQ-533. OK without a diagram only when no configured folder is missing, `docs/designs` excepted.

An existing requirement where only the text catches up, not the rule:

- `gate-test`: REQ-557. Its last scenario now also needs a passed test and no failure (REQ-560, REQ-561).

## Impact

- Code: `src/pipeline_gates/` `config.py`, `results.py`, `rtm.py`, `reqs.py`, `mermaid.py`, `cli.py`.
- Tests: `tests/test_gates.py`. Docs: `README.md`.
- Dependencies: none added. The gates stay on the Python standard library.
- No file that `.github/CODEOWNERS` lists is changed, nor `action.yml`.
- Breaking rules, so the release that holds them needs a new major version.

# feat(gates)!: check that every test suite left results the gates can read

## Why

`[tests] junit` can list a pattern for each test suite. `test` should be able to say that each suite ran and that it read
what the suite wrote. Two rules get stricter.

- Every pattern must find a test case. A result file that holds none is no longer enough, unless another file of the same
  pattern has one. The test doesn't have to pass: a suite that skips everything on one system is still fine.
- `test` and `rtm` stop on a result file in a format they don't read: NUnit, xUnit.net, TestNG or Visual Studio's TRX.
  They go by the XML root, and it makes no difference whether the tests in it passed.

Read this list before you upgrade. These can start to fail, also when every test passed:

- a list with a pattern for a suite that has no tests yet, or for a run with a filter that finds none. Jest and Vitest
  write such a file with `--passWithNoTests`
- a wide pattern in a project whose tool writes two formats. Maven with TestNG does: `target/surefire-reports/*.xml` also
  matches `testng-results.xml`
- a file in one of those formats that an earlier run left behind. `test` deletes only old JUnit files

If a filter found no tests, correct the filter. If a suite has no tests yet, take its pattern out and add it back with the
first test. If a tool writes two formats, narrow the pattern to the JUnit files, such as
`target/surefire-reports/TEST-*.xml`. Do that only if those files hold the same tests. If they don't, have the tool write
JUnit XML. Delete an old file by hand.

A project with one pattern and a tool that writes only JUnit XML sees no difference.

## What Changes

- **BREAKING**: when the test command exits 0, `test` fails if a pattern's result files hold no test case.
- **BREAKING**: `test`, when the command exits 0, and `rtm` fail on a matching file with the XML root `test-run`,
  `test-results`, `assemblies`, `testng-results` or `TestRun`.
- When every pattern has a JUnit file and none of them holds a test case, `test` still says only that no test passed.

XML that holds no test results, such as a coverage report, is still left out. So is a folder that matches.

Not in this change: reading any of those formats, what the clean start deletes, a version bump, a release, any pin.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `gate-test`: new requirements REQ-610 (every pattern needs a test case) and REQ-611 (results in another format). REQ-557
  and REQ-570 change so that they agree with REQ-611.
- `gate-rtm`: new requirement REQ-612 (results in another format).

## Impact

- Code: `src/pipeline_gates/` `cli.py`, `results.py`.
- Tests: `tests/test_gates.py`. Docs: the paragraphs on result files in `README.md`.
- Dependencies: none added. `.github/CODEOWNERS` names none of these files on a line of its own.
- Breaking rules, so the release that holds them needs a new major version.

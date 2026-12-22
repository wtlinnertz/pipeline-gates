# feat(gates): start the test gate from a clean set of results

## Why

The test gate starts from a clean set of results, and passes only when its command wrote one (roadmap
item 162).

## What Changes

- Before the test gate runs a configured command, it deletes the JUnit result files in the repo that match
  `[tests] junit`, and prints how many it removed.
- It deletes only regular files whose XML root is `testsuite` or `testsuites`. Every other matching file
  stays as it is.
- It checks every match before it deletes any. If a JUnit result file is a link, is reached through a link
  below the current folder, or is outside the repo, the gate deletes nothing, does not run the command, and
  names the file. It does the same for a match it cannot check. If a file cannot be deleted, it names that
  file and does not run the command.
- When the command exits 0 and no JUnit result file matches afterwards, the gate fails, names the patterns
  and says how to fix it. When the command fails, the gate exits with the command's own status.
- **BREAKING**: a test command that writes no JUnit result file fails the test gate.
- `rtm` reads test cases only from matching files with the root `testsuite` or `testsuites`, the same kind of
  file the test gate clears.
- **BREAKING**: a JUnit result file that `[tests] junit` matches must be in the repo, and not behind a link.
  This includes a result folder that a build tool links to another place.
- **BREAKING**: a matching file with another root does not count for `rtm`.

Not in this change: any other rule or gate, a version bump, a release.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `gate-test`: adds REQ-556 (clean start) and REQ-557 (the command must write a result). REQ-515 changes to
  say when the command runs and whose exit status the gate uses.
- `gate-rtm`: REQ-520 changes to say which files count, by their XML root.

## Impact

- Code: a new `src/pipeline_gates/results.py`; `cli.py` (`run_test` and the module text);
  `rtm.py` (`read_junit`).
- Tests: `tests/test_gates.py`.
- Docs: `README.md`.
- Dependencies: none added. The gates stay on the Python standard library.
- No file that `.github/CODEOWNERS` lists is changed, nor `action.yml`.

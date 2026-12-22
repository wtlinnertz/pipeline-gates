# feat(gates): start the test gate from a clean set of results

## Why

The test gate starts from a clean set of results, and passes only when its command wrote one (roadmap
item 162).

## What Changes

- Before the test gate runs a configured command, it deletes the JUnit result files in the repo that match
  `[tests] junit`, and prints how many it removed.
- It deletes only regular files whose XML root is `testsuite` or `testsuites`. Every other matching file
  stays as it is.
- It checks every match before it deletes any. If a match is a link, is outside the repo, or is reached
  through a link that leads out of the repo, the gate deletes nothing, does not run the command, and names
  the file. It also names a file it cannot check or delete, and does not run the command.
- When the command exits 0 and no JUnit result file matches afterwards, the gate fails, names the patterns
  and says how to fix it. When the command fails, the gate exits with the command's own status.
- **BREAKING**: a test command that writes no JUnit result file fails the test gate.
- **BREAKING**: `[tests] junit` must not match a link, or anything outside the repo. A result folder that a
  build tool links to a place outside the repo does not count.

Not in this change: any other gate, a version bump, a release.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `gate-test`: adds REQ-556 (clean start) and REQ-557 (the command must write a result). REQ-515 changes to
  say when the command runs and whose exit status the gate uses.

## Impact

- Code: a new `src/pipeline_gates/results.py`; `cli.py` (`run_test` and the module text).
- Tests: `tests/test_gates.py`.
- Docs: `README.md`.
- Dependencies: none added. The gates stay on the Python standard library.
- No file that `.github/CODEOWNERS` lists is changed, nor `action.yml`.

# feat(gates)!: check every test result file

## Why

`[tests] junit` can list several patterns, usually one for each test suite, and one pattern can match many files. The
gates should be able to account for all of them: every pattern has a result and every file that matches can be read.

## What Changes

- **BREAKING**: when the test command exits 0, `test` fails if any pattern in `[tests] junit` matches no JUnit result
  file, which is XML with the root `testsuite` or `testsuites`. It names only the patterns without a result. An empty
  list of patterns still fails, now with a message of its own.
- **BREAKING**: when the test command exits 0, `test` fails if a matching file is empty, isn't whole, valid XML or has an
  encoding that Python can't read. It names the file and says what to do: delete it if it's an old result, look for a
  crash in the test command if that wrote it or make the pattern match only result files if it's something else.
- `rtm` already stops on such a file. It now names the file for every encoding too, without a stack trace, and gives
  the same advice.
- `rtm` leaves out a folder that matches, as `test` does. Until now it stopped on one.
- `test` no longer stops at the first problem in the results. It also names the failed tests in the files it can read.

These setups can start to fail in `test`:

- a list with a pattern for a suite that doesn't always run
- a list with a pattern that finds only other files, such as XML with another root
- a wide pattern that also matches files that aren't well-formed XML, for example `**/*.xml` in a project that keeps
  broken XML as test data
- a result file in an encoding that Python can't read, such as Shift JIS
- a damaged result file that an earlier run left behind, until someone deletes it or the command writes it again

A project with one pattern that matches only its own results sees no difference in a good run. XML with another root is
still left out, and so is a folder that matches. When both rules are broken, `test` reports only the unreadable files.

Not in this change: the clean start before the command, failures in another format such as NUnit, a version bump, a
release.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `gate-test`: REQ-557 changes from one result for all patterns to a result for each pattern. New requirement REQ-570
  (every matching file must be readable).
- `gate-rtm`: REQ-522 changes to cover the encodings, the advice and folders.

## Impact

- Code: `src/pipeline_gates/` `cli.py`, `results.py`, `rtm.py`.
- Tests: `tests/test_gates.py`. Docs: the "Result files" paragraph in `README.md`.
- Dependencies: none added. `.github/CODEOWNERS` names none of these files on a line of its own.
- Breaking rules, so the release that holds them needs a new major version.

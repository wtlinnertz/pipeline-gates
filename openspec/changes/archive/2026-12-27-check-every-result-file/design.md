# Design

## Context

See `proposal.md` for why and the spec deltas for the rules. Python 3.11 or later, standard library only, on Windows,
Linux and macOS.

Two places read a result file today. `_is_result` in `results.py` answers yes or no, for the clean start and for the
test gate after the command. `read_junit` in `rtm.py` parses each match itself. `run_test` then parses the files that
`_is_result` accepted a second time.

## Goals / Non-Goals

**Goals:** `test` and `rtm` agree on which files can be read and say the same about one that can't.

**Non-Goals:** a setting to make a pattern optional, a check of the XML against a JUnit schema, a change to what the
clean start deletes.

## Decisions

- **One reader, `read_result(path)` in `results.py`, with three answers.** It returns the parsed root of a JUnit result
  file. It returns `None` for a match that is no regular file, or is XML with another root. It raises a `ValueError` for
  a file it can't read. It checks with `os.stat` before it opens anything, as `_is_result` does, so a named pipe never
  blocks a gate. `rtm` gets that check too.
- **`ParseError`, `ValueError` and `LookupError` all become that `ValueError`.** Python raises `ParseError` for damaged
  XML, `LookupError` for an encoding it doesn't know and `ValueError` for one its parser doesn't support. The command line
  prints a `ValueError` without a stack trace (REQ-547). Catching `LookupError` in `main` was rejected: the message would
  still lack the file name, and a `KeyError` from a bug would lose its stack trace.
- **An `OSError` isn't caught.** A file that can't be opened stops the gate with the system's message, which holds the
  file name. That is how it works today.
- **`_is_result` stays, as a small wrapper for the clean start.** It turns the `ValueError` into "no result", so the
  clean start still leaves an unreadable file alone (REQ-556). The gate can't tell whose file that is, and it can't be
  brought back when git doesn't have it. `result_files` goes, because nothing uses it any more.
- **`run_test` reads every match once, before it judges anything.** It keeps the root of each result file by its path, in
  sorted order, and prints a message for each unreadable file.
- **`run_test` prints every problem and returns 1 at the end.** The order is unreadable files, patterns without a result,
  files whose tests can't be counted (a failure outside any test case, or a Jest todo), failed tests, no passed test.
  Returning at the first problem was rejected: REQ-560 and REQ-561 have no exception for the two rules here, so a failed
  test has to be named too. `read_cases` now yields a file's test cases before it refuses the file, so the failed tests in
  that file are named as well. Two checks are left out on purpose. Patterns without a result aren't reported beside an
  unreadable file, which may be the missing result. "No test passed" is said only when there is a result file, no failed
  test and no file that can't be counted, as today.
- **A pattern has a result when `matching_files([pattern])` holds one of those paths.** Two patterns can share a file.
- **An empty list is its own case.** With no pattern there is no pattern without a result, so a check for each one would
  pass. `run_test` checks for it first. The check stays after the command, as REQ-557 says.
- **`read_junit` keeps only regular files, by `os.stat`, before it asks if anything matched.** A folder isn't a file, so a
  run where only a folder matches gets the advice of REQ-521. A link to nothing still stops `rtm`, as today. The
  filter isn't in `matching_files`, because the clean start uses that too.
- **Messages.** `<file>` is the match as the pattern gives it.
  - `<file> can't be read as XML: <reason>. If it is an old result, delete it. If the test command wrote it, look for a
    crash there. If it is something else, make [tests] junit match only result files.`
  - `The test command passed, but no JUnit result file matches <patterns>. Make [tests] command write JUnit XML there, or
    correct [tests] junit.` The text is the same as today. `<patterns>` holds only those without a result.
  - `The test command passed, but [tests] junit has no pattern. Add one that matches the JUnit XML it writes.`

## Risks / Trade-offs

- [A cut-off file from an earlier run stops `test` on every run, unless the command writes it again] → The message names
  the file and says to delete it. In CI the checkout is usually new, so this is mostly a problem on a laptop.
- [A suite that runs only sometimes has its own pattern] → `test` fails when it doesn't run. Use a settings file for each
  kind of run, with `--config`. Every suite that must run should have its own pattern.
- [A wide pattern matches broken XML that belongs to the project's own test data] → Point the pattern at a folder that
  holds only results, as `README.md` already says.
- [A test tool writes XML in an encoding Python can't read, such as Shift JIS] → Have the tool write UTF-8.
- [Which encodings can be read depends on the Python version] → The rule is about the Python that runs the gate, and the
  message gives Python's reason.

## Migration Plan

Callers pin a commit SHA, so nothing changes until they move to the release that holds this. Before that, a caller with
several patterns runs its test command and checks that each pattern finds a result. To roll back, a caller pins the
earlier SHA again.

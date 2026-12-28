# Tasks

Tests go through the command line, in temporary folders with synthetic results, on Linux and Windows. Each new test is
shown failing first, for the reason its rule names, unless the task says that it passes from the start.

## 1. One reader, and rtm (REQ-522)

- [ ] 1.1 Add rtm tests: a file with an unknown encoding and one with an encoding the parser doesn't support are named, with the advice and without a stack trace; a folder that matches beside a result file is left out; only a folder gives the advice of REQ-521; a named pipe is not opened (not on Windows, in a child process with a time limit, so that it can fail). Verify each fails before 1.3.
- [ ] 1.2 Update `test_REQ_522_truncated_result_file_is_named` for the new message and its advice. Verify it fails before 1.3.
- [ ] 1.3 Add `read_result` in `results.py`, make `_is_result` a wrapper of it and use it in `read_junit`. Verify the `Traceability` and `Cli` tests pass, and the `CleanStart` tests pass unchanged.

## 2. Every match must be readable (REQ-570)

- [ ] 2.1 Add refusal tests, each with a good result file under the same pattern: a file that is empty, is cut off, has text after its root, is not XML, has an unknown encoding or has one the parser doesn't support. Check the file name and the three pieces of advice. Add four more: a pattern without a result as well, which must not be reported; a failed test in the good file, which must be named too; two unreadable files, both named; an old unreadable file that the command doesn't write again. Verify each fails before 2.4.
- [ ] 2.2 Add tests that pass from the start and must keep passing: an old unreadable file that the command writes again; XML with another root and a folder beside a good result; a command that exits 3 and leaves an unreadable file, which still gives 3. Verify they pass before and after 2.4.
- [ ] 2.3 Update two tests. In `test_REQ_556_other_matching_files_are_left_alone` the cases `empty`, `broken-off`, `unknown-encoding` and `multi-byte` now end with exit 1 and the file's name, after the real result was deleted and the odd file was left as it is. In `test_REQ_557_a_command_that_writes_no_result_fails` the case `broken-off` moves to REQ-570. Verify the changed cases fail before 2.4.
- [ ] 2.4 Read every match once with `read_result` in `run_test`, print each problem and go on, and remove `result_files`. Verify the `CleanStart` and `NothingChecked` tests pass, `test_REQ_557_a_written_file_that_cannot_be_read_fails` unchanged: its `PermissionError` still goes through.

## 3. Every pattern must find a result (REQ-557)

- [ ] 3.1 Add refusal tests: two patterns of which one finds nothing, finds only XML with another root or finds only a folder, where only that pattern is named; the same with a failed test in the other pattern's file, where both are named; an empty list, with its own message. Verify each fails before 3.4.
- [ ] 3.2 Add a test that passes from the start: one result file that two patterns match. Verify it passes before and after 3.4.
- [ ] 3.3 Update `test_REQ_556_a_file_matched_twice_is_counted_once`, so that the new result matches both patterns too. Verify it passes before and after 3.4.
- [ ] 3.4 Check each pattern in `run_test`, and the empty list. Verify the `CleanStart` and `NothingChecked` tests pass.
- [ ] 3.5 Update the "Result files" paragraph in `README.md` for both rules. Verify by reading it against the spec deltas.

## 4. All gates

- [ ] 4.1 Run the whole suite on Windows. Verify nothing fails.
- [ ] 4.2 With the work committed, run `lint --roots openspec/changes/check-every-result-file/specs`, then `all --require-commits` as `AGENTS.md` says, once with this branch's `src` and `--base origin/main`, and once with the pinned release. Verify all exit 0.

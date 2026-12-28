# Tasks

Tests are in `tests/test_gates.py`, through the command line, in temporary folders with synthetic results. Each refusal test is
shown failing first. A test that passes from the start is shown to fail once with the code broken on purpose.

## 1. Every pattern needs a test case (REQ-610)

- [ ] 1.1 Add refusal tests: two patterns of which one finds only files without a test case, where only that one is named; two such patterns, both named; the same beside a failed test, beside a pattern without a result and beside only skipped tests. Verify each fails before 1.3.
- [ ] 1.2 Add tests that pass from the start: a pattern whose only test case is skipped; a pattern with an empty file and a good one; a crashed suite, an unreadable file and one in another format, which are reported once; no test case anywhere, where only REQ-561 speaks. Verify each fails when the code is broken on purpose.
- [ ] 1.3 Check each pattern in `run_test`. Verify the `CleanStart` and `NothingChecked` tests pass.

## 2. Results in another format (REQ-611, REQ-612)

- [ ] 2.1 Add refusal tests: each of the five roots beside a good result, in `test` and in `rtm`; one whose tests passed; one that is the only result; one beside a failed test; an old one, which is left on disk. In `rtm` also one whose tests passed and one that is the only match. Verify each fails before 2.3.
- [ ] 2.2 Add a test that passes from the start: a command that exits 3 beside such a file still gives 3. Verify it fails when the code is broken on purpose.
- [ ] 2.3 Refuse the roots in `read_result`. Verify the affected tests pass.
- [ ] 2.4 Update the paragraphs on result files in `README.md`. Verify by reading them against the spec deltas.

## 3. All gates

- [ ] 3.1 Run the whole suite on Windows. Verify nothing fails.
- [ ] 3.2 With the work committed, run `lint --roots openspec/changes/check-every-suite/specs`, then `all --require-commits` as `AGENTS.md` says, once with this branch's `src` and `--base origin/main`, and once with the pinned release. Verify all exit 0.

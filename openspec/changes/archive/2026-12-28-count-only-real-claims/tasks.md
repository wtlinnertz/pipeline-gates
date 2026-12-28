# Tasks

Tests are in `tests/test_gates.py`, in temporary folders with synthetic data. The commit rules are tested through the
command line on real git repositories. Each refusal test is shown failing first, for the reason its rule names. A test that
passes from the start is shown to fail once with the code broken on purpose.

## 1. Parameters (REQ-523, REQ-530)

- [x] 1.1 Add refusal tests: an ID only in the parameters gives NO TEST, also after a `[`, a `]`, a space or a line break (written as `&#10;`, because XML turns a plain one into a space); a failing test marks no requirement for its parameter; an undefined ID in a parameter gives no warning; the result file of a real parametrized pytest run counts for the function's ID only. Verify each fails before 1.3.
- [x] 1.2 Add tests that pass from the start: `[REQ-001] greets`, `greets [REQ-001]`, `REQ-001[windows]` and an ID in the class name of a test with parameters count. Verify each fails with the code broken on purpose: all from the first bracket cut off for `[REQ-001] greets` and `greets [REQ-001]`, every name that ends in a bracket left out for `REQ-001[windows]`, the class name not read for the last.
- [x] 1.3 Leave the parameters out in `read_junit`. Verify the `Traceability` tests pass.

## 2. Refs lines (REQ-526, REQ-527, REQ-528)

- [x] 2.1 Add refusal tests: a line with another word before or after the IDs, a full stop, an issue number, a malformed ID, two commas; a continued line that breaks the rule and a clean line after it, while the lines before still count. Verify each fails before 2.4.
- [x] 2.2 Update `test_REQ_526_refs_lines_including_squash_bullets_map_to_shas`: it has a malformed ID beside a good one on one line, and that line no longer counts. The malformed ID moves to a line of its own case. Verify the changed part fails before 2.4.
- [x] 2.3 Add tests that pass from the start: spaces or commas between IDs, no space after the colon, a comma at the end, a new `Refs:` line after a line that ends in a comma. Add one for the NO COMMIT message, which fails before 2.4.
- [x] 2.4 Check whole lines in `parse_git_log` and change the message in `build`. Verify the `Traceability` tests pass.

## 3. The commit must change a file (REQ-580)

- [x] 3.1 Add refusal tests: an empty commit, a merge that keeps its first parent's files, a first commit without files in a SHA-1 and a SHA-256 repository, an empty commit after a commit with a signature header while `log.showSignature` is set, and an empty commit whose message holds the characters that separate records. Verify each fails before 3.3.
- [x] 3.2 Add tests that pass from the start: a merge that changes files and has the same files as its second parent, a first commit with a file, a shallow clone made from a `file://` address and checked to be shallow, a commit that changes only a mode (set in git's index, so that it works on Windows). Verify each fails when the code is broken on purpose.
- [x] 3.3 Compare trees in `read_git_log`. Verify the `Traceability` and `Cli` tests pass.
- [x] 3.4 Update the paragraph on coverage and commits in `README.md` for the three rules. Verify by reading it against the spec delta.

- [x] 3.5 Add a test with a curly quote in a commit message, which fails on Windows first, and read the log as UTF-8. Verify the `Cli` tests pass.

## 4. All gates

- [x] 4.1 Run the whole suite on Windows. Verify nothing fails.
- [x] 4.2 With the work committed, run `lint --roots openspec/changes/count-only-real-claims/specs`, then `all --require-commits` as `AGENTS.md` says, once with this branch's `src` and `--base origin/main`, and once with the pinned release. Verify all exit 0.

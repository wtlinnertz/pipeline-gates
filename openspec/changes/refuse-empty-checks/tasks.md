# Tasks

Tests go through the command line. Each result file in the tests is a cut-down copy of what the named tool wrote.
Every test runs on Linux and Windows.

## 1. Settings (REQ-558, REQ-559)

- [x] 1.1 Add tests: `root` in `[specs]` stops lint, test, rtm, mermaid and all, and the message names it and `roots`; a section `spec` and a key outside any section are named; each wrong type in `design.md` is named with the type it must be, without a stack trace. Verify they fail before 1.2 and pass after.
- [x] 1.2 Add the table of settings and the check in `config.py`. Verify every REQ-538 to REQ-542 test still passes.

## 2. Results (REQ-560 to REQ-563, REQ-525)

- [x] 2.1 Add test gate tests, with a command that exits 0: a failure, an error, the status `fail` and the status `failed` each exit 1 and name the test case; an error in a suite and one in the root exit 1 and name the file; a Node failing todo beside a passing test exits 0; no test case, only skipped ones and only a GoogleTest disabled one exit 1 with `no test passed`. Verify they fail before 2.5, but for the Node case, which guards against a false alarm.
- [x] 2.2 Add rtm tests: the GoogleTest, CTest and Playwright files give `SKIPPED ONLY`. Verify they fail before 2.5.
- [x] 2.3 Add tests for the uncounted todo: the Jest file stops test and rtm, with the file name and `test.skip` in the message; the Jest file of quick tests and the Surefire files with reruns, with the time `0.0` and `0`, give `OK`. Verify the first fails before 2.5; the others guard against a false alarm.
- [x] 2.4 Add a test: a Playwright `test.fail` that passed, with a failure in the file, gives `FAILING TEST` and fails the test gate.
- [x] 2.5 Add `read_cases` in `results.py` and use it in `run_test` and `read_junit`. Verify the whole suite passes.

## 3. Specs (REQ-564, REQ-505)

- [x] 3.1 Add tests, for lint and rtm: beside a good spec file, one with only `FR-001` and an empty one are named and the good one is not; two more roots, one with only `requirements.md` and one with a folder named `spec.md`, are both named; a delta that only renames is accepted beside a good file and refused by lint on its own, and is named once it also has an ADDED section without an ID; a file with only malformed IDs is reported by lint and fails rtm; `b/Spec.md` is read. Verify they fail before 3.2, but for the malformed IDs. On Windows the `Spec.md` test passes before 3.2 too.
- [x] 3.2 Change `spec_files` and `load` in `reqs.py`. Verify every REQ-505, REQ-506, REQ-508 and REQ-519 test passes.

## 4. Design folders (REQ-565, REQ-533)

- [x] 4.1 Add a test: with `docs/designs` missing the gate prints OK; with `docs/desings` beside it, it exits 1 and names only that one; with a file named `docs/designs` it exits 1. Change `test_REQ_533_no_design_docs_passes` to make its folder first: its temp folder is not `docs/designs`. Verify the new test fails before 4.2.
- [x] 4.2 Add the check in `mermaid.py`. Verify every REQ-532 to REQ-537 test passes.

## 5. Docs

- [x] 5.1 Update `README.md` for the settings, the specs, the results that fail `test`, and what counts as coverage. Verify by reading it against the specs.

## 6. Real check on the owner's Windows laptop

In a new throwaway repo outside this one, with `PYTHONPATH` on this repo's `src`. Nothing from this group is committed.

- [ ] 6.1 Run the whole suite on Windows. Verify nothing fails.
- [ ] 6.2 With `root` in place of `roots`, run `all`. Verify it exits 1 and names `root`. Put `roots` back, and run `all` with a command that writes a passing result. Verify it exits 0.
- [ ] 6.3 In the kit, run `lint` and `mermaid`, and then `rtm` on the results of the kit's last test run. Verify all three exit 0.

## 7. All gates

- [ ] 7.1 With the work committed, run `lint --roots openspec/changes/refuse-empty-checks/specs`, then `all --require-commits` as `AGENTS.md` says. Verify both exit 0.

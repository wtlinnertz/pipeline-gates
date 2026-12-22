# Tasks

Tests go through the command line (`gates("test")`) unless a task says otherwise. "Did not run" means that a
marker file the command would write is not there. "Untouched" means the same bytes as before. Folder links
are symlinks on Linux and junctions on Windows, which need no special rights. File links are symlinks; their
tests are skipped only if Windows refuses to make one. Every test runs on Linux and Windows unless a task
says otherwise.

## 1. Which files count (REQ-520)

- [x] 1.1 Add REQ-520 tests, through `rtm`: a passing `test_REQ_001_a` counts in a file with the root `testsuite` and in one with the root `testsuites`; in a file with the root `report`, directly and inside a `testsuite` there, it does not count and `REQ-001` has `NO TEST`, also when a real result file for another requirement is next to it. Verify they pass after 1.2.
- [x] 1.2 Add `JUNIT_ROOTS` in a new `src/pipeline_gates/results.py` and use it in `read_junit`, as `design.md` decides. Verify the tests of 1.1 and every REQ-520, REQ-521 and REQ-522 test pass, and that `git grep -n '"testsuites"' -- src` finds one line.

## 2. Clean start (REQ-556)

- [x] 2.1 Add tests for what is deleted: two matching files, one with root `testsuites` and one with `testsuite`, are gone when the command starts (the command records what it sees) and the output has `removed 2`; with no match it has `removed 0`; a result file that git tracks is deleted; a file matched by two patterns is deleted and counted once; two hard links in the repo to one file are both deleted; a file given by the real absolute path of the repo, and one given as `../` from a subfolder of the repo to another folder of it, are deleted; with the current folder entered through a link above the repo, a file given by a relative pattern is deleted. Verify they pass after 2.4.
- [x] 2.2 Add tests for what is left alone, with the pattern `**/*.xml` and a real result file next to each that is deleted: another root; a root `testsuite` in a namespace; a `testsuite` inside another root; an empty file; a `testsuite` that breaks off; an unknown encoding (`LookupError`) and a multi-byte one (`ValueError`); a folder named `a.xml`; on Linux, a named pipe `p.xml`, without hanging, also when the command writes no result; an ordinary XML file and a folder reached through a link that leads out, and an ordinary XML file that is itself a link. Each is untouched and the command runs. Verify they pass after 2.4.
- [x] 2.3 Add tests for each refusal. Each has one valid result file before the bad match in sorted order and one after it; the test asserts that order, because `../` and `/` sort before letters. Verify, after 2.4, that all files are untouched, also outside the repo, that the command did not run, that the status is 1 and that the message names the match.
  - The result file is a link, to a result file in the repo and to one outside.
  - It is reached through a folder link that stays in the repo; one that leads out; `away/ret/r.xml`, where `away` leads out and `ret` in there leads back in; and `up/repo/real/r.xml`, where `up` leads to the folder above the repo.
  - It is outside the repo, by `..` and by an absolute path.
  - The match cannot be checked: a link to nothing; and a file for which opening is faked to raise `PermissionError`, for that file only.
  - Windows only: the current folder is entered through a junction outside the repo to a subfolder of it, and the pattern is `../test-results/*.xml`, with a file of the same name both next to the junction and in the repo.
- [x] 2.4 Add `clear_results` in `src/pipeline_gates/results.py` and call it in `run_test` before the command, with the messages in `design.md`, standard library only. Verify the tests of 2.1 to 2.3 pass.
- [x] 2.5 Add tests for a file that cannot be deleted: with `os.remove` faked to raise `PermissionError` for the second of three files on every platform, and on Windows also with a real read-only file. The gate names it, says that 1 was already deleted, exits 1, leaves the third file and the command did not run. With `os.remove` faked to raise `FileNotFoundError` for one file, the command runs and that file is not counted. Verify they pass.
- [x] 2.6 Add tests that with no test command nothing is deleted, with spec roots (exit 1) and without (exit 0). Verify a matching result file is untouched in both.

## 3. The command must write a result (REQ-557, REQ-515)

- [x] 3.1 Add REQ-557 tests: a command that exits 0 and writes nothing, one that writes only XML with another root, and one that writes a file that breaks off, each exit 1 with a message that has every pattern and `[tests] junit`. One that writes a result exits 0. One that writes nothing while an old result file was there exits 1. Verify they pass after 3.3.
- [x] 3.2 Add REQ-515 tests: a command that exits 3 gives status 3 and no message about missing results, both when it writes no result and when it writes one. Verify they pass after 3.3.
- [x] 3.3 Add `has_results` and use it in `run_test` when the command exits 0, as `design.md` decides. Verify the whole suite passes.
- [x] 3.4 Add to `README.md`, in the list and in the paragraph on coverage: the test gate deletes the JUnit files that match `[tests] junit` before it runs the command, tracked ones too; `git restore` brings back only what git has, so other files cannot be brought back; it refuses result files outside the repo or behind a link; `rtm` counts only files with the root `testsuite` or `testsuites`; the command must write a result; point the pattern at a folder that holds only results. Update the `test` line in the `cli.py` module text to match. Verify by reading both against REQ-520, REQ-556 and REQ-557.

## 4. Real check on the owner's Windows laptop

In PowerShell, in a new throwaway git repo outside this one. Use `python -P -m pipeline_gates` with
`PYTHONPATH` on this repo's `src`. Nothing from this group is committed here.

- [x] 4.1 Set up the repo: `tools/gates.toml` with `[specs] roots = ["specs"]` and `[tests] junit = ["**/*.xml"]`; a spec with `- REQ-001: THE system SHALL do A.`; two old result files, `test-results/old.xml` and `reports/old.xml`, each with a passing `test_REQ_001_a`, the first committed and the second not; an ordinary `pom.xml` with the root `project`; a script `write.py` that writes `test-results/junit.xml` with a passing `test_REQ_001_a`; a script `nothing.py` that prints a line and exits 0. Commit with `Refs: REQ-001`. Record the SHA-256 of `pom.xml`. Verify `git status` shows only what is meant to be uncommitted.
- [x] 4.2 With `write.py` as the command, run `all --require-commits`. Verify it prints `removed 2`, exits 0, both old files are gone, and `pom.xml` has the same SHA-256.
- [x] 4.3 Put both old files back (`git restore` for the tracked one). With `nothing.py` as the command, run `all --require-commits`. Verify it prints `removed 3` (the third is the result of 4.2), exits 1, names `**/*.xml`, does not reach `rtm`, and leaves `pom.xml` as it was.
- [x] 4.4 Make a second folder outside the throwaway repo with a result file in it, and a junction to it in the repo. Put the old files back and run `test`. Verify it exits 1, names the file, prints nothing from the command, and that the file outside and both old files are still there.
- [x] 4.5 Remove the junction of 4.4. In the outside folder, make a junction `app` to a subfolder of the throwaway repo, and a `test-results/old.xml` next to it. Go into the subfolder through `app`, and run `test --config` with a file whose pattern is `../test-results/*.xml` and whose command is `nothing.py` by its full path. Verify it exits 1, names the file, prints nothing from the command, and that this file and the repo's own `test-results/old.xml` are still there.
- [x] 4.6 Give the owner the output of 4.1 to 4.5. Remove each junction itself (`cmd /c rmdir <junction>`), then delete both throwaway folders. Verify `git status` here shows nothing from this group.

## 5. All gates

- [ ] 5.1 Run `python -P -m pipeline_gates lint --roots openspec/changes/fresh-test-results/specs`, then `python -P -m pipeline_gates all --require-commits` as `AGENTS.md` says, with the work committed. Verify both exit 0.

## Workflow follow-up

- Commits that carry this work have one line `Refs: REQ-515, REQ-520, REQ-556, REQ-557`.
- The normal gates read `openspec/specs`, so they check REQ-556, REQ-557 and the new text of REQ-515 and
  REQ-520 only once this change is archived. Run `all --require-commits` again after archiving.

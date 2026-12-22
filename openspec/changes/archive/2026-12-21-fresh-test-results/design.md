# Design

## Context

See `proposal.md` for why and `specs/gate-test/spec.md` for the rules, with REQ-520 in
`specs/gate-rtm/spec.md`. `run_test` in `cli.py` runs the
command from the current folder. `read_junit` in `rtm.py` finds results with
`glob.glob(pattern, recursive=True)`, relative to the same folder. `programs.py` already finds the repo
folder (`_repo_root`). Python 3.11 or later, standard library only, on Windows, Linux and macOS.

This change deletes files, so where a case is unclear the gate stops and deletes nothing.

## Goals / Non-Goals

**Goals:** JUnit result files from an earlier run are gone before the command starts. No file is deleted
unless it is a JUnit result file, inside the repo, that the project's own pattern matches.
`rtm` counts only the kind of file that the test gate clears.

**Non-Goals:** a setting to turn this off; a `clean` command; protection against another program that
changes the repo while the gate runs.

## Decisions

- **Delete old results; do not compare file times.** Some build tools skip a test run whose results already
  exist, so the old file would stay and a time check would fail a good run. Deleting makes them write
  the results again. File times also depend on clocks and on what git checkout sets.
- **A result file that git tracks is deleted too.** `git restore <file>` brings back the version git has;
  changes to it that were never added to git are lost. Skipping tracked files was rejected: the clean start
  would then depend on what is committed.
- **What the proof covers.** The `rtm` gate on its own still reads whatever is there. The proof holds when
  the test gate has just run, as in `all` and in the CI job.
- **One new file, `src/pipeline_gates/results.py`, with two functions.** `clear_results(patterns) -> int`
  returns the number deleted. `has_results(patterns) -> bool` looks after the command. Both use the same glob
  call as `read_junit`, so the gates mean the same files by a pattern.
- **One constant, `JUNIT_ROOTS` in `results.py`, names the two roots.** `read_junit` imports it and skips a
  parsed file with any other root. It still parses every match first, so a file that is not valid XML fails
  `rtm` (REQ-522). If files match but none has a JUnit root, no requirement has a test, and `rtm` fails on
  each of them (REQ-525).
- **`clear_results` works in two passes.** The first pass checks every match, in sorted order, and builds
  the list to delete. The second pass deletes. Any refusal comes from the first pass, before a file is gone.
- **The checks on each match, in this order:**
  1. *Its target:* `target = os.path.realpath(match, strict=True)`. Everything after this opens, parses and
     deletes `target` only, so the file that is checked is the file that is deleted.
  2. *It is a regular file*, by `stat`. Folders, pipes and devices are left alone and never opened.
  3. *It is JUnit XML.* The whole file parses and the root tag is one of `JUNIT_ROOTS`, exactly. Reading only
     the root was rejected: a file that breaks off later is not XML that can be parsed, and such files are
     left alone. `ParseError`, `ValueError` and `LookupError` all mean "not XML": Python raises the last two
     for an encoding it does not support.
  4. *It is where the pattern says, in the repo:*
     `written = os.path.normpath(os.path.join(os.path.realpath(os.getcwd()), match))`. The file is accepted
     only if `os.path.normcase` of `target` and of `written` are equal, and `target` starts with the real path
     of `_repo_root()` and a separator, letter case included. Windows can let two folders differ in case only.
     Elsewhere than Windows, a match with a link before a `..` is also refused: the system applies that `..`
     after the link, and `normpath` would drop both from `written`. Otherwise the gate refuses the match.

  An `OSError` in checks 1 to 3 means the match could not be checked, and the gate stops and names it. This
  includes a dangling link and a link loop.
- **The kind of file comes first.** A match that is not a JUnit result file is left alone, also when it is
  outside the repo or behind a link. So a broad pattern does not stop on an ordinary XML file in a linked
  package.
- **One comparison covers every link.** If any part of the way below the current folder is a link, `target`
  differs from `written`. This refuses a link that stays in the repo too. Following links one at a time to
  allow those was rejected: it is much more code to get right, in a function that deletes files.
- **A link above the current folder is fine**, because `written` starts from the real path of the current
  folder. On Windows a current folder entered through a junction keeps that name, and the system applies `..`
  to it as written. The match can then be a file outside the repo while `written` names one inside. The two
  differ, so it is refused.
- **An absolute pattern must use the real path.** One that goes through a link, a Windows short name or a
  `subst` drive is refused, because `written` keeps it as it is. A relative pattern has no such limit.
- **The repo is what `_repo_root` returns**, as for `find_program`: the nearest folder with `.git` from the
  current one up, or else the current folder. A project in a subfolder of its repo can so have
  `../test-results/*.xml`. A submodule or worktree in a folder below the repo counts as inside it.
- **The list to delete is a set of targets**, so a file matched twice, by two patterns,
  is deleted and counted once. The file number (`st_ino`) is not used for this: two hard
  links share one, and both names must go.
- **Deleting uses `os.remove` only.** It cannot remove a folder. The gate does not change permissions and
  does not try again. At the first refusal it stops. Files already deleted stay deleted, and
  the message says how many. A `FileNotFoundError` means the file is already gone; it is not an error and is
  not counted.
- **After the command, `has_results` only reads.** It is true if any match is a regular file that parses with
  a JUnit root. Checks 2 and 3 are one helper that both functions use, so a pipe is never opened here either.
  It is called only when the command exits 0. It does not repeat check 4, because nothing is deleted after the
  command. An `OSError` is passed on: the command line prints it with the file name, exit 1.
- **Messages.** The errors are a `RuntimeError`, which the command line prints without a stack trace, exit 1
  (REQ-547). `<file>` is the match as the pattern gives it.
  - `test: removed <n> old result file(s)`, on standard output, before `test: running: ...`, 0 included.
  - `<file> is a JUnit result file that is outside this repo or is reached through a link. Nothing was deleted
    and the test command did not run. Remove it, or make [tests] junit match only result files in this repo,
    by their real path.`
  - `<file> could not be checked: <reason>. Nothing was deleted and the test command did not run.`
  - `<file> could not be deleted: <reason>. <n> old result file(s) were already deleted. The test command did
    not run. Close any program that uses the file, check its permissions, then run the gate again.`
  - `The test command passed, but no JUnit result file matches <patterns>. Make [tests] command write JUnit
    XML there, or correct [tests] junit.` This one comes from `run_test`, which returns 1.
- **REQ-556 holds the limits as well as the deletion.** A clean start without its limits is not a smaller
  feature but a harmful one, so they share an ID. Each limit has its own scenario and its own test.
- **REQ-515 is modified** to say when the command runs, and that its status is the gate's when it fails.
  When it passes, REQ-557 decides.

## Risks / Trade-offs

- [**BREAKING**: a test command that writes no JUnit file fails the test gate] → The message names the
  patterns and the setting to change.
- [**BREAKING**: a build tool that puts its results behind a link, as Bazel does with `bazel-testlogs`, is
  refused, also when the link stays in the repo] → Have the command copy the results into a real folder in the
  repo, and match that, or match the real folder.
- [**BREAKING**: a matching file with another root does not count for `rtm`] → Have the test tool write JUnit
  XML with the root `testsuite` or `testsuites`.
- [A broad pattern such as `**/*.xml` also matches JUnit files a project keeps on purpose, such as sample
  data for its own tests] → They have the same root, so the gate cannot tell them apart and deletes them.
  `README.md` says to point the pattern at a folder that holds only results.
- [A broad pattern reaches a JUnit file in a linked package in `node_modules`, or a dangling link] → The gate
  stops and names the file. Use a narrower pattern.
- [A folder mounted inside the repo] → On Linux and macOS a mount is not a link and counts as inside, so JUnit
  files there that the pattern matches are deleted. A volume mounted in a folder on Windows is not tested.
- [JUnit files that git does not have cannot be brought back] → `README.md` says so, next to the advice on the
  pattern.
- [On Windows, in a folder set to tell letter case apart, a link `r` to a sibling `R` in the repo] → The
  comparison ignores case, so it does not see this link. The file deleted is in the repo.
- [CI runs the tests on Linux only] → Every rule has a test that runs there. The Windows-only tests and the
  real check in `tasks.md` run on the owner's laptop.

## Migration Plan

Callers pin a commit SHA. The rules apply from the release that includes this change. Before moving to it, a
caller checks that `[tests] junit` matches only result files and that the command writes there. To roll back,
a caller pins the earlier SHA again.

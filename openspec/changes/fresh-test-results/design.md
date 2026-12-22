# Design

## Context

See `proposal.md` for why and `specs/gate-test/spec.md` for the rules. `run_test` in `cli.py` runs the
command from the current folder. `read_junit` in `rtm.py` finds results with
`glob.glob(pattern, recursive=True)`, relative to the same folder. `programs.py` already finds the repo
folder (`_repo_root`). Python 3.11 or later, standard library only, on Windows, Linux and macOS.

This change deletes files, so where a case is unclear the gate stops and deletes nothing.

## Goals / Non-Goals

**Goals:** JUnit result files from an earlier run are gone before the command starts. No file is deleted
unless it is a JUnit result file, inside the repo, that the project's own pattern matches.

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
  call as `read_junit`, so the gates mean the same files by a pattern. `rtm.py` is not changed.
- **`clear_results` works in two passes.** The first pass checks every match, in sorted order, and builds
  the list to delete. The second pass deletes. Any refusal comes from the first pass, before a file is gone.
- **The checks on each match, in this order:**
  1. *It is not a link.* `os.readlink` decides, not `os.path.islink`, which is false for a Windows junction.
     This applies to every match, a dangling link and a link to a folder included. Only the error `EINVAL`
     means "not a link". Any other error, a `ValueError` for another kind of reparse point included, means
     the match could not be checked.
  2. *It is in the repo, and the way to it stays there* (next two items).
  3. *It is a regular file*, by `stat`. Folders, pipes and devices are left alone and never opened.
  4. *It is JUnit XML.* The whole file parses and the root tag is exactly `testsuite` or `testsuites`.
     Reading only the root was rejected: a file that breaks off later is not XML that can be parsed, and
     such files are left alone. `ParseError`, `ValueError` and `LookupError` all mean "not XML": Python
     raises the last two for an encoding it does not support. An `OSError` means the file could not be
     checked, and the gate stops and names it.
- **The file that is checked is the file that is deleted.** `target` is `os.path.realpath(match,
  strict=True)`, taken in the folder the gate runs in. It is what gets opened, parsed and deleted. Three
  things must hold, or the match is refused: `target` is inside the repo; the walk below ends inside the
  repo; and `os.path.samefile` says both are the same file. The first and the last do not depend on the walk
  being right.
- **The walk follows the way one link at a time.** It begins with `os.path.join(os.getcwd(), match)`, not
  with the real path of the current folder. On Windows the current folder can be a junction or a `subst`
  drive, and `..` applies to the path as written, so there `os.path.normpath` comes first. Elsewhere `..`
  applies after links.
  - It starts at the shortest leading part of that path whose real path is in the repo. If there is none,
    the match is outside. A link above the repo, such as a linked home or temporary folder, is so allowed.
  - From there every place must be in the repo. `..` goes to the parent of the place reached.
  - A relative link target is followed from the folder that holds the link. An absolute one must name the
    repo folder in one of its leading parts, and the walk goes on from the repo with the rest. Any other
    absolute target leads out. So a link that goes out and comes back in is refused.
  - Checking only that `target` is in the repo was rejected, because it cannot see the way out and back.
    `_avoids` in `programs.py` is not reused: it answers another question, and that file stays unchanged.
- **Places are compared with `os.path.samefile`, never as text.** A place is in the repo if it or a folder
  above it is the repo folder. `os.readlink` on a junction returns a path that starts with `\\?\`, and
  Windows has short names and ignores case.
- **The repo is what `_repo_root` returns**, as for `find_program`: the nearest folder with `.git` from the
  current one up, or else the current folder. A project in a subfolder of its repo can so have
  `../test-results/*.xml`. A submodule or worktree in a folder below the repo counts as inside it.
- **The list to delete is a set of targets**, so a file matched twice, by two patterns or through a link
  inside the repo, is deleted and counted once. The file number (`st_ino`) is not used for this: two hard
  links share one, and both names must go.
- **Deleting uses `os.remove` only.** It cannot remove a folder. The gate does not change permissions and
  does not try again. At the first refusal it stops. Files already deleted stay deleted, and
  the message says how many. A `FileNotFoundError` means the file is already gone; it is not an error and is
  not counted.
- **After the command, `has_results` only reads.** It is true if any match is a regular file that parses with
  a JUnit root. Checks 3 and 4 are one helper that both functions use, so a pipe is never opened here either.
  It is called only when the command exits 0. It does not repeat the link checks, because nothing is deleted
  after the command. An `OSError` is passed on: the command line prints it with the file name, exit 1.
- **Messages.** The errors are a `RuntimeError`, which the command line prints without a stack trace, exit 1
  (REQ-547). `<file>` is the match as the pattern gives it.
  - `test: removed <n> old result file(s)`, on standard output, before `test: running: ...`, 0 included.
  - `<file> is a link, is outside this repo, or is reached through a link that leads out of it. Nothing was
    deleted and the test command did not run. Remove it, or make [tests] junit match only result files in
    this repo.`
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
- [**BREAKING**: a build tool that links its result folder to a place outside the repo, as Bazel does with
  `bazel-testlogs`, is refused] → Have the command copy the results into a folder in the repo, and match that.
- [A broad pattern such as `**/*.xml` also matches JUnit files a project keeps on purpose, such as sample
  data for its own tests] → They have the same root, so the gate cannot tell them apart and deletes them.
  `README.md` says to point the pattern at a folder that holds only results.
- [A broad pattern reaches linked packages in `node_modules`] → The gate stops and names the file. Use a
  narrower pattern.
- [A folder mounted inside the repo] → On Linux and macOS a mount is not a link and counts as inside, so JUnit
  files there that the pattern matches are deleted. On Windows a mounted volume reads as a link and is refused.
- [JUnit files that git does not have cannot be brought back] → `README.md` says so, next to the advice on the
  pattern.
- [CI runs the tests on Linux only] → Every rule has a test that runs there. The Windows-only tests and the
  real check in `tasks.md` run on the owner's laptop.

## Migration Plan

Callers pin a commit SHA. The rules apply from the release that includes this change. Before moving to it, a
caller checks that `[tests] junit` matches only result files and that the command writes there. To roll back,
a caller pins the earlier SHA again.

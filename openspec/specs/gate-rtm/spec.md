# gate-rtm Specification

## Purpose

The traceability gate, which maps each requirement to passing tests and commits and writes the matrix.

## Requirements

### Requirement: REQ-518 Traceability skipped without spec roots
IF no spec roots are configured, and neither REQ-566 nor REQ-567 makes the gate fail, THEN THE rtm gate SHALL print SKIPPED and exit 0.

Source: `src/pipeline_gates/cli.py` (`run_rtm`)

#### Scenario: Before specs are switched on
- **WHEN** the root list is empty and no base ref is given
- **THEN** the gate prints SKIPPED, exits 0 and writes no matrix

#### Scenario: Empty here and on the base
- **WHEN** a base ref is given and the root list is empty in both settings files
- **THEN** the gate prints SKIPPED, exits 0 and writes no matrix

### Requirement: REQ-519 No requirements to trace
IF the spec roots hold no requirement, THEN THE rtm gate SHALL fail.

Source: `src/pipeline_gates/cli.py` (`run_rtm`)

#### Scenario: Empty folder
- **WHEN** a configured root has no requirement
- **THEN** the gate exits 1

### Requirement: REQ-520 JUnit result files
WHEN the rtm gate runs, THE rtm gate SHALL read the test cases of every file that matches any configured JUnit pattern, including recursive patterns, and has the XML root testsuite or testsuites, and of no other file.

Source: `src/pipeline_gates/rtm.py` (`read_junit`); `src/pipeline_gates/results.py` (`JUNIT_ROOTS`)

#### Scenario: Two result files
- **WHEN** two files match and each proves a different requirement
- **THEN** both requirements are covered

#### Scenario: Both roots
- **WHEN** one matching file has the root `testsuite` and another has the root `testsuites`
- **THEN** the test cases of both count

#### Scenario: Another root
- **WHEN** a matching file has another root and holds a passing test case with a requirement's ID
- **THEN** that test case does not count for the requirement

### Requirement: REQ-521 No result files
IF no file matches the JUnit patterns, THEN THE rtm gate SHALL fail and say to run the tests first.

Source: `src/pipeline_gates/rtm.py` (`read_junit`)

#### Scenario: Tests not run
- **WHEN** the results folder is empty
- **THEN** the gate exits 1 with that advice

### Requirement: REQ-522 Unreadable result file
IF a regular file that matches a JUnit pattern is empty, is not whole, valid XML or has an encoding that Python cannot read, THEN THE rtm gate SHALL fail, name the file and say what to do with it. It SHALL leave out a match that is not a regular file, such as a folder.

Source: `src/pipeline_gates/rtm.py` (`read_junit`); `src/pipeline_gates/results.py` (`read_result`)

#### Scenario: Truncated file
- **WHEN** a result file is cut off mid-element
- **THEN** the gate exits 1 and prints the file name

#### Scenario: Encoding that cannot be read
- **WHEN** a matching file declares an encoding that Python does not know, or one that its XML parser does not support
- **THEN** the gate names the file, shows no stack trace and exits 1

#### Scenario: What to do
- **WHEN** the gate fails for an unreadable file
- **THEN** it gives the same advice as the test gate (REQ-570)

#### Scenario: Folder that matches
- **WHEN** a folder matches a pattern beside a JUnit result file
- **THEN** the gate leaves the folder out and reads the file

#### Scenario: Only a folder matches
- **WHEN** a folder is the only match
- **THEN** the gate says to run the tests first (REQ-521) and exits 1

### Requirement: REQ-523 Which tests count for an ID
WHEN a test case's name or class name holds a requirement ID, written with hyphens or underscores, THE rtm gate SHALL count that test case for the requirement, but SHALL leave out an ID that is only in the parameters: all from the first `[` of a name that is a Python identifier, then `[`, then any text up to a `]` that is its last character.

Source: `src/pipeline_gates/rtm.py` (`_ids_in`, `read_junit`)

#### Scenario: Python and JavaScript names
- **WHEN** one test name uses underscores and another uses hyphens
- **THEN** each counts for its ID

#### Scenario: Class name
- **WHEN** only a test case's class name holds an ID
- **THEN** the test case counts for that ID

#### Scenario: Longer number
- **WHEN** a test name holds the prefix and four digits
- **THEN** it does not count for the three-digit ID

#### Scenario: Parameters
- **WHEN** a test case is named `test_REQ_523_x[REQ-530]`, as pytest names a test with parameters
- **THEN** it counts for REQ-523 and not for REQ-530

#### Scenario: Any text as a parameter
- **WHEN** the parameters hold a bracket, a space or a line break before an ID
- **THEN** the test case does not count for that ID

#### Scenario: Brackets that are not parameters
- **WHEN** a test case is named `[REQ-523] greets`, `greets [REQ-523]` or `REQ-523[windows]`
- **THEN** it counts for REQ-523

### Requirement: REQ-524 A failing test fails the requirement
IF any test case for a requirement that is not marked skipped failed or errored, THEN THE rtm gate SHALL mark the requirement FAILING TEST and fail.

Source: `src/pipeline_gates/rtm.py` (`read_junit`, `build`)

#### Scenario: Error outcome
- **WHEN** a requirement's only test case has an error
- **THEN** it is marked FAILING TEST

#### Scenario: One pass, one failure
- **WHEN** one test case passes and another fails
- **THEN** it is marked FAILING TEST

### Requirement: REQ-525 A requirement needs a passing test
IF a requirement has no passing test case and no failing one, THEN THE rtm gate SHALL fail and mark it SKIPPED ONLY when it has a test case that is skipped or counts as skipped, else NO TEST.

Source: `src/pipeline_gates/rtm.py` (`build`)

#### Scenario: Skipped
- **WHEN** the only test case is skipped
- **THEN** it is marked SKIPPED ONLY

#### Scenario: No test
- **WHEN** no test case holds the ID
- **THEN** it is marked NO TEST

### Requirement: REQ-554 A requirement that passes
WHEN every requirement has a passing test case, none failing, and a commit if commits are required, THE rtm gate SHALL mark each one OK and exit 0.

Source: `src/pipeline_gates/rtm.py` (`build`); `src/pipeline_gates/cli.py` (`run_rtm`)

#### Scenario: All covered
- **WHEN** each requirement has a passing test case and commits are not required
- **THEN** each is marked OK and the gate exits 0

### Requirement: REQ-526 Commits from Refs lines
WHEN the rtm gate reads the history of the current commit, THE rtm gate SHALL record each commit that REQ-580 does not leave out for every requirement ID on a line of its message that starts with Refs and a colon and then holds one or more full requirement IDs and nothing else, separated by a comma, spaces or both, with at most a comma at the end.

Source: `src/pipeline_gates/rtm.py` (`read_git_log`, `parse_git_log`)

#### Scenario: Squash merge
- **WHEN** a message has an indented Refs line in a bullet and another at the end
- **THEN** every ID on both lines records that commit

#### Scenario: Indented, any case
- **WHEN** a line with leading spaces starts with `REFS:`
- **THEN** its IDs record the commit

#### Scenario: ID in prose
- **WHEN** an ID appears on a line that is not a Refs line and does not continue a list
- **THEN** no commit is recorded for it

#### Scenario: Something else on the line
- **WHEN** a Refs line also holds another word, a full stop, an issue number or a malformed ID
- **THEN** no commit is recorded for any ID on that line, and the message's other Refs lines still count

#### Scenario: Any character
- **WHEN** a message holds a character outside the system's code page and a Refs line that counts
- **THEN** its IDs record the commit

### Requirement: REQ-527 Wrapped Refs lists
WHEN a Refs line that counts ends with a comma, THE rtm gate SHALL read the next line, and each one after a line that ends with a comma, as part of the same list, but SHALL record no ID from a line that holds anything but such IDs or from the lines after it in that list.

Source: `src/pipeline_gates/rtm.py` (`parse_git_log`)

#### Scenario: Three lines
- **WHEN** a list wraps over three lines, each but the last ending in a comma
- **THEN** every ID in it records the commit

#### Scenario: Prose after a comma
- **WHEN** a list's second line ends in a comma and its third line holds an ID and other words
- **THEN** the IDs on the first two lines record the commit, and no ID on the third line or after it does

### Requirement: REQ-528 Required commits
IF commits are required and a requirement with passing tests has no commit, THEN THE rtm gate SHALL mark it NO COMMIT, fail and say that a commit must change a file and name the ID on a Refs line that holds only IDs.

Source: `src/pipeline_gates/rtm.py` (`build`)

#### Scenario: Flag set
- **WHEN** `--require-commits` is given and one requirement has no Refs line
- **THEN** it is marked NO COMMIT, and the gate names the ID, says what a commit needs and exits 1

#### Scenario: Flag not set
- **WHEN** the flag is absent
- **THEN** the requirement is marked OK

### Requirement: REQ-529 Traceability matrix
WHEN the rtm gate has evaluated the requirements, THE rtm gate SHALL write a Markdown table, sorted by ID, of shortened statement, passing tests, commits and status to the output file, whether or not it fails.

Source: `src/pipeline_gates/rtm.py` (`render`); `src/pipeline_gates/cli.py` (`run_rtm`)

#### Scenario: Default file
- **WHEN** no output path is given
- **THEN** the table is written to `rtm.md`

#### Scenario: Failing run
- **WHEN** one requirement has no test
- **THEN** the file is written and the gate exits 1

### Requirement: REQ-530 Unknown IDs in tests
IF a test case counts for an ID (REQ-523) that no spec defines, THEN THE rtm gate SHALL warn and list it under the matrix without failing for it.

Source: `src/pipeline_gates/rtm.py` (`build`, `render`); `src/pipeline_gates/cli.py` (`run_rtm`)

#### Scenario: Orphan
- **WHEN** all requirements pass and one extra test names an undefined ID
- **THEN** the gate warns, lists the ID and exits 0

#### Scenario: Undefined ID as a parameter
- **WHEN** an undefined ID is only in a test's parameters
- **THEN** the gate gives no warning and does not list it

### Requirement: REQ-531 History cannot be read
IF git cannot read the commit history, THEN THE rtm gate SHALL fail and print git's error.

Source: `src/pipeline_gates/rtm.py` (`read_git_log`)

#### Scenario: Not a repository
- **WHEN** the gate runs outside a git repository
- **THEN** it exits 1 with git's message

### Requirement: REQ-SEC-500 Coverage comes only from results
THE rtm gate SHALL take test coverage only from test cases in JUnit results, never from text in source or test files.

Source: `src/pipeline_gates/rtm.py` (`read_junit`, `build`)

#### Scenario: ID in a comment
- **WHEN** a test file's comment names an ID and no test case name holds it
- **THEN** the requirement is marked NO TEST

### Requirement: REQ-555 Git is missing
IF the rtm gate needs the commit history and git is not found, THEN THE rtm gate SHALL fail with a message that names git and says how to fix it.

Source: `src/pipeline_gates/rtm.py` (`read_git_log`); `src/pipeline_gates/programs.py` (`find_program`)

#### Scenario: No git
- **WHEN** specs and test results are present and git is not in a PATH folder outside the repo, or PATH is not set
- **THEN** the gate says git was not found, asks to install it and to check PATH, starts nothing and exits 1

### Requirement: REQ-562 Tests that prove nothing
WHEN a test case shows no failure and has the status notrun or disabled, or a property named fail, THE gates SHALL count it as skipped.

Source: `src/pipeline_gates/results.py` (`read_cases`)

#### Scenario: Disabled test
- **WHEN** a requirement's only test case is one that GoogleTest or CTest wrote for a disabled test
- **THEN** the requirement is marked SKIPPED ONLY and the rtm gate exits 1

#### Scenario: Test that is expected to fail
- **WHEN** a requirement's only test case is one that Playwright wrote for `test.fail`
- **THEN** the requirement is marked SKIPPED ONLY and the rtm gate exits 1

#### Scenario: Test that was expected to fail and passed
- **WHEN** a test case has a property named `fail` and a failure, as Playwright writes when a `test.fail` passes
- **THEN** it counts as failed

### Requirement: REQ-563 Uncounted test cases
IF a suite in a file with the root testsuites counts fewer tests than it has test cases, and one without a mark has the time 0, THEN THE test and rtm gates SHALL fail, name the file and say to use test.skip in place of test.todo.

Source: `src/pipeline_gates/results.py` (`read_cases`)

#### Scenario: Jest todo
- **WHEN** a result file is one that jest-junit wrote for a `test.todo` and a real test
- **THEN** both gates name the file and exit 1

#### Scenario: Jest without a todo
- **WHEN** a result file is one that jest-junit wrote for real tests that took less than a millisecond
- **THEN** each of them counts as passed

#### Scenario: Surefire with reruns
- **WHEN** a result file is one that Surefire wrote with `rerunFailingTestsCount`, whose root is one `testsuite` and whose count is lower than its number of test cases
- **THEN** each test case counts by its own mark

### Requirement: REQ-566 Specs stay checked on a pull request
WHERE a base ref is given, IF the settings file at that ref lists spec roots, and this run has no spec roots or does not find a requirement ID that those roots find in the current files, THEN THE rtm gate SHALL fail before it reads results or history, name the base's roots or every such ID, and say to put the roots back or move the requirements.

Source: `src/pipeline_gates/cli.py` (`run_rtm`); `src/pipeline_gates/rtm.py` (`read_base_roots`); `action.yml` (`runs`)

#### Scenario: No spec roots left
- **WHEN** the base lists spec roots and this run's list is empty or missing, whether or not the spec folders still exist
- **THEN** the gate names the base's roots, exits 1 and does not print SKIPPED

#### Scenario: Requirements left out
- **WHEN** this run's roots are fewer than the base's, or name another folder, and requirements under the base's roots are not found
- **THEN** the gate names each of their IDs and exits 1

#### Scenario: Specs moved
- **WHEN** the spec files are in a new folder that this run's roots name, and the old folder is gone, is left without a spec file, or holds only IDs that are also in the new one
- **THEN** the gate does not fail for the comparison

#### Scenario: Requirement removed
- **WHEN** a requirement is no longer in any current spec file and the roots are the same
- **THEN** the gate does not fail for the comparison

#### Scenario: No spec roots on the base
- **WHEN** the base's list is empty or missing, or the base has no settings file
- **THEN** the gate goes on as it does without a base ref

#### Scenario: All gates
- **WHEN** `all` is run with a base ref
- **THEN** its rtm step makes the comparison, and the other gates ignore the ref

#### Scenario: Action on a pull request
- **WHEN** the action runs for a pull request into the branch `main`
- **THEN** it gives the gates that branch's full ref name, `refs/remotes/origin/main`, as the base ref, and passes the branch name to the shell only as an environment variable

#### Scenario: Action on another event
- **WHEN** the action runs where GitHub gives no base branch, such as on a push
- **THEN** it gives no base ref and no comparison is made

### Requirement: REQ-567 A base that cannot be read
WHERE a base ref is given, IF git is not found or cannot read that ref, or its settings file is not valid UTF-8 or TOML or has spec roots that are not a list of texts in a section, THEN THE rtm gate SHALL fail and say what is wrong.

Source: `src/pipeline_gates/rtm.py` (`read_base_roots`); `src/pipeline_gates/config.py` (`base_roots`)

#### Scenario: Ref not in the checkout
- **WHEN** the ref is not in the repository
- **THEN** the gate names the ref, exits 1, also when this run has no spec roots, and says to set `fetch-depth: 0` on the checkout

#### Scenario: No git
- **WHEN** git is not in a PATH folder outside the repo
- **THEN** the gate says that git was not found and exits 1, also when this run has no spec roots

#### Scenario: Damaged settings file
- **WHEN** the settings file at the ref is not valid TOML or UTF-8, its spec roots are one text, or `specs` is not a section
- **THEN** the gate names the file and the ref, says what is wrong without a stack trace and exits 1

#### Scenario: Setting that this release does not know
- **WHEN** the settings file at the ref has an unknown section or key, or another setting of the wrong type
- **THEN** the gate reads the spec roots and does not fail for it

### Requirement: REQ-580 A commit must change a file
IF a commit has the same files, with the same contents and modes, as its first parent, or has no parent in the clone and no files, THEN THE rtm gate SHALL record no requirement ID for it, also when git is set to show signatures in the log.

Source: `src/pipeline_gates/rtm.py` (`read_git_log`)

#### Scenario: Empty commit
- **WHEN** a requirement's only commit has a clean Refs line and changes no file
- **THEN** the requirement is marked NO COMMIT when commits are required

#### Scenario: Mode only
- **WHEN** a commit changes only a file's mode
- **THEN** it counts

#### Scenario: Merge
- **WHEN** a merge commit has a clean Refs line
- **THEN** it counts if its files differ from its first parent's, and does not count if they are the same

#### Scenario: First commit
- **WHEN** the repository's first commit has a clean Refs line
- **THEN** it counts if it holds a file, and does not count if it holds none

#### Scenario: Shallow clone
- **WHEN** a commit holds a file and its parent is not in the clone
- **THEN** it counts

#### Scenario: Signatures shown
- **WHEN** the user's git settings show signatures in the log
- **THEN** the gate records the same commits as without that setting

### Requirement: REQ-612 Results in another format
IF a regular file that matches a JUnit pattern is in a format that REQ-611 names, THEN THE rtm gate SHALL fail, name the file and its root and say what to do with it.

Source: `src/pipeline_gates/rtm.py` (`read_junit`); `src/pipeline_gates/results.py` (`read_result`)

#### Scenario: Beside a JUnit result
- **WHEN** a JUnit result file proves every requirement and a file in such a format matches too
- **THEN** the gate gives the same advice as the test gate, writes no matrix and exits 1

#### Scenario: Passed tests too
- **WHEN** every test in a matching file in such a format passed
- **THEN** the gate names the file and exits 1

#### Scenario: Only result
- **WHEN** a file in such a format is the only match
- **THEN** the gate names the file, doesn't say to run the tests first (REQ-521) and exits 1

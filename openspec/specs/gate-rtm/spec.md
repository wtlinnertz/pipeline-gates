# gate-rtm Specification

## Purpose

The traceability gate, which maps each requirement to passing tests and commits and writes the matrix.

## Requirements

### Requirement: REQ-518 Traceability skipped without spec roots
IF no spec roots are configured, THEN THE rtm gate SHALL print SKIPPED and exit 0.

Source: `src/pipeline_gates/cli.py` (`run_rtm`)

#### Scenario: Before specs are switched on
- **WHEN** the root list is empty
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
IF a matching result file is not valid XML, THEN THE rtm gate SHALL fail and name the file.

Source: `src/pipeline_gates/rtm.py` (`read_junit`)

#### Scenario: Truncated file
- **WHEN** a result file is cut off mid-element
- **THEN** the gate exits 1 and prints the file name

### Requirement: REQ-523 Which tests count for an ID
WHEN a test case's name or class name holds a requirement ID, written with hyphens or underscores, THE rtm gate SHALL count that test case for the requirement.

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
WHEN the rtm gate reads the history of the current commit, THE rtm gate SHALL record a commit for each requirement ID on a line of its message that starts with Refs and a colon.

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

### Requirement: REQ-527 Wrapped Refs lists
WHEN a Refs line ends with a comma, THE rtm gate SHALL read the next line as part of the same list.

Source: `src/pipeline_gates/rtm.py` (`parse_git_log`)

#### Scenario: Three lines
- **WHEN** a list wraps over three lines, each but the last ending in a comma
- **THEN** every ID in it records the commit

### Requirement: REQ-528 Required commits
IF commits are required and a requirement with passing tests has no commit, THEN THE rtm gate SHALL mark it NO COMMIT and fail.

Source: `src/pipeline_gates/rtm.py` (`build`)

#### Scenario: Flag set
- **WHEN** `--require-commits` is given and one requirement has no Refs line
- **THEN** it is marked NO COMMIT and the gate exits 1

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
IF a test case holds an ID that no spec defines, THEN THE rtm gate SHALL warn and list it under the matrix without failing for it.

Source: `src/pipeline_gates/rtm.py` (`build`, `render`); `src/pipeline_gates/cli.py` (`run_rtm`)

#### Scenario: Orphan
- **WHEN** all requirements pass and one extra test names an undefined ID
- **THEN** the gate warns, lists the ID and exits 0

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

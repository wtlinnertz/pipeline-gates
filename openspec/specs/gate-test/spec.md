# gate-test Specification

## Purpose

The test gate, which runs the project's own test command.

## Requirements

### Requirement: REQ-515 Run the configured command
WHEN a test command is configured and the clean start has succeeded, THE test gate SHALL run the command through the system shell and, if the command fails, exit with its exit status.

Source: `src/pipeline_gates/cli.py` (`run_test`)

#### Scenario: Failing tests
- **WHEN** the command exits with status 3
- **THEN** the gate exits with status 3

#### Scenario: Failing command that writes no result
- **WHEN** the command exits with status 3 and no JUnit result file matches afterwards
- **THEN** the gate exits with status 3 and does not report missing results

### Requirement: REQ-516 Active specs need a test command
IF no test command is configured and spec roots are configured, THEN THE test gate SHALL fail.

Source: `src/pipeline_gates/cli.py` (`run_test`)

#### Scenario: Specs on, command empty
- **WHEN** roots are set and the command is empty
- **THEN** the gate says to set the command and exits 1

### Requirement: REQ-517 Test skipped before specs
IF no test command and no spec roots are configured, THEN THE test gate SHALL print SKIPPED and exit 0.

Source: `src/pipeline_gates/cli.py` (`run_test`)

#### Scenario: New project
- **WHEN** roots and command are both empty
- **THEN** the gate prints SKIPPED and exits 0

### Requirement: REQ-556 Clean start
WHEN a test command is configured, THE test gate SHALL first delete only the matching regular files with the XML root testsuite or testsuites, and print how many. If any of those files is a link, is reached through a link or is outside the repo, or if any match cannot be checked, it SHALL delete nothing. Then, or if a deletion fails, it SHALL name the file and fail, not running the command.

Source: `src/pipeline_gates/results.py` (`clear_results`)

#### Scenario: Results of an earlier run
- **WHEN** two JUnit result files match the patterns and the command is about to run
- **THEN** both are deleted first, also if git tracks them, and the gate prints that it removed 2

#### Scenario: Nothing to remove
- **WHEN** no file matches the patterns
- **THEN** the gate prints that it removed 0 and runs the command

#### Scenario: Other files that match
- **WHEN** a pattern such as `**/*.xml` also matches XML with another root, a file that cannot be parsed as XML, or a folder, also when it is reached through a link
- **THEN** each of them is left as it is and the command runs

#### Scenario: Result file behind a link
- **WHEN** a matching JUnit result file is itself a link, or is reached through a folder link below the current folder, whether the link stays in the repo, leads out, or leads out and back in
- **THEN** nothing is deleted, the command does not run, and the gate names the match and exits 1

#### Scenario: Result file outside the repo
- **WHEN** a pattern matches a JUnit result file outside the repo, by `..` or by an absolute path
- **THEN** nothing is deleted, the command does not run, and the gate names the match and exits 1

#### Scenario: Repo entered through a link above it
- **WHEN** the current folder was entered through a link above it and a relative pattern matches a result file below it
- **THEN** the file is deleted and the command runs

#### Scenario: Parent folder of a linked current folder
- **WHEN** the gate runs in a folder that was entered through a link and a pattern with `..` matches a result file that is not in the repo, while the repo has a file of the same name
- **THEN** neither file is deleted, the command does not run, and the gate names the match and exits 1

#### Scenario: File matched twice
- **WHEN** two patterns match the same result file
- **THEN** it is deleted once and counted once

#### Scenario: One bad match among good ones
- **WHEN** some matches are JUnit result files and another one is refused, in any order
- **THEN** no file is deleted

#### Scenario: Match that cannot be checked
- **WHEN** a matching file cannot be opened, or a match is a link that leads to nothing
- **THEN** nothing is deleted, the command does not run, and the gate names the match and exits 1

#### Scenario: File that cannot be deleted
- **WHEN** the system refuses to delete a result file
- **THEN** the gate stops there, names the file, says how many were already deleted, does not run the command and exits 1

#### Scenario: No test command
- **WHEN** no test command is configured, with or without spec roots
- **THEN** nothing is deleted

### Requirement: REQ-557 The command must write a result
IF the test command exits 0, REQ-570 does not make the gate fail, and any JUnit pattern matches no file that is XML with the root testsuite or testsuites, or no pattern is configured, THEN THE test gate SHALL fail with a message that names each pattern without a result and no other, and says how to fix it.

Source: `src/pipeline_gates/results.py` (`read_result`); `src/pipeline_gates/cli.py` (`run_test`)

#### Scenario: Command writes no result
- **WHEN** the command exits 0 and nothing matches the patterns
- **THEN** the gate names the patterns, says to make the command write JUnit XML there or to correct `[tests] junit`, and exits 1

#### Scenario: One pattern without a result
- **WHEN** the command exits 0, one pattern matches a JUnit result file and another pattern matches none
- **THEN** the gate names only the pattern without a result and exits 1

#### Scenario: Only other XML matches
- **WHEN** the command exits 0 and the only matches of a pattern are XML with another root, or folders
- **THEN** the gate fails in the same way

#### Scenario: Also a failed test
- **WHEN** the command exits 0, one pattern matches no JUnit result file and a file that another pattern matches shows a failed test case
- **THEN** the gate names the pattern and the test case (REQ-560) and exits 1

#### Scenario: Two patterns, one file
- **WHEN** the command exits 0 and one JUnit result file, with a passed test and no failure, matches every pattern
- **THEN** the gate exits 0

#### Scenario: No pattern
- **WHEN** the command exits 0 and the list of patterns is empty
- **THEN** the gate says that `[tests] junit` has no pattern and exits 1

#### Scenario: Command writes a result
- **WHEN** the command exits 0 and wrote a JUnit result file that matches, with a passed test and no failure
- **THEN** the gate exits 0

### Requirement: REQ-560 Results that show a failure
IF the test command exits 0 and a JUnit result file that matches shows a failed test case, or a failure or error outside any test case, THEN THE test gate SHALL fail and name it.

Source: `src/pipeline_gates/cli.py` (`run_test`); `src/pipeline_gates/results.py` (`read_cases`)

#### Scenario: Hidden exit status
- **WHEN** the command exits 0 and wrote a test case with a failure or an error, or with the status `fail` or `failed`
- **THEN** the gate names the test case and exits 1

#### Scenario: Failure of a whole suite
- **WHEN** the command exits 0 and wrote a passing test case, and an error directly in the suite
- **THEN** the gate names the file and exits 1

#### Scenario: Test that is skipped and failed
- **WHEN** a test case is marked both skipped and failed, as Node writes for a failing todo
- **THEN** it does not count as a failure

### Requirement: REQ-561 At least one test must pass
IF the test command exits 0 and no test case in the matching JUnit result files passed, THEN THE test gate SHALL fail and say so.

Source: `src/pipeline_gates/cli.py` (`run_test`)

#### Scenario: No test
- **WHEN** the command exits 0 and wrote a result file without test cases
- **THEN** the gate says that no test passed and exits 1

#### Scenario: Only skipped tests
- **WHEN** every test case is skipped
- **THEN** the gate says that no test passed and exits 1

### Requirement: REQ-570 Every matching file must be readable
IF the test command exits 0 and a regular file that matches a JUnit pattern is empty, is not whole, valid XML or has an encoding that Python cannot read, THEN THE test gate SHALL fail, name the file and say what to do with it.

Source: `src/pipeline_gates/results.py` (`read_result`); `src/pipeline_gates/cli.py` (`run_test`)

#### Scenario: Damaged file beside a good one
- **WHEN** the command exits 0 and the matches are a JUnit result file with a passed test and a file that is empty, is cut off, has text after its root element or is not XML
- **THEN** the gate names the damaged file and exits 1

#### Scenario: Encoding that cannot be read
- **WHEN** the command exits 0 and a matching file declares an encoding that Python does not know, or one that its XML parser does not support
- **THEN** the gate names the file, shows no stack trace and exits 1

#### Scenario: What to do
- **WHEN** the gate fails for an unreadable file
- **THEN** it says to delete the file if it is an old result, to look for a crash in the test command if that wrote it, or to make `[tests] junit` match only result files if it is something else

#### Scenario: Left by an earlier run
- **WHEN** an unreadable file from an earlier run matches, and the command does not write it again and exits 0
- **THEN** the clean start leaves the file as it is, the command runs, and the gate names the file and exits 1

#### Scenario: Written again
- **WHEN** an unreadable file from an earlier run matches, and the command replaces it with a JUnit result file that has a passed test and no failure, and exits 0
- **THEN** the gate exits 0

#### Scenario: Also a pattern without a result
- **WHEN** the command exits 0, one matching file is unreadable and a pattern matches no JUnit result file
- **THEN** the gate names the file, does not report missing results and exits 1

#### Scenario: Also a failed test
- **WHEN** the command exits 0, one matching file is unreadable and another shows a failed test case
- **THEN** the gate names the file and the test case (REQ-560) and exits 1

#### Scenario: Several unreadable files
- **WHEN** the command exits 0 and two matching files are unreadable
- **THEN** the gate names both and exits 1

#### Scenario: Other matches
- **WHEN** the command exits 0 and a pattern matches a JUnit result file with a passed test and no failure, and also XML with another root and a folder
- **THEN** the gate leaves those two out and exits 0

# Spec Delta

## ADDED Requirements

### Requirement: REQ-556 Clean start
WHEN a test command is configured, THE test gate SHALL first delete the matching regular files whose XML root is testsuite or testsuites, no others, and print how many. If any match is a link, leaves the repo or cannot be checked, it SHALL delete nothing. In that case, or if a deletion fails, it SHALL name the file and fail without running the command.

Source: `src/pipeline_gates/results.py` (`clear_results`); `src/pipeline_gates/cli.py` (`run_test`)

#### Scenario: Results of an earlier run
- **WHEN** two JUnit result files match the patterns and the command is about to run
- **THEN** both are deleted first, also if git tracks them, and the gate prints that it removed 2

#### Scenario: Nothing to remove
- **WHEN** no file matches the patterns
- **THEN** the gate prints that it removed 0 and runs the command

#### Scenario: Other files that match
- **WHEN** a pattern such as `**/*.xml` also matches XML with another root, a file that cannot be parsed as XML, or a folder
- **THEN** each of them is left as it is and the command runs

#### Scenario: Match is a link
- **WHEN** a match is itself a link, to a file or a folder, wherever it leads
- **THEN** nothing is deleted, the command does not run, and the gate names the match and exits 1

#### Scenario: Match outside the repo
- **WHEN** a pattern matches a file outside the repo, by `..` or by an absolute path, or reaches any file through a link in the repo that leads out, even if the way leads back in
- **THEN** nothing is deleted, the command does not run, and the gate names the match and exits 1

#### Scenario: Current folder entered through a link
- **WHEN** the gate runs in a folder that was entered through a link and a pattern with `..` matches a file that is not in the repo, while the repo has a file of the same name
- **THEN** neither file is deleted, the command does not run, and the gate names the match and exits 1

#### Scenario: Link that stays in the repo
- **WHEN** a result file is matched both directly and through a folder link that stays inside the repo
- **THEN** it is deleted once and counted once

#### Scenario: One bad match among good ones
- **WHEN** some matches are JUnit result files and another one is refused, in any order
- **THEN** no file is deleted

#### Scenario: File that cannot be read
- **WHEN** a matching regular file cannot be opened
- **THEN** nothing is deleted, the command does not run, and the gate names the file and exits 1

#### Scenario: File that cannot be deleted
- **WHEN** the system refuses to delete a result file
- **THEN** the gate stops there, names the file, says how many were already deleted, does not run the command and exits 1

#### Scenario: No test command
- **WHEN** no test command is configured, with or without spec roots
- **THEN** nothing is deleted

### Requirement: REQ-557 The command must write a result
IF the test command exits 0 and no file that matches a JUnit pattern is XML with the root testsuite or testsuites, THEN THE test gate SHALL fail with a message that names the patterns and says how to fix it.

Source: `src/pipeline_gates/results.py` (`has_results`); `src/pipeline_gates/cli.py` (`run_test`)

#### Scenario: Command writes no result
- **WHEN** the command exits 0 and nothing matches the patterns
- **THEN** the gate names the patterns, says to make the command write JUnit XML there or to correct `[tests] junit`, and exits 1

#### Scenario: Only other XML matches
- **WHEN** the command exits 0 and the only matches are XML with another root or files that cannot be parsed
- **THEN** the gate fails in the same way

#### Scenario: Command writes a result
- **WHEN** the command exits 0 and wrote a JUnit result file that matches
- **THEN** the gate exits 0

## MODIFIED Requirements

### Requirement: REQ-515 Run the configured command
WHEN a test command is configured and the clean start has succeeded, THE test gate SHALL run the command through the system shell and, if the command fails, exit with its exit status.

Source: `src/pipeline_gates/cli.py` (`run_test`)

#### Scenario: Failing tests
- **WHEN** the command exits with status 3
- **THEN** the gate exits with status 3

#### Scenario: Failing command that writes no result
- **WHEN** the command exits with status 3 and no JUnit result file matches afterwards
- **THEN** the gate exits with status 3 and does not report missing results

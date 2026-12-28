# Spec Delta

## MODIFIED Requirements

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

## ADDED Requirements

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

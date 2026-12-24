# Spec Delta

## ADDED Requirements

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

## MODIFIED Requirements

### Requirement: REQ-557 The command must write a result
IF the test command exits 0 and no file that matches a JUnit pattern is XML with the root testsuite or testsuites, THEN THE test gate SHALL fail with a message that names the patterns and says how to fix it.

Source: `src/pipeline_gates/results.py` (`result_files`); `src/pipeline_gates/cli.py` (`run_test`)

#### Scenario: Command writes no result
- **WHEN** the command exits 0 and nothing matches the patterns
- **THEN** the gate names the patterns, says to make the command write JUnit XML there or to correct `[tests] junit`, and exits 1

#### Scenario: Only other XML matches
- **WHEN** the command exits 0 and the only matches are XML with another root or files that cannot be parsed
- **THEN** the gate fails in the same way

#### Scenario: Command writes a result
- **WHEN** the command exits 0 and wrote a JUnit result file that matches, with a passed test and no failure
- **THEN** the gate exits 0

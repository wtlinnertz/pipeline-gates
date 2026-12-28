# Spec Delta

## ADDED Requirements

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

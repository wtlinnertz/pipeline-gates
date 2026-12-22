# Spec Delta

## MODIFIED Requirements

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

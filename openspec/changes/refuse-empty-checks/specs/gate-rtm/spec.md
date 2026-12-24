# Spec Delta

## ADDED Requirements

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

## MODIFIED Requirements

### Requirement: REQ-525 A requirement needs a passing test
IF a requirement has no passing test case and no failing one, THEN THE rtm gate SHALL fail and mark it SKIPPED ONLY when it has a test case that is skipped or counts as skipped, else NO TEST.

Source: `src/pipeline_gates/rtm.py` (`build`)

#### Scenario: Skipped
- **WHEN** the only test case is skipped
- **THEN** it is marked SKIPPED ONLY

#### Scenario: No test
- **WHEN** no test case holds the ID
- **THEN** it is marked NO TEST

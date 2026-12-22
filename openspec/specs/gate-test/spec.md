# gate-test Specification

## Purpose

The test gate, which runs the project's own test command.

## Requirements

### Requirement: REQ-515 Run the configured command
WHEN a test command is configured, THE test gate SHALL run it through the system shell and exit with its exit status.

Source: `src/pipeline_gates/cli.py` (`run_test`)

#### Scenario: Failing tests
- **WHEN** the command exits with status 3
- **THEN** the gate exits with status 3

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

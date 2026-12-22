# cli Specification

## Purpose

The command line that runs one gate or all of them, the same way locally and in CI.

## Requirements

### Requirement: REQ-543 Gate selection
WHEN the command is run, THE CLI SHALL take one of lint, test, rtm, mermaid or all, and reject any other with a usage error and status 2.

Source: `src/pipeline_gates/cli.py` (`main`)

#### Scenario: Unknown gate
- **WHEN** the argument is `security`
- **THEN** usage is printed and the status is 2

### Requirement: REQ-544 Run all gates
WHEN all is chosen, THE CLI SHALL run lint, test, rtm and mermaid in that order, and stop at the first that fails, exiting with its status.

Source: `src/pipeline_gates/cli.py` (`main`)

#### Scenario: Lint fails
- **WHEN** a statement is not EARS
- **THEN** the test command is not run and the status is 1

### Requirement: REQ-545 Spec roots override
WHERE the roots option names folders, THE CLI SHALL use them in place of the configured spec roots.

Source: `src/pipeline_gates/cli.py` (`main`)

#### Scenario: One change's specs
- **WHEN** configured roots are empty and the option names a change's spec folder
- **THEN** lint checks that folder

### Requirement: REQ-546 Version
WHEN the version option is given, THE CLI SHALL print the package name and version and exit 0.

Source: `src/pipeline_gates/cli.py` (`main`)

#### Scenario: Version
- **WHEN** the command is run with `--version`
- **THEN** the name and version are printed

### Requirement: REQ-547 Errors without a stack trace
IF a gate stops on a file, value, runtime or operating system error, THEN THE CLI SHALL print the message to standard error and exit 1.

Source: `src/pipeline_gates/cli.py` (`main`)

#### Scenario: Missing config
- **WHEN** the config path does not exist
- **THEN** one line is printed to standard error and the status is 1

### Requirement: REQ-548 Output streams
THE CLI SHALL prefix each of its messages with a gate or tool name, sending errors and warnings to standard error and other messages to standard output.

Source: `src/pipeline_gates/cli.py` (`_say`)

#### Scenario: Lint error
- **WHEN** lint finds a bad statement
- **THEN** the line starts with `lint:` and is on standard error

### Requirement: REQ-553 Failed gate is named
IF a gate returns a non-zero status, THEN THE CLI SHALL print the gate's name with FAILED to standard error.

Source: `src/pipeline_gates/cli.py` (`main`)

#### Scenario: Lint fails
- **WHEN** lint finds a bad statement
- **THEN** `lint: FAILED` is printed

# Spec Delta

## Purpose

The GitHub composite action that runs a gate in a calling repository's workflow.

## ADDED Requirements

### Requirement: REQ-549 Action inputs
WHEN a workflow calls the action, THE action SHALL run the gate named by its required gate input in the caller's workspace, writing any matrix to the out input, by default rtm.md.

Source: `action.yml` (`inputs`, `runs`)

#### Scenario: rtm with a path
- **WHEN** `gate` is `rtm`, `out` is `reports/m.md` and the `reports` folder exists
- **THEN** the rtm gate runs and writes to that path

### Requirement: REQ-550 Require commits input
WHEN the require-commits input is exactly the lowercase word true, THE action SHALL require a commit for every requirement, and otherwise SHALL NOT.

Source: `action.yml` (`runs`)

#### Scenario: Pull request
- **WHEN** the input is `true`
- **THEN** the gate runs with `--require-commits`

#### Scenario: Default
- **WHEN** the input is not set
- **THEN** no commit is required

### Requirement: REQ-551 Source folder on PYTHONPATH
WHEN the action runs, THE action SHALL use the Python that the caller set up, with PYTHONPATH set to the source folder of the action.

Source: `action.yml` (`runs`)

#### Scenario: No install step
- **WHEN** a caller has only set up Python
- **THEN** the gate starts without a pip install

### Requirement: REQ-552 Gate failure fails the step
IF the gate exits with a non-zero status, THEN THE action SHALL fail its step.

Source: `action.yml` (`runs`)

#### Scenario: Lint fails
- **WHEN** the lint gate finds an error
- **THEN** the workflow step fails

### Requirement: REQ-SEC-503 Inputs are not script text
THE action SHALL pass its inputs to the shell only as environment variables, and SHALL NOT substitute them into the script text.

Source: `action.yml` (`runs`)

#### Scenario: Shell characters in an input
- **WHEN** `out` holds a semicolon and a command
- **THEN** it is used as a file name and the command does not run

### Requirement: REQ-SEC-504 Nothing is fetched
THE action SHALL install no package and make no network call of its own.

Source: `action.yml` (`runs`)

#### Scenario: Review of the steps
- **WHEN** the action's steps are read
- **THEN** no step installs a package or fetches anything

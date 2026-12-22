# gate-lint Specification

## Purpose

The lint gate, which fails a build whose requirements are not EARS or whose IDs are malformed or repeated.

## Requirements

### Requirement: REQ-507 Lint skipped without spec roots
IF no spec roots are configured, THEN THE lint gate SHALL print SKIPPED with the reason and exit 0.

Source: `src/pipeline_gates/cli.py` (`run_lint`)

#### Scenario: Before specs are switched on
- **WHEN** the root list is empty
- **THEN** the gate prints SKIPPED and exits 0

### Requirement: REQ-508 No requirements is a failure
IF the configured spec roots hold no requirement and no malformed ID, THEN THE lint gate SHALL fail.

Source: `src/pipeline_gates/cli.py` (`run_lint`)

#### Scenario: Empty folder
- **WHEN** a configured root has no requirement
- **THEN** the gate says none were found and exits 1

### Requirement: REQ-509 Statement must be EARS
IF a requirement's statement is not EARS, THEN THE lint gate SHALL report its file, line and ID and fail.

Source: `src/pipeline_gates/lint.py` (`lint`); `src/pipeline_gates/reqs.py` (`EARS`)

#### Scenario: Plain sentence
- **WHEN** a statement says only that orders should be fast
- **THEN** the gate reports it and exits 1

#### Scenario: No system subject
- **WHEN** a WHEN clause is followed by SHALL with no THE and system name
- **THEN** the gate reports it

### Requirement: REQ-510 Accepted EARS forms
THE lint gate SHALL accept a statement made of optional WHILE, WHEN or WHERE clauses each ending in a comma, an optional IF clause ending in a comma and THEN, and then THE, a system name, SHALL and a response, in any letter case.

Source: `src/pipeline_gates/reqs.py` (`EARS`)

#### Scenario: Commas inside a clause
- **WHEN** a WHEN clause lists a name, an email and an address separated by commas
- **THEN** the statement is accepted

#### Scenario: Unwanted behaviour form
- **WHEN** a statement is an IF clause, THEN THE system SHALL and a response
- **THEN** the statement is accepted

### Requirement: REQ-511 Statement must not be empty
IF a requirement has no statement, THEN THE lint gate SHALL report it and fail.

Source: `src/pipeline_gates/lint.py` (`lint`)

#### Scenario: Heading only
- **WHEN** a requirement heading is followed directly by another heading
- **THEN** the gate reports that the ID has no requirement text

### Requirement: REQ-512 IDs are unique
IF an ID is defined more than once across the spec roots, THEN THE lint gate SHALL report every place it is defined and fail.

Source: `src/pipeline_gates/lint.py` (`lint`)

#### Scenario: Same ID twice
- **WHEN** two requirements share an ID
- **THEN** the gate says it is defined more than once and lists both places

### Requirement: REQ-513 Malformed IDs fail lint
IF the parser reports a malformed ID, THEN THE lint gate SHALL print it with its file, line and the accepted format, and fail.

Source: `src/pipeline_gates/lint.py` (`lint`)

#### Scenario: One bad ID among good ones
- **WHEN** a spec has one valid requirement and one malformed ID
- **THEN** the gate names the malformed ID and exits 1

### Requirement: REQ-514 Lint success
WHEN lint finds no error, THE lint gate SHALL print the number of requirements checked and exit 0.

Source: `src/pipeline_gates/cli.py` (`run_lint`)

#### Scenario: Clean specs
- **WHEN** two valid requirements are linted
- **THEN** the gate prints that 2 requirements are OK and exits 0

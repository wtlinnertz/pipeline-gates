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
THE lint gate SHALL accept a statement that REQ-594 does not refuse and that is made of optional WHILE, WHEN or WHERE clauses each ending in a comma, an optional IF clause ending in a comma and THEN, and then THE, a system name, SHALL and a response, in any letter case.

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

### Requirement: REQ-590 An ID that was read nowhere
IF a spec file in this run's spec roots names a requirement ID, in any letter case and with dashes, underscores, spaces or nothing between its parts, and no requirement with that ID is read from these roots or from the configured ones that exist, THEN THE lint gate SHALL report the ID once with each file and line that names it, and fail.

Source: `src/pipeline_gates/lint.py` (`unread`); `src/pipeline_gates/reqs.py` (`named_ids`); `src/pipeline_gates/cli.py` (`run_lint`)

#### Scenario: Requirement in another layout
- **WHEN** a requirement stands in a table row, a quote or a checkbox, has its ID in backticks or in lowercase, has no colon, or follows another one without a bullet or a blank line
- **THEN** the gate names its ID, file and line and exits 1

#### Scenario: Another way to type the ID
- **WHEN** the parts of the ID are joined by an en dash, a non-breaking hyphen, an underscore, a space or nothing, or the ID stands in bold, italics or brackets
- **THEN** the gate reports it in its usual form

#### Scenario: Several places
- **WHEN** two files name an ID that no spec defines, one of them twice on one line
- **THEN** the gate reports the ID once, with each line once

#### Scenario: Nothing else in the file
- **WHEN** the only requirement in a spec file is in a layout that the gate does not read
- **THEN** the gate names its ID, and also the file as REQ-564 says

#### Scenario: ID in a code block
- **WHEN** an ID is named only in a fenced code block, also one that is never closed
- **THEN** the gate reports it

#### Scenario: Already reported as malformed
- **WHEN** an ID is part of a word that REQ-504 reports as malformed
- **THEN** the gate reports only the malformed word

#### Scenario: Part of a longer word
- **WHEN** a spec holds a test's name such as `test_REQ_523_x`
- **THEN** that is not an ID that the spec names

#### Scenario: One change's specs
- **WHEN** the roots option names a change's specs, and they name an ID that only the configured roots define
- **THEN** the gate accepts it

#### Scenario: Configured root that does not exist
- **WHEN** the roots option is given and a configured root does not exist
- **THEN** the gate passes over that root

### Requirement: REQ-591 A heading that nothing was read from
IF no requirement is read from a heading outside a fenced code block that reads Requirement and a colon, in any letter case, in bold or not and indented or not, THEN THE lint gate SHALL report its file and line and fail.

Source: `src/pipeline_gates/lint.py` (`unread`); `src/pipeline_gates/reqs.py` (`requirement_headings`)

#### Scenario: Heading without an ID
- **WHEN** a heading reads `### Requirement: Order submission`
- **THEN** the gate names its file and line and exits 1

#### Scenario: Another letter case, level or indentation
- **WHEN** such a heading is in lowercase, in bold, of level one, indented, in a quote or in a list item, with an ID or without one
- **THEN** the gate names its file and line and exits 1

#### Scenario: Example in a block
- **WHEN** a heading without an ID stands in a fenced code block
- **THEN** the gate does not report it

### Requirement: REQ-594 A statement nobody filled in
IF the system or the response of an EARS statement holds nothing but punctuation, placeholders in angle or square brackets and, in any letter case, `TBD`, `TBC` or `TODO`, or one of its clauses is only a placeholder in such brackets, or the statement holds `TBD`, `TBC` or `NEEDS CLARIFICATION` in capitals outside a code span, THEN THE lint gate SHALL report its file, line and ID and fail.

Source: `src/pipeline_gates/lint.py` (`lint`); `src/pipeline_gates/reqs.py` (`not_filled_in`)

#### Scenario: Template text
- **WHEN** the system is "`<system>`" or "`[system name]`", or the response is "`<response>`", "`[action] [object].`", "`tbd`", "`TODO`" or "`...`", in a code span or not
- **THEN** the gate reports the requirement and exits 1

#### Scenario: Clause that is a placeholder
- **WHEN** a WHILE, WHEN, WHERE or IF clause holds only "`<trigger>`" or "`[trigger]`", not in a code span
- **THEN** the gate reports the requirement

#### Scenario: Clause that starts with a placeholder
- **WHEN** a WHEN clause is "`<name>, <email> and <address> are given`"
- **THEN** the gate accepts the statement

#### Scenario: Open point in the text
- **WHEN** a statement ends with "within `TBD` seconds" or with a "`NEEDS CLARIFICATION`" note, not in a code span
- **THEN** the gate reports the requirement

#### Scenario: Placeholder as part of the text
- **WHEN** a system is "`<name>` script" and a response is "stop at `<name>`" or "return the `<name>`", in a code span or not
- **THEN** the gate accepts the statement

#### Scenario: Link, list name and code span
- **WHEN** a response is only a link, which is text in square brackets with an address in parentheses directly after it, adds something to the TODO list, or has one of the words in capitals only in a code span beside other text
- **THEN** the gate accepts the statement

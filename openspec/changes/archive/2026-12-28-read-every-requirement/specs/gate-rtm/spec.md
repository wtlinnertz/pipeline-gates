# Spec Delta

## MODIFIED Requirements

### Requirement: REQ-523 Which tests count for an ID
WHEN a test case's name or class name holds a requirement ID, written with hyphens or underscores, THE rtm gate SHALL count that test case for the requirement, but SHALL leave out an ID that is only in the parameters: all from the first `[` of a name that is a Python identifier, then `[`, then any text up to a `]` that is its last character.

Source: `src/pipeline_gates/rtm.py` (`_ids_in`, `read_junit`)

#### Scenario: Python and JavaScript names
- **WHEN** one test name uses underscores and another uses hyphens
- **THEN** each counts for its ID

#### Scenario: Class name
- **WHEN** only a test case's class name holds an ID
- **THEN** the test case counts for that ID

#### Scenario: Longer number
- **WHEN** a test name holds the prefix and four digits
- **THEN** it does not count for the three-digit ID

#### Scenario: Parameters
- **WHEN** a test case is named `test_REQ_523_x[REQ-530]`, as pytest names a test with parameters
- **THEN** it counts for REQ-523 and not for REQ-530

#### Scenario: Any text as a parameter
- **WHEN** the parameters hold a bracket, a space or a line break before an ID
- **THEN** the test case does not count for that ID

#### Scenario: Brackets that are not parameters
- **WHEN** a test case is named `[REQ-523] greets`, `greets [REQ-523]` or `REQ-523[windows]`
- **THEN** it counts for REQ-523

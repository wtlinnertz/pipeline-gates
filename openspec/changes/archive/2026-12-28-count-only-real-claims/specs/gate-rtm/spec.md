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
- **WHEN** a test case is named `test_REQ_001_x[REQ-002]`, as pytest names a test with parameters
- **THEN** it counts for REQ-001 and not for REQ-002

#### Scenario: Any text as a parameter
- **WHEN** the parameters hold a bracket, a space or a line break before an ID
- **THEN** the test case does not count for that ID

#### Scenario: Brackets that are not parameters
- **WHEN** a test case is named `[REQ-001] greets`, `greets [REQ-001]` or `REQ-001[windows]`
- **THEN** it counts for REQ-001

### Requirement: REQ-526 Commits from Refs lines
WHEN the rtm gate reads the history of the current commit, THE rtm gate SHALL record each commit that REQ-580 does not leave out for every requirement ID on a line of its message that starts with Refs and a colon and then holds one or more full requirement IDs and nothing else, separated by a comma, spaces or both, with at most a comma at the end.

Source: `src/pipeline_gates/rtm.py` (`read_git_log`, `parse_git_log`)

#### Scenario: Squash merge
- **WHEN** a message has an indented Refs line in a bullet and another at the end
- **THEN** every ID on both lines records that commit

#### Scenario: Indented, any case
- **WHEN** a line with leading spaces starts with `REFS:`
- **THEN** its IDs record the commit

#### Scenario: ID in prose
- **WHEN** an ID appears on a line that is not a Refs line and does not continue a list
- **THEN** no commit is recorded for it

#### Scenario: Something else on the line
- **WHEN** a Refs line also holds another word, a full stop, an issue number or a malformed ID
- **THEN** no commit is recorded for any ID on that line, and the message's other Refs lines still count

#### Scenario: Any character
- **WHEN** a message holds a character outside the system's code page and a Refs line that counts
- **THEN** its IDs record the commit

### Requirement: REQ-527 Wrapped Refs lists
WHEN a Refs line that counts ends with a comma, THE rtm gate SHALL read the next line, and each one after a line that ends with a comma, as part of the same list, but SHALL record no ID from a line that holds anything but such IDs or from the lines after it in that list.

Source: `src/pipeline_gates/rtm.py` (`parse_git_log`)

#### Scenario: Three lines
- **WHEN** a list wraps over three lines, each but the last ending in a comma
- **THEN** every ID in it records the commit

#### Scenario: Prose after a comma
- **WHEN** a list's second line ends in a comma and its third line holds an ID and other words
- **THEN** the IDs on the first two lines record the commit, and no ID on the third line or after it does

### Requirement: REQ-528 Required commits
IF commits are required and a requirement with passing tests has no commit, THEN THE rtm gate SHALL mark it NO COMMIT, fail and say that a commit must change a file and name the ID on a Refs line that holds only IDs.

Source: `src/pipeline_gates/rtm.py` (`build`)

#### Scenario: Flag set
- **WHEN** `--require-commits` is given and one requirement has no Refs line
- **THEN** it is marked NO COMMIT, and the gate names the ID, says what a commit needs and exits 1

#### Scenario: Flag not set
- **WHEN** the flag is absent
- **THEN** the requirement is marked OK

### Requirement: REQ-530 Unknown IDs in tests
IF a test case counts for an ID (REQ-523) that no spec defines, THEN THE rtm gate SHALL warn and list it under the matrix without failing for it.

Source: `src/pipeline_gates/rtm.py` (`build`, `render`); `src/pipeline_gates/cli.py` (`run_rtm`)

#### Scenario: Orphan
- **WHEN** all requirements pass and one extra test names an undefined ID
- **THEN** the gate warns, lists the ID and exits 0

#### Scenario: Undefined ID as a parameter
- **WHEN** an undefined ID is only in a test's parameters
- **THEN** the gate gives no warning and does not list it

## ADDED Requirements

### Requirement: REQ-580 A commit must change a file
IF a commit has the same files, with the same contents and modes, as its first parent, or has no parent in the clone and no files, THEN THE rtm gate SHALL record no requirement ID for it, also when git is set to show signatures in the log.

Source: `src/pipeline_gates/rtm.py` (`read_git_log`)

#### Scenario: Empty commit
- **WHEN** a requirement's only commit has a clean Refs line and changes no file
- **THEN** the requirement is marked NO COMMIT when commits are required

#### Scenario: Mode only
- **WHEN** a commit changes only a file's mode
- **THEN** it counts

#### Scenario: Merge
- **WHEN** a merge commit has a clean Refs line
- **THEN** it counts if its files differ from its first parent's, and does not count if they are the same

#### Scenario: First commit
- **WHEN** the repository's first commit has a clean Refs line
- **THEN** it counts if it holds a file, and does not count if it holds none

#### Scenario: Shallow clone
- **WHEN** a commit holds a file and its parent is not in the clone
- **THEN** it counts

#### Scenario: Signatures shown
- **WHEN** the user's git settings show signatures in the log
- **THEN** the gate records the same commits as without that setting

# requirement-parsing Specification

## Purpose

How every gate finds spec files and reads requirements and IDs from them, in the two supported layouts.

## Requirements

### Requirement: REQ-500 List item layout
WHEN a list item starts with a requirement ID, optionally in bold, followed by a colon or a dash and text, THE parser SHALL read it as a requirement with that ID and statement.

Source: `src/pipeline_gates/reqs.py` (`parse_file`)

#### Scenario: Bold list item
- **WHEN** a line is a list item with a bold ID, a colon and a sentence
- **THEN** the sentence is the statement of that ID

### Requirement: REQ-501 Wrapped list statement
WHEN the statement of a list-layout requirement continues onto following lines, THE parser SHALL join them into one statement until a blank line, a new list item or a heading.

Source: `src/pipeline_gates/reqs.py` (`_continuation`)

#### Scenario: Two lines
- **WHEN** a statement wraps onto a second indented line and the next list item follows
- **THEN** the two lines are one statement and the next item is its own requirement

### Requirement: REQ-502 Heading layout
WHEN a heading of level two to six reads Requirement, a colon and a requirement ID, THE parser SHALL read the first paragraph under it as that ID's statement.

Source: `src/pipeline_gates/reqs.py` (`parse_file`)

#### Scenario: Wrapped paragraph
- **WHEN** the paragraph under the heading spans two lines and a scenario follows
- **THEN** the statement is the two lines joined, without the scenario

### Requirement: REQ-503 Requirement ID format
THE parser SHALL define a requirement only for an ID made of the prefix REQ, a hyphen, an optional SEC part with its own hyphen, and exactly three digits.

Source: `src/pipeline_gates/reqs.py` (`parse_file`)

#### Scenario: Four digits
- **WHEN** a list item's ID has four digits
- **THEN** no requirement is read, and it is not read as the three-digit ID

### Requirement: REQ-504 Malformed IDs are reported
IF a spec line holds a word that starts with REQ and a hyphen or underscore but is not three digits with an optional SEC part, THEN THE parser SHALL report it as malformed with its file and line.

Source: `src/pipeline_gates/reqs.py` (`parse_file`, `token_is_valid`)

#### Scenario: Two digits, four digits, other family
- **WHEN** a spec holds an ID with two or four digits, or with a family part other than SEC
- **THEN** each is reported as malformed

### Requirement: REQ-505 Spec file discovery
WHEN the gates load a spec root, THE parser SHALL read every file named spec.md under a folder root, and SHALL read a file root itself.

Source: `src/pipeline_gates/reqs.py` (`spec_files`, `load`)

#### Scenario: Nested folders
- **WHEN** a root holds `a/spec.md`, `b/c/spec.md` and `notes.md`
- **THEN** both spec.md files are read and `notes.md` is not

### Requirement: REQ-506 Missing spec root
IF a spec root does not exist, THEN THE lint and rtm gates SHALL fail with a message that names the root.

Source: `src/pipeline_gates/reqs.py` (`spec_files`)

#### Scenario: Typo in a root
- **WHEN** a configured root does not exist
- **THEN** the gate exits 1 and prints the root

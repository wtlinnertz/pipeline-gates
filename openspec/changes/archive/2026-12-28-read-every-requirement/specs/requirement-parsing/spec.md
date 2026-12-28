# Spec Delta

## ADDED Requirements

### Requirement: REQ-592 Code blocks are examples
WHEN a spec file holds a fenced code block, THE parser SHALL read no requirement from its lines and SHALL end the statement before it.

The block starts at a line that begins with three or more backticks or tildes, after any indentation and list marker. It ends at a line that holds only the same character, at least as many times, and white space, or at the end of the file.

Source: `src/pipeline_gates/reqs.py` (`_read`)

#### Scenario: Example in a block
- **WHEN** a requirement in one of the two layouts stands between two fences, of backticks or of tildes, indented or not, with a language name after the first or without one
- **THEN** no requirement is read from it

#### Scenario: Shorter or other fence inside
- **WHEN** a block that starts with four backticks holds a line of three backticks and a line of tildes
- **THEN** the block goes on until a line of four or more backticks

#### Scenario: Code on one line
- **WHEN** a line starts with three backticks and has more backticks after its text
- **THEN** it starts no block, and the requirement on the next line is read

#### Scenario: Malformed ID in a block
- **WHEN** a word that REQ-504 calls malformed stands in a fenced code block
- **THEN** it is still reported

#### Scenario: Closing fence missing
- **WHEN** a fence is never closed
- **THEN** no requirement is read from the rest of the file

### Requirement: REQ-593 Byte order mark
WHEN a spec file starts with a byte order mark, THE parser SHALL read the file as it does without the mark.

Source: `src/pipeline_gates/reqs.py` (`_read`)

#### Scenario: Requirement on the first line
- **WHEN** a file starts with a byte order mark and its first line is a requirement in either layout
- **THEN** the requirement is read, and lint and rtm give the same result as without the mark

## MODIFIED Requirements

### Requirement: REQ-500 List item layout
WHEN a list item outside a fenced code block starts with a requirement ID, optionally in bold, followed by a colon or a dash and text, THE parser SHALL read it as a requirement with that ID and statement.

Source: `src/pipeline_gates/reqs.py` (`parse_file`)

#### Scenario: Bold list item
- **WHEN** a line is a list item with a bold ID, a colon and a sentence
- **THEN** the sentence is the statement of that ID

### Requirement: REQ-501 Wrapped list statement
WHEN the statement of a list-layout requirement continues onto following lines, THE parser SHALL join them into one statement until a blank line, a new list item, a heading or a fenced code block.

Source: `src/pipeline_gates/reqs.py` (`_continuation`)

#### Scenario: Two lines
- **WHEN** a statement wraps onto a second indented line and the next list item follows
- **THEN** the two lines are one statement and the next item is its own requirement

#### Scenario: Code block after the statement
- **WHEN** a fenced code block follows a statement without a blank line between them
- **THEN** the statement ends before the block

### Requirement: REQ-502 Heading layout
WHEN a heading of level two to six outside a fenced code block reads Requirement, a colon and a requirement ID, THE parser SHALL read the first paragraph under it as that ID's statement.

Source: `src/pipeline_gates/reqs.py` (`parse_file`)

#### Scenario: Wrapped paragraph
- **WHEN** the paragraph under the heading spans two lines and a scenario follows
- **THEN** the statement is the two lines joined, without the scenario

#### Scenario: Code block under the heading
- **WHEN** a fenced code block stands between the heading and the first paragraph, or directly after that paragraph
- **THEN** the statement is the paragraph, without the block

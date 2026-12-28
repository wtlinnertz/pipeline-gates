# requirement-parsing Specification

## Purpose

How every gate finds spec files and reads requirements and IDs from them, in the two supported layouts.

## Requirements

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

### Requirement: REQ-503 Requirement ID format
THE parser SHALL define a requirement only for an ID made of the prefix REQ, a hyphen, an optional SEC part with its own hyphen, and exactly three digits.

Source: `src/pipeline_gates/reqs.py` (`parse_file`)

#### Scenario: Four digits
- **WHEN** a list item's ID has four digits
- **THEN** no requirement is read, and it is not read as the three-digit ID

### Requirement: REQ-504 Malformed IDs are reported
IF a spec line holds a word made of REQ and one of these, THEN THE parser SHALL report it once as malformed with its file and line.

- any case, separators of REQ-590: optional SEC, and a number without three digits or with a letter directly after
- any case: a hyphen or underscore, and a family other than SEC with a digit
- capitals: a hyphen or underscore, and anything but three digits, or SEC, such a separator and three digits

Source: `src/pipeline_gates/reqs.py` (`parse_file`)

#### Scenario: Two digits, four digits, other family
- **WHEN** a spec holds an ID with two or four digits, or with a family part other than SEC
- **THEN** each is reported as malformed

#### Scenario: Any way to type it
- **WHEN** an ID with one, two or four digits, with or without SEC, is in lowercase, or has a space, an en dash, an underscore or nothing between its parts
- **THEN** it is reported once, as it was typed

#### Scenario: Letters after the number
- **WHEN** an ID has a letter directly after its number, whatever the number's length and in any letter case
- **THEN** it is reported once, with the letter

#### Scenario: Another family in lowercase
- **WHEN** a word in lowercase is made of the prefix, a hyphen or underscore, a family other than SEC and a number, with a hyphen, an underscore or nothing before the number
- **THEN** it is reported once

#### Scenario: Three digits in another form
- **WHEN** an ID with three digits is in lowercase, or has underscores, spaces, dashes or nothing between its parts
- **THEN** it is not malformed, and REQ-590 decides whether it is reported

#### Scenario: Nothing between SEC and the digits
- **WHEN** a word in capitals starts with the prefix and a hyphen, and has nothing between SEC and three digits
- **THEN** it is reported as malformed, as before

#### Scenario: Not an ID
- **WHEN** a spec holds `req-id`, `req_body`, `request`, `required` or a test's name such as `test_REQ_01_x`
- **THEN** none of them is reported

### Requirement: REQ-505 Spec file discovery
WHEN the gates load a spec root, THE parser SHALL read every file named spec.md, in any letter case, under a folder root, and SHALL read a file root itself.

Source: `src/pipeline_gates/reqs.py` (`spec_files`, `load`)

#### Scenario: Nested folders
- **WHEN** a root holds `a/spec.md`, `b/c/spec.md` and `notes.md`
- **THEN** both spec.md files are read and `notes.md` is not

#### Scenario: Another letter case
- **WHEN** a root holds `b/Spec.md`
- **THEN** it is read, on every system

### Requirement: REQ-506 Missing spec root
IF a spec root does not exist, THEN THE lint and rtm gates SHALL fail with a message that names the root.

Source: `src/pipeline_gates/reqs.py` (`spec_files`)

#### Scenario: Typo in a root
- **WHEN** a configured root does not exist
- **THEN** the gate exits 1 and prints the root

### Requirement: REQ-564 Nothing read
IF a folder root holds no spec file, or a spec file other than an OpenSpec delta that only renames holds no requirement and no malformed ID, THEN THE lint and rtm gates SHALL fail and name each such root and file.

Source: `src/pipeline_gates/reqs.py` (`load`)

#### Scenario: One good file and one unreadable file
- **WHEN** a root holds a spec file with a requirement and another whose IDs have the form `FR-001`
- **THEN** both gates name the second file and exit 1

#### Scenario: One good root and one without a spec file
- **WHEN** two roots are configured and the second holds only `requirements.md`
- **THEN** both gates name the second root and exit 1

#### Scenario: Only malformed IDs
- **WHEN** a spec file holds only malformed IDs
- **THEN** the lint gate reports each of them

#### Scenario: Delta that only renames
- **WHEN** a spec file has a heading `RENAMED Requirements` and no other delta heading
- **THEN** it is not reported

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

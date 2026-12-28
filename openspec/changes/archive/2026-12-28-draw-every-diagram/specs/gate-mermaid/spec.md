# Spec Delta

## MODIFIED Requirements

### Requirement: REQ-532 Which documents are checked
WHEN the mermaid gate runs, THE mermaid gate SHALL check every file under the design folders, at any depth, that ends in .md, .markdown or .mdx and has a mermaid block as REQ-600 counts it, or that ends in .mmd or .mermaid and so is one whole diagram, all in any letter case.

Source: `src/pipeline_gates/mermaid.py` (`design_docs`, `check`)

#### Scenario: Nested and plain files
- **WHEN** a folder holds a diagram file, a nested diagram file and a file without diagrams
- **THEN** only the two diagram files are checked

#### Scenario: Every ending
- **WHEN** a folder holds a diagram in a file with each of the five endings, in lowercase and in capitals
- **THEN** each file is checked, and a report names the file itself

#### Scenario: A Markdown ending the renderer doesn't know
- **WHEN** a document ends in `.mdx`, or in a Markdown ending with a capital letter
- **THEN** the renderer still reads it as Markdown and draws each of its blocks

#### Scenario: A whole diagram
- **WHEN** a file ends in `.mmd` or `.mermaid`
- **THEN** it counts as one diagram, whatever it holds

#### Scenario: Not UTF-8
- **WHEN** a file with a Markdown ending isn't UTF-8
- **THEN** the gate names the file, asks for UTF-8 and exits 1

### Requirement: REQ-533 Nothing to render
IF no design folder holds a diagram and no folder other than docs/designs is missing, THEN THE mermaid gate SHALL print SKIPPED, say that it found no diagram, name the design folders and exit 0. WHEN it found diagrams and every one is drawn, it SHALL print OK with their number.

Source: `src/pipeline_gates/mermaid.py` (`check`); `src/pipeline_gates/cli.py` (`run_mermaid`)

#### Scenario: No design folder
- **WHEN** `docs/designs` is the design folder and does not exist
- **THEN** the gate prints SKIPPED with `docs/designs` and exits 0, without needing Node

#### Scenario: Only a mention
- **WHEN** a document names the opening of a mermaid block in a code span, or has the word mermaid in its text
- **THEN** that is no diagram, and the gate prints SKIPPED

#### Scenario: Something to render
- **WHEN** the design folders hold diagrams and every one is drawn
- **THEN** the gate prints OK with the number of diagrams drawn, not SKIPPED, and exits 0

### Requirement: REQ-SEC-506 No command shell
THE mermaid gate SHALL start the renderer without a command shell, so that a document's file name is only ever data.

Source: `src/pipeline_gates/mermaid.py` (`check`); `src/pipeline_gates/programs.py` (`find_program`)

#### Scenario: Shell characters in a file name
- **WHEN** a document with a diagram has shell characters in its file name
- **THEN** the renderer receives that exact name, or the fixed name of a copy, as one argument and nothing else is run

#### Scenario: Only a script launcher for Node
- **WHEN** the only `node` on PATH on Windows is a `.cmd` or `.bat` file
- **THEN** the gate does not start it and reports Node.js as not found

## ADDED Requirements

### Requirement: REQ-600 Every diagram is drawn
IF the renderer exits 0 but draws more or fewer diagrams for a document than it has, THEN THE mermaid gate SHALL report both numbers, the line of each block and how to write one, still check the other documents, and fail.

A block starts on each line with three backticks, tildes or colons in a row, mixed or not, then the word mermaid in any letter case, with no letter, digit or underscore between them and no later backtick.

Source: `src/pipeline_gates/mermaid.py` (`check`)

#### Scenario: One of two
- **WHEN** a document has a good block and a second one in a quote, and the renderer draws only the first
- **THEN** the gate names the document, says 1 of 2, gives the lines of both blocks and the way to write them, and exits 1

#### Scenario: A block the renderer passes over
- **WHEN** a block is in a quote or directly after a bullet, opens with tildes or four backticks, has a space, a capital letter, braces or a title in its opening line, or has text after its closing fence or no closing fence and no later fence closes it
- **THEN** the gate reports the document and exits 1, although the renderer exits 0

#### Scenario: A block that swallows the next one
- **WHEN** a block is never closed, another block follows it and the renderer draws both as one
- **THEN** the gate reports 1 of 2

#### Scenario: Good blocks
- **WHEN** a document has one or more blocks with three backticks or colons, indented or not, with blanks after a fence, a byte order mark or either kind of line end
- **THEN** the gate exits 0

#### Scenario: Mixed characters
- **WHEN** a block that opens with a mix of backticks and colons is drawn, and another block in a quote isn't
- **THEN** both count, and the gate reports 1 of 2

#### Scenario: The word on the next line
- **WHEN** a closing fence is followed by a line that starts with the word mermaid
- **THEN** that is no block

#### Scenario: Two documents
- **WHEN** one document has fewer diagrams drawn than it has, and another document is good
- **THEN** only the first is reported, and no diagram drawn for one counts for the other

#### Scenario: The renderer refuses a document
- **WHEN** the renderer exits with an error
- **THEN** the document is reported once, with the renderer's error and without the two numbers

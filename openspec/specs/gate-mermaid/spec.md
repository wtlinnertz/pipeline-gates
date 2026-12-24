# gate-mermaid Specification

## Purpose

The diagram gate, which fails when a design document's Mermaid diagrams do not render.

## Requirements

### Requirement: REQ-532 Which documents are checked
WHEN the mermaid gate runs, THE mermaid gate SHALL check every .md file under the design folders, at any depth, that contains a backtick-fenced mermaid block.

Source: `src/pipeline_gates/mermaid.py` (`design_docs`)

#### Scenario: Nested and plain files
- **WHEN** a folder holds a diagram file, a nested diagram file and a file without diagrams
- **THEN** only the two diagram files are checked

### Requirement: REQ-533 Nothing to render
IF no design folder holds a document with a mermaid block and no folder other than docs/designs is missing, THEN THE mermaid gate SHALL print OK and exit 0.

Source: `src/pipeline_gates/mermaid.py` (`check`); `src/pipeline_gates/cli.py` (`run_mermaid`)

#### Scenario: No design folder
- **WHEN** `docs/designs` is the design folder and does not exist
- **THEN** the gate prints OK and exits 0, without needing Node

### Requirement: REQ-534 Render every document
IF a document fails to render, THEN THE mermaid gate SHALL report it with the renderer's error, still check the other documents, and fail.

Source: `src/pipeline_gates/mermaid.py` (`check`)

#### Scenario: One broken of two
- **WHEN** the first document is broken and the second is fine
- **THEN** both are rendered, the first is reported and the gate exits 1

### Requirement: REQ-535 Short error report
WHEN the renderer fails, THE mermaid gate SHALL report at most 8 lines of a recognised error without its stack trace, and otherwise the first 800 characters of the output.

Source: `src/pipeline_gates/mermaid.py` (`summarize_error`)

#### Scenario: Parse error
- **WHEN** the output holds a parse error followed by stack frames
- **THEN** the report keeps the parse error and drops the frames

#### Scenario: Unknown output
- **WHEN** the output holds no recognised error
- **THEN** the report is the start of the output

### Requirement: REQ-536 Node or mermaid-cli is missing
IF a diagram needs rendering and either Node.js is not found or mermaid-cli is not installed in the repo's own node_modules, THEN THE mermaid gate SHALL fail with a message that names the missing one and says how to install it.

Source: `src/pipeline_gates/mermaid.py` (`check`, `renderer_script`); `src/pipeline_gates/programs.py` (`find_program`)

#### Scenario: No Node
- **WHEN** a document has a diagram and Node.js is not on PATH
- **THEN** the gate asks for Node.js and `npm ci`, and exits 1

#### Scenario: No mermaid-cli in the repo
- **WHEN** a document has a diagram, Node.js is found and the repo's `node_modules` has no usable mermaid-cli, even if one is installed globally
- **THEN** the gate says mermaid-cli is not installed in the repo, asks for `npm ci`, starts nothing and exits 1

### Requirement: REQ-537 Browser settings file
WHEN rendering, THE mermaid gate SHALL give the renderer the CI browser settings file if CI is set and that file exists, and otherwise the local settings file if it exists.

Source: `src/pipeline_gates/mermaid.py` (`puppeteer_config`)

#### Scenario: In CI
- **WHEN** `CI` is set and `.github/puppeteer-ci.json` exists
- **THEN** that file is passed to the renderer

#### Scenario: Local
- **WHEN** `CI` is not set and `puppeteer-local.json` exists
- **THEN** that file is passed to the renderer

### Requirement: REQ-SEC-501 No download at check time
THE mermaid gate SHALL run only a mermaid-cli that is already installed, and SHALL NOT download one.

Source: `src/pipeline_gates/mermaid.py` (`check`)

#### Scenario: Not installed
- **WHEN** mermaid-cli is not installed and a document has a diagram
- **THEN** the gate fails and nothing is downloaded

### Requirement: REQ-SEC-502 CI browser settings stay in CI
IF the CI environment variable is not set, THEN THE mermaid gate SHALL NOT use the CI browser settings file, which turns the browser sandbox off.

Source: `src/pipeline_gates/mermaid.py` (`puppeteer_config`)

#### Scenario: Developer machine
- **WHEN** `CI` is not set and only the CI settings file exists
- **THEN** no settings file is passed to the renderer

### Requirement: REQ-SEC-506 No command shell
THE mermaid gate SHALL start the renderer without a command shell, so that a document's file name is only ever data.

Source: `src/pipeline_gates/mermaid.py` (`check`); `src/pipeline_gates/programs.py` (`find_program`)

#### Scenario: Shell characters in a file name
- **WHEN** a document with a diagram has shell characters in its file name
- **THEN** the renderer receives that exact name as one argument and nothing else is run

#### Scenario: Only a script launcher for Node
- **WHEN** the only `node` on PATH on Windows is a `.cmd` or `.bat` file
- **THEN** the gate does not start it and reports Node.js as not found

### Requirement: REQ-SEC-508 Programs the renderer starts
WHEN the mermaid gate starts the renderer, THE mermaid gate SHALL set NoDefaultCurrentDirectoryInExePath in the renderer's environment, so that a program the renderer starts by name is not taken from the current folder.

Source: `src/pipeline_gates/mermaid.py` (`check`)

#### Scenario: The renderer's environment
- **WHEN** the gate starts the renderer
- **THEN** the renderer gets `NoDefaultCurrentDirectoryInExePath` and the rest of the gate's environment, and the gate's own environment is unchanged

#### Scenario: A program started by name
- **WHEN** on Windows the renderer starts a program by name through a shell and a file of that name is in the repo root
- **THEN** that file is not started

### Requirement: REQ-565 Missing design folder
IF a configured design folder other than docs/designs is not an existing folder, or docs/designs is something other than a folder, THEN THE mermaid gate SHALL fail and name it.

Source: `src/pipeline_gates/mermaid.py` (`check`)

#### Scenario: Typo in a folder
- **WHEN** the design folders are `docs/designs` and `docs/desings`, and neither exists
- **THEN** the gate names only `docs/desings` and exits 1

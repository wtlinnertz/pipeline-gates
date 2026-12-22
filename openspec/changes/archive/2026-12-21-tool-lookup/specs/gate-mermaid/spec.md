# Spec Delta

## ADDED Requirements

### Requirement: REQ-SEC-508 Programs the renderer starts
WHEN the mermaid gate starts the renderer, THE mermaid gate SHALL set NoDefaultCurrentDirectoryInExePath in the renderer's environment, so that a program the renderer starts by name is not taken from the current folder.

Source: `src/pipeline_gates/mermaid.py` (`check`)

#### Scenario: The renderer's environment
- **WHEN** the gate starts the renderer
- **THEN** the renderer gets `NoDefaultCurrentDirectoryInExePath` and the rest of the gate's environment, and the gate's own environment is unchanged

#### Scenario: A program started by name
- **WHEN** on Windows the renderer starts a program by name through a shell and a file of that name is in the repo root
- **THEN** that file is not started

## MODIFIED Requirements

### Requirement: REQ-536 Node or mermaid-cli is missing
IF a diagram needs rendering and either Node.js is not found or mermaid-cli is not installed in the repo's own node_modules, THEN THE mermaid gate SHALL fail with a message that names the missing one and says how to install it.

Source: `src/pipeline_gates/mermaid.py` (`check`, `renderer_script`); `src/pipeline_gates/programs.py` (`find_program`)

#### Scenario: No Node
- **WHEN** a document has a diagram and Node.js is not on PATH
- **THEN** the gate asks for Node.js and `npm ci`, and exits 1

#### Scenario: No mermaid-cli in the repo
- **WHEN** a document has a diagram, Node.js is found and the repo's `node_modules` has no usable mermaid-cli, even if one is installed globally
- **THEN** the gate says mermaid-cli is not installed in the repo, asks for `npm ci`, starts nothing and exits 1

### Requirement: REQ-SEC-506 No command shell
THE mermaid gate SHALL start the renderer without a command shell, so that a document's file name is only ever data.

Source: `src/pipeline_gates/mermaid.py` (`check`); `src/pipeline_gates/programs.py` (`find_program`)

#### Scenario: Shell characters in a file name
- **WHEN** a document with a diagram has shell characters in its file name
- **THEN** the renderer receives that exact name as one argument and nothing else is run

#### Scenario: Only a script launcher for Node
- **WHEN** the only `node` on PATH on Windows is a `.cmd` or `.bat` file
- **THEN** the gate does not start it and reports Node.js as not found

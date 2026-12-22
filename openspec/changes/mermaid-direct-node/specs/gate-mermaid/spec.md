# Spec Delta

## RENAMED Requirements

- FROM: `### Requirement: REQ-536 Node is missing`
- TO: `### Requirement: REQ-536 Node or mermaid-cli is missing`

## MODIFIED Requirements

### Requirement: REQ-536 Node or mermaid-cli is missing
IF a diagram needs rendering and either Node.js is not found or mermaid-cli is not installed in the repo's own node_modules, THEN THE mermaid gate SHALL fail with a message that names the missing one and says how to install it.

Source: `src/pipeline_gates/mermaid.py` (`check`, `find_node`, `renderer_script`)

#### Scenario: No Node
- **WHEN** a document has a diagram and Node.js is not on PATH
- **THEN** the gate asks for Node.js and `npm ci`, and exits 1

#### Scenario: No mermaid-cli in the repo
- **WHEN** a document has a diagram, Node.js is found and the repo's `node_modules` has no usable mermaid-cli, even if one is installed globally
- **THEN** the gate says mermaid-cli is not installed in the repo, asks for `npm ci`, starts nothing and exits 1

## ADDED Requirements

### Requirement: REQ-SEC-506 No command shell
THE mermaid gate SHALL start the renderer without a command shell, so that a document's file name is only ever data.

Source: `src/pipeline_gates/mermaid.py` (`check`, `find_node`)

#### Scenario: Shell characters in a file name
- **WHEN** a document with a diagram has shell characters in its file name
- **THEN** the renderer receives that exact name as one argument and nothing else is run

#### Scenario: Only a script launcher for Node
- **WHEN** the only `node` on PATH on Windows is a `.cmd` or `.bat` file
- **THEN** the gate does not start it and reports Node.js as not found

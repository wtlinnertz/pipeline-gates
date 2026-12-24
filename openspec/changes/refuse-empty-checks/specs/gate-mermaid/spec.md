# Spec Delta

## ADDED Requirements

### Requirement: REQ-565 Missing design folder
IF a configured design folder other than docs/designs is not an existing folder, or docs/designs is something other than a folder, THEN THE mermaid gate SHALL fail and name it.

Source: `src/pipeline_gates/mermaid.py` (`check`)

#### Scenario: Typo in a folder
- **WHEN** the design folders are `docs/designs` and `docs/desings`, and neither exists
- **THEN** the gate names only `docs/desings` and exits 1

## MODIFIED Requirements

### Requirement: REQ-533 Nothing to render
IF no design folder holds a document with a mermaid block and no folder other than docs/designs is missing, THEN THE mermaid gate SHALL print OK and exit 0.

Source: `src/pipeline_gates/mermaid.py` (`check`); `src/pipeline_gates/cli.py` (`run_mermaid`)

#### Scenario: No design folder
- **WHEN** `docs/designs` is the design folder and does not exist
- **THEN** the gate prints OK and exits 0, without needing Node

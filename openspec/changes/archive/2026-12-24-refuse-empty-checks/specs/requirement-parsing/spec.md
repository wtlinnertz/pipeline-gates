# Spec Delta

## ADDED Requirements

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

## MODIFIED Requirements

### Requirement: REQ-505 Spec file discovery
WHEN the gates load a spec root, THE parser SHALL read every file named spec.md, in any letter case, under a folder root, and SHALL read a file root itself.

Source: `src/pipeline_gates/reqs.py` (`spec_files`, `load`)

#### Scenario: Nested folders
- **WHEN** a root holds `a/spec.md`, `b/c/spec.md` and `notes.md`
- **THEN** both spec.md files are read and `notes.md` is not

#### Scenario: Another letter case
- **WHEN** a root holds `b/Spec.md`
- **THEN** it is read, on every system

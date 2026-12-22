# gates-config Specification

## Purpose

The one per-project configuration file that local runs and CI both read.

## Requirements

### Requirement: REQ-538 Configuration file
WHEN a gate starts, THE gates SHALL read the spec roots, test command, JUnit patterns and design folders from the TOML file at the given path, by default tools/gates.toml.

Source: `src/pipeline_gates/config.py` (`load_config`)

#### Scenario: All sections
- **WHEN** the file sets roots, a command and a JUnit pattern
- **THEN** the gates use those values

### Requirement: REQ-539 Missing configuration
IF the configuration file does not exist, THEN THE gates SHALL fail and say to run from the repository root or pass the config option.

Source: `src/pipeline_gates/config.py` (`load_config`)

#### Scenario: Wrong folder
- **WHEN** a gate runs in a folder without the file
- **THEN** it exits 1 with that advice

### Requirement: REQ-540 Defaults
WHERE a setting is absent from the file, THE gates SHALL use no spec roots, no test command, the JUnit pattern test-results/*.xml and the design folder docs/designs.

Source: `src/pipeline_gates/config.py` (`load_config`)

#### Scenario: No mermaid section
- **WHEN** the file has no mermaid section
- **THEN** the design folder is `docs/designs`

### Requirement: REQ-541 One JUnit pattern or several
WHEN the JUnit setting is a single string, THE gates SHALL treat it as a list of one pattern.

Source: `src/pipeline_gates/config.py` (`load_config`)

#### Scenario: String value
- **WHEN** the setting is one quoted pattern
- **THEN** results matching it are read

### Requirement: REQ-542 Invalid configuration file
IF the configuration file is not valid TOML, THEN THE gates SHALL print the parse error and exit 1.

Source: `src/pipeline_gates/config.py` (`load_config`); `src/pipeline_gates/cli.py` (`main`)

#### Scenario: Backslash path
- **WHEN** a double-quoted value holds a Windows path with backslashes that TOML rejects
- **THEN** the gate prints the error without a stack trace and exits 1

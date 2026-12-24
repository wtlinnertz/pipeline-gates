# Spec Delta

## ADDED Requirements

### Requirement: REQ-558 Unknown settings
IF the configuration file holds a section or a key that the gates do not know, THEN THE gates SHALL fail before any check and name it and the known ones.

Source: `src/pipeline_gates/config.py` (`load_config`)

#### Scenario: Misspelled key
- **WHEN** the file has `root` where `roots` is meant
- **THEN** every gate exits 1, and the message names `root` in `[specs]` and says that `roots` is known

#### Scenario: Misspelled section
- **WHEN** the file has a section `spec`, or a key outside any section
- **THEN** every gate exits 1 and names it

### Requirement: REQ-559 Setting types
IF a setting's value is not of its type, THEN THE gates SHALL fail before any check and name the setting and the type: a list of texts for the spec roots and the design folders, a text for the test command, and either for the JUnit patterns.

Source: `src/pipeline_gates/config.py` (`load_config`)

#### Scenario: Text where a list is needed
- **WHEN** the spec roots or the design folders are one text
- **THEN** every gate exits 1 and says that the setting must be a list of texts

#### Scenario: Another type
- **WHEN** the test command is a list, a list holds a number, or a section is not a table
- **THEN** every gate exits 1 and names the setting, without a stack trace

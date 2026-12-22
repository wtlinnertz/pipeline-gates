# Spec Delta

## ADDED Requirements

### Requirement: REQ-555 Git is missing
IF the rtm gate needs the commit history and git is not found, THEN THE rtm gate SHALL fail with a message that names git and says how to fix it.

Source: `src/pipeline_gates/rtm.py` (`read_git_log`); `src/pipeline_gates/programs.py` (`find_program`)

#### Scenario: No git
- **WHEN** specs and test results are present and git is not in a PATH folder outside the repo, or PATH is not set
- **THEN** the gate says git was not found, asks to install it and to check PATH, starts nothing and exits 1

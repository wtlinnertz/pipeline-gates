# program-lookup Specification

## Purpose

How the gates find the outside programs they run, git and Node.js, so that every gate follows one rule.

## Requirements

### Requirement: REQ-SEC-507 Programs come from outside the repo
THE gates SHALL start git and Node.js only by an absolute path found in a PATH folder outside the repo, so that no file in the repo is started in their place.

Source: `src/pipeline_gates/programs.py` (`find_program`); `src/pipeline_gates/rtm.py` (`read_git_log`); `src/pipeline_gates/mermaid.py` (`check`)

#### Scenario: Program in the repo root
- **WHEN** a file with the program's name is in the repo root and the real program is in a PATH folder outside the repo
- **THEN** the gate starts the real one by its absolute path, whether or not `NoDefaultCurrentDirectoryInExePath` is set

#### Scenario: Empty or relative PATH entry
- **WHEN** PATH has an empty entry, `.` or another relative entry before the real program's folder
- **THEN** that entry is skipped and the real program is started

#### Scenario: PATH folder inside the repo
- **WHEN** PATH names the repo root or a folder inside the repo, by absolute path, before the real program's folder
- **THEN** that folder is skipped, even if it is a link that leads out of the repo, and the real program is started

#### Scenario: Link into the repo
- **WHEN** a PATH folder outside the repo, or the program in it, is a link that leads into the repo, even if a link there leads out again
- **THEN** it is skipped and the real program further along PATH is started

#### Scenario: Link loop
- **WHEN** a PATH folder, or the program in it, is part of a link loop
- **THEN** it counts as not found, and the search goes on with the next PATH entry

#### Scenario: Gate started in a subfolder
- **WHEN** the gate runs in a subfolder of a git repo and PATH names another folder of that repo
- **THEN** that folder is skipped

#### Scenario: Only a copy inside the repo
- **WHEN** the only copy of the program is inside the repo, such as in `.venv`
- **THEN** the gate reports the program as not found and starts nothing

#### Scenario: Script launcher on Windows
- **WHEN** a PATH folder on Windows holds the program only as a `.cmd` or `.bat` file, or with no extension
- **THEN** that file is skipped

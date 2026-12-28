# Spec Delta

## MODIFIED Requirements

### Requirement: REQ-522 Unreadable result file
IF a regular file that matches a JUnit pattern is empty, is not whole, valid XML or has an encoding that Python cannot read, THEN THE rtm gate SHALL fail, name the file and say what to do with it. It SHALL leave out a match that is not a regular file, such as a folder.

Source: `src/pipeline_gates/rtm.py` (`read_junit`); `src/pipeline_gates/results.py` (`read_result`)

#### Scenario: Truncated file
- **WHEN** a result file is cut off mid-element
- **THEN** the gate exits 1 and prints the file name

#### Scenario: Encoding that cannot be read
- **WHEN** a matching file declares an encoding that Python does not know, or one that its XML parser does not support
- **THEN** the gate names the file, shows no stack trace and exits 1

#### Scenario: What to do
- **WHEN** the gate fails for an unreadable file
- **THEN** it gives the same advice as the test gate (REQ-570)

#### Scenario: Folder that matches
- **WHEN** a folder matches a pattern beside a JUnit result file
- **THEN** the gate leaves the folder out and reads the file

#### Scenario: Only a folder matches
- **WHEN** a folder is the only match
- **THEN** the gate says to run the tests first (REQ-521) and exits 1

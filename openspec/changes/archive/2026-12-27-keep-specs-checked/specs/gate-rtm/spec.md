# Spec Delta

## ADDED Requirements

### Requirement: REQ-566 Specs stay checked on a pull request
WHERE a base ref is given, IF the settings file at that ref lists spec roots, and this run has no spec roots or does not find a requirement ID that those roots find in the current files, THEN THE rtm gate SHALL fail before it reads results or history, name the base's roots or every such ID, and say to put the roots back or move the requirements.

Source: `src/pipeline_gates/cli.py` (`run_rtm`); `src/pipeline_gates/rtm.py` (`read_base_roots`); `action.yml` (`runs`)

#### Scenario: No spec roots left
- **WHEN** the base lists spec roots and this run's list is empty or missing, whether or not the spec folders still exist
- **THEN** the gate names the base's roots, exits 1 and does not print SKIPPED

#### Scenario: Requirements left out
- **WHEN** this run's roots are fewer than the base's, or name another folder, and requirements under the base's roots are not found
- **THEN** the gate names each of their IDs and exits 1

#### Scenario: Specs moved
- **WHEN** the spec files are in a new folder that this run's roots name, and the old folder is gone, is left without a spec file, or holds only IDs that are also in the new one
- **THEN** the gate does not fail for the comparison

#### Scenario: Requirement removed
- **WHEN** a requirement is no longer in any current spec file and the roots are the same
- **THEN** the gate does not fail for the comparison

#### Scenario: No spec roots on the base
- **WHEN** the base's list is empty or missing, or the base has no settings file
- **THEN** the gate goes on as it does without a base ref

#### Scenario: All gates
- **WHEN** `all` is run with a base ref
- **THEN** its rtm step makes the comparison, and the other gates ignore the ref

#### Scenario: Action on a pull request
- **WHEN** the action runs for a pull request into the branch `main`
- **THEN** it gives the gates that branch's full ref name, `refs/remotes/origin/main`, as the base ref, and passes the branch name to the shell only as an environment variable

#### Scenario: Action on another event
- **WHEN** the action runs where GitHub gives no base branch, such as on a push
- **THEN** it gives no base ref and no comparison is made

### Requirement: REQ-567 A base that cannot be read
WHERE a base ref is given, IF git is not found or cannot read that ref, or its settings file is not valid UTF-8 or TOML or has spec roots that are not a list of texts in a section, THEN THE rtm gate SHALL fail and say what is wrong.

Source: `src/pipeline_gates/rtm.py` (`read_base_roots`); `src/pipeline_gates/config.py` (`base_roots`)

#### Scenario: Ref not in the checkout
- **WHEN** the ref is not in the repository
- **THEN** the gate names the ref, exits 1, also when this run has no spec roots, and says to set `fetch-depth: 0` on the checkout

#### Scenario: No git
- **WHEN** git is not in a PATH folder outside the repo
- **THEN** the gate says that git was not found and exits 1, also when this run has no spec roots

#### Scenario: Damaged settings file
- **WHEN** the settings file at the ref is not valid TOML or UTF-8, its spec roots are one text, or `specs` is not a section
- **THEN** the gate names the file and the ref, says what is wrong without a stack trace and exits 1

#### Scenario: Setting that this release does not know
- **WHEN** the settings file at the ref has an unknown section or key, or another setting of the wrong type
- **THEN** the gate reads the spec roots and does not fail for it

## MODIFIED Requirements

### Requirement: REQ-518 Traceability skipped without spec roots
IF no spec roots are configured, and neither REQ-566 nor REQ-567 makes the gate fail, THEN THE rtm gate SHALL print SKIPPED and exit 0.

Source: `src/pipeline_gates/cli.py` (`run_rtm`)

#### Scenario: Before specs are switched on
- **WHEN** the root list is empty and no base ref is given
- **THEN** the gate prints SKIPPED, exits 0 and writes no matrix

#### Scenario: Empty here and on the base
- **WHEN** a base ref is given and the root list is empty in both settings files
- **THEN** the gate prints SKIPPED, exits 0 and writes no matrix
